---
name: docx-hwp-safe
description: 한글(HWP/아래한글) 복사-붙여넣기 호환이 보장되는 Word(.docx) 문서를 생성하는 스킬. 기본 docx 스킬의 상위 규칙으로 동작하며, 특히 표(table)를 한글 문서로 복사했을 때 헤더 행이 누락되거나 서식이 깨지지 않도록 강제하는 HWP-safe 규칙을 적용한다. '한글에 복사', '한글 호환', '아래한글 붙여넣기', 'HWP 복사', 'HWP 호환 워드', '표 복사 누락', '헤더 행 누락', '한글 표 깨짐', '한글에 붙여넣을 워드', '감정서 워드', '법원 제출용 워드' 등의 키워드가 나오면 이 스킬을 사용할 것. 건설분쟁 감정서·감정보완회보서·검토의견서·비교분석보고서 등 최종적으로 한글 문서(.hwp/.hwpx)로 편집될 가능성이 있는 모든 워드 문서 작성시 기본적으로 이 스킬의 규칙을 적용한다.
---

# docx-hwp-safe — 한글 호환 워드 문서 생성 규칙

## 왜 이 스킬이 필요한가

한국 법률·감정·건설 분야에서는 Claude가 만든 `.docx`를 최종적으로 **아래한글(HWP)** 로 옮겨 편집·제출하는 경우가 많다. 그런데 docx 표준 속성 중 몇 가지는 **HWP에서 복사·붙여넣기 시 행 자체가 통째로 사라지거나 서식이 깨지는** 문제를 일으킨다. 이 스킬은 기본 docx 스킬의 모든 규칙을 따르되, 아래의 HWP-safe 규칙을 **우선 적용**한다.

## 🚨 절대 규칙 (Non-negotiable)

### 1. `tableHeader: true` 절대 금지

docx-js의 `tableHeader: true` 는 XML로 `<w:tblHeader/>` 를 생성한다. HWP는 이를 "페이지 반복용 표머리"로 해석하여 **일반 본문 복사 시 해당 행을 자동으로 제외**시킨다. 사용자가 표 전체를 드래그 복사해도 헤더 행만 쏙 빠진 결과가 나오므로, **절대로 사용하지 말 것.**

```javascript
// ❌ 금지 - HWP에서 헤더 행이 사라짐
new TableRow({ tableHeader: true, children: [...] })

// ✅ 권장 - 헤더 행을 일반 행으로 두고 shading·bold로만 구분
new TableRow({ children: [
  new TableCell({
    shading: { fill: "2E5B8A", type: ShadingType.CLEAR },
    children: [new Paragraph({ children: [new TextRun({
      text: "헤더", bold: true, color: "FFFFFF", font: "맑은 고딕"
    })]})]
  })
]})
```

### 2. `cantSplit: true` 피할 것

일부 HWP 버전은 이 속성도 `tblHeader` 와 유사하게 처리하여 행을 누락시키는 문제가 있다. 꼭 필요한 경우가 아니면 설정하지 말 것.

### 3. 표 스타일(`<w:tblStyle>`) 의존 금지

HWP는 Word의 테이블 스타일 정의를 무시하는 경우가 많다. shading·border·font·color 는 **셀과 Run 레벨에서 직접 지정**해야 한다.

### 4. 모든 셀에 테두리 명시

HWP는 표 레벨 테두리를 셀에 자동 상속시키지 않는다. 각 `TableCell` 에 `borders: {top, bottom, left, right}` 를 **반드시** 지정한다.

### 5. 너비는 DXA 고정

`WidthType.PERCENTAGE` 는 HWP·구글 문서 모두에서 깨진다. 표 `width`, 컬럼 `columnWidths`, 셀 `width` 모두 `WidthType.DXA` 로 통일하고 수치가 일치해야 한다(표 width = columnWidths 합 = 각 행 셀 width 합).

### 6. 한글 폰트 명시

모든 `TextRun` 에 `font` 를 명시한다. 기본 폰트(Calibri 등)로 두면 HWP 붙여넣기 시 폰트가 "바탕"으로 자동 대체되어 레이아웃이 밀린다.

- 본문: `"맑은 고딕"` (현대 법률문서) 또는 `"바탕"` (전통 법정 서식)
- 표 헤더: 본문과 동일 폰트 + `bold: true`
- 숫자·영문: 본문 폰트 그대로 사용(별도 영문 폰트 지정 시 한글·영문 줄맞춤이 깨짐)

### 7. 유니코드 특수문자 조심

`•` (U+2022, 불릿) 등 일부 특수문자는 HWP에서 □로 표시될 수 있다. 불릿은 반드시 `LevelFormat.BULLET` + `numbering.config` 로 처리하고, 본문 텍스트에 특수 기호를 직접 넣을 때는 HWP 기본 폰트에 포함된 문자(`✓`, `○`, `●`, `→`, `※` 등)만 사용한다.

