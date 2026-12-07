# cmx.quantity-v2-project/1.0 저장파일 스키마

정본 구현: `00_AI파이선/06_건설감정전용/quantity_v2_project_io.py`
(export_project / import_project / find_project_by_name / save_json / load_json).
스키마를 바꿔야 하면 이 모듈을 고치고 앱·스킬이 같이 따른다. 별도 포크 금지.

```json
{
  "schema": "cmx.quantity-v2-project/1.0",
  "exported_at": "2026-07-24T21:00:00",
  "source": "claude-cowork | v2-app",
  "project": {
    "name": "2024나43185 이태원 체크인",
    "case_no": "2024나43185",
    "site": "서울 용산구 이태원로 158",
    "client": "서울서부지법 제2-1민사부",
    "status": "active",
    "room_dims": null
  },
  "groups": [
    {
      "ord": 1, "number": "1", "name": "구조사", "defect_type": "",
      "memo": "원고 소계: 공급가액 4,000,000 ...",
      "items": [
        {
          "ord": 1, "name": "01. 이태158_구조검토 용역", "spec": "", "unit": "식",
          "formula_raw": "1", "formula_clean": "", "qty": null,
          "mat_cost": null, "lab_cost": null,
          "memo": "원고 제출내역 기준 / 원고금액 4,000,000",
          "part": "구조검토 용역", "location": "", "row_color": null
        }
      ]
    }
  ],
  "diagram_presets": [
    {"name": "B1F 홀 56.69㎡(도면)", "shape": "rect",
     "dimensions": {"shape": "rect", "W": "10.05", "H": "5.64", "D": "2.95"}}
  ],
  "drawing_refs": {
    "index_md": "10_도면자동수량산출/00_도면MD_인덱스.md",
    "handoff": "10_도면자동수량산출/수량산출_핸드오프.json",
    "note": "…",
    "facts": [
      {"fact_id": "F-32BAD0BE0C40", "label": "B1F HALL 56.69㎡ + KITCHEN 20.36㎡",
       "value": 77.05, "unit": "㎡", "source": "220604_준공도서 p.3", "status": "confirmed"}
    ]
  }
}
```

## 필드 규칙

- `qty`는 null로 두면 앱이 열 때 formula_raw로 재계산한다. 수량 미확정 행은
  formula_raw="" + qty null (앱에서 입력 대기).
- `formula_raw`: 한글 라벨 + 숫자·연산자만. `×`/`÷` 허용(앱이 변환). 숫자 섞인
  영문 라벨 금지(부위·규격 칸으로 분리).
- `row_color`: 산출필요 `#e67e22`, 도면근거 참고 `#2980b9`, 제외는 앱이 자동(빨강).
- `drawing_refs`는 DB meta 테이블 `drawing_refs::<project_id>` 키에 저장되어
  내보내기 시 그대로 복원된다.
- `diagram_presets.dimensions`는 RoomDiagramDialog `_collect_dims` 키 체계
  (shape/W/H/…, D=층고). rect 외 형태는 _SHAPE_DEFS 파라미터 키를 따른다.

## DB 매핑

projects(room_dims TEXT=JSON) / groups(ord,number,name,defect_type,memo)
/ items(ord,name,spec,unit,formula_raw,formula_clean,qty,mat_cost,lab_cost,memo,part,location,row_color)
/ diagram_presets(name,shape,dimensions JSON) / meta(k,v).
id는 'p'+uuid4().hex[:12].
