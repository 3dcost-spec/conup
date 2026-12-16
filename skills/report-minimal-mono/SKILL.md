---
name: report-minimal-mono
description: 일반 업무 문서(보고서·자료요청목록·검토의견서·회의자료·제안서 등)를 "우버(Uber) 스타일" 흑백 미니멀 톤 — 강조색 없이 흑·백·회색조, 섹션 헤어라인, 연회색 헤더 표, 블랙 헤더 표, Pretendard 폰트 — 으로 Word(.docx) 문서를 생성하는 스킬. '우버 스타일', '우버 스타일로 만들어줘', '흑백 미니멀', '모노톤 문서', '미니멀 보고서', '깔끔한 문서로', '심플한 문서로 다시 써줘', 'Uber 스타일 문서' 등의 키워드가 나오면 이 스킬을 사용할 것. 사진·도면이 많은 기술설명서/매뉴얼은 techspec-minimal-photo 스킬을 사용할 것(이 스킬은 사진 없는 일반 텍스트·표 위주 문서용). **중요 — 절대 감정서·감정보완회보서·사실조회회보서·공문 등 "법원 제출용 감정(鑑定) 문서"에는 사용하지 않는다.** 그런 문서는 appraisal-draft / appraisal-supplement-report / appraisal-qa-supplement / court-report-format-lock / official-letter 스킬을 사용해야 한다. 요청이 일반 문서인지 법원 제출용 감정 문서인지 애매하면 절대 임의로 진행하지 말고 반드시 사용자에게 먼저 확인 질문을 할 것.
---

# report-minimal-mono — 우버 스타일 흑백 미니멀 문서

일반 업무 문서(자료요청목록, 검토의견서, 회의자료, 제안서, 사내 보고서 등)를 강조색 없는 흑백·회색조 미니멀 톤으로 만드는 스킬. 감정 대상 도면·사진이 많은 기술설명서는 다루지 않는다(그건 `techspec-minimal-photo`).

## 0. 먼저 확인할 것 — 감정서와 헷갈리지 말 것

이 스킬은 **감정서가 아닌 일반 문서 전용**이다. 아래에 해당하면 이 스킬을 쓰지 말고 사용자에게 먼저 물어본다:

- 문서가 법원에 제출되는 **감정서(감정보고서), 감정보완회보서, 사실조회회보서**인가?
- 문서가 **공문**(감정서 납품 공문 등 법원·소송 관련 공식 제출 문서)인가?
- 위 여부가 텍스트만으로 확신이 서지 않는가?

위 중 하나라도 해당하거나 애매하면, 작업을 진행하기 전에 반드시 이렇게 확인한다:

> "이 문서가 법원에 제출하는 감정서/회보서/공문인가요, 아니면 일반 자료 문서(우버 스타일 적용 대상)인가요?"

법원 제출용 감정 문서로 확인되면 이 스킬을 중단하고 `appraisal-draft`(감정서 초안), `appraisal-supplement-report`/`appraisal-qa-supplement`(회보서), `official-letter`(납품 공문) 스킬로 넘긴다 — 이 문서들은 `court-report-format-lock`(서식 100% 고정) + `appraisal-content-reconstruction`(내용 재구성)이 상위 규칙으로 적용되는 별도 체계이며, 이 스킬의 자유로운 리디자인 방식과 충돌한다.

일반 문서(자료요청목록, 사내 검토보고서, 제안서, 안내문 등)임이 분명하면 아래 스타일로 바로 진행한다.

## 1. 디자인 토큰

강조색 0개. 검정·회색조만 사용하고, 강조는 굵기·블랙 배경·연회색 면으로 표현한다.

| 역할 | 값 |
|---|---|
| ink(제목/본문 강조) | `000000` |
| body(본문) | `5E5E5E` |
| mute(캡션/번호/푸터) | `AFAFAF` |
| hairline(표 테두리) | `E2E2E2` |
| soft(그룹 행 배경) | `EFEFEF` |
| softer(짝수 행 배경) | `F3F3F3` |
| 폰트 | Pretendard (미설치 환경 대체: 맑은 고딕 / Noto Sans KR), 전 문서 단일 패밀리 |
| 본문 크기 | 10.5pt(`size:21`), 줄간격 276~312 |
| 페이지 | A4, 여백 상1560/좌우1500/하1440 → 본문폭 8906 DXA |

## 2. 문서 골격

