import json,collections,re
b=json.load(open('work/lane-batch2-prep/out/data/original-client/quests/playable-batch2-blocked.json',encoding='utf8'))['blocked']
def only_zone(x): return all('fade-out without fade-in' in r for r in x['reasons'])
print('only zone-move:',[x['questId'] for x in b if only_zone(x)])
print('only reward choice:',[x['questId'] for x in b if all('reward choice' in r for r in x['reasons'])])
print('hand-over only:',[x['questId'] for x in b if all('hand-over' in r for r in x['reasons'])])
print('only cutscene:',[x['questId'] for x in b if all('cutscene' in r for r in x['reasons'])])
print('already',[x['questId'] for x in b if x['reasons']==['already in data/original-client/quests/playable.json']])
q=json.load(open('work/lane-batch2-prep/out/data/original-client/quests/playable-batch2.json',encoding='utf8'))['quests']
print([(x['questId'],x['needsTestGrant']) for x in q])
