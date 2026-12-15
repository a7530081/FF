"""Rebuild the opt-in 66318 trial from the local Wilred and QB58 evidence."""
import argparse
from math import dist
import json
from pathlib import Path

QUESTS=Path(__file__).resolve().parents[4]/'data/original-client/quests'


def read(path):
    return json.loads((QUESTS/path).read_bytes())


def require(ok,label):
    if not ok:
        raise ValueError('wilred: '+label)


def battle():
    data=read('../../../work/codex/takeover3/arr-city-rules/qb58-trial.json')
    b,=data['battles']
    raw=read('../quest-battles/58.json')
    encounter=read('../encounters/e28-arr-qb/qb-58.json')
    require((b['questId'],b['questBattleId'],b['territoryTypeId'],b['hostTerritoryId'],b['cfc'],
             b['levelSync'],b['promptSeq'],b['battleSeq'],b['promptScene'],b['start']['levelRow'])==
            (66318,58,306,146,353,31,3,3,13,4251826) and raw['resultSequence'] is None,'instance')
    roster=[(4252035,1977,2067),(4252772,1978,253),(4252773,1978,253),(4252774,1978,253),
            (4252775,1980,245),(4252776,1980,245),(4252781,1978,253),(4252782,1978,253),
            (4252783,1980,245),(4252784,1980,245),(4252785,1981,1126),(4252786,1729,2068),
            (4252787,1729,2068),(4252788,1730,2202),(4252789,1730,2202),(4252790,1979,249)]
    require(len(b['enemies'])==len(raw['enemies']['layout'])==16,'enemy count')
    waves=[[],[],[]]
    for i,(e,(site,base,name)) in enumerate(zip(b['enemies'],roster)):
        p,=[r for r in raw['enemies']['layout'] if r['levelRow']==site]
        wave=1 if i<6 else 2 if i<11 else 3
        require((e['levelRow'],e['bnpcBaseId'],e['wave'])==(site,base,wave) and
                (p['territoryTypeId'],p['levelType'])==(306,9) and
                all(e[k]==p[k] for k in ('param','wave','position','yaw','bnpcBaseId')) and
                e['candidate']['bnpcNameId']==p['nameCandidate']['bnpcNameId']==name and
                e['candidate']['name']==p['nameCandidate']['displayNameTC'],'enemy '+str(site))
        if site==4252790:
            require(e['status']=='candidate' and e['bnpcNameId'] is None,'candidate must stay unbound')
        else:
            require(e['status']=='bound' and e['bindingLevel']=='data' and e['bnpcNameId']==name,'bound enemy')
        waves[wave-1].append(e['param'])
    require(len(set(sum(waves,[])))==16,'unique wave members')
    party=[]
    for site,base,name,role in [(4251863,1984,2071,'damage'),(4251864,1985,2072,'damage'),
                                 (4251867,1986,2072,'damage'),(4251873,1982,2069,'tank'),(4251874,1983,2070,'healer')]:
        p,=[r for r in raw['allies']['layout'] if r['levelRow']==site]
        a,=[r for r in encounter['separate']['allies'] if r['levelRow']==site]
        require((p['territoryTypeId'],p['levelType'],p['bnpcBaseId'],p['wave'])==(306,9,base,None) and
                (a['status'],a['role'],a['bnpcBaseId'],a['bnpcNameId'])==('bound','ally',base,name) and
                p['position']==a['position'] and p['param']==a['param'] and
                (p['nameCandidate']['bnpcNameId'],p['nameCandidate']['displayNameTC'])==(name,a['name']),'ally')
        party.append(dict(param=p['param'],levelRow=site,bnpcBaseId=base,bnpcNameId=name,name=a['name'],
                          role=role,wave=1,position=p['position'],yaw=p['yaw'],nameplateCheck='OPEN',
                          evidenceTier=p['nameCandidate']['tier'],encounterStatus=a['status']))
    require(b['promptActors'][0]['id']==1006230 and raw['entry']['promptScene']==13,'prompt')
    b['promptActors'][0].update(levelRow=4253834)
    b.update(promptStepType='quest-battle',promptTargets=dict(npcs=[1006230],eobjs=[]),requestKind=10,
             resultSequence=255,waive=True,scriptWaves=waves,scriptAllies=party,protectedAllyLevelRow=4251863,
             sequenceBasis='INFERRED: 3 to 255 only after victory. No result listener. Scene 13 lacks speaker.',
             waveBasis='Adapted 6/5/5 by param. Enemy 4252790 is candidate only. Timing OPEN.',
             allyBasis='Protect Wilred per QIB_TODO001. Five allies start in wave 1. Roles, timing and defeat rules adapted.')
    b['sources'].extend(['data/original-client/encounters/e28-arr-qb/qb-58.json','work/e26/plan/questbattle-enemies.md'])
    return dict(data,generatedBy='work/codex/takeover3/arr-wilred/route.py from qb58-trial.json',
                switch='Trial only. OF_QB58=1 plus OF_QB58_NAMES=candidate. Level 4252790 remains unbound.')


