#!/usr/bin/env python3
"""
감정서 납품 대외공문 자동 생성기
──────────────────────────────
CMX 대외공문 템플릿(.docx)을 복제하여 사건번호·법원·날짜를 치환하고,
DOCX + PDF를 출력한다.

사용법 A (직접 지정):
  python generate_letter.py \
    --case-number "2024가합79871" \
    --court "서울중앙지방법원 민사50부" \
    --date "2026-05-15" \
    --doc-seq 8 \
    --output-dir /path/to/output

사용법 B (PDF에서 자동 추출):
  python generate_letter.py \
    --pdf /path/to/감정신청서.pdf \
    --date "2026-05-15" \
    --output-dir /path/to/output
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import date, datetime
from pathlib import Path


# ── 템플릿 위치 ──
SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
TEMPLATE_PATH = SKILL_DIR / "assets" / "template_base.docx"


# ── 법원 패턴 ──
# 감정신청서/감정서 PDF에서 법원명을 추출하기 위한 패턴
COURT_PATTERNS = [
    # "서울중앙지방법원 민사50부" 형태
    r'([가-힣]+지방법원\s*[가-힣]*지원?\s*(?:민사|형사|가사|행정|파산)?\s*\d*\s*(?:부|단독|합의부)?)',
    # "수원지방법원 안양지원" 형태
    r'([가-힣]+지방법원\s+[가-힣]+지원)',
    # "서울중앙지방법원" 단독
    r'([가-힣]+지방법원)',
]

# 사건번호 패턴: 2024가합79871, 2025가소306580, 2024나12345 등
CASE_NUMBER_PATTERN = r'(\d{4}\s*(?:가합|가단|가소|나|다|라|마|타|카|거|너|머|버|서|처|허)\s*\d+)'


def extract_from_pdf(pdf_path: str) -> dict:
    """
    감정신청서 또는 감정서 PDF에서 사건번호와 법원명을 자동 추출한다.

    Returns:
        {"case_number": "2024가합79871", "court": "서울중앙지방법원 민사50부"}
        추출 실패 시 해당 필드가 None
    """
    result = {"case_number": None, "court": None}

    # pdfplumber 시도
    text = ""
    try:
        import pdfplumber
        with pdfplumber.open(pdf_path) as pdf:
            # 첫 3페이지만 (사건정보는 앞부분에 있음)
            for i, page in enumerate(pdf.pages[:3]):
                page_text = page.extract_text() or ""
                text += page_text + "\n"
    except ImportError:
        # pdfminer 시도
        try:
            from pdfminer.high_level import extract_text as pdfminer_extract
            text = pdfminer_extract(pdf_path, page_numbers=[0, 1, 2])
        except ImportError:
            # subprocess로 pdftotext 시도
            try:
                r = subprocess.run(
                    ["pdftotext", "-l", "3", pdf_path, "-"],
                    capture_output=True, text=True, timeout=30
                )
                text = r.stdout
            except (FileNotFoundError, subprocess.TimeoutExpired):
                pass

    if not text:
        return result

    # 공백 정규화
    text_clean = re.sub(r'\s+', ' ', text)

    # 사건번호 추출
    case_match = re.search(CASE_NUMBER_PATTERN, text_clean)
    if case_match:
        # 사건번호 내 공백 제거
        result["case_number"] = re.sub(r'\s+', '', case_match.group(1))

    # 법원명 추출
    for pattern in COURT_PATTERNS:
        court_match = re.search(pattern, text_clean)
        if court_match:
            court = court_match.group(1).strip()
            # 법원명 뒤에 부서 정보가 있으면 함께 추출
            # 예: "서울중앙지방법원 민사50부" or "대구지방법원 서부지원 소액1단독"
            result["court"] = court
            break

    return result


def strip_proof_errors(xml: str) -> str:
    """Word의 맞춤법 체크 태그를 제거하여 텍스트 치환을 용이하게 한다."""
    return re.sub(r'<w:proofErr[^/]*/>', '', xml)


def merge_adjacent_runs(xml: str) -> str:
    """
    동일 서식의 인접 <w:r> 요소 텍스트를 병합한다.
    proofErr 제거 후에도 텍스트가 여러 run으로 쪼개져 있을 수 있어서 필요하다.
    """
    pattern = r'</w:t></w:r><w:r><w:t(?:\s+xml:space="preserve")?>'
    xml = re.sub(pattern, '', xml)
    return xml


def generate_letter(
    case_number: str,
    court: str,
    letter_date: date,
    doc_seq: int = 1,
    output_dir: str = ".",
    skip_pdf: bool = False,
) -> dict:
    """
    공문을 생성하고 파일 경로를 반환한다.

    Returns:
        {"docx": "/path/to/output.docx", "pdf": "/path/to/output.pdf" or None}
    """

    if not TEMPLATE_PATH.exists():
        raise FileNotFoundError(f"템플릿 파일을 찾을 수 없습니다: {TEMPLATE_PATH}")

    # ── 치환 값 계산 ──
    mm = f"{letter_date.month:02d}"
    dd = f"{letter_date.day:02d}"
    yyyy = str(letter_date.year)
    seq = f"{doc_seq:02d}"

    doc_number = f"씨엠엑스 {mm}-{seq}호"
    date_formal = f"{yyyy}. {mm}. {dd}"
    date_korean = f"{yyyy}년 {mm}월 {dd}일"
    court_full = f"{court} 귀중"

    # ── 출력 파일명 ──
    safe_case = re.sub(r'[^\w가-힣]', '', case_number)
    output_name = f"대외공문_{safe_case}_감정서제출_{yyyy}{mm}{dd}"
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    docx_path = output_dir / f"{output_name}.docx"
    pdf_path = output_dir / f"{output_name}.pdf"

    # ── 템플릿 복제 및 치환 ──
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        unpack_dir = tmpdir / "unpacked"

        # Unpack
        with zipfile.ZipFile(TEMPLATE_PATH, 'r') as z:
            z.extractall(unpack_dir)

        # Read document.xml
        doc_xml_path = unpack_dir / "word" / "document.xml"
        xml = doc_xml_path.read_text(encoding='utf-8')

        # 전처리: proofErr 제거 → run 병합
        xml = strip_proof_errors(xml)
        xml = merge_adjacent_runs(xml)

        # ── 필드 치환 ──

        # 1. 문서번호: "씨엠엑스 04-07호" → 새 번호
        xml = re.sub(
            r'씨엠엑스\s+\d{2}-\d{2}호',
            doc_number,
            xml
        )

        # 2. 시행일자: "2026. 04. 30" → 새 날짜
        xml = re.sub(
            r'(\d{4})\.\s*(\d{2})\.\s*(\d{2})',
            date_formal,
            xml,
            count=1  # 첫 번째만 (시행일자)
        )

        # 3. 수신: "대구지방법원 서부지원 소액1단독 귀중" → 새 법원
        xml = re.sub(
            r'[가-힣]+지방법원[^<]*귀중',
            court_full,
            xml
        )

        # 4. 제목: 사건번호 + "감정서 제출의 건"
        xml = re.sub(
            r'\d{4}가[가-힣]*\d+\s*감정서 제출의 건',
            f'{case_number}  감정서 제출의 건',
            xml
        )

        # 5. 발송일자: "발송일자 2026년 04월 30일" → 새 날짜
        xml = re.sub(
            r'발송일자\s+\d{4}년\s*\d{2}월\s*\d{2}일',
            f'발송일자 {date_korean}',
            xml
        )

        # 저장
        doc_xml_path.write_text(xml, encoding='utf-8')

        # Repack
        with zipfile.ZipFile(docx_path, 'w', zipfile.ZIP_DEFLATED) as zout:
            for root, dirs, files in os.walk(unpack_dir):
                for f in files:
                    file_path = Path(root) / f
                    arcname = file_path.relative_to(unpack_dir)
                    zout.write(file_path, arcname)

    result = {"docx": str(docx_path), "pdf": None}

    # ── PDF 변환 ──
    if not skip_pdf:
        try:
            soffice_cmd = None
            for candidate in ["soffice", "libreoffice", "/usr/bin/soffice", "/usr/bin/libreoffice"]:
                if shutil.which(candidate):
                    soffice_cmd = candidate
                    break

            if soffice_cmd:
                subprocess.run(
                    [soffice_cmd, "--headless", "--convert-to", "pdf",
                     "--outdir", str(output_dir), str(docx_path)],
                    capture_output=True, timeout=60
                )
                if pdf_path.exists():
                    result["pdf"] = str(pdf_path)

            if not result["pdf"]:
                try:
                    from docx2pdf import convert
                    convert(str(docx_path), str(pdf_path))
                    if pdf_path.exists():
                        result["pdf"] = str(pdf_path)
                except ImportError:
                    pass

        except Exception as e:
            print(f"PDF 변환 실패 (DOCX는 정상 생성됨): {e}", file=sys.stderr)

    return result


def main():
    parser = argparse.ArgumentParser(description="CMX 감정서 납품 대외공문 생성")
    parser.add_argument("--case-number", default=None, help="사건번호 (예: 2024가합79871)")
    parser.add_argument("--court", default=None, help="수신 법원 (예: 서울중앙지방법원 민사50부)")
    parser.add_argument("--pdf", default=None, help="감정신청서/감정서 PDF 경로 (자동 추출)")
    parser.add_argument("--date", default=None, help="시행일자 YYYY-MM-DD (기본: 오늘)")
    parser.add_argument("--doc-seq", type=int, default=1, help="월간 문서 순번 (기본: 1)")
    parser.add_argument("--output-dir", default=".", help="출력 디렉토리")
    parser.add_argument("--skip-pdf", action="store_true", help="PDF 변환 생략")
    parser.add_argument("--extract-only", action="store_true",
                        help="PDF에서 사건정보만 추출하여 JSON 출력 (공문 생성 안 함)")

    args = parser.parse_args()

    # ── PDF에서 자동 추출 ──
    if args.pdf:
        extracted = extract_from_pdf(args.pdf)

        if args.extract_only:
            print(json.dumps(extracted, ensure_ascii=False, indent=2))
            return

        if not args.case_number and extracted["case_number"]:
            args.case_number = extracted["case_number"]
            print(f"[자동추출] 사건번호: {args.case_number}")
        if not args.court and extracted["court"]:
            args.court = extracted["court"]
            print(f"[자동추출] 법원: {args.court}")

    # 필수 입력 확인
    if not args.case_number:
        print("오류: 사건번호를 지정하거나 --pdf로 자동 추출해야 합니다.", file=sys.stderr)
        sys.exit(1)
    if not args.court:
        print("오류: 법원을 지정하거나 --pdf로 자동 추출해야 합니다.", file=sys.stderr)
        sys.exit(1)

    if args.date:
        letter_date = datetime.strptime(args.date, "%Y-%m-%d").date()
    else:
        letter_date = date.today()

    result = generate_letter(
        case_number=args.case_number,
        court=args.court,
        letter_date=letter_date,
        doc_seq=args.doc_seq,
        output_dir=args.output_dir,
        skip_pdf=args.skip_pdf,
    )

    print(f"DOCX: {result['docx']}")
    if result['pdf']:
        print(f"PDF:  {result['pdf']}")
    else:
        print("PDF:  (변환 실패 또는 생략)")


if __name__ == "__main__":
    main()
