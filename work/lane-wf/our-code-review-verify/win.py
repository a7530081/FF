import re,sys
L='D:/Download/remake/work/original-client-run/logs/'
run=sys.argv[1]; a=float(sys.argv[2]); b=float(sys.argv[3]); pat=sys.argv[4] if len(sys.argv)>4 else None
F=open(L+run+'-stdout.log',encoding='utf-8',errors='replace').read().splitlines()
R=open(L+run+'-rules.log',encoding='utf-8',errors='replace').read().splitlines()
t0=None;out=[]
for l in F:
    m=re.match(r'(\d+\.\d+) (.*)',l)
    if not m: continue
    if t0 is None and 'E3 CONFIRM' in l: t0=float(m[1])
    if re.search(r'E3 (CONFIRM|MOVETO|MOVESTOP|QUEUE|INTENT|ACTIONREQ|DEATH|CANCEL|RULES)',l) or (pat and re.search(pat,l)): out.append((float(m[1]),'F '+m[2][:230]))
lt=None
for l in R:
    m=re.search(r'hostT=(\d+\.\d+)',l)
    if m: lt=float(m[1])
    if lt is None: continue
    if 'TIMELINE damage' in l and not (pat and re.search(pat,l)): continue
    out.append((lt+ (0 if m else 1e-4),'R '+l[:230]))
out.sort(key=lambda x:x[0])
for t,l in out:
    if a<=t-t0<=b: print(f'+{t-t0:7.2f} {l}')
