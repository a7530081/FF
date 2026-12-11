import json
d=json.load(open('data/original-client/quests/playable.json',encoding='utf8'))
print([ (q['questId'],q['level']) for q in d['quests']])
q=[q for q in d['quests'] if q['questId']==65719]
q=q[0] if q else d['quests'][0]
print(json.dumps(q,ensure_ascii=False)[:4500])
print(json.dumps(d['tiers'],ensure_ascii=False)[:600])
