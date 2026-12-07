# -*- coding: utf-8 -*-
"""검수 결과 보고서를 Word(.docx)로 생성하는 표준 헬퍼. (검수 보고서는 무조건 .docx)
build_report(meta:dict, typo_rows:list, logic_rows:list, minor_rows:list, ok_lines:list, conclusion:str, out_path:str)"""
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
FONT='맑은 고딕'; NAVY=RGBColor(0x1F,0x3A,0x68); RED=RGBColor(0xC0,0x00,0x00)
def _f(run,size=10.5,bold=False,color=None):
    run.font.size=Pt(size); run.font.bold=bold
    rpr=run._element.get_or_add_rPr(); rf=rpr.find(qn('w:rFonts'))
    if rf is None: rf=OxmlElement('w:rFonts'); rpr.append(rf)
    for a in ('w:eastAsia','w:ascii','w:hAnsi'): rf.set(qn(a),FONT)
    if color: run.font.color.rgb=color
def _shade(c,h):
    tcPr=c._tc.get_or_add_tcPr(); s=OxmlElement('w:shd'); s.set(qn('w:val'),'clear'); s.set(qn('w:fill'),h); tcPr.append(s)
def _ct(c,t,size=9,bold=False,color=None,align=WD_ALIGN_PARAGRAPH.LEFT):
    c.text=''; p=c.paragraphs[0]; p.alignment=align
    for j,ln in enumerate(str(t).split('\n')):
        if j>0: p.add_run().add_break()
        _f(p.add_run(ln),size,bold,color)
    va=OxmlElement('w:vAlign'); va.set(qn('w:val'),'center'); c._tc.get_or_add_tcPr().append(va)
def _tbl(d,headers,rows,widths):
    tb=d.add_table(rows=1+len(rows),cols=len(headers)); tb.style='Table Grid'; tb.alignment=WD_TABLE_ALIGNMENT.CENTER
    for i,w in enumerate(widths): tb.columns[i].width=Cm(w)
    for i,h in enumerate(headers):
        _ct(tb.rows[0].cells[i],h,9.5,True,RGBColor(0xFF,0xFF,0xFF),WD_ALIGN_PARAGRAPH.CENTER); _shade(tb.rows[0].cells[i],'1F3A68')
    for ri,row in enumerate(rows,1):
        for ci,v in enumerate(row):
            _ct(tb.rows[ri].cells[ci],v,9,align=(WD_ALIGN_PARAGRAPH.CENTER if ci==0 else WD_ALIGN_PARAGRAPH.LEFT))
    return tb
def _h(d,txt):
    p=d.add_paragraph(); _f(p.add_run(txt),12,True,NAVY)
def build_report(meta,typo_rows,logic_rows,minor_rows,ok_lines,conclusion,out_path,title='납품 검수 결과 보고서',subtitle=''):
    d=Document(); s=d.sections[0]
    s.top_margin=Cm(2.2); s.bottom_margin=Cm(2.0); s.left_margin=Cm(2.3); s.right_margin=Cm(2.3)
    p=d.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; _f(p.add_run(title),18,True,NAVY)
    if subtitle:
        p=d.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; _f(p.add_run(subtitle),12,True)
    ti=d.add_table(rows=len(meta),cols=2); ti.style='Table Grid'; ti.alignment=WD_TABLE_ALIGNMENT.CENTER
    ti.columns[0].width=Cm(3.0); ti.columns[1].width=Cm(13.5)
    for i,(k,v) in enumerate(meta):
        _ct(ti.rows[i].cells[0],k,9.5,True); _shade(ti.rows[i].cells[0],'D9E2F3')
        _ct(ti.rows[i].cells[1],v,9.5,bold=(k=='판정'),color=(RED if k=='판정' else None))
    if typo_rows: _h(d,'1. 깨진 글자·오탈자  (★ 제출 전 필수 수정)'); _tbl(d,['','위치','현재(납품본)','수정안'],typo_rows,[1.0,2.6,6.6,6.3])
    if logic_rows: _h(d,'2. 논리·정합 오류'); _tbl(d,['','위치','내용','조치'],logic_rows,[1.0,2.3,7.1,6.1])
    if minor_rows: _h(d,'3. 경미 사항 (선택 보정)'); _tbl(d,['','위치','내용'],minor_rows,[1.0,2.6,12.9])
    if ok_lines:
        _h(d,'4. 정상 확인 항목 (이상 없음)')
        for ln in ok_lines: _f(d.add_paragraph(style='List Bullet').add_run(ln),9.5)
    _h(d,'검수 결론'); _f(d.add_paragraph().add_run(conclusion),10,True)
    d.save(out_path); return out_path
