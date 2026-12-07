---
name: "appraisal-fee-pdf-merge"
description: "건설분쟁 감정 예상감정료 납품 PDF(산정서→감정인 경력카드→이력서)를 에이투지체 폰트를 설치한 뒤 결합해 사건 폴더에 저장한다. '감정인카드 포함', 'pdf패키지', '예상감정료 pdf', '경력카드 결합' 요청에 사용."
---

# 예상감정료 납품 PDF 결합 스킬 (이기상 감정인 표준)

법원 회신용 예상감정료 PDF를 **항상 아래 3부 구성(총 4페이지)** 으로 결합한다.

| 순서 | 내용 | 출처 |
|---|---|---|
| 1p | 예상감정료 산정서(엑셀 인쇄영역) | 사건 폴더의 `*예상감정료*.xlsm/.xlsx` |
| 2p | 감정인 후보자 경력카드 | `00_이기상경력/01.[이기상]감정인후보자 경력카드_{유형}.pdf` |
| 3~4p | 이기상 이력서 (2p) | `00_이기상경력/01.이기상_이력서_{연도}.pdf` |

- **자격증(건축사·기술사)은 기본 제외한다.** 사용자가 붙이라고 할 때만 `--license`로 맨 뒤에 추가.
- **이력서는 기본 포함**이며 경력카드 바로 다음 자리에 온다. 빼야 할 때만 `--no-resume`.

**출력 파일명은 예외 없이 `이기상_{사건번호}_예상감정료.pdf`** (예: `이기상_2026가합5801_예상감정료.pdf`), 저장 위치는 **해당 사건 폴더**.

---

## ★ 0단계 — 에이투지체 폰트 설치 (PDF 변환 전 필수)

산정서(xlsx)·경력카드(docx)는 **에이투지체**(3 Light 본문, 5 Medium, 6 SemiBold/7 Bold 제목)를 쓴다. 작업 환경에 폰트가 없으면 LibreOffice가 Noto로 대체해 글꼴이 깨진 채 납품된다(2026-11-12 사고). 변환 전에 반드시 확인한다.

```bash
fc-list : family | grep -q '에이투지체 3 Light' || echo NEED_FONT
```

NEED_FONT이면 다음 순서로 폰트 9종(`에이투지체-1Thin.ttf` ~ `-9Black.ttf`)을 구해 `~/.fonts/`에 복사하고 `fc-cache -f`를 돌린다.
1. 스킬 폴더 `fonts/`에 ttf가 있으면 그것을 쓴다.
2. 대화에 첨부된 ttf(`/mnt/user-data/attachments/`)가 있으면 그것을 쓴다.
3. 공유 드라이브 `CMX_워크센터\00_AI파이선\_fonts` 폴더에서 device_stage_files로 가져온다(폴더 연결 필요).
4. 세 곳 모두 안 되면 변환하지 말고 감정인에게 폰트 첨부나 폴더 연결을 요청한다.

변환 후 `pdffonts`로 1·2쪽에 `-3Light` 등 에이투지체가 들어갔는지 확인한다. Noto만 보이면 불합격이다.

**경력카드는 .docx만 있을 수 있다.** `*경력카드*{유형}.pdf`가 없으면 같은 이름의 .docx를 폰트 설치 후 `soffice --headless --convert-to pdf`로 변환해 쓴다.

**산정서 엑셀은 항상 사건 폴더의 현재 파일을 다시 가져와 변환한다.** 감정인이 Excel에서 감정기간 등을 고쳤을 수 있으므로, 작업 환경에 남아 있는 생성 직후 사본을 쓰지 않는다.

## 폴더 규약

```
100_감정/02_예상감정료/
├─ 00_이기상경력/                 ← 경력카드·이력서·자격증 공용 보관소
│   ├─ 01.[이기상]감정인후보자 경력카드_하자.pdf
│   ├─ 01.[이기상]감정인후보자 경력카드_공사비.pdf
│   ├─ 01.[이기상]감정인후보자 경력카드_누수.pdf
│   ├─ 01.[이기상]감정인후보자 경력카드_설계.pdf
│   ├─ 01.이기상_이력서_2026.pdf
│   └─ 03.이기상_건축사기술사자격증.pdf   (기본 미사용)
└─ NNN_{법원}_{사건번호}/          ← 사건 폴더 (작업 대상)
    ├─ ...예상감정료...xlsm        ← 1p 원본
    └─ 이기상_{사건번호}_예상감정료.pdf   ← 결과물
```

## 경력카드 유형 선택 규칙

기본값은 **하자**. 사건 성격으로 판단하되 애매하면 그대로 하자를 쓴다.

- 공동주택·집합건물 하자보수(보증)금, 원상회복 → `하자`
- 공사대금·기성고·추가공사비 → `공사비`
- 누수·방수 원인 규명 → `누수`
- 설계용역비·설계과업 → `설계`

## 워크플로우

1. **사건 폴더 확인** — 예상감정료 엑셀이 있는지 확인한다. 없으면 `appraisal-fee-estimate` 스킬로 먼저 산정서를 만든다.
2. **엑셀 인쇄영역 사전 점검** — 산정서는 **1페이지**로 떨어져야 한다. 변환 결과가 2페이지 이상이면 인쇄영역(`print_area`)을 사용자에게 확인받는다.
3. **스크립트 실행** (아래 「스크립트」 절 그대로 파일로 쓴 뒤 bash에서 실행).
4. **클라우드 전용 파일 처리** — 종료코드 2와 `[NEED_HYDRATE]` 목록이 나오면, 해당 파일들을 **Read 도구로 1회씩 읽어** 로컬에 내려받은 뒤 스크립트를 다시 실행한다.
   - Dropbox 스마트싱크 특성상 경력 폴더 PDF는 수시로 클라우드 전용(내용 0바이트) 상태로 되돌아간다. Read가 PDF 렌더링 오류를 내도 다운로드는 되므로 그대로 재실행하면 된다.
   - bash로는 하이드레이션이 되지 않는다. 반드시 Read 도구를 쓴다.
5. **검증** — 결합본 1페이지를 `pdftoppm`으로 렌더링해 이미지로 확인한다. 사건번호·합계금액·감정인 서명 날인이 보이는지, 총 페이지 수가 **4**(옵션 첨부 시 그 이상)인지 확인한다.
   - 산정서 상단 「평형별 보정」 구간(20평형이하 / 30평형대 / 40평형이상)에 세대수가 맞게 들어갔는지, 보정계수가 의도한 값인지 눈으로 대조하고 이상하면 사용자에게 확인한다.
6. **전달** — `present_files`로 결과 PDF를 제시하고, 사건번호·합계 감정료·세대당 금액·페이지 구성만 한두 줄로 요약한다.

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

## 금지·주의

- 페이지 순서(산정서 → 경력카드 → 이력서)를 임의로 바꾸지 않는다.
- 자격증을 임의로 붙이지 않는다(사용자가 명시적으로 요청할 때만 `--license`).
- 이력서를 임의로 빼지 않는다(사용자가 명시적으로 지시할 때만 `--no-resume`).
- 출력 파일명 형식을 변형하지 않는다(법원명·날짜 등 군더더기 금지).
- 엑셀 원본을 수정하지 않는다. 금액·서식 보정이 필요하면 사용자에게 먼저 확인한다.
- 결합본을 사건 폴더 밖(임시 폴더)에만 남기지 않는다. 반드시 사건 폴더에 저장한다.