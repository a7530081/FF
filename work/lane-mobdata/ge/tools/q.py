import json,sys
sys.stdout.reconfigure(encoding='utf-8')
L=json.load(open('ge/monlists.json',encoding='utf-8'))
m=json.load(open('mobs-arr.json',encoding='utf-8'))['rows']
lv={}
for r in m:
    if r.get('inProjectSpawnFiles') and r['levelRange']: lv.setdefault(r['enName'],[]).append(r['levelRange'][0])
blu=[n for n in L['blu'] if n not in('Omega','Anzu','Kongamato','Ramuh','Typhon')]  # keep suffix variants
bl=sorted(blu)
ovo=sorted([n for n in L['ov'] if n not in set(blu)],key=lambda n:(min(lv.get(n,[99])),n))
q=bl+ovo
json.dump(q,open('ge/queue.json','w',encoding='utf-8'),ensure_ascii=False)
print(len(bl),len(ovo))
print(json.dumps(bl,ensure_ascii=False))
