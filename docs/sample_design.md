<!-- 이 문서는 scripts/build_sample_design.py가 docs/scenarios.md와 data/field_cases.csv에서 생성함. 직접 고치지 말 것 -->

# 샘플 설계

## 1. 요약

| doc_id | scenario_id | persona | difficulty | tags | review_result | input_method |
|---|---|---|---|---|---|---|
| form_001 | S01 | 김하늘 | 쉬움 | SIGN_POSITION | 일치 | galaxy_scan |
| form_002 | S02 | 이도윤 | 쉬움 | SIGN_POSITION | 일치 | galaxy_scan |
| form_003 | S03 | 박서연 | 쉬움 | SIGN_POSITION;AMBIGUOUS | 일치 | galaxy_scan |
| form_004 | S04 | 정영숙 | 보통 | MISSING_REQUIRED | 일부 다름 | galaxy_scan |
| form_005 | S05 | 강지호 | 어려움 | FORMAT_MIXED;SIGN_POSITION | 일치 | galaxy_scan |
| form_006 | S06 | 윤수아 | 어려움 | PII_EXTRA;CORRECTED;SIGN_POSITION | 일부 다름 | galaxy_scan |
| form_007 | S07 | 임재현 | 어려움 | MISSING_REQUIRED;SIGN_POSITION | 일부 다름 | galaxy_scan |
| form_008 | S08 | 한예린 | 어려움 | CORRECTED;SIGN_POSITION | 일부 다름 | galaxy_scan |
| form_009 | S09 | 오태윤 | 어려움 | MULTI_CHECK;SIGN_POSITION;AMBIGUOUS | 다시 씀 | galaxy_scan |
| form_010 | S10 | 서지우 | 어려움 | PLACEHOLDER_OVERLAP;SIGN_POSITION | 일치 | galaxy_scan |
| form_011 | S11 | 신동현 | 어려움 | MISSING_REQUIRED;FORMAT_MIXED;WRONG_FIELD;SIGN_POSITION;SCAN_ARTIFACT | 일부 다름 | galaxy_scan |
| form_012 | S12 | 권나래 | 어려움 | MISSING_REQUIRED;SIGN_POSITION;SCAN_ARTIFACT;AMBIGUOUS | 다시 씀 | galaxy_scan |
| form_013 | S13 | 황보민서 | 어려움 | FORMAT_MIXED;SIGN_POSITION | 일치 | galaxy_scan |
| form_014 | S14 | 조유나 | 어려움 | OUT_OF_BOX;SIGN_POSITION | 일부 다름 | galaxy_scan |
| form_015 | S15 | 응우옌 티 란 | 어려움 | FORMAT_MIXED;MARK_VARIANT;SIGN_POSITION | 일치 | galaxy_scan |
| form_016 | S16 | 문가은 | 어려움 | MISSING_REQUIRED;MARK_VARIANT;SIGN_POSITION | 일부 다름 | galaxy_scan |
| form_017 | S17 | 배성호 | 어려움 | MISSING_REQUIRED;FORBIDDEN_AREA;SIGN_POSITION | 다시 씀 | galaxy_scan |
| form_018 | S18 | 송미란 | 어려움 | MISSING_REQUIRED;SIGN_POSITION | 다시 씀 | galaxy_scan |
| form_019 | S19 | 유건우 | 어려움 | MISSING_REQUIRED;MULTI_CHECK | 일치 | galaxy_scan |

## 2. 난이도 분포

| 난이도 | 개수 |
|---|---|
| 쉬움 | 3 |
| 보통 | 1 |
| 어려움 | 15 |
| 합계 | 19 |

## 3. 필드별 커버리지

