# docx-hwp-safe — 세부 기준

> [SKILL.md](../SKILL.md)에서 분리한 세부 기준이다(공통규칙 규칙 4). 내용은 원문 그대로 옮겼다.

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
