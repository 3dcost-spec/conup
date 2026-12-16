#!/usr/bin/env python3
"""Convert the merged blog docx to a single self-contained HTML file for
pasting into Naver Blog / Cafe (스마트에디터 ONE).

v2 — typography-faithful: reads the ACTUAL run formatting from the docx
(font size, bold, color, alignment) and reproduces the visual hierarchy in
HTML. The docx's own sizes drive the output: a 24pt title becomes a large
h1, 15pt section titles become h2, small gray kickers stay small and gray.

Images are embedded as base64 data URIs (fully standalone file).
All styling is INLINE per element — web editors keep inline styles on paste
but drop classes/stylesheets.

Usage: python3 export_html.py --docx merged.docx --out blog.html [--title "제목"]
"""
import argparse, base64, html as htmlmod, io
from docx import Document
from docx.oxml.ns import qn
from PIL import Image

SCALE = 1.7          # pt -> px (10.5pt body -> ~18px web body)
DEFAULT_PT = 10.5    # fallback when no explicit size found
MAX_IMG_W = 1300     # px — Naver 본문 폭(약 860px)의 1.5배면 레티나에도 충분

# 네이버 스마트에디터 붙여넣기 한도가 5MB이므로 전체 HTML을 그 아래로 맞춘다.
# 이미지별 raw 바이트 예산을 정해 두고, 품질을 낮춰가며 예산에 맞춘다.
IMG_BUDGET = None  # set in main() from --max-mb and image count


def compress_blob(blob, budget):
    """Downscale + JPEG-recompress an image blob to fit within budget bytes."""
    im = Image.open(io.BytesIO(blob))
    if im.mode in ("RGBA", "P", "LA"):
        im = im.convert("RGB")
    if im.width > MAX_IMG_W:
        im = im.resize((MAX_IMG_W, round(im.height * MAX_IMG_W / im.width)),
                       Image.LANCZOS)
    for q in (85, 80, 75, 70, 65, 60, 55, 50):
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=q, optimize=True)
        if buf.tell() <= budget:
            return buf.getvalue()
    return buf.getvalue()  # smallest attempt

BODY_STYLE = ("font-family:'Pretendard','Apple SD Gothic Neo','Malgun Gothic',sans-serif;"
              "max-width:860px;margin:0 auto;padding:24px;color:#1a1a1a;")


def eff_size_pt(p, doc_default):
    sizes = [r.font.size.pt for r in p.runs if r.font.size]
    if sizes:
        return max(sizes)
    if p.style is not None and p.style.font.size:
        return p.style.font.size.pt
    return doc_default


def para_color(p):
    for r in p.runs:
        if r.text.strip() and r.font.color and r.font.color.rgb:
            return str(r.font.color.rgb)
    return None


def para_bold(p):
    runs = [r for r in p.runs if r.text.strip()]
    return bool(runs) and all(r.font.bold for r in runs)


def align_css(p):
    a = p.alignment
    if a is None:
        return ""
    name = str(a)
    if "CENTER" in name: return "text-align:center;"
    if "RIGHT" in name: return "text-align:right;"
    if "JUSTIFY" in name: return "text-align:justify;"
    return ""


# naver mode state
NAVER_DIR = None      # when set, write image files + emit placeholder markers
IMG_COUNTER = [0]


def images_in_para(p, part):
    """Return list of HTML fragments for pictures embedded in this paragraph.

    Default: base64 data URIs (self-contained file, works in Tistory/WordPress
    HTML mode). Naver mode (NAVER_DIR set): SmartEditor ONE STRIPS data-URI
    images on paste, so instead write each image to a numbered file and emit a
    visible placeholder marker the user replaces via 사진 업로드."""
    frags = []
    for blip in p._p.iter(qn('a:blip')):
        rid = blip.get(qn('r:embed'))
        if not rid:
            continue
        image_part = part.related_parts[rid]
        if NAVER_DIR:
            import os
            IMG_COUNTER[0] += 1
            n = IMG_COUNTER[0]
            fname = f"사진{n:02d}.jpg"
            with open(os.path.join(NAVER_DIR, fname), "wb") as fo:
                fo.write(image_part.blob)
            frags.append(
                f'<p style="background:#f4f4f4;border:2px dashed #b5b5b5;'
                f'padding:16px;text-align:center;color:#8a8a8a;font-size:15px;'
                f'font-weight:700;margin:18px 0;">'
                f'▼ 여기에 [{fname}] 업로드 ▼</p>')
        else:
            blob = compress_blob(image_part.blob, IMG_BUDGET)
            b64 = base64.b64encode(blob).decode()
            frags.append(
                f'<p style="text-align:center;margin:18px 0;">'
                f'<img src="data:image/jpeg;base64,{b64}" '
                f'style="max-width:100%;height:auto;"></p>')
    return frags


def runs_html(p, base_bold):
    out = []
    for r in p.runs:
        if not r.text:
            continue
        t = htmlmod.escape(r.text)
        if r.font.bold and not base_bold:
            t = f"<strong>{t}</strong>"
        out.append(t)
    return "".join(out) or htmlmod.escape(p.text)


