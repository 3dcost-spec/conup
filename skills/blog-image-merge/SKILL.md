---
name: "blog-image-merge"
description: "매주 만드는 AI 블로그의 \"워드 원문(.docx) + NotebookLM 이미지 슬라이드(.pptx)\"를 받아, 원문 텍스트를 한 글자도 고치지 않고 슬라이드를 내용에 맞는 위치에 삽입한 블로그 완성본(.docx/.html)과 대표 이미지를 만들고, 이어서 발행 앱이 바로 먹는 발행 산출물(네이버 manifest.json+네이버자동_이미지/, Wix wix_build/, SNS 4채널 sns_copy.json+sns_build/+social_publish.json)까지 항상 함께 생성하는 스킬. 발행 결과가 원문 docx와 같은 문단 구분·줄 간격·제목 위계로 나오도록 강제한다. Use when: \"블로그 합쳐줘\", \"블로그 완성본\", \"워드랑 PPT 합쳐\", \"이미지 배치해줘\", \"NotebookLM 슬라이드 병합\", \"주간 블로그 병합\", \"블로그 발행 준비\", \"manifest 만들어\", \"블로그 스킬\", \"SNS 올려줘\", \"카드뉴스\", \"캐러셀\", \"제목이 안 들어가\", \"발행 셀렉터 오류\", \"글자 크기가 이상해\", \"띄어쓰기가 없어\", \"문단이 붙어서 나와\", \"줄이 안 띄워져\", \"부제목이 안 잡혀\", \"원문이랑 다르게 나와\". 원문 자체를 새로 쓰는 것은 deep-research-blog 스킬."
---

# blog-image-merge — 원문+슬라이드 병합 → 블로그·SNS 발행 준비 완료

주간 블로그 자동화의 **1~3단계를 한 번에** 끝낸다:
- **1단계 병합**: 워드 원문 + NotebookLM 슬라이드 → 완성본 docx/html + 대표 이미지
- **2단계 블로그 어댑터**: 완성본 → 발행 앱 입력(네이버 `manifest.json`+`네이버자동_이미지/`, Wix `wix_build/`)
- **3단계 SNS 어댑터**: 완성본 → 채널별 문안(`sns_copy.json`) + 채널 규격 이미지(`sns_build/`) + 발행 번들(`social_publish.json`)

이걸 돌리고 나면 `00_AI파이선/_블로그발행/` 앱(CMX런처 "블로그 발행" 타일)에서 **폴더만
지정하고 발행 버튼**을 누르면 된다.

## ★ 절대 규칙 0 — 발행 산출물은 필수다 (물어보지 말 것)
블로그·SNS 산출물은 선택이 아니라 기본 결과물이다. "어디까지 만들까요"를 묻지 말고
**§10까지 항상 끝까지 실행**한다. (명시적으로 "SNS 빼줘"라고 한 경우에만 생략.)

최종 산출물 10개가 글 폴더에 다 있어야 완료다:
`_블로그완성본.docx` / `_블로그완성본.html` / `_네이버붙여넣기용.html`+`블로그이미지/` /
`_대표이미지.jpg` / `manifest.json`+`네이버자동_이미지/` / `placements.json` /
`wix_build/`(ricos_template.json·images_needed.json·tables/) / `sns_copy.json` /
`sns_build/facebook|instagram|threads|x/` / `social_publish.json`

## ★ 절대 규칙 1 — 원문 무수정
원문 docx의 문단·표·서식은 절대 고치지 않는다. 하는 일은 "이미지 문단을 새로 끼워
넣는 것"뿐. merge_blog.py가 XML 레벨에서 새 `<w:p>`만 추가하고, 병합 후 원문 텍스트가
그대로 보존됐는지 자동 검증한다(`VERIFY OK` 아니면 실패).

## ★ 절대 규칙 2 — 발행 결과는 원문 docx와 "같은 모양"이어야 한다
합격 기준은 manifest가 만들어졌다가 아니라 **발행된 글이 원문 docx를 나란히 놓고 봤을 때
같아 보이는가**다. 세 가지를 반드시 맞춘다:

1. **문단 구분** — 원문의 빈 문단(줄 띄움)이 발행 글에도 그대로 있어야 한다.
2. **제목 위계** — 부제목 / 강조 인용문 / 「N. 소제목」이 서로 다른 크기로 보여야 한다.
3. **간격** — 굵은 줄(소제목·인용문) 위에는 빈 줄 한 칸.

