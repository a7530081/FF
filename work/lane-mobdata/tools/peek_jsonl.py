import gzip,json,sys
n=int(sys.argv[2]) if len(sys.argv)>2 else 2
with gzip.open(sys.argv[1],'rt',encoding='utf-8') as f:
    for i,l in enumerate(f):
        if i>=n: break
        print(l[:700])
