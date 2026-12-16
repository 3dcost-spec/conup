# blog-image-merge — 세부 기준

[SKILL.md](../SKILL.md)에서 분리한 원문이다(내용 무수정).

NotebookLM pptx는 슬라이드마다 통짜 이미지 1장이 박혀 있다. 렌더가 아니라 **blob 추출**:
```python
from pptx import Presentation
for i, s in enumerate(Presentation(pptx).slides, 1):
    for sh in s.shapes:
        if sh.shape_type == 13:   # PICTURE
            open(f"slides/s{i:02d}.{sh.image.ext}", "wb").write(sh.image.blob)
```
폭 1600px·JPEG q90으로 다운스케일해 `jpg/sNN.jpg`를 만든다.
