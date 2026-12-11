import json
j = json.load(open('work/e24/mob-action-join.json', encoding='utf-8'))
n = 0
for k, m in j['mobs'].items():
    if m['actions'] and n < 2: n += 1; print(json.dumps(m, ensure_ascii=False)[:2600]); print()
for k, m in j['mobs'].items():
    if m.get('unadopted_actions') and any('ge' in json.dumps(u).lower() for u in m['unadopted_actions']):
        print(json.dumps(m['unadopted_actions'], ensure_ascii=False)[:1800]); break
print([ (k, list(m.keys())) for k, m in list(j['mobs'].items())[:1]])
s = json.load(open('data/original-client/monster-skills.json', encoding='utf-8'))
print({k: (v if not isinstance(v, (dict, list)) else len(v)) for k, v in s.items()})
print(json.dumps(list(s['mobs'].items())[5], ensure_ascii=False)[:1500])
