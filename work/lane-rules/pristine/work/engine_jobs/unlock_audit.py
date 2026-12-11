import json,os
files=['blackmage-v31','archer-starter','conjurer-starter','marauder-starter','job-promotions']
abil={};jobs={}
for f in files:
  d=json.load(open('data/jobs/'+f+'.json',encoding='utf-8'))
  for a in d.get('abilities',[]): abil[a['id']]=a
  for j in d.get('jobs',[]): jobs[j['id']]=j
gen={}
for j in jobs:
  p='data/jobs/generated/%s/actions.json'%j.lower()
  gen[j]={a['id']:a for a in json.load(open(p,encoding='utf-8'))['actions']}
for aid,a in abil.items():
  src=a.get('sourceActionIds') or []
  if not src: continue
  levels=set()
  for j in (a.get('jobIds') or list(jobs)):
    if j in gen and src[0] in gen[j]: levels.add((j,gen[j][src[0]]['sheet']['unlockLevel']))
  ml=a.get('minPermanentLevel',1)
  bad=[x for x in levels if x[1]!=ml]
  if bad or not levels: print(aid,a.get('category'),src,'min',ml,'sheet',sorted(levels))
