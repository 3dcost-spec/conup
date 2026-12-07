---
name: appraisal-qa-supplement
description: 건설분쟁 감정보완회보서·사실조회회보서를 "심플 구조(요약표 + 사항별 평이 문단)"로 작성하는 전문 스킬. 본 스킬은 법원 감정인이 원·피고의 감정보완신청사항·사실조회사항에 대해 회보할 때 사용한다. **3단 구조(사실관계 확인 → 감정인 의견 → 소결)는 감정서 초안(appraisal-draft) 작성에서만 사용하며, 본 스킬에서는 사용하지 않는다.** 본 스킬의 회보서는 (1) 표지·제출문, (2) 「감정의견 요약표」(번호/요지/회보 요약 3열), (3) 사실조회 사항별 「감정의견」 헤더 + 평이 문단 2~3개로 구성된다. 답변은 짧고 명확해야 한다(각 사항당 2~3 문단, 번호체계·소항목 들여쓰기 자제). 사용자가 회보서 템플릿(.docx)을 업로드하면 그 템플릿을 우선 적용하고, 없으면 스킬 내장 templates/qa_supplement_template.docx를 사용한다. 사용자가 '기존 감정 내용 방어·견해 유지'를 지시하면 기존 감정의 결론을 변경하지 않는 방향으로 작성한다. 문체는 능동형 경어체("본 감정인은 ~확인하였습니다·판단하였습니다·회보합니다"). '감정보완 회보서', '사실조회회보서', '감정보완 답변서', '회보서 작성', '사실조회 답변', '심플 회보서', '회보서 요약표', '감정보완 심플', '사실조회 심플 답변', '회보서 템플릿', '견해 유지', '기존 감정 방어', '감정 결과 유지', '감정의견 요약표', '회보 요약', '피고N차 회보서', '원고N차 회보서' 등의 키워드가 나오면 이 스킬을 사용할 것. 감정보완신청서·사실조회신청서 PDF가 업로드되거나 조회사항이 제시되면 자동 트리거한다. 감정서 본문 초안(상세 3단 구조 필요)은 appraisal-draft 스킬을 사용할 것. 본 스킬 적용 시 appraisal-content-reconstruction(내용 재구성)과 court-report-format-lock(서식 고정)을 상위 규칙으로 함께 적용한다.
---

# 감정보완·사실조회 회보서 스킬 (심플 구조)


## 0. ★★★ 최우선 규칙 — 템플릿 박제(DEEPCOPY) + 템플릿 필수 질문 (2026.06.04 사용자 영구 지시) ★★★

### 0-1. 템플릿 파일 미업로드 시 — 무조건 질문 (예외 없음)
사용자가 **회보서 템플릿(.docx)을 업로드하지 않은 상태**에서 회보서 작성을 요청하면,
**작성 착수 전에 무조건 AskUserQuestion으로 템플릿 업로드를 요청**한다.
- ❌ 내장 templates/qa_supplement_template.docx 로 임의 진행 금지
- ❌ "표준양식으로 진행하겠습니다" 식 자동 폴백 금지
- ✓ "이번 회보서에 맞춰 쓸 **확정 템플릿(.docx)** 을 올려주세요. 서식(폰트·글자크기·표·페이지나눔)을 그 템플릿 그대로 박제합니다." 라고 먼저 질문
- 사용자가 명시적으로 "템플릿 없이 내장양식으로" 라고 답한 경우에만 내장 템플릿 사용

### 0-2. 서식은 새로 만들지 말 것 — 반드시 DEEPCOPY 박제
회보서 DOCX는 **python-docx로 문단·표를 새로 생성(add_paragraph/add_table)하지 않는다.**
폰트·글자크기를 수동 지정하면 템플릿과 어긋나 "글자 크기가 틀리고 어색하다"는 클레임이 반복 발생함.
1. 템플릿의 **기존 문단(<w:p>)·표(<w:tbl>)를 `copy.deepcopy`로 박제** → 텍스트만 치환(첫 run rPr 유지, 나머지 run 제거).
   - 본문="가. 본문" 모델 / 사항헤더="사실조회 항목"(18pt) / 감정의견="질의서본문"(16pt B) / 캡션=캡션 모델
   - 데이터표=템플릿 4열표 deepcopy(행은 데이터행 deepcopy로 증감) / 질의박스=1×1 deepcopy / 금액박스=1×2 deepcopy
2. 텍스트 치환 시 **rPr·pPr·tcPr·shd·tblBorders·tblGrid 서식 노드 불변**. 숫자열 jc=right 정렬만 보정.
3. 표지·제출문·간지·요약 헤더는 템플릿 문단을 **그 자리에서 텍스트만 치환**(삭제·재생성 금지).
4. 본문 재구축은 "요약 헤더 다음 문단" 뒤(anchor.addnext)로 순차 삽입 → **최종 sectPr 앞**에 위치.

### 0-3. 감정사항별 페이지 분리 + 빈 페이지 방지
- 각 감정 보완 사항(가·나·다…)은 사항 헤더 문단의 `<w:pageBreakBefore/>`로 페이지 분리.
  (빈 문단+`<w:br type=page>`는 직전 표가 페이지 하단에 꽉 차면 빈 페이지 유발 → 지양)
- 직전 사항이 한두 줄 넘쳐 빈 페이지가 생기면 표 셀 텍스트·소결 문단을 간결화해 한 페이지에 맞춘다.
- 인접한 두 표 사이에는 빈 문단 삽입(워드 자동 표 병합 방지).

### 0-4. 검증(필수)
저장 후 libreoffice PDF 변환 → ① 페이지 수, ② 페이지별 잉크 비율(빈 페이지<0.5% 탐지), ③ 표·금액 정합 확인.
순증(금액 증가) 회보는 별첨 엑셀 산출내역서와 **금액 100% 일치**.

이상 §0 규칙은 appraisal-qa-supplement·appraisal-supplement-report·appraisal-draft 모든 회보·감정서에 최우선 적용한다.


## 1. 개요

법원 제출용 **감정보완회보서·사실조회회보서**를 **심플 구조**로 작성한다.

회보서는 본 감정의 결론을 보충·설명하는 짧은 답변서이다. 감정서 초안과 달리 신청 사항별 답변은 **간결하게** 제시한다.

```
[표지]  →  [제출문]  →  [감정의견 요약표]  →  [사실조회 사항 N. 제목]
                                              ↓
                                    [질의 본문 박스 (선택)]
                                              ↓
                                          [감정의견]
                                              ↓
                                       [평이 문단 2~3개]
                                              ↓
                                    (다음 사항 반복)
```