def para_html(p, doc, doc_default):
    imgs = images_in_para(p, doc.part)
    if imgs:
        return "".join(imgs)

    text = p.text.strip()
    if not text:
        return ""  # blank spacer paragraphs -> rely on margins

    pt = eff_size_pt(p, doc_default)
    px = max(12, round(pt * SCALE))
    bold = para_bold(p)
    color = para_color(p) or "1a1a1a"
    al = align_css(p)

    if pt >= 20:  # document title
        style = (f"font-size:{px}px;font-weight:800;line-height:1.3;"
                 f"color:#{color};margin:10px 0 14px 0;{al}")
        return f'<h1 style="{style}">{runs_html(p, True)}</h1>'
    if pt >= 14:  # section titles
        style = (f"font-size:{px}px;font-weight:700;line-height:1.4;"
                 f"color:#{color};margin:34px 0 12px 0;{al}")
        return f'<h2 style="{style}">{runs_html(p, True)}</h2>'
    if pt >= 12 and bold:  # pull-quote / sub-heading lines
        style = (f"font-size:{px}px;font-weight:700;line-height:1.5;"
                 f"color:#{color};margin:22px 0 10px 0;{al}")
        return f'<h3 style="{style}">{runs_html(p, True)}</h3>'
    if pt < 9.5:  # kickers (BASELINE...), ※ notes, footnotes
        weight = "700" if bold else "400"
        ls = "letter-spacing:2px;" if text.isascii() and bold else ""
        style = (f"font-size:{px}px;font-weight:{weight};color:#{color};"
                 f"line-height:1.6;margin:26px 0 4px 0;{ls}{al}")
        return f'<p style="{style}">{runs_html(p, bold)}</p>'
    # body
    weight = "font-weight:700;" if bold else ""
    style = (f"font-size:{px}px;line-height:1.85;color:#{color};"
             f"margin:0 0 24px 0;{weight}{al}")
    return f'<p style="{style}">{runs_html(p, bold)}</p>'


def table_html(tbl, doc_default):
    # 1행 1열 표 = 강조 인용구(콜아웃 박스). 데이터 표가 아니므로 크고 굵게 렌더.
    if len(tbl.rows) == 1 and len(tbl.rows[0].cells) == 1:
        text = "<br>".join(
            htmlmod.escape(p.text.strip())
            for p in tbl.rows[0].cells[0].paragraphs if p.text.strip())
        return (f'<p style="background:#f4f4f4;border-left:4px solid #333333;'
                f'padding:18px 22px;margin:22px 0;font-size:19px;font-weight:700;'
                f'line-height:1.6;color:#1a1a1a;text-align:center;">{text}</p>')

    rows = []
    for ri, row in enumerate(tbl.rows):
        cells = []
        for cell in row.cells:
            texts = []
            for p in cell.paragraphs:
                if p.text.strip():
                    texts.append(htmlmod.escape(p.text.strip()))
            content = "<br>".join(texts)
            # detect shading (header cells usually shaded)
            shd = cell._tc.find(qn('w:tcPr') + '/' + qn('w:shd'))
            header = ri == 0
            base = ("border:1px solid #cccccc;padding:10px 13px;font-size:16px;"
                    "line-height:1.6;vertical-align:top;")
            if header:
                cells.append(f'<td style="{base}background:#f2f2f2;font-weight:700;">{content}</td>')
            else:
                cells.append(f'<td style="{base}">{content}</td>')
        rows.append("<tr>" + "".join(cells) + "</tr>")
    return ('<table style="border-collapse:collapse;width:100%;margin:16px 0;">'
            + "".join(rows) + "</table>")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--docx", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="")
    ap.add_argument("--max-mb", type=float, default=4.5,
                    help="붙여넣기 한도(5MB) 아래로 맞출 목표 크기")
    ap.add_argument("--naver-images-dir", default=None,
                    help="설정 시 네이버 모드: 이미지를 이 폴더에 사진NN.jpg로 저장하고 "
                         "본문에는 업로드 자리표시 마커를 넣는다")
    a = ap.parse_args()

    if a.naver_images_dir:
        import os
        os.makedirs(a.naver_images_dir, exist_ok=True)
        global NAVER_DIR
        NAVER_DIR = a.naver_images_dir

    doc = Document(a.docx)
    # count embedded pictures to split the size budget
    n_pics = sum(1 for _ in doc.element.body.iter(qn('a:blip'))) or 1
    global IMG_BUDGET
    # base64 overhead = 4/3, 텍스트/마크업 몫으로 ~0.3MB 남김
    IMG_BUDGET = int((a.max_mb * 1024 * 1024 - 300_000) * 3 / 4 / n_pics)
    doc_default = DEFAULT_PT
    try:
        normal = doc.styles['Normal']
        if normal.font.size:
            doc_default = normal.font.size.pt
    except KeyError:
        pass

    # walk body in document order
    from docx.text.paragraph import Paragraph
    from docx.table import Table
    parts = []
    for child in doc.element.body.iterchildren():
        if child.tag == qn('w:p'):
            parts.append(para_html(Paragraph(child, doc), doc, doc_default))
        elif child.tag == qn('w:tbl'):
            parts.append(table_html(Table(child, doc), doc_default))

    body = "\n".join(x for x in parts if x)
    out = f"""<!DOCTYPE html>
<html lang="ko">
<head><meta charset="utf-8"><title>{htmlmod.escape(a.title)}</title></head>
<body style="{BODY_STYLE}">
{body}
<!-- 사용법: 크롬으로 열고 Ctrl+A(전체선택) -> Ctrl+C(복사) ->
     네이버 블로그/카페 스마트에디터에 Ctrl+V(붙여넣기) -->
</body>
</html>"""
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(out)
    n_img = body.count("<img ")
    n_h = body.count("<h1") + body.count("<h2") + body.count("<h3")
    print(f"HTML written: {a.out} (images: {n_img}, headings: {n_h})")


if __name__ == "__main__":
    main()
