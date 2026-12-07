#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dxf_takeoff.py - DXF 도면 → 수량 원장(XLSX) 추출기

법원 감정(건설감정) 수량산출 실무에서 "이 수량이 도면 어디에서 나왔는가"를
역검증할 수 있도록, 모든 객체의 handle·레이어·좌표(시작점/bbox)를 함께 기록한다.

원칙
  - 수량을 추정하거나 보정하지 않는다. 읽지 못한 객체는 '판독불가'로 남긴다.
  - 닫힘/열림 판정, 단위 환산 등 모든 가정은 결과 파일에 명시한다.

의존: ezdxf, shapely, openpyxl
"""

from __future__ import annotations

import argparse
import fnmatch
import math
import os
import sys
import traceback
from collections import defaultdict

# 윈도우 콘솔에서 한글이 깨지지 않도록 표준출력 인코딩을 UTF-8로 재설정한다.
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

try:
    import ezdxf
    from ezdxf import path as ezpath
except ImportError:
    print("[오류] ezdxf 가 설치되어 있지 않습니다.  →  pip install ezdxf", file=sys.stderr)
    raise SystemExit(2)

try:
    from shapely.geometry import Point, Polygon
except ImportError:
    print("[오류] shapely 가 설치되어 있지 않습니다.  →  pip install shapely", file=sys.stderr)
    raise SystemExit(2)

try:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
except ImportError:
    print("[오류] openpyxl 이 설치되어 있지 않습니다.  →  pip install openpyxl", file=sys.stderr)
    raise SystemExit(2)


# ---------------------------------------------------------------------------
# 단위 처리
# ---------------------------------------------------------------------------

# $INSUNITS 헤더 코드 → (단위명, 미터 환산계수)
INSUNITS_TABLE = {
    0: ("무단위(Unitless)", None),
    1: ("인치(in)", 0.0254),
    2: ("피트(ft)", 0.3048),
    3: ("마일(mi)", 1609.344),
    4: ("밀리미터(mm)", 0.001),
    5: ("센티미터(cm)", 0.01),
    6: ("미터(m)", 1.0),
    7: ("킬로미터(km)", 1000.0),
    8: ("마이크로인치", 2.54e-8),
    9: ("밀(mil)", 2.54e-5),
    10: ("야드(yd)", 0.9144),
    11: ("옹스트롬", 1e-10),
    12: ("나노미터", 1e-9),
    13: ("마이크로미터", 1e-6),
    14: ("데시미터(dm)", 0.1),
    15: ("데카미터", 10.0),
    16: ("헥토미터", 100.0),
    17: ("기가미터", 1e9),
    18: ("천문단위", 1.495978707e11),
    19: ("광년", 9.4607304725808e15),
    20: ("파섹", 3.0856775814913673e16),
}

MANUAL_UNITS = {
    "mm": ("밀리미터(mm)", 0.001),
    "cm": ("센티미터(cm)", 0.01),
    "m": ("미터(m)", 1.0),
    "in": ("인치(in)", 0.0254),
    "ft": ("피트(ft)", 0.3048),
}


def resolve_unit(doc, manual: str | None):
    """도면 단위를 결정한다. --unit 수동 지정이 있으면 그것을 최우선으로 쓴다.

    반환: (단위명, 미터환산계수, 결정근거 문자열)
    """
    ins = None
    try:
        ins = int(doc.header.get("$INSUNITS", 0))
    except Exception:
        ins = None

    hdr_name, hdr_scale = INSUNITS_TABLE.get(ins if ins is not None else -1, ("알수없음", None))

    if manual:
        key = manual.strip().lower()
        if key not in MANUAL_UNITS:
            raise SystemExit(f"[오류] 지원하지 않는 --unit 값입니다: {manual} (mm|cm|m|in|ft)")
        name, scale = MANUAL_UNITS[key]
        why = f"사용자 지정(--unit {key}) / 도면 헤더 $INSUNITS={ins} → {hdr_name}"
        return name, scale, why

    if hdr_scale is None:
        # 단위 미상. 추정하지 않고 1.0(도면단위=미터 가정 없음)으로 두되 경고를 남긴다.
        why = (
            f"도면 헤더 $INSUNITS={ins} → {hdr_name}. 단위를 판정할 수 없어 환산계수 1.0을 "
            f"적용하였음(=도면단위 그대로). 반드시 --unit 으로 실제 단위를 지정할 것."
        )
        return f"{hdr_name}(미판정)", 1.0, why

    return hdr_name, hdr_scale, f"도면 헤더 $INSUNITS={ins} 자동 판정"


# ---------------------------------------------------------------------------
# 기하 계산 보조 함수
# ---------------------------------------------------------------------------

def shoelace_area(pts) -> float:
    """구두끈 공식으로 폴리곤 면적(절대값)을 계산한다. 단순폴리곤에서 정확하다."""
    n = len(pts)
    if n < 3:
        return 0.0
    s = 0.0
    for i in range(n):
        x1, y1 = pts[i][0], pts[i][1]
        x2, y2 = pts[(i + 1) % n][0], pts[(i + 1) % n][1]
        s += x1 * y2 - x2 * y1
    return abs(s) * 0.5


def polyline_length(pts) -> float:
    """연속된 점열의 총 길이를 계산한다(열린 폴리라인 길이 산정용)."""
    total = 0.0
    for i in range(len(pts) - 1):
        dx = pts[i + 1][0] - pts[i][0]
        dy = pts[i + 1][1] - pts[i][1]
        dz = (pts[i + 1][2] - pts[i][2]) if len(pts[i]) > 2 and len(pts[i + 1]) > 2 else 0.0
        total += math.sqrt(dx * dx + dy * dy + dz * dz)
    return total


def bbox_of(pts):
    """점열의 경계상자(minx, miny, maxx, maxy)를 구한다. 도면상 위치 역추적용."""
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def vertices_with_bulge(e):
    """폴리라인의 (x, y, bulge) 목록을 얻는다. bulge 를 가진 원호 구간을
    평탄화 근사가 아닌 해석식으로 정확히 계산하기 위함이다.
    지원 불가 형식(3D/폴리페이스 등)이면 None 을 반환한다."""
    t = e.dxftype()
    try:
        if t == "LWPOLYLINE":
            return [(p[0], p[1], p[4]) for p in e.get_points(format="xyseb")]
        if t == "POLYLINE":
            if not e.is_2d_polyline:
                return None
            out = []
            for v in e.vertices:
                loc = v.dxf.location
                out.append((loc.x, loc.y, float(getattr(v.dxf, "bulge", 0.0) or 0.0)))
            return out
    except Exception:
        return None
    return None


def bulge_segment(p1, p2, b):
    """bulge 값을 가진 한 구간의 (호 길이, 부호있는 활꼴 면적)을 해석식으로 계산한다.
    bulge = tan(θ/4) 관계를 이용하므로 평탄화 근사 오차가 없다."""
    c = math.dist(p1, p2)
    if c == 0.0:
        return 0.0, 0.0
    if b == 0.0:
        return c, 0.0
    theta = 4.0 * math.atan(b)          # 포함각(부호 유지)
    th = abs(theta)
    half = math.sin(th / 2.0)
    if half == 0.0:
        return c, 0.0
    R = c / (2.0 * half)                # 원호 반지름
    arc_len = R * th
    seg_area = math.copysign(R * R / 2.0 * (th - math.sin(th)), b)   # 활꼴(원호-현) 면적
    return arc_len, seg_area


def signed_shoelace(pts) -> float:
    """부호있는 구두끈 면적(CCW 양수). 활꼴 보정과 부호를 맞추기 위해 필요하다."""
    n = len(pts)
    if n < 3:
        return 0.0
    s = 0.0
    for i in range(n):
        x1, y1 = pts[i][0], pts[i][1]
        x2, y2 = pts[(i + 1) % n][0], pts[(i + 1) % n][1]
        s += x1 * y2 - x2 * y1
    return s * 0.5


def exact_poly_measure(vb, closed: bool):
    """(x, y, bulge) 목록에서 면적·길이를 원호 해석식으로 정확히 계산한다.
    반환: (면적, 길이, 원호포함여부)"""
    n = len(vb)
    if n < 2:
        return 0.0, 0.0, False
    segs = list(range(n)) if closed else list(range(n - 1))
    length = 0.0
    seg_area = 0.0
    has_arc = False
    for i in segs:
        p1 = (vb[i][0], vb[i][1])
        p2 = (vb[(i + 1) % n][0], vb[(i + 1) % n][1])
        b = vb[i][2] or 0.0
        if b != 0.0:
            has_arc = True
        L, A = bulge_segment(p1, p2, b)
        length += L
        seg_area += A
    area = abs(signed_shoelace(vb) + seg_area) if closed else 0.0
    return area, length, has_arc


def flatten_entity(e, sagitta: float):
    """ARC/SPLINE 등 곡선을 포함한 객체를 점열로 평탄화한다(ezdxf path 이용)."""
    p = ezpath.make_path(e)
    return [(v.x, v.y, v.z) for v in p.flattening(distance=sagitta)]


def is_closed_entity(e) -> bool:
    """폴리라인 계열의 닫힘 여부를 판정한다(닫힘=면적, 열림=길이)."""
    dxftype = e.dxftype()
    if dxftype == "LWPOLYLINE":
        return bool(e.closed)
    if dxftype == "POLYLINE":
        try:
            return bool(e.is_closed)
        except Exception:
            return bool(getattr(e.dxf, "flags", 0) & 1)
    if dxftype in ("CIRCLE", "ELLIPSE"):
        return True
    return False


# ---------------------------------------------------------------------------
# 객체 1건 → 원장 레코드
# ---------------------------------------------------------------------------

def make_record(e, scale, sagitta):
    """DXF 객체 1건을 수량 원장 1행(dict)으로 변환한다. 실패 시 '판독불가'로 표기한다."""
    dxftype = e.dxftype()
    layer = getattr(e.dxf, "layer", "(레이어없음)")
    handle = getattr(e.dxf, "handle", "") or ""

    rec = {
        "handle": handle,
        "레이어": layer,
        "객체종류": dxftype,
        "산출구분": "",
        "원시값(도면단위)": None,
        "단위": "",
        "수량": None,
        "시작점X": None, "시작점Y": None,
        "bbox_minX": None, "bbox_minY": None, "bbox_maxX": None, "bbox_maxY": None,
        "닫힘여부": "",
        "블록명/문자": "",
        "비고": "",
    }

    try:
        # ---- INSERT(블록 참조): 개수 산정 -------------------------------
        if dxftype == "INSERT":
            ip = e.dxf.insert
            rec.update({
                "산출구분": "개수", "원시값(도면단위)": 1.0, "단위": "EA", "수량": 1.0,
                "시작점X": ip.x, "시작점Y": ip.y,
                "bbox_minX": ip.x, "bbox_minY": ip.y, "bbox_maxX": ip.x, "bbox_maxY": ip.y,
                "블록명/문자": e.dxf.name,
                "닫힘여부": "-",
            })
            return rec

        # ---- TEXT/MTEXT: 수량 산정 대상 아님(라벨 용도) -------------------
        if dxftype in ("TEXT", "MTEXT"):
            if dxftype == "TEXT":
                ip = e.dxf.insert
                txt = e.dxf.text
            else:
                ip = e.dxf.insert
                txt = e.plain_text()
            rec.update({
                "산출구분": "문자(라벨)", "단위": "-", "수량": None,
                "시작점X": ip.x, "시작점Y": ip.y,
                "bbox_minX": ip.x, "bbox_minY": ip.y, "bbox_maxX": ip.x, "bbox_maxY": ip.y,
                "블록명/문자": (txt or "").strip(),
                "닫힘여부": "-",
                "비고": "실명 라벨 매칭용. 수량 집계에서 제외됨.",
            })
            return rec

        # ---- HATCH: 면적 산정 -------------------------------------------
        if dxftype == "HATCH":
            area, note, pts_all = hatch_area(e, sagitta)
            if area is None:
                rec.update({"산출구분": "판독불가", "단위": "-", "비고": note})
                return rec
            bb = bbox_of(pts_all) if pts_all else (None, None, None, None)
            rec.update({
                "산출구분": "면적", "원시값(도면단위)": area, "단위": "㎡",
                "수량": area * scale * scale,
                "시작점X": bb[0], "시작점Y": bb[1],
                "bbox_minX": bb[0], "bbox_minY": bb[1], "bbox_maxX": bb[2], "bbox_maxY": bb[3],
                "닫힘여부": "닫힘(해치)",
                "비고": note,
            })
            return rec

        # ---- LINE: 길이 --------------------------------------------------
        if dxftype == "LINE":
            s, t = e.dxf.start, e.dxf.end
            L = math.dist((s.x, s.y, s.z), (t.x, t.y, t.z))
            rec.update({
                "산출구분": "길이", "원시값(도면단위)": L, "단위": "m", "수량": L * scale,
                "시작점X": s.x, "시작점Y": s.y,
                "bbox_minX": min(s.x, t.x), "bbox_minY": min(s.y, t.y),
                "bbox_maxX": max(s.x, t.x), "bbox_maxY": max(s.y, t.y),
                "닫힘여부": "열림",
            })
            return rec

        # ---- ARC: 호 길이(정확식) ----------------------------------------
        if dxftype == "ARC":
            r = e.dxf.radius
            a0, a1 = e.dxf.start_angle, e.dxf.end_angle
            sweep = (a1 - a0) % 360.0
            L = math.radians(sweep) * r
            pts = flatten_entity(e, sagitta)
            bb = bbox_of(pts)
            rec.update({
                "산출구분": "길이", "원시값(도면단위)": L, "단위": "m", "수량": L * scale,
                "시작점X": pts[0][0], "시작점Y": pts[0][1],
                "bbox_minX": bb[0], "bbox_minY": bb[1], "bbox_maxX": bb[2], "bbox_maxY": bb[3],
                "닫힘여부": "열림",
                "비고": f"호 각도 {sweep:.4f}°, 반지름 {r:.4f}(도면단위)",
            })
            return rec

        # ---- CIRCLE: 닫힌 도형 → 면적 -------------------------------------
        if dxftype == "CIRCLE":
            r = e.dxf.radius
            c = e.dxf.center
            A = math.pi * r * r
            rec.update({
                "산출구분": "면적", "원시값(도면단위)": A, "단위": "㎡", "수량": A * scale * scale,
                "시작점X": c.x, "시작점Y": c.y,
                "bbox_minX": c.x - r, "bbox_minY": c.y - r,
                "bbox_maxX": c.x + r, "bbox_maxY": c.y + r,
                "닫힘여부": "닫힘",
                "비고": f"원 반지름 {r:.4f}(도면단위). 둘레는 {2*math.pi*r*scale:.4f} m",
            })
            return rec

        # ---- LWPOLYLINE / POLYLINE / ELLIPSE / SPLINE ---------------------
        if dxftype in ("LWPOLYLINE", "POLYLINE", "ELLIPSE", "SPLINE"):
            pts = flatten_entity(e, sagitta)
            if len(pts) < 2:
                rec.update({"산출구분": "판독불가", "단위": "-",
                            "비고": "정점(vertex)이 2개 미만이어서 산출 불가"})
                return rec
            bb = bbox_of(pts)
            closed = is_closed_entity(e)
            rec.update({
                "시작점X": pts[0][0], "시작점Y": pts[0][1],
                "bbox_minX": bb[0], "bbox_minY": bb[1], "bbox_maxX": bb[2], "bbox_maxY": bb[3],
            })
            # bulge(원호)를 가진 폴리라인은 평탄화 근사 대신 해석식으로 정확히 계산한다.
            vb = vertices_with_bulge(e)
            method = ""
            if vb is not None and len(vb) >= 2:
                A_ex, L_ex, has_arc = exact_poly_measure(vb, closed)
                method = ("정밀계산: 원호(bulge) 해석식 적용" if has_arc
                          else "정밀계산: 직선 구간 해석식 적용")
            else:
                A_ex = L_ex = None
                method = f"근사계산: 곡선 평탄화(허용오차 {sagitta * 1:.6g} 도면단위)"

            if closed:
                if A_ex is None:
                    ring = pts[:]
                    if (abs(ring[0][0] - ring[-1][0]) > 1e-9) or (abs(ring[0][1] - ring[-1][1]) > 1e-9):
                        ring = ring + [ring[0]]
                    A_ex = shoelace_area(ring[:-1])
                note = method
                try:
                    poly = Polygon([(p[0], p[1]) for p in pts])
                    if not poly.is_valid:
                        note += " / ※자기교차 폴리곤 - 면적 신뢰도 검토 필요(보정하지 않음)"
                except Exception as ex:
                    note += f" / ※shapely 검증 실패: {ex}"
                rec.update({
                    "산출구분": "면적", "원시값(도면단위)": A_ex, "단위": "㎡",
                    "수량": A_ex * scale * scale, "닫힘여부": "닫힘", "비고": note,
                })
            else:
                L = L_ex if L_ex is not None else polyline_length(pts)
                rec.update({
                    "산출구분": "길이", "원시값(도면단위)": L, "단위": "m",
                    "수량": L * scale, "닫힘여부": "열림", "비고": method,
                })
            return rec

        # ---- 그 외 객체: 수량 산정 대상 아님 ------------------------------
        rec.update({"산출구분": "미지원", "단위": "-",
                    "비고": f"{dxftype} 객체는 자동 산출 대상이 아님(수기 확인 필요)"})
        return rec

    except Exception as ex:
        rec.update({"산출구분": "판독불가", "단위": "-",
                    "비고": f"객체 해석 실패: {type(ex).__name__}: {ex}"})
        return rec


def hatch_area(hatch, sagitta):
    """HATCH의 순면적(외곽 - 내부 구멍)을 계산한다. 실패 시 (None, 사유, None)."""
    try:
        loops = []
        try:
            for p in ezpath.from_hatch(hatch):
                v = [(x.x, x.y) for x in p.flattening(distance=sagitta)]
                if len(v) >= 3:
                    loops.append(v)
        except Exception:
            loops = []

        if not loops:
            # 폴백: 경계 경로에서 직접 정점을 읽는다(폴리라인 경계만 지원).
            for bpath in hatch.paths:
                verts = getattr(bpath, "vertices", None)
                if verts:
                    v = [(p[0], p[1]) for p in verts]
                    if len(v) >= 3:
                        loops.append(v)

        if not loops:
            return None, "해치 경계(boundary)를 폴리곤으로 변환할 수 없어 면적 산출 불가", None

        polys = []
        for v in loops:
            try:
                pg = Polygon(v)
                if pg.area > 0:
                    polys.append(pg)
            except Exception:
                continue
        if not polys:
            return None, "해치 경계가 유효한 폴리곤이 아님", None

        polys.sort(key=lambda g: g.area, reverse=True)
        total = 0.0
        for i, pg in enumerate(polys):
            inside = any(polys[j].contains(pg.representative_point()) for j in range(i) if polys[j].area > pg.area)
            total += (-pg.area if inside else pg.area)

        all_pts = [pt for v in loops for pt in v]
        note = (f"경계 루프 {len(polys)}개(외곽-구멍 차감 적용). "
                f"곡선 경계가 있으면 평탄화 근사이므로 곡선부는 별도 확인 요함")
        return abs(total), note, all_pts
    except Exception as ex:
        return None, f"해치 해석 실패: {type(ex).__name__}: {ex}", None


# ---------------------------------------------------------------------------
# 실명(室名) 라벨 매칭
# ---------------------------------------------------------------------------

def match_room_labels(records, entities_geom, radius_draw):
    """닫힌 폴리곤에 TEXT/MTEXT 실명을 매칭한다.
    ① 문자 삽입점이 폴리곤 내부이면 그 폴리곤에 귀속
    ② 내부가 없으면 지정 반경 내 가장 가까운 폴리곤에 귀속(반경 초과 시 미매칭)
    """
    labels = [r for r in records if r["산출구분"] == "문자(라벨)" and r["블록명/문자"]]
    poly_items = []  # (record, shapely Polygon)
    for r in records:
        g = entities_geom.get(r["handle"])
        if r["산출구분"] == "면적" and g is not None:
            poly_items.append((r, g))

    assign = {}  # handle -> 실명
    for lab in labels:
        px, py = lab["시작점X"], lab["시작점Y"]
        if px is None:
            continue
        pt = Point(px, py)
        hit = None
        for r, g in poly_items:
            try:
                if g.contains(pt):
                    hit = r
                    break
            except Exception:
                continue
        if hit is None and radius_draw > 0:
            best, bestd = None, None
            for r, g in poly_items:
                try:
                    d = g.distance(pt)
                except Exception:
                    continue
                if d <= radius_draw and (bestd is None or d < bestd):
                    best, bestd = r, d
            hit = best
        if hit is not None:
            h = hit["handle"]
            if h not in assign:
                assign[h] = lab["블록명/문자"]
                lab["비고"] = f"실명 라벨 → 폴리곤 handle={h} 에 매칭"
            else:
                lab["비고"] = f"중복 라벨(이미 handle={h} 에 '{assign[h]}' 매칭됨) - 미반영"
        else:
            lab["비고"] = "매칭되는 닫힌 폴리곤 없음(미매칭)"
    return assign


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


def _autofit(ws, max_width=48):
    for col in ws.columns:
        L = 8
        letter = get_column_letter(col[0].column)
        for cell in col:
            v = cell.value
            if v is None:
                continue
            s = str(v)
            w = sum(2 if ord(ch) > 127 else 1 for ch in s)
            L = max(L, min(w + 2, max_width))
        ws.column_dimensions[letter].width = L


def build_formula(values, max_terms=400):
    """개별 객체 값들을 '+' 로 연결한 산출식을 만든다(qto_verify.py 로 재검증 가능)."""
    vals = [round(v, 4) for v in values]
    if len(vals) > max_terms:
        return "", f"객체 {len(vals)}건으로 산출식 생략(원장 시트에서 확인)"
    if not vals:
        return "", ""
    return "+".join(f"{v:g}" for v in vals), ""


def export_xlsx(out_path, records, layer_rows, room_rows, meta):
    """3개 시트(01_객체원장 / 02_레이어집계 / 03_실별면적)로 결과를 저장한다."""
    wb = Workbook()

    ws = wb.active
    ws.title = "01_객체원장"
    headers = ["No", "handle", "레이어", "객체종류", "산출구분", "닫힘여부",
               "원시값(도면단위)", "수량", "단위",
               "시작점X", "시작점Y", "bbox_minX", "bbox_minY", "bbox_maxX", "bbox_maxY",
               "실명(매칭)", "블록명/문자", "비고"]
    _write_header(ws, headers)
    for i, r in enumerate(records, 1):
        ws.append([
            i, r["handle"], r["레이어"], r["객체종류"], r["산출구분"], r["닫힘여부"],
            r["원시값(도면단위)"], r["수량"], r["단위"],
            r["시작점X"], r["시작점Y"],
            r["bbox_minX"], r["bbox_minY"], r["bbox_maxX"], r["bbox_maxY"],
            r.get("실명", ""), r["블록명/문자"], r["비고"],
        ])
    _autofit(ws)

    ws2 = wb.create_sheet("02_레이어집계")
    _write_header(ws2, ["No", "레이어", "산출구분", "객체수", "산출식", "수량", "단위", "비고"])
    for i, row in enumerate(layer_rows, 1):
        ws2.append([i] + row)
    _autofit(ws2)

    ws3 = wb.create_sheet("03_실별면적")
    _write_header(ws3, ["No", "실명", "레이어", "폴리곤수", "산출식", "수량", "단위", "handle목록", "비고"])
    for i, row in enumerate(room_rows, 1):
        ws3.append([i] + row)
    _autofit(ws3)

    ws4 = wb.create_sheet("00_산출조건")
    _write_header(ws4, ["항목", "내용"])
    for k, v in meta.items():
        ws4.append([k, v])
    _autofit(ws4, max_width=110)
    wb.move_sheet("00_산출조건", offset=-3)

    wb.save(out_path)


# ---------------------------------------------------------------------------
# 메인
# ---------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="dxf_takeoff.py",
        description="DXF 도면에서 레이어별 면적·길이·개수를 추출하여 수량 원장(XLSX)을 생성합니다. "
                    "모든 객체의 handle과 좌표를 기록하여 법원 감정에서의 역검증이 가능합니다.",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    ap.add_argument("dxf", help="입력 DXF 파일 경로")
    ap.add_argument("--out", default=None, help="출력 XLSX 경로 (기본: <입력파일명>_수량원장.xlsx)")
    ap.add_argument("--unit", default=None, choices=["mm", "cm", "m", "in", "ft"],
                    help="도면 단위 수동 지정. 지정 시 $INSUNITS 자동판정보다 우선합니다.")
    ap.add_argument("--layer-filter", default=None,
                    help="대상 레이어 패턴(와일드카드, 쉼표로 복수 지정). 예: A-WALL*,실*")
    ap.add_argument("--label-radius", type=float, default=1.0,
                    help="실명 라벨 매칭 반경(미터). 폴리곤 내부 문자가 없을 때만 적용. 0 이면 내부포함만 (기본 1.0)")
    ap.add_argument("--sagitta", type=float, default=0.005,
                    help="곡선 평탄화 허용오차(미터). 값이 작을수록 정밀 (기본 0.005 = 5mm)")
    ap.add_argument("--include-paperspace", action="store_true",
                    help="배치(Paper space)의 객체도 포함합니다. 기본은 모델공간만 산출합니다.")
    args = ap.parse_args(argv)

    # --- 입력 검증 ---------------------------------------------------------
    if not os.path.exists(args.dxf):
        print(f"[오류] 입력 파일을 찾을 수 없습니다: {args.dxf}", file=sys.stderr)
        return 2
    if os.path.getsize(args.dxf) == 0:
        print(f"[오류] 입력 파일이 비어 있습니다(0바이트): {args.dxf}", file=sys.stderr)
        return 2

    try:
        doc = ezdxf.readfile(args.dxf)
    except IOError as ex:
        print(f"[오류] DXF 파일로 읽을 수 없습니다: {args.dxf}", file=sys.stderr)
        print(f"       사유: {ex}", file=sys.stderr)
        print("       - DWG 파일이면 CAD에서 'DXF로 다른 이름 저장' 후 다시 시도하십시오.", file=sys.stderr)
        print("       - 파일 권한/경로도 함께 확인하십시오.", file=sys.stderr)
        return 2
    except ezdxf.DXFStructureError as ex:
        print(f"[오류] DXF 구조가 손상되었거나 DXF 형식이 아닙니다: {ex}", file=sys.stderr)
        print("       (DWG 파일이면 CAD에서 DXF로 저장 후 다시 시도하십시오.)", file=sys.stderr)
        return 2
    except Exception as ex:
        print(f"[오류] DXF 읽기 실패: {type(ex).__name__}: {ex}", file=sys.stderr)
        return 2

    unit_name, scale, unit_why = resolve_unit(doc, args.unit)
    sagitta_draw = max(args.sagitta / scale, 1e-9) if scale else args.sagitta
    radius_draw = (args.label_radius / scale) if scale else args.label_radius

    # --- 대상 객체 수집 ----------------------------------------------------
    spaces = [("모델공간", doc.modelspace())]
    if args.include_paperspace:
        for layout in doc.layouts:
            if layout.name.lower() != "model":
                spaces.append((f"배치:{layout.name}", layout))

    patterns = None
    if args.layer_filter:
        patterns = [p.strip() for p in args.layer_filter.split(",") if p.strip()]

    def layer_ok(name: str) -> bool:
        if not patterns:
            return True
        low = (name or "").lower()
        return any(fnmatch.fnmatch(low, p.lower()) for p in patterns)

    records = []
    geom_map = {}
    total_seen = 0
    for space_name, space in spaces:
        for e in space:
            total_seen += 1
            lay = getattr(e.dxf, "layer", "(레이어없음)")
            is_label = e.dxftype() in ("TEXT", "MTEXT")
            # TEXT/MTEXT 는 수량 대상이 아니라 실명 라벨이므로, 레이어 필터와 무관하게 항상 읽는다.
            # (실명 문자는 통상 도형과 다른 레이어에 있어, 필터로 배제하면 실명 매칭이 불가능해진다.)
            if not layer_ok(lay) and not is_label:
                continue
            r = make_record(e, scale, sagitta_draw)
            r["공간"] = space_name
            if is_label and not layer_ok(lay):
                r["비고"] = (r["비고"] + " / " if r["비고"] else "") + \
                            "레이어 필터 대상 외 - 실명 매칭 용도로만 사용(수량 집계 제외)"
            records.append(r)
            # 실명 매칭용 폴리곤 캐시
            if r["산출구분"] == "면적" and e.dxftype() in ("LWPOLYLINE", "POLYLINE", "CIRCLE", "ELLIPSE", "SPLINE"):
                try:
                    pts = flatten_entity(e, sagitta_draw)
                    if len(pts) >= 3:
                        geom_map[r["handle"]] = Polygon([(p[0], p[1]) for p in pts])
                except Exception:
                    pass

    if total_seen == 0:
        print("[오류] 도면에 객체가 하나도 없습니다(빈 도면).", file=sys.stderr)
        return 3
    # 라벨(TEXT/MTEXT)을 제외한 실제 산출 대상 객체가 있는지 확인한다.
    n_target = sum(1 for r in records if r["산출구분"] != "문자(라벨)")
    if n_target == 0:
        print(f"[오류] --layer-filter '{args.layer_filter}' 에 해당하는 산출 대상 객체가 없습니다. "
              f"(도면 전체 객체 수: {total_seen})", file=sys.stderr)
        return 3

    # --- 실명 매칭 ---------------------------------------------------------
    assign = match_room_labels(records, geom_map, radius_draw)
    for r in records:
        r["실명"] = assign.get(r["handle"], "")

    # --- 레이어별 집계 -----------------------------------------------------
    bucket = defaultdict(list)
    for r in records:
        if r["산출구분"] in ("면적", "길이", "개수") and r["수량"] is not None:
            bucket[(r["레이어"], r["산출구분"], r["단위"])].append(r["수량"])

    layer_rows = []
    for (lay, kind, unit), vals in sorted(bucket.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        formula, note = build_formula(vals)
        qty = round(sum(round(v, 4) for v in vals), 4)
        layer_rows.append([lay, kind, len(vals), formula, qty, unit, note])

    # 판독불가/미지원 현황도 집계표에 명시(있는 척 계산하지 않는다)
    bad = defaultdict(int)
    for r in records:
        if r["산출구분"] in ("판독불가", "미지원"):
            bad[(r["레이어"], r["산출구분"], r["객체종류"])] += 1
    for (lay, kind, dtype), cnt in sorted(bad.items()):
        layer_rows.append([lay, kind, cnt, "", None, "-", f"{dtype} {cnt}건 - 자동 산출 제외(수기 확인 필요)"])

    # --- 실별 면적 ---------------------------------------------------------
    rooms = defaultdict(list)
    for r in records:
        if r["산출구분"] == "면적" and r["수량"] is not None:
            key = (r["실명"] or "(실명 미매칭)", r["레이어"])
            rooms[key].append(r)
    room_rows = []
    for (name, lay), rs in sorted(rooms.items()):
        vals = [x["수량"] for x in rs]
        formula, note = build_formula(vals)
        qty = round(sum(round(v, 4) for v in vals), 4)
        handles = ",".join(x["handle"] for x in rs)[:3000]
        if name == "(실명 미매칭)":
            note = (note + " / " if note else "") + "실명 문자가 매칭되지 않은 폴리곤. 실명은 도면에서 수기 확인 필요."
        room_rows.append([name, lay, len(rs), formula, qty, "㎡", handles, note])

    # --- 출력 --------------------------------------------------------------
    out = args.out or os.path.splitext(args.dxf)[0] + "_수량원장.xlsx"
    meta = {
        "입력 도면": os.path.abspath(args.dxf),
        "DXF 버전": doc.dxfversion,
        "적용 단위": unit_name,
        "미터 환산계수": scale,
        "단위 결정 근거": unit_why,
        "대상 공간": ", ".join(n for n, _ in spaces),
        "레이어 필터": args.layer_filter or "(전체)",
        "실명 매칭 반경(m)": args.label_radius,
        "곡선 평탄화 허용오차(m)": args.sagitta,
        "총 객체 수(도면)": total_seen,
        "산출 대상 객체 수": n_target,
        "원장 기록 행수(라벨 포함)": len(records),
        "판독불가/미지원 건수": sum(bad.values()),
        "주의": "본 결과는 도면 작도 내용을 기계적으로 집계한 것으로, 감정기준의 공제(개구부 등) 규정은 "
                "자동 반영되지 않았습니다. 「건축공사 수량산출기준지침서」 공제 규정으로 반드시 보정하십시오.",
    }
    try:
        export_xlsx(out, records, layer_rows, room_rows, meta)
    except PermissionError:
        print(f"[오류] 출력 파일이 열려 있어 저장할 수 없습니다. 엑셀을 닫고 다시 실행하십시오: {out}",
              file=sys.stderr)
        return 4
    except Exception as ex:
        print(f"[오류] XLSX 저장 실패: {type(ex).__name__}: {ex}", file=sys.stderr)
        return 4

    # --- 콘솔 요약 ---------------------------------------------------------
    print("=" * 78)
    print(f" DXF 수량 원장  |  {os.path.basename(args.dxf)}")
    print("=" * 78)
    print(f" 적용 단위     : {unit_name}  (미터 환산계수 {scale})")
    print(f" 단위 근거     : {unit_why}")
    print(f" 산출 객체 수  : {n_target} / 도면 전체 {total_seen}")
    print("-" * 78)
    print(f" {'레이어':<22}{'구분':<6}{'건수':>6}{'수량':>16} {'단위'}")
    print("-" * 78)
    for row in layer_rows:
        lay, kind, cnt, _f, qty, unit, note = row
        qty_s = f"{qty:,.4f}" if isinstance(qty, (int, float)) else "-"
        lay_s = lay if len(lay) <= 20 else lay[:19] + "…"
        print(f" {lay_s:<22}{kind:<6}{cnt:>6}{qty_s:>16} {unit}")
    print("-" * 78)
    if room_rows:
        print(" [실별 면적]")
        for row in room_rows:
            name, lay, cnt, _f, qty, unit, _h, _n = row
            print(f"   - {name:<16} {cnt:>3}개  {qty:>12,.4f} {unit}   (레이어 {lay})")
    if sum(bad.values()):
        print("-" * 78)
        print(f" ※ 판독불가·미지원 {sum(bad.values())}건 → 자동 산출에서 제외되었습니다(추정하지 않음).")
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