## 2. 왜 심플 구조인가

- **회보서는 보충 설명**이지 새 감정서가 아님 → 짧고 명확해야 한다
- 재판부가 한눈에 회보 결론을 파악할 수 있도록 「감정의견 요약표」를 본문 앞에 둔다
- 각 사실조회사항에 대한 답변은 **2~3개 평이 문단**으로 충분하다 — 길게 늘어놓을 필요 없다
- 번호체계(①②③, 가.나.다.)를 강제하지 않는다 — 자연스러운 문단 흐름을 유지한다

## 3. 3단 구조와의 구분 (★ 매우 중요)

| 작성물 종류 | 사용 스킬 | 구조 |
|:---|:---|:---|
| **감정서 초안 (감정보고서)** | `appraisal-draft` | 3단 구조 (사실관계 확인 → 감정인 의견 → 소결) |
| **감정보완회보서 / 사실조회회보서** | `appraisal-qa-supplement` (본 스킬) | **심플 구조 (감정의견 헤더 + 평이 문단)** |

**중요:** 본 스킬에서는 「1. 사실관계 확인 / 2. 감정인 의견 / 3. 소결」 형식으로 답변을 분할하지 **않는다**. 사실관계 진술과 감정인의 의견은 평이 문단 안에 자연스럽게 녹여 작성한다.

## 4. 문서 구조

```
[1] 표지              ─ 사건정보 / 사실조회회보서 / 피고N차·원고N차 / 일자 / 감정인
[2] 제출문            ─ 본 감정인은 귀원의 명에 따라 ~ 회보서를 작성하여 제출합니다.
                       (사건정보 + 본문 + 일자 + 감정인 정보 + 법원 귀중)
[3] 사실조회 사항 (헤더) ─ "사실조회 사항" + (피고N차 일자) 부속표시
[4] 감정의견 요약표 ★  ─ 3열 표 (번호 / 사실조회 요지 / 감정인 회보 요약)
[5] 본문              ─ 사실조회 사항 1·2·3 별로:
                          ├ "사실조회 사항 N. [제목]" 헤더
                          ├ (선택) 질의 원문 박스
                          ├ "감정의견" 헤더
                          └ 평이 문단 2~3개
[6] (선택) 마무리 문장  ─ 1~2 문장. 견해 유지 시 "기존 감정 결과를 변경할 사유는 발견되지 아니하였습니다." 등
```

### 4-1. 「감정의견 요약표」 — 본문 앞 (★ 필수)

**3열 구조:**

| 번호 | 사실조회 요지 | 감정인 회보 요약 |
|:---:|:---|:---|
| 1 | (조회 1 한 줄 요지) | (회보 1 한 줄 요약 — 견해 유지/변경 포함) |
| 2 | (조회 2 한 줄 요지) | (회보 2 한 줄 요약) |
| ... | ... | ... |

- 헤더 음영: 짙은 남색(#1F3A68) + 흰색 텍스트, 또는 연파랑(#D9E2F3)
- 본문 셀: 좌측 정렬, 줄간격 1.4
- "감정 견해(견해 유지)" 컬럼은 **사용하지 않는다** (회보 요약 안에 자연 포함)
- 요약표 위에는 헤더 "감정의견 요약표" 또는 "■ 감정의견 요약표"

### 4-2. 본문 작성 규칙 (★)

**각 사실조회사항 본문 양식:**
```
사실조회 사항 N. [짧은 제목]    ← 「사실조회 항목」 스타일

[질의 원문 박스]                  ← 회색 음영, 이탤릭 (선택. 사용 권장)

감정의견                          ← 「질의서본문」 스타일, 에이투지체 7 Bold 16pt

본 감정인은 ~을 검토한 결과...    ← 「가. 본문」 스타일, 에이투지체 3 Light
                                    평이한 1~3 문장 분량 문단

본 사건의 감정범위는 ~로 한정     ← 다음 문단 (필요 시)
```

**핵심 원칙:**
- 각 사항당 **2~3개 문단**으로 충분 (1문단도 가능)
- 번호체계(1)2)3), ①②③, 가.나.다.) **사용 금지** — 자연스러운 문단 흐름 유지
- 핵심 내용을 **첫 문단 첫 문장**에 압축 ("본 감정인은 ~로 회보합니다." 또는 "본 감정에서는 ~을 기준으로 평가하였습니다.")
- 두 번째·세 번째 문단은 보충 설명·근거 (필요 시)
- 견해 유지 시: "본 감정인의 기본 견해는 ~이며, 이를 유지합니다." 마무리

### 4-3. 문체: 감정인 1인칭 능동태 경어체 (★)

| 허용 | 금지 |
|---|---|
| 본 감정인은 ~로 판단하였습니다 | ~로 판단됩니다 |
| 본 감정인이 ~을 확인하였습니다 | ~이 확인됩니다 |
| 본 감정에서는 ~을 기준으로 평가하였습니다 | ~로 평가되었습니다 |
| ~로 산출하였습니다 | ~로 산출되었습니다 |
| 본 감정의 범위는 ~로 한정되어 있습니다 | (관찰자 서술) |
| ~회보합니다 / ~말씀드립니다 | (방관자적 요약) |

**핵심 동사 치환:**
- 판단된다 → 판단하였습니다
- 확인된다 → 확인하였습니다
- 산정된다 → 산출하였습니다 / 평가하였습니다
- 제시할 수 있다 → 제시하였습니다 / 밝힙니다

### 4-4. 템플릿 적용 (★)

**기본 템플릿 (스킬 내장):**
- 경로: `templates/qa_supplement_template.docx`
- CMX 감정인(이기상)의 표준 회보서 양식
- 폰트: HY신명조(본문/표지) / 에이투지체 7 Bold(주요 헤더) / 에이투지체 6 SemiBold(서브헤더) / 에이투지체 3 Light(답변 본문)
- 페이지: A4, 여백 T30/B25/L25/R25mm

**우선순위:**
1. 사용자가 새 템플릿(.docx)을 업로드 → 그것을 우선 사용
2. 업로드 없음 → 스킬 내장 `templates/qa_supplement_template.docx` 사용
3. 둘 다 불가 → 기본 폰트(맑은 고딕)·A4 21mm 여백 사용

