"""Map GE enemy action names -> Garland action ids (browse index) -> local Action sheet existence. args: mob-actions.json browse.json out.json"""
import sys, json, collections, re
sys.path.insert(0, 'D:/Download/remake/tools/job_audit')
sys.stdout.reconfigure(encoding='utf-8')
from pathlib import Path
import local_excel as L
ma = json.load(open(sys.argv[1], encoding='utf-8'))['byBNpcNameId']
br = json.load(open(sys.argv[2], encoding='utf-8'))['browse']
R = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
sheet = L.read_sheet(R, 'Action', None)
local = {i: r.get('Column0') for i, r in sheet.rows.items() if r.get('Column0')}
by_name = collections.defaultdict(list)
for x in br:
    if x.get('n'): by_name[x['n'].lower()].append(x)
# GE action rows grouped by name
names = collections.OrderedDict()
for k, v in ma.items():
    recs = v if isinstance(v, list) else [v]
    for rec in recs:
        for a in (rec.get('actions') or []):
            nm = a['name']
            names.setdefault(nm, {'monsters': set(), 'descs': set(), 'stats': set()})
            names[nm]['monsters'].add(rec['enName']); names[nm]['descs'].add(a.get('desc', '')); names[nm]['stats'].add(a.get('stats', ''))
out = {}
cnt = collections.Counter()
for nm, info in names.items():
    cands = by_name.get(nm.lower(), [])
    loc = [c for c in cands if c['i'] in local]
    ent = {'geName': nm, 'monsters': sorted(info['monsters'])[:12], 'monsterCount': len(info['monsters']), 'geDescs': sorted(info['descs'])[:3], 'geStats': sorted(info['stats'])[:4],
           'garlandIdCount': len(cands), 'garlandIdsWithLocalTcRow': len(loc)}
    # player-style rows (job-bound) vs enemy-style (no job) among local candidates
    ent['localCandidates'] = [{'id': c['i'], 'tcName': local[c['i']], 'garlandJob': c.get('j'), 'garlandLevel': c.get('l'), 'garlandType': c.get('t'), 'garlandIconCat': c.get('c')} for c in loc[:20]]
    if not cands:
        ent['status'] = 'unmapped-no-garland-name'; cnt['no-garland-name'] += 1
    elif not loc:
        ent['status'] = 'unmapped-no-local-row'; cnt['no-local-row'] += 1
    elif len(loc) == 1:
        ent['status'] = 'mapped-unique'; ent['actionId'] = loc[0]['i']; ent['tcName'] = local[loc[0]['i']]; cnt['mapped-unique'] += 1
        if loc[0].get('j') is not None or (loc[0].get('l') or 0) > 0:
            ent['caution'] = 'only candidate is a job/level-bound (player) action row; enemy version may be a different row'; cnt['mapped-unique-playerlike'] += 1
    else:
        tcs = {local[c['i']] for c in loc}
        ent['status'] = 'ambiguous'; ent['distinctTcNames'] = len(tcs); cnt['ambiguous'] += 1
        if len(tcs) > 1: cnt['ambiguous-different-tcnames'] += 1
    out[nm] = ent
json.dump({'schema': 'lane-mobdata/ge/action-id-map/1', 'sources': ['Garland Tools browse index https://www.garlandtools.org/db/doc/browse/en/2/action.json (51733 ids with English names, includes enemy actions, icon 405)', 'local TC Action sheet (46501 named rows)', 'GE action rows from ge/mob-actions.json'],
           'rule': 'mapped-unique = exactly one Garland id with that English name has a non-empty TC Action row. Anything else stays unmapped/ambiguous; no guessing.', 'counts': cnt, 'actions': out},
          open(sys.argv[3], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(names), dict(cnt))
