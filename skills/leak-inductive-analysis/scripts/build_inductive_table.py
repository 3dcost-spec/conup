# -*- coding: utf-8 -*-
"""
누수/하자 감정 — 귀납적 원인 배제 분석법(Inductive Cause Exclusion Method) 표 생성기.
감정서 본문 표와 동일한 서식(회색 808080 테두리, D9D9D9 헤더, 에이투지체 3 Light)으로
4열 표(번호 | 원인 내용(가설) | 검토 결과 | 판정)를 만든다.

사용법:
  1) 아래 CAPTION, ROWS, NOTE 를 본 사건에 맞게 수정한다.
  2) python3 build_inductive_table.py <출력경로.docx>
  (인자 생략 시 ./귀납적분석방법표.docx 로 저장)

ROWS 각 행 = [번호, 원인 내용(가설), 검토 결과, 판정]
판정 표기 권장: "배제" / "배제 우세 (부합도 낮음)" / "수원 개연성 인정 (경로상 비결정)" / "확정 (결정적 원인)"
"""
import sys
from xml.sax.saxutils import escape
from docx import Document
from docx.shared import Pt
from docx.oxml.ns import qn
from lxml import etree

W="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
BF="에이투지체 3 Light"   # 감정서 본문/표 폰트. 없으면 워드가 기본폰트로 대체(레이아웃 유지)

# ===== 본 사건에 맞게 수정 =====
CAPTION="[별지] 누수 원인 가설 검토표 — 귀납적 원인 배제 분석법(Inductive Cause Exclusion Method)"
HEADERS=["번호","원인 내용 (가설)","검토 결과","판정"]
ROWS=[
 ["가설 1","직하 세대(피해세대) 자체 결함 — 급·배수관 누수, 내부 시공 결함",
  "누수 원점이 천장 상부면이고 누수 양상이 면(面) 단위 상부 유입형으로, 자체 배관·내부 결함의 발현 양상(국부 점적·바닥 기인)과 부합하지 아니함","배제"],
 ["가설 2","결로 등 실내 환경적 요인",
  "면 단위 천장 침투·도장 들뜸·물자국 양상이 표면 응결(결로)과 비부합하고, 계절과 무관하게 지속되어 결로로 설명되지 아니함","배제"],
 ["가설 3","공용배관·샤프트 누수",
  "누수 부위 인근에 해당 배관·샤프트가 위치하지 아니하고 배관 이상도 발견되지 아니하여 누수 양상과 불일치","배제"],
 ["가설 4","공용부분 외벽 균열을 통한 우수 침투",
  "외벽 침투는 통상 외벽 인접부에 국부적으로 발현되나 본건은 천장 중앙부 면 단위 발현으로 부합도가 낮음. 가사 침투하더라도 직하층 누설은 직상층 바닥 방수층 파단부를 경유하여야 함","배제 우세 (부합도 낮음)"],
 ["가설 5","직상 세대 창호 코킹부 등을 통한 외부 우수 침투 (수원)",
  "제출 자료상 외부 우수의 유입 개연성은 인정되나, 이는 수원(水源)에 관한 사정일 뿐 직하층 누설은 직상층 바닥 방수층을 반드시 경유함","수원 개연성 인정 (경로상 비결정)"],
 ["가설 6","직상 세대 바닥 방수층 노후 파단 (전유부)",
  "직상층 방수층의 노후 파단(타일·줄눈 균열·들뜸, 드레인 주변 손상)이 명확히 확인되고, 노후화·면 단위 수직 침투 양상에 부합하며, 직하층 누설의 필요조건적(결정적) 경로에 해당","확정 (결정적 원인)"],
]
NOTE=("※ 본 표는 잠재 원인(가설)을 가용 자료에 근거하여 순차 검토·배제함으로써 결정적 원인을 귀납적으로 특정한 것이다. "
      "외부 우수(수원)의 개연성이 인정되더라도, 어느 수원에 의하더라도 직하층 누설은 직상 세대 바닥 방수층의 파단을 경유하므로, "
      "이 사건 누수의 결정적 원인은 직상 세대 바닥 방수층의 노후 파단으로 판단한다.")
