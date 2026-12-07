# Sheet 3: 경비집계표

## 개요

경비집계표는 조사기간 내 발생한 간접경비를 비목별·월별로 집계하는 시트다.
모든 금액은 **적용금액(VAT 제외)** 기준 단일행으로 표시하며,
각 셀은 원본 데이터 시트(영수증리스트, 숙소_상세, 수도광열비_상세, 보증수수료 등)를
**엑셀 수식으로 직접 참조**하여 추적 가능성(traceability)을 확보한다.

## 레이아웃 (컴팩트 1행 구조)

```
     A            B         C         ...       {마지막월}   합계       비고
─────────────────────────────────────────────────────────────────────────────
R1   간접비(경비) 집계표
R2   * 집계기간 : {시작}~{종료}                                    (VAT제외/원)
R3   구   분      {월1}     {월2}     {월3}     ...{월N}     합 계   비 고
─────────────────────────────────────────────────────────────────────────────
R4   지급임차료    [수식]    [수식]    ...                    =SUM    숙소_상세
R5   수도광열비    [수식]    [수식]    ...                    =SUM    수도광열비_상세
R6   복리후생비    [수식]    [수식]    ...                    =SUM    영수증리스트
R7   소모품비      [수식]    [수식]    ...                    =SUM    영수증리스트
R8   여비교통비    [수식]    [수식]    ...                    =SUM    영수증리스트
R9   세금과공과    [수식]    [수식]    ...                    =SUM    영수증리스트
R10  보증수수료    [수식]    [수식]    ...                    =SUM    보증수수료
─────────────────────────────────────────────────────────────────────────────
R11  합   계      =SUM     =SUM      ...                    =SUM
─────────────────────────────────────────────────────────────────────────────
```

이전의 사용금액/적용금액 2행 구조를 폐기하고, 적용금액만 1행으로 표시한다.
열 수가 절반으로 줄어 가독성이 좋고, 병합 셀이 불필요하다.

## 비목별 수식 소스

각 비목은 데이터 원본 시트가 다르므로 수식 패턴이 비목마다 다르다.
감정인이 셀을 클릭하면 원본 데이터까지 추적할 수 있도록 하는 것이 목적이다.

### 1. 지급임차료 → `숙소_상세` 시트 참조

숙소(원룸) 임대료는 별도 상세 시트에서 월별 합계를 직접 참조한다.
지급임차료는 **비과세**이므로 VAT 제외 처리 없이 그대로 사용한다.

```excel
경비집계표!B4 = ='숙소_상세'!F4      ← 23.06월 합계 셀 참조
경비집계표!C4 = ='숙소_상세'!G4      ← 23.07월 합계 셀 참조
...
```

일할계산이 필요한 월(시작월/종료월)은 숙소_상세 시트 내에서 일할계산을 수행하고,
경비집계표는 그 결과만 참조한다.

### 2. 수도광열비 → `수도광열비_상세` 시트 참조 + VAT 제외

수도광열비는 별도 상세 시트에서 월별 합계를 참조하되, **과세 항목**이므로 VAT를 제외한다.

```excel
경비집계표!B5 = =TRUNC('수도광열비_상세'!F{합계행}/1.1, 0)
경비집계표!C5 = =TRUNC('수도광열비_상세'!G{합계행}/1.1, 0)
...
```

수도광열비_상세 시트에는 개별 요금(전기, 수도, 가스 등)이 행으로 나열되고,
일할계산이 필요한 월은 해당 시트 내에서 처리한다.

### 3. 영수증 기반 비목 → `영수증리스트_{월}` SUMIF

복리후생비, 소모품비, 여비교통비, 세금과공과 등은 월별 영수증리스트 시트에서
SUMIF로 비목별 합계를 집계한다.

```excel
경비집계표!B6 = =SUMIF('영수증리스트_23.06'!C$3:C$74, $A6, '영수증리스트_23.06'!H$3:H$74)
```

여기서:
- `C$3:C$74` = 영수증리스트의 '구분' 컬럼 범위 (3행~마지막데이터행)
- `$A6` = 경비집계표의 비목명 (예: "복리후생비")
- `H$3:H$74` = 영수증리스트의 **적용금액** 컬럼 (아래 "영수증리스트 H열" 참조)

SUMIF 범위의 끝 행은 각 월 시트의 실제 데이터 행수에 맞춰 조정한다.

#### 과세 vs 비과세 처리 위치

영수증리스트 H열(적용금액)에서 이미 VAT 제외 처리가 완료된 상태이므로,
경비집계표의 SUMIF 수식에서는 추가 VAT 처리를 하지 않는다.

```
영수증리스트 H열:
  과세 비목 → =TRUNC(F열/1.1, 0)   (개별 건 단위에서 VAT 제외)
  비과세 비목 → =F열               (지급임차료, 세금과공과)

경비집계표 SUMIF:
  =SUMIF(구분범위, 비목명, H열범위)  ← 이미 VAT 제외된 값의 합계
```

