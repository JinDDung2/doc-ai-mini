---
name: codex-review
description: (선택) 현재 브랜치의 변경을 Codex CLI로 읽기 전용 리뷰하고 blocker/minor로 정리한다. 시간이 있을 때 /step 검증 단계에서 쓴다.
---

# /codex-review — 외부 리뷰 (선택)

## 1. 준비
- `codex --version`이 실패하면 멈추고 "Codex CLI 설치·로그인이 필요합니다. 이번엔 건너뛸까요?"라고 묻는다.
- 처음 한 번은 `codex review --help`로 기준 브랜치 지정 옵션을 확인한다(버전마다 다를 수 있음).

## 2. 실행
main 대비 변경을 리뷰한다. `codex review`가 안 되면 대신:
```
codex exec -s read-only "git diff main...HEAD 를 아래 기준으로 리뷰해줘."
```
리뷰 기준:
- 이슈의 선택된 시안·완료 기준과 구현이 맞는가
- 숫자가 실제 실행에서 나왔는가(하드코딩·추정치 없음)
- 코드가 정답 라벨(data/labels, data/labels_round2)을 수정하지 않는가
- 평가·일치도 코드의 정규화와 비교 로직이 맞는가
- 개인정보·API 키가 커밋에 없는가
출력 형식: `[blocker|minor] 위치 — 문제 — 근거`

## 3. 정리
`reviews/<브랜치>-<회차>.md`에 저장하고 blocker·minor 수를 한 줄로 보고한다.
PM은 리뷰 판정을 뒤집지 않는다. 다르게 보면 의견으로만 덧붙인다.