WIDTHS=[1100,3100,4400,1700]            # 합 ≈ 8300 twips (A4 본문폭)
ALIGNS=['center','left','left','center']
# ================================

def set_font(run,name=BF,size=None,bold=None):
    rpr=run._r.get_or_add_rPr(); rf=rpr.find(qn('w:rFonts'))
    if rf is None: rf=etree.SubElement(rpr,qn('w:rFonts'))
    for a in ('w:ascii','w:eastAsia','w:hAnsi','w:cs'): rf.set(qn(a),name)
    if size is not None: run.font.size=Pt(size)
    if bold is not None: run.font.bold=bold

def build_table_el(headers,rows,widths,ds=9,hs=9,aligns=None):
    P=['<w:tbl xmlns:w="%s">'%W]
    P.append('<w:tblPr><w:tblW w:w="%d" w:type="dxa"/><w:jc w:val="center"/>'%sum(widths)
      +'<w:tblBorders>'+''.join('<w:%s w:val="single" w:sz="4" w:space="0" w:color="808080"/>'%s for s in
      ('top','left','bottom','right','insideH','insideV'))+'</w:tblBorders>'
      +'<w:tblLayout w:type="fixed"/><w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" w:lastColumn="0" w:noHBand="0" w:noVBand="1"/></w:tblPr>')
    P.append('<w:tblGrid>'+''.join('<w:gridCol w:w="%d"/>'%w for w in widths)+'</w:tblGrid>')
    def cell(t,w,sz,bold,fill,jc):
        sh='<w:shd w:val="clear" w:color="auto" w:fill="%s"/>'%fill if fill else ''
        b='<w:b/>' if bold else ''
        rpr='<w:rPr><w:rFonts w:ascii="%s" w:eastAsia="%s" w:hAnsi="%s" w:cs="%s"/>%s<w:sz w:val="%d"/></w:rPr>'%(BF,BF,BF,BF,b,sz*2)
        return ('<w:tc><w:tcPr><w:tcW w:w="%d" w:type="dxa"/>%s<w:vAlign w:val="center"/></w:tcPr>'
          '<w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/><w:jc w:val="%s"/></w:pPr>'
          '<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r></w:p></w:tc>'%(w,sh,jc,rpr,escape(t)))
    P.append('<w:tr><w:trPr><w:tblHeader/></w:trPr>')
    for h,w in zip(headers,widths): P.append(cell(h,w,hs,True,"D9D9D9",'center'))
    P.append('</w:tr>')
    for row in rows:
        P.append('<w:tr>')
        for j,(v,w) in enumerate(zip(row,widths)):
            P.append(cell(str(v),w,ds,False,None,(aligns[j] if aligns else 'center')))
        P.append('</w:tr>')
    P.append('</w:tbl>')
    return etree.fromstring(''.join(P))

def main(out):
    doc=Document()
    s=doc.sections[0]; s.left_margin=s.right_margin=Pt(56)
    if CAPTION:
        p=doc.add_paragraph(); r=p.add_run(CAPTION); set_font(r,size=12,bold=True)
    body=doc.element.body
    body.append(build_table_el(HEADERS,ROWS,WIDTHS,aligns=ALIGNS))
    sect=body.find(qn('w:sectPr'))
    if sect is not None: body.remove(sect); body.append(sect)
    if NOTE:
        p2=doc.add_paragraph(); r2=p2.add_run(NOTE); set_font(r2,size=9)
        sect=body.find(qn('w:sectPr'))
        if sect is not None and sect is not list(body)[-1]: body.remove(sect); body.append(sect)
    doc.save(out)
    print("saved:",out,"| rows:",len(ROWS))

if __name__=="__main__":
    out=sys.argv[1] if len(sys.argv)>1 else "귀납적분석방법표.docx"
    main(out)
