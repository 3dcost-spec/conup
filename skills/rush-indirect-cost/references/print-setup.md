# rush-indirect-cost — 세부 기준

> [SKILL.md](../SKILL.md)에서 분리한 세부 기준이다(공통규칙 규칙 4). 내용은 원문 그대로 옮겼다.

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
