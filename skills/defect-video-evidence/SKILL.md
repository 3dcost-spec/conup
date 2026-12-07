---
name: defect-video-evidence
version: "2.0.0"
description: >-
  건설 하자조사 동영상과 타임스탬프 전사록을 비교하여, 하자 발언의 실제 대상부위를
  찾아 위치·범위·상세·계측 증거사진 세트로 캡처하고, 잘못된 프레임은 주변 구간에서
  재탐색·재검증하는 하자 전용 스킬. 단순 타임스탬프 캡처나 선명도 상위 선택이 아니라
  발언 의미, 지시어, 카메라 정지 시점, 하자 유형, 위치 맥락, 프레임 품질과 중복도를 함께
  검토한다. Use when: 하자영상 캡처, 전사록 비교 캡처, 균열 누수 들뜸 박리 단차 부식
  영상 증거사진, 현장조사 영상 사진대지, 하자부위 자동 추출.
argument-hint: "<동영상/폴더> <타임스탬프 전사록> [하자항목.xlsx] [출력폴더]"
allowed-tools: Bash, Read, Write, AskUserQuestion
license: MIT
user-invocable: true
---

# defect-video-evidence — 하자 발언과 실제 화면을 맞춰 증거사진 추출

## 이 스킬이 해결하는 문제

기존의 `타임스탬프 ±몇 초 + 선명도 상위 프레임` 방식은 화면이 선명해도 하자부위가 아닌
장면을 고를 수 있다. 이 스킬은 다음 4단계를 강제한다.

1. **발언 이해**: 전사록에서 위치·하자유형·범위·방향·측정행위를 추출한다.
2. **구간 탐색**: 발언 시점 한 장이 아니라 전후 5~20초의 후보 프레임을 생성한다.
3. **증거세트 판정**: 위치(원경)·범위(중경)·상세(근경)·계측 중 필요한 역할별로 고른다.
4. **시각 검증**: Claude가 후보 연락시트를 직접 보고 발언과 화면의 일치 여부를 판정한다.

> 작업 전 `references/defect_capture_protocol.md`를 반드시 Read 한다.

## 핵심 원칙

- **전사록 시간은 검색 시작점이지 정답 프레임이 아니다.**
- “여기·이쪽·위·아래·끝까지” 같은 지시어는 손가락·레이저·카메라 이동과 함께 해석한다.
- 선명도만으로 최종선정하지 않는다. 노출·블러·화면변화·중복도는 기계 필터일 뿐이다.
- 발언자의 주장과 화면에서 확인되는 사실을 분리한다.
- 하자 원인을 화면만으로 단정하지 않는다.
- 최종 사진은 **원경→중경→근경→계측**의 추적 가능한 증거 흐름을 만든다.

## 입력물

| 입력 | 필수 | 설명 |
|---|---:|---|
| 동영상 | 예 | mp4/mov/mkv/webm/avi, 여러 클립 가능 |
| 타임스탬프 전사록 | 예 | srt/txt/docx |
| 하자항목 엑셀 | 선택 | 번호·위치·하자명·상세내용 |
| 도면/하자목록 | 선택 | 위치 검증과 사진 캡션 보강 |

## Preflight

```bash
SKILL_DIR="/절대경로/defect-video-evidence"
command -v ffmpeg >/dev/null 2>&1 || { apt-get update && apt-get install -y ffmpeg; }
python3 - <<'PY'
import importlib, subprocess, sys
mods={"numpy":"numpy","PIL":"Pillow","openpyxl":"openpyxl","docx":"python-docx"}
need=[pkg for mod,pkg in mods.items() if importlib.util.find_spec(mod) is None]
if need: subprocess.run([sys.executable,"-m","pip","install","--break-system-packages",*need],check=True)
PY
```

## Step 1. 하자 발언 앵커 생성

```bash
python3 "$SKILL_DIR/scripts/anchors.py" "<전사록>" \
  [--items "<하자항목.xlsx>"] --out anchors.json
```

앵커 파일에서 각 항목의 `mentions`를 확인한다. 번호가 잘못 인식됐거나 층이 충돌한
`flag/suspect` 항목은 우선 검토한다.

## Step 2. 넓은 후보구간 생성

기본은 발언 전 5초부터 후 12초까지 1초 간격으로 후보를 만들고, 품질·중복 필터 후
연락시트를 생성한다.

```bash
python3 "$SKILL_DIR/scripts/defect_extract.py" \
  --anchors anchors.json --videos "<동영상 또는 폴더>" \
  --out "<출력폴더>" --pre 5 --post 12 --step 1.0 --candidates 12
```

측정·범위 설명처럼 카메라 이동이 긴 항목은 `--pre 10 --post 20`으로 넓힌다.
산출물:

- `candidates/<항목번호>/` 후보 프레임
- `contact_sheets/<항목번호>_contact.jpg` 연락시트
- `00_후보프레임.csv` 품질점수·타임코드·프레임 경로
- `00_리뷰결과.csv` 판정 입력용 표

## Step 3. 하자부위 시각 검증 ★

항목별 연락시트를 Read하여 아래 순서로 판정한다.

### 3-1. 발언-화면 일치

