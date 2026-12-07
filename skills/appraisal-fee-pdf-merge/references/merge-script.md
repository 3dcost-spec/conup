# appraisal-fee-pdf-merge — 세부 기준

> [SKILL.md](../SKILL.md)에서 분리한 세부 기준이다(공통규칙 규칙 4). 내용은 원문 그대로 옮겼다.

## 스크립트


다음 내용을 `/tmp/merge_fee_pdf.py`로 저장하고 실행한다.
(필요 도구: `soffice`(LibreOffice), `python3`, `pypdf`, `openpyxl` — 샌드박스에 기본 설치되어 있다.)

```bash
python3 /tmp/merge_fee_pdf.py --case-dir "<사건폴더>" [--card 하자|공사비|누수|설계] \
  [--license] [--no-resume] [--excel <엑셀경로>] [--career-dir <경력폴더>] \
  [--case-no 2026가합5801] [--extra <추가PDF...>] [--out <출력경로>]
```

- `--case-dir` 만 주면 엑셀·경력폴더·사건번호·출력명을 모두 자동 판별한다.
- `--extra` 로 누수탐지사 자격증 등 추가 증빙 PDF를 맨 뒤에 덧붙일 수 있다.

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""예상감정료 납품 PDF 결합기 (이기상 감정인 표준)

