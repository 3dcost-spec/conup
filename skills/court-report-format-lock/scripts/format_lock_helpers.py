# -*- coding: utf-8 -*-
"""서식준수(Format-Lock) 박제 헬퍼 — 템플릿 .docx의 서식을 100% 유지한 채 내용만 덮어쓴다.
사용 예시는 본 파일 하단 build_example() 참조. 핵심: 새 스타일/폰트/표 생성 금지, deepcopy + 텍스트 치환."""
import copy
from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from docx.table import Table

def W(t): return qn('w:' + t)

def set_para_text(p, text):
    """Paragraph: 첫 run의 rPr(폰트·크기·굵기)을 유지하고 텍스트만 치환, 나머지 run 제거."""
    runs = p.runs
    if runs:
        runs[0].text = text
        for r in runs[1:]:
            r._element.getparent().remove(r._element)
    else:
        p.add_run(text)

def set_cell_text(cell, text):
    """표 셀: 첫 문단·첫 run 서식 유지하고 한 줄 텍스트 치환."""
    for ep in cell.paragraphs[1:]:
        ep._element.getparent().remove(ep._element)
    set_para_text(cell.paragraphs[0], text)

def find_para_el(doc, text_exact=None, text_start=None, style=None):
    """텍스트/스타일로 모델 문단 요소를 찾는다(인덱스 사용 금지)."""
    for p in doc.paragraphs:
        if style and (p.style.name if p.style else '') != style:
            continue
        tt = p.text.strip()
        if text_exact is not None and tt == text_exact:
            return p._element
        if text_start is not None and tt.startswith(text_start):
            return p._element
    return None

def find_table_el(doc, first_cell_start=None, first_cell_exact=None):
    for t in doc.tables:
        fc = t.rows[0].cells[0].text.strip()
        if first_cell_exact is not None and fc == first_cell_exact:
            return copy.deepcopy(t._element)
        if first_cell_start is not None and fc.startswith(first_cell_start):
            return copy.deepcopy(t._element)
    return None

def clear_body_after(doc, anchor_el, keep_subtitle=True):
    """anchor 문단(또는 그 다음 부제) 이후부터 최종 sectPr 직전까지 자식 노드만 삭제."""
    body = doc.element.body
    start = anchor_el.getnext() if keep_subtitle else anchor_el
    el = start.getnext() if keep_subtitle else anchor_el.getnext()
    rm = []
    while el is not None and el.tag != W('sectPr'):
        rm.append(el); el = el.getnext()
    for e in rm:
        body.remove(e)
    return body.find(W('sectPr'))

def insert_para(doc, sectPr, model_el, text=None, page_break=False):
    """본문 모델 문단을 deepcopy하여 sectPr 앞에 삽입. page_break=True면 pageBreakBefore 추가."""
    el = copy.deepcopy(model_el)
    sectPr.addprevious(el)
    if text is not None:
        set_para_text(Paragraph(el, doc), text)
    if page_break:
        pPr = el.find(W('pPr'))
        if pPr is None:
            pPr = el.makeelement(W('pPr'), {}); el.insert(0, pPr)
        if pPr.find(W('pageBreakBefore')) is None:
            pPr.insert(0, el.makeelement(W('pageBreakBefore'), {}))
    return el

def insert_table(doc, sectPr, model_tbl_el):
    el = copy.deepcopy(model_tbl_el)
    sectPr.addprevious(el)
    return Table(el, doc)

def grow_table_rows(doc, tbl, header_texts, rows_data):
    """데이터 행을 deepcopy로 증감하여 자동 확장(글자 축소 금지). 첫 데이터행을 모델로 사용."""
    for i, h in enumerate(header_texts):
        set_cell_text(tbl.rows[0].cells[i], h)
    model_tr = copy.deepcopy(tbl.rows[1]._element)
    for r in list(tbl.rows[1:]):
        r._element.getparent().remove(r._element)
    for vals in rows_data:
        tr = copy.deepcopy(model_tr)
        tbl._element.append(tr)
        cells = Table(tbl._element, doc).rows[-1].cells
        for i, v in enumerate(vals):
            set_cell_text(cells[i], v)

def normalize_tables(doc):
    """표 한정 후처리: 셀 수직중앙·셀 단락 간격0·numPr 제거. 본문 문단은 절대 건드리지 않음."""
    body = doc.element.body
    for tbl in body.iter(W('tbl')):
        for tc in tbl.iter(W('tc')):
            tcPr = tc.find(W('tcPr'))
            if tcPr is None:
                tcPr = tc.makeelement(W('tcPr'), {}); tc.insert(0, tcPr)
            v = tcPr.find(W('vAlign'))
            if v is not None: tcPr.remove(v)
            v = tcPr.makeelement(W('vAlign'), {}); v.set(W('val'), 'center'); tcPr.append(v)
            for p in tc.iter(W('p')):
                pPr = p.find(W('pPr'))
                if pPr is None:
                    pPr = p.makeelement(W('pPr'), {}); p.insert(0, pPr)
                sp = pPr.find(W('spacing'))
                if sp is None:
                    sp = pPr.makeelement(W('spacing'), {}); pPr.append(sp)
                sp.set(W('after'), '0'); sp.set(W('before'), '0')
                np = pPr.find(W('numPr'))
                if np is not None: pPr.remove(np)
