---
name: cad-coordinate-quantity-takeoff
description: CAD(DXF/DWG)·설계도면 PDF에서 객체 좌표와 치수를 JSON 원장으로 추출하고, 가로×세로×높이×두께×개수 및 개구부 공제를 표시하는 재현 가능한 건설 수량산출 MD·JSON·연결형 XLSX를 만든다. 법원 건설감정 수량산출서의 근거 보완, 기존 수량 역검증, 도면 자동 수량산출, 좌표별 재산출, 일위대가 적용 물량 산출에 사용한다. 실비·증빙액만 적용하는 항목에는 사용하지 않는다.
---

# CAD 좌표 기반 상세 수량산출

## 목적

도면 원본부터 최종 수량 셀까지 다음 연결을 보존한다.

`원본 해시 → CAD/PDF 객체 좌표 → 치수 구성요소 → 상세 산식 → 항목 수량 → 기존 수량 비교`

최종값만 제시하지 말고 벽 각 면, 바닥 다각형, 높이, 두께, 개구부, 개수와 더하기·빼기 흐름을 모두 기록한다.

## 필수 원칙

1. 원본을 덮어쓰지 않는다. 새 결과 폴더와 새 XLSX 후보본을 만든다.
2. 실제 증빙·실비로만 반영하는 항목은 좌표 수량산출 대상에서 제외한다.
3. 기존 최종 수량은 기준값으로 보존한다. 재측정값이 달라지면 기존값·재산출값·차이·변경근거를 함께 기록한다.
4. 도면에서 직접 확인되지 않은 치수는 역산해 확정하지 않는다.
5. 좌표계마다 `cad_model`, `cad_paperspace`, `pdf_vector`를 구분한다.
6. CAD 객체가 누락되거나 OLE/뷰포트로만 존재할 때 PDF 벡터를 보완 출처로 사용하되, CAD 직접값처럼 표시하지 않는다.
7. 반올림은 표시 단계에서만 한다. 내부 계산값과 표시 수량을 분리한다.
8. 모든 출력은 원본 경로와 SHA-256을 포함한다.

## 초정밀 감사 모드

사용자가 기존 최종 수량을 유지하면서 상세 기본산식·좌표·가감 근거를 보완하거나 법원 제출용 재현성을 요구하면 `references/precision-audit-protocol.md`를 읽고 적용한다.

이 모드의 핵심은 수량을 먼저 바꾸는 것이 아니라 `원본 판본 → 좌표·명기치수 → 최하위 산식 → 기존값 대조 → 보류항목`을 닫는 것이다. 정밀값과 표시값이 기존값에 일치하면 수량·내역서·감정서 금액을 유지하고 산식 첨부만 보강한다.

## 감정서 첨부형 한 칸 산식 모드

사용자가 복잡한 연결형 백데이터는 그대로 보존하고 감정서에 붙일 간결한 최종 수량산출서를 요구하면 `references/attachment-formula-output.md`를 읽고 적용한다.

이 모드에서는 새 첨부형 XLSX를 원본 옆에 만들고, 수량 열은 고정한 채 산식 열 한 칸 안에 `최하위 치수 → 총면적 → 개구부·비시공부 공제 → 순수량 → 표시수량`을 모두 다중행 텍스트로 기록한다. 증빙·실비 직접인정 행은 제외하고, 미확정 공제나 절사 차이는 숨기지 않는다.

## 납품 회귀 차단 게이트

감정서 첨부형 XLSX·PDF를 만들거나 수정하면 `references/delivery-regression-gate.md`를 읽고 반드시 적용한다.

다음은 납품 차단 조건이다.

