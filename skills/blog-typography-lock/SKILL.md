---
name: "blog-typography-lock"
description: "블로그·카페 발행용 DOCX의 타이포그래피와 문단 간격을 고정하는 스킬. 제목 22pt / 부제 11.5pt / 소제목 13pt / 본문 10.5pt / 캡션 8.5pt 위계를 강제하고, 문단 내부 줄간격은 1줄(single, line 240)로, 문단 사이는 빈 문단 정확히 한 칸으로 통일한다. 워드 문단여백(spacing after)에 의존하지 않고 실제 빈 문단을 삽입하므로 네이버·티스토리·카페에 붙여넣어도 원문과 같은 모양이 나온다. '문단 간격 조절', '단락 한 칸씩', '타이틀 크기 조절', '줄 간격 한 줄로', '블로그에 올릴 수 있게', '카페에 붙여넣기', '문단이 붙어서 나와', '줄이 안 띄워져', '제목 크기 이상해' 등의 키워드가 나오거나, report-minimal-mono-v2·deep-research-blog로 블로그 원문 DOCX를 만들 때 항상 함께 적용할 것. 발행 산출물(manifest·wix·SNS) 생성은 blog-image-merge 스킬을 이어서 사용한다."
---

# blog-typography-lock — 블로그 발행용 타이포그래피·문단 간격 고정

블로그·카페에 붙여넣었을 때 원문 DOCX와 **같은 모양**이 나오도록, 제목 위계와 문단 간격을
docx-js 빌드 단계에서 고정하는 규칙. `report-minimal-mono-v2`(우버 흑백 미니멀)의 상위
규칙으로 함께 적용하고, 이어서 `blog-image-merge`로 발행 산출물을 만든다.

## ★ 절대 규칙 1 — 간격은 spacing이 아니라 '빈 문단'으로 만든다

워드의 문단 뒤 여백(`spacing.after`)은 HTML/네이버 에디터로 옮길 때 대부분 사라진다.
그래서 **모든 콘텐츠 블록의 `after`는 0으로 두고, 블록 사이에 빈 문단을 정확히 하나씩**
넣는다. 이렇게 해야 docx·HTML·네이버·카페 4곳에서 같은 모양이 나온다.

```js
// 문단 사이 '한 칸' — 본문과 같은 크기의 빈 문단 1개
function gap() {
  return new Paragraph({
    spacing: { after: 0, line: 240 },
    children: [new TextRun({ text: "", font: FONT, size: 21 })],
  });
}
```

## ★ 절대 규칙 2 — 문단 내부 줄간격은 1줄(single)

모든 본문 문단은 `spacing: { line: 240 }`(= 1줄). 1.15/1.3배 금지. 표 셀 내부만
`line: 276`을 허용한다(밀도 유지).

## ★ 절대 규칙 3 — 폰트 pt가 곧 위계다

`blog-image-merge`의 manifest 생성기가 **pt 값으로 제목/본문/캡션을 판정**하므로
아래 표를 벗어나면 발행 결과의 위계가 깨진다.

| 역할 | pt | docx size | bold | 비고 |
|---|---|---|---|---|
| 아이브로우 | 8 | 16 | true | 영문 대문자 라벨. 발행 시 manifest에서 제거 |
| 제목 | 22 | 44 | true | 문서당 1개. line 264 |
| 부제 | 11.5 | 23 | true | 제목 바로 아래 1줄 |
| 소제목 | 13 | 26 | true | 「N. 제목」 형식 + 하단 헤어라인. line 264 |
| 본문 | 10.5 | 21 | false | 강조 조각만 bold+검정 |
| 캡션·주석 | 8.5 | 17 | false | 근거자료·면책 문구 |

본문 안에서 특정 구절만 강조할 때는 문단을 통째로 굵게 만들지 말고 **TextRun 조각**으로
쪼갠다. 문단 전체가 bold가 되면 발행기가 소제목으로 오판한다.

```js
function body(segs, opts = {}) {
  const arr = typeof segs === "string" ? [segs] : segs;
  return new Paragraph({
    spacing: { after: opts.after ?? 0, line: 240 },
    children: arr.map((s) => typeof s === "string"
      ? new TextRun({ text: s, font: FONT, size: 21, color: opts.color ?? BODY })
      : new TextRun({ text: s.t, font: FONT, size: 21, bold: !!s.b,
                      color: s.b ? INK : (opts.color ?? BODY) })),
  });
}
// 사용: body(["평문 ", { t: "강조", b: true }, " 이어지는 평문"])
```

## 조립 — children 배열 정규화

콘텐츠를 순서대로 담은 뒤, **타이틀 블록 이후 모든 요소 사이에 `gap()`을 자동 삽입**한다.
연속 빈 문단이 생기지 않도록 루프에서 한 번만 넣는다.

```js
const HEAD_BLOCK = 4; // eyebrow, title, subtitle, hairline — 이 넷은 서로 붙인다
const flowed = children.slice(0, HEAD_BLOCK);
for (let i = HEAD_BLOCK; i < children.length; i += 1) {
  if (i > HEAD_BLOCK) flowed.push(gap());
  flowed.push(children[i]);
}
// sections[0].children = flowed
```

- 타이틀 블록(아이브로우·제목·부제·구분선)은 **서로 붙인다** — 사이에 빈 문단 금지.
- 소제목 앞뒤에도 `gap()` 한 칸씩. 소제목의 `before/after`는 0으로 둔다.
- 표 앞뒤에도 `gap()` 한 칸씩(python-docx로 세면 연속 빈 문단 2개로 보이지만 실제로는
  표가 사이에 있으므로 정상이다).

