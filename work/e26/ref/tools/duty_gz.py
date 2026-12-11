"""Read-only peek into reference .json/.jsonl(.gz) files. usage: duty_gz.py <file> [max_lines] [substring]"""
import gzip, sys, json, io
p = sys.argv[1]; mx = int(sys.argv[2]) if len(sys.argv) > 2 else 5; sub = sys.argv[3] if len(sys.argv) > 3 else None
f = gzip.open(p, 'rt', encoding='utf-8') if p.endswith('.gz') else open(p, encoding='utf-8')
n = 0
for line in f:
    if sub and sub not in line: continue
    print(line.rstrip()[:1500]); n += 1
    if n >= mx: break
