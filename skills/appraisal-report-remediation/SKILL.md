---
name: "appraisal-report-remediation"
description: "법원 제출용 감정서·회보서(DOCX/XLSX/PDF)의 납품 결함을 탐지하고 직접 수정·재출력·재검증하는 스킬. 검수에서 나온 지적사항을 실제로 고칠 때 사용한다. PDF 글자 깨짐(□), 원문 전재 개변 복원, 표 빈 열·열폭 붕괴, 표 라벨 글자 잘림, 목차 쪽번호 불일치, 고아 제목·빈 페이지, 대용량 엑셀 문자열 수정, PDF 재출력·재검증이 대상이다. '감정서 수정', '검수 지적사항 수정', '납품 결함 수정', '글자 깨짐 고쳐', '□ 깨짐', '원문 복원', '원문대로 되돌려', '목차 쪽번호', '표 잘림', '빈 열 삭제', '고아 페이지', '빈 페이지 제거', 'PDF 다시 뽑아', '재출력', '엑셀 경로 노출', '수식 캐시', '세트 맞춰 끝내자' 등의 키워드가 나오거나, appraisal-delivery-inspection 검수 후 수정 단계로 넘어갈 때 이 스킬을 사용할 것. 검수(탐지)만 필요하면 appraisal-delivery-inspection, 서식 유지 규칙은 court-report-format-lock을 상위 규칙으로 함께 적용한다."
---

# 감정서 납품 결함 수정 스킬 (Remediation)

검수에서 나온 지적사항을 **실제로 고치고, 재출력하고, 고쳐졌는지 다시 검증**하는 스킬이다.
탐지만 하는 `appraisal-delivery-inspection`의 후속 단계이며, `court-report-format-lock`(서식 100% 유지)을 상위 규칙으로 함께 적용한다.

---

## 0. 착수 전 필수 3원칙

1. **백업 먼저.** 어떤 수정도 백업 없이 시작하지 않는다. `_work/백업_수정전_<YYYYMMDD>/`에 DOCX·XLSX 전부 복사.
2. **감정 내용은 건드리지 않는다.** 수량·금액·판정·의견은 한 글자도 바꾸지 않는다. 이 스킬이 고치는 것은 **표시 결함과 원문 전재 오류**뿐이다.
3. **서식은 100% 유지.** 폰트·글자크기·스타일·표 스타일·여백·머리글/바닥글·번호체계 변경 금지. 새 스타일·새 폰트 생성 금지.

수정 후에는 반드시 §7 재검증을 돌리고, §8 형식으로 수정 이력을 남긴다.

---

## 1. 환경 함정 (먼저 확인 — 여기서 대부분 시간을 버린다)

### 1.1 클라우드 동기화 폴더(Dropbox 등) 쓰기 권한

bash에서 기존 파일 `rm`이나 외부 도구의 직접 덮어쓰기가 `Operation not permitted`로 막힌다.
**LibreOffice `--outdir`을 동기화 폴더로 지정하면 조용히 실패한다** — 오류 없이 옛 파일이 그대로 남으므로 반드시 타임스탬프로 확인할 것.

```bash
# 올바른 방법: /tmp에서 만들고 복사
soffice --headless --convert-to pdf --outdir /tmp/pdfout "<동기화폴더>/파일.docx"
cp -f /tmp/pdfout/*.pdf "<동기화폴더>/"
ls -la "<동기화폴더>"/*.pdf   # 타임스탬프 확인 필수
```

### 1.2 팩스·스캔 PDF는 OCR 불가

법원 접수 팩스본은 `pdftotext`·`tesseract` 결과가 심하게 깨져 원문 대조에 쓸 수 없다.
**300dpi 렌더 후 이미지를 직접 읽는 것이 유일하게 신뢰할 수 있는 판독법**이다.

