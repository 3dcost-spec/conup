const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun,
  AlignmentType, BorderStyle, WidthType, ShadingType, VerticalAlign,
  PageNumber, Header, Footer, TabStopType,
} = require("docx");

/* ============================================================
   콘업 기술설명서 — Uber 흑백 미니멀 + 원본 사진 복원 (목표 10p)
   ============================================================ */
const C = { ink:"000000", body:"5E5E5E", mute:"AFAFAF", hair:"E2E2E2", soft:"EFEFEF", softer:"F3F3F3", white:"FFFFFF" };
const FONT = "Pretendard";
const PAGE_W = 11906, PAGE_H = 16838;
const M = { top: 1560, right: 1500, bottom: 1440, left: 1500 };
const CW = PAGE_W - M.left - M.right; // 8906

// 페이지 수 튜닝 스케일 (이미지 폭 배율)
const SCALE = Number(process.env.SCALE || 1.0);
const px = (mm) => Math.round(mm * 3.7795 * SCALE);
const dxa = (p) => p * 15; // px -> DXA

const NONE = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const hair = (sz = 4) => ({ style: BorderStyle.SINGLE, size: sz, color: C.hair });
const noB = { top: NONE, bottom: NONE, left: NONE, right: NONE };

function run(text, o = {}) {
  return new TextRun({ text, font: FONT, size: o.size || 21, bold: o.bold || false, color: o.color || C.ink, characterSpacing: o.cs });
}
const body = (text, o = {}) => new Paragraph({
  spacing: { line: 312, after: o.after != null ? o.after : 150, before: o.before || 0 },
  alignment: o.align || AlignmentType.JUSTIFIED,
  children: Array.isArray(text) ? text : [run(text, { color: o.color || C.body, size: o.size, bold: o.bold })],
});
const eyebrow = (text, o = {}) => new Paragraph({
  spacing: { after: o.after != null ? o.after : 60 }, alignment: o.align || AlignmentType.LEFT,
  children: [run(text, { size: 16, bold: true, color: o.color || C.mute, cs: 36 })],
});
const section = (no, title) => new Paragraph({
  spacing: { before: 340, after: 190 },
  border: { bottom: { style: BorderStyle.SINGLE, size: 8, color: C.ink, space: 8 } },
  children: [run(no + "  ", { size: 26, bold: true, color: C.ink }), run(title, { size: 26, bold: true, color: C.ink })],
});
const sub = (title) => new Paragraph({ spacing: { before: 210, after: 100 }, children: [run(title, { size: 22, bold: true, color: C.ink })] });
const note = (text) => new Paragraph({ spacing: { before: 70, after: 0, line: 296 }, children: [run(text, { size: 17, color: C.mute })] });
const spacer = (h) => new Paragraph({ spacing: { after: h }, children: [run("", { size: 2 })] });
const cap = (text) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 50, after: 60 }, children: [run(text, { size: 15, color: C.mute, cs: 10 })] });
const bullet = (lines) => lines.map((ln) => new Paragraph({
  spacing: { after: 80, line: 304 }, indent: { left: 300, hanging: 220 },
  children: [run("·  ", { color: C.ink, bold: true }), ...(Array.isArray(ln) ? ln : [run(ln, { color: C.body })])],
}));

/* ---------- 이미지 ---------- */
const imgData = (f) => fs.readFileSync("img/" + f);
const imgType = (f) => (f.endsWith(".png") ? "png" : "jpg");
function imageFull(file, wmm, o = {}) {
  const w = px(wmm), h = Math.round(w * (o.ratio || 9 / 16));
  return new Paragraph({ alignment: o.align || AlignmentType.CENTER, spacing: { before: o.before != null ? o.before : 120, after: o.after != null ? o.after : 120 },
    children: [new ImageRun({ type: imgType(file), data: imgData(file), transformation: { width: w, height: h }, altText: { title: file, description: file, name: file } })] });
}
function imageRow(files, wEachmm, o = {}) {
  const gap = o.gap || 160, wpx = px(wEachmm), hpx = Math.round(wpx * (o.ratio || 9 / 16)), cwid = dxa(wpx);
  const widths = [], cells = [];
  files.forEach((f, i) => {
    if (i > 0) { widths.push(gap); cells.push(new TableCell({ width: { size: gap, type: WidthType.DXA }, borders: noB, children: [new Paragraph("")] })); }
    widths.push(cwid);
    cells.push(new TableCell({ width: { size: cwid, type: WidthType.DXA }, borders: noB, margins: { top: 0, bottom: 0, left: 0, right: 0 },
      children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new ImageRun({ type: imgType(f), data: imgData(f), transformation: { width: wpx, height: hpx }, altText: { title: f, description: f, name: f } })] })] }));
  });
  return new Table({ alignment: AlignmentType.CENTER, width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA }, columnWidths: widths,
    rows: [new TableRow({ cantSplit: true, children: cells })] });
}

