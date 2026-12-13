import json
import zipfile

import pytest

from tizen_cert_doctor import errors, wgt
from tizen_cert_doctor.cli import main


def make_wgt(tmp_path, with_config=True, with_signatures=True):
    path = tmp_path / "app.wgt"
    with zipfile.ZipFile(path, "w") as zf:
        if with_config:
            zf.writestr(
                "config.xml",
                """<?xml version="1.0" encoding="UTF-8"?>
<widget xmlns="http://www.w3.org/ns/widgets" id="http://example.org/testapp" version="1.0.0">
  <tizen:application xmlns:tizen="http://www.tizen.org/ns/tizen" id="TestApp123" package="testapp1234"/>
</widget>""",
            )
        if with_signatures:
            zf.writestr("author-signature.xml", "<signature/>")
            zf.writestr("signature1.xml", "<signature/>")
        zf.writestr("index.html", "<html></html>")
    return str(path)


def test_find_issues_matches_real_errors():
    assert errors.find_issues("install failed[118,-12] during push")[0].code.startswith("install")
    assert errors.find_issues("error: Unrecognized Root CA")[0].category == "certificate"
    assert errors.find_issues("no DUID for selected device")[0].category == "certificate"


def test_find_issues_no_match():
    assert errors.find_issues("totally unrelated panic") == []


def test_inspect_wgt_valid_package(tmp_path, capsys):
    path = make_wgt(tmp_path)
    rc = main(["inspect-wgt", path, "--json"])
    out = json.loads(capsys.readouterr().out)
    assert rc == 0
    assert out["package_id"] == "http://example.org/testapp"
    assert out["package_on_tv"] == "org.example.testapp"
    assert sorted(out["signatures"]) == ["author-signature.xml", "signature1.xml"]
    assert out["problems"] == []


def test_inspect_wgt_unsigned_package(tmp_path, capsys):
    path = make_wgt(tmp_path, with_signatures=False)
    rc = main(["inspect-wgt", path, "--json"])
    out = json.loads(capsys.readouterr().out)
    assert rc == 2
    assert any("author-signature" in p for p in out["problems"])


def test_inspect_wgt_not_a_zip(tmp_path, capsys):
    path = tmp_path / "bad.wgt"
    path.write_text("definitely not a zip")
    rc = main(["inspect-wgt", str(path), "--json"])
    out = json.loads(capsys.readouterr().out)
    assert rc == 2
    assert out["problems"] == ["not a valid ZIP/WGT archive"]


def test_explain_command(capsys):
    rc = main(["explain", "install failed[118,-12]"])
    text = capsys.readouterr().out
    assert rc == 0
    assert "Suggested fixes" in text


def test_explain_unknown(capsys):
    rc = main(["explain", "banana"])
    assert rc == 1


def test_doctor_without_sdb(capsys):
    rc = main(["doctor", "--json"])
    out = json.loads(capsys.readouterr().out)
    assert rc == 2
    assert out["all_ok"] is False
