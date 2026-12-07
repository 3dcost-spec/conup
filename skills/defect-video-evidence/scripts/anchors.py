#!/usr/bin/env python3
"""
anchors.py — 전사록에서 감정사항 번호 언급 시점(앵커)을 탐지한다.

입력:
  transcript  : .srt / .txt / .docx  (타임스탬프 포함 STT 전사록)
  --items      : (선택) 감정항목 .xlsx — 있으면 항목명까지 붙이고 번호 집합을 검증
  --out        : anchors.json 저장 경로 (기본: <transcript 폴더>/anchors.json)

출력 anchors.json:
  {
    "items": [
      {"item_no": 34, "item_name": "휴식공간 바닥 손상",
       "mentions": [{"seconds": 1829.0, "timecode": "0h30m29s", "text": "34번은 휴식 공간인데..."}]},
      ...
    ],
    "unmentioned": [12, 13, ...]   # 엑셀엔 있는데 전사록에 안 나온 번호 (엑셀 있을 때만)
  }

방법론 §2 앵커 탐지 구현: STT 숫자 오기(붙여/띄어쓰기)와 '번'/'항목'/'감정사항' 표현을 흡수한다.
AI 없이 순수 텍스트 매칭 — 토큰 0.
"""
import argparse, json, os, re, sys
from pathlib import Path

if hasattr(sys.stdout, 'reconfigure'):   # Windows cp949 콘솔 대비
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# ---------- 타임스탬프 파싱 ----------
TS_PAT = re.compile(r'(\d{1,2}):(\d{2}):(\d{2})(?:[.,](\d{1,3}))?')   # H:MM:SS[.mmm]
TS_MMSS_PAT = re.compile(r'(?<![\d:.,])(\d{1,3}):([0-5]\d)(?![\d:])')  # MM:SS 폴백(클로바노트 등, 60분↑은 분 3자리)

def ts_to_sec(h, m, s, ms=None):
    v = int(h) * 3600 + int(m) * 60 + int(s)
    if ms:
        v += int(ms.ljust(3, '0')) / 1000.0
    return v

def sec_to_tc(sec):
    sec = int(round(sec))
    h, r = divmod(sec, 3600)
    m, s = divmod(r, 60)
    return f"{h}h{m:02d}m{s:02d}s"

# ---------- 전사록 → 세그먼트 리스트 [{seconds, text}] ----------
def read_docx_text(path):
    import docx
    doc = docx.Document(path)
    parts = [p.text for p in doc.paragraphs]
    for tbl in doc.tables:
        for row in tbl.rows:
            parts.append(" ".join(c.text for c in row.cells))
    return "\n".join(parts)

def parse_srt(text):
    segs = []
    for block in re.split(r'\n\s*\n', text.strip()):
        lines = [l for l in block.splitlines() if l.strip()]
        if len(lines) < 2:
            continue
        tl = next((l for l in lines if '-->' in l), None)
        if not tl:
            continue
        m = TS_PAT.search(tl.split('-->')[0])
        if not m:
            continue
        start = ts_to_sec(*m.groups())
        body = " ".join(lines[lines.index(tl) + 1:]).strip()
        if body:
            segs.append({"seconds": start, "text": body})
    return segs

def parse_timestamped_text(text):
    """[HH:MM:SS] 또는 HH:MM:SS 마커가 본문에 박힌 전사록(클로바노트/통합 전사록 등).
    H:MM:SS 마커가 없으면 MM:SS 마커로 폴백한다."""
    segs = []
    matches = list(TS_PAT.finditer(text))
    to_sec = lambda m: ts_to_sec(*m.groups())
    if not matches:
        matches = list(TS_MMSS_PAT.finditer(text))
        to_sec = lambda m: int(m.group(1)) * 60 + int(m.group(2))
    if not matches:
        return segs
    for i, m in enumerate(matches):
        start = to_sec(m)
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[m.end():end].strip().strip('[]').strip()
        body = re.sub(r'\s+', ' ', body)
        if body:
            segs.append({"seconds": start, "text": body[:400]})
    return segs

