import json,collections,sys
N='D:/Download/remake/work/world-evidence-pack/v2/research_completion/rewards_scripts/normalized/'
qs=collections.Counter(); first=None
for l in open(N+'sapphire_quest_methods_all.jsonl',encoding='utf8'):
    d=json.loads(l); qs[d['quest_id']]+=1
    if first is None: first={k:str(v)[:120] for k,v in d.items()}
print(first); print('quests',len(qs))
for q in (65643,66207,65582,65849,66090,65883,65711,69391,65981,66003,65603):
    print(q, qs.get(q), qs.get(str(q)))
