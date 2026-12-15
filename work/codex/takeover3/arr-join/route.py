"""Offline validation and explicit export of the 66335 join and 66337 manor trial."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS=Path(__file__).resolve().parents[4]/'data/original-client/quests'


def read(path):
    return json.loads((QUESTS/path).read_bytes())


def require(ok,label):
    if not ok:
        raise ValueError('join: '+label)


def handoff(defs):
    gate=defs[66335]['requirements']
    sheet=read('../../story/msq/quests/66335.json')['requirements']
    require(sorted(gate['previous'])==sorted(q['id'] for q in sheet['previousQuests'])==[66322,66323] and
            gate['previousJoin']==sheet['previousQuestJoinMeaning']=='all','dual prerequisite')
    require(all(defs[q]['requirements']['previous']==[69400] for q in gate['previous']),'parallel branches')
    for completed,ready in [([],False),([66322],False),([66323],False),([66323,66322],True)]:
        require(all(q in completed for q in gate['previous'])==ready,'join truth table')
    middle=read('trial/66336.json')
    require(middle['questId']==66336 and middle['requirements']['previous']==[66335] and
            defs[66337]['requirements']['previous']==[66336] and
            [r['id'] for r in read('../../story/msq/quests/66337.json')['requirements']['previousQuests']]==[66336]
            and any(q['questId']==66052 and q['requirements']['previous']==[66337]
                    for q in read('playable.json')['quests']),'manor prerequisites')
    require([(st['seq'],i['actorId'],[p['scene'] for p in i['playPlan']]) for st in middle['steps']
             for i in st['interactions']]==[(0,1002780,[0,1]),(1,1000100,[2,3]),(2,1000146,[4,5]),
                                            (3,1000248,[6,7]),(255,1006263,[8,9])],'66336 handoff')
    for st in middle['steps'][1:]:
        rule,=st['interactions']
        item,=rule['tradeItems']
        require(rule['handsOverItems'] and (item['eventItemId'],item['count'])==(2000630,1),'button')


def recovery(q,doc,lua,scenes):
    require([lua['defines'][k]['value'] for k in ('ACTOR0','ACTOR1','ACTOR2','EVENTRANGE0','ENEMY0','EOBJECT0',
            'ITEM0')]==[1006240,1007541,1002780,4299594,4299601,2002462,2000861],'investigation actors')
    require([(s['seq'],s['type']) for s in q['steps']]==[(0,'accept'),(1,'kill'),(255,'report')],'search route')
    require(any('== SEQ_1 and p4 == EVENTRANGE0' in p.get('condition','') and p['args']==[True]
                for p in lua['hooks']['IsAcceptEvent']['steps']) and
            scenes[2][0]['method']=='ScenarioMessage' and 'IsBattleNpcTriggerOwner' in scenes[2][0]['condition']
            and scenes[3][0]['method']=='ScenarioMessage' and
            scenes[3][0]['condition']==scenes[3][1]['condition']=='p1:GetQuestUI8AL(p0:GetQuestId()) < 1',
            'range cue and recovery gate')
    ring,=[r for r in read('range-triggers.json')['rows'] if r['questId']==66335]
    require((ring['seq'],ring['levelRow'],ring['territory'],ring['shape'],ring['eventType'],ring['serverEffect'])==
            (1,4299594,154,'level-only',10,'none') and ring['matrix'] is None and
            ring['centre']==[-302.319,-51.323,330.458] and ring['levelRadius']==3.783,'Level trigger')
    _,stage,report=q['steps']
    enemy,=stage['kills']
    p=enemy['eventEnemy']['placement']
    require((enemy['eventEnemy']['levelRow'],enemy['bnpcBaseId'],enemy['bnpcNameId'])==(4299601,182,207)
            and (p['levelId'],p['territoryId'],p['levelType'],p['object'])==(4299601,154,9,182) and
            dist(ring['centre'],p['position'])<ring['levelRadius'],'enemy')
    group,=[g for g in read('../spawns/154.json')['separate']['legacyQuest']
            if any(x['instanceId']==4299601 for x in g['points'])]
    point,=[x for x in group['points'] if x['instanceId']==4299601]
    name=group['bnpcName']
    require(group['layer']=='QST_GaiUsa904' and group['bnpcBase']['value']==182 and
            name['id']['value']==207 and name['id']['tier']=='legacy_layout_candidate' and
            name['tcName']['tier']=='client_sheet' and name['tcName']['value']==enemy['name'] and
            point['level']==29 and dist(point['position'],p['position'])<.01,'legacy candidate')
    enemy.update(nameEvidence='legacy_layout_candidate',nameLabel='TC Level and text, legacy name mapping and level.')
    # Only ACTOR1 is an area target. EOBJECT0 is present but explicitly untargetable.
    sheet=read('../../story/msq/quests/66335.json')
    listeners,=[v['listeners'] for v in sheet['objectives']['sequences'] if v['seq']==1]
    require([(r['id'],r['role'],r['todoIndex']) for r in listeners]==[
            (5000000,'enemy-group',255),(1007541,'area-target',0),(182,'enemy',255),(2002462,'present',255)],
            'recovery target role')
    require(any(r['args']==[False] and r.get('condition','').endswith('== SEQ_1 and p2:GetBaseId() == EOBJECT0')
                for r in lua['hooks']['IsTargetingPossible']['steps']) and
            any(r['args']==[True] and r.get('condition','').endswith('and p3 == ACTOR1')
                for r in lua['hooks']['IsAcceptEvent']['steps']),'NPC only')
    actor,=[r for r in sheet['scriptActors'] if r['id']==1007541]
    site,=actor['placementCandidates']
    npc,=[r for r in read('../npcs/154.json')['npcs'] if r['instanceId']==4300021 and r['enpcBaseId']==1007541]
    require((site['levelId'],site['territoryId'],site['levelType'],site['object'])==(4300021,154,8,1007541) and
            dist(npc['position'],site['position'])<.01 and dist(npc['position'],ring['centre'])<ring['levelRadius']
            and any(h.get('questId')==66335 for h in npc['handlers']),'NPC layout and handler')
    cue,access=stage['interactions']
    require((cue['headScene'],access['headScene'])==(2,3) and
            [r['method'] for r in scenes[3]]==['ScenarioMessage','return','return'] and
            not scenes[3][-1]['args'] and not scenes[3][-1].get('condition'),'access return')
    cue.update(actorId=5000000,actorName=None,trigger='range',confidence='inferred-range')
    access.update(actorId=1007541,actorName=npc['name'],trigger='talk',confidence='inferred-listener')
    for rule in (cue,access):
        it,=[r for r in doc['interactions'] if r['headScene']==rule['headScene']]
        it.update(actor=dict(id=rule['actorId'],name=rule['actorName'],define='EVENTRANGE0' if rule is cue else 'ACTOR1',
                             listenerKind='range' if rule is cue else 'npc',listenerRow=0 if rule is cue else 1),
                  trigger=rule['trigger'],confidence=rule['confidence'],
                  basis=['INFERRED: range warning 2, ACTOR1 checks UI8AL in scene 3. EOBJECT0 untargetable.'])
    doc['noScene']=[r for r in doc['noScene'] if r['actor']['id']!=5000000]
    stage.update(type='station-proof',kills=[],eventRange=ring,targetEobj=[])
    require(not any(r['actor']['id']==2002462 for r in doc['interactions']),'no EObj interaction')
    trade,=[v for v in lua['hooks']['GetNpcTradeItemInfo']['steps'] if v['args']]
    require(trade['condition'].endswith('p2 == SEQ_FINISH and p3 == ACTOR2') and
            trade['args']==[dict(expr='{1={1=ITEM0, 2=1, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]')] and
            any(s['method']=='NpcTrade' for s in scenes[7]),'one recovery item')
    rule,=report['interactions']
    gate=rule['playPlan'][1]
    require(rule['confidence']=='structure' and rule['handsOverItems'] and gate['playAfter']==7 and
            (gate['when']['returnIndex'],gate['when']['op'],gate['when']['value'])==(0,'==',1),'handover')
    item,=rule['tradeItems']
    require(item['eventItemId']==2000861,'item')
    item['count']=1
    vars_row,=[r for r in read('quest-vars.json')['quests'] if r['questId']==66335]
    require([(r['seq'],i['eventItemId'],i['var'],i['seed']) for r in vars_row['seqs'] for i in r['items']]==
            [(1,2000861,'UI8BH',None),(255,2000861,'UI8BH',1)],'report seed')
    return dict(switch='OF_FLOATING',requires='OF_QUEST_TRIAL=66322,66323,66335',eventEnemies=[enemy],
                contract=['Both parallel reports required. Enter range 4299594, defeat 4299601, recover via 1007541 at 4300021 on same life.',
                          'Scene 3 checks UI8AL. An empty return alone is insufficient. Trade one 2000861.'],
                unverified=['NPC recovery via ACTOR1 uses inferred scene 3.',
                            'Trigger shape and warning dispatch','Nameplate and separate recovery timing'])


def manor(q,doc,lua,scenes):
    require([lua['defines'][k]['value'] for k in ('ACTOR0','ACTOR2','TERRITORYTYPE0','EOBJECT0','INSTANCEDUNGEON0',
            'CUT_SCENE_01')]==[1006263,1006688,148,2001999,6,370],'manor actors')
    require([(s['seq'],s['type']) for s in q['steps']]==[(0,'accept'),(1,'interact-eobj'),(2,'instance-entry'),
            (3,'instance-entry'),(4,'talk'),(255,'report')],'manor steps')
    require(any(s['method']=='LogMessageContentOpen' and s['args']==[dict(define='INSTANCEDUNGEON0')]
                for s in scenes[3]) and [s['cutsceneIds'] for s in scenes[4] if s['method']=='PlayCutScene']==[[370]],
            'unlock and return')
    gate,=q['steps'][1]['targetEobj']
    row,=[v for v in read('../npcs-additions/148.json')['levelOnlyEobjs'] if v['eobjBaseId']==2001999]
    require(gate['levelRow']==row['levelRow']==4273865 and gate['territoryId']==148 and
            dist(row['position'],gate['position'])<.01 and
            not any(x['eobjBaseId']==2001999 for x in read('../npcs/148.json')['eobjs']),'manor Level gate')
    gate.update(layoutInstanceId=4273865,yaw=0.0,layer=None,evidence='TC Level. Layout ID and yaw inferred.')
    instance,=q['instances']
    source=read('../duties/cfc-6.json')
    duty=source['duty']
    require((instance['cfcId'],instance['territoryId'],instance['levelRequired'])==(6,1040,28) and
            (duty['cfc'],duty['territoryType'],duty['unlock']['msqQuest']['id'],duty['totalPlayers'])==
            (6,1040,66337,4),'CFC')
    boss,=source['bosses']
    group,=[g for g in read('../spawns/encounters/1040.json')['ambient']
            if any(v['instanceId']==3632938 for v in g['points'])]
    require((boss['role'],boss['bnpcNameId'],group['bnpcName']['id']['value'],group['bnpcBase']['value'])==
            ('final',422,422,255) and 255 in boss['placementBaseCandidates'] and '14504' in boss['observedBases'],
            'review conflicting manor bases')
    q['steps'][2]['dutyClearCfcId']=6
    q['steps'][3].update(type='station-proof',dutyClearCfcId=0,arrivalTerritory=148)
    require([s['seq'] for s in q['steps'] if s.get('dutyClearCfcId')]==[2],'single clear')
    return dict(switch='OF_DUTY_MANOR_TRIAL',requires='OF_QUEST_TRIAL=66336,66337',
                contract=['Gate 4273865 before CFC 6. Confirm scene 4 in zone 148 after clear, then talk in zone 133.'],
                unverified=['Gate layout and yaw fallback','Return timing and cutscene 370',
                            'Boss 422 candidate base 255 conflicts with observed base 14504. No spawn override.'])


def build():
    defs={q['questId']:q for q in read('definitions-e25d.json')['quests'] if q['questId'] in (66322,66323,66335,66337)}
    handoff(defs)
    result={}
    for qid,gil,items,route in [
        (66335,2297,[],[(0,1006240,154,4256812,[0,1]),(1,5000000,154,4299594,[2]),
                       (1,1007541,154,4300021,[3]),(255,1002780,154,3656535,[7,8])]),
        (66337,0,[(31332,1)],[(0,1006263,133,4258824,[0,1]),(1,2001999,148,4273865,[3]),
                                (3,5020000,148,None,[4]),(4,1006263,133,4258824,[5]),(255,1006688,212,4259223,[6])])]:
        q=defs[qid]
        lua=read(f'../../story/scenes/{qid}.json')
        sheet=read(f'../../story/msq/quests/{qid}.json')
        doc=read(f'scenes/{qid}.json')
        require(qid==sheet['id']==lua['questId']==doc['questId'] and q['level']==28,'identity')
        for r in (q['rewards'],sheet['rewards']):
            require(r['gil']==gil and [(x['itemId'],x['count']) for x in r['items']]==items and not r['optionalItems'],'reward')
        scenes={v['scene']:v['steps'] for v in lua['scenes']}
        require(any(v['method']=='QuestAccepted' for v in scenes[1]) and
                {'QuestReward','QuestCompleted'}.issubset({v['method'] for v in scenes[route[-1][-1][-1]]}),'report')
        trial=(recovery if qid==66335 else manor)(q,doc,lua,scenes)
        require(len(doc['interactions'])==len(route)==sum(len(st['interactions']) for st in q['steps']),'route length')
        for it,(seq,actor,zone,site,chain) in zip(doc['interactions'],route):
            step,=[s for s in q['steps'] if s['seq']==seq]
            rule,=[v for v in step['interactions'] if v['actorId']==actor]
            require(it['sequence']==seq and it['actor']['id']==actor and rule['playPlan']==it['playPlan'] and
                    [r['scene'] for r in it['scenes']]==chain==[r['scene'] for r in rule['playPlan']],'scene mapping')
            if actor<2000000:
                npc,=[v for v in read(f'../npcs/{zone}.json')['npcs'] if v['instanceId']==site and v['enpcBaseId']==actor]
                target,=step['targetEnpc']
                if actor==1007541:
                    target.update(territoryId=zone,levelRow=site,position=npc['position'],yaw=npc['yaw'],
                                  layer=npc['layer'],evidence='client-layout')
                require((target['enpcBaseId'],target['territoryId'],target['levelRow'])==(actor,zone,site) and
                        dist(npc['position'],target['position'])<.01,'NPC site')
            if site:
                rule['placement']=it['placement']=dict(territoryId=zone,levelRow=site)
            else:
                require(rule['hasCutscene'] and it['scenes'][0]['cutscenes'][0]['id']==370,'arrival scene')
                it['arrivalTerritory']=zone
            if step['type']=='station-proof':
                require(not rule['completesStep'],'scene alone cannot complete')
            it.update(stepType=step['type'],tradeItems=rule['tradeItems'])
        for row in doc['noScene']:
            step,=[s for s in q['steps'] if s['seq']==row['sequence']]
            row['stepType']=step['type']
        q.update(sceneMapFile=f'trial/scenes/{qid}.json',gates=[],capabilities=[],sceneDispatch='inferred',trial=trial)
        doc.update(override='Trial. Host receipts required. Inferred dispatch and placement remain OPEN.')
        doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
        result[f'trial/{qid}.json']=q
        result[f'trial/scenes/{qid}.json']=doc
    return result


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
    print('PASS 66322+66323 join, 66335 NPC recovery, 66336 trades, 66337 CFC 6, 66052 handoff. Live OPEN.')
