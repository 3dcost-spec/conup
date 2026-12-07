# Sheet 2: 노무비집계표 + 급여집계표

## 개요

노무비 관련 시트는 **3단계 계층**으로 구성된다:

```
급여집계표_{N}차 (원본 급여 데이터)
  ↓ 일할계산 수식 참조
급여집계표_{N}차_(일할) (일할 적용된 급여)
  ↓ 소계 참조
{N}차_간접노무비_산정표 (인별 요약)
  ↓ 합계 참조
원가계산서 K열
```

중지기간이 복수인 경우, 각 기간별로 위 3시트 세트를 생성한다.

---

## Sheet 2-A: `급여집계표_{N}차` (원본)

### 구조

```
  A        B          C         D         E         F      ...   H
성명      항목       {월1}     {월2}     {월3}     {월4}   ...  {월N}
────────────────────────────────────────────────────────────────────
홍길동    지급총액    8698170   7580940   7580940   7580940      7580940
          국민연금    202050    202050    202050    202050       210600
          건강보험    226660    226660    505300    102840       236860
          고용보험료  55880     48620     48620     48620        48620
────────────────────────────────────────────────────────────────────
김철수    지급총액    ...
          국민연금    ...
          건강보험    ...
          고용보험료  ...
```

### 규칙

- A열: 성명 (4행 병합 — 지급총액/국민연금/건강보험/고용보험료)
- 장기요양보험료가 별도 항목이면 5행 병합으로 확장
- B열: 항목 (지급총액, 국민연금, 건강보험, 고용보험료, [장기요양보험료])
- C열~: 월별 실제 급여 데이터 (값 직접 입력)
- **파견일 이전 월은 빈 셀** (0이 아닌 빈 셀)
- 퇴사 이후 월도 빈 셀
- 데이터 출처: 급여명세서, 원천징수영수부

### 파견일 표시

파견일이 있는 인력은 A열 셀에 이름과 함께 파견일을 표시:
```
홍길동\n파견일\n2018.04.17
```

---

## Sheet 2-B: `급여집계표_{N}차_(일할)` (일할계산)

### 구조

원본 시트와 동일한 행·열 구조이나, **값 대신 수식**이 들어간다.
마지막 열에 `소계` 컬럼(I열 또는 해당 위치)을 추가한다.

```
  A        B          C                          D          ...  I(소계)
성명      항목       {월1}                       {월2}            소계
─────────────────────────────────────────────────────────────────────
홍길동    지급총액   =TRUNC(원본!C2/28*20,0)     7580940    ...  =SUM(C2:H2)
          국민연금   =TRUNC(원본!C3/28*20,0)     202050     ...  =SUM(C3:H3)
          건강보험   =TRUNC(원본!C4/28*20,0)     226660     ...  =SUM(C4:H4)
          고용보험료 =TRUNC(원본!C5/28*20,0)     48620      ...  =SUM(C5:H5)
```

### 일할계산 수식 적용 규칙

#### 규칙 1: 중지기간 시작월·종료월만 일할

중지기간이 월 전체를 포함하는 중간 월(full month)은 원본 값을 그대로 사용한다.
시작월과 종료월만 일할계산 수식을 적용한다.

```python
def get_prorate_formula(source_sheet, cell_ref, month_days, prorate_days):
    """일할계산 수식 생성"""
    return f"=TRUNC('{source_sheet}'!{cell_ref}/{month_days}*{prorate_days},0)"

def get_full_month_ref(source_sheet, cell_ref):
    """전체 월 참조 (일할 불요)"""
    return f"='{source_sheet}'!{cell_ref}"
    # 또는 원본 값 직접 입력 (원본이 값인 경우)
```

#### 규칙 2: 파견일 처리

