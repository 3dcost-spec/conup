# blog-image-merge — 세부 기준

[SKILL.md](../SKILL.md)에서 분리한 원문이다(내용 무수정).

> `after_para` 오름차순으로 정렬(표지 -1 맨 앞). **같은 앵커에 2장 금지**(addnext라
> 순서가 뒤집힌다). 대응 슬라이드 없는 도표는 비워 두고 사용자에게 보고한다.

```json
{"placements": [
  {"image": "jpg/s01.jpg", "after_para": -1,  "note": "표지"},
  {"image": "jpg/s03.jpg", "after_para": 41,  "note": "2.사건개요 → 표"},
  {"image": "jpg/s10.jpg", "after_para": 140, "note": "클로징"}
]}
```
