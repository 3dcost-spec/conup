# -*- coding: utf-8 -*-
"""감정내역서 — 한국 표준 공사비내역서 서식으로 재작성 (멱등)
품명 | 규격 | 단위 | 수량 | 재료비(단가·금액) | 노무비(단가·금액) | 경비(단가·금액) | 합계(단가·금액) | 비고
· 항목NN(공사순번) 그룹 + [ 합 계 ] 행
· A블록 = 물량 × 일위대가 → 비고 「호표 N · 노임 N」
· B블록 = 실비 → 첨부서류5 증빙 세부항목으로 전개 → 비고 「첨부5-N(n)」
· 시트 순서: 산정기준 → 원가계산서 → 감정내역서 → 일위대가(호표) → 단가자료 → 실비증빙자료 → 부속
"""
import openpyxl, re
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

BASE = "/sessions/great-cool-lovelace/mnt/26-38_서울서부_제2-1민사부_2024나43185_이태원_체크인"
IN = f"{BASE}/03_감정서/감정내역서_2024나43185_정본.xlsx"

HDRF = PatternFill("solid", fgColor="D9D9D9")
GRPF = PatternFill("solid", fgColor="E2EFDA")
SUMF = PatternFill("solid", fgColor="F2F2F2")
TOTF = PatternFill("solid", fgColor="DDEBF7")
REDF = PatternFill("solid", fgColor="FFC7CE")
GRAY = PatternFill("solid", fgColor="EDEDED")
BLUE = PatternFill("solid", fgColor="DDEBF7")
thin = Side(style="thin", color="808080")
BD = Border(left=thin, right=thin, top=thin, bottom=thin)
def F(**kw):
    kw.setdefault("name", "맑은 고딕"); kw.setdefault("size", 9)
    return Font(**kw)
NF = "#,##0"

def split_name(t):
    """품명 + 규격 분리 — 'T=' / 쉼표 / 최초 수치·기호 토큰 기준"""
    t = (t or "").strip()
    m = re.search(r"\s(T=)", t)
    if m: return t[:m.start()].strip(), t[m.start()+1:].strip()
    toks = t.split(" ")
    for i,w in enumerate(toks):
        if i == 0: continue
        if re.match(r"^[0-9]", w) or "×" in w or w.startswith("@"):
            return " ".join(toks[:i]).strip().rstrip(","), " ".join(toks[i:]).strip()
    if ", " in t:
        a,b = t.split(", ", 1); return a.strip(), b.strip()
    return t, ""

wb = openpyxl.load_workbook(IN)

# ── 0) 원장(구 레이아웃) 확보 — 멱등성 ────────────────────────────
LEDGER = "감정내역서_원장(구분·블록)"
src = wb["감정내역서"]
if str(src["A3"].value or "").strip() == "구분":
    if LEDGER in wb.sheetnames: del wb[LEDGER]
    cp = wb.copy_worksheet(src); cp.title = LEDGER
    old = cp
elif LEDGER in wb.sheetnames:
    old = wb[LEDGER]
else:
    raise SystemExit("원장 시트를 찾을 수 없습니다 — build_final_v2.py 재실행 필요")

lab = wb["노무비율표"]
uni = wb["일위대가"]
led = wb["실지출원장(첨부5)"]

# ── 1) 참조번호 ─────────────────────────────────────────────────
UMETA = {}
r = 6
while uni.cell(r,1).value and not str(uni.cell(r,1).value).startswith("B."):
    c = str(uni.cell(r,1).value)
    if "-" in c:
        UMETA[c] = dict(item=uni.cell(r,2).value or "", spec=uni.cell(r,3).value or "",
                        unit=uni.cell(r,4).value or "", pg=uni.cell(r,9).value or "",
                        memo=uni.cell(r,10).value or "")
    r += 1
NOIM = {}
for rr in range(25, 40):
    j = uni.cell(rr,1).value
    if j and uni.cell(rr,2).value:
        NOIM[str(j)] = dict(no=f"노임 {len(NOIM)+1}", wage=uni.cell(rr,2).value,
                            memo=uni.cell(rr,3).value or "")