```bash
pdftoppm -r 300 -png "신청서.pdf" /tmp/orig
python3 -c "
from PIL import Image
im=Image.open('/tmp/orig-01.png'); w,h=im.size
im.crop((0,int(h*0.26),w,int(h*0.56))).resize((int(w*1.4),int(h*0.30*1.4))).save('/tmp/crop1.png')"
# 렌더 이미지는 연결된 작업 폴더로 복사해야 Read 도구가 접근 가능
```

세로 3분할 정도로 크롭하고 1.3~1.4배 확대하면 팩스 세로줄 노이즈가 있어도 판독된다.

---

## 2. 결함 유형별 수정법

### 2.1 PDF 글자 깨짐(□) — 진범은 NBSP(U+00A0)

전각공백이 아니다. NBSP가 폰트에 글리프가 없으면 □로 렌더된다. 본문·표 셀·**머리글/바닥글까지** 전수 치환해야 한다.

```python
def all_paragraphs(doc):
    for p in doc.paragraphs: yield p
    for t in doc.tables:
        for row in t.rows:
            for c in row.cells:
                for p in c.paragraphs: yield p
    for s in doc.sections:
        for part in (s.header, s.footer, s.first_page_header, s.first_page_footer,
                     s.even_page_header, s.even_page_footer):
            if part is None: continue
            for p in part.paragraphs: yield p
            for t in part.tables:
                for row in t.rows:
                    for c in row.cells:
                        for p in c.paragraphs: yield p

def fix_nbsp(doc):
    n = 0
    for p in all_paragraphs(doc):
        for r in p.runs:
            if " " in r.text:
                n += r.text.count(" ")
                r.text = r.text.replace(" ", " ")
    return n
```

의심 문자 전수 진단표: ` `(NBSP), `　`(전각공백), `​`(ZWSP), `�`(대체문자), `﻿`(BOM), `­`(SHY).

> 주의: 터미널 파이프(`| sed`, `| head`)를 거치면 한글이 잘려 멀쩡한 글자가 `���`로 보인다. 깨짐 판정은 **반드시 `ord()`/`repr()`로** 확인한다.

### 2.2 원문 전재 개변 복원

「감정의 목적」·「감정의 목적물」·「감정 사항」은 원문 전재 영역이다.
**문장부호·띄어쓰기·한자 병기·번호체계·명백한 오기까지** 신청서 원문을 따른다.

자주 발견되는 개변 패턴:
- 당사자 대리인의 강조 표현 삭제("무엇보다", "이미 무려 10개월 이상", "상당히", "결코 ~할 수 없습니다")
- 한자 병기 누락("손모(損耗)" → "손모")
- 수량 부사 누락("다수 포함되어" → "포함되어")
- 2개 문장의 1문장 축약
- 판례 문구를 판례 원문투로 "교정"("통상의 용도로 사용하는데" → "그 본래의 용도로 사용하는 데")
- **번호체계 재구성** — 원문의 무번호 문단에 번호를 부여해 항 수가 늘어나는 것. 가장 놓치기 쉽다.
- 오기 교정("프리케스트"→"프리캐스트"), 숫자 콤마 삽입, 붙여쓴 지번 띄우기

복원 시 문단 서식을 지키려면 첫 run만 갈아끼운다.

```python
def set_para_text(p, text):
    runs = p.runs
    if not runs:
        p.add_run(text); return
    runs[0].text = text
    for r in runs[1:]:
        r.text = ""
```

반드시 **앵커 문자열 assert**로 대상 문단을 확인하고 치환한다(인덱스만 믿지 말 것).

원문 오기를 그대로 두는 것이 원칙이나, 감정인 판단으로 교정하려면 "(원문에 따름)" 주기를 단다. 표지·요약문 등 감정인 작성 영역과 전재 영역의 고유명사 표기가 갈리지 않도록 **원문 표기로 통일**한다.

### 2.3 표 빈 열 잔재 + 열폭 붕괴