1. **헤더**: 좌측에 사건/문서 식별자, 우측에 문서명, 하단 연회색 헤어라인 (탭 스톱으로 좌우 배치)
2. **아이브로우**: 8pt Bold, mute 색, 자간 넓힘, 영문 대문자 라벨 (예: "DOCUMENT REQUEST", "REVIEW MEMO")
3. **타이틀**: 22pt Bold, 검정
4. **부제**: 10.5pt, body 색 — 사건명/문서 목적 한 줄 요약
5. **검정 헤어라인** (타이틀 블록과 본문 사이 구분선)
6. **(선택) 스펙 표**: 2단 key-value 표로 핵심 정보 요약(라벨은 굵게, 값은 회색)
7. **섹션 제목**: 13pt Bold + 하단 검정 헤어라인, 반복 사용
8. **본문 표**: 헤더 행은 검정 배경 + 흰 글자, 그룹 구분 행은 연회색(soft) 배경 + 굵은 글자, 일반 행은 흰색/짝수행만 softer 배경 교차, 모든 셀 테두리는 hairline 얇은 선(둥근 모서리·그림자 금지), 모든 `TableRow`에 `cantSplit: true`
9. **하단 노트**: mute 색 작은 글씨로 부연 설명
10. **푸터**: 연회색 상단 구분선 + 발신처/문서명 + 페이지 번호

## 3. 만드는 법

`scripts/build_uber_doc.js`를 복사해 콘텐츠 부분(제목·부제·스펙표 항목·섹션·표 데이터)만 이번 문서에 맞게 교체한 뒤 실행한다. 헬퍼 함수(`eyebrow/title/subtitle/hairlineParagraph/sectionHeading/specTable 생성기/headerRow/groupRow/itemRow`)와 디자인 토큰은 그대로 둔다.

```bash
npm install docx   # 최초 1회
node build_uber_doc.js
python <docx 스킬 경로>/scripts/office/validate.py out.docx
```

표가 여러 개거나 그룹이 없는 단순 표라면 `groupRow` 호출을 생략하고 `headerRow()` 다음 바로 `itemRow(...)`들을 이어 붙인다.

## 4. Do / Don't

- **Do**: 강조색 0개, Pretendard 단일 폰트, 표는 `WidthType.DXA` + `columnWidths`+cell width 동시 지정, 모든 표 행 `cantSplit: true`, 유니코드 불릿 대신 `LevelFormat.BULLET` 사용
- **Don't**: 둥근 모서리·소프트 섀도, 강조색 추가, 법원 제출용 감정서/회보서/공문에 이 스킬 적용(반드시 위 0번 규칙에 따라 먼저 확인)

## 관련 스킬

- 사진·도면 복원이 필요한 기술설명서/매뉴얼: `techspec-minimal-photo`
- 법원 제출용 감정서: `appraisal-draft` (+ `court-report-format-lock`, `appraisal-content-reconstruction`)
- 감정보완회보서/사실조회회보서: `appraisal-supplement-report`, `appraisal-qa-supplement`
- 감정서 납품 공문: `official-letter`
- 기반: `docx` 스킬 (docx-js 사용법 전반)

## 단계별 검증 기준

공통규칙 [rules/skill-standard.md](../../rules/skill-standard.md) 규칙 1. 검증을 통과하지 못하면 다음 단계로 넘어가지 않는다.

| 단계 | 검증 (통과해야 다음 단계) |
|---|---|
| 0 대상 확인 | 법원 제출용 감정서·회보서·공문이 아님을 확인(애매하면 사용자 답을 받음) |
| 1 골격 | §2 문서 골격 항목이 문서 목적에 맞게 채워짐. 빈 자리표시 0개 |
| 2 생성 | `validate.py` 통과. 모든 표 행 `cantSplit: true`, 표 폭 DXA 지정 |
| 3 디자인 토큰 | 강조색 0개. 글자·선·면 색이 §1 토큰 값만 사용 |

## 실패-대응 표

| 증상 | 원인 | 대응 | 해결 안 되면 |
|---|---|---|---|
| 감정 문서인지 일반 문서인지 애매함 | 요청만으로 판단 불가 | §0 확인 질문을 한 번 함 | 답을 받기 전에는 진행하지 않음 |
| `validate.py` 실패 | 표 폭·불릿 지정 오류 | `WidthType.DXA`·`columnWidths`·`LevelFormat.BULLET` 확인 후 재생성 | 오류 메시지를 보고하고 중단 |
| 표가 쪽에서 쪼개짐 | `cantSplit` 누락 | 모든 `TableRow`에 `cantSplit: true` | 쪼개진 표 위치 보고 |
| 글꼴이 다르게 나옴 | Pretendard 미설치 | 대체 글꼴(맑은 고딕/Noto Sans KR) 적용 확인 | 대체 상태를 보고 |
| 강조색이 들어감 | 토큰 외 색 리터럴 사용 | §1 토큰 값으로 교체 후 재생성 | 남은 위치를 보고하고 중단 |

## 완료 보고

단계별 검증 결과(통과/실패/생략과 이유)와 산출 파일 경로를 보고한다.