/* ---------- 표 ---------- */
function cellParas(content, o = {}) {
  const lines = Array.isArray(content) ? content : [content];
  return lines.map((ln, i) => new Paragraph({ alignment: o.align || AlignmentType.LEFT, spacing: { line: 264, after: i === lines.length - 1 ? 0 : 50 },
    children: Array.isArray(ln) ? ln : [run(ln, { size: o.size || 18, bold: o.bold, color: o.color || C.ink })] }));
}
function cell(content, o = {}) {
  return new TableCell({ width: { size: o.width, type: WidthType.DXA },
    borders: o.borders || { top: hair(), bottom: hair(), left: hair(), right: hair() },
    shading: o.fill ? { fill: o.fill, type: ShadingType.CLEAR } : undefined,
    margins: o.margins || { top: 88, bottom: 88, left: 140, right: 140 }, verticalAlign: o.valign || VerticalAlign.CENTER, children: cellParas(content, o) });
}
const headerRow = (labels, widths) => new TableRow({ cantSplit: true, children: labels.map((tx, i) => cell(tx, { width: widths[i], fill: C.soft, bold: true })) });
const row = (cells, widths) => new TableRow({ cantSplit: true, children: cells.map((c, i) => {
  const o = typeof c === "object" && !Array.isArray(c) ? c : { v: c };
  return cell(o.v, { width: widths[i], bold: o.bold, color: o.color, align: o.align || AlignmentType.LEFT });
}) });
const table = (rows, widths) => new Table({ width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA }, columnWidths: widths, rows });

function blackBand(eb, lines) {
  const kids = [ new Paragraph({ spacing: { after: 90 }, children: [run(eb, { size: 16, bold: true, color: C.white, cs: 36 })] }),
    ...lines.map((ln, i) => new Paragraph({ spacing: { line: 318, after: i === lines.length - 1 ? 0 : 80 }, children: Array.isArray(ln) ? ln : [run(ln, { size: 21, color: C.white })] })) ];
  return new Table({ width: { size: CW, type: WidthType.DXA }, columnWidths: [CW],
    rows: [new TableRow({ cantSplit: true, children: [new TableCell({ width: { size: CW, type: WidthType.DXA }, borders: noB,
      shading: { fill: C.ink, type: ShadingType.CLEAR }, margins: { top: 300, bottom: 300, left: 330, right: 330 }, children: kids })] })] });
}
function kpiStrip(items) {
  const gap = 200, w = Math.floor((CW - gap * (items.length - 1)) / items.length), widths = [], children = [];
  items.forEach((it, i) => {
    if (i > 0) { widths.push(gap); children.push(new TableCell({ width: { size: gap, type: WidthType.DXA }, borders: noB, children: [new Paragraph("")] })); }
    widths.push(w);
    children.push(new TableCell({ width: { size: w, type: WidthType.DXA }, borders: { top: hair(), bottom: hair(), left: hair(), right: hair() }, shading: { fill: C.softer, type: ShadingType.CLEAR },
      margins: { top: 180, bottom: 180, left: 160, right: 160 }, children: [
        new Paragraph({ spacing: { after: 36 }, children: [run(it.label, { size: 16, bold: true, color: C.mute, cs: 22 })] }),
        new Paragraph({ spacing: { after: 28 }, children: [run(it.value, { size: 44, bold: true, color: C.ink })] }),
        new Paragraph({ children: [run(it.note, { size: 16, color: C.body })] }) ] }));
  });
  return new Table({ width: { size: CW, type: WidthType.DXA }, columnWidths: widths, rows: [new TableRow({ cantSplit: true, children })] });
}

/* ============================================================ */
const ch = [];

