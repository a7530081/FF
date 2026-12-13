"""E27 c5-sys-glamour: build data/original-client/e27-sys-glamour/glamour-items.json from the read-only TC Item sheet.

Run (project venv, -I -B -X utf8):  TC_EXD=<.../素材提取/named_tables/exd> python e27_glamour_build.py [--check]
TC_EXD is required (no default path). REPO_ROOT defaults to the repository that contains this file.
Only equipment rows that data/original-client/items/items.json already carries are written (the ids the rules know).
Columns are taken by EXH SOURCE column (asserted against tools/territory/npcs/schemas_expanded/Item.yml names):
  src 17 EquipSlotCategory, src 28 DyeCount, src 35 ItemGlamour, src 90 IsGlamorous.
Column NAMES are the schema's (INFERRED); the VALUES are the sheet's (MEASURED). --check rebuilds in memory and compares.
"""
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get('REPO_ROOT') or HERE.parent.parent)
OUT = Path(os.environ.get('GLAMOUR_OUT') or REPO / 'data/original-client/e27-sys-glamour/glamour-items.json')
NEED = {'EquipSlotCategory': 17, 'DyeCount': 28, 'ItemGlamour': 35, 'IsGlamorous': 90, 'Name': 9}
CONST = (21800, 7621, 7671)      # 幻象棱晶 / 驅幻晶 / 純淨棱晶 (names re-read from the sheet below)


def build():
    tc = os.environ.get('TC_EXD')
    if not tc:
        raise SystemExit('TC_EXD must name the TC named_tables/exd folder (read-only)')
    sys.path.insert(0, str(REPO / 'tools/job_audit'))
    from local_excel import read_sheet   # noqa: E402
    schema = REPO / 'tools/territory/npcs/schemas_expanded'
    sheet = read_sheet(Path(tc), 'Item', schema)
    cols = {c['name']: c['sourceColumn'] for c in sheet.columns}
    for name, src in NEED.items():
        if cols.get(name) != src:
            raise SystemExit('Item column %s is source %s, expected %s' % (name, cols.get(name), src))
    known = json.loads((REPO / 'data/original-client/items/items.json').read_text('utf-8'))
    ids = sorted(r['id'] for r in known['rows'] if r.get('slots'))
    dye1, dye2, not_glam, prism_other = [], [], [], {}
    for i in ids:
        v = sheet.rows.get(i)
        if v is None or not v['EquipSlotCategory']:
            continue
        if v['DyeCount'] == 1:
            dye1.append(i)
        elif v['DyeCount'] == 2:
            dye2.append(i)
        elif v['DyeCount'] not in (0,):
            raise SystemExit('unexpected DyeCount %r on %d' % (v['DyeCount'], i))
        if not v['IsGlamorous']:
            not_glam.append(i)
        if v['ItemGlamour'] != 21800:
            prism_other[str(i)] = v['ItemGlamour']
    consts = {str(i): sheet.rows[i]['Name'] for i in CONST}
    return {
        'schema': 'e27-sys-glamour/glamour-items/1',
        'label': 'TC sheet values (MEASURED); column names INFERRED from the EXDSchema file; NOT verified in the client',
        'source': {'sheet': 'Item', 'exh': sheet.sources[0]['sha256'], 'columns': NEED,
                   'rowsFrom': 'equipment ids of data/original-client/items/items.json',
                   'itemsJsonSha256LF': hashlib.sha256((REPO / 'data/original-client/items/items.json').read_bytes().replace(b'\r\n', b'\n')).hexdigest()},
        'constants': {'prism': 21800, 'dispel': 7621, 'names': consts},
        'equipmentRows': len(ids),
        'defaults': {'dyeCount': 0, 'isGlamorous': True, 'itemGlamour': 21800},
        'dyeCount1': dye1, 'dyeCount2': dye2, 'notGlamorous': not_glam, 'itemGlamourOther': prism_other,
        'stainTable': 'see work/e27/lanes/open-dye (dye-table.json: Stain 129 rows + StainTransient dye items); not duplicated here',
    }


def dump(doc):
    return json.dumps(doc, ensure_ascii=False, separators=(',', ':'), sort_keys=True) + '\n'


if __name__ == '__main__':
    doc = build()
    if '--check' in sys.argv:
        same = OUT.exists() and OUT.read_text('utf-8') == dump(doc)
        print('e27_glamour_build --check', 'OK' if same else 'DIFFERS')
        sys.exit(0 if same else 1)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(dump(doc), 'utf-8', newline='\n')
    print('wrote', OUT, len(doc['dyeCount1']), len(doc['dyeCount2']), len(doc['notGlamorous']), len(doc['itemGlamourOther']))
