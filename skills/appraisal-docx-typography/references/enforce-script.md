# appraisal-docx-typography — 세부 기준

> [SKILL.md](../SKILL.md)에서 분리한 세부 기준이다(공통규칙 규칙 4). 내용은 원문 그대로 옮겼다.

## 실행


```python
# enforce_docx_typography.py
import sys, shutil, os
from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
BODY_STYLES=('Normal','List Paragraph')
WW_STYLES=('Normal','List Paragraph','MS바탕글','- 표내용','제목붙임')
def _set(pPr,tag,val):
    e=pPr.find(qn('w:'+tag))
    if e is None: e=OxmlElement('w:'+tag); pPr.append(e)
    e.set(qn('w:val'),val)
def _paras(doc):
    for p in doc.paragraphs: yield p
    for t in doc.tables:
        for r in t.rows:
            for c in r.cells:
                for p in c.paragraphs: yield p
def enforce(path):
    tmp='/tmp/_typo_'+os.path.basename(path); shutil.copyfile(path,tmp)
    d=Document(tmp)
    dd=d.styles.element.find(qn('w:docDefaults')); pd=dd.find(qn('w:pPrDefault'))
    if pd is None: pd=OxmlElement('w:pPrDefault'); dd.insert(0,pd)
    ppr=pd.find(qn('w:pPr'))
    if ppr is None: ppr=OxmlElement('w:pPr'); pd.append(ppr)
    _set(ppr,'wordWrap','0'); _set(ppr,'jc','both')
    for s in d.styles:
        try: name=s.name
        except Exception: continue
        if name in WW_STYLES:
            el=s.element; pPr=el.find(qn('w:pPr'))
            if pPr is None: pPr=OxmlElement('w:pPr'); el.insert(0,pPr)
            _set(pPr,'wordWrap','0')
            if name in BODY_STYLES: _set(pPr,'jc','both')
    ww=jc=0
    for p in _paras(d):
        pPr=p._p.get_or_add_pPr()
        e=pPr.find(qn('w:wordWrap'))
        if e is None or e.get(qn('w:val'))!='0': _set(pPr,'wordWrap','0'); ww+=1
        j=pPr.find(qn('w:jc'))
        if j is None:
            if len(p.text)>25: _set(pPr,'jc','both'); jc+=1        # 새로 만든 문단은 jc 자체가 없다
        elif j.get(qn('w:val'))=='left' and len(p.text)>25:
            j.set(qn('w:val'),'both'); jc+=1
    d.save(tmp)
    data=open(tmp,'rb').read()
    with open(path,'r+b') as f: f.write(data); f.truncate()   # Dropbox 마운트는 'wb' 가 막힌다
    return ww,jc
```

> `jc` 요소가 **아예 없는 문단**(스크립트로 새로 만든 문단·복제한 표 셀)이 실제 사고의 원인이다. `left` 만 찾으면 걸리지 않으므로 위와 같이 **없는 경우도 both 로 채운다.**
