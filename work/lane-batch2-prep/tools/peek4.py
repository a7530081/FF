import json
plan=json.load(open('work/lane-msq/out/msq-2.0-plan.json',encoding='utf8'))
byid={q['questId']:q for q in plan['quests']}
q=byid[66130]
print(list(q))
print({k:q[k] for k in q if k not in('steps',)})
s=q['steps'][1]; print(list(s)); print(json.dumps({k:s[k] for k in s if k not in('scenes',)},ensure_ascii=False)[:1800])
print(json.dumps(s['scenes'],ensure_ascii=False)[:1500])
q=byid[66002]
for s in q['steps']:
    print(s['seq'],s['kind'],s.get('kills'),s['status'])
