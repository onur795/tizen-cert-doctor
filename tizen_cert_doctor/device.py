"""Thin, safe wrappers around `sdb` (Samsung Debug Bridge).

Only read-oriented commands are run by default; nothing here installs,
deletes or reboots a device.
"""

import shutil
import subprocess
from dataclasses import dataclass, field
from typing import List, Optional

DUID_RE = None  # imported lazily to avoid circular import in tests


@dataclass
class Device:
    serial: str
    state: str = "unknown"
    duid: Optional[str] = None

    def label(self) -> str:
        return f"{self.serial} [{self.state}]" + (f" DUID={self.duid}" if self.duid else "")


def sdb_path() -> Optional[str]:
    return shutil.which("sdb")


def _run(args: List[str], timeout: int = 10) -> str:
    if not sdb_path():
        return ""
    try:
        out = subprocess.run(
            [sdb_path(), *args],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return out.stdout + out.stderr
    except (subprocess.TimeoutExpired, OSError):
        return ""


def list_devices() -> List[Device]:
    text = _run(["devices"])
    devices: List[Device] = []
    for line in text.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2 and parts[0] not in ("List", "*"):
            devices.append(Device(serial=parts[0], state=parts[1]))
    return devices


def list_duids() -> List[str]:
    """`sdb dlist` prints DUIDs of connected devices (TV 10+)."""
    import re

    text = _run(["dlist"])
    return sorted({m.group(0).upper() for m in re.finditer(r"[0-9A-Fa-f]{16}", text)})
