---
name: "appraisal-docx-typography"
description: "법원 제출 감정서·회보서 DOCX 조판 규격 — 양쪽 맞춤·한글 단어 잘림, 제목 단계별 들여쓰기 고정, 목차 쪽번호 PAGEREF 자동, 「-」 내어쓰기, 각주 「-」 삭제, 표 셀 꺾임 해소. 감정 DOCX 수정·저장 직전 항상 적용."
---

# 감정서 DOCX 조판 규격 (감정인 확정, 영구 박제)

> 건설감정Brain 공통 규칙. 감정서·감정보완회보서·사실조회회보서 DOCX 작업은 모두 이 규격을 따른다.
> 구성: ① 양쪽 맞춤 + 한글 단어 잘림 허용 ② 「-」 글머리 내어쓰기 ③ 표 아래 각주 「-」 삭제 ④ 표 셀 꺾임 해소 ⑤ 제목 계층 들여쓰기 고정 ⑥ 목차 쪽번호 PAGEREF 자동. ②~④는 「조판 정리 규칙」 절, ⑤⑥은 「제목 계층·목차 자동」 절.
> Codex와 같이 쓰는 정본: `70_스킬정본/appraisal-docx-body-typeset`(실행기 `scripts/heading_indent_toc.py`), 공통 지침 `85_에이전트_작업지침/지침_감정서·회보서_제목들여쓰기고정·목차자동쪽번호_20261119.md`. 규칙이 바뀌면 세 곳을 함께 고친다.

법원 제출 감정서·감정보완회보서·사실조회회보서 DOCX는 **본문 문단 양쪽 맞춤 + 한글 단어 잘림 허용**을 기본값으로 한다. 새로 만들 때도, 수정할 때도, **문단 하나·표 하나만 건드려도** 이 둘은 반드시 들어간다.

## ★ 실행 게이트 — 저장 직전 마지막 줄에서 무조건

감정인이 여러 번 지적한 사고 패턴은 다음과 같다.

> 표를 새로 만들거나 문단을 교체한 뒤 **그 새 문단들이 규격에서 빠진 채** 저장된다. 기존 문단은 맞춤이 되어 있어 겉보기엔 멀쩡하고, 새로 넣은 표 셀만 왼쪽 정렬·단어 잘림 미적용으로 남는다.

그래서 규칙은 "필요하면 돌린다"가 아니라 **"감정 DOCX를 `save()` 하기 직전에 항상 돌린다"** 이다.

```
docx 수정 작업  →  enforce_docx_typography(path)  →  검증 3종  →  보고
```

문장 감사(appraisal-reader-audit)·표 삽입·금액 치환·서식 정합 등 **어떤 작업이든 그 끝에 이것을 붙인다.** 빠뜨렸으면 그 작업은 미완성이다.

## 규칙

| 항목 | OOXML | Word UI |
|---|---|---|
| 양쪽 맞춤 | `<w:jc w:val="both"/>` | 단락 → 맞춤: 양쪽 |
| 한글 단어 잘림 허용 | `<w:wordWrap w:val="0"/>` | 단락 → 한글 입력 체계 → 「한글 단어 잘림 허용」 체크 |

- 표지·제목·서명부·표 머리글 등 **이미 center/right 인 문단의 정렬은 바꾸지 않는다.** 본문성 문단이 left 로 남아 있으면 both 로 교정한다.
- `wordWrap="0"`은 **표 안 문단을 포함한 전 문단**에 넣는다. 좁은 표 셀에서 줄 끝이 벌어지는 것을 막는 것이 실제 목적이므로, 표를 새로 만들었으면 그 셀들이 1순위 대상이다.
- 적용은 3곳 모두. 하나만 하면 변환기·한글(HWP) 이관에서 유실된다.
  1. `styles.xml` 의 `docDefaults/pPrDefault/pPr` (문서 기본값 — 이후 새로 쓰는 문단에 자동 적용)
  2. 본문 스타일(`Normal`, `List Paragraph`, 사용자 정의 `바탕글`·`제출문 본문`·`- 본문`·`가. 본문` 등)
  3. 전 문단 직접 지정

