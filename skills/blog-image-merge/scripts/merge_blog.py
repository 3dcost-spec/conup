#!/usr/bin/env python3
"""Insert slide images into a blog docx WITHOUT touching original content.

Usage: python3 merge_blog.py --docx original.docx --placements map.json --out merged.docx

map.json:
{"placements": [
  {"image": "slides/slide-01.jpg", "after_para": -1, "note": "cover at top"},
  {"image": "slides/slide-03.jpg", "after_para": 24, "note": "..."},
  {"image": "slides/slide-05.jpg", "after_para": 39, "width_cm": 12.0}
]}

after_para: index into doc.paragraphs of the ORIGINAL document. -1 = very top.
Images are inserted as NEW centered paragraphs; original paragraphs/tables are
never modified. The script verifies text integrity after merging.
"""
import argparse, json, copy
from docx import Document
from docx.shared import Emu, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph


def body_text_signature(doc):
    return [p.text for p in doc.paragraphs]


def new_image_paragraph(anchor_para, img_path, width_emu, before=False):
    """Create a fresh <w:p> adjacent to anchor_para containing only the image."""
    p_el = OxmlElement("w:p")
    if before:
        anchor_para._p.addprevious(p_el)
    else:
        anchor_para._p.addnext(p_el)
    p = Paragraph(p_el, anchor_para._parent)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(6)
    pf.space_after = Pt(6)
    run = p.add_run()
    run.add_picture(img_path, width=Emu(width_emu))
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--docx", required=True)
    ap.add_argument("--placements", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-images", type=int, default=0,
                    help="본문에 넣을 최대 이미지 수(기본 0=무제한, 배치 맵의 슬라이드 전부 삽입). "
                         "값을 주면 앞에서부터 그 개수만 사용")
    a = ap.parse_args()

    with open(a.placements, encoding="utf-8") as f:
        placements = json.load(f)["placements"]

    if a.max_images and len(placements) > a.max_images:
        dropped = len(placements) - a.max_images
        placements = placements[:a.max_images]
        print(f"NOTE: 배치 맵 {len(placements)+dropped}장 중 앞 {a.max_images}장만 사용 "
              f"({dropped}장 제외).")

    doc = Document(a.docx)
    original_sig = body_text_signature(doc)
    n_orig = len(doc.paragraphs)

    sect = doc.sections[0]
    usable = sect.page_width - sect.left_margin - sect.right_margin

    paras = list(doc.paragraphs)  # anchors into the original body
    inserted = 0
    for pl in placements:
        idx = pl["after_para"]
        width = Emu(int(usable))
        if pl.get("width_cm"):
            from docx.shared import Cm
            width = Cm(pl["width_cm"])
        if idx == -1:
            new_image_paragraph(paras[0], pl["image"], int(width), before=True)
        else:
            if not (0 <= idx < n_orig):
                raise SystemExit(f"ERROR: after_para {idx} out of range (0..{n_orig-1})")
            new_image_paragraph(paras[idx], pl["image"], int(width))
        inserted += 1

    doc.save(a.out)

    # ---- verify: original paragraph texts must survive as a subsequence ----
    merged = Document(a.out)
    merged_texts = [p.text for p in merged.paragraphs]
    it = iter(merged_texts)
    missing = [t for t in original_sig if t not in it]  # order-preserving subsequence check
    n_imgs = len(merged.inline_shapes)
    if missing:
        print("VERIFY FAILED: original text lost/reordered:", missing[:3])
        raise SystemExit(1)
    print(f"VERIFY OK - original paragraphs preserved ({n_orig}), "
          f"images inserted: {inserted}, inline images in result: {n_imgs}")


if __name__ == "__main__":
    main()
