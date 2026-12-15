"""Rebuild the opt-in 69410 chase trial from local ARR evidence."""
import argparse
from math import dist
import json
from pathlib import Path

QUESTS=Path(__file__).resolve().parents[4]/'data/original-client/quests'


def read(path):
    return json.loads((QUESTS/path).read_bytes())


def require(ok,label):
    if not ok:
        raise ValueError('chase: '+label)


def build():
    source=read('e27-gap-cap-3/69410.json')
    q=source['definition']
    doc=read('scenes/69410.json')
    lua=read('../../story/scenes/69410.json')
    sheet=read('../../story/msq/quests/69410.json')
    playable={v['questId']:v for v in read('playable.json')['quests']}
    require(q['questId']==doc['questId']==sheet['id']==lua['questId']==69410 and
            q['level']==50 and q['requirements']['categoryId']==142 and
            q['requirements']['previous']==[66711] and playable[66711]['requirements']['previous']==[70058] and
            playable[69411]['requirements']['previous']==[69410],'handoff')
    for row in (q['rewards'],sheet['rewards']):
        require(row['gil']==2642 and [(v['itemId'],v['count']) for v in row['items']]==[(6151,2)] and
                [(v['itemId'],v['count']) for v in row['optionalItems']]==[(4521,1),(4522,1),(4525,1),(5824,3)],
                'reward')
    defs=lua['defines']
    require([defs[k]['value'] for k in ('QST_ACCEPT_CHECK_01','QST_ACCEPT_CHECK_02','EVENTRANGE0','ENEMY0',
            'EOBJECT0','ACTOR7')]==[66712,66713,8308399,4500980,2002841,1007738],'script')
    scenes={v['scene']:v['steps'] for v in lua['scenes']}
    require(any(p['method']=='CancelEventScene' and 'IsQuestAccepted(QST_ACCEPT_CHECK_01)' in p.get('condition','')
                for p in scenes[0]),'active legacy quest conflict')
    require(any(p['method']=='QuestAccepted' for p in scenes[1]) and
            {'QuestReward','QuestCompleted'}.issubset({p['method'] for p in scenes[14]}),'offer/report')
    require(scenes[8][0]['args']==[dict(define='LOG_MSG_EVENT_POP_MESSAGE')] and
            'IsBattleNpcTriggerOwner' in scenes[8][0]['condition'] and
            scenes[10][0]['args']==[dict(define='EVENT_NOT_TALK')],'warning and denial')
    hooks=lua['hooks']['IsAcceptEvent']['steps']
    for name in ['EVENTRANGE0','ENEMY0']:
        require(any('== SEQ_5' in p.get('condition','') and p['condition'].endswith('p4 == '+name)
                    and p['args']==[True] for p in hooks),'range/enemy')
    require([(p['listener'],p['conditionType'],p['conditionValue'],p['actorSpawnSeq'],p['questUInt8A'])
             for p in source['listenersRaw'][6:8]]==[(5000000,3,8308399,5,10),(320,3,4500980,5,5)],'listener slots')
    ring,=[r for r in read('range-triggers.json')['rows'] if r['questId']==69410]
    require((ring['seq'],ring['territory'],ring['levelRow'],ring['eventType'],ring['shape'],ring['serverEffect'])==
            (5,137,8308399,10,'cylinder','none') and ring['layer']=='QST_XxaUse103' and
            ring['centre']==[26.998,54.107,486.18] and ring['matrix'][::5]==[7.5,2.0,7.5,1.0] and
            dist(ring['centre'],ring['matrix'][12:15])<.01,'range matrix')
    todo=sheet['objectives']['todos'][4]
    require(todo['levels']==[4500972] and todo['levelDetails'][0]['levelType']==51 and
            todo['targets'][1]['layoutInstanceId']==4500980,'map area is not the trigger')
    require([(r['seq'],r['type']) for r in q['steps']]==[(0,'accept'),(1,'talk'),(2,'talk'),(3,'talk'),
            (4,'talk'),(5,'kill'),(6,'talk'),(255,'report')],'steps')
    stage=q['steps'][5]
    enemy,=stage['kills']
    level=enemy['eventEnemy']['placement']
    require((level['levelType'],level['object'],level['levelId'],level['territoryId'])==(9,320,4500980,137) and
            (enemy['bnpcBaseId'],enemy['bnpcNameId'],enemy['eventEnemy']['levelRow'])==(320,687,4500980) and
            level['position']==[24.234,53.235,487.526],'enemy')
    group,=[g for g in read('../spawns/137.json')['separate']['legacyQuest']
            if any(p['instanceId']==4500980 for p in g['points'])]
    point,=[p for p in group['points'] if p['instanceId']==4500980]
    name=group['bnpcName']
    require(group['layer']=='QST_GaiUse103' and group['bnpcBase']['value']==320 and
            name['id']['value']==687 and name['id']['tier']=='legacy_layout_candidate' and
            name['tcName']['tier']=='client_sheet' and name['tcName']['value']==enemy['name'] and
            point['level']==50 and dist(point['position'],level['position'])<.01,'legacy spawn')
    enemy.update(nameEvidence='legacy_layout_candidate',nameLabel='TC Level and name text. Same placement and base '
                 'on legacy GaiUse103, not XxaUse103. NameId 687 and level 50 remain candidates.')
    layouts={z:read(f'../npcs/{z}.json') for z in (212,137)}
    obj,=stage['targetEobj']
    row,=[r for r in layouts[137]['eobjs'] if r['eobjBaseId']==2002841 and r['instanceId']==4500970]
    measured,=source['steps'][5]['eobjs'][0]['levelRows']
    require(obj['eobjId']==measured['object']==2002841 and measured['levelRow']==4500970 and
            measured['type']==45 and dist(measured['position'],row['position'])<.01,'present-only object')
    obj.update(territoryId=137,levelRow=4500970,layoutInstanceId=4500970,position=row['position'],
               yaw=row['yaw'],radius=measured['radius'],layer=row['layer'],evidence='client-layout')
    stage.update(type='station-proof',kills=[],eventRange=ring)
    sites={1006693:4497337,1007722:4497327,1006273:4258385,1006309:4258213,1006306:4258196,1006305:4258062,
           1007738:4500963,1007752:4497680,2002841:4500970}
    require(q['steps'][3]['todos'][0]['qty']==2 and
            [n['enpcBaseId'] for n in q['steps'][3]['targetEnpc']]==[1006309,1006306],'two interviews')
    require([(v['sequence'],v['actor']['id'],v['headScene']) for v in doc['interactions']]==[
            (0,1006693,0),(1,1007722,2),(2,1006273,3),(2,1032973,4),(3,1006309,5),(3,1006306,6),
            (4,1006305,7),(5,1007738,8),(5,2002841,10),(5,1006305,12),(6,1007738,13),
            (255,1007752,14),(255,1007739,15)],'scene dispatch')
    for st in q['steps']:
        zone=212 if st['seq']<2 else 137
        for npc in st['targetEnpc']:
            actor=npc['enpcBaseId']
            p,=[r for r in layouts[zone]['npcs'] if r['enpcBaseId']==actor and r['instanceId']==sites[actor]]
            require((npc['territoryId'],npc['levelRow'])==(zone,sites[actor]) and
                    dist(p['position'],npc['position'])<.01,'NPC')
        for rule in st['interactions']:
            actor=rule['actorId']
            it,=[v for v in doc['interactions'] if v['sequence']==st['seq'] and v['actor']['id']==actor]
            require(rule['playPlan']==it['playPlan'] and
                    [v['scene'] for v in rule['playPlan']]==[v['scene'] for v in it['scenes']],'scene chain')
            if actor in sites:
                rule['placement']=it['placement']=dict(territoryId=zone,levelRow=sites[actor])
            if st is stage or actor not in sites:
                require(not rule['completesStep'] and not it['completesStep'],'ambient interaction cannot advance')
            it['stepType']=st['type']
    for it in doc['noScene']:
        if it['sequence']==5:
            it['stepType']='station-proof'
    q.update(sceneMapFile='trial/scenes/69410.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_CHASE',requires='OF_QUEST_TRIAL=69410',eventEnemies=[enemy],
                        source='e27-gap-cap-3, TC listeners, range-triggers, layouts and legacyQuest',
                        contract=['Reject offer with active 66712. No inferred extra prerequisite for 66713.',
                                  'Count distinct interviews. Range 8308399 then live defeat 4500980 before scene 13.',
                                  'Scene 8 warning and scene 10 denial grant no progress.'],
                        unverified=['Range entry and vertical extent. The source has no server effect.',
                                    'Warning 8 owner and dispatch timing','Spawn nameplate and legacy layer mismatch',
                                    'Legacy 66713 check is a constant only. Host must implement trial rules.']))
    doc.update(override='Trial. Preserve order-based optional dialogue. Require independent host receipts for sequence 5.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
    return {'trial/69410.json':q,'trial/scenes/69410.json':doc}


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
    print('PASS 69410: chain, interviews, range and candidate 687. Trial host and live OPEN.')
