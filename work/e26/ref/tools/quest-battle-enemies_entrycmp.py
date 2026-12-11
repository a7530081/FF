# compare project QB entries with (a) local static Lua define per prompt scene, (b) reference Questionable SinglePlayerDuty steps
import sys,io,json,os
sys.path.insert(0,'D:/Download/remake/work/e26/ref/tools')
import importlib
m=importlib.import_module('quest-battle-enemies_ref')
out=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
R='D:/Download/remake/'
idx=json.load(open(R+'data/original-client/quest-battles/index.json',encoding='utf-8'))
rec=json.load(open(R+'work/quest-data/cache/records.json',encoding='utf-8'))
qids={b['questId'] for b in idx['battles']}
spd={}
for i,o in m.rows('modules/quest_execution/data/quest_progress_execution.jsonl.gz'):
    if o['quest_id'] in qids:
        l=[]
        for s in o['steps']:
            if s['interaction']=='SinglePlayerDuty':
                k={}
                for c in s.get('remaining_consumers') or []:
                    if c.get('known_step_fields'): k=c['known_step_fields']
                l.append((s['sequence'],k.get('DataId'),(k.get('SinglePlayerDutyOptions') or {}).get('Index',0),k.get('TerritoryId'),i,s['source']['source_pointer']))
        spd[o['quest_id']]=(l,bool(o['steps']))
res=[]
for b in idx['battles']:
    q=b['questId']; qb=b['questBattleId']
    d=json.load(open(R+'data/original-client/quest-battles/%d.json'%qb,encoding='utf-8'))
    en=d.get('entry') or {}
    r=rec[str(q)]
    order=[x['questBattleId'] for x in r['questBattles']]
    inst={x['questBattleId']:x.get('instruction') for x in r['questBattles']}
    n=int((inst.get(qb) or 'QUESTBATTLE0').replace('QUESTBATTLE','') or 0) if (inst.get(qb) or '').startswith('QUESTBATTLE') else order.index(qb)
    # local static: scenes whose yes_no_battle define == this QB's instruction
    loc=[]
    p=R+'data/story/scenes/%d.json'%q
    if os.path.exists(p):
        sd=json.load(open(p,encoding='utf-8'))
        for s in sd['scenes']:
            for st in s.get('steps',[]):
                if st.get('kind')=='yes_no_battle':
                    a=st.get('args') or [{}]
                    loc.append((s['scene'],a[0].get('define') if isinstance(a[0],dict) else a[0]))
    # installed scene-map label
    sm=[]
    p2=R+'data/original-client/quests/scenes/%d.json'%q
    if os.path.exists(p2):
        for it in json.load(open(p2,encoding='utf-8'))['interactions']:
            for s in it['scenes']:
                if s.get('startsQuestBattle'): sm.append((it['sequence'],(it.get('actor') or {}).get('id'),s['scene'],s['startsQuestBattle'].get('define'),s['startsQuestBattle'].get('questBattleId'),it.get('confidence')))
    refl,hasroute=spd.get(q,([],False))
    refm=[x for x in refl if x[2]==n]
    pe=(en.get('questSequence'),(en.get('actor') or {}).get('id'),en.get('promptScene'),en.get('confidence'))
    verdict='no-route' if not hasroute else ('no-SPD-step' if not refm else ('AGREE' if (pe[0],pe[1])==(refm[0][0],refm[0][1]) else ('PROJECT-NONE' if pe[0] is None else 'DIFFER')))
    mislabel=[x for x in sm if any(l[0]==x[2] and l[1]!=x[3] for l in loc)]
    res.append(verdict)
    out.write('QB%d q%d %s inst=%s | proj seq=%s actor=%s scene=%s conf=%s | ref %s | localLua %s | %s%s\n'%(qb,q,b['quest'],inst.get(qb),pe[0],pe[1],pe[2],pe[3],[(x[0],x[1],'idx%d'%x[2],'T%s'%x[3],'L%d'%x[4]) for x in refm],[l for l in loc],verdict,(' MISLABEL '+str(mislabel)) if mislabel else ''))
import collections
out.write(str(collections.Counter(res))+'\n')
out.flush()
