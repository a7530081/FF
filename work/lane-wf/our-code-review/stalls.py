import re,sys
f=sys.argv[1]; thr=float(sys.argv[2]) if len(sys.argv)>2 else 4.0
rows=[]
for ln in open(f,encoding='utf-8',errors='replace'):
    m=re.search(r'hostT=(\d+\.\d+)',ln)
    rows.append((float(m.group(1)) if m else None, ln.rstrip()))
# fill time forward
last=None; R=[]
for t,l in rows:
    if t is None: t=last
    else: last=t
    R.append((t,l))
conf=[(t,l) for t,l in R if l.startswith('TIMELINE confirm seq=') and 'accepted=True' in l and t]
t0=conf[0][0]
print('first confirm',t0,'n',len(conf))
for (a,la),(b,lb) in zip(conf,conf[1:]):
    if b-a>=thr:
        print('==== GAP %.2fs  +%.1f -> +%.1f'%(b-a,a-t0,b-t0))
        for t,l in R:
            if t and a-0.01<=t<=b+0.01 or (t and a<=t<=b):
                print('  +%.2f %s'%(t-t0,l[:int(sys.argv[3]) if len(sys.argv)>3 else 230]))