이 구조가 중요한 이유: 개별 영수증 건마다 TRUNC 절사를 적용한 뒤 합산하는 것과,
합산 후 TRUNC를 적용하는 것은 절사 오차 때문에 결과가 다를 수 있다.
감정 실무에서는 개별 건 단위 절사가 원칙이다.

### 4. 보증수수료 → `보증수수료` 시트 SUMPRODUCT

보증수수료는 월별로 배분된 금액을 SUMPRODUCT로 집계한다.
보증수수료는 **비과세**이므로 VAT 제외 처리가 불필요하다.

```excel
경비집계표!B10 = =SUMPRODUCT(
    (LEFT(보증수수료!E$4:E$11, 7) = "2023.06")
  * (보증수수료!G$4:G$11 = "O")
  * 보증수수료!F$4:F$11
)
```

여기서:
- `E열` = 보증수수료 시트의 '귀속월' 컬럼 (텍스트, "2023.06" 형식)
- `G열` = 조사기간 해당 여부 ("O" = 해당)
- `F열` = 보험료 금액

LEFT()로 연월 7자리를 추출하여 해당 월에 매칭하고,
G열 "O" 조건으로 조사기간 내 항목만 필터링한다.

## VAT 적용 규칙 요약

| 비목 | 과세 여부 | 경비집계표 수식 |
|------|----------|---------------|
| 지급임차료 | 비과세 | 숙소_상세 직접참조 |
| 수도광열비 | 과세 | =TRUNC(수도광열비_상세/1.1, 0) |
| 복리후생비 | 과세 | SUMIF(영수증 H열) — H열에서 이미 VAT 제외 |
| 소모품비 | 과세 | SUMIF(영수증 H열) |
| 여비교통비 | 과세 | SUMIF(영수증 H열) |
| 세금과공과 | 비과세 | SUMIF(영수증 H열) — H열에서 =F열 그대로 |
| 보증수수료 | 비과세 | SUMPRODUCT(보증수수료 시트) |

## 일할계산 (시작월·종료월)

조사기간이 월 중간에 시작/종료하면 해당 월은 일할계산이 필요하다.
일할계산은 **원본 상세 시트 내에서** 처리하고, 경비집계표는 결과만 참조한다.

### 숙소_상세 일할계산

```excel
숙소_상세 시작월 셀 = =TRUNC(월전체금액 * 시작월잔여일수 / 시작월총일수, 0)
숙소_상세 종료월 셀 = =TRUNC(월전체금액 * 종료일 / 종료월총일수, 0)
```

예: 기간 2023.05.29~2024.03.27의 경우
- 23.05 (시작월): `=TRUNC(월임대료*3/31, 0)` — 29,30,31일 → 3일
- 24.03 (종료월): `=TRUNC(월임대료*27/31, 0)` — 1~27일 → 27일

### 수도광열비_상세 일할계산

수도광열비_상세에서는 종료월의 원본금액 행과 별도로 일할계산 행을 추가한다.

```excel
원본행(24.03):  [원본 월 금액]
일할행(24.03):  =TRUNC(원본행*27/31, 0)
합계행:        =SUM(첫월:종료전월) + 일할행
```

경비집계표는 합계행을 참조하므로 일할계산이 자동 반영된다.

### 영수증리스트의 일할계산

영수증리스트는 개별 건의 날짜가 있으므로 기간 필터링으로 처리한다.
조사기간 이후 날짜의 영수증은 리스트에서 제외하면 된다.

## 합계 수식

```excel
# 각 비목의 월별 합계 (마지막 열)
합계열 = =SUM(B{행}:{마지막월열}{행})

# 합계행 (모든 비목의 월별 합)
합계행_B = =SUM(B4:B10)  — 모든 비목의 해당 월 합계
합계행_합계 = =SUM(합계열범위) 또는 =SUM(합계행_월별범위)
```

## 서식

```python
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

header_font = Font(name='맑은 고딕', bold=True, size=10)
data_font = Font(name='맑은 고딕', size=10)
header_fill = PatternFill('solid', fgColor='D9E2F3')
total_fill = PatternFill('solid', fgColor='FFF2CC')
NF = '#,##0'
thin_border = Border(
    left=Side('thin'), right=Side('thin'),
    top=Side('thin'), bottom=Side('thin')
)
al_right = Alignment(horizontal='right', vertical='center')
al_center = Alignment(horizontal='center', vertical='center')

col_widths = {
    'A': 14,   # 비목명
    # 월별 열: 각 13
    # 합계 열: 15
    # 비고 열: 18
}
```

## 주석 (시트 하단)

