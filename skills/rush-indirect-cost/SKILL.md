---
name: rush-indirect-cost
description: "건설분쟁 감정에서 간접공사비(간접비) 및 돌관공사비(가속공사비, Rush Work Cost) 산정을 위한 전문 엑셀 시트를 자동 생성하고, 불인정항목 검증·감사를 수행하는 스킬. 4종 연동 엑셀(① 원가계산서, ② 노무비집계표+급여집계표(일할계산 수식 포함), ③ 경비집계표, ④ 영수증리스트)을 Python openpyxl로 생성하며, 특히 노무비의 월별 급여명세서 일할계산 수식(TRUNC(원본금액/해당월일수*중지일수,0))과 시트간 참조를 실제 엑셀 수식으로 구현한다. 또한 업로드된 지급내역 엑셀과 증빙 PDF를 분석하여 불인정 기준(기간 외 지급, 금액 불일치, 증빙 누락, 중복계상, 현장 외 비용/귀속 불분명)에 따른 검증·감사 보고서를 생성한다. '간접비 엑셀', '간접공사비 산정', '돌관공사비 엑셀', '돌관비 산정', '가속공사비', '원가계산서 만들어줘', '노무비집계표', '급여집계표', '경비집계표', '영수증리스트', '간접비 검증', '돌관비 감사', '불인정 항목', '일할계산', '공사중지 간접비', '공기연장 간접비', 'rush work cost', 'indirect cost excel' 등의 키워드가 나오면 이 스킬을 사용할 것. 감정서 본문 초안은 appraisal-draft 스킬을, 감정보완회보서는 appraisal-supplement-report 스킬을 사용할 것."
---

# 돌관공사비·간접공사비 전문 엑셀 산출 스킬

## 개요

이 스킬은 건설분쟁 감정에서 **간접공사비** 및 **돌관공사비(가속공사비)**를 산정하기 위한
전문 엑셀 워크북을 자동 생성하고, 지급내역의 정합성을 검증·감사하는 통합 시스템이다.

### ★ 핵심 금액기준 (전 모드 공통, 최우선 적용) ★

| 항목 | 기준 | 설명 |
|------|------|------|
| **급여(노무비)** | **세전 지급총액** | 급여명세서 "지급액 계" = 기본급 + 제수당 (공제 전 금액). 세후(실수령액)가 아님에 주의. |
| **경비** | **부가세(VAT) 제외 금액** | 과세항목: `=TRUNC(사용금액/1.1, 0)`, 비과세항목(지급임차료·세금과공과·보증수수료): 사용금액 그대로 |
| **4대보험(근로자공제분)** | **경비 항목으로 계상** | 급여명세서 공제란의 국민연금·건강보험·장기요양·고용보험 |
| **4대보험(사용자부담분)** | **승률계상** | 산재보험·고용보험 사업주부담분은 요율로 산출 |
| **퇴직급여충당금** | **상용직만 적용** | `=TRUNC(급여합계/12, 0)`, 일용직은 제외 |

> **급여 = 세전 지급총액**이란: 급여명세서에서 "지급액 계" 항목 그대로 사용.
> 소득세·주민세·4대보험 등 공제 항목을 차감하기 **전**의 금액이다.
> 실수령액(차인지급액)을 사용하면 안 된다.

### 두 가지 모드

| 모드 | 트리거 키워드 | 출력물 |
|------|-------------|--------|
| **MODE-A: 엑셀 생성** | '엑셀 만들어줘', '산정표', '집계표' | 4종 연동 엑셀 워크북 (.xlsx) |
| **MODE-B: 검증·감사** | '검증', '감사', '불인정', '분석' | 불인정 리스트 + 사유별 합계 + 감정서 요약문 |

### 간접비 vs 돌관비 자동 판별

| 구분 | 간접공사비 | 돌관공사비 |
|------|----------|----------|
| 원인 | 공사중지/공기연장 | 공기만회/돌관작업 |
| 기간 | 중지기간(복수 가능) | 돌관작업 수행기간 |
| 핵심 비목 | 간접노무비+경비+승률+관리비+이윤 | 야간·휴일할증+추가투입인력+장비 |
| 불인정 기준5 | 현장 외 비용(본사/타현장) | 귀속 불분명(돌관 키워드 미포함) |
| 키워드 | 공사중지, 공기연장, 간접비 | 돌관, 공기만회, 야간, 휴일, 철야 |

사용자 입력에서 위 키워드를 감지하여 자동으로 유형을 판별한다.
명시적 지정이 없으면 사용자에게 확인한다.

