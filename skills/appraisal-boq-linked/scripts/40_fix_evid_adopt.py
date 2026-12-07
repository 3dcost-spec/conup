# -*- coding: utf-8 -*-
"""실비증빙자료에 「감정 채택액」열 신설 → 감정내역서가 이를 참조하도록 재배선"""
import openpyxl, re
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
BASE = "/sessions/great-cool-lovelace/mnt/26-38_서울서부_제2-1민사부_2024나43185_이태원_체크인"
IN = f"{BASE}/03_감정서/감정내역서_2024나43185_정본.xlsx"
HDRF = PatternFill("solid", fgColor="D9D9D9"); GRAY = PatternFill("solid", fgColor="EDEDED")
ORAN = PatternFill("solid", fgColor="FCE4D6"); RED = PatternFill("solid", fgColor="FFC7CE")
GREEN = PatternFill("solid", fgColor="C6EFCE"); BLUE = PatternFill("solid", fgColor="DDEBF7")
thin = Side(style="thin", color="808080"); BD = Border(left=thin,right=thin,top=thin,bottom=thin)
def F(**kw):
    kw.setdefault("name","맑은 고딕"); kw.setdefault("size",9); return Font(**kw)
NF = "#,##0"

wb = openpyxl.load_workbook(IN)
es = wb["실비증빙자료"]; sep = wb["별지_본공사외"]; L = wb["감정내역서_원장(구분·블록)"]
ws = wb["감정내역서"]; lab = wb["노무비율표"]

# 순번별 감정 채택 총액 (B블록)
TGT = {}
for r in range(4, L.max_row+1):
    if L.cell(r,1).value == "B":
        sn = str(L.cell(r,2).value or ""); a = L.cell(r,12).value
        if sn and isinstance(a,(int,float)): TGT[sn] = TGT.get(sn,0) + a
# 별지 항목번호
SEPI = {str(sep.cell(r,2).value).strip() for r in range(4, sep.max_row+1) if sep.cell(r,2).value}

# 실비증빙자료 스캔
ROWS = []
for r in range(6, es.max_row+1):
    sn = es.cell(r,1).value
    if sn is None: continue
    amt = es.cell(r,5).value
    if not isinstance(amt,(int,float)): continue
    ROWS.append(dict(r=r, sn=str(sn), no=str(es.cell(r,3).value or "").strip(),
                     amt=amt, src=str(es.cell(r,8).value or "").strip()))
# 판정
for it in ROWS:
    if it["no"] in SEPI: it["cls"] = "별지 (본공사 외)"
    elif it["sn"] == "15" and it["src"] == "22": it["cls"] = "순번22 오배치 (순번22 계상)"
    elif it["sn"] not in TGT: it["cls"] = "미채택 (별지·미산정)"
    else: it["cls"] = "본공사 채택"
# 순번별 비례 배분
BY = {}
for it in ROWS:
    if it["cls"] == "본공사 채택": BY.setdefault(it["sn"], []).append(it)
for sn, lst in BY.items():
    base = sum(x["amt"] for x in lst); tgt = TGT.get(sn, 0)
    for x in lst: x["adopt"] = round(x["amt"] * tgt / base) if base else 0
    d = tgt - sum(x["adopt"] for x in lst)
    if d: max(lst, key=lambda z: z["adopt"])["adopt"] += d
for it in ROWS:
    if it["cls"] != "본공사 채택": it["adopt"] = 0

# J·K열 기입
for j,h in ((10,"감정 채택액 (공급가)"),(11,"채택 구분")):
    c = es.cell(5,j,h); c.font = F(bold=True); c.fill = HDRF; c.border = BD
    c.alignment = Alignment(horizontal="center", wrap_text=True)
es.column_dimensions["J"].width = 17; es.column_dimensions["K"].width = 26
FILL = {"본공사 채택":GREEN, "별지 (본공사 외)":ORAN,
        "순번22 오배치 (순번22 계상)":RED, "미채택 (별지·미산정)":GRAY}
