# -*- coding: utf-8 -*-
"""내역서 앞 「항목별 집계표」 시트 추가 (원가계산서 다음, 감정내역서 앞)"""
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

BASE = "/sessions/great-cool-lovelace/mnt/26-38_서울서부_제2-1민사부_2024나43185_이태원_체크인"
IN = f"{BASE}/03_감정서/감정내역서_2024나43185_정본.xlsx"
HDRF = PatternFill("solid", fgColor="D9D9D9"); BLUE = PatternFill("solid", fgColor="DDEBF7")
GRPF = PatternFill("solid", fgColor="E2EFDA"); ORAN = PatternFill("solid", fgColor="FCE4D6")
GRAY = PatternFill("solid", fgColor="F2F2F2")
thin = Side(style="thin", color="808080"); BD = Border(left=thin,right=thin,top=thin,bottom=thin)
def F(**kw):
    kw.setdefault("name","맑은 고딕"); kw.setdefault("size",9); return Font(**kw)
NF = "#,##0"

wb = openpyxl.load_workbook(IN)
def SH(key):
    for n in wb.sheetnames:
        if n.strip().startswith(key): return n
    raise KeyError(key)
COST = SH("원가계산서")
ws = wb["감정내역서"]; led = wb["실지출원장(첨부5)"]; L = wb["감정내역서_원장(구분·블록)"]

# 원고 주장액 (첨부5 요약자료 공종 공급가액) · 산정방법
CLAIM = {}
for r in range(4, led.max_row+1):
    sn = led.cell(r,1).value
    if sn is None: continue
    v = led.cell(r,6).value
    if isinstance(v,(int,float)): CLAIM[str(sn)] = v
BLK = {}
for r in range(4, L.max_row+1):
    b = L.cell(r,1).value; sn = str(L.cell(r,2).value or "")
    if b in ("A","B") and sn and L.cell(r,12).value: BLK.setdefault(sn,set()).add(b)

# 감정내역서 그룹 스캔
GR = []
cur = None
for r in range(5, ws.max_row+1):
    a = str(ws.cell(r,1).value or "")
    if a.startswith("항목"):
        t = a.split()
        cur = dict(no=t[0].rstrip("."), sn=t[2] if len(t)>2 else "", gj=" ".join(t[3:]) if len(t)>3 else "")
    elif a.startswith("[") and cur:
        cur.update(m=ws.cell(r,6).value or 0, l=ws.cell(r,8).value or 0,
                   e=ws.cell(r,10).value or 0, t=ws.cell(r,12).value or 0)
        GR.append(cur); cur = None
TOT = sum(g["t"] for g in GR)

if "항목별 집계표" in wb.sheetnames: del wb["항목별 집계표"]
s = wb.create_sheet("항목별 집계표", 2)
s["A1"] = "항 목 별 집 계 표 — 서울서부지방법원 2024나43185 공사대금 (감정신청사항 나-ⅰ 외주공사비 및 직접재료비)"
s["A1"].font = Font(name="맑은 고딕", size=13, bold=True)
s["A2"] = ("항목번호는 첨부서류5의 공사순번 체계를 따르며, 「감정내역서」 시트의 항목별 [ 합 계 ]와 일치한다. "
           "원고 주장액은 첨부서류5 요약자료의 공사순번별 「계」(공급가액)이다. 금액 단위: 원(공급가액, 부가가치세 제외)")
s["A2"].font = F(); s["A2"].alignment = Alignment(wrap_text=True, vertical="top")
s.merge_cells("A1:K1"); s.merge_cells("A2:K2"); s.row_dimensions[2].height = 30

H = ["항목번호","공사순번","공        종","재 료 비","노 무 비","경    비","합    계",
     "구성비(%)","원고 주장액","채택률(%)","산 정 방 법"]
for j,h in enumerate(H,1):
    c = s.cell(3,j,h); c.font = F(bold=True); c.fill = HDRF; c.border = BD
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
for j,w in enumerate([10,9,28,14,14,13,15,10,15,10,32],1):
    s.column_dimensions[get_column_letter(j)].width = w
s.freeze_panes = "A4"

METH = {"A":"표준 일위대가 (물량 × 일위대가)", "B":"실비 (증빙 확인 실지출액)",
        "AB":"일위대가 + 실비 (중복 배제 후 병용)"}