### 8. 빈 문단으로 간격 주지 말 것

`new Paragraph({ children: [new TextRun(" ")] })` 같은 빈 문단은 HWP에서 들쭉날쭉하게 보인다. 간격이 필요하면 `spacing: { before/after }` 로 제어한다.

### 9. 한글↔숫자/영문 명시적 띄어쓰기

HWP는 Word의 `autoSpaceDN`(동아시아-숫자 자동간격)/`autoSpaceDE`(동아시아-서양문자 자동간격) 속성을 기본 적용하지 않는 경우가 있어, 한글 바로 뒤에 숫자나 영문이 붙어 보인다. 따라서 **텍스트 수준에서 반드시 명시적 띄어쓰기**를 넣어야 한다.

- ✗ "동절기140", "파업23", "크레인10" → ✓ "동절기 140", "파업 23", "크레인 10"
- ✗ "동절기1차", "크레인휴가2차" → ✓ "동절기 1차", "크레인 휴가 2차"
- ✗ "잔여7LOT" → ✓ "잔여 7LOT"
- ✗ "기간은126일" → ✓ "기간은 126일"
- ✗ "합계173일" → ✓ "합계 173일"
- ✗ "약4.2개월" → ✓ "약 4.2개월"
- 단, 사건번호("2025가합10151"), 문서번호("을2-2"), 날짜("2024.07.06")처럼 고유명사·약호인 경우는 붙여 쓴다

### 10. DOCX XML autoSpaceDN/autoSpaceDE 후처리

텍스트 수준 띄어쓰기와 함께, 생성된 DOCX 파일의 XML을 후처리하여 `autoSpaceDN`과 `autoSpaceDE` 속성을 모든 단락(`<w:pPr>`)에 삽입한다. 이 속성이 있으면 Word와 HWP가 한글↔숫자, 한글↔영문 사이에 자동으로 미세 간격을 삽입하여 가독성이 향상된다.

```python
import zipfile, os, shutil

def patch_autospace(docx_path, output_path=None):
    """DOCX의 모든 단락에 autoSpaceDN/autoSpaceDE 속성을 삽입한다."""
    if output_path is None:
        output_path = docx_path
    tmp_dir = docx_path + "_patch_tmp"
    if os.path.exists(tmp_dir):
        shutil.rmtree(tmp_dir)
    os.makedirs(tmp_dir)
    
    with zipfile.ZipFile(docx_path, 'r') as z:
        z.extractall(tmp_dir)
    
    for xml_file in ["word/document.xml", "word/styles.xml"]:
        path = os.path.join(tmp_dir, xml_file)
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            content = content.replace('<w:pPr>', '<w:pPr><w:autoSpaceDE/><w:autoSpaceDN/>')
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
    
    if os.path.exists(output_path):
        os.remove(output_path)
    with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zout:
        for root, dirs, files in os.walk(tmp_dir):
            for fn in files:
                full = os.path.join(root, fn)
                arc = os.path.relpath(full, tmp_dir)
                zout.write(full, arc)
    shutil.rmtree(tmp_dir)
```

이 후처리는 **모든 감정 스킬(appraisal-draft, appraisal-supplement-report, appraisal-qa-supplement 등)**에서 DOCX 생성 직후 반드시 실행한다.

### 11. 감정서 문체 — 능동형 서술 필수

감정서·감정보완회보서 등 감정인이 작성하는 모든 보고서에서 **능동형 서술**을 사용한다. 피동형("~되었다", "~되었으며", "~된 바 있다")을 사용하지 않고, 능동형("~하였다", "~하였으며")으로 쓴다. 감정인이 직접 수행한 분석·판단·확인 행위를 기술하는 것이므로, 능동형이 더 명확하고 책임 소재가 분명하다.

- "수행되었다" → "수행하였다"
- "확인된 바 있다" → "확인하였다"
- "체결되었으며" → "체결하였으며"
- "판단된다" → "판단한다"
- "설계변경이 이루어졌다" → "설계변경하였다"
- 단, 관형형("도출된 사이클", "확인된 자료")은 자연스러우면 허용 — 서술문의 종결어미에서 피동형을 금지

또한 주어로 행위를 서술할 때 "감정인은 ~하였다"가 아닌 **"본 감정에서는 ~하였다"** 로 쓴다.

### 12. 표 안 텍스트 — 명사형 종결체

표(table) 안의 텍스트는 서술형("~하였다", "~이다")이 아닌 **명사형 종결체**("~함", "~하였음", "~임")로 작성한다. 본문(paragraph)은 기존 서술형을 유지한다. 표는 간결하게 핵심만 전달해야 하므로, 명사형이 더 적합하다.

