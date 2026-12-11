import json,glob
pl={q['questId']:q for q in json.load(open('data/original-client/quests/playable.json',encoding='utf8'))['quests']}
cap=json.load(open('work/lane-jobquests/out/capabilities.json',encoding='utf8'))
print(json.dumps(cap,ensure_ascii=False)[:1500])
allq=[]
for f in sorted(glob.glob('work/lane-jobquests/out/jobquests-*.json')):
    allq+=json.load(open(f,encoding='utf8'))['quests']
l1=[q for q in allq if q['level']<=1]
print(len(l1))
for q in l1: print(q['questId'],q['classJobAbbr'],q['name'],q['kind'],q['playableNow'],q['capabilities'],[s['type'] if 'type' in s else s.get('kind') for s in q['steps']],q['issuer']['territoryId'],'IN' if q['questId'] in pl else '')
q=[q for q in l1 if q['questId']==65719][0]; p=pl[65719]
print(json.dumps(q['steps'],ensure_ascii=False)[:1500]); print(json.dumps(p['steps'],ensure_ascii=False)[:600])
print(set(q)-set(p), set(p)-set(q))
