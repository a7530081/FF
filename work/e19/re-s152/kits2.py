import json,sys
def load(f):
    d=json.load(open(f,encoding='utf-8'))['payload']
    return json.loads(d) if isinstance(d,str) else d
for f in sys.argv[1:]:
    e=load(f); print('==',f)
    for key,v in e['receipts'].items():
        if not key.startswith('companions') or 'resultJson' not in v: continue
        r=json.loads(v['resultJson'])
        run=r.get('run') if isinstance(r,dict) else None
        if not run or run.get('jobId') not in ('WAR','WHM','BRD'): continue
        print(' ',key.split('\x00')[1][-34:], run['id'][-34:], run['jobId'], run.get('phase'), len(run.get('abilities',{})), sorted(run.get('abilities',{}).items()) if run['jobId']=='BRD' else '')
