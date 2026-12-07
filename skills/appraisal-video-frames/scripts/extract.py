#!/usr/bin/env python3
"""
extract.py — 앵커 시점에서 항목별 프레임을 추출한다 (방법론 §3 폴더+추출).

기본 동작:
  anchors.json의 각 항목 최초 언급 시각 T 기준으로, 후보 오프셋(±)에서 프레임을
  뽑아 Laplacian 블러점수로 선명한 것 N장(기본 2장)을 골라 항목별 폴더에 저장.
  ffmpeg만 사용 — AI 개입 없음(토큰 0).

다중 클립:
  --videos 에 여러 mp4를 주면 자연정렬 후 ffprobe로 각 길이를 재서 하나의
  연속 타임라인으로 매핑한다(전사록이 전체 연속 타임코드일 때). 단일 mp4면 그대로.

재추출(리뷰 후):
  --reextract --item N --center 1832 --window 3  → N번 항목만 ±window초 촘촘히 재추출.

파일명: NN_순번_0h30m29s.jpg     폴더: 감정사항_NN[_항목명]
결과표: <out>/00_추출결과표.csv  (판정 열은 공란 — Claude 전수 리뷰가 채움)
"""
import argparse, csv, json, os, re, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image

def natural_key(p):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r'(\d+)', str(p))]

def ffprobe_duration(path):
    out = subprocess.run(
        ['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
         '-of', 'default=noprint_wrappers=1:nokey=1', str(path)],
        capture_output=True, text=True)
    try:
        return float(out.stdout.strip())
    except ValueError:
        sys.exit(f"ffprobe 실패: {path}\n{out.stderr}")

def collect_videos(videos):
    paths = []
    for v in videos:
        p = Path(v)
        if p.is_dir():
            paths += [q for q in p.iterdir()
                      if q.suffix.lower() in ('.mp4', '.mov', '.mkv', '.webm', '.avi')]
        else:
            paths.append(p)
    return sorted(paths, key=natural_key)

def build_timeline(paths):
    """반환: [(path, start_global, dur)], total"""
    tl, acc = [], 0.0
    for p in paths:
        d = ffprobe_duration(p)
        tl.append((p, acc, d))
        acc += d
    return tl, acc

def locate(tl, gsec):
    """전역 초 → (video_path, local_sec). 범위 밖이면 마지막 클립 끝으로 클램프."""
    for p, start, dur in tl:
        if gsec < start + dur or p is tl[-1][0]:
            return p, max(0.0, min(gsec - start, dur - 0.05))
    return tl[-1][0], tl[-1][2] - 0.05

def sec_to_tc(sec):
    sec = int(round(sec)); h, r = divmod(sec, 3600); m, s = divmod(r, 60)
    return f"{h}h{m:02d}m{s:02d}s"

def grab(video, local_sec, dest):
    subprocess.run(['ffmpeg', '-ss', f'{local_sec:.3f}', '-i', str(video),
                    '-frames:v', '1', '-q:v', '2', str(dest), '-y'],
                   capture_output=True, text=True)
    return dest.exists() and dest.stat().st_size > 0

def blur_score(path):
    """Laplacian variance — 높을수록 선명."""
    try:
        img = Image.open(path).convert('L')
        img.thumbnail((640, 640))
        a = np.asarray(img, dtype=np.float64)
        k = np.array([[0, 1, 0], [1, -4, 1], [0, 1, 0]], dtype=np.float64)
        from numpy.lib.stride_tricks import sliding_window_view
        w = sliding_window_view(a, (3, 3))
        lap = (w * k).sum(axis=(-1, -2))
        return float(lap.var())
    except Exception:
        return 0.0

def safe_name(s):
    return re.sub(r'[\\/:*?"<>|]+', '_', str(s)).strip().strip('. ')[:40]

def build_dest(out, layout, no, name, loc, seq):
    """
    파일명 규칙: [층]_[항목번호]_[하자항목]_[연번].jpg  (빈 요소는 생략)
      예) 3층_57_창호하자_01.jpg / (엑셀 없으면) 57_01.jpg
    layout='flat'   → out 폴더에 그대로 (사진첩용, 기본)
    layout='folders'→ 항목별 하위폴더 감정사항_NN[_항목명]/ 안에
    """
    parts = [safe_name(loc), f"{no:02d}", safe_name(name)]
    stem = "_".join(p for p in parts if p) + f"_{seq:02d}"
    if layout == 'folders':
        base = f"감정사항_{no:02d}" + (f"_{safe_name(name)}" if name else "")
        d = Path(out) / base
    else:
        d = Path(out)
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{stem}.jpg"

