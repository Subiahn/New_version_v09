# NETSCOUT 자동화 목표와 전체 실행 흐름

## 목표

인터페이스별 상위 Application의 트래픽에서 IP·포트 후보를 찾고, Hostname과 장비명을 보완해 사람이 검토할 등록 후보를 만든다. 장비 설정은 승인한 행에 대해 등록 계획을 확인하고 적용한다.

- Oracle 장비 목록은 별도 실행으로 Excel에 저장한다. 파이프라인은 사이트에서 찾지 못한 IP를 저장된 목록과 대조한다.
- 순수 Inventory를 기준으로 수동 등록 앱을 판별하고 상세 조회에서 제외한다.
- 실행 폴더 이름에는 조회 대상과 시작 시각을 남겨 반복 실행을 구분한다.

## 전체 실행

아래 명령은 `netscout.py`가 있는 폴더에서 PowerShell로 실행한다. 설정과 기준 Inventory 준비는 [운영 가이드 2장](OPERATIONS_GUIDE.md#2-처음-준비)을 참고한다.

### 1. Oracle 장비 목록 추출

```powershell
python .\tools\oracle_list.py
```

`config/oracle.yaml`과 SQL*Plus를 사용해 IP와 DEVICE_NAME을 `oracle/oracle_device_list.xlsx`에 저장한다. 같은 경로에 다시 실행하면 목록을 덮어쓴다. 최신 목록이 있으면 재사용한다. Oracle DB 접속은 이 추출 단계에서만 일어난다.

### 2. 대상 확인과 파이프라인 실행

```powershell
$Config = '.\config\config.test.yaml'
python -m netscout pipeline --config $Config --dry-run
python -m netscout pipeline --config $Config --device nG1vstream635 --interface if3 --duration LAST_HOUR
```

대상 확인 결과의 `targets.yaml`에서 실제 장비명과 인터페이스를 확인하고 두 번째 명령의 값을 맞춘다. 파이프라인은 Inventory → Top N → 상세 조회 → IP·포트 후보 → Hostname 순서로 실행한다. 사이트에서 이름을 찾으면 그 결과를 사용한다. 사이트에서 찾지 못한 IP가 Oracle Excel에 있으면 `hostname.xlsx`에 장비명과 `Site=NCA`를 기록한다. 목록에만 있는 IP는 새 트래픽 후보로 생기지 않는다.

결과는 `output/YYYYMMDD/` 아래에 저장한다.

| 실행 범위 | 폴더 이름 예시 |
|---|---|
| 단일 인터페이스 | `run_nG1vstream635_if3_153000` |
| 전체 인터페이스 | `run_ALL_153000` |
| 전체 대상 확인 | `run_DRYRUN_ALL_153000` |

같은 초에 동일한 이름이 생기면 `_02`부터 순번이 붙는다. `pipeline_summary.yaml`의 `failures`, `hostname.oracle.asked/found`, 앱별 `_by_app/<APP>/hostname.xlsx`를 확인한다. `asked/found`는 Excel 대조 대상과 매칭된 고유 IP 수다.

### 3. 등록 검토 XML 생성과 승인

```powershell
$Run = Read-Host '실제 수집 로그의 run_root 경로 입력'
python .\tools\registration\make_registration.py --run-dir $Run
```

검토 XML의 `Registration` 시트에서 IP·포트와 Hostname 출처를 확인한다. 등록할 행에 `Register=Y`, `ApplicationName`, `RegistrationType`, `ParentApplication`을 입력하고 유형별 필수 항목을 채운다. 서버 IP와 포트로 분류하는 테스트 한 건에는 `SBA`와 실제 전송 프로토콜에 맞는 부모를 사용한다. 승인본은 `validation_runs/approved.xml`처럼 별도 이름의 **XML 스프레드시트 2003** 형식으로 저장한다.

### 4. 등록 계획 확인과 적용

```powershell
$Approved = '.\validation_runs\approved.xml'
python .\tools\registration\netscout_sync.py --input $Approved --config $Config
```

`results/sync_*/plan.json`에서 `CREATE`(신규), `ADD_IP`·`ADD_PORT`(확장), `MATCHED`(기존 설정에 포함), `CONFLICT`(충돌)를 확인한다. 계획 명령은 GET 조회만 사용한다. 계획의 종료 코드와 함께 각 행의 판정도 확인한다. 기존 설정을 확장할 때 승인되지 않은 IP·포트 조합이 생기면 `CONFLICT`가 된다.

승인된 테스트 서버에서 계획이 예상과 일치하면 아래 명령으로 계획을 다시 계산한다. 출력된 계획을 확인한 뒤 `SYNC`를 입력한다.

```powershell
python .\tools\registration\netscout_sync.py --input $Approved --config $Config --apply
```

`results.json`에서 `VERIFIED`를 확인하고, 같은 승인본으로 계획을 다시 실행해 `MATCHED`를 확인한다. `WRITTEN_NOT_VERIFIED`는 쓰기 후 재조회 검증이 실패한 상태이므로 먼저 장비의 현재 설정을 확인한다. 중간에 실패하면 이후 항목은 `NOT_ATTEMPTED`로 남고 먼저 적용한 항목은 유지된다.

## 주요 옵션

### Oracle 목록 추출

| 옵션 | 기본 동작 |
|---|---|
| `--config` | `config/oracle.yaml` 사용 |
| `--output` | `oracle/oracle_device_list.xlsx`에 저장 |

### 파이프라인

| 옵션 | 동작 |
|---|---|
| `--config`, `--env` | NETSCOUT 설정과 계정 파일 지정. `--config`는 필수 |
| `--device` + `--interface` | 한 인터페이스 지정. 둘 다 생략하면 전체 |
| `--dry-run` | Inventory, 대상 목록, 수동 등록 목록을 생성. Top·상세·Hostname 단계 생략 |
| `--duration` | 조회 기간. 기본 `LAST_7_DAYS`, 짧은 시험 예시는 `LAST_HOUR` |
| `--top-n`, `--detail-top-n`, `--limit` | 인터페이스별 Top 수 기본 50, 상세 대상 수 기본 0(전부), 상세 조회 행 수 기본 1000 |
| `--pure-inventory`, `--skip-manual-filter` | 기준 Inventory 지정 또는 수동 등록 앱 제외를 생략. 기준 파일 기본 위치는 `pure_xlsx/` |
| `--hostname-config` | 사이트 설정 변경. 기본 `config/hostname_lookup.yaml` |
| `--device-list` | 대조할 장비 목록 Excel 지정. 기본 목록 파일이 없으면 사이트 결과만 사용 |
| `--skip-oracle` | 장비 목록 Excel 대조를 생략하고 사이트 결과를 사용 |
| `--skip-hostname` | 후보까지 생성하고 Hostname 단계 전체를 생략. 이번 실행의 `hostname.xlsx`도 생략 |
| `--output-dir`, `--dedup-ip` | 결과 루트 변경 또는 상세 Excel에 IP 중복 제거 시트 추가 |

### 등록 도구

| 명령 | 옵션 |
|---|---|
| `make_registration.py` | `--run-dir`(실행 폴더 전체) 또는 `--input`(Hostname 파일 하나), `--output`(XML 경로), `--sheet`(입력 시트), `--protocol`(전체 후보가 같은 TCP 또는 UDP일 때). `--device-list`는 기존 Hostname 파일을 다시 읽으면서 빈 이름을 목록으로 보완할 때 사용 |
| `netscout_sync.py` | `--input` 승인본 필수. `--config`와 `--env`로 서버·계정 설정 지정. 필요하면 `--base-url`, `--username`, `--ca-file`로 재지정. `--apply`는 실제 적용 경로를 켜며 `SYNC` 입력이 필요 |

## 검증 현황

로컬에서는 Oracle Excel 대조, 등록 검토 XML 생성, 충돌 판정, 모의 API에서 신규 등록·IP 추가·재조회까지 확인했다. 실제 장비는 이전 if3 실행의 트래픽 상세 조회까지 확인했다. 최신 코드로 장비에 등록하고 `VERIFIED`와 `MATCHED`를 확인하는 절차는 [Windows 수동 테스트 가이드 5장](README_WINDOWS.md#5-oracle-연동과-application-등록-수동-테스트)에 있다.

공개 저장소에는 예시 설정과 코드만 올린다. 계정 파일, 실제 서버 설정, Oracle 추출 Excel, 기준 Inventory, 승인본과 실행 결과는 로컬에서 관리한다.
