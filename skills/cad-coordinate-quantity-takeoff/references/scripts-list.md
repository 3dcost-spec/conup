# cad-coordinate-quantity-takeoff — 세부 기준

> [SKILL.md](../SKILL.md)에서 분리한 세부 기준이다(공통규칙 규칙 4). 내용은 원문 그대로 옮겼다.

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
