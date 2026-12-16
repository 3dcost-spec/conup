---
name: brandlogy-ppt
description: "Brandlogy 템플릿을 사용하여 전문적인 PPT 프레젠테이션을 생성하는 스킬. Brandlogy 디자인 시스템(뉴모피즘 카드, 스카이블루 액센트, Pretendard 폰트)을 적용한 고품질 슬라이드를 만든다. '브랜들로지', 'Brandlogy', '브랜들로지 템플릿', '브랜들로지 PPT', '브랜들로지로 만들어줘', '스카이블루 PPT 템플릿' 등의 키워드가 나오면 이 스킬을 사용할 것. 발표 자료, 보고서, 제안서 등을 Brandlogy 스타일로 변환할 때 사용한다."
---

# Brandlogy PPT 생성 스킬

Brandlogy_Template.pptx를 기반으로 콘텐츠를 전문적인 프레젠테이션으로 변환한다.

## 워크플로우

1. **콘텐츠 수집**: 사용자로부터 발표 주제, 내용, 원하는 장수를 파악
2. **레이아웃 매핑**: 각 콘텐츠에 최적의 템플릿 슬라이드 레이아웃을 배정
3. **슬라이드 조립**: unpack → 슬라이드 복제/삭제/재정렬 → 텍스트 편집 → clean → pack
4. **QA**: markitdown + 시각 검증

## 템플릿 에셋

```
assets/Brandlogy_Template.pptx
```

## 디자인 시스템

| 요소 | 값 |
|------|-----|
| 주 색상 (액센트) | `2196F3` (스카이 블루) |
| 그라데이션 블루 | `1976D2` → `42A5F5` |
| 배경 | 밝은 회색 도트 패턴 (이미지 배경) |
| 카드 | 뉴모피즘 스타일 (둥근 모서리, 은은한 그림자) |
| 폰트 | Pretendard (모든 텍스트) |
| 헤더 챕터명 | 10pt, Bold, `2196F3` |
| 헤더 제목 | ~30pt, Bold, 검정 |
| 헤더 부제목 | ~12pt, 회색 |
| 로고 | 우상단 "brandlogy." |
| 페이지번호 | 우하단 "COPYRIGHT© BRANDLOGY  N" |

## 슬라이드 레이아웃 카탈로그 (18종)

콘텐츠 유형에 따라 최적의 레이아웃을 선택한다. 모든 슬라이드는 공통 헤더(챕터명/제목/부제목)를 가진다.

| 슬라이드 | 레이아웃 이름 | 설명 | 적합한 콘텐츠 |
|---------|------------|------|------------|
| slide1 | **대시보드 4분할** | 큰 카드 1개 + 작은 카드 3개 (1+3) | 개요, 핵심지표 대시보드 |
| slide2 | **4단계 프로세스** | 4열 카드 + 원형 아이콘 + 화살표 | 프로세스, 단계별 워크플로우 |
| slide3 | **3열 카드 (원형)** | 3개 카드, 블루 타이틀 배지 + 큰 원 | 팀원, 서비스 소개, 3개 항목 |
| slide4 | **2열 균등** | 블루 타이틀 배지 + 넓은 카드 2개 | 비교, 장단점, Before/After |
| slide5 | **2열 비대칭 (좁+넓)** | 좁은 왼쪽 + 넓은 오른쪽 | 요약+상세, 목차+본문 |
| slide6 | **5단계 플로우** | 5개 원형 + 화살표 + 하단 Before/After | 복잡한 프로세스, 변화 과정 |
| slide7 | **3열 프로세스 카드** | 블루 배너 + 3열 상세 카드 + 화살표 | 단계별 상세 설명 |
| slide8 | **2열 비교 (배너형)** | 블루 배너 + 2열 비교 + 하단 강조바 | 문제/해결, 현재/미래 비교 |
| slide9 | **2열 원형 아이콘** | 2개 카드 + 빨간 제목 배지 + 큰 원(3개씩) | 카테고리별 아이콘/이미지 비교 |
| slide10 | **3열 프로세스+상세** | 3열 카드 + 원형 + 화살표 + 하단 상세행 | 기능 소개, 서비스 상세 |
| slide11 | **전폭 단일 카드** | 큰 하나의 카드 (세로) | 섹션 구분, 큰 이미지, 상세 텍스트 |
| slide12 | **2열 균등 (빈 카드)** | 큰 카드 2개 (자유 콘텐츠) | 이미지 2장, 코드 비교 |
| slide13 | **3열 세로 카드** | 세로로 긴 카드 3개 | 서비스 3개, 기능 비교 |
| slide14 | **4열 세로 카드** | 세로로 긴 카드 4개 | 팀원 4명, 제품 4종 |
| slide15 | **2열 비대칭 (좁+넓)** | 좁은 왼쪽 + 넓은 오른쪽 | 목록+상세, 카테고리+내용 |
| slide16 | **2열 비대칭 (넓+좁)** | 넓은 왼쪽 + 좁은 오른쪽 | 메인 콘텐츠+사이드 |
| slide17 | **3개 원형 (갤러리)** | 큰 원 3개 | 포트폴리오, 이미지 갤러리 |
| slide18 | **3열 카드+배너** | 블루 배너 제목 + 3열 카드 | 카테고리별 항목 나열 |

