#!/usr/bin/env node
import { createRequire } from "node:module";
import { readFileSync } from "node:fs";
import path from "node:path";

const require = createRequire(import.meta.url);
const { FileBlob, SpreadsheetFile } = require("@oai/artifact-tool");

const [inputPath, resultPath, outputPath] = process.argv.slice(2);
if (!inputPath || !resultPath || !outputPath) {
  throw new Error(
    "Usage: create_linked_workbook_v3.mjs INPUT.xlsx RESULT.json OUTPUT.xlsx",
  );
}

const result = JSON.parse(readFileSync(resultPath, "utf8"));
const input = await FileBlob.load(inputPath);
const workbook = await SpreadsheetFile.importXlsx(input);

for (const name of ["상세산식", "좌표원장", "검증요약", "보류항목"]) {
  const old = workbook.worksheets.getItemOrNullObject(name);
  if (!old.isNullObject) old.delete();
}

const titleFormat = {
  fill: "#1F4E78",
  font: { bold: true, color: "#FFFFFF", size: 16 },
  horizontalAlignment: "center",
  verticalAlignment: "center",
};
const headerFormat = {
  fill: "#D9EAF7",
  font: { bold: true, color: "#17365D" },
  horizontalAlignment: "center",
  verticalAlignment: "center",
  wrapText: true,
};
const borderFormat = {
  top: { style: "thin", color: "#B7C9D6" },
  bottom: { style: "thin", color: "#B7C9D6" },
  left: { style: "thin", color: "#B7C9D6" },
  right: { style: "thin", color: "#B7C9D6" },
};

const detail = workbook.worksheets.add("상세산식");
detail.showGridLines = false;
detail.getRange("A1:L1").merge();
detail.getRange("A1").values = [[
  "일위대가 적용 물량 — 좌표·도면·운영 프리셋 상세 산식 원장",
]];
detail.getRange("A2:L2").merge();
detail.getRange("A2").values = [[
  "가로·세로·높이·면수·개소를 하위 구성요소로 분리하고, 총량 → 개구부 공제 → 순수량 순서로 연결한다.",
]];
detail.getRange("A3:L3").values = [[
  "구성요소 ID",
  "상위 항목",
  "구성요소",
  "구분",
  "인수1(가로·길이)",
  "인수2(세로·면수)",
  "인수3(높이·개소)",
  "사람용 산식",
  "부호 포함 계산값",
  "단위",
  "좌표·출처",
  "근거상태",
]];

const detailRows = [];
for (const item of result.items) {
  for (const component of item.components) {
    const values = component.values ?? [];
    const factors =
      component.operation === "multiply"
        ? [values[0] ?? 0, values[1] ?? 1, values[2] ?? 1]
        : [component.value ?? 0, 1, 1];
    const role =
      component.role === "deduction"
        ? "공제"
        : component.role === "gross"
          ? "총량"
          : "가산";
    detailRows.push([
      component.id,
      item.id,
      component.name,
      role,
      ...factors,
      `${role === "공제" ? "− " : ""}${component.expression}`,
      null,
      item.unit,
      (component.source_refs ?? []).join(" / "),
      item.evidence_status,
    ]);
  }
}
const detailStart = 4;
const detailEnd = detailStart + detailRows.length - 1;
detail.getRange(`A${detailStart}:L${detailEnd}`).values = detailRows;
detail.getRange(`I${detailStart}:I${detailEnd}`).formulas = detailRows.map(
  (_, index) => {
    const row = detailStart + index;
    return [`=IF(D${row}="공제",-E${row}*F${row}*G${row},E${row}*F${row}*G${row})`];
  },
);

const coords = workbook.worksheets.add("좌표원장");
coords.showGridLines = false;
coords.getRange("A1:I1").merge();
coords.getRange("A1").values = [["도면 좌표·출처 및 운영 프리셋 원장"]];
coords.getRange("A2:I2").values = [[
  "출처 ID",
  "종류",
  "도면·페이지",
  "객체·문자·프리셋",
  "X0",
  "TOP/Y0",
  "X1",
  "BOTTOM/Y1",
  "SHA-256·비고",
]];