템플릿에서 온 빈 열이 표 폭의 절반을 먹으면 실제 내용 열이 2~3자 폭으로 붕괴되어 글자가 세로로 나열된다.
빈 열을 삭제하고 **남은 열에 폭을 비례 재분배**하여 표 전체 폭을 유지한다.

```python
from docx.oxml.ns import qn

def find_empty_cols(table):
    empties = []
    for ci in range(len(table.columns)):
        vals = [table.rows[ri].cells[ci].text.strip() for ri in range(len(table.rows))]
        if not any(vals): empties.append(ci)
    return empties

def delete_empty_cols(table, cols):
    grid = table._tbl.find(qn('w:tblGrid'))
    gridcols = grid.findall(qn('w:gridCol')) if grid is not None else []
    widths = [int(g.get(qn('w:w'))) for g in gridcols]
    total = sum(widths); freed = sum(widths[c] for c in cols)
    for ci in sorted(cols, reverse=True):
        for row in table.rows:
            tcs = row._tr.findall(qn('w:tc'))
            if ci < len(tcs): row._tr.remove(tcs[ci])
        grid.remove(gridcols[ci]); gridcols.pop(ci); widths.pop(ci)
    if widths and freed:
        rest = sum(widths)
        neww = [int(w + freed * w / rest) for w in widths]
        neww[-1] += total - sum(neww)
        for g, w in zip(gridcols, neww): g.set(qn('w:w'), str(w))
        for row in table.rows:
            for tc, w in zip(row._tr.findall(qn('w:tc')), neww):
                tcPr = tc.find(qn('w:tcPr'))
                if tcPr is None: continue
                tcW = tcPr.find(qn('w:tcW'))
                if tcW is not None:
                    tcW.set(qn('w:w'), str(w)); tcW.set(qn('w:type'), 'dxa')
```

### 2.4 표 라벨 글자 잘림 ("감정인의 답변" 등)

행 높이가 `exact`로 고정되어 마지막 글자가 박스 아래로 잘린다. `atLeast`로 완화한다(높이값은 유지 → 서식 변경 아님).

```python
def unfix_row_height(table):
    changed = 0
    for row in table.rows:
        trPr = row._tr.find(qn('w:trPr'))
        if trPr is None: continue
        trH = trPr.find(qn('w:trHeight'))
        if trH is None: continue
        trH.set(qn('w:hRule'), 'atLeast'); changed += 1
    return changed
```

### 2.5 표지 2쪽 넘침 / 고아 제목 / 빈 페이지

- **표지 넘침**: 표지 영역의 빈 문단이 많아 마지막 줄("○○지방법원 귀중")이 다음 쪽으로 밀린다. 빈 문단 1개를 제거하면 복원된다. 제거 전 `assert p.text.strip()==''` 확인.
- **고아 제목**: 소절 제목 뒤 내용이 다음 쪽으로 넘어가 제목만 남는다. 원인은 대개 **문단마다 걸린 `page_break_before`**다.
- **원문 전재 항목마다 페이지 나누기**가 걸려 있으면 항목당 1쪽씩 낭비된다. 전재 영역은 연속 흐름이 자연스러우므로 해제한다. 반대로 **답변(Q1~Q4) 단위의 페이지 나누기는 가독성상 유지**한다.

```python
for i in [대상문단인덱스]:
    d.paragraphs[i].paragraph_format.page_break_before = False
```

진단은 페이지 나누기 플래그를 전량 덤프해서 본다.

```python
brk = any(b.get(qn('w:type'))=='page'
          for r in p.runs for b in r.element.findall(qn('w:br')))
flags = ('PBB' if p.paragraph_format.page_break_before else '') + ('BR' if brk else '')
```

### 2.6 목차 쪽번호 불일치

**감정서 템플릿의 목차는 TOC 필드가 아니라 표인 경우가 많다.** 필드 갱신으로는 안 고쳐지고 셀 값을 직접 수정해야 한다.

