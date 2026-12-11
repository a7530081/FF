import json
d=json.load(open('data/original-client/quests/scenes/66159.json',encoding='utf8'))
print(list(d)); 
print(json.dumps({k:d[k] for k in d if k not in('steps','scenes','interactions')},ensure_ascii=False)[:800])
for k in ('steps','scenes','interactions'):
    if k in d: print(k,json.dumps(d[k],ensure_ascii=False)[:1800])
