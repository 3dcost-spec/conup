# -*- coding: utf-8 -*-
"""finalize_publish.py — 병합 완성본 → 발행 산출물(manifest + wix_build) 한 번에.

blog-image-merge 스킬 9단계. 병합(_블로그완성본.docx)까지 끝난 뒤 호출하면,
사용자 PC의 발행 앱 스크립트(_블로그발행/scripts/)를 '단일 소스'로 호출해:
  1) manifest.json + 네이버자동_이미지/       (naver_build_manifest.py)
  2) wix_build/ricos_template.json            (wix_publish.py build)
를 글 폴더에 만든다. 이후 "블로그 발행" 앱에서 발행 버튼만 누르면 된다.

wix용 placements는 map.json(병합 시 쓴 배치맵)의 순서와
네이버자동_이미지/사진NN.jpg(같은 순서로 저장된 슬라이드)를 짝지어 자동 생성한다.

사용:
  python finalize_publish.py --original "<원문>.docx" --merged "<완성본>.docx" --map map.json
     [--folder <글폴더>(기본: merged 폴더)] [--app-scripts <_블로그발행\\scripts>]
"""
import argparse, json, os, subprocess, sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace") if hasattr(sys.stdout, "reconfigure") else None

DEFAULT_APP = (r"C:\Users\conup\씨엠엑스 OKR Dropbox\★★★CMX협업네트워크방★★★"
               r"\00_AI파이선\_블로그발행\scripts")


def run(cmd):
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    print(">>", " ".join(os.path.basename(c) if c.endswith(".py") else c for c in cmd[1:]))
    r = subprocess.run(cmd, env=env, capture_output=True, text=True, encoding="utf-8")
    if r.stdout:
        print(r.stdout.rstrip())
    if r.returncode != 0:
        print(r.stderr.rstrip())
    return r.returncode == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--original", required=True, help="원문 docx (병합 전)")
    ap.add_argument("--merged", required=True, help="_블로그완성본.docx (병합본)")
    ap.add_argument("--map", required=True, help="병합에 쓴 배치맵 json")
    ap.add_argument("--folder", default=None, help="글 폴더(기본: merged 폴더)")
    ap.add_argument("--app-scripts", default=DEFAULT_APP)
    a = ap.parse_args()

    folder = a.folder or os.path.dirname(os.path.abspath(a.merged))
    naver = os.path.join(a.app_scripts, "naver_build_manifest.py")
    wix = os.path.join(a.app_scripts, "wix_publish.py")
    for p in (naver, wix):
        if not os.path.isfile(p):
            sys.exit(f"발행 앱 스크립트를 못 찾음: {p}\n--app-scripts 로 _블로그발행\\scripts 경로를 지정하세요.")

    # 1) 네이버 manifest + 네이버자동_이미지/ (슬라이드 사진NN + 표NN)
    ok1 = run([sys.executable, naver, "--docx", a.merged, "--out-dir", folder])
    if not ok1:
        sys.exit("manifest 생성 실패.")

    # 2) wix placements 도출: map.json 순서 ↔ 네이버자동_이미지/사진NN.jpg
    with open(a.map, encoding="utf-8") as f:
        placements = json.load(f)["placements"]
    img_dir = os.path.join(folder, "네이버자동_이미지")
    wix_pl = {"placements": []}
    for i, pl in enumerate(placements, 1):
        photo = os.path.join(img_dir, f"사진{i:02d}.jpg")
        wix_pl["placements"].append({"image": photo,
                                     "after_para": pl.get("after_para", 0)})
    wix_pl_path = os.path.join(folder, "placements.json")
    with open(wix_pl_path, "w", encoding="utf-8") as f:
        json.dump(wix_pl, f, ensure_ascii=False, indent=2)

    # 3) wix_build/ricos_template.json (표 전량 PNG + 슬라이드) — 실패해도 manifest는 유효
    ok2 = run([sys.executable, wix, "build", "--original", a.original,
               "--docx-full", a.merged, "--placements", wix_pl_path,
               "--workdir", os.path.join(folder, "wix_build")])

    print("\n=== 발행 산출물 준비 " + ("완료" if ok2 else "(manifest만 완료 — wix_build 실패)") + " ===")
    print("manifest.json:", os.path.isfile(os.path.join(folder, "manifest.json")))
    print("wix_build/ricos_template.json:",
          os.path.isfile(os.path.join(folder, "wix_build", "ricos_template.json")))
    print("→ 이제 '블로그 발행' 앱에서 이 폴더를 열고 발행 버튼만 누르면 됩니다.")


if __name__ == "__main__":
    main()
