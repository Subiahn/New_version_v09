# netscout-auto v0.92 Windows 가이드

Windows PowerShell에서 설치하고 첫 실행까지 하는 방법입니다. 실행 절차 전체는 [운영 가이드](OPERATIONS_GUIDE.md)를 따릅니다. 운영 가이드의 예시는 bash 형식이므로 아래 4장의 변환 규칙을 적용하십시오.

## 1. 설치

Python 3.12 (x64)를 기준으로 합니다.

```powershell
cd D:\path\to\netscout-auto
python --version
python -m pip install -r requirements.txt
```

인터넷이 안 되는 폐쇄망이면 `pip install`을 생략해도 됩니다. 설치된 패키지가 없으면 `vendor\`에 들어 있는 패키지를 자동으로 씁니다. (`vendor\`의 바이너리 확장은 CPython 3.12 x64용입니다.)

## 2. 설정 파일

```powershell
Get-ChildItem .\config -Force -Name
notepad .\config\config.test.yaml       # NETSCOUT 주소, 인증 방식, SSL
notepad .\config\.env.local             # NETSCOUT 계정
notepad .\config\hostname_lookup.yaml   # 사내 Hostname 조회 사이트
```

기존 설정이 있으면 대상 서버만 확인합니다. 파일이 없으면 아래 운영 가이드 예제로 생성합니다. 각 파일에 넣는 값은 [운영 가이드 2장](OPERATIONS_GUIDE.md#2-처음-준비)을 참고하십시오.

## 3. 순수 Inventory 준비

이미 기준 파일이 있으면 5장으로 이동합니다. 최초 생성은 수동 등록 이력이 없는 서버에서만 수행합니다.

```powershell
python -m netscout inventory --config .\config\config.test.yaml --env .\config\.env.local --output-dir .\output --output-file pure_inventory.xlsx
Copy-Item ".\output\$(Get-Date -Format yyyyMMdd)\00_inventory\pure_inventory.xlsx" .\pure_xlsx\pure_inventory.xlsx
```

## 4. 운영 가이드의 bash 예시를 PowerShell로 바꾸는 규칙

| bash | PowerShell |
|---|---|
| `python3` | `python` |
| `./config/...` | `.\config\...` |
| `CONF="--config ... --env ..."` | `$CONF = @("--config", ".\config\config.test.yaml", "--env", ".\config\.env.local")` |
| `$CONF` (명령 안에서) | `@CONF` |
| `DAY=$(date +%Y%m%d)` | `$DAY = Get-Date -Format yyyyMMdd` |
| `read -s NETSCOUT_PASSWORD && export NETSCOUT_PASSWORD` | `$env:NETSCOUT_PASSWORD = Read-Host "NETSCOUT password" -MaskInput` (PowerShell 7.1 이상) |
| 줄 이어쓰기 `\` | 줄 이어쓰기 `` ` `` |

PowerShell은 `$CONF`를 문자열 하나로 넘기기 때문에 배열로 정하고 `@CONF`로 넘겨야 합니다.

## 5. Oracle 연동과 Application 등록 수동 테스트

**기존 로컬 후보로 등록 화면만 확인하려면** `validation_runs/oracle_registration_20261222_154645/registration_review.xml`을 Excel로 엽니다. 이 파일은 실제 관측 IP와 로컬 더미 장비명으로 만든 검토 예시입니다. DB 조회 검증과 장비 쓰기에는 아래 전용 테스트 후보를 사용합니다.

프로젝트 루트에서 같은 PowerShell 창으로 진행합니다. **Oracle 목록 추출 → pipeline에서 사이트 조회 후 Excel 대조 → 검토 XML 생성 → 승인 및 계획 확인** 순서입니다. 이미 등록된 테스트 장비가 있으면 5.2의 데이터 입력은 생략합니다.

### 5.1 환경 확인

```powershell
$CONF = @('--config', '.\config\config.test.yaml', '--env', '.\config\.env.local')
$TestDir = Join-Path 'validation_runs' (Get-Date -Format "'manual_'yyyyMMdd_HHmmss")
New-Item -ItemType Directory -Path $TestDir -ErrorAction Stop
python -m netscout --version
python -m pytest -q -rs tests tools/registration/tests
Get-ChildItem .\pure_xlsx -Filter *.xlsx
Get-Command sqlplus
```

