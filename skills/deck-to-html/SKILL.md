---
name: "deck-to-html"
description: "Convert an existing PPTX or PDF deck into a single self-contained interactive HTML presentation (animated SVG charts, verbatim content, no invented data, QA). Triggers: PPT를 HTML로, 덱을 HTML로, pptx to html."
---

# Deck → interactive HTML

Turn a `.pptx` / `.pdf` into **one self-contained `.html` file** that presents better than
the original: charts redrawn natively so they animate, screenshots kept where the
screenshot *is* the evidence, live demos embedded in-slide, and a clean console.

Source: https://github.com/hunkim/deck-to-html (MIT). Everything here was learned building a real investor deck. Follow the order.

## Setup — references/ and assets/ (do this first)

This skill's `references/*.md` (7 files) and `assets/` (style.css, app.js, assets.py, build_skeleton.py, extract_chart.py, qa.js, console.js, shot.js, measure.js, topdf.js, make_pdf.py, blankcheck.py) are not bundled. Fetch them into a fresh, empty directory before step 1:

```bash
mkdir -p ~/ext/deck-to-html && cd ~/ext/deck-to-html && git clone --depth 1 https://github.com/hunkim/deck-to-html repo
```

Skill root = `~/ext/deck-to-html/repo/skills/deck-to-html/`. Copy `assets/` into the working build directory (not run from inside the clone). If git is unavailable, ask the user to attach the files.

Dependencies (install if missing): `pip install markitdown pymupdf pillow img2pdf` (add `--break-system-packages` where needed); `npm i playwright && npx playwright install chromium`; LibreOffice for pptx→pdf.

In the Claude app: work on a copy of the user's upload, publish the finished single HTML as an artifact, and send the .html (and PDF if made) with SendUserFile.

## Non-negotiables

1. **Never fabricate data.** Recover real numbers (`references/04-chart-data-recovery.md`)
   or keep the source image. A plausible-looking invented curve is a serious failure, not a shortcut.
2. **Content is verbatim** unless the user says otherwise. Fix typos and awkward
   phrasing; flag anything factually inconsistent rather than silently "improving" it.
3. **One HTML file.** All CSS, JS, fonts and images inlined. It must work with the
   network off — you cannot debug a missing CDN from a stage.
4. **QA is not optional.** Every slide screenshotted, 0 console errors, 0 overflow.
   `references/06-qa-and-export.md`.
5. **Load the `slide-design` (or `frontend-slides`) skill too** if available — it governs *what* goes on a
   slide. This skill governs *how* it is built.

## Workflow

### 1 — Read the source before building anything

```bash
markitdown deck.pptx > dump.md                    # text, per slide
soffice --headless --convert-to pdf deck.pptx     # LibreOffice
pdftoppm -jpeg -r 100 deck.pdf slide              # visual reference for every page
python3 -c "import zipfile;zipfile.ZipFile('deck.pptx').extractall('unpacked')"
```

Look at every rendered page. Then classify each slide:

| Source slide is… | Rebuild as |
|---|---|
| Text, tables, bullet lists | Native HTML |
| A chart drawn with PPT shapes | Native SVG — recover the data from the shapes |
| A chart pasted as an image | Native SVG — recover the data from pixels |
| A screenshot that *is* the evidence (leaderboard, news card, product UI) | Keep the image + animated SVG overlay |
| A URL / demo | Native slide + live `<iframe>` demo overlay |

Full extraction recipes, hidden-slide detection and image↔slide mapping:
`references/01-extract-source.md`.

### 2 — Build the generator, not the HTML

Never hand-write a 5000-line HTML file. Write a Python generator:

```
src/build.py      slide definitions -> emits the single .html
src/style.css     design system + components
src/app.js        runtime (nav, demos, tooltips, count-up)
src/charts.py     native SVG chart builders
src/assets.py     image -> base64 WebP data URI
```

`build.py` inlines `style.css` and `app.js` and replaces `/*__DEMOS__*/` and
`/*__TITLES__*/` placeholders. Copy `assets/` from this skill as the starting point —
they are the proven versions, not sketches. `references/02-architecture.md`.

### 3 — Commit to one design system

Fixed **1280×720** stage, `transform: scale()` to fit any viewport. One background tone
for the whole deck. Every content slide is:

```
kicker  ·  optional numbered badge + h1  ·  one-line sub  ·  .body
```

Same paddings, same type scale, one accent colour. If the deck has a numbered agenda
slide ("Five Advantages"), the badges on the detail slides **must** match that list — and
must stay in deck order. Reordering slides means renumbering both.

### 4 — Animate as sequencing, not decoration

`[data-anim]` + inline `transition-delay`, gated on `.is-active`. The entrance order is
the order you speak in. Slide-to-slide transitions stay quiet — a fast fade and a 1%
nudge, never 3D. `references/03-animation.md`.

### 5 — QA, every time

```bash
node qa.js        # per-slide overflow + pageerrors  (ACTIVE slide only — see gotchas)
node console.js   # full console + requestfailed sweep
node shot.js      # screenshot every slide, then LOOK at them
```

### 6 — Export

`node topdf.js && python3 make_pdf.py` → 16:9 PDF with animations settled.
`references/06-qa-and-export.md`.

## The gotchas that will cost you hours

Read `references/07-gotchas.md` before writing CSS. The five that bite hardest:

- **Two `style` attributes on one element** — the second is silently dropped, so your
  `transition-delay` vanishes and sequencing breaks. Merge them.
- **`preserveAspectRatio="none"` stretches text.** Measure the rendered container and
  match the viewBox aspect, or use `meet`.
- **`flex:1` inside a non-flex parent collapses to zero height** — the chart renders blank.
- **Overflow checks give false positives on inactive slides** — entrance transforms inflate
  `scrollHeight`. Only measure `.slide.is-active`.
- **Percentage `max-height` does not resolve** against an auto-height parent. Constrain by
  width and let height follow.

## Reference index

| File | Covers |
|---|---|
| `references/01-extract-source.md` | pptx/pdf extraction, hidden slides, media mapping, PPT-shape chart recovery |
| `references/02-architecture.md` | generator layout, stage/scaling, slide skeleton, asset pipeline |
| `references/03-animation.md` | `[data-anim]`, SVG draw/grow, `offset-path`, count-up, sequencing rules |
| `references/04-chart-data-recovery.md` | pixel-extracting real data from a chart image, with calibration + validation |
| `references/05-image-overlays.md` | registering an animated SVG onto a screenshot |
| `references/06-qa-and-export.md` | Playwright QA scripts, console hygiene, PDF export |
| `references/07-gotchas.md` | every trap hit in production, with the fix |

`assets/` ships working `style.css`, `app.js`, `assets.py`, and all QA/export scripts.