## 실행

```python
# enforce_docx_typography.py
import sys, shutil, os
from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
BODY_STYLES=('Normal','List Paragraph')
WW_STYLES=('Normal','List Paragraph','MS바탕글','- 표내용','제목붙임')
def _set(pPr,tag,val):
    e=pPr.find(qn('w:'+tag))
    if e is None: e=OxmlElement('w:'+tag); pPr.append(e)
    e.set(qn('w:val'),val)
def _paras(doc):
    for p in doc.paragraphs: yield p
    for t in doc.tables:
        for r in t.rows:
            for c in r.cells:
                for p in c.paragraphs: yield p
def enforce(path):
    tmp='/tmp/_typo_'+os.path.basename(path); shutil.copyfile(path,tmp)
    d=Document(tmp)
    dd=d.styles.element.find(qn('w:docDefaults')); pd=dd.find(qn('w:pPrDefault'))
    if pd is None: pd=OxmlElement('w:pPrDefault'); dd.insert(0,pd)
    ppr=pd.find(qn('w:pPr'))
    if ppr is None: ppr=OxmlElement('w:pPr'); pd.append(ppr)
    _set(ppr,'wordWrap','0'); _set(ppr,'jc','both')
    for s in d.styles:
        try: name=s.name
        except Exception: continue
        if name in WW_STYLES:
            el=s.element; pPr=el.find(qn('w:pPr'))
            if pPr is None: pPr=OxmlElement('w:pPr'); el.insert(0,pPr)
            _set(pPr,'wordWrap','0')
            if name in BODY_STYLES: _set(pPr,'jc','both')
    ww=jc=0
    for p in _paras(d):
        pPr=p._p.get_or_add_pPr()
        e=pPr.find(qn('w:wordWrap'))
        if e is None or e.get(qn('w:val'))!='0': _set(pPr,'wordWrap','0'); ww+=1
        j=pPr.find(qn('w:jc'))
        if j is None:
            if len(p.text)>25: _set(pPr,'jc','both'); jc+=1        # 새로 만든 문단은 jc 자체가 없다
        elif j.get(qn('w:val'))=='left' and len(p.text)>25:
            j.set(qn('w:val'),'both'); jc+=1
    d.save(tmp)
    data=open(tmp,'rb').read()
    with open(path,'r+b') as f: f.write(data); f.truncate()   # Dropbox 마운트는 'wb' 가 막힌다
    return ww,jc
```

> `jc` 요소가 **아예 없는 문단**(스크립트로 새로 만든 문단·복제한 표 셀)이 실제 사고의 원인이다. `left` 만 찾으면 걸리지 않으므로 위와 같이 **없는 경우도 both 로 채운다.**

## ★ 제목 계층 들여쓰기 고정 + 목차 자동 쪽번호 (2026-11-19 감정인 확정 — 감정서·회보서 공통)

사고 사례(2025가소2018): 큰 제목·작은 제목·본문 단락의 앞 여백이 제각각이었다. 원인은 스타일 상속(Normal·List Paragraph·「가. 본문」), 번호 목록(numPr)의 들여쓰기, 직접 지정(left·leftChars)이 섞인 것이다. 목차 쪽번호는 손으로 쳐 넣은 값이라 실제 쪽과 어긋나 있었다.

### ⑤ 단계마다 들여쓰기는 하나 — 모든 본문 문단에 직접 w:ind

| 단계 | 예 | left | hanging |
|---|---|---|---|
| 대제목 | 1. 개요 / 5. 결론 | 0 | — |
| 중제목 | 1.1 … / 감정사항 N. / 감정보완사항 N. | 0 | — |
| 질문 줄 | 「가.1~2 ｜ …」 | 0 | — |
| 소제목 | 1) 2) | 200 | — |
| ■ 소표제 | ■ … | 200 | — |
| 「-」 글머리 본문 | 번호 목록·직접 입력 「- 」 | 880 | 440 |
| 세부항목 | (1) (2), 「· 」「○ 」 | 1320 | 440 |
| 일반 본문 | 글머리 없음 | 880 | — |

