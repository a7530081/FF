"""Offline checks only. Generate local artefacts with --write, otherwise compare."""
import argparse
from copy import deepcopy
import hashlib
import runpy
from pathlib import Path
import json
here=Path(__file__).resolve().parent
root=here.parents[3]
if not __debug__: raise RuntimeError("Assertions required")
def read(p):return json.loads((root/p).read_bytes())
base='data/original-client/'
qd=base+'quests/'
def quest(f,id):return next(q for q in read(qd+f+'.json')['quests'] if q['questId']==id)
src=quest('definitions-e25d',65981)
prev=quest('playable',65737)
obs=read(qd+'station-battle-observations.json')
qb=read(base+'quest-battles/e27-1/qb-11.json')

def digest():
    return hashlib.sha256((root/qd/'playable.json').read_bytes()).digest()

def audit_bindings():
    """Keep data-level name evidence distinct from the original station proposal."""
    from math import dist
    path=base+'quest-battles/blk-qb-enemies/enemy-bindings.json'
    staged='work/e27/lanes/blk-qb-enemies/stage/'+path
    main=(root/path).is_file()
    overlay=read(path if main else staged)
    if main and (root/staged).is_file():
        old=read(staged)
        old['sources']['sheets']=overlay['sources']['sheets']
        assert old==overlay, 'stage/main mismatch outside sources.sheets'
    print('QB11 source:',path if main else staged)
    encounter=read(base+'encounters/e28-arr-qb/qb-11.json')
    plan=read(base+'quest-battles/11.json')
    active=read(base+'quest-battles/instance-bindings.json')['battles']
    assert not any(int(b['questBattleId'])==11 or int(b['questId'])==65981 for b in active)
    assert encounter['x_encounter']['questBattleId']==11 and encounter['territory']['territoryType']==233

    def index(rows):
        out={}
        for r in rows:
            key=(r.get('questBattleId',11),r['levelRow'],r['param'])
            assert key not in out, key
            out[key]=r
        return out

    bound=index(r for r in overlay['rows'] if r['questBattleId']==11)
    prior=index(qb['enemies']+qb['allies'])
    layout=index(plan['enemies']['layout']+plan['allies']['layout'])
    enemies=[dict(levelRow=p['instanceId'],param=p['param'],role='enemy',
                  bnpcBaseId=g['bnpcBase']['value'],position=p['position'],
                  bnpcNameId=g['bnpcName']['id']['value'],name=g['bnpcName']['tcName']['value'])
             for g in encounter['ambient'] for p in g['points']]
    allies=encounter['separate']['allies']
    six=index(enemies+allies)
    assert len(enemies)==13 and len(allies)==2 and len(bound)==15
    assert bound.keys()==prior.keys()==layout.keys()==six.keys()
    rows=[]
    for key,row in sorted(bound.items()):
        pre,tc,ref=prior[key],layout[key],six[key]
        assert row['role']==pre['role']==ref['role']
        assert row['status']=='bound' and row['matchLevel']=='position' and row['nameplateCheck']=='OPEN'
        assert row['levelTerritory']==row['battleTerritoryTypeId']==tc['territoryTypeId']==pre['placement']['territoryTypeId']==233
        assert row['bnpcBaseId']==pre['bnpcBaseId']==pre['placement']['levelObject']==tc['bnpcBaseId']==ref['bnpcBaseId']
        assert row['position']==pre['placement']['position']==tc['position']==ref['position']
        assert row['bnpcNameId']==ref['bnpcNameId']==tc['nameCandidate']['bnpcNameId']
        assert row['name']==ref['name']==tc['nameCandidate']['displayNameTC'] and row['name'].strip()
        evidence=row['observed']
        samples=[o for o in overlay['observations'].values() if o['zone']==233 and o['base']==row['bnpcBaseId']]
        def distance(o):return dist(row['position'],(o['x'],o['y'],o['z']))
        near=overlay['observations'][str(evidence['nearestId'])]
        assert near in samples and near['nid']==row['bnpcNameId']==evidence['nearestNameId']
        d=round(distance(near),2)
        assert d==evidence['nearestDistanceM']==round(min(map(distance,samples)),2) and d<=5
        assert all(o['nid']==near['nid'] or distance(o)>d+1 for o in samples)
        rows.append(dict(questBattleId=11,levelRow=key[1],param=key[2],role=row['role'],
                         bnpcBaseId=row['bnpcBaseId'],bnpcNameId=row['bnpcNameId'],distanceM=d))
    return dict(status='OPEN',instanceRegistered=False,clientVerified=False,
                source='embedded observations only',positionMatches=rows)

