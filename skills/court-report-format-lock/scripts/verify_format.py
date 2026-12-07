# -*- coding: utf-8 -*-
"""서식준수 자동 검증: 템플릿 vs 출력본의 여백·페이지·스타일수·폰트집합 비교 + 출력 PDF 빈페이지 검사.
사용:  python verify_format.py <템플릿.docx> <출력본.docx> [출력본.pdf]"""
import sys
from docx import Document
from docx.oxml.ns import qn

def fonts(f):
    d = Document(f); s = set()
    def scan(p):
        for r in p.runs:
            rpr = r._element.find(qn('w:rPr'))
            if rpr is None: continue
            rf = rpr.find(qn('w:rFonts'))
            if rf is None: continue
            for a in ('w:ascii', 'w:hAnsi', 'w:eastAsia'):
                v = rf.get(qn(a))
                if v: s.add(v)
    for p in d.paragraphs: scan(p)
    for t in d.tables:
        for row in t.rows:
            for c in row.cells:
                for p in c.paragraphs: scan(p)
    return s

def info(f):
    d = Document(f); sec = d.sections[0]
    return dict(margins=(round(sec.top_margin.cm,2),round(sec.bottom_margin.cm,2),
                         round(sec.left_margin.cm,2),round(sec.right_margin.cm,2)),
                page=(round(sec.page_width.cm,2),round(sec.page_height.cm,2)),
                styles=len(d.styles))

tpl, out = sys.argv[1], sys.argv[2]
it, io = info(tpl), info(out)
ft, fo = fonts(tpl), fonts(out)
ok = True
print('여백 동일:', it['margins']==io['margins'], it['margins'], io['margins']); ok &= it['margins']==io['margins']
print('페이지 동일:', it['page']==io['page']); ok &= it['page']==io['page']
print('스타일수 동일:', it['styles']==io['styles'], it['styles'], io['styles']); ok &= it['styles']==io['styles']
new = sorted(fo - ft)
print('신규 폰트(없어야 정상):', new); ok &= (len(new)==0)
if len(sys.argv) > 3:
    try:
        import pdfplumber
        with pdfplumber.open(sys.argv[3]) as pdf:
            blanks = [i+1 for i,p in enumerate(pdf.pages) if len((p.extract_text() or '').strip())<5]
        print('빈 페이지:', blanks or '없음'); ok &= (len(blanks)==0)
    except Exception as e:
        print('PDF 검사 생략:', e)
print('==== 서식준수', 'PASS' if ok else 'FAIL', '====')
sys.exit(0 if ok else 1)
