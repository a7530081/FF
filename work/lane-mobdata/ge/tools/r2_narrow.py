"""Narrow ambiguous GE action names using Garland per-id docs (cast/range/size) vs GE stats. Output merged into action-id-map.json. args: action-id-map.json docdir"""
import sys, json, re, os
sys.stdout.reconfigure(encoding='utf-8')
mp = json.load(open(sys.argv[1], encoding='utf-8')); docdir = sys.argv[2]
def ge_stats(s):
    c = re.search(r'C=([\d.]+)s', s); r = re.search(r'R=(\d+)y', s); z = re.search(r'\](\d+)y\s*$', s.strip())
    return (float(c.group(1)) if c else None, int(r.group(1)) if r else None, int(z.group(1)) if z else None)
nar = 0; tried = 0
for nm, v in mp['actions'].items():
    if v['status'] != 'ambiguous' or v['garlandIdsWithLocalTcRow'] > 12: continue
    docs = []
    for c in v['localCandidates']:
        fp = os.path.join(docdir, '%d.json' % c['id'])
        try: d = json.load(open(fp, encoding='utf-8'))['action']
        except Exception: d = None
        docs.append((c, d))
        c['garlandDoc'] = {k: d.get(k) for k in ('patch', 'category', 'range', 'cast', 'recast', 'size')} if d else None
    tried += 1
    statsets = [ge_stats(s) for s in v['geStats']]
    hits = []
    for c, d in docs:
        if not d: continue
        for (gc, gr, gz) in statsets:
            ok_c = (gc is None and d['cast'] in (0, None)) or (gc is not None and abs((d['cast'] or 0) / 1000 - gc) < 0.01)
            ok_z = gz is None or gz == d.get('size') or gz == 0
            ok_r = gr is None or gr == d.get('range')
            if ok_c and ok_z and ok_r: hits.append(c['id']); break
    v['statMatchIds'] = hits
    if len(hits) == 1:
        v['status'] = 'narrowed-unique-statmatch'; v['actionId'] = hits[0]; v['tcName'] = next(c['tcName'] for c, d in docs if c['id'] == hits[0])
        v['caution'] = 'chosen only because cast/range/size of this Garland row equals the GE row; GE and Garland patches may differ - treat as candidate, not verified'
        nar += 1
import collections
cnt = collections.Counter(v['status'] for v in mp['actions'].values())
mp['counts'] = dict(cnt)
json.dump(mp, open(sys.argv[1], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(tried, nar, dict(cnt))
