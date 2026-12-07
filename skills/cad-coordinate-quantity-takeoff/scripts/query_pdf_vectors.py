#!/usr/bin/env python3
"""Query and summarize a cmx.pdf-vector-ledger JSON file."""

from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Any


def color_key(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, list):
        return json.dumps([round(float(v), 4) for v in value])
    if isinstance(value, (int, float)):
        return str(round(float(value), 4))
    return str(value)


def overlaps(item: dict[str, Any], bbox: list[float] | None) -> bool:
    if not bbox:
        return True
    x0, top, x1, bottom = bbox
    ix0 = float(item.get("x0", 0))
    ix1 = float(item.get("x1", ix0))
    itop = float(item.get("top", 0))
    ibottom = float(item.get("bottom", itop))
    return not (ix1 < x0 or ix0 > x1 or ibottom < top or itop > bottom)


def primitive_length(item: dict[str, Any]) -> float:
    if all(key in item for key in ("x0", "y0", "x1", "y1")):
        return math.hypot(
            float(item["x1"]) - float(item["x0"]),
            float(item["y1"]) - float(item["y0"]),
        )
    return 0.0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--kind", choices=("words", "lines", "rects", "curves", "all"), default="all")
    parser.add_argument("--text", help="Regular expression applied to word text")
    parser.add_argument("--bbox", nargs=4, type=float, metavar=("X0", "TOP", "X1", "BOTTOM"))
    parser.add_argument("--fill", choices=("true", "false"))
    parser.add_argument("--stroke-color")
    parser.add_argument("--fill-color")
    parser.add_argument("--min-length", type=float, default=0.0)
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--summary", action="store_true")
    args = parser.parse_args()

    payload = json.loads(args.ledger.read_text(encoding="utf-8"))
    kinds = ("words", "lines", "rects", "curves") if args.kind == "all" else (args.kind,)

    if args.summary:
        summary: dict[str, Any] = {
            "schema": payload.get("schema"),
            "source": payload.get("source"),
            "page": payload.get("page"),
            "counts": {kind: len(payload.get(kind, [])) for kind in kinds},
        }
        for kind in ("lines", "rects", "curves"):
            if kind not in kinds:
                continue
            items = payload.get(kind, [])
            summary[kind] = {
                "stroke_colors": Counter(color_key(item.get("stroking_color")) for item in items).most_common(20),
                "fill_colors": Counter(color_key(item.get("non_stroking_color")) for item in items).most_common(20),
                "fill": Counter(str(item.get("fill")) for item in items).most_common(),
            }
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return

    pattern = re.compile(args.text, re.IGNORECASE) if args.text else None
    expected_fill = None if args.fill is None else args.fill == "true"
    matches: list[dict[str, Any]] = []
    for kind in kinds:
        for index, item in enumerate(payload.get(kind, [])):
            if pattern and not pattern.search(str(item.get("text", ""))):
                continue
            if not overlaps(item, args.bbox):
                continue
            if expected_fill is not None and bool(item.get("fill")) != expected_fill:
                continue
            if args.stroke_color and color_key(item.get("stroking_color")) != args.stroke_color:
                continue
            if args.fill_color and color_key(item.get("non_stroking_color")) != args.fill_color:
                continue
            length = primitive_length(item)
            if length < args.min_length:
                continue
            matches.append({"kind": kind, "index": index, "length_pt": round(length, 4), **item})

    print(
        json.dumps(
            {"match_count": len(matches), "returned": matches[: args.limit]},
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
