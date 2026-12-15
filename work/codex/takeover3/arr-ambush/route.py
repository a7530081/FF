"""Rebuild the opt-in 66050 trial from the local Toto-Rak evidence."""
import argparse
from math import dist
import json
from pathlib import Path

QUESTS=Path(__file__).resolve().parents[4]/'data/original-client/quests'


def read(path):
    return json.loads((QUESTS/path).read_bytes())


def require(ok,label):
    if not ok:
        raise ValueError('ambush: '+label)


def rescue():
    q,=[v for v in read('definitions-e25d.json')['quests'] if v['questId']==66311]
    doc=read('scenes/66311.json')
    lua=read('../../story/scenes/66311.json')
    sheet=read('../../story/msq/quests/66311.json')
    layout=read('../npcs/153.json')
    playable={v['questId']:v for v in read('playable.json')['quests']}
    require(q['questId']==doc['questId']==lua['questId']==sheet['id']==66311 and q['level']==27 and
            q['requirements']['previous']==[66310] and 66310 in playable and
            playable[66312]['requirements']['previous']==[66311],'handoff')
    for r in (q['rewards'],sheet['rewards']):
        require(r['gil']==0 and [(v['itemId'],v['count']) for v in r['items']]==[(21800,1)] and
                [(v['itemId'],v['count']) for v in r['optionalItems']]==[(27667,1),(3808,1),(5825,1)],'reward')
    require([lua['defines'][k]['value'] for k in ('ACTOR0','ACTOR1','ACTOR2','ENEMY0')]==
            [1000332,1006219,1006679,4278416],'definitions')
    require([(v['seq'],[x['id'] for x in v['listeners']]) for v in sheet['objectives']['sequences']]==
            [(1,[1006219]),(2,[1000332]),(3,[1006679,1909]),(4,[1006679]),(255,[1000332])],'listener order')
    scenes={s['scene']:s['steps'] for s in lua['scenes']}
    require(any(r['method']=='QuestAccepted' for r in scenes[0]) and
            any(r['method']=='LogMessage' and 'IsBattleNpcOwner' in r['condition'] for r in scenes[3]) and
            any(r['method']=='ScenarioMessage' for r in scenes[3]) and any(r['method']=='Talk' for r in scenes[4]) and
            {'QuestReward','QuestCompleted'}.issubset({r['method'] for r in scenes[5]}),'warning, rescue and report')
    stage=q['steps'][3]
    enemy,=stage['kills']
    level=enemy['eventEnemy']['placement']
    require(stage['type']=='kill' and (enemy['eventEnemy']['levelRow'],enemy['bnpcBaseId'],enemy['bnpcNameId'])
            ==(4278416,1909,2001) and (level['levelId'],level['levelType'],level['territoryId'],level['object'])==
            (4278416,9,153,1909) and sheet['objectives']['sequences'][2]['listeners'][1]['layoutInstanceId']==4278416,
            'event enemy')
    group,=[g for g in read('../spawns/153.json')['separate']['legacyQuest']
            if any(p['instanceId']==4278416 for p in g['points'])]
    point,=[p for p in group['points'] if p['instanceId']==4278416]
    name=group['bnpcName']
    require(group['layer']=='QST_GaiUsa702' and group['bnpcBase']['value']==1909 and
            name['id']['value']==2001 and name['id']['tier']=='legacy_layout_candidate' and
            name['tcName']['tier']=='client_sheet' and name['tcName']['value']==enemy['name'] and
            point['level']==27,'legacy identity candidate')
    offset=dist(point['position'],level['position'])
    require(3.2<offset<3.3,'review changed legacy offset')
    enemy.update(nameEvidence='legacy_layout_candidate',nameLabel='TC Level position and TC text. NameId and level '
                 'inferred from legacyQuest matching instance and base. Nameplate OPEN.',legacyPositionDelta=round(offset,3))
    stage.update(type='station-proof',kills=[])
    require(len(q['steps'])==len(doc['interactions'])==6,'step count')
    for scene,(seq,actor,site) in enumerate([(0,1000332,2366523),(1,1006219,4255714),(2,1000332,2366523),
                                           (3,1006679,4255747),(4,1006679,4255747),(255,1000332,2366523)]):
        step=q['steps'][scene]
        it=doc['interactions'][scene]
        target,=step['targetEnpc']
        rule,=step['interactions']
        npc,=[n for n in layout['npcs'] if n['enpcBaseId']==actor and n['instanceId']==site]
        require(step['seq']==it['sequence']==seq and target['enpcBaseId']==rule['actorId']==it['actor']['id']==actor
                and rule['headScene']==it['headScene']==scene and rule['playPlan']==it['playPlan'] and
                [s['scene'] for s in it['scenes']]==[scene]==[s['scene'] for s in rule['playPlan']],'scene plan')
        if step is stage:
            require(dist(npc['position'],level['position'])<10,'ambush proximity')
            target.update(territoryId=153,levelRow=site,position=npc['position'],evidence='client-layout')
            rule['completesStep']=False
            it.update(completesStep=False,nextSequenceOnComplete=None)
        require(target['territoryId']==153 and target['levelRow']==site and
                dist(npc['position'],target['position'])<.01,'NPC placement')
        rule['placement']=it['placement']=dict(territoryId=153,levelRow=site)
        it['stepType']=step['type']
    for row in doc['noScene']:
        if row['sequence']==3:
            row['stepType']='station-proof'
    q.update(sceneMapFile='trial/scenes/66311.json',sceneDispatch='inferred',gates=[],capabilities=[],
             trial=dict(switch='OF_AMBUSH',requires='OF_QUEST_TRIAL=66311',eventEnemies=[enemy],
                        source='definitions-e25d, TC Level, zone 153 layout, legacyQuest and static scene roles',
                        contract=['Talk 1006679 at 4255747 once. Defeat live 1909 at 4278416 before scene 4.',
                                  'Talk again after rescue before reporting to 1000332.'],
                        unverified=['Spawn timing and nameplate','Rescue camera and fade']))
    doc.update(override='Trial. Guard repeat interaction during ambush. Only confirmed defeat unlocks scene 4.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
    return {'trial/66311.json':q,'trial/scenes/66311.json':doc}


def wilred():
    definitions=read('definitions-e25d.json')['quests']
    q,=[v for v in definitions if v['questId']==66314]
    doc=read('scenes/66314.json')
    lua=read('../../story/scenes/66314.json')
    sheet=read('../../story/msq/quests/66314.json')
    layout=read('../npcs/146.json')
    legacy=read('../spawns/146.json')['separate']['legacyQuest']
    playable={v['questId']:v for v in read('playable.json')['quests']}
    require(q['questId']==doc['questId']==lua['questId']==sheet['id']==66314 and q['level']==27 and
            q['requirements']['previous']==[66313] and playable[66313]['requirements']['previous']==[66312],'route')
    nxt,=[v for v in definitions if v['questId']==66318]
    gate=read('../../story/msq/quests/66318.json')['requirements']
    require(nxt['requirements']['previous']==[r['id'] for r in gate['previousQuests']]==[66314] and
            gate['classJobLevel']==nxt['level']==27 and gate['classJobCategory']['id']==130 and
            not gate['questLock'] and not gate['acceptChecks'] and playable[66319]['requirements']['previous']==[66318]
            and (nxt['issuer']['enpcBaseId'],nxt['issuer']['levelRow'],nxt['issuer']['territoryId'])==
            (1006215,4251866,146),'66318 handoff')
    for row in (sheet['rewards'],q['rewards']):
        require(not row['items'] and row['gil']==0 and [(v['itemId'],v['count']) for v in row['optionalItems']]==
                [(3068,1),(3090,1),(3066,1),(5825,1)],'reward')
    require([lua['defines'][k]['value'] for k in ('ACTOR0','ACTOR1','ACTOR2','ENEMY0','ENEMY1')]==
            [1006226,1006228,1006215,4279871,4279874],'actors')
    scenes={s['scene']:s['steps'] for s in lua['scenes']}
    for scene,method in [(0,'QuestOffer'),(1,'QuestAccepted'),(2,'ScenarioMessage'),(3,'WalkOut'),
                         (4,'QuestReward'),(4,'QuestCompleted')]:
        require(any(s['method']==method for s in scenes[scene]),'scene '+str(scene))
    require(len(doc['interactions'])==len(q['steps'])==4,'step count')
    for step,it,(seq,actor,site,chain) in zip(q['steps'],doc['interactions'],[
            (0,1006226,4251868,[0,1]),(1,1006228,4253223,[2]),(2,1006228,4253223,[3]),(255,1006215,4251866,[4])]):
        npc,=[p for p in layout['npcs'] if p['instanceId']==site and p['enpcBaseId']==actor]
        target,=step['targetEnpc']
        rule,=step['interactions']
        require((target['territoryId'],target['enpcBaseId'],target['levelRow'])==(146,actor,site) and
                dist(npc['position'],target['position'])<.01,'NPC')
        require(step['seq']==it['sequence']==seq and rule['actorId']==it['actor']['id']==actor and
                rule['playPlan']==it['playPlan'] and [r['scene'] for r in it['scenes']]==chain==
                [r['scene'] for r in rule['playPlan']],'scene chain')
        rule['placement']=it['placement']=dict(territoryId=146,levelRow=site)
        if seq==1:
            require(step['type']=='kill','ambush')
            rule['completesStep']=False
            it.update(stepType='station-proof',completesStep=False,nextSequenceOnComplete=None)
    for row in doc['noScene']:
        if row['sequence']==1:
            row['stepType']='station-proof'
    stage=q['steps'][1]
    enemies=stage['kills']
    listeners,=[s['listeners'] for s in sheet['objectives']['sequences'] if s['seq']==1]
    pairs=[(2257,4279871),(2258,4279874)]
    require(len(enemies)==2 and [(r['id'],r.get('layoutInstanceId')) for r in listeners]==
            [(1006228,None)]+pairs,'distinct listeners')
    for enemy,(base,site) in zip(enemies,pairs):
        level=enemy['eventEnemy']['placement']
        require((enemy['eventEnemy']['levelRow'],enemy['bnpcBaseId'],enemy['bnpcNameId'])==(site,base,1984)
                and (level['levelId'],level['levelType'],level['territoryId'],level['object'])==(site,9,146,base)
                and dist(level['position'],stage['targetEnpc'][0]['position'])<10,'enemy placement')
        group,=[g for g in legacy if any(p['instanceId']==site for p in g['points'])]
        point,=[p for p in group['points'] if p['instanceId']==site]
        name=group['bnpcName']
        require(group['layer']=='QST_GaiUsa705' and group['bnpcBase']['value']==base and
                name['id']['value']==1984 and name['id']['tier']=='legacy_layout_candidate' and
                name['tcName']['tier']=='client_sheet' and name['tcName']['value']==enemy['name'] and
                point['level']==27 and dist(point['position'],level['position'])<.01,'legacy candidate')
        enemy.update(nameEvidence='legacy_layout_candidate',nameLabel='TC Level position and text. '
                     'NameId and level from matching legacyQuest instance and base. Nameplate OPEN.')
    stage.update(type='station-proof',kills=[])
    q.update(sceneMapFile='trial/scenes/66314.json',sceneDispatch='inferred',gates=[],capabilities=[],
             trial=dict(switch='OF_AMBUSH',requires='OF_QUEST_TRIAL=66314',eventEnemies=enemies,
                        source='definitions-e25d, TC Level, zone 146 layout and legacyQuest',
                        contract=['Talk to 1006228 at 4253223. Defeat both distinct attackers in either order.',
                                  'Require separate positive lives and placements. Talk again before reporting.'],
                        unverified=['Enemy nameplates and arrival timing','Wilred exit after rescue']))
    doc.update(override='Trial. Both defeats must precede scene 3. Name alone cannot identify a placement.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
    return {'trial/66314.json':q,'trial/scenes/66314.json':doc}


def build():
    return {**rescue(),**wilred()}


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
    print('PASS 66311 and 66314: rescue, legacy candidates 2001 and 1984, follow-up talk and rewards. Live OPEN.')
