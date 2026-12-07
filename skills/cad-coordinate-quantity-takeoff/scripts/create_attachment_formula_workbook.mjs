import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const [inputPath, mappingPath, outputPath, previewDir] = process.argv.slice(2);
if (!inputPath || !mappingPath || !outputPath || !previewDir) {
  throw new Error(
    "Usage: create_attachment_formula_workbook.mjs INPUT.xlsx MAP.json OUTPUT.xlsx PREVIEW_DIR",
  );
}

const mapping = JSON.parse(await fs.readFile(mappingPath, "utf8"));
if (mapping.schema !== "cmx.attachment-formula-map/1.0") {
  throw new Error(`Unsupported mapping schema: ${mapping.schema}`);
}

const sheetName = mapping.sheet_name || "수량산출서";
const quantityColumn = mapping.quantity_column || "G";
const formulaColumn = mapping.formula_column || "H";
const formulas = mapping.formulas || [];
if (!Array.isArray(formulas) || formulas.length === 0) {
  throw new Error("Mapping contains no formulas.");
}
const lastRow =
  mapping.last_row ||
  Math.max(100, ...formulas.map((entry) => Number(entry.row) || 0));

await fs.mkdir(previewDir, { recursive: true });

const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(inputPath));
const sheet = workbook.worksheets.getItem(sheetName);

const quantityBefore = (
  await workbook.inspect({
    kind: "region",
    sheetId: sheetName,
    range: `${quantityColumn}1:${quantityColumn}${lastRow}`,
    maxChars: 100000,
    tableMaxRows: lastRow,
    tableMaxCols: 1,
    tableMaxCellChars: 100,
  })
).ndjson;

for (const entry of formulas) {
  const row = Number(entry.row);
  if (!Number.isInteger(row) || row < 1 || !entry.formula_text) {
    throw new Error(`Invalid mapping entry: ${JSON.stringify(entry)}`);
  }

  const cell = sheet.getRange(`${formulaColumn}${row}`);
  cell.values = [[String(entry.formula_text)]];
  cell.format.wrapText = true;
  cell.format.horizontalAlignment = "left";
  cell.format.verticalAlignment = "top";

  const lineCount = String(entry.formula_text).split("\n").length;
  const rowHeight =
    entry.row_height || Math.max(64, Math.min(390, lineCount * 15));
  sheet.getRange(`A${row}:P${row}`).format.rowHeight = rowHeight;
}

sheet.getRange(`${formulaColumn}1:${formulaColumn}${lastRow}`).format.columnWidth =
  mapping.formula_column_width || 82;

const quantityAfter = (
  await workbook.inspect({
    kind: "region",
    sheetId: sheetName,
    range: `${quantityColumn}1:${quantityColumn}${lastRow}`,
    maxChars: 100000,
    tableMaxRows: lastRow,
    tableMaxCols: 1,
    tableMaxCellChars: 100,
  })
).ndjson;

if (quantityBefore !== quantityAfter) {
  throw new Error(`${quantityColumn} quantity column changed.`);
}

const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(outputPath);

const verified = await SpreadsheetFile.importXlsx(await FileBlob.load(outputPath));
const errors = await verified.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 1000 },
  summary: "attachment formula workbook error scan",
});
console.log(errors.ndjson);

const sheetInfo = await verified.inspect({ kind: "sheet", include: "id,name" });
const sheetLines = sheetInfo.ndjson
  .split(/\r?\n/)
  .filter(Boolean)
  .map((line) => JSON.parse(line))
  .filter((item) => item.kind === "sheet");

for (const info of sheetLines) {
  const match = /^([A-Z]+)(\d+):([A-Z]+)(\d+)$/.exec(info.address || "");
  if (!match) continue;
  const [, startCol, startRowRaw, endCol, endRowRaw] = match;
  const startRow = Number(startRowRaw);
  const endRow = Number(endRowRaw);
  const chunkSize = 20;

  for (let chunkStart = startRow; chunkStart <= endRow; chunkStart += chunkSize) {
    const chunkEnd = Math.min(endRow, chunkStart + chunkSize - 1);
    const range = `${startCol}${chunkStart}:${endCol}${chunkEnd}`;
    const image = await verified.render({
      sheetName: info.name,
      range,
      scale: 0.85,
      format: "png",
    });
    const safeName = info.name.replace(/[<>:"/\\|?*]/g, "_");
    await fs.writeFile(
      `${previewDir}/${safeName}_${String(chunkStart).padStart(4, "0")}-${String(chunkEnd).padStart(4, "0")}.png`,
      new Uint8Array(await image.arrayBuffer()),
    );
  }
}

console.log(
  JSON.stringify({
    outputPath,
    editedFormulaCells: formulas.length,
    quantitiesPreserved: true,
    renderedSheets: sheetLines.map((sheetInfo) => sheetInfo.name),
  }),
);
