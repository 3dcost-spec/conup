---
name: rail-checklist-converter
description: 검사/시험/안전 점검표(ITC) PDF 또는 docx 파일을 받으면 자동으로 xlsx로 변환한다. 사용자가 ITC 점검표, 검사점검표, 안전점검표, ITC 파일을 업로드하고 엑셀로 변환을 요청할 때 이 스킬을 사용한다.
---

# 검사/시험/안전 점검표(ITC) 변환기

## 목적
사용자가 업로드한 ITC(검사/시험/안전 점검표) PDF 또는 docx 파일을 분석하여 정해진 xlsx 형식으로 변환한다.

## 입력 파일 구조

### ITC 점검표 헤더 (페이지 상단 표)
| 항목 | 매핑 |
|------|------|
| 3. 검사점검표 번호 | → 공종CODE |
| 7. ITP 공사(작업)명 | → 공종 |
| 9. 세부작업공정 | → 세부공종 |

### ITC 점검표 항목 (페이지 하단 표)
| 항목 | 매핑 |
|------|------|
| 17. 일련번호 | → 체크항목 (예: 1-1, 1-2, 1-3 …) |
| 18. 세부작업공정의 검사/시험/안전점검항목 | → 항목내용 |
| 19. 적용문서(합부판정기준) | → 검사기준 |

#### 일련번호(17번 칸) 처리 규칙
ITC 표의 「17.일련번호」 칸 값에 따라 행 유형을 구분한다.

- **번호가 있는 행** (예: `1-1`, `1-2`, `2-1`, `3-5` 또는 `1`, `2`, `3`) → 일반 검사항목 행
  - `업무` = `기본업무`
  - `체크항목` = 일련번호를 **표기된 그대로** 입력 (예: `1-1`, `1-2`)
  - `항목내용` = 검사항목 본문 텍스트 (일련번호는 빼고 본문만)
  - `검사기준` = 적용문서 텍스트
- **번호가 없고 `[공사관리]`·`[품질관리]`·`[안전관리]` 같은 구분 제목만 있는 행** → 구분 헤더 행
  - `업무` = `@점검@`
  - `체크항목` = 빈칸
  - `항목내용` = 구분 제목 텍스트 (대괄호 포함, 예: `[공사관리]`)
  - `검사기준` = 빈칸

### 연결지(Continuation Sheet) 처리
- 제목에 "연결지" 또는 "Continuation Sheet"가 있는 페이지
- 같은 검사점검표 번호의 항목들을 이어서 병합
- 공종/세부공종은 본 페이지와 동일하게 유지

## 출력 xlsx 형식

### "공종" 시트
헤더: 순번 | 공종 | 세부공종 | 공종CODE | 시공사 줄임명 | 감리사 줄임명
- 공종CODE: 검사점검표 번호 (예: ITC-SIN(5-1)-404-1)
- 시공사 줄임명, 감리사 줄임명: 빈칸

### 번호별 시트 ("1", "2", "3"...)
헤더: 업무 | 체크항목 | 항목내용 | 검사기준

일반 검사항목 행:
- 업무: `기본업무`
- 체크항목: 일련번호 (예: `1-1`, `1-2`)
- 항목내용: 검사항목 텍스트 (일련번호 제외)
- 검사기준: 적용문서 텍스트

구분 헤더 행 (`[공사관리]`·`[품질관리]`·`[안전관리]` 등):
- 업무: `@점검@`
- 체크항목: 빈칸
- 항목내용: 구분 제목 (예: `[공사관리]`)
- 검사기준: 빈칸

출력 예시:
| 업무 | 체크항목 | 항목내용 | 검사기준 |
|------|----------|----------|----------|
| @점검@ |  | [공사관리] |  |
| 기본업무 | 1-1 | 선택층 재료는 견고하고 내구적이며 … | 시방서 |
| 기본업무 | 1-2 | 재료 저장 시 이물질이 혼합되지 않고 … | 시방서 |
| @점검@ |  | [품질관리] |  |
| 기본업무 | 2-1 | 재료의 입도는 허용된 범위내에 있는가 | 시방서 |
| @점검@ |  | [안전관리] |  |
| 기본업무 | 3-1 | 작업자의 개인장구 착용상태 및 … | 산업안전보건법 |

## PDF 처리 방법

PDF는 이미지 기반이므로 아래 순서로 처리한다.

### 1단계: PDF를 이미지로 변환
```python
import fitz
import base64

doc = fitz.open(pdf_path)
images_b64 = []
for page in doc:
    mat = fitz.Matrix(2, 2)
    pix = page.get_pixmap(matrix=mat)
    img_bytes = pix.tobytes('png')
    images_b64.append(base64.standard_b64encode(img_bytes).decode())
```