각 Python 명령 직후 `$LASTEXITCODE`가 0인지 확인합니다. 순수 Inventory는 한 개여야 합니다. Windows에서는 POSIX 전용 테스트가 생략됩니다.

### 5.2 Oracle 접속과 더미 행 한 건 준비

현재 테스트 환경의 조회 설정 예시입니다. 프로젝트 루트에서 실행할 때의 경로입니다.

```yaml
user: NETSCOUT_RO
tns_alias: LABDB
tns_admin: ./config
sqlplus: sqlplus
table: NETSCOUT_LAB.DEVICE_INVENTORY
ip_column: USER_IP
device_column: DEVICE_NAME
timeout: 300
```

1. `config\oracle.yaml`의 `tns_admin`이 실제 `tnsnames.ora` 폴더인지 확인합니다. 이 환경은 `LABDB`, 포트 1521, 서비스 `XE`를 사용합니다. 사설망과 외부 접속 주소가 다르면 테스트 DB로 연결되는 HOST를 선택합니다. SQL*Plus에서 사용하는 별칭도 같아야 합니다.
2. 조회용 `NETSCOUT_RO`에는 SELECT만 있습니다. `ORACLE_PASSWORD`에는 조회 계정의 암호를 사용합니다. 더미 행 입력과 정리는 테스트 테이블에 쓰기 권한이 있는 별도 계정으로 수행합니다.
3. 쓰기 권한이 없으면 테이블에 이미 존재하는 테스트 IP와 장비명을 5.3에서 사용하고 INSERT와 DELETE는 생략합니다. 아래 명령은 설정 폴더가 `config`인 경우입니다. SQL*Plus 로그인 화면에서 쓰기 계정명 뒤에 `@LABDB`를 붙이고 암호는 프롬프트에서 입력합니다.

```powershell
$env:TNS_ADMIN = (Resolve-Path .\config).Path
sqlplus -L /nolog
```

SQL*Plus에서 `CONNECT 계정명@LABDB`의 계정명을 바꿔 접속합니다. 전용 세션에서 DB와 테이블 구조부터 확인합니다.

```sql
SHOW USER
SELECT SYS_CONTEXT('USERENV','SERVICE_NAME') FROM dual;
DESC NETSCOUT_LAB.DEVICE_INVENTORY
SELECT USER_IP, DEVICE_NAME FROM NETSCOUT_LAB.DEVICE_INVENTORY
WHERE USER_IP = '192.0.2.71' OR DEVICE_NAME = 'LAB-REG-071';
```

예시는 문서용 주소입니다. 기존 행이 있으면 다른 테스트 값을 선택합니다. 다른 필수 열에 기본값이 없으면 담당자가 정한 값을 INSERT에 추가합니다. 아래 SQL은 문자형 IP와 장비명 두 열로 입력 가능한 경우에 사용합니다.

```sql
INSERT INTO NETSCOUT_LAB.DEVICE_INVENTORY (USER_IP, DEVICE_NAME)
SELECT '192.0.2.71', 'LAB-REG-071' FROM dual
WHERE NOT EXISTS (
  SELECT 1 FROM NETSCOUT_LAB.DEVICE_INVENTORY
  WHERE USER_IP = '192.0.2.71' OR DEVICE_NAME = 'LAB-REG-071'
);
```

정확히 한 행을 추가했을 때만 `COMMIT;` 후 `EXIT`합니다. 오류나 예상 밖 결과면 `ROLLBACK;` 후 원인을 확인합니다. 기존 행을 재사용했다면 정리 단계에서 삭제 대상에서 제외합니다.

### 5.3 Oracle 목록 추출 후 파이프라인 실행

PowerShell로 돌아와 아래를 실행합니다. 기본 목록 파일을 덮어쓰므로 이전 목록을 보관하려면 먼저 복사합니다.

```powershell
$List = '.\oracle\oracle_device_list.xlsx'
python .\tools\oracle_list.py --config .\config\oracle.yaml --output $List
```

Excel에서 `IP=192.0.2.71`, `DEVICE_NAME=LAB-REG-071`을 확인하고 닫습니다. 없으면 연결한 DB·서비스, 테이블, COMMIT 여부를 확인합니다.

