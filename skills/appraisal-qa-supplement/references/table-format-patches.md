# appraisal-qa-supplement — 세부 기준

> [SKILL.md](../SKILL.md)에서 분리한 세부 기준이다(공통규칙 규칙 4). 내용은 원문 그대로 옮겼다.

## 16. ★ 표 제목(캡션) 양식 — 2026.05.07 신규


- 위치: 표 직전 paragraph
- 정렬: **가운데 정렬** (`<w:jc w:val="center"/>`)
- 폰트: **에이투지체 4 Regular**
- 크기: **12pt**
- 굵기: 보통 (Bold 아님)
- 형태: 「표 가-1  본 감정 ES 사항 2. 3개 시나리오 비교」 — `[ ]` 같은 점 표기 제거

## 17. ★ 종합 변경표 위치 — 2026.05.07 신규

본 회보로 인한 「감정금액 종합 변경표」는 **요약표 직후**에 배치 (앞쪽). 본문 마지막의 종합표는 삭제.

- 표 컬럼: 「감정 항목 / 원감정(1차) / 본 회보(피고N차) / 차 액」
- 행: 추가공사비 / 물가변동 ES / 하자보수 공용부 / 하자보수 추가 / 종합 합계
- 위치: 「감정의견 요약표」 → **종합 변경표** → 사항 가. → 사항 나.

이상 §11~§17 규칙은 appraisal-qa-supplement / appraisal-supplement-report / appraisal-draft 모든 회보·감정서 작성 시 일관 적용한다.

---

## 18. ★ 자동 글머리표(numPr) 박멸 — 2026.05.07 v3

워드의 자동 글머리표 기능 때문에 표 캡션 paragraph 앞에 점(•)이 자동 표시되는 경우가 있다. 이를 박멸하기 위해 후처리 시 **모든 `<w:p>`의 `<w:numPr>` element를 강제 제거**한다.

```python
for p in tr.iter(Q('p')):
    pPr = p.find(Q('pPr'))
    if pPr is not None:
        num = pPr.find(Q('numPr'))
        if num is not None: pPr.remove(num)
```

이 후처리는 본문·표·캡션·헤더 모두에 일괄 적용. paragraph 자체의 텍스트 내용·스타일은 영향 없음.

## 19. ★ 표 라벨 hanging indent — 2026.05.07 v3

표 첫 컬럼(라벨)이 `①·②·③·④·⑤·⑥·⑦·⑧·⑨·⑩` 으로 시작할 때 자동으로 hanging indent 적용:

```python
ind.set(Q('left'), '300')      # 약 0.5cm
ind.set(Q('hanging'), '300')
ind.set(Q('firstLine'), '0')
```