| 필드 | 칸 이름 | 구분 | 어려운 사례 시나리오(코드) | 시나리오 수 |
|---|---|---|---|---|
| write_date | 작성일 | 필수 | S04(MISSING_REQUIRED), S18(MISSING_REQUIRED) | 2 |
| name | 성명 | 필수 | - | 0 ⚠️ |
| name_en | 영문명 | 선택 | S09(AMBIGUOUS), S11(FORMAT_MIXED), S13(FORMAT_MIXED) | 3 |
| seal_top | 인(서명) – 상단 | 필수 | S07(MISSING_REQUIRED), S11(MISSING_REQUIRED), S16(MISSING_REQUIRED), S17(MISSING_REQUIRED) | 4 |
| birth_date | 생년월일(주민번호 앞 6자리) | 필수 | S05(FORMAT_MIXED), S06(PII_EXTRA), S15(FORMAT_MIXED) | 3 |
| addr_home | 주소 – 자택 | 조건부 필수 | S07(MISSING_REQUIRED), S10(PLACEHOLDER_OVERLAP), S14(OUT_OF_BOX) | 3 |
| addr_work | 주소 – 직장 | 조건부 필수 | S07(MISSING_REQUIRED) | 1 |
| tel_home | 자택 전화 | 조건부 필수 | S06(CORRECTED), S11(WRONG_FIELD) | 2 |
| tel_work | 직장 전화 | 조건부 필수 | - | 0 ⚠️ |
| mobile | 휴대폰 | 조건부 필수 | S08(CORRECTED), S11(WRONG_FIELD) | 2 |
| email | 이메일 | 선택 | S03(AMBIGUOUS), S12(AMBIGUOUS) | 2 |
| job | 직업군 | 필수 | S09(MULTI_CHECK) | 1 |
| sms_consent | 문자(SMS) 수신 | 필수 | S12(MISSING_REQUIRED), S15(MARK_VARIANT), S16(MARK_VARIANT), S19(MULTI_CHECK) | 4 |
| mail_to | 우편물 수령지 | 선택 | - | 0 ⚠️ |
| applicant_name | 신청인 성명 – 하단 | 필수 | - | 0 ⚠️ |
| seal_bottom | 인/서명 – 하단 | 필수 | S01(SIGN_POSITION), S02(SIGN_POSITION), S03(SIGN_POSITION), S05(SIGN_POSITION), S06(SIGN_POSITION), S07(SIGN_POSITION), S08(SIGN_POSITION), S09(SIGN_POSITION), S10(SIGN_POSITION), S11(SIGN_POSITION), S12(SIGN_POSITION), S13(SIGN_POSITION), S14(SIGN_POSITION), S15(SIGN_POSITION), S16(SIGN_POSITION), S17(SIGN_POSITION), S18(SIGN_POSITION), S19(MISSING_REQUIRED) | 18 |
| (은행 확인란) | 은행 확인란(담당·결재) | 작성 금지 | S17(FORBIDDEN_AREA) | 1 |
| (문서 전체) | - | - | S11(SCAN_ARTIFACT), S12(SCAN_ARTIFACT) | 2 |

주: 어려운 사례 = data/field_cases.csv에 메모 코드가 달린 경우. 코드 없이 정답 예시에서 언급만 된 주의점(S02 mail_to null, S07 mail_to 모순, S09 tel_home 위치 기준 등)은 포함하지 않음.

커버리지 0 필드: name, tel_work, mail_to, applicant_name

### 결정 필요: 커버리지 0 필드를 채울지(시나리오 추가) 한계로 둘지

- [ ] name: 채움 / 한계로 둠
- [ ] tel_work: 채움 / 한계로 둠
- [ ] mail_to: 채움 / 한계로 둠
- [ ] applicant_name: 채움 / 한계로 둠

## 4. 조건부 보류 태그

- S12 TYPO_SUSPECTED: 종이에 .con으로 썼을 때

위 항목은 tags에 넣지 않았다. 종이 확인 후 결정.

## 5. 제외한 시나리오

| 시나리오 | 가상 인물 | 이유 |
|---|---|---|
| S04(처음 계획) | 최민준 |  |

## 6. 한계

- 표본 수: 19장(서식 1종).
- 난이도 치우침: 쉬움 3 / 보통 1 / 어려움 15.
- 이미지 품질 사례 없음: input_method가 모두 galaxy_scan(19장)이라 기울기·그림자 같은 촬영 품질 사례가 없음. 근거(docs/scenarios.md S18 검토 결과): "원래 목적이던 촬영 품질(기울기·그림자)은 스캔 과정에서 사라졌고, 대신 작성일이 비어 있다."

## 7. 이미지 저장 방식과 해상도

### 7.1 저장 방식(A안)

- 방식: PDF 각 페이지의 내장 이미지(PNG, FlateDecode)를 재인코딩 없이 원본 바이트 그대로 저장. 생성: scripts/pdf_to_images.py convert --map data/page_scenario_map.csv
- 파일 수: 19개, 합계 용량: 56,350,680 bytes (56.35 MB, 1 MB = 1,000,000 bytes) (data/images 기준)

### 7.2 쪽별 해상도

