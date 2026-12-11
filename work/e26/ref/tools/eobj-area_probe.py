# Read-only probe for the 'eobj-area' topic. Reads reference .gz/.sqlite data and the local TC eobj.exh.
# usage: python -I -B eobj-area_probe.py <mode> <path> [args...]
import sys, gzip, json, struct, collections, sqlite3

def jl(path):
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)

def exh(path):
    b = open(path, 'rb').read()
    assert b[:4] == b'EXHF'
    ncol = struct.unpack_from('>H', b, 8)[0]
    cols = [struct.unpack_from('>HH', b, 0x20 + 4 * i) for i in range(ncol)]
    print('columns', ncol)
    for i, (t, o) in enumerate(cols):
        print('orig', i, 'type', t, 'off', o)
    order = sorted(range(ncol), key=lambda i: (cols[i][1], cols[i][0]))
    print('sorted index -> orig', {s: o for s, o in enumerate(order)})

def keys(path, n=2):
    for i, r in enumerate(jl(path)):
        if i >= n: break
        print(json.dumps(r, ensure_ascii=False)[:3000])

def gates(path, quests):
    kinds = collections.Counter(); per = collections.defaultdict(list)
    for r in jl(path):
        kinds[r.get('kind')] += 1
        if str(r.get('quest_id')) in quests:
            per[r['quest_id']].append(r)
    print(dict(kinds))
    for q, rs in per.items():
        for r in rs:
            print(q, json.dumps(r, ensure_ascii=False)[:900])

def grepjl(path, needle, n=8, width=1500):
    c = 0
    for r in jl(path):
        s = json.dumps(r, ensure_ascii=False)
        if needle in s:
            c += 1
            if c <= n: print(s[:width])
    print('matches', c)

def quest(path, qid, width=6000):
    for r in jl(path):
        if str(r.get('quest_id')) == qid:
            print(json.dumps(r, ensure_ascii=False)[:width])

def interaction_types(path):
    c = collections.Counter(); ex = {}
    def walk(o, q):
        if isinstance(o, dict):
            t = o.get('InteractionType') or o.get('interaction_type')
            if t:
                c[t] += 1; ex.setdefault(t, (q, {k: v for k, v in o.items() if not isinstance(v, (dict, list))}))
            for v in o.values(): walk(v, q)
        elif isinstance(o, list):
            for v in o: walk(v, q)
    for r in jl(path):
        walk(r, r.get('quest_id'))
    for t, n in c.most_common(): print(n, t, json.dumps(ex[t], ensure_ascii=False)[:400])

def sql(path, *qs):
    con = sqlite3.connect('file:' + path.replace('\\', '/') + '?mode=ro', uri=True)
    for q in qs:
        print('--', q)
        for row in con.execute(q).fetchmany(40): print(row)

if __name__ == '__main__':
    m = sys.argv[1]
    {'exh': exh, 'keys': lambda p, *a: keys(p, *(int(x) for x in a)), 'gates': lambda p, *a: gates(p, set(a)),
     'grep': lambda p, s, *a: grepjl(p, s, *(int(x) for x in a)), 'quest': lambda p, q, *a: quest(p, q, *(int(x) for x in a)),
     'itypes': interaction_types, 'sql': sql}[m](*sys.argv[2:])
