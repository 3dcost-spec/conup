#!/usr/bin/env python3
"""Extract page vector primitives and positioned text for drawing fallback."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import pdfplumber


def rounded(value: Any) -> Any:
    if isinstance(value, (int, float)):
        return round(float(value), 4)
    if isinstance(value, (list, tuple)):
        return [rounded(item) for item in value]
    return value


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def keep(obj: dict[str, Any], fields: tuple[str, ...]) -> dict[str, Any]:
    return {field: rounded(obj.get(field)) for field in fields if field in obj}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--page", type=int, required=True, help="1-based PDF page")
    parser.add_argument("--output", "-o", type=Path, required=True)
    args = parser.parse_args()

    with pdfplumber.open(args.pdf) as pdf:
        page = pdf.pages[args.page - 1]
        payload = {
            "schema": "cmx.pdf-vector-ledger/1.0",
            "source": {
                "path": str(args.pdf.resolve()),
                "sha256": sha256(args.pdf),
                "page": args.page,
            },
            "page": {"width_pt": rounded(page.width), "height_pt": rounded(page.height)},
            "lines": [
                keep(
                    item,
                    (
                        "x0",
                        "y0",
                        "x1",
                        "y1",
                        "top",
                        "bottom",
                        "width",
                        "height",
                        "linewidth",
                        "stroking_color",
                        "non_stroking_color",
                    ),
                )
                for item in page.lines
            ],
            "rects": [
                keep(
                    item,
                    (
                        "x0",
                        "y0",
                        "x1",
                        "y1",
                        "top",
                        "bottom",
                        "width",
                        "height",
                        "linewidth",
                        "fill",
                        "stroking_color",
                        "non_stroking_color",
                    ),
                )
                for item in page.rects
            ],
            "curves": [
                keep(
                    item,
                    (
                        "x0",
                        "y0",
                        "x1",
                        "y1",
                        "top",
                        "bottom",
                        "width",
                        "height",
                        "linewidth",
                        "fill",
                        "stroking_color",
                        "non_stroking_color",
                        "pts",
                    ),
                )
                for item in page.curves
            ],
            "words": [
                keep(item, ("text", "x0", "x1", "top", "bottom"))
                for item in page.extract_words(
                    x_tolerance=1,
                    y_tolerance=1,
                    keep_blank_chars=False,
                )
            ],
        }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {
                "output": str(args.output),
                "lines": len(payload["lines"]),
                "rects": len(payload["rects"]),
                "curves": len(payload["curves"]),
                "words": len(payload["words"]),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
