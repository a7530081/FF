"""Dump content sheets to look for a per-content limit-break column (read-only). Writes _lb_content.json."""
import sys, json
sys.path.insert(0, 'D:/Download/remake/work/lane-rotations/derive/lb-pets')
from _h import sheet
def cols(r): return [k for k in r if not k.endswith('RawHex')]
out = {}
for n in ('ContentMemberType', 'ContentType', 'InstanceContentType'):
    s = sheet(n).rows
    out[n] = {i: {k: r[k] for k in cols(r)} for i, r in s.items()}
    print('====', n, len(s))
    for i, r in list(s.items())[:60]:
        print(i, [r[k] for k in cols(r)])
cfc = sheet('ContentFinderCondition').rows
print('CFC rows', len(cfc), 'cols', len(cols(next(iter(cfc.values())))))
k0 = cols(next(iter(cfc.values())))
print(k0)
json.dump(out, open('D:/Download/remake/work/lane-rotations/derive/lb-pets/_lb_content.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0, default=str)
