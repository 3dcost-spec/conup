---
name: "appraisal-location-map"
description: "건설분쟁 감정서의 「위치도」·「하자 위치 도식」을 브이월드(V-World) 오픈API로 자동 생성해 감정서 표에 서식 훼손 없이 삽입하는 공통 스킬. 실행 스크립트는 템플릿 창고 「감정서 템플릿,수량산출\\_공용스크립트\\위치도\\」에 공용으로 두고 사건마다 그대로 실행한다(사건 폴더에 복제 금지). 지번 주소 → 지오코더 2.0 좌표 확정 → 이미지 API 항측영상(basemap=PHOTO, 근접 1장 크게) → 빨간 표기·「감정 목적물」 라벨·출처 캡션 합성 → 감정서 삽입. 네이버지도 접근 차단·카카오맵 타일 CORS 차단·브라우저 스크린샷 파일 저장 불가 등 안 되는 경로와, 큰 이미지를 토큰 없이 파일로 넘겨받는 방법까지 포함한다. '위치도', '위치도 넣어줘', '위치도 만들어', '목적물 위치', '항측도', '항공사진 위치도', '지도 캡처', '위치도 삽입', '현장 위치', '소재지 지도', '하자 위치 도식', '동 배치도', '조사 위치 표시' 등의 키워드가 나오거나 감정서에 지도·도식을 넣어야 하면 이 스킬을 사용할 것. court-report-format-lock(서식 고정)·appraisal-template-integrity(템플릿 불가침)를 상위 규칙으로 함께 적용한다."
---

# 감정서 위치도 (appraisal-location-map)

감정서 「1.3 감정 목적물 위치」 칸은 비워서 내지 않는다. **주소만 있으면 전 과정이 자동**이고, 실행 스크립트는 사건마다 새로 짜지 않는다.

## ★ 공용 스크립트 위치 (사건 폴더에 복제 금지)

```
…\100_감정\04_진행 중\감정서 템플릿,수량산출\_공용스크립트\위치도\
    README.md                  전체 절차·규격
    vworld_geocode_url.txt     1단계 지오코딩 URL 서식
    vworld_image.js            2단계 브라우저 붙여넣기용 취득 스니펫
    decode_tool_result.py      2단계 결과(tool-results txt) → JPG 디코딩
    make_location_map.py       3단계 표기·라벨·출처 합성
    insert_location_map.py     4단계 감정서 표에 삽입
```

새 사건에서 위치도를 만들 때는 **이 폴더의 스크립트를 그대로 실행**한다. 사건 폴더로 복사하거나 매번 새로 작성하지 않는다. 스크립트를 고칠 일이 생기면 **이 공용 폴더의 파일을 고치고** 그 변경을 여기 스킬에도 반영한다.

## ★ 확정 규격 (감정인)

- 배경지도는 **항측영상(`basemap=PHOTO`)만**. 일반지도(GRAPHIC)는 대지 형상·지장물·접도 상황이 안 보여 쓰지 않는다.
- **근접 1장(zoom 18, 1000×700)을 크게** 넣는다. 광역이 필요할 때만 zoom 15를 추가한다.
- 중앙 빨간 사각형 + 「감정 목적물」 라벨, 상단 검은 제목바, 우하단 출처·기준일.
- 감정서 삽입 폭 15.0cm, 가운데 정렬.

## 0. 인증키 (1회)

브이월드(vworld.kr) → 마이포털 → 나의 오픈API → **인증키 발급하기**(무료, 최대 10개).
활용API에 **지오코더 · 이미지 · 2D 지도 · 배경지도** 체크, 서비스유형 웹사이트, 서비스URL `http://localhost`.

> CMX 키(2026-09-08 발급): `<키 값은 저장소에 두지 않음>` — 공용 폴더 README에도 있다. **납품물·감정서에 노출 금지.**

## 1. 지번 → 좌표 (지오코더 2.0)

```
https://api.vworld.kr/req/address?service=address&request=getcoord&version=2.0
  &crs=epsg:4326&type=parcel&format=json&errorformat=json&key=<KEY>&address=<지번주소>
```

