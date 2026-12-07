---
name: "cmx-gongmun-web"
description: "\"공문 앱 열어\", \"공문 앱으로 만들어\", 대외공문 작성·채번 요청 시 CMX 워크센터 웹 공문 앱(http://100.71.191.22:5062/)을 바로 열어 작업한다."
---

# CMX 워크센터 웹 공문 앱

## 즉시 실행
사용자가 "공문 앱", "공문 열어", "공문 앱으로 만들어"라고 하면 묻지 말고 바로 연다.

1. 내장 브라우저(Claude_Browser) navigate → `http://100.71.191.22:5062/`
2. 사이트 미허용 응답이면 request_access(url=`http://100.71.191.22:5062`, scope=site) 후 재시도. 동작마다 승인이 필요하므로 클릭 대신 javascript_tool 한 번에 API를 묶어 호출해 승인 횟수를 줄인다.
3. 앱 주소를 추측하거나 tkinter 앱(05_공문_01_공문관리시스템.py)·로컬 DOCX 복제로 대체하지 않는다. 공문 파일을 앱 밖에서 따로 만들지 않는다.

## API (app.js 기준, v2026.11.12)
- 목록: `GET /api/documents?limit=30`
- 상세: `GET /api/documents/{id}` → `{doc}`
- 새 공문·번호 자동 발급: `POST /api/documents {persist:false}` → `doc.id`, `doc.doc_number`(예: 2026-12-003)
- 저장: `PUT /api/documents/{id}?mode=draft` — 새 공문은 EDIT_KEYS 전체(doc_number, title, case_no, recipient, recipient_email, reference, reference_email, date(YYYY-MM-DD), doc_type, body, body_align[], body_size[], body_page_valign[], fields{}, status:'작성중', stamp_mode:'stamp', marks[]) + `base_modified_at:null`. 기존 공문 수정은 바뀐 키 + doc_number + `base_modified_at:현재 modified_at`
- 출력: `POST /api/documents/generate {ids:[...]}` → job_id, `GET /api/jobs/{id}`로 완료 확인. DOCX+PDF는 `02_대외공문작성/연/월`에 생성
- 삭제: `DELETE /api/documents/{id}` (사용자 지시 시에만. 지운 번호는 재사용 안 됨)

## 작성 규칙
- **원·피고에게 보내는 공문은 한 건으로 같이 보낸다.** 번호는 하나만 받고, 수신에 원고·피고를 두 줄로 적는다. 당사자별로 쪼개지 않는다.
- 번호는 앱이 발급한 번호만 쓴다.
- 제목: `{법원약칭}{사건번호} 사건 {용건}의 건` (예: 성남지원2026가합1380 사건 감정 관련 자료 제출 요청의 건)
- 수신: `원고: {당사자} (소송대리인 …)` 줄바꿈 `피고: {당사자} 외 N명 (소송대리인 …)`
- 자료요청 항목은 한 목록으로 쓰고 항목 끝에 (원고)·(피고)·(원·피고)로 제출 주체를 표시한다.
- 본문: `1. 귀 사의 무궁한 발전을 기원합니다.` → `2. 폐 사는 … 감정인으로서 …` → `3. 이에 …` → `--- 아         래 ---` → ①②③ 항목, 하위는 `- ` → `끝.`
- 당사자·대리인은 사건 폴더의 협조의뢰서·당사자 서면에서 확인한다(추측 금지).
- 발신완료 처리(mark-sent)와 Gmail 발송은 사용자가 명시적으로 지시할 때만 한다.