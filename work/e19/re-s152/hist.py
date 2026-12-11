import re,sys,collections
for f in sys.argv[1:]:
    tot=collections.Counter(); buck=collections.defaultdict(collections.Counter); t0=None
    rules=collections.Counter(); ev=[]
    for line in open(f,encoding='latin-1'):
        m=re.match(r'(\d+\.\d+) .*E3 (EFFECT|CAST) ally .* id (0x\w+) action (\d+)',line)
        if m:
            t=float(m.group(1)); t0=t0 or t
            if m.group(2)=='EFFECT':
                tot[(m.group(3),int(m.group(4)))]+=1
                buck[int((t-t0)//30)][m.group(3)+('A' if m.group(4)=='7' or m.group(4)=='8' else 'S')]+=1
            continue
        m=re.match(r'(\d+\.\d+) .*strategy-rule (companion-\w{6})\w* (\S+) -> (\S+)',line)
        if m: rules[(m.group(2),m.group(3),m.group(4))]+=1
    print('=====',f,'t0',t0)
    for k,v in sorted(tot.items()): print(' ',k,v)
    for b in sorted(buck): print('  bucket',b*30,dict(sorted(buck[b].items())))
    for k,v in sorted(rules.items()): print('  R',k,v)