효과:
- 첫 줄: `① 추가공사비 (감정사항`
- 둘째 줄: ` ` ` ` ` `추가공사비 (감정사항` ← `①` 다음 위치로 들여쓰기

다른 셀(헤더·숫자·일반 라벨)은 들여쓰기 0 유지.

## 20. ★ 강조 기호 ★ 사용 금지 — 2026.05.07 v3

❌ 라벨에 `★` 기호 사용 금지 (예: `★ ④ 하자보수 — 추가 6건`)
✓ 강조는 굵기·색·헤더 위치로만 (예: `④ 하자보수 — 추가 6건 (본 회보 추가)`)

요약표·종합 변경표·차수별 산정표 등 모든 표의 라벨에 ★ 기호 사용 X.

## 21. ★ 요약표 빈 행 제거 — 2026.05.07 v3

요약표(템플릿 4행 구조)에서 사용 행이 3개 이하인 경우, **마지막 빈 행은 element 자체를 제거**한다 (텍스트만 비우면 빈 행이 잔존).

```python
if len(t1.rows) >= 4:
    row4 = t1.rows[3]
    row4._element.getparent().remove(row4._element)
```

이상 §11~§21 규칙은 appraisal-qa-supplement / appraisal-supplement-report / appraisal-draft 모든 회보·감정서 작성 시 일관 적용한다.

---

## 22. ★ 표 번호 — 연번 통일 (2026.05.07 v4)

표 캡션의 번호는 사항 분류(가-1·가-2·나-1)가 아닌 **전체 연번**으로 한다.

- ❌ "표 가-1  본 감정 ES 3개 시나리오 비교" / "표 나-1  하자보수 변경표"
- ✓ "표 1.   본 감정 ES 3개 시나리오 비교" / "표 8.   하자보수 변경표"

본문에서 표를 인용할 때도 「표 1」, 「표 2」, ..., 「표 8」 식으로 일관 표기.
요약표 직후의 종합 변경표는 별도 표 번호 없이 「본 회보로 인한 감정금액 종합 변경표」 캡션만.

## 23. ★ 본문 paragraph 후처리 금지 (★★★ 절대 규칙)

후처리 시 **본문 paragraph(표 외부)에 indent·numPr 변경 절대 금지**. 본문은 사용자가 작성한 그대로 보존.

```python
# ✓ 표 안만 처리
table_p_set = set()
for tbl in tr.iter(Q('tbl')):
    for p in tbl.iter(Q('p')):
        table_p_set.add(id(p))

for p in tr.iter(Q('p')):
    pPr = p.find(Q('pPr'))
    if pPr is None: continue
    # autoSpace는 모든 paragraph (한글 가독성)
    if pPr.find(Q('autoSpaceDE')) is None:
        pPr.insert(0, etree.Element(Q('autoSpaceDE')))
    if pPr.find(Q('autoSpaceDN')) is None:
        pPr.insert(0, etree.Element(Q('autoSpaceDN')))
    # numPr·ind 변경은 표 안 paragraph에만
    if id(p) in table_p_set:
        num = pPr.find(Q('numPr'))
        if num is not None: pPr.remove(num)
        # ind는 셀별 별도 처리
```

본문 paragraph에 numPr·ind 강제 변경 시 사용자가 작성한 들여쓰기·자동 글머리표(필요한 경우)가 사라져 본문이 깨진다는 사용자 클레임 발생.
**autoSpace + NBSP만 본문에 적용.** 그 외 어떠한 paragraph 속성도 본문에서 강제 변경 금지.

이상 §11~§23 규칙은 appraisal-qa-supplement / appraisal-supplement-report / appraisal-draft 모든 회보·감정서 작성 시 일관 적용한다.

---

## 24. ★ 표 셀 vertical alignment — 가운데 정렬 강제 (2026.05.07 v5)

모든 표 셀의 vertical alignment를 가운데로 강제하여 텍스트가 셀 위쪽에 치우치지 않도록 함.

```python
for tc in tbl.iter(Q('tc')):
    tcPr = tc.find(Q('tcPr'))
    if tcPr is None:
        tcPr = etree.SubElement(tc, Q('tcPr'))
        tc.insert(0, tcPr)
    vAlign = tcPr.find(Q('vAlign'))
    if vAlign is not None: tcPr.remove(vAlign)
    vAlign = etree.SubElement(tcPr, Q('vAlign'))
    vAlign.set(Q('val'), 'center')
```

데이터 표·요약표·질의박스·변경표 등 모든 표에 일괄 적용. 셀 높이가 자동 조정되더라도 텍스트가 셀 정중앙에 위치.

## 25. ★ 종합 변경표 첫 컬럼 헤더 텍스트 명시

종합 변경표의 첫 컬럼 헤더는 「감정 항목」으로 명시. 빈 칸으로 두지 말 것.

- 헤더 행 첫 셀 텍스트: `감정 항목`
- 폰트: 에이투지체 4 Regular 12pt + 가운데 정렬 + 검정
- 음영: `#D9D9D9` (데이터 표 헤더 양식)

---

## 26. ★★★ 인접 표 사이 빈 paragraph 강제 삽입 — 표 합쳐짐 방지 (2026.05.07 v6)

워드(.docx)는 두 `<w:tbl>`이 paragraph 없이 인접하면 **하나의 표로 자동 합쳐 표시**한다. 이 때문에 종합 변경표와 질의 박스가 합쳐져 컬럼이 어그러지는 버그가 발생한다.

후처리에서 모든 인접 표 사이에 빈 paragraph를 강제 삽입하여 분리:

```python
body = tr.find(Q('body'))
children = list(body)
for i in range(len(children) - 1):
    cur = children[i]
    nxt = children[i+1]
    if cur.tag == Q('tbl') and nxt.tag == Q('tbl'):
        empty_p = etree.Element(Q('p'))
        pPr = etree.SubElement(empty_p, Q('pPr'))
        etree.SubElement(pPr, Q('autoSpaceDE'))
        etree.SubElement(pPr, Q('autoSpaceDN'))
        cur.addnext(empty_p)
```

이는 모든 회보서·감정서 docx 후처리에 반드시 포함. 표 사이에 캡션 paragraph가 있어도 후속 표가 또 인접한 경우 두 번째 표끼리 합쳐질 수 있음.

---

## 27. ★ 종합 변경표 첫 셀 헤더 — 「구분」 (2026.05.07 v8)

종합 변경표의 첫 컬럼 헤더는 짧게 「구분」으로 통일.

- ❌ "감정 항목" (너무 길면 첫 셀에 본문 텍스트 침투 시 헷갈림)
- ✓ "구 분" (짧고 명확)

## 28. ★ 종합 변경표 위/아래 빈 paragraph 명시 (표 합쳐짐 완전 차단)

종합 변경표 만들 때 위에 **빈 paragraph + 캡션 + 종합표 + 빈 paragraph** 구조로 명시 분리.

```python
# 요약표 다음
empty_after = insert_caption_after_anything(t1._element, "")
cap_z = insert_caption_after_anything(empty_after._element, "본 회보로 인한 감정금액 종합 변경표")
make_table(cap_z, ...)
```

후처리에서 인접 표 사이 빈 paragraph 삽입은 **반복 처리** (한 번 삽입 후에도 다른 인접 쌍이 발생할 수 있으므로 changed flag로 다 끝날 때까지 반복):

```python
changed = True
while changed:
    changed = False
    children = list(body)
    for i in range(len(children) - 1):
        if children[i].tag == Q('tbl') and children[i+1].tag == Q('tbl'):
            empty_p = etree.Element(Q('p'))
            pPr = etree.SubElement(empty_p, Q('pPr'))
            etree.SubElement(pPr, Q('autoSpaceDE'))
            etree.SubElement(pPr, Q('autoSpaceDN'))
            children[i].addnext(empty_p)
            changed = True
            break
```

이상 §11~§28 규칙은 appraisal-qa-supplement / appraisal-supplement-report / appraisal-draft 모든 회보·감정서에 일관 적용한다.

---

## 29. ★★★ 종합 변경표 다음에 페이지 break 강제 (★ 표 합쳐짐 완전 차단)

빈 paragraph만으로는 워드의 표 자동 병합이 일부 케이스에서 여전히 발생. 종합 변경표 직후에 **페이지 break paragraph 강제 삽입**으로 다음 페이지 시작 보장.

```python
# 종합 변경표(두 번째 표) 다음에 페이지 break paragraph
all_tables = [el for el in body if el.tag == Q('tbl')]
if len(all_tables) >= 2:
    second_table = all_tables[1]
    br_p = etree.Element(Q('p'))
    br_pPr = etree.SubElement(br_p, Q('pPr'))
    etree.SubElement(br_pPr, Q('autoSpaceDE'))
    etree.SubElement(br_pPr, Q('autoSpaceDN'))
    br_r = etree.SubElement(br_p, Q('r'))
    br_br = etree.SubElement(br_r, Q('br'))
    br_br.set(Q('type'), 'page')
    second_table.addnext(br_p)
```

종합표는 페이지 1(요약표 다음 페이지)에서 끝나고, 다음 페이지(2)부터 사항 가. 헤더·질의 박스 시작 → 표 절대 합쳐지지 않음.

---

## 30. ★★★ doc.tables 인덱스 충돌 방지 (★ 절대 규칙)

새 표를 doc.body 중간에 삽입하면 `doc.tables` 인덱스가 즉시 밀린다. 이후 코드에서 `doc.tables[N]`로 직접 접근 시 잘못된 표에 텍스트가 덮어씌워지는 치명적 버그가 발생한다.

**예시 — v25 버그:**
```python
# 1. 요약표 처리 (Table 1)
# 2. 종합 변경표 추가 → 새 Table 2가 됨, 원래 Table 2~4는 +1씩 밀림
# 3. 질의 박스 갱신
for i, q in enumerate(quotes):
    set_cell_text(doc.tables[i+1].rows[0].cells[0], q, ...)  # ❌ 종합표를 가. 질의 박스로 오인
```

**해결 — 표 추가 시 인덱스 +1 보정:**
```python
# 종합표 추가 후 — 질의 박스 갱신 시 인덱스 +1 명시 보정
for i, q in enumerate(quotes):
    set_cell_text(doc.tables[i+2].rows[0].cells[0], q, ...)  # ✓ +1 보정
```

**권장 — 인덱스 사용 자제, 표 객체 직접 참조:**
```python
# 표 만들 때 변수에 저장
total_table = make_table(...)
# 표 객체로 직접 접근
total_table.rows[0].cells[0]  # 인덱스 충돌 영향 없음
```

또는 **텍스트 기반 표 식별** (가장 안전):
```python
def find_table_by_first_cell(doc, prefix):
    for t in doc.tables:
        if t.rows[0].cells[0].text.strip().startswith(prefix):
            return t
    return None
```

## 31. ★ 종합 변경표 첫 셀 안전장치 — 후처리 「구 분」 복원

만일 표 인덱스 충돌로 종합 변경표 첫 셀에 본문 텍스트가 잘못 들어간 경우, 후처리에서 자동 복원:

```python
# 종합 변경표(두 번째 표) 첫 셀 안전장치
if len(d.tables) >= 2:
    second = d.tables[1]
    first_cell_text = second.rows[0].cells[0].text.strip()
    # 헤더가 "구 분", "감정 항목" 등 짧은 라벨이 아니면 비정상
    if not (first_cell_text.startswith("구") or 
            first_cell_text.startswith("감정 항목") or
            first_cell_text.startswith("번") or
            len(first_cell_text) < 20):
        # 헤더 강제 복원
        second.rows[0].cells[0].text = ""
        # set_cell_text(...)로 "구 분" 채움
```

**적용 범위**: 종합 변경표(요약표 직후 위치)에만 적용. 다른 표(질의 박스·데이터 표)에는 적용 금지.

---

## 32. ★ 모든 paragraph numPr 박멸 (★ 표 제목 점 박멸 강화)

캡션·본문·셀 등 **모든 paragraph**의 `<w:numPr>`를 후처리에서 강제 제거. 본문 paragraph에 적용 시 사용자가 작성한 자동 글머리표가 사라질 위험은 있으나, 자동 글머리표가 표 제목 앞에 점(•) 형태로 자동 생성되는 버그가 더 심각하므로 모든 paragraph numPr 박멸을 적용한다.

```python
for p in tr.iter(Q('p')):
    pPr = p.find(Q('pPr'))
    if pPr is None: continue
    num = pPr.find(Q('numPr'))
    if num is not None: pPr.remove(num)
```

## 33. ★ 모든 표 너비 통일 (16cm = 9072dxa)

```python
BODY_WIDTH_DXA = 9072
for tbl in tr.iter(Q('tbl')):
    tblPr = tbl.find(Q('tblPr')) or etree.SubElement(tbl, Q('tblPr'))
    tblW = tblPr.find(Q('tblW')) or etree.SubElement(tblPr, Q('tblW'))
    tblW.set(Q('w'), str(BODY_WIDTH_DXA))
    tblW.set(Q('type'), 'dxa')
    jc = tblPr.find(Q('jc')) or etree.SubElement(tblPr, Q('jc'))
    jc.set(Q('val'), 'center')
```

## 34. ★ 요약표 헤더 양식 — 데이터 표와 통일

요약표(첫 번째 표) 헤더를 데이터 표 양식과 동일하게:
- fill: `#D9D9D9` (연회색)
- 폰트: 에이투지체 4 Regular 12pt
- 글자색: 검정
- ❌ Bold 사용 금지
- 가운데 정렬

진한 회색(595959) + 흰색 굵게는 사용하지 않음. **모든 표 헤더가 동일 양식**.

---

## 35. ★★★ 표 폰트 크기 — 헤더 11pt / 본문 10pt (2026.05.07 v12)

기존 헤더 12pt(sz=24) / 본문 11pt(sz=22) 한 단계씩 낮춤:
- **헤더**: 11pt (sz=22) + 에이투지체 4 Regular + 검정 + Bold X
- **본문**: 10pt (sz=20) + 에이투지체 3 Light + 검정

코드 적용:
```python
target_sz = '22' if is_header else '20'
font_name = '에이투지체 4 Regular' if is_header else '에이투지체 3 Light'
sz.set(Q('val'), target_sz)
```

## 36. ★★★ shd 595959 박멸 — 모든 레벨 (셀·paragraph·run)

진한 회색 음영(`#595959`)이 cell 레벨 외에도 paragraph·run 레벨에 별도 적용되어 있어서 단순히 cell shd만 변경해도 글자 배경이 진한 회색으로 남는 버그 발생.

**해결**: 모든 `<w:shd fill="595959">`를 일괄 `D9D9D9`로 변환 + 모든 `<w:highlight>` 제거.

```python
for shd in tr.iter(Q('shd')):
    if shd.get(Q('fill')) == '595959':
        shd.set(Q('fill'), 'D9D9D9')
for hl in list(tr.iter(Q('highlight'))):
    hl.getparent().remove(hl)
```

또한 흰색 글자(`#FFFFFF`)도 일괄 검정으로:
```python
for color in tr.iter(Q('color')):
    if color.get(Q('val')) == 'FFFFFF':
        color.set(Q('val'), '000000')
```

## 37. ★ 표 폭 9000dxa 균등 분할

```python
PAGE_WIDTH = 9000  # 약 16cm
col_w = PAGE_WIDTH // n_cols

# tblGrid 균등
tblGrid = etree.Element(Q('tblGrid'))
for _ in range(n_cols):
    gc = etree.SubElement(tblGrid, Q('gridCol'))
    gc.set(Q('w'), str(col_w))

# 모든 셀 tcW 동일
tcW.set(Q('w'), str(col_w))
tcW.set(Q('type'), 'dxa')

# tblLayout fixed (자동 조정 X)
tblLayout.set(Q('type'), 'fixed')
```

## 38. ★ 셀 margin 통일

```python
tcMar = etree.SubElement(tcPr, Q('tcMar'))
for side, w_val in [('top','80'),('bottom','80'),('left','100'),('right','100')]:
    sm = etree.SubElement(tcMar, Q(side))
    sm.set(Q('w'), w_val); sm.set(Q('type'), 'dxa')
```

---

## 39. ★ 표 안 paragraph spacing after/before = 0 (★ 셀 안 텍스트 간격 통일)

표 안 paragraph는 워드 기본 단락 양식의 「간격 뒤 8pt」(spacing after=160 twentieths)가 자동 적용되어 셀 안 텍스트 간격이 어색하게 벌어진다. 모든 표 안 paragraph에 spacing after/before=0 강제.

```python
for tbl in tr.iter(Q('tbl')):
    for p in tbl.iter(Q('p')):
        pPr = p.find(Q('pPr'))
        if pPr is None:
            pPr = etree.SubElement(p, Q('pPr')); p.insert(0, pPr)
        spacing = pPr.find(Q('spacing'))
        if spacing is None: spacing = etree.SubElement(pPr, Q('spacing'))
        spacing.set(Q('after'), '0')
        spacing.set(Q('before'), '0')
        spacing.set(Q('line'), '276')  # 1.15 라인
        spacing.set(Q('lineRule'), 'auto')
```

본문 paragraph는 건드리지 않음 — 표 안 paragraph에만 적용.


---
