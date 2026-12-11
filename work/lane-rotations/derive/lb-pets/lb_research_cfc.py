"""Profile ContentFinderCondition columns per ContentType to look for a limit-break candidate column (read-only).
ContentType column located by value match to ContentType names. Writes _lb_cfc_profile.json."""
import sys, json, collections
sys.path.insert(0, 'D:/Download/remake/work/lane-rotations/derive/lb-pets')
from _h import sheet
cfc = sheet('ContentFinderCondition').rows
ct = sheet('ContentType').rows
cmt = sheet('ContentMemberType').rows
keys = [k for k in next(iter(cfc.values())) if not k.endswith('RawHex')]
# name column = first str column
namek = next(k for k in keys if isinstance(next(iter(cfc.values()))[k], str))
# find ContentType column: integer col whose values are all < 40 and where rows named like dungeons map to 2
def find_col(pred):
    return [k for k in keys if all(pred(r[k]) for r in cfc.values())]
print('name col', namek)
samples = {}
for i, r in cfc.items():
    n = r[namek]
    if n: samples[i] = n
# print a few names to anchor
for i in list(samples)[:40]: print(i, samples[i])
# candidate ContentType column: values in ContentType ids and value 2 for row with known dungeon name
cands = []
for k in keys:
    vals = [r[k] for r in cfc.values()]
    if all(isinstance(v, int) and 0 <= v < 40 for v in vals) and len(set(vals)) > 8:
        cands.append(k)
print('ContentType candidates', cands)
prof = {}
for k in cands:
    c = collections.Counter(r[k] for r in cfc.values())
    prof[k] = dict(c.most_common())
print(json.dumps(prof, ensure_ascii=False)[:2000])
json.dump(dict(namek=namek, cands=cands, prof=prof), open('D:/Download/remake/work/lane-rotations/derive/lb-pets/_lb_cfc_profile.json', 'w', encoding='utf-8'), ensure_ascii=False)
