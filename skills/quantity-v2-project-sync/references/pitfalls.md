# 실전 함정과 해법 (2026-07-24 실사고 기록)

## 1. Dropbox 마운트에서 sqlite commit 실패 (disk I/O error)
샌드박스/클라우드 마운트 위의 _quantity_v2.sqlite에 직접 commit하면
`sqlite3.OperationalError: disk I/O error`가 나고 **부분 커밋·핫저널**이 남을 수 있다.
해법(주입 스크립트가 자동 수행):
1) DB를 로컬(/tmp)로 복사 → 2) 로컬에서 주입·commit → 3) 마운트로 복사(덮어쓰기)
→ 4) 다시 읽어 sha256 해시 일치 확인(불일치 시 재시도) → 5) integrity_check 'ok' 확인.

## 2. 핫저널(-journal) 잔존
실패한 커밋이 `_quantity_v2.sqlite-journal`을 남기면 다음 앱 실행 때 새 DB에
낡은 저널이 롤백되어 손상된다. 주입 후 저널 파일이 있으면 **0바이트로 truncate**
(`: > file`, 삭제 권한 없어도 가능). 빈 저널은 무해하다.

## 3. 앱 실행 중 DB 덮어쓰기 금지
라이브 sqlite 연결 밑에서 파일을 갈아끼우면 손상된다. 앱이 떠 있으면
[📥 JSON 가져오기] 버튼 경로를 쓰거나 앱을 닫고 주입한다.

## 4. 산식 파서와 영숫자 라벨
formula_clean은 한글 라벨을 제거해 계산한다. 'B1F', 'T5 1200mm', 'LI-01'처럼
숫자 섞인 라벨은 잔여 숫자가 남아 `1(56.69)` 같은 불능식이 된다.
위치는 location, 규격은 spec 칸으로 빼고 산식엔 한글 라벨+숫자만.

## 5. pythonw 침묵 크래시
pythonw는 stderr가 없어 콜백 예외가 조용히 사라진다. v2 앱 main()에는
`root.report_callback_exception` → `_v2_run.log` 기록이 심어져 있다.
"버튼을 눌렀는데 아무 일도 없다"면 먼저 `_v2_run.log`의 CALLBACK EXC를 확인.

## 6. 다이얼로그가 화면 밖에 뜸
앱 창이 화면 밖으로 걸쳐 있으면 다이어그램 다이얼로그(1100x880)가 보이지 않는
위치에 열릴 수 있다. 창을 화면 안으로 이동/최대화 후 다시 연다.

## 7. 도면 치수 자동 추출 한계
도면사실 JSON의 dimension fact는 페이지번호·누적치수 등 노이즈가 많다.
실별 W×H는 평면도 페이지를 pdftoppm으로 렌더해 눈으로 판독하고, 면적 명기값과
정합(오차 ≲1%)을 확인한 값만 프리셋에 넣는다. 유추값은 이름에 (도면) 표기.

## 8. 앱 UI 자동화 시
- 프로젝트 전환 콤보가 클릭에 반응 안 하면: 앱 종료 → DB meta last_project_id
  설정 → 재실행(시작 시 자동 이어하기)이 가장 확실하다.
- 백업 없이 DB를 만지지 않는다. `_backup_claude_<ts>/` 폴더에 sqlite 복사 후 작업.
