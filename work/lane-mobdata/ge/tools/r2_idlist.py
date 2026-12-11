import json,sys
d=json.load(open('action-id-map.json',encoding='utf8'))['actions']
ids=[]
for v in d.values():
    if v['status']=='ambiguous' and v['garlandIdsWithLocalTcRow']<=12:
        ids+= [c['id'] for c in v['localCandidates']]
ids=sorted(set(ids)); open(sys.argv[1],'w').write('\n'.join(map(str,ids))); print(len(ids))
