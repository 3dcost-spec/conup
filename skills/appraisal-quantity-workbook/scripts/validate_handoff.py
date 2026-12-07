# -*- coding: utf-8 -*-
"""GPT/Cowork 공통 수량산출 핸드오프 JSON 검증기."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any


SCHEMA = "cmx.appraisal-quantity-handoff/1.0"
STATUSES = {"computed", "review_required", "measurement_required", "excluded"}
EVIDENCE_KINDS = {
    "drawing", "site_measurement", "site_observation", "photo",
    "video", "test", "document",
}


def _text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def _duplicate_values(values: list[str]) -> set[str]:
    seen: set[str] = set()
    duplicated: set[str] = set()
    for value in values:
        if value in seen:
            duplicated.add(value)
        seen.add(value)
    return duplicated


def _safe_formula(value: Any) -> bool:
    text = _text(value).replace("×", "*").replace("÷", "/")
    if text.startswith("="):
        text = text[1:]
    return bool(text) and re.fullmatch(r"[\d.+\-*/() ]+", text) is not None


def validate(data: dict[str, Any]) -> tuple[list[str], list[str], dict[str, int]]:
    errors: list[str] = []
    warnings: list[str] = []
    counts = {status: 0 for status in sorted(STATUSES)}

    if data.get("schema") != SCHEMA:
        errors.append(f"schema는 {SCHEMA}이어야 합니다.")
    case = data.get("case")
    if not isinstance(case, dict) or not _text(case.get("project_path")):
        errors.append("case.project_path가 없습니다.")

    sources = data.get("source_manifest")
    if not isinstance(sources, list) or not sources:
        errors.append("source_manifest가 비어 있습니다.")
        sources = []
    source_ids = [_text(row.get("source_id")) for row in sources if isinstance(row, dict)]
    source_set = {value for value in source_ids if value}
    for value in sorted(_duplicate_values(source_ids)):
        errors.append(f"source_id 중복: {value}")

    methods = data.get("methodology")
    if not isinstance(methods, list) or not methods:
        errors.append("Obsidian 방법론 연결(methodology)이 비어 있습니다.")
        methods = []
    method_ids = [_text(row.get("method_id")) for row in methods if isinstance(row, dict)]
    method_set = {value for value in method_ids if value}
    for value in sorted(_duplicate_values(method_ids)):
        errors.append(f"method_id 중복: {value}")

    decisions = data.get("methodology_decisions")
    if not isinstance(decisions, list) or not decisions:
        errors.append("사용자 방법론 선택 기록(methodology_decisions)이 비어 있습니다.")
        decisions = []
    decision_ids = [_text(row.get("decision_id")) for row in decisions if isinstance(row, dict)]
    decision_set = {value for value in decision_ids if value}
    for value in sorted(_duplicate_values(decision_ids)):
        errors.append(f"decision_id 중복: {value}")
    approved_decisions: set[str] = set()
    for index, row in enumerate(decisions, start=1):
        if not isinstance(row, dict):
            errors.append(f"methodology_decisions[{index}]가 객체가 아닙니다.")
            continue
        label = _text(row.get("decision_id")) or f"methodology_decisions[{index}]"
        selected = _text(row.get("selected_option"))
        options = [_text(value) for value in row.get("options") or [] if _text(value)]
        if not options:
            errors.append(f"{label}: 비교한 방법론 options가 없습니다.")
        if selected and selected not in options:
            errors.append(f"{label}: selected_option이 options에 없습니다.")
        if _text(row.get("status")) == "approved":
            if not selected:
                errors.append(f"{label}: 승인된 결정에 selected_option이 없습니다.")
            elif _text(row.get("approved_by")) != "user":
                errors.append(f"{label}: 방법론 결정은 사용자가 승인해야 합니다.")
            else:
                approved_decisions.add(label)

    evidence = data.get("evidence")
    if not isinstance(evidence, list):
        errors.append("evidence 배열이 없습니다.")
        evidence = []
    evidence_ids = [_text(row.get("evidence_id")) for row in evidence if isinstance(row, dict)]
    evidence_set = {value for value in evidence_ids if value}
    for value in sorted(_duplicate_values(evidence_ids)):
        errors.append(f"evidence_id 중복: {value}")
    evidence_by_id = {
        _text(row.get("evidence_id")): row
        for row in evidence if isinstance(row, dict) and _text(row.get("evidence_id"))
    }
    for index, row in enumerate(evidence, start=1):
        if not isinstance(row, dict):
            errors.append(f"evidence[{index}]가 객체가 아닙니다.")
            continue
        label = _text(row.get("evidence_id")) or f"evidence[{index}]"
        if _text(row.get("source_id")) not in source_set:
            errors.append(f"{label}: source_id가 source_manifest에 없습니다.")
        if _text(row.get("kind")) not in EVIDENCE_KINDS:
            errors.append(f"{label}: 허용되지 않은 근거 종류입니다.")
        if _text(row.get("status")) not in {"confirmed", "review_required"}:
            errors.append(f"{label}: 상태는 confirmed 또는 review_required여야 합니다.")

    item_ids: list[str] = []
    questions = data.get("appraisal_questions")
    if not isinstance(questions, list) or not questions:
        errors.append("appraisal_questions가 비어 있습니다.")
        questions = []
    for q_index, question in enumerate(questions, start=1):
        if not isinstance(question, dict):
            errors.append(f"appraisal_questions[{q_index}]가 객체가 아닙니다.")
            continue
        q_label = _text(question.get("number")) or str(q_index)
        if not _text(question.get("original_text")):
            errors.append(f"감정사항 {q_label}: original_text가 없습니다.")
        items = question.get("items")
        if not isinstance(items, list) or not items:
            errors.append(f"감정사항 {q_label}: items가 비어 있습니다.")
            continue
        for i_index, item in enumerate(items, start=1):
            if not isinstance(item, dict):
                errors.append(f"감정사항 {q_label} items[{i_index}]가 객체가 아닙니다.")
                continue
            item_id = _text(item.get("item_id")) or f"Q-{q_label}-{i_index:03d}"
            item_ids.append(item_id)
            status = _text(item.get("status"))
            if status not in STATUSES:
                errors.append(f"{item_id}: 허용되지 않은 상태 {status!r}")
                continue
            counts[status] += 1
            evidence_refs = [_text(value) for value in item.get("evidence_ids") or [] if _text(value)]
            method_refs = [_text(value) for value in item.get("method_ids") or [] if _text(value)]
            decision_ref = _text(item.get("decision_id"))
            for value in evidence_refs:
                if value not in evidence_set:
                    errors.append(f"{item_id}: 존재하지 않는 근거 ID {value}")
            for value in method_refs:
                if value not in method_set:
                    errors.append(f"{item_id}: 존재하지 않는 방법론 ID {value}")
            formula_text = _text(item.get("formula_text"))
            formula_excel = _text(item.get("formula_excel"))
            if status == "computed":
                for field in ("part", "location", "name", "unit"):
                    if not _text(item.get(field)):
                        errors.append(f"{item_id}: computed 항목의 {field}가 없습니다.")
                if not formula_text or not _safe_formula(formula_excel):
                    errors.append(f"{item_id}: 텍스트 산식과 안전한 Excel 산식이 모두 필요합니다.")
                if not evidence_refs:
                    errors.append(f"{item_id}: computed 항목에 evidence_ids가 없습니다.")
                if not method_refs:
                    errors.append(f"{item_id}: computed 항목에 method_ids가 없습니다.")
                if not decision_ref:
                    errors.append(f"{item_id}: computed 항목에 decision_id가 없습니다.")
                elif decision_ref not in decision_set:
                    errors.append(f"{item_id}: 존재하지 않는 방법론 결정 ID {decision_ref}")
                elif decision_ref not in approved_decisions:
                    errors.append(f"{item_id}: 사용자 승인 전 방법론으로 수량을 확정할 수 없습니다.")
                if any(_text(evidence_by_id[value].get("status")) != "confirmed"
                       for value in evidence_refs if value in evidence_by_id):
                    errors.append(f"{item_id}: review_required 근거로 수량을 확정할 수 없습니다.")
            elif status in {"review_required", "measurement_required"}:
                if formula_excel:
                    errors.append(f"{item_id}: {status} 항목에는 확정 Excel 산식을 넣지 않습니다.")
                if not _text(item.get("memo")):
                    warnings.append(f"{item_id}: 검토·실측 사유를 memo에 적어 주세요.")
            else:
                normalized = formula_excel.lstrip("=").strip()
                if not _safe_formula(formula_excel) or normalized != "0":
                    errors.append(f"{item_id}: excluded 항목의 formula_excel은 0이어야 합니다.")
                if "제외" not in f"{formula_text} {_text(item.get('memo'))}":
                    errors.append(f"{item_id}: 제외 이유를 적어 주세요.")

    for value in sorted(_duplicate_values(item_ids)):
        errors.append(f"item_id 중복: {value}")
    if not counts["computed"]:
        warnings.append("확정 계산 항목이 없습니다.")
    return errors, warnings, counts


def load_and_validate(path: Path) -> tuple[dict[str, Any], list[str], list[str], dict[str, int]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    errors, warnings, counts = validate(data)
    return data, errors, warnings, counts


def main() -> int:
    if len(sys.argv) != 2:
        print("사용법: validate_handoff.py 수량산출_핸드오프.json")
        return 2
    path = Path(sys.argv[1])
    _data, errors, warnings, counts = load_and_validate(path)
    print(f"[핸드오프 검증] {path}")
    print("  " + " · ".join(f"{key} {value}건" for key, value in counts.items()))
    for message in warnings:
        print(f"  [경고] {message}")
    for message in errors:
        print(f"  [반려] {message}")
    if errors:
        return 2
    print("  ✔ 사건 근거·Obsidian 방법론·GPT/Cowork 계약 검증 통과")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
