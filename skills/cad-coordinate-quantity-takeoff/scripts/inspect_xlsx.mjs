#!/usr/bin/env node
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { FileBlob, SpreadsheetFile } = require("@oai/artifact-tool");

const inputPath = process.argv[2];
const sheetName = process.argv[3];
const range = process.argv[4] ?? "A1:Z120";
if (!inputPath) {
  throw new Error("Usage: inspect_xlsx.mjs INPUT.xlsx [SHEET] [RANGE]");
}

const input = await FileBlob.load(inputPath);
const workbook = await SpreadsheetFile.importXlsx(input);
const summary = await workbook.inspect({
  kind: "workbook,sheet,table",
  maxChars: 12000,
  tableMaxRows: 12,
  tableMaxCols: 12,
  tableMaxCellChars: 120,
});
console.log(summary.ndjson);

if (sheetName) {
  const region = await workbook.inspect({
    kind: "region",
    sheetId: sheetName,
    range,
    maxChars: 30000,
    tableMaxRows: 120,
    tableMaxCols: 26,
    tableMaxCellChars: 200,
  });
  console.log(region.ndjson);
  const formulas = await workbook.inspect({
    kind: "formula",
    sheetId: sheetName,
    range,
    maxChars: 15000,
    options: { maxResults: 500 },
  });
  console.log(formulas.ndjson);
}
