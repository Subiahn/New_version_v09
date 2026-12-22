# 의존성 (v0.92)

| 구분 | 항목 | 확인한 버전 | 설치 |
|---|---|---:|---|
| Runtime | Python | 3.12 (3.13에서도 테스트) | 별도 설치 |
| Python | requests | 2.32.3 | `requirements.txt` 또는 `vendor/` |
| Python | urllib3 | 2.3.0 | `requirements.txt` 또는 `vendor/` |
| Python | openpyxl | 3.1.5 | `requirements.txt` 또는 `vendor/` |
| Python | PyYAML | 6.0.2 | `requirements.txt` 또는 `vendor/` |
| Python | certifi, charset-normalizer, idna | 2024.12.14, 3.4.1, 3.10 | requests와 함께 설치 / `vendor/` |
| 테스트 | pytest | 8 이상 | `python -m pip install pytest` |
| 선택 | netcat-openbsd | 배포판 버전 | Ubuntu 포트 점검용 |

## 설치 방식

- **인터넷 가능:** `python -m pip install -r requirements.txt` (가상환경 권장)
- **폐쇄망:** 설치 없이 실행하면 `vendor/`의 패키지를 씁니다. `vendor/`의 바이너리 확장(`.pyd`)은 Windows CPython 3.12 x64용이며, 다른 환경에서는 순수 Python 버전으로 동작합니다.
- 설치된 패키지와 `vendor/`가 둘 다 있으면 **설치된 패키지를 먼저** 씁니다(보안 패치 반영).

## Oracle 연결

- Python Oracle 드라이버, Oracle XE Lab. Hostname은 사내 웹 조회 사이트로 먼저 조회합니다.
- SQL*Plus(12.2 이상)는 `tools/oracle_list.py`로 목록을 추출할 때 필요합니다. 저장된 목록을 `--device-list`로 읽을 때는 Excel 파일만 사용합니다.