- 상세본을 내역서 직접항목만 모은 축약본으로 교체함
- 기존 상세본의 사용범위·항목수·산식칸 수가 감소함
- 벽 산식에서 `각 면 길이×높이 → 총벽면적 → 개구부 공제 → 순면적` 중 하나가 빠짐
- 최종 검수로 확정된 수량·금액과 상세 산식의 합계가 다름
- 근거 없는 `미연결 공제`를 역산해 기존값에 억지로 맞춤
- XLSX 백데이터 열까지 축소·삭제하거나, 반대로 첨부 PDF에 백데이터 열을 모두 인쇄해 산식이 읽히지 않음

납품 XLSX에는 백데이터 연결열을 보존하고, 첨부 PDF에는 기본적으로 `NO~수량~산식` 핵심열만 크게 인쇄한다. 생성 후 `scripts/validate_attachment_delivery.mjs`를 실행해 프로젝트별 게이트 JSON을 통과하지 못하면 납품 파일을 교체하거나 합본하지 않는다.

서울서부 2024나43185 사건은 `assets/attachment-delivery-gate-2024na43185.json`을 사용한다. 이 사건의 최종 서명은 `수량산출서!A1:P79`, 75개 항목, 상세산식 48칸 이상이며 `A1:J42` 축약본은 최종본으로 금지한다.

## 작업 순서

### 1. 대상 분리

- 기존 수량산출서에서 `증빙실비반영`, 용역, 전문공사 일괄액은 제외한다.
- 도면·규격·개수·면적·길이·체적으로 산출한 항목만 목록화한다.
- 기존 수량, 단위, 산식 텍스트, 행 번호를 기록한다.

### 2. 원본 고정

- DWG는 직접 파싱하지 말고 같은 판본의 DXF가 있으면 DXF를 우선한다.
- DXF가 없으면 승인된 변환 방식으로 DXF를 만든 뒤 원본과 변환본 해시를 함께 기록한다.
- PDF 도면은 페이지 번호와 도면번호를 기록한다.

### 3. 좌표원장 생성

```text
python scripts/extract_cad_ledger.py INPUT.dxf -o cad_ledger.json --expand-blocks
python scripts/extract_pdf_page_vectors.py INPUT.pdf --page 3 -o page_vectors.json
python scripts/query_ledger.py cad_ledger.json --text "HALL|KITCHEN|DE-09"
python scripts/query_pdf_vectors.py page_vectors.json --kind words --text "HALL|KITCHEN|2950"
python scripts/query_pdf_vectors.py page_vectors.json --summary
```

### 4. 측정 구성요소 작성

`references/quantity-config-schema.md`를 따른다.

- 기존 자동수량산출 앱의 운영 DB에 실 프리셋이 있으면 `diagram_presets.dimensions`를 읽기 전용으로 조회하고, `project_id`·프리셋 ID·DB SHA-256을 함께 보존한다.
- 프리셋의 `W`, `H`, `CH`, 문·창호 규격을 총벽면적과 개구부 공제로 풀어 쓰며, 프리셋에 저장된 최종 벽면적만 단독 사용하지 않는다.
- 벽: 각 벽 길이 × 높이, 벽별 가산
- 개구부: 가로 × 세로 × 개소, 공제
- 바닥·천장: 폐합 다각형 좌표의 면적 또는 검증된 직사각형 분할합
- 몰딩·배관: 좌표 구간별 길이합
- 콘크리트·미장: 면적 × 두께
- 반복 부재: 단위 수량 × 개수

예:

```text
B1F 홀 총벽면적
= 10.050×2×2.950 + 5.640×2×2.950
= 92.5710㎡

개구부 공제
= 2.510×1.410×2 + 0.420×1.410×1
= 7.6704㎡

벽 순면적
= 92.5710 − 7.6704
= 84.9006㎡
```

### 5. JSON·MD 자동생성

```text
python scripts/build_quantity_takeoff.py takeoff_input.json \
  --preset-db OPERATING_DB.sqlite \
  --project-id PROJECT_ID \
  --json-output takeoff_result.json \
  --md-output takeoff_result.md
```