**적용 규칙:**
- 템플릿 표지·제출문 양식 그대로 유지
- 사건 정보(사건번호·원고·피고·날짜·법원·회차)만 치환
- 「감정 보완 사항 N.」 → 「사실조회 사항 N.」으로 변경 (필요 시)
- 본문은 템플릿의 「감정의견」 헤더 아래에 평이 문단으로 작성
- 표지 다음에 「감정의견 요약표」 신규 삽입 (4-1 참조)

### 4-5. 견해 유지 모드

사용자가 "기존 감정 내용 방어", "견해 유지", "특별한 하자가 없으면 기존 결과 유지" 등을 지시하면:
- 각 답변 마지막 문단에 "본 감정인의 기본 견해는 ~이며, 이를 유지합니다." 또는 "기존 감정 결과를 변경할 사유는 발견되지 아니하였습니다." 명시
- 본 감정의 촉탁 범위·방법론·관련 판례를 근거로 신청자의 추가 평가 기준 도입을 정중히 거절

## 5. ★★★ 필수 사전 질문 프로토콜 (Pre-Flight Checklist) ★★★

이 스킬은 본격 회보서 작성에 들어가기 전에 반드시 두 차례의 사전 질문을 거친다.
같은 사건이라도 회보 차수, 원감정의 유형, 의뢰처(원·피고)의 입장에 따라
답변 방향과 구성이 달라지므로, 사전 질문을 통해 분석 전제를 확정한 뒤 작성한다.
사용자가 명시적으로 "질문 생략하고 바로 작성해" 라고 지시한 경우에만
이 프로토콜을 건너뛴다.

### 5-1. 1차 사전 질문 — 회보 차수 + 원감정 유형 + 제출 예정일

스킬이 트리거되면 **가장 먼저** 다음 세 가지를 묻는다.

**Q1. 어느 쪽 보완신청에 대한 회보입니까? 몇 차 회보입니까?**
- 원고 1차 / 원고 2차 / 피고 1차 / 피고 2차 / 양측 통합 / 사실조회회보
- 표지·간지의 제목과 답변 톤 결정에 사용된다.

**Q2. 원감정의 유형은 무엇이었습니까?** (복수 가능)
- T1 하자 / T2 추가공사비 / T3 기성고 / T4 간접비 / T5 돌관 /
  T6 설계용역비 / T7 일조권 / T8 공정표
- 「감정의견 요약표」와 본문 평이 문단의 논리 구조를 결정한다.

**Q3. 회보서 제출 예정 날짜는 언제입니까?** (예: 2026. 06. 30)
- 표지·제출문 일자에 사용된다. "미정"이면 임시값으로 두고
  사용자 확정 시 일괄 치환한다.

### 5-2. 2차 사전 질문 — 참고자료(원감정서·기왕 회보서) 요청

Q1·Q2·Q3 답변을 받은 직후 다음과 같이 요청한다.

> "{원/피고 N차 회보서}, 원감정 유형 **「{유형명}」**, 제출 예정일
> **{날짜}** 으로 확인했습니다.
>
> 본 회보서는 **원감정 결론과의 일관성**이 가장 중요합니다. 정확한
> 답변을 위해 **참고하실 만한 자료가 있으시면 보내주시겠어요?**
>
> - 본 사건 **원감정서(.hwp/.hwpx/.pdf/.docx)** — 핵심
> - 이전 차수에 작성하신 **감정보완회보서 / 사실조회회보서**
> - **보완신청서·사실조회신청서 PDF** (아직 업로드 안 했다면)
> - 의뢰처(변호사·재판부)가 요구한 **회보 양식·목차 지침**
> - 참고할 **준비서면·답변서·증거서류**
>
> 없으시면 **"없음"** 또는 **"표준양식으로"** 라고 말씀해 주시면
> 스킬 내장 templates/qa_supplement_template.docx 로 진행합니다.
>
> 또한 사용자가 **회보서 템플릿(.docx)** 을 직접 업로드하시면
> 그 템플릿을 우선 적용합니다."

### 5-3. 사용자 응답 처리 규칙

1. 사용자가 차수/유형/날짜/참고자료를 한꺼번에 다 제공하면 → 0단계
   통과, 다음 「6. 생성 절차」로 진행한다.
2. 사용자가 차수·유형만 답하고 참고자료 응답이 없으면 → 한 번 더
   부드럽게 재확인한 뒤 진행한다.
3. 사용자가 "없음"·"표준으로"·"바로 진행"이라고 답하면 → 내장
   템플릿으로 즉시 진행한다.
4. 사용자가 원감정서·이전 회보서를 업로드하면 → 반드시 `Read`로 열어
   원감정의 결론·문체·번호체계를 분석한 뒤, **원감정 결론과 모순되지
   않도록** 본 회보서에 우선 반영한다.
5. "견해 유지" 지시가 있으면 → 본 SKILL의 4-5절·9절에 정의된 방어
   논리로 작성한다.

---

## 6. 생성 절차

1. **신청서 PDF 텍스트 추출** (pdfplumber)
   ```bash
   pip install pdfplumber --break-system-packages
   ```

2. **사실조회사항 또는 보완사항을 짧은 제목으로 추출**
   - 예: "수행완성도 평가 기준의 범위", "100% 평가의 의미", "30% 평가의 영향"

3. **요약표 작성** — 각 사항을 한 줄 요지 + 한 줄 회보 요약으로 압축

4. **본문 작성** — 각 사항당 평이 문단 2~3개
   - 핵심 결론을 첫 문장에 명시
   - 보충 설명·근거를 다음 문단에
   - 견해 유지 명시(필요 시)

5. **DOCX 생성** — python-docx 사용
   - 사용자 업로드 템플릿이 있으면 우선 사용 (없으면 스킬 내장 템플릿)
   - 「감정의견 요약표」를 표지 다음에 삽입
   - 본문 「가. 본문」 스타일로 평이 문단 작성
   - 사용자 업로드 템플릿이 읽기 전용일 경우 `Document(TEMPLATE)`로 메모리에서 열고 BytesIO를 통해 새 경로에 저장

6. **검수**
  
---

## 11. ★★★ 표 양식 통일 규칙 (필수) ★★★ — 2026.05.06 v2 (v11 정본 반영)

**Why:** 사용자가 v11 표 양식을 명시 인정. 데이터·변경표는 연한 회색 헤더 + 검정 글자가 정답. 진한 회색 + 흰색 헤더는 「감정의견 요약표」에만 한정.

