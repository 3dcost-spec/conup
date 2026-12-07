# -*- coding: utf-8 -*-
"""CMX 앱의 도면 MD화와 기존 수량산출서 출력을 사건 프로젝트에서 자동 실행한다."""
from __future__ import annotations

import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Any

from build_quantity_workbook import build as build_workbook
from validate_handoff import load_and_validate


SKILL_DIR = Path(__file__).resolve().parent.parent
WORKSPACE = SKILL_DIR.parents[2]
DEFAULT_APP_DIR = WORKSPACE / "06_건설감정전용"
OUTPUT_NAME = "07_도면자동수량산출"
DRAWING_SUFFIXES = {".pdf", ".dwg", ".dxf"}
SOURCE_SUFFIXES = {
    ".pdf", ".dwg", ".dxf", ".docx", ".xlsx", ".xls", ".hwp", ".hwpx",
    ".jpg", ".jpeg", ".png", ".txt", ".md", ".csv",
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _project(path: str) -> Path:
    project = Path(path).expanduser().resolve()
    if not project.is_dir():
        raise FileNotFoundError(f"사건 프로젝트 폴더가 없습니다: {project}")
    return project


def _resolve_app_dir(project: Path, override: str = "") -> Path:
    candidates: list[Path] = []
    if override:
        candidates.append(Path(override).expanduser())
    if os.environ.get("CMX_APP_DIR"):
        candidates.append(Path(os.environ["CMX_APP_DIR"]).expanduser())
    candidates.append(DEFAULT_APP_DIR)
    anchors = [Path.cwd(), project, *project.parents]
    for anchor in anchors:
        candidates.extend([
            anchor / "06_건설감정전용",
            anchor / "00_AI파이선" / "06_건설감정전용",
        ])
    for candidate in candidates:
        resolved = candidate.resolve()
        if (
            (resolved / "drawing_takeoff_core.py").is_file()
            and (resolved / "06_수량산출_18_산식이중기록검증.py").is_file()
        ):
            return resolved
    raise FileNotFoundError(
        "CMX 앱 백엔드를 찾지 못했습니다. --app-dir 또는 CMX_APP_DIR로 "
        "00_AI파이선/06_건설감정전용 경로를 지정해 주세요."
    )


def _relative(path: Path, project: Path) -> str:
    try:
        return path.resolve().relative_to(project).as_posix()
    except ValueError:
        return str(path.resolve())


def _scan_sources(project: Path, output_dir: Path) -> list[Path]:
    paths: list[Path] = []
    for path in project.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in SOURCE_SUFFIXES:
            continue
        try:
            path.relative_to(output_dir)
        except ValueError:
            paths.append(path)
    return sorted(paths)


def _auto_drawings(project: Path, output_dir: Path) -> list[Path]:
    keywords = ("도면", "평면", "단면", "입면", "창호", "drawing", "plan", "section", "elevation")
    result: list[Path] = []
    for path in _scan_sources(project, output_dir):
        if path.suffix.lower() not in DRAWING_SUFFIXES:
            continue
        haystack = " ".join(part.lower() for part in path.parts)
        if path.suffix.lower() in {".dwg", ".dxf"} or any(word in haystack for word in keywords):
            result.append(path)
    return result


def _existing_hash(output_dir: Path, source: Path) -> str:
    ledger = output_dir / f"{source.stem}_도면사실.json"
    if not ledger.exists():
        return ""
    try:
        data = json.loads(ledger.read_text(encoding="utf-8"))
        return str((data.get("source") or {}).get("sha256") or "")
    except Exception:
        return ""


def _write_index(output_dir: Path, case: dict[str, Any], analyses: list[dict[str, Any]]) -> Path:
    lines = [
        "---",
        "schema: cmx.drawing-md-index/1.0",
        f"사건번호: {case.get('case_no', '')}",
        f"사건명: {case.get('title', '')}",
        f"갱신일시: {datetime.now().isoformat(timespec='seconds')}",
        "---",
        "",
        "# 도면 MD 인덱스",
        "",
        "> GPT·Codex와 Claude Cowork는 이 파일을 먼저 읽고 요청과 관련된 도면 MD만 읽는다.",
        "",
        "| 원본 | 상태 | 사실 | 확정 | 검토필요 | 도면 MD | 근거 JSON |",
        "|---|---|---:|---:|---:|---|---|",
    ]
    for row in analyses:
        lines.append(
            f"| {row['source']} | {row['status']} | {row['total']} | {row['confirmed']} | "
            f"{row['review_required']} | [{row['md']}]({row['md']}) | "
            f"[{row['json']}]({row['json']}) |"
        )
    if not analyses:
        lines.append("| 도면 MD 없음 | | 0 | 0 | 0 | | |")
    lines += [
        "",
        "## 토큰 절약 읽기 순서",
        "",
        "1. 요청 공종·공간과 관련된 도면 MD만 고른다.",
        "2. 계산에 쓰는 값은 근거 JSON의 사실 ID로 연결한다.",
        "3. 검토 필요 사실만 원본 도면 페이지·객체에서 다시 확인한다.",
        "",
        "## 현장조사 교차검증",
        "",
        "- 현장조사서·조사도·실측표·사진 번호를 같은 부위 ID로 연결한다.",
        "- 도면과 실측이 다르면 현장실측을 우선하되 충돌값과 채택 이유를 기록한다.",
        "- 진술은 수치 근거로 확정하지 않는다.",
    ]
    path = output_dir / "00_도면MD_인덱스.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def prepare(args: argparse.Namespace) -> int:
    project = _project(args.project)
    output_dir = project / OUTPUT_NAME
    output_dir.mkdir(parents=True, exist_ok=True)
    case = {
        "case_no": args.case_no or "",
        "title": args.title or project.name,
        "mgmt_no": args.mgmt_no or "",
        "folder_path": str(project),
        "project_path": str(project),
    }

    drawings = [Path(value).expanduser().resolve() for value in args.drawing]
    if not drawings:
        drawings = _auto_drawings(project, output_dir)
    missing = [str(path) for path in drawings if not path.is_file()]
    if missing:
        raise FileNotFoundError("도면 파일이 없습니다: " + ", ".join(missing))

    app_dir = _resolve_app_dir(project, args.app_dir)
    sys.path.insert(0, str(app_dir))
    from case_context import attach_case  # pylint: disable=import-outside-toplevel
    from drawing_takeoff_core import analyze, write_dimension_outputs  # pylint: disable=import-outside-toplevel

    analyses: list[dict[str, Any]] = []
    for drawing in drawings:
        source_hash = _sha256(drawing)
        unchanged = _existing_hash(output_dir, drawing) == source_hash
        if args.force or not unchanged:
            result = analyze(
                drawing,
                dimension_only=True,
                vision_providers=args.vision_provider or None,
            )
            attach_case(result, case)
            json_path, md_path = write_dimension_outputs(result, output_dir)
        else:
            json_path = output_dir / f"{drawing.stem}_도면사실.json"
            md_path = output_dir / f"{drawing.stem}_도면정보.md"
        ledger = json.loads(json_path.read_text(encoding="utf-8"))
        summary = ledger.get("review_summary") or {}
        analyses.append({
            "source": _relative(drawing, project),
            "sha256": source_hash,
            "status": ledger.get("status", ""),
            "total": summary.get("total", len(ledger.get("facts") or [])),
            "confirmed": summary.get("confirmed", 0),
            "review_required": summary.get("review_required", 0),
            "json": json_path.name,
            "md": md_path.name,
            "reused": unchanged and not args.force,
        })

    sources = drawings if args.no_scan else _scan_sources(project, output_dir)
    ordered_sources = list(dict.fromkeys([*drawings, *sources]))
    source_manifest = [
        {
            "source_id": f"SRC-{index:03d}",
            "path": _relative(path, project),
            "sha256": _sha256(path),
            "type": path.suffix.lower().lstrip("."),
        }
        for index, path in enumerate(ordered_sources, start=1)
    ]
    index_path = _write_index(output_dir, case, analyses)
    package = {
        "schema": "cmx.appraisal-quantity-project/1.0",
        "case": case,
        "request": args.request,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "source_manifest": source_manifest,
        "drawing_analyses": analyses,
        "cmx_app_dir": str(app_dir),
        "required_wiki": [
            "00_건설감정서 작성 머신.md",
            "00_방법론 인덱스.md",
            "수량산출서 작성법.md",
            "공종별 산출식 패턴 사전.md",
            "판별된 감정유형의 방법론 노트",
            "현장조사 — 현장조사서 양식.md",
            "현장조사 — 시험·계측 프로토콜.md",
        ],
        "next_step": "관련 MD와 현장조사 근거만 읽어 수량산출_핸드오프.json 작성 후 finalize 실행",
    }
    package_path = output_dir / "00_수량산출_프로젝트.json"
    package_path.write_text(json.dumps(package, ensure_ascii=False, indent=2), encoding="utf-8")
    request_path = output_dir / "00_수량산출_요청.md"
    request_path.write_text(
        f"# 수량산출 요청\n\n{args.request.strip()}\n\n"
        f"- 사건 프로젝트: `{project}`\n"
        f"- 도면 MD 인덱스: [{index_path.name}]({index_path.name})\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "project": str(project),
        "output_dir": str(output_dir),
        "drawing_count": len(analyses),
        "source_count": len(source_manifest),
        "index": str(index_path),
        "package": str(package_path),
    }, ensure_ascii=False, indent=2))
    return 0


