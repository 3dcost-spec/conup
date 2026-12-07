#!/usr/bin/env python3
"""
팩스표지 자동 생성 스크립트 (이기상 감정인 표준 양식 — 템플릿 박제 방식 v3)

사용자 검수본 templates/fax_cover_template.xlsx 를 그대로 박제한다.
템플릿은 셀 내장 이미지(B2='FAX' 로고, G28=이미지)를 rich value 로 포함하므로
openpyxl 저장 시 이미지가 손상된다. 따라서 openpyxl 을 쓰지 않고
xl/worksheets/sheet1.xml 의 값 셀만 inline string 으로 직접 치환하여
서식·병합·셀내장이미지·폰트를 100% 보존한다.

값 셀: C8=법원, C9=재판부, C10=사건번호, C11=팩스번호, F11=TEL,
       C7=발송일자(기본 공란 유지), C13/C14/C15=첨부목록(옵션).
"""

import argparse
import json
import os
import re
import zipfile
from datetime import date

SHEET_XML = "xl/worksheets/sheet1.xml"


def _default_template_path() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.normpath(os.path.join(here, "..", "templates", "fax_cover_template.xlsx"))


def _xml_escape(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def _strip_t(attrs: str) -> str:
    return re.sub(r'\s+t="[^"]*"', "", attrs)


def _inject(xml: str, ref: str, value: str) -> str:
    if value is None:
        value = ""
    esc = _xml_escape(str(value))
    inline = '<is><t xml:space="preserve">%s</t></is>' % esc
    pat_empty = re.compile(r'<c r="%s"([^>/]*)/>' % re.escape(ref))
    if pat_empty.search(xml):
        return pat_empty.sub(
            lambda m: '<c r="%s"%s t="inlineStr">%s</c>' % (ref, _strip_t(m.group(1)), inline),
            xml, count=1)
    pat_full = re.compile(r'<c r="%s"([^>]*)>.*?</c>' % re.escape(ref), re.DOTALL)
    if pat_full.search(xml):
        return pat_full.sub(
            lambda m: '<c r="%s"%s t="inlineStr">%s</c>' % (ref, _strip_t(m.group(1)), inline),
            xml, count=1)
    return xml


def from_fee_config(fee_config: dict) -> dict:
    court = (fee_config.get("court") or "").replace("귀중", "").strip()
    return {
        "court": court, "department": "", "recipient_fax": "", "recipient_tel": "",
        "case_no": fee_config.get("case_no", ""), "attachments": [], "send_date": "",
    }


def build_fax_cover(template_path: str, output_path: str, data: dict) -> None:
    court = data.get("court") or ""
    dept = data.get("department") or ""
    case_no = data.get("case_no") or ""
    rfax = data.get("recipient_fax") or ""
    rtel = data.get("recipient_tel") or ""
    if dept and court.endswith(dept):
        court = court[:-len(dept)].strip()
    attachments = data.get("attachments") or []
    if isinstance(attachments, str):
        attachments = [a.strip() for a in attachments.split(",") if a.strip()]
    send_date = (data.get("send_date") or "").strip()
    date_str = None
    if send_date:
        try:
            d = date.fromisoformat(send_date)
            date_str = "%d 년     %d 월     %d 일" % (d.year, d.month, d.day)
        except Exception:
            date_str = send_date

    with zipfile.ZipFile(template_path, "r") as z:
        names = z.namelist()
        xml = z.read(SHEET_XML).decode("utf-8")
        xml = _inject(xml, "C8", court)
        xml = _inject(xml, "C9", dept)
        xml = _inject(xml, "C10", case_no)
        xml = _inject(xml, "C11", rfax)
        xml = _inject(xml, "F11", rtel)
        if date_str is not None:
            xml = _inject(xml, "C7", date_str)
        for ref, att in zip(["C13", "C14", "C15"], attachments):
            xml = _inject(xml, ref, att)
        with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as out:
            for n in names:
                out.writestr(n, xml.encode("utf-8") if n == SHEET_XML else z.read(n))


def main():
    p = argparse.ArgumentParser(description="팩스표지 생성 (템플릿 박제 v3)")
    p.add_argument("--template")
    p.add_argument("--output", required=True)
    p.add_argument("--config")
    p.add_argument("--court", default="")
    p.add_argument("--department", default="")
    p.add_argument("--recipient-fax", default="")
    p.add_argument("--recipient-tel", default="")
    p.add_argument("--case-no", default="")
    p.add_argument("--attachments", default="")
    p.add_argument("--send-date", default="")
    args = p.parse_args()

    template = args.template or _default_template_path()
    if not os.path.exists(template):
        raise FileNotFoundError("팩스표지 템플릿을 찾을 수 없습니다: %s" % template)

    if args.config:
        with open(args.config, "r", encoding="utf-8") as f:
            data = from_fee_config(json.load(f))
    else:
        data = {"court": "", "department": "", "recipient_fax": "", "recipient_tel": "",
                "case_no": "", "attachments": [], "send_date": ""}

    if args.court: data["court"] = args.court
    if args.department: data["department"] = args.department
    if args.recipient_fax: data["recipient_fax"] = args.recipient_fax
    if args.recipient_tel: data["recipient_tel"] = args.recipient_tel
    if args.case_no: data["case_no"] = args.case_no
    if args.attachments:
        data["attachments"] = [a.strip() for a in args.attachments.split(",") if a.strip()]
    if args.send_date: data["send_date"] = args.send_date

    build_fax_cover(template, args.output, data)
    print(json.dumps({"output": args.output, "data": data}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
