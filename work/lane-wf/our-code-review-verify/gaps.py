import re,sys
L='D:/Download/remake/work/original-client-run/logs/'
run=sys.argv[1]; thr=float(sys.argv[2]) if len(sys.argv)>2 else 8
F=open(L+run+'-stdout.log',encoding='utf-8',errors='replace').read().splitlines()
R=open(L+run+'-rules.log',encoding='utf-8',errors='replace').read().splitlines()
conf=[]
for l in F:
    m=re.match(r'(\d+\.\d+) .*E3 CONFIRM seq=(\d+) intent (\S+) -> rules cast (\S+) ([\d.]+)s',l)
    if m: conf.append((float(m[1]),int(m[2]),m[4],float(m[5])))
gcd=[c for c in conf if 'utility' not in c[2]]
t0=conf[0][0]
print('confirms',len(conf),'gcd-ish',len(gcd),'span',conf[-1][0]-t0)
ev=[]
for l in R:
    m=re.search(r'hostT=(\d+\.\d+)',l)
    if m: ev.append((float(m[1]),l))
# longest continuous: gaps between consecutive confirm
big=[]
for a,b in zip(gcd,gcd[1:]):
    g=b[0]-a[0]
    if g>=thr: big.append((a,b,g))
for a,b,g in big:
    print(f'\n== gap {g:.2f}s  +{a[0]-t0:.2f} (seq {a[1]}) -> +{b[0]-t0:.2f} (seq {b[1]})')
    kinds={}
    for t,l in ev:
        if a[0]<=t<=b[0]:
            k=re.sub(r'^TIMELINE ','',l).split(' ')[0]
            if 'roam-end' in l: k='roam-end '+l.split('roam-end ')[1].split(' ')[0]
            if 'roam-start approach' in l: k='roam-start-approach'
            kinds[k]=kinds.get(k,0)+1
    print('  ',kinds)
# continuous-fight: segments where gap<= X
for X in (5,6,8):
    best=0;s=gcd[0][0]
    for a,b in zip(gcd,gcd[1:]):
        if b[0]-a[0]>X: best=max(best,a[0]-s); s=b[0]
    best=max(best,gcd[-1][0]-s)
    print('longest run with gaps<=',X,':',round(best,1))
