"""상세 일위대가표 추가본의 근거 연결과 기존 금액 불변을 검증한다."""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import openpyxl


ERROR_TOKENS = ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A")
KEY_TOTAL_CELLS = ("D3", "D4", "D5", "D6", "D19", "D20", "D21", "D22")
DETAIL_SHEET = "상세 일위대가표"
HONPYO_SHEET = "일위대가(호표)"


def same_value(left, right):
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return math.isclose(float(left), float(right), rel_tol=0, abs_tol=1e-9)
    return left == right


def normalize_formula_sheet_names(value):
    if not isinstance(value, str) or not value.startswith("="):
        return value

    def trim_quoted(match):
        return f"'{match.group(1).strip()}'!"

    return re.sub(r"'([^']+)'!", trim_quoted, value)


def sheet_by_trimmed_name(workbook, source_name):
    matches = [name for name in workbook.sheetnames if name.strip() == source_name.strip()]
    if len(matches) != 1:
        raise AssertionError(
            {"sheet_name_mapping": source_name, "matches": matches}
        )
    return workbook[matches[0]]


def find_sheet_name(workbook, prefix):
    matches = [name for name in workbook.sheetnames if name.strip().startswith(prefix)]
    if len(matches) != 1:
        raise AssertionError({"sheet_prefix": prefix, "matches": matches})
    return matches[0]


def compare_existing_content(original, edited):
    differences = []
    for source_name in original.sheetnames:
        source = original[source_name]
        target = sheet_by_trimmed_name(edited, source_name)
        max_row = max(source.max_row, target.max_row)
        max_col = max(source.max_column, target.max_column)
        for row in range(1, max_row + 1):
            for column in range(1, max_col + 1):
                before = source.cell(row, column).value
                after = target.cell(row, column).value
                if same_value(before, after):
                    continue
                if normalize_formula_sheet_names(before) == normalize_formula_sheet_names(after):
                    continue
                differences.append(
                    {
                        "sheet": source_name,
                        "cell": source.cell(row, column).coordinate,
                        "before": before,
                        "after": after,
                    }
                )
                if len(differences) >= 100:
                    return differences
    return differences


def compare_existing_merges(original, edited):
    differences = []
    for source_name in original.sheetnames:
        source = original[source_name]
        target = sheet_by_trimmed_name(edited, source_name)
        before = sorted(str(item) for item in source.merged_cells.ranges)
        after = sorted(str(item) for item in target.merged_cells.ranges)
        if before != after:
            differences.append(source_name)
    return differences


def scan_formula_errors(workbook):
    errors = []
    for sheet in workbook.worksheets:
        for row in sheet.iter_rows():
            for cell in row:
                value = cell.value
                if isinstance(value, str) and any(token in value for token in ERROR_TOKENS):
                    errors.append(
                        {"sheet": sheet.title, "cell": cell.coordinate, "value": value}
                    )
    return errors


def honpyo_rows(sheet):
    rows = {}
    for row in range(1, sheet.max_row + 1):
        honpyo = sheet.cell(row, 1).value
        code = sheet.cell(row, 2).value
        if honpyo in (None, "") or code in (None, ""):
            continue
        if str(code).strip() in {"코드", "일위대가 코드"}:
            continue
        rows[(str(honpyo).strip(), str(code).strip())] = row
    return rows


