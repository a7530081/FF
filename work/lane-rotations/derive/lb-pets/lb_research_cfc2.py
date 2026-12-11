"""Per-ContentType value distribution of every ContentFinderCondition column (Column70 = ContentType, Column61 = ContentMemberType by value pattern).
Looks for a column that separates dungeon/trial/raid/ultimate (gauge expected, T3) from quest battle/deep dungeon/PvP/treasure (no party gauge expected, T3/INF). Writes _lb_cfc_split.json."""
import sys, json, collections
sys.path.insert(0, 'D:/Download/remake/work/lane-rotations/derive/lb-pets')
from _h import sheet
cfc = sheet('ContentFinderCondition').rows
keys = [k for k in next(iter(cfc.values())) if not k.endswith('RawHex')]
CT = 'Column70'
YES = {2, 4, 5, 28}         # dungeons, trials, raids, ultimates (gauge expected)
NO = {6, 7, 9, 21}           # PvP, quest battles, treasure hunt, deep dungeon
by = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
for r in cfc.values():
    if not r['Column0']: continue
    for k in keys:
        v = r[k]
        if isinstance(v, str): continue
        by[k][r[CT]][v] += 1
res = {}
for k in keys:
    if k not in by: continue
    yes = collections.Counter(); no = collections.Counter()
    for t, c in by[k].items():
        (yes if t in YES else no if t in NO else collections.Counter()).update(c)
    if not yes or not no: continue
    ys, ns = set(yes), set(no)
    sep = not (ys & ns)
    # majority split
    ymaj = yes.most_common(1)[0]; nmaj = no.most_common(1)[0]
    res[k] = dict(yes=dict(yes.most_common(6)), no=dict(no.most_common(6)), disjoint=sep, yesMajor=ymaj, noMajor=nmaj)
for k, v in res.items():
    if v['disjoint'] or (v['yesMajor'][0] != v['noMajor'][0] and len(v['yes']) <= 3):
        print(k, v)
json.dump({k: {kk: (dict(vv) if isinstance(vv, collections.Counter) else vv) for kk, vv in v.items()} for k, v in res.items()}, open('D:/Download/remake/work/lane-rotations/derive/lb-pets/_lb_cfc_split.json', 'w', encoding='utf-8'), default=str)
# per content type detail for bool columns
print('---- bool columns by ContentType (True count / total)')
for k in keys:
    if k not in by: continue
    vals = set(v for c in by[k].values() for v in c)
    if vals <= {True, False}:
        line = {t: f"{c[True]}/{sum(c.values())}" for t, c in sorted(by[k].items())}
        print(k, line)
