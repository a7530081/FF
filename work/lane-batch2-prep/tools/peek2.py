import json
d=json.load(open('work/lane-msq/out/msq-2.0-plan.json',encoding='utf8'))
print(d['cityNames'], d['order'][:5] if isinstance(d['order'],list) else list(d['order'])[:5], len(d['quests']))
qs=d['quests']
q=qs[0] if isinstance(qs,list) else list(qs.items())[0]
print(json.dumps(q,ensure_ascii=False)[:3500])
print(d['cityRoutes']['limsa'][:12], d['cityRoutes']['gridania'][:12], d['cityRoutes']['uldah'][:12])