def validate_detail_sheet(recalculated):
    if DETAIL_SHEET not in recalculated.sheetnames:
        raise AssertionError({"missing_sheet": DETAIL_SHEET})
    detail = recalculated[DETAIL_SHEET]
    honpyo = recalculated[HONPYO_SHEET]
    target_rows = honpyo_rows(honpyo)

    subtotal_rows = []
    missing_fields = []
    deferred_quantity_rows = []
    for row in range(6, detail.max_row + 1):
        if str(detail.cell(row, 6).value or "").strip() == "호표 소계":
            subtotal_rows.append(row)
            continue
        if all(detail.cell(row, column).value in (None, "") for column in range(1, 20)):
            continue
        required = {
            "호표": detail.cell(row, 1).value,
            "코드": detail.cell(row, 2).value,
            "기준단가": detail.cell(row, 11).value,
            "산출식": detail.cell(row, 16).value,
            "원본근거": detail.cell(row, 17).value,
        }
        missing = [name for name, value in required.items() if value in (None, "")]
        quantity = detail.cell(row, 10).value
        if quantity in (None, ""):
            amount_values = [detail.cell(row, column).value or 0 for column in range(12, 16)]
            formula_text = str(detail.cell(row, 16).value or "")
            note_text = str(detail.cell(row, 18).value or "")
            allowed_deferred = (
                detail.cell(row, 11).value == 0
                and all(value == 0 for value in amount_values)
                and "별도 확인" in formula_text
                and "별도 계상" in note_text
            )
            if allowed_deferred:
                deferred_quantity_rows.append(row)
            else:
                missing.append("소요량")
        if missing:
            missing_fields.append({"row": row, "missing": missing})

    mismatches = []
    seen_keys = set()
    for row in subtotal_rows:
        key = (
            str(detail.cell(row, 1).value or "").strip(),
            str(detail.cell(row, 2).value or "").strip(),
        )
        seen_keys.add(key)
        target_row = target_rows.get(key)
        if target_row is None:
            mismatches.append({"detail_row": row, "key": key, "reason": "호표 미매칭"})
            continue
        detail_values = tuple(detail.cell(row, column).value for column in range(12, 16))
        honpyo_values = tuple(honpyo.cell(target_row, column).value for column in range(6, 10))
        status = detail.cell(row, 19).value
        if detail_values != honpyo_values or status != "일치":
            mismatches.append(
                {
                    "detail_row": row,
                    "honpyo_row": target_row,
                    "key": key,
                    "detail": detail_values,
                    "honpyo": honpyo_values,
                    "status": status,
                }
            )

    missing_honpyo = sorted(target_rows.keys() - seen_keys)
    duplicate_count = len(subtotal_rows) - len(seen_keys)
    if missing_fields or mismatches or missing_honpyo or duplicate_count:
        raise AssertionError(
            {
                "missing_detail_fields": missing_fields[:100],
                "subtotal_mismatches": mismatches[:100],
                "missing_honpyo": missing_honpyo,
                "duplicate_subtotals": duplicate_count,
            }
        )

    return {
        "honpyo_count": len(target_rows),
        "subtotal_count": len(subtotal_rows),
        "resource_rows": sum(
            1
            for row in range(6, detail.max_row + 1)
            if str(detail.cell(row, 6).value or "").strip() not in {"", "호표 소계"}
        ),
        "deferred_quantity_rows": deferred_quantity_rows,
    }


def validate_key_totals(original_values, recalculated_values):
    original_name = find_sheet_name(original_values, "원가계산서")
    recalculated_name = find_sheet_name(recalculated_values, "원가계산서")
    before_sheet = original_values[original_name]
    after_sheet = recalculated_values[recalculated_name]
    totals = {}
    for cell in KEY_TOTAL_CELLS:
        before = before_sheet[cell].value
        after = after_sheet[cell].value
        if not same_value(before, after):
            raise AssertionError(
                {"key_total_changed": cell, "before": before, "after": after}
            )
        totals[cell] = after
    return totals


def main():
    if len(sys.argv) != 4:
        raise SystemExit(
            "Usage: 70_validate_detailed_unit_price.py "
            "<original.xlsx> <detail-added.xlsx> <libreoffice-recalculated.xlsx>"
        )

    original_path, edited_path, recalculated_path = map(Path, sys.argv[1:])
    original_formula = openpyxl.load_workbook(original_path, data_only=False)
    edited_formula = openpyxl.load_workbook(edited_path, data_only=False)
    original_values = openpyxl.load_workbook(original_path, data_only=True)
    recalculated_values = openpyxl.load_workbook(recalculated_path, data_only=True)

    expected_existing = {name.strip() for name in original_formula.sheetnames}
    actual_existing = {
        name.strip() for name in edited_formula.sheetnames if name != DETAIL_SHEET
    }
    if expected_existing != actual_existing:
        raise AssertionError(
            {
                "existing_sheet_set_changed": {
                    "before": sorted(expected_existing),
                    "after": sorted(actual_existing),
                }
            }
        )

    differences = compare_existing_content(original_formula, edited_formula)
    if differences:
        raise AssertionError({"existing_content_differences": differences})

    merge_differences = compare_existing_merges(original_formula, edited_formula)
    if merge_differences:
        raise AssertionError({"existing_merge_differences": merge_differences})

    detail_result = validate_detail_sheet(recalculated_values)
    key_totals = validate_key_totals(original_values, recalculated_values)
    errors = scan_formula_errors(recalculated_values)
    if errors:
        raise AssertionError({"formula_errors": errors[:100], "count": len(errors)})

    print(
        json.dumps(
            {
                "verified": True,
                **detail_result,
                "formula_errors": 0,
                "key_totals": key_totals,
                "edited_bytes": edited_path.stat().st_size,
                "recalculated_bytes": recalculated_path.stat().st_size,
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
