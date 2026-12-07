#!/usr/bin/env node
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { FileBlob, SpreadsheetFile } = require("@oai/artifact-tool");

const [inputPath, outputPath] = process.argv.slice(2);
if (!inputPath || !outputPath) {
  throw new Error("Usage: create_linked_workbook.mjs INPUT.xlsx OUTPUT.xlsx");
}

const input = await FileBlob.load(inputPath);
const workbook = await SpreadsheetFile.importXlsx(input);

for (const name of ["상세산식", "좌표원장", "검증요약"]) {
  const old = workbook.worksheets.getItemOrNullObject(name);
  if (!old.isNullObject) old.delete();
}

const detail = workbook.worksheets.add("상세산식");
detail.showGridLines = false;
detail.getRange("A1:L1").merge();
detail.getRange("A1").values = [["B1F 좌표·도면 기반 상세 산식 원장"]];
detail.getRange("A2:L2").merge();
detail.getRange("A2").values = [[
  "총벽면적 → 개구부 공제 → 순면적 순서로 계산하며, 복원 치수와 직접 확인 치수를 구분한다."
]];
detail.getRange("A3:L3").values = [[
  "구성요소 ID", "상위 항목", "구성요소", "구분", "치수1(m)", "면수·개소", "치수2·높이(m)",
  "사람용 산식", "계산값", "단위", "좌표·출처", "근거상태"
]];
detail.getRange("A4:L28").values = [
  ["HALL-WALL-LONG", "B1F-HALL-WALL-NET", "홀 장변 벽 2면", "총량", 9.38, 2, 2.95, "9.380 × 2면 × 2.950", null, "㎡", "FL-01 / CH bbox 1114.5037,268.7905,1135.0059,276.9135", "9.380m 원점 재검토"],
  ["HALL-WALL-SHORT", "B1F-HALL-WALL-NET", "홀 단변 벽 2면", "총량", 6.31, 2, 2.95, "6.310 × 2면 × 2.950", null, "㎡", "FL-01 / 우측 전체높이 6,310 / CH 2950", "도면 표기 대응"],
  ["HALL-DE09-SLIDING", "B1F-HALL-WALL-NET", "DE-09 미닫이창", "공제", 2.51, 2, 1.41, "− 2.510 × 1.410 × 2개소", null, "㎡", "실별_문창호_대조표_20260725.md", "문창호표 확인"],
  ["HALL-DE09-CASEMENT", "B1F-HALL-WALL-NET", "DE-09 여닫이창", "공제", 0.42, 1, 1.41, "− 0.420 × 1.410 × 1개소", null, "㎡", "실별_문창호_대조표_20260725.md", "문창호표 확인"],
  ["KITCHEN-WALL-LONG", "B1F-KITCHEN-WALL-NET", "주방 장변 벽 2면", "총량", 4.96, 2, 2.5, "4.960 × 2면 × 2.500", null, "㎡", "FL-01 / CH bbox 1140.4158,268.7905,1160.9180,276.9135", "4.960m 원점 재검토"],
  ["KITCHEN-WALL-SHORT", "B1F-KITCHEN-WALL-NET", "주방 단변 벽 2면", "총량", 4.1, 2, 2.5, "4.100 × 2면 × 2.500", null, "㎡", "FL-01 / CH 2500", "4.100m 원점 재검토"],
  ["FLOOR-HALL", "B1F-FLOOR-AREA", "HALL 명기면적", "총량", 56.69, 1, 1, "56.690", null, "㎡", "FL-01 word bbox 1097.08,300.5905", "명기면적 확인"],
  ["FLOOR-KITCHEN", "B1F-FLOOR-AREA", "KITCHEN 명기면적", "총량", 20.36, 1, 1, "20.360", null, "㎡", "FL-01 word bbox 1096.96,331.3105", "명기면적 확인"],
  ["GLASS-DE09-SLIDING", "WINDOW-GLASS-AREA", "DE-09 미닫이창", "총량", 2.51, 2, 1.41, "2.510 × 1.410 × 2개소", null, "㎡", "문창호 대조표 B1F 홀", "확인"],
  ["GLASS-DE09-CASEMENT", "WINDOW-GLASS-AREA", "DE-09 여닫이창", "총량", 0.42, 1, 1.41, "0.420 × 1.410 × 1개소", null, "㎡", "문창호 대조표 B1F 홀", "확인"],
  ["GLASS-DE10", "WINDOW-GLASS-AREA", "DE-10 홀 연속창", "총량", 10.7, 1, 1.72, "10.700 × 1.720 × 1개소", null, "㎡", "문창호 대조표 1F 홀", "확인"],
  ["GLASS-DE11", "WINDOW-GLASS-AREA", "DE-11 오픈키친창", "총량", 3.08, 1, 1.64, "3.080 × 1.640 × 1개소", null, "㎡", "문창호 대조표 1F 주방", "높이 재확인"],
  ["STAIR-TREAD-RISER", "STAIR-FINISH-AREA", "디딤판·챌판", "총량", 62, 0.45, 1.45, "62단 × 0.450 × 1.450", null, "㎡", "기존 수량산출서 NO.50", "기존 산식 전개"],
  ["STAIR-LANDING", "STAIR-FINISH-AREA", "계단참", "총량", 7.78, 1, 1, "7.780", null, "㎡", "기존 수량산출서 NO.50", "기존 산식 전개"],
  ["TOILET-15F-FLOOR", "TOILET-WATERPROOF-AREA", "1.5F 화장실 바닥", "총량", 2.16, 1, 1.12, "2.160 × 1.120", null, "㎡", "정밀검토보고서 6.1", "확인"],
  ["TOILET-25F-FLOOR", "TOILET-WATERPROOF-AREA", "2.5F 화장실 바닥", "총량", 2.18, 1, 1.11, "2.180 × 1.110", null, "㎡", "평면 2.29m와 입면 2.18m 충돌", "재확인"],
  ["TOILET-35F-FLOOR", "TOILET-WATERPROOF-AREA", "3.5F 화장실 바닥", "총량", 2.25, 1, 1.11, "2.250 × 1.110", null, "㎡", "정밀검토보고서 6.1", "확인"],
  ["TOILET-VERTICAL", "TOILET-WATERPROOF-AREA", "3개소 수직부 방수", "총량", 19.86, 1, 0.3, "(6.560+6.580+6.720) × 0.300", null, "㎡", "둘레합 19.860m", "치켜올림 높이 재확인"],
  ["ROOF-GROSS", "ROOF-WATERPROOF-AREA", "옥상 총면적", "총량", 92.37, 1, 1, "92.370", null, "㎡", "FL-05 word bbox 1096.84,280.6705", "명기면적 확인"],
  ["ROOF-STRUCTURE", "ROOF-WATERPROOF-AREA", "계단실·구조물", "공제", 14, 1, 1, "− 14.000", null, "㎡", "사진형상 추정 공제", "좌표 폐합 필요"],
  ["SCAFFOLD-FRONT-REAR", "EXTERNAL-SCAFFOLD-AREA", "전면·후면 비계", "총량", 15.605, 2, 10.9, "15.605 × 10.900 × 2면", null, "㎡", "기존 수량산출서 NO.57", "기재값과 0.009㎡ 불일치"],
  ["EXTERNAL-FRONT", "EXTERNAL-FINISH-AREA", "외벽 전면", "총량", 95.97, 1, 1, "95.970", null, "㎡", "기존 수량산출서 NO.58", "면별 세부공제 필요"],
  ["EXTERNAL-REAR", "EXTERNAL-FINISH-AREA", "외벽 후면", "총량", 87.84, 1, 1, "87.840", null, "㎡", "기존 수량산출서 NO.58", "면별 세부공제 필요"],
  ["CLEAN-B1F", "FINAL-CLEANING-AREA", "B1F 청소면적", "총량", 77.05, 1, 1, "77.050", null, "㎡", "FL-01 명기면적", "확인"],
  ["CLEAN-1F", "FINAL-CLEANING-AREA", "1F 청소면적", "총량", 92.5, 1, 1, "92.500", null, "㎡", "FL-02 명기면적", "확인"],
];
detail.getRange("I4:I28").formulas = [
  ["=E4*F4*G4"],
  ["=E5*F5*G5"],
  ["=-E6*F6*G6"],
  ["=-E7*F7*G7"],
  ["=E8*F8*G8"],
  ["=E9*F9*G9"],
  ["=E10*F10*G10"],
  ["=E11*F11*G11"],
  ["=E12*F12*G12"],
  ["=E13*F13*G13"],
  ["=E14*F14*G14"],
  ["=E15*F15*G15"],
  ["=E16*F16*G16"],
  ["=E17*F17*G17"],
  ["=E18*F18*G18"],
  ["=E19*F19*G19"],
  ["=E20*F20*G20"],
  ["=E21*F21*G21"],
  ["=E22*F22*G22"],
  ["=-E23*F23*G23"],
  ["=E24*F24*G24"],
  ["=E25*F25*G25"],
  ["=E26*F26*G26"],
  ["=E27*F27*G27"],
  ["=E28*F28*G28"],
];