이걸 깨는 원인은 거의 전부 §8-2다. **manifest를 만든 뒤 반드시 §8-2를 실행하고,
§9에서 원문 docx와 manifest 프리뷰를 나란히 대조**한다.

## ★ 절대 규칙 3 — SNS 문안은 원문에서만 나온다
원문에 있는 사실·수치·표현만 재배열한다. 조회수를 위해 없는 숫자·사례를 만들지 않는다.
훅도 원문 문장 중 가장 강한 것을 고르는 것이지 새로 짓는 것이 아니다.

## 경로 상수
```
SKILL_DIR   = 이 SKILL.md 폴더
APP_SCRIPTS = <Dropbox>\★★★CMX협업네트워크방★★★\00_AI파이선\_블로그발행\scripts
```
`naver_build_manifest.py`(스키마 어댑터), `wix_publish.py`(Wix 빌더), `sns_build.py`(SNS 빌더),
`naver_playwright.py`(네이버·카페·티스토리·브런치 발행기)를 호출한다 — 발행 앱과 한 소스 유지.
**코웍에서는 `_블로그발행` 폴더를 `request_cowork_directory`로 먼저 마운트한다.**

## Preflight
```bash
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
python -c "import docx, pptx, PIL, fitz; print('deps ok')"
```

## 워크플로우

### 0) 입력 확보
글 폴더에서 원문 `.docx`와 슬라이드 `.pptx`를 찾는다. 이전 산출물이 있으면 접미사 없는
원문 docx를 쓴다.

### 1) 슬라이드 이미지 확보
NotebookLM pptx는 슬라이드마다 통짜 이미지 1장이 박혀 있다. 렌더가 아니라 **blob 추출**:
```python
from pptx import Presentation
for i, s in enumerate(Presentation(pptx).slides, 1):
    for sh in s.shapes:
        if sh.shape_type == 13:   # PICTURE
            open(f"slides/s{i:02d}.{sh.image.ext}", "wb").write(sh.image.blob)
```
폭 1600px·JPEG q90으로 다운스케일해 `jpg/sNN.jpg`를 만든다.

### 2) 슬라이드 내용 파악 (직접 볼 것)
4장씩 묶은 콘택트시트를 만들어 **Read로 직접 보고** 각 장의 주제를 파악한다(통짜
이미지라 텍스트 추출 불가). §10 캐러셀 순서 결정에도 그대로 쓴다.

### 3) 원문 구조 파악 — 빈 문단까지 센다
```bash
python - <<'PY'
from docx import Document
d = Document(r"<원문.docx>")
for i,p in enumerate(d.paragraphs):
    sz=next((r.font.size.pt for r in p.runs if r.font.size), None)
    print(f"[{i}] ({sz}pt) {p.text.strip()[:90]}")
PY
```
빈 문단도 인덱스를 차지한다 — 배치 앵커로 쓰기 좋다. 표가 어느 문단 뒤에 오는지는
`doc.element.body.iterchildren()`로 `w:p`/`w:tbl` 순서를 세어 확인한다.
**폰트 pt가 곧 위계다**: 본문 10.5(기본, 지정 없음) / 인용 11 / 소제목 13 / 캡션 8.

### 4) 배치 맵 작성
슬라이드를 **전부** 넣는다. 표지는 `after_para:-1` + 대표 이미지. 표가 있는 절은
소제목 문단 인덱스에 붙여 **소제목 → 슬라이드 → 표** 순서를 만든다. 표가 없는
슬라이드는 그 내용을 설명하는 문단 블록이 끝나는 지점(인용문 앞뒤)에 둔다.
슬라이드 순서가 본문 순서와 다를 수 있으니 **번호가 아니라 내용으로** 매칭한다.

> `after_para` 오름차순으로 정렬(표지 -1 맨 앞). **같은 앵커에 2장 금지**(addnext라
> 순서가 뒤집힌다). 대응 슬라이드 없는 도표는 비워 두고 사용자에게 보고한다.

```json
{"placements": [
  {"image": "jpg/s01.jpg", "after_para": -1,  "note": "표지"},
  {"image": "jpg/s03.jpg", "after_para": 41,  "note": "2.사건개요 → 표"},
  {"image": "jpg/s10.jpg", "after_para": 140, "note": "클로징"}
]}
```

