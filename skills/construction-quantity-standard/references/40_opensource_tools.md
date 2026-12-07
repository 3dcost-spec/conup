---
유형: 기준자료
주제: 수량산출기준
태그:
  - 수량산출기준/도구
설명: 감정 수량의 자동 추출·역검증에 쓰는 오픈소스 스택(ezdxf·IfcOpenShell·Bonsai)과 자체 스크립트 3종
---

# 🛠 수량산출 오픈소스 도구

> [!info] 왜 오픈소스인가
> 법원 감정 자료는 NDA·소송기록이다. **모델·도면을 벤더 클라우드에 업로드하는 도구는 원칙적으로 배제**하고, 로컬에서 돌아가는 오픈소스만 쓴다.
> 또한 감정은 "이 수량이 도면 어디서 나왔는지" 재현 가능해야 하므로, 블랙박스 상용 툴보다 **좌표·객체 handle을 원장으로 남기는 스크립트**가 유리하다.

## 1. 스택 개요

### 2D 도면(DXF/DWG) 기반 — 국내 감정 실무의 주력

| 도구 | 라이선스 | 역할 | 한계 |
|---|---|---|---|
| **ezdxf** (Python) | MIT | DXF 엔티티·좌표·치수 파싱. 수량 로직은 직접 구현 | DWG 직접 read 불가 → 변환 필요 |
| ODA File Converter | 무료(비오픈소스) | DWG → DXF 일괄 변환 전처리 | 오픈소스 아님 |
| LibreDWG | GPL | DWG 직접 파싱 | 최신 DWG 버전 호환 불안정 |

### BIM(IFC) 기반

| 도구 | 라이선스 | 역할 | 한계 |
|---|---|---|---|
| **IfcOpenShell** (Python) | LGPL | IFC 파싱, BaseQuantities 추출, 스크립트 자동화 | 모델러가 물량을 안 넣으면 값 자체가 없음 |
| **Bonsai** (구 BlenderBIM) | GPL | Blender 애드온. `Costing and Scheduling` 탭 → Perform Quantity Take-off | Blender 학습곡선, 단위 불일치 이슈 |
| FreeCAD BIM Workbench | LGPL | Schedule 도구로 쿼리형 물량표 → 스프레드시트 | 대형 모델 성능 |
| IFClite | MPL-2.0 | 브라우저에서 IFC 쿼리 → CSV/JSON. **업로드 없음** | 서식화된 BoQ 없음 |

### 배제 대상
- Autodesk Viewer, Nomic 등 **클라우드 업로드형** — 소송자료 보안상 사용 금지
- BIMvision 물량 플러그인, PriMus IFC 무료판 — 물량 기능이 유료/개수 제한

### 내역·BoQ
국내 표준내역·일위대가·조달청 제비율 체계를 담은 성숙한 오픈소스는 **없다**. `openpyxl` 기반 자체 워크북(→ [[내역서·일위대가·원가계산 4단]])이 현재로선 최선.

---

## 2. 자체 스크립트 3종

CMX 감정용으로 작성·검증한 CLI 스크립트. 스킬 `construction-quantity-standard`의 `tools/` 에 동봉되어 있다.

### `dxf_takeoff.py` — DXF → 수량 원장
```bash
python dxf_takeoff.py 도면.dxf --out 원장.xlsx --unit mm --layer-filter "A-WALL*"
```
- 레이어별 집계: 닫힌 폴리라인/HATCH → **면적(㎡)**, 열린 폴리라인·LINE·ARC → **길이(m)**, INSERT → **개수(EA)**
- 각 객체의 **좌표(bbox)·handle**을 원장에 기록 → "이 수량이 도면 어디서" 답변 가능
- TEXT/MTEXT를 인접 폴리곤에 매칭해 **실별 면적표** 생성
- 출력 시트: `00_산출조건` / `01_객체원장` / `02_레이어집계` / `03_실별면적`
- 원호(bulge) 폴리라인은 `bulge=tan(θ/4)` 해석식으로 정확 계산 (평탄화 근사 아님)

### `ifc_takeoff.py` — IFC → 수량 원장
```bash
python ifc_takeoff.py 모델.ifc --out 원장.xlsx
```
- IfcProduct 순회 → IfcElementQuantity(Length/Area/Volume/Count/Weight) 추출
- **BaseQuantities 없는 요소는 형상 역산 없이 「누락」 표기** (없는 값을 만들어내지 않음)
- IfcUnitAssignment를 읽어 **mm/m 혼용 경고**
- 출력 시트: `01_요소원장` / `02_타입별집계` / `03_층별집계` / `04_단위·누락경고` / `05_재료별집계`

### `qto_verify.py` — 수량산출서 자체 검증
```bash
python qto_verify.py 수량산출서.xlsx --strict
```
- 산출식 문자열을 **ast 기반 안전 평가**(eval 금지, 사칙연산·괄호만)하여 기재 수량과 대사
- 적발 항목: 불일치 / 산출식 없는 **하드코딩 의심** / 평가불가(문자 혼입) / 수량 미기재 / 0 나눗셈
- `2.5×3.2`, `1,200*2/1000` 같은 실무 표기는 정규화 후 평가
- 출력: 콘솔 리포트 + `검증리포트.xlsx`, `--strict` 시 문제 발견하면 비정상 종료코드

> 검증 실적(2026-08-10): 실 3개 면적합 손계산 35.75㎡ = 스크립트 35.7500㎡, 원호 포함 폴리라인 9.534292㎡ 정확값 일치, 오류주입 8건 전량 적발.

---

## 3. 설치

```bash
pip install ezdxf ifcopenshell shapely openpyxl
```
Bonsai는 Blender Extensions에서 설치(`bonsaibim.org`). FreeCAD는 BIM Workbench 내장.

---

## 4. 감정 실무 활용 시나리오

| 상황 | 절차 |
|---|---|
| **상대방 수량 역검증** | 상대방 제출 도면 DWG → DXF 변환 → `dxf_takeoff.py`로 원시 물량 추출 → 상대 내역서 수량과 대사 → 차이 발생 항목을 [[00_수량산출기준 인덱스]] 공제규정 즉답표로 원인 특정 |
| **BIM 모델 제출 사건** | `ifc_takeoff.py`로 BaseQuantities 추출 → 누락 요소 목록을 자료요청 목록에 반영 → 누락분은 도면 기준 수기 산출 |
| **자체 수량산출서 납품 전 검수** | `qto_verify.py --strict` → 하드코딩·불일치 0건 확인 후 납품 |

## 5. 한계 — 반드시 인지할 것

> [!caution]
> 1. **공제 규정 미반영**: 개구부 공제·할증·중복계상 배제는 자동으로 되지 않는다. 산출값은 **1차 원시 수량**이며, [[00_수량산출기준 인덱스]]의 공제규정으로 반드시 보정한다.
> 2. **DXF**: 폴리라인이 닫히지 않으면 면적이 아닌 길이로 잡힌다. 겹친 객체는 이중계상되고, 블록 내부·XREF는 집계되지 않는다.
> 3. **IFC**: 저작도구별로 Gross/Net 정의가 다르다. 단위는 경고만 하고 자동 환산하지 않는다.
> 4. **qto_verify의 "일치"는 산술 정합만 의미한다.** 산출식에 쓰인 치수 자체가 도면과 맞는지는 검증하지 않는다 — 그건 [[좌표 추적형 초정밀 수량산출 프로토콜]]의 영역.

## 🔗 연결
- [[00_수량산출기준 인덱스]] · [[수량산출서 작성법]] · [[도면 MD·수량산출 v2 연동 규격]] · [[BIM 수량산출 활용]]
