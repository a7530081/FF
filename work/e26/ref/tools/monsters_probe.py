# read-only probe of reference jsonl.gz/json files: row counts, keys, first row (truncated). usage: probe.py <dir> [maxchars]
import sys, gzip, json, os
d = sys.argv[1]; mx = int(sys.argv[2]) if len(sys.argv) > 2 else 900
for fn in sorted(os.listdir(d)):
    p = os.path.join(d, fn)
    if fn.endswith('.jsonl.gz'):
        n = 0; first = None
        with gzip.open(p, 'rt', encoding='utf-8') as f:
            for line in f:
                if n == 0: first = line
                n += 1
        print('==', fn, 'rows', n); print(first[:mx] if first else None)
    elif fn.endswith('.json') and os.path.getsize(p) < 60000:
        print('==', fn); print(open(p, encoding='utf-8').read()[:mx])
