# Read-only dump helper for the R10 reference (opening topic). Usage: opening_dump.py <ref_root> <mode> [args]
import sys, json, gzip, os, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
root = sys.argv[1]; mode = sys.argv[2]
def jl(rel):
    with gzip.open(os.path.join(root, rel), 'rt', encoding='utf-8') as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if line:
                yield i, json.loads(line)
def short(o, n=400):
    s = json.dumps(o, ensure_ascii=False)
    return s if len(s) <= n else s[:n] + '...'
if mode == 'bindings':
    d = json.load(open(os.path.join(root, 'modules/quest_dispatch/data/opening_parameter_bindings.json'), encoding='utf-8'))
    print(list(d.keys()))
    for k, v in d.items():
        if k == 'header':
            print('header', {a: b for a, b in v.items() if a != 'columns'}); continue
        print(k, short(v, int(sys.argv[3]) if len(sys.argv) > 3 else 3000))
elif mode == 'head':
    rel = sys.argv[3]; n = int(sys.argv[4]) if len(sys.argv) > 4 else 5; w = int(sys.argv[5]) if len(sys.argv) > 5 else 1500
    for i, o in jl(rel):
        print(i, short(o, w))
        if i >= n: break
elif mode == 'keys':
    rel = sys.argv[3]
    c = 0; ks = {}
    for i, o in jl(rel):
        c += 1
        for k in o: ks[k] = ks.get(k, 0) + 1
    print(c, ks)
elif mode == 'grep':
    rel = sys.argv[3]; pat = sys.argv[4]; n = int(sys.argv[5]) if len(sys.argv) > 5 else 20; w = int(sys.argv[6]) if len(sys.argv) > 6 else 1500
    c = 0
    for i, o in jl(rel):
        s = json.dumps(o, ensure_ascii=False)
        if pat in s:
            print(i, s[:w]); c += 1
            if c >= n: break
    print('matches shown', c)
