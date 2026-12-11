"""E20: Status sheet flags the server needs (read-only TC sheet; EXDSchema Status.yml field order copied to work/e20/schemas).
Writes data/original-client/status-flags.json: per status row {name, category, canStatusOff, canDispel, isPermanent, maxStacks}.
Validation printed: Sprint 50, food 48, Weakness / Brink of Death rows by name."""
import json, sys, hashlib
from pathlib import Path
ROOT = Path('D:/Download/remake')
sys.path.insert(0, str(ROOT / 'tools' / 'job_audit'))
from local_excel import read_sheet, decode_text
EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
sh = read_sheet(EXD, 'Status', ROOT / 'work' / 'e20' / 'schemas')
def txt(v):
    return decode_text(v) if isinstance(v, (bytes, bytearray)) else (v if isinstance(v, str) else '')
out = {}
for rid, r in sh.rows.items():
    name = txt(r.get('Name'))
    if not name and not r.get('CanStatusOff'):
        continue
    out[rid] = dict(name=name, category=int(r.get('StatusCategory') or 0), canStatusOff=bool(r.get('CanStatusOff')),
                    canDispel=bool(r.get('CanDispel')), isPermanent=bool(r.get('IsPermanent')), maxStacks=int(r.get('MaxStacks') or 0),
                    paramModifier=int(r.get('ParamModifier') or 0))
for k in (50, 48, 43, 44, 49):
    print(k, out.get(k))
for k, v in out.items():
    if v['name'] in ('衰弱', '瀕死', '衰弱〔強〕'):
        print('by name', k, v)
doc = dict(schema='original-client-status-flags/1', source='TC Status sheet (local named_tables/exd), field names EXDSchema Status.yml order',
           sources=sh.sources, rows={str(k): v for k, v in sorted(out.items())})
p = ROOT / 'data' / 'original-client' / 'status-flags.json'
p.write_text(json.dumps(doc, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
print('rows', len(out), 'canStatusOff', sum(v['canStatusOff'] for v in out.values()), 'written', p)
