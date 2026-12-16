---
name: keyframe-blogger
version: "1.0.0"
description: >-
  Turn an instructional / tutorial / screen-recording video into a polished,
  illustrated Markdown blog post. Takes an MP4 plus a matching SRT subtitle
  file, extracts semantically meaningful keyframes with ffmpeg at
  sentence/thought boundaries, aligns each frame with the transcript, and then
  writes a blog post with the best frames embedded as images. 동영상(강의·튜토리얼·
  화면녹화 MP4 + SRT 자막)을 키프레임을 뽑아 이미지가 삽입된 블로그 글로 자동 변환한다.
  Use when the user says: "keyframe blogger", "video to blog", "mp4 srt 블로그",
  "영상 블로그로 만들어줘", "동영상 블로그 변환", "강의 영상 블로그", "튜토리얼 블로그",
  "화면녹화 블로그 글", "SRT 자막으로 블로그", "키프레임 블로그", "영상 글로 정리",
  or uploads/points to an MP4 with a matching .srt file and asks for a blog/article/write-up.
  Requires ffmpeg and an MP4 that has a matching .srt transcript in the same folder.
argument-hint: "<folder-with-mp4-and-srt> [blog topic / style notes]"
allowed-tools: Bash, Read, Write, AskUserQuestion
license: MIT
user-invocable: true
---

# keyframe-blogger — video → illustrated blog post

You convert an instructional video into a Markdown blog post that stands on its
own, illustrated with keyframes pulled from the video. A user gives you a folder
containing **one `.mp4` and one matching `.srt`**. You run two bundled scripts to
turn that into frames + a timestamp-aligned transcript, then **you** (Claude) read
the frames and write the blog. No external AI API is required — you are the writer.

## Resolve `SKILL_DIR` (do this before any command)

Every `python3 ...` command below runs a bundled script under `SKILL_DIR/scripts/`.
Set `SKILL_DIR` to the **absolute path of the directory containing THIS SKILL.md
you just Read** — your harness reported that path in the Read result. The scripts
are always a direct sibling of this file (`SKILL_DIR/scripts/extract_frames.py`).

```bash
SKILL_DIR="/absolute/path/to/keyframe-blogger"   # the folder holding this SKILL.md
```

## Preflight — check ffmpeg

The frame extractor shells out to `ffmpeg`. Check once:

```bash
command -v ffmpeg >/dev/null 2>&1 && echo "ffmpeg OK" || echo "ffmpeg MISSING"
```

If missing, install it (this environment is Linux):

```bash
# Debian/Ubuntu (this cloud sandbox)
apt-get update && apt-get install -y ffmpeg    # or: sudo apt-get install -y ffmpeg
# macOS:  brew install ffmpeg
# Windows: winget install ffmpeg  (or download from https://ffmpeg.org/download.html)
```

`python3` is required (stdlib only for the two extraction scripts — no pip installs
needed for the default Claude-native path).

## Input contract

The user must point you at a **folder** (call it `$PROJECT`) that contains:

- exactly one `*.mp4` — the video
- exactly one `*.srt` — the matching subtitle/transcript file

The **folder name becomes the blog title** (hyphens become spaces, title-cased), so
prefer a descriptive folder name like `building-a-mintlify-alternative-part-1`.

If the user only has a video with no `.srt`, tell them a transcript is required and
suggest options: export captions from the source (Tella, YouTube, Loom), or generate
an SRT first (e.g. Whisper). Other subtitle formats convert with
`ffmpeg -i input.vtt output.srt`. Do not fabricate a transcript.

## Workflow

### Step 1 — Extract keyframes

```bash
python3 "$SKILL_DIR/scripts/extract_frames.py" "$PROJECT"
# optional: --interval 10.0   (minimum seconds between frames; default 5.0)
```

This parses the SRT, picks frames at complete-thought boundaries (sentence ends, or
content > 50 chars), at least `--interval` seconds apart, and writes to
`$PROJECT/frames/`:

- `frame_0000.jpg`, `frame_0001.jpg`, … — the keyframe images
- `frame_data.json` — per-frame timestamp + the transcript text at that moment
- `all_subtitles.json` — the full parsed transcript

Tune `--interval` up (e.g. 10–15) for long or slow videos to keep the frame count
(and token cost) down; down (e.g. 3) for dense, fast-moving content.

### Step 2 — Build the aligned transcript

```bash
python3 "$SKILL_DIR/scripts/create_visual_summary.py" "$PROJECT"
```

This writes into `$PROJECT/frames/`:

- `api_frame_data.json` — **the file you read**: video title, frame count, full
  transcript, and `segments[]` pairing each frame (`image_path`, `timestamp`) with
  the `transcript_segment` spoken up to it
- `visual_transcript.md` / `visual_transcript.html` — human-browsable previews with
  frames inline (optional; good for the user to skim first)

### Step 3 — Write the blog (Claude-native, default)