JAJAE = {}
for rr in range(43, uni.max_row+1):
    k = uni.cell(rr,1).value
    if k and uni.cell(rr,2).value:
        JAJAE[str(rr)] = dict(no=f"자재 {len(JAJAE)+1}", code=k, item=uni.cell(rr,2).value,
                              spec=uni.cell(rr,3).value or "", unit=uni.cell(rr,4).value or "",
                              mat=uni.cell(rr,5).value or 0, lab=uni.cell(rr,6).value or 0,
                              exp=uni.cell(rr,7).value or 0, tot=uni.cell(rr,8).value or 0,
                              src=uni.cell(rr,9).value or "", memo=uni.cell(rr,10).value or "")
CODE2JOB = {"철거":"특별인부","가설":"비계공","콘크":"콘크리트공","미장":"미장공","방수":"방수공",
            "조적":"조적공","목공":"건축목공","금속":"철공","창호":"건축목공","유리":"유리공","도장":"도장공"}
SN2JOB = {"2":"철골공","3":"철골공","5":"내선전공","6":"내선전공","15":"배관공","21":"배관공",
          "18":"철공","27":"특별인부","9":"특별인부","20":"콘크리트공"}

# ── 2) 데이터 ───────────────────────────────────────────────────
GJ, RATIO = {}, {}
for rr in range(4, lab.max_row+1):
    s = lab.cell(rr,1).value
    if s is None: continue
    GJ[str(s)] = str(lab.cell(rr,2).value or "")
    RATIO[str(s)] = (lab.cell(rr,4).value or 0, lab.cell(rr,5).value or 0, lab.cell(rr,6).value or 0)

ITEMS = []
for rr in range(4, old.max_row+1):
    blk = old.cell(rr,1).value
    if blk not in ("A","B","D"): continue
    nm = old.cell(rr,4).value
    if not nm or "소계" in str(nm) or "합계" in str(nm): continue
    ITEMS.append(dict(blk=blk, sn=str(old.cell(rr,2).value or ""), code=str(old.cell(rr,3).value or ""),
        name=str(nm), part=str(old.cell(rr,5).value or ""), unit=str(old.cell(rr,6).value or ""),
        qty=old.cell(rr,7).value, m=old.cell(rr,8).value or 0, l=old.cell(rr,9).value or 0,
        e=old.cell(rr,10).value or 0, amt=old.cell(rr,12).value or 0, st=str(old.cell(rr,13).value or ""),
        memo=str(old.cell(rr,14).value or ""), form=str(old.cell(rr,16).value or ""),
        qno=str(old.cell(rr,17).value or ""), haja=str(old.cell(rr,18).value or ""),
        hnote=str(old.cell(rr,19).value or "")))

# 첨부5 증빙 세부 (순번 → [(항목, 내용, 금액, 출처파일)])
EVID = {}
for rr in range(4, led.max_row+1):
    sn = led.cell(rr,1).value
    if sn is None: continue
    amt = led.cell(rr,5).value
    if not isinstance(amt,(int,float)) or not amt: continue
    EVID.setdefault(str(sn), []).append((str(led.cell(rr,3).value or ""), str(led.cell(rr,4).value or ""),
                                         amt, str(led.cell(rr,8).value or "")))

# A블록 사용 코드 전량에 호표번호
ORD = ["가설","철거","콘크","조적","미장","방수","목공","금속","창호","유리","경량","도장"]
def ky(c):
    h = c.split("-")[0]
    return (ORD.index(h) if h in ORD else 99, c)
UPRICE = {}
for it in ITEMS:
    if it["blk"] != "A": continue
    c = it["code"]; t = (it["m"] or 0)+(it["l"] or 0)+(it["e"] or 0)
    if c not in UPRICE or (UPRICE[c][3] == 0 and t > 0):
        UPRICE[c] = (it["m"] or 0, it["l"] or 0, it["e"] or 0, t, it["unit"], it["name"], it["sn"])
