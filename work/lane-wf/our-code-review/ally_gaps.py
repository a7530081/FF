import re,sys,collections
f=sys.argv[1]; thr=float(sys.argv[2])
ev=collections.defaultdict(list); comb=[]; st=None; t0=None; deaths=[]
for l in open(f,encoding='utf-8',errors='replace'):
    m=re.match(r'([\d.]+) \[z1 zone\] E3 (.*)',l)
    if not m: continue
    t=float(m.group(1)); s=m.group(2)
    if s.startswith('EFFECT ally'):
        n=re.search(r"ally '([^']+)'.*action (\d+) -> (\S+) amount (\d+)",s)
        ev[n.group(1)].append((t,int(n.group(2)),n.group(3),int(n.group(4))))
    elif s.startswith('COMBAT True'):
        if st is None: st=t
        if t0 is None: t0=t
    elif s.startswith('COMBAT False') and st is not None: comb.append((st,t)); st=None
    elif s.startswith('DEATH'): deaths.append((t,s[:60]))
tot=sum(b-a for a,b in comb); print('combat intervals',len(comb),'total %.1fs'%tot,'deaths',len(deaths))
def incombat(a,b): return sum(max(0,min(b,y)-max(a,x)) for x,y in comb)
for name,L in ev.items():
    acts=collections.Counter(a for _,a,_,_ in L)
    gaps=[(a[0],b[0]-a[0],incombat(a[0],b[0])) for a,b in zip(L,L[1:]) if incombat(a[0],b[0])>=thr]
    print(name,'n',len(L),'rate/combat-s %.2f'%(len(L)/tot),'top',acts.most_common(6))
    for t,g,ic in gaps: print('   gap %.1fs (in-combat %.1fs) at %.1f'%(g,ic,t-t0))
# kill intervals
d=[t for t,_ in deaths]; print('kill gaps median', sorted(b-a for a,b in zip(d,d[1:]))[len(d)//2] if len(d)>2 else None)
