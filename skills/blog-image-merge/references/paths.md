# blog-image-merge — 세부 기준

[SKILL.md](../SKILL.md)에서 분리한 원문이다(내용 무수정).

```
SKILL_DIR   = 이 SKILL.md 폴더
APP_SCRIPTS = <Dropbox>\★★★CMX협업네트워크방★★★\00_AI파이선\_블로그발행\scripts
```
`naver_build_manifest.py`(스키마 어댑터), `wix_publish.py`(Wix 빌더), `sns_build.py`(SNS 빌더),
`naver_playwright.py`(네이버·카페·티스토리·브런치 발행기)를 호출한다 — 발행 앱과 한 소스 유지.
**코웍에서는 `_블로그발행` 폴더를 `request_cowork_directory`로 먼저 마운트한다.**
