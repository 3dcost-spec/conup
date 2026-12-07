#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
qto_verify.py - 수량산출서(XLSX) 산출식 ↔ 기재수량 교차검증기

dxf_takeoff.py / ifc_takeoff.py 가 생성한 원장은 물론, 감정인·시공사가 작성한
일반 수량산출서 XLSX에도 사용할 수 있다.

검증 내용
  1) 산출식 문자열을 안전하게 평가(eval 금지, ast 기반 사칙연산·괄호만 허용)
  2) 계산값과 기재수량의 일치 여부 대사
  3) 산출식 없이 값만 있는 행(하드코딩 의심) 적발
  4) 평가 불가 산출식(문자 혼입 등) 적발

의존: openpyxl
"""

from __future__ import annotations

import argparse
import ast
import math
import os
import re
import sys
import traceback

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

try:
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
except ImportError:
    print("[오류] openpyxl 이 설치되어 있지 않습니다.  →  pip install openpyxl", file=sys.stderr)
    raise SystemExit(2)


# ---------------------------------------------------------------------------
# 1. 안전한 산출식 평가기 (eval 사용 금지)
# ---------------------------------------------------------------------------

_ALLOWED_BINOP = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.Mod)
_ALLOWED_UNARY = (ast.UAdd, ast.USub)

# 산출식에서 흔히 붙는 단위 표기(계산에 영향 없음) - 제거 대상
_UNIT_TOKENS = ["㎡", "㎥", "㎟", "㎣", "㎠", "㎤", "m2", "m3", "M2", "M3",
                "EA", "ea", "Ea", "개소", "개", "본", "식", "군데", "장", "매",
                "㎏", "kg", "KG", "ton", "TON", "톤", "㎜", "㎝", "cm", "mm"]


def normalize_formula(s: str) -> str:
    """산출식 문자열을 계산 가능한 형태로 정규화한다(× → *, 천단위 콤마 제거 등).
    정규화 결과는 리포트에 그대로 남겨 무엇을 어떻게 바꿨는지 확인할 수 있게 한다."""
    t = str(s).strip()
    if t.startswith("="):            # 엑셀 수식 표기 제거
        t = t[1:]
    t = t.replace("\n", " ").replace("\t", " ")
    # 곱셈/나눗셈/마이너스 기호 변형 정규화
    for a, b in [("×", "*"), ("✕", "*"), ("╳", "*"), ("·", "*"), ("∗", "*"),
                 ("÷", "/"), ("−", "-"), ("–", "-"), ("—", "-"),
                 ("（", "("), ("）", ")"), ("［", "("), ("］", ")"),
                 ("[", "("), ("]", ")"), ("{", "("), ("}", ")"),
                 ("＋", "+"), ("／", "/"), ("＊", "*")]:
        t = t.replace(a, b)
    # 단위 표기 제거 (긴 토큰부터)
    for u in sorted(_UNIT_TOKENS, key=len, reverse=True):
        t = t.replace(u, "")
    # 숫자 사이의 x / X 는 곱셈으로 간주 (예: 3.6x2.4)
    t = re.sub(r"(?<=[\d\)\s])[xX](?=[\s\d\(])", "*", t)
    # 천단위 콤마 제거 (숫자,3자리 형태만)
    t = re.sub(r"(?<=\d),(?=\d{3}(\D|$))", "", t)
    t = t.replace(" ", "")
    return t


def safe_eval(expr: str):
    """ast 로 파싱하여 숫자·사칙연산·괄호만 허용해 계산한다.
    반환: (값, 오류사유). 값이 None 이면 평가 실패."""
    if expr is None or expr == "":
        return None, "산출식이 비어 있음"
    if len(expr) > 20000:
        return None, "산출식이 너무 김(20,000자 초과)"

    bad = set(re.findall(r"[^0-9\.\+\-\*\/\(\)eE%]", expr))
    if bad:
        return None, f"계산 불가 문자 포함: {' '.join(sorted(bad))}"

    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as ex:
        return None, f"수식 구문 오류: {ex.msg}"

    def _ev(node, depth=0):
        if depth > 200:
            raise ValueError("수식 중첩이 너무 깊음")
        if isinstance(node, ast.Expression):
            return _ev(node.body, depth + 1)
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
                raise ValueError("숫자가 아닌 상수 사용")
            return float(node.value)
        if isinstance(node, ast.UnaryOp):
            if not isinstance(node.op, _ALLOWED_UNARY):
                raise ValueError("허용되지 않은 단항 연산자")
            v = _ev(node.operand, depth + 1)
            return -v if isinstance(node.op, ast.USub) else v
        if isinstance(node, ast.BinOp):
            if not isinstance(node.op, _ALLOWED_BINOP):
                raise ValueError("허용되지 않은 연산자(사칙연산·괄호만 허용)")
            a = _ev(node.left, depth + 1)
            b = _ev(node.right, depth + 1)
            if isinstance(node.op, ast.Add):
                return a + b
            if isinstance(node.op, ast.Sub):
                return a - b
            if isinstance(node.op, ast.Mult):
                return a * b
            if isinstance(node.op, ast.Div):
                if b == 0:
                    raise ValueError("0으로 나눗셈")
                return a / b
            if isinstance(node.op, ast.Mod):
                if b == 0:
                    raise ValueError("0으로 나머지 연산")
                return a % b
            if isinstance(node.op, ast.Pow):
                if abs(b) > 8:
                    raise ValueError("거듭제곱 지수가 과도함(±8 초과)")
                return a ** b
        raise ValueError(f"허용되지 않은 수식 요소: {type(node).__name__}")

    try:
        v = _ev(tree)
    except Exception as ex:
        return None, f"평가 실패: {ex}"
    if isinstance(v, complex) or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
        return None, "계산 결과가 유효한 실수가 아님"
    return float(v), ""


# ---------------------------------------------------------------------------
# 2. 시트 구조 자동 인식
# ---------------------------------------------------------------------------

FORMULA_KEYS = ["산출식", "산식", "계산식", "수식", "산출근거"]
QTY_KEYS = ["수량", "물량", "합계수량", "계산수량", "면적", "길이", "값", "개수", "체적"]
NAME_KEYS = ["명칭", "품명", "공종", "항목", "구분", "실명", "레이어", "ifc타입", "부위", "위치", "내역"]


def _norm(s) -> str:
    return re.sub(r"[\s_\-\.]", "", str(s or "")).lower()


def detect_layout(ws, header_row=None, formula_col=None, qty_col=None, name_col=None, scan_rows=15):
    """시트에서 헤더 행과 산출식·수량·명칭 열의 위치를 자동으로 찾는다."""
    max_c = min(ws.max_column or 1, 80)
    max_r = min(ws.max_row or 1, scan_rows)

    def col_index(spec):
        """A / 3 / 헤더명 어느 형태로 지정해도 열 번호로 변환한다."""
        if spec is None:
            return None
        s = str(spec).strip()
        if s.isdigit():
            return int(s)
        if re.fullmatch(r"[A-Za-z]{1,3}", s):
            n = 0
            for ch in s.upper():
                n = n * 26 + (ord(ch) - 64)
            return n
        return ("HEADER", s)

    fspec, qspec, nspec = col_index(formula_col), col_index(qty_col), col_index(name_col)

    hrow = int(header_row) if header_row else None
    if hrow is None:
        best, best_score = None, 0
        for r in range(1, max_r + 1):
            score = 0
            for c in range(1, max_c + 1):
                h = _norm(ws.cell(row=r, column=c).value)
                if not h:
                    continue
                if any(k in h for k in FORMULA_KEYS):
                    score += 3
                if any(_norm(k) in h for k in QTY_KEYS):
                    score += 2
                if any(_norm(k) in h for k in NAME_KEYS):
                    score += 1
            if score > best_score:
                best, best_score = r, score
        hrow = best
    if hrow is None:
        return None

    headers = {c: _norm(ws.cell(row=hrow, column=c).value) for c in range(1, max_c + 1)}

    def find(spec, keys, exclude_cols=()):
        if isinstance(spec, int):
            return spec
        if isinstance(spec, tuple):  # ("HEADER", 이름)
            want = _norm(spec[1])
            for c, h in headers.items():
                if h == want or (want and want in h):
                    return c
            return None
        for k in keys:
            kk = _norm(k)
            for c, h in sorted(headers.items()):
                if c in exclude_cols or not h:
                    continue
                if h == kk:
                    return c
        for k in keys:
            kk = _norm(k)
            for c, h in sorted(headers.items()):
                if c in exclude_cols or not h:
                    continue
                if kk in h:
                    return c
        return None

    fcol = find(fspec, FORMULA_KEYS)
    qcol = find(qspec, QTY_KEYS, exclude_cols={fcol} if fcol else ())
    ncol = find(nspec, NAME_KEYS, exclude_cols={fcol, qcol})
    return {"header_row": hrow, "formula_col": fcol, "qty_col": qcol, "name_col": ncol}


def to_number(v):
    """셀 값을 실수로 변환한다. 변환 불가 시 (None, 사유)."""
    if v is None:
        return None, "값 없음"
    if isinstance(v, bool):
        return None, "논리값(TRUE/FALSE)은 수량이 아님"
    if isinstance(v, (int, float)):
        return float(v), ""
    s = str(v).strip()
    if s == "":
        return None, "값 없음"
    s2 = s.replace(",", "").replace(" ", "")
    for u in sorted(_UNIT_TOKENS, key=len, reverse=True):
        s2 = s2.replace(u, "")
    try:
        return float(s2), ""
    except ValueError:
        return None, f"숫자로 변환 불가: '{s}'"


# ---------------------------------------------------------------------------
# 3. 검증 실행
# ---------------------------------------------------------------------------

def verify_sheet(path, ws_f, ws_v, layout, tol_abs, tol_rel, min_row=None):
    """한 시트를 행 단위로 검증하여 결과 레코드 목록을 반환한다."""
    out = []
    hrow = layout["header_row"]
    fcol, qcol, ncol = layout["formula_col"], layout["qty_col"], layout["name_col"]
    start = min_row or (hrow + 1)

    for r in range(start, (ws_f.max_row or hrow) + 1):
        raw_f = ws_f.cell(row=r, column=fcol).value if fcol else None
        raw_q_v = ws_v.cell(row=r, column=qcol).value if qcol else None
        raw_q_f = ws_f.cell(row=r, column=qcol).value if qcol else None
        name = ws_f.cell(row=r, column=ncol).value if ncol else None
        if name in (None, ""):
            # 명칭 열이 비면 그 행의 첫 문자열 셀을 항목명으로 쓴다
            for c in range(1, min(ws_f.max_column or 1, 12) + 1):
                v = ws_f.cell(row=r, column=c).value
                if isinstance(v, str) and v.strip():
                    name = v.strip()
                    break

        f_txt = "" if raw_f is None else str(raw_f).strip()
        has_f = f_txt != ""
        qty_val, qty_note = to_number(raw_q_v if raw_q_v is not None else raw_q_f)
        has_q = qty_val is not None

        if not has_f and not has_q:
            continue  # 빈 행

        rec = {
            "파일": os.path.basename(path), "시트": ws_f.title, "행": r,
            "항목": str(name or "")[:120],
            "산출식(원문)": f_txt[:2000], "정규화식": "", "계산값": None,
            "기재수량": qty_val, "차이": None, "차이율(%)": None,
            "판정": "", "사유": "",
        }

        if not has_f and has_q:
            rec["판정"] = "하드코딩 의심"
            rec["사유"] = "산출식 없이 수량 값만 기재됨. 산출 근거를 확인하십시오."
            if isinstance(raw_q_f, str) and str(raw_q_f).startswith("="):
                rec["사유"] += f" (셀에 엑셀 수식 '{str(raw_q_f)[:80]}' 존재 → 수식 자체를 근거로 삼기 어려움)"
            out.append(rec)
            continue

        if has_f and not has_q:
            norm = normalize_formula(f_txt)
            val, err = safe_eval(norm)
            rec["정규화식"] = norm[:2000]
            rec["계산값"] = None if val is None else round(val, 6)
            rec["판정"] = "수량 미기재"
            rec["사유"] = ("산출식은 있으나 수량 칸이 비어 있음. " +
                           (f"산출식 계산값 = {val:,.4f}" if val is not None else f"산출식 평가 불가({err})"))
            out.append(rec)
            continue

        norm = normalize_formula(f_txt)
        val, err = safe_eval(norm)
        rec["정규화식"] = norm[:2000]
        if val is None:
            rec["판정"] = "평가불가"
            rec["사유"] = f"{err} → 수기 검토 필요(임의 해석하지 않음)"
            out.append(rec)
            continue

        rec["계산값"] = round(val, 6)
        diff = val - qty_val
        rec["차이"] = round(diff, 6)
        rec["차이율(%)"] = round(diff / qty_val * 100.0, 4) if qty_val != 0 else None
        tol = max(tol_abs, tol_rel * abs(qty_val))
        if abs(diff) <= tol:
            rec["판정"] = "일치"
            rec["사유"] = f"허용오차 이내(허용 ±{tol:,.6g})"
        else:
            rec["판정"] = "불일치"
            rec["사유"] = (f"산출식 계산값 {val:,.4f} ≠ 기재수량 {qty_val:,.4f} "
                           f"(차이 {diff:+,.4f}, 허용 ±{tol:,.6g})")
        out.append(rec)
    return out


# ---------------------------------------------------------------------------
# 4. 리포트 출력
# ---------------------------------------------------------------------------

HDR_FILL = PatternFill("solid", fgColor="DDEBF7")
FILLS = {
    "불일치": PatternFill("solid", fgColor="FFC7CE"),
    "하드코딩 의심": PatternFill("solid", fgColor="FFEB9C"),
    "평가불가": PatternFill("solid", fgColor="FFEB9C"),
    "수량 미기재": PatternFill("solid", fgColor="FFEB9C"),
    "일치": PatternFill("solid", fgColor="E2EFDA"),
}
COLS = ["파일", "시트", "행", "항목", "산출식(원문)", "정규화식", "계산값",
        "기재수량", "차이", "차이율(%)", "판정", "사유"]


def write_report(out_path, records, summary_rows, meta):
    """검증 결과를 XLSX 리포트로 저장한다(판정별 색상 표기)."""
    wb = Workbook()
    ws0 = wb.active
    ws0.title = "00_검증조건"
    ws0.append(["항목", "내용"])
    for c in (1, 2):
        ws0.cell(row=1, column=c).font = Font(bold=True)
        ws0.cell(row=1, column=c).fill = HDR_FILL
    for k, v in meta.items():
        ws0.append([k, v])

    ws1 = wb.create_sheet("01_검증결과")
    ws1.append(COLS)
    for c in range(1, len(COLS) + 1):
        ws1.cell(row=1, column=c).font = Font(bold=True)
        ws1.cell(row=1, column=c).fill = HDR_FILL
        ws1.cell(row=1, column=c).alignment = Alignment(horizontal="center")
    ws1.freeze_panes = "A2"
    ws1.auto_filter.ref = f"A1:{get_column_letter(len(COLS))}1"
    for rec in records:
        ws1.append([rec.get(c) for c in COLS])
        fill = FILLS.get(rec["판정"])
        if fill:
            ws1.cell(row=ws1.max_row, column=COLS.index("판정") + 1).fill = fill

    ws2 = wb.create_sheet("02_요약")
    ws2.append(["파일", "시트", "검증행수", "일치", "불일치", "하드코딩 의심", "평가불가", "수량 미기재"])
    for c in range(1, 9):
        ws2.cell(row=1, column=c).font = Font(bold=True)
        ws2.cell(row=1, column=c).fill = HDR_FILL
    for r in summary_rows:
        ws2.append(r)

    for ws in (ws0, ws1, ws2):
        for col in ws.columns:
            L = 9
            letter = get_column_letter(col[0].column)
            for cell in col:
                if cell.value is None:
                    continue
                s = str(cell.value)
                w = sum(2 if ord(ch) > 127 else 1 for ch in s)
                L = max(L, min(w + 2, 60))
            ws.column_dimensions[letter].width = L
    wb.save(out_path)


# ---------------------------------------------------------------------------
# 5. 메인
# ---------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="qto_verify.py",
        description="수량산출서(XLSX)의 산출식과 기재수량을 대사하여 불일치·하드코딩 의심 행을 적발합니다. "
                    "산출식은 eval 없이 ast 기반으로 사칙연산·괄호만 허용하여 안전하게 평가합니다.",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    ap.add_argument("xlsx", nargs="+", help="검증할 XLSX 파일(복수 지정 가능)")
    ap.add_argument("--sheet", default=None,
                    help="검증할 시트명(쉼표로 복수 지정). 미지정 시 산출식 열이 있는 모든 시트")
    ap.add_argument("--formula-col", default=None, help="산출식 열 (열문자 A / 열번호 3 / 헤더명)")
    ap.add_argument("--qty-col", default=None, help="수량 열 (열문자 / 열번호 / 헤더명)")
    ap.add_argument("--name-col", default=None, help="항목명 열 (열문자 / 열번호 / 헤더명)")
    ap.add_argument("--header-row", default=None, help="헤더 행 번호(미지정 시 자동 탐지)")
    ap.add_argument("--tol-abs", type=float, default=0.01, help="절대 허용오차 (기본 0.01)")
    ap.add_argument("--tol-rel", type=float, default=0.001, help="상대 허용오차 비율 (기본 0.001 = 0.1%%)")
    ap.add_argument("--out", default="검증리포트.xlsx", help="리포트 저장 경로 (기본: 검증리포트.xlsx)")
    ap.add_argument("--strict", action="store_true",
                    help="불일치가 1건이라도 있으면 종료코드 5를 반환합니다(자동화용)")
    args = ap.parse_args(argv)

    want_sheets = None
    if args.sheet:
        want_sheets = [s.strip() for s in args.sheet.split(",") if s.strip()]

    all_records, summary_rows, skipped = [], [], []

    for path in args.xlsx:
        if not os.path.exists(path):
            print(f"[오류] 파일을 찾을 수 없습니다: {path}", file=sys.stderr)
            return 2
        if os.path.getsize(path) == 0:
            print(f"[오류] 파일이 비어 있습니다(0바이트): {path}", file=sys.stderr)
            return 2
        try:
            wb_f = load_workbook(path, data_only=False)
            wb_v = load_workbook(path, data_only=True)
        except Exception as ex:
            print(f"[오류] XLSX 파일을 열 수 없습니다(손상 또는 형식 오류): {path}\n"
                  f"       {type(ex).__name__}: {ex}", file=sys.stderr)
            print("       (.xls 구형식은 지원하지 않습니다. .xlsx 로 다시 저장하십시오.)", file=sys.stderr)
            return 2

        targets = want_sheets or wb_f.sheetnames
        for sname in targets:
            if sname not in wb_f.sheetnames:
                print(f"[경고] '{os.path.basename(path)}' 에 시트 '{sname}' 이(가) 없습니다. 건너뜁니다.")
                continue
            ws_f, ws_v = wb_f[sname], wb_v[sname]
            layout = detect_layout(ws_f, args.header_row, args.formula_col, args.qty_col, args.name_col)
            if not layout or not layout.get("formula_col") or not layout.get("qty_col"):
                skipped.append((os.path.basename(path), sname,
                                "산출식 열 또는 수량 열을 찾지 못함(--formula-col/--qty-col 로 직접 지정)"))
                continue
            recs = verify_sheet(path, ws_f, ws_v, layout, args.tol_abs, args.tol_rel)
            if not recs:
                skipped.append((os.path.basename(path), sname, "검증 대상 데이터 행 없음"))
                continue
            all_records.extend(recs)
            cnt = {k: 0 for k in ("일치", "불일치", "하드코딩 의심", "평가불가", "수량 미기재")}
            for r in recs:
                cnt[r["판정"]] = cnt.get(r["판정"], 0) + 1
            summary_rows.append([os.path.basename(path), sname, len(recs),
                                 cnt["일치"], cnt["불일치"], cnt["하드코딩 의심"],
                                 cnt["평가불가"], cnt["수량 미기재"]])

    if not all_records:
        print("[오류] 검증 가능한 행을 찾지 못했습니다.", file=sys.stderr)
        for f, s, why in skipped:
            print(f"       - {f} / {s} : {why}", file=sys.stderr)
        return 3

    meta = {
        "검증 대상 파일": ", ".join(os.path.basename(p) for p in args.xlsx),
        "대상 시트": args.sheet or "(산출식 열이 인식된 전체 시트)",
        "절대 허용오차": args.tol_abs,
        "상대 허용오차": args.tol_rel,
        "평가 방식": "ast 기반 안전 평가(숫자·+ - * / % ** ·괄호만 허용, eval 미사용)",
        "주의": "'일치'는 산출식과 기재수량의 산술적 정합만을 뜻하며, 산출식 자체의 타당성"
                "(치수 근거·공제 규정 적용 여부)은 별도로 검토하여야 합니다.",
    }
    try:
        write_report(args.out, all_records, summary_rows, meta)
    except PermissionError:
        print(f"[오류] 리포트 파일이 열려 있어 저장할 수 없습니다: {args.out}", file=sys.stderr)
        return 4
    except Exception as ex:
        print(f"[오류] 리포트 저장 실패: {type(ex).__name__}: {ex}", file=sys.stderr)
        return 4

    # --- 콘솔 리포트 -------------------------------------------------------
    tot = {k: 0 for k in ("일치", "불일치", "하드코딩 의심", "평가불가", "수량 미기재")}
    for r in all_records:
        tot[r["판정"]] = tot.get(r["판정"], 0) + 1

    print("=" * 86)
    print(" 수량산출서 교차검증 리포트")
    print("=" * 86)
    for row in summary_rows:
        print(f" {row[0]} / {row[1]:<16} 검증 {row[2]:>4}행  "
              f"일치 {row[3]:>4}  불일치 {row[4]:>3}  하드코딩 {row[5]:>3}  "
              f"평가불가 {row[6]:>3}  수량미기재 {row[7]:>3}")
    print("-" * 86)
    print(f" 합계 : 검증 {len(all_records)}행 / 일치 {tot['일치']} / 불일치 {tot['불일치']} / "
          f"하드코딩 의심 {tot['하드코딩 의심']} / 평가불가 {tot['평가불가']} / 수량미기재 {tot['수량 미기재']}")

    for label in ("불일치", "하드코딩 의심", "평가불가", "수량 미기재"):
        items = [r for r in all_records if r["판정"] == label]
        if not items:
            continue
        print("-" * 86)
        print(f" [{label}] {len(items)}건")
        for r in items[:30]:
            nm = (r["항목"] or "")[:22]
            print(f"   · {r['시트']}!{r['행']:<5} {nm:<24} {r['사유']}")
        if len(items) > 30:
            print(f"   ... 외 {len(items) - 30}건 (리포트 파일 참조)")

    if skipped:
        print("-" * 86)
        print(" [검증 제외 시트]")
        for f, s, why in skipped:
            print(f"   · {f} / {s} : {why}")

    print("-" * 86)
    print(f" 리포트 저장 : {os.path.abspath(args.out)}")
    print("=" * 86)

    if args.strict and tot["불일치"] > 0:
        return 5
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except KeyboardInterrupt:
        print("\n[중단] 사용자에 의해 중단되었습니다.", file=sys.stderr)
        raise SystemExit(130)
    except Exception:
        print("[오류] 예기치 못한 오류가 발생했습니다. 상세 내역:", file=sys.stderr)
        traceback.print_exc()
        raise SystemExit(1)
