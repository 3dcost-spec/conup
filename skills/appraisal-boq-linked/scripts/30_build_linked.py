# -*- coding: utf-8 -*-
"""전 시트 수식 연동 (1세트)
수량산출(물량) ┐
일위대가(호표) ├→ 감정내역서 → 항목별 집계표 → 원가계산서 → 총공사비
단가자료      │
실비증빙자료   ┘   별도산출 내역서 ─────────────→ 원가계산서(본공사 외)
하나를 수정하면 전부 자동 재계산된다.
"""
import openpyxl, re
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

BASE = "/sessions/great-cool-lovelace/mnt/26-38_서울서부_제2-1민사부_2024나43185_이태원_체크인"
IN = f"{BASE}/03_감정서/감정내역서_2024나43185_정본.xlsx"
TK = f"{BASE}/10_도면자동수량산출/02_수량산출/물량산출서_2024나43185_정본.xlsx"

HDRF = PatternFill("solid", fgColor="D9D9D9"); BLUE = PatternFill("solid", fgColor="DDEBF7")
GRAY = PatternFill("solid", fgColor="EDEDED"); YEL = PatternFill("solid", fgColor="FFF2CC")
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
ws = wb["감정내역서"]; hs = wb["일위대가(호표)"]; ds = wb["단가자료"]
es = wb["실비증빙자료"]; lab = wb["노무비율표"]; sep = wb["별지_본공사외"]

# ── 1) 「수량산출(물량)」 시트 편입 (물량산출서 3.물량산출) ──────────
tk = openpyxl.load_workbook(TK, data_only=True)["3.물량산출"]
QS = "수량산출(물량)"
if QS in wb.sheetnames: del wb[QS]
q = wb.create_sheet(QS)
q["A1"] = "수 량 산 출 (물량) — 감정내역서 수량(D열)의 산출 원본"
q["A1"].font = Font(name="맑은 고딕", size=13, bold=True)
q["A2"] = ("준공도서 원도면 판독·현장조사 실측·일자별 공사사진 및 공사 전후 비교사진을 근거로 산출한 물량. "
           "이 시트의 「수량」을 수정하면 감정내역서·항목별 집계표·원가계산서의 금액이 자동으로 재계산된다. "
           "노랑=추정 / 회색=산정 제외")
q["A2"].font = F(); q["A2"].alignment = Alignment(wrap_text=True, vertical="top")
q.merge_cells("A1:H1"); q.merge_cells("A2:H2"); q.row_dimensions[2].height = 32
QH = ["공사순번","일위대가 코드","품    명","규    격","단위","산    출    식","수    량","근거 · 비고"]
for j,h in enumerate(QH,1):
    c = q.cell(3,j,h); c.font = F(bold=True); c.fill = HDRF; c.border = BD
    c.alignment = Alignment(horizontal="center", wrap_text=True)
QROW = {}   # (순번, 코드) → 행
qr = 4
for r in range(4, tk.max_row+1):
    sn, code = tk.cell(r,1).value, tk.cell(r,2).value
    if not code: continue
    fg = tk.cell(r,1).fill.fgColor.rgb
    vals = [sn, code, tk.cell(r,3).value, tk.cell(r,4).value, tk.cell(r,5).value,
            tk.cell(r,6).value, tk.cell(r,7).value, tk.cell(r,8).value]
    for j,v in enumerate(vals,1):
        c = q.cell(qr,j,v); c.border = BD; c.font = F(size=8)
        if j == 7: c.number_format = "#,##0.00"; c.alignment = Alignment(horizontal="right")
        else: c.alignment = Alignment(horizontal="left" if j in (3,4,6,8) else "center", wrap_text=True)
        if fg == "00EDEDED": c.fill = GRAY
        elif fg == "00FFF2CC": c.fill = YEL
    QROW[(str(sn), str(code))] = qr
    qr += 1
for j,w in enumerate([9,14,26,22,6,44,11,44],1): q.column_dimensions[get_column_letter(j)].width = w
q.freeze_panes = "A4"; q.sheet_view.showGridLines = False

# ── 2) 참조 인덱스 ─────────────────────────────────────────────
HROW = {}   # 호표 N → (행, 코드)
for r in range(4, hs.max_row+1):
    v = hs.cell(r,1).value
    if isinstance(v,str) and v.startswith("호표"): HROW[v.strip()] = (r, str(hs.cell(r,2).value or ""))
