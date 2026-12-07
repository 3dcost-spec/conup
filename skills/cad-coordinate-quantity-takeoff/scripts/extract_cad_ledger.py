#!/usr/bin/env python3
"""Extract a deterministic, audit-ready coordinate ledger from an ASCII DXF."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SKILL_DIR = Path(__file__).resolve().parents[1]
VENDOR_DIR = SKILL_DIR / "vendor"
if VENDOR_DIR.exists():
    sys.path.insert(0, str(VENDOR_DIR))

import ezdxf  # type: ignore  # noqa: E402
from ezdxf import bbox  # type: ignore  # noqa: E402


UNIT_BY_INSUNITS = {
    0: "unitless",
    1: "inch",
    2: "foot",
    4: "mm",
    5: "cm",
    6: "m",
}


def n(value: Any, digits: int = 6) -> float | None:
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(value):
        return None
    value = round(value, digits)
    return 0.0 if value == -0.0 else value


def p3(vector: Any) -> list[float]:
    return [n(vector.x) or 0.0, n(vector.y) or 0.0, n(getattr(vector, "z", 0.0)) or 0.0]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def clean_text(value: str) -> str:
    value = value.replace("\\P", "\n")
    value = re.sub(r"\\[A-Za-z][^;]*;", "", value)
    return re.sub(r"\s+", " ", value).strip()


def entity_bbox(entity: Any) -> list[float] | None:
    try:
        box = bbox.extents([entity], fast=True)
        if not box.has_data:
            return None
        return [
            n(box.extmin.x) or 0.0,
            n(box.extmin.y) or 0.0,
            n(box.extmax.x) or 0.0,
            n(box.extmax.y) or 0.0,
        ]
    except Exception:
        return None


def line_length(points: list[list[float]], closed: bool = False) -> float | None:
    if len(points) < 2:
        return None
    pairs = list(zip(points, points[1:]))
    if closed:
        pairs.append((points[-1], points[0]))
    return n(sum(math.dist(a[:2], b[:2]) for a, b in pairs))


def polygon_area(points: list[list[float]]) -> float | None:
    if len(points) < 3:
        return None
    return n(
        abs(
            sum(
                a[0] * b[1] - b[0] * a[1]
                for a, b in zip(points, points[1:] + points[:1])
            )
        )
        / 2
    )


def extract_geometry(entity: Any) -> dict[str, Any]:
    kind = entity.dxftype()
    data: dict[str, Any] = {}
    try:
        if kind == "LINE":
            points = [p3(entity.dxf.start), p3(entity.dxf.end)]
            data = {"points": points, "length": line_length(points)}
        elif kind == "LWPOLYLINE":
            vertices = [
                [n(x) or 0.0, n(y) or 0.0, n(bulge) or 0.0]
                for x, y, _sw, _ew, bulge in entity.get_points("xyseb")
            ]
            points = [[x, y, 0.0] for x, y, _bulge in vertices]
            closed = bool(entity.closed)
            data = {
                "points": points,
                "bulges": [v[2] for v in vertices],
                "closed": closed,
                "length": line_length(points, closed),
            }
            if closed and all(abs(v[2]) < 1e-12 for v in vertices):
                data["area"] = polygon_area(points)
        elif kind == "POLYLINE":
            points = [p3(vertex.dxf.location) for vertex in entity.vertices]
            closed = bool(entity.is_closed)
            data = {
                "points": points,
                "closed": closed,
                "length": line_length(points, closed),
            }
            if closed:
                data["area"] = polygon_area(points)
        elif kind == "CIRCLE":
            radius = n(entity.dxf.radius)
            data = {
                "center": p3(entity.dxf.center),
                "radius": radius,
                "length": n(2 * math.pi * float(radius or 0)),
                "area": n(math.pi * float(radius or 0) ** 2),
            }
        elif kind == "ARC":
            radius = n(entity.dxf.radius)
            start_angle = n(entity.dxf.start_angle)
            end_angle = n(entity.dxf.end_angle)
            sweep = ((float(end_angle or 0) - float(start_angle or 0)) % 360.0)
            data = {
                "center": p3(entity.dxf.center),
                "radius": radius,
                "start_angle": start_angle,
                "end_angle": end_angle,
                "length": n(float(radius or 0) * math.radians(sweep)),
            }
        elif kind in {"TEXT", "ATTRIB", "ATTDEF"}:
            data = {
                "insert": p3(entity.dxf.insert),
                "text": clean_text(str(entity.dxf.text)),
                "height": n(entity.dxf.height),
                "rotation": n(entity.dxf.get("rotation", 0)),
            }
        elif kind == "MTEXT":
            data = {
                "insert": p3(entity.dxf.insert),
                "text": clean_text(entity.plain_text()),
                "char_height": n(entity.dxf.char_height),
                "rotation": n(entity.dxf.get("rotation", 0)),
            }
        elif kind == "DIMENSION":
            data = {
                "measurement": n(entity.get_measurement()),
                "text_override": clean_text(str(entity.dxf.get("text", ""))),
                "defpoint": p3(entity.dxf.defpoint),
                "defpoint2": p3(entity.dxf.get("defpoint2", entity.dxf.defpoint)),
                "defpoint3": p3(entity.dxf.get("defpoint3", entity.dxf.defpoint)),
                "dimtype": int(entity.dxf.dimtype),
            }
        elif kind == "INSERT":
            data = {
                "name": str(entity.dxf.name),
                "insert": p3(entity.dxf.insert),
                "scale": [
                    n(entity.dxf.get("xscale", 1)) or 1.0,
                    n(entity.dxf.get("yscale", 1)) or 1.0,
                    n(entity.dxf.get("zscale", 1)) or 1.0,
                ],
                "rotation": n(entity.dxf.get("rotation", 0)),
                "attributes": {
                    str(attrib.dxf.tag): clean_text(str(attrib.dxf.text))
                    for attrib in entity.attribs
                },
            }
        elif kind == "POINT":
            data = {"point": p3(entity.dxf.location)}
        elif kind == "HATCH":
            loops: list[dict[str, Any]] = []
            for boundary in entity.paths:
                loop: dict[str, Any] = {
                    "path_type_flags": int(boundary.path_type_flags),
                }
                if hasattr(boundary, "vertices"):
                    vertices = [
                        [n(vertex[0]) or 0.0, n(vertex[1]) or 0.0, n(vertex[2]) or 0.0]
                        for vertex in boundary.vertices
                    ]
                    loop.update(
                        {
                            "kind": "polyline",
                            "points": [[x, y, 0.0] for x, y, _bulge in vertices],
                            "bulges": [vertex[2] for vertex in vertices],
                            "closed": bool(boundary.is_closed),
                        }
                    )
                elif hasattr(boundary, "edges"):
                    edges: list[dict[str, Any]] = []
                    for edge in boundary.edges:
                        edge_name = type(edge).__name__
                        edge_data: dict[str, Any] = {"kind": edge_name}
                        if edge_name == "LineEdge":
                            edge_data.update(
                                {
                                    "start": p3(edge.start),
                                    "end": p3(edge.end),
                                }
                            )
                        elif edge_name == "ArcEdge":
                            edge_data.update(
                                {
                                    "center": p3(edge.center),
                                    "radius": n(edge.radius),
                                    "start_angle": n(edge.start_angle),
                                    "end_angle": n(edge.end_angle),
                                    "ccw": bool(edge.ccw),
                                }
                            )
                        elif edge_name == "EllipseEdge":
                            edge_data.update(
                                {
                                    "center": p3(edge.center),
                                    "major_axis": p3(edge.major_axis),
                                    "ratio": n(edge.ratio),
                                    "start_param": n(edge.start_param),
                                    "end_param": n(edge.end_param),
                                    "ccw": bool(edge.ccw),
                                }
                            )
                        edges.append(edge_data)
                    loop.update({"kind": "edges", "edges": edges})
                loops.append(loop)
            data = {
                "solid_fill": bool(entity.dxf.solid_fill),
                "path_count": len(entity.paths),
                "loops": loops,
            }
        elif kind == "VIEWPORT":
            data = {
                "paperspace_center": p3(entity.dxf.center),
                "paperspace_width": n(entity.dxf.width),
                "paperspace_height": n(entity.dxf.height),
                "model_view_center": p3(entity.dxf.view_center_point),
                "model_view_target": p3(entity.dxf.view_target_point),
                "model_view_height": n(entity.dxf.view_height),
                "view_direction": p3(entity.dxf.view_direction_vector),
                "twist_angle": n(entity.dxf.get("view_twist_angle", 0)),
                "status": int(entity.dxf.get("status", 0)),
                "id": int(entity.dxf.get("id", 0)),
            }
    except Exception as exc:
        data["extract_error"] = f"{type(exc).__name__}: {exc}"
    return data


def extract_entity(
    entity: Any,
    layout: str,
    sequence: int,
    *,
    entity_id: str | None = None,
    virtual: bool = False,
    parent_insert: str | None = None,
    instance_path: list[str] | None = None,
) -> dict[str, Any]:
    handle = str(entity.dxf.get("handle", ""))
    box = entity_bbox(entity)
    record = {
        "entity_id": entity_id
        or (f"{layout}:{handle}" if handle else f"{layout}:SEQ{sequence:07d}"),
        "source_sequence": sequence,
        "handle": handle or None,
        "type": entity.dxftype(),
        "layer": str(entity.dxf.get("layer", "0")),
        "layout": layout,
        "paperspace": bool(entity.dxf.get("paperspace", 0)),
        "virtual": virtual,
        "parent_insert": parent_insert,
        "instance_path": instance_path or [],
        "bbox": box,
        "geometry": extract_geometry(entity),
    }
    return record


def expand_insert(
    insert: Any,
    layout: str,
    sequence: int,
    parent_id: str,
    *,
    max_depth: int,
    depth: int = 1,
    path: list[str] | None = None,
) -> list[dict[str, Any]]:
    if depth > max_depth:
        return []
    path = list(path or [])
    block_name = str(insert.dxf.get("name", ""))
    next_path = path + [block_name]
    records: list[dict[str, Any]] = []
    try:
        virtual_entities = list(insert.virtual_entities())
    except Exception:
        return records
    for child_index, child in enumerate(virtual_entities, start=1):
        child_id = f"{parent_id}/{'/'.join(next_path)}#{child_index:05d}"
        record = extract_entity(
            child,
            layout,
            sequence,
            entity_id=child_id,
            virtual=True,
            parent_insert=parent_id,
            instance_path=next_path,
        )
        if record["layer"] == "0" and str(insert.dxf.get("layer", "0")) != "0":
            record["layer"] = str(insert.dxf.get("layer", "0"))
        records.append(record)
        if child.dxftype() == "INSERT":
            records.extend(
                expand_insert(
                    child,
                    layout,
                    sequence,
                    parent_id,
                    max_depth=max_depth,
                    depth=depth + 1,
                    path=next_path,
                )
            )
    return records


def sort_key(record: dict[str, Any]) -> tuple[Any, ...]:
    box = record.get("bbox") or [float("inf")] * 4
    return (
        record["layout"],
        -float(box[3]),
        float(box[0]),
        record["type"],
        record.get("handle") or "",
        record["source_sequence"],
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("dxf", type=Path)
    parser.add_argument("--output", "-o", type=Path, required=True)
    parser.add_argument("--case-no", default="")
    parser.add_argument("--include-types", default="")
    parser.add_argument("--expand-inserts", action="store_true")
    parser.add_argument("--max-insert-depth", type=int, default=5)
    args = parser.parse_args()

    include_types = {
        value.strip().upper()
        for value in args.include_types.split(",")
        if value.strip()
    }
    doc = ezdxf.readfile(args.dxf)
    insunits = int(doc.header.get("$INSUNITS", 0))
    entities: list[dict[str, Any]] = []
    layout_counts: dict[str, Counter[str]] = {}

    for layout in doc.layouts:
        counter: Counter[str] = Counter()
        for sequence, entity in enumerate(layout, start=1):
            counter[entity.dxftype()] += 1
            if include_types and entity.dxftype() not in include_types:
                continue
            record = extract_entity(entity, layout.name, sequence)
            entities.append(record)
            if args.expand_inserts and entity.dxftype() == "INSERT":
                entities.extend(
                    expand_insert(
                        entity,
                        layout.name,
                        sequence,
                        record["entity_id"],
                        max_depth=args.max_insert_depth,
                    )
                )
        layout_counts[layout.name] = counter

    entities.sort(key=sort_key)
    for coordinate_order, entity in enumerate(entities, start=1):
        entity["coordinate_order"] = coordinate_order

    result = {
        "schema": "cmx.cad-coordinate-ledger/1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "generator": {
            "name": "cad-coordinate-quantity-takeoff",
            "ezdxf": ezdxf.__version__,
            "sort": "layout, bbox.max_y DESC, bbox.min_x ASC, type, handle",
            "expand_inserts": args.expand_inserts,
            "max_insert_depth": args.max_insert_depth,
        },
        "case_no": args.case_no,
        "source": {
            "path": str(args.dxf.resolve()),
            "sha256": sha256(args.dxf),
            "bytes": args.dxf.stat().st_size,
            "acad_version": doc.dxfversion,
            "insunits_code": insunits,
            "unit": UNIT_BY_INSUNITS.get(insunits, f"insunits:{insunits}"),
        },
        "layouts": [
            {
                "name": name,
                "entity_count": sum(counts.values()),
                "entity_types": dict(sorted(counts.items())),
            }
            for name, counts in layout_counts.items()
        ],
        "entities": entities,
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "output": str(args.output),
                "entities": len(entities),
                "sha256": result["source"]["sha256"],
                "unit": result["source"]["unit"],
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