## 검증 — 빌드 직후 반드시 실행

```bash
python3 -c "
from docx import Document
d=Document('out.docx'); ps=d.paragraphs
for p in ps:
    sz=next((r.font.size.pt for r in p.runs if r.font.size), None)
    if p.text.strip(): print(f'({sz}pt) {p.text.strip()[:60]}')
prev=False; consec=0
for i,p in enumerate(ps):
    b=not p.text.strip()
    if b and prev: consec+=1
    prev=b
print('연속 빈 문단:', consec)
"
```

합격 기준 3가지:

1. **pt 분포가 22 / 11.5 / 13 / 10.5 / 8.5 다섯 단계**로만 나온다. 다른 값이 섞이면 위계가 깨진 것.
2. **연속 빈 문단은 표 앞뒤에서만** 나타난다(그 외 0). 표가 없으면 0이어야 한다.
3. 소제목 개수가 목차와 일치한다.

## 발행으로 넘길 때 (blog-image-merge §8-2 대응)

이 규칙대로 만든 원문은 manifest 후처리가 거의 필요 없지만, 아래 셋은 항상 확인한다.

- **제목 조각 제거**: manifest `blocks` 첫머리에 남은 제목급(px 37 등) 블록은 삭제한다.
  `title` 필드가 이미 제목을 갖고 있으므로 본문에 중복되면 안 된다. 아이브로우 라벨도 뺀다.
- **부제 지정**: 표지 이미지 직후 첫 텍스트 블록은 `bold=true, px=17`로 고정한다.
- **px 목표 분포**: 본문 `18/false` · 부제 `17/true` · 소제목 `22/true` · 캡션 `14/false`.
  `bold && 18 <= px < 22`인 블록은 17로 내린다(인용문이 소제목으로 승격되는 사고 방지).
  단, **크기와 빈 줄을 한 조건에 묶지 말 것** — px를 내리면서 빈 줄 로직까지 건드리면
  본문이 한 덩어리로 발행된다.

```python
# manifest 후처리 표준 코드
bl = [b for b in m['blocks'] if not (b.get('type')=='text' and b.get('px')==37)]
for b in bl:                                   # 부제
    if b.get('type')=='text' and b.get('text','').strip():
        b['bold']=True; b['px']=17; break
for b in bl:                                   # 인용문 승격 방지
    if b.get('type')=='text' and b.get('bold') and 18 <= b.get('px',0) < 22:
        b['px']=17
out=[]                                          # 연속 빈 블록 접기
for b in bl:
    if b.get('type')=='text' and not b.get('text','').strip():
        if not out or (out[-1].get('type')=='text' and not out[-1].get('text','').strip()):
            continue
        b['px']=18; b['bold']=False
    out.append(b)
m['blocks']=out
```

## Do / Don't

- **Do**: `after: 0` + `gap()` 조합, 줄간격 `line: 240`, 강조는 TextRun 조각으로,
  빌드 직후 pt 분포·연속 빈 문단 검증
- **Don't**: `spacing.after`로 문단 간격 만들기, 문단 전체 bold, 표 셀 밖에서 `line: 276`,
  제목·부제·소제목에 표에 없는 임의 pt 사용

## 관련 스킬

- 흑백 미니멀 서식 본체: `report-minimal-mono-v2`
- 발행 산출물(manifest·wix_build·SNS): `blog-image-merge`
- 원문 집필: `deep-research-blog`


## 단계별 검증 기준

공통규칙 [rules/skill-standard.md](../../rules/skill-standard.md) 규칙 1. 검증을 통과하지 못하면 다음 단계로 넘어가지 않는다. 「검증 — 빌드 직후 반드시 실행」의 합격 기준 3가지를 2단계 기준으로 쓴다.

| 단계 | 검증 (통과해야 다음 단계) |
|---|---|
| 1 빌드 | 모든 콘텐츠 블록 `after: 0`, 본문 `line: 240`, 블록 사이 `gap()` 한 칸. 문단 전체 bold 0개 |
| 2 빌드 직후 검증 | pt 분포 22 / 11.5 / 13 / 10.5 / 8.5 다섯 단계만. 연속 빈 문단은 표 앞뒤에만(그 외 0). 소제목 수 = 목차 수 |
| 3 발행 인계 | manifest에 제목급(px 37) 블록 0개, 부제 `bold=true, px=17`, `bold && 18 <= px < 22` 블록 0개 |

## 실패-대응 표

| 증상 | 원인 | 대응 | 해결 안 되면 |
|---|---|---|---|
| pt 분포에 다른 값이 섞임 | 표에 없는 임의 pt 사용 | 해당 문단을 위계 표 값으로 고쳐 재빌드 | 어긋난 문단 목록을 보고하고 중단 |
| 연속 빈 문단이 표 밖에서 나옴 | `gap()` 중복 삽입 | 조립 루프에서 한 번만 넣게 고침 | 위치를 보고하고 중단 |
| 발행 후 문단 간격이 사라짐 | `spacing.after`로 간격을 만듦 | `after: 0` + `gap()`으로 바꿈 | 발행 결과 캡처와 함께 보고 |
| 인용문이 소제목으로 발행됨 | 문단 전체 bold 또는 px 18~21 bold | TextRun 조각 강조, manifest px 17로 내림 | 해당 블록을 보고 |
| 본문이 한 덩어리로 발행됨 | px 조정과 빈 줄 로직을 한 조건에 묶음 | 두 조건을 분리 | 중단하고 보고 |

## 완료 보고

단계별 검증 결과(통과/실패/생략과 이유)와 pt 분포·연속 빈 문단 수·소제목 수를 보고한다.