EROW = {}   # 항목번호 → 행 (실비증빙자료)
for r in range(4, es.max_row+1):
    k = es.cell(r,3).value
    if k: EROW[str(k).strip()] = r
LROW = {}   # 순번 → 노무비율표 행 (D=재료비율 E=노무비율 F=경비율)
for r in range(4, lab.max_row+1):
    s = lab.cell(r,1).value
    if s is not None: LROW[str(s)] = r

# ── 3) 감정내역서 수식화 ────────────────────────────────────────
Qn, Un, En = f"'{QS}'", "'일위대가(호표)'", "'실비증빙자료'"
Ln = "'노무비율표'"
cur_sn = None; gstart = None
GSUM = []          # (합계행, 항목번호, 순번, 공종)
n_a = n_b = n_skip = 0
detail = []
for r in range(5, ws.max_row+1):
    a = str(ws.cell(r,1).value or "")
    if a.startswith("항목"):
        t = a.split(); cur_sn = t[2] if len(t) > 2 else ""
        cur_no = t[0].rstrip("."); cur_gj = " ".join(t[3:]) if len(t) > 3 else ""
        gstart = r + 1; detail = []
        continue
    if a.startswith("["):
        if detail:
            f_, l_ = min(detail), max(detail)
            for cc in (6,8,10,12):
                col = get_column_letter(cc)
                ws.cell(r,cc).value = f"=SUM({col}{f_}:{col}{l_})"
                ws.cell(r,cc).number_format = NF
        GSUM.append((r, cur_no, cur_sn, cur_gj))
        continue
    if a.startswith(("【","■","·","①","②","③","④","⑤")) or not a: continue
    ref = str(ws.cell(r,13).value or "")
    if "(미계상)" in ref:
        n_skip += 1; continue
    m = re.match(r"호표 (\d+)", ref)
    if m:
        key = f"호표 {m.group(1)}"
        hr, code = HROW.get(key, (None, ""))
        if hr:
            qk = QROW.get((cur_sn, code))
            if qk: ws.cell(r,4).value = f"={Qn}!G{qk}"
            ws.cell(r,5).value  = f"={Un}!F{hr}"
            ws.cell(r,7).value  = f"={Un}!G{hr}"
            ws.cell(r,9).value  = f"={Un}!H{hr}"
            ws.cell(r,6).value  = f"=ROUND(D{r}*E{r},0)"
            ws.cell(r,8).value  = f"=ROUND(D{r}*G{r},0)"
            ws.cell(r,10).value = f"=ROUND(D{r}*I{r},0)"
            ws.cell(r,11).value = f"=E{r}+G{r}+I{r}"
            ws.cell(r,12).value = f"=F{r}+H{r}+J{r}"
            n_a += 1; detail.append(r)
        continue
    m = re.match(r"첨부5-(.+)$", ref)
    if m:
        er = EROW.get(m.group(1).strip())
        lr = LROW.get(cur_sn)
        if er and lr:
            ws.cell(r,4).value  = 1
            ws.cell(r,6).value  = f"=ROUND({En}!E{er}*{Ln}!D{lr},0)"
            ws.cell(r,8).value  = f"=ROUND({En}!E{er}*{Ln}!E{lr},0)"
            ws.cell(r,10).value = f"={En}!E{er}-F{r}-H{r}"
            ws.cell(r,5).value  = f"=F{r}"
            ws.cell(r,7).value  = f"=H{r}"
            ws.cell(r,9).value  = f"=J{r}"
            ws.cell(r,11).value = f"=E{r}+G{r}+I{r}"
            ws.cell(r,12).value = f"=F{r}+H{r}+J{r}"
            n_b += 1; detail.append(r)
        continue
# 총계행
TOTROW = None
for r in range(5, ws.max_row+1):
    if str(ws.cell(r,1).value or "").startswith("【"):
        TOTROW = r
        for cc in (6,8,10,12):
            col = get_column_letter(cc)
            ws.cell(r,cc).value = "=" + "+".join(f"{col}{g[0]}" for g in GSUM)
            ws.cell(r,cc).number_format = NF
        break
for r in range(5, ws.max_row+1):
    for cc in range(4,13):
        c = ws.cell(r,cc)
        if isinstance(c.value,str) and c.value.startswith("="):
            c.number_format = "#,##0.00" if cc == 4 else NF

