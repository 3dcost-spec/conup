# -*- coding: utf-8 -*-
"""수량산출(물량) 1:1 재구성 — (공사순번, 일위대가 코드) 키 + 등장순서로 정확 매칭"""
import openpyxl, re
from collections import defaultdict, deque
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
BASE = "/sessions/great-cool-lovelace/mnt/26-38_서울서부_제2-1민사부_2024나43185_이태원_체크인"
IN = f"{BASE}/03_감정서/감정내역서_2024나43185_정본.xlsx"
TK = f"{BASE}/10_도면자동수량산출/02_수량산출/물량산출서_2024나43185_정본.xlsx"
HDRF = PatternFill("solid", fgColor="D9D9D9"); GRAY = PatternFill("solid", fgColor="EDEDED")
YEL = PatternFill("solid", fgColor="FFF2CC"); GREEN = PatternFill("solid", fgColor="C6EFCE")
BLUE = PatternFill("solid", fgColor="DDEBF7")
thin = Side(style="thin", color="808080"); BD = Border(left=thin,right=thin,top=thin,bottom=thin)
def F(**kw):
    kw.setdefault("name","맑은 고딕"); kw.setdefault("size",9); return Font(**kw)
NF = "#,##0"

wb = openpyxl.load_workbook(IN)
ws = wb["감정내역서"]; L = wb["감정내역서_원장(구분·블록)"]; hs = wb["일위대가(호표)"]

# 호표 N → (행, 코드)
HROW = {}
for r in range(4, hs.max_row+1):
    v = hs.cell(r,1).value
    if isinstance(v,str) and v.startswith("호표"):
        HROW[v.strip()] = (r, str(hs.cell(r,2).value or ""))

# 원장 A행 → (순번, 코드) 큐
AQ = defaultdict(deque)
for r in range(4, L.max_row+1):
    if L.cell(r,1).value != "A": continue
    nm = L.cell(r,4).value
    if not nm or "소계" in str(nm): continue
    AQ[(str(L.cell(r,2).value or ""), str(L.cell(r,3).value or ""))].append(dict(
        unit=str(L.cell(r,6).value or ""), qty=L.cell(r,7).value,
        m=L.cell(r,8).value or 0, l=L.cell(r,9).value or 0, e=L.cell(r,10).value or 0,
        amt=L.cell(r,12).value or 0, st=str(L.cell(r,13).value or ""),
        form=str(L.cell(r,16).value or "")))

# 산출식 (순번,코드) 큐
tk = openpyxl.load_workbook(TK, data_only=True)["3.물량산출"]
FQ = defaultdict(deque)
for r in range(4, tk.max_row+1):
    if tk.cell(r,2).value:
        FQ[(str(tk.cell(r,1).value), str(tk.cell(r,2).value))].append(
            (str(tk.cell(r,6).value or ""), str(tk.cell(r,8).value or "")))

# 감정내역서 A행 순회
QS = "수량산출(물량)"
if QS in wb.sheetnames: del wb[QS]
q = wb.create_sheet(QS)
q["A1"] = "수 량 산 출 (물량) — 감정내역서 수량(D열)의 산출 원본 · 내역서 행과 1:1 대응"
q["A1"].font = Font(name="맑은 고딕", size=13, bold=True)
q["A2"] = ("준공도서 원도면 판독·현장조사 실측·일자별 공사사진 및 공사 전후 비교사진을 근거로 산출한 물량. "
           "H열 「수량」을 수정하면 감정내역서·항목별 집계표·원가계산서의 금액이 자동으로 재계산된다. "
           "노랑=추정 / 회색=산정 제외(중복 배제·미계상)")
q["A2"].font = F(); q["A2"].alignment = Alignment(wrap_text=True, vertical="top")
q.merge_cells("A1:J1"); q.merge_cells("A2:J2"); q.row_dimensions[2].height = 32
for j,h in enumerate(["번호","공사순번","호표","일위대가 코드","품    명","규격 · 부위","단위","수    량","산    출    식","비고"],1):
    c = q.cell(3,j,h); c.font = F(bold=True); c.fill = HDRF; c.border = BD
    c.alignment = Alignment(horizontal="center", wrap_text=True)
for j,w in enumerate([7,9,10,14,28,24,6,12,46,32],1): q.column_dimensions[get_column_letter(j)].width = w
q.freeze_panes = "A4"; q.sheet_view.showGridLines = False

cur = None; qr = 4; i = 0; n_ok = n_no = 0; miss = []
for r in range(5, ws.max_row+1):
    a = str(ws.cell(r,1).value or "")
    if a.startswith("항목"):
        t = a.split(); cur = t[2] if len(t) > 2 else ""; continue
    ref = str(ws.cell(r,13).value or "")
    m = re.match(r"(호표 \d+)", ref)
    if not m: continue
    hkey = m.group(1)
    hr, code = HROW.get(hkey, (None,""))
    dq = AQ.get((cur, code))
    if not hr or not dq:
        miss.append((r, cur, code, hkey)); continue
    it = dq.popleft()
    fq = FQ.get((cur, code))
    form, memo = fq.popleft() if fq else (it["form"], "")
    i += 1
    vals = [i, f"순번 {cur}", hkey, code, ws.cell(r,1).value, ws.cell(r,2).value,
            it["unit"], it["qty"] if it["amt"] else None, form or it["form"], memo]
    for j,v in enumerate(vals,1):
        c = q.cell(qr,j,v); c.border = BD; c.font = F(size=8)
        if j == 8: c.number_format = "#,##0.00"; c.alignment = Alignment(horizontal="right")
        else: c.alignment = Alignment(horizontal="left" if j in (5,6,9,10) else "center", wrap_text=True)
        c.fill = GRAY if not it["amt"] else (YEL if it["st"]=="추정" else GREEN)
    if it["amt"]:
        ws.cell(r,4).value  = f"='{QS}'!H{qr}"
        ws.cell(r,5).value  = f"='일위대가(호표)'!F{hr}"
        ws.cell(r,7).value  = f"='일위대가(호표)'!G{hr}"
        ws.cell(r,9).value  = f"='일위대가(호표)'!H{hr}"
        ws.cell(r,6).value  = f"=ROUND(D{r}*E{r},0)"
        ws.cell(r,8).value  = f"=ROUND(D{r}*G{r},0)"
        ws.cell(r,10).value = f"=ROUND(D{r}*I{r},0)"
        ws.cell(r,11).value = f"=E{r}+G{r}+I{r}"
        ws.cell(r,12).value = f"=F{r}+H{r}+J{r}"
        for cc in range(4,13): ws.cell(r,cc).number_format = "#,##0.00" if cc==4 else NF
        n_ok += 1
    else:
        for cc in range(4,13): ws.cell(r,cc).value = None
        for cc in range(1,17): ws.cell(r,cc).fill = GRAY
        if "(미계상)" not in ref: ws.cell(r,13).value = ref.split("\n")[0] + " (미계상)"
        q.cell(qr,10).value = (memo or "") + " [중복 배제·미계상]"
        n_no += 1
    qr += 1
q.cell(qr,5,"계상 항목 수").font = F(bold=True)
q.cell(qr,8).value = f"=COUNT(H4:H{qr-1})"; q.cell(qr,8).font = F(bold=True)
q.cell(qr,8).fill = BLUE; q.cell(qr,8).border = BD
wb.save(IN)
print(f"1:1 매칭 — 계상 {n_ok}행 · 미계상 {n_no}행 / 물량 {qr-4}행 / 미매칭 {miss}")