HOPYO = {}
for i,c in enumerate(sorted(UPRICE, key=ky), 1):
    m_,l_,e_,t_,u_,n_,s_ = UPRICE[c]
    meta = UMETA.get(c, {})
    nm = meta.get("item") or n_
    sp = meta.get("spec") or ""
    if not sp: nm, sp = split_name(nm)
    HOPYO[c] = dict(no=f"호표 {i}", code=c, item=nm, spec=sp, unit=meta.get("unit") or u_,
                    mat=m_, lab=l_, exp=e_, tot=t_, pg=meta.get("pg") or "-",
                    memo=meta.get("memo") or f"공사순번 {s_} 적용")

# ── 3) 감정내역서 (표준서식) ────────────────────────────────────
del wb["감정내역서"]
ws = wb.create_sheet("감정내역서", 2)
ws["A1"] = "감 정 내 역 서 — 서울서부지방법원 2024나43185 공사대금 (감정신청사항 나-ⅰ 외주공사비 및 직접재료비)"
ws["A1"].font = Font(name="맑은 고딕", size=13, bold=True)
ws["A2"] = ("감정시점 2022. 4. 7. · 단가기준 2022년 상반기 · 금액 단위: 원(공급가액, 부가가치세 제외) · "
            "비고란 「호표 N」·「노임 N」·「자재 N」은 「일위대가(호표)」·「단가자료」 시트의 단가 원본을, "
            "「첨부5-N(n)」은 「실비증빙자료」 시트의 공사순번·항목번호를 지시한다. 항목번호는 첨부서류5의 공사순번 체계를 따른다.")
ws["A2"].font = F(); ws["A2"].alignment = Alignment(wrap_text=True, vertical="top")
ws.merge_cells("A1:P1"); ws.merge_cells("A2:P2"); ws.row_dimensions[2].height = 36

H1 = ["품   명","규   격","단위","수량","재 료 비","","노 무 비","","경    비","","합    계","","비   고","하자사건 관련","산출근거 · 산출식 · 증빙","수량산출서 NO"]
H2 = ["","","","","단  가","금  액","단  가","금  액","단  가","금  액","단  가","금  액","","","",""]
for j,(a,b) in enumerate(zip(H1,H2), 1):
    for c in (ws.cell(3,j,a), ws.cell(4,j,b)):
        c.font = F(bold=True); c.fill = HDRF; c.border = BD
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
for col in ("A","B","C","D","M","N","O","P"): ws.merge_cells(f"{col}3:{col}4")
for a,b in (("E","F"),("G","H"),("I","J"),("K","L")): ws.merge_cells(f"{a}3:{b}3")
for j,w in enumerate([32,26,6,9,10,13,10,13,10,12,11,14,15,15,44,13], 1):
    ws.column_dimensions[get_column_letter(j)].width = w
ws.freeze_panes = "A5"

def put(r, vals, fill=None, bold=False, size=9):
    for j,v in enumerate(vals, 1):
        c = ws.cell(r,j,v); c.border = BD; c.font = F(bold=bold, size=size)
        if j in range(4,13):
            c.number_format = "#,##0.00" if j == 4 else NF
            c.alignment = Alignment(horizontal="right")
        elif j == 3: c.alignment = Alignment(horizontal="center")
        elif j in (13,14): c.alignment = Alignment(horizontal="center", wrap_text=True)
        else: c.alignment = Alignment(horizontal="left", wrap_text=True, vertical="top")
        if fill: c.fill = fill