# ── 4) 항목별 집계표 = 감정내역서 참조 ──────────────────────────
sm = wb["항목별 집계표"]
Wn = "'감정내역서'"
row = 4; last = None
for (sr, no, sn, gj) in GSUM:
    if str(sm.cell(row,1).value or "").strip() != no:
        # 항목번호 순서가 어긋나면 탐색
        f_ = next((rr for rr in range(4, sm.max_row+1) if str(sm.cell(rr,1).value or "").strip() == no), None)
        if f_ is None: row += 1; continue
        row = f_
    for j,src in ((4,"F"),(5,"H"),(6,"J"),(7,"L")):
        sm.cell(row,j).value = f"={Wn}!{src}{sr}"; sm.cell(row,j).number_format = NF
    sm.cell(row,8).value = f"=IFERROR(ROUND(G{row}/{Wn}!L{TOTROW}*100,2),0)"
    sm.cell(row,8).number_format = "0.00"
    if sm.cell(row,9).value:
        sm.cell(row,10).value = f"=IFERROR(ROUND(G{row}/I{row}*100,1),0)"
        sm.cell(row,10).number_format = "0.0"
    last = row; row += 1
SUB = next((rr for rr in range(4, sm.max_row+1) if str(sm.cell(rr,1).value or "").strip() == "소  계"), None)
if SUB:
    for j in range(4,8):
        col = get_column_letter(j)
        sm.cell(SUB,j).value = f"=SUM({col}4:{col}{last})"; sm.cell(SUB,j).number_format = NF
    sm.cell(SUB,9).value = f"=SUM(I4:I{last})"; sm.cell(SUB,9).number_format = NF
    sm.cell(SUB,10).value = f"=IFERROR(ROUND(G{SUB}/I{SUB}*100,1),0)"; sm.cell(SUB,10).number_format = "0.0"

# ── 5) 별도산출 내역서 (별지) 정비 + 합계행 수식 ─────────────────
SLAST = sep.max_row
while SLAST > 4 and sep.cell(SLAST,5).value is None: SLAST -= 1
SEPTOT = SLAST if str(sep.cell(SLAST,3).value or "").strip() == "별지 합계" else None
if SEPTOT:
    sep.cell(SEPTOT,5).value = f"=SUM(E4:E{SEPTOT-1})"
    sep.cell(SEPTOT,5).number_format = NF
    sep.cell(SEPTOT,5).font = F(bold=True); sep.cell(SEPTOT,5).fill = BLUE
sep["A1"] = "별 도 산 출 내 역 서 — 본공사 외 항목 (가구·집기·브랜딩·홍보·운영)"
sep["A1"].font = Font(name="맑은 고딕", size=13, bold=True)
sep["A2"] = ("감정 포함 여부에 다툼이 있는 항목. 본공사(감정내역서) 합계에서 제외하고 여기에 별도 계상하였다. "
             "재판부 판단에 따라 가산할 수 있도록 항목·금액을 분리하여 제시하였다. "
             "이 시트의 합계가 「원가계산서」의 (본공사 외) 금액으로 연동된다.")
sep["A2"].font = F(); sep["A2"].alignment = Alignment(wrap_text=True, vertical="top")

# ── 6) 원가계산서 연동 ──────────────────────────────────────────
cs = wb[COST]
Sn = "'항목별 집계표'"
if SUB:
    cs["D3"] = f"={Sn}!D{SUB}"
    cs["D4"] = f"={Sn}!E{SUB}"
    cs["D5"] = f"={Sn}!F{SUB}"
if SEPTOT:
    for r in range(3, cs.max_row+1):
        if "본공사 외" in str(cs.cell(r,2).value or ""):
            cs.cell(r,4).value = f"='별지_본공사외'!E{SEPTOT}"
            cs.cell(r,4).number_format = NF; break
for r in range(3, cs.max_row+1):
    c = cs.cell(r,4)
    if isinstance(c.value,str) and c.value.startswith("="): c.number_format = NF

