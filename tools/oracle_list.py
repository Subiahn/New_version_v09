"""Oracle DB에서 Device 명이 있는 (IP, Device 명) 전체를 엑셀로 내려받는다.

사용법 (프로젝트 폴더에서):
    python tools/oracle_list.py
    python tools/oracle_list.py --config config/oracle.yaml --output D:/list.xlsx

결과는 oracle/oracle_device_list.xlsx에 저장하며, 다시 실행하면 덮어쓴다.
접속 설정은 config/oracle.yaml, 비밀번호는 config/.env.local의 ORACLE_PASSWORD를 쓴다.
"""
from __future__ import annotations

import argparse
import csv
import ipaddress
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from oracle_lookup import OracleLookupError, build_script, load_config  # noqa: E402

try:
    import openpyxl
except ModuleNotFoundError:
    sys.path.append(str(ROOT / "vendor"))
    import openpyxl

from openpyxl.cell import WriteOnlyCell  # noqa: E402
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE  # noqa: E402
from openpyxl.styles import Font  # noqa: E402

MAX_ROWS_PER_SHEET = 1_000_000  # 엑셀 시트 한계(1,048,576행)를 넘으면 시트를 나눈다.


def fetch_all(config: dict[str, Any]) -> list[tuple[str, str]]:
    """DB 전체를 조회해 중복을 없애고 IP 순으로 돌려준다."""
    env = os.environ.copy()
    env["NLS_LANG"] = "AMERICAN_AMERICA.AL32UTF8"
    if config.get("tns_admin"):
        env["TNS_ADMIN"] = str(config["tns_admin"])
    password = config["password"]

    with tempfile.TemporaryDirectory() as temp_dir:
        spool = Path(temp_dir) / "oracle_result.csv"
        console = Path(temp_dir) / "sqlplus_console.log"
        try:
            with console.open("wb") as console_file:
                result = subprocess.run(
                    [config["sqlplus"], "-S", "-L", "/nolog"],
                    input=build_script(config, spool).encode("utf-8"),
                    stdout=console_file,
                    stderr=subprocess.STDOUT,
                    env=env,
                    timeout=config["timeout"],
                    check=False,
                )
        except subprocess.TimeoutExpired:
            raise OracleLookupError("SQL 실행 시간 초과 (oracle.yaml의 timeout 값을 늘려 보십시오)") from None

        with console.open(encoding="utf-8", errors="replace") as handle:
            errors = [
                line.strip().replace(password, "***")
                for line in handle
                if line.strip().startswith(("ORA-", "SP2-", "TNS-"))
            ][:5]
        if result.returncode != 0 or errors:
            raise OracleLookupError("SQL 실행 실패: " + (" | ".join(errors) or f"종료 코드 {result.returncode}"))
        if not spool.is_file():
            raise OracleLookupError("SQL 결과 파일이 생성되지 않았습니다.")

        rows: set[tuple[str, str]] = set()
        with spool.open(encoding="utf-8-sig", errors="replace", newline="") as handle:
            for row in csv.reader(handle):
                if not any(value.strip() for value in row):
                    continue
                if len(row) != 2:
                    raise OracleLookupError("SQL 결과 형식이 올바르지 않습니다.")
                ip, device = row[0].strip(), row[1].strip()
                if ip and device:
                    rows.add((ip, device))

    return sorted(rows, key=lambda row: (ip_sort_key(row[0]), row[1]))


def ip_sort_key(value: str) -> tuple[int, int, str]:
    """IP는 숫자 순서로, IP 형식이 아닌 값은 뒤에 모은다."""
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        return (1, 0, value)
    return (0, int(address), value)


def write_excel(rows: list[tuple[str, str]], output: Path) -> None:
    workbook = openpyxl.Workbook(write_only=True)
    for number, start in enumerate(range(0, max(len(rows), 1), MAX_ROWS_PER_SHEET), start=1):
        sheet = workbook.create_sheet("devices" if number == 1 else f"devices_{number}")
        sheet.column_dimensions["A"].width = 20
        sheet.column_dimensions["B"].width = 50
        sheet.freeze_panes = "A2"
        chunk = rows[start:start + MAX_ROWS_PER_SHEET]
        sheet.auto_filter.ref = f"A1:B{len(chunk) + 1}"

        header = []
        for title in ("IP", "DEVICE_NAME"):
            cell = WriteOnlyCell(sheet, value=title)
            cell.font = Font(bold=True)
            header.append(cell)
        sheet.append(header)

        for row in chunk:
            cells = []
            for value in row:
                cell = WriteOnlyCell(sheet, value=ILLEGAL_CHARACTERS_RE.sub("", value))
                cell.data_type = "s"  # "="로 시작하는 값이 수식으로 실행되지 않게 한다.
                cells.append(cell)
            sheet.append(cells)

    output.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(output)


def main() -> int:
    parser = argparse.ArgumentParser(description="Oracle의 IP/Device 명 전체를 엑셀로 저장")
    parser.add_argument("--config", type=Path, default=ROOT / "config" / "oracle.yaml")
    parser.add_argument("--output", type=Path, help="기본값: oracle/oracle_device_list.xlsx (덮어씀)")
    args = parser.parse_args()
    output = args.output or ROOT / "oracle" / "oracle_device_list.xlsx"

    try:
        rows = fetch_all(load_config(args.config))
        write_excel(rows, output)
    except PermissionError as exc:
        print(f"실패: 파일을 저장할 수 없습니다. 엑셀에서 열려 있으면 닫으십시오: {exc}", file=sys.stderr)
        return 1
    except (OracleLookupError, OSError) as exc:
        print(f"실패: {exc}", file=sys.stderr)
        return 1

    print(f"완료: {len(rows)}건 -> {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())