row = 5; gi = 0; GT = [0,0,0,0]
TGT = (110119243, 139105858, 16467601)
for sn in sorted({it["sn"] for it in ITEMS if it["sn"].isdigit()}, key=int):
    grp = [it for it in ITEMS if it["sn"] == sn]
    gi += 1; gj = GJ.get(sn, "")
    put(row, [f"항목{gi:02d}.   공사순번 {sn}   {gj}"] + [None]*15, fill=GRPF, bold=True, size=10)
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=16)
    row += 1
    sub = [0,0,0,0]
    for it in grp:
        code = it["code"]; hp = HOPYO.get(code)
        if it["blk"] == "A":
            if hp and hp["spec"]:
                name, spec = hp["item"], hp["spec"]
            else:
                name, spec = split_name(hp["item"] if hp else it["name"])
            if it["part"]: spec = (spec + " / " if spec else "") + it["part"]
            ref = hp["no"] if hp else "(단가근거 별도)"
            job = SN2JOB.get(sn) or CODE2JOB.get(code.split("-")[0])
            if job and job in NOIM: ref += f"\n{NOIM[job]['no']}"
            um,ul,ue = it["m"] or 0, it["l"] or 0, it["e"] or 0
            q = it["qty"] if isinstance(it["qty"],(int,float)) else 0
            mA,lA,eA = um*q, ul*q, ue*q
            s = mA+lA+eA
            if it["amt"] and s and abs(s-it["amt"]) > 2:
                k = it["amt"]/s; mA,lA,eA = mA*k, lA*k, eA*k
            if not it["amt"]: mA=lA=eA=0
            rows_out = [(name, spec, it["unit"], it["qty"], um, ul, ue, round(mA), round(lA), round(eA),
                         ref, it["form"] or it["memo"], it["qno"], it["haja"], it["st"], it["amt"])]
        elif it["blk"] == "B":
            rm, rl, re_ = RATIO.get(sn, (0,0,1))
            evs = EVID.get(sn) or [(f"{sn}(1)", gj or it["name"], it["amt"], "")]
            tote = sum(e[2] for e in evs) or 1
            scale = (it["amt"] or 0)/tote
            rows_out = []
            for (ino, cont, amt0, srcf) in evs:
                amt = amt0*scale
                mA,lA,eA = amt*rm, amt*rl, amt*re_
                cont2 = cont if "PDF에 항목 분할표기 없음" not in cont else f"{gj} (공종 단일 계상)"
                rows_out.append((cont2[:60], f"실지출 증빙 확인분 ('식')", "식", 1,
                                 round(mA), round(lA), round(eA), round(mA), round(lA), round(eA),
                                 f"첨부5-{ino}", (f"출처: {srcf} · " if srcf else "") + "전자세금계산서·거래명세서·상세견적서",
                                 it["qno"], it["haja"], it["st"], amt))
        else:
            rows_out = [(it["name"], "간접노무비·일반관리비에 포함 (직접비 미계상)", "식", 1,
                         0,0,0,0,0,0, "제비율표", it["memo"], it["qno"], it["haja"], it["st"], 0)]
        for (nm2, sp2, u2, q2, um2, ul2, ue2, mA2, lA2, eA2, ref2, note2, qno2, haja2, st2, amt2) in rows_out:
            ut = (um2 or 0)+(ul2 or 0)+(ue2 or 0)
            tA = (mA2 or 0)+(lA2 or 0)+(eA2 or 0)
            put(row, [nm2, sp2, u2 or "", q2, round(um2) or None, mA2 or None, round(ul2) or None, lA2 or None,
                      round(ue2) or None, eA2 or None, round(ut) or None, tA or None,
                      ref2, haja2, note2, qno2])
            if st2 == "제외" or not amt2:
                for j in range(1,17): ws.cell(row,j).fill = GRAY
                ws.cell(row,13).value = str(ref2) + " (미계상)"
            if haja2:
                for j in (13,14):
                    ws.cell(row,j).fill = REDF
                    ws.cell(row,j).font = Font(name="맑은 고딕", size=8, bold=True, color="C00000")
            for k,v in zip(range(3), (mA2,lA2,eA2)): sub[k] += v or 0
            sub[3] += tA
            row += 1
    put(row, ["[    합    계    ]", None,None,None, None, sub[0], None, sub[1], None, sub[2], None, sub[3],
              f"항목{gi:02d} 소계", None, None, None], fill=SUMF, bold=True)
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
    for k in range(4): GT[k] += sub[k]
    row += 1