[1p ] 예상감정료 엑셀(인쇄영역) → PDF
[+1p] 감정인 후보자 경력카드 (하자/공사비/누수/설계)
[+2p] 이기상 이력서
(자격증은 기본 제외 — 필요 시 --license)
→ `이기상_{사건번호}_예상감정료.pdf`
"""
import argparse, glob, os, re, shutil, subprocess, sys, tempfile

CASE_RE = re.compile(r'(\d{4})\s*(가합|가단|가소|나|다|차전|카합|카단|비합|머|자)\s*(\d+)')
CARD_KEYS = {'하자': '하자', '공사비': '공사비', '누수': '누수', '설계': '설계'}


def die(msg):
    print(f'[ERROR] {msg}', file=sys.stderr)
    sys.exit(1)


def check_real_pdfs(paths):
    """Dropbox 클라우드 전용(온라인 전용) 파일은 헤더가 %PDF- 가 아니다. 누락분을 한 번에 보고한다."""
    bad = []
    for path in paths:
        with open(path, 'rb') as f:
            if f.read(5) != b'%PDF-':
                bad.append(path)
    if bad:
        print('[NEED_HYDRATE] 아래 파일이 클라우드 전용(내용 없음) 상태입니다. '
              'Read 도구로 각각 1회 읽어 로컬에 내려받은 뒤 이 스크립트를 다시 실행하십시오.',
              file=sys.stderr)
        for b in bad:
            print('  - ' + b, file=sys.stderr)
        sys.exit(2)


def find_excel(case_dir):
    cands = []
    for ext in ('xlsm', 'xlsx'):
        cands += glob.glob(os.path.join(case_dir, f'*예상감정료*.{ext}'))
        cands += glob.glob(os.path.join(case_dir, f'*감정료*.{ext}'))
    cands = [c for c in cands if not os.path.basename(c).startswith('~$')]
    cands = [c for c in cands if '팩스' not in os.path.basename(c)]
    if not cands:
        die(f'예상감정료 엑셀을 찾지 못했습니다: {case_dir}')
    cands.sort(key=os.path.getmtime, reverse=True)
    return cands[0]


def find_career_dir(case_dir, given):
    if given:
        return given
    parent = os.path.dirname(os.path.abspath(case_dir))
    for p in (os.path.join(parent, '00_이기상경력'),
              os.path.join(os.path.dirname(parent), '00_이기상경력')):
        if os.path.isdir(p):
            return p
    die('경력 폴더(00_이기상경력)를 찾지 못했습니다. --career-dir 로 지정하십시오.')


def pick_card(career_dir, card):
    key = CARD_KEYS.get(card)
    if not key:
        die(f'--card 값은 {list(CARD_KEYS)} 중 하나여야 합니다: {card}')
    hits = [p for p in glob.glob(os.path.join(career_dir, '*경력카드*.pdf')) if key in os.path.basename(p)]
    if not hits:
        die(f'경력카드 PDF(_{key})를 찾지 못했습니다: {career_dir}')
    return hits[0]


def pick_resume(career_dir):
    hits = glob.glob(os.path.join(career_dir, '*이력서*.pdf'))
    if not hits:
        die(f'이력서 PDF를 찾지 못했습니다: {career_dir}  (제외하려면 --no-resume)')
    hits.sort(reverse=True)  # 최신 연도 우선
    return hits[0]


def pick_license(career_dir):
    hits = glob.glob(os.path.join(career_dir, '*자격증*.pdf'))
    if not hits:
        die(f'자격증 PDF를 찾지 못했습니다: {career_dir}')
    return hits[0]


def case_no_from(case_dir, excel):
    for text in (os.path.basename(os.path.abspath(case_dir)), os.path.basename(excel)):
        m = CASE_RE.search(text.replace(' ', ''))
        if m:
            return ''.join(m.groups())
    try:
        import openpyxl
        wb = openpyxl.load_workbook(excel, data_only=True)
        ws = wb.active
        for row in ws.iter_rows(min_row=1, max_row=8, max_col=8):
            for c in row:
                if isinstance(c.value, str):
                    m = CASE_RE.search(c.value.replace(' ', ''))
                    if m:
                        return ''.join(m.groups())
    except Exception:
        pass
    die('사건번호를 자동 추출하지 못했습니다. --case-no 로 지정하십시오.')


def excel_to_pdf(excel, workdir):
    src = os.path.join(workdir, 'src' + os.path.splitext(excel)[1])
    shutil.copy2(excel, src)
    subprocess.run(['soffice', '--headless', '--convert-to', 'pdf', '--outdir', workdir, src],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    out = os.path.join(workdir, 'src.pdf')
    if not os.path.exists(out):
        die(f'엑셀 → PDF 변환 실패: {excel}')
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--case-dir', required=True)
    ap.add_argument('--excel')
    ap.add_argument('--career-dir')
    ap.add_argument('--card', default='하자')
    ap.add_argument('--case-no')
    ap.add_argument('--no-resume', action='store_true', help='이력서를 제외한다')
    ap.add_argument('--license', action='store_true', help='건축사·기술사 자격증을 맨 뒤에 추가한다(기본 제외)')
    ap.add_argument('--extra', nargs='*', default=[])
    ap.add_argument('--out')
    a = ap.parse_args()

    import pypdf

    case_dir = a.case_dir
    if not os.path.isdir(case_dir):
        die(f'사건 폴더가 없습니다: {case_dir}')
    excel = a.excel or find_excel(case_dir)
    career = find_career_dir(case_dir, a.career_dir)
    card = pick_card(career, a.card)
    resume = None if a.no_resume else pick_resume(career)
    lic = pick_license(career) if a.license else None
    check_real_pdfs([card] + ([resume] if resume else []) + ([lic] if lic else []) + list(a.extra))

    case_no = a.case_no or case_no_from(case_dir, excel)
    out = a.out or os.path.join(case_dir, f'이기상_{case_no}_예상감정료.pdf')

    with tempfile.TemporaryDirectory() as wd:
        est = excel_to_pdf(excel, wd)
        parts = [est, card] + ([resume] if resume else []) + ([lic] if lic else []) + list(a.extra)
        w = pypdf.PdfWriter()
        counts = []
        for p in parts:
            n = 0
            for page in pypdf.PdfReader(p).pages:
                w.add_page(page)
                n += 1
            counts.append((os.path.basename(p), n))
        with open(out, 'wb') as f:
            w.write(f)

    total = len(pypdf.PdfReader(out).pages)
    print('[결합 완료]', out)
    print(f'  사건번호 : {case_no}')
    print(f'  엑셀     : {os.path.basename(excel)}')
    print(f'  경력카드 : {os.path.basename(card)}')
    print(f"  이력서   : {os.path.basename(resume) if resume else '(제외)'}")
    print(f"  자격증   : {os.path.basename(lic) if lic else '(제외)'}")
    for name, n in counts:
        print(f'   - {n}p  {name}')
    print(f'  총 {total} 페이지')
    if counts[0][1] != 1:
        print('[경고] 예상감정료 엑셀이 1페이지가 아닙니다. 인쇄영역을 확인하십시오.')


if __name__ == '__main__':
    main()
```
