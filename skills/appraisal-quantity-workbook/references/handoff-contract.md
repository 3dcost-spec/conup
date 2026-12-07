# GPT·Cowork → CMX 수량산출 핸드오프

두 AI 환경은 자유 형식 응답을 Excel로 바로 보내지 않고 아래 공통 JSON을 만든다.

## 구조

```json
{
  "schema": "cmx.appraisal-quantity-handoff/1.0",
  "case": {
    "case_no": "2026가합00000",
    "title": "사건명",
    "project_path": "C:/.../해당 사건 프로젝트"
  },
  "generated_by": {
    "provider": "gpt-codex",
    "model": "gpt-5.6"
  },
  "source_manifest": [
    {
      "source_id": "SRC-001",
      "path": "도면/평면도.pdf",
      "sha256": "원본 파일 해시",
      "type": "pdf"
    }
  ],
  "methodology": [
    {
      "method_id": "M-001",
      "note": "하자보수비 산정 방법론.md",
      "section": "보수범위",
      "applied_rule": "보수·재시공 범위 판단 원칙"
    }
  ],
  "methodology_decisions": [
    {
      "decision_id": "D-001",
      "question_number": "1",
      "issue": "규격 미달 외장재의 산정 방법",
      "options": [
        "부분보수",
        "철거 후 전면재시공",
        "정상규격 시공비와 실제규격 시공비의 차액"
      ],
      "recommended_option": "정상규격 시공비와 실제규격 시공비의 차액",
      "selected_option": "정상규격 시공비와 실제규격 시공비의 차액",
      "reason": "기능 회복 가능성과 과잉보수 방지",
      "status": "approved",
      "approved_by": "user",
      "approved_at": "2026-07-24T12:10:00",
      "feedback": "창호도 같은 방식으로 검토"
    }
  ],
  "evidence": [
    {
      "evidence_id": "EV-001",
      "source_id": "SRC-001",
      "fact_id": "F-PDF-0001",
      "kind": "drawing",
      "page": 3,
      "locator": "p.3 bbox=(...)",
      "fact": "침실1 내부 폭",
      "value": 3.2,
      "unit": "m",
      "status": "confirmed"
    },
    {
      "evidence_id": "EV-002",
      "source_id": "SRC-002",
      "fact_id": "SITE-H01-W",
      "kind": "site_measurement",
      "locator": "현장조사서 H-01 / 사진 H-01 / 실측표 H-01",
      "fact": "침실1 내부 폭 현장실측",
      "value": 3.18,
      "unit": "m",
      "status": "confirmed"
    }
  ],
  "appraisal_questions": [
    {
      "number": "1",
      "original_text": "감정신청사항 원문",
      "interpretation": "산출 대상과 제외 조건",
      "methodology": "적용 방법론과 사건별 산정 방법",
      "assumptions": [],
      "exclusions": [],
      "items": [
        {
          "item_id": "Q-1-001",
          "part": "방수",
          "location": "4층 테라스",
          "name": "우레탄 도막방수 재시공",
          "spec": "노출형",
          "unit": "㎡",
          "formula_text": "테라스 바닥(12.5×3.2)-개구부(1.0×2.0)",
          "formula_excel": "(12.5*3.2)-(1.0*2.0)",
          "evidence_ids": ["EV-001"],
          "method_ids": ["M-001"],
          "decision_id": "D-001",
          "status": "computed",
          "memo": ""
        }
      ]
    }
  ],
  "conflicts": [],
  "unresolved": [],
  "audit": {
    "created_at": "2026-07-24T12:00:00",
    "skill_version": "1.0"
  }
}
```

## 상태

| 상태 | 의미 | 산식 |
|---|---|---|
| `computed` | 사건 근거와 방법론이 확인됨 | 텍스트·Excel 산식 필수 |
| `review_required` | 근거 충돌 또는 해석 검토 필요 | 확정 Excel 산식 금지 |
| `measurement_required` | 치수·수량 실측 필요 | 확정 Excel 산식 금지 |
| `excluded` | 감정범위에서 제외 | 산식 0과 제외 이유 필수 |

## 근거 종류

- `drawing`: 도면 MD/JSON의 치수·위치·높이·개구부
- `site_measurement`: 감정인 현장실측
- `site_observation`: 현장조사서의 관찰 사실
- `photo`: 사진번호와 촬영정보
- `video`: 영상 파일과 타임스탬프
- `test`: 시험·계측 원자료
- `document`: 계약서·시방서·견적서·감정신청서

## 검증 게이트

- `computed`에는 `formula_text`, 안전한 `formula_excel`, `evidence_ids`, `method_ids`가 모두 있어야 한다.
- 방법 선택이 결과를 바꾸는 `computed` 항목에는 사용자 승인 상태인 `decision_id`가 있어야 한다.
- 근거 ID는 `evidence`, 방법론 ID는 `methodology`, 원본 ID는 `source_manifest`에 실제 존재해야 한다.
- `formula_excel`에는 숫자와 `+ - * / ( ) .`만 허용한다.
- `review_required`와 `measurement_required`에는 확정 Excel 산식을 넣지 않는다.
- 같은 ID를 중복 사용하지 않는다.
- 현장실측과 도면이 다르면 `conflicts`에 두 값과 채택 이유를 남긴다.
- 당사자 진술은 수치 근거로 사용하지 않는다.
- 원본 SHA256이 달라지면 기존 도면 MD를 재생성한다.
- 가능한 방법이 둘 이상이면 추천안만 자동 채택하지 않고 `수량산출_방법론_선택안.md`로 사용자 피드백을 받는다.

## 토큰 절약 순서

1. `00_도면MD_인덱스.md`와 사건 자료 인벤토리만 읽는다.
2. 요청과 관련된 `*_도면정보.md` 및 현장조사서의 관련 부위만 읽는다.
3. 선택한 사실 ID 주변 JSON 레코드만 읽는다.
4. `review_required` 근거만 원본 PDF 페이지·DWG 객체·사진·영상 구간에서 확인한다.
5. 결과에는 원본 전문 대신 근거 ID, 방법론 ID, 산식만 남긴다.
