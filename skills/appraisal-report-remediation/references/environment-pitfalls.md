# appraisal-report-remediation — 세부 기준

> [SKILL.md](../SKILL.md)에서 분리한 세부 기준이다(공통규칙 규칙 4). 내용은 원문 그대로 옮겼다.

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
