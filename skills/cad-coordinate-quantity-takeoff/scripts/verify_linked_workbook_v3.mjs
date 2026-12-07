#!/usr/bin/env node
import { createRequire } from "node:module";
import { promises as fs } from "node:fs";
import path from "node:path";

const require = createRequire(import.meta.url);
const { FileBlob, SpreadsheetFile } = require("@oai/artifact-tool");

const [inputPath, outputDir] = process.argv.slice(2);
if (!inputPath || !outputDir) {
  throw new Error(
    "Usage: verify_linked_workbook_v3.mjs INPUT.xlsx OUTPUT_DIR",
  );
}

const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(inputPath));
await fs.mkdir(outputDir, { recursive: true });

const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 300 },
  summary: "final formula error scan",
});
console.log(errors.ndjson);

for (const [sheetId, range] of [
  ["수량산출서", "A1:P79"],
  ["상태 요약", "A1:H30"],
  ["상세산식", "A1:L53"],
  ["좌표원장", "A1:I62"],
  ["검증요약", "A1:J24"],
  ["보류항목", "A1:G10"],
]) {
  const region = await workbook.inspect({
    kind: "region",
    sheetId,
    range,
    maxChars: 6000,
    tableMaxRows: 12,
    tableMaxCols: 12,
    tableMaxCellChars: 120,
  });
  console.log(region.ndjson);
  const preview = await workbook.render({
    sheetName: sheetId,
    range,
    scale: sheetId === "수량산출서" ? 0.7 : 0.9,
    format: "png",
  });
  const safeName = sheetId.replace(/\s+/g, "_");
  await fs.writeFile(
    path.join(outputDir, `v3_${safeName}.png`),
    new Uint8Array(await preview.arrayBuffer()),
  );
}

console.log(
  JSON.stringify({
    workbook: inputPath,
    sheets: workbook.worksheets.items.map((sheet) => sheet.name),
    outputDir,
  }),
);
