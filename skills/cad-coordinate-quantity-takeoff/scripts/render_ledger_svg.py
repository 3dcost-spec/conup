#!/usr/bin/env python3
"""Render a coordinate-ledger window to a lightweight audit SVG."""

from __future__ import annotations

import argparse
import html
import json
import math
from pathlib import Path
from typing import Any


def intersects(box: list[float] | None, window: list[float]) -> bool:
    return bool(
        box
        and box[2] >= window[0]
        and box[0] <= window[2]
        and box[3] >= window[1]
        and box[1] <= window[3]
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--output", "-o", type=Path, required=True)
    parser.add_argument("--layout", default="Model")
    parser.add_argument("--bbox", nargs=4, type=float, required=True)
    parser.add_argument("--layers", default="")
    parser.add_argument("--width", type=int, default=1800)
    parser.add_argument("--height", type=int, default=1100)
    args = parser.parse_args()

    ledger = json.loads(args.ledger.read_text(encoding="utf-8"))
    window = list(args.bbox)
    selected_layers = {x.strip() for x in args.layers.split(",") if x.strip()}
    entities = [
        e
        for e in ledger["entities"]
        if e["layout"] == args.layout
        and intersects(e.get("bbox"), window)
        and (not selected_layers or e["layer"] in selected_layers)
    ]
    sx = args.width / max(window[2] - window[0], 1e-9)
    sy = args.height / max(window[3] - window[1], 1e-9)
    scale = min(sx, sy)

    def xy(point: list[float]) -> tuple[float, float]:
        return (
            (point[0] - window[0]) * scale,
            args.height - (point[1] - window[1]) * scale,
        )

    content: list[str] = []
    colors = {
        "I-F-inwall": "#d62728",
        "E-wall": "#d62728",
        "0-LINE": "#111827",
        "DIM-IN": "#2563eb",
        "M-dim": "#2563eb",
        "I-E-WIN": "#0891b2",
        "E-win": "#0891b2",
        "I-F-window": "#0891b2",
        "0-sheet": "#9ca3af",
    }
    for entity in entities:
        geom = entity.get("geometry") or {}
        color = colors.get(entity["layer"], "#6b7280")
        kind = entity["type"]
        if kind in {"LINE", "LWPOLYLINE", "POLYLINE"} and geom.get("points"):
            points = [xy(point) for point in geom["points"]]
            if kind == "LINE":
                (x1, y1), (x2, y2) = points
                content.append(
                    f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                    f'stroke="{color}" stroke-width="1"/>'
                )
            else:
                value = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
                tag = "polygon" if geom.get("closed") else "polyline"
                content.append(
                    f'<{tag} points="{value}" fill="none" stroke="{color}" stroke-width="1"/>'
                )
        elif kind == "CIRCLE" and geom.get("center"):
            x, y = xy(geom["center"])
            radius = float(geom.get("radius") or 0) * scale
            content.append(
                f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius:.2f}" '
                f'fill="none" stroke="{color}" stroke-width="1"/>'
            )
        elif kind in {"TEXT", "MTEXT"} and geom.get("insert"):
            x, y = xy(geom["insert"])
            text = html.escape(str(geom.get("text", ""))[:80])
            content.append(
                f'<text x="{x:.2f}" y="{y:.2f}" font-size="9" fill="#111827" '
                f'transform="rotate(0 {x:.2f} {y:.2f})">{text}</text>'
            )
        elif kind == "HATCH":
            for loop in geom.get("loops", []):
                if loop.get("kind") == "polyline" and loop.get("points"):
                    points = [xy(point) for point in loop["points"]]
                    value = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
                    content.append(
                        f'<polygon points="{value}" fill="#d1d5db" fill-opacity="0.45" '
                        f'stroke="#4b5563" stroke-width="0.8"/>'
                    )
                elif loop.get("kind") == "edges":
                    for edge in loop.get("edges", []):
                        if edge.get("kind") == "LineEdge":
                            x1, y1 = xy(edge["start"])
                            x2, y2 = xy(edge["end"])
                            content.append(
                                f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                                f'stroke="#4b5563" stroke-width="0.8"/>'
                            )
        elif kind == "INSERT" and entity.get("bbox"):
            box = entity["bbox"]
            x1, y1 = xy([box[0], box[3]])
            x2, y2 = xy([box[2], box[1]])
            content.append(
                f'<rect x="{x1:.2f}" y="{y1:.2f}" width="{max(x2-x1, 0):.2f}" '
                f'height="{max(y2-y1, 0):.2f}" fill="none" stroke="#9333ea" '
                f'stroke-width="0.8" stroke-dasharray="4 3"/>'
            )

    metadata = html.escape(
        f"{args.layout} | bbox={window} | entities={len(entities)} | "
        f"source={ledger['source']['sha256'][:12]}"
    )
    svg = "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{args.width}" height="{args.height}" '
            f'viewBox="0 0 {args.width} {args.height}">',
            '<rect width="100%" height="100%" fill="white"/>',
            f'<text x="12" y="20" font-size="12" fill="#111827">{metadata}</text>',
            *content,
            "</svg>",
        ]
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(svg, encoding="utf-8")
    print(json.dumps({"output": str(args.output), "entities": len(entities)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