def load_transcript(path):
    ext = Path(path).suffix.lower()
    if ext == '.docx':
        raw = read_docx_text(path)
    else:
        raw = Path(path).read_text(encoding='utf-8', errors='replace')
    if ext == '.srt' or '-->' in raw[:2000]:
        segs = parse_srt(raw)
        if segs:
            return segs
    segs = parse_timestamped_text(raw)
    if not segs:
        sys.exit("전사록에서 타임스탬프(HH:MM:SS)를 찾지 못했습니다. STT 전사록에 타임코드가 있어야 합니다.")
    return segs

# ---------- 감정항목 엑셀 (선택) ----------
LOC_PAT = re.compile(
    r'((?:지하|지상)?\s*\d+\s*층'                       # 지하1층, 3층
    r'|(?:지하|지상)?\s*[일이삼사오육칠팔구십]+\s*층'      # 삼층, 지하일층
    r'|옥상|지붕|루프|필로티|주차장'
    r'|[BＢ]\s*\d+[FＦ]?|R\s*\d+|\d+\s*[FＦ]'            # B1, 3F
    r'|지하|지상)')

def load_items(path):
    """반환: {번호: {"name": 항목명, "loc": 위치/층}}  (열은 값 분포로 자동감지)"""
    from openpyxl import load_workbook
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb.active
    rows = [[("" if c is None else str(c)).strip() for c in r] for r in ws.iter_rows(values_only=True)]

    def is_int(s):
        return bool(re.fullmatch(r'\d{1,4}', s))
    ncols = max((len(r) for r in rows), default=0)

    # 번호 열 = 정수형 값이 가장 많은 열
    best_no, best_cnt = None, 0
    for c in range(ncols):
        cnt = sum(1 for r in rows if c < len(r) and is_int(r[c]))
        if cnt > best_cnt:
            best_no, best_cnt = c, cnt
    if best_no is None:
        return {}

    # 위치(층) 열 = 층/지하/옥상 패턴이 가장 많은 열
    loc_col, loc_cnt = None, 0
    for c in range(ncols):
        if c == best_no:
            continue
        cnt = sum(1 for r in rows if c < len(r) and LOC_PAT.search(r[c]))
        if cnt > loc_cnt and cnt >= max(2, best_cnt // 5):
            loc_col, loc_cnt = c, cnt

    # 항목명 열 = 번호 오른쪽 텍스트 열 중 가장 긴 (위치 열 제외)
    name_col, name_len = None, 0
    for c in range(best_no + 1, ncols):
        if c == loc_col:
            continue
        tot = sum(len(r[c]) for r in rows if c < len(r) and not is_int(r[c]))
        if tot > name_len:
            name_col, name_len = c, tot

    items = {}
    for r in rows:
        if best_no < len(r) and is_int(r[best_no]):
            no = int(r[best_no])
            nm = r[name_col] if (name_col is not None and name_col < len(r)) else ""
            lc = r[loc_col] if (loc_col is not None and loc_col < len(r)) else ""
            items[no] = {"name": nm, "loc": lc}
    return items

# ---------- 앵커 탐지 ----------
# "34번", "감정사항 34", "34 번", "5 7번"(=57), "항목 34" 등 흡수. "2번째"(순서 표현)는 제외.
NUM_BEON = re.compile(r'(?:감정\s*사항|항목|제)?\s*([0-9][0-9 ]{0,4})\s*번(?!째)')
NUM_ITEM = re.compile(r'(?:감정\s*사항|항목|제)\s*([0-9][0-9 ]{0,4})\s*(?:항목|번|호)?')

def extract_numbers(text):
    found = set()
    for pat in (NUM_BEON, NUM_ITEM):
        for m in pat.finditer(text):
            digits = re.sub(r'\s+', '', m.group(1))
            if digits and len(digits) <= 4:
                found.add(int(digits))
    return found

def ko_num(s):
    """사이시옷 없는 한자어 수사('삼','십일','이십') → 정수 (층수용, 1~99)."""
    d = {'일': 1, '이': 2, '삼': 3, '사': 4, '오': 5,
         '육': 6, '칠': 7, '팔': 8, '구': 9}
    if s == '십':
        return 10
    if '십' in s:
        a, _, b = s.partition('십')
        return (d.get(a, 1) if a else 1) * 10 + (d.get(b, 0) if b else 0)
    return d.get(s[0], 0) if s else 0

def normalize_floor(s):
    """'삼층'·'3 층'·'지하1층'·'B1'·'옥상' 등을 표준형('3층','지하1층','옥상')으로."""
    s = s.strip()
    # 아라비아 숫자 층
    m = re.search(r'(지하|지상)?\s*([0-9]+)\s*층', s)
    if m:
        return (m.group(1) or '') + m.group(2) + '층'
    # 한글 숫자 층
    m = re.search(r'(지하|지상)?\s*([일이삼사오육칠팔구십]+)\s*층', s)
    if m:
        return (m.group(1) or '') + str(ko_num(m.group(2))) + '층'
    # B1 / 3F
    m = re.search(r'[BＢ]\s*([0-9]+)', s)
    if m:
        return '지하' + m.group(1) + '층'
    m = re.search(r'([0-9]+)\s*[FＦ]', s)
    if m:
        return m.group(1) + '층'
    # 층 없는 위치어
    for k, v in (('옥상', '옥상'), ('지붕', '옥상'), ('루프', '옥상'),
                 ('필로티', '필로티'), ('주차장', '주차장'),
                 ('지하', '지하'), ('지상', '지상')):
        if k in s:
            return v
    return s

def extract_floor(text):
    """전사록 발화에서 층/위치 표현을 하나 뽑아 표준화. 없으면 ''."""
    m = LOC_PAT.search(text)
    return normalize_floor(m.group(0)) if m else ""

# ---------- 키워드 보충 탐지 (방법론 §2 — 번호를 안 부른 항목) ----------
KW_STOP = {'하자', '불량', '부위', '부분', '손상', '파손', '오염', '기타', '상태',
           '발생', '미시공', '부실', '보수', '균열', '누락', '외', '등'}

def keyword_anchors(segs, items_meta, exclude):
    """번호로 못 잡은 항목을 항목명 키워드+위치(층) 맥락으로 보충 탐지한다.
    현장에서 번호 없이 "여기 창호 코킹이…"처럼 항목명만 말한 경우를 커버.
    반환: {번호: [mention,...]} — 일치 점수 최상위 시점만 최대 3개."""
    out = {}
    for no, meta in items_meta.items():
        if no in exclude:
            continue
        name = meta.get('name', '')
        toks = [t for t in re.split(r'[^0-9가-힣A-Za-z]+', name)
                if len(t) >= 2 and t not in KW_STOP]
        if not toks:  # 변별력 있는 키워드가 없으면 건너뜀(오탐 방지)
            continue
        need = 1 if len(toks) == 1 else 2   # 다토큰 항목명은 2개 이상 일치 요구
        loc_std = normalize_floor(meta.get('loc', '')) if meta.get('loc') else ''
        cands = []
        for s in segs:
            got = [t for t in toks if t in s['text']]
            if len(got) < need:
                continue
            score = len(got) + (1 if loc_std and extract_floor(s['text']) == loc_std else 0)
            cands.append((score, s, got))
        if not cands:
            continue
        best = max(sc for sc, _, _ in cands)
        picked = [(s, got) for sc, s, got in cands if sc == best][:3]
        out[no] = [{"seconds": round(s['seconds'], 2), "timecode": sec_to_tc(s['seconds']),
                    "floor": extract_floor(s['text']), "text": s['text'][:200],
                    "match": "키워드:" + "+".join(got)} for s, got in picked]
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('transcript')
    ap.add_argument('--items', help='감정항목 .xlsx (선택)')
    ap.add_argument('--out')
    args = ap.parse_args()

    segs = load_transcript(args.transcript)
    items_meta = load_items(args.items) if args.items else {}
    valid = set(items_meta.keys()) if items_meta else None

    by_no = {}
    for s in segs:
        for no in extract_numbers(s['text']):
            if valid is not None and no not in valid:
                continue  # 엑셀에 없는 번호는 STT 오기로 보고 배제
            by_no.setdefault(no, []).append({
                "seconds": round(s['seconds'], 2),
                "timecode": sec_to_tc(s['seconds']),
                "floor": extract_floor(s['text']),
                "text": s['text'][:200],
                "match": "번호",
            })

    # 번호 미언급 항목 → 항목명 키워드·위치 맥락으로 보충 (엑셀 있을 때만)
    kw = keyword_anchors(segs, items_meta, set(by_no)) if items_meta else {}
    by_no.update(kw)

    items = []
    for no in sorted(by_no):
        # 같은 시각 근처(<2s) 중복 언급은 하나로
        ms = sorted(by_no[no], key=lambda x: x['seconds'])
        dedup = []
        for m in ms:
            if not dedup or m['seconds'] - dedup[-1]['seconds'] >= 2.0:
                dedup.append(m)
        meta = items_meta.get(no, {})
        excel_loc = (meta.get("loc", "") or "").strip()
        tfloors = [m["floor"] for m in dedup if m.get("floor")]
        t_loc = max(set(tfloors), key=tfloors.count) if tfloors else ""
        loc = excel_loc or t_loc          # 엑셀 우선, 없으면 전사록에서

        # 번호 앵커 맥락 검증(방법론 §2): 발화의 층이 엑셀 위치와 상충하는데
        # 항목명 키워드도 안 나오면 그 언급을 의심 표시 (STT 번호 오기 가능성)
        name_toks = [t for t in re.split(r'[^0-9가-힣A-Za-z]+', meta.get('name', ''))
                     if len(t) >= 2 and t not in KW_STOP]
        excel_std = normalize_floor(excel_loc) if excel_loc else ''
        num_ms, n_susp = [], 0
        for m in dedup:
            if not m.get('match', '').startswith('번호'):
                continue
            num_ms.append(m)
            kw_ok = any(t in m['text'] for t in name_toks)
            if excel_std and m.get('floor') and m['floor'] != excel_std and not kw_ok:
                m['suspect'] = True
                m['match'] = '번호(의심:층불일치)'
                n_susp += 1
        if not num_ms:
            flag = '키워드보충'
        elif n_susp == len(num_ms):
            flag = '번호의심'
        elif n_susp:
            flag = '일부언급의심'
        else:
            flag = ''

        items.append({"item_no": no, "item_name": meta.get("name", ""),
                      "item_location": loc,
                      "location_source": "엑셀" if excel_loc else ("전사록" if t_loc else ""),
                      "flag": flag,
                      "mentions": dedup})

    unmentioned = sorted(set(valid) - set(by_no)) if valid is not None else []
    out = {"items": items,
           "unmentioned": unmentioned,
           "unmentioned_detail": [{"item_no": n,
                                   "item_name": items_meta.get(n, {}).get("name", ""),
                                   "location": items_meta.get(n, {}).get("loc", "")}
                                  for n in unmentioned]}
    dest = args.out or os.path.join(os.path.dirname(os.path.abspath(args.transcript)), 'anchors.json')
    Path(dest).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')

    print(f"세그먼트 {len(segs)}개 파싱")
    print(f"앵커 탐지: {len(items)}개 항목(번호 {len(items) - len(kw)}·키워드보충 {len(kw)}), "
          f"언급 {sum(len(i['mentions']) for i in items)}회")
    if kw:
        print(f"  키워드보충 항목(리뷰 시 우선 확인): {sorted(kw)}")
    susp = [i['item_no'] for i in items if i['flag'] in ('번호의심', '일부언급의심')]
    if susp:
        print(f"  ⚠ 앵커 의심 항목(발화 층≠엑셀 층·키워드 불일치, 번호 오기 의심 — 리뷰 우선): {susp}")
    if valid is not None:
        print(f"엑셀 {len(valid)}개 항목 중 미언급 {len(out['unmentioned'])}개 (누락 스크리닝 대상)")
    print(f"→ {dest}")
    for i in items[:12]:
        first = i['mentions'][0]
        print(f"  {i['item_no']:>3}번 {i['item_name'][:16]:<16} 최초 {first['timecode']}  ({len(i['mentions'])}회)")
    if len(items) > 12:
        print(f"  ... 외 {len(items) - 12}개")


if __name__ == '__main__':
    main()