const coordinateRows = [];
const selectedWord =
  /^(?:CH:|HALL:|KITCHEN:|Area|2,?950|2,?500|2,?850|2,?470|2,?800|2,?840|15,?605|13,?970|13,?980|10,?700|3,?165|3,?080|92\.37|82\.33)$/i;
for (const source of result.sources ?? []) {
  coordinateRows.push([
    source.id,
    source.kind,
    source.path,
    source.project_id ? `project_id=${source.project_id}` : "source manifest",
    null,
    null,
    null,
    null,
    source.sha256 ?? "",
  ]);
  if (!String(source.path).endsWith("PDF벡터원장.json")) continue;
  const resolved = path.resolve(source.path);
  try {
    const ledger = JSON.parse(readFileSync(resolved, "utf8"));
    for (const word of ledger.words ?? []) {
      if (!selectedWord.test(String(word.text).trim())) continue;
      coordinateRows.push([
        source.id,
        "PDF word",
        `${path.basename(source.path)} / p.${ledger.source?.page ?? ""}`,
        word.text,
        word.x0 ?? null,
        word.top ?? null,
        word.x1 ?? null,
        word.bottom ?? null,
        "PDF 벡터 문자 bbox",
      ]);
    }
  } catch {
    // 외부 환경의 상대경로이면 source manifest 행만 보존한다.
  }
}
const presetRefs = new Set();
for (const item of result.items) {
  for (const component of item.components) {
    for (const ref of component.source_refs ?? []) {
      if (ref.startsWith("SRC-DB-PRESETS:")) presetRefs.add(ref);
    }
  }
}
for (const ref of [...presetRefs].sort()) {
  coordinateRows.push([
    "SRC-DB-PRESETS",
    "SQLite preset",
    "diagram_presets.dimensions",
    ref,
    null,
    null,
    null,
    null,
    "운영 DB 읽기 전용 추출",
  ]);
}
const coordsStart = 3;
const coordsEnd = coordsStart + coordinateRows.length - 1;
coords.getRange(`A${coordsStart}:I${coordsEnd}`).values = coordinateRows;

const check = workbook.worksheets.add("검증요약");
check.showGridLines = false;
check.getRange("A1:J1").merge();
check.getRange("A1").values = [["기존 최종값 ↔ 상세산식 연결 검증"]];
check.getRange("A2:J2").merge();
check.getRange("A2").values = [[
  "기존 최종 수량은 보존한다. 상세식과 일치하는 항목만 연결하고, 숨은 공제·절사·추정 공제는 별도 보류한다.",
]];
check.getRange("A3:J3").values = [[
  "항목 ID",
  "기존 수량",
  "총량·가산",
  "공제",
  "정밀 계산값",
  "표시·연결 수량",
  "기존 대비",
  "판정",
  "상세 산식",
  "근거상태",
]];