### 5) 병합
```bash
python "SKILL_DIR/scripts/merge_blog.py" --docx "<원문.docx>" \
  --placements "<map.json>" --out "<글폴더>/<원문명>_블로그완성본.docx"
```
`VERIFY OK — original paragraphs preserved (N), images inserted: M` 확인.

### 6) HTML 2종
```bash
python "SKILL_DIR/scripts/export_html.py" --docx "<완성본.docx>" \
  --out "<글폴더>/<원문명>_블로그완성본.html" --title "<제목>"
python "SKILL_DIR/scripts/export_html.py" --docx "<완성본.docx>" \
  --out "<글폴더>/<원문명>_네이버붙여넣기용.html" --title "<제목>" \
  --naver-images-dir "<글폴더>/블로그이미지"
```

### 7) 대표 이미지
표지 슬라이드를 `<글폴더>/<원문명>_대표이미지.jpg`로 복사.

### 8) ★ 블로그 발행 산출물
```bash
python "SKILL_DIR/scripts/finalize_publish.py" \
  --original "<원문.docx>" --merged "<완성본.docx>" --map "<map.json>" \
  --folder "<글폴더>" [--app-scripts "<APP_SCRIPTS>"]
```
(코웍에서는 finalize_publish가 subprocess를 띄워 §8-4 셔틀이 안 먹는다 —
`naver_build_manifest.py`·`wix_publish.py`를 셔틀로 각각 돌리고 placements.json은 직접 만든다.)

#### 8-1) 제목 확인 (자동 병합됨 — 눈으로만 검증)
CMX 표지는 제목이 2~3줄로 쪼개져 있다. `naver_build_manifest.py`가 표지 구간의 연속된
제목급(20pt↑) 문단을 한 제목으로 합친다. Claude가 할 일은 **확인**이다:
manifest의 `title`이 표지 문구와 글자 그대로 같은지, 제목 조각이 `blocks` 첫머리에
남지 않았는지. `⚠ 표지에서 제목을 못 찾아…` 로그가 뜨면 반드시 손으로 고친다.
title은 6개 채널이 전부 그대로 쓰므로 **여기서 틀리면 전 채널이 같이 틀린다.**

#### 8-2) ★★ 원문 모양 복원 3종 세트 — 건너뛰면 반드시 사고 난다
manifest 텍스트 블록은 `{"text","bold","px"}`뿐이고 발행기가 이 둘로 **크기와 간격을
동시에** 추론한다. 그래서 아래 셋을 세트로 처리한다.

**(a) 빈 문단 보존 — 문단이 다 붙어 나오는 사고의 원인**
`naver_build_manifest.py`가 `if not text: continue`로 빈 문단을 버리면 원문의 줄 띄움이
전부 사라져 본문이 한 덩어리로 발행된다. 빈 문단은 **빈 텍스트 블록으로 보존**해야 한다:
```python
if not text:
    # 글 맨 앞·이미지 직후·연속 빈 문단은 한 칸으로 접는다
    if blocks and blocks[-1].get("type") == "text" and blocks[-1].get("text","").strip():
        blocks.append({"type":"text","text":"","bold":False,
                       "px":max(12, round(default_pt*SCALE))})
    continue
```

**(b) 강조 인용문 px 17 — 본문이 전부 소제목처럼 커지는 사고의 원인**
`px = round(pt × SCALE 1.7)`이라 11pt 인용문이 **19px**가 되는데, 네이버 소제목 판정이
`bold and px >= HEADING_MIN_PX(18)`이라 24px로 나간다. manifest 생성 직후 후처리한다:
```python
# type=="text" and bold and 18 <= px < 22  →  px = 17
```
목표 분포는 **본문 18/False · 인용 17/True · 소제목 22/True · 캡션 14/False**.

**(c) 부제목 지정**
표지 이미지 바로 뒤 첫 텍스트 블록(부제목)은 `bold=True, px=17`로 잡는다. 원문 docx에서
제목 아래 구분선과 함께 시각적으로 분리돼 있는데 manifest는 그걸 표현 못 하므로,
본문 크기 + 굵기로 위계를 살린다.

