# appraisal-qa-supplement — 세부 기준

> [SKILL.md](../SKILL.md)에서 분리한 세부 기준이다(공통규칙 규칙 4). 내용은 원문 그대로 옮겼다.

## 11. ★★★ 표 양식 통일 규칙 (필수) ★★★ — 2026.05.06 v2 (v11 정본 반영)


**Why:** 사용자가 v11 표 양식을 명시 인정. 데이터·변경표는 연한 회색 헤더 + 검정 글자가 정답. 진한 회색 + 흰색 헤더는 「감정의견 요약표」에만 한정.

### 11-1. 표 종류별 헤더 양식 (★ 표 종류 구분 필수)

| 표 종류 | 헤더 fill | 헤더 폰트 | 헤더 글자색 |
|:---|:---:|:---:|:---:|
| **요약표** (감정의견 요약표 — 표지 다음, 한 번만 사용) | `#595959` (진회색) | `에이투지체 7 Bold` 11pt | 흰색 |
| **데이터·변경·산식비교표** (표 1, 표 2, 표 3, ... 본문 표) | `#D9D9D9` (연회색) | `에이투지체 4 Regular` 12pt | 검정 |
| **질의 박스** (사실조회 사항별 질의 인용) | `#F2F2F2` (매우 연회색) | `에이투지체 3 Light` 10.5pt | `#333333` |

### 11-2. 본문 셀 양식 (모든 표 공통)
- 폰트: `에이투지체 3 Light` 10pt
- 글자색: 검정
- 음영: 없음 (흰색)
- ❌ 일반 데이터 행에 bold 사용 금지
- ❌ 빨강·녹색·노랑 음영 사용 금지

### 11-3. 셀 정렬·들여쓰기
- 헤더: 가운데 정렬
- 첫 컬럼(라벨): 좌측 정렬 + 들여쓰기 0 (`<w:ind w:left="0" w:firstLine="0" w:hanging="0"/>`)
- 숫자 컬럼: 우측 정렬
- 텍스트 컬럼: 좌측 정렬
- ❌ 자동 글머리표(numPr) 사용 금지 — 후처리로 일괄 제거 필수

### 11-4. 합계·총계 행
- 사용 최소화 — 변경표는 합계 행 없이 차액 컬럼으로 충분
- 사용 시: 첫 컬럼은 `에이투지체 6 SemiBold` 11pt + 검정 + 들여쓰기 0
- 합계 행 음영: 없음 또는 `#F2F2F2`

### 11-5. 변경표 표준 컬럼 (감정금액 변경 시)
- 컬럼: `구 분 / 원감정(1차) / 본 회보(피고N차) / 차 액`
- 차액에 +/− 부호 명시 (예: `+880,000 원`, `−48,013,571 원`)
- 항목 번호: ①②③④ 사용 (가능)
- 변경된 행도 음영 없음 — 행 내용으로 변경 식별

### 11-6. 본문 paragraph 처리 — 후처리 시 절대 금지
- 본문 paragraph 폰트는 템플릿 정의(가. 본문 / 사실조회 항목 / 질의서본문 / 표지 대 / 제출문 본문) 그대로 둘 것
- ❌ 후처리에서 모든 paragraph의 폰트를 일괄 변경하면 표지 타이틀·헤더가 라이트 폰트로 바뀌어 깨짐
- 후처리 적용 범위: ① `<w:tbl>` 내부 색상·들여쓰기, ② `<w:t>` NBSP/xml:space, ③ `<w:pPr>` autoSpaceDE/DN

### 11-7. 본문 단락 추가 시 — 「가. 본문」 스타일 강제
- `insert_para_after(헤더_단락, ...)` 후 deepcopy 하면 헤더 스타일이 복사됨 → 본문이 헤더 스타일로 들어가는 버그 발생
- 반드시 「가. 본문」 모델 단락을 deepcopy하여 새 단락 만들 것
- 표 캡션은 「가. 본문」 + 굵게 한 줄

