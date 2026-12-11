import json,sys
sys.stdout.reconfigure(encoding='utf-8')
d=json.load(open('action-id-map.json',encoding='utf8'))['actions']
for v in d.values():
    if v['status']=='narrowed-unique-statmatch': print(v['geName'],v['actionId'],v['tcName'],v['geStats'][:1],v['monsters'][:2])
print(sum(1 for v in d.values() if v['status']=='ambiguous' and v['garlandIdsWithLocalTcRow']>12),'ambiguous >12 cands')