### 11-1. 표 종류별 헤더 양식 (★ 표 종류 구분 필수)

| 표 종류 | 헤더 fill | 헤더 폰트 | 헤더 글자색 |
|:---|:---:|:---:|:---:|
| **요약표** (감정의견 요약표 — 표지 다음, 한 번만 사용) | `#595959` (진회색) | `에이투지체 7 Bold` 11pt | 흰색 |
| **데이터·변경·산식비교표** (표 1, 표 2, 표 3, ... 본문 표) | `#D9D9D9` (연회색) | `에이투지체 4 Regular` 12pt | 검정 |
| **질의 박스** (사실조회 사항별 질의 인용) | `#F2F2F2` (매우 연회색) | `에이투지체 3 Light` 10.5pt | `#333333` |

### 11-2. 본문 셀 양식 (모든 표 공통)
- 폰트: `에이투지체 3 Light` 10pt
- 글자색: 검정
- 음영: 없음 (흰색)
- ❌ 일반 데이터 행에 bold 사용 금지
- ❌ 빨강·녹색·노랑 음영 사용 금지

### 11-3. 셀 정렬·들여쓰기
- 헤더: 가운데 정렬
- 첫 컬럼(라벨): 좌측 정렬 + 들여쓰기 0 (`<w:ind w:left="0" w:firstLine="0" w:hanging="0"/>`)
- 숫자 컬럼: 우측 정렬
- 텍스트 컬럼: 좌측 정렬
- ❌ 자동 글머리표(numPr) 사용 금지 — 후처리로 일괄 제거 필수

### 11-4. 합계·총계 행
- 사용 최소화 — 변경표는 합계 행 없이 차액 컬럼으로 충분
- 사용 시: 첫 컬럼은 `에이투지체 6 SemiBold` 11pt + 검정 + 들여쓰기 0
- 합계 행 음영: 없음 또는 `#F2F2F2`

### 11-5. 변경표 표준 컬럼 (감정금액 변경 시)
- 컬럼: `구 분 / 원감정(1차) / 본 회보(피고N차) / 차 액`
- 차액에 +/− 부호 명시 (예: `+880,000 원`, `−48,013,571 원`)
- 항목 번호: ①②③④ 사용 (가능)
- 변경된 행도 음영 없음 — 행 내용으로 변경 식별

### 11-6. 본문 paragraph 처리 — 후처리 시 절대 금지
- 본문 paragraph 폰트는 템플릿 정의(가. 본문 / 사실조회 항목 / 질의서본문 / 표지 대 / 제출문 본문) 그대로 둘 것
- ❌ 후처리에서 모든 paragraph의 폰트를 일괄 변경하면 표지 타이틀·헤더가 라이트 폰트로 바뀌어 깨짐
- 후처리 적용 범위: ① `<w:tbl>` 내부 색상·들여쓰기, ② `<w:t>` NBSP/xml:space, ③ `<w:pPr>` autoSpaceDE/DN

### 11-7. 본문 단락 추가 시 — 「가. 본문」 스타일 강제
- `insert_para_after(헤더_단락, ...)` 후 deepcopy 하면 헤더 스타일이 복사됨 → 본문이 헤더 스타일로 들어가는 버그 발생
- 반드시 「가. 본문」 모델 단락을 deepcopy하여 새 단락 만들 것
- 표 캡션은 「가. 본문」 + 굵게 한 줄

### 11-8. 헤더 찾기 — 텍스트 기반
- `doc.paragraphs[N]` 인덱스 직접 사용 금지 — 단락 추가 시 인덱스가 밀려 엉뚱한 곳에 본문이 들어감
- 「감정 보완 사항 N.」 같은 헤더는 `find_para_by_text(doc, "감정 보완 사항 N.")` 로 찾을 것

### 11-9. make_table 표준 헬퍼 (Python python-docx)

```python
GRAY_DARK = "595959"   # 요약표 헤더만
GRAY_LIGHT = "D9D9D9"  # 데이터·변경표 헤더 ★ v11 정본
GRAY_VERY_LIGHT = "F2F2F2"  # 질의박스
FONT_BOLD = "에이투지체 7 Bold"      # 요약표 헤더
FONT_REG = "에이투지체 4 Regular"    # 데이터 표 헤더 ★ v11 정본
FONT_LIGHT = "에이투지체 3 Light"    # 본문

def make_table(doc, p_after, col_widths_cm, headers, rows_data, table_kind="data"):
    """
    table_kind: "summary"(요약표 - 진회색+흰색) | "data"(데이터/변경표 - 연회색+검정) | "quote"(질의박스)
    """
    n_rows = 1 + len(rows_data)
    tbl = doc.add_table(rows=n_rows, cols=len(col_widths_cm))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, w in enumerate(col_widths_cm):
        tbl.rows[0].cells[i].width = Cm(w)
    tbl_xml = tbl._element
    tbl_xml.getparent().remove(tbl_xml)
    p_after._element.addnext(tbl_xml)
    
    # 헤더 양식 분기
    if table_kind == "summary":
        h_fill, h_font, h_color, h_size = GRAY_DARK, FONT_BOLD, "FFFFFF", 11
    else:  # data
        h_fill, h_font, h_color, h_size = GRAY_LIGHT, FONT_REG, "000000", 12
    
    for ci, h in enumerate(headers):
        c = tbl.rows[0].cells[ci]
        set_cell_shading(c, h_fill); set_cell_border(c)
        set_cell_text(c, h, font_size=h_size, bold=False, color=h_color,
                      font_name=h_font, align=WD_ALIGN_PARAGRAPH.CENTER)
    
    # 데이터
    for ri, (label, vals) in enumerate(rows_data, 1):
        cells = tbl.rows[ri].cells
        for c in cells: set_cell_border(c)
        set_cell_text(cells[0], label, font_size=10, bold=False, color="000000",
                      font_name=FONT_LIGHT, align=WD_ALIGN_PARAGRAPH.LEFT)
        for ci, v in enumerate(vals, 1):
            if ci >= len(col_widths_cm): break
            align = WD_ALIGN_PARAGRAPH.RIGHT if any(c in v for c in "0123456789−+") and v != "—" else WD_ALIGN_PARAGRAPH.CENTER
            set_cell_text(cells[ci], v, font_size=10, bold=False, color="000000",
                          font_name=FONT_LIGHT, align=align)
    return tbl
```

### 11-10. 후처리 — 표 내부 들여쓰기 강제 0 (★ 자동 글머리표 방지)

