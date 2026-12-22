# netscout-auto v0.92

## 추가

- 사이트에서 못 찾은 IP를 로컬 장비 목록과 대조해 Hostname과 Site=NCA를 기록합니다.
- 목록 추출 전용 설정: `config/oracle.example.yaml` → `config/oracle.yaml`, 비밀번호는 `ORACLE_PASSWORD`(환경변수 또는 `config/.env.local`).
- `pipeline` 옵션 `--device-list`로 목록을 지정하고 `--skip-oracle`로 Excel 대조를 생략합니다.

## 현재 작업본의 추가 기능

- `tools/oracle_list.py`로 장비 목록을 저장하고 `make_registration.py --device-list`로 빈 Hostname을 채울 수 있습니다. 검토본은 목록에서 찾은 장비의 출처를 NCA로 표시합니다.
- 기존 앱을 확장할 때 승인 범위 밖의 IP·포트 조합, 이름 중복, 범위가 비어 있는 SBA 확장을 차단합니다. URL IPv6 마스크도 검사합니다. [등록 계획 판정](tools/registration/README.md#5-계획-확인)

## 변경

- 등록 검토·승인 Excel 형식이 Excel XML 2003(`.xml`)입니다. 자세한 내용은 [등록 도구 안내](tools/registration/README.md).
- SBA의 부모가 Application이면, 신규 생성 시 같은 부모를 사용한 기존 SBA가 없을 때 `CONFLICT`로 표시합니다.

## 업그레이드 (v0.91 → v0.92)

- 기존 배치의 `--oracle-config`를 제거합니다. 기본 목록은 `oracle/oracle_device_list.xlsx`입니다. 파일이 없으면 사이트 조회만 진행합니다.
- SQL*Plus는 독립 추출 도구에서만 사용합니다. [운영 가이드 2.6](OPERATIONS_GUIDE.md#26-configoracleyaml-장비-목록-추출)
