# rush-indirect-cost — 세부 기준

> [SKILL.md](../SKILL.md)에서 분리한 세부 기준이다(공통규칙 규칙 4). 내용은 원문 그대로 옮겼다.

## STEP 1: 매개변수 수집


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

## STEP 2: 엑셀 생성 — 시트 구조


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

## STEP 3: 수식 규칙 (전체 공통)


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

## STEP 4: 서식·스타일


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
