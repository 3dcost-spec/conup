#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ifc_takeoff.py - IFC(BIM) 모델 → 수량 원장(XLSX) 추출기

IfcElementQuantity(BaseQuantities)에 '실제로 기록된' 수량만 읽어 집계한다.
수량이 없는 요소는 형상에서 역산하지 않고 '누락'으로 표기한다.
(법원 감정 자료이므로 모델러가 넣지 않은 값을 만들어내면 안 된다.)

의존: ifcopenshell, openpyxl
"""

from __future__ import annotations

import argparse
import os
import sys
import traceback
from collections import defaultdict

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

try:
    import ifcopenshell
except ImportError:
    print("[오류] ifcopenshell 이 설치되어 있지 않습니다.  →  pip install ifcopenshell", file=sys.stderr)
    raise SystemExit(2)

try:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
except ImportError:
    print("[오류] openpyxl 이 설치되어 있지 않습니다.  →  pip install openpyxl", file=sys.stderr)
    raise SystemExit(2)


# 수량 엔티티 종류 → (분류, 값 속성명, 표기 단위)
QTY_KIND = {
    "IfcQuantityLength": ("길이", "LengthValue", "m"),
    "IfcQuantityArea": ("면적", "AreaValue", "㎡"),
    "IfcQuantityVolume": ("체적", "VolumeValue", "㎥"),
    "IfcQuantityCount": ("개수", "CountValue", "EA"),
    "IfcQuantityWeight": ("중량", "WeightValue", "kg"),
    "IfcQuantityTime": ("시간", "TimeValue", "h"),
}

# 공간 요소(집계 대상 구분용)
SPATIAL_TYPES = ("IfcProject", "IfcSite", "IfcBuilding", "IfcBuildingStorey", "IfcSpace",
                 "IfcSpatialZone", "IfcGrid", "IfcAnnotation")

SI_PREFIX = {
    "MILLI": 0.001, "CENTI": 0.01, "DECI": 0.1, None: 1.0,
    "DECA": 10.0, "HECTO": 100.0, "KILO": 1000.0, "MICRO": 1e-6,
}


def looks_like_ifc(path) -> bool:
    """파서에 넘기기 전에 IFC-SPF/ifcXML/ifcZIP 형식인지 앞부분만 확인한다."""
    try:
        with open(path, "rb") as fp:
            head = fp.read(4096)
    except Exception:
        return False
    if head[:2] == b"PK":               # ifcZIP
        return True
    txt = head.decode("utf-8", errors="ignore").lstrip("﻿ \t\r\n").upper()
    return txt.startswith("ISO-10303-21") or txt.startswith("<?XML") or txt.startswith("<IFCXML")


# ---------------------------------------------------------------------------
# 단위 검사
# ---------------------------------------------------------------------------

def read_units(f):
    """IfcUnitAssignment를 읽어 단위 목록과 mm/m 혼용 경고를 생성한다."""
    rows, warns = [], []
    length_units = set()
    try:
        assignments = f.by_type("IfcUnitAssignment")
    except Exception:
        assignments = []

    if not assignments:
        warns.append(("단위", "IfcUnitAssignment 가 없습니다. 수량 값의 단위를 확정할 수 없으므로 "
                              "모든 수량은 '단위 미확인' 상태입니다."))
        return rows, warns, length_units

    for i, ua in enumerate(assignments, 1):
        for u in (ua.Units or []):
            try:
                if u.is_a("IfcSIUnit"):
                    pref = getattr(u, "Prefix", None)
                    factor = SI_PREFIX.get(pref, None)
                    name = f"{pref or ''}{u.Name}"
                    rows.append([f"UnitAssignment #{i}", u.UnitType, "IfcSIUnit", name,
                                 factor if factor is not None else "(계수 미상)"])
                    if u.UnitType == "LENGTHUNIT":
                        length_units.add(name)
                elif u.is_a("IfcConversionBasedUnit"):
                    rows.append([f"UnitAssignment #{i}", u.UnitType, "IfcConversionBasedUnit",
                                 u.Name, getattr(getattr(u, "ConversionFactor", None), "ValueComponent", "")])
                    if u.UnitType == "LENGTHUNIT":
                        length_units.add(str(u.Name))
                elif u.is_a("IfcDerivedUnit"):
                    rows.append([f"UnitAssignment #{i}", getattr(u, "UnitType", ""), "IfcDerivedUnit",
                                 getattr(u, "UserDefinedType", "") or "(파생단위)", ""])
                else:
                    rows.append([f"UnitAssignment #{i}", getattr(u, "UnitType", ""), u.is_a(), str(u), ""])
            except Exception as ex:
                rows.append([f"UnitAssignment #{i}", "", "판독불가", f"{type(ex).__name__}: {ex}", ""])

    if len(assignments) > 1:
        warns.append(("단위", f"IfcUnitAssignment 가 {len(assignments)}개 존재합니다. "
                              f"프로젝트 단위계가 하나로 통일되어 있는지 확인이 필요합니다."))
    if len(length_units) > 1:
        warns.append(("단위", f"길이 단위가 혼용되었습니다: {', '.join(sorted(length_units))}. "
                              f"mm/m 혼용 모델은 수량 값의 자릿수 오류를 유발하므로 반드시 확인하십시오."))
    elif len(length_units) == 1:
        lu = next(iter(length_units))
        if "MILLI" in lu.upper():
            warns.append(("단위", "길이 단위가 밀리미터(mm)입니다. IfcQuantityArea/Volume 값이 "
                                  "㎟·㎣ 로 기록되어 있을 수 있으므로 자릿수를 반드시 검증하십시오. "
                                  "본 도구는 값을 임의 환산하지 않고 원본 그대로 출력합니다."))
    return rows, warns, length_units


# ---------------------------------------------------------------------------
# 요소 속성 조회
# ---------------------------------------------------------------------------

def get_quantities(el):
    """요소에 연결된 IfcElementQuantity 의 수량 값을 모두 수집한다.
    반환: {(수량명, 종류): (값, 단위표기, 수량세트명)} 및 수량세트명 목록
    """
    out = {}
    qsets = []
    try:
        rels = getattr(el, "IsDefinedBy", None) or []
    except Exception:
        rels = []
    for rel in rels:
        try:
            if not rel.is_a("IfcRelDefinesByProperties"):
                continue
            pdef = rel.RelatingPropertyDefinition
            if pdef is None or not pdef.is_a("IfcElementQuantity"):
                continue
            qsets.append(pdef.Name or "(이름없음)")
            for q in (pdef.Quantities or []):
                kind = QTY_KIND.get(q.is_a())
                if kind is None:
                    continue
                label, attr, unit = kind
                val = getattr(q, attr, None)
                if val is None:
                    continue
                out[(q.Name or label, label)] = (float(val), unit, pdef.Name or "(이름없음)")
        except Exception:
            continue
    return out, qsets


def get_storey(el):
    """요소가 속한 층(IfcBuildingStorey) 이름을 찾는다. 없으면 '(층 미지정)'."""
    try:
        for rel in (getattr(el, "ContainedInStructure", None) or []):
            st = rel.RelatingStructure
            if st is not None:
                if st.is_a("IfcBuildingStorey"):
                    return st.Name or "(무명 층)"
                return f"{st.is_a()}:{st.Name or '(무명)'}"
    except Exception:
        pass
    # 집합(Aggregate) 부모를 따라 올라간다
    try:
        for rel in (getattr(el, "Decomposes", None) or []):
            parent = rel.RelatingObject
            if parent is not None:
                if parent.is_a("IfcBuildingStorey"):
                    return parent.Name or "(무명 층)"
                r = get_storey(parent)
                if r != "(층 미지정)":
                    return r
    except Exception:
        pass
    return "(층 미지정)"


def get_material(el):
    """요소에 연결된 재료명을 문자열로 반환한다. 없으면 '(재료 미지정)'."""
    names = []
    try:
        for rel in (getattr(el, "HasAssociations", None) or []):
            if not rel.is_a("IfcRelAssociatesMaterial"):
                continue
            m = rel.RelatingMaterial
            names.extend(_material_names(m))
    except Exception:
        pass
    names = [n for n in dict.fromkeys(names) if n]
    return ", ".join(names) if names else "(재료 미지정)"


def _material_names(m, depth=0):
    """IfcMaterial 계열 객체에서 재료명을 재귀적으로 추출한다."""
    if m is None or depth > 4:
        return []
    try:
        t = m.is_a()
        if t == "IfcMaterial":
            return [m.Name]
        if t == "IfcMaterialList":
            return [x.Name for x in (m.Materials or [])]
        if t == "IfcMaterialLayerSetUsage":
            return _material_names(m.ForLayerSet, depth + 1)
        if t == "IfcMaterialLayerSet":
            r = []
            for lay in (m.MaterialLayers or []):
                r.extend(_material_names(lay.Material, depth + 1))
            return r
        if t == "IfcMaterialLayer":
            return _material_names(m.Material, depth + 1)
        if t in ("IfcMaterialConstituentSet",):
            r = []
            for c in (m.MaterialConstituents or []):
                r.extend(_material_names(c.Material, depth + 1))
            return r
        if t in ("IfcMaterialProfileSetUsage", "IfcMaterialProfileSet", "IfcMaterialProfile"):
            r = []
            for attr in ("ForProfileSet", "MaterialProfiles", "Material"):
                v = getattr(m, attr, None)
                if isinstance(v, (list, tuple)):
                    for x in v:
                        r.extend(_material_names(getattr(x, "Material", x), depth + 1))
                elif v is not None:
                    r.extend(_material_names(v, depth + 1))
            return r
        return [getattr(m, "Name", None)]
    except Exception:
        return []


# ---------------------------------------------------------------------------
# XLSX 출력
# ---------------------------------------------------------------------------

HDR_FILL = PatternFill("solid", fgColor="DDEBF7")


def _write_header(ws, headers):
    ws.append(headers)
    for c in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=c)
        cell.font = Font(bold=True)
        cell.fill = HDR_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.freeze_panes = "A2"


def _autofit(ws, max_width=52):
    for col in ws.columns:
        L = 8
        letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.value is None:
                continue
            s = str(cell.value)
            w = sum(2 if ord(ch) > 127 else 1 for ch in s)
            L = max(L, min(w + 2, max_width))
        ws.column_dimensions[letter].width = L


def build_formula(values, max_terms=400):
    """개별 요소 수량을 '+' 로 연결한 산출식(qto_verify.py 재검증용)."""
    vals = [round(v, 4) for v in values]
    if not vals:
        return "", ""
    if len(vals) > max_terms:
        return "", f"요소 {len(vals)}건으로 산출식 생략(원장 시트에서 확인)"
    return "+".join(f"{v:g}" for v in vals), ""


# ---------------------------------------------------------------------------
# 메인
# ---------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="ifc_takeoff.py",
        description="IFC(BIM) 모델의 IfcElementQuantity(BaseQuantities)를 읽어 수량 원장(XLSX)을 생성합니다. "
                    "수량이 기록되지 않은 요소는 형상에서 역산하지 않고 '누락'으로 표기합니다.",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    ap.add_argument("ifc", help="입력 IFC 파일 경로")
    ap.add_argument("--out", default=None, help="출력 XLSX 경로 (기본: <입력파일명>_수량원장.xlsx)")
    ap.add_argument("--type-filter", default=None,
                    help="대상 IFC 타입(쉼표 구분). 예: IfcWall,IfcSlab  (미지정 시 전체)")
    ap.add_argument("--include-spatial", action="store_true",
                    help="IfcSpace 등 공간요소도 원장에 포함합니다(기본: 물리요소만).")
    args = ap.parse_args(argv)

    if not os.path.exists(args.ifc):
        print(f"[오류] 입력 파일을 찾을 수 없습니다: {args.ifc}", file=sys.stderr)
        return 2
    if os.path.getsize(args.ifc) == 0:
        print(f"[오류] 입력 파일이 비어 있습니다(0바이트): {args.ifc}", file=sys.stderr)
        return 2

    # IFC-SPF 헤더를 미리 확인하여, 잘못된 파일을 파서에 넘기지 않는다(오류 메시지 명확화).
    if not looks_like_ifc(args.ifc):
        print(f"[오류] IFC 파일 형식이 아닙니다: {args.ifc}", file=sys.stderr)
        print("       IFC-SPF(.ifc)는 'ISO-10303-21;' 로 시작해야 합니다. "
              "ifcXML/ifcZIP 또는 다른 형식이면 .ifc(STEP)로 다시 내보내십시오.", file=sys.stderr)
        return 2

    try:
        f = ifcopenshell.open(args.ifc)
    except Exception as ex:
        print(f"[오류] IFC 파일을 열 수 없습니다(손상 또는 형식 오류): {type(ex).__name__}: {ex}",
              file=sys.stderr)
        return 2

    schema = getattr(f, "schema", "(미상)")
    unit_rows, warns, _lu = read_units(f)

    try:
        products = f.by_type("IfcProduct")
    except Exception as ex:
        print(f"[오류] IfcProduct 조회 실패: {ex}", file=sys.stderr)
        return 3
    if not products:
        print("[오류] 모델에 IfcProduct 가 하나도 없습니다(빈 모델).", file=sys.stderr)
        return 3

    tfilter = None
    if args.type_filter:
        tfilter = [t.strip().lower() for t in args.type_filter.split(",") if t.strip()]

    rows = []          # 01_요소원장
    missing = []       # 04 누락 목록
    by_type = defaultdict(lambda: defaultdict(list))   # 타입 → 종류 → 값들
    by_storey = defaultdict(lambda: defaultdict(list))
    by_material = defaultdict(lambda: defaultdict(list))
    counted = 0

    for el in products:
        t = el.is_a()
        if not args.include_spatial and t in SPATIAL_TYPES:
            continue
        if tfilter and not any(el.is_a(x) for x in tfilter):
            continue
        counted += 1

        qty, qsets = get_quantities(el)
        storey = get_storey(el)
        mat = get_material(el)
        name = getattr(el, "Name", None) or "(무명)"
        gid = getattr(el, "GlobalId", "") or ""
        tag = getattr(el, "Tag", None) or ""

        if not qty:
            rows.append([gid, t, name, tag, storey, mat, "", "누락", None, "-",
                         "BaseQuantities(IfcElementQuantity) 없음 - 수량 미산출(형상 역산 하지 않음)"])
            missing.append([gid, t, name, storey, mat,
                            "IfcElementQuantity 미부여" if not qsets else f"수량세트({', '.join(qsets)})에 유효값 없음"])
            continue

        for (qname, kind), (val, unit, setname) in sorted(qty.items()):
            rows.append([gid, t, name, tag, storey, mat, setname, f"{qname} [{kind}]", val, unit, ""])
            by_type[t][(kind, unit)].append(val)
            by_storey[storey][(t, kind, unit)].append(val)
            by_material[mat][(t, kind, unit)].append(val)

    if counted == 0:
        print("[오류] 조건에 해당하는 요소가 없습니다. --type-filter 값을 확인하십시오.", file=sys.stderr)
        return 3

    # --- 집계표 구성 -------------------------------------------------------
    type_rows = []
    for t, kinds in sorted(by_type.items()):
        for (kind, unit), vals in sorted(kinds.items()):
            formula, note = build_formula(vals)
            type_rows.append([t, kind, len(vals), formula,
                              round(sum(round(v, 4) for v in vals), 4), unit, note])

    storey_rows = []
    for st, kinds in sorted(by_storey.items()):
        for (t, kind, unit), vals in sorted(kinds.items()):
            formula, note = build_formula(vals)
            storey_rows.append([st, t, kind, len(vals), formula,
                                round(sum(round(v, 4) for v in vals), 4), unit, note])

    mat_rows = []
    for m, kinds in sorted(by_material.items()):
        for (t, kind, unit), vals in sorted(kinds.items()):
            formula, note = build_formula(vals)
            mat_rows.append([m, t, kind, len(vals), formula,
                             round(sum(round(v, 4) for v in vals), 4), unit, note])

    if missing:
        warns.append(("수량 누락", f"BaseQuantities 가 없는 요소 {len(missing)}건이 확인되었습니다. "
                                   f"해당 요소의 수량은 산출되지 않았습니다(추정하지 않음). "
                                   f"'04_단위·누락경고' 시트의 누락 목록을 확인하십시오."))
    warns.append(("공제 규정", "IFC BaseQuantities 는 모델러가 설정한 산출 규칙(Gross/Net)에 따라 값이 달라집니다. "
                               "개구부 공제 등은 「건축공사 수량산출기준지침서」 규정으로 반드시 대사·보정하십시오."))

    # --- XLSX 저장 ---------------------------------------------------------
    out = args.out or os.path.splitext(args.ifc)[0] + "_수량원장.xlsx"
    try:
        wb = Workbook()

        ws0 = wb.active
        ws0.title = "00_산출조건"
        _write_header(ws0, ["항목", "내용"])
        for k, v in {
            "입력 모델": os.path.abspath(args.ifc),
            "IFC 스키마": schema,
            "총 IfcProduct 수": len(products),
            "산출 대상 요소 수": counted,
            "수량 기록 요소 수": counted - len(missing),
            "수량 누락 요소 수": len(missing),
            "타입 필터": args.type_filter or "(전체)",
            "공간요소 포함": "예" if args.include_spatial else "아니오",
            "주의": "본 결과는 모델에 기록된 수량 값을 그대로 집계한 것이며, 값의 단위 환산·보정을 하지 않았습니다.",
        }.items():
            ws0.append([k, v])
        _autofit(ws0, max_width=110)

        ws1 = wb.create_sheet("01_요소원장")
        _write_header(ws1, ["GlobalId", "IFC타입", "이름", "Tag", "층", "재료",
                            "수량세트", "수량항목", "값", "단위", "비고"])
        for r in rows:
            ws1.append(r)
        _autofit(ws1)

        ws2 = wb.create_sheet("02_타입별집계")
        _write_header(ws2, ["No", "IFC타입", "구분", "건수", "산출식", "수량", "단위", "비고"])
        for i, r in enumerate(type_rows, 1):
            ws2.append([i] + r)
        _autofit(ws2)

        ws3 = wb.create_sheet("03_층별집계")
        _write_header(ws3, ["No", "층", "IFC타입", "구분", "건수", "산출식", "수량", "단위", "비고"])
        for i, r in enumerate(storey_rows, 1):
            ws3.append([i] + r)
        _autofit(ws3)

        ws5 = wb.create_sheet("05_재료별집계")
        _write_header(ws5, ["No", "재료", "IFC타입", "구분", "건수", "산출식", "수량", "단위", "비고"])
        for i, r in enumerate(mat_rows, 1):
            ws5.append([i] + r)
        _autofit(ws5)

        ws4 = wb.create_sheet("04_단위·누락경고")
        ws4.append(["[1] 단위 정의 (IfcUnitAssignment)"])
        ws4["A1"].font = Font(bold=True)
        ws4.append(["할당", "UnitType", "엔티티", "단위명", "환산계수"])
        for c in range(1, 6):
            ws4.cell(row=2, column=c).font = Font(bold=True)
            ws4.cell(row=2, column=c).fill = HDR_FILL
        for r in unit_rows:
            ws4.append(r)
        ws4.append([])
        ws4.append(["[2] 경고 사항"])
        ws4.cell(row=ws4.max_row, column=1).font = Font(bold=True)
        ws4.append(["구분", "내용"])
        for c in range(1, 3):
            ws4.cell(row=ws4.max_row, column=c).font = Font(bold=True)
            ws4.cell(row=ws4.max_row, column=c).fill = HDR_FILL
        for w in warns:
            ws4.append(list(w))
        ws4.append([])
        ws4.append([f"[3] BaseQuantities 누락 요소 목록 ({len(missing)}건)"])
        ws4.cell(row=ws4.max_row, column=1).font = Font(bold=True)
        ws4.append(["GlobalId", "IFC타입", "이름", "층", "재료", "사유"])
        for c in range(1, 7):
            ws4.cell(row=ws4.max_row, column=c).font = Font(bold=True)
            ws4.cell(row=ws4.max_row, column=c).fill = HDR_FILL
        for m in missing:
            ws4.append(m)
        _autofit(ws4, max_width=80)

        # 시트 순서를 요구 사양(01~04)에 맞춘다
        wb._sheets = [ws0, ws1, ws2, ws3, ws4, ws5]
        wb.save(out)
    except PermissionError:
        print(f"[오류] 출력 파일이 열려 있어 저장할 수 없습니다. 엑셀을 닫고 다시 실행하십시오: {out}",
              file=sys.stderr)
        return 4
    except Exception as ex:
        print(f"[오류] XLSX 저장 실패: {type(ex).__name__}: {ex}", file=sys.stderr)
        return 4

    # --- 콘솔 요약 ---------------------------------------------------------
    print("=" * 78)
    print(f" IFC 수량 원장  |  {os.path.basename(args.ifc)}   (스키마 {schema})")
    print("=" * 78)
    print(f" 총 IfcProduct {len(products)} / 산출대상 {counted} / 수량기록 {counted - len(missing)} / 누락 {len(missing)}")
    print("-" * 78)
    print(f" {'IFC타입':<24}{'구분':<6}{'건수':>6}{'수량':>16} {'단위'}")
    print("-" * 78)
    for r in type_rows:
        t, kind, cnt, _f, qty, unit, _n = r
        print(f" {t:<24}{kind:<6}{cnt:>6}{qty:>16,.4f} {unit}")
    print("-" * 78)
    for kind, msg in warns:
        print(f" [경고:{kind}] {msg}")
    if missing:
        print("-" * 78)
        print(" ※ BaseQuantities 누락 요소(최대 10건 표시):")
        for m in missing[:10]:
            print(f"   - {m[1]:<20} {m[2]:<24} (층 {m[3]}) : {m[5]}")
        if len(missing) > 10:
            print(f"   ... 외 {len(missing) - 10}건")
    print("-" * 78)
    print(f" 저장 완료 : {os.path.abspath(out)}")
    print("=" * 78)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except KeyboardInterrupt:
        print("\n[중단] 사용자에 의해 중단되었습니다.", file=sys.stderr)
        raise SystemExit(130)
    except Exception:
        print("[오류] 예기치 못한 오류가 발생했습니다. 상세 내역:", file=sys.stderr)
        traceback.print_exc()
        raise SystemExit(1)