def _builder_input(data: dict[str, Any]) -> dict[str, Any]:
    groups = []
    for index, question in enumerate(data.get("appraisal_questions") or [], start=1):
        items = []
        for item in question.get("items") or []:
            status = str(item.get("status") or "")
            evidence = ", ".join(item.get("evidence_ids") or [])
            methods = ", ".join(item.get("method_ids") or [])
            decision = str(item.get("decision_id") or "").strip()
            memo = " · ".join(value for value in (
                str(item.get("memo") or "").strip(),
                f"상태={status}",
                f"근거={evidence}" if evidence else "",
                f"방법론={methods}" if methods else "",
                f"사용자결정={decision}" if decision else "",
            ) if value)
            items.append({
                "part": item.get("part", ""),
                "location": item.get("location", ""),
                "name": item.get("name", ""),
                "spec": item.get("spec", ""),
                "unit": item.get("unit", ""),
                "formula_text": item.get("formula_text", ""),
                "formula_excel": item.get("formula_excel", ""),
                "memo": memo,
            })
        groups.append({
            "number": question.get("number") or str(index),
            "name": question.get("original_text") or question.get("interpretation") or "",
            "items": items,
        })
    return {"case": data.get("case") or {}, "groups": groups}


def finalize(args: argparse.Namespace) -> int:
    project = _project(args.project)
    app_dir = _resolve_app_dir(project, args.app_dir)
    output_dir = project / OUTPUT_NAME
    output_dir.mkdir(parents=True, exist_ok=True)
    handoff_path = Path(args.handoff).expanduser().resolve()
    data, errors, warnings, counts = load_and_validate(handoff_path)
    handoff_project = Path(str((data.get("case") or {}).get("project_path") or "")).expanduser().resolve()
    if handoff_project != project:
        errors.append(
            f"핸드오프 사건 프로젝트가 다릅니다: {handoff_project} != {project}"
        )
    report_lines = [
        "# 수량산출 검증보고서",
        "",
        f"- 검증일시: {datetime.now().isoformat(timespec='seconds')}",
        f"- 핸드오프: `{handoff_path}`",
        f"- 계산완료: {counts['computed']}건",
        f"- 검토필요: {counts['review_required']}건",
        f"- 실측필요: {counts['measurement_required']}건",
        f"- 제외: {counts['excluded']}건",
        "",
    ]
    if warnings:
        report_lines += ["## 경고", "", *[f"- {message}" for message in warnings], ""]
    if errors:
        report_lines += ["## 반려", "", *[f"- {message}" for message in errors], ""]
        report = output_dir / "수량산출_검증보고서.md"
        report.write_text("\n".join(report_lines), encoding="utf-8")
        for message in errors:
            print(f"[반려] {message}")
        return 2

    canonical_handoff = output_dir / "수량산출_핸드오프.json"
    if handoff_path != canonical_handoff:
        shutil.copy2(handoff_path, canonical_handoff)
    builder_input = output_dir / "수량산출서_입력.json"
    builder_input.write_text(
        json.dumps(_builder_input(data), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    workbook = output_dir / "수량산출서.xlsx"
    rows, pending = build_workbook(builder_input, workbook)

    validator = app_dir / "06_수량산출_18_산식이중기록검증.py"
    child_env = dict(os.environ)
    child_env["PYTHONUTF8"] = "1"
    proc = subprocess.run(
        [sys.executable, str(validator), str(workbook)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=child_env,
    )
    report_lines += [
        "## Excel 산식 이중기록 검증",
        "",
        "```text",
        (proc.stdout or proc.stderr or "검증 출력 없음").strip(),
        "```",
        "",
    ]
    report = output_dir / "수량산출_검증보고서.md"
    report.write_text("\n".join(report_lines), encoding="utf-8")
    print(json.dumps({
        "workbook": str(workbook),
        "report": str(report),
        "rows": rows,
        "pending": pending,
        "validator_exit_code": proc.returncode,
        "counts": counts,
    }, ensure_ascii=False, indent=2))
    return 0 if proc.returncode == 0 else 2


def build_parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__)
    sub = root.add_subparsers(dest="command", required=True)
    prep = sub.add_parser("prepare", help="앱 백엔드로 도면 MD·근거 JSON 준비")
    prep.add_argument("--project", required=True)
    prep.add_argument("--app-dir", default="")
    prep.add_argument("--request", required=True)
    prep.add_argument("--drawing", action="append", default=[])
    prep.add_argument("--vision-provider", action="append", default=[])
    prep.add_argument("--case-no", default="")
    prep.add_argument("--title", default="")
    prep.add_argument("--mgmt-no", default="")
    prep.add_argument("--no-scan", action="store_true")
    prep.add_argument("--force", action="store_true")
    prep.set_defaults(func=prepare)
    final = sub.add_parser("finalize", help="핸드오프 검증·기존 Excel 생성")
    final.add_argument("--project", required=True)
    final.add_argument("--app-dir", default="")
    final.add_argument("--handoff", required=True)
    final.set_defaults(func=finalize)
    return root


def main() -> int:
    args = build_parser().parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(f"[오류] {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
