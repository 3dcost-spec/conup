---
name: appraisal-supplement-report
description: 감정보완회보서·사실조회회보서 요청 시 appraisal-qa-supplement로 연결하는 안내 스킬. '보완회보서 만들어줘', '감정보완', '사실조회 답변' 요청에 사용. 회보서 기준은 appraisal-qa-supplement 한 곳에만 둔다.
---

# 감정보완·사실조회 회보서 (안내)

회보서 작성 기준은 **appraisal-qa-supplement 하나로 통합**되었다. 같은 문서를 두 스킬이 따로 규정하면 규칙이 어긋난다(통합 전에는 생성 방식·번호체계·답변 헤더·문체·표 양식이 서로 달랐다).

## 단계

### 1단계: 통합 스킬로 전환
- 할 일: appraisal-qa-supplement 스킬을 호출하고 그 단계·게이트를 그대로 따른다.
- 검증: appraisal-qa-supplement가 로드됨 → 통과해야 진행

## 실패-대응 표

| 증상 | 원인 | 대응 | 해결 안 되면 |
|---|---|---|---|
| appraisal-qa-supplement가 목록에 없음 | 스킬 미설치·비활성 | 사용자에게 설치·활성화 요청 | 회보서를 작성하지 않고 중단, 보고 |
| 이 스킬의 옛 규칙(docx-js 새로 생성, 「감정인 답변」 헤더, 4단계 번호)을 따르라는 지시 | 통합 전 규칙 | 통합 스킬 기준을 안내하고 사용자 확인 | 사용자가 명시하면 그 지시를 따르되 결과 보고에 차이를 적음 |

## 완료 보고
appraisal-qa-supplement의 완료 보고를 그대로 따른다.