/* 표지 — 히어로(image1) → 타이틀 → 로고(image2) → 부제 */
ch.push(imageFull("image1.jpeg", 156, { before: 0, after: 150 }));
ch.push(eyebrow("2026 스마트건설 챌린지  ·  도로 분야  ·  기술설명서", { after: 120 }));
ch.push(new Paragraph({ spacing: { after: 40, line: 360 }, children: [run("콘업(CONUP)", { size: 48, bold: true, color: C.ink })] }));
ch.push(imageFull("image2.png", 40, { ratio: 475 / 1351, align: AlignmentType.LEFT, before: 30, after: 110 }));
ch.push(new Paragraph({ spacing: { after: 70, line: 320 }, children: [run("토목 현장 실시간 디지털·AI 검측 플랫폼", { size: 25, bold: true, color: C.ink })] }));
ch.push(new Paragraph({ spacing: { after: 200, line: 300 }, children: [run("“AI 시대의 검측 패러다임 전환, 종이에서 데이터로”", { size: 21, color: C.body })] }));
{
  const w = [1860, CW - 1860];
  ch.push(table([
    headerRow(["구분", "내용"], w),
    row(["기술명", "콘업(CONUP) — 모바일·태블릿 기반 공사관리(검측) 플랫폼"], w),
    row(["출품 분야", "도로 분야 스마트 기술 (설계–시공–유지관리 전반의 생산성·안전성 향상)"], w),
    row(["대표 기관", "㈜씨엠엑스 │ 대표 이기상"], w),
    row(["핵심 가치", "현장 검측의 실시간 전자화 + AI 자동 검측보고서로 부실시공·검측 부실의 근원적 방지"], w),
    row(["검증 이력", "ICT 기술마켓 인증기술(2023) · 신안산선 · GTX-B(2-2) 공공 실증 · 부산롯데타워"], w),
  ], w));
}
ch.push(spacer(280));
ch.push(blackBand("핵심 요약  ·  SUMMARY", [
  "콘업은 종이 검측을 실시간 디지털·AI 검측으로 전환하는 모바일 공사관리 플랫폼이다.",
  "현장에서 검측이 즉시 전자문서로 생성·전송되고, AI가 검측보고서 초안까지 자동으로 작성한다.",
  "‘사후에 맞추던’ 검측을 ‘현장에서 동시에 완성되는’ 검측으로 바꿔, 부실시공·검측 부실을 근원에서 차단한다.",
]));

/* Ⅰ 추진 배경 */
ch.push(section("01", "추진 배경 — 왜 지금, 도로·토목 검측의 패러다임 전환인가"));
ch.push(sub("반복되는 토목 구조물 사고, 그 공통분모는 ‘검측의 부실’이다"));
ch.push(body("2025년부터 2026년까지 국내 핵심 인프라 현장에서 구조적 사고가 잇따랐다. 주목할 점은 기술력이 부족한 영세 현장이 아니라, 국내 굴지의 시공사가 시공한 대형 도로·교량 현장이라는 사실이다. 사고의 근원은 ‘기술의 부재’가 아니라 ‘관리·검증의 공백’이었다. 네 사건의 공통분모는 분명하다. ‘검측을 했다’는 기록은 있으나, 실제 시공과 실시간으로 맞물리지 못한 ‘종이 서류’가 사고를 걸러내지 못했다."));
{
  const w = [2050, 3380, CW - 2050 - 3380];
  ch.push(table([
    headerRow(["사고 사례 / 시기", "핵심 내용", "드러난 검측·부실감리 문제"], w),
    row(["GTX-A 삼성역 철근누락 (2026)", "지하 5층 승강장 기둥 80본 중 50본에서 주철근 누락(약 2,750개소·약 178t). 2열 배근 위치에 1열만 시공", "검측 보고서 전 항목 ‘적합’ 처리, 오류 인지부터 상급기관 보고까지 약 6개월 지연"], w),
    row(["세종–포천(안성) 청룡천교 (2025.2)", "거더 설치 중 붕괴, 작업자 4명 사망·6명 중경상. 전도방지장치 임의 제거", "특별점검 14건 적발 — 안전관리 미흡, 콘크리트 압축강도 품질시험 일부 누락, 불법하도급 등"], w),
    row(["부산 에코델타시티 평강천교 (2026.6)", "상판 지지 거더 10개 연쇄 붕괴, 하청 작업자 2명 부상", "구조물 설치 상태·안전수칙 준수 여부 등 현장 관리·감독 실태 조사 대상"], w),
    row(["부산 반얀트리 화재 (2025)", "공정률 약 91% 상태에서 ‘공사 완료’ 허위 보고로 사용승인, 6명 사망", "검사조서·감리보고서가 현장조사를 대신 — 종이 서류만으로 준공 통과"], w),
  ], w));
}
ch.push(sub("‘스마트건설의 역설’ — 안전 솔루션은 늘었는데 중대재해는 줄지 않았다"));
ch.push(body("지난 수년간 건설현장에는 CCTV·IoT 센서·AI 안전모 등 다양한 스마트건설 기술이 도입되었다. 그러나 투자는 대부분 ‘안전관리(사람의 행동 감시)’에 집중되었고, 정작 사고의 근원인 ‘품질·시공 적정성 검증(검측)’은 여전히 종이 한 장에 머물러 있다. 그 결과 중대재해는 기대만큼 줄지 않았고, 실시간 품질 검증의 공백은 그대로 노출되었다.", { after: 80 }));
ch.push(imageFull("image3.jpeg", 150));
ch.push(spacer(80));
ch.push(blackBand("문제의 본질  ·  종이 검측이라는 구조", [
  "검측과 시공이 분리된다 — 시공은 일정대로 진행되고, 검측 서류는 사후에 ‘만들어야 하는 종이’로 따라간다.",
  "기록의 즉시성이 없다 — 음주단속은 1980년대부터 측정 즉시 데이터가 남지만, 구조물 검측은 아직 ‘사진 찍고 도장 찍으면 끝’이다.",
  [run("바꿔야 할 것은 사람이 아니라 도구다.", { size: 21, bold: true, color: C.white })],
]));