r = 4; CT = [0,0,0,0]; CC = 0
for g in GR:
    cl = CLAIM.get(g["sn"], 0)
    bs = BLK.get(g["sn"], set())
    mk = "AB" if bs == {"A","B"} else ("A" if bs == {"A"} else ("B" if bs == {"B"} else ""))
    vals = [g["no"], f"순번 {g['sn']}", g["gj"], g["m"] or None, g["l"] or None, g["e"] or None, g["t"],
            round(g["t"]/TOT*100, 2) if TOT else None, cl or None,
            round(g["t"]/cl*100, 1) if cl else None, METH.get(mk, "—")]
    for j,v in enumerate(vals,1):
        c = s.cell(r,j,v); c.border = BD; c.font = F()
        if j in (4,5,6,7,9): c.number_format = NF; c.alignment = Alignment(horizontal="right")
        elif j in (8,10): c.number_format = "0.0"; c.alignment = Alignment(horizontal="right")
        elif j in (1,2): c.alignment = Alignment(horizontal="center")
        else: c.alignment = Alignment(horizontal="left", wrap_text=True)
    for k,v in zip(range(3), (g["m"],g["l"],g["e"])): CT[k] += v or 0
    CT[3] += g["t"]; CC += cl
    r += 1
def band(vals, fill, bold=True, size=10):
    global r
    for j,v in enumerate(vals,1):
        c = s.cell(r,j,v); c.border = BD; c.font = F(bold=bold, size=size); c.fill = fill
        if j in (4,5,6,7,9): c.number_format = NF; c.alignment = Alignment(horizontal="right")
        elif j in (8,10): c.number_format = "0.0"; c.alignment = Alignment(horizontal="right")
        else: c.alignment = Alignment(horizontal="center" if j in (1,2) else "left", wrap_text=True)
    r += 1
band(["소  계", None, "직접공사비 (나-ⅰ 감정내역서 합계)", CT[0], CT[1], CT[2], CT[3], 100.0, CC,
      round(CT[3]/CC*100,1) if CC else None, "원가계산서 직접공사비와 일치"], BLUE)
r += 1
c = s.cell(r,1,"■ 참고 — 별지 및 총액 구성"); c.font = Font(name="맑은 고딕", size=11, bold=True)
s.merge_cells(start_row=r, start_column=1, end_row=r, end_column=11); r += 1
GAN, CHONG, SEP, VAT, TOTAL = 117915952, 383608654, 40455800, 42406445, 466470899
REF = [("별지","본공사 외 (가구·집기·브랜딩·홍보·운영)", SEP, "감정 포함 여부는 재판부 판단 — 「별지_본공사외」 시트", ORAN),
       ("나-ⅱ","원고 직접인건비", 0, "간접노무비·일반관리비에 포함 (직접공사비 미계상)", GRAY),
       ("나-ⅲ","간접공사비 (간접노무비·경비·일반관리비·이윤)", GAN,
        "조달청 2022년 제비율 — 「원가계산서」 시트", GRPF),
       ("총원가","직접공사비 + 간접공사비", CHONG, "", BLUE),
       ("부가세","(총원가 + 별도산출) × 10%", VAT, "", GRAY),
       ("총  액","감정금액 합계 (부가가치세 포함)", TOTAL, "원고 청구 553,057,808원의 84.3%", BLUE)]
for (a,b,v,memo,fl) in REF:
    for j,vv in enumerate([a, None, b, None, None, None, v, None, None, None, memo],1):
        c = s.cell(r,j,vv); c.border = BD; c.fill = fl
        c.font = F(bold=(a in ("총  액","총원가")))
        if j == 7: c.number_format = NF; c.alignment = Alignment(horizontal="right")
        else: c.alignment = Alignment(horizontal="center" if j==1 else "left", wrap_text=True)
    r += 1
s.sheet_view.showGridLines = False

ORDER = ["0.산정기준·방법",COST,"항목별 집계표","감정내역서","일위대가(호표)","단가자료","실비증빙자료",
         "노무비율표","별지_본공사외","공종별집계표","수량대사표","첨부5 3중대사","0.연동구조",
         "일위대가","자재단가조사표","실지출원장(첨부5)","감정내역서_원장(구분·블록)"]
ORDER = [x for x in ORDER if x in wb.sheetnames] + [x for x in wb.sheetnames if x not in ORDER]
wb._sheets = [wb[x] for x in ORDER]; wb.active = 0
wb.save(IN)
print(f"항목별 집계표 — {len(GR)}항목 / 재 {CT[0]:,} 노 {CT[1]:,} 경 {CT[2]:,} 계 {CT[3]:,}")
print(f"  원고 주장 계 {CC:,} → 채택률 {CT[3]/CC*100:.1f}%  / 총액 {TOTAL:,}")
print("  시트:", " → ".join(x for x in ORDER if wb[x].sheet_state == "visible"))
