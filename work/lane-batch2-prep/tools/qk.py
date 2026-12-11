import json
d=json.load(open('work/lane-world-data/out/quest-kills.json',encoding='utf8'))
print(list(d)); 
k=d.get('entries') or d.get('kills')
print(type(k),len(k)); print(json.dumps(k[0],ensure_ascii=False)[:1200])
t=json.load(open('work/lane-world-data/out/territories.json',encoding='utf8'))['territories']
for x in t:
    if x['territory'] in (181,182,183): print(json.dumps({k:x[k] for k in x if k not in('popPoints','bounds')},ensure_ascii=False)[:1400])
s=json.load(open('work/lane-world-data/out/spawns/180.json',encoding='utf8')); print(list(s))
