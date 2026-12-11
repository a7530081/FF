import json,collections
d=json.load(open('build2_stage.json',encoding='utf8'));oi=d['outfit_info']
print(oi["Seigneur's Attire"])
print(collections.Counter(len(v['pieces']) for v in oi.values()))
print(d['rows']['14854'])
