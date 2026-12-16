# blog-image-merge — 세부 기준

[SKILL.md](../SKILL.md)에서 분리한 원문이다(내용 무수정).

```bash
python "SKILL_DIR/scripts/export_html.py" --docx "<완성본.docx>" \
  --out "<글폴더>/<원문명>_블로그완성본.html" --title "<제목>"
python "SKILL_DIR/scripts/export_html.py" --docx "<완성본.docx>" \
  --out "<글폴더>/<원문명>_네이버붙여넣기용.html" --title "<제목>" \
  --naver-images-dir "<글폴더>/블로그이미지"
```
