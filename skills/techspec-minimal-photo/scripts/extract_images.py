#!/usr/bin/env python3
"""원본 .docx에서 이미지를 추출하고 '본문 등장 순서(텍스트↔이미지)'를 출력한다.
사용: python extract_images.py 원본.docx ./img
- ./img 폴더에 image1.jpeg ... 형태로 저장
- 표준출력에 순서 시퀀스를 찍어, 각 이미지가 어느 문단/섹션 뒤에 있었는지 확인
"""
import sys, os, io, zipfile
import docx
from docx.oxml.ns import qn

def main():
    if len(sys.argv) < 2:
        print("usage: python extract_images.py 원본.docx [out_dir=./img]"); return
    src = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else "./img"
    os.makedirs(out, exist_ok=True)

    # 1) 미디어 추출
    z = zipfile.ZipFile(src)
    for n in sorted(z.namelist()):
        if n.startswith("word/media/"):
            with open(os.path.join(out, os.path.basename(n)), "wb") as f:
                f.write(z.read(n))

    # 2) 등장 순서 시퀀스
    d = docx.Document(src)
    rels = d.part.rels
    def rids(p):
        return [b.get(qn('r:embed')) for b in p._element.iter(qn('a:blip')) if b.get(qn('r:embed'))]
    def extents(p):
        return [(int(e.get('cx')), int(e.get('cy'))) for e in p._element.iter(qn('wp:extent'))]

    print("# 본문 등장 순서 (T=텍스트, IMG=이미지)")
    for p in d.paragraphs:
        txt = p.text.strip()
        if txt:
            print("   T:", txt[:80])
        for j, rid in enumerate(rids(p)):
            tgt = os.path.basename(rels[rid].target_ref) if rid in rels else "??"
            sz = extents(p)[j] if j < len(extents(p)) else (0, 0)
            wmm = round(sz[0] / 36000, 1); hmm = round(sz[1] / 36000, 1)
            print(f">>> IMG: {tgt}  ({wmm}x{hmm}mm)")

if __name__ == "__main__":
    main()
