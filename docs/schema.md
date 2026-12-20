# 필드 정의서 (스키마) — 초안 v0.1

- 대상: 연습용 거래신청서 공통필수정보 영역 (샘플 19장)
- 근거: [docs/scenarios.md](scenarios.md) "필수·선택 항목" 표, [docs/requirements.md](requirements.md) R1~R10, 결정 이슈 #3 (시안 B 축소형 기준 초안)
- 필수·선택·조건부 구분은 실제 은행 기준이 아니라 프로젝트 가정이다 (A3).
- "(사용자 작성)" 칸은 사용자가 정한다.

## 1. 필드 정의표

| field | 칸 이름 | 구분 | 조건부 그룹 | 값 형식 | 중요도(R2) | 비고 |
|---|---|---|---|---|---|---|
| write_date | 작성일 | required | – | raw+normalized | 상 | normalized는 `YYYY-MM-DD` |
| name | 성명 | required | – | value | 상 | 영문 성명만 적은 경우(S15)도 누락 아님 |
| name_en | 영문명 | optional | – | raw+normalized | 하 | normalized는 4.3 (여권 표기) |
| seal_top | 인(서명) – 상단 | required | – | value | 상 | value 구조는 4.4 |
| birth_date | 생년월일(주민번호 앞 6자리) | required | – | raw+normalized | 상 | normalized는 4.6 (`YYYY-MM-DD` 하나만). 앞 6자리 밖 정보(주민번호 뒷자리)는 raw에도 남기지 않음 (S06) |
| addr_home | 주소 – 자택 | conditional | addr | raw+normalized | 중 | normalized는 4.1 (R7) |
| addr_work | 주소 – 직장 | conditional | addr | raw+normalized | 중 | normalized는 4.1 (`workplace` 포함, 직장 주소에만 있음) |
| tel_home | 자택 전화 | conditional | tel | raw+normalized | 중 | normalized는 4.2 |
| tel_work | 직장 전화 | conditional | tel | raw+normalized | 중 | tel_home과 같음 |
| mobile | 휴대폰 | conditional | tel | raw+normalized | 중 | tel_home과 같음 |
| email | 이메일 | optional | – | value | 하 | |
| job | 직업군 | required | – | value | 하 | value는 코드 목록 (2.1). 표시는 `marks` (4.5) |
| sms_consent | 문자(SMS) 수신 | required | – | value | 중 | value는 수신/거절. 표시는 `marks` (4.5, R5) |
| mail_to | 우편물 수령지 | optional | – | value | 하 | value는 코드 `home`/`work`/`none` (2.2). 표시는 `marks` (4.5) |
| applicant_name | 신청인 성명 – 하단 | required | – | value | 상 | 2절 참고 (상단 성명과의 일치는 검증 규칙) |
| seal_bottom | 인/서명 – 하단 | required | – | value | 상 | value 구조는 4.4 |
| bank_area | 은행 확인란(담당·결재) | forbidden | – | – | – | 범위 밖, 라벨하지 않음, 한계로 기록 (`FORBIDDEN_AREA`). 범위를 넓히면 `doc_memo`로 담는다 (사용자 결정, 2026-12-20) |

### 값 형식 기준
- 적힌 형식과 저장 형식이 달라지는 필드만 `raw+normalized`로 둔다 (8개): write_date(`2026년 12월 20일` → `2026-12-20`), name_en, birth_date, addr_home, addr_work, tel_home, tel_work, mobile.
- 나머지 필드는 `value` 하나다.

### 중요도 등급 (사용자 결정, 2026-12-20)
- 3단계: 상 / 중 / 하. 출발점은 R2(가정 고객의 발화)이고, 최종 등급은 사용자가 정했다.
- 상: write_date, name, seal_top, birth_date, applicant_name, seal_bottom
- 중: addr_home, addr_work, tel_home, tel_work, mobile, sms_consent
- 하: name_en, email, job, mail_to