const decimalsById = {
  "B1F-HALL-WALL-NET": 4,
  "B1F-KITCHEN-WALL-NET": 4,
  "B1F-PLASTER-WALL": 2,
  "B1F-FLOOR-AREA": 2,
  "1F-HALL-WALL-NET": 4,
  "1F-KITCHEN-WALL-NET": 4,
  "1F-PLASTER-WALL": 2,
  "1F-FLOOR-AREA": 2,
  "1F-PAINT-AREA": 2,
  "2F-MAIN-WALL-NET": 4,
  "2F-FLOOR-AREA": 2,
  "3F-MAIN-WALL-NET": 4,
  "3F-FLOOR-AREA": 2,
  "WINDOW-GLASS-AREA": 2,
  "STAIR-FINISH-AREA": 2,
  "TOILET-WATERPROOF-AREA": 1,
  "ROOF-WATERPROOF-AREA": 2,
  "EXTERNAL-FINISH-AREA": 2,
  "FINAL-CLEANING-AREA": 2,
};
const keepExisting = new Set([
  "B1F-PAINT-AUDIT",
  "EXTERNAL-SCAFFOLD-AREA",
]);
const checkRows = result.items.map((item) => {
  const formula = item.components
    .map(
      (component) =>
        `${component.role === "deduction" ? "− " : "+ "}${component.expression}`,
    )
    .join(" ")
    .replace(/^\+ /, "");
  let verdict = item.within_tolerance ? "산술 일치" : "차이 검토";
  if (item.id === "B1F-PAINT-AUDIT") verdict = "숨은 공제 53.1506㎡·연결 금지";
  if (item.id === "EXTERNAL-SCAFFOLD-AREA") {
    verdict = "산식 340.1890㎡·기존 340.18㎡ 유지";
  }
  if (item.id === "ROOF-WATERPROOF-AREA") {
    verdict = "산술 일치·14.00㎡ 공제 좌표 미폐합";
  }
  return [
    item.id,
    item.existing_quantity,
    null,
    null,
    null,
    null,
    null,
    verdict,
    formula,
    item.evidence_status,
  ];
});
const checkStart = 4;
const checkEnd = checkStart + checkRows.length - 1;
check.getRange(`A${checkStart}:J${checkEnd}`).values = checkRows;
check.getRange(`C${checkStart}:C${checkEnd}`).formulas = checkRows.map(
  (_, index) => {
    const row = checkStart + index;
    return [
      `=SUMIFS('상세산식'!$I$${detailStart}:$I$${detailEnd},'상세산식'!$B$${detailStart}:$B$${detailEnd},A${row},'상세산식'!$D$${detailStart}:$D$${detailEnd},"총량")+SUMIFS('상세산식'!$I$${detailStart}:$I$${detailEnd},'상세산식'!$B$${detailStart}:$B$${detailEnd},A${row},'상세산식'!$D$${detailStart}:$D$${detailEnd},"가산")`,
    ];
  },
);
check.getRange(`D${checkStart}:D${checkEnd}`).formulas = checkRows.map(
  (_, index) => {
    const row = checkStart + index;
    return [
      `=-SUMIFS('상세산식'!$I$${detailStart}:$I$${detailEnd},'상세산식'!$B$${detailStart}:$B$${detailEnd},A${row},'상세산식'!$D$${detailStart}:$D$${detailEnd},"공제")`,
    ];
  },
);
check.getRange(`E${checkStart}:E${checkEnd}`).formulas = checkRows.map(
  (_, index) => {
    const row = checkStart + index;
    return [`=C${row}-D${row}`];
  },
);
check.getRange(`F${checkStart}:F${checkEnd}`).formulas = result.items.map(
  (item, index) => {
    const row = checkStart + index;
    if (keepExisting.has(item.id)) return [`=B${row}`];
    const decimals = decimalsById[item.id] ?? 4;
    return [`=ROUND(E${row},${decimals})`];
  },
);
check.getRange(`G${checkStart}:G${checkEnd}`).formulas = checkRows.map(
  (_, index) => {
    const row = checkStart + index;
    return [`=F${row}-B${row}`];
  },
);