```
주) 산정기간 : {시작}~{종료}({일수}일)의 실제 사용비용을 산정함
주) 적용금액은 부가가치세를 제외한 금액이며, 지급임차료·세금과공과·보증수수료는 비과세 항목으로 사용금액과 동일함
```

## openpyxl 구현 패턴

```python
from openpyxl.utils import get_column_letter

def build_expense_summary(wb, months, survey_start, survey_end,
                          receipt_last_rows, rent_cols, util_total_row):
    """
    경비집계표 생성.

    months: ['23.06','23.07',...,'24.03'] — 조사기간 월 목록
    receipt_last_rows: {'23.06': 74, '23.07': 55, ...} — 영수증리스트 월별 마지막 행
    rent_cols: {'23.06': 'F', '23.07': 'G', ...} — 숙소_상세 월별 열 매핑
    util_total_row: int — 수도광열비_상세 합계행 번호
    """
    ws = wb.create_sheet('경비집계표')

    # 비목 정의: (비목명, 수식소스타입, VAT처리)
    categories = [
        ('지급임차료',  'rent',    False),   # 숙소_상세 참조, 비과세
        ('수도광열비',  'utility', True),    # 수도광열비_상세 참조, 과세
        ('복리후생비',  'receipt', True),    # 영수증 SUMIF, 과세
        ('소모품비',    'receipt', True),
        ('여비교통비',  'receipt', True),
        ('세금과공과',  'receipt', False),   # 영수증 SUMIF, 비과세
        ('보증수수료',  'guarantee', False), # 보증수수료 SUMPRODUCT, 비과세
    ]

    # 헤더 (R1~R3)
    ws['A1'] = '간접비(경비) 집계표'
    ws['A2'] = f'* 집계기간 : {survey_start}~{survey_end}'
    ws['A3'] = '구   분'

    # 월별 헤더
    for mi, m in enumerate(months):
        col = get_column_letter(mi + 2)  # B부터
        ws[f'{col}3'] = m

    sum_col = get_column_letter(len(months) + 2)  # 합계 열
    note_col = get_column_letter(len(months) + 3)  # 비고 열
    ws[f'{sum_col}3'] = '합 계'
    ws[f'{note_col}3'] = '비 고'

    # 비목별 데이터 행
    data_start_row = 4
    for ci, (cat_name, source, taxable) in enumerate(categories):
        r = data_start_row + ci
        ws[f'A{r}'] = cat_name

        for mi, m in enumerate(months):
            col = get_column_letter(mi + 2)

            if source == 'rent':
                # 숙소_상세 시트의 해당 월 열 참조
                rent_col = rent_cols[m]
                ws[f'{col}{r}'] = f"='숙소_상세'!{rent_col}{{합계행}}"

            elif source == 'utility':
                # 수도광열비_상세 시트 참조 + VAT 제외
                util_col = rent_cols[m]  # 동일 열 매핑 사용 시
                ws[f'{col}{r}'] = f"=TRUNC('수도광열비_상세'!{util_col}{util_total_row}/1.1,0)"

            elif source == 'receipt':
                # 영수증리스트 SUMIF
                sn = f'영수증리스트_{m}'
                last_r = receipt_last_rows.get(m, 3)
                ws[f'{col}{r}'] = (
                    f"=SUMIF('{sn}'!C$3:C${last_r},$A{r},'{sn}'!H$3:H${last_r})"
                )

            elif source == 'guarantee':
                # 보증수수료 SUMPRODUCT
                yy = '20' + m[:2]
                mm = m[3:]
                match_str = f'{yy}.{mm}'
                ws[f'{col}{r}'] = (
                    f'=SUMPRODUCT((LEFT(보증수수료!E$4:E$11,7)="{match_str}")'
                    f'*(보증수수료!G$4:G$11="O")*보증수수료!F$4:F$11)'
                )

        # 합계 열
        first_col = 'B'
        last_data_col = get_column_letter(len(months) + 1)
        ws[f'{sum_col}{r}'] = f'=SUM({first_col}{r}:{last_data_col}{r})'

    # 합계행
    total_row = data_start_row + len(categories)
    ws[f'A{total_row}'] = '합   계'
    for mi in range(len(months)):
        col = get_column_letter(mi + 2)
        ws[f'{col}{total_row}'] = (
            f'=SUM({col}{data_start_row}:{col}{total_row - 1})'
        )
    ws[f'{sum_col}{total_row}'] = (
        f'=SUM({sum_col}{data_start_row}:{sum_col}{total_row - 1})'
    )
```

## 비목 확장

기본 7개 비목 외에 추가 비목이 필요한 경우:
- 도서인쇄비 (과세, 영수증 SUMIF)
- 지급수수료 (과세, 영수증 SUMIF)
- 기타법정경비 (별도 시트 참조)

추가 비목은 합계행 이전에 행을 삽입하고, categories 리스트에 추가한다.
