# 수량산출 입력 규격

## 최상위

```json
{
  "schema": "cmx.quantity-takeoff-config/1.0",
  "case": {"id": "사건 ID", "title": "문서 제목"},
  "sources": [],
  "items": []
}
```

## sources

| 필드 | 필수 | 설명 |
|---|---|---|
| `id` | 예 | 산식에서 참조할 고유 ID |
| `kind` | 예 | DXF 좌표원장, PDF 벡터원장, MD, 현장실측 등 |
| `path` | 예 | 원본 또는 원장 경로 |
| `sha256` | 권장 | 원본 판본 고정값 |
| `page` | 선택 | PDF 페이지 |
| `coordinate_space` | 선택 | `cad_model`, `cad_paperspace`, `pdf_vector` |

## items

| 필드 | 필수 | 설명 |
|---|---|---|
| `id` | 예 | 수량 항목 고유 ID |
| `name` | 예 | 항목명 |
| `space` | 예 | 층·실·구역 |
| `unit` | 예 | ㎡, ㎥, m, EA 등 |
| `existing_quantity` | 권장 | 기존 최종 수량 |
| `tolerance` | 예 | 일치 판정 허용오차 |
| `evidence_status` | 예 | 근거상태 |
| `note` | 권장 | 한계·변경근거 |
| `components` | 예 | 하위 산식 배열 |

## components

| 필드 | 필수 | 설명 |
|---|---|---|
| `id` | 예 | 구성요소 ID |
| `name` | 예 | 벽면, 바닥 분할, 창호 등 |
| `role` | 예 | `gross`, `addition`, `deduction` |
| `operation` | 예 | `multiply`, `sum`, `polyline_length` |
| `values` | 연산별 | 곱·합 입력값 |
| `labels` | 권장 | 가로, 세로, 높이, 두께, 개수 |
| `points` | 선길이 | 좌표점 배열 |
| `factor` | 선택 | 반복계수 |
| `source_refs` | 예 | 출처 ID와 객체·좌표·페이지 |

## 좌표 참조 예

```json
{
  "id": "WALL-A",
  "name": "북측 벽",
  "role": "gross",
  "operation": "multiply",
  "values": [9.38, 2.95],
  "labels": ["길이(m)", "높이(m)"],
  "source_refs": [
    "SRC-DXF:Layout1:entity-handle",
    "SRC-PDF-FL01:word bbox=(1114.5037,268.7905,1135.0059,276.9135)"
  ]
}
```

## 판정 규칙

- `abs(재산출값-기존값) <= tolerance`: 일치
- 표시 수량은 별도 반올림하고 정밀 계산값을 보존한다.
- 역산값은 `current_formula_reconstructed`로 표시한다.
- 좌표 폐합이 안 되거나 원점이 불명확하면 `measurement_required`로 남긴다.
