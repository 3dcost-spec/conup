---
name: techspec-minimal-photo
description: 기술설명서·제안서·기술백서·사용 매뉴얼을 'Uber 흑백 미니멀' 스타일(폰트 Pretendard)의 A4 세로 Word(.docx)로 만들되, 원본 문서의 사진·도면을 원래 위치에 그대로 복원하고 목표 페이지 수(예: 10페이지)에 정확히 맞추는 스킬. 강조색 없이 흑백·회색조, 섹션 헤어라인, 연회색 헤더 표, 블랙 밴드, KPI 스트립, 풀폭/2단/3단 사진 갤러리로 구성한다. '매뉴얼', '매뉴얼 작성', '사용 매뉴얼', '사용설명서', '사용자 가이드', '유저 매뉴얼', '앱 매뉴얼', '매뉴얼 만들어줘', '설명서 작성', '기술설명서', '기술 설명서', '제안서', '기술백서', '스마트건설 챌린지', '기술소개서', '미니멀 기술설명서', '사진 원위치', '이미지 그대로', '10페이지 맞춰', '페이지 수 맞춰', '기존 문서 다시 써', '리디자인', '재구성' 등의 키워드가 나오거나, 사진이 많은 기존 .docx를 흑백 미니멀로 재구성/매뉴얼화해 달라고 하면 이 스킬을 사용할 것. (레트로 카탈로그 톤의 매뉴얼이 필요하면 app-manual-retro-catalog 스킬을 사용.) 스타일 토큰 전체는 동봉된 style-techspec-minimal.md 참조. 감정서 등 법원 제출 감정 문서에는 사용하지 않는다(appraisal-* 스킬).
---

# techspec-minimal-photo — 사진 복원형 미니멀 기술설명서

기존 기술설명서/제안서(사진·도면 다수 포함)를 Uber 흑백 미니멀 톤으로 재구성하되, **이미지를 원래 위치에 그대로 복원**하고 **목표 페이지 수에 맞춘다.** 스타일 토큰·배치 규칙 전체는 동봉 **`style-techspec-minimal.md`** 참조.

## 동작 순서

1. **원문 추출.** 원본 .docx에서 (a) 본문 텍스트·표, (b) 이미지 파일, (c) **이미지가 어느 문단/섹션 뒤에 있었는지 등장 순서**를 파싱한다. `scripts/extract_images.py` 사용:
   ```bash
   python scripts/extract_images.py 원본.docx ./img   # 이미지 추출 + 위치 시퀀스 출력
   ```
   출력된 시퀀스(텍스트↔IMG 순서)로 각 이미지의 원위치를 확정한다.
2. **내용 매핑.** 텍스트는 섹션별로, 표는 헤더+행으로, 이미지는 1)히어로 2)섹션 단일컷 3)갤러리(2단/3단)로 분류한다.
3. **생성.** `scripts/build_techspec_uber_img.js` 의 헬퍼(imageFull/imageRow/headerRow/row/blackBand/kpiStrip)로 본문을 채워 .docx 생성. 이미지는 `img/` 폴더에서 읽는다.
4. **페이지 수 맞춤.** `SCALE` 환경변수와 `spacer()` 로 목표 페이지에 맞춘다:
   ```bash
   SCALE=1.0 node scripts/build_techspec_uber_img.js
   python <docx skill>/scripts/office/soffice.py --headless --convert-to pdf 결과.docx
   pdfinfo 결과.pdf | grep Pages     # 목표(예: 10)와 비교 → SCALE 조정 후 재생성
   ```
5. **검증.** validate 통과 + PDF로 (a) 사진 원위치, (b) 갤러리 그리드 정렬, (c) 목표 페이지 수, (d) 블록 미분할 확인.

## 절대 규칙

- 강조색 0개(흑백·회색조). 둥근 모서리·소프트 섀도 금지.
- 이미지는 **원본 등장 순서·위치 유지**, 비율 16:9 유지(왜곡 금지).
- 모든 표·밴드·KPI·이미지행 `TableRow` 에 `cantSplit: true`.
- 본문 폰트 **Pretendard**(`const FONT = "Pretendard"`; 미설치 환경 대체 맑은 고딕/Noto Sans KR), 섹션 제목엔 하단 검정 헤어라인.

## 업데이트 방법 (사용자용)

이 스킬로 만든 문서는 **`scripts/build_techspec_uber_img.js` 하나만 고치면** 갱신된다.

- **글 수정**: 파일 하단 `/* 본문 */` 영역의 `ch.push(body(...))`, `headerRow/row(...)` 텍스트를 바꾼다.
- **사진 교체**: `img/imageN.jpeg` 파일을 같은 이름으로 교체하거나, `imageFull("새파일.jpg", 150)` 로 호출을 바꾼다.
- **사진 위치 이동**: 해당 `ch.push(imageFull(...))` 줄을 원하는 섹션으로 옮긴다.
- **페이지 수 변경**: `SCALE` 값(이미지 배율)과 `spacer()` 높이로 맞춘다.
- 토큰(색·여백·헬퍼)과 페이지 설정은 그대로 둔다.

## 구성 요소(기술설명서 매핑)

표지(히어로+로고+스펙표) · 핵심요약 블랙밴드 · 섹션(소제목+본문+표+단일컷) · 분야특화 갤러리(풀폭+2단+3단) · 적용효과