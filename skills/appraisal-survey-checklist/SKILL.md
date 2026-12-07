---
name: "appraisal-survey-checklist"
description: "건설분쟁 감정신청서에서 감정사항 목록만 뽑아 A4 세로 한 장짜리 「감정사항 조사목록」 체크리스트 엑셀을 만든다. 열은 연번·감정사항·조사위치·조사여부·비고 5개 고정, 조사여부는 O/△/X 드롭다운. '조사목록', '체크리스트 만들어줘', '감정사항 체크리스트', '현장 체크리스트', '감정목록 정리' 등의 키워드에 트리거."
---

# 감정사항 조사목록 체크리스트 (A4 1장)

## 이 스킬의 목적

감정신청서에서 **감정사항(하자목록) 번호와 항목명만** 뽑아, 현장에서 **조사했는지 안 했는지 체크만 하면 되는** A4 세로 한 장짜리 엑셀을 만든다.

## 절대 원칙 — 과설계 금지

사용자는 조사 착수 전 단계에서 "무엇을 조사해야 하는지"만 확인하려는 것이다. 다음은 **넣지 않는다**:

- 도면·시방 요구기준, 신청인 주장 시공상태, 근거 견적내역, 신청 보수범위 열 → 금지
- 확인·측정 포인트, 추정 원인, 보수공법, 수량·단위, 사진번호 열 → 금지
- 실측야장·사진관리대장·조사개요 등 추가 시트 → 금지
- A3 용지, 가로 방향, 다중 시트 → 금지

**시트 1개, 열 5개, A4 세로 1장.** 이 범위를 넘기지 않는다. 조사 결과 정리·수량산출은 조사가 끝난 뒤 별도 산출물로 다룬다.

## 산출물 규격

**파일명**: `{사건번호}_감정사항_조사목록.xlsx`
**저장 위치**: 사건 폴더의 `01_사전준비` (없으면 사건 폴더 루트)
**시트명**: `감정사항 조사목록`

### 레이아웃

| 행 | 내용 |
|---|---|
| 1행 | 제목 — `{법원명} {사건번호}  감정사항 조사목록` (14pt Bold, A~E 병합, 가운데) |
| 2행 | 사건 부제 — `원고 ○○○ / 피고 ○○○ ― {목적물 소재지·명칭}          조사일 :                   조사자 :` (9pt, A~E 병합, 좌측) |
| 3행 | 표 머리행 (10.5pt Bold, 흰 글자, 배경 404040, 가운데, 자동 줄바꿈) |
| 4행~ | 감정사항 1건 = 1행, **신청서 별지 번호 순서 그대로** |
| 표 아래 2행 띄고 | 범례 — `※ 조사여부 : O 조사완료 / △ 일부조사 / X 미조사(사유는 비고란 기재)` (9pt 이탤릭) |

### 열 구성 (이 5개 고정)

| 열 | 머리글 | 폭 | 정렬 | 내용 |
|---|---|---|---|---|
| A | 연번 | 6 | 가운데 | 신청서 별지 번호 그대로 |
| B | 감 정 사 항 | 46 | 좌측·Bold | `{부위} – {하자현상}` 형태로 한 줄에 들어가게 압축 |
| C | 조사 위치 | 24 | 가운데 | 층·실·부위 (예: `1층 공용홀 바닥`, `84A 유니트`) |
| D | 조사\n여부 | 8 | 가운데 | **빈칸** — 현장 기입, 배경 FFF2CC |
| E | 비           고 | 30 | 좌측 | **빈칸** — 현장 기입, 배경 FFF2CC |

### 서식

- 폰트: `맑은 고딕` 전체 통일
- 본문 10.5pt, 행 높이 34, 자동 줄바꿈, 세로 가운데 정렬
- 테두리: 전 셀 thin(7F7F7F)
- 눈금선 표시 끔 (`ws.sheet_view.showGridLines = False`)
- D열 데이터 유효성: 목록 `"O,X,△"`, allow_blank=True
- 페이지: A4(paperSize 9) 세로, fitToWidth 1 / fitToHeight 1, fitToPage True, 좌우 여백 0.4 / 상하 0.5, print_area를 범례 행까지 지정