**(d) 빈 줄 기준은 `is_heading`이 아니라 `bold`, 그리고 앞이 빈 줄이면 넣지 않는다**
발행기가 굵은 줄 앞에 자동으로 넣는 빈 줄은 **(a)와 겹치면 두 칸이 된다.** 4개 경로
전부 아래 형태여야 한다:
```python
prev_blank = 직전 블록이 빈 텍스트 블록인가
if bold and not prev_blank:
    Enter 한 번   # 소제목·강조 인용문 공통. is_heading 아님
```
티스토리(`run_tistory`)는 원래 `bold` 기준이었다 — **티스토리를 기준으로 나머지를 맞춘다.**
고친 뒤 `grep`으로 블로그·카페·티스토리·브런치 4경로가 같은 기준인지 확인한다.

> 크기(24/16)와 간격(빈 줄)을 **한 조건에 묶지 말 것.** 2026-08-04에 인용문 크기를
> 고치려고 px를 내렸다가 인용문 앞 빈 줄이 통째로 날아가 본문이 한 덩어리로 발행됐다.

#### 8-3) 경로 절대화 점검
`wix_build/images_needed.json`·`ricos_template.json`에 상대경로가 남으면 발행기가 cwd에
따라 실패한다. 전부 절대경로인지 확인하고 아니면 글 폴더 기준으로 치환한다.

#### 8-4) 리눅스(코웍) 샌드박스에서 돌릴 때
표 PNG 렌더용 Playwright(Chromium)가 코웍에서 SIGSEGV로 죽는다. **앱 스크립트를 고치지
말고**, WeasyPrint(HTML→PDF)+PyMuPDF(PDF→PNG)로 렌더하는 가짜 `sync_playwright`를
`sys.modules`에 주입하는 셔틀을 스크래치패드에 만든다(`pip install weasyprint PyMuPDF`).
흉내 낼 최소 API: `sync_playwright() → pw.chromium.launch() → browser.new_page(...)
→ page.set_content(html) → page.query_selector("body").screenshot(path=)`.
`@page { size: 1400px 4000px; margin: 0 }`을 주입해야 표가 안 잘린다(흰 여백은 앱이 트림).
렌더 캐시는 **`/tmp`에 둘 것** — 마운트 폴더는 `os.remove`가 막힌다. 코웍 bash는 호출당
45초 제한이라 캐시를 두고 같은 명령을 2~3회 반복하면 완주한다. 앱 스크립트를 import로
실행할 땐 `spec_from_file_location("__main__", ...)`으로 모듈명을 `__main__`으로 준다.
윈도우 실물 PC에서는 셔틀 없이 원래 경로가 돈다.

### 9) ★ 블로그 검증 — 원문과 나란히 대조
- **manifest 프리뷰를 텍스트로 찍어 원문 docx와 눈으로 대조한다**(빈 줄은 빈 줄로,
  소제목은 `■`, 인용문은 `▸`로 표시해서 출력). 문단 묶음이 원문과 같아야 한다.
- 자동 점검 3종: `연속 빈 줄 0` / `굵은 블록인데 앞에 빈 줄도 없고 자동 Enter도 없는 것 0` /
  `px 분포가 18·17·22·14 4단`.
- **소제목 목록(`bold and px>=18`)을 찍어 1~N번이 하나도 안 빠졌는지 센다.**
- 완성본 docx → PDF(soffice) → 전 페이지 콘택트시트를 **Read로 직접 보고** 슬라이드가
  맞는 소제목/도표 아래 앉았는지 확인한다. (soffice는 마운트 폴더에 못 쓴다 — `/tmp`로 복사.)
- manifest의 모든 image 경로와 `wix_build/images_needed.json` 경로 실존 확인(누락 0).
- 발행 중 셀렉터 오류가 나면 글 폴더 `_진단/`에 화면 PNG·HTML이 저장된다. 홈 폴더 사본은
  코웍이 못 읽으니 항상 `_진단/`을 Read로 열어 실제 DOM을 보고 셀렉터를 확정한다(추측 금지).
  `fontsize_menu_debug.html`에 `...-fs16/24/30-button`이 다 있으면 크기 지정은 정상이다
  → 원인은 셀렉터가 아니라 §8-2다.

---

## 10) ★ SNS 4채널 산출물 — 건너뛰지 말 것

