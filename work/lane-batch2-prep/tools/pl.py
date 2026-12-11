import json
pl={x['questId']:x for x in json.load(open('data/original-client/quests/playable.json',encoding='utf8'))['quests']}
x=pl[66159]
print(json.dumps({k:x[k] for k in x if k!='steps'},ensure_ascii=False)[:2200])
for s in x['steps']: print(json.dumps(s,ensure_ascii=False)[:1800])