## 작업 순서

1. **감정신청서 PDF에서 감정사항 목록을 추출한다.**
   - 본문보다 **별지(하자목록) 표**가 정본이다. 별지가 있으면 별지 번호·항목명을 기준으로 삼는다.
   - `pdftotext -layout`이 중간에서 끊기는 스캔·전자문서가 많다. 그럴 때는 PyMuPDF로 페이지별 추출:
     ```bash
     python3 -c "
     import pymupdf; d=pymupdf.open(PDF)
     for i in range(len(d)): print('=== PAGE',i+1,'==='); print(d[i].get_text())"
     ```
   - 별지 표는 글자가 자모 단위로 흩어져 나올 수 있으니, 항목 제목줄을 사람이 읽어 재조립한다.
   - 사건번호·법원·원고·피고·목적물 소재지·공사면적·준공일도 함께 뽑아 2행 부제에 쓴다.

2. **항목명을 압축한다.** 신청서 원문의 긴 설명은 버리고 `{부위} – {하자현상}`만 남긴다.
   예: `(1) 1층 공용홀 바닥 타일 - 줄눈 벌어짐·구멍` → `1층 공용홀 바닥타일 – 줄눈 벌어짐 및 구멍`
   단, **항목의 동일성이 훼손될 정도로 줄이지 않는다.** 84A / 84D처럼 별개 번호로 신청된 항목은 절대 합치지 않는다.

3. **번호와 순서는 신청서 그대로.** 임의 재정렬·병합·분할 금지. 신청 항목 수와 표 행 수가 일치해야 한다.

4. openpyxl로 위 규격대로 작성하고 저장한다. 수식이 없으므로 recalc은 불필요하다.

5. `mcp__cowork__present_files`로 파일을 전달한다.

## 검증 체크

- [ ] 행 수 = 감정신청사항 수 (누락·중복 없음)
- [ ] 번호가 신청서 별지 번호와 1:1 일치
- [ ] 열이 정확히 5개, 시트가 1개
- [ ] A4 세로 1장에 들어감 (fitToHeight 1)
- [ ] D·E열이 비어 있고 배경색으로 기입란임이 드러남

## 상위 규칙

`appraisal-vault-gate`(감정 업무 착수 전 볼트 확인)를 함께 적용한다. 조사 계획·장비·조사 포인트가 필요하면 `appraisal-site-investigation-plan`, 조사 후 정리는 `appraisal-site-survey-report`, 수량산출은 `appraisal-quantity-workbook`으로 넘긴다 — 본 스킬은 조사목록 한 장에서 끝낸다.

## 참고 구현 (그대로 재사용 가능)

