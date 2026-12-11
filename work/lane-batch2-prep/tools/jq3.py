import json
d=json.load(open('work/lane-jobquests/out/jobquests-ACN-SMN-SCH.json',encoding='utf8'))
q=[q for q in d['quests'] if q['questId']==65990][0]
print(json.dumps(q['steps'][1],ensure_ascii=False)[:1500]); print(q['rewards']); print(q['capabilities'],q['blockedBy'],q['playableNow'],q['tags'])
print(json.dumps(q['requirements'],ensure_ascii=False)[:700])
pl={x['questId']:x for x in json.load(open('data/original-client/quests/playable.json',encoding='utf8'))['quests']}
x=pl[65882]; print(json.dumps(x['steps'][1],ensure_ascii=False)[:900]); print(x['rewards'])
