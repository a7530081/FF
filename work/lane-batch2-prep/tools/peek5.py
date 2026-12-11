import json
d=json.load(open('data/jobs/gladiator-starter.json',encoding='utf8'))
print(list(d)[:20])
ab=d.get('abilities') or d.get('actions')
print(len(ab)); print(json.dumps(ab[0],ensure_ascii=False)[:900]); 
for a in ab: print(a['id'],a.get('category'),a.get('minPermanentLevel'),a.get('castSeconds'),a.get('recastSeconds'),a.get('potency'),a.get('gcd'), list(a.get('properties',{}))[:6] if isinstance(a.get('properties'),dict) else '')