## 레이아웃 매핑 가이드

콘텐츠를 분석한 뒤, 아래 기준으로 레이아웃을 배정한다:

| 콘텐츠 유형 | 추천 레이아웃 |
|-----------|------------|
| 표지/인트로 | slide11 (전폭) 또는 slide4 (2열) |
| 개요/핵심 요약 | slide1 (대시보드) |
| 프로세스/워크플로우 (3단계) | slide7 또는 slide10 |
| 프로세스/워크플로우 (4단계) | slide2 |
| 프로세스/워크플로우 (5단계) | slide6 |
| 비교 (2개) | slide4, slide5, slide8 |
| 비교 (3개) | slide3, slide13, slide18 |
| 비교 (4개) | slide14 |
| 팀/인물 소개 | slide3 (3명), slide14 (4명) |
| 이미지 중심 | slide9, slide12, slide17 |
| 상세 설명 | slide5, slide15, slide16 |
| 섹션 구분 | slide11 |
| 결론/마무리 | slide11 또는 slide4 |

## 제작 절차

### Step 1: 콘텐츠 분석 및 인터뷰

사용자에게 확인할 사항:
- 전체 장수 (기본 10~15장)
- 청중 및 목적
- 강조할 포인트
- 특별히 원하는 레이아웃

### Step 2: 슬라이드 구성안 작성

각 슬라이드에 대해 결정:
- 사용할 템플릿 슬라이드 번호
- 챕터명, 제목, 부제목
- 카드별 내용 (TITLE, 본문, 이미지 등)

### Step 3: 템플릿 조립

pptx 스킬의 편집 워크플로우를 따른다:

```bash
# 1. 언팩
python <pptx-skill>/scripts/office/unpack.py assets/Brandlogy_Template.pptx unpacked/

# 2. 필요한 슬라이드 복제
python <pptx-skill>/scripts/add_slide.py unpacked/ slide3.xml  # 예: slide3 레이아웃 복제

# 3. presentation.xml에서 <p:sldIdLst> 재정렬 (불필요한 슬라이드 제거)

# 4. 각 슬라이드 XML 텍스트 편집 (Edit tool 사용)

# 5. 클린업 및 패킹
python <pptx-skill>/scripts/clean.py unpacked/
python <pptx-skill>/scripts/office/pack.py unpacked/ output.pptx --original assets/Brandlogy_Template.pptx
```

### Step 4: 텍스트 편집 규칙

- 모든 `<a:t>` 태그에서 플레이스홀더 텍스트를 찾아 교체:
  - `챕터명을 입력해 주세요` → 실제 챕터명
  - `제목을 입력해 주세요` → 실제 제목
  - `부제목을 입력해 주세요` → 실제 부제목
  - `TITLE` → 카드/섹션 제목
  - `-` (하이픈 플레이스홀더) → 실제 본문 텍스트
  - `TEXT` → 실제 설명 텍스트

- Pretendard 폰트 설정 유지:
  ```xml
  <a:latin typeface="Pretendard" panose="02000503000000020004" pitchFamily="2" charset="-127"/>
  <a:ea typeface="Pretendard" panose="02000503000000020004" pitchFamily="2" charset="-127"/>
  ```

- 스카이블루 챕터명 색상 유지: `<a:srgbClr val="2196F3"/>`

- Edit tool만 사용하고 sed/Python 스크립트 사용 금지

### Step 5: QA

```bash
# 콘텐츠 확인
python -m markitdown output.pptx

# 플레이스홀더 잔여 확인
python -m markitdown output.pptx | grep -iE "입력해 주세요|TITLE|^-$|^TEXT$"

# 시각 확인
python <pptx-skill>/scripts/office/soffice.py --headless --convert-to pdf output.pptx
pdftoppm -jpeg -r 150 output.pdf slide
```

플레이스홀더가 남아있으면 반드시 수정한다.

## 주의사항

- 동일 레이아웃 반복을 피하고, 다양한 슬라이드를 조합할 것
- 뉴모피즘 카드 스타일의 둥근 모서리 shape는 건드리지 않기
- 배경 이미지(도트 패턴)는 slideMaster에서 관리되므로 수정 불필요
- 텍스트가 카드 영역을 넘지 않도록 분량 조절
- 스카이블루(2196F3)는 강조용으로만 사용, 과도하게 쓰지 않기
- 이미지 교체 시 원본 `<a:blipFill>` 구조를 유지하고 r:embed만 변경