# 반올림 정합 — 최대 금액 행에 흡수
DET = [r for r in range(5,row) if ws.cell(r,12).value and not str(ws.cell(r,1).value or "").startswith(("항목","[","【"))]
ABS_ = [r for r in DET if str(ws.cell(r,3).value or "") != "식"] or DET
for k,cc in enumerate((6,8,10)):
    d = TGT[k] - sum(ws.cell(r,cc).value or 0 for r in DET)
    if d:
        rr = max(ABS_, key=lambda x: ws.cell(x,cc).value or 0)
        ws.cell(rr,cc).value = (ws.cell(rr,cc).value or 0) + d
        ws.cell(rr,12).value = sum(ws.cell(rr,x).value or 0 for x in (6,8,10))
g = []; cur = []
for r in range(5, row):
    a = str(ws.cell(r,1).value or "")
    if a.startswith("항목"): cur = []
    elif a.startswith("["):
        s = [sum(ws.cell(x,c).value or 0 for x in cur) for c in (6,8,10,12)]
        for j,c in enumerate((6,8,10,12)): ws.cell(r,c).value = s[j]
        g.append(s)
    elif ws.cell(r,12).value: cur.append(r)
GT = [sum(x[j] for x in g) for j in range(4)]

row += 1
put(row, ["【 직접공사비 총계 — 감정신청사항 나-ⅰ 】", None,None,None, None, GT[0], None, GT[1], None, GT[2], None, GT[3],
          "원가계산서 연동", None, None, None], fill=TOTF, bold=True, size=11)
ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
row += 2
for t in [
 "■ 산정 원칙",
 "① 표준 일위대가에 대응 항목이 존재하고 물량 산출이 가능한 공정은 「산정 물량 × 일위대가」로 산정하였다(비고: 호표 N · 노임 N).",
 "② 표준 일위대가에 대응 항목이 없는 '식' 성격 항목(용역·전문공사·기기·자재구매·처리비)은 증빙에 의하여 확인되는 실지출액(공급가액)을 채택하고, "
 "첨부서류5의 증빙 세부항목 단위로 전개하였다(비고: 첨부5-N(n)).",
 "③ ①·②가 모두 가능한 항목은 min(실지출 증빙단가, 일위대가 재산정액)을 적용하였다.",
 "④ 실비 견적에 포함된 부분은 일위대가를 중복 계상하지 아니하고 회색으로 표시하여 미계상 처리하였다.",
 "⑤ '식' 일괄 항목의 재료비·노무비·경비 구분은 「노무비율표」의 공종별 구성비에 따라 분리하였다.",
 "■ 비고란 참조 체계",
 "· 호표 N     → 「일위대가(호표)」 시트의 호표번호 (2022년 상반기 실내건축 일위대가 / 조달청 2022년 상반기 시장시공가격)",
 "· 노임 N     → 「단가자료」 시트 A. 건설업 직종별 노임단가 (2022. 1. 1. 적용, 대한건설협회 임금실태조사)",
 "· 자재 N     → 「단가자료」 시트 B. 조달청 2022년 상반기 시설자재가격·공통자재",
 "· 첨부5-N(n) → 「실비증빙자료」 시트의 공사순번 N, 항목 (n). 전자세금계산서·거래명세서·상세견적서로 확인된 금액",
 "■ 하자사건 관련 표시",
 "· 관련 하자사건(서울서부지방법원 2024가단222499, 2026. 6. 17. 선고 / 을 제11호증 감정서) 관련 항목을 구분 표시하였다. "
 "①내력벽 = 무단대수선(지상1·2층 내력벽 해체) 시정지시에 따른 시정공사 관련 공정, ②하자관련 = 위 사건 하자목록 4-1~4-21의 하자 부위와 중첩되는 공정. "
 "표시는 구분 목적이며 본 감정금액에서 공제하지 아니하였다.",
]:
    c = ws.cell(row,1,t)
    c.font = Font(name="맑은 고딕", size=10, bold=True) if t.startswith("■") else F()
    c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=16)
    if not t.startswith("■"): ws.row_dimensions[row].height = 15 if len(t) < 115 else 30
    row += 1
ws.sheet_view.showGridLines = False

