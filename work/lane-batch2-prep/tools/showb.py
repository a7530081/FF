import json
b=json.load(open('work/lane-batch2-prep/out/data/original-client/quests/playable-batch2-blocked.json',encoding='utf8'))
for x in b['blocked']: print(x['questId'],x['source'],x['name'],'|',' ; '.join(x['reasons'])[:230])
