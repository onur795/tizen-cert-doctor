"""Environment checks that catch the common install blockers early."""

import shutil
from dataclasses import dataclass, field
from typing import List

from . import device, profile


@dataclass
class CheckResult:
    name: str
    ok: bool
    detail: str


@dataclass
class DoctorReport:
    checks: List[CheckResult] = field(default_factory=list)

    def add(self, name: str, ok: bool, detail: str) -> None:
        self.checks.append(CheckResult(name=name, ok=ok, detail=detail))

    @property
    def all_ok(self) -> bool:
        return all(c.ok for c in self.checks)

    def failures(self) -> List[CheckResult]:
        return [c for c in self.checks if not c.ok]


def run_doctor() -> DoctorReport:
    report = DoctorReport()

    sdb = device.sdb_path()
    report.add("sdb binary", bool(sdb), sdb or "not found in PATH; install Tizen Studio CLI or add sdb to PATH")

    if sdb:
        devices = device.list_devices()
        report.add(
            "connected devices",
            len(devices) > 0,
            "none found: enable Developer Mode on the TV and run `sdb connect <ip>:26101`" if not devices
            else ", ".join(d.label() for d in devices),
        )
        duids = device.list_duids()
        report.add(
            "device DUIDs",
            len(duids) > 0,
            "no DUID reported by `sdb dlist`; the TV must run SDB daemon (Developer Mode on, TV 10+)"
            if not duids else ", ".join(duids),
        )
    else:
        report.add("connected devices", False, "skipped: sdb missing")
        report.add("device DUIDs", False, "skipped: sdb missing")

    profiles = profile.load_profiles()
    if profiles:
        with_duid = [p for p in profiles if p.duid_ok]
        report.add(
            "certificate profiles",
            len(with_duid) > 0,
            f"{len(profiles)} profile(s) found, {len(with_duid)} with a valid DUID; "
            "profile without DUID will fail install" if len(with_duid) < len(profiles)
            else ", ".join(f"{p.name}" for p in with_duid),
        )
    else:
        report.add(
            "certificate profiles",
            False,
            "no ~/.tizen-author-data.xml found: create a profile in Tizen Studio Certificate Manager",
        )

    for tool in ("tizen", "openssl", "zip"):
        found = shutil.which(tool)
        report.add(f"tool: {tool}", bool(found), found or "not found (optional for some checks)")

    return report
