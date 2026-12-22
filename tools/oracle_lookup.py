"""oracle_list.py 전용 SQL*Plus 설정과 내보내기 쿼리."""
from __future__ import annotations

import getpass
import os
import re
import shutil
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ModuleNotFoundError:
    sys.path.append(str(Path(__file__).resolve().parents[1] / "vendor"))
    import yaml

PASSWORD_KEY = "ORACLE_PASSWORD"
_NAME = r"[A-Za-z][A-Za-z0-9_$#]*"
# 설정 값은 SQL 문장에 그대로 들어가므로 식별자 형태만 허용한다.
_PATTERNS = {
    "user": _NAME,
    "tns_alias": r"[A-Za-z0-9_.\-:/]+",
    "table": rf"{_NAME}(\.{_NAME})?(@{_NAME}(\.{_NAME})*)?",
    "ip_column": _NAME,
    "device_column": _NAME,
}


class OracleLookupError(RuntimeError):
    """Oracle 설정 또는 조회에 실패했을 때 발생한다."""


def _read_env_file(path: Path) -> str:
    if not path.is_file():
        return ""
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        key, separator, value = line.partition("=")
        if separator and key.strip() == PASSWORD_KEY:
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            return value
    return ""


def load_config(path: Path) -> dict[str, Any]:
    """설정을 읽고 SQL*Plus와 비밀번호까지 확인한다. 목록 추출 전에 부른다."""
    path = Path(path)
    try:
        config = yaml.safe_load(path.read_text(encoding="utf-8-sig"))
    except (OSError, yaml.YAMLError) as exc:
        raise OracleLookupError(f"Oracle 설정을 읽지 못했습니다: {path}: {exc}") from exc
    if not isinstance(config, dict):
        raise OracleLookupError(f"Oracle 설정은 매핑 형태여야 합니다: {path}")
    for key, pattern in _PATTERNS.items():
        value = str(config.get(key) or "").strip()
        if not re.fullmatch(pattern, value):
            raise OracleLookupError(f"Oracle 설정의 {key} 값이 없거나 형식이 올바르지 않습니다: {value!r}")
        config[key] = value
    config["timeout"] = float(config.get("timeout") or 300)
    sqlplus = str(config.get("sqlplus") or "sqlplus")
    resolved = shutil.which(sqlplus)
    if not resolved:
        raise OracleLookupError(f"SQL*Plus를 찾을 수 없습니다: {sqlplus} (설치 또는 PATH 확인)")
    config["sqlplus"] = resolved

    env_file = Path(str(config.get("env_file") or ".env.local"))
    if not env_file.is_absolute():
        env_file = path.parent / env_file
    password = os.environ.get(PASSWORD_KEY) or _read_env_file(env_file)
    if not password and sys.stdin is not None and sys.stdin.isatty():
        password = getpass.getpass("Oracle Password: ")
    if not password:
        raise OracleLookupError(f"Oracle 비밀번호가 없습니다. 환경변수 {PASSWORD_KEY} 또는 {env_file}에 설정하십시오.")
    if any(char in password for char in '"\r\n'):
        raise OracleLookupError("Oracle 비밀번호에 지원하지 않는 문자가 있습니다.")
    config["password"] = password
    return config


def build_script(config: dict[str, Any], spool: Path) -> str:
    """Device 명이 있는 (IP, Device 명) 전체를 CSV로 내려받는 SQL*Plus 스크립트."""
    return "\n".join([
        "WHENEVER OSERROR EXIT FAILURE",
        "WHENEVER SQLERROR EXIT FAILURE",
        "SET DEFINE OFF",
        f'CONNECT {config["user"]}/"{config["password"]}"@{config["tns_alias"]}',
        "SET ECHO OFF",
        "SET FEEDBACK OFF",
        "SET VERIFY OFF",
        "SET HEADING OFF",
        "SET PAGESIZE 0",
        "SET MARKUP CSV ON DELIMITER , QUOTE ON",
        f'SPOOL "{spool}"',
        f"SELECT {config['ip_column']}, {config['device_column']}",
        f"FROM {config['table']}",
        f"WHERE {config['device_column']} IS NOT NULL;",
        "SPOOL OFF",
        "EXIT SUCCESS",
        "",
    ])
