# Read-only: dump raw Status rows (physical column order) and their StatusLoopVFX / VFX rows from the local TC sheets.
# usage: python -I -B status_rows.py <status ids comma-separated>  -> prints JSON lines (UTF-8) to stdout
import json, sys
from pathlib import Path
ROOT = Path('D:/Download/remake')
sys.path.insert(0, str(ROOT / 'tools' / 'job_audit'))
from local_excel import read_sheet, decode_text  # noqa: E402
EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')


def clean(v):
    if isinstance(v, (bytes, bytearray)):
        return decode_text(bytes(v))
    return v


def main():
    ids = {int(x) for x in sys.argv[1].split(',')}
    st = read_sheet(EXD, 'Status', row_ids=ids)
    out = {'status_columns': [(c.get('index'), c.get('type'), c.get('offset'), c.get('name')) for c in st.columns]}
    loops = set()
    for rid in sorted(ids):
        row = st.rows.get(rid)
        if row is None:
            continue
        r = {k: clean(v) for k, v in row.items()}
        out[f'Status {rid}'] = r
    loop = read_sheet(EXD, 'StatusLoopVFX')
    out['loop_columns'] = [(c.get('index'), c.get('type'), c.get('offset'), c.get('name')) for c in loop.columns]
    vfx = read_sheet(EXD, 'VFX')
    out['_loop'] = loop
    out['_vfx'] = vfx
    sys.stdout.reconfigure(encoding='utf-8')
    for k, v in out.items():
        if k.startswith('_'):
            continue
        print(k, json.dumps(v, ensure_ascii=False, default=str)[:3000])
    want = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else []
    for lid in want:
        print('StatusLoopVFX', lid, json.dumps({k: clean(v) for k, v in loop.rows.get(lid, {}).items()}, ensure_ascii=False, default=str))
    for vid in [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else []:
        print('VFX', vid, json.dumps({k: clean(v) for k, v in vfx.rows.get(vid, {}).items()}, ensure_ascii=False, default=str))


if __name__ == '__main__':
    main()
