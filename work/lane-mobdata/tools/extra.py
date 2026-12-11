import json,collections
d=json.load(open('mobs-arr.json',encoding='utf-8'));r=d['rows']
print(len(r),collections.Counter(len(x['territoryTypeCandidates'])>0 for x in r))
print('bad',sum(1 for x in r if x['fetched'] is None))
print('level<=50',sum(1 for x in r if x['levelRange']),'??',sum(1 for x in r if not x['levelRange']))
print('inst',sum(1 for x in r if x['instanceId']),'quest',sum(1 for x in r if x['quest']))
print('coords',sum(1 for x in r if x['garlandCoords']),'drops',sum(1 for x in r if x['drops']))
print('arr field & coords',sum(1 for x in r if x['arrFieldZone'] and x['garlandCoords']))
print('multi-id names',len(set(x['bnpcNameId'] for x in r)))
print(d['mobDocKeysSeen'])