---

## MODE-A: 4종 엑셀 자동 생성

### 사전 준비

**반드시 xlsx 스킬의 SKILL.md를 먼저 읽을 것:**
```
view /mnt/skills/public/xlsx/SKILL.md
```

### STEP 1: 매개변수 수집

사용자로부터 다음 정보를 수집한다 (대화 또는 업로드 파일에서 추출):

```python
PARAMS = {
    'PROJECT_NAME': '',          # 프로젝트명
    'CASE_NUMBER': '',           # 사건번호
    'COST_TYPE': '',             # 'indirect' 또는 'rush'
    'SURVEY_PERIOD': {           # 조사기간
        'start': 'YYYY-MM-DD',
        'end': 'YYYY-MM-DD',
        'days': 0
    },
    'SUSPENSION_PERIODS': [      # 중지기간(간접비) 또는 돌관기간(돌관비)
        {'label': '1차', 'start': '', 'end': '', 'days': 0},
        {'label': '2차', 'start': '', 'end': '', 'days': 0},
    ],
    'EMPLOYEES': [               # 현장 인력 목록
        {
            'name': '',
            'position': '',
            'dispatch_date': None,   # 파견일 (있는 경우)
            'concurrent_ratio': 1.0, # 겸직비율 (기본 1.0, 겸직 시 0.5)
            'monthly_data': {        # 월별 급여 데이터
                'YYYY-MM': {
                    'salary': 0,     # ★ 세전 지급총액 (급여명세서 "지급액 계", 공제 전 금액). 실수령액 아님!
                    'national_pension': 0,
                    'health_insurance': 0,
                    'employment_insurance': 0,
                    'long_term_care': 0,  # 장기요양보험 (있는 경우)
                }
            }
        }
    ],
    'EXPENSES_MONTHLY': {        # 월별 경비 데이터
        'YYYY-MM': {
            '지급임차료': {'used': 0, 'taxable': False},
            '수도광열비': {'used': 0, 'taxable': True},
            '복리후생비': {'used': 0, 'taxable': True},
            '소모품비': {'used': 0, 'taxable': True},
            '여비교통비': {'used': 0, 'taxable': True},
            '세금과공과': {'used': 0, 'taxable': False},
            '도서인쇄비': {'used': 0, 'taxable': True},
            '지급수수료': {'used': 0, 'taxable': True},
            '보증수수료': {'used': 0, 'taxable': False},
        }
    },
    'GUARANTEE_FEES': [],        # 보증수수료 개별 내역 [{type, base_amount, period, month, fee, in_survey}]
    'RECEIPTS': [],              # 영수증 개별 내역 (F열=원본금액, G열=과세구분, H열=적용금액수식)
    'RATES': {                   # 승률·요율
        'industrial_accident': 0.0405,  # 산재보험료율
        'employment_employer': 0.0088,  # 고용보험료(사업주)율
        'general_admin': 0.049,         # 일반관리비율
        'profit': 0.107318,             # 이윤율
        'vat': 0.1,                     # 부가가치세율
    },
}
```

### STEP 2: 엑셀 생성 — 시트 구조

하나의 워크북에 다음 시트들을 생성한다:

#### Sheet 1: `원가계산서`
> 참조: `references/sheet1_cost_statement.md`

#### Sheet 2-1: `{N}차_간접노무비_산정표`
> 참조: `references/sheet2_labor_summary.md`

#### Sheet 2-2: `급여집계표_{N}차`  (원본 급여 데이터)
> 참조: `references/sheet2_labor_summary.md`

#### Sheet 2-3: `급여집계표_{N}차_(일할)` (일할계산 수식 적용)
> 참조: `references/sheet2_labor_summary.md`

#### Sheet 3: `경비집계표`
> 참조: `references/sheet3_expense_summary.md`
> 컴팩트 1행 레이아웃 (적용금액만 표시, 사용금액/적용금액 2행 구조 폐기)

#### Sheet 3-1: `숙소_상세` (지급임차료 상세)
> 인원별·월별 임대료, 시작월/종료월 일할계산 수식 포함

#### Sheet 3-2: `수도광열비_상세` (수도광열비 상세)
> 항목별(전기·수도·가스 등) 월별 금액, 종료월 일할계산 행 분리

#### Sheet 3-3: `보증수수료` (보증수수료 상세)
> 보증종류별 보험료·귀속월·조사기간해당 여부, SUMPRODUCT 참조용

