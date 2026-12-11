import re,sys
rules,front=sys.argv[1],sys.argv[2]
F=[l for l in open(front,encoding='utf-8',errors='replace')]
R=[l.rstrip() for l in open(rules,encoding='utf-8',errors='replace')]
for i,l in enumerate(R):
    m=re.match(r'TIMELINE disengage-unreachable (\S+) hp (\S+) at ([\d.]+) m tick=(\d+) hostT=([\d.]+)',l)
    if not m: continue
    mid,hp,d,tk,t=m.group(1),m.group(2),m.group(3),int(m.group(4)),float(m.group(5))
    hist=[]
    for fl in F:
        fm=re.match(r'([\d.]+) \[z1 zone\] E3 (SPAWN enemy|DEATH) '+re.escape(mid)+' ',fl)
        if fm and float(fm.group(1))<=t+0.05: hist.append((round(float(fm.group(1))-t,1),fm.group(2)))
    prev=R[i-1][:60]
    print(mid,'hp',hp,'at',d,'m tick',tk,'| prev rules line:',prev,'| history (s before drop):',hist[-4:])