| 채널 | 이미지 | 문안 | 링크 | 해시태그 |
|---|---|---|---|---|
| **Facebook** | 표지 1장 `1200×630` | 훅 1문장 + 3~4문단, **첫 125자에 결론** | 캡션 맨 끝(자동) | 0~2개 |
| **Instagram** | **캐러셀 ≤10장** `1080×1350` | 2,200자 한도, 첫 125자가 승부 | **캡션 링크 클릭 불가** → 프로필 링크 CTA | 5~10개 |
| **Threads** | 첫 포스트만 1장 `1080×1080` | **연속 스레드 3~5개**, 포스트당 500자 | **마지막 포스트**(자동) | 1~2개 |
| **X** | 1장 `1200×675` | 가중 280자 — **한글 1자=2**, 실질 110자 + 링크 | 본문 인라인(t.co 23자) | 1~2개 |

### 10-1) 카피라이팅 규칙
**공통** — 이모지 금지. 말머리는 `▸`만. 원문 인용은 원문 문체(평서체 "~다") 그대로,
도입·CTA만 경어체. 제목을 첫 줄에 복붙하지 말고 **원문에서 가장 강한 한 문장**을 훅으로.
고정 태그 `#CMX #건설DX` + 글별 태그.

**Facebook** — 사진 게시물 + 캡션 끝 링크. '더 보기'로 접히기 전 첫 125자에 왜 읽어야
하는지가 다 들어가야 한다. 링크는 절대 본문 중간에 넣지 않는다.

**Instagram** — 캐러셀이 본체. 순서는 **① 표지(훅) → ② 문제 정의 → ③~⑧ 도표·근거 →
⑨ 결론 → ⑩ CTA**. 캡션은 훅 2~3문장 + `▸ 전문(全文)은 프로필 링크에서 읽을 수 있습니다.`
+ 해시태그. URL은 캡션에 넣지 않는다.

> **캐러셀 소스는 manifest 그대로가 아니다.** `sns_build.py`는 manifest image 블록을
> 문서 등장순 앞 10장으로 자르는데 거기 `표NN.png`가 섞여 있어 **결론·클로징이 잘려나간다.**
> → 슬라이드(`사진NN.jpg`)만 남긴 임시 manifest를 `/tmp`에 만들어(절대경로) 그걸로 빌드한다.
> 마지막 두 장이 **결론 → CTA**로 끝나야 한다. `sns_build.py`는 `social_publish.json`을
> `--out-dir`이 아니라 **manifest 폴더**에 쓰므로 결과 json을 글 폴더로 복사한다.
> `--out-dir`은 채널 폴더의 부모이므로 `<글폴더>/sns_build`까지 붙여 넘긴다.

**Threads** — 링크가 클릭되는 채널이므로 연속 스레드로 끌고 간다.
`1번=훅` → `2~4번=핵심 논지 각 1개` → `마지막=링크(자동)`. 포스트당 2~4문장이 가장 잘 읽힌다.

**X** — 한글 1자가 2로 계산된다. 링크(23자)와 태그를 빼면 본문은 한글 110자 안팎.

### 10-2) `sns_copy.json` (Claude가 직접 쓴다 — 없으면 4채널이 똑같아진다)
```json
{
  "title": "…",
  "facebook": {"text": "훅 1문장\n\n2~3문단…\n\n마무리"},
  "instagram": {"text": "훅 2~3문장",
                "cta": "▸ 전문(全文)은 프로필 링크에서 읽을 수 있습니다.",
                "hashtags": ["#CMX", "#건설DX", "…"]},
  "threads": {"posts": [{"text":"1번 훅"},{"text":"2번"},{"text":"3번"},{"text":"마무리"}]},
  "x": {"text": "한 문장 훅"}
}
```

### 10-3) 빌드
```bash
python "APP_SCRIPTS/sns_build.py" --manifest "<슬라이드만 남긴 manifest>" \
  --copy "<글폴더>/sns_copy.json" --out-dir "<글폴더>/sns_build" \
  [--ig-max 10] [--threads-img 1] [--blur-bg]
```
슬라이드는 16:9 통짜라 **크롭하면 글자가 잘린다** — 빌더는 단색 레터박스에 얹는다
(사진 위주일 때만 `--blur-bg`). 글자수 초과는 경고만 하고 자르지 않는다 — 경고가 뜨면
`sns_copy.json`을 고쳐 재빌드.

