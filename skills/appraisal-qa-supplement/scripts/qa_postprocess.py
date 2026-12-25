#!/usr/bin/env python3
"""회보서 DOCX 서식 후처리 — references/서식기준.md 의 표·글머리 규칙을 한 번에 적용한다.

사용: python3 qa_postprocess.py 입력.docx [출력.docx]
  출력을 생략하면 입력 파일을 덮어쓴다.

자동 글머리(numPr)는 표 안 문단과 표 캡션에서만 지운다. 본문 답변 문단의 「·」 글머리는
템플릿이 의도한 서식이므로 남긴다. 본문 문단에는 autoSpace 외에는 손대지 않는다.
"""
import re
import sys

from docx import Document
from docx.oxml.ns import qn
from lxml import etree

TABLE_WIDTH = 9000
HEADER_FILL = "D9D9D9"
HEADER_FONT, HEADER_SZ = "에이투지체 4 Regular", "22"  # 11pt
BODY_FONT, BODY_SZ = "에이투지체 3 Light", "20"        # 10pt
CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩"
CAPTION = re.compile(r"^(표\s*\d+\.|본 회보로 인한)")
NUMERIC = re.compile(r"^[\s+\-−±]?[\d,.\s]+(원|%|㎡|m|개소|일)?$")


def child(parent, tag, first=False):
    el = parent.find(qn(tag))
    if el is None:
        el = etree.Element(qn(tag))
        if first:
            parent.insert(0, el)
        else:
            parent.append(el)
    return el


def ppr(p):
    return child(p, "w:pPr", first=True)


def set_run_font(r, font, sz, bold=False, color="000000"):
    rpr = child(r, "w:rPr", first=True)
    fonts = child(rpr, "w:rFonts")
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        fonts.set(qn(a), font)
    for tag in ("w:b", "w:bCs"):
        b = child(rpr, tag)
        b.set(qn("w:val"), "1" if bold else "0")
    child(rpr, "w:color").set(qn("w:val"), color)
    child(rpr, "w:sz").set(qn("w:val"), sz)
    child(rpr, "w:szCs").set(qn("w:val"), sz)


def is_quote_box(tbl):
    rows = tbl.findall(qn("w:tr"))
    return len(rows) == 1 and len(rows[0].findall(qn("w:tc"))) == 1


def fix_table(tbl):
    tblpr = child(tbl, "w:tblPr", first=True)
    w = child(tblpr, "w:tblW")
    w.set(qn("w:w"), str(TABLE_WIDTH))
    w.set(qn("w:type"), "dxa")
    child(tblpr, "w:jc").set(qn("w:val"), "center")
    child(tblpr, "w:tblLayout").set(qn("w:type"), "fixed")

    # 열 폭: 기존 비율을 유지한 채 전체 폭에 맞춘다
    grid = tbl.find(qn("w:tblGrid"))
    if grid is not None:
        cols = grid.findall(qn("w:gridCol"))
        widths = [int(c.get(qn("w:w"), "0") or 0) for c in cols]
        total = sum(widths) or len(cols)
        for c, wv in zip(cols, widths):
            c.set(qn("w:w"), str(round(TABLE_WIDTH * (wv or 1) / total)))

    quote = is_quote_box(tbl)
    for ri, tr in enumerate(tbl.findall(qn("w:tr"))):
        header = ri == 0 and not quote
        for ci, tc in enumerate(tr.findall(qn("w:tc"))):
            tcpr = child(tc, "w:tcPr", first=True)
            child(tcpr, "w:vAlign").set(qn("w:val"), "center")
            mar = child(tcpr, "w:tcMar")
            for side, val in (("top", 80), ("bottom", 80), ("left", 100), ("right", 100)):
                m = child(mar, f"w:{side}")
                m.set(qn("w:w"), str(val))
                m.set(qn("w:type"), "dxa")
            if header:
                shd = child(tcpr, "w:shd")
                shd.set(qn("w:val"), "clear")
                shd.set(qn("w:fill"), HEADER_FILL)
            for p in tc.iter(qn("w:p")):
                pp = ppr(p)
                sp = child(pp, "w:spacing")
                sp.set(qn("w:before"), "0")
                sp.set(qn("w:after"), "0")
                sp.set(qn("w:line"), "276")
                sp.set(qn("w:lineRule"), "auto")
                text = "".join(t.text or "" for t in p.iter(qn("w:t"))).strip()
                ind = pp.find(qn("w:ind"))
                if ind is not None:
                    pp.remove(ind)
                ind = etree.SubElement(pp, qn("w:ind"))
                if text[:1] in CIRCLED:
                    ind.set(qn("w:left"), "300")
                    ind.set(qn("w:hanging"), "300")
                else:
                    ind.set(qn("w:left"), "0")
                    ind.set(qn("w:firstLine"), "0")
                if quote:
                    continue  # 질의 박스는 글꼴·정렬을 템플릿대로 둔다
                jc = child(pp, "w:jc")
                if header or (ci == 0 and re.fullmatch(r"[0-9①-⑳가-힣]{1,3}\.?", text or "")):
                    jc.set(qn("w:val"), "center")  # 헤더, 번호 칸
                elif text and NUMERIC.match(text):
                    jc.set(qn("w:val"), "right")
                for r in p.findall(qn("w:r")):
                    if header:
                        set_run_font(r, HEADER_FONT, HEADER_SZ)
                    else:
                        set_run_font(r, BODY_FONT, BODY_SZ)


