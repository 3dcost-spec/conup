# blog-image-merge — 세부 기준

[SKILL.md](../SKILL.md)에서 분리한 원문이다(내용 무수정).

```bash
python - <<'PY'
from docx import Document
d = Document(r"<원문.docx>")
for i,p in enumerate(d.paragraphs):
    sz=next((r.font.size.pt for r in p.runs if r.font.size), None)
    print(f"[{i}] ({sz}pt) {p.text.strip()[:90]}")
PY
```
빈 문단도 인덱스를 차지한다 — 배치 앵커로 쓰기 좋다. 표가 어느 문단 뒤에 오는지는
`doc.element.body.iterchildren()`로 `w:p`/`w:tbl` 순서를 세어 확인한다.
**폰트 pt가 곧 위계다**: 본문 10.5(기본, 지정 없음) / 인용 11 / 소제목 13 / 캡션 8.
