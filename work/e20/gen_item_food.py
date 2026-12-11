"""E20: ItemFood rows (read-only TC sheet, no schema: the 19 columns are read in raw column order, see docs E20).
Raw columns (verified on row 173 = item 4650 tooltip in the owner photo 2026-12-08: crit +8% cap 2 / VIT +1 / DH +1 / EXP +3%):
0-2 Max, 3-5 MaxHQ, 6 EXPBonusPercent, 7-9 BaseParam, 10-12 Value, 13-15 ValueHQ, 16-18 IsRelative.
Writes data/original-client/items/item-food.json."""
import json, sys
from pathlib import Path
ROOT = Path('D:/Download/remake')
sys.path.insert(0, str(ROOT / 'tools' / 'job_audit'))
from local_excel import read_sheet
EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
sh = read_sheet(EXD, 'ItemFood', None)
out = {}
for rid, r in sh.rows.items():
    c = [r.get(f'Column{i}') for i in range(19)]
    params = [dict(baseParam=int(c[7 + i] or 0), value=int(c[10 + i] or 0), valueHq=int(c[13 + i] or 0), max=int(c[i] or 0), maxHq=int(c[3 + i] or 0),
                   relative=bool(c[16 + i])) for i in range(3) if c[7 + i]]
    if params or c[6]:
        out[str(rid)] = dict(expBonusPercent=int(c[6] or 0), params=params)
assert out['173']['expBonusPercent'] == 3 and out['173']['params'][0] == dict(baseParam=27, value=8, valueHq=10, max=2, maxHq=3, relative=True)
doc = dict(schema='original-client-item-food/1', source='TC ItemFood sheet (local named_tables/exd), raw column order', sources=sh.sources, rows=out)
p = ROOT / 'data' / 'original-client' / 'items' / 'item-food.json'
p.write_text(json.dumps(doc, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
print('rows', len(out), 'written', p)