/* Ⅱ 기술 개요 */
ch.push(section("02", "기술 개요 — 콘업(CONUP)이란"));
ch.push(body("콘업은 현장 기술자가 스마트폰·태블릿으로 검측을 수행하는 즉시, 그 결과가 도면 대조·사진·위치·시각·작성자 정보와 함께 전자문서로 생성되어 발주처 서버로 전송되고, AI가 검측보고서 초안까지 자동으로 작성하는 모바일 기반 공사관리(검측) 플랫폼이다. 국내 최초로 수기식 시공 검측을 전자문서화한 SaaS형 건설협업툴로서, ‘사후에 맞추던’ 검측을 ‘현장에서 동시에 완성되는’ 검측으로 전환한다.", { after: 60 }));
ch.push(imageFull("image4.jpeg", 150));

/* Ⅲ 패러다임 전환 */
ch.push(section("03", "패러다임 전환 — 종이 검측에서 실시간 디지털·AI 검측으로"));
ch.push(body("패러다임 전환이란 한 시대를 지배하던 기본 틀이 바뀌는 것이다. 톨게이트에 멈춰 티켓을 뽑던 방식이 하이패스로 바뀌었듯, 강제가 아니라 ‘더 정확하고 더 편해서’ 현장이 먼저 택할 때 변화는 가장 빠르고 단단하다. 콘업은 검측의 표준을 종이에서 디지털·AI로 바꾼다.", { after: 150 }));
{
  const w = [1680, 3400, CW - 1680 - 3400];
  ch.push(table([
    headerRow(["구분", "기존 종이 검측", "콘업 실시간 디지털·AI 검측"], w),
    row(["기록 시점", "검측 후 사무실에서 사후 작성 (시공과 분리)", "현장에서 즉시 생성·전송 (시공과 동시)"], w),
    row(["도면 대조", "하드카피 도면 육안 의존", "태블릿 도면 위 부위별 대조·표시"], w),
    row(["증빙", "사진·도장, 위·변조·누락 가능", "사진+위치+시각+작성자 메타데이터 고정"], w),
    row(["보고서 작성", "수기·반복 작업(수 시간)", "AI 자동 검측보고서 초안 생성"], w),
    row(["전달", "스캔·하드카피 송수신", "발주처 서버 실시간 동기화"], w),
    row(["데이터", "서류철로 사장", "생애주기 빅데이터로 자산화"], w),
  ], w));
}
ch.push(imageFull("image5.jpeg", 150));

