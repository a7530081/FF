import json
rec=json.load(open('work/quest-data/cache/records.json',encoding='utf8'))
idx={q['questId']:q for q in json.load(open('data/original-client/quests/index-quests.json',encoding='utf8'))['quests']}
plan=json.load(open('work/lane-msq/out/msq-2.0-plan.json',encoding='utf8'))
print(len(idx), list(idx[65643]) if 65643 in idx else None)
for city in plan['cityRoutes']:
    ids=plan['cityRoutes'][city][:10]
    print(city,[(q,str(q) in rec, idx.get(q,{}).get('stepListComplete'), idx.get(q,{}).get('sceneDispatch')) for q in ids])
r=rec['65998'] if '65998' in rec else None
print(list(r) if r else None)
