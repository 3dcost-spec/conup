# blog-image-merge — 세부 기준

[SKILL.md](../SKILL.md)에서 분리한 원문이다(내용 무수정).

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
