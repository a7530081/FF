import json,sys,re,glob
sys.stdout.reconfigure(encoding='utf-8')
m=json.load(open('mobs-arr.json',encoding='utf-8'))['rows']
ov=[r for r in m if r.get('inProjectSpawnFiles')]
print(len(m),len(ov))
print(json.dumps(ov[0],ensure_ascii=False)[:900])
names={}
for r in ov: names.setdefault(r['enName'],[]).append(r['bnpcNameId'])
print(len(names))
json.dump(sorted(names),open('ge/overlap-names.json','w',encoding='utf-8'),ensure_ascii=False)
print(sorted(names)[:60])
