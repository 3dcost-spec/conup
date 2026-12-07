# -*- coding: utf-8 -*-
"""
목차(TOC) 페이지번호 동기화 — 수동 목차표 전용
LibreOffice로 docx→pdf 렌더 후, 각 목차 제목이 본문에서 처음 나오는 실제 페이지를
pdftotext로 찾아 목차표의 페이지 칸에 기입한다. (Word 자동 TOC는 proofreading_checks.set_update_fields 사용)

사용:
    python toc_page_sync.py 보고서.docx [--toc-table N] [--page-col -1]
동작:
  1) soffice --headless --convert-to pdf
  2) pdftotext -layout → 페이지별 텍스트(\f 분리)
  3) 목차표 자동탐지(또는 --toc-table 지정): 제목열 + 페이지열
  4) 각 제목 정규화(공백제거) → '목차' 페이지 이후 최초 등장 페이지를 페이지열에 기입
  5) _목차반영.docx 저장
주의: 페이지번호 기입 후 분량이 바뀌면 한 번 더 실행해 수렴시킨다(최대 3회 권장).
"""
import sys, os, re, subprocess, tempfile

def render_pages(docx):
    d = tempfile.mkdtemp()
    subprocess.run(["soffice","--headless","--convert-to","pdf","--outdir",d,docx],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    pdf = os.path.join(d, os.path.splitext(os.path.basename(docx))[0]+".pdf")
    txt = subprocess.run(["pdftotext","-layout",pdf,"-"],capture_output=True,text=True,timeout=60).stdout
    return txt.split("\f")

def norm(s): return re.sub(r"\s+","",s or "")

def find_page(pages, title, after):
    key = norm(title)
    if len(key) < 2: return None
    for i in range(after, len(pages)):
        if key in norm(pages[i]):
            return i+1  # 1-base
    return None

def is_toc_table(t):
    # 목차표: 마지막 열에 '순수 페이지번호(숫자)'가 다수, 제목열에 절제목/목차 키워드
    if len(t.columns) < 2: return False
    last = [r.cells[-1].text.strip() for r in t.rows]
    digits = sum(1 for x in last if x.isdigit())          # 빈칸은 제외(엄격)
    titlecol = sum(1 for r in t.rows if re.search(r"[가-힣]", r.cells[-2].text))
    hits = sum(1 for r in t.rows if any(k in r.cells[-2].text for k in
               ["개요","전제사실","결론","감정의 목적","요약","감정사항","감정방법","감정보고서"]))
    return digits >= 4 and titlecol >= 4 and hits >= 2

def set_cell(cell, text):
    p0 = cell.paragraphs[0]
    if p0.runs: p0.runs[0].text=text; [setattr(r,'text','') for r in p0.runs[1:]]
    else: p0.add_run(text)
    for p in list(cell.paragraphs[1:]): p._element.getparent().remove(p._element)

def run(docx, toc_idx=None, page_col=-1):
    from docx import Document
    doc = Document(docx)
    pages = render_pages(docx)
    # 목차표 탐지
    if toc_idx is None:
        for i,t in enumerate(doc.tables):
            if is_toc_table(t): toc_idx=i; break
    if toc_idx is None:
        print("목차표를 찾지 못했습니다. --toc-table N 으로 지정하세요."); return None
    t = doc.tables[toc_idx]
    # 목차가 위치한 페이지(이후부터 본문 탐색)
    toc_page = next((i+1 for i,pg in enumerate(pages) if "목" in pg and "차" in pg and norm("목차") in norm(pg)), 1)
    changed=0
    for r in t.rows:
        title = r.cells[-2].text.strip()
        if not re.search(r"[가-힣]", title): continue
        pg = find_page(pages, title, toc_page)  # 목차 페이지 이후 최초 등장
        if pg:
            cur = r.cells[page_col].text.strip()
            if cur != str(pg):
                set_cell(r.cells[page_col], str(pg)); changed+=1
    out = docx.rsplit(".",1)[0]+"_목차반영.docx"
    doc.save(out)
    print(f"목차표 table[{toc_idx}] 페이지 {changed}건 갱신 → {out}")
    print("※ 분량이 바뀌었으면 산출물로 1~2회 더 실행해 수렴시키세요.")
    return out

if __name__ == "__main__":
    a=sys.argv[1:]
    if not a: print("usage: python toc_page_sync.py 보고서.docx [--toc-table N]"); sys.exit(1)
    ti = int(a[a.index("--toc-table")+1]) if "--toc-table" in a else None
    run(a[0], ti)
