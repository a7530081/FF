import json,re,os
R='D:/Download/remake/'
pl=json.load(open(R+'data/original-client/quests/playable.json',encoding='utf-8'))
pids={q['questId'] for q in pl['quests']}
def hookcalls(q):
    p=R+f'data/story/scenes/{q}.json'
    if not os.path.isfile(p): return None
    d=json.load(open(p,encoding='utf-8'))
    s=json.dumps(d.get('hooks',{}),ensure_ascii=False)
    return sorted(set(re.findall(r'p\d:(\w+)\(',s)))
prec={}
for q in sorted(pids):
    c=hookcalls(q)
    if c:
        for x in c: prec.setdefault(x,[]).append(q)
print('playable hook calls:',{k:(len(v),v[:6]) for k,v in prec.items()})
plan=open(R+'work/e26/plan/msq-a.md',encoding='utf-8').read()
rows=re.findall(r'^\| [^|]+ \| (\d{5}) \| ([^|]+) \|.*\| (yes|no) \|',plan,re.M)
defs={q['questId']:q for q in json.load(open(R+'data/original-client/quests/definitions-e25d.json',encoding='utf-8'))['quests']}
msq=json.load(open(R+'data/original-client/quests/msq-arr.json',encoding='utf-8'))
print('msq keys', list(msq)[:10])
mq={q['questId']:q for q in msq['quests']}
print('msq quest keys', list(mq[65949].keys()))
BASE={'GetQuestId','GetQuestSequence','GetBaseId','IsBattleNpcTriggerOwner'}
out=[]
for qid,name,inpl in rows:
    qid=int(qid)
    if inpl=='yes' or qid in pids: continue
    d=defs.get(qid); m=mq.get(qid,{})
    caps=d['capabilities'] if d else None
    qb=m.get('questBattles') or m.get('questBattle')
    calls=[c for c in (hookcalls(qid) or []) if c not in BASE and not c.startswith('GetQuestUI8')]
    sm=R+f'data/original-client/quests/scenes/{qid}.json'
    sd=json.load(open(sm,encoding='utf-8')) if os.path.isfile(sm) else {}
    fade=[i['headScene'] for i in sd.get('interactions',[]) if i.get('completesStep') and any(s.get('fadeOutWithoutFadeIn') for s in i['scenes'])]
    stepsnomap=sd.get('readiness',{}).get('stepsWithoutMapping'); odp=sd.get('readiness',{}).get('stepsWithOrderDpOnly')
    types=[s['type'] for s in d['steps']] if d else None
    unserved=sorted(set(caps or [])-{'guild-join','scene-zone-move','hand-over','cutscene'})
    print(qid,name,'| caps',caps,'| unserved',unserved,'| qb',bool(qb),'| inst',bool(d and d.get('instances')),'| hooks+',calls,'| noMap',stepsnomap,'| odpOnly',odp,'| fadeNoIn',fade,'| types',types)
