"""E10: find dense monster areas for the fixed live scenario (engineering; reads data/original-client/spawns only)."""
import json, math, glob, os, sys
R = float(sys.argv[1]) if len(sys.argv) > 1 else 60
res = []
for f in glob.glob('data/original-client/spawns/[0-9]*.json'):
    d = json.load(open(f, encoding='utf-8')); t = d['territory']['territoryType']
    pts = [(p['position'], p['level'], p['instanceId'], g['bnpcName']['tcName']['value'], p.get('aggroRaw', {}).get('activeType'))
           for g in d['ambient'] for p in g['points']]
    for (pos, lv, iid, name, act) in pts:
        near = [q for q in pts if math.hypot(q[0][0]-pos[0], q[0][2]-pos[2]) <= R and abs(q[0][1]-pos[1]) <= 6 and lv - 1 <= q[1] <= lv + 3]
        res.append((len(near), t, lv, iid, name, pos))
res.sort(reverse=True)
seen = set()
for n, t, lv, iid, name, pos in res:
    if (t, lv) in seen: continue
    seen.add((t, lv)); print(n, t, 'Lv', lv, iid, name, [round(x) for x in pos])
    if len(seen) > 25: break
