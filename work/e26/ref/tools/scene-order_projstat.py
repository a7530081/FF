import json,glob,collections,sys
M='D:/Download/remake/data/original-client/quests/scenes/'
c=collections.Counter(); basis=collections.Counter(); nq=0; dpq=set()
for f in glob.glob(M+'*.json'):
    if f.endswith('index.json'): continue
    d=json.load(open(f,encoding='utf-8')); nq+=1
    for it in d.get('interactions',[]):
        c[it.get('confidence')]+=1
        for b in it.get('basis') or []: basis[str(b).split(':')[0]+':'+(str(b).split(':')[1] if ':' in str(b) else '')]+=1
        if it.get('confidence')=='order-dp': dpq.add(d['questId'])
print('quests',nq,'conf',c.most_common()); print('order-dp quests',len(dpq)); print(basis.most_common(25))
d=json.load(open(M+'65643.json',encoding='utf-8'))
print([k for k in d])
for it in d['interactions']:
    print(it['sequence'],it['actor'],it['trigger'],it.get('stepType'),'head',it['headScene'],[ (s['scene'],s.get('role'),s.get('isCutscene')) for s in it['scenes']],it['confidence'],it.get('basis'),it.get('playPlan'))
print('unused',d.get('unusedScenes')); print(d.get('readiness')); print(d.get('sapphireReferenceChain'))
