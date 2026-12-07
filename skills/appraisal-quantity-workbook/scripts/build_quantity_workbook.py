# -*- coding: utf-8 -*-
"""정규화된 감정 수량 JSON을 검증 가능한 Excel 수량산출서로 생성한다."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side


HEADERS = ["번호", "감정항목", "공종", "부위", "품명", "규격", "단위", "산식", "수량", "비고"]


def safe_formula(value: str) -> str:
    text = str(value or "").strip().replace("×", "*").replace("÷", "/")
    if text.startswith("="):
        text = text[1:]
    if not text:
        return ""
    if not re.fullmatch(r"[\d.+\-*/() ]+", text):
        raise ValueError(f"허용되지 않은 Excel 산식: {value}")
    return re.sub(r"\s+", "", text)


def build(source: Path, target: Path) -> tuple[int, int]:
    data = json.loads(source.read_text(encoding="utf-8"))
    wb = Workbook()
    ws = wb.active
    ws.title = "수량산출서"
    ws.append(HEADERS)
    navy, pale = "0F172A", "E2E8F0"
    for cell in ws[1]:
        cell.font = Font(name="Pretendard", size=10, bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=navy)
        cell.alignment = Alignment(horizontal="center", vertical="center")
    thin = Side(style="thin", color="CBD5E1")
    pending = rows = 0
    for gi, group in enumerate(data.get("groups", []), start=1):
        number = str(group.get("number") or gi)
        group_name = re.sub(r"\s+", " ", str(group.get("name") or "")).strip()
        items = group.get("items") or [{}]
        for ii, item in enumerate(items):
            formula_text = str(item.get("formula_text") or item.get("formula") or "").strip()
            formula_excel = safe_formula(item.get("formula_excel") or "")
            if not formula_excel:
                pending += 1
            ws.append([
                number if ii == 0 else "", group_name if ii == 0 else "",
                item.get("part", ""), item.get("location", ""), item.get("name", ""),
                item.get("spec", ""), item.get("unit", ""), formula_text,
                f"={formula_excel}" if formula_excel else "", item.get("memo", ""),
            ])
            rows += 1
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.font = Font(name="Pretendard", size=10)
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            cell.border = Border(left=thin, right=thin, top=thin, bottom=thin)
        if row[0].value:
            row[0].fill = row[1].fill = PatternFill("solid", fgColor=pale)
            row[0].font = row[1].font = Font(name="Pretendard", size=10, bold=True)
    widths = [7, 42, 12, 18, 28, 28, 8, 42, 16, 38]
    for idx, width in enumerate(widths, start=1):
        ws.column_dimensions[chr(64 + idx)].width = width
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:J{max(1, ws.max_row)}"
    case = data.get("case") or {}
    ws.oddHeader.center.text = f"&B수량산출서  {case.get('case_no','')}  {case.get('title','')}"
    ws.oddFooter.center.text = "&P / &N"
    target.parent.mkdir(parents=True, exist_ok=True)
    wb.save(target)
    return rows, pending


def main() -> int:
    if len(sys.argv) != 3:
        print("사용법: build_quantity_workbook.py input.json output.xlsx")
        return 2
    rows, pending = build(Path(sys.argv[1]), Path(sys.argv[2]))
    print(f"생성 완료: {sys.argv[2]} · 항목 {rows}건 · 실측 대기 {pending}건")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
