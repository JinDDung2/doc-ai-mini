---
name: paar-pr
description: 현재 작업을 PAAR(Problem / Alternatives / Action / Result) 형식 PR 본문으로 정리한다. /step 마지막 단계나 /paar-pr로 실행.
---

# /paar-pr — PAAR PR 본문 작성

`.github/pull_request_template.md`를 채운다. 재료: 이슈 본문·댓글, 시안 비교, coder 보고, 실행 결과, 리뷰 기록.

## 칸별 기준
- **Problem**: AI 데이터 매니저 관점의 업무 문제로 2~3줄. 기술 문제로 쓰지 않는다.
- **Alternatives**: 시안 표. 큰 결정이 아니었으면 "추천안으로 진행"과 이유 한 줄.
- **Action**: 실제로 한 일. 사용자의 판단 기준은 **그대로 인용**한다.
- **Result**: 실행 출력의 숫자와 산출물 링크. 숫자가 없으면 "측정 안 함". 다음에 할 일 1~2개.
- **이번 단계의 가정**: `docs/assumptions.md`에서 이번에 쓰거나 추가한 행.
- **학습 메모 / 면접 메모**: 사용자에게 받은 문장 그대로. 비어 있으면 묻는다.

## 하지 않을 것
- 사용자가 쓰지 않은 판단 기준·메모를 지어내지 않는다.
- 승인 전에 `gh pr create`를 실행하지 않는다.
