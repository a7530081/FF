import json,sys
def load(f):
    d=json.load(open(f,encoding='utf-8'))['payload']
    return json.loads(d) if isinstance(d,str) else d
for f in sys.argv[1:]:
    e=load(f); print('==',f)
    seen=set()
    for key,v in e['receipts'].items():
        if not key.startswith('companions'): continue
        r=json.loads(v['resultJson'])
        run=r.get('run') if isinstance(r,dict) else None
        if not run or run.get('jobId') not in ('WAR','WHM','BRD') or run.get('phase')!='active': continue
        k=(run['id'],len(run.get('abilities',{})))
        if k in seen: continue
        seen.add(k)
        print(' ',run['id'][-34:], run['jobId'], 'lvl',run.get('permanentLevelAtEntry'), len(run.get('abilities',{})), sorted(run.get('abilities',{})))