```python
for tbl in tree.iter(Q('tbl')):
    for tc in tbl.iter(Q('tc')):
        for p in tc.iter(Q('p')):
            pPr = p.find(Q('pPr')) or etree.SubElement(p, Q('pPr'))
            # numPr 제거
            numPr = pPr.find(Q('numPr'))
            if numPr is not None: pPr.remove(numPr)
            # ind 0 강제
            ind = pPr.find(Q('ind'))
            if ind is not None: pPr.remove(ind)
            ind_new = etree.SubElement(pPr, Q('ind'))
            ind_new.set(Q('left'), '0')
            ind_new.set(Q('firstLine'), '0')
            ind_new.set(Q('hanging'), '0')
```


## 12. ★★★ 본문 문체 규칙 (필수) ★★★ — 2026.05 신규

**Why:** 사용자가 "본 감정인은 ... 정밀 재검토한 결과 ... 채택합니다" 식 표현을 "제3자가 쓰는 것 같은" 거리감으로 명시 거부.

### 12-1. 첫 문장 시작 — 「이번 피고가...」/「검토결과,...」 권장
- ❌ "본 감정인은 피고가 의견서에서 제기한 ... 정밀 재검토한 결과 ... 인용합니다."
- ✓ "이번 피고가 의견서에서 제기한 ... 를 검토한 결과, ... 본 감정인은 이를 인용합니다."
- ✓ "검토결과, ... 임을 확인하였습니다."

### 12-2. 「본 감정인은」 위치 — 결론·행위 동사 직전
- 가급적 문장 첫머리 X
- "검토결과를 확인하였고, 본 감정인은 이를 채택합니다" 처럼 동사 앞에 둠
- 한 문단에 1회 이내

### 12-3. 거리감 부사 제거
- ❌ "정밀 재검토한 결과" → ✓ "검토한 결과" / "검토결과"
- ❌ "정밀히 분석한 결과" → ✓ "분석한 결과"
- ❌ "면밀히 검토한 결과" → ✓ "검토하니" / "검토 결과"

### 12-4. 신청자 호칭
- ❌ "피고 의견서가 제시한" (제3자 시점)
- ✓ "이번 피고가 의견서에서 제시한" / "이번 피고가 의견서에서 제기한"

### 12-5. 결론·행위 동사 — 능동형 경어체
- ✓ "본 감정인은 ~ 인용합니다 / 채택합니다 / 회보합니다 / 시정합니다"
- ✓ "~을 확인하였습니다 / 산출하였습니다 / 판단하였습니다"
- ❌ 피동형 종결 ("~로 판단됩니다", "~이 확인됩니다", "~로 산출되었습니다")

### 12-6. 변경 예시
**[변경 전]** 본 감정인은 피고가 의견서에서 제기한 본 감정 ES 산식의 2가지 오류를 정밀 재검토한 결과, 두 오류 모두 합리적이라고 판단하여 이를 인용합니다.

**[변경 후]** 이번 피고가 의견서에서 제기한 본 감정 ES 산식의 2가지 오류 — ① ..., ② ... — 를 검토한 결과, 두 오류 모두 합리적임을 확인하였고, 본 감정인은 이를 모두 인용합니다.


---

## 13. ★ 사건번호 표기 규칙 — 2026.05 신규

표지·제출문의 사건정보 첫 줄에서 **법원명은 생략**할 수 있다(법원명은 표지·제출문 마지막 「귀중」 부분에 명시되므로 중복 회피).

- ❌ "사 건 : 서울중앙지방법원 2024가단5320010 공사대금"
- ✓ "사 건 : 2024가단5320010 공사대금"

표지·제출문 양쪽 모두 위 규칙 적용. 「귀중」 부분(예: "서울중앙지방법원 제901민사단독 귀중")은 그대로 법원명 명시.


---

## 14. ★ 본문 항목 번호 체계 — 2026.05.07 신규

회보서 본문 내 부 항목 나열 시 번호 체계는 다음 순서로 한정한다:

```
1)  →  ①  →  가.
```

- **1차 레벨** (한 문단 내 핵심 부 항목): `1) 2) 3) 4)` — 괄호 닫기 형태
- **2차 레벨** (1차 레벨의 하위·강조용): `① ② ③ ④ ⑤` — 원 안 숫자
- **3차 레벨** (드물게): `가. 나. 다.` — 한글 자모

❌ `(i) (ii) (iii)` 라틴 숫자 사용 금지 — 한국 법률 문서 표준 아님
❌ `(1) (2)` 양쪽 괄호 형태 금지 — `1)` 단일 괄호로 통일

## 15. ★ 사항 헤더 — 단순화 (2026.05.07)

사항 헤더는 「감정 보완 사항 가.」, 「감정 보완 사항 나.」 만 표기. 뒤 부제 문장 생략.

- ❌ "감정 보완 사항 가.   2025. 12. 12. 감정서 및 2026. 1. 23. 감정보완회보서 관련 — 물가변동 ES 산정"
- ✓ "감정 보완 사항 가."

부제는 박스(질의 인용 박스)에서 신청서 원문 그대로 표시.

## 16. ★ 표 제목(캡션) 양식 — 2026.05.07 신규

- 위치: 표 직전 paragraph
- 정렬: **가운데 정렬** (`<w:jc w:val="center"/>`)
- 폰트: **에이투지체 4 Regular**
- 크기: **12pt**
- 굵기: 보통 (Bold 아님)
- 형태: 「표 가-1  본 감정 ES 사항 2. 3개 시나리오 비교」 — `[ ]` 같은 점 표기 제거

## 17. ★ 종합 변경표 위치 — 2026.05.07 신규

본 회보로 인한 「감정금액 종합 변경표」는 **요약표 직후**에 배치 (앞쪽). 본문 마지막의 종합표는 삭제.

- 표 컬럼: 「감정 항목 / 원감정(1차) / 본 회보(피고N차) / 차 액」
- 행: 추가공사비 / 물가변동 ES / 하자보수 공용부 / 하자보수 추가 / 종합 합계
- 위치: 「감정의견 요약표」 → **종합 변경표** → 사항 가. → 사항 나.

이상 §11~§17 규칙은 appraisal-qa-supplement / appraisal-supplement-report / appraisal-draft 모든 회보·감정서 작성 시 일관 적용한다.

---

## 18. ★ 자동 글머리표(numPr) 박멸 — 2026.05.07 v3

