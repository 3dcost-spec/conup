---
name: research
description: Investigate a question against high-trust primary sources and capture the findings as a Markdown file in the repo. Use when the user wants a topic researched, docs or API facts gathered, or reading legwork delegated to a background agent.
---

Spin up a **background agent** to do the research, so you keep working while it reads. Start it with a fresh context window.

Its job:

1. Investigate the question against **primary sources** (official docs, source code, specs, first-party APIs), not a secondary write-up of them. Follow every claim back to the source that owns it.
2. Write the findings to a single Markdown file, citing each claim's source.
3. Save it where the repo already keeps such notes; match the existing convention, and if there is none, put it somewhere sensible and say where.

## 단계별 검증 기준

공통규칙 [rules/skill-standard.md](../../rules/skill-standard.md) 규칙 1. 검증을 통과하지 못하면 다음 단계로 넘어가지 않는다.

| 단계 | 검증 (통과해야 다음 단계) |
|---|---|
| 1 조사 | 모든 주장이 1차 출처(공식 문서·소스 코드·명세·1차 API)로 거슬러 올라감 |
| 2 작성 | 마크다운 파일 하나에 주장마다 출처 인용, 출처 없는 주장 0개 |
| 3 저장 | 저장소의 기존 노트 위치 규칙에 맞게 저장. 규칙이 없으면 저장 위치를 보고함 |

## 실패-대응 표

| 증상 | 원인 | 대응 | 해결 안 되면 |
|---|---|---|---|
| 1차 출처를 찾지 못함 | 2차 해설만 있음 | 원 출처(공식 문서·소스)를 다시 추적 | 해당 주장을 「1차 출처 미확인」으로 표시하고 보고 |
| 출처끼리 내용이 다름 | 판(버전)·시점 차이 | 버전·날짜를 함께 적고 소유 출처를 우선 | 충돌 내용을 그대로 보고(추정으로 정리하지 않음) |
| 노트 저장 위치 규칙이 없음 | 저장소에 선례 없음 | 적당한 위치에 두고 경로를 알림 | 사용자에게 저장 위치를 묻기 |
| 백그라운드 에이전트 실행 불가 | 환경 제약 | 같은 절차를 직접 수행 | 수행 못 한 부분을 보고하고 중단 |

## 완료 보고

단계별 검증 결과(통과/실패/생략과 이유)와 결과 파일 경로를 보고한다.
