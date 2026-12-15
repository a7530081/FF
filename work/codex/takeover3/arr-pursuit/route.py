"""Rebuild the opt-in 69398 trial from the local pursuit evidence."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

QUESTS=Path(__file__).resolve().parents[4]/'data/original-client/quests'


def read(path):
    return json.loads((QUESTS/path).read_bytes())


def require(ok,label):
    if not ok:
        raise ValueError('pursuit: '+label)


def battle():
    source=read('../../../work/codex/takeover3/arr-city-rules/qb13-trial.json')
    b,=source['battles']
    raw=read('../quest-battles/13.json')
    require((b['questId'],b['questBattleId'],b['promptSeq'],b['promptScene'],b['battleSeq'],
             b['territoryTypeId'],b['hostTerritoryId'],b['cfc'],b['levelSync'],b['start']['levelRow'])==
            (69398,13,4,8,4,232,153,311,27,3860505),'trial instance')
    require(raw['entry']['questSequence']==3 and raw['entry']['actor']['id']==1006201 and
            raw['resultSequence'] is None and b['linkedQuest']==854246,'legacy conflict')
    require([(e['levelRow'],e['bnpcBaseId'],e['bnpcNameId']) for e in b['enemies']]==[
            (4293092,1642,546),(4293093,1642,546),(4293095,1642,546),(4293096,1639,2064),
            (4293099,1645,57),(4293109,1642,546),(4293110,1643,2065),(4293111,1644,2066)],'enemy roster')
    for i,e in enumerate(b['enemies']):
        p,=[v for v in raw['enemies']['layout'] if v['levelRow']==e['levelRow']]
        require(e['status']=='bound' and e['bindingLevel']=='data' and
                e['bnpcNameId']==p['nameCandidate']['bnpcNameId'] and e['name']==p['nameCandidate']['displayNameTC'] and
                p['territoryTypeId']==232 and p['levelType']==9 and e['wave']==1+i//4 and
                all(p[k]==e[k] for k in ('param','bnpcBaseId','wave','position','yaw')),'enemy data')
    allies=read('../encounters/e28-arr-qb/qb-13.json')['separate']['allies']
    require([a['levelRow'] for a in allies]==[4293097,4293098,4293125,4293126,4293127],'ally rows')
    party=[]
    for a,(base,name,wave,role) in zip(allies,[(1646,80,1,'tank'),(1640,122,1,'damage')]+[(1641,139,2,'damage')]*3):
        p,=[v for v in raw['allies']['layout'] if v['levelRow']==a['levelRow']]
        require(p['wave'] is None and p['territoryTypeId']==232 and p['levelType']==9 and a['status']=='bound' and
                a['bnpcNameId']==p['nameCandidate']['bnpcNameId'] and a['name']==p['nameCandidate']['displayNameTC'] and
                all(p[k]==a[k] for k in ('param','bnpcBaseId','position')),'ally identity and timing')
        require((a['bnpcBaseId'],a['bnpcNameId'])==(base,name) and
                a['param'].startswith(f'INIT_P_POP_{wave}_'),'ally adapted wave')
        party.append(dict(param=p['param'],levelRow=p['levelRow'],bnpcBaseId=base,bnpcNameId=name,name=a['name'],
                          position=p['position'],yaw=p['yaw'],wave=wave,role=role,nameplateCheck='OPEN',
                          evidenceTier=p['nameCandidate']['tier'],encounterStatus=a['status']))
    b['sources'].append('data/original-client/encounters/e28-arr-qb/qb-13.json')
    b['scriptAllies']=party
    require(b['promptActors'][0]['id']==1006203,'trial actor')
    b['promptActors'][0]['levelRow']=4250774
    b.update(promptStepType='quest-battle',promptTargets=dict(npcs=[1006203],eobjs=[]),requestKind=10,
             resultSequence=255,waive=True,scriptWaves=[[e['param'] for e in b['enemies'] if e['wave']==i] for i in (1,2)],
             sequenceBasis='INFERRED: 4 to 255 on victory only. Legacy seq 3 conflicts. No result listener.',
             waveBasis='Adapted two waves of four by param. Original timing and victory OPEN.',
             allyBasis='Adapted roles: leader tanks, lancer and three archers deal damage. Wave 1/2 inferred from INIT_P_POP prefixes. Source waves null. Original timing and roles OPEN.')
    return dict(source,generatedBy='work/codex/takeover3/arr-pursuit/route.py from qb13-trial.json',
                switch='Trial only. OF_QB13=1. Data binding only. Nameplates OPEN.')


def build():
    q=read('e27-gap-data-6/69398.json')['definition']
    doc=read('scenes/69398.json')
    sheet=read('../../story/msq/quests/69398.json')
    script=read('../../story/scenes/69398.json')
    layout=read('../npcs/153.json')
    require(q['questId']==doc['questId']==script['questId']==sheet['id']==69398 and q['level']==23 and
            q['requirements']['previous']==[66274] and q['rewards']['gil']==sheet['rewards']['gil']==238 and
            not q['rewards']['items'] and not q['rewards']['optionalItems'],'quest')
    require([script['defines'][k]['value'] for k in ('ACTOR0','ACTOR1','ACTOR2','ACTOR3','ENEMY0','QUESTBATTLE0',
            'TERRITORYTYPE0','QST_ACCEPT_CHECK')]==[1000590,1006199,1006201,1006203,4293402,13,232,66276],'roles')
    scenes={s['scene']:s['steps'] for s in script['scenes']}
    for scene,method in [(1,'QuestAccepted'),(2,'WalkOut'),(3,'LogMessage'),(6,'WalkOut'),
                         (8,'YesNoQuestBattle'),(11,'QuestReward'),(11,'QuestCompleted')]:
        require(any(p['method']==method for p in scenes[scene]),'scene '+str(scene))
    require(scenes[8][0]['args']==[dict(define='QUESTBATTLE0')],'prompt')
    require([[l['id'] for l in r['listeners'] if l['role']!='present'] for r in sheet['objectives']['sequences']]==
            [[1006199],[1006201,62],[1006201],[1006203],[1000590]],'listeners')
    guard,=q['steps'][2]['kills']
    p=guard['eventEnemy']['placement']
    require((guard['bnpcBaseId'],guard['bnpcNameId'],guard['eventEnemy']['levelRow'])==(62,59,4293402) and
            (p['territoryId'],p['levelId'],p['levelType'],p['object'])==(153,4293402,9,62) and
            p['position']==[-69.358,3.838,-34.245],'guard')
    q.update(sceneMapFile='trial/scenes/69398.json',sceneDispatch='inferred',gates=[],capabilities=[],
             trial=dict(switch='OF_QB13',eventEnemies=[guard],source='e27-gap-data-6, TC listeners and zone 153 layout',
                        unverified=['Guard timing','Sequence 4 actor and scene 8','Battle return and camera fades']))
    originals={it['headScene']:it for it in doc['interactions']}
    parts={s['scene']:s for it in doc['interactions'] for s in it['scenes']}
    actor,=[r['actor'] for r in doc['noScene'] if r['sequence']==4 and r['actor']['id']==1006203]
    doc['interactions']=[]
    for seq,npc,site,chain in [(0,1000590,1146551,[0,1]),(1,1006199,4250806,[2]),(2,1006201,4250811,[3]),
                               (3,1006201,4250811,[6]),(4,1006203,4250774,[8]),(255,1000590,1146551,[11])]:
        step,=[r for r in q['steps'] if r['seq']==seq]
        target,=step['targetEnpc']
        placed,=[r for r in layout['npcs'] if r['enpcBaseId']==npc and r['instanceId']==site]
        require(target['enpcBaseId']==npc and placed['levelRow']['row']==site,'NPC')
        target.update(territoryId=153,levelRow=site,position=placed['position'],evidence='client-layout')
        rule,=[r for r in step['interactions'] if r['actorId']==npc]
        require([r['scene'] for r in rule['playPlan']]==chain,'scene dispatch')
        step.update(interactions=[rule],targetEobj=[])
        if seq==2:
            step.update(type='station-proof',kills=[])
        if seq==4:
            require(rule['startsQuestBattle']['questBattleId']==13,'prompt binding')
            step.update(type='quest-battle',questBattleId=13)
            rule.update(completesStep=False,confidence='inferred-listener')
            it=dict(sequence=4,actor=actor,trigger='talk',nextSequenceOnComplete=None,handsOverItems=False,
                    tradeItems=[],hasCutscene=False,alignCost=None,label='INFERRED. Victory only.')
        else:
            it=originals[chain[0]]
            require(it['actor']['id']==npc and it['sequence']==seq,'actor map')
        if seq in (3,4):
            it['basis']=[rule['e27']['basis']]
        rule['placement']=dict(territoryId=153,levelRow=site)
        it.update(stepType=step['type'],scenes=[parts[n] for n in chain],
                  needsFadeOrZoneMove=any(parts[n]['fadeOutWithoutFadeIn'] for n in chain))
        for key in ('headScene','playPlan','startsQuestBattle','completesStep','placement','confidence'):
            it[key]=rule[key]
        doc['interactions'].append(it)
    doc.update(noScene=[],alignCost=None,unusedScenes=[dict(scene=n,role='unassigned') for n in [4,5,7,9,10]],
               override='OPEN. Scene 6 exits. Scene 8 inferred on ACTOR3. Timing of alternate message 4 unknown.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True,stepsWithOrderDpOnly=[],stepsWithoutMapping=[])
    nxt=read('e27-gap-order-3/66050.json')['definition']
    duty,=nxt['instances']
    require(nxt['requirements']['previous']==[69398] and nxt['issuer']['levelRow']==1146551 and
            nxt['issuer']['enpcBaseId']==1000590 and (duty['cfcId'],duty['territoryId'],duty['levelRequired'])==
            (1,1039,24),'next quest')
    return {'trial/69398.json':q,'trial/scenes/69398.json':doc,'../quest-battles/instance-qb13.json':battle()}

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    check=parser.parse_args().check
    for name,value in build().items():
        path=QUESTS/name
        text=json.dumps(value,ensure_ascii=False,indent=1)+'\n'
        if check:
            require(path.read_text(encoding='utf8')==text,'stale '+name)
        else:
            path.write_bytes(text.encode())
    print('PASS 69398 guard, pursuit, QB13 with 2+3 adapted allies, report and 66050. Scene timing and return OPEN.')
