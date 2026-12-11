import json,sys
t=open(sys.argv[1],encoding='utf-8',errors='replace').read()
i=t.find('{'); 
if i<0 or t.lstrip().startswith('PASS') or 'jobengine:' in t:
    p=sum(1 for l in t.splitlines() if l.startswith('PASS')); f=[l for l in t.splitlines() if l.startswith('FAIL')]
    print('lines PASS',p,'FAIL',len(f)); [print(' ',x[:300]) for x in f]; print(t.strip().splitlines()[-1]); sys.exit()
d=json.loads(t[i:]); c=d['checks']
print('checks',len(c),'passed',sum(1 for x in c if x['passed']),'failed',[ (x['name'],str(x.get('error'))[:300]) for x in c if not x['passed']])
