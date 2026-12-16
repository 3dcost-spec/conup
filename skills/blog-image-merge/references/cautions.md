# blog-image-merge — 세부 기준

[SKILL.md](../SKILL.md)에서 분리한 원문이다(내용 무수정).

- 슬라이드는 전부 삽입(`--max-images 0`). 원문에 이미 있는 이미지는 건드리지 않는다.
- 배치 변경 요청 시 배치 맵만 고쳐 5~10단계 재실행(원문은 항상 원본에서 다시).
- 발행 앱 config의 `blog_folder`를 이 글 폴더로 맞춰두면 앱에서 바로 열린다.
- 재빌드하면 `social_publish.json`이 덮어써진다. `social_publish_state.json`에 성공 기록이
  있으면 앱이 해당 채널을 자동 해제하지만, 재빌드 전에 발행 이력을 확인한다.
- Wix가 503/502/429면 `wix_publish.py`가 5회까지 재시도하고 업로드 이미지는
  `uploaded_media.json`에 캐시된다 — 같은 버튼을 다시 누르면 이어서 간다.
- 코웍에서 마운트 폴더 삭제가 `Operation not permitted`면 `allow_cowork_file_delete`로
  권한을 받는다(빈 폴더는 그 뒤 `rmdir`).
