# -*- coding: utf-8 -*-
"""cmx.quantity-v2-project/1.0 저장파일을 v2 앱 DB(_quantity_v2.sqlite)에 주입한다.

- 같은 이름+사건번호 프로젝트가 있으면 덮어쓰기, 없으면 신규.
- 주입 전 DB 백업(_backup_claude_<ts>/)을 만든다.
- 클라우드 마운트(sqlite commit이 disk I/O error 나는 환경)에서는 --local-dance:
  /tmp 복사 → 주입 → 되돌리기 → sha256 재검증 → 핫저널 truncate.
- 앱 실행 중에는 사용 금지: 앱의 [JSON 가져오기] 버튼을 쓸 것.

사용:
  python inject_project.py <저장파일.json> --app-dir <06_건설감정전용>
      [--local-dance] [--set-last] [--json-only]
"""
from __future__ import annotations
import argparse, hashlib, shutil, sqlite3, sys, tempfile, time
from datetime import datetime
from pathlib import Path


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()


def inject(con: sqlite3.Connection, data: dict, set_last: bool):
    from quantity_v2_project_io import import_project, find_project_by_name
    proj = data.get('project') or {}
    existing = find_project_by_name(con, proj.get('name') or '', proj.get('case_no') or '')
    pid = import_project(con, data, replace_project_id=existing)
    if set_last:
        con.execute('INSERT OR REPLACE INTO meta (k,v) VALUES (?,?)', ('last_project_id', pid))
        con.commit()
    return pid, bool(existing)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('savefile')
    ap.add_argument('--app-dir', required=True)
    ap.add_argument('--local-dance', action='store_true',
                    help='클라우드 마운트용: /tmp 복사 후 주입·되돌리기')
    ap.add_argument('--set-last', action='store_true', help='앱 시작 시 이 프로젝트 자동 열기')
    ap.add_argument('--json-only', action='store_true', help='검증만 하고 DB는 건드리지 않음')
    a = ap.parse_args()
    app_dir = Path(a.app_dir).resolve()
    sys.path.insert(0, str(app_dir))
    from quantity_v2_project_io import load_json, SCHEMA

    data = load_json(a.savefile)
    if data.get('schema') != SCHEMA:
        print(f'스키마 불일치: {data.get("schema")} (요구 {SCHEMA})'); return 2
    n_g = len(data.get('groups') or [])
    n_i = sum(len(g.get('items') or []) for g in data.get('groups') or [])
    print(f'저장파일 OK: 그룹 {n_g} · 항목 {n_i} · 프리셋 {len(data.get("diagram_presets") or [])}')
    if a.json_only:
        return 0

    db = app_dir / '_quantity_v2.sqlite'
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    bdir = app_dir / f'_backup_claude_{ts}'
    bdir.mkdir(exist_ok=True)
    shutil.copy2(db, bdir / '_quantity_v2.sqlite.bak')
    print(f'백업: {bdir.name}')

    if a.local_dance:
        tmp = Path(tempfile.gettempdir()) / f'qv2_{ts}.sqlite'
        shutil.copy2(db, tmp)
        con = sqlite3.connect(str(tmp)); con.row_factory = sqlite3.Row
        assert con.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
        pid, replaced = inject(con, data, a.set_last)
        con.close()
        for attempt in range(3):
            shutil.copy2(tmp, db); time.sleep(3)
            if sha256(db) == sha256(tmp):
                break
            print(f'해시 불일치 — 재시도 {attempt+1}')
        else:
            print('DB 되돌리기 실패 — 백업으로 복구하세요'); return 3
        j = db.with_name(db.name + '-journal')
        if j.exists() and j.stat().st_size:
            j.write_bytes(b'')  # 핫저널 무해화
    else:
        con = sqlite3.connect(str(db)); con.row_factory = sqlite3.Row
        pid, replaced = inject(con, data, a.set_last)
        con.close()
    print(f'주입 완료({"덮어쓰기" if replaced else "신규"}): {pid}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
