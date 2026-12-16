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

## 단계별 검증 기준

공통규칙 [rules/skill-standard.md](../../rules/skill-standard.md) 규칙 1. 검증을 통과하지 못하면 다음 단계로 넘어가지 않는다.

| 단계 | 검증 (통과해야 다음 단계) |
|---|---|
| 0 Setup | `references/` 7개와 `assets/` 스크립트가 작업 폴더에 있음 |
| 1 원본 읽기 | 모든 쪽을 렌더해 봄. 슬라이드마다 재구성 방식 분류(미분류 0장) |
| 2 생성기 | HTML을 손으로 쓰지 않고 `build.py`가 단일 .html을 만듦 |
| 3 디자인 시스템 | 1280×720 고정 무대. 번호 배지가 안건 슬라이드 순서와 일치 |
| 4 애니메이션 | 한 요소에 `style` 속성 2개 0건 |
| 5 QA | 모든 슬라이드 캡처를 봄. 콘솔 오류 0, 넘침 0, 실패한 요청 0 |
| 6 내보내기 | 네트워크 없이 열림. 만든 PDF가 16:9 |

## 실패-대응 표

| 증상 | 원인 | 대응 | 해결 안 되면 |
|---|---|---|---|
| 차트 수치를 복원할 수 없음 | 도형·픽셀 데이터 부족 | 원본 이미지를 그대로 둠(`04-chart-data-recovery.md`) | 수치를 지어내지 않고 해당 슬라이드를 보고 |
| 원문 내용이 사실과 안 맞아 보임 | 원본 오류 가능성 | 조용히 고치지 않고 표시 | 사용자에게 확인 요청 |
| 차트가 빈칸으로 나옴 | flex가 아닌 부모 안의 `flex:1` | 부모를 flex로 바꾸거나 크기 지정 | `07-gotchas.md` 대조 후 보고 |
| 비활성 슬라이드에서 넘침 오검출 | 진입 transform이 `scrollHeight`를 키움 | `.slide.is-active`만 측정 | 실제 넘침 여부를 캡처로 확인해 보고 |
| 오프라인에서 깨짐 | CDN·외부 글꼴 참조 남음 | 모든 CSS·JS·글꼴·이미지 인라인 | 남은 외부 참조 목록을 보고하고 중단 |
| 참조 파일을 받을 수 없음 | git 사용 불가 | 사용자에게 파일 첨부 요청 | 받기 전에는 1단계로 넘어가지 않음 |

## 완료 보고

단계별 검증 결과(통과/실패/생략과 이유)와 QA 수치(콘솔 오류·넘침·슬라이드 수)를 보고한다.
