# -*- coding: utf-8 -*-
"""주입된 v2 프로젝트 검증 — 산식 재계산 전건 + 라운드트립 동일성.

앱 모듈(06_수량산출_v2.py)의 formula_clean/formula_evaluate/recompute_all을
소스에서 추출 실행하므로 tkinter 없는 환경에서도 동작한다.

사용: python verify_project.py <사건번호> --app-dir <06_건설감정전용> [--db <sqlite>]
"""
from __future__ import annotations
import argparse, json, re, sqlite3, sys
from pathlib import Path


def load_formula_funcs(app_dir: Path):
    src = (app_dir / '06_수량산출_v2.py').read_text(encoding='utf-8')
    start = src.rindex('\n', 0, src.index('KOR_OPS')) + 1
    end = src.rindex('\n', 0, src.index('양식 정의'))
    seg = src[start:end]
    cut = seg.rindex('\ndef recompute_all')
    nxt = seg.find('\n# ', cut)
    if nxt > 0:
        seg = seg[:nxt]
    ns = {'re': re}
    exec(seg, ns)
    return ns['formula_clean'], ns['formula_evaluate'], ns['recompute_all']


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('case_no')
    ap.add_argument('--app-dir', required=True)
    ap.add_argument('--db', default=None)
    a = ap.parse_args()
    app_dir = Path(a.app_dir).resolve()
    sys.path.insert(0, str(app_dir))
    from quantity_v2_project_io import export_project, import_project

    db = Path(a.db) if a.db else app_dir / '_quantity_v2.sqlite'
    fc, fe, rc = load_formula_funcs(app_dir)
    con = sqlite3.connect(str(db)); con.row_factory = sqlite3.Row
    ok = con.execute('PRAGMA integrity_check').fetchone()[0]
    print('integrity:', ok)
    row = con.execute('SELECT id,name FROM projects WHERE case_no=?', (a.case_no,)).fetchone()
    if not row:
        print('프로젝트 없음:', a.case_no); return 2
    pid = row['id']
    items = [dict(r) for r in con.execute(
        'SELECT id,name,formula_raw FROM items WHERE project_id=?', (pid,))]
    qty_by, _, _ = rc(items)
    with_f = [i for i in items if i['formula_raw']]
    bad = [i for i in with_f if qty_by.get(i['id']) is None]
    print(f'항목 {len(items)} · 산식행 {len(with_f)} · 계산실패 {len(bad)}')
    for i in bad[:10]:
        print('  FAIL', i['name'], '|', repr(i['formula_raw']))
    d1 = export_project(con, pid)
    pid2 = import_project(con, d1)
    d2 = export_project(con, pid2)
    key = lambda d: json.dumps({'p': d['project'], 'g': d['groups'],
                                'pr': d['diagram_presets'], 'r': d['drawing_refs']},
                               ensure_ascii=False, sort_keys=True)
    same = key(d1) == key(d2)
    for t in ('items', 'groups', 'diagram_presets'):
        con.execute(f'DELETE FROM {t} WHERE project_id=?', (pid2,))
    con.execute('DELETE FROM projects WHERE id=?', (pid2,))
    con.execute('DELETE FROM meta WHERE k=?', (f'drawing_refs::{pid2}',))
    con.commit(); con.close()
    print('라운드트립 동일성:', same)
    if bad or ok != 'ok' or not same:
        print('검증 실패 — 납품 금지'); return 1
    print('검증 통과')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
