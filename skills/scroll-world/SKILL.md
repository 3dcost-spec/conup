---
name: scroll-world
description: >
  Build an immersive scroll-scrubbed "fly through the world" landing page for any
  industry or brand using Higgsfield. As the visitor scrolls, a pre-rendered camera
  flies from outside each scene into its interior, then flows on to the next scene
  with NO cuts — one continuous connected flight (Emons-style isometric diorama world,
  or any art direction you pick). The skill interviews the user for the topic, the
  story beats/sections, and brand kit, then generates cohesive scenes + seamless camera
  clips with Higgsfield and wires a portable, framework-agnostic scroll-scrub engine.
  Use when the user wants a "3D world" / "browse-through-the-industry" hero, a scroll
  cinematic, a diorama landing, or to turn a business into a scrollable world.
allowed-tools: Bash, Read, Write, Edit, AskUserQuestion, Skill
---

# scroll-world

Produces a landing page where **scroll drives a camera**: it dives from outside a scene
into its interior, then flies out and into the next scene, continuously, with no visible
cuts. The visuals are AI-generated (Higgsfield); the page just scrubs pre-rendered video
by scroll position. This is the same technique behind Apple's scroll-through product
pages — the camera genuinely moves, scroll only drives time.

**What you generate:** N scene stills → N "dive-in" camera clips → N-1 "connector" clips
that join consecutive scenes seamlessly → a portable scrub engine that plays the whole
chain as one flight.

