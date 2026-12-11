import json,os
R='work/lane-msq/out/msq-2.0-plan.json'
plan=json.load(open(R,encoding='utf8'))
byid={q['questId']:q for q in plan['quests']}
rec=json.load(open('work/quest-data/cache/records.json',encoding='utf8'))
print(type(rec), len(rec))
recs=rec if isinstance(rec,dict) else {r['questId']:r for r in rec}
if isinstance(rec,list): recs={r['questId']:r for r in rec}
pb=json.load(open('data/original-client/quests/playable-blocked.json',encoding='utf8'))
print(list(pb)[:6])
play={q['questId'] for q in json.load(open('data/original-client/quests/playable.json',encoding='utf8'))['quests']}
for city in ('limsa','gridania','uldah'):
    print('==',city)
    for qid in plan['cityRoutes'][city][:12]:
        q=byid[qid]
        kinds=[s['kind'] for s in q['steps']]
        caps=sorted({c for s in q['steps'] for c in s.get('capabilities',[])})
        print(qid,q['level'],q.get('placeName'), kinds, caps, 'rec' if qid in recs else '-', 'play' if qid in play else '-', 'scene' if os.path.exists(f'data/original-client/quests/scenes/{qid}.json') else '-', q.get('status'))