- `type=parcel`(지번) / `road`(도로명). 응답 `response.result.point.x`(경도) · `y`(위도).
- **호출 방법**: `web_fetch`는 URL 길이 제한으로 거부한다. **브라우저 pane으로 이 URL을 그대로 열고 `get_page_text`로 JSON을 읽는다.**
- 이 단계에서 브라우저 출처가 `api.vworld.kr` 이 되고, 그래야 다음 단계 이미지 fetch가 same-origin으로 통과한다. **순서를 바꾸지 말 것.**
- 실측 예: 「충청남도 공주시 금학동 341-3」 → 127.11644119612316 / 36.433535614699736.

## 2. 좌표 → 항측영상

`vworld_image.js`의 KEY·LON·LAT를 채워 `javascript_tool`에 붙여넣는다.

```
https://api.vworld.kr/req/image?service=image&request=getmap&key=<KEY>
  &format=jpeg&crs=EPSG:4326&size=1000,700&center=<경도>,<위도>&zoom=18&basemap=PHOTO
```

fetch → `createImageBitmap` → `OffscreenCanvas` → `convertToBlob(jpeg, 0.8)` → `btoa`로 base64를 반환한다.

**토큰을 먹지 않는 요령**: 결과가 토큰 한도를 넘으면 도구가 자동으로 `.claude/projects/.../tool-results/*.txt` 에 저장하고 경로를 알려준다. 그 파일은 샌드박스에서 읽히므로 `decode_tool_result.py <파일> n <원본.jpg>` 로 디코딩한다. 이미지가 대화 토큰을 전혀 쓰지 않는다.

## 3. 합성

```
python make_location_map.py <원본.jpg> <위치도.jpg> "<지번주소>" "<기준일>"
```
한글 폰트는 샌드박스의 `/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc`(index=2 = KR).
산출물은 사건 폴더 `03_감정서/01_현장조사/00_위치도/위치도_<사건번호>.jpg`.

## 4. 감정서 삽입 — 서식 훼손 금지

```
python insert_location_map.py <감정보고서.docx> <위치도.jpg> 15.0
```
- 위치도 자리는 대개 1열 2행 표. **표를 새로 만들지 말고 기존 셀 문단에 이미지만** 넣는다.
- 셀 높이·표 스타일·머리행 서식 불변(appraisal-template-integrity).
- **前 사건 이미지 잔존 제거** — 셀의 `w:drawing`을 먼저 세어 제거한 뒤 삽입한다.
- 파일이 Word에 열려 있으면 `PermissionError`가 난다. `~$` 잠금파일이 보이면 감정인에게 닫아달라고 요청한 뒤 진행한다.

## 5. 쓸 수 없는 방법 (검증 완료 — 다시 시도하지 말 것)

| 시도 | 결과 |
|---|---|
| 네이버 지도(map.naver.com) 열기 | 정책상 차단 |
| 카카오맵 타일 fetch → canvas 합성 | 타일 CDN **CORS 차단** → canvas 오염, `toDataURL` 불가 |
| 카카오맵에서 지도 중심 좌표 추출 | 전역·SDK·DOM·URL 어디에서도 얻지 못함 |
| 브라우저 스크린샷 | 화면으로만 보이고 **파일로 저장되지 않음** |
| Nominatim(OSM) 지오코딩 | 한국 **지번 정밀도 없음**(법정동 중심만) |
| `web_fetch` 로 지오코딩 URL | URL 길이 제한으로 거부 |
| 현장사진 EXIF GPS | 위치기록이 꺼져 있으면 없음 — 있으면 가장 정확하니 먼저 확인 |

## 6. 하자 위치 도식

동 배치도·평면 표시는 지도가 아니라 **이 사건 설계도면**을 쓴다. CAD(DXF)·도면 PDF에서 해당 층 평면을 잘라내고 감정사항 번호를 원문자로 얹는다. 표기는 빨강 단색, 번호는 감정사항 번호 및 사진 번호와 1:1로 맞춘다(appraisal-evidence-reinforce).

## 완료 기준

- 위치도 이미지가 표에 실제로 들어가 있고 목적물이 표기로 특정된다
- **항측영상, 근접 1장 크게**, 출처·기준일 표기 있음
- 표 서식·셀 높이·머리행 원형 유지, 前 사건 이미지 잔존 0건
- 좌표는 지오코더 응답값 그대로(임의 추정 금지)
- 스크립트를 고쳤다면 **공용 폴더 원본**을 고쳤고 사건 폴더에 사본을 만들지 않았다