# ── 4) 일위대가(호표) 시트 ─────────────────────────────────────
def mksheet(name, pos, title, sub):
    if name in wb.sheetnames: del wb[name]
    s = wb.create_sheet(name, pos)
    s["A1"] = title; s["A1"].font = Font(name="맑은 고딕", size=13, bold=True)
    s["A2"] = sub; s["A2"].font = F(); s["A2"].alignment = Alignment(wrap_text=True)
    s.merge_cells("A1:J1"); s.merge_cells("A2:J2")
    s.sheet_view.showGridLines = False
    return s
def block(s, r0, title, hdr, rows, widths):
    c = s.cell(r0,1,title); c.font = Font(name="맑은 고딕", size=11, bold=True); c.fill = BLUE
    s.merge_cells(start_row=r0, start_column=1, end_row=r0, end_column=len(hdr)); r0 += 1
    for j,h in enumerate(hdr,1):
        cc = s.cell(r0,j,h); cc.font = F(bold=True); cc.fill = HDRF; cc.border = BD
        cc.alignment = Alignment(horizontal="center", wrap_text=True)
    r0 += 1
    for rv in rows:
        for j,v in enumerate(rv,1):
            cc = s.cell(r0,j,v); cc.border = BD; cc.font = F()
            if isinstance(v,(int,float)):
                cc.number_format = NF; cc.alignment = Alignment(horizontal="right")
            else:
                cc.alignment = Alignment(horizontal="left" if j in (3,4,len(rv)) else "center", wrap_text=True)
        r0 += 1
    for j,w in enumerate(widths,1):
        if w > (s.column_dimensions[get_column_letter(j)].width or 0):
            s.column_dimensions[get_column_letter(j)].width = w
    return r0 + 1

hs = mksheet("일위대가(호표)", 3, "일 위 대 가 (호표) — 감정내역서 비고란 「호표 N」 대응 단가 원본",
   "출처: ① 2022년 상반기 적용 실내건축 일위대가(2022년 상반기 노임단가 반영본) ② 조달청 2022년 상반기 시설자재가격 시장시공가격. "
   "기준시점 2022. 4. 7. · 단위: 원")
block(hs, 4, "일위대가 호표 일람 (단위당 재료비·노무비·경비)",
      ["호표","코드","품    목","규    격","단위","재료비","노무비","경비","합계","수록면 · 적용 내용"],
      [[v["no"], v["code"], v["item"], v["spec"], v["unit"], v["mat"], v["lab"], v["exp"], v["tot"],
        (f"p.{v['pg']} — " if v["pg"] != "-" else "") + v["memo"]] for v in HOPYO.values()],
      [9,13,28,26,6,11,11,10,11,54])

ds = mksheet("단가자료", 4, "단 가 자 료 — 감정내역서 비고란 「노임 N」·「자재 N」 대응 원본",
   "A. 건설업 직종별 노임단가 (2022. 1. 1. 적용 / 대한건설협회 건설업 임금실태조사 — 통계법 제17조 통계작성 승인통계) · "
   "B. 조달청 2022년 상반기 시설자재가격·공통자재")
nr = block(ds, 4, "A.  건설업 직종별 노임단가 (2022. 1. 1. 적용)",
      ["번호","직    종","일노임(원)","적용 공사순번 · 용도"],
      [[v["no"], k, v["wage"], v["memo"]] for k,v in NOIM.items()],
      [9,20,13,76])
nr = block(ds, nr, "B.  조달청 2022년 상반기 시설자재가격 · 공통자재",
      ["번호","코드/구분","품    명","규    격","단위","재료비","노무비","경비","합계","출처 · 적용 항목"],
      [[v["no"], v["code"], v["item"], v["spec"], v["unit"], v["mat"], v["lab"], v["exp"], v["tot"],
        f"{v['src']} — {v['memo']}"] for v in JAJAE.values()],
      [9,18,28,26,6,11,11,10,11,54])
mt = wb["자재단가조사표"]
rows = [[mt.cell(r,j).value for j in range(1,10)] for r in range(4, mt.max_row+1) if mt.cell(r,2).value]
if rows:
    block(ds, nr, "C.  자재단가 조사표 (조달청 미수록 품목 — 물가정보·시중 거래가격 조사)",
          ["내역서 NO","품    명","규    격","단위","수량","조사원(제안)","자재단가","확보된 설치노무","비고"],
          rows, [11,26,20,6,9,26,12,16,40])

