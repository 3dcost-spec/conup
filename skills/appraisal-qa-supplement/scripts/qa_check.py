#!/usr/bin/env python3
"""회보서 DOCX 검증 게이트 — 위반이 1건이라도 있으면 종료코드 1.

사용: python3 qa_check.py 회보서.docx [--template 템플릿.docx] [--pdf]
  --template : 템플릿의 사인 이미지 수와 비교
  --pdf      : LibreOffice로 PDF 변환해 빈 쪽 검사 (pdftoppm 필요)
"""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn

PASSIVE = re.compile(r"(판단됩니다|확인됩니다|산출되었습니다|산정되었습니다|평가되었습니다|산정된다|판단된다|확인된다)")
DISTANCE = re.compile(r"(정밀\s*재검토|정밀히|면밀히)")
BAD_NUM = re.compile(r"(\(\s*(i|ii|iii|iv|v)\s*\)|\(\d+\)|\b\d+\.\d+\s|[㉮㉯㉰㉱])")
EUMSEUM = re.compile(r"(함|임|됨|음)\.?$")


def texts(el):
    return "".join(t.text or "" for t in el.iter(qn("w:t")))


def in_table(p):
    a = p.getparent()
    while a is not None:
        if a.tag == qn("w:tbl"):
            return True
        a = a.getparent()
    return False


def check(path, template=None, pdf=False):
    doc = Document(path)
    root = doc.element
    body = root.find(qn("w:body"))
    bad = []  # (검사, 건수, 예시)

    def add(name, items):
        if items:
            bad.append((name, len(items), items[:3]))

    paras = list(root.iter(qn("w:p")))
    body_paras = [p for p in paras if not in_table(p)]
    body_text = [texts(p).strip() for p in body_paras if texts(p).strip()]
    all_text = "\n".join(texts(p) for p in paras)

    add("남은 [★ 확인 필요]", re.findall(r"\[★ 확인 필요[^\]]*\]", all_text))
    add("★ 기호", [t for t in body_text if "★" in t] +
        [texts(p) for p in paras if in_table(p) and "★" in texts(p)])
    add("피동형 종결", [t[:40] for t in body_text if PASSIVE.search(t)])
    add("거리감 부사", [t[:40] for t in body_text if DISTANCE.search(t)])
    add("금지 번호체계", [t[:40] for t in body_text if BAD_NUM.search(t)])
    add("본문 음슴체", [t[:40] for t in body_text if len(t) > 15 and EUMSEUM.search(t)])
    has_num = lambda p: p.find(qn("w:pPr")) is not None and p.find(qn("w:pPr")).find(qn("w:numPr")) is not None
    add("표·캡션의 자동 글머리(numPr)", [texts(p)[:30] or "(빈 문단)" for p in paras if has_num(p) and
                                  (in_table(p) or re.match(r"^(표\s*\d+\.|본 회보로 인한)", texts(p).strip()))])
    add("595959 음영", [1 for s in root.iter(qn("w:shd")) if (s.get(qn("w:fill")) or "").upper() == "595959"])
    add("흰 글자", [1 for c in root.iter(qn("w:color")) if (c.get(qn("w:val")) or "").upper() == "FFFFFF"])
    add("형광펜", list(root.iter(qn("w:highlight"))))

    kids = list(body)
    add("인접 표(합쳐짐 위험)", [i for i, (a, b) in enumerate(zip(kids, kids[1:]))
                            if a.tag == qn("w:tbl") and b.tag == qn("w:tbl")])

    # 사항 수 = 감정의견 헤더 수 = 질의 박스 수
    items = [t for t in body_text if re.match(r"^(사실조회 사항|감정\s*보완\s*사항)\s*[0-9가-힣]+\.", t)]
    opinions = [t for t in body_text if t.replace(" ", "") == "감정의견"]
    if len(items) != len(opinions):
        bad.append(("사항 헤더 수 ≠ 감정의견 헤더 수", 1, [f"사항 {len(items)} / 감정의견 {len(opinions)}"]))

    # 요약표 행 수 = 사항 수, 빈 행 없음
    summary = None
    seen = False
    for el in body:
        if el.tag == qn("w:p") and "요약" in texts(el):
            seen = True
        elif seen and el.tag == qn("w:tbl"):
            summary = el
            break
    if summary is None:
        bad.append(("요약표 없음", 1, []))
    else:
        rows = summary.findall(qn("w:tr"))[1:]
        empty = [i + 1 for i, r in enumerate(rows) if not texts(r).strip()]
        add("요약표 빈 행", empty)
        if items and len(rows) != len(items):
            bad.append(("요약표 행 수 ≠ 사항 수", 1, [f"요약표 {len(rows)} / 사항 {len(items)}"]))

    # 표 캡션 연번
    caps = [int(m.group(1)) for t in body_text for m in [re.match(r"^표\s*(\d+)\.", t)] if m]
    if caps and caps != list(range(1, len(caps) + 1)):
        bad.append(("표 번호가 연번이 아님", 1, [str(caps)]))
    add("사항별 표 번호(가-1 식)", [t for t in body_text if re.match(r"^표\s*[가-힣]-\d", t)])

    if template:
        n_img = lambda d: len(list(Document(d).element.iter(qn("w:drawing"))))
        if n_img(path) < n_img(template):
            bad.append(("템플릿보다 이미지(사인 등)가 적음", 1, [f"{n_img(path)} < {n_img(template)}"]))

    if pdf:
        bad += pdf_check(path)

    print(f"검사 파일: {path}")
    print(f"사항 {len(items)}개 / 감정의견 헤더 {len(opinions)}개 / 표 캡션 {len(caps)}개")
    if not bad:
        print("결과: 통과 (위반 0건)")
        return 0
    print(f"결과: 실패 — 위반 {sum(n for _, n, _ in bad)}건")
    for name, n, ex in bad:
        print(f"  - {name}: {n}건  예) {ex}")
    return 1


def pdf_check(path):
    out = []
    with tempfile.TemporaryDirectory() as td:
        r = subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", td, path],
                           capture_output=True, timeout=180)
        pdfs = list(Path(td).glob("*.pdf"))
        if r.returncode or not pdfs:
            return [("PDF 변환 실패", 1, [r.stderr.decode(errors="ignore")[:80]])]
        subprocess.run(["pdftoppm", "-r", "20", "-gray", str(pdfs[0]), f"{td}/pg"], check=True)
        blank = []
        for i, png in enumerate(sorted(Path(td).glob("pg*.pgm")), 1):
            data = png.read_bytes()
            # PGM 헤더 3줄 뒤가 픽셀
            px = data.split(b"\n", 3)[3]
            ink = sum(1 for b in px if b < 200) / max(len(px), 1)
            if ink < 0.005:
                blank.append(i)
        print(f"PDF 쪽수: {len(list(Path(td).glob('pg*.pgm')))}")
        if blank:
            out.append(("빈 쪽", len(blank), blank))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("docx")
    ap.add_argument("--template")
    ap.add_argument("--pdf", action="store_true")
    a = ap.parse_args()
    sys.exit(check(a.docx, a.template, a.pdf))