**대상 확인과 트래픽 수집** — 기본 경로의 목록은 자동으로 읽습니다. 다른 파일을 쓰려면 pipeline에 `--device-list 파일경로`를 추가합니다. `--skip-hostname`을 붙이면 다음 단계에 필요한 hostname.xlsx가 생성되지 않습니다.

```powershell
python -m netscout pipeline @CONF --dry-run
```

전체 대상 확인은 `run_DRYRUN_ALL_153000`, 실제 수집은 `run_ALL_153000` 또는 `run_nG1vstream635_if3_153000`처럼 표시됩니다. 출력된 run_root의 targets.yaml에서 장비와 인터페이스를 확인합니다. 아래 예시는 if3입니다.

```powershell
python -m netscout pipeline @CONF --device nG1vstream635 --interface if3 --duration LAST_HOUR
$Run = Read-Host '방금 완료된 실제 수집 run_root 경로를 따옴표 없이 입력'
Get-Content (Join-Path $Run 'run_summary.txt') -Tail 1
Get-Content (Join-Path $Run 'pipeline_summary.yaml')
```

`interfaces=1`, `top_ok=1`, `detail_failed=0`, `detail_ok = top_rows - excluded_manual`, `failures: []`를 확인합니다. hostname_found는 사이트와 Excel 매칭을 합친 결과입니다. 요약의 oracle 아래 asked/found와 hostname.xlsx의 Site=NCA를 확인합니다.

**저장한 목록으로 검토 XML 생성**

```powershell
$Review = Join-Path $TestDir 'review.xml'
$Approved = Join-Path $TestDir 'approved.xml'
python .\tools\registration\make_registration.py --run-dir $Run --output $Review
```

Registration 시트에서 `Hostname Source=NCA`와 장비명을 확인합니다. 사이트가 이미 찾은 이름은 우선 사용합니다. 목록에만 있는 IP는 후보에 추가되지 않습니다. 더미 IP가 실제 트래픽에 없다면 아래 고정 입력으로 테스트하거나, 이전 실행에서 관측된 테스트용 IP로 5.2를 진행하고 목록을 다시 추출합니다. 목록 갱신 후 기존 hostname.xlsx의 빈 칸만 보완할 때는 make_registration.py에 `--device-list $List`를 추가하고 새 출력 이름을 사용합니다.

#### 선택 실습 · 트래픽에 없는 더미 IP로 Excel 대조 검증

5.3에서 추출한 기본 목록을 사용합니다. 실행하면 5.4에서 사용할 $Review가 review_sample.xml로 바뀝니다.

```powershell
$Candidate = Join-Path $TestDir 'candidate.yaml'
$Lookup = Join-Path $TestDir 'hostname.xlsx'
$Review = Join-Path $TestDir 'review_sample.xml'
$Approved = Join-Path $TestDir 'approved.xml'
@'
unique_ip_ports:
  - ip: "192.0.2.71"
    port: 18443
    applications: ["HTTPS"]
'@ | Set-Content -Encoding utf8 $Candidate
python -m netscout hostname-lookup --input $Candidate --config .\config\hostname_lookup.yaml --output $Lookup
python .\tools\registration\make_registration.py --input $Lookup --output $Review
```

`hostname-lookup`은 기본 장비 목록을 읽습니다. 사이트에서 이미 찾은 IP는 Excel 대조 대상에서 빠집니다. 사이트 미매칭 IP 한 건이면 다음 결과를 기대합니다.

| 확인 위치 | 기대값 |
|---|---|
| hostname.xlsx | Found=True, Hostname=LAB-REG-071, Site=NCA |
| review_sample.xml → Registration | IP와 포트가 입력과 일치, Hostname Source=NCA, Register=N |
| Review 및 Error | 사이트 연결 오류나 복수 장비명이 있으면 원인 확인 |

빈 XML이나 `written=0`이면 후보의 IP와 Hostname을 확인합니다. 단일 파일을 별도 폴더에서 변환하면 Inventory 기반 부모 목록·관측 이름이 비어 있을 수 있습니다.

### 5.4 승인본 작성과 GET 계획

`$Review`를 Excel에서 열고 아래 한 행만 편집합니다. 실제 수집본은 테스트용으로 관리하는 서버의 관측 IP·포트와 확인한 프로토콜을 사용합니다. 아래 값은 고정 입력 실습 예시입니다.

