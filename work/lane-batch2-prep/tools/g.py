import json,glob
for q in (65713,65714,65715,65716,65717,65718,65719,65987,65637):
    for f in glob.glob('work/lane-jobquests/out/jobquests-*.json'):
        for x in json.load(open(f,encoding='utf8'))['quests']:
            if x['questId']==q: print(q,x['name'],x['classJobAbbr'],x['requirements'].get('classJobUnlock'),x['issuer']['name'],x['issuer']['territoryId'])
for q in (65713,65719,65637):
    d=json.load(open(f'data/original-client/quests/scenes/{q}.json',encoding='utf8'))
    print(q,json.dumps(d['interactions'][0]['scenes'][0].get('returns'),ensure_ascii=False)[:400])
