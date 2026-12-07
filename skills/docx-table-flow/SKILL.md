---
name: "docx-table-flow"
description: "감정서·회보서 DOCX에서 표가 통째로 다음 쪽으로 밀리지 않게 쪽에 걸쳐 흐르게 하고, 「감정보완사항 N.」 항목 제목은 새 쪽에서 시작하게 한다. 감정 DOCX 수정·저장·납품 전 항상 적용."
---

# docx-table-flow — 표는 걸쳐 흐르고, 항목은 새 쪽에서

정본: 공유 드라이브 `00_AI파이선/1000_Obsidian/70_스킬정본/docx-table-flow/` (SKILL.md + docx_table_flow.py). Claude·Codex 공통. 2026-11-17 사용자 확정. 스크립트는 정본 폴더 것을 그대로 쓴다(사건 폴더에 복제 금지).

## 규칙 (예외 없음)
1. **표는 절대 통째로 다음 쪽으로 밀리지 않는다.** 표는 쪽 중간에서 시작해 다음 쪽으로 걸쳐 이어지고, 표 앞에 빈 여백을 남기지 않는다.
   - 표 행의 「행 나누기 안 함」(w:cantSplit) 해제
   - 표 안 문단의 「다음 문단과 함께」(keepNext)·「줄 나누지 않음」(keepLines) 해제
   - 떠 있는 표(w:tblpPr)는 본문 흐름 표로 바꿈
   - 표 앞 본문 글머리(「-」)·「주:」·빈 문단의 keepNext 해제 — 사슬로 표를 끌고 가는 원인
   - 표·그림 제목(「표 1-1.」「그림 2-1.」)의 keepNext는 남긴다 → 제목은 표 첫 줄과 같은 쪽
   - 머리행 반복(w:tblHeader)은 남긴다
2. **항목 제목은 새 쪽에서 시작한다.** 「감정보완사항 N.」「감정사항 N.」「신청사항 N.」 제목 문단에 pageBreakBefore를 준다(pPr 안 pStyle·keepNext·keepLines 다음 위치).
   - 제목 바로 앞의 수동 쪽 나눔 문단(빈 문단 + w:br page)과 빈 문단은 지운다 (이중 나눔·빈 쪽 방지)
   - 쪽 나눔을 빈 문단·수동 나눔으로 만들지 않는다
3. 표지·제출문·요약·목차 등 앞부분은 건드리지 않는다. 본문 시작 문단(기본 「감정 보완 사항」) 이후만 처리.
4. 쪽 수가 바뀌면 목차 쪽번호는 Word에서 확인한다. LibreOffice 렌더 쪽수는 Word와 다르다.

## 실행
```
python docx_table_flow.py 회보서.docx 회보서.docx --start "감정 보완 사항"
python docx_table_flow.py 회보서.docx --check      # 위반 건수만, 0이면 통과(exit 0)
```
- 감정서 본문은 `--start "<본문 첫 장 제목>"`, 항목 제목 형식이 다르면 `--heading "<정규식>"`.
- 정본 스크립트에 접근할 수 없으면 위 규칙 1~3을 python-docx/lxml로 같은 방식으로 적용한다.
- 저장·납품 직전 `--check` 0건 확인(appraisal-final-gate와 함께).

## 확인
- LibreOffice로 PDF를 만들어 쪽마다 첫 줄을 보고, 항목이 쪽 첫 줄에서 시작하는지, 내용이 거의 없는 빈 쪽이 없는지 본다.
- 그림(이미지 문단)은 쪽을 나눌 수 없어 넘어갈 수 있다. 허용.

## 함께 쓰는 규칙
- appraisal-template-integrity: 앞부분 서식 불가침. 빈 문단 일괄 삭제는 금지하되, 「항목 제목 바로 앞 빈 문단」 정리는 이 스킬의 예외.
- appraisal-docx-typography, appraisal-final-gate: 저장 직전 함께 실행.