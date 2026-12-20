# Codex 리뷰 — step/3-schema-scope 2차 (2026-12-20)

- 대상: 1차 리뷰 이후 고친 부분만 (`git diff 0e5dcce 7819d4f -- docs/schema.md docs/scenarios.md`)
- 실행: `codex exec -s read-only` (codex-cli 0.174.0)
- 결과: **blocker 4 / minor 2 / resolved 9**
- 판정은 Codex의 것이며 PM이 뒤집지 않는다.

## 지적 (원문)

- [blocker] docs/schema.md:99 — 취소된 표시만 남은 칸의 `marks` 저장 규칙이 충돌함 — §3은 최종값이 없으면 빈칸으로 처리하고 §3.1은 `marks: []`를 요구하지만, §4.5는 취소 표시까지 `marks`에 보존하도록 한다.
- [blocker] docs/scenarios.md:145 — S05의 6자리 생년월일이 공통 채점 규칙에서는 여전히 정답임 — S05·S06·S15의 예시와 스키마 §4.6은 `normalized`를 `YYYY-MM-DD`로 고정했지만, 시나리오 386행은 `930714`도 정답으로 채점할 수 있게 한다.
- [blocker] docs/scenarios.md:209 — S09의 영문명 예시에서 `ambiguous` 저장 규칙이 빠짐 — 예시는 `OH TAEYUN`과 `AMBIGUOUS` 메모만 제시한다. 스키마 §3은 별도의 `status: ambiguous`와 다른 판독 후보도 기록하도록 한다.
- [blocker] docs/schema.md:88 — `ambiguous` 채점 제외에 사용할 상태의 출처가 불명확함 — 정답 라벨의 상태를 쓰는지 예측 결과의 상태를 쓰는지에 따라 같은 결과도 채점 대상 칸 수와 정확도가 달라진다.
- [minor] docs/scenarios.md:95 — S02 첫 문장이 빈 선택 칸을 일괄 `null`로 설명함 — 바로 뒤에서 `mail_to`는 `none`으로 지정하고, 스키마 §3.1은 `raw+normalized` 필드의 두 키를 각각 `null`로 기록하도록 한다.
- [minor] docs/schema.md:56 — 기타에 체크하고 괄호를 비웠을 때 `detail` 값이 정해져 있지 않음 — `other`가 없으면 `null`이라는 규칙과 설명이 적힌 S16 예시만 있다.
- [resolved] 빈칸의 기본 저장 구조 명시 (`raw`·`normalized`의 `null`, 표시가 없는 칸의 `marks: []`, 미서명 객체)
- [resolved] 직업군을 코드 목록으로 저장하고 `detail`을 `value`와 같은 높이에 배치. S09 복수 선택과 S16 기타 예시 반영
- [resolved] 우편물 수령지를 `home`·`work`·`none`으로 코드화. S02는 `none`과 `empty_optional`을 명시
- [resolved] S11·S13 영문명의 `raw`와 `normalized`가 스키마 예시와 일치
- [resolved] 여러 줄 주소의 `raw`를 공백 한 칸으로 연결하는 규칙 명시. S03·S15와 일치
- [resolved] 은행 확인란을 현재 라벨 범위 밖의 한계로 표시. S17과 스키마의 `FORBIDDEN_AREA` 설명이 일치
- [resolved] 직장 주소 비고에 `workplace`가 직장 주소에만 있음을 명시
- [resolved] 전화·영문명 절에 `normalized` 키를 명시하고 직업군·우편물 수령지 정의표에 `marks`를 명시
- [resolved] S01·S05·S09 직장 주소 예시의 조사 오타 수정

## 반영 (2회차, 마지막)
- 평가 제외 기준: 정답 라벨의 status 기준 (사용자 결정). 제외한 칸 수와 비율을 함께 보고.
- 3.1 `marks: []`는 표시가 하나도 없을 때만. 취소 표시만 남은 칸은 marks에 취소 표시를 남김.
- 정답 기록 규칙 3번: normalized는 스키마의 한 가지 형식만 정답.
- S09 영문명: status ambiguous + 다른 후보 기록.
- S02 첫 문장: status empty_optional + 3.1 저장 구조 참조.
- 직업군 기타 괄호가 빈 경우: `detail: null`. 누락으로 볼지는 #5 체크리스트로 넘김.