**The one rule that makes or breaks it:** seams must be *frame-identical*. Read
[The seamless chain](#step-5--the-seamless-chain-the-critical-part) before generating any
connector. Getting this wrong is the single most common failure and produces a visible
"pop" between scenes.

Do not assume a frontend framework. The scrub engine in `references/scrub-engine.js` is
self-contained vanilla JS (it builds its own DOM + injects its own CSS into a container
you give it), so it drops into plain HTML, Next.js, Vue, a Python-served page, anything.
The value of this skill is the Higgsfield pipeline, the prompts, and the seam method —
not the framework.

---

## Step 0 — Bootstrap

세부 내용은 [references/bootstrap.md](references/bootstrap.md)에 원문 그대로 옮겼다. Step 0에서 도구·크레딧을 점검할 때 읽는다.

---

## Step 1 — Interview the user

The **subject is the user's to state — ask it as an open question in plain prose**, never a
fabricated multiple-choice. A made-up list of industries biases them and reads as you
deciding their business for them; let them answer in their own words (their real business,
a client's, or any idea). Reserve structured multiple-choice (`AskUserQuestion` in Claude
Code; a plain either/or question elsewhere) for the genuinely
enumerable, lower-stakes choices below — art direction and brand-kit approach — and even
there, signal they can go their own way ("Other"). Ask only what you can't sensibly
default. Cover:

1. **Subject** (ask openly, not multiple-choice) — "What should this world be about? Your
   business, a client's, or any idea — a word or a sentence is fine." Capture the
   industry/product + a one-line pitch (e.g. "a bubble tea company, from leaf to last
   sip"), and a brand name if they have one; otherwise you'll propose one below.

세부 내용은 [references/interview-items.md](references/interview-items.md)에 원문 그대로 옮겼다. Step 1에서 브랜드 키트·아트 디렉션·섹션·모바일·예산을 물을 때 읽는다.

If the user names a video model outside the roster, honor it **only if it can
frame-lock seams** (Step 4). This skill only ships seamless output, so a model that
can't frame-lock is declined with a one-line why, not substituted in — use a roster
model instead.

Keep the scroll mechanic fixed (continuous fly-through) — that's the point of the skill.
See `references/prompts.md` for the intake checklist and copy structure.

---

## Step 2 — Generate the scene stills

One image per section, **all sharing the same style preamble** for cohesion. Default
model **`gpt_image_2`** (crisp, great at isometric illustration; returns a solid/white
background which is perfect for floating diorama "islands"). Use `nano_banana_2` only if
the brief is character/cartoon-heavy (note: `nano_banana_2` is a CLI alias — it resolves
to `nano_banana_pro`; it won't appear under that name in `higgsfield model list`).

Prompt shape (full templates in `references/prompts.md`):

```
<STYLE PREAMBLE, identical every time>. On a plain solid <bg> background with a soft
contact shadow. <PALETTE hexes>. No text, no letters, no logos, centered, 3:2.
Subject: <what is in THIS diorama>.
```

세부 내용은 [references/stills-commands.md](references/stills-commands.md)에 원문 그대로 옮겼다. Step 2에서 스틸을 생성할 때 읽는다.

---

## Step 3 — (Optional) Float the scenes

세부 내용은 [references/float-scenes.md](references/float-scenes.md)에 원문 그대로 옮겼다. Step 3을 할 때 읽는다.

---

## Step 4 — Camera architecture (pick one — this makes or breaks the feel)

세부 내용은 [references/camera-architecture.md](references/camera-architecture.md)에 원문 그대로 옮겼다. Step 4에서 모델·카메라 구조를 고를 때 읽는다.

---

## Step 5 — Connectors (architecture B only)

세부 내용은 [references/connectors.md](references/connectors.md)에 원문 그대로 옮겼다. Step 5(구조 B)를 할 때 읽는다.

---

## Step 6 — Encode for smooth scrubbing

세부 내용은 [references/encode.md](references/encode.md)에 원문 그대로 옮겼다. Step 6 인코딩 때 읽는다.

---

## Step 7 — Assemble the page

세부 내용은 [references/assemble-page.md](references/assemble-page.md)에 원문 그대로 옮겼다. Step 7 페이지 조립 때 읽는다.

---

## Step 8 — QA the seams (don't skip)

세부 내용은 [references/qa-seams.md](references/qa-seams.md)에 원문 그대로 옮겼다. Step 8 QA 때 읽는다.

---

## Gotchas (hard-won)

세부 내용은 [references/gotchas.md](references/gotchas.md)에 원문 그대로 옮겼다. 생성 전과 문제가 생겼을 때 읽는다.

## References

- `references/prompts.md` — the intake checklist, style-preamble pattern, and every
  prompt template (scene still, dive, connector) with fill-in slots.
- `references/pipeline.md` — copy-paste batch scripts for the whole run (generate →
  extract frames → connectors → encode → mobile encode), bash-3.2-safe.
- `references/scrub-engine.js` — the portable, config-driven scrub engine (builds DOM +
  injects CSS; blob-seek, lazy load, seam crossfade, copy, route rail, reduced-motion, and
  phone hardening: mobile encodes, seek-coalescing, iOS priming, safe-area, no-jump resize).
- `references/index-template.html` — a minimal standalone page that mounts the engine.
- `references/knockout.py` — border-connected background knockout for floating scenes.

## 단계별 검증 기준

공통규칙 [rules/skill-standard.md](../../rules/skill-standard.md) 규칙 1. 검증을 통과하지 못하면 다음 단계로 넘어가지 않는다.

| 단계 | 검증 (통과해야 다음 단계) |
|---|---|
| 0 Bootstrap | `higgsfield workspace list` 인증 통과, ffmpeg·ffprobe 있음, 크레딧 ≥ N 스틸 + (2N−1) 영상 |
| 1 인터뷰 | 주제·브랜드 키트(hex 4~6개)·아트 디렉션·섹션 5~7개 확정. 모바일 버전 여부를 사용자가 직접 고름. 예상 크레딧 총액을 알리고 승인을 받음 |
| 2 스틸 | 섹션마다 스틸 1장, 모두 같은 스타일 프리앰블. 한 세계로 보이는지 검토 완료(어긋난 장 재생성) |
| 3 띄우기(선택) | 배경 제거 후 내부 색 손실 0 |
| 4 카메라 구조 | 영상 모델 하나로 전 체인 고정. 이음매를 프레임 고정할 수 있는 모델만 사용 |
| 5 커넥터(B) | 커넥터 시작·끝 프레임 = 이웃 클립의 실제 렌더 프레임(디오라마 스틸 아님) |
| 6 인코딩 | 스크럽용 인코딩 완료. 모바일 선택 시 세로 9:16 원본 클립(`videoWidth < videoHeight`) |
| 7 페이지 조립 | 스크럽 엔진이 모든 클립·커넥터·포스터를 불러옴 |
| 8 이음매 QA | 이음매 앞뒤 캡처가 거의 같음, 콘솔 오류 0, `seekable.end(0) > 0`, reduced-motion 시 스틸로 대체 |

## 실패-대응 표

세부 사례는 [references/gotchas.md](references/gotchas.md)에 있다.

| 증상 | 원인 | 대응 | 해결 안 되면 |
|---|---|---|---|
| 장면 사이가 튐 | 커넥터 끝점에 디오라마 스틸을 씀 | 이웃 클립 실제 프레임을 뽑아 Step 5 다시 | 튀는 이음매 위치를 보고하고 중단 |
| 카메라가 뒤로 감 | 구조 B의 속도 역전 | 사실적 장면은 구조 A(연속 전진 촬영)로 바꿈 | 사용자에게 구조 변경 승인 요청 |
| 생성 중 크레딧 부족 | 예상보다 단가가 높음 | 완료 클립은 보존, 충전 후 이어서 | 남은 작업량과 필요 크레딧을 보고하고 대기 |
| 생성 실패(HTTP 503) | 일시 오류 | 그 장면만 다시 생성 | 반복 실패 장면을 보고 |
| 스틸 스타일이 제각각 | 프리앰블 불일치·소스 혼용 | 승인된 장면을 `--image`로 넘겨 재생성, 소스 하나로 통일 | 어긋난 장면을 보여 주고 사용자 판단 요청 |
| iOS에서 장면이 검게 나옴 | 비디오 priming 회귀 | 엔진의 iOS priming 설정 확인 | 기기·브라우저와 함께 보고 |
| 크레딧이 세로 체인에 모자람 | 모바일 2배 비용 | 가운데 자르기를 「임시 대체」로 표시해 제안 | 사용자 승인 없이는 내보내지 않음 |

## 완료 보고

단계별 검증 결과(통과/실패/생략과 이유)와 사용 크레딧·모바일 포함 여부·이음매 QA 결과를 보고한다.
