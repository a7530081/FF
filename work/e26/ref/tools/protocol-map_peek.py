# Read-only peek at reference json/jsonl(.gz) files. usage: python -I -B protocol-map_peek.py <file> [n_records] [maxchars]
import sys, gzip, json
p = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 2; mc = int(sys.argv[3]) if len(sys.argv) > 3 else 1500
op = gzip.open if p.endswith('.gz') else open
with op(p, 'rt', encoding='utf-8') as fh:
    if '.jsonl' in p:
        for i, line in enumerate(fh):
            if i >= n: break
            print(line[:mc]); print('--')
    else:
        d = json.load(fh)
        def show(x, depth=0):
            if isinstance(x, dict):
                print(' ' * depth + 'dict keys:', list(x.keys())[:40])
                for k in list(x.keys())[:n]:
                    print(' ' * depth + str(k) + ' =>', json.dumps(x[k], ensure_ascii=False)[:mc])
            elif isinstance(x, list):
                print(' ' * depth + 'list len', len(x))
                for e in x[:n]: print(' ' * depth, json.dumps(e, ensure_ascii=False)[:mc])
        show(d)
