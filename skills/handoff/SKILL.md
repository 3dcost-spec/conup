---
name: handoff
description: Compact the current conversation into a handoff document for another agent to pick up.
argument-hint: "What will the next session be used for?"
disable-model-invocation: true
---

Write a handoff document summarising the current conversation so a fresh agent can continue the work. Save to the temporary directory of the user's OS (`$TMPDIR`, else `/tmp`; `%TEMP%` on Windows) - not the current workspace.

Include a "suggested skills" section in the document, naming which skills the next agent should call the Skill tool for.

Do not duplicate content already captured in other artifacts (specs, plans, ADRs, issues, commits, diffs). Reference them by path or URL instead.

Redact any sensitive information, such as API keys, passwords, or personally identifiable information.

If the user passed arguments, treat them as a description of what the next session will focus on and tailor the doc accordingly.

## 단계별 검증 기준

공통규칙 [rules/skill-standard.md](../../rules/skill-standard.md) 규칙 1. 검증을 통과하지 못하면 다음 단계로 넘어가지 않는다.

| 단계 | 검증 (통과해야 다음 단계) |
|---|---|
| 1 작성 | 문서에 「suggested skills」 절 있음. 다른 산출물에 이미 있는 내용은 경로·URL 참조로만 둠 |
| 2 비식별 | API 키·비밀번호·개인 식별 정보 0건 |
| 3 저장 | OS 임시 폴더(`$TMPDIR`, 없으면 `/tmp`, Windows `%TEMP%`)에 저장됨. 작업 폴더에 저장 0건 |

## 실패-대응 표

| 증상 | 원인 | 대응 | 해결 안 되면 |
|---|---|---|---|
| 민감 정보가 문서에 남음 | 대화 원문을 그대로 옮김 | 해당 값 삭제 또는 자리표시로 바꿈 | 저장하지 않고 중단, 사용자에게 보고 |
| 임시 폴더를 찾지 못함 | 환경 변수 없음 | `/tmp`(Windows `%TEMP%`) 사용 | 저장 경로를 사용자에게 묻기 |
| 문서가 기존 산출물과 중복됨 | 스펙·계획·커밋 내용을 복사함 | 경로·URL 참조로 바꿈 | 중복 부분을 표시하고 보고 |

## 완료 보고

단계별 검증 결과(통과/실패/생략과 이유)와 저장한 문서 경로를 보고한다.
