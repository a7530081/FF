# read-only peek at gz jsonl / json in the reference folder. usage: peek.py <file> [n] [substr filter]
import gzip,json,sys,io
p=sys.argv[1]; n=int(sys.argv[2]) if len(sys.argv)>2 else 3; flt=sys.argv[3] if len(sys.argv)>3 else None
op=gzip.open if p.endswith('.gz') else open
with op(p,'rt',encoding='utf-8') as f:
    if p.endswith('.json') or p.endswith('.json.gz'):
        d=json.load(f)
        s=json.dumps(d,ensure_ascii=False)
        print(type(d).__name__, len(s)); print(s[:n*2000])
    else:
        c=0;tot=0
        for line in f:
            tot+=1
            if flt and flt not in line: continue
            if c<n: print(line.rstrip()[:3000]); c+=1
        print('TOTAL',tot,'shown',c)