- leftChars·firstLineChars는 지우고 right는 보존한다. 상속에 기대지 않는다.
- 같은 단계 제목의 글꼴·크기·굵기는 첫 제목 기준으로 통일한다. 제목에는 keepNext를 건다.
- 제외: 표지·제출문·요약문·목차 서식, 가운데 정렬한 장 간지, 캡션, 표 안, 글자.

### ⑥ 목차 쪽번호는 PAGEREF 필드 — 손으로 쓴 숫자 금지

- 목차 표의 쪽번호 칸을 `PAGEREF _TocCMXnn \h` 필드로 바꾸고, 본문 제목에 책갈피 `_TocCMXnn`을 건다. 목차 모양은 그대로 둔다. TOC 필드로 새로 만들지 않는다(목차 스타일이 바뀐다).
- 필드의 캐시값은 기존 숫자를 그대로 둔다. Word에서 Ctrl+A → F9로 갱신한다. updateFields 팝업 설정은 쓰지 않는다.
- 이미 필드인 행은 건너뛰므로 여러 번 돌려도 결과가 같다.

### 실행

```
python heading_indent_toc.py <docx>                       # 검사
python heading_indent_toc.py <docx> --apply --out <새.docx>
```
정본 스크립트를 쓴다(Claude는 사건마다 같은 로직을 다시 짜지 않는다). 순서는 heading_indent_toc → enforce_docx_typography → body_typeset → a4_layout → (Word) F9 → appraisal_gate. 저장 전에 문단 텍스트가 전후 동일한지 확인한다.

### 검증
- 같은 단계 문단의 실효 들여쓰기가 모두 같은지
- 재검사에서 「목차 자동쪽번호 0행」이 나오는지(수동 행이 남지 않음)
- 렌더 PDF의 목차 숫자가 꼬리말 쪽번호와 같은지

## 조판 정리 규칙 (2026-11-14 보충 — 감정인 지시)

**범위:** 표지·제출문·요약문·목차는 제외. 감정의견 본문, 본문 표, 표 아래 각주만 손댄다.
**원칙:** 글자는 한 글자도 고치지 않는다. 들여쓰기(w:ind)·탭(w:tabs)·표 열 너비(tblGrid·tcW)만 조정한다. 새 스타일 생성 금지. 스타일(「가. 본문」 등)·글꼴·크기·줄 간격·양쪽 맞춤은 그대로 둔다.

### ② 「-」 글머리 문단 내어쓰기 통일
- 대상: 텍스트가 「- 」로 시작하는 본문 문단 전부. 하위 단계 「· 」「○ 」 등도 같은 방식.
- 기준값: 문서 안에서 이미 맞춰 둔 글머리 문단의 **실효 들여쓰기 값**(스타일 상속 포함 left/hanging/firstLine)과 「-」 뒤 처리 방식(공백 한 칸 or 탭 하나·탭 위치)을 읽어 기준으로 삼는다. 여러 파일(항목별 회보서 등)을 한꺼번에 처리할 때는 한 파일의 기준값을 전 파일에 동일 적용한다.
- 결과: 「-」 위치 = 첫 줄 들여쓰기, 둘째 줄 이후 = 「-」 다음 글자 첫 자와 세로 정렬(내어쓰기). 둘째 줄이 「-」 아래로 오면 불합격.
- 「-」 뒤 공백은 기준 문단 방식으로 통일(한 칸 또는 탭 하나).
- 하위 단계는 같은 내어쓰기 방식으로 한 단계 안쪽. 문서에 하위 단계 기준 문단이 있으면 그 값을 따른다.