const issue = workbook.worksheets.add("보류항목");
issue.showGridLines = false;
issue.getRange("A1:G1").merge();
issue.getRange("A1").values = [["좌표 폐합·규격 확인 전 수량변경 보류항목"]];
issue.getRange("A2:G2").merge();
issue.getRange("A2").values = [[
  "아래 항목은 산식이 보이도록 공개하되, 근거가 닫히지 않았으므로 기존 최종값을 바꾸지 않는다.",
]];
issue.getRange("A3:G3").values = [[
  "항목",
  "기존값",
  "현재 재계산",
  "차이·미확인",
  "원인",
  "확정에 필요한 근거",
  "현재 처리",
]];
const issueRows = [
  [
    "B1F 내부 뿜칠 도장",
    154.1,
    207.2506,
    53.1506,
    "벽 130.2006 + 천장 77.0500과 기존값 사이 숨은 공제",
    "공제 부위명·면적·좌표",
    "기존 154.10 유지·연결 금지",
  ],
  [
    "외부 전·후면 비계",
    340.18,
    340.189,
    0.009,
    "15.605×10.900×2와 기재값의 절사 차이",
    "원시 치수 추가 자릿수 또는 절사 규칙",
    "기존 340.18 유지",
  ],
  [
    "옥상 방수 구조물 공제",
    14,
    14,
    null,
    "사진형상 추정 공제이며 좌표 다각형 미폐합",
    "계단실·구조물 폐합 좌표",
    "총 78.37 유지·공제상태 표시",
  ],
  [
    "1F 주방 DE-11",
    5.0512,
    5.0512,
    null,
    "상·하부 치수 합산값, 외곽 프레임 개구치수 재확인",
    "DE-11 외곽 개구 좌표·실측",
    "기존 공제값 유지",
  ],
  [
    "2F 바닥 치수면적",
    82.33,
    78.232,
    4.098,
    "도면 명기면적과 13.970×5.600 차이",
    "실 경계 폐합 좌표",
    "명기면적 82.33 우선",
  ],
  [
    "3F 바닥 치수면적",
    82.33,
    77.3094,
    5.0206,
    "도면 명기면적과 13.980×5.530 차이",
    "실 경계 폐합 좌표",
    "명기면적 82.33 우선",
  ],
  [
    "외벽 전·후면 개구부",
    183.81,
    183.81,
    null,
    "전면 1F 29.26㎡·후면 52.25㎡/30.00㎡가 집계값",
    "입면 개구부별 W×H×개소 좌표표",
    "면별 합계만 연결",
  ],
];
const issueStart = 4;
const issueEnd = issueStart + issueRows.length - 1;
issue.getRange(`A${issueStart}:G${issueEnd}`).values = issueRows;

const checkRowById = new Map(
  result.items.map((item, index) => [item.id, checkStart + index]),
);
const detailRangeById = new Map();
for (let index = 0; index < detailRows.length; index += 1) {
  const itemId = detailRows[index][1];
  const row = detailStart + index;
  const range = detailRangeById.get(itemId) ?? { start: row, end: row };
  range.end = row;
  detailRangeById.set(itemId, range);
}

const main = workbook.worksheets.getItem("수량산출서");
function linkMain(excelRow, itemId, noteOverride = null) {
  const checkRow = checkRowById.get(itemId);
  if (!checkRow) throw new Error(`Missing check row for ${itemId}`);
  const detailRange = detailRangeById.get(itemId);
  main.getRange(`G${excelRow}`).formulas = [[`='검증요약'!F${checkRow}`]];
  main.getRange(`H${excelRow}`).formulas = [[`='검증요약'!I${checkRow}`]];
  main.getRange(`K${excelRow}`).values = [[
    noteOverride ??
      `상세산식!A${detailRange.start}:L${detailRange.end} / 검증요약!A${checkRow}:J${checkRow}`,
  ]];
}

linkMain(8, "B1F-PLASTER-WALL");
linkMain(13, "B1F-FLOOR-AREA");
linkMain(14, "B1F-FLOOR-AREA");
linkMain(21, "1F-PLASTER-WALL");
linkMain(22, "1F-FLOOR-AREA", "1F 천장 명기면적 92.50㎡ / 상세산식 연결");
linkMain(23, "1F-FLOOR-AREA");
linkMain(24, "1F-FLOOR-AREA");
linkMain(25, "WINDOW-GLASS-AREA");
linkMain(48, "1F-PAINT-AREA");
linkMain(53, "STAIR-FINISH-AREA");
linkMain(55, "TOILET-WATERPROOF-AREA");
linkMain(57, "ROOF-WATERPROOF-AREA");
linkMain(60, "EXTERNAL-SCAFFOLD-AREA", "상세산식 재계산 340.1890㎡ / 기존 340.18㎡ 유지");
linkMain(61, "EXTERNAL-FINISH-AREA", "전면 95.97 + 후면 87.84 / 개구부별 분해 보류");
linkMain(65, "FINAL-CLEANING-AREA");
main.getRange("K15").values = [["보류항목!A4:G4 / 숨은 공제 53.1506㎡ 미확인"]];