- 발언한 위치와 화면의 공간이 같은가?
- 말한 하자유형이 실제로 보이는가?
- 손가락·포인터·도구가 지시한 부위가 무엇인가?
- 카메라가 이동을 멈추고 초점을 잡은 시점은 언제인가?
- 측정값과 측정부위가 한 화면에 같이 보이는가?

### 3-2. 역할별 선정

최종 사진은 항목당 최대 4장이다.

- `LOCATION`: 공간과 하자 위치를 특정하는 원경
- `EXTENT`: 시작·종료·확산범위를 보여주는 중경
- `DETAIL`: 균열·누수·박리 등 형태가 보이는 근경
- `MEASURE`: 게이지·줄자·레벨·함수율 등 측정 장면

필요하지 않은 역할은 비워도 된다. 같은 구도의 중복사진은 금지한다.

### 3-3. 판정코드

- `CONFIRMED`: 발언과 화면이 명확히 일치
- `PARTIAL`: 하자는 보이나 위치·범위·측정 중 일부 부족
- `RESEARCH`: 다른 언급 또는 더 넓은 구간 재탐색 필요
- `NOT_CAPTURED`: 영상에 대상 하자가 보이지 않음
- `WRONG_ANCHOR`: 전사록 번호·시간 또는 위치가 잘못 매칭됨

선정 결과를 `00_리뷰결과.csv`에 기록한다.

## Step 4. 실패 항목 재탐색

불일치 또는 애매 항목만 더 촘촘히 재추출한다.

```bash
python3 "$SKILL_DIR/scripts/defect_extract.py" \
  --anchors anchors.json --videos "<동영상 또는 폴더>" --out "<출력폴더>" \
  --item 17 --center 845.0 --pre 8 --post 18 --step 0.5 --candidates 20 --reextract
```

재탐색 우선순위:

1. 같은 항목의 다른 mention
2. 발언 직후 카메라가 멈추는 시점
3. 직전·직후 하자항목 사이 구간
4. 위치 키워드가 다시 언급되는 구간
5. 그래도 없으면 `NOT_CAPTURED`

## Step 5. 최종 사진 확정

검토 결과표의 선택 타임코드를 사용해 원본 해상도 프레임을 만든다.

```bash
python3 "$SKILL_DIR/scripts/finalize.py" \
  --review "<출력폴더>/00_리뷰결과.csv" \
  --videos "<동영상 또는 폴더>" --out "<출력폴더>/final"
```

최종 파일명:

```text
[위치]_[항목번호]_[하자명]_[역할]_[타임코드].jpg
예: 101호거실_07_천장균열_DETAIL_0h04m17s.jpg
```

## 하자 유형별 필수 검증

세부 기준: [references/defect-type-checks.md](references/defect-type-checks.md) — Step 3 판정 때 하자 유형별로 읽는다

## 완료 기준

- 모든 하자항목에 판정코드가 있다.
- 최종사진마다 전사록 시간과 실제 캡처 시간이 추적된다.
- 하자부위가 아닌 프레임을 선명도만으로 채택하지 않았다.
- 사진 캡션은 화면에서 확인되는 사실만 쓴다.
- 미채증·수동확인 항목을 별도 목록으로 남긴다.

## 단계별 검증 기준

공통규칙 [rules/skill-standard.md](../../rules/skill-standard.md) 규칙 1. 검증을 통과하지 못하면 다음 단계로 넘어가지 않는다. 최종 통과 기준은 위 「완료 기준」이다.

| 단계 | 검증 (통과해야 다음 단계) |
|---|---|
| Preflight | ffmpeg 실행 가능, `references/defect_capture_protocol.md` 읽음 |
| Step 1 앵커 | 항목마다 `mentions` 있음, `flag/suspect` 항목 목록화 |
| Step 2 후보 | 항목마다 연락시트 생성, `00_후보프레임.csv` 생성 |
| Step 3 시각 검증 | 모든 항목에 판정코드 5종 중 하나, 같은 구도 중복 0 |
| Step 4 재탐색 | RESEARCH·WRONG_ANCHOR 항목 전부 재탐색 후 재판정 |
| Step 5 확정 | 최종 사진마다 전사록 시간과 실제 캡처 시간 기록 |

## 실패-대응 표

| 증상 | 원인 | 대응 | 해결 안 되면 |
|---|---|---|---|
| 선명하지만 하자부위가 아닌 프레임 | 선명도만으로 선택 | 발언-화면 일치 기준으로 다시 판정 | RESEARCH로 재탐색 |
| 카메라 이동이 긴 측정·범위 항목 | 기본 구간이 짧음 | `--pre 10 --post 20`으로 넓혀 재생성 | PARTIAL로 기록 |
| 번호·층이 충돌 | STT 오인식·위치 착오 | 같은 항목 다른 mention, 위치 키워드 재언급 구간 탐색 | WRONG_ANCHOR로 보고 |
| 영상에 대상 하자 없음 | 촬영 누락 | 재탐색 우선순위 1~4 수행 | NOT_CAPTURED로 목록화 |
| 화면만으로 원인을 말하고 싶음 | 판단 선취 | 캡션은 보이는 사실만 | — |

## 완료 보고

단계별 검증 결과(통과/실패/생략과 이유)와 판정코드별 건수, 미채증·수동확인 목록을 보고한다.
