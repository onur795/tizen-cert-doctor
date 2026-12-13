# tizen-cert-doctor

Command line diagnostics for the **real** problems that block Samsung/Tizen TV app installs: certificates, DUIDs and SDB quirks.

Instead of guessing why `tizen install` fails, run one command and get the likely cause plus concrete next steps.

```bash
$ tizen-cert-doctor doctor
[OK  ] sdb binary: /opt/tizen-studio/tools/ide/bin/sdb
[FAIL] connected devices: none found: enable Developer Mode on the TV and run `sdb connect <ip>:26101`
...
$ tizen-cert-doctor explain "install failed[118,-12]"

[install failed[118,-12]] Install rejected: signature/author certificate check failed
category: certificate

  Likely causes:
   - The WGT is signed with an author certificate whose DUID is not registered for the connected TV.
  Suggested fixes:
   - Run `tizen-cert-doctor devices` and copy the DUID of the connected TV.
```

## Why

Every Tizen TV developer has lost an afternoon to the same handful of errors:

| Error | Usually means |
| --- | --- |
| `install failed[118,-12]` | Author certificate DUID does not cover this TV |
| `unrecognized root CA` | Certificate profile built on an unsupported CA |
| `No DUID for selected device` | Security profile created before the TV was connected |
| `Harmful character \|` | A `|` in a path breaks the SDB/tizen CLI |
| `tizen run` NPE | Package id mismatch between config.xml and installed app |

`tizen-cert-doctor` turns these into checklists you can actually follow.

## Install

```bash
pip install .            # from a clone
# or, once published:
pip install tizen-cert-doctor
```

Python 3.9+. No runtime dependencies beyond the standard library.

## Commands

| Command | What it does |
| --- | --- |
| `doctor` | Checks sdb, connected TVs, DUIDs, certificate profiles and optional tools |
| `explain "<error>"` | Matches pasted error text against the knowledge base and prints causes + fixes |
| `explain-list` | All known issues and categories |
| `inspect-wgt app.wgt` | Verifies package structure, reads `config.xml`, lists signatures, flags unsigned/invalid packages |
| `inspect-profile` | Lists Tizen Studio author profiles and the DUID each one covers |

All commands accept `--json` for scripts and CI.

## Scope and honesty

- Read-only by design: nothing installs, deletes or reboots a device.
- `explain` is a curated knowledge base, not magic; it names the cause and the fix, and links you to the official tooling when needed.
- Certificate **creation** still belongs in Tizen Studio Certificate Manager (or Samsung's distributor); this tool tells you *why* yours is failing, not how to bypass checks.

## Development

```bash
pip install -e .[dev]
pytest
```

## License

MIT
