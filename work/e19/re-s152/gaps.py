import re,sys
for f in sys.argv[1:]:
    combat=False; pos=None; last={}; gaps=[]; ev=[]
    lastskill=None; cstart=None
    for line in open(f,encoding='latin-1'):
        m=re.match(r'(\d+\.\d+) ',line)
        if not m: continue
        t=float(m.group(1))
        if 'E3 POS move' in line:
            mm=re.search(r'x=(-?[\d.]+) y=(-?[\d.]+) z=(-?[\d.]+)',line); pos=tuple(float(v) for v in mm.groups())
        elif 'E3 WARP player' in line:
            mm=re.search(r'\((-?[\d.]+), (-?[\d.]+), (-?[\d.]+)\)',line); pos=tuple(float(v) for v in mm.groups())
        elif 'E3 COMBAT True' in line:
            combat=True; cstart=t
            if lastskill is None or lastskill<t: lastskill=t
        elif 'E3 COMBAT False' in line:
            if combat and t-lastskill>8: gaps.append((lastskill,t,pos))
            combat=False
        elif re.search(r'E3 EFFECT ally .* action (\d+)',line):
            a=int(re.search(r'action (\d+)',line).group(1))
            if a not in (7,8) and 'utility' not in line:
                if combat and t-lastskill>8: gaps.append((lastskill,t,pos))
                lastskill=t
        elif 'E3 DEATH player' in line: ev.append(('PLAYER DEATH',t,pos))
    if combat and lastskill: gaps.append((lastskill,None,pos))
    print('==',f)
    for g in gaps: print('  no ally skill in combat %.1f -> %s (%.1fs) player pos at end %s'%(g[0],g[1],(g[1] or 0)-g[0],g[2]))
    for e in ev: print(' ',e)