### 10-4) SNS 검증
`social_publish.json`의 모든 `images`가 실존하고 **전부 `sns_build/` 하위 절대경로**인지,
`warnings`가 비었는지, `ig_01`과 **마지막 두 장**을 Read로 직접 보고 글자 안 잘리고
결론→CTA로 끝나는지, **4채널 문안이 서로 다른지** 확인한다.

### 11) 사용자 보고
슬라이드 배치 표 + 산출물 10개 완료 + 빈 도표 번호 + **px 위계(부제목/본문/인용/소제목)와
빈 줄 보존 개수** + 채널별 요약. 남은 건 네이버 최초 로그인 · Wix 키뿐임을 명시한다.

## 주의
- 슬라이드는 전부 삽입(`--max-images 0`). 원문에 이미 있는 이미지는 건드리지 않는다.
- 배치 변경 요청 시 배치 맵만 고쳐 5~10단계 재실행(원문은 항상 원본에서 다시).
- 발행 앱 config의 `blog_folder`를 이 글 폴더로 맞춰두면 앱에서 바로 열린다.
- 재빌드하면 `social_publish.json`이 덮어써진다. `social_publish_state.json`에 성공 기록이
  있으면 앱이 해당 채널을 자동 해제하지만, 재빌드 전에 발행 이력을 확인한다.
- Wix가 503/502/429면 `wix_publish.py`가 5회까지 재시도하고 업로드 이미지는
  `uploaded_media.json`에 캐시된다 — 같은 버튼을 다시 누르면 이어서 간다.
- 코웍에서 마운트 폴더 삭제가 `Operation not permitted`면 `allow_cowork_file_delete`로
  권한을 받는다(빈 폴더는 그 뒤 `rmdir`).

## 발행 포맷 규칙 (티스토리를 기준으로 통일)
- **제목 입력(공통)**: `type_title()`이 넣고 **읽어서 대조**한다(3단 재시도, 실패 시 예외).
  제목 필드에 글자 크기 조작 금지 — 드롭다운이 열린 채 남으면 키 입력을 가로채 제목이
  통째로 사라진다(2026-08-01 실사고).
- **티스토리(기준)**: `_run_html`이 굵은 블록 앞에 `<p>&nbsp;</p>`, 문단마다 `<p><span
  style=font-size>`. 앞이 이미 빈 블록이면 `&nbsp;`를 넣지 않는다.
- **네이버 블로그·카페**(`type_title_and_blocks`): px<18 → 본문 16px + 굵기 유지,
  px≥18 → 24px, px≥30 → 30px. 빈 줄은 `bold and not prev_blank`. 폰트 `나눔스퀘어`
  (옵션 클래스 `se-toolbar-option-font-family-nanumsquare-button`).
- **Wix**: `normalize_spacing`이 문단 사이 1칸, 소제목(px≥24) 위 2칸. Wix는 manifest가
  아니라 docx에서 직접 px를 계산하므로 §8-2 후처리의 영향을 받지 않는다.
- **브런치**: 굵은 줄 앞 빈 줄 1칸(직전이 이미지거나 빈 블록이면 생략). 크기 지정 불가.
- 포맷 수정은 `_블로그발행/scripts/`에서 하고 **티스토리 결과를 기준**으로 맞춘다.

## 알려진 발행 사고와 대응
| 증상 | 원인 | 대응 |
|---|---|---|
| 문단이 다 붙어 나온다 | manifest가 원문 빈 문단을 버림 | §8-2(a) 빈 텍스트 블록 보존 |
| 본문이 전부 소제목만큼 크다 | 인용문 px 19가 `px>=18` 판정에 걸림 | §8-2(b) px 19→17 |
| 부제목이 본문과 구분 안 된다 | 표지 뒤 첫 블록이 평문 | §8-2(c) bold+px 17 |
| 굵은 줄 위 빈 줄이 두 칸 | (a)와 자동 Enter가 겹침 | §8-2(d) `not prev_blank` 가드 |
| 소제목 하나가 통째로 없다 | 이미지 업로드 대기 중 포커스 이탈(1회성) | 재발행. 급하면 그 줄만 직접 입력 |
| 제목이 사라졌다 | 크기 드롭다운이 키 입력을 가로챔 | 제목 필드 크기 조작 금지(적용됨) |
| 캐러셀이 결론 없이 끝난다 | `sns_build`가 표 포함 앞 10장을 자름 | §10-1 슬라이드만 남긴 임시 manifest |

