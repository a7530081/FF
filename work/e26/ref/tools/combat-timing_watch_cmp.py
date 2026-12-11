import json,sys,re
ref=json.load(open(sys.argv[1],encoding='utf-8')); proj=json.load(open(sys.argv[2],encoding='utf-8'))
pj={}
for c in proj['classes']:
    for cj in c['classjobs']: pj[cj]=c
num=lambda L: sorted({int(re.search(r'(\d+)',s).group(1)) for s in L})
for k in sorted(ref,key=int):
    cj=int(k); r=ref[k]; c=pj.get(cj)
    if not c: print(cj,'no project class'); continue
    rs=sorted(set(r['pve']['statuses'])|set(r['pvp']['statuses'])); rt=sorted(set(r['pve']['traits'])|set(r['pvp']['traits'])); ra=sorted(set(r['pve']['actions'])|set(r['pvp']['actions']))
    ps,pt,pa=num(c['registered_statuses']),num(c['registered_traits']),num(c['registered_actions'])
    print(cj,'pve statuses',r['pve']['statuses'],'pvp',r['pvp']['statuses'])
    for nm,a,b in (('status',rs,ps),('trait',rt,pt),('action',ra,pa)):
        if a!=b: print('    %s DIFF ref-only %s proj-only %s'%(nm,sorted(set(a)-set(b)),sorted(set(b)-set(a))))