순서를 지킬 것: **PDF 생성 → 실제 장 시작 페이지 추출 → 목차 표 갱신 → PDF 재생성.**

```python
# 실제 장 시작 페이지 추출
from pypdf import PdfReader; import re
r = PdfReader(pdf); txts = [re.sub(r'\s+','',(p.extract_text() or '')) for p in r.pages]
hit = [i+1 for i,t in enumerate(txts) if re.sub(r'\s+','','3. 전제사실') in t and i > 목차쪽]
# 목차 표 갱신 (제목 문자열로 행을 찾는다 — 행 인덱스는 신뢰하지 말 것)
for row in doc.tables[N].rows:
    if row.cells[1].text.strip() == '전제사실 및 감정기준':
        p = row.cells[2].paragraphs[0]
        p.runs[0].text = '12'
        for rr in p.runs[1:]: rr.text = ''
```

목차 자체 페이지 이전에도 같은 문자열이 나오므로 `i > 목차쪽` 필터가 필요하다.

### 2.7 대용량 엑셀 문자열 수정 (이미지 보존)

이미지가 든 20MB+ 워크북을 **openpyxl로 재저장하거나 LibreOffice로 변환하면 이미지·서식이 손상된다.**
문자열만 고칠 때는 zip 내부 시트 XML만 정규식 치환하고 재패키징한다 — 이미지·수식 100% 보존.

**함정: 한글이 XML 숫자 엔티티로 저장되어 있을 수 있다.** openpyxl 생성 파일은 `sharedStrings.xml` 없이 inlineStr을 쓰고 한글이 `&#44048;` 형태다. UTF-8 바이트 검색이 실패하니 엔티티 상태로 정규식 처리하거나 디코딩 후 검색한다.

```python
import zipfile, re, os
zin = zipfile.ZipFile(f); items = [(n, zin.read(n)) for n in zin.namelist()]; zin.close()
pat = re.compile(r'(<c r="I\d+"[^>]*t="inlineStr"><is><t>)([^<]*)(</t>)')
out = []
for n, b in items:
    if n.startswith('xl/worksheets/sheet'):
        s = b.decode('utf-8')
        s = pat.sub(lambda m: m.group(1) + m.group(2).rsplit('\\',1)[-1] + m.group(3), s)
        b = s.encode('utf-8')
    out.append((n, b))
zo = zipfile.ZipFile(f+'.tmp','w',zipfile.ZIP_DEFLATED)
for n,b in out: zo.writestr(n,b)
zo.close(); os.replace(f+'.tmp', f)
```

수정 후 `xl/media` 개수와 시트 구성(숨김 시트 포함), 수식 개수를 반드시 재확인한다.

### 2.8 수식 캐시 없음 — 고치지 말 것

openpyxl로 만든 워크북은 수식 캐시값이 없어 일부 뷰어에서 빈 값으로 보인다.
**LibreOffice 재저장으로 억지로 캐시를 만들지 않는다**(이미지·서식 손상 위험이 이득보다 크다).
사용자가 Excel에서 단가·금액을 입력하며 저장할 때 자동 해소되므로, 수정 이력에 "의도적 보류"로 기록한다.

---

## 3. 수정 실행 순서

1. 백업 생성
2. 환경 함정 확인(§1)
3. 진단 스크립트 1회 실행 — NBSP·빈 열·행 높이·페이지 나누기·placeholder·타사건 잔재 전량 덤프
4. 원문 판독(300dpi) → 대조표 작성
5. 일괄 수정 스크립트 실행 (앵커 assert 포함)
6. PDF 1차 생성 → 페이지 배치 확인 → 빈 페이지·고아 제목 원인 제거
7. PDF 2차 생성 → 실제 장 시작 페이지 추출 → 목차 표 갱신
8. PDF 최종 생성 (`/tmp` 경유 복사)
9. §7 재검증
10. §8 수정 이력 문서 생성

---

## 4. PDF 재출력 주의

