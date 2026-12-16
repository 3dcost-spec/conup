# blog-image-merge — 세부 기준

[SKILL.md](../SKILL.md)에서 분리한 원문이다(내용 무수정).

표 PNG 렌더용 Playwright(Chromium)가 코웍에서 SIGSEGV로 죽는다. **앱 스크립트를 고치지
말고**, WeasyPrint(HTML→PDF)+PyMuPDF(PDF→PNG)로 렌더하는 가짜 `sync_playwright`를
`sys.modules`에 주입하는 셔틀을 스크래치패드에 만든다(`pip install weasyprint PyMuPDF`).
흉내 낼 최소 API: `sync_playwright() → pw.chromium.launch() → browser.new_page(...)
→ page.set_content(html) → page.query_selector("body").screenshot(path=)`.
`@page { size: 1400px 4000px; margin: 0 }`을 주입해야 표가 안 잘린다(흰 여백은 앱이 트림).
렌더 캐시는 **`/tmp`에 둘 것** — 마운트 폴더는 `os.remove`가 막힌다. 코웍 bash는 호출당
45초 제한이라 캐시를 두고 같은 명령을 2~3회 반복하면 완주한다. 앱 스크립트를 import로
실행할 땐 `spec_from_file_location("__main__", ...)`으로 모듈명을 `__main__`으로 준다.
윈도우 실물 PC에서는 셔틀 없이 원래 경로가 돈다.
