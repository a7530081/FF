"""Read-only peek: print keys/truncated rows of a reference jsonl(.gz) matching a needle. usage: peek.py <relpath> <needle> [maxrows] [maxchars]"""
import gzip,json,sys
REF='D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/'
p=REF+sys.argv[1]; needle=sys.argv[2]; mr=int(sys.argv[3]) if len(sys.argv)>3 else 3; mc=int(sys.argv[4]) if len(sys.argv)>4 else 1500
op=gzip.open if p.endswith('.gz') else open
n=0;tot=0
with op(p,'rt',encoding='utf8') as f:
    for i,l in enumerate(f):
        tot+=1
        if needle=='*' or needle in l:
            n+=1
            if n<=mr:
                print('--- line',i+1,'len',len(l)); print(l[:mc])
print('total lines',tot,'matches',n)