| doc_id | 가로 px | 세로 px | A4 가로 기준 dpi (가로 px ÷ 8.27) | A4 세로 기준 dpi (세로 px ÷ 11.69) | 세로/가로 비율 | 파일 bytes | sha256 앞 12자 |
|---|---|---|---|---|---|---|---|
| form_001 | 2246 | 3054 | 271.6 | 261.2 | 1.360 | 4145653 | cf0229ed760a |
| form_002 | 1723 | 2385 | 208.3 | 204.0 | 1.384 | 2525406 | 00e25ade2d10 |
| form_003 | 1681 | 2309 | 203.3 | 197.5 | 1.374 | 2319006 | f3888b35e6a3 |
| form_004 | 1684 | 2386 | 203.6 | 204.1 | 1.417 | 2335492 | 4a17e2fbb71a |
| form_005 | 1751 | 2390 | 211.7 | 204.4 | 1.365 | 2477117 | 011d56cfd603 |
| form_006 | 1764 | 2414 | 213.3 | 206.5 | 1.368 | 2507145 | f97f74e6cfe2 |
| form_007 | 1753 | 2409 | 212.0 | 206.1 | 1.374 | 2429406 | b2e8326b4d71 |
| form_008 | 1762 | 2421 | 213.1 | 207.1 | 1.374 | 2598398 | ea331ea6b1eb |
| form_009 | 1813 | 2497 | 219.2 | 213.6 | 1.377 | 2772838 | 17bd83bebb5f |
| form_010 | 1797 | 2470 | 217.3 | 211.3 | 1.375 | 2688385 | e6414a179df4 |
| form_011 | 2038 | 2710 | 246.4 | 231.8 | 1.330 | 3420444 | 764e168e4203 |
| form_012 | 1829 | 2639 | 221.2 | 225.7 | 1.443 | 2951092 | e4b92bd4a84e |
| form_013 | 1890 | 2643 | 228.5 | 226.1 | 1.398 | 3083978 | a7c47d361446 |
| form_014 | 1895 | 2664 | 229.1 | 227.9 | 1.406 | 3056158 | bc4362882a2d |
| form_015 | 2043 | 2863 | 247.0 | 244.9 | 1.401 | 3683909 | 70466c83fb51 |
| form_016 | 1994 | 2828 | 241.1 | 241.9 | 1.418 | 3360318 | e423249c2e13 |
| form_017 | 1888 | 2667 | 228.3 | 228.1 | 1.413 | 3054153 | b9e9dba2524d |
| form_018 | 2014 | 2824 | 243.5 | 241.6 | 1.402 | 3497028 | 38156a3d7a9a |
| form_019 | 2044 | 2902 | 247.2 | 248.2 | 1.420 | 3444754 | ae040188d8c3 |

- 가로 dpi 최소/중앙값/최대: 203.3 / 221.2 / 271.6
- 세로 dpi 최소/중앙값/최대: 197.5 / 225.7 / 261.2
- 세로/가로 비율 최소/최대: 1.330 / 1.443
- A4 비율(11.69/8.27): 1.414
- 가장 큰 가로 px / 가장 작은 가로 px: 1.34배 (2246 / 1681)

주: PDF 메타데이터의 dpi(이미지 96, 페이지 기준 72)가 아니라 픽셀 수로 계산. 원본 종이가 A4이고 이미지가 종이 전체를 담았다는 가정이며, 비율이 쪽마다 달라(1.330~1.443) 스캔 앱의 자르기 범위가 다를 수 있음. 실제 종이 크기와 잘림 여부는 확인 안 됨.

### 7.3 저장 방식 비교

| 방식 | 가로 px 범위 | 합계 용량(MB) | 원본 대비 용량 배율 |
|---|---|---|---|
| A. 원본 추출(채택) | 1681~2246 | 56.35 | 1.00 |
| B. PDF 기준 300dpi 렌더링(PNG) | 7005~9359 | 173.43 | 3.08 |

- B의 픽셀 배율(render300_width/native_width) 최소~최대: 4.17~4.17배
- 검증: 기록과 실제 파일 일치(19/19)

주: B의 300dpi는 PDF 페이지 크기(1px=1pt, 72dpi) 기준이라 종이 기준으로는 300dpi를 훨씬 넘는 확대이며, 새로운 정보는 생기지 않음. 측정: 2026-12-20, data/extraction_compare.csv.

검토했지만 버린 안:

- C. 원본 저장 + OCR 직전 크기 조정: 원본은 그대로 두고 OCR(글자 인식)에 넣기 직전에만 크기를 바꾸는 안. 이번에는 채택하지 않음.
- D. A4 300dpi(가로 2481px)로 통일 확대: 확대 배율 1.10~1.48배 (2481/가로 px 최소~최대). 쪽마다 배율이 달라지고 새로운 정보는 생기지 않음.

### 7.4 판단 기준

- 판단 기준(사용자 작성): 