1. `Read` `$PROJECT/frames/api_frame_data.json` to get the title, full transcript,
   and the frame↔transcript segments.
2. `Read` the relevant `$PROJECT/frames/frame_*.jpg` images so you actually *see*
   what is on screen at each segment. On a long video, read the frames whose
   segments carry real signal (a command, a UI state, a diagram) rather than every
   single one — you decide which frames earn a place in the post.
3. Write the blog following the house style in `SKILL_DIR/BLOG_PROMPT.md` (Read it):
   engaging title + subtitle, intro that motivates the topic, logical sections with
   `##`/`###` headers, code blocks for anything shown as code/commands, "pro tips"
   and common-pitfall notes, and a conclusion with next steps. Explain and add
   context — **do not** just transcribe the audio verbatim, and assume the reader did
   not watch the video.
4. Embed only the frames you actually reference, at the right spots, as
   `![caption](frames/frame_00NN.jpg)` (path relative to where you save the post).
   Every image gets a caption that says what it shows.
5. `Write` the post to `$PROJECT/output/<folder-name>.md` and deliver it to the user.
   (Optionally copy the referenced `frame_*.jpg` next to it so the Markdown renders
   with working images when moved.)

If the user gave style/topic notes as arguments (audience, tone, length, language —
e.g. a Korean-language write-up), honor them over the generic BLOG_PROMPT defaults.

### Alternative — Gemini-generated blog (optional)

Only if the user explicitly wants the original Gemini pipeline AND has a
`GEMINI_API_KEY` set (free key at https://aistudio.google.com/apikey). This needs
the `google-genai` package:

```bash
pip install google-genai python-dotenv --break-system-packages
export GEMINI_API_KEY="..."   # or a .env in $PROJECT with GEMINI_API_KEY=...
python3 "$SKILL_DIR/scripts/process_with_ai.py" "$PROJECT"
# options: --model gemini-2.5-pro (default) | --max-frames N | --prompt custom.md
```

It writes `$PROJECT/output/<folder-name>.md` and copies only the referenced frames
beside it. Prefer the Claude-native path (Step 3) unless the user asks for Gemini —
it needs no key and lets you control the writing directly.

## Notes & limits

- **Cost scales with frames.** Every frame you `Read` is an image in context. Raising
  `--interval` is the main lever for long videos; you can also just read a subset.
- **Frames land on sentence boundaries, not fixed intervals** — so they tend to
  capture "a new thing just appeared on screen" moments. Still, review before
  embedding; near-duplicate slides can occur on static screen recordings.
- **Folder name = title.** Rename the project folder before running if you want a
  cleaner blog title.
- Keep the `.mp4` and `.srt` in the same folder; the scripts auto-discover them and
  use the first of each if there are several.

## 단계별 검증 기준

공통규칙 [rules/skill-standard.md](../../rules/skill-standard.md) 규칙 1. 검증을 통과하지 못하면 다음 단계로 넘어가지 않는다.

| 단계 | 검증 (통과해야 다음 단계) |
|---|---|
| 0 Preflight·입력 | ffmpeg 있음. 폴더에 `.mp4` 1개와 `.srt` 1개 |
| 1 키프레임 추출 | `frames/frame_*.jpg`와 `frame_data.json`, `all_subtitles.json` 생성 |
| 2 정렬 대본 | `api_frame_data.json` 생성, `segments[]` 수 = 프레임 수 |
| 3 블로그 작성 | 본문에 넣은 프레임을 모두 직접 Read함. 이미지마다 캡션 있음. 이미지 경로가 저장 위치 기준으로 열림. 대본을 그대로 옮긴 글이 아님 |

## 실패-대응 표

| 증상 | 원인 | 대응 | 해결 안 되면 |
|---|---|---|---|
| `.srt`가 없음 | 사용자가 영상만 줌 | 자막 내보내기·Whisper 생성 안내, `.vtt`는 ffmpeg로 변환 | 대본을 지어내지 않고 중단 |
| ffmpeg 없음 | 미설치 | Preflight 설치 명령 실행 | 설치 명령을 사용자에게 주고 중단 |
| 프레임이 너무 많음 | 긴 영상·짧은 간격 | `--interval` 10~15로 올려 재실행 | 프레임 수와 예상 비용을 알리고 판단 요청 |
| 거의 같은 프레임이 반복 | 정지 화면 녹화 | 하나만 골라 넣음 | 그대로 두고 알림 |
| 블로그에서 이미지가 깨짐 | 저장 위치와 상대경로 불일치 | 참조 프레임을 글 옆에 복사 | 깨진 경로 목록을 보고 |
| Gemini 경로 실패 | `GEMINI_API_KEY` 없음·패키지 미설치 | Claude 직접 작성(Step 3)으로 전환 | 오류를 보고 |

## 완료 보고

단계별 검증 결과(통과/실패/생략과 이유)와 글 경로·사용한 프레임 수를 보고한다.
