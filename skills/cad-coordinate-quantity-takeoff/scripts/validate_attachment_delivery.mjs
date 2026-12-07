import fs from "node:fs/promises";
import path from "node:path";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const [inputPath, gatePath, outputPath] = process.argv.slice(2);
if (!inputPath || !gatePath || !outputPath) {
  throw new Error(
    "Usage: node validate_attachment_delivery.mjs INPUT.xlsx GATE.json OUTPUT.json",
  );
}

const gate = JSON.parse(await fs.readFile(gatePath, "utf8"));
if (gate.schema !== "cmx.attachment-delivery-gate/1.0") {
  throw new Error(`Unsupported gate schema: ${gate.schema}`);
}

function parseLines(ndjson) {
  return ndjson
    .split(/\r?\n/)
    .filter((line) => line.trim().length > 0)
    .map((line) => JSON.parse(line));
}

function firstRegion(ndjson) {
  const region = parseLines(ndjson).find((item) => item.kind === "region");
  if (!region) throw new Error("Region inspection returned no region.");
  return region;
}

async function hasWorkbookMatch(workbook, searchTerm) {
  const result = await workbook.inspect({
    kind: "match",
    searchTerm,
    options: { useRegex: false, maxResults: 1000 },
    summary: `delivery gate search: ${searchTerm}`,
  });
  return parseLines(result.ndjson).some((item) => item.kind === "match");
}

const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(inputPath));
const sheetInspection = await workbook.inspect({
  kind: "sheet",
  include: "id,name",
  maxChars: 50000,
});
const sheets = parseLines(sheetInspection.ndjson).filter(
  (item) => item.kind === "sheet",
);
const targetSheet = sheets.find((item) => item.name === gate.sheet_name);
if (!targetSheet) {
  throw new Error(`Sheet not found: ${gate.sheet_name}`);
}

const targetRegionInspection = await workbook.inspect({
  kind: "region",
  sheetId: gate.sheet_name,
  range: gate.expected_address,
  maxChars: 1000000,
  tableMaxRows: gate.last_data_row + 1,
  tableMaxCols: 50,
  tableMaxCellChars: 10000,
});
const targetRegion = firstRegion(targetRegionInspection.ndjson);
const rows = targetRegion.preview || [];
const dataRows = rows.slice(gate.first_data_row - 1, gate.last_data_row);

const lineItemCount = dataRows.filter((row) => {
  const value = row?.[gate.number_column_index];
  if (typeof value === "number") return Number.isFinite(value);
  return typeof value === "string" && /^\d+$/.test(value.trim());
}).length;

const detailedFormulaCount = dataRows.filter((row) => {
  const value = row?.[gate.formula_column_index];
  return typeof value === "string" && value.trim().length > 0;
}).length;

const formulaText = dataRows
  .map((row) => row?.[gate.formula_column_index])
  .filter((value) => typeof value === "string")
  .join("\n");

const requiredTokenHits = {};
for (const token of gate.required_tokens || []) {
  requiredTokenHits[token] = await hasWorkbookMatch(workbook, token);
}

const forbiddenTokenHits = {};
for (const token of gate.forbidden_tokens || []) {
  forbiddenTokenHits[token] = await hasWorkbookMatch(workbook, token);
}

const requiredFormulaFragmentHits = {};
for (const fragment of gate.required_formula_fragments || []) {
  requiredFormulaFragmentHits[fragment] = formulaText.includes(fragment);
}

const errorScan = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 1000 },
  summary: "attachment delivery formula error scan",
});
const errorMatches = parseLines(errorScan.ndjson).filter(
  (item) => item.kind === "match",
);

const knownBadAddressHit = (gate.known_bad_addresses || []).includes(
  targetSheet.address,
);
const result = {
  schema: "cmx.attachment-delivery-gate-result/1.0",
  inputPath,
  gatePath,
  caseId: gate.case_id,
  sheetName: gate.sheet_name,
  actualAddress: targetSheet.address,
  expectedAddress: gate.expected_address,
  knownBadAddressHit,
  lineItemCount,
  expectedLineItems: gate.expected_line_items,
  detailedFormulaCount,
  minimumDetailedFormulaCells: gate.minimum_detailed_formula_cells,
  requiredTokenHits,
  forbiddenTokenHits,
  requiredFormulaFragmentHits,
  formulaErrors: errorMatches,
};

result.passed =
  result.actualAddress === result.expectedAddress &&
  !result.knownBadAddressHit &&
  result.lineItemCount === result.expectedLineItems &&
  result.detailedFormulaCount >= result.minimumDetailedFormulaCells &&
  Object.values(result.requiredTokenHits).every(Boolean) &&
  Object.values(result.forbiddenTokenHits).every((hit) => !hit) &&
  Object.values(result.requiredFormulaFragmentHits).every(Boolean) &&
  result.formulaErrors.length === 0;

await fs.mkdir(path.dirname(outputPath), { recursive: true });
await fs.writeFile(outputPath, JSON.stringify(result, null, 2), "utf8");
console.log(JSON.stringify(result, null, 2));
if (!result.passed) {
  process.exitCode = 1;
}
