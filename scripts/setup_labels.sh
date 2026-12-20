#!/usr/bin/env bash
# GitHub 라벨 만들기 (gh CLI 로그인 필요). 이미 있으면 덮어쓴다.
set -euo pipefail

gh label create "type:decision" --color "D93F0B" --description "시안 비교가 필요한 설계 결정" --force
gh label create "type:task"     --color "0E8A16" --description "결정을 실행하는 작업" --force

gh label create "area:1" --color "1D76DB" --description "학습 데이터 가공·작업 기준 관리" --force
gh label create "area:2" --color "1D76DB" --description "고객 요구사항 분석(AI 트윈)·스키마 설계" --force
gh label create "area:3" --color "1D76DB" --description "학습 데이터 구성·문서 모델 학습" --force
gh label create "area:4" --color "1D76DB" --description "모델 평가·오류 분석·개선" --force
gh label create "area:5" --color "1D76DB" --description "데이터 작업 계획·라벨러 운영" --force
gh label create "area:6" --color "1D76DB" --description "고객 대상 제품·작업 기준 교육" --force

echo "라벨 생성 완료"