워드의 자동 글머리표 기능 때문에 표 캡션 paragraph 앞에 점(•)이 자동 표시되는 경우가 있다. 이를 박멸하기 위해 후처리 시 **모든 `<w:p>`의 `<w:numPr>` element를 강제 제거**한다.

```python
for p in tr.iter(Q('p')):
    pPr = p.find(Q('pPr'))
    if pPr is not None:
        num = pPr.find(Q('numPr'))
        if num is not None: pPr.remove(num)
```

이 후처리는 본문·표·캡션·헤더 모두에 일괄 적용. paragraph 자체의 텍스트 내용·스타일은 영향 없음.

## 19. ★ 표 라벨 hanging indent — 2026.05.07 v3

표 첫 컬럼(라벨)이 `①·②·③·④·⑤·⑥·⑦·⑧·⑨·⑩` 으로 시작할 때 자동으로 hanging indent 적용:

```python
ind.set(Q('left'), '300')      # 약 0.5cm
ind.set(Q('hanging'), '300')
ind.set(Q('firstLine'), '0')
```

효과:
- 첫 줄: `① 추가공사비 (감정사항`
- 둘째 줄: ` ` ` ` ` `추가공사비 (감정사항` ← `①` 다음 위치로 들여쓰기

다른 셀(헤더·숫자·일반 라벨)은 들여쓰기 0 유지.

## 20. ★ 강조 기호 ★ 사용 금지 — 2026.05.07 v3

❌ 라벨에 `★` 기호 사용 금지 (예: `★ ④ 하자보수 — 추가 6건`)
✓ 강조는 굵기·색·헤더 위치로만 (예: `④ 하자보수 — 추가 6건 (본 회보 추가)`)

요약표·종합 변경표·차수별 산정표 등 모든 표의 라벨에 ★ 기호 사용 X.

## 21. ★ 요약표 빈 행 제거 — 2026.05.07 v3

요약표(템플릿 4행 구조)에서 사용 행이 3개 이하인 경우, **마지막 빈 행은 element 자체를 제거**한다 (텍스트만 비우면 빈 행이 잔존).

```python
if len(t1.rows) >= 4:
    row4 = t1.rows[3]
    row4._element.getparent().remove(row4._element)
```

이상 §11~§21 규칙은 appraisal-qa-supplement / appraisal-supplement-report / appraisal-draft 모든 회보·감정서 작성 시 일관 적용한다.

---

## 22. ★ 표 번호 — 연번 통일 (2026.05.07 v4)

표 캡션의 번호는 사항 분류(가-1·가-2·나-1)가 아닌 **전체 연번**으로 한다.

- ❌ "표 가-1  본 감정 ES 3개 시나리오 비교" / "표 나-1  하자보수 변경표"
- ✓ "표 1.   본 감정 ES 3개 시나리오 비교" / "표 8.   하자보수 변경표"

본문에서 표를 인용할 때도 「표 1」, 「표 2」, ..., 「표 8」 식으로 일관 표기.
요약표 직후의 종합 변경표는 별도 표 번호 없이 「본 회보로 인한 감정금액 종합 변경표」 캡션만.

## 23. ★ 본문 paragraph 후처리 금지 (★★★ 절대 규칙)

후처리 시 **본문 paragraph(표 외부)에 indent·numPr 변경 절대 금지**. 본문은 사용자가 작성한 그대로 보존.

```python
# ✓ 표 안만 처리
table_p_set = set()
for tbl in tr.iter(Q('tbl')):
    for p in tbl.iter(Q('p')):
        table_p_set.add(id(p))

for p in tr.iter(Q('p')):
    pPr = p.find(Q('pPr'))
    if pPr is None: continue
    # autoSpace는 모든 paragraph (한글 가독성)
    if pPr.find(Q('autoSpaceDE')) is None:
        pPr.insert(0, etree.Element(Q('autoSpaceDE')))
    if pPr.find(Q('autoSpaceDN')) is None:
        pPr.insert(0, etree.Element(Q('autoSpaceDN')))
    # numPr·ind 변경은 표 안 paragraph에만
    if id(p) in table_p_set:
        num = pPr.find(Q('numPr'))
        if num is not None: pPr.remove(num)
        # ind는 셀별 별도 처리
```

본문 paragraph에 numPr·ind 강제 변경 시 사용자가 작성한 들여쓰기·자동 글머리표(필요한 경우)가 사라져 본문이 깨진다는 사용자 클레임 발생.
**autoSpace + NBSP만 본문에 적용.** 그 외 어떠한 paragraph 속성도 본문에서 강제 변경 금지.

이상 §11~§23 규칙은 appraisal-qa-supplement / appraisal-supplement-report / appraisal-draft 모든 회보·감정서 작성 시 일관 적용한다.

---

## 24. ★ 표 셀 vertical alignment — 가운데 정렬 강제 (2026.05.07 v5)

모든 표 셀의 vertical alignment를 가운데로 강제하여 텍스트가 셀 위쪽에 치우치지 않도록 함.

```python
for tc in tbl.iter(Q('tc')):
    tcPr = tc.find(Q('tcPr'))
    if tcPr is None:
        tcPr = etree.SubElement(tc, Q('tcPr'))
        tc.insert(0, tcPr)
    vAlign = tcPr.find(Q('vAlign'))
    if vAlign is not None: tcPr.remove(vAlign)
    vAlign = etree.SubElement(tcPr, Q('vAlign'))
    vAlign.set(Q('val'), 'center')
```

데이터 표·요약표·질의박스·변경표 등 모든 표에 일괄 적용. 셀 높이가 자동 조정되더라도 텍스트가 셀 정중앙에 위치.

## 25. ★ 종합 변경표 첫 컬럼 헤더 텍스트 명시

종합 변경표의 첫 컬럼 헤더는 「감정 항목」으로 명시. 빈 칸으로 두지 말 것.

- 헤더 행 첫 셀 텍스트: `감정 항목`
- 폰트: 에이투지체 4 Regular 12pt + 가운데 정렬 + 검정
- 음영: `#D9D9D9` (데이터 표 헤더 양식)

---

## 26. ★★★ 인접 표 사이 빈 paragraph 강제 삽입 — 표 합쳐짐 방지 (2026.05.07 v6)

워드(.docx)는 두 `<w:tbl>`이 paragraph 없이 인접하면 **하나의 표로 자동 합쳐 표시**한다. 이 때문에 종합 변경표와 질의 박스가 합쳐져 컬럼이 어그러지는 버그가 발생한다.

후처리에서 모든 인접 표 사이에 빈 paragraph를 강제 삽입하여 분리:

```python
body = tr.find(Q('body'))
children = list(body)
for i in range(len(children) - 1):
    cur = children[i]
    nxt = children[i+1]
    if cur.tag == Q('tbl') and nxt.tag == Q('tbl'):
        empty_p = etree.Element(Q('p'))
        pPr = etree.SubElement(empty_p, Q('pPr'))
        etree.SubElement(pPr, Q('autoSpaceDE'))
        etree.SubElement(pPr, Q('autoSpaceDN'))
        cur.addnext(empty_p)
```

이는 모든 회보서·감정서 docx 후처리에 반드시 포함. 표 사이에 캡션 paragraph가 있어도 후속 표가 또 인접한 경우 두 번째 표끼리 합쳐질 수 있음.

---

## 27. ★ 종합 변경표 첫 셀 헤더 — 「구분」 (2026.05.07 v8)

종합 변경표의 첫 컬럼 헤더는 짧게 「구분」으로 통일.

- ❌ "감정 항목" (너무 길면 첫 셀에 본문 텍스트 침투 시 헷갈림)
- ✓ "구 분" (짧고 명확)

## 28. ★ 종합 변경표 위/아래 빈 paragraph 명시 (표 합쳐짐 완전 차단)

종합 변경표 만들 때 위에 **빈 paragraph + 캡션 + 종합표 + 빈 paragraph** 구조로 명시 분리.

```python
# 요약표 다음
empty_after = insert_caption_after_anything(t1._element, "")
cap_z = insert_caption_after_anything(empty_after._element, "본 회보로 인한 감정금액 종합 변경표")
make_table(cap_z, ...)
```

후처리에서 인접 표 사이 빈 paragraph 삽입은 **반복 처리** (한 번 삽입 후에도 다른 인접 쌍이 발생할 수 있으므로 changed flag로 다 끝날 때까지 반복):

```python
changed = True
while changed:
    changed = False
    children = list(body)
    for i in range(len(children) - 1):
        if children[i].tag == Q('tbl') and children[i+1].tag == Q('tbl'):
            empty_p = etree.Element(Q('p'))
            pPr = etree.SubElement(empty_p, Q('pPr'))
            etree.SubElement(pPr, Q('autoSpaceDE'))
            etree.SubElement(pPr, Q('autoSpaceDN'))
            children[i].addnext(empty_p)
            changed = True
            break
```

이상 §11~§28 규칙은 appraisal-qa-supplement / appraisal-supplement-report / appraisal-draft 모든 회보·감정서에 일관 적용한다.

---

## 29. ★★★ 종합 변경표 다음에 페이지 break 강제 (★ 표 합쳐짐 완전 차단)

빈 paragraph만으로는 워드의 표 자동 병합이 일부 케이스에서 여전히 발생. 종합 변경표 직후에 **페이지 break paragraph 강제 삽입**으로 다음 페이지 시작 보장.

```python
# 종합 변경표(두 번째 표) 다음에 페이지 break paragraph
all_tables = [el for el in body if el.tag == Q('tbl')]
if len(all_tables) >= 2:
    second_table = all_tables[1]
    br_p = etree.Element(Q('p'))
    br_pPr = etree.SubElement(br_p, Q('pPr'))
    etree.SubElement(br_pPr, Q('autoSpaceDE'))
    etree.SubElement(br_pPr, Q('autoSpaceDN'))
    br_r = etree.SubElement(br_p, Q('r'))
    br_br = etree.SubElement(br_r, Q('br'))
    br_br.set(Q('type'), 'page')
    second_table.addnext(br_p)
```

종합표는 페이지 1(요약표 다음 페이지)에서 끝나고, 다음 페이지(2)부터 사항 가. 헤더·질의 박스 시작 → 표 절대 합쳐지지 않음.

---

## 30. ★★★ doc.tables 인덱스 충돌 방지 (★ 절대 규칙)

새 표를 doc.body 중간에 삽입하면 `doc.tables` 인덱스가 즉시 밀린다. 이후 코드에서 `doc.tables[N]`로 직접 접근 시 잘못된 표에 텍스트가 덮어씌워지는 치명적 버그가 발생한다.

**예시 — v25 버그:**
```python
# 1. 요약표 처리 (Table 1)
# 2. 종합 변경표 추가 → 새 Table 2가 됨, 원래 Table 2~4는 +1씩 밀림
# 3. 질의 박스 갱신
for i, q in enumerate(quotes):
    set_cell_text(doc.tables[i+1].rows[0].cells[0], q, ...)  # ❌ 종합표를 가. 질의 박스로 오인
```

**해결 — 표 추가 시 인덱스 +1 보정:**
```python
# 종합표 추가 후 — 질의 박스 갱신 시 인덱스 +1 명시 보정
for i, q in enumerate(quotes):
    set_cell_text(doc.tables[i+2].rows[0].cells[0], q, ...)  # ✓ +1 보정
```

**권장 — 인덱스 사용 자제, 표 객체 직접 참조:**
```python
# 표 만들 때 변수에 저장
total_table = make_table(...)
# 표 객체로 직접 접근
total_table.rows[0].cells[0]  # 인덱스 충돌 영향 없음
```

또는 **텍스트 기반 표 식별** (가장 안전):
```python
def find_table_by_first_cell(doc, prefix):
    for t in doc.tables:
        if t.rows[0].cells[0].text.strip().startswith(prefix):
            return t
    return None
```

## 31. ★ 종합 변경표 첫 셀 안전장치 — 후처리 「구 분」 복원

만일 표 인덱스 충돌로 종합 변경표 첫 셀에 본문 텍스트가 잘못 들어간 경우, 후처리에서 자동 복원:

```python
# 종합 변경표(두 번째 표) 첫 셀 안전장치
if len(d.tables) >= 2:
    second = d.tables[1]
    first_cell_text = second.rows[0].cells[0].text.strip()
    # 헤더가 "구 분", "감정 항목" 등 짧은 라벨이 아니면 비정상
    if not (first_cell_text.startswith("구") or 
            first_cell_text.startswith("감정 항목") or
            first_cell_text.startswith("번") or
            len(first_cell_text) < 20):
        # 헤더 강제 복원
        second.rows[0].cells[0].text = ""
        # set_cell_text(...)로 "구 분" 채움
```

**적용 범위**: 종합 변경표(요약표 직후 위치)에만 적용. 다른 표(질의 박스·데이터 표)에는 적용 금지.

---

## 32. ★ 모든 paragraph numPr 박멸 (★ 표 제목 점 박멸 강화)

캡션·본문·셀 등 **모든 paragraph**의 `<w:numPr>`를 후처리에서 강제 제거. 본문 paragraph에 적용 시 사용자가 작성한 자동 글머리표가 사라질 위험은 있으나, 자동 글머리표가 표 제목 앞에 점(•) 형태로 자동 생성되는 버그가 더 심각하므로 모든 paragraph numPr 박멸을 적용한다.

```python
for p in tr.iter(Q('p')):
    pPr = p.find(Q('pPr'))
    if pPr is None: continue
    num = pPr.find(Q('numPr'))
    if num is not None: pPr.remove(num)
```

## 33. ★ 모든 표 너비 통일 (16cm = 9072dxa)

```python
BODY_WIDTH_DXA = 9072
for tbl in tr.iter(Q('tbl')):
    tblPr = tbl.find(Q('tblPr')) or etree.SubElement(tbl, Q('tblPr'))
    tblW = tblPr.find(Q('tblW')) or etree.SubElement(tblPr, Q('tblW'))
    tblW.set(Q('w'), str(BODY_WIDTH_DXA))
    tblW.set(Q('type'), 'dxa')
    jc = tblPr.find(Q('jc')) or etree.SubElement(tblPr, Q('jc'))
    jc.set(Q('val'), 'center')
```

## 34. ★ 요약표 헤더 양식 — 데이터 표와 통일

요약표(첫 번째 표) 헤더를 데이터 표 양식과 동일하게:
- fill: `#D9D9D9` (연회색)
- 폰트: 에이투지체 4 Regular 12pt
- 글자색: 검정
- ❌ Bold 사용 금지
- 가운데 정렬

진한 회색(595959) + 흰색 굵게는 사용하지 않음. **모든 표 헤더가 동일 양식**.

---

## 35. ★★★ 표 폰트 크기 — 헤더 11pt / 본문 10pt (2026.05.07 v12)

기존 헤더 12pt(sz=24) / 본문 11pt(sz=22) 한 단계씩 낮춤:
- **헤더**: 11pt (sz=22) + 에이투지체 4 Regular + 검정 + Bold X
- **본문**: 10pt (sz=20) + 에이투지체 3 Light + 검정

코드 적용:
```python
target_sz = '22' if is_header else '20'
font_name = '에이투지체 4 Regular' if is_header else '에이투지체 3 Light'
sz.set(Q('val'), target_sz)
```

## 36. ★★★ shd 595959 박멸 — 모든 레벨 (셀·paragraph·run)

진한 회색 음영(`#595959`)이 cell 레벨 외에도 paragraph·run 레벨에 별도 적용되어 있어서 단순히 cell shd만 변경해도 글자 배경이 진한 회색으로 남는 버그 발생.

**해결**: 모든 `<w:shd fill="595959">`를 일괄 `D9D9D9`로 변환 + 모든 `<w:highlight>` 제거.

```python
for shd in tr.iter(Q('shd')):
    if shd.get(Q('fill')) == '595959':
        shd.set(Q('fill'), 'D9D9D9')
for hl in list(tr.iter(Q('highlight'))):
    hl.getparent().remove(hl)
```

또한 흰색 글자(`#FFFFFF`)도 일괄 검정으로:
```python
for color in tr.iter(Q('color')):
    if color.get(Q('val')) == 'FFFFFF':
        color.set(Q('val'), '000000')
```

## 37. ★ 표 폭 9000dxa 균등 분할

```python
PAGE_WIDTH = 9000  # 약 16cm
col_w = PAGE_WIDTH // n_cols

# tblGrid 균등
tblGrid = etree.Element(Q('tblGrid'))
for _ in range(n_cols):
    gc = etree.SubElement(tblGrid, Q('gridCol'))
    gc.set(Q('w'), str(col_w))

# 모든 셀 tcW 동일
tcW.set(Q('w'), str(col_w))
tcW.set(Q('type'), 'dxa')

# tblLayout fixed (자동 조정 X)
tblLayout.set(Q('type'), 'fixed')
```

## 38. ★ 셀 margin 통일

```python
tcMar = etree.SubElement(tcPr, Q('tcMar'))
for side, w_val in [('top','80'),('bottom','80'),('left','100'),('right','100')]:
    sm = etree.SubElement(tcMar, Q(side))
    sm.set(Q('w'), w_val); sm.set(Q('type'), 'dxa')
```

---

## 39. ★ 표 안 paragraph spacing after/before = 0 (★ 셀 안 텍스트 간격 통일)

표 안 paragraph는 워드 기본 단락 양식의 「간격 뒤 8pt」(spacing after=160 twentieths)가 자동 적용되어 셀 안 텍스트 간격이 어색하게 벌어진다. 모든 표 안 paragraph에 spacing after/before=0 강제.

```python
for tbl in tr.iter(Q('tbl')):
    for p in tbl.iter(Q('p')):
        pPr = p.find(Q('pPr'))
        if pPr is None:
            pPr = etree.SubElement(p, Q('pPr')); p.insert(0, pPr)
        spacing = pPr.find(Q('spacing'))
        if spacing is None: spacing = etree.SubElement(pPr, Q('spacing'))
        spacing.set(Q('after'), '0')
        spacing.set(Q('before'), '0')
        spacing.set(Q('line'), '276')  # 1.15 라인
        spacing.set(Q('lineRule'), 'auto')
```

본문 paragraph는 건드리지 않음 — 표 안 paragraph에만 적용.


---

## ★ 상위 규칙 연동 (자동 적용 — 2026.06 추가)

본 스킬로 감정 문서를 작성·검수할 때는 다음 두 상위 규칙 스킬을 항상 함께 적용한다.

- **appraisal-content-reconstruction** (내용 재구성): 템플릿의 본문 텍스트는 형식 예시일 뿐이며, 전제사실·원인분석·산출방법·결론은 이번 사건 증거와 감정 방법론(references/methodology_knowledge.md)으로 재작성한다. 사건명·금액만 바꾼 복사 금지.
- **court-report-format-lock** (서식 고정): 폰트·표·여백·번호체계 등 서식은 100% 유지한다.

원칙: "형식은 박제, 내용은 재작성."