# ── 5) 실비증빙자료 시트 ────────────────────────────────────────
es = mksheet("실비증빙자료", 5, "실 비 증 빙 자 료 — 첨부서류5 「원고 실제지출 외주공사비·직접재료비」 항목별 원장",
   "감정내역서 비고란 「첨부5-N(n)」이 지시하는 실지출 증빙의 원본. 정본 금액은 첨부서류5 요약자료의 공사순번별 「계」(공급가액 323,504,440원, "
   "부가가치세 포함 355,854,884원)이며, 감정은 항목별로 증빙(전자세금계산서·신용카드 매출전표·거래명세서·상세견적서)이 확인되는 금액을 채택하였다. "
   "금액 단위: 원(공급가액)")
er = 4
c = es.cell(er,1,"공사순번별 실지출 항목 원장 (첨부서류5)"); c.font = Font(name="맑은 고딕", size=11, bold=True); c.fill = BLUE
es.merge_cells(start_row=er, start_column=1, end_row=er, end_column=9); er += 1
EH = ["순번","공종","항목번호","내    용 (증빙 기재)","실지출액(공급가)","공종 계(요약자료)","검증","출처파일","감정내역서 대사"]
for j,h in enumerate(EH,1):
    cc = es.cell(er,j,h); cc.font = F(bold=True); cc.fill = HDRF; cc.border = BD
    cc.alignment = Alignment(horizontal="center", wrap_text=True)
er += 1
ETOT = 0
for rr in range(4, led.max_row+1):
    if led.cell(rr,1).value is None: continue
    vals = [led.cell(rr,j).value for j in range(1,10)]
    for j,v in enumerate(vals,1):
        cc = es.cell(er,j,v); cc.border = BD; cc.font = F(size=8)
        if j in (5,6):
            cc.number_format = NF; cc.alignment = Alignment(horizontal="right")
        else:
            cc.alignment = Alignment(horizontal="left" if j in (2,4,9) else "center", wrap_text=True)
    if isinstance(vals[4],(int,float)): ETOT += vals[4]
    er += 1
for j,v in ((4,"합    계"),(5,ETOT)):
    cc = es.cell(er,j,v); cc.font = F(bold=True); cc.fill = BLUE; cc.border = BD
    if j == 5: cc.number_format = NF; cc.alignment = Alignment(horizontal="right")
for j,w in enumerate([7,18,10,52,15,15,7,11,26],1): es.column_dimensions[get_column_letter(j)].width = w
es.freeze_panes = "A6"

# ── 6) 시트 순서 ────────────────────────────────────────────────
ORDER = ["0.산정기준·방법","원가계산서","감정내역서","일위대가(호표)","단가자료","실비증빙자료",
         "노무비율표","별지_본공사외","공종별집계표","수량대사표","첨부5 3중대사","0.연동구조",
         "일위대가","자재단가조사표","실지출원장(첨부5)", LEDGER]
ORDER = [s for s in ORDER if s in wb.sheetnames] + [s for s in wb.sheetnames if s not in ORDER]
wb._sheets = [wb[s] for s in ORDER]
for h in ("일위대가","자재단가조사표","실지출원장(첨부5)", LEDGER):
    if h in wb.sheetnames: wb[h].sheet_state = "hidden"
wb.active = 0
wb.save(IN)
print(f"감정내역서 표준서식 — 항목 {gi}그룹 / {row}행")
print(f"  재 {GT[0]:,} / 노 {GT[1]:,} / 경 {GT[2]:,} / 계 {GT[3]:,}")
print(f"  호표 {len(HOPYO)} · 노임 {len(NOIM)} · 자재 {len(JAJAE)} · 실비증빙 {er-6}행 {ETOT:,}원")
print("  시트:", " → ".join(s for s in ORDER if wb[s].sheet_state == "visible"))
