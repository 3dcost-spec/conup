# appraisal-fee-estimate — 세부 기준

> [SKILL.md](../SKILL.md)에서 분리한 세부 기준이다(공통규칙 규칙 4). 내용은 원문 그대로 옮겼다.

## Step 5: 엑셀 파일 생성 (산정서 + 팩스표지 동시)


### 5-1. 감정료 산정서 생성

```python
import json, subprocess, os

config = {
    "court":              "수원지방법원 용인시법원 귀중",
    "case_no":            "2025가소206029 손해배상 등 청구의 소",
    "plaintiff":          "김우형",
    "defendant":          "박성규 외 1명",
    "location":           "경기 용인시 수지구 수풍로 38, 수지삼성래미안2차 202동 1603호",
    "appraisal_text":     "1. ...\n2. ...",
    "note_period":        "- 감정기간: 착수 후 60일 소요",
    "note_basis":         "- 감정료 산출 근거 - 대법원 예규 533호 16조, 2025년 건설엔지니어링 단가 적용",
    "total_fee_with_vat": 4_800_000,
    "difficulty":         "보통",
    "submit_date":        "2026-05-04",
    "overhead_rate":      1.2,
    "tech_fee_rate":      0.4
}
with open('/tmp/fee_config.json', 'w', encoding='utf-8') as f:
    json.dump(config, f, ensure_ascii=False, indent=2)

subprocess.run([
    'python3', '<skill_dir>/scripts/generate_fee.py',
    '--output', '<출력폴더>/예상감정료산정서.xlsx',
    '--config', '/tmp/fee_config.json'
], check=True)
```

### 5-2. 팩스표지 동시 생성 (같은 config 재사용)

```python
subprocess.run([
    'python3', '<skill_dir>/scripts/generate_fax_cover.py',
    '--output', '<출력폴더>/팩스표지.xlsx',
    '--config', '/tmp/fee_config.json',   # 산정서와 동일 config 재사용 → court, case_no 자동 추출
    # 아래는 선택사항 (대화에서 받았으면 추가)
    # '--department',    '민사1단독',
    # '--recipient-fax', '031-000-0000',
    # '--recipient-tel', '031-000-0001',
    # '--attachments',   '예상감정료산정서,후보자경력카드',
    # '--send-date',     '',   # 비워두면 "20  년  월  일" 공란으로 출력
], check=True)
```

> **`--send-date` 는 비워둔다(기본값).** 사용자가 팩스 보낼 때 직접 손글씨/엑셀에서 기입.
> **`--department`, `--recipient-fax`** 등은 대화에서 받으면 인자로 넘기고, 없으면 빈칸으로 출력되어 사용자가 직접 채울 수 있다.

### 5-3. 수식 재계산 (산정서만 해당)

```bash
python3 <skill_dir>/../xlsx/scripts/recalc.py <출력폴더>/예상감정료산정서.xlsx
```

### 5-3b. 폰트 고정 (★ 재계산 다음에 반드시 마지막으로 실행)

> recalc(LibreOffice)는 폰트를 Noto 계열로 되돌리므로, **재계산 이후** 폰트 고정을 실행한다.
> 본문 = 에이투지체 3 Light, 타이틀('예상감정료 산정서') = 에이투지체 6 SemiBold. 서명·수식·서식은 보존.

```bash
python3 <skill_dir>/scripts/lock_fonts.py <출력폴더>/예상감정료산정서.xlsx
```


### 5-4. PDF 변환 (선택사항)

```bash
libreoffice --headless --convert-to pdf <출력폴더>/예상감정료산정서.xlsx --outdir <출력폴더>
# 팩스표지는 셀 내장 이미지(FAX 로고) 때문에 PDF 변환을 권장하지 않음(Excel 에서 출력).
```
