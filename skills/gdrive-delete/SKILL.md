---
name: "gdrive-delete"
description: "CMX 공유 드라이브(H:\\공유 드라이브 등 Google Drive) 파일·폴더 삭제 요청 시 Drive 커넥터 trash_file로 휴지통 이동까지 직접 처리하고 재확인한다."
---

# gdrive-delete — Google Drive 파일 삭제

정본: 공유 드라이브 `00_AI파이선/1000_Obsidian/70_스킬정본/gdrive-delete/SKILL.md` (Claude·Codex 공통, 2026-11-07 사용자 확정)

`H:\공유 드라이브\…`는 Google Workspace 공유 드라이브다. "로컬 파일이라 지울 수 없다", "직접 지우시라"로 끝내는 것은 실패다.

## 1. 대상 확정
- 폴더를 실제로 나열해 지울 목록(전체 경로)과 남길 목록을 만든다. 범위가 모호할 때만 한 번 확인한다.
- 기본 보존(명시 지정 없으면 일괄 삭제에서 제외): 사건 `02_받은자료` 원본, `03_도면자동수량산출`의 도면 JSON·MD·DXF, 현행 납품본.

## 2. 실행 — 가능한 첫 경로
1. Google Drive 커넥터: `search_files`(`title contains '…'` 또는 `parentId = '…'`)로 fileId 확인 → 같은 이름이 여럿이면 `get_file_metadata`로 parentId를 위로 따라가 사건 폴더명까지 일치 확인 → `trash_file`. 폴더는 폴더 ID로 통째 이동.
2. 로컬 셸(Windows): `Remove-Item -LiteralPath '<전체경로>'`(폴더 `-Recurse`) — Drive for desktop이 휴지통으로 동기화.
3. 둘 다 없을 때만 전체 경로 목록을 주고 필요한 연결을 알린다.

## 3. 금지
- 영구 삭제·휴지통 비우기는 별도 명시 지시가 있을 때만. 추측한 fileId·범위 밖 삭제 금지.

## 4. 확인·보고
- 삭제 후 폴더 재나열 + Drive 검색(`trashed = false`)으로 사라졌는지 확인한 뒤 지운 목록·남긴 목록·제외한 보존 파일을 보고한다. 확인 전 "삭제 완료" 금지. 휴지통에서 복구 가능함을 한 줄로 알린다.