const coords = workbook.worksheets.add("좌표원장");
coords.showGridLines = false;
coords.getRange("A1:H1").merge();
coords.getRange("A1").values = [["도면 좌표·출처 원장"]];
coords.getRange("A2:H2").values = [[
  "출처 ID", "종류", "도면·페이지", "객체·문자", "X0", "TOP/Y0", "X1", "BOTTOM/Y1"
]];
coords.getRange("A3:H9").values = [
  ["SRC-DXF-220624", "DXF", "220624 최종도면", "SHA256 5711ee85370c9685b1f381ea4970ff181dd67d6b3e39910995dd5c29c3f1ab73", null, null, null, null],
  ["SRC-PDF-FL01", "PDF vector", "준공도서 p.3 FL-01", "CH 2950", 1114.5037, 268.7905, 1135.0059, 276.9135],
  ["SRC-PDF-FL01", "PDF vector", "준공도서 p.3 FL-01", "CH 2500", 1140.4158, 268.7905, 1160.9180, 276.9135],
  ["SRC-PDF-FL01", "PDF vector", "준공도서 p.3 FL-01", "HALL 56.69㎡", 1097.08, 300.5905, null, null],
  ["SRC-PDF-FL01", "PDF vector", "준공도서 p.3 FL-01", "KITCHEN 20.36㎡", 1096.96, 331.3105, null, null],
  ["SRC-MD-OPENING", "MD", "문창호 대조표", "DE-09 미닫이 2.510×1.410×2", null, null, null, null],
  ["SRC-MD-OPENING", "MD", "문창호 대조표", "DE-09 여닫이 0.420×1.410×1", null, null, null, null],
];