def extract_for(tl, out, layout, no, name, loc, center_global, offsets, n_keep,
                seq_start=1, tmp=None):
    """center_global 기준 offsets 후보를 뽑아 블러점수 상위 n_keep장 채택."""
    cands = []
    for off in offsets:
        g = center_global + off
        if g < 0:
            continue
        vp, ls = locate(tl, g)
        tf = Path(tmp) / f"c_{no}_{off}.jpg"
        if grab(vp, ls, tf):
            cands.append({"off": off, "gsec": g, "tc": sec_to_tc(g),
                          "score": blur_score(tf), "tmp": tf})
    cands.sort(key=lambda c: c['score'], reverse=True)
    keep = cands[:max(1, n_keep)]
    keep.sort(key=lambda c: c['gsec'])  # 시간순으로 순번
    rows = []
    for i, c in enumerate(keep, start=seq_start):
        fn = build_dest(out, layout, no, name, loc, i)
        os.replace(c['tmp'], fn)
        rows.append({"item_no": no, "item_name": name, "location": loc,
                     "file": str(fn.relative_to(out)), "timecode": c['tc'],
                     "gsec": round(c['gsec'], 1), "blur": round(c['score'], 1),
                     "verdict": ""})
    return rows

def write_csv(out, rows):
    dest = Path(out) / '00_추출결과표.csv'
    with open(dest, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=["item_no", "item_name", "location", "file",
                                          "timecode", "gsec", "blur", "verdict"])
        w.writeheader(); w.writerows(rows)
    return dest

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--anchors', required=True)
    ap.add_argument('--videos', nargs='+', required=True, help='mp4 파일들 또는 폴더')
    ap.add_argument('--out', help='출력 폴더 (기본: 첫 동영상이 있는 폴더)')
    ap.add_argument('--layout', choices=['flat', 'folders'], default='flat',
                    help="flat=한 폴더에 파일로(사진첩용, 기본) / folders=항목별 하위폴더")
    ap.add_argument('--frames', type=int, default=2, help='항목당 채택 매수 (기본 2, 보통 2/4)')
    ap.add_argument('--offsets', default='-1,0,1,2,3',
                    help='후보 오프셋(초) — 구술 후 카메라 근접 지연 커버 (기본 -1,0,1,2,3)')
    ap.add_argument('--all-mentions', action='store_true',
                    help='항목당 최초 언급뿐 아니라 모든 언급 시점에서 추출')
    # 재추출 모드
    ap.add_argument('--reextract', action='store_true')
    ap.add_argument('--item', type=int)
    ap.add_argument('--center', type=float, help='재추출 중심 전역초')
    ap.add_argument('--window', type=float, default=3.0, help='재추출 ±초')
    args = ap.parse_args()

    vids = collect_videos(args.videos)
    if not vids:
        sys.exit("동영상을 찾지 못했습니다.")
    tl, total = build_timeline(vids)
    out = args.out or str(vids[0].parent)      # 기본: 첫 동영상 폴더에 그대로
    Path(out).mkdir(parents=True, exist_ok=True)
    offsets = [float(x) for x in args.offsets.split(',') if x.strip() != '']
    data = json.loads(Path(args.anchors).read_text(encoding='utf-8'))
    name_of = {it['item_no']: it.get('item_name', '') for it in data['items']}
    loc_of = {it['item_no']: it.get('item_location', '') for it in data['items']}

    with tempfile.TemporaryDirectory() as tmp:
        if args.reextract:
            if args.item is None or args.center is None:
                sys.exit("--reextract 에는 --item 과 --center 가 필요합니다.")
            step = 0.5
            dense = [round(x, 2) for x in np.arange(-args.window, args.window + 1e-9, step)]
            rows = extract_for(tl, out, args.layout, args.item, name_of.get(args.item, ''),
                               loc_of.get(args.item, ''), args.center, dense,
                               args.frames, tmp=tmp)
            print(f"[재추출] {args.item}번 ±{args.window}s → {len(rows)}장")
            for r in rows:
                print("   ", r['file'], f"(blur {r['blur']})")
            return

        all_rows = []
        for it in data['items']:
            no, nm = it['item_no'], it.get('item_name', '')
            lc = it.get('item_location', '')
            centers = [m['seconds'] for m in it['mentions']] if args.all_mentions \
                else [it['mentions'][0]['seconds']]
            seq = 1
            for ci, c in enumerate(centers):
                rows = extract_for(tl, out, args.layout, no, nm, lc, c, offsets,
                                   args.frames, seq_start=seq, tmp=tmp)
                seq += len(rows)
                all_rows += rows
        csvp = write_csv(out, all_rows)

    print(f"영상 {len(tl)}개, 타임라인 총 {sec_to_tc(total)}")
    print(f"항목 {len(data['items'])}개 → 사진 {len(all_rows)}장 추출")
    print(f"결과표: {csvp}")
    if data.get('unmentioned'):
        print(f"⚠ 미언급 {len(data['unmentioned'])}개: {data['unmentioned'][:20]}"
              f"{' ...' if len(data['unmentioned'])>20 else ''} (§5 누락 스크리닝 대상)")


if __name__ == '__main__':
    main()