def separate_adjacent_tables(body):
    changed = True
    while changed:
        changed = False
        kids = list(body)
        for a, b in zip(kids, kids[1:]):
            if a.tag == qn("w:tbl") and b.tag == qn("w:tbl"):
                p = etree.Element(qn("w:p"))
                pp = etree.SubElement(p, qn("w:pPr"))
                etree.SubElement(pp, qn("w:autoSpaceDE"))
                etree.SubElement(pp, qn("w:autoSpaceDN"))
                a.addnext(p)
                changed = True
                break


def main(src, dst):
    doc = Document(src)
    root = doc.element
    body = root.find(qn("w:body"))

    table_ps = {id(p) for t in root.iter(qn("w:tbl")) for p in t.iter(qn("w:p"))}
    for p in root.iter(qn("w:p")):
        pp = p.find(qn("w:pPr"))
        if pp is None:
            continue
        text = "".join(t.text or "" for t in p.iter(qn("w:t"))).strip()
        num = pp.find(qn("w:numPr"))
        if num is not None and (id(p) in table_ps or CAPTION.match(text)):
            pp.remove(num)
        for tag in ("w:autoSpaceDN", "w:autoSpaceDE"):
            if pp.find(qn(tag)) is None:
                pp.insert(0, etree.Element(qn(tag)))

    for shd in root.iter(qn("w:shd")):
        if (shd.get(qn("w:fill")) or "").upper() == "595959":
            shd.set(qn("w:fill"), HEADER_FILL)
    for hl in list(root.iter(qn("w:highlight"))):
        hl.getparent().remove(hl)
    for c in root.iter(qn("w:color")):
        if (c.get(qn("w:val")) or "").upper() == "FFFFFF":
            c.set(qn("w:val"), "000000")

    # 표지·제출문의 레이아웃 표는 건드리지 않는다: 「요약」 간지 이후의 표만 처리
    started = False
    for el in body:
        if el.tag == qn("w:p") and "요약" in "".join(t.text or "" for t in el.iter(qn("w:t"))):
            started = True
        if started and el.tag == qn("w:tbl"):
            fix_table(el)
    if not started:
        print("경고: 「요약」 간지를 찾지 못해 표 서식을 적용하지 않았습니다.")
    separate_adjacent_tables(body)

    doc.save(dst)
    print(f"후처리 완료: {dst}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else sys.argv[1])