```python
def handle_dispatch(employee, month, source_sheet, cell_ref, month_days):
    """파견일 기반 일할계산"""
    dispatch_date = employee.get('dispatch_date')
    if dispatch_date is None:
        return None  # 파견일 없으면 표준 로직
    
    dispatch_month = dispatch_date.strftime('%Y-%m')
    if month < dispatch_month:
        return None  # 파견 전 → 빈 셀
    elif month == dispatch_month:
        # 파견월 → 파견일부터 월말까지 일수로 일할
        work_days = month_days - dispatch_date.day + 1
        return f"=TRUNC('{source_sheet}'!{cell_ref}/{month_days}*{work_days},0)"
    else:
        return None  # 파견 후 → 표준 로직 적용
```

#### 규칙 3: 겸직자 처리

```python
def handle_concurrent(employee, source_sheet, cell_ref):
    """겸직 비율 적용"""
    ratio = employee.get('concurrent_ratio', 1.0)
    if ratio == 1.0:
        return None  # 겸직 아님
    denominator = int(1 / ratio)  # 0.5 → 2
    return f"=TRUNC('{source_sheet}'!{cell_ref}/{denominator},0)"
```

#### 규칙 4: 겸직 + 일할 동시 적용

겸직자의 일할 월에는 두 가지가 동시에 적용된다:
```python
# 겸직(1/2) + 시작월 일할(20/28)
# 방법: 원본에서 겸직 적용 후 일할
f"=TRUNC('{source_sheet}'!{cell_ref}/{denominator}/{month_days}*{prorate_days},0)"
# 또는 원본을 겸직으로 나누고, 겸직 시트에서 일할
```

실제 템플릿에서는 겸직자의 경우:
- 겸직 적용이 일할보다 우선 (먼저 /2 한 후 일할 적용)
- 일부 셀은 `=TRUNC(원본!/2, 0)`, 다른 셀은 `=TRUNC(원본!/30*16, 0)` 혼재

### 소계열 수식

마지막 열(I열 또는 M열 등)에 해당 행의 월별 합계:
```excel
=SUM(C{row}:H{row})   // 1차의 경우 (6개월이면 C~H)
=SUM(C{row}:L{row})   // 2차의 경우 (10개월이면 C~L)
```

---

## Sheet 2-C: `{N}차_간접노무비_산정표`

### 구조

```
  A        B               C                    D                E           F          G          H
성명      직위            급여집계              퇴직급여충당금     총지급액     국민연금    건강보험    고용보험료
─────────────────────────────────────────────────────────────────────────────────────────────────────────
홍길동    현장소장(건축)   ='일할'!I2           =TRUNC(C2/12,0)  =SUM(C2:D2) ='일할'!I3 ='일할'!I4 ='일할'!I5
김철수    파견             ='일할'!I6           =TRUNC(C3/12,0)  =SUM(C3:D3) ='일할'!I7 ='일할'!I8 ='일할'!I9
...
소계                      =SUM(C2:C{last})     =SUM(D2:D{last}) =SUM(...)   =SUM(...)  =SUM(...)  =SUM(...)
```

### 수식 상세

#### C열 (급여집계) — 일할시트의 지급총액 소계 참조
```excel
='급여집계표_{N}차_(일할)'!I{지급총액_행}
```
- 인력 1: I2 (지급총액), I3 (국민연금), I4 (건강보험), I5 (고용보험)
- 인력 2: I6, I7, I8, I9
- 인력 k: I{(k-1)*4+2}, I{(k-1)*4+3}, I{(k-1)*4+4}, I{(k-1)*4+5}
- 항목이 5개(장기요양보험 포함)이면: I{(k-1)*5+2} ...

#### D열 (퇴직급여충당금)
```excel
=TRUNC(C{row}/12, 0)
```
- 주의: `TRUNC(..., 0)`이지 `ROUND`가 아님

#### E열 (총지급액)
```excel
=SUM(C{row}:D{row})
```
또는
```excel
=C{row}+D{row}
```

