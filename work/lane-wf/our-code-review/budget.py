import re,sys
rules=sys.argv[1]
R=[l.rstrip() for l in open(rules,encoding='utf-8',errors='replace')]
pts=[]
for l in R:
    m=re.search(r'tick=(\d+) hostT=([\d.]+)',l)
    if m and l.startswith('TIMELINE ') and l.split()[1].startswith(('roam-','chain-','move-stuck','prepull','disengage','melee-intent')): pts.append((int(m.group(1)),float(m.group(2))))
pts.sort()
def est(tk):
    b=min(pts,key=lambda p:abs(p[0]-tk)); return b[1]+(tk-b[0])/60.0
t0=None; ev=[]
for l in R:
    m=re.search(r'hostT=([\d.]+)',l)
    if m: t=float(m.group(1))
    else:
        m=re.search(r'(?:ENGAGE tick |tick=)(\d+)',l)
        if not m or not pts: continue
        t=est(int(m.group(1)))
    if t0 is None and l.startswith('TIMELINE confirm ') and 'accepted=True' in l: t0=t
    ev.append((t,l))
end=ev[-1][0]; span=end-t0
# casting time
cast=0; conf=[]
for t,l in ev:
    if l.startswith('TIMELINE confirm ') and 'accepted=True' in l and 'reason=accepted' in l:
        c=float(re.search(r'cast=([\d.]+)s',l).group(1)); conf.append((t,c))
busy=sum(max(c,2.5) for _,c in conf)
# roam intervals
roams=[]; cur=None
for t,l in ev:
    if l.startswith('TIMELINE roam-start') or l.startswith('TIMELINE prepull-start'):
        kind='approach' if 'approach engaged' in l else ('prepull' if 'prepull' in l else 'roam'); cur=(t,kind)
    elif l.startswith('TIMELINE roam-end') and cur:
        roams.append((cur[0],t,cur[1],l.split()[2])); cur=None
def tot(f): return sum(b-a for a,b,k,w in roams if f(k,w))
stuck=sum(1 for t,l in ev if t>=t0 and 'move-stuck' in l)
pend=[t for t,l in ev if t>=t0 and 'graph pending' in l]
eng_no=sum(1 for t,l in ev if t>=t0 and l.startswith('ENGAGE') and 'no-target-nearby' in l)
print('span %.1fs confirms %d  GCD-busy(max(cast,2.5)) %.1fs = %.0f%%'%(span,len(conf),busy,100*busy/span))
print('roam walk total %.1fs (n=%d) ; ended stuck %.1fs (n=%d)'%(tot(lambda k,w:k=='roam'),sum(1 for r in roams if r[2]=='roam'),tot(lambda k,w:k=='roam' and w=='stuck'),sum(1 for r in roams if r[2]=='roam' and r[3]=='stuck')))
print('approach walk total %.1fs (n=%d)'%(tot(lambda k,w:k=='approach'),sum(1 for r in roams if r[2]=='approach')))
print('prepull walk total %.1fs (n=%d)'%(tot(lambda k,w:k=='prepull'),sum(1 for r in roams if r[2]=='prepull')))
print('move-stuck events %d (x1.5s = %.1fs)'%(stuck,stuck*1.5))
print('graph-pending route lines %d (x0.5s = %.1fs)'%(len(pend),len(pend)*0.5))
print('ENGAGE no-target-nearby tries %d'%eng_no)
# approach waits: time from previous player cast end/fizzle to approach start
last=None; waits=[]
for t,l in ev:
    if re.match(r'TIMELINE (cast-completed|cast-fizzled|cast-cancelled|confirm-fizzled)',l): last=t
    if l.startswith('TIMELINE roam-start approach') and last: waits.append((round(t-t0,1),round(t-last,1)))
print('approach starts (+t, s since last player cast ended):',waits)
ap=[a for a,b,k,w in roams if k=='approach']
print('approach start-to-start intervals:',[round(b-a,2) for a,b in zip(ap,ap[1:])])