### 조건부 그룹
- `addr`: addr_home, addr_work 중 하나 이상 채워져야 한다.
- `tel`: tel_home, tel_work, mobile 중 하나 이상 채워져야 한다.

## 2. 표에서 분리한 규칙

### 2.1 직업군(job): 서식 규칙과 라벨 형식이 다르다
- 서식 규칙: 하나만 체크한다. 기타는 괄호에 직접 적는다.
- 라벨 형식: `value`는 **코드 목록**이다. 종이에 두 칸 이상 체크되어 있으면(S09) 모두 목록에 넣고 `MULTI_CHECK` 메모를 단다.
- 코드 (샘플 19장에서 확인된 선택지 기준. 서식 전체 선택지는 확인 필요):

  | 코드 | 서식 표기 |
  |---|---|
  | `salaried` | 급여소득자 |
  | `self_employed` | 자영업자 |
  | `pensioner` | 연금소득자 |
  | `student` | 학생 |
  | `homemaker` | 주부 |
  | `professional` | 전문직 |
  | `other` | 기타 |
- 기타의 괄호 내용은 `value`와 같은 높이의 `detail`에 적는다. `other`가 없으면 `detail`은 `null`이다.
  - 예 (S16): `{"value": ["other"], "detail": "프리랜서 디자이너"}`
  - 예 (S09): `{"value": ["salaried", "self_employed"], "detail": null}` + `MULTI_CHECK`