#### Sheet 4+: `영수증리스트_{YY.MM}` (월별 영수증 리스트)
> 참조: `references/sheet4_receipt_list.md`
> G열(과세구분) + H열(적용금액 수식) 포함, 경비집계표 SUMIF 참조 대상

### STEP 3: 수식 규칙 (전체 공통)

**[절대 규칙] 모든 계산은 엑셀 수식으로 구현한다. Python으로 계산하여 값만 넣지 않는다.**

#### 일할계산 수식 패턴 (3가지)

```
패턴 A — 표준 일할 (해당월 전체 근무):
  =TRUNC(원본시트!셀/해당월일수*중지일수, 0)
  예: =TRUNC(급여집계표_1차!C2/28*20, 0)

패턴 B — 파견일 기준 일할 (월 중간 입사/퇴사):
  =TRUNC(원본시트!셀/해당월일수*실근무일수, 0)
  예: =TRUNC(급여집계표_1차!E10/30*16, 0)

패턴 C — 겸직자 (급여의 N분의 1 적용):
  =TRUNC(원본시트!셀/겸직비율분모, 0)
  예: =TRUNC(급여집계표_1차!C70/2, 0)
```

#### 일수 계산 규칙

- 각 월의 일수는 해당월의 실제 역일수(28/29/30/31)를 사용
- 중지기간이 월 중간에 시작/종료되면 해당월의 중지일수만 적용
- 파견일이 있는 인력은 파견일 이전 월의 데이터를 0 또는 빈 셀로 처리

#### 크로스-시트 참조 패턴 (경비집계표 핵심)

경비집계표의 모든 금액 셀은 원본 데이터 시트를 엑셀 수식으로 직접 참조해야 한다.
감정인이 셀을 클릭하면 원본까지 추적 가능해야 하기 때문이다.

```
지급임차료:  ='숙소_상세'!{월열}{합계행}              ← 비과세, 직접참조
수도광열비:  =TRUNC('수도광열비_상세'!{월열}{합계행}/1.1, 0)  ← 과세, VAT 제외
영수증 비목: =SUMIF('영수증리스트_{월}'!C$3:C${끝},$A{행},'영수증리스트_{월}'!H$3:H${끝})
보증수수료:  =SUMPRODUCT((LEFT(보증수수료!E$4:E$11,7)="YYYY.MM")*(보증수수료!G$4:G$11="O")*보증수수료!F$4:F$11)
```

영수증리스트 SUMIF에서 **H열(적용금액)**을 참조함에 주의.
H열에서 이미 개별 건 단위로 VAT 제외 처리가 완료되어 있으므로,
경비집계표에서는 추가 VAT 처리가 불필요하다.

#### 기타 수식 패턴

```
퇴직급여충당금: =TRUNC(급여합계/12, 0)
VAT 제외 적용금액: =TRUNC(사용금액/1.1, 0)  (과세 항목)
비과세 적용금액: =사용금액  (지급임차료, 세금과공과, 보증수수료)
승률계상: =TRUNC(간접노무비소계*요율, 0)
일반관리비: =TRUNC((직접비+간접노무비+경비)*요율, 0)
이윤: =TRUNC((간접노무비+경비+일반관리비)*요율, 0)
```

### STEP 4: 서식·스타일

```python
# 공통 서식 규칙
STYLES = {
    'header_font': Font(name='맑은 고딕', bold=True, size=10),
    'data_font': Font(name='맑은 고딕', size=10),
    'number_format': '#,##0',        # 금액
    'rate_format': '0.0000',         # 요율
    'percent_format': '0.00%',       # 비율
    'header_fill': PatternFill('solid', fgColor='D9E2F3'),  # 연한 파란색
    'subtotal_fill': PatternFill('solid', fgColor='E2EFDA'), # 연한 초록색
    'total_fill': PatternFill('solid', fgColor='FFF2CC'),    # 연한 노란색
    'border': Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    ),
}
```

### STEP 5: 저장 및 검증

```bash
# 1. 워크북 저장
wb.save('/home/claude/output.xlsx')

# 2. LibreOffice로 수식 재계산 (필수)
python /mnt/skills/public/xlsx/scripts/recalc.py /home/claude/output.xlsx

# 3. 에러 확인 후 수정 → 재계산 반복

# 4. 최종 파일을 outputs로 이동
cp /home/claude/output.xlsx /mnt/user-data/outputs/
```

---

## MODE-B: 불인정항목 검증·감사

### 트리거 조건

