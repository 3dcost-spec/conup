#!/usr/bin/env python3
"""Build reproducible quantity results and Markdown from a takeoff config."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def f(value: float, digits: int = 4) -> float:
    return round(float(value), digits)


def evaluate_component(component: dict[str, Any]) -> tuple[float, str]:
    operation = component["operation"]
    values = [float(v) for v in component.get("values", [])]
    labels = component.get("labels", [])
    if operation == "multiply":
        result = math.prod(values)
        expression = " × ".join(
            f"{labels[i]} {values[i]:g}" if i < len(labels) else f"{values[i]:g}"
            for i in range(len(values))
        )
    elif operation == "sum":
        result = sum(values)
        expression = " + ".join(f"{v:g}" for v in values)
    elif operation == "polyline_length":
        points = component["points"]
        segment_lengths = [
            math.hypot(float(b[0]) - float(a[0]), float(b[1]) - float(a[1]))
            for a, b in zip(points, points[1:])
        ]
        result = sum(segment_lengths)
        expression = " + ".join(f"{v:.4f}" for v in segment_lengths)
    else:
        raise ValueError(f"Unsupported component operation: {operation}")
    factor = float(component.get("factor", 1))
    result *= factor
    if factor != 1:
        expression = f"({expression}) × {factor:g}"
    return result, expression


def load_room_presets(db_path: Path, project_id: str) -> list[dict[str, Any]]:
    connection = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    try:
        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise ValueError(f"Preset DB integrity_check failed: {integrity}")
        rows = connection.execute(
            """
            SELECT id, project_id, name, shape, dimensions, created_at
            FROM diagram_presets
            WHERE project_id = ?
            ORDER BY name
            """,
            (project_id,),
        ).fetchall()
    finally:
        connection.close()
    presets = []
    for row in rows:
        preset = dict(row)
        preset["dimensions"] = json.loads(preset["dimensions"])
        presets.append(preset)
    if not presets:
        raise ValueError(f"No diagram_presets found for project_id={project_id}")
    return presets


def room_key(name: str) -> str | None:
    if name.startswith("B1F 홀"):
        return "B1F-HALL"
    if name.startswith("B1F 주방"):
        return "B1F-KITCHEN"
    if name.startswith("1F 홀"):
        return "1F-HALL"
    if name.startswith("1F 주방"):
        return "1F-KITCHEN"
    if name.startswith("2F "):
        return "2F-MAIN"
    if name.startswith("3F "):
        return "3F-MAIN"
    if name.startswith("옥상 "):
        return "ROOF"
    return None


def make_wall_item(preset: dict[str, Any]) -> dict[str, Any] | None:
    key = room_key(preset["name"])
    dimensions = preset["dimensions"]
    schedule = dimensions.get("schedule", {})
    wall_net = schedule.get("wall_net")
    ceiling_height = schedule.get("ceiling_height")
    if not key or wall_net is None or ceiling_height is None:
        return None

    width = float(dimensions["W"])
    depth = float(dimensions["H"])
    height = float(ceiling_height)
    components: list[dict[str, Any]] = [
        {
            "id": f"{key}-WALL-WIDTH",
            "name": "가로방향 벽 2면",
            "role": "gross",
            "operation": "multiply",
            "values": [width, 2, height],
            "labels": ["가로(m)", "면수", "높이(m)"],
            "source_refs": [
                f"SRC-DB-PRESETS:{preset['id']}:W={width:g}",
                f"SRC-DB-PRESETS:{preset['id']}:CH={height:g}",
            ],
        },
        {
            "id": f"{key}-WALL-DEPTH",
            "name": "세로방향 벽 2면",
            "role": "gross",
            "operation": "multiply",
            "values": [depth, 2, height],
            "labels": ["세로(m)", "면수", "높이(m)"],
            "source_refs": [
                f"SRC-DB-PRESETS:{preset['id']}:H={depth:g}",
                f"SRC-DB-PRESETS:{preset['id']}:CH={height:g}",
            ],
        },
    ]
    for kind, sizes in (
        ("DOOR", schedule.get("door_sizes", [])),
        ("WINDOW", schedule.get("window_sizes", [])),
    ):
        for index, opening in enumerate(sizes, start=1):
            opening_height = opening.get("height")
            if opening_height is None:
                continue
            symbol = opening.get("symbol") or f"{kind}-{index}"
            components.append(
                {
                    "id": f"{key}-{kind}-{index}",
                    "name": symbol,
                    "role": "deduction",
                    "operation": "multiply",
                    "values": [
                        float(opening["width"]),
                        float(opening_height),
                        float(opening.get("quantity", 1)),
                    ],
                    "labels": ["가로(m)", "세로(m)", "개소"],
                    "source_refs": [
                        opening.get("source", "문·창호표"),
                        f"status={opening.get('status', '미기재')}",
                    ],
                }
            )

    warnings = []
    if schedule.get("door_status") == "measurement_required":
        warnings.append("출입문 높이 미확인분은 공제하지 않음")
    if schedule.get("window_status") == "review_required":
        warnings.append("창호 외곽 개구치수 재확인")
    if schedule.get("ceiling_height_note"):
        warnings.append(schedule["ceiling_height_note"])
    area_difference = schedule.get("area_difference")
    if schedule.get("area_review_required"):
        warnings.append(f"명기면적과 치수면적 차이 {float(area_difference):.4f}㎡")

    return {
        "id": f"{key}-WALL-NET",
        "name": f"{preset['name'].split('㎡')[0]}㎡ 벽 순면적",
        "space": preset["name"],
        "unit": "㎡",
        "existing_quantity": float(wall_net),
        "tolerance": 0.0001,
        "evidence_status": "운영 DB 실 프리셋·문창호표 연결",
        "note": (
            f"총벽면적 = ({width:.3f}×2 + {depth:.3f}×2)×{height:.3f}. "
            f"프리셋 둘레 {float(schedule['perimeter']):.3f}m, "
            f"총벽 {float(schedule['wall_gross']):.4f}㎡, "
            f"개구부 {float(schedule.get('opening_area', 0)):.4f}㎡."
            + (f" 검토: {'; '.join(warnings)}." if warnings else "")
        ),
        "components": components,
    }


def make_floor_item(
    item_id: str,
    name: str,
    presets: list[dict[str, Any]],
    existing: float,
) -> dict[str, Any]:
    components = []
    for preset in presets:
        schedule = preset["dimensions"]["schedule"]
        components.append(
            {
                "id": f"{item_id}-{room_key(preset['name'])}",
                "name": preset["name"],
                "role": "gross",
                "operation": "sum",
                "values": [float(schedule["stated_area"])],
                "source_refs": [
                    f"SRC-DB-PRESETS:{preset['id']}:stated_area",
                    f"calculated_area={float(schedule['calculated_area']):.4f}",
                ],
            }
        )
    return {
        "id": item_id,
        "name": name,
        "space": " + ".join(p["name"].split("㎡")[0] for p in presets),
        "unit": "㎡",
        "existing_quantity": existing,
        "tolerance": 0.0001,
        "evidence_status": "도면 명기면적·운영 DB 프리셋 연결",
        "note": "바닥·천장은 도면 명기면적을 우선하고 치수면적 차이는 검토정보로 병기한다.",
        "components": components,
    }


def augment_from_presets(
    config: dict[str, Any],
    db_path: Path,
    project_id: str,
) -> dict[str, Any]:
    presets = load_room_presets(db_path, project_id)
    by_key = {room_key(p["name"]): p for p in presets}
    wall_items = [make_wall_item(p) for p in presets]
    wall_items = [item for item in wall_items if item is not None]

    replace_ids = {
        "B1F-HALL-WALL-NET",
        "B1F-KITCHEN-WALL-NET",
        "B1F-PLASTER-WALL",
        "B1F-FLOOR-AREA",
    }
    remaining = [item for item in config["items"] if item["id"] not in replace_ids]
    wall_map = {item["id"]: item for item in wall_items}

    b1f_plaster = {
        "id": "B1F-PLASTER-WALL",
        "name": "B1F 벽 미장 합계",
        "space": "B1F HALL + KITCHEN",
        "unit": "㎡",
        "existing_quantity": 130.2,
        "tolerance": 0.001,
        "evidence_status": "실별 상세 하위산식 연결",
        "note": "홀 84.9006㎡ + 주방 45.3000㎡ = 130.2006㎡이며 표시수량은 130.20㎡이다.",
        "components": [
            {
                "id": "B1F-PLASTER-HALL",
                "name": "B1F 홀 벽 순면적",
                "role": "gross",
                "operation": "sum",
                "values": [84.9006],
                "source_refs": ["B1F-HALL-WALL-NET"],
            },
            {
                "id": "B1F-PLASTER-KITCHEN",
                "name": "B1F 주방 벽 순면적",
                "role": "gross",
                "operation": "sum",
                "values": [45.3],
                "source_refs": ["B1F-KITCHEN-WALL-NET"],
            },
        ],
    }
    first_floor_plaster = {
        "id": "1F-PLASTER-WALL",
        "name": "1F 벽 미장 합계",
        "space": "1F HALL + KITCHEN",
        "unit": "㎡",
        "existing_quantity": 126.41,
        "tolerance": 0.01,
        "evidence_status": "실별 상세 하위산식 연결",
        "note": "홀 69.0442㎡ + 주방 57.3638㎡ = 126.4080㎡이며 표시수량은 126.41㎡이다.",
        "components": [
            {
                "id": "1F-PLASTER-HALL",
                "name": "1F 홀 벽 순면적",
                "role": "gross",
                "operation": "sum",
                "values": [69.0442],
                "source_refs": ["1F-HALL-WALL-NET"],
            },
            {
                "id": "1F-PLASTER-KITCHEN",
                "name": "1F 주방 벽 순면적",
                "role": "gross",
                "operation": "sum",
                "values": [57.3638],
                "source_refs": ["1F-KITCHEN-WALL-NET"],
            },
        ],
    }
    b1f_floor = make_floor_item(
        "B1F-FLOOR-AREA",
        "B1F 바닥면적",
        [by_key["B1F-HALL"], by_key["B1F-KITCHEN"]],
        77.05,
    )
    first_floor = make_floor_item(
        "1F-FLOOR-AREA",
        "1F 바닥·천장 면적",
        [by_key["1F-HALL"], by_key["1F-KITCHEN"]],
        92.5,
    )
    floor_2 = make_floor_item(
        "2F-FLOOR-AREA", "2F 바닥·천장 명기면적", [by_key["2F-MAIN"]], 82.33
    )
    floor_3 = make_floor_item(
        "3F-FLOOR-AREA", "3F 바닥·천장 명기면적", [by_key["3F-MAIN"]], 82.33
    )
    first_floor_paint = {
        "id": "1F-PAINT-AREA",
        "name": "1F 내부 도장 면적",
        "space": "1F 벽 + 천장",
        "unit": "㎡",
        "existing_quantity": 218.91,
        "tolerance": 0.01,
        "evidence_status": "벽 상세산식 + 천장 명기면적 연결",
        "note": "벽 126.4080㎡ + 천장 92.5000㎡ = 218.9080㎡이며 표시수량은 218.91㎡이다.",
        "components": [
            {
                "id": "1F-PAINT-WALL",
                "name": "1F 벽 순면적",
                "role": "gross",
                "operation": "sum",
                "values": [126.408],
                "source_refs": ["1F-PLASTER-WALL"],
            },
            {
                "id": "1F-PAINT-CEILING",
                "name": "1F 천장 명기면적",
                "role": "gross",
                "operation": "sum",
                "values": [92.5],
                "source_refs": ["1F-FLOOR-AREA"],
            },
        ],
    }
    b1f_paint_audit = {
        "id": "B1F-PAINT-AUDIT",
        "name": "B1F 내부 도장 숨은 공제 검증",
        "space": "B1F 벽 + 천장",
        "unit": "㎡",
        "existing_quantity": 154.1,
        "tolerance": 0.0001,
        "evidence_status": "미해결·수량 연결 금지",
        "note": "벽 130.2006㎡ + 천장 77.0500㎡ = 207.2506㎡이므로 기존 154.10㎡에는 53.1506㎡의 숨은 공제가 있다. 공제 부위·좌표가 확인될 때까지 기존값을 유지한다.",
        "components": [
            {
                "id": "B1F-PAINT-WALL",
                "name": "B1F 벽 순면적",
                "role": "gross",
                "operation": "sum",
                "values": [130.2006],
                "source_refs": ["B1F-PLASTER-WALL"],
            },
            {
                "id": "B1F-PAINT-CEILING",
                "name": "B1F 천장 명기면적",
                "role": "gross",
                "operation": "sum",
                "values": [77.05],
                "source_refs": ["B1F-FLOOR-AREA"],
            },
        ],
    }

    order = [
        "B1F-HALL-WALL-NET",
        "B1F-KITCHEN-WALL-NET",
        "B1F-PLASTER-WALL",
        "B1F-FLOOR-AREA",
        "1F-HALL-WALL-NET",
        "1F-KITCHEN-WALL-NET",
        "1F-PLASTER-WALL",
        "1F-FLOOR-AREA",
        "1F-PAINT-AREA",
        "2F-MAIN-WALL-NET",
        "2F-FLOOR-AREA",
        "3F-MAIN-WALL-NET",
        "3F-FLOOR-AREA",
        "B1F-PAINT-AUDIT",
    ]
    augmented = {
        **wall_map,
        "B1F-PLASTER-WALL": b1f_plaster,
        "B1F-FLOOR-AREA": b1f_floor,
        "1F-PLASTER-WALL": first_floor_plaster,
        "1F-FLOOR-AREA": first_floor,
        "1F-PAINT-AREA": first_floor_paint,
        "2F-FLOOR-AREA": floor_2,
        "3F-FLOOR-AREA": floor_3,
        "B1F-PAINT-AUDIT": b1f_paint_audit,
    }
    config["items"] = [augmented[item_id] for item_id in order] + remaining
    source_ids = {source.get("id") for source in config.setdefault("sources", [])}
    fl01_source = next(
        (source for source in config["sources"] if source.get("id") == "SRC-PDF-FL01"),
        None,
    )
    if fl01_source:
        ledger_dir = Path(fl01_source["path"]).parent
        for source_id, filename, label in (
            ("SRC-PDF-FL02", "FL02_PDF벡터원장.json", "PDF 벡터원장 p.4 FL-02"),
            ("SRC-PDF-FL03", "FL03_PDF벡터원장.json", "PDF 벡터원장 p.5 FL-03"),
            ("SRC-PDF-FL04", "FL04_PDF벡터원장.json", "PDF 벡터원장 p.6 FL-04"),
            ("SRC-PDF-FL05", "FL05_옥상_PDF벡터원장.json", "PDF 벡터원장 p.7 FL-05"),
        ):
            ledger_path = ledger_dir / filename
            if source_id not in source_ids and ledger_path.exists():
                config["sources"].append(
                    {
                        "id": source_id,
                        "kind": label,
                        "path": str(ledger_path),
                        "sha256": sha256(ledger_path),
                    }
                )
    config.setdefault("sources", []).append(
        {
            "id": "SRC-DB-PRESETS",
            "kind": "운영 SQLite 실 프리셋 7개(읽기 전용)",
            "path": str(db_path),
            "project_id": project_id,
            "sha256": sha256(db_path),
        }
    )
    return config


def build(config: dict[str, Any]) -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    for item in config["items"]:
        components = []
        gross = 0.0
        deductions = 0.0
        additions = 0.0
        for component in item["components"]:
            value, expression = evaluate_component(component)
            signed_value = value
            role = component.get("role", "addition")
            if role == "deduction":
                signed_value = -value
                deductions += value
            elif role == "gross":
                gross += value
            else:
                additions += value
            components.append(
                {
                    **component,
                    "expression": expression,
                    "value": f(value),
                    "signed_value": f(signed_value),
                }
            )
        calculated = gross + additions - deductions
        existing = item.get("existing_quantity")
        delta = None if existing is None else calculated - float(existing)
        results.append(
            {
                **{k: v for k, v in item.items() if k != "components"},
                "components": components,
                "gross": f(gross),
                "additions": f(additions),
                "deductions": f(deductions),
                "calculated_quantity": f(calculated),
                "delta_from_existing": None if delta is None else f(delta),
                "within_tolerance": None
                if delta is None
                else abs(delta) <= float(item.get("tolerance", 0.0001)),
            }
        )
    return {
        "schema": "cmx.quantity-takeoff-result/1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "case": config.get("case"),
        "sources": config.get("sources", []),
        "items": results,
    }


def markdown(result: dict[str, Any]) -> str:
    lines = [
        f"# {result.get('case', {}).get('title', '좌표 기반 상세 수량산출서')}",
        "",
        "## 재현 원칙",
        "",
        "- 좌표·치수·높이·개수는 구성요소별로 분리한다.",
        "- 도면에서 직접 확인되지 않은 값은 `검토필요`로 표시하며 확정값처럼 사용하지 않는다.",
        "- 기존 수량과 재산출 수량의 차이를 함께 기록한다.",
        "",
        "## 출처",
        "",
    ]
    for source in result.get("sources", []):
        lines.append(
            f"- `{source.get('id')}` · {source.get('kind')} · `{source.get('sha256', '미기재')}` · {source.get('path')}"
        )
    for item in result["items"]:
        lines.extend(
            [
                "",
                f"## {item['id']} · {item['name']}",
                "",
                f"- 공간: {item.get('space', '-')}",
                f"- 단위: {item.get('unit', '-')}",
                f"- 근거상태: **{item.get('evidence_status', '미기재')}**",
                f"- 기존 수량: {item.get('existing_quantity', '-')}",
                "",
                "| 구분 | 구성요소 | 상세 산식 | 결과 | 좌표·출처 |",
                "|---|---|---:|---:|---|",
            ]
        )
        for component in item["components"]:
            sign = "공제" if component.get("role") == "deduction" else "총량" if component.get("role") == "gross" else "가산"
            refs = ", ".join(component.get("source_refs", []))
            lines.append(
                f"| {sign} | {component['name']} | {component['expression']} | {component['signed_value']:.4f} | {refs} |"
            )
        lines.extend(
            [
                "",
                f"**재산출 결과 = {item['calculated_quantity']:.4f}{item.get('unit', '')}**",
                "",
                f"기존 대비 차이: {item.get('delta_from_existing', '-')} / 허용오차 내 일치: {item.get('within_tolerance', '-')}",
            ]
        )
        if item.get("note"):
            lines.extend(["", f"> {item['note']}"])
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("config", type=Path)
    parser.add_argument("--json-output", type=Path, required=True)
    parser.add_argument("--md-output", type=Path, required=True)
    parser.add_argument("--preset-db", type=Path)
    parser.add_argument("--project-id")
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    if bool(args.preset_db) != bool(args.project_id):
        parser.error("--preset-db and --project-id must be supplied together")
    if args.preset_db and args.project_id:
        config = augment_from_presets(config, args.preset_db, args.project_id)
    result = build(config)
    for source in result.get("sources", []):
        source_path = Path(source["path"])
        if source_path.exists() and not source.get("sha256"):
            source["sha256"] = sha256(source_path)
    args.json_output.parent.mkdir(parents=True, exist_ok=True)
    args.md_output.parent.mkdir(parents=True, exist_ok=True)
    args.json_output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    args.md_output.write_text(markdown(result), encoding="utf-8")
    print(json.dumps({"json": str(args.json_output), "markdown": str(args.md_output)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