- 아무것도 체크하지 않았으면 `value`는 `[]`이고 status는 `missing_required`다.
- 기타에 체크했지만 괄호가 비었으면 `detail`은 `null`이다. 이것을 누락으로 볼지는 가이드에서 정한다 (#5).

### 2.2 우편물 수령지(mail_to): 코드로 저장하고 기본값은 넣지 않는다
- `value`는 코드 하나: `home`(자택) / `work`(직장) / `none`(표시 없음).
- "비우면 자택으로 보낸다"는 업무 규칙이다. 라벨에는 종이에 적힌 것만 남긴다. 표시가 없으면 `none`이고 status는 `empty_optional`이다. 추론값 `home`을 넣지 않는다 (S02).

### 2.3 신청인 성명 = 상단 성명은 검증 규칙이다
- applicant_name은 하단에 적힌 그대로 라벨링한다.
- "상단 성명(name)과 같아야 한다"는 라벨이 아니라 라벨링 후 검증 단계의 규칙이다. 다르면 검수 대상으로 넘긴다.

## 3. 상태값(status) 규칙

필드마다 값과 별도로 `status`를 하나 기록한다. 판정 순서: ① 무언가 적혀 있는데 두 가지 이상으로 읽히거나 판단이 갈리면 `ambiguous` → ② 아니면 아래 표.

| 구분 | 채워짐 | 비어 있음 |
|---|---|---|
| required | `filled` | `missing_required` |
| optional | `filled` | `empty_optional` |
| conditional (그룹 중 하나 이상 채워짐) | `filled` | `empty_optional` |
| conditional (그룹 전부 비어 있음) | – | `missing_required` (그룹의 모든 칸) |
| forbidden | 기록 안 함 | 기록 안 함 |

- `empty_optional` 제한은 항상 필수인 필드(required)와 조건부 필수 필드(conditional)를 구분해 적용한다. required는 비어 있으면 항상 `missing_required`이고 `empty_optional`이 될 수 없다. conditional은 그룹 기준으로만 판정한다.

- `ambiguous`는 적혀 있는 칸에만 쓴다. 비어 있는 칸은 `ambiguous`가 될 수 없다.
- 정정한 칸(S06, S08)은 최종값을 기준으로 판정한다. 최종값이 남아 있으면 `filled`, 지운 값만 있고 최종값이 없으면 빈칸과 같다.
- 메모 코드(`MISSING_REQUIRED`, `CORRECTED`, `SIGN_POSITION` 등)는 status와 별도로 `memo` 목록에 남긴다.
- 문서 전체에 해당하는 메모(예: `SCAN_ARTIFACT`)는 문서 단위 `doc_memo` 목록에 남긴다. 필드 `memo`와 `doc_memo`는 함께 쓸 수 있다.
- 그룹 전부가 비었을 때 메모를 칸마다 달지, 문서 단위로 한 번 달지는 가이드에서 정한다 (S07).
- `ambiguous`일 때 저장할 값 (사용자 결정, 2026-12-20): 작성 의도로 읽은 값을 value(또는 raw·normalized)에 적고 status를 `ambiguous`로 둔다. 읽은 값 외의 후보는 필드의 `candidates` 목록에 적는다 (가이드 G3). `ambiguous`가 아닌 칸의 `candidates`는 `[]`이다. `ambiguous`인 칸의 `candidates: []`는 판독은 불확실하지만 특정할 수 있는 후보가 없다는 뜻이다 (예: 인쇄 문구와 손글씨가 겹쳐 다른 후보를 적을 수 없는 경우).
  - 판단 기준: 읽은 값과 다른 후보를 함께 남겨야 가이드의 모호 사례 근거가 된다. 추측이 점수에 섞이는 문제는 평가할 때 ambiguous 칸을 빼서 막는다.
  - 평가에서는 **정답 라벨의** status가 `ambiguous`인 칸을 채점 대상에서 제외한다. 제외한 칸 수와 비율을 함께 보고한다.
  - 제외 기준의 판단 기준(사용자, 2026-12-20): 제외 여부는 모델이 아니라 사람이 정한 정답에서 나와야 점수를 비교할 수 있다. 제외한 칸 수는 함께 보고해 점수가 부풀려지지 않게 한다.

### 3.1 빈칸의 저장 구조
status가 `empty_optional` 또는 `missing_required`인 칸은 다음처럼 저장한다.

| 값 형식 | 빈칸일 때 |
|---|---|
| raw+normalized | `raw: null`, `normalized: null` |
| value (일반) | `value: null` |
| job | `value: []`, `detail: null` |
| mail_to | `value: "none"` |
| 체크 표시 필드의 `marks` | 종이에 표시가 하나도 없을 때만 `[]` |
| 서명·도장 | `{"present": false, "kind": null, "position": null}` (객체는 항상 기록) |
| `candidates` | `[]` |

- 취소 표시만 남아 최종 선택이 없는 칸은 status와 `value`는 빈칸으로 저장하고, `marks`에는 취소 표시를 그대로 남긴다 (4.5).

## 4. 세부 규칙 (사용자 결정, 2026-12-20)

### 4.1 주소 정규화 (addr_home, addr_work)
- `normalized`는 `base`(기본주소)와 `detail`(상세주소)로 나눈다. addr_work는 `workplace`(직장 이름)를 더 둔다.
- `base`: 시·도 ~ 도로명 + 건물번호. **시·도 이름만 정식 명칭으로 바꾸고**, 시·군·구·도로명·건물번호는 적힌 그대로 둔다.
  - 예: 서울시 → 서울특별시, 강원도 → 강원특별자치도
  - 샘플의 도로명은 가상(연습로, 가상길 등)이라 도로명주소 검색으로 확인할 수 없으므로, 검색이 아니라 이 글자 규칙을 따른다.
- `detail`: 동·호수·층 등 건물번호 뒤의 내용. 적힌 그대로 둔다.
- 칸 안에서 여러 줄로 적힌 주소는 `raw`에서 줄 사이를 공백 한 칸으로 이어 한 줄로 쓴다 (S03, S15).
- 예 (S17): raw `강원도 춘천시 연습로 70` → base `강원특별자치도 춘천시 연습로 70`, detail `null`
- 예 (S06): raw `서울시 송파구 가상로 88, 1502호` → base `서울특별시 송파구 가상로 88`, detail `1502호`
- `workplace` (addr_work만): 직장 주소 칸에 함께 적힌 회사·부서 이름. 주소(base·detail)와 섞지 않고 따로 둔다. 적힌 그대로 둔다.
  - 예 (S17): raw `가상건설(주) 현장사무소, 강원도 춘천시 가상길 3` → base `강원특별자치도 춘천시 가상길 3`, detail `null`, workplace `가상건설(주) 현장사무소`
  - 판단 기준(사용자, 2026-12-20): 서식 의도와 맞고, 의미가 섞이지 않음
  - 버린 안: 회사 이름을 raw에만 남김(정규화 값에서 정보가 사라짐), detail에 넣음(상세주소와 의미가 섞임)

### 4.2 전화 정규화 (tel_home, tel_work, mobile)
- `normalized`: 하이픈으로 구분한다. `지역번호(또는 010)-국번-번호`
- 예: `02-0123-4567`, `010-0312-4821`
- raw는 적힌 그대로(하이픈 유무 포함) 둔다.

### 4.3 영문명 정규화 (name_en): 여권 표기
- `normalized`: 성 먼저, 모두 대문자, 성과 이름 음절마다 공백 한 칸.
- 예: S11 `SHIN Dong Hyun` → `SHIN DONG HYUN`, S13 `Minseo Hwangbo` → `HWANGBO MIN SEO`
- 복성(황보 등)은 한 단어로 둔다.

### 4.4 서명·도장 (seal_top, seal_bottom)
| 칸 | 값 |
|---|---|
| `present` | `true` / `false` |
| `kind` | `sign`(서명) / `seal`(도장) / `unknown`(판별 불가). present가 false면 `null` |
| `position` | `in_box`(네모 칸 안) / `on_label`("(인/서명)" 글자 위) / `other`(그 밖). present가 false면 `null` |
- 위치가 칸 밖이어도 present는 `true`이고, 인정 여부는 라벨이 정하지 않는다 (R6). `SIGN_POSITION` 메모를 단다.

### 4.5 체크 표시 (sms_consent, job, mail_to)
- `value`: 최종 선택 (sms_consent는 수신/거절, mail_to는 코드 하나, job은 코드 목록)
- `marks`: 종이에 있는 표시 전부를 목록으로 남긴다.
  ```json
  [{"option": "수신", "mark": "x", "cancelled": true,  "in_box": true},
   {"option": "거절", "mark": "check", "cancelled": false, "in_box": true}]
  ```
  - `mark`: `check` / `circle` / `x` / `other`
  - `cancelled`: 취소 표시로 보이면 `true`
  - `in_box`: 표시가 칸 안에 있으면 `true`
- `marks[].option`은 `value`와 같은 표기를 쓴다 (job·mail_to는 코드).
- 직업군 기타: `{"value": ["other"], "detail": "프리랜서 디자이너"}` (S16, 2.1)

### 4.6 생년월일 (birth_date)
- `normalized`: `YYYY-MM-DD` 하나만 쓴다. `930714` 같은 6자리 형식은 normalized로 쓰지 않는다.
- `raw`: 적힌 그대로 둔다 (예: `93.7.14`, `15/08/95`). 단, 앞 6자리 밖 정보는 남기지 않는다 (S06 raw `960221`).
- 두 자리 연도와 날짜 순서의 해석 기준은 가이드에서 정한다.

## 5. 라벨 파일 형식 (결정 D2, #4)

- 좌표(bounding box)는 라벨하지 않는다. 칸 위치는 D4(#9)에서 서식 템플릿 영역으로 한 번만 정의한다.
- 문서 1장당 JSON 파일 1개, 파일 이름은 문서 ID와 같다: `form_001.json` ↔ `data/images/form_001.png`
- 저장 위치

  | 폴더 | 내용 |
  |---|---|
  | `data/labels/` | 1차 사람 라벨 |
  | `data/labels_round2/` | 검수 완료 라벨 (정답) |
  | `data/labels_ai/run_NNN/` | AI 라벨. 모델·프롬프트를 바꿀 때마다 회차 폴더를 새로 만들고 기존 결과는 덮어쓰지 않는다 |

- 형식 검사: [docs/schema.json](schema.json) (JSON Schema)
- 파일 구조

  ```json
  {
    "doc_id": "form_001",
    "image": "data/images/form_001.png",
    "schema_version": "v0.1",
    "guide_version": "v1.0",
    "labeler": "human_01",
    "labeled_at": "2026-12-20T16:30:00+09:00",
    "fields": {
      "write_date": {"status": "filled", "raw": "2026년 12월 20일", "normalized": "2026-12-20", "memo": [], "candidates": []},
      "seal_bottom": {"status": "filled", "value": {"present": true, "kind": "sign", "position": "on_label"}, "memo": ["SIGN_POSITION"], "candidates": []}
    },
    "doc_memo": []
  }
  ```
  - `fields`에는 1절의 필드 16개를 모두 넣는다 (은행 확인란 제외). 빈칸도 3.1 구조로 기록한다.
  - `labeler`는 작업자를 구분하는 ID (`human_01`, AI는 `ai_<모델>` 등), `labeled_at`은 시각과 시간대를 포함한 ISO 8601.

### 5.1 메모 코드 목록
`memo`와 `doc_memo`에는 아래 코드만 쓴다. 이 목록과 [docs/schema.json](schema.json)의 코드 목록은 항상 같아야 한다 (테스트로 확인).

| 코드 | 뜻 | 출처 |
|---|---|---|
| `MISSING_REQUIRED` | 필수 칸이 비었음 | scenarios.md |
| `FORMAT_MIXED` | 형식이 기준과 다름 | scenarios.md |
| `PII_EXTRA` | 칸이 요구하지 않은 민감정보 기재 | scenarios.md |
| `CORRECTED` | 정정한 값을 정답으로 씀 | scenarios.md |
| `MULTI_CHECK` | 단일 선택 칸에 여러 표시 | scenarios.md |
| `PLACEHOLDER_OVERLAP` | 인쇄 안내 문구와 손글씨가 겹침 | scenarios.md |
| `WRONG_FIELD` | 값이 엉뚱한 칸에 적힘 | scenarios.md |
| `TYPO_SUSPECTED` | 오타로 보이지만 그대로 기록 | scenarios.md |
| `OUT_OF_BOX` | 글씨가 칸 밖으로 넘침 | scenarios.md |
| `MARK_VARIANT` | 체크 대신 동그라미, 칸 밖 체크 등 | scenarios.md |
| `FORBIDDEN_AREA` | 작성 금지 영역에 기재 (범위 밖, 한계로 기록) | scenarios.md |
| `SIGN_POSITION` | 서명이 정해진 칸 밖에 있음 | scenarios.md |
| `SCAN_ARTIFACT` | 스캔 중 다른 페이지가 겹쳐 찍힘 | scenarios.md |
| `AMBIGUOUS` | 판독이 애매해 작성 의도로 기록 | scenarios.md |
| `ILLEGIBLE` | 원본으로도 판독 불가 | scenarios.md |
| `DETAIL_EMPTY` | 상세 기재가 필요한 선택지를 골랐지만 상세 내용이 비어 있음 | 라벨링 가이드 G6 (#5) |

- 새로운 오류 유형이 발견되면 먼저 기존 코드로 표현할 수 있는지 확인하고, 표현할 수 없을 때만 목록을 확장한다. 확장할 때는 이 표와 schema.json을 함께 고친다.
- 원칙(사용자, 2026-12-20): 불확실한 데이터는 허용하되, 정해진 데이터 형식과 분류 기준의 위반은 엄격하게 검증한다.
