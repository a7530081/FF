import json,sys,collections
sys.stdout.reconfigure(encoding='utf-8')
ma=json.load(open('mob-actions.json',encoding='utf8'))['byBNpcNameId']
ids=[k for k in ma if k!='NO_LOCAL_ID']
print('ids',len(ids),'names',len({v['enName'] for k,v in ma.items() if k!='NO_LOCAL_ID'}),'no-local',[x['enName'] for x in ma.get('NO_LOCAL_ID',[])])
r2=[v for k,v in ma.items() if k!='NO_LOCAL_ID' and v.get('round')==2]
print('round2 ids',len(r2),'with actions',sum(1 for v in r2 if v['actions']),'with locations',sum(1 for v in r2 if v['locations']))
print('omitted',[v['enName'] for v in ma.values() if isinstance(v,dict) and v.get('locationsOmitted')])
print('amb',[ (v['enName']) for k,v in ma.items() if k!='NO_LOCAL_ID' and v['joinNote'].startswith('AMB')][:20])
amap=json.load(open('action-id-map.json',encoding='utf8'))
print(amap['counts'])
c=json.load(open('coverage.json',encoding='utf8'))
c['actionIdMap']={'file':'ge/action-id-map.json','counts':amap['counts'],'distinctGeActionNames':len(amap['actions'])}
json.dump(c,open('coverage.json','w',encoding='utf8'),ensure_ascii=False,indent=1)
print(c['unmappedActionNames'].__len__())
print([k for k,v in amap['actions'].items() if v['status']=='unmapped-no-garland-name'])