| Register | ApplicationName | RegistrationType | ParentApplication | Protocol | IP | Port |
|---|---|---|---|---|---|---|
| Y | LAB_REG_071 | SBA | TCP | TCP | 192.0.2.71 | 18443 |

다른 행은 N으로 두고 **XML 스프레드시트 2003** 형식으로 같은 폴더에 `approved.xml`을 저장합니다. 승인 대상은 Register=Y인 행입니다. 장비명과 ApplicationName은 별개입니다.

```powershell
python .\tools\registration\netscout_sync.py --input $Approved @CONF
```

출력된 `results\sync_*\plan.json`에 LAB_REG_071 한 건이 CREATE인지 확인합니다. 항목이 없으면 승인본 경로와 Y를 확인합니다. CONFLICT는 종료 코드 0인 계획에도 존재할 수 있습니다. 기존 이름과 겹쳐 MATCHED 또는 ADD가 나오면 신규 테스트용 이름과 IP를 다시 확인합니다.

### 5.5 승인된 테스트 서버에 적용

등록 권한이 있는 계정과 대상 서버를 확인합니다. 적용 시점에 계획을 다시 계산하므로 예상한 CREATE 한 건일 때만 `SYNC`를 입력합니다.

```powershell
python .\tools\registration\netscout_sync.py --input $Approved @CONF --apply
```

적용 폴더의 `results.json`에서 VERIFIED를 확인한 뒤 5.4의 GET 명령을 다시 실행합니다. MATCHED 한 건과 변경 대상 0건이면 통과입니다. FAILED 또는 WRITTEN_NOT_VERIFIED이면 먼저 장비와 GET 결과를 대조합니다. 앞서 반영한 항목은 유지됩니다.

### 5.6 충돌 테스트와 정리

- 위 앱이 존재할 때 승인본 복사본에서 이름을 유지하고 IP만 192.0.2.72로 바꾸면 ADD_IP, 원래 IP에 포트만 18444로 바꾸면 ADD_PORT를 기대합니다. 각 복사본은 최초 승인본에서 시작합니다.
- IP와 포트를 동시에 192.0.2.72와 18444로 바꾸면 미승인 조합 때문에 CONFLICT입니다. 이름만 변경하고 원래 IP·포트를 유지해도 CONFLICT입니다. **이 네 건은 GET 계획만 확인**합니다. 다른 앱과 주소·포트가 겹치면 그 충돌이 먼저 표시될 수 있습니다.
- NETSCOUT 화면에서 이번에 생성한 LAB_REG_071만 확인해 정리합니다. 삭제 후 5.4의 계획이 다시 CREATE인지 확인합니다.
- 이번에 직접 삽입한 Oracle 행만 쓰기 계정의 전용 세션에서 정리합니다. 실제 사용한 값으로 아래 두 조건을 모두 맞춥니다.

```sql
DELETE FROM NETSCOUT_LAB.DEVICE_INVENTORY
WHERE USER_IP = '192.0.2.71' AND DEVICE_NAME = 'LAB-REG-071';
```

한 행이면 `COMMIT;`, 그 외에는 `ROLLBACK;`을 실행합니다. 5.2의 SELECT로 제거를 확인합니다. 저장한 Excel 목록에는 추출 당시 값이 남으므로 이후 테스트는 새 목록을 사용합니다.

## 6. Windows에서 자주 나는 오류

| 증상 | 조치 |
|---|---|
| `No module named netscout` | `netscout.py`가 있는 폴더에서 실행 |
| `Config file not found` | `.\config\...` 경로 확인 |
| `Permission denied` / 파일 저장 실패 | 결과 Excel이 열려 있으면 닫고 다시 실행 |
| 인자 오류 (`unrecognized arguments`) | `$CONF` 대신 배열 + `@CONF` 사용 |
| 계정 확인 | `Get-Content .\config\.env.local \| Select-String '^NETSCOUT_USERNAME='` (비밀번호 줄은 출력하지 않음) |
| 포트 연결 확인 | `Test-NetConnection NETSCOUT_HOST -Port 8443` |

그 밖의 오류는 [운영 가이드 8장](OPERATIONS_GUIDE.md#8-오류-대응)을 참고하십시오.