```python
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation

F = "맑은 고딕"
thin = Side(style="thin", color="7F7F7F"); BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
HDR = PatternFill("solid", fgColor="404040"); CHK = PatternFill("solid", fgColor="FFF2CC")

CASE  = "○○지방법원 ○○지원 20○○가합○○○○○"
SUB   = "원고 ○○○  /  피고 ○○○  ―  ○○○          조사일 :                   조사자 :"
D = [(1, "감정사항명", "조사 위치")]   # 신청서에서 추출한 목록

wb = openpyxl.Workbook(); ws = wb.active
ws.title = "감정사항 조사목록"; ws.sheet_view.showGridLines = False

ws["A1"] = f"{CASE}  감정사항 조사목록"
ws["A1"].font = Font(name=F, size=14, bold=True)
ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
ws.merge_cells("A1:E1"); ws.row_dimensions[1].height = 32

ws["A2"] = SUB
ws["A2"].font = Font(name=F, size=9)
ws["A2"].alignment = Alignment(horizontal="left", vertical="center")
ws.merge_cells("A2:E2"); ws.row_dimensions[2].height = 22

for i, h in enumerate(["연번", "감 정 사 항", "조사 위치", "조사\n여부", "비           고"], 1):
    c = ws.cell(row=3, column=i, value=h)
    c.font = Font(name=F, size=10.5, bold=True, color="FFFFFF"); c.fill = HDR
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); c.border = BOX
ws.row_dimensions[3].height = 34

for r, (no, name, loc) in enumerate(D, start=4):
    for i, v in enumerate([no, name, loc, "", ""], 1):
        c = ws.cell(row=r, column=i, value=v)
        c.border = BOX; c.font = Font(name=F, size=10.5, bold=(i == 2))
        c.alignment = Alignment(vertical="center", wrap_text=True,
                                horizontal="center" if i in (1, 3, 4) else "left")
    ws.cell(row=r, column=4).fill = CHK; ws.cell(row=r, column=5).fill = CHK
    ws.row_dimensions[r].height = 34

last = 3 + len(D)
dv = DataValidation(type="list", formula1='"O,X,△"', allow_blank=True)
ws.add_data_validation(dv); dv.add(f"D4:D{last}")

leg = last + 2
ws.cell(row=leg, column=1,
        value="※ 조사여부 : O 조사완료  /  △ 일부조사  /  X 미조사(사유는 비고란 기재)"
       ).font = Font(name=F, size=9, italic=True)
ws.merge_cells(start_row=leg, start_column=1, end_row=leg, end_column=5)

for col, w in zip("ABCDE", (6, 46, 24, 8, 30)):
    ws.column_dimensions[col].width = w

ws.print_area = f"A1:E{leg}"
ws.page_setup.orientation = "portrait"; ws.page_setup.paperSize = 9
ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 1
ws.sheet_properties.pageSetUpPr.fitToPage = True
ws.page_margins.left = ws.page_margins.right = 0.4
ws.page_margins.top = ws.page_margins.bottom = 0.5
wb.save(OUT)
```

## 단계별 검증 기준

공통규칙 [rules/skill-standard.md](../../rules/skill-standard.md) 규칙 1. 검증을 통과하지 못하면 다음 단계로 넘어가지 않는다. 최종 검증은 위 「검증 체크」 5항이다.

| 단계 | 검증 (통과해야 다음 단계) |
|---|---|
| 1 감정사항 추출 | 추출 항목 수 = 신청서 별지 항목 수, 부제용 사건정보 확보 |
| 2 항목명 압축 | 별개 번호 항목을 합친 것 0, 항목 동일성 유지 |
| 3 번호·순서 | 신청서 순서·번호와 1:1 |
| 4 작성 | 시트 1개, 열 5개, A4 세로 1장 |
| 5 전달 | 파일 전달 완료 |

## 실패-대응 표

| 증상 | 원인 | 대응 | 해결 안 되면 |
|---|---|---|---|
| `pdftotext`가 중간에 끊김 | 스캔·전자문서 혼합 | PyMuPDF로 페이지별 추출 | 페이지 이미지를 직접 읽어 옮김 |
| 별지 표 글자가 자모 단위로 흩어짐 | PDF 글자 배치 | 항목 제목줄을 사람이 읽어 재조립 | 불확실 항목을 표시하고 보고 |
| 행 수 ≠ 신청 항목 수 | 누락·병합 | 별지와 다시 대조 | 차이를 보고하고 중단 |
| A4 1장 초과 | 항목이 많음 | fitToHeight 1 유지, 항목명 추가 압축 | 사용자에게 2장 허용 여부 확인 |
| 열·시트 추가 요청 유혹 | 과설계 | 5열·1시트 유지 | — |

## 완료 보고

단계별 검증 결과(통과/실패/생략과 이유)와 항목 수를 보고한다.
