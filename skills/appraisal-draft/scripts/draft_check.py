#!/usr/bin/env python3
"""감정보고서 초안 검증 — references/감정인지적사항.md 중 기계로 확인 가능한 항목.

사용: python3 draft_check.py 감정서.docx [--base 착수시점.docx]
  --base : 착수 시점(감정인 수정본) 파일. 「감정의견」 칸을 에이전트가 바꿨는지 비교한다.
실패(FAIL)가 1건이라도 있으면 종료코드 1. 경고(WARN)는 사람이 확인한다.
appraisal-final-gate(G1~G12)를 대신하지 않는다. 그 전에 돌리는 사전 검사다.
"""
import argparse
import re
import sys

from docx import Document
from docx.oxml.ns import qn

OPINION_LABELS = {"감정의견", "검토의견"}
INTERNAL_NO = re.compile(r"(항목\s*\d{2}\.|(?<![\d.])\d{1,2}-\d{1,2}\.(?!\d))")
BANNED = re.compile(r"(대사(?!관)|정합|LINK_ID|JSON|원장|CAD|좌표|재산출|승계|잠정|직문직답)")
SOFT = re.compile(r"(자동|추출|시트)")  # 자재명(복합시트 등)에도 쓰여 경고만
HEDGE = re.compile(r"(일 수 있다|열어 보지|받지 못하였다|제출받지 않았다|확인하지 못하였다|미기재|미확정)")


def tx(el):
    return "".join(t.text or "" for t in el.iter(qn("w:t"))).strip()


def norm(s):
    return re.sub(r"\s+", "", s)


def tables_after(body, heading, n=1):
    """heading 문단 다음에 나오는 표 n개."""
    out, seen = [], False
    for el in body:
        if el.tag == qn("w:p") and heading in norm(tx(el)):
            seen = True
        elif seen and el.tag == qn("w:tbl"):
            out.append(el)
            if len(out) == n:
                break
    return out


def opinion_cells(doc):
    cells = []
    for t in doc.element.body.iter(qn("w:tbl")):
        rows = t.findall(qn("w:tr"))
        if len(rows) == 1:
            tcs = rows[0].findall(qn("w:tc"))
            if len(tcs) == 2 and norm(tx(tcs[0])) in OPINION_LABELS:
                cells.append(tx(tcs[1]))
    return cells


def body_paras(doc):
    out = []
    for p in doc.element.body.iter(qn("w:p")):
        a, in_tbl = p.getparent(), False
        while a is not None:
            if a.tag == qn("w:tbl"):
                in_tbl = True
                break
            a = a.getparent()
        t = tx(p)
        if t:
            out.append((t, in_tbl))
    return out


def main(path, base):
    doc = Document(path)
    body = doc.element.body
    fail, warn = [], []

    # 규칙 1: 감정의견 칸
    cur = opinion_cells(doc)
    if base:
        old = opinion_cells(Document(base))
        if len(old) != len(cur):
            fail.append(f"규칙1 「감정의견」 표 개수가 착수본과 다름: {len(old)} → {len(cur)}")
        for i, (a, b) in enumerate(zip(old, cur), 1):
            if a != b:
                fail.append(f"규칙1 「감정의견」 {i}번째 칸 내용이 착수본과 달라짐 (에이전트 수정 의심)")
    else:
        for i, c in enumerate(cur, 1):
            if c:
                warn.append(f"규칙1 「감정의견」 {i}번째 칸에 글이 있음 — 감정인이 쓴 것인지 확인 (지우지 말 것). --base로 비교 권장")

    # 규칙 2: 제출 목록 한 행
    t = tables_after(body, "감정서제출목록")
    if not t:
        warn.append("규칙2 「감정서 제출 목록」 표를 찾지 못함")
    else:
        data = [r for r in t[0].findall(qn("w:tr"))[1:] if tx(r)]
        if len(data) != 1:
            fail.append(f"규칙2 제출 목록 데이터 행이 {len(data)}개 (1개여야 함): {[tx(r)[:20] for r in data]}")

    # 규칙 4: 요약문 총괄표 결과 칸 공란
    t = tables_after(body, "감정사항총괄표")
    if t:
        for r in t[0].findall(qn("w:tr"))[1:]:
            tcs = r.findall(qn("w:tc"))
            if tcs and tx(r) and not tx(tcs[-1]):
                fail.append(f"규칙4 요약문 총괄표 결과 칸 공란: {tx(tcs[0])[:20]}")
    else:
        warn.append("규칙4 「감정사항 총괄표」를 찾지 못함")

    paras = body_paras(doc)
    # 규칙 3: VAT
    for t, _ in paras:
        if "부가가치세별도" in norm(t):
            warn.append(f"규칙3 「부가가치세 별도」 — 계약 사실 서술인지 확인: {t[:50]}")
    # 규칙 5: 내부 번호
    for t, _ in paras:
        m = INTERNAL_NO.search(t)
        if m:
            fail.append(f"규칙5 내부 번호 「{m.group(0)}」: {t[:40]}")
    # 금지 용어
    for t, _ in paras:
        hits = sorted(set(BANNED.findall(t)))
        if hits:
            fail.append(f"금지 용어 「{'·'.join(hits)}」: {t[:40]}")
        m = SOFT.search(t)
        if m:
            warn.append(f"작업용어 의심 「{m.group(0)}」: {t[:40]}")
    # 규칙 8: 사족·유보
    for t, in_tbl in paras:
        if not in_tbl:
            m = HEDGE.search(t)
            if m:
                warn.append(f"규칙8 사족·유보 의심 「{m.group(0)}」: {t[:40]}")
    # 남은 확인 필요 표시
    for t, _ in paras:
        if "확인 필요" in t or "[★" in t:
            fail.append(f"미확정 표시 남음: {t[:40]}")

    print(f"검사 파일: {path}" + (f"  (비교 기준: {base})" if base else ""))
    print(f"「감정의견」 표 {len(cur)}개")
    for f in fail:
        print("  FAIL", f)
    for w in warn:
        print("  WARN", w)
    print(f"결과: {'통과' if not fail else '실패'} — FAIL {len(fail)}건, WARN {len(warn)}건")
    return 1 if fail else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("docx")
    ap.add_argument("--base")
    a = ap.parse_args()
    sys.exit(main(a.docx, a.base))