const check = workbook.worksheets.add("검증요약");
check.showGridLines = false;
check.getRange("A1:I1").merge();
check.getRange("A1").values = [["기존값 ↔ 상세산식 연결 검증"]];
check.getRange("A2:I2").merge();
check.getRange("A2").values = [[
  "기존 최종값을 보존하면서 하위 산식 셀로 연결했다. 좌표 원점이 미확정인 치수는 수량 변경 대상에서 제외한다."
]];
check.getRange("A3:I3").values = [[
  "항목 ID", "기존 수량", "총량", "공제", "정밀 계산값", "표시 수량", "기존 대비", "판정", "상세 산식"
]];
check.getRange("A4:I14").values = [
  ["B1F-HALL-WALL-NET", 84.9006, null, null, null, null, null, null, "(9.380×2×2.950)+(6.310×2×2.950)−(2.510×1.410×2)−(0.420×1.410×1)"],
  ["B1F-KITCHEN-WALL-NET", 45.3, null, null, null, null, null, null, "(4.960×2×2.500)+(4.100×2×2.500)"],
  ["B1F-PLASTER-WALL", 130.2, null, null, null, null, null, null, "B1F 홀 순면적 + B1F 주방 순면적"],
  ["B1F-FLOOR-AREA", 77.05, null, null, null, null, null, null, "HALL 56.690 + KITCHEN 20.360"],
  ["WINDOW-GLASS-AREA", 31.13, null, null, null, null, null, null, "DE-09 미닫이 + DE-09 여닫이 + DE-10 + DE-11"],
  ["STAIR-FINISH-AREA", 48.24, null, null, null, null, null, null, "62×0.450×1.450 + 계단참 7.780"],
  ["TOILET-WATERPROOF-AREA", 13.3, null, null, null, null, null, null, "2.160×1.120 + 2.180×1.110 + 2.250×1.110 + 19.860×0.300"],
  ["ROOF-WATERPROOF-AREA", 78.37, null, null, null, null, null, null, "옥상 92.370 − 구조물 14.000"],
  ["EXTERNAL-SCAFFOLD-AREA", 340.18, null, null, null, null, null, null, "15.605×10.900×2 = 340.1890㎡"],
  ["EXTERNAL-FINISH-AREA", 183.81, null, null, null, null, null, null, "전면 95.970 + 후면 87.840"],
  ["FINAL-CLEANING-AREA", 169.55, null, null, null, null, null, null, "B1F 77.050 + 1F 92.500"],
];
check.getRange("C4:C5").formulas = [
  ['=SUMIFS(\'상세산식\'!$I$4:$I$28,\'상세산식\'!$B$4:$B$28,A4,\'상세산식\'!$D$4:$D$28,"총량")'],
  ['=SUMIFS(\'상세산식\'!$I$4:$I$28,\'상세산식\'!$B$4:$B$28,A5,\'상세산식\'!$D$4:$D$28,"총량")'],
];
check.getRange("D4:D5").formulas = [
  ['=-SUMIFS(\'상세산식\'!$I$4:$I$28,\'상세산식\'!$B$4:$B$28,A4,\'상세산식\'!$D$4:$D$28,"공제")'],
  ['=-SUMIFS(\'상세산식\'!$I$4:$I$28,\'상세산식\'!$B$4:$B$28,A5,\'상세산식\'!$D$4:$D$28,"공제")'],
];
check.getRange("E4:E5").formulas = [["=C4-D4"], ["=C5-D5"]];
check.getRange("F4:F5").formulas = [["=E4"], ["=E5"]];
check.getRange("C6:E6").formulas = [["=E4+E5", "=0", "=C6-D6"]];
check.getRange("F6").formulas = [["=ROUND(E6,1)"]];
check.getRange("C7:E7").formulas = [[
  '=SUMIFS(\'상세산식\'!$I$4:$I$28,\'상세산식\'!$B$4:$B$28,A7)',
  "=0",
  "=C7-D7",
]];
check.getRange("F7").formulas = [["=E7"]];
check.getRange("G4:G7").formulas = [["=F4-B4"], ["=F5-B5"], ["=F6-B6"], ["=F7-B7"]];
check.getRange("H4:H7").formulas = [
  ['=IF(ABS(G4)<=0.0001,"일치","차이 검토")'],
  ['=IF(ABS(G5)<=0.0001,"일치","차이 검토")'],
  ['=IF(ABS(G6)<=0.001,"표시단위 일치","차이 검토")'],
  ['=IF(ABS(G7)<=0.0001,"일치","차이 검토")'],
];
check.getRange("C8:C14").formulas = [
  ['=SUMIFS(\'상세산식\'!$I$4:$I$28,\'상세산식\'!$B$4:$B$28,A8,\'상세산식\'!$D$4:$D$28,"총량")'],
  ['=SUMIFS(\'상세산식\'!$I$4:$I$28,\'상세산식\'!$B$4:$B$28,A9,\'상세산식\'!$D$4:$D$28,"총량")'],
  ['=SUMIFS(\'상세산식\'!$I$4:$I$28,\'상세산식\'!$B$4:$B$28,A10,\'상세산식\'!$D$4:$D$28,"총량")'],
  ['=SUMIFS(\'상세산식\'!$I$4:$I$28,\'상세산식\'!$B$4:$B$28,A11,\'상세산식\'!$D$4:$D$28,"총량")'],
  ['=SUMIFS(\'상세산식\'!$I$4:$I$28,\'상세산식\'!$B$4:$B$28,A12,\'상세산식\'!$D$4:$D$28,"총량")'],
  ['=SUMIFS(\'상세산식\'!$I$4:$I$28,\'상세산식\'!$B$4:$B$28,A13,\'상세산식\'!$D$4:$D$28,"총량")'],
  ['=SUMIFS(\'상세산식\'!$I$4:$I$28,\'상세산식\'!$B$4:$B$28,A14,\'상세산식\'!$D$4:$D$28,"총량")'],
];
check.getRange("D8:D14").formulas = [
  ['=-SUMIFS(\'상세산식\'!$I$4:$I$28,\'상세산식\'!$B$4:$B$28,A8,\'상세산식\'!$D$4:$D$28,"공제")'],
  ['=-SUMIFS(\'상세산식\'!$I$4:$I$28,\'상세산식\'!$B$4:$B$28,A9,\'상세산식\'!$D$4:$D$28,"공제")'],
  ['=-SUMIFS(\'상세산식\'!$I$4:$I$28,\'상세산식\'!$B$4:$B$28,A10,\'상세산식\'!$D$4:$D$28,"공제")'],
  ['=-SUMIFS(\'상세산식\'!$I$4:$I$28,\'상세산식\'!$B$4:$B$28,A11,\'상세산식\'!$D$4:$D$28,"공제")'],
  ['=-SUMIFS(\'상세산식\'!$I$4:$I$28,\'상세산식\'!$B$4:$B$28,A12,\'상세산식\'!$D$4:$D$28,"공제")'],
  ['=-SUMIFS(\'상세산식\'!$I$4:$I$28,\'상세산식\'!$B$4:$B$28,A13,\'상세산식\'!$D$4:$D$28,"공제")'],
  ['=-SUMIFS(\'상세산식\'!$I$4:$I$28,\'상세산식\'!$B$4:$B$28,A14,\'상세산식\'!$D$4:$D$28,"공제")'],
];
check.getRange("E8:E14").formulas = [["=C8-D8"], ["=C9-D9"], ["=C10-D10"], ["=C11-D11"], ["=C12-D12"], ["=C13-D13"], ["=C14-D14"]];
check.getRange("F8:F14").formulas = [["=ROUND(E8,2)"], ["=ROUND(E9,2)"], ["=ROUND(E10,1)"], ["=E11"], ["=B12"], ["=E13"], ["=E14"]];
check.getRange("G8:G14").formulas = [["=F8-B8"], ["=F9-B9"], ["=F10-B10"], ["=F11-B11"], ["=E12-B12"], ["=F13-B13"], ["=F14-B14"]];
check.getRange("H8:H14").formulas = [
  ['=IF(ABS(G8)<=0.01,"반올림 일치","차이 검토")'],
  ['=IF(ABS(G9)<=0.01,"반올림 일치","차이 검토")'],
  ['=IF(ABS(G10)<=0.01,"반올림 일치","차이 검토")'],
  ['=IF(ABS(G11)<=0.0001,"산술 일치·공제 추정","차이 검토")'],
  ['=IF(ABS(G12)<=0.001,"일치","기재 산식 불일치·기존값 유지")'],
  ['=IF(ABS(G13)<=0.0001,"합계 일치·세부공제 필요","차이 검토")'],
  ['=IF(ABS(G14)<=0.0001,"일치","차이 검토")'],
];