#### F~H열 (4대보험) — 일할시트의 보험료 소계 참조
```excel
F{row} = ='급여집계표_{N}차_(일할)'!I{국민연금_행}
G{row} = ='급여집계표_{N}차_(일할)'!I{건강보험_행}
H{row} = ='급여집계표_{N}차_(일할)'!I{고용보험_행}
```

#### 소계행
```excel
C{last+1} = =SUM(C2:C{last})
D{last+1} = =SUM(D2:D{last})
... (각 열 동일)
```

---

## 2차 기간의 차이점

2차 급여집계표(일할)의 수식은 구조적으로 동일하나:

1. **월 범위가 다름**: 2차 중지기간에 해당하는 월만 포함
2. **상여금 처리**: 12월 상여금이 별도 열로 분리될 수 있음
   - 이 경우 `D열 = 원본D + 원본E` (12월 급여 + 12월 상여)
3. **시작월·종료월 일수가 다름**: 2차의 시작·종료일 기준으로 일할

### 2차 일할 수식 예시 (시작월 26/30, 종료월 8/31)

```excel
C열(시작월): =TRUNC('급여집계표_2차'!C{row}/30*26, 0)
L열(종료월): =TRUNC('급여집계표_2차'!M{row}/31*8, 0)
D열(12월 급여+상여): ='급여집계표_2차'!D{row}+'급여집계표_2차'!E{row}
E~K열(full month): ='급여집계표_2차'!F{row}  (원본 열이 1칸 밀림)
```

---

## openpyxl 구현 가이드

### 행 번호 매핑 함수

```python
def calc_employee_rows(emp_index, items_per_employee=4):
    """인력 인덱스(0-based)로 행 번호 계산"""
    base_row = 2  # 데이터 시작행 (1행은 헤더)
    start = base_row + emp_index * items_per_employee
    return {
        'salary': start,
        'pension': start + 1,
        'health': start + 2,
        'employment': start + 3,
        # 장기요양이 있으면 +4
    }
```

### 일할 시트 수식 생성 루프

```python
def build_prorate_sheet(ws_prorate, ws_source_name, employees, months_info, period_info):
    """일할계산 시트 수식 생성"""
    for emp_idx, emp in enumerate(employees):
        rows = calc_employee_rows(emp_idx)
        for month_idx, month in enumerate(months_info):
            col = month_idx + 3  # C열부터 시작 (col=3)
            
            for item_key, item_row in rows.items():
                source_cell = get_cell_ref(col, item_row)  # 원본 시트의 같은 위치
                
                # 파견일 전 → 빈 셀
                if emp['dispatch_date'] and month < emp['dispatch_month']:
                    continue  # 빈 셀 유지
                
                # 겸직자 처리
                if emp['concurrent_ratio'] != 1.0:
                    denom = int(1 / emp['concurrent_ratio'])
                    formula = f"=TRUNC('{ws_source_name}'!{source_cell}/{denom},0)"
                # 시작월 일할
                elif month == period_info['start_month']:
                    formula = f"=TRUNC('{ws_source_name}'!{source_cell}/{month['days']}*{period_info['start_prorate_days']},0)"
                # 종료월 일할
                elif month == period_info['end_month']:
                    formula = f"=TRUNC('{ws_source_name}'!{source_cell}/{month['days']}*{period_info['end_prorate_days']},0)"
                # 전체 월 (full month)
                else:
                    # 원본 값 그대로 참조 또는 직접 값
                    formula = f"='{ws_source_name}'!{source_cell}"
                
                ws_prorate.cell(row=item_row, column=col, value=formula)
        
        # 소계열
        last_data_col_letter = get_column_letter(len(months_info) + 2)
        summary_col = len(months_info) + 3
        for item_key, item_row in rows.items():
            ws_prorate.cell(
                row=item_row, 
                column=summary_col,
                value=f"=SUM(C{item_row}:{last_data_col_letter}{item_row})"
            )
```