### ③ 표 아래 각주 「- 주:」의 「-」 삭제
- 대상: 「- 주:」「- 주)」「- 자료:」처럼 「-」 뒤에 주·자료 표기가 오는 문단.
- 맨 앞 「- 」(하이픈+뒤 공백/탭)만 지워 「주: …」로 시작하게 한다. run이 쪼개져 있어도 해당 문자만 제거.
- 내어쓰기: 둘째 줄부터 「주:」 다음 글자 첫 자에 맞춘다.
- 「주:」 뒤 글자는 건드리지 않는다.

### ④ 표 셀 두 줄 꺾임 해소
- 대상: 본문의 모든 표. 예) 머리칸 「요율」→「요/율」, 「6.5%」→「6.5 / %」, 「합 계」 꺾임.
- 짧은 항목(요율, %, 단위, 구분, 합계, 숫자·금액)이 셀 안에서 두 줄로 꺾이면 그 열을 넓혀 한 줄에 들어가게 한다. `w:tblGrid/w:gridCol`과 각 셀 `w:tcW`를 함께 고치고, `gridSpan` 병합셀을 고려한다.
- **표 전체 너비는 유지.** 넓힌 만큼은 글자 여유가 가장 많은 열(구분·업체명·기준 금액 등)에서 줄인다.
- 줄인 열에 새 꺾임이 생기면 안 된다. 조정 후 모든 셀을 다시 확인한다.
- 필요 폭은 실제 글꼴(에이투지체 TTF)로 잰 폭 + 셀 좌우 여백 216 twip + 여유 30 이상으로 잡는다. 추정치(한글 ≈ 글자크기, 숫자 ≈ 0.55배)는 글꼴을 구할 수 없을 때만 쓴다.

#### ④-1 표 셀 꺾임 — 2026-11-19 확인 사항 (2025가소2018)
- **「한글 단어 잘림 허용」(wordWrap=0) 때문에 여러 어절 항목도 글자 중간에서 꺾인다**(「감정서 작/성」 「현장 제/시」). 짧은 항목은 어절 단위가 아니라 **항목 전체 폭**이 한 줄에 들어가게 잡는다.
- 지금 한 줄인 칸은 줄인 뒤에도 한 줄이어야 한다. 실제 사고는 폭을 내준 열에서 「B02호·102호 현/장」처럼 새로 꺾인 것이었다.
- 배분 순서는 ① 여유 열에서 가져오기 ② 표 너비가 본문 폭(9,072 twip)보다 좁으면 본문 폭까지만 넓히기 ③ 그래도 모자라면 서술형 열을 2~3줄로 늘리기다. 짧은 항목이 우선이다.
- 붙여 쓴 머리칸(「감정인보관」 「감정서첨부」)은 어절 사이에 줄바꿈(w:br)을 넣어 두 줄로 세운다. 글자는 그대로다.
- **판정 렌더는 반드시 에이투지체를 설치한 상태에서 한다.** 대체 글꼴로 렌더하면 폭이 달라져 꺾임 판정과 쪽수가 모두 틀린다(이 사건은 대체 글꼴 32쪽, 실제 글꼴 30쪽). 글꼴 창고에 접근할 수 없으면 Google Drive 커넥터로 `에이투지체-*.ttf`(3Light·4Regular·5Medium·6SemiBold·7Bold)를 받아 `~/.fonts`에 설치하고 `fc-cache -f`를 실행한다.
- 표 안에 표준이 아닌 글꼴(예: 원가계산 구성표의 「전주공예고딕체」)이 있으면 표 안 표준인 에이투지체 3 Light로 맞추고 보고한다. 「감정의견」 밴드(맑은 고딕)는 손대지 않는다.
- Codex와 같이 쓰는 정본은 `70_스킬정본/appraisal-docx-body-typeset/SKILL.md` §3-1이다. 내용을 바꾸면 두 곳을 함께 고친다.
- 금지: 셀 글꼴 크기·자간 축소, 머리행 음영·굵기·테두리·셀 여백 변경.
- 원래 긴 서술형 셀(비고, 산식 설명 등)의 여러 줄은 그대로 둬도 된다.

