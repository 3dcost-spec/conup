# -*- coding: utf-8 -*-
"""PowerPoint COM으로 pptx 슬라이드를 JPG로 렌더링 + 콘택트시트 생성 (soffice 대체)."""
import sys, os, glob
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import win32com.client
from PIL import Image

src = os.path.abspath(sys.argv[1])
outdir = os.path.abspath(sys.argv[2])
os.makedirs(outdir, exist_ok=True)

ppt = win32com.client.Dispatch("PowerPoint.Application")
pres = ppt.Presentations.Open(src, WithWindow=False)
# 슬라이드 원본 비율 유지, 장변 약 1600px
sw, sh = pres.PageSetup.SlideWidth, pres.PageSetup.SlideHeight
scale = 1600.0 / max(sw, sh)
W, H = int(sw * scale), int(sh * scale)
n = pres.Slides.Count
for i in range(1, n + 1):
    dest = os.path.join(outdir, f"slide-{i:02d}.jpg")
    pres.Slides(i).Export(dest, "JPG", W, H)
pres.Close()
ppt.Quit()
print(f"rendered {n} slides -> {outdir}")

# 콘택트시트 (5장씩)
slides = sorted(glob.glob(os.path.join(outdir, "slide-*.jpg")))
thumbs = []
for f in slides:
    im = Image.open(f).convert("RGB"); im.thumbnail((500, 500)); thumbs.append(im)
for s in range((len(thumbs) + 4) // 5):
    batch = thumbs[s*5:(s+1)*5]
    w = max(t.width for t in batch); h = sum(t.height for t in batch) + 10*len(batch)
    sheet = Image.new("RGB", (w, h), "white"); y = 0
    for t in batch:
        sheet.paste(t, (0, y)); y += t.height + 10
    sheet.save(os.path.join(outdir, f"sheet-{s+1}.png"))
    print("sheet:", f"sheet-{s+1}.png", f"({len(batch)} slides)")
