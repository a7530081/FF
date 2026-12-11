import json,sys
sys.stdout.reconfigure(encoding='utf-8')
d=json.load(open('action-id-map.json',encoding='utf8'))
a=d['actions']
amb=[v for v in a.values() if v['status']=='ambiguous']
print(sum(v['garlandIdsWithLocalTcRow'] for v in amb), sorted(v['garlandIdsWithLocalTcRow'] for v in amb)[:60])
print([ (v['geName'],v['garlandIdsWithLocalTcRow']) for v in amb if v['garlandIdsWithLocalTcRow']<=6])
print([ (v['geName'],v['status'],v.get('actionId'),v.get('caution')) for v in a.values() if v['status']!='ambiguous'])
