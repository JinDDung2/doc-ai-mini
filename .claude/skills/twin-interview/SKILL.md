---
name: twin-interview
description: 사용자가 가정 고객(customer-twin)을 인터뷰하거나 교육 리허설을 하도록 대화를 중계하고, 끝나면 회고와 산출물을 만든다. /twin-interview로 실행.
disable-model-invocation: true
argument-hint: "requirements | training"
---

# /twin-interview — 가정 고객과 대화 (30분 제한)

모드: `requirements`(요구사항 인터뷰), `training`(작업 기준 교육 리허설).

## 시작 전
- `docs/twins/field_facts.md`가 비어 있으면 멈추고, 사용자에게 창구 현장 사실을 먼저 쓰게 한다.
- 사용자가 질문 목록을 먼저 준비한다. PM은 질문을 대신 만들지 않는다.
  원하면 "좋은 요구사항 질문의 조건"만 알려준다.
- 시작 시각을 적고 30분이 되면 마무리를 제안한다.

## 진행
사용자의 말을 그대로 `customer-twin`에 넘기고 답을 **가공 없이** 보여준다.
대화는 `docs/twins/<모드>-<날짜>.md`에 누적하고, 트윈 발화에는 "가정 고객:"을 붙인다.

## 끝난 뒤
1. `customer-twin`에 회고를 요청해 표를 기록에 붙인다.
2. 산출물:
   - requirements → `docs/requirements.md`: 고객 발화 → 내가 해석한 요구사항 → 스키마 반영 여부 → 관련 가정
   - training → `docs/training.md`: 리허설에서 나온 질문과 교육 자료 보완점
3. 사용자에게 묻는다: "다음에 바꿀 질문 방식 하나는?" 답을 기록에 남긴다.
