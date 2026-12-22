# netscout-auto v0.92

NETSCOUT(nGeniusONE)에서 Interface별 트래픽 상위 Application을 뽑고, 서버 IP/Port의 Hostname을 사내 조회 사이트에서 찾아 Excel로 정리합니다. 필요한 Application은 사람이 검토·승인한 뒤 NETSCOUT에 등록합니다.

> 공개 저장소의 서버 주소, IP, 계정, 비밀번호, 장비명은 모두 **더미 값**입니다. 실제 값은 로컬 설정 파일에만 넣고 Git에 올리지 않습니다.

## 하는 일

```text
Device/Interface 확인 → Top 50 → Application별 상세(IP/Port) → IP/Port 후보 + Hostname → (검토·승인) → Application 등록
└──────────────────────── python -m netscout (조회만) ─────────────────────────┘                tools/registration
```

- **장비 목록 대조** — `python tools/oracle_list.py`로 목록을 미리 추출합니다. pipeline은 사이트에서 못 찾은 IP를 `oracle/oracle_device_list.xlsx`와 대조합니다. [설정 방법](OPERATIONS_GUIDE.md#26-configoracleyaml-장비-목록-추출)
- **`python -m netscout pipeline`**: 조회 단계를 한 번에 자동 실행합니다. 전체 Device/Interface 또는 `--device`/`--interface`로 고른 Interface 하나의 Top 50을 뽑고, 직접 등록한 Application을 뺀 나머지만 상세 조회합니다.
- **단계별 명령**: `inventory`, `top`, `detail`, `postprocess`, `hostname-lookup` 등으로 대상을 골라가며 실행합니다.
- **등록 도구**: `tools/registration/`. 계획 확인은 조회만 하고, `--apply`와 `SYNC` 입력이 있을 때만 NETSCOUT에 씁니다. 삭제는 하지 않습니다.

## 수동 테스트

[Windows 수동 테스트 5장](README_WINDOWS.md#5-oracle-연동과-application-등록-수동-테스트)에서 Oracle 테스트 행 준비, 장비 목록 추출, 실제 수집, 목록 매칭, 검토 XML 작성, GET 계획, 테스트 서버 적용과 정리를 순서대로 진행합니다.

`pipeline`은 Hostname 결과까지 만듭니다. 등록 검토 XML은 `make_registration.py`로 생성합니다. 저장된 Oracle 목록으로 빈 Hostname을 보완하려면 [Oracle 목록 추출 절차](tools/README.md#oracle-장비-목록)를 사용합니다.

## 빠른 시작

Ubuntu (Windows는 [Windows 가이드](README_WINDOWS.md)):

```bash
cd ~/netscout-auto
python3 -m pip install -r requirements.txt          # 폐쇄망이면 생략 (vendor/ 사용)
# 운영 가이드 2.2~2.5 예제로 누락된 파일만 작성
mkdir -p config pure_xlsx validation_runs
# 세 파일에 NETSCOUT 주소, 계정, Hostname 조회 사이트를 입력
# pure_xlsx/ 에 순수 Inventory Excel 1개를 넣음 (운영 가이드 2.4)

python3 -m netscout --version
python3 -m netscout pipeline --config ./config/config.test.yaml --env ./config/.env.local --dry-run   # 대상만 확인
# 전체 조회는 대상 확인과 승인 후 실행
```

결과는 `output/YYYYMMDD/run_<대상>_HHMMSS/` 아래에 Interface별(`<Device>__<Interface>/top.xlsx`, `detail/`)과 Application별(`_by_app/<APP>/hostname.xlsx`)로 나옵니다.

Interface 하나만:

```bash
python3 -m netscout pipeline --config ./config/config.test.yaml --env ./config/.env.local --device "DUMMY_DEVICE" --interface "DUMMY_INTERFACE"
```

## 문서

| 문서 | 내용 |
|---|---|
| **[운영 가이드](OPERATIONS_GUIDE.md)** | 설정, pipeline, 결과 확인, 등록, 재실행, 검증 순서, 오류 대응, 단계별 명령(부록) — **운영은 이 문서 기준** |
| [Ubuntu 가이드](README_UBUNTU.md) / [Windows 가이드](README_WINDOWS.md) | 설치와 OS별 준비, 첫 실행 |
| [tools 가이드](tools/README.md) | `tools/` 스크립트를 직접 실행할 때의 옵션과 입출력 |
| [등록 도구](tools/registration/README.md) | 등록 Excel 규칙, 계획 판정, 적용 결과 |
| [v0.87 → v0.92 업그레이드](UPGRADE_GUIDE_V087_TO_V092.md) | 기존 v0.87 설치에서 옮겨올 때 |
| [v0.92 릴리스 노트](RELEASE_NOTES_V0_92.md) | 바뀐 점 |
| [의존성](DEPENDENCIES.md) | 패키지 버전과 SQL*Plus |

## 폴더 구성

```text
netscout.py              # python -m netscout 진입점
V8/                      # CLI (v8_cli.py), 조회 핵심 로직 (v8_core.py), pipeline.py
src/netscout_automation/ # 설정·인증·API 클라이언트·응답 파서
tools/                   # 후보 추출, Hostname 조회, Inventory 비교/필터 (CLI가 내부에서 사용)
tools/registration/      # Application 등록 도구 (독립 실행)
config/                  # 로컬 설정과 oracle.example.yaml
pure_xlsx/               # 순수 Inventory Excel (Git 제외)
oracle/, validation_runs/ # Oracle 목록과 승인본
output/, results/        # 실행 결과 (Git 제외)
tests/                   # 자동 테스트 (네트워크 호출 없음)
vendor/                  # 폐쇄망용 Python 패키지 (설치된 패키지가 있으면 그쪽을 우선 사용)
```

## 보안

- `config/.env.local`, `config/config.test.yaml`, `config/hostname_lookup.yaml`, `pure_xlsx/`, `output/`, `results/`는 Git·메일·문서에 넣지 않습니다.
- 비밀번호, token, cookie는 로그와 Excel에 남기지 않습니다.
- 운영 서버 호출 전에는 승인을 받고, `--dry-run`과 계획 확인부터 실행합니다.