- 생성 도구와 **버전**에 따라 페이지 분할이 달라진다. 같은 LibreOffice라도 마이너 버전 차이로 표지가 2쪽으로 넘칠 수 있다.
- 기존 납품본의 생성 도구는 PDF 메타데이터로 확인한다: `PdfReader(f).metadata.get('/Producer')`
- 목차 쪽번호는 **최종 출력 도구 기준**이다. 다른 도구로 재출력할 계획이 있으면 수정 이력에 그 사실을 명시하고, 재출력 시 목차 재확인을 요청한다.

---

## 5. 절대 하지 말 것

- 백업 없이 수정
- 수량·금액·판정 등 감정 내용 변경
- 폰트·스타일·표 스타일·여백 변경, 새 스타일 생성
- 원문 전재 영역의 문장 다듬기·축약·번호 재부여
- 대용량 엑셀 전체 재저장
- 문단 인덱스만 믿고 치환(반드시 앵커 assert)
- 터미널 출력만 보고 글자 깨짐 판정

---

## 6. 재검증 체크리스트

수정 후 전 항목을 자동 검증하고 결과를 기록한다.

| # | 항목 | 기대값 | 방법 |
|---|---|---|---|
| 1 | NBSP·이상 문자 | 0개 | 본문·표·머리글 전수 스캔 |
| 2 | 원문 전재 일치 | 문자 단위 일치 | 300dpi 렌더 육안 대조 |
| 3 | 원문 번호체계 | 원문과 동일 | 해당 문단 확인 |
| 4 | 고유명사 표기 | 문서 전체 통일 | 문자열 검색 |
| 5 | 목차 쪽번호 | 실제 페이지 일치 | PDF 텍스트 추출 대조 |
| 6 | 표 라벨 | 잘림 없음 | PDF 130dpi 렌더 육안 |
| 7 | 표 빈 열 | 0개 | 열 단위 공백 검사 |
| 8 | 빈 페이지 | 장 구분지 외 0개 | 페이지별 문자수(<12자) |
| 9 | 수량 정합 | 산출서 = 보고서 표 | 수식 재계산 후 대조 |
| 10 | 엑셀 이미지·시트 | 수정 전과 동일 | zip namelist·sheet state |
| 11 | placeholder | 의도된 위치·개수만 | 문자열 카운트 |
| 12 | 타사건 잔재 | 0건 | 사건번호·지명·당사자명 검색 |

PDF 라벨·표 확인은 텍스트 추출로 판정할 수 없다. **반드시 렌더 이미지를 눈으로 본다.**

---

## 7. 수정 이력 문서 (필수 산출물)

수정 후 두 가지를 남긴다.

1. **수정완료 검수보고서(.docx)** — 지적사항별 조치 결과. 표 헤더 음영 `#1F3A68`+흰 글씨, Table Grid, 맑은 고딕 9~10.5pt. 한글 호환이 필요하면 `docx-hwp-safe` 규칙 적용.
2. **수정 인수인계서(.md)** — 다음 작업자·다른 에이전트가 재검증할 수 있도록 작성. 맨 앞에 재검증 체크리스트를 두고, 각 항목에 **기대값과 검증 방법**을 함께 적는다.

두 문서에 반드시 포함할 것:
- 조치 전/후 대조표(치명·중대·경미 구분)
- 원문 대조표(원문 → 수정 후)
- PDF 쪽수 변화와 목차 일치 검증 결과
- **미처리·의도적 보류 항목과 그 이유**
- 백업 위치, 판독 근거 이미지 위치, 수정 스크립트 위치
- 서식 고정 준수 확인 문구

작업 폴더에 `AGENTS.md`가 없으면 함께 만든다 — 사건 개요, 절대 바꾸면 안 되는 확정 잠금값, 작업 원칙, 재검증 체크리스트, 그 폴더 특유의 함정을 담아 다음 에이전트가 상태 파악 없이 바로 이어받게 한다.