사용자가 지급내역 엑셀 + (선택) 증빙 PDF를 업로드하고,
'검증', '감사', '불인정', '분석' 등의 키워드를 사용하면 이 모드가 활성화된다.

### STEP 1: 매개변수 설정

```python
AUDIT_PARAMS = {
    'PROJECT_NAME': '',
    'COST_TYPE': 'indirect',  # 또는 'rush'
    'START_DATE': None,       # 인정기간 시작일
    'END_DATE': None,         # 인정기간 종료일
    'STANDARD_FIELDS': [
        '지급일자', '항목명', '세부항목',
        '지급금액', '청구금액', '비고', '증빙파일명'
    ],
    # 간접비 전용
    'OFFSITE_KEYWORDS': ['본사', '타현장', '간접(본사)'],
    # 돌관비 전용
    'RUSH_WORK_KEYWORDS': [
        '돌관', '돌관공사', '공기만회', '돌관작업',
        '야간', '야간작업', '휴일', '휴일작업',
        '연장', '연장작업', '철야'
    ],
}
```

### STEP 2: 데이터 로드 및 표준화

```python
# 1. 업로드된 모든 Excel 파일 로드
# 2. VAT 처리: '부가세 포함' 시트/파일 기준으로 지급금액 구성
# 3. 모든 시트를 단일 DataFrame으로 병합
# 4. 컬럼명을 STANDARD_FIELDS로 표준화
# 5. 지급일자 → datetime, 금액 → numeric 변환
# 6. 업로드된 PDF 파일명 리스트 생성 (정규화)
```

### STEP 3: 불인정 기준 순차 적용

**5단계 검증을 순차적으로 적용한다 (먼저 발견된 사유 우선):**

| 순서 | 기준 | 불인정사유 | 불인정금액 |
|------|------|----------|----------|
| 1 | **기간 외 지급** | 지급일자가 인정기간 밖 | 지급금액 전액 |
| 2 | **금액 불일치** | 청구금액 ≠ 지급금액 (±1원 허용) | abs(차액) |
| 3a | **증빙 누락 (일자)** | 지급일자 NaT | 지급금액 전액 |
| 3b | **증빙 누락 (파일명)** | 증빙파일명 빈값 | 지급금액 전액 |
| 3c | **증빙 누락 (파일)** | 증빙파일명이 PDF 리스트에 없음 | 지급금액 전액 |
| 4 | **중복계상** | [지급일자,항목명,지급금액] 중복 | 지급금액 전액 |
| 5-간접 | **현장 외 비용** | 비고에 OFFSITE_KEYWORDS 포함 | 지급금액 전액 |
| 5-돌관 | **귀속 불분명** | 항목명·세부항목·비고에 RUSH_WORK_KEYWORDS 미포함 | 지급금액 전액 |

### STEP 4: 결과물 생성 (3종)

#### ① 불인정 지급내역 리스트 (마크다운 표)

```
| 지급일자 | 항목 | 세부항목 | 지급금액 | 청구금액 | 불인정금액 | 불인정사유 | 증빙파일명 | 비고 |
```

#### ② 불인정 사유별 합계 (마크다운 표)

```
| 불인정사유 | 금액합계(원) | 비율(%) |
| ...       | ...         | ...    |
| **총계**  | **(합계)**  | **100.0%** |
```
→ 비율 합계가 100%인지 반드시 검증

#### ③ 감정서 요약문 (명사형 종결체)

```
제목: '[PROJECT_NAME]' {기간유형}({시작일}~{종료일}) 비용 감정 결과

- 총 [X]건, [총 불인정금액]원의 불인정 항목 식별됨.
- 주요 불인정 사유: '[1위 사유]'([금액]원, [비율]%), '[2위 사유]'([금액]원, [비율]%)

주요 감정 의견:
- **기간 외 지급**: [구체적 사례] 등, 총 [합계]원 차감
- **{유형별 기준5}**: [구체적 사례] 등, 총 [합계]원 불인정
- **증빙 및 중복**: [구체적 사례] 등, 총 [합계]원 감액

*상기 금액은 제출된 자료만을 근거로 산정된 것임.*
```

---

## 감정사항 본문 내부 구조 규칙 (감정서 초안 연계 시 적용)

이 스킬의 산출 결과(원가계산서, 노무비·경비 집계표 등)를 감정서 본문에 편입할 때, 또는 MODE-B 감정서 요약문을 작성할 때, 각 감정사항의 본문 구조는 다음을 따른다.

