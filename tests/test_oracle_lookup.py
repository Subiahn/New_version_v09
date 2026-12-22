"""장비 목록 Excel 대조와 독립 SQL*Plus 내보내기 검증."""
import os
import stat
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import oracle_lookup  # noqa: E402

import lookup_hostnames
import oracle_list

requires_posix = pytest.mark.skipif(os.name == "nt", reason="가짜 sqlplus는 POSIX 실행 파일")

FAKE = f"""#!{sys.executable}
import os, re, sys
script = sys.stdin.read()
if os.environ.get("FAKE_FAIL"):
    print("ORA-01017: invalid username/password; secret-pw"); sys.exit(1)
spool = re.search(r'SPOOL "(.+)"', script).group(1)
db = {{"10.0.0.1": ["WEB-01"], "10.0.0.2": ["A", "B", "A"], "10.0.0.3": [""]}}
with open(spool, "w") as out:
    for ip, names in db.items():
        for name in names:
            out.write(f'"{{ip}}","{{name}}"\\n')
"""


def make_config(tmp_path, monkeypatch, **extra):
    fake = tmp_path / "sqlplus"
    fake.write_text(FAKE)
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
    monkeypatch.delenv("ORACLE_PASSWORD", raising=False)
    (tmp_path / ".env.local").write_text("ORACLE_PASSWORD=secret-pw\n")
    values = {"user": "u", "tns_alias": "DB", "table": "S.T", "ip_column": "USER_IP",
              "device_column": "DEVICE_NAME", "sqlplus": sys.executable if os.name == "nt" else str(fake), **extra}
    path = tmp_path / "oracle.yaml"
    path.write_text("".join(f"{k}: '{v}'\n" for k, v in values.items()))
    return oracle_lookup.load_config(path)


def not_found(error="site1: IP not found"):
    return {"Found": False, "Hostname": "", "Site": "", "Source URL": "", "Error": error}


def test_fallback_fills_only_missing_ips(tmp_path):
    path = tmp_path / "devices.xlsx"
    oracle_list.write_excel([
        ("10.0.0.9", "ignored"), ("10.0.0.1", "WEB-01"),
        ("10.0.0.2", "A"), ("10.0.0.2", "B"), ("10.0.0.2", "A"),
    ], path)
    found = {"Found": True, "Hostname": "site-host", "Site": "site1", "Source URL": "x", "Error": ""}
    cache = {
        "10.0.0.9": dict(found),
        "10.0.0.1": not_found(),
        "10.0.0.2": not_found("site1: connection refused | site2: IP not found"),
        "10.0.0.3": not_found(),
    }
    assert lookup_hostnames.apply_fallback(cache, path) == (3, 2)
    assert cache["10.0.0.9"] == found
    assert (cache["10.0.0.1"]["Hostname"], cache["10.0.0.1"]["Site"], cache["10.0.0.1"]["Error"]) == ("WEB-01", "NCA", "")
    assert cache["10.0.0.2"]["Hostname"] == "A, B"
    assert cache["10.0.0.2"]["Error"] == "site1: connection refused | 장비 목록에 Device가 여러 개"
    assert cache["10.0.0.3"]["Found"] is False


def test_script_selects_all_with_one_query(tmp_path, monkeypatch):
    config = make_config(tmp_path, monkeypatch)
    script = oracle_lookup.build_script(config, tmp_path / "o.csv")
    assert script.count("SELECT ") == 1 and " IN (" not in script
    assert "WHERE DEVICE_NAME IS NOT NULL;" in script


@requires_posix
def test_export_includes_all_named_devices(tmp_path, monkeypatch):
    config = make_config(tmp_path, monkeypatch)
    assert oracle_list.fetch_all(config) == [
        ("10.0.0.1", "WEB-01"), ("10.0.0.2", "A"), ("10.0.0.2", "B")
    ]


@requires_posix
def test_error_is_reported_without_password(tmp_path, monkeypatch):
    config = make_config(tmp_path, monkeypatch)
    monkeypatch.setenv("FAKE_FAIL", "1")
    with pytest.raises(oracle_lookup.OracleLookupError) as caught:
        oracle_list.fetch_all(config)
    assert "ORA-01017" in str(caught.value) and "secret-pw" not in str(caught.value)


@pytest.mark.parametrize("bad", [{"table": "T; DROP TABLE T"}, {"ip_column": "A B"}])
def test_config_rejects_unsafe_values(tmp_path, monkeypatch, bad):
    with pytest.raises(oracle_lookup.OracleLookupError):
        make_config(tmp_path, monkeypatch, **bad)


def test_pipeline_uses_export_without_oracle_config(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "src"))
    from V8 import pipeline

    site = tmp_path / "hostname_lookup.yaml"
    site.write_text("sites: [{name: lab, type: table, url: http://example.invalid}]")
    (tmp_path / "oracle.yaml").write_text("invalid: [")
    devices = tmp_path / "devices.xlsx"
    oracle_list.write_excel([("192.0.2.71", "LAB-071")], devices)
    options = pipeline.PipelineOptions(hostname_config=site, skip_manual_filter=True, device_list=devices)
    _, config = pipeline.preflight(options)
    candidates = tmp_path / "candidates.yaml"
    candidates.write_text("unique_ip_ports: [{ip: 192.0.2.71, port: 18443}]")
    result = pipeline.PipelineResult(tmp_path)
    result.candidate_outputs.append({"status": "success", "application": "HTTPS", "yaml_output": candidates})
    monkeypatch.setattr(pipeline, "load_tool_module", lambda *args: lookup_hostnames)
    monkeypatch.setattr(lookup_hostnames, "lookup_one_ip", lambda *args: not_found())
    pipeline.run_hostname_by_app(config, result)
    assert not result.failures
    assert (result.oracle_asked, result.oracle_found, result.hostname_found) == (1, 1, 1)
    workbook = oracle_list.openpyxl.load_workbook(tmp_path / "hostname.xlsx")
    assert list(workbook.active.values)[1][4:6] == ("LAB-071", "NCA")
    workbook.close()
