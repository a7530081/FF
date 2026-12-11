import json
d=json.load(open('data/jobs/curated/thm.json',encoding='utf8'))
print(list(d))
ab=d.get('abilities')
print(len(ab))
for a in ab[:14]: print(a['id'],a.get('minPermanentLevel'),a.get('category'),json.dumps(a.get('gameplay'),ensure_ascii=False)[:260])