def build():
    q,=[r for r in read('definitions-e25d.json')['quests'] if r['questId']==66318]
    doc=read('scenes/66318.json')
    lua=read('../../story/scenes/66318.json')
    sheet=read('../../story/msq/quests/66318.json')
    layout=read('../npcs/146.json')
    require(q['questId']==doc['questId']==lua['questId']==sheet['id']==66318 and q['level']==27 and
            q['requirements']['previous']==[66314] and [s['seq'] for s in q['steps']]==[0,1,2,3,255],'quest')
    for r in (sheet['rewards'],q['rewards']):
        require(r['gil']==0 and [(v['itemId'],v['count']) for v in r['items']]==[(5786,3)] and
                [(v['itemId'],v['count']) for v in r['optionalItems']]==[(4552,3),(4555,3),(4582,3),(4583,3)],'rewards')
    defs={k:v.get('value') for k,v in lua['defines'].items()}
    require([defs[k] for k in ('ACTOR0','ACTOR5','ITEM0','ITEM1','SEQ_0_ACTOR0_LQ','QUESTBATTLE0','TERRITORYTYPE0')]
            ==[1006215,1006230,2000974,2000973,90,58,306],'constants')
    scenes={r['scene']:r['steps'] for r in lua['scenes']}
    for scene,method in [(0,'QuestOffer'),(90,'QuestAccepted'),(10,'NpcTrade'),(13,'YesNoQuestBattle'),
                         (22,'QuestReward'),(22,'QuestCompleted')]:
        require(any(p['method']==method for p in scenes[scene]),'scene '+str(scene))
    require(doc['sapphireReferenceChain']['0']==[90] and scenes[13][0]['args']==[dict(define='QUESTBATTLE0')] and
            any(p.get('speakerKey')=='BERTLIANA' for p in scenes[12]),'prompt conflict')
    hooks=lua['hooks']
    require(hooks['GetTodoArgs']['steps'][1]['args']==[dict(expr='p1:GetQuestUI8AH(p0:GetQuestId())'),5],'total')
    trade,=[r for r in hooks['GetNpcTradeItemInfo']['steps'] if r['args']]
    require(trade['condition'].endswith('p2 == SEQ_2 and p3 == ACTOR0') and
            trade['args'][0]['expr'].count('2=1, 3=false')==2 and
            all(k in trade['args'][0]['expr'] for k in ('1=ITEM0','1=ITEM1')),'both items')
    for i,(dagger,mapvar) in enumerate([('UI8DH','UI8DL'),('UI8BH','UI8BL')]):
        args=hooks['GetEventItems']['steps'][i]['args']
        require([(p['define'],v['expr']) for p,v in zip(args[::3],args[1::3])]==
                [('ITEM1',f'p1:GetQuest{dagger}(p0:GetQuestId())'),('ITEM0',f'p1:GetQuest{mapvar}(p0:GetQuestId())')],
                'item slots')
    offer,clues,delivery,prompt,report=q['steps']
    clues.update(type='station-proof')
    clues['todos'][0]['qty']=5
    require(clues['todos'][0]['counter']=='UI8AH' and clues['todos'][0]['counterMax']==5,'clues')
    sites={1006215:4251866,1006225:4253205,1007616:4322405,1007617:4322409,2001980:4272326,
           2001981:4272327,1006230:4253834}
    flags=['UI8AL','UI8BH','UI8BL','UI8CH','UI8CL']
    actors=[1006225,1007616,1007617,2001980,2001981]
    for i,actor in enumerate(actors):
        key=f'ACTOR{i+1}' if i<3 else f'EOBJECT{i-3}'
        require(defs[key]==actor and any(f'and p3 == {key} and 1 <= p1:GetQuest{flags[i]}' in v.get('condition','')
                and v['args']==[False] for v in hooks['IsAcceptEvent']['steps']),'clue '+key)
    require([n['enpcBaseId'] for n in clues['targetEnpc']]+[v['eobjId'] for v in clues['targetEobj']]==actors,'targets')
    for obj in clues['targetEobj']:
        site=sites[obj['eobjId']]
        p,=[r for r in layout['eobjs'] if r['instanceId']==site and r['eobjBaseId']==obj['eobjId']]
        require(p['layer']=='QST_GaiUsa709','clue layer')
        obj.update(territoryId=146,levelRow=site,layoutInstanceId=site,position=p['position'],yaw=p['yaw'],
                   layer=p['layer'],evidence='client-layout')
    prompt.update(type='quest-battle',questBattleId=58,targetEobj=[])
    original=doc['interactions']
    doc['interactions']=[]
    for st,targets in [(offer,[1006215]),(clues,actors),(delivery,[1006215]),(prompt,[1006230]),(report,[1006215])]:
        for target in st['targetEnpc']:
            npc=target['enpcBaseId']
            p,=[r for r in layout['npcs'] if r['instanceId']==sites[npc] and r['enpcBaseId']==npc]
            require(npc in targets,'target NPC')
            target.update(territoryId=146,levelRow=sites[npc],position=p['position'],evidence='client-layout')
        st['interactions']=[r for r in st['interactions'] if r['actorId'] in targets]
        require([v['actorId'] for v in st['interactions']]==targets,'actor order')
        for rule in st['interactions']:
            actor=rule['actorId']
            it,=[r for r in original if r['sequence']==st['seq'] and r['actor']['id']==actor]
            if st is offer:
                rule['playPlan'].append(dict(scene=90,playAfter=0,when=dict(returnIndex=0,op='==',value=1)))
                summary=dict(scene=90,offer=False,accepted=True,reward=False,completed=False)
                st['scenes'].append(summary)
                it['scenes'].append(dict(summary,role='accepted',isCutscene=False,cutscenes=[],hasFade=True,
                    fadeOutWithoutFadeIn=False,returns=[dict(cond=None,args='[]')],handsOverItems=False,
                    startsQuestBattle=None,speakers=sorted({v['speakerKey'] for v in scenes[90] if v.get('speakerKey')}),
                    talkLines=sum(v['method']=='Talk' for v in scenes[90]),empty=False))
            if st is delivery:
                gate=rule['playPlan'][1]
                require(rule['handsOverItems'] and gate['playAfter']==10 and gate['when']['returnIndex']==0
                        and gate['when']['value']==1 and gate['when']['op']=='==' and
                        sorted(x['eventItemId'] for x in rule['tradeItems'])==[2000973,2000974],'delivery')
                for item in rule['tradeItems']:
                    item['count']=1
            if st is prompt:
                require(rule['startsQuestBattle']['questBattleId']==58,'QB58')
                rule.update(headScene=13,playPlan=[dict(scene=13,playAfter=None,when=None)],confidence='inferred-listener')
                it.update(scenes=[v for v in it['scenes'] if v['scene']==13],
                          basis=['Scene 12 speaks as Bertliana. Only scene 13 asks to enter QB58.'])
            if st is clues or st is prompt:
                rule['completesStep']=False
                it['nextSequenceOnComplete']=None
            rule['placement']=dict(territoryId=146,levelRow=sites[actor])
            for key in ('playPlan','headScene','tradeItems','placement','confidence','completesStep'):
                it[key]=rule[key]
            it['stepType']=st['type']
            require([v['scene'] for v in it['scenes']]==[v['scene'] for v in rule['playPlan']],'plan')
            doc['interactions'].append(it)
    require([[p['scene'] for p in it['scenes']] for it in doc['interactions']]==
            [[0,90],[2],[3],[4],[5],[6],[10,11],[13],[22]],'sequence')
    used={p['scene'] for it in doc['interactions'] for p in it['scenes']}
    doc.update(override='Trial. Five distinct receipts, trade then prompt. Scene 12 unassigned pending confirmation.',
               unusedScenes=[dict(scene=n,role='unassigned') for n in sorted(set(scenes)-used)])
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
    q.update(sceneMapFile='trial/scenes/66318.json',sceneDispatch='inferred',gates=[],capabilities=[],
             trial=dict(switch='OF_QB58',requires='OF_QUEST_TRIAL=66318 and OF_QB58_NAMES=candidate',
                        source='definitions-e25d, TC listeners, zone 146 layout and static scene roles',
                        unverified=['Scene 12 actor, scene 13 entry and result','Enemy 4252790 name and ally timing']))
    return {'trial/66318.json':q,'trial/scenes/66318.json':doc,'../quest-battles/instance-qb58.json':battle()}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--check',action='store_true')
    mode.add_argument('--write',action='store_true')
    args=parser.parse_args()
    for name,value in build().items():
        path=QUESTS/name
        blob=(json.dumps(value,ensure_ascii=False,indent=1)+'\n').encode()
        require(json.loads(blob)==value,'round trip '+name)
        if args.check:
            require(path.read_bytes()==blob,'stale '+name)
        elif args.write:
            path.write_bytes(blob)
    print('PASS 66318: five clues, two items, QB58 6/5/5 and five allies. 4252790 and live OPEN.')
