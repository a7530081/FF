# Local TC Quest listener statistics (read-only): listener class x event-type column x condition type.
# usage: python -I -B eobj-area_listeners.py <quests dir>
import sys, json, glob, os, collections
def walk(o):
    if isinstance(o, dict):
        if 'listenerParamsRaw' in o: yield o
        for v in o.values(): yield from walk(v)
    elif isinstance(o, list):
        for v in o: yield from walk(v)
def cls(l):
    if l == 5000000: return 'range5000000'
    if 5000000 < l < 6000000: return '5M+'
    if 1000000 <= l < 2000000: return 'ENpc'
    if 2000000 <= l < 3000000: return 'EObj'
    if l == 0: return 'zero'
    if l < 100000: return 'BNpcBase?'
    return 'other'
c = collections.Counter(); ex = {}; seen = set(); nq = 0; rng = []
for f in sorted(glob.glob(os.path.join(sys.argv[1], '*.json'))):
    if not (os.path.basename(f).startswith('class-') or os.path.basename(f) == 'msq-arr.json'): continue
    for q in walk(json.load(open(f, encoding='utf-8'))):
        qid = q.get('questId') or q.get('id')
        if qid in seen: continue
        seen.add(qid); nq += 1
        for r in q['listenerParamsRaw']:
            k = (cls(r['listener']), r.get('questUInt8A'), r.get('conditionType'))
            c[k] += 1; ex.setdefault(k, (qid, r))
            if r['listener'] >= 5000000: rng.append((qid, r))
print('quests', nq)
for k, n in sorted(c.items(), key=lambda x: (x[0][0], -x[1])): print(n, k, 'e.g.', ex[k][0], json.dumps(ex[k][1]))
print('range listeners', len(rng), 'quests', len({q for q, _ in rng}))
if len(sys.argv) > 2:
    for q, r in rng:
        if str(q) in sys.argv[2:]: print(q, json.dumps(r))