const main = workbook.worksheets.getItem("수량산출서");
main.getRange("G8").formulas = [["='검증요약'!F6"]];
main.getRange("H8").formulas = [[
  '="B1F 홀 "&TEXT(\'검증요약\'!F4,"0.0000")&" + 주방 "&TEXT(\'검증요약\'!F5,"0.0000")&" (상세산식 시트 연결)"'
]];
main.getRange("K8").values = [["상세산식!A4:L9 / 좌표원장 / 실별_문창호_대조표"]];
main.getRange("G13").formulas = [["='검증요약'!F7"]];
main.getRange("H13").formulas = [['="B1F HALL "&TEXT(\'상세산식\'!I10,"0.00")&" + KITCHEN "&TEXT(\'상세산식\'!I11,"0.00")']];
main.getRange("G14").formulas = [["='검증요약'!F7"]];
main.getRange("H14").formulas = [['="B1F HALL "&TEXT(\'상세산식\'!I10,"0.00")&" + KITCHEN "&TEXT(\'상세산식\'!I11,"0.00")']];
main.getRange("G25").formulas = [["='검증요약'!F8"]];
main.getRange("H25").values = [["DE-09(7.6704)+DE-10(18.4040)+DE-11(5.0512) = 31.1256 → 31.13"]];
main.getRange("K25").values = [["상세산식!A12:L15 / 문창호 대조표"]];
main.getRange("G53").formulas = [["='검증요약'!F9"]];
main.getRange("H53").values = [["62단×0.450×1.450 + 계단참 7.780 = 48.235 → 48.24"]];
main.getRange("K53").values = [["상세산식!A16:L17"]];
main.getRange("G55").formulas = [["='검증요약'!F10"]];
main.getRange("H55").values = [["1.5F 2.160×1.120 + 2.5F 2.180×1.110 + 3.5F 2.250×1.110 + 수직부 19.860×0.300"]];
main.getRange("K55").values = [["상세산식!A18:L21 / 2.5F 폭 재확인"]];
main.getRange("G57").formulas = [["='검증요약'!F11"]];
main.getRange("H57").values = [["FL-05 옥상 92.370 − 계단실·구조물 추정 14.000 = 78.370"]];
main.getRange("K57").values = [["상세산식!A22:L23 / 공제영역 좌표 폐합 필요"]];
main.getRange("G60").formulas = [["='검증요약'!F12"]];
main.getRange("H60").values = [["15.605×10.900×2 = 340.189(재계산) / 기존 340.18 유지"]];
main.getRange("K60").values = [["상세산식!A24:L24 / 산식 불일치 검토"]];
main.getRange("G61").formulas = [["='검증요약'!F13"]];
main.getRange("H61").values = [["외벽 전면 95.970 + 후면 87.840 = 183.810"]];
main.getRange("K61").values = [["상세산식!A25:L26 / 면별 개구부 공제 추가 필요"]];
main.getRange("G65").formulas = [["='검증요약'!F14"]];
main.getRange("H65").values = [["B1F 77.050 + 1F 92.500 = 169.550"]];
main.getRange("K65").values = [["상세산식!A27:L28 / FL-01·FL-02"]];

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
for (const sheet of [detail, coords, check]) {
  sheet.getRange("A1:L1").format = titleFormat;
}
detail.getRange("A3:L3").format = headerFormat;
coords.getRange("A2:H2").format = headerFormat;
check.getRange("A3:I3").format = headerFormat;
detail.getRange("A1:L28").format.wrapText = true;
coords.getRange("A1:H9").format.wrapText = true;
check.getRange("A1:I14").format.wrapText = true;
detail.getRange("E4:I28").setNumberFormat("0.0000");
coords.getRange("E3:H9").setNumberFormat("0.0000");
check.getRange("B4:G14").setNumberFormat("0.0000");

const widths = [
  [detail, [["A:A", 22], ["B:B", 24], ["C:C", 22], ["D:D", 10], ["E:G", 13], ["H:H", 30], ["I:J", 12], ["K:K", 48], ["L:L", 22]]],
  [coords, [["A:A", 20], ["B:B", 16], ["C:C", 24], ["D:D", 52], ["E:H", 15]]],
  [check, [["A:A", 28], ["B:G", 14], ["H:H", 18], ["I:I", 70]]],
];
for (const [sheet, specs] of widths) {
  for (const [address, width] of specs) sheet.getRange(address).format.columnWidth = width;
}
detail.freezePanes.freezeRows(3);
coords.freezePanes.freezeRows(2);
check.freezePanes.freezeRows(3);

workbook.recalculate();
const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(outputPath);
console.log(JSON.stringify({ output: outputPath, sheets: workbook.worksheets.items.map((s) => s.name) }, null, 2));
