"""Command line interface for tizen-cert-doctor."""

import argparse
import json
import sys

from . import __version__, diagnose, errors, profile, wgt


def _print_issue(issue, json_out: bool) -> None:
    if json_out:
        print(json.dumps({
            "code": issue.code,
            "title": issue.title,
            "category": issue.category,
            "causes": issue.causes,
            "fixes": issue.fixes,
        }, ensure_ascii=False, indent=2))
        return
    print(f"\n[{issue.code}] {issue.title}")
    print(f"category: {issue.category}\n")
    print("  Likely causes:")
    for c in issue.causes:
        print(f"   - {c}")
    print("  Suggested fixes:")
    for f in issue.fixes:
        print(f"   - {f}")


def cmd_explain(args) -> int:
    matched = errors.find_issues(args.text)
    if not matched:
        print("No known issue matches this text. Common patterns are listed by `tizen-cert-doctor explain --list`.")
        return 1
    for issue in matched:
        _print_issue(issue, args.json)
    return 0


def cmd_explain_list(args) -> int:
    for issue in errors.ISSUES:
        print(f"{issue.code:28s} {issue.title}")


def cmd_doctor(args) -> int:
    report = diagnose.run_doctor()
    if args.json:
        print(json.dumps({
            "all_ok": report.all_ok,
            "checks": [{"name": c.name, "ok": c.ok, "detail": c.detail} for c in report.checks],
        }, ensure_ascii=False, indent=2))
    else:
        for c in report.checks:
            mark = "OK  " if c.ok else "FAIL"
            print(f"[{mark}] {c.name}: {c.detail}")
    return 0 if report.all_ok else 2


def cmd_inspect_wgt(args) -> int:
    report = wgt.inspect_wgt(args.wgt)
    if args.json:
        print(json.dumps({
            "path": report.path,
            "entries": report.entries,
            "package_id": report.package_id,
            "package_on_tv": wgt.sanitize_pkg_name(report.package_id),
            "app_id": report.app_id,
            "version": report.version,
            "signatures": report.signatures,
            "problems": report.problems,
        }, ensure_ascii=False, indent=2))
    else:
        print(f"file: {report.path} ({report.entries} entries)")
        print(f"package id : {report.package_id}")
        print(f"on TV      : {wgt.sanitize_pkg_name(report.package_id)}")
        print(f"version    : {report.version}")
        print(f"signatures : {', '.join(report.signatures) if report.signatures else 'NONE'}")
        if report.problems:
            print("problems:")
            for p in report.problems:
                print(f"  - {p}")
        else:
            print("no structural problems detected")
    return 0 if not report.problems else 2


def cmd_inspect_profile(args) -> int:
    profiles = profile.load_profiles(args.data_dir)
    if not profiles:
        print("No certificate profiles found (looked for ~/.tizen-author-data.xml and .tizen-studio/author/*.xml).")
        return 1
    for p in profiles:
        if args.json:
            print(json.dumps({
                "name": p.name, "duid": p.duid, "duid_ok": p.duid_ok,
                "ca_type": p.ca_type, "cert_file": p.cert_file,
            }, ensure_ascii=False, indent=2))
        else:
            print(f"profile: {p.name}")
            print(f"  DUID   : {p.duid or 'MISSING'}{' (malformed)' if p.duid and not p.duid_ok else ''}")
            print(f"  CA type: {p.ca_type or 'unknown'}")
            if p.cert_file:
                print(f"  cert   : {p.cert_file}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tizen-cert-doctor",
        description="Diagnose Samsung/Tizen TV packaging, certificate and SDB install failures.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command")

    p = sub.add_parser("doctor", help="run environment checks (sdb, devices, profiles, tools)")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    p.set_defaults(func=cmd_doctor)

    p = sub.add_parser("explain", help="explain an error message")
    p.add_argument("text", nargs="?", help="paste the error text here")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_explain)

    p = sub.add_parser("explain-list", help="list all known issues")
    p.set_defaults(func=cmd_explain_list)

    p = sub.add_parser("inspect-wgt", help="inspect a .wgt package structure and signatures")
    p.add_argument("wgt", help="path to the .wgt file")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_inspect_wgt)

    p = sub.add_parser("inspect-profile", help="list Tizen Studio certificate profiles and DUIDs")
    p.add_argument("--data-dir", default=None, help="home dir holding .tizen-author-data.xml")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_inspect_profile)

    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        parser.print_help()
        return 0
    return args.func(args) or 0


if __name__ == "__main__":
    sys.exit(main())
