# -*- coding: utf-8 -*-
"""수식 재계산 결과를 전 문서에 반영 (감정서 v7 · 항목별 집계표 참고행 · 산정기준 · 수량산출서)"""
import openpyxl, re
from docx import Document
BASE = "/sessions/great-cool-lovelace/mnt/26-38_서울서부_제2-1민사부_2024나43185_이태원_체크인"
IN = f"{BASE}/03_감정서/감정내역서_2024나43185_정본.xlsx"
Q  = f"{BASE}/03_감정서/수량산출서_2024나43185_정본.xlsx"
V7 = f"{BASE}/03_감정서/감정보고서_초안_2024나43185_v7.docx"

MAP = {265692702:265692707, 383608654:383608661, 466470899:466470907,
       117915952:117915954, 42406445:42406446, 56768078:56768083,
       47187057:47187058, 19816079:19816080, 7302295:7302296}
SUB = [(f"{a:,}", f"{b:,}") for a,b in MAP.items()]

# ① 감정서 v7
doc = Document(V7); n = 0
def fix(paras):
    global n
    for p in paras:
        t = p.text
        for a,b in SUB:
            if a in t: t = t.replace(a,b); n += 1
        if t != p.text:
            if p.runs:
                p.runs[0].text = t
                for x in p.runs[1:]: x.text = ""
            else: p.add_run(t)
fix(doc.paragraphs)
for tb in doc.tables:
    for r in tb.rows:
        for c in r.cells: fix(c.paragraphs)
doc.save(V7)
print(f"감정서 v7 금액 갱신 {n}건")

# ② 감정내역서 워크북 — 고정값 셀
wb = openpyxl.load_workbook(IN)
m = 0
for sn in ("항목별 집계표", "0.산정기준·방법"):
    if sn not in wb.sheetnames: continue
    s = wb[sn]
    for row in s.iter_rows():
        for c in row:
            if isinstance(c.value, (int, float)) and int(c.value) in MAP:
                c.value = MAP[int(c.value)]; m += 1
            elif isinstance(c.value, str) and not c.value.startswith("="):
                t = c.value
                for a,b in SUB:
                    if a in t: t = t.replace(a,b)
                if t != c.value: c.value = t; m += 1
wb.save(IN)
print(f"워크북 고정값 갱신 {m}건")

# ③ 수량산출서 안분 재정합
D = 265692707
wq = openpyxl.load_workbook(Q); qs = wq["수량산출서"]
lr = next((r for r in range(4, qs.max_row+1) if str(qs.cell(r,14).value or "") == "합  계"), None)
if lr:
    tot = sum(qs.cell(r,15).value or 0 for r in range(4, lr))
    d = D - tot
    if d:
        best = max(range(4, lr), key=lambda r: qs.cell(r,15).value or 0)
        qs.cell(best,15).value = (qs.cell(best,15).value or 0) + d
    qs.cell(lr,15).value = D
    qs.cell(lr,16).value = f"= 직접공사비 {D:,}원 (정합)"
    t2 = str(qs["A2"].value or "")
    for a,b in SUB: t2 = t2.replace(a,b)
    qs["A2"] = t2
wq.save(Q)
print(f"수량산출서 안분 합계 {D:,}원 정합")
