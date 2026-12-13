"""Read Tizen Studio certificate profiles so DUID mismatches become visible.

Tizen Studio keeps author/device certificate state in:

- ``~/.tizen-author-data.xml``  (author profiles)
- ``~/.tizen-device-profiles.xml`` (device profiles/DUIDs; location varies)

Names and layouts changed across Tizen Studio releases; the parser below
is deliberately tolerant and reports what it finds instead of failing.
"""

import os
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import List, Optional

AUTHOR_DATA_CANDIDATES = [
    ".tizen-author-data.xml",
    "tizen-author-data.xml",
]

DUID_RE = re.compile(r"[0-9A-Fa-f]{16}")


@dataclass
class ProfileInfo:
    name: str
    duid: Optional[str] = None
    ca_type: Optional[str] = None
    cert_file: Optional[str] = None
    password_protected: Optional[bool] = None
    raw: str = ""

    @property
    def duid_ok(self) -> bool:
        return bool(self.duid) and bool(DUID_RE.fullmatch(self.duid))


def profile_paths(data_dir: Optional[str] = None) -> List[str]:
    base = data_dir or os.path.expanduser("~")
    out = []
    for name in AUTHOR_DATA_CANDIDATES:
        p = os.path.join(base, name)
        if os.path.exists(p):
            out.append(p)
    # Tizen Studio 4+ also stores under .tizen-studio/author/
    alt = os.path.join(base, ".tizen-studio", "author")
    if os.path.isdir(alt):
        for f in os.listdir(alt):
            if f.endswith(".xml"):
                out.append(os.path.join(alt, f))
    return out


def parse_author_data(path: str) -> List[ProfileInfo]:
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError):
        return []
    profiles: List[ProfileInfo] = []
    for el in root.iter():
        if el.tag.lower() not in ("profile", "authorprofile"):
            continue
        info = ProfileInfo(
            name=el.get("name", ""),
            raw=ET.tostring(el, encoding="unicode")[:2000],
        )
        for child in el.iter():
            tag = child.tag.lower()
            text = (child.text or "").strip()
            if not text:
                continue
            if "duid" in tag:
                m = DUID_RE.search(text)
                if m:
                    info.duid = m.group(0).upper()
            elif "catype" in tag or "ca_type" in tag or "certtype" in tag:
                info.ca_type = text
            elif "certfile" in tag or "certificate" in tag:
                info.cert_file = text
            elif "password" in tag:
                info.password_protected = "true" in text.lower()
        profiles.append(info)
    return profiles


def load_profiles(data_dir: Optional[str] = None) -> List[ProfileInfo]:
    result: List[ProfileInfo] = []
    for path in profile_paths(data_dir):
        result.extend(parse_author_data(path))
    return result
