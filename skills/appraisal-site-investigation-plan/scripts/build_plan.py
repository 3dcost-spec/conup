#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
현장조사계획서(감정유형별) 1페이지 DOCX 빌더 — 한글(HWP) 호환.

사용:
    python3 build_plan.py --spec spec.json --out "현장조사계획서_사건명.docx"

설계 의도(HWP-safe):
- 모든 표에 명시적 테두리(single, 4pt)를 직접 부여 → 한글로 복사 시 선 유지.
- 감정사항 표는 머리글 행 반복(tblHeader) → 페이지 넘어가도 헤더 보존.
- 단일 폰트(맑은 고딕), East-Asian 폰트 속성까지 지정 → 한글에서 폰트 깨짐 방지.
- 새 스타일을 만들지 않고 run 단위 직접 서식.
"""
import argparse
import json
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

FONT = "맑은 고딕"
HEADER_SHADE = "D9D9D9"
BORDER_COLOR = "808080"


def set_run(run, size=9, bold=False, color=None):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    if color:
        run.font.color.rgb = RGBColor.from_string(color)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), FONT)


def para(doc_or_cell, text="", size=9, bold=False, align=None, space_after=2, color=None):
    p = doc_or_cell.add_paragraph()
    if align is not None:
        p.alignment = align
    pf = p.paragraph_format
    pf.space_after = Pt(space_after)
    pf.space_before = Pt(0)
    pf.line_spacing = 1.0
    if text:
        r = p.add_run(text)
        set_run(r, size=size, bold=bold, color=color)
    return p


def set_cell_border(cell, sz=4):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), BORDER_COLOR)
        borders.append(el)
    tcPr.append(borders)


def shade_cell(cell, fill=HEADER_SHADE):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def set_cell_text(cell, text, size=9, bold=False, align=None, shade=False):
    cell.text = ""
    p = cell.paragraphs[0]
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    r = p.add_run(text if text is not None else "")
    set_run(r, size=size, bold=bold)
    set_cell_border(cell)
    if shade:
        shade_cell(cell)


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    th.set(qn("w:val"), "true")
    trPr.append(th)


def section_title(doc, text):
    p = para(doc, text, size=10.5, bold=True, space_after=3)
    pPr = p._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "2")
    bottom.set(qn("w:color"), BORDER_COLOR)
    pbdr.append(bottom)
    pPr.append(pbdr)
    return p


def build(spec, out_path):
    doc = Document()
    sec = doc.sections[0]
    sec.page_height = Cm(29.7)
    sec.page_width = Cm(21.0)
    sec.top_margin = Cm(1.4)
    sec.bottom_margin = Cm(1.2)
    sec.left_margin = Cm(1.6)
    sec.right_margin = Cm(1.6)

    case = spec.get("case", {})

    para(doc, spec.get("title", "현 장 조 사 계 획 서"), size=18, bold=True,
         align=WD_ALIGN_PARAGRAPH.CENTER, space_after=6)

    info_rows = [
        ("법    원", case.get("court", ""), "사건번호", case.get("case_no", "")),
        ("사 건 명", case.get("case_name", ""), "당 사 자", case.get("parties", "")),
        ("감정목적물", case.get("site", ""), None, None),
        ("감 정 인", case.get("appraiser", ""), "조사예정", case.get("survey_date", "")),
    ]
    t = doc.add_table(rows=0, cols=4)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for l1, v1, l2, v2 in info_rows:
        row = t.add_row().cells
        set_cell_text(row[0], l1, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, shade=True)
        if l2 is None:
            a = row[1].merge(row[2]).merge(row[3])
            set_cell_text(a, v1)
        else:
            set_cell_text(row[1], v1)
            set_cell_text(row[2], l2, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, shade=True)
            set_cell_text(row[3], v2)
    for c, w in enumerate((Cm(2.4), Cm(7.0), Cm(2.4), Cm(6.0))):
        for r in t.rows:
            r.cells[c].width = w
    para(doc, "", size=4, space_after=2)

    mats = spec.get("received_materials", [])
    if mats:
        section_title(doc, "1. 사건·접수자료 개요")
        para(doc, "접수자료: " + ", ".join(mats), size=9, space_after=4)

    items = spec.get("items", [])
    if items:
        section_title(doc, "2. 감정사항별 현장조사 계획 (※ '조사 포인트'가 결론의 뿌리)")
        cols = ["No", "감정사항 / 유형", "조사 포인트(뿌리)", "측정·촬영", "필요 장비"]
        widths = [Cm(0.9), Cm(4.2), Cm(6.2), Cm(3.6), Cm(3.2)]
        tb = doc.add_table(rows=1, cols=len(cols))
        tb.alignment = WD_TABLE_ALIGNMENT.CENTER
        hdr = tb.rows[0].cells
        for i, c in enumerate(cols):
            set_cell_text(hdr[i], c, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, shade=True)
        repeat_header(tb.rows[0])
        for it in items:
            row = tb.add_row().cells
            set_cell_text(row[0], str(it.get("no", "")), align=WD_ALIGN_PARAGRAPH.CENTER)
            sm = it.get("summary", "")
            ty = it.get("type", "")
            set_cell_text(row[1], f"{sm}\n〔{ty}〕" if ty else sm, size=8.5)
            set_cell_text(row[2], it.get("points", ""), size=8.5)
            set_cell_text(row[3], it.get("measure", ""), size=8.5)
            set_cell_text(row[4], it.get("equipment", ""), size=8.5)
        for ci, w in enumerate(widths):
            for r in tb.rows:
                r.cells[ci].width = w
        para(doc, "", size=4, space_after=2)

    common = ["신분증·감정인증", "줄자·레이저거리계", "카메라(날짜각인)·삼각대",
              "손전등·라벨·넘버링판", "도면·내역서 출력본", "안전모·안전화·장갑"]
    special = spec.get("checklist", [])
    section_title(doc, "3. 준비물 체크리스트")
    allk = common + [s for s in special if s not in common]
    ncol = 3
    rows = (len(allk) + ncol - 1) // ncol
    ct = doc.add_table(rows=rows, cols=ncol)
    idx = 0
    for ri in range(rows):
        for cidx in range(ncol):
            cell = ct.rows[ri].cells[cidx]
            txt = ("☐ " + allk[idx]) if idx < len(allk) else ""
            set_cell_text(cell, txt, size=9)
            idx += 1
    for ci in range(ncol):
        for r in ct.rows:
            r.cells[ci].width = Cm(6.0)
    para(doc, "", size=4, space_after=2)

    proc = spec.get("process", [])
    if proc:
        section_title(doc, "4. 현장조사 프로세스·동선")
        for i, step in enumerate(proc, 1):
            para(doc, f"{i}) {step}", size=9, space_after=1)
        para(doc, "", size=4, space_after=2)

    notes = spec.get("notes", [])
    if notes:
        section_title(doc, "5. 입회·유의사항")
        for n in notes:
            para(doc, "· " + n, size=9, space_after=1)

    doc.save(out_path)
    return out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    with open(args.spec, encoding="utf-8") as f:
        spec = json.load(f)
    path = build(spec, args.out)
    print("saved:", path)


if __name__ == "__main__":
    main()
