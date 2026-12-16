/**
 * report-minimal-mono — 우버 스타일 흑백 미니멀 문서 빌더
 *
 * 사용법: 이 파일을 작업 폴더로 복사한 뒤, 하단 "EDIT BELOW" 구간의
 * 제목·부제·스펙표·섹션·표 데이터만 이번 문서 내용으로 교체하고 실행한다.
 * 헬퍼 함수와 디자인 토큰(색상·폰트·여백)은 그대로 둔다.
 *
 *   npm install docx
 *   node build_uber_doc.js
 */
const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  AlignmentType, WidthType, ShadingType, BorderStyle, VerticalAlign,
  Header, Footer, PageNumber, TabStopType, TabStopPosition,
} = require("docx");

// ---- 디자인 토큰 (건드리지 말 것) ----
const FONT = "Pretendard";
const INK = "000000";
const BODY = "5E5E5E";
const MUTE = "AFAFAF";
const HAIR = "E2E2E2";
const SOFT = "EFEFEF";
const SOFTER = "F3F3F3";

const PAGE_W = 11906, PAGE_H = 16838; // A4
const MARGIN = { top: 1560, right: 1500, bottom: 1440, left: 1500 };
const CONTENT_W = PAGE_W - MARGIN.left - MARGIN.right; // 8906

// ---- 헬퍼 (건드리지 말 것) ----
function eyebrow(text) {
  return new Paragraph({
    spacing: { after: 160 },
    children: [new TextRun({ text, font: FONT, size: 16, bold: true, color: MUTE, characterSpacing: 36 })],
  });
}

function title(text) {
  return new Paragraph({
    spacing: { after: 80 },
    children: [new TextRun({ text, font: FONT, size: 44, bold: true, color: INK })],
  });
}

function subtitle(text) {
  return new Paragraph({
    spacing: { after: 240 },
    children: [new TextRun({ text, font: FONT, size: 21, color: BODY })],
  });
}

function hairlineParagraph(spacingAfter = 260) {
  return new Paragraph({
    spacing: { after: spacingAfter },
    border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: INK, space: 1 } },
    children: [new TextRun({ text: "", font: FONT, size: 2 })],
  });
}

function sectionHeading(text) {
  return new Paragraph({
    spacing: { before: 120, after: 160 },
    border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: INK, space: 4 } },
    children: [new TextRun({ text, font: FONT, size: 26, bold: true, color: INK })],
  });
}

function spacer(h = 160) {
  return new Paragraph({ spacing: { after: h }, children: [new TextRun({ text: "", size: 2 })] });
}

function body(text, opts = {}) {
  return new Paragraph({
    spacing: { after: opts.after ?? 200, line: 240 },
    children: [new TextRun({ text, font: FONT, size: 21, color: opts.color ?? BODY })],
  });
}

// 2단 key-value 스펙 표 한 행
function specRow(label, value, shaded, labelW = 1800) {
  const bord = {
    top: { style: BorderStyle.SINGLE, size: 2, color: HAIR },
    bottom: { style: BorderStyle.SINGLE, size: 2, color: HAIR },
    left: { style: BorderStyle.NONE, size: 0, color: "FFFFFF" },
    right: { style: BorderStyle.NONE, size: 0, color: "FFFFFF" },
  };
  const labelCell = new TableCell({
    width: { size: labelW, type: WidthType.DXA },
    shading: shaded ? { fill: SOFTER, type: ShadingType.CLEAR } : undefined,
    borders: bord,
    margins: { top: 100, bottom: 100, left: 140, right: 140 },
    verticalAlign: VerticalAlign.CENTER,
    children: [new Paragraph({ children: [new TextRun({ text: label, font: FONT, size: 18, bold: true, color: INK })] })],
  });
  const valueCell = new TableCell({
    width: { size: CONTENT_W - labelW, type: WidthType.DXA },
    borders: bord,
    margins: { top: 100, bottom: 100, left: 140, right: 140 },
    verticalAlign: VerticalAlign.CENTER,
    children: [new Paragraph({ children: [new TextRun({ text: value, font: FONT, size: 20, color: BODY })] })],
  });
  return new TableRow({ cantSplit: true, children: [labelCell, valueCell] });
}