for it in ROWS:
    c = es.cell(it["r"],10, it["adopt"]); c.number_format = NF; c.border = BD
    c.font = F(size=8); c.alignment = Alignment(horizontal="right"); c.fill = FILL[it["cls"]]
    c2 = es.cell(it["r"],11, it["cls"]); c2.border = BD; c2.font = F(size=8)
    c2.alignment = Alignment(horizontal="center", wrap_text=True); c2.fill = FILL[it["cls"]]
LAST = max(x["r"] for x in ROWS)
tr = LAST + 1
es.cell(tr,10).value = f"=SUM(J6:J{LAST})"; es.cell(tr,10).number_format = NF
es.cell(tr,10).font = F(bold=True); es.cell(tr,10).fill = BLUE; es.cell(tr,10).border = BD
es.cell(tr,11,"감정 채택 합계").font = F(bold=True); es.cell(tr,11).fill = BLUE; es.cell(tr,11).border = BD
es["A2"] = ("감정내역서 비고란 「첨부5-N(n)」이 지시하는 실지출 증빙의 원본. E열=원고 제출 실지출액(항목 전사), "
            "J열=감정인 채택액(감정내역서 연동값), K열=채택 구분. "
            "별지(본공사 외) 항목과 순번15에 오배치된 순번22 항목은 본공사에서 0원 처리하였다. "
            "J열을 수정하면 감정내역서·항목별 집계표·원가계산서가 자동 재계산된다. 금액 단위: 원(공급가액)")
es["A2"].font = F(); es["A2"].alignment = Alignment(wrap_text=True, vertical="top")

# 감정내역서 실비 행 재배선 (E→J 참조)
EROW = {str(es.cell(r,3).value).strip(): r for r in range(6, es.max_row+1) if es.cell(r,3).value}
LROW = {str(lab.cell(r,1).value): r for r in range(4, lab.max_row+1) if lab.cell(r,1).value is not None}
cur_sn = None; n = 0; nz = 0
for r in range(5, ws.max_row+1):
    a = str(ws.cell(r,1).value or "")
    if a.startswith("항목"):
        t = a.split(); cur_sn = t[2] if len(t) > 2 else ""; continue
    ref = str(ws.cell(r,13).value or "")
    m = re.match(r"첨부5-(.+?)(\s|\(미계상\)|$)", ref)
    if not m: continue
    key = m.group(1).strip()
    er = EROW.get(key); lr = LROW.get(cur_sn)
    if not (er and lr): continue
    adopt = es.cell(er,10).value
    if not adopt:
        for cc in range(4,13): ws.cell(r,cc).value = None
        for cc in range(1,17): ws.cell(r,cc).fill = GRAY
        cls = str(es.cell(er,11).value or "")
        ws.cell(r,13).value = f"첨부5-{key} (미계상 — {cls})"
        nz += 1; continue
    ws.cell(r,4).value  = 1
    ws.cell(r,6).value  = f"=ROUND('실비증빙자료'!J{er}*'노무비율표'!D{lr},0)"
    ws.cell(r,8).value  = f"=ROUND('실비증빙자료'!J{er}*'노무비율표'!E{lr},0)"
    ws.cell(r,10).value = f"='실비증빙자료'!J{er}-F{r}-H{r}"
    ws.cell(r,5).value  = f"=F{r}"; ws.cell(r,7).value = f"=H{r}"; ws.cell(r,9).value = f"=J{r}"
    ws.cell(r,11).value = f"=E{r}+G{r}+I{r}"; ws.cell(r,12).value = f"=F{r}+H{r}+J{r}"
    for cc in range(4,13): ws.cell(r,cc).number_format = "#,##0.00" if cc==4 else NF
    n += 1
wb.save(IN)
print(f"실비 채택액 열 신설 — 채택 {sum(1 for x in ROWS if x['adopt'])}항목 / 0원 {sum(1 for x in ROWS if not x['adopt'])}항목")
print(f"  채택 합계 {sum(x['adopt'] for x in ROWS):,}원 (B블록 목표 {sum(TGT.values()):,}원)")
print(f"  감정내역서 재배선 {n}행 · 미계상 전환 {nz}행")