/* Ⅳ 핵심 기술 구성 */
ch.push(section("04", "핵심 기술 구성 — 4대 기능"));
ch.push(body("콘업은 ‘현장 기술자가 가장 먼저 손에 쥐는 AI 검측 도구’를 지향한다. 핵심 기능은 네 가지로 구성된다.", { after: 150 }));
{
  const w = [2150, 3350, CW - 2150 - 3350];
  ch.push(table([
    headerRow(["기능", "핵심 동작", "현장 효과"], w),
    row(["① 실시간 전자검측", "태블릿 도면 위에서 부위별 검측·체크리스트 입력, 사진·위치·시각·작성자 자동 기록", "검측과 시공이 실시간으로 맞물려 누락·오류를 그 자리에서 차단"], w),
    row(["② AI 자동 검측보고서", "입력된 검측 데이터로 검측조서·보고서 초안을 AI가 자동 생성", "보고서 작성 잡무 대폭 절감, 기술자는 ‘검사’ 본업에 집중"], w),
    row(["③ 데이터 자산화·이력관리", "검측·품질·안전·공법 정보를 메타데이터로 축적, 발주처 서버 실시간 동기화", "구조물 생애주기 빅데이터로 자산화, 준공 후 유지관리까지 연계"], w),
    row(["④ 협업·증빙", "시공사–감리–발주처 동일 데이터 공유, 변경 이력 추적", "‘나는 최선을 다했다’를 증명하는 객관적 기록 — 현장을 지키는 방패"], w),
  ], w));
}
ch.push(note("AI 자동 검측보고서의 효과: 1개 구간 검측은 통상 약 3시간(준비 30분 + 검사 90분 + 보고서 작성 60분)이 소요된다. AI가 보고서를 자동 생성하면 작성 시간을 크게 줄여, 서류에 묶였던 시간을 ‘검사’ 본업으로 되돌린다."));
ch.push(imageFull("image6.jpeg", 150, { before: 130 }));

/* Ⅴ 도로 분야 특화 + 갤러리 */
ch.push(section("05", "도로 분야 특화 적용"));
ch.push(body("콘업은 도로·토목 구조물의 검측 특성에 맞춰 적용된다. 특히 이번 사고들에서 드러난 ‘배근·구조물 설치·품질시험’의 실시간 검증 공백을 정조준한다.", { after: 150 }));
{
  const w = [2000, 3350, CW - 2000 - 3350];
  ch.push(table([
    headerRow(["특화 영역", "검측 포인트", "해결하는 문제"], w),
    row(["철근배근 검측", "배근 규격·간격·열수(2열/1열)·정착길이를 도면과 부위별로 대조·사진 고정", "GTX 삼성역형 철근 누락·오시공의 실시간 차단"], w),
    row(["교량·터널·옹벽 검측", "거더 설치 상태, 전도방지·받침, 콘크리트 타설·양생 단계별 확인", "청룡천교·에코델타시티형 구조물 설치 부실 조기 포착"], w),
    row(["도로포장·다짐 품질", "다짐도·포장 두께·평탄성 등 품질시험 결과를 현장에서 즉시 전자 기록", "압축강도·품질시험 누락(안성 사례) 방지, 품질 데이터 추적"], w),
  ], w));
}
ch.push(eyebrow("현장 적용 화면  ·  GALLERY", { before: 200, after: 110 }));
ch.push(imageFull("image7.jpeg", 150, { before: 0, after: 130 }));
ch.push(imageRow(["image8.jpeg", "image9.jpeg"], 70, { after: 0 }));
ch.push(spacer(120));
ch.push(imageRow(["image10.jpeg", "image11.jpeg"], 70));
ch.push(spacer(120));
ch.push(imageRow(["image12.jpeg", "image13.jpeg", "image14.jpeg"], 46));
ch.push(spacer(120));
ch.push(imageFull("image15.jpeg", 150, { before: 60 }));

/* Ⅵ 적용 효과 */
ch.push(section("06", "적용 효과 — 설계·시공·유지관리 전반의 생산성·안전성"));
ch.push(kpiStrip([
  { label: "업무 프로세스·시간", value: "50%", note: "단축 · 공공 실증 검증" },
  { label: "핵심 기능", value: "4대", note: "전자검측·AI·자산화·협업" },
  { label: "스마트건설 챌린지", value: "2년", note: "연속 수상 · 2023·2024" },
]));
ch.push(spacer(180));
{
  const w = [1500, CW - 1500];
  ch.push(table([
    headerRow(["구분", "효과"], w),
    row(["정량 효과", ["· 공사관리 업무 프로세스·단계·시간 각 50% 단축(서울도시기반시설본부 실증 검증)", "· AI 자동 보고서로 검측 1건당 보고서 작성시간 대폭 절감", "· 검측–시공 실시간 연동으로 오시공·누락의 사전 차단"]], w),
    row(["정성 효과", ["· 안전성: 부실시공·검측 부실의 근원적 예방, 중대재해·구조물 사고 리스크 저감", "· 투명성: 위·변조 불가한 실시간 기록으로 검측의 신뢰 회복", "· 책임 증빙: 기술자의 성실한 노력을 데이터로 증명", "· 자산화: 검측 빅데이터가 유지관리·분쟁 대응의 근거로 축적"]], w),
  ], w));
}
ch.push(imageFull("image16.jpeg", 150, { before: 140 }));

