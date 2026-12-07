#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""콘업 자재검수요청서(.xlsx) 자동 채움 스크립트.
사진(송장·납품서) 판독 결과를 자재검수요청서 템플릿에 채워 넣는다.
서식: 데이터 셀 가운데 정렬 / 반입·누계 수량 소수점 3자리(0.000) / 송장에 없는 콘업·감리 정보는 공란.
사용: python fill_material_inspection.py --template T.xlsx --out O.xlsx --data data.json
"""
import argparse, json
import openpyxl
from openpyxl.styles import Alignment

CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
FIRST_DATA_ROW, LAST_DATA_ROW = 6, 13
COL = {"자재명":"A","규격":"C","반입수량":"F","누계수량":"H","비고":"J"}

def fill(template, out, data):
    wb = openpyxl.load_workbook(template)
    ws = wb["Report1"] if "Report1" in wb.sheetnames else wb.active
    if data.get("현장명"): ws["B2"] = data["현장명"]
    ws["F5"] = "반입수량(TON)"; ws["H5"] = "누계수량(TON)"
    gj = (data.get("공종") or "").strip()
    chk = lambda t: "✓" if gj == t else "   "
    ws["B4"] = f" [ {chk('건축')} ]건축    [ {chk('토목')} ]토목     [ {chk('기계')} ]기계      [ {chk('기타')} ]기타"
    for i, r in enumerate(data.get("행", [])):
        rn = FIRST_DATA_ROW + i
        if rn > LAST_DATA_ROW: break
        for key, col in COL.items():
            cell = ws[f"{col}{rn}"]
            val = r.get(key)
            cell.value = val if (val not in (None, "")) else None
            cell.alignment = CENTER
            if key in ("반입수량","누계수량") and val not in (None, ""):
                cell.number_format = "0.000"
    if data.get("제조회사"): ws["B14"] = data["제조회사"]
    ks = data.get("ks")
    if ks is True:  ws["G14"] = "[  ✓  ]KS     [     ]비KS     [     ]기타"
    elif ks is False: ws["G14"] = "[     ]KS     [  ✓  ]비KS     [     ]기타"
    ws["B16"] = "  [ ✓ ]자재검수 점검표   [ ✓ ] 공급업체 송장ㆍ거래명세표 등 사본   [ ✓ ] 사진대지"
    if data.get("요청일"):
        y,m,d = data["요청일"].split("-"); ws["A22"] = f"{y}년 {m}월 {d}일"
    for c in ["B3","I19","I22","B27","B28","I31","I33"]: ws[c] = None
    ws["A33"] = "년        월        일"
    wb.save(out); return out

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--data", required=True)
    a = ap.parse_args()
    with open(a.data, encoding="utf-8") as f: d = json.load(f)
    print("saved:", fill(a.template, a.out, d))
