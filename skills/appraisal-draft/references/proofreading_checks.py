# -*- coding: utf-8 -*-
"""
감정서 본문 교정 후처리 (HWP→Word 변환 잔재 정리) — 공용 모듈
사용:
    python proofreading_checks.py 보고서.docx                      # 점검 리포트만
    python proofreading_checks.py 보고서.docx --fix                # 자동교정 사전 적용 후 _교정.docx 저장
    python proofreading_checks.py 보고서.docx --fix --case 2026카기20508
규칙:
  1) KNOWN_FIXES = 고신뢰 끊김/오기/기호 사전 → --fix 시 자동 치환(run 포맷 보존, 무한루프 방지)
  2) 의심 끊김 단어 = (비한글경계) 1음절 + 공백 + 1음절 (비한글경계) → 리포트만(검토용)
  3) 문단 끝 마침표 누락 → 리포트
  4) 타사건 잔존(현재 사건번호와 다른 사건번호 패턴) → 리포트
  5) Word 자동 TOC가 있으면 '열 때 필드 갱신' 플래그 설정(--fix)
사전(KNOWN_FIXES)은 새 사건에서 발견되는 끊김을 계속 추가해 확장한다.
"""
import sys, re

KNOWN_FIXES = {
    "하 자": "하자", "정 한": "정한", "사 항": "사항", "명 시": "명시",
    "국토교 통부": "국토교통부", "현 황사진": "현황사진", "도 면": "도면",
    "실측 을": "실측을", "계측 하였다": "계측하였다", "확인하였 다": "확인하였다",
    "훼 손": "훼손", "방 식": "방식", "이 질성": "이질성", "하자 로": "하자로",
    "기관 의": "기관의", "승 인기관": "승인기관", "기 준으로": "기준으로",
    "구조적․기능적": "구조적·기능적", "동파방지 열선": "동파방지열선",
}
SENT_ENDINGS = ("하였다", "한다", "이다", "였다", "있다", "산정한다", "적용하였다")
# 의도적 자간(제목)은 의심에서 제외
WHITELIST_SPACED = {"감 정", "정 인", "제 출", "출 문", "감 정 인", "제 출 문", "목 차"}

def replace_runs(p, old, new):
    cnt = 0; start = 0
    while True:
        runs = p.runs
        full = "".join(r.text for r in runs)
        idx = full.find(old, start)
        if idx < 0:
            break
        end = idx + len(old); pos = 0; spans = []
        for r in runs:
            spans.append((r, pos, pos + len(r.text))); pos += len(r.text)
        first = next((r for r, s, e in spans if s < end and e > idx), None)
        for r, s, e in spans:
            if e <= idx or s >= end:
                continue
            left = r.text[:idx - s] if s < idx else ""
            right = r.text[end - s:] if e > end else ""
            r.text = (left + new + right) if r is first else (left + right)
        start = idx + len(new)
        cnt += 1
        if cnt > 100:
            break
    return cnt

def iter_paragraphs(doc):
    for p in doc.paragraphs:
        yield p
    for t in doc.tables:
        for row in t.rows:
            for c in row.cells:
                for p in c.paragraphs:
                    yield p

NARROW = re.compile(r"(?<![가-힣])([가-힣])\s([가-힣])(?![가-힣])")
def detect_suspect(text):
    out = []
    for m in NARROW.finditer(text):
        frag = m.group()
        if frag in WHITELIST_SPACED:
            continue
        out.append(text[max(0, m.start()-5):m.end()+5].strip())
    return out

CASE_NO = re.compile(r"\d{4}\s*[가-힣]{1,3}\s*\d{2,6}")
def detect_foreign(text, cur):
    cur = re.sub(r"\s", "", cur) if cur else None
    return {m.group().strip() for m in CASE_NO.finditer(text)
            if cur and re.sub(r"\s", "", m.group()) != cur}

def set_update_fields(doc):
    """Word 자동 TOC 필드를 '열 때 갱신'으로 표시 → 페이지번호 자동 재계산"""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    settings = doc.settings.element
    if settings.find(qn('w:updateFields')) is None:
        el = OxmlElement('w:updateFields'); el.set(qn('w:val'), 'true')
        settings.append(el)
        return True
    return False

def run(path, do_fix=False, current_case=None):
    from docx import Document
    doc = Document(path)
    rep = {"fixed": {}, "suspect": [], "missing_period": [], "foreign": set(), "toc": False}
    if do_fix:
        for p in iter_paragraphs(doc):
            for old, new in KNOWN_FIXES.items():
                c = replace_runs(p, old, new)
                if c:
                    rep["fixed"][old] = rep["fixed"].get(old, 0) + c
        rep["toc"] = set_update_fields(doc)
    for p in iter_paragraphs(doc):
        t = "".join(r.text for r in p.runs)
        if not t.strip():
            continue
        rep["suspect"] += detect_suspect(t)
        s = t.rstrip()
        if any(s.endswith(e) for e in SENT_ENDINGS) and not s.endswith(("다.", "다.”", "다.\"", "다)")):
            rep["missing_period"].append(s[-26:])
        rep["foreign"] |= detect_foreign(t, current_case)
    if do_fix:
        out = path.rsplit(".", 1)[0] + "_교정.docx"
        doc.save(out); rep["saved"] = out
    return rep

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print("usage: python proofreading_checks.py 보고서.docx [--fix] [--case 사건번호]"); sys.exit(1)
    path = a[0]; do_fix = "--fix" in a
    cur = a[a.index("--case")+1] if "--case" in a else None
    r = run(path, do_fix, cur)
    print("== 자동교정 ==")
    for k, v in r["fixed"].items(): print(f"  {k} → {KNOWN_FIXES[k]} : {v}회")
    if not r["fixed"]: print("  (없음/‐‐fix 미지정)")
    print(f"\n== 의심 끊김(검토) {len(r['suspect'])}건 =="); [print("  ?", s) for s in r["suspect"][:40]]
    print(f"\n== 마침표 누락 의심 {len(r['missing_period'])}건 =="); [print("  .", s) for s in r["missing_period"][:20]]
    print(f"\n== 타사건 잔존 == {sorted(r['foreign']) or '없음'}")
    if r.get("toc"): print("\n[TOC] Word 자동목차 '열 때 갱신' 플래그 설정됨")
    if r.get("saved"): print(f"저장: {r['saved']}")
