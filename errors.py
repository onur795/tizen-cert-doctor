"""Knowledge base of Samsung/Tizen TV packaging and install failures.

Each entry maps a raw error fragment (case-insensitive substring match)
to a diagnosis, likely causes and concrete next steps. These are the
errors that recur in the Tizen TV app developer community; the wording
is kept close to what the tools actually print so `explain` can match
pasted error text.
"""

from dataclasses import dataclass, field
from typing import List


@dataclass
class Issue:
    code: str
    title: str
    category: str
    causes: List[str] = field(default_factory=list)
    fixes: List[str] = field(default_factory=list)


ISSUES: List[Issue] = [
    Issue(
        code="install failed[118,-12]",
        title="Install rejected: signature/author certificate check failed",
        category="certificate",
        causes=[
            "The WGT is signed with an author certificate whose DUID is not registered for the connected TV.",
            "The certificate profile used to sign differs from the profile installed on the TV.",
            "The WGT was re-signed with a different profile but the old app version is still installed.",
        ],
        fixes=[
            "Run `tizen-cert-doctor devices` and copy the DUID of the connected TV.",
            "Regenerate the author certificate profile and register the TV DUID with it (Tizen Studio > Certificate Manager, or the profile XML this tool reads with `inspect-profile`).",
            "Re-sign and reinstall; if it still fails, uninstall the existing app first (`sdb shell rm -r /opt/usr/apps/<pkg>`).",
        ],
    ),
    Issue(
        code="unrecognized root ca",
        title="Signature chain rooted at an unsupported CA",
        category="certificate",
        causes=[
            "The WGT was signed with a certificate profile built on a CA the TV firmware does not trust.",
            "An old or community-built certificate was used with a TV model that only accepts newer profiles.",
        ],
        fixes=[
            "Recreate the author certificate with a currently supported profile type (Samsung certificate distributor).",
            "Verify with `inspect-wgt` that author-signature.xml exists and references the expected profile.",
        ],
    ),
    Issue(
        code="no duid for selected device",
        title="Security profile has no DUID for this TV",
        category="certificate",
        causes=[
            "The active certificate profile was created before this TV was connected, so no DUID was attached.",
            "Multiple TVs are connected and the profile only covers another device.",
        ],
        fixes=[
            "Run `devices` to list every connected TV and its DUID.",
            "Add the DUID of the TV you deploy to, then re-sign the WGT.",
        ],
    ),
    Issue(
        code="harmful character",
        title="SDB CLI rejects the command: illegal '|' in argument",
        category="tooling",
        causes=[
            "A path or argument containing the pipe character '|' breaks the SDB/tizen CLI argument parser.",
        ],
        fixes=[
            "Rename the offending path so it contains no '|', then retry install/run.",
            "Quote the argument and avoid spaces; prefer simple project paths.",
        ],
    ),
    Issue(
        code="nullpointerexception",
        title="tizen run / NPE during launch",
        category="tooling",
        causes=[
            "The app is not actually installed under the package id used by `tizen run`.",
            "Package id in config.xml does not match the installed package.",
        ],
        fixes=[
            "Check the installed list with `sdb shell ls /opt/usr/apps` (or `tizen-cert-doctor devices` output) and confirm the package id.",
            "Reinstall with `tizen install -n app.wgt` and run again.",
        ],
    ),
    Issue(
        code="failed to connect",
        title="SDB could not reach the TV",
        category="connectivity",
        causes=[
            "Developer mode is off on the TV, or the IP changed since pairing.",
            "SDB port forwarding stale after a network change.",
        ],
        fixes=[
            "On the TV: Apps > Settings > Developer Mode > On, then reconnect power/network.",
            "Run `sdb connect <tv-ip>:26101` again; `sdb kill-server` if state looks stuck.",
        ],
    ),
    Issue(
        code="transfer error",
        title="File transfer to the TV failed",
        category="connectivity",
        causes=[
            "Wi-Fi congestion or a sleeping TV interrupts the push.",
            "The WGT path contains characters SDB cannot handle.",
        ],
        fixes=[
            "Prefer a wired network or a reliable 5 GHz connection.",
            "Check the path with `inspect-wgt`; keep names ASCII and free of spaces.",
        ],
    ),
]


def find_issues(text: str) -> List[Issue]:
    """Return every issue whose code matches a case-insensitive substring."""
    lowered = (text or "").lower()
    matched = [i for i in ISSUES if i.code.lower() in lowered]
    return matched