def verify():
    before=digest()
    trial=read(qd+'station-trial.json')
    assert not any(q['questId']==65981 for q in read(qd+'playable.json')['quests']+trial['quests'])
    assert any(q['questId']==65981 for q in trial['notListed'])
    fixture='tests/fixtures/e28-replay/msq-1/'
    f0,f=[read(fixture+str(i)+'.json') for i in (65737,65981)]
    assert f0['playableListed'] and not f['playableListed'] and f['replayStatus']=='OPEN'
    npc=prev['receiver']
    assert npc==src['issuer']==src['receiver']
    assert (npc['territoryId'],npc['enpcBaseId'],npc['levelRow'])==(148,1000421,1145504)
    assert prev['level']==4 and src['level']==f['prerequisites']['level']==5
    req=src['requirements']
    assert req['previous']==f['prerequisites']['previous']==[65737]
    assert req['previousJoin']==f['prerequisites']['join']=='all' and req['categoryId']==130
    assert 65981 in quest('definitions-e25d',69390)['requirements']['previous']
    assert f0['steps'][-1]['actions'][0]['scenes']==[1]
    assert [(s['seq'],s['type']) for s in f['steps']]==[(s['seq'],s['type']) for s in src['steps']]
    accept,one,two,three,report=[s['actions'][0] for s in f['steps']]
    assert accept['scenes']==[0,1] and report['scenes']==[9,10]
    assert report['npcId']==npc['enpcBaseId'] and report['items'][0]['eventItemId']==2000229
    assert not src['questBattles'] and not f['questBattles'] and src['gates']==f['gates']
    assert one['sceneBinding']=='structure' and three['sceneBinding']=='order-dp'
    assert one['startsQuestBattle']['questBattleId']==two['questBattleId']==src['steps'][2]['questBattleId']==11
    plan=read(base+'quest-battles/11.json')
    assert plan['quest']['id']==qb['quests'][0]['questId']==65981 and qb['questBattleId']==11
    assert plan['entry']['questSequence']==1 and plan['entry']['actor']['id']==one['eobjId']
    assert plan['entry']['promptScene']==qb['quests'][0]['promptStep']['promptScene']==3
    assert plan['resultSequence']==2 and qb['quests'][0]['resultListener5020000Seq']=='2'
    assert any(l['listener']==5020000 and l['sequence']==2 for l in plan['dutyListenerRows'])
    gate=qb['gate']
    assert qb['status']=='closed' and gate['spawnable'] is False
    assert (gate['bound'],gate['enemies'],gate['alliesBound'],gate['allies'])==(0,13,0,2)
    assert obs['enabled'] is False
    support=runpy.run_path(str(root/'work/e26/tools/station_battle_support.py'))
    placement,assess=support['placement'],support['assess']
    original=read(base+'npcs/148.json')
    doc=deepcopy(original)
    routes=[r for r in obs['routes'] if r['quest']==65981]
    assert [r['stage'] for r in routes]==[1,3]
    negatives=[]
    def reject(name,result):
        assert result is None,name
        negatives.append(name)
    for row,a in zip(routes,[one,three]):
        s=row['stage']
        assert (row['actor'],row['area'],row['scenes'])==(a['eobjId'],148,a['scenes'])
        assert row['prompt']==(11 if s==1 else None)
        p=placement(doc,65981,s,active=True,enabled=True)
        assert p['eobjs'][:-1]==original['eobjs']
        obj=p['eobjs'][-1]
        assert (obj['eobjBaseId'],obj['instanceId'])==(row['actor'],row['level'])
        reject(f'{s}:off',placement(doc,65981,s,active=True))
        reject(f'{s}:inactive',placement(doc,65981,s,enabled=True))
        reject(f'{s}:wrong-area',placement(dict(doc,territory=233),65981,s,active=True,enabled=True))
        reject(f'{s}:stale',placement(p,65981,4-s,active=True,enabled=True))
        key=('synthetic',1,65981,s)
        e=dict(row,route=key,serial=1,inReach=True,hostAccepted=True,dispatched=True,finished=True,
               cancelled=False,answer=True)
        assert assess(key,[e],enabled=True)==dict(observed=1,prompt=row['prompt'],progress=False,
            entry=False,victory=False,result='observed-only',needsLive=True)
        reject(f'{s}:review-off',assess(key,[e]))
        reject(f'{s}:duplicate',assess(key,[e,e],enabled=True))
        for k,v in dict(route=('synthetic',2,65981,s),cancelled=True,finished=False,
                        actor=routes[1 if s==1 else 0]['actor'],level=0,scenes=[],inReach=False).items():
            reject(f'{s}:{k}',assess(key,[dict(e,**{k:v})],enabled=True))
        if s==1: reject('declined',assess(key,[dict(e,answer=False)],enabled=True))
    reject('battle-no-sword',placement(doc,65981,2,active=True,enabled=True))
    assert original==doc and before==digest()
    candidate=dict(schema='codex-gridania-observation/1',enabled=False,registered=False,installable=False,
        status='OPEN',questId=65981,previousReport=65737,npc=npc,requirements=req,level=5,
        fixture=fixture+'65981.json',routes=routes,
        battle=dict(questBattleId=11,promptScene=3,resultSequence=2,listener=5020000,gate=gate),
        gates=src['gates'],nextRequiresThis=69390)
    result=dict(kind='offline synthetic only',clientVerified=False,progress=False,
        playableUnchanged=True,observedStages=[1,3],rejected=negatives)
    return {'candidate.json':candidate,'verification.json':result,'bindings-check.json':audit_bindings()}

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    for name,doc in verify().items():
        payload=(json.dumps(doc,ensure_ascii=False,indent=2)+'\n').encode()
        if args.write: (here/name).write_bytes(payload)
        else: assert (here/name).read_text(encoding='utf8')==payload.decode(),name
    print('PASS: observations only, no registration')