감정신청 내용(원문)과 감정인의 답변을 ①② 같은 동일 번호 체계로 병렬 나열하지 않는다. 감정신청 내용은 번호 없이 바로 기재하고, 그 아래 **"감정인 답변"**을 제목체로 분리한 뒤 아라비아 숫자(1, 2, 3...)로 답변을 전개한다.

```
감정사항 N. [감정사항 제목]

(감정신청 내용 — 번호 없이 원문 그대로)

감정인 답변              ← 제목체(Heading)

1. 사실관계 확인
   가. ...
2. 감정의견
   가. ...
3. 소결
   ...
```

이 구조는 appraisal-draft 스킬의 "감정사항 본문 내부 구조 규칙"과 동일하며, 간접비·돌관공사비 감정사항에도 동일하게 적용된다.

---

## 수식 상세 참조

각 시트의 상세 수식 사양은 이 스킬 디렉토리의 참조 파일을 참조한다:

| 파일 | 내용 |
|------|------|
| `sheet1_cost_statement.md` | 원가계산서 시트 구조 및 수식 |
| `sheet2_labor_summary.md` | 노무비집계표 + 급여집계표 + 일할계산 수식 |
| `sheet3_expense_summary.md` | 경비집계표 (컴팩트 1행 레이아웃, 크로스-시트 참조 수식, 보증수수료 포함) |
| `sheet4_receipt_list.md` | 영수증리스트 (G열 과세구분 + H열 적용금액 수식, 숙소·수도광열비·보증수수료 상세 시트) |

---

## Print-Ready Page Setup (모든 엑셀 파일 필수)

엑셀 파일을 생성하거나 수정할 때, 모든 시트에 인쇄 설정을 적용한다. 인쇄하면 바로 깔끔하게 나와야 하기 때문이다. 저장 직전에 아래 함수를 모든 워크시트에 호출한다.

```python
from openpyxl.worksheet.page import PageMargins
from openpyxl.worksheet.properties import WorksheetProperties, PageSetupProperties

def apply_print_settings(ws, title_rows="$1:$1"):
    """모든 엑셀 시트에 적용하는 표준 인쇄 설정.
    title_rows: 페이지마다 반복할 행 (예: "$1:$1", "$1:$2", "$1:$3")
    """
    if ws.sheet_properties is None:
        ws.sheet_properties = WorksheetProperties()
    if ws.sheet_properties.pageSetUpPr is None:
        ws.sheet_properties.pageSetUpPr = PageSetupProperties()
    ws.sheet_properties.pageSetUpPr.fitToPage = True

    ws.page_setup.fitToWidth = 1   # 가로 1페이지 맞춤
    ws.page_setup.fitToHeight = 0  # 세로는 자동
    ws.page_setup.paperSize = 9    # A4
    ws.page_setup.orientation = "landscape" if ws.max_column >= 7 else "portrait"

    ws.page_margins = PageMargins(
        left=0.5, right=0.5, top=0.75, bottom=0.75,
        header=0.3, footer=0.3
    )
    ws.print_title_rows = title_rows
```

### 적용 시점 및 방법

```python
# 워크북 저장 직전에 모든 시트에 적용
for ws in wb.worksheets:
    row1_filled = sum(1 for c in ws[1] if c.value) if ws.max_row >= 1 else 0
    row2_filled = sum(1 for c in ws[2] if c.value) if ws.max_row >= 2 else 0
    # 1행이 제목(1~2셀만 값), 2행이 컬럼 헤더(3셀 이상)이면 "$1:$2"
    title_rows = "$1:$2" if (row1_filled <= 2 and row2_filled >= 3) else "$1:$1"
    apply_print_settings(ws, title_rows)
wb.save('output.xlsx')
```

### 표 바깥 서식 클리어

데이터가 없는 셀에 배경색만 남아있으면 인쇄 시 불필요한 색 영역이 출력된다.

```python
from openpyxl.styles import PatternFill
NO_FILL = PatternFill(fill_type=None)
for ws in wb.worksheets:
    real_max_row = max((c.row for row in ws.iter_rows() for c in row if c.value), default=0)
    real_max_col = max((c.column for row in ws.iter_rows() for c in row if c.value), default=0)
    for row in ws.iter_rows(max_row=ws.max_row, max_col=ws.max_column):
        for cell in row:
            if (cell.row > real_max_row or cell.column > real_max_col):
                if cell.fill and cell.fill.fill_type and cell.fill.fill_type != 'none':
                    cell.fill = NO_FILL
```