- "도출하였다" → "도출함" 또는 "도출하였음"
- "근거이다" → "근거임"
- "원리이다" → "원리임"
- "최소화한다" → "최소화함"
- 인용문·규범 원문의 직접 인용 부분은 원문 그대로 유지
- 문장 끝 마침표 생략 가능

---

## HWP-safe Table 표준 템플릿

아래 헬퍼 함수를 재사용하여 모든 표를 생성한다.

```javascript
const { Table, TableRow, TableCell, Paragraph, TextRun,
        BorderStyle, WidthType, ShadingType, AlignmentType } = require('docx');

const hwpBorder = { style: BorderStyle.SINGLE, size: 4, color: "999999" };
const hwpCellBorders = { top: hwpBorder, bottom: hwpBorder, left: hwpBorder, right: hwpBorder };
const HWP_FONT = "맑은 고딕";

/**
 * HWP-safe 표 셀
 * @param {string} text 셀 내용
 * @param {object} opts {width, bold, fill, color, align, size}
 */
function hwpCell(text, opts = {}) {
  return new TableCell({
    borders: hwpCellBorders,
    width: { size: opts.width, type: WidthType.DXA },
    shading: opts.fill
      ? { fill: opts.fill, type: ShadingType.CLEAR }
      : undefined,
    margins: { top: 80, bottom: 80, left: 120, right: 120 },
    children: [new Paragraph({
      alignment: opts.align || AlignmentType.LEFT,
      children: [new TextRun({
        text,
        bold: opts.bold || false,
        size: opts.size || 20,
        color: opts.color || "000000",
        font: HWP_FONT,
      })]
    })]
  });
}

/**
 * HWP-safe 헤더 행 (tableHeader: true 사용 안 함)
 */
function hwpHeaderRow(headers, columnWidths) {
  return new TableRow({
    children: headers.map((h, i) => hwpCell(h, {
      width: columnWidths[i],
      bold: true,
      fill: "2E5B8A",
      color: "FFFFFF",
      align: AlignmentType.CENTER,
    }))
  });
}

/**
 * HWP-safe 일반 데이터 행
 */
function hwpDataRow(cells, columnWidths, opts = {}) {
  return new TableRow({
    children: cells.map((c, i) => hwpCell(c, {
      width: columnWidths[i],
      ...opts,
    }))
  });
}

// 사용 예
const cols = [3800, 2000, 3560]; // 합계 = 9360 (A4 기준 본문폭)
const table = new Table({
  width: { size: 9360, type: WidthType.DXA },
  columnWidths: cols,
  rows: [
    hwpHeaderRow(["검증 포인트", "결과", "근거"], cols),
    hwpDataRow(["항목1", "✓", "근거1"], cols),
    hwpDataRow(["항목2", "✗", "근거2"], cols),
  ]
});
```

---

## 체크리스트 (표를 만들 때마다 확인)

생성 전:
- [ ] `tableHeader: true` 를 쓰지 않았는가
- [ ] 모든 셀에 `borders` 가 지정되어 있는가
- [ ] `WidthType.DXA` 로 통일되어 있는가
- [ ] 표 `width` == `columnWidths` 합 == 각 행 셀 `width` 합인가
- [ ] 모든 `TextRun` 에 `font` 가 지정되어 있는가
- [ ] shading 은 `ShadingType.CLEAR` (SOLID 금지)
- [ ] 한글↔숫자/영문 사이에 명시적 띄어쓰기가 있는가 (고유명사·약호 제외)
- [ ] 피동형 종결어미("~되었다", "~된다") 없이 능동형("~하였다", "~한다")으로 작성했는가

생성 후 검증:
- [ ] `python scripts/office/validate.py output.docx` 통과
- [ ] autoSpaceDN/autoSpaceDE XML 후처리 적용 완료
- [ ] (가능하면) 생성된 docx를 열어 전체 표 선택 → 복사 → 한글에 붙여넣기 → **헤더 행 포함 전체 행이 살아있는지** 확인

---

## 기타 권장 사항

- 페이지 크기: A4 (11906 × 16838 DXA) — 한국 표준. US Letter 금지.
- 여백: 상하 1440, 좌우 1280~1440 DXA (1인치 전후)
- 제목/본문 스타일은 `Heading1/2/3` 빌트인 스타일을 덮어쓰되 `font: "맑은 고딕"` 명시
- 줄간격(`line`): 본문 340(1.5줄) 권장, 표 셀은 기본값
- 인용/판례 표기는 작은따옴표 + 경어체 유지

---

## 관련 스킬

- 기본 Word 문서 작성: `docx` (이 스킬은 그 상위 규칙으로 동작)
- 건설분쟁 감정서: `appraisal-draft`
- 감정보완회보서: `appraisal-supplement-report`, `appraisal-qa-supplement`
- 검수: 문서 생성 후 전체 표 드래그 복사 → 한글 새 문서에 붙여넣기로 육안 검증 필수