function makeSpecTable(rowsData, labelW = 1800) {
  return new Table({
    width: { size: CONTENT_W, type: WidthType.DXA },
    columnWidths: [labelW, CONTENT_W - labelW],
    rows: rowsData.map((r, i) => specRow(r[0], r[1], i % 2 === 0, labelW)),
  });
}

// 본문 표: 헤더 행(검정 배경 흰 글자)
function headerRow(labels, colWidths) {
  const cell = (text, w, align) => new TableCell({
    width: { size: w, type: WidthType.DXA },
    shading: { fill: INK, type: ShadingType.CLEAR },
    borders: {
      top: { style: BorderStyle.SINGLE, size: 2, color: INK },
      bottom: { style: BorderStyle.SINGLE, size: 2, color: INK },
      left: { style: BorderStyle.NONE, size: 0, color: "FFFFFF" },
      right: { style: BorderStyle.NONE, size: 0, color: "FFFFFF" },
    },
    margins: { top: 110, bottom: 110, left: 140, right: 140 },
    verticalAlign: VerticalAlign.CENTER,
    children: [new Paragraph({ alignment: align, children: [new TextRun({ text, font: FONT, size: 18, bold: true, color: "FFFFFF" })] })],
  });
  return new TableRow({
    cantSplit: true,
    tableHeader: true,
    children: labels.map((l, i) => cell(l, colWidths[i], i === 0 ? AlignmentType.CENTER : AlignmentType.LEFT)),
  });
}

// 그룹 구분 행(연회색 배경, 전체 컬럼 병합)
function groupRow(label, totalWidth, colSpan) {
  const cell = new TableCell({
    width: { size: totalWidth, type: WidthType.DXA },
    columnSpan: colSpan,
    shading: { fill: SOFT, type: ShadingType.CLEAR },
    borders: {
      top: { style: BorderStyle.SINGLE, size: 2, color: HAIR },
      bottom: { style: BorderStyle.SINGLE, size: 2, color: HAIR },
      left: { style: BorderStyle.NONE, size: 0, color: "FFFFFF" },
      right: { style: BorderStyle.NONE, size: 0, color: "FFFFFF" },
    },
    margins: { top: 90, bottom: 90, left: 140, right: 140 },
    children: [new Paragraph({ children: [new TextRun({ text: label, font: FONT, size: 18, bold: true, color: INK, characterSpacing: 8 })] })],
  });
  return new TableRow({ cantSplit: true, children: [cell] });
}

// 일반 행: cells = [{text, width, align?, bold?, color?}, ...]
function itemRow(cells, shaded) {
  const fill = shaded ? SOFTER : "FFFFFF";
  const bord = {
    top: { style: BorderStyle.SINGLE, size: 2, color: HAIR },
    bottom: { style: BorderStyle.SINGLE, size: 2, color: HAIR },
    left: { style: BorderStyle.NONE, size: 0, color: "FFFFFF" },
    right: { style: BorderStyle.NONE, size: 0, color: "FFFFFF" },
  };
  return new TableRow({
    cantSplit: true,
    children: cells.map((c) => new TableCell({
      width: { size: c.width, type: WidthType.DXA },
      shading: { fill, type: ShadingType.CLEAR },
      borders: bord,
      margins: { top: 90, bottom: 90, left: c.align === AlignmentType.CENTER ? 100 : 140, right: 140 },
      verticalAlign: VerticalAlign.CENTER,
      children: [new Paragraph({
        alignment: c.align,
        spacing: { line: 276 },
        children: [new TextRun({ text: c.text, font: FONT, size: c.size ?? 19, bold: !!c.bold, color: c.color ?? INK })],
      })],
    })),
  });
}