for (const sheet of [detail, coords, check, issue]) {
  sheet.getRange("A1:L1").format = titleFormat;
}
detail.getRange("A3:L3").format = headerFormat;
coords.getRange("A2:I2").format = headerFormat;
check.getRange("A3:J3").format = headerFormat;
issue.getRange("A3:G3").format = headerFormat;

detail.getRange(`A3:L${detailEnd}`).format.wrapText = true;
coords.getRange(`A2:I${coordsEnd}`).format.wrapText = true;
check.getRange(`A3:J${checkEnd}`).format.wrapText = true;
issue.getRange(`A3:G${issueEnd}`).format.wrapText = true;
detail.getRange(`A3:L${detailEnd}`).format.borders = borderFormat;
coords.getRange(`A2:I${coordsEnd}`).format.borders = borderFormat;
check.getRange(`A3:J${checkEnd}`).format.borders = borderFormat;
issue.getRange(`A3:G${issueEnd}`).format.borders = borderFormat;

detail.getRange(`E${detailStart}:I${detailEnd}`).setNumberFormat("0.0000");
coords.getRange(`E${coordsStart}:H${coordsEnd}`).setNumberFormat("0.0000");
check.getRange(`B${checkStart}:G${checkEnd}`).setNumberFormat("0.0000");
issue.getRange(`B${issueStart}:D${issueEnd}`).setNumberFormat("0.0000");

for (const [address, width] of [
  ["A:A", 24],
  ["B:B", 25],
  ["C:C", 24],
  ["D:D", 10],
  ["E:G", 13],
  ["H:H", 34],
  ["I:J", 14],
  ["K:K", 54],
  ["L:L", 28],
]) {
  detail.getRange(address).format.columnWidth = width;
}
for (const [address, width] of [
  ["A:A", 22],
  ["B:B", 18],
  ["C:C", 42],
  ["D:D", 50],
  ["E:H", 14],
  ["I:I", 48],
]) {
  coords.getRange(address).format.columnWidth = width;
}
for (const [address, width] of [
  ["A:A", 28],
  ["B:G", 14],
  ["H:H", 30],
  ["I:I", 72],
  ["J:J", 34],
]) {
  check.getRange(address).format.columnWidth = width;
}
for (const [address, width] of [
  ["A:A", 28],
  ["B:D", 15],
  ["E:F", 46],
  ["G:G", 32],
]) {
  issue.getRange(address).format.columnWidth = width;
}

detail.getRange(`A4:L${detailEnd}`).format.rowHeight = 32;
coords.getRange(`A3:I${coordsEnd}`).format.rowHeight = 28;
check.getRange(`A4:J${checkEnd}`).format.rowHeight = 34;
issue.getRange(`A4:G${issueEnd}`).format.rowHeight = 42;
issue.getRange(`A${issueStart}:G${issueEnd}`).format.fill = "#FFF4E5";

detail.freezePanes.freezeRows(3);
coords.freezePanes.freezeRows(2);
check.freezePanes.freezeRows(3);
issue.freezePanes.freezeRows(3);

workbook.recalculate();
const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(outputPath);
console.log(
  JSON.stringify(
    {
      output: outputPath,
      detail_rows: detailRows.length,
      coordinate_rows: coordinateRows.length,
      check_rows: checkRows.length,
      sheets: workbook.worksheets.items.map((sheet) => sheet.name),
    },
    null,
    2,
  ),
);
