import re,sys
rules,front,a,b=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4])
skip=re.compile(sys.argv[5]) if len(sys.argv)>5 else None
R=[l.rstrip() for l in open(rules,encoding='utf-8',errors='replace')]
t0=None
for l in R:
    if l.startswith('TIMELINE confirm ') and 'accepted=True' in l:
        t0=float(re.search(r'clientReqT=([\d.]+)',l).group(1)); break
# host tick -> time map from lines having both (host-tick domain kinds)
hk=('roam-','chain-','move-stuck','prepull','companion-recover','disengage','melee-intent')
pts=[]
for l in R:
    if l.startswith('TIMELINE ') and l.split()[1].startswith(hk):
        m=re.search(r'tick=(\d+) hostT=([\d.]+)',l)
        if m: pts.append((int(m.group(1)),float(m.group(2))))
pts.sort()
def est(tk):
    if not pts: return None
    best=min(pts,key=lambda p:abs(p[0]-tk))
    return best[1]+(tk-best[0])/60.0
out=[]
for i,l in enumerate(R):
    m=re.search(r'hostT=([\d.]+)',l); t=None; tag='R '
    if m: t=float(m.group(1))
    else:
        m=re.search(r'(?:ENGAGE tick |tick=)(\d+)',l)
        if m and (l.startswith('ENGAGE') or 'move-route' in l or 'roam-skip' in l or l.startswith('ROAM')): t=est(int(m.group(1))); tag='R~'
    if t is not None and a<=t-t0<=b: out.append((t,i,tag,l))
for i,l in enumerate(open(front,encoding='utf-8',errors='replace')):
    m=re.match(r'([\d.]+) (.*)',l.rstrip())
    if not m: continue
    t=float(m.group(1))
    if a<=t-t0<=b and not (skip and skip.search(m.group(2))): out.append((t,1e9+i,'F ',m.group(2)))
out.sort()
for t,_,tag,l in out: print('+%7.2f %s %s'%(t-t0,tag,l[:260]))