### ⑦ 원문자(①) 목록 앞 한 줄 띄움 (2026-11-28 감정인 확정)
- 본문 문단 바로 뒤에 ①로 시작하는 목록이 오면 그 사이에 빈 문단 하나를 둔다. 빈 문단은 앞 문단의 문단 서식을 복제하고 글자는 넣지 않는다.
- 소제목(「1) …」「가) …」) 바로 뒤의 ①은 띄우지 않는다.
- 공용 게이트 G15가 검사하고, `--fix`가 빈 문단을 넣는다. Codex도 같은 게이트를 쓴다.
- 같은 게이트 G14는 문단 서식 요소 순서와 「각주 번호만 있고 각주 내용은 없는 경우」를 잡는다. 둘 다 Word에서 「복구」 창이 뜨는 원인이었으므로 위반 0건일 때만 저장한다.

### 공통 금지
- 빈 문단 일괄 삭제, 페이지 나누기 삭제, 표·그림·도형 앵커 문단 삭제 금지.
- 문장·수치·금액·표 번호 변경 금지.
- LibreOffice로 재저장 금지(서식 훼손). python-docx/lxml로 XML 수준에서 처리.
- 처리 전후 전체 텍스트를 비교한다. 허용되는 차이는 (a) 각주 앞 「- 」 삭제 (b) 글머리 뒤 공백↔탭 통일뿐이다. 그 밖의 차이가 있으면 되돌린다.

### 조판 정리 검증
- 같은 단계 「-」 문단의 들여쓰기 실효값이 모두 같은지
- 「- 주」「- 자료」로 시작하는 문단이 0건인지
- 표 셀에서 짧은 항목이 두 줄로 꺾인 곳이 0건인지
- 페이지 수가 바뀌었으면 목차 쪽번호를 다시 맞춘다(필드면 결과 쪽번호만, 수동이면 쪽번호 숫자만).
- 보고는 처리 건수만 짧게: 「글머리 N개 문단 / 각주 N개 / 표 N개(조정한 열)」.

## 검증 (보고 전 필수)

```python
d=Document(path)
bad_jc=[p.text[:30] for p in _paras(d)
        if len(p.text)>25 and (p._p.pPr is None or p._p.pPr.find(qn('w:jc')) is None
                               or p._p.pPr.find(qn('w:jc')).get(qn('w:val'))=='left')]
bad_ww=sum(1 for p in _paras(d)
           if p._p.pPr is None or p._p.pPr.find(qn('w:wordWrap')) is None
           or p._p.pPr.find(qn('w:wordWrap')).get(qn('w:val'))!='0')
assert not bad_jc and bad_ww==0, (bad_jc[:5], bad_ww)
```

① 본문 문단 중 `jc` 미지정·`left` 0건 ② 전 문단 `wordWrap='0'` ③ docDefaults 에 두 값 존재 — 세 개를 모두 확인하고 결과를 숫자로 보고한다.

## 주의

- **Word 로 문서가 열려 있으면 쓰기가 막힌다.** 같은 폴더의 `~$<파일명>.docx` 잠금파일을 먼저 확인하고, 있으면 감정인에게 닫아 달라고 한 뒤 실행한다(모르고 덮어쓰면 Word 저장과 충돌해 편집분이 날아간다). 감정인이 직접 편집 중이면 **작업본을 따로 만들어 두고 대기**한다.
- 문단 서식만 건드리고 텍스트·런(rFonts·크기·굵기)·표 구조·페이지 설정은 손대지 않는다.
- 표지·제출문 등 템플릿 앞부분의 정렬·줄간격은 appraisal-template-integrity 규칙에 따라 보호한다.
- 폰트 규격과 함께 납품 전 체크리스트에 넣는다.