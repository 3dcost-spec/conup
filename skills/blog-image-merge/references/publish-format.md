# blog-image-merge — 세부 기준

[SKILL.md](../SKILL.md)에서 분리한 원문이다(내용 무수정).

- **제목 입력(공통)**: `type_title()`이 넣고 **읽어서 대조**한다(3단 재시도, 실패 시 예외).
  제목 필드에 글자 크기 조작 금지 — 드롭다운이 열린 채 남으면 키 입력을 가로채 제목이
  통째로 사라진다(2026-08-01 실사고).
- **티스토리(기준)**: `_run_html`이 굵은 블록 앞에 `<p>&nbsp;</p>`, 문단마다 `<p><span
  style=font-size>`. 앞이 이미 빈 블록이면 `&nbsp;`를 넣지 않는다.
- **네이버 블로그·카페**(`type_title_and_blocks`): px<18 → 본문 16px + 굵기 유지,
  px≥18 → 24px, px≥30 → 30px. 빈 줄은 `bold and not prev_blank`. 폰트 `나눔스퀘어`
  (옵션 클래스 `se-toolbar-option-font-family-nanumsquare-button`).
- **Wix**: `normalize_spacing`이 문단 사이 1칸, 소제목(px≥24) 위 2칸. Wix는 manifest가
  아니라 docx에서 직접 px를 계산하므로 §8-2 후처리의 영향을 받지 않는다.
- **브런치**: 굵은 줄 앞 빈 줄 1칸(직전이 이미지거나 빈 블록이면 생략). 크기 지정 불가.
- 포맷 수정은 `_블로그발행/scripts/`에서 하고 **티스토리 결과를 기준**으로 맞춘다.
