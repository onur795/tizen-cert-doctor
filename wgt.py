"""Inspect .wgt packages (Tizen Web App) without installing them.

A WGT is a ZIP archive. Most install failures can be caught before
deployment by checking the package structure and signatures.
"""

import re
import zipfile
from dataclasses import dataclass, field
from typing import List, Optional
from xml.etree import ElementTree


CONFIG_NS = {"t": "http://www.w3.org/ns/widgets"}

SIGNATURE_FILES = ("author-signature.xml", "signature1.xml", "signature2.xml")


@dataclass
class WgtReport:
    path: str
    entries: int = 0
    config_ok: bool = False
    package_id: Optional[str] = None
    app_id: Optional[str] = None
    version: Optional[str] = None
    signatures: List[str] = field(default_factory=list)
    problems: List[str] = field(default_factory=list)

    def is_likely_valid(self) -> bool:
        return self.config_ok and len(self.signatures) >= 2 and not self.problems


def _first_text(root: ElementTree.Element, tag: str) -> Optional[str]:
    el = root.find(tag, CONFIG_NS)
    return el.text.strip() if el is not None and el.text else None


def inspect_wgt(path: str) -> WgtReport:
    report = WgtReport(path=path)
    try:
        with zipfile.ZipFile(path) as zf:
            names = zf.namelist()
            report.entries = len(names)

            if "config.xml" in names:
                try:
                    root = ElementTree.fromstring(zf.read("config.xml"))
                    report.package_id = root.get("id")
                    report.version = root.get("version")
                    report.app_id = _first_text(root, "t:tizen:application")
                    report.config_ok = True
                except ElementTree.ParseError as exc:
                    report.problems.append(f"config.xml parse error: {exc}")
            else:
                report.problems.append("config.xml missing from package root")

            report.signatures = [n for n in names if n in SIGNATURE_FILES]
            if "author-signature.xml" not in report.signatures:
                report.problems.append(
                    "author-signature.xml missing: package is not signed with an author certificate"
                )
            if not report.signatures:
                report.problems.append(
                    "no signature files at all: unsigned package will always fail install"
                )

            if any(n.startswith("/") for n in names):
                report.problems.append("absolute paths in archive may break installation")

            if any(n.startswith("..") for n in names):
                report.problems.append("parent-directory traversal entries found; archive is unsafe")
    except zipfile.BadZipFile:
        report.problems.append("not a valid ZIP/WGT archive")
    return report


def sanitize_pkg_name(package_id: Optional[str]) -> Optional[str]:
    """Package ids like 'http://example.org/app' are stored on TV as reversed host."""
    if not package_id:
        return None
    m = re.match(r"^https?://([^/]+)/(.+)$", package_id)
    if m:
        host, tail = m.group(1), m.group(2)
        return ".".join(reversed(host.split("."))) + "." + tail.replace("/", ".")
    return package_id