### 11-8. 헤더 찾기 — 텍스트 기반
- `doc.paragraphs[N]` 인덱스 직접 사용 금지 — 단락 추가 시 인덱스가 밀려 엉뚱한 곳에 본문이 들어감
- 「감정 보완 사항 N.」 같은 헤더는 `find_para_by_text(doc, "감정 보완 사항 N.")` 로 찾을 것

### 11-9. make_table 표준 헬퍼 (Python python-docx)

```python
GRAY_DARK = "595959"   # 요약표 헤더만
GRAY_LIGHT = "D9D9D9"  # 데이터·변경표 헤더 ★ v11 정본
GRAY_VERY_LIGHT = "F2F2F2"  # 질의박스
FONT_BOLD = "에이투지체 7 Bold"      # 요약표 헤더
FONT_REG = "에이투지체 4 Regular"    # 데이터 표 헤더 ★ v11 정본
FONT_LIGHT = "에이투지체 3 Light"    # 본문

def make_table(doc, p_after, col_widths_cm, headers, rows_data, table_kind="data"):
    """
    table_kind: "summary"(요약표 - 진회색+흰색) | "data"(데이터/변경표 - 연회색+검정) | "quote"(질의박스)
    """
    n_rows = 1 + len(rows_data)
    tbl = doc.add_table(rows=n_rows, cols=len(col_widths_cm))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, w in enumerate(col_widths_cm):
        tbl.rows[0].cells[i].width = Cm(w)
    tbl_xml = tbl._element
    tbl_xml.getparent().remove(tbl_xml)
    p_after._element.addnext(tbl_xml)
    
    # 헤더 양식 분기
    if table_kind == "summary":
        h_fill, h_font, h_color, h_size = GRAY_DARK, FONT_BOLD, "FFFFFF", 11
    else:  # data
        h_fill, h_font, h_color, h_size = GRAY_LIGHT, FONT_REG, "000000", 12
    
    for ci, h in enumerate(headers):
        c = tbl.rows[0].cells[ci]
        set_cell_shading(c, h_fill); set_cell_border(c)
        set_cell_text(c, h, font_size=h_size, bold=False, color=h_color,
                      font_name=h_font, align=WD_ALIGN_PARAGRAPH.CENTER)
    
    # 데이터
    for ri, (label, vals) in enumerate(rows_data, 1):
        cells = tbl.rows[ri].cells
        for c in cells: set_cell_border(c)
        set_cell_text(cells[0], label, font_size=10, bold=False, color="000000",
                      font_name=FONT_LIGHT, align=WD_ALIGN_PARAGRAPH.LEFT)
        for ci, v in enumerate(vals, 1):
            if ci >= len(col_widths_cm): break
            align = WD_ALIGN_PARAGRAPH.RIGHT if any(c in v for c in "0123456789−+") and v != "—" else WD_ALIGN_PARAGRAPH.CENTER
            set_cell_text(cells[ci], v, font_size=10, bold=False, color="000000",
                          font_name=FONT_LIGHT, align=align)
    return tbl
```

### 11-10. 후처리 — 표 내부 들여쓰기 강제 0 (★ 자동 글머리표 방지)

```python
for tbl in tree.iter(Q('tbl')):
    for tc in tbl.iter(Q('tc')):
        for p in tc.iter(Q('p')):
            pPr = p.find(Q('pPr')) or etree.SubElement(p, Q('pPr'))
            # numPr 제거
            numPr = pPr.find(Q('numPr'))
            if numPr is not None: pPr.remove(numPr)
            # ind 0 강제
            ind = pPr.find(Q('ind'))
            if ind is not None: pPr.remove(ind)
            ind_new = etree.SubElement(pPr, Q('ind'))
            ind_new.set(Q('left'), '0')
            ind_new.set(Q('firstLine'), '0')
            ind_new.set(Q('hanging'), '0')
```