/* Ⅶ 기술 성숙도 및 검증 */
ch.push(section("07", "기술 성숙도 및 검증"));
ch.push(body("콘업은 아이디어 단계가 아니라 이미 현장에서 가동·검증된 기술이다.", { after: 150 }));
{
  const w = [2000, CW - 2000];
  ch.push(table([
    headerRow(["검증 항목", "내용"], w),
    row(["국내 최초", "수기식 시공 검측(시공확인)을 모바일 기반으로 전자문서화한 공사관리 플랫폼"], w),
    row(["법·제도 부합", "전자문서법(2020.12.10 시행) 부합 · 국가건설기준 KCS 10 10 05(공사일반) 부합"], w),
    row(["공인 인증", "ICT 기술마켓 인증기술 지정(2023.08.04) — 인증 협의체에 한국도로공사(EX) 포함"], w),
    row(["수상 이력", "스마트건설 챌린지 2년 연속 수상(2023·2024)"], w),
    row(["공공 실증", "서울도시기반시설본부 실증테스트베드 검증(2021.5): 업무 프로세스·단계·시간 각 50% 단축"], w),
    row(["지식재산", "현장 부위별 사진촬영·상태입력·조회 등 핵심 구현기술 특허 보유"], w),
  ], w));
}
ch.push(spacer(110));
ch.push(...bullet([
  [run("검증 완료 — 실증·인증: ", { bold: true, color: C.ink }), run("서울도시기반시설본부 실증테스트베드 검증, ICT 기술마켓 인증기술 지정(협의체에 한국도로공사 포함).", { color: C.body })],
  [run("제도 적합 — 법·기준 부합: ", { bold: true, color: C.ink }), run("전자문서법 및 국가건설기준 KCS 10 10 05(공사일반) 부합, 특허 보유.", { color: C.body })],
  [run("방향 일치 — 정책 정합성: ", { bold: true, color: C.ink }), run("GTX-B 노선 등에 디지털 검측 도입이 추진되는 흐름과 부합 — ‘결과를 바꾸려면 방법을 바꿔라’.", { color: C.body })],
]));
ch.push(imageRow(["image17.jpeg", "image11.jpeg"], 70, { gap: 200 }));

/* Ⅷ 향후 발전방향 */
ch.push(section("08", "향후 발전방향"));
ch.push(...bullet([
  [run("AI 도면–현장 자동 대조: ", { bold: true, color: C.ink }), run("촬영 이미지와 설계도면을 AI가 대조해 배근·치수 이상을 자동 1차 점검(로드맵).", { color: C.body })],
  [run("이상 감지·예측: ", { bold: true, color: C.ink }), run("검측 빅데이터 기반으로 부실·하자 패턴을 사전 경보(로드맵).", { color: C.body })],
  [run("발주처 대시보드 고도화: ", { bold: true, color: C.ink }), run("현장별 검측 현황·리스크를 실시간 가시화하여 감독 기관의 즉시 검증 지원.", { color: C.body })],
]));
ch.push(imageRow(["image18.jpeg", "image19.jpeg"], 70, { before: 100, gap: 200 }));
ch.push(spacer(180));
ch.push(blackBand("맺으며", [[run("GTX ‘이전’과 ‘이후’의 종이서류 검측은 달라져야 한다.", { size: 24, bold: true, color: C.white })]]));

/* 조립 */
const doc = new Document({
  styles: { default: { document: { run: { font: FONT, size: 21, color: C.ink } } } },
  sections: [{
    properties: { page: { size: { width: PAGE_W, height: PAGE_H }, margin: M } },
    headers: { default: new Header({ children: [new Paragraph({
      border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: C.hair, space: 6 } },
      tabStops: [{ type: TabStopType.RIGHT, position: CW }],
      children: [run("콘업(CONUP) 기술설명서", { size: 15, color: C.mute }), run("\t2026 스마트건설 챌린지 · 도로 분야", { size: 15, color: C.mute })],
    })] }) },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
      children: [new TextRun({ font: FONT, size: 16, color: C.mute, children: [PageNumber.CURRENT] })] })] }) },
    children: ch,
  }],
});
Packer.toBuffer(doc).then((buf) => { fs.writeFileSync("콘업_기술설명서_미니멀_사진.docx", buf); console.log("WROTE", buf.length, "SCALE", SCALE); });
