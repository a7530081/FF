"""Read-only TC sheet access for the e27 doh-ARM lane (hash + offset/type verified against the R10 layout, as Codex extract.py does)."""
import hashlib
import os
import json
import sys
from pathlib import Path

ROOT = Path(os.environ.get('E27_ARM_ROOT') or Path(__file__).resolve().parents[2])
INSTALL = Path(os.environ.get('E27_TC') or ROOT.resolve().parent / 'FINAL FANTASY XIV TC')
EXD = INSTALL / '素材提取/named_tables/exd'
SCHEMA = INSTALL / 'FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema'
sys.path.insert(0, str(ROOT / 'tools' / 'job_audit'))
from local_excel import read_sheet  # noqa: E402


def table(name, keys, ids=None):
    """{row: {key: value}}; ids=None reads every row. Raises if the EXH hash or a column offset/type differs from the layout."""
    layout = json.loads((SCHEMA / (name + '.json')).read_bytes())
    if hashlib.sha256((EXD / (name + '.exh')).read_bytes()).hexdigest() != layout['header_sha256']:
        raise ValueError('EXH differs: ' + name)
    fields = {f['name']: f for f in layout['fields'] if f['name'] in keys}
    if fields.keys() != set(keys):
        raise ValueError((name, set(keys) - fields.keys()))
    sheet = read_sheet(EXD, name, row_ids=None if ids is None else set(ids),
                       source_columns={f['original_index'] for f in fields.values()})
    phys = {c['sourceColumn']: c for c in sheet.columns}
    mp = {}
    for k, f in fields.items():
        c = phys[f['original_index']]
        if (c['offset'], c['type']) != (f['original_offset'], f['original_type_code']):
            raise ValueError((name, k))
        mp[k] = c['name']
    if ids is not None and sheet.rows.keys() != set(ids):
        raise ValueError('missing row: %s %s' % (name, sorted(set(ids) - sheet.rows.keys())))
    return {i: {k: d[v] for k, v in mp.items()} for i, d in sheet.rows.items()}