// ============================================================
// EDIT BELOW — 이번 문서 내용으로 교체
// ============================================================

const DOC_LABEL = "사건번호 · 문서 라벨";       // 헤더 좌측
const DOC_NAME = "문서명";                      // 헤더 우측
const EYEBROW_TEXT = "DOCUMENT TYPE LABEL";     // 영문 대문자 태그
const TITLE_TEXT = "문서 제목";
const SUBTITLE_TEXT = "문서 부제 · 한 줄 요약";
const FOOTER_LEFT = "발신처";

// 스펙 표(선택) — 없으면 specTableRows = [] 로 비우고 관련 children 라인 제거
const specTableRows = [
  ["항목1", "값1"],
  ["항목2", "값2"],
];

// 본문 표 컬럼 정의: [{label, width}]  — width 합계는 CONTENT_W(8906)와 같아야 함
const COLS = [
  { label: "No", width: 640 },
  { label: "항목", width: 4680 },
  { label: "비고", width: CONTENT_W - 640 - 4680 },
];

// 그룹별 데이터: {label, items: [[항목, 비고], ...]}
const groups = [
  {
    label: "01 · 그룹명",
    items: [
      ["예시 항목 1", "예시 비고 1"],
      ["예시 항목 2", "예시 비고 2"],
    ],
  },
];

const rows = [headerRow(COLS.map((c) => c.label), COLS.map((c) => c.width))];
let no = 1;
groups.forEach((g) => {
  rows.push(groupRow(g.label, CONTENT_W, COLS.length));
  g.items.forEach((it) => {
    rows.push(itemRow([
      { text: String(no), width: COLS[0].width, align: AlignmentType.CENTER, color: MUTE, bold: true, size: 18 },
      { text: it[0], width: COLS[1].width },
      { text: it[1], width: COLS[2].width, color: BODY, size: 18 },
    ], no % 2 === 0));
    no += 1;
  });
});

const mainTable = new Table({
  width: { size: CONTENT_W, type: WidthType.DXA },
  columnWidths: COLS.map((c) => c.width),
  rows,
});

const doc = new Document({
  styles: { default: { document: { run: { font: FONT, size: 21, color: BODY } } } },
  sections: [{
    properties: { page: { size: { width: PAGE_W, height: PAGE_H }, margin: MARGIN } },
    headers: {
      default: new Header({
        children: [new Paragraph({
          tabStops: [{ type: TabStopType.RIGHT, position: PAGE_W - MARGIN.left - MARGIN.right }],
          border: { bottom: { style: BorderStyle.SINGLE, size: 2, color: HAIR, space: 6 } },
          children: [
            new TextRun({ text: DOC_LABEL, font: FONT, size: 14, color: MUTE }),
            new TextRun({ text: `\t${DOC_NAME}`, font: FONT, size: 14, color: MUTE }),
          ],
        })],
      }),
    },
    footers: {
      default: new Footer({
        children: [new Paragraph({
          alignment: AlignmentType.CENTER,
          border: { top: { style: BorderStyle.SINGLE, size: 2, color: HAIR, space: 6 } },
          children: [
            new TextRun({ text: `${FOOTER_LEFT} · `, font: FONT, size: 14, color: MUTE }),
            new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 14, color: MUTE }),
          ],
        })],
      }),
    },
    children: [
      eyebrow(EYEBROW_TEXT),
      title(TITLE_TEXT),
      subtitle(SUBTITLE_TEXT),
      hairlineParagraph(320),
      ...(specTableRows.length ? [makeSpecTable(specTableRows), spacer(360)] : []),
      sectionHeading("세부 내역"),
      mainTable,
    ],
  }],
});

Packer.toBuffer(doc).then((buffer) => {
  fs.writeFileSync("out.docx", buffer);
  console.log("done");
});