`--preset-db`와 `--project-id`는 실 프리셋이 있을 때 함께 사용한다. DB는 반드시 읽기 전용으로 열고 `PRAGMA integrity_check`를 통과해야 한다.

구성요소 산식·부호, 기존값 대비 차이, 허용오차, 근거상태를 확인한다.

### 6. 연결형 XLSX 생성

스프레드시트 작성은 `@oai/artifact-tool`로 수행한다.

필수 시트:

- `수량산출서`: 표시 수량과 사람이 읽는 산식
- `상세산식`: 치수·면수·높이·개수·공제와 실제 계산식
- `좌표원장`: 출처 ID, 도면, 객체, 좌표
- `검증요약`: 기존값, 정밀 계산값, 표시값, 차이, 판정
- `보류항목`: 숨은 공제, 절사 차이, 좌표 미폐합, 규격 충돌과 현재 처리

요약 수량을 하드코딩하지 말고 `상세산식 → 검증요약 → 수량산출서`로 셀 연결한다.

### 7. 검증

- 생성 XLSX를 다시 불러 모든 대상 시트와 공식 셀을 검사한다.
- `#REF!`, `#DIV/0!`, `#VALUE!`, `#NAME?`, `#N/A`를 검색한다.
- MD·JSON·XLSX의 결과가 동일한지 비교한다.
- 기존 최종값이 유지되거나, 변경 시 변경근거가 기재됐는지 확인한다.

## 근거상태

- `cad_direct`: CAD 모델 좌표 직접 측정
- `cad_paperspace`: CAD 배치공간 객체 직접 측정
- `pdf_vector_calibrated`: PDF 벡터와 명기치수로 보정 측정
- `drawing_annotation`: 도면 명기 면적·개수 사용
- `current_formula_reconstructed`: 기존 결과에서 산식 구조만 복원
- `measurement_required`: 경계·높이·두께를 추가 확인해야 함

`current_formula_reconstructed`만 있는 치수로 최종 수량을 변경하지 않는다.

## 포함 스크립트

- `extract_cad_ledger.py`: DXF 객체·블록·해치·뷰포트 좌표원장
- `query_ledger.py`: CAD 원장 검색·측정
- `render_ledger_svg.py`: 좌표 객체 시각화
- `extract_pdf_page_vectors.py`: PDF 선·곡선·문자 좌표원장
- `query_pdf_vectors.py`: PDF 좌표 검색·색상 요약
- `build_quantity_takeoff.py`: 산식 평가, 운영 DB 실 프리셋 복구 및 JSON·MD 생성
- `create_linked_workbook.mjs`: 기존 수량산출서에 연결형 시트 추가
- `create_linked_workbook_v3.mjs`: 결과 JSON을 읽어 전층 상세산식·좌표원장·검증요약·보류항목과 최종 수량 셀 연결
- `create_attachment_formula_workbook.mjs`: 산식 매핑 JSON으로 수량 열을 보호하면서 감정서 첨부형 한 칸 상세산식 XLSX 생성·재열기·전 시트 렌더링
- `validate_attachment_delivery.mjs`: 프로젝트별 납품 게이트 JSON으로 상세본 구조·항목수·산식수·필수 산식 토큰·구판값 혼입을 검사하고 실패 시 종료
- `verify_linked_workbook_v3.mjs`: 전체 시트 렌더링·핵심범위 점검·수식 오류 검색
- `inspect_xlsx.mjs`: XLSX 재열기·수식 검증

## 완료 기준

- 원본 해시가 있다.
- 각 수량이 구성요소 산식까지 내려간다.
- 각 구성요소가 좌표 또는 명기치수 출처를 가진다.
- 공제와 가산의 부호가 보인다.
- 기존값과 재산출값을 비교할 수 있다.
- MD·JSON·XLSX가 재실행 가능하다.
- 미확정 치수는 확정값과 구분된다.
- 프로젝트별 납품 회귀 차단 게이트가 통과한다.
