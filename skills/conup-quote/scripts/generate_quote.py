#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""콘업 견적서 생성기 (zip-XML 직접 편집 방식).

openpyxl은 셀 안에 박힌 이미지(richData), 도형(drawing), 미디어를 저장 시 삭제한다.
견적서 양식에는 A1 로고 이미지(셀 내장)와 G3 아래 검은 줄(도형)이 들어 있으므로,
openpyxl로 다시 저장하면 이 요소들이 사라진다. 그래서 본 스크립트는 xlsx(zip)를 직접
열어, 바꿔야 할 셀이 들어 있는 sheet1.xml과 날짜 서식이 든 styles.xml만 문자열 치환하고,
나머지(이미지·도형·richData·rels 등)는 원본 그대로 다시 압축한다.

치환 대상 (그 외 모든 것은 원본 그대로):
  A3=현장명_콘업 견적서 / A4=Invoice No.+날짜+현장명 / G4=회사명
  B7=월단가 / D7=개월 / E7=금액수식 캐시 / E11·E12·E13 캐시 갱신
  G7=오늘 날짜(서식 yyyy-mm-dd → 2026-06-05) / A16=사용인원 / A17=태블릿
"""
import argparse
import json
import os
import re
import zipfile
from datetime import datetime, date

SHEET = "xl/worksheets/sheet1.xml"
STYLES = "xl/styles.xml"


def xesc(t):
    return (t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def num(v):
    iv = int(round(v))
    return str(iv) if abs(v - iv) < 1e-9 else repr(v)


def inline(ref, style, text):
    return ('<c r="%s" s="%s" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>'
            % (ref, style, xesc(text)))


def replace_cell(xml, ref, new_el):
    """r="ref" 셀 한 칸을 통째로 new_el로 치환."""
    pat = re.compile(r'<c r="%s"(?: [^>]*)?(?:/>|>.*?</c>)' % re.escape(ref), re.S)
    new_xml, n = pat.subn(new_el.replace("\\", "\\\\"), xml, count=1)
    if n != 1:
        raise RuntimeError("셀 %s 치환 실패 (matched=%d)" % (ref, n))
    return new_xml


def excel_serial(d):
    return (d - date(1899, 12, 30)).days


def generate(params, template_path, outdir):
    raw_date = str(params.get("date") or "").strip()
    d = datetime.strptime(raw_date, "%Y%m%d").date() if raw_date else date.today()
    ymd = d.strftime("%Y%m%d")
    ymd_dash = d.strftime("%Y-%m-%d")  # 파일 표시용은 아님, 서식이 표시 담당

    site = str(params["site_name"]).strip()
    company = str(params["company"]).strip()
    price = int(params["price_per_month"])
    months = int(params["months"])
    user_count = str(params["user_count"]).strip()
    try:
        extra = int(params.get("extra_support", 0) or 0)
    except (TypeError, ValueError):
        extra = 0
    tablet = int(params["tablet_count"])

    amount = price * months
    vat = amount * 0.1
    total = amount + vat
    serial = excel_serial(d)

    note16 = "1) 콘업 사용 인원 %s" % user_count
    if extra > 0:
        note16 += ", 사용인원 %d인 추가지원" % extra
    note17 = "2) 태블릿 %d대 지원" % tablet
    a4 = "Invoice No.\n%s_%s_콘업 견적서" % (ymd, site)

    with zipfile.ZipFile(template_path) as z:
        names = z.namelist()
        data = {n: z.read(n) for n in names}
        infos = {n: z.getinfo(n) for n in names}

    sheet = data[SHEET].decode("utf-8")
    sheet = replace_cell(sheet, "A3", inline("A3", "45", site + "_콘업 견적서"))
    sheet = replace_cell(sheet, "A4", inline("A4", "39", a4))
    sheet = replace_cell(sheet, "G4", inline("G4", "19", company))
    sheet = replace_cell(sheet, "B7", '<c r="B7" s="42"><v>%d</v></c>' % price)
    sheet = replace_cell(sheet, "D7", '<c r="D7" s="43"><v>%d</v></c>' % months)
    sheet = replace_cell(sheet, "E7", '<c r="E7" s="44"><f>D7*B7</f><v>%s</v></c>' % num(amount))
    sheet = replace_cell(sheet, "E11", '<c r="E11" s="11"><f>E7</f><v>%s</v></c>' % num(amount))
    sheet = replace_cell(sheet, "E12", '<c r="E12" s="13"><f>E11*0.1</f><v>%s</v></c>' % num(vat))
    sheet = replace_cell(sheet, "E13", '<c r="E13" s="16"><f>SUM(E11:E12)</f><v>%s</v></c>' % num(total))
    sheet = replace_cell(sheet, "G7", '<c r="G7" s="14"><v>%d</v></c>' % serial)
    sheet = replace_cell(sheet, "A16", inline("A16", "7", note16))
    sheet = replace_cell(sheet, "A17", inline("A17", "7", note17))
    data[SHEET] = sheet.encode("utf-8")

    # G7 날짜 서식: cellXfs 인덱스 14가 쓰는 numFmtId(14, mm-dd-yy)를
    # 커스텀 yyyy-mm-dd(=2026-06-05)로 교체. style 14는 G7~G10만 사용(나머지 빈칸).
    styles = data[STYLES].decode("utf-8")
    if 'numFmtId="179"' not in styles:
        styles = re.sub(r'(<numFmts count=")(\d+)(">)',
                        lambda m: '%s%d%s<numFmt numFmtId="179" formatCode="yyyy\\-mm\\-dd"/>'
                                  % (m.group(1), int(m.group(2)) + 1, m.group(3)),
                        styles, count=1)
        # cellXfs 14번째 xf의 numFmtId="14" → 179 (quotePrefix 포함된 그 항목)
        styles = styles.replace(
            '<xf numFmtId="14" fontId="13" fillId="0" borderId="0" xfId="0" quotePrefix="1"',
            '<xf numFmtId="179" fontId="13" fillId="0" borderId="0" xfId="0" quotePrefix="1"',
            1)
    data[STYLES] = styles.encode("utf-8")

    os.makedirs(outdir, exist_ok=True)
    out_path = os.path.join(outdir, "%s_%s_콘업 견적서.xlsx" % (ymd, site))
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        for n in names:
            zi = zipfile.ZipInfo(n, date_time=infos[n].date_time)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = infos[n].external_attr
            z.writestr(zi, data[n])
    return out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--params", required=True)
    ap.add_argument("--template", default=None)
    ap.add_argument("--outdir", default=".")
    args = ap.parse_args()
    template = args.template
    if template is None:
        here = os.path.dirname(os.path.abspath(__file__))
        template = os.path.join(here, "..", "assets", "template.xlsx")
    with open(args.params, encoding="utf-8") as f:
        params = json.load(f)
    print("생성 완료: " + generate(params, template, args.outdir))


if __name__ == "__main__":
    main()