### 2단계: Claude가 각 페이지 이미지를 직접 분석
각 이미지를 읽어서 아래 구조로 추출:
- is_continuation: 연결지 여부 (true/false)
- checklist_no: 검사점검표 번호
- work_item: ITP 공사(작업)명
- detail_process: 세부작업공정
- items: 표의 행을 위에서 아래 순서대로 담은 목록
  - 번호가 있는 행: `{"serial": "1-1", "content": "항목내용(번호 제외)", "criteria": "적용문서"}`
  - 구분 헤더 행(번호 없이 `[공사관리]` 등): `{"serial": "", "content": "[공사관리]", "criteria": ""}`
  - 표 헤더행("17. 일련번호", "18. 세부작업공정..." 등)·완전 빈 행은 제외
  - 행 순서(구분 헤더 → 그 아래 항목들)를 그대로 유지

### 3단계: 연결지 병합
같은 checklist_no끼리 items를 순서대로 합산

### 4단계: xlsx 생성
```python
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment

def make_xlsx(pages, out_path):
    wb = Workbook()
    hf = Font(name='맑은 고딕', bold=True)
    df = Font(name='맑은 고딕')
    wrap = Alignment(wrap_text=True, vertical='top')

    ws = wb.active
    ws.title = '공종'
    ws.append(['순번', '공종', '세부공종', '공종CODE', '시공사 줄임명', '감리사 줄임명'])
    for c in ws[1]: c.font = hf
    ws.column_dimensions['A'].width = 8
    ws.column_dimensions['B'].width = 20
    ws.column_dimensions['C'].width = 30
    ws.column_dimensions['D'].width = 25
    ws.column_dimensions['E'].width = 15
    ws.column_dimensions['F'].width = 15

    for idx, page in enumerate(pages, 1):
        ws.append([idx, page['공종'], page['세부공종'], page['공종CODE'], None, None])
        for c in ws[idx+1]: c.font = df

        ws2 = wb.create_sheet(title=str(idx))
        ws2.append(['업무', '체크항목', '항목내용', '검사기준'])
        for c in ws2[1]: c.font = hf
        ws2.column_dimensions['A'].width = 12
        ws2.column_dimensions['B'].width = 10
        ws2.column_dimensions['C'].width = 55
        ws2.column_dimensions['D'].width = 20

        for serial, content, criteria in page['items']:
            if serial:
                # 번호가 있는 행 → 일반 검사항목
                ws2.append(['기본업무', serial, content, criteria])
            else:
                # 번호 없는 구분 헤더 행([공사관리] 등)
                ws2.append(['@점검@', None, content, None])
            r = ws2.max_row
            for c in ws2[r]: c.font = df
            if content and '\n' in content: ws2.cell(r, 3).alignment = wrap
            if criteria and '\n' in criteria: ws2.cell(r, 4).alignment = wrap

    wb.save(out_path)
```

## 주의사항
- 「17.일련번호」 칸에 번호(`1-1`, `2-1` 등)가 있는 행 → `체크항목` 칸에 그 번호를 그대로 입력하고, `항목내용`에는 번호를 뺀 본문만 입력
- 「17.일련번호」 칸에 번호 없이 `[공사관리]`·`[품질관리]`·`[안전관리]` 같은 구분 제목만 있는 행 → `업무` 칸 `@점검@`, `항목내용` 칸에 구분 제목 입력
- 표 헤더행("17. 일련번호", "18. 세부작업공정..." 등)·완전 빈 행은 제외
- 행 순서(구분 헤더 → 그 아래 항목들)는 원본 표 순서를 그대로 유지
- 연결지 항목은 본 페이지 항목에 이어서 병합
- 같은 검사점검표 번호 = 하나의 시트로 통합
- 공종명 불필요한 공백 제거

## 단계별 검증 기준

공통규칙 [rules/skill-standard.md](../../rules/skill-standard.md) 규칙 1. 검증을 통과하지 못하면 다음 단계로 넘어가지 않는다.

| 단계 | 검증 (통과해야 다음 단계) |
|---|---|
| 1 이미지 변환 | PDF 쪽 수 = 이미지 수 |
| 2 페이지 분석 | 쪽마다 is_continuation·checklist_no·items 추출, 표 헤더행·빈 행 제외 |
| 3 연결지 병합 | 같은 checklist_no는 하나로 합쳐짐, 행 순서 유지 |
| 4 xlsx 생성 | 「공종」 시트 행 수 = 점검표 번호 수 = 번호 시트 수, 번호 있는 행은 「기본업무」, 구분 제목 행은 「@점검@」 |

## 실패-대응 표

| 증상 | 원인 | 대응 | 해결 안 되면 |
|---|---|---|---|
| 일련번호가 항목내용에 섞임 | 번호 분리 누락 | 번호는 체크항목, 본문만 항목내용으로 | 해당 행을 보고 |
| 연결지가 별도 시트로 생김 | 연결지 판정 실패 | 제목의 「연결지」·「Continuation Sheet」 재확인 후 병합 | 병합 못 한 쪽을 보고 |
| 이미지 판독 불가 | 해상도·스캔 품질 | 해상도를 높여 다시 변환 | 판독 불가 쪽을 보고 |
| 구분 제목 행 누락 | 빈 행으로 오인 | 대괄호 제목 행 재검색 | 누락 위치를 보고 |

## 완료 보고

단계별 검증 결과(통과/실패/생략과 이유)와 점검표 수·항목 수를 보고한다.
