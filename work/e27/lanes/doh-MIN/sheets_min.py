"""Lane doh-MIN: read-only sheet probe (R10 schema JSON used only for column NAMES, offsets/types validated vs local EXH)."""
import hashlib, json, sys
from pathlib import Path
REPO = Path('D:/Download/remake')
sys.path.insert(0, str(REPO / 'tools/job_audit'))
from local_excel import read_sheet
ASSETS = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
SCHEMA = Path('D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema')
def table(name, keys, ids=None):
    layout = json.loads((SCHEMA / (name + '.json')).read_bytes())
    hdr = hashlib.sha256((ASSETS / (name + '.exh')).read_bytes()).hexdigest()
    hdr_ok = hdr == layout['header_sha256']
    fields = {f['name']: f for f in layout['fields'] if f['name'] in keys}
    assert fields.keys() == set(keys), (name, set(keys) - fields.keys())
    sheet = read_sheet(ASSETS, name, row_ids=set(ids) if ids is not None else None,
                       source_columns={f['original_index'] for f in fields.values()})
    phys = {c['sourceColumn']: c for c in sheet.columns}; mp = {}
    for k, f in fields.items():
        c = phys[f['original_index']]
        assert (c['offset'], c['type']) == (f['original_offset'], f['original_type_code']), (name, k)
        mp[k] = c['name']
    return {i: {k: d[v] for k, v in mp.items()} for i, d in sheet.rows.items()}, hdr_ok