# ── 7) 연동구조 안내 시트 갱신 ──────────────────────────────────
LK = "0.연동구조"
if LK in wb.sheetnames: del wb[LK]
lk = wb.create_sheet(LK)
lk["A1"] = "시트 연동 구조 — 하나를 수정하면 전부 자동 재계산"
lk["A1"].font = Font(name="맑은 고딕", size=13, bold=True)
lk.merge_cells("A1:D1")
LKH = ["단계","시트","산출 내용","연동 방식 (수식)"]
for j,h in enumerate(LKH,1):
    c = lk.cell(3,j,h); c.font = F(bold=True); c.fill = HDRF; c.border = BD
    c.alignment = Alignment(horizontal="center")
LKR = [
 ("①","수량산출(물량)","공사순번·일위대가 코드별 산출식과 수량",
  "물량산출서(원도면 판독·실측·사진)에서 전사. 여기의 「수량」이 최상위 입력값"),
 ("①","일위대가(호표)","호표별 단위당 재료비·노무비·경비",
  "2022년 상반기 실내건축 일위대가 및 조달청 시장시공가격. 여기의 「단가」가 최상위 입력값"),
 ("①","단가자료","노임 N(직종별 노임단가) · 자재 N(조달청 시설자재가격)","일위대가 호표의 구성 근거"),
 ("①","실비증빙자료","첨부서류5 공사순번별 실지출 항목 원장",
  "전자세금계산서·거래명세서·상세견적서 확인액. 여기의 「실지출액」이 최상위 입력값"),
 ("①","노무비율표","공종별 재료비·노무비·경비 구성비","실비('식' 일괄) 항목의 재/노/경 분리 비율"),
 ("②","감정내역서","항목별 품명·규격·단위·수량·재료비·노무비·경비·합계",
  "수량 = 수량산출(물량)!G · 단가 = 일위대가(호표)!F·G·H · 금액 = 수량 × 단가 / "
  "실비 항목 금액 = 실비증빙자료!E × 노무비율표!D·E · 항목 [합계] = SUM"),
 ("③","항목별 집계표","항목01~항목33 재료비·노무비·경비·합계·구성비·채택률",
  "= 감정내역서의 항목별 [합계] 행 참조 · 소계 = SUM"),
 ("④","원가계산서","직접비 → 간접노무비·제경비·일반관리비·이윤 → 총공사비",
  "재료비·노무비·경비 = 항목별 집계표 소계 참조 · 이하 제비율(F열) 자동 계산"),
 ("④","별지_본공사외","별도산출 항목 리스트 및 합계",
  "합계 = SUM → 원가계산서의 (본공사 외) 금액으로 연동"),
 ("⑤","총공사비","공사비 소계 + 본공사 외 + 부가가치세","원가계산서 내부 수식"),
]
r = 4
for rv in LKR:
    for j,v in enumerate(rv,1):
        c = lk.cell(r,j,v); c.border = BD; c.font = F()
        c.alignment = Alignment(horizontal="center" if j==1 else "left", wrap_text=True, vertical="top")
    r += 1
for j,w in enumerate([7,20,44,72],1): lk.column_dimensions[get_column_letter(j)].width = w
lk.sheet_view.showGridLines = False

ORDER = ["0.산정기준·방법","0.연동구조",COST,"항목별 집계표","감정내역서","수량산출(물량)",
         "일위대가(호표)","단가자료","실비증빙자료","노무비율표","별지_본공사외",
         "공종별집계표","수량대사표","첨부5 3중대사",
         "일위대가","자재단가조사표","실지출원장(첨부5)","감정내역서_원장(구분·블록)"]
ORDER = [x for x in ORDER if x in wb.sheetnames] + [x for x in wb.sheetnames if x not in ORDER]
wb._sheets = [wb[x] for x in ORDER]
for h in ("일위대가","자재단가조사표","실지출원장(첨부5)","감정내역서_원장(구분·블록)","공종별집계표","수량대사표"):
    if h in wb.sheetnames: wb[h].sheet_state = "hidden"
wb.active = 0
wb.save(IN)
print(f"수식 연동 완료 — A블록 {n_a}행 · 실비 {n_b}행 · 미계상 {n_skip}행 / 항목 {len(GSUM)}그룹")
print(f"  수량산출(물량) {qr-4}행 · 호표 {len(HROW)} · 실비증빙 {len(EROW)}항목")
print(f"  총계행 감정내역서!L{TOTROW} → 항목별 집계표 소계 G{SUB} → 원가계산서 D3~D5")
print("  시트:", " → ".join(x for x in ORDER if wb[x].sheet_state == "visible"))
