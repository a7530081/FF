# same join as monsters_bind.py but ONLY with project data: data/original-client/spawns/*.json every section's points[].instanceId
import json, glob, os, collections
inst = collections.defaultdict(list)
for f in glob.glob('data/original-client/spawns/*.json'):
    t = os.path.basename(f)[:-5]
    if not t.isdigit(): continue
    d = json.load(open(f, encoding='utf-8'))
    def walk(sec, groups):
        for g in groups:
            if not isinstance(g, dict) or 'points' not in g: continue
            b = g['bnpcBase']['value'] if isinstance(g.get('bnpcBase'), dict) else g.get('bnpcBase')
            n = g.get('bnpcName', {}).get('id'); n = n['value'] if isinstance(n, dict) else n
            for p in g['points']:
                if isinstance(p, dict) and p.get('instanceId'): inst[p['instanceId']].append((int(t), sec, g.get('groupKey'), b, n, p.get('level')))
    for sec, v in d.items():
        if isinstance(v, list): walk(sec, v)
        elif isinstance(v, dict):
            for k2, v2 in v.items():
                if isinstance(v2, list): walk(sec + '.' + k2, v2)
print('local instance ids', len(inst), collections.Counter(x[1] for v in inst.values() for x in v).most_common(12))
ke = json.load(open('work/e25d/out/kill-evidence.json', encoding='utf-8'))
c = collections.Counter(); quests = collections.defaultdict(set)
for r in ke['rows']:
    h = inst.get(r.get('layoutLevelRow'))
    d = r['decision']
    if not h: c[d + '|no-hit'] += 1; quests[d + '|no-hit'].add(r['questId']); continue
    t, sec, gk, b, n, lv = h[0]
    if d in ('bind', 'bind-sole'):
        c[d + ('|agree' if (b == r['bnpcBaseId'] and n == r['bnpcNameId']) else '|DISAGREE')] += 1
    else:
        ok = b == r['bnpcBaseId'] and str(n) in (r.get('pairs') or {})
        k = d + ('|resolved' if ok else '|base-mismatch'); c[k] += 1; quests[k].add(r['questId'])
        if not ok: print('mismatch', r['questId'], r['seq'], r['bnpcBaseId'], h)
        if t not in r['territories']: print('territory differs', r['questId'], t, r['territories'])
for k, v in sorted(c.items()): print(v, k, len(quests.get(k, [])) or '')
print('resolved quests', sorted(quests['candidate|resolved']))
print('unresolved quests', sorted(quests['candidate|no-hit'] | quests['none|no-hit'] | quests['candidate|base-mismatch']))
