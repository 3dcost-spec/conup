# appraisal-supplement-report — 세부 기준

> [SKILL.md](../SKILL.md)에서 분리한 세부 기준이다(공통규칙 규칙 4). 내용은 원문 그대로 옮겼다.

## PDF 텍스트 추출 (보완신청서 입력 처리)


보완신청서가 PDF(특히 팩스 OCR)로 제공되는 경우가 많다. pdfplumber를 사용하여 텍스트를 추출한다.

```python
pip install pdfplumber --break-system-packages

import pdfplumber

with pdfplumber.open("보완신청서.pdf") as pdf:
    for i, page in enumerate(pdf.pages):
        text = page.extract_text()
        if text:
            print(f"--- Page {i+1} ---")
            print(text)
```

팩스 OCR 품질이 낮은 경우 오탈자가 많을 수 있다. 추출 후 사용자에게 원문을 확인받는 것이 좋다. 특히 번호 체계(①②③, 가나다)가 깨지기 쉬우므로 주의한다.

---



### 환경 설정

```bash
# docx 패키지 설치
cd /sessions/friendly-gracious-lovelace && npm install docx

# 한글 폰트 설치 (□□□ 방지)
mkdir -p ~/.fonts
curl -L -o ~/.fonts/NotoSansCJKkr-Regular.otf \
  "https://github.com/googlefonts/noto-cjk/raw/main/Sans/OTF/Korean/NotoSansCJKkr-Regular.otf"
curl -L -o ~/.fonts/NotoSansCJKkr-Bold.otf \
  "https://github.com/googlefonts/noto-cjk/raw/main/Sans/OTF/Korean/NotoSansCJKkr-Bold.otf"
fc-cache -fv
```

"맑은 고딕"은 Linux VM에 없어서 한글이 □□□로 표시될 수 있다. 반드시 "Noto Sans CJK KR"을 사용한다.

### 문서 구조 (5단 구성)

```
[1] 표지 (Cover Page)
    - 문서 제목: 감정보완회보서 / 사실조회회보서
    - 사건번호, 원고, 피고
    - 감정인 정보 (성명, 자격, 사무소)
    - 제출일자

[2] 제출문 (Submission Letter)
    - "귀원의 명에 의하여 위 사건에 대한 감정보완회보서를 별첨과 같이 제출합니다."
    - 감정인 서명란

[3] 간지 (Separator Page)
    - "감정보완 사항에 대한 회보" 등 제목

[4] 목록표 (Summary Table) — 4페이지
    - 3열 구성: 번호 | 보완신청 내용(요약) | 비고(Track 분류)
    - 모든 보완사항을 한눈에 파악 가능

[5] 본문 (Body)
    - 각 보완사항별:
      [보완신청내용] → 신청 원문을 번호 없이 바로 기재 (회색배경, 이탤릭)
      감정인 답변 → 제목체(Heading, 볼드/밑줄)로 문단 분리 후, 아라비아 숫자(1, 2, 3...)로 답변 전개
    - ①② 같은 번호로 신청내용과 답변을 동일 레벨 병렬 나열하지 않는다
    - 이 구조는 appraisal-draft 스킬의 "감정사항 본문 내부 구조 규칙"과 동일한 원칙이다
```

### docx-js 핵심 설정값

```javascript
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
        WidthType, AlignmentType, PageBreak, BorderStyle, ShadingType,
        UnderlineType, Header, Footer, PageNumber } = require("docx");

const FONT = "Noto Sans CJK KR";  // 절대 "맑은 고딕" 사용 금지

// A4 페이지 설정
const PAGE_WIDTH = 11906;   // DXA (210mm)
const PAGE_HEIGHT = 16838;  // DXA (297mm)
const MARGIN_TOP = 1440;
const MARGIN_BOTTOM = 1440;
const MARGIN_LEFT = 1134;
const MARGIN_RIGHT = 1134;

// 목록표 열 너비
const COL_NO = 800;
const COL_CONTENT = 6838;
const COL_NOTE = 2000;
```

### 출력 파일 형식

이 스킬의 최종 출력은 **DOCX 한 가지**이다. PDF로 자동 변환하지 않는다. 사용자가 별도로 PDF가 필요하다고 명시한 경우에만 변환한다.

---

## 감정인 정보 (기본값)


| 항목 | 값 |
|------|-----|
| 감정인성명 | 이 기 상 |
| 자격 | 건축사 · 건축시공기술사 |
| 사무소명 | ㈜씨엠엑스 |
| 주소 | 서울시 금천구 디지털로 9길 32 갑을그레이트밸리 B동 1603, 1604호 |
| 전화 | 02-3462-1336 |
| 팩스 | 02-3462-1306 |
| 이메일 | cmx@cmx.co.kr |

---
