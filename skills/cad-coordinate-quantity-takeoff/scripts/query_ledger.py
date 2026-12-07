#!/usr/bin/env python3
"""Query a CMX CAD coordinate ledger without loading CAD again."""

from __future__ import annotations

import argparse
from collections import Counter
import json
import re
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--text", help="Regular expression matched against TEXT/MTEXT content")
    parser.add_argument("--type", dest="entity_type", help="Exact DXF entity type")
    parser.add_argument("--layer", help="Regular expression matched against layer")
    parser.add_argument("--layout", help="Exact layout name")
    parser.add_argument("--bbox", nargs=4, type=float, metavar=("MIN_X", "MIN_Y", "MAX_X", "MAX_Y"))
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--summary", action="store_true", help="Return layer and type counts instead of rows")
    parser.add_argument("--min-length", type=float, default=0.0)
    parser.add_argument("--min-area", type=float, default=0.0)
    parser.add_argument("--max-area", type=float)
    parser.add_argument("--measurement", type=float)
    parser.add_argument("--measurement-tolerance", type=float, default=0.01)
    return parser.parse_args()


def overlaps(a: list[float] | None, b: list[float] | None) -> bool:
    if not a or not b:
        return False
    return not (a[2] < b[0] or a[0] > b[2] or a[3] < b[1] or a[1] > b[3])


def main() -> None:
    args = parse_args()
    ledger = json.loads(args.ledger.read_text(encoding="utf-8"))
    text_re = re.compile(args.text, re.IGNORECASE) if args.text else None
    layer_re = re.compile(args.layer, re.IGNORECASE) if args.layer else None
    matches = []
    layers: Counter[str] = Counter()
    types: Counter[str] = Counter()
    for entity in ledger["entities"]:
        geometry = entity.get("geometry", {})
        if float(geometry.get("length") or 0.0) < args.min_length:
            continue
        area = float(geometry.get("area") or 0.0)
        if area < args.min_area:
            continue
        if args.max_area is not None and area > args.max_area:
            continue
        if args.measurement is not None:
            measurement = geometry.get("measurement")
            if measurement is None or abs(float(measurement) - args.measurement) > args.measurement_tolerance:
                continue
        content = str(geometry.get("text", ""))
        if text_re and not text_re.search(content):
            continue
        if args.entity_type and entity.get("type") != args.entity_type:
            continue
        if layer_re and not layer_re.search(str(entity.get("layer", ""))):
            continue
        if args.layout and entity.get("layout") != args.layout:
            continue
        if args.bbox and not overlaps(entity.get("bbox"), args.bbox):
            continue
        layers[str(entity.get("layer", ""))] += 1
        types[str(entity.get("type", ""))] += 1
        matches.append(
            {
                "entity_id": entity.get("entity_id"),
                "type": entity.get("type"),
                "layer": entity.get("layer"),
                "layout": entity.get("layout"),
                "paperspace": entity.get("paperspace"),
                "virtual": entity.get("virtual"),
                "bbox": entity.get("bbox"),
                "text": content or None,
                "measurement": geometry.get("measurement"),
                "length": geometry.get("length"),
                "area": geometry.get("area"),
                "points": geometry.get("points"),
                "geometry": geometry if entity.get("type") in {"VIEWPORT", "HATCH"} else None,
                "parent_insert": entity.get("parent_insert"),
                "instance_path": entity.get("instance_path"),
            }
        )
        if not args.summary and len(matches) >= args.limit:
            break
    if args.summary:
        payload = {
            "count": len(matches),
            "layers": dict(layers.most_common()),
            "types": dict(types.most_common()),
        }
    else:
        payload = {"count": len(matches), "matches": matches}
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
