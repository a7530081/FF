"""Opt-in 69419. No arguments verifies the trial in memory."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('69419: ' + what)


def build():
    q, = [v for v in read('definitions-e25d.json')['quests'] if v['questId'] == 69419]
    doc = read('scenes/69419.json')
    lua = read('../../story/scenes/69419.json')
    sheet = read('../../story/msq/quests/69419.json')
    require(sheet['id']==lua['questId']==doc['questId']==69419 and q['level']==50 and
            q['requirements']['previous']==[66979] and
            [v['id'] for v in read('../../story/msq/quests/69420.json')['requirements']['previousQuests']]==[69419],
            'handoff')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==1200 and rew['expFactor']==20 and not rew['items'] and
                [(r['itemId'],r['count']) for r in rew['optionalItems']]==[(7339,1),(7349,1),(5825,2)],'choice')
    defs = {k:v.get('value') for k,v in lua['defines'].items()}
    scenes = {r['scene']:r['steps'] for r in lua['scenes']}
    steps = {s['seq']:s for s in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,255], 'steps')
    for method,index in [('QuestOffer',0),('QuestAccepted',1),('QuestReward',21),('QuestCompleted',21)]:
        require([i for i,v in scenes.items() if any(s['method']==method for s in v)]==[index],method)
    require(defs['QST_ACCEPT_CHECK']==66980 and scenes[0][1]['method']=='CancelEventScene' and
            scenes[0][1]['condition']=='p1:IsQuestAccepted(QST_ACCEPT_CHECK) == true','legacy quest')
    require('IsBattleNpcOwner' in scenes[2][0]['condition'] and
            scenes[2][-2]['args']==[{'define':'LOG_MSG_POP_ENEMY_ATTACK_MESSAGE'}] and
            scenes[2][-1]['args']==[] and scenes[2][-1]['method']=='return','battle prompt')
    talks = {i:[s for s in v if s['method']=='Talk'] for i,v in scenes.items()}
    for i,key in [(1,'TREMBLEMAN01443'),(2,'REFUGEE01444'),(15,'REFUGEE01444'),
                  (21,'TREMBLEMAN01443'),(22,'REFUGEE01444')]:
        require(talks[i][0]['speakerKey']==key,'speaker')
    require(talks[15][0]['text']==talks[22][0]['text'] and not talks[9],'duplicate dialogue')
    counter=lua['hooks']['GetTodoArgs']['steps'][1]
    require(counter['condition']=='p2 == 0' and counter['args']==[0,0],'no kill UI counter')
    actors = {1009049:4841545,1009050:4841623}
    layout = read('../npcs/141.json')
    require([defs['ACTOR0'],defs['ACTOR1']]==list(actors),'actors')
    for seq,st in steps.items():
        aid = 1009050 if seq in (1,2) else 1009049
        npc,=st['targetEnpc']
        row,=[v for v in layout['npcs'] if v['enpcBaseId']==aid and v['instanceId']==actors[aid]]
        require(npc['enpcBaseId']==aid and npc['territoryId']==141 and npc['levelRow']==actors[aid] and
                dist(npc['position'],row['position'])<.01,'layout')
    stage = steps[1]
    todos = sheet['objectives']['todos']
    require([(v['completesSeq'],v['qty']) for v in todos]==[(1,7),(2,1),(255,1)] and
            stage['todos'][0]['qty']==7,'separate fight and post-battle talk')
    ids = [4841637,4841638,4841640,4841641,4841642,4841643,4841644]
    require([defs[f'ENEMY{i}'] for i in range(7)]==ids,'layout ids')
    targets = [v for v in todos[0]['targets'] if v['kind']=='BNpcBase']
    require([v['layoutInstanceId'] for v in targets]==ids and len(stage['kills'])==7,'seven targets')
    placements = {}
    for g in read('../spawns/141.json')['separate']['legacyQuest']:
        if g['layer']!='QST_GaiUse303':
            continue
        for p in g['points']:
            key = p['instanceId']
            if key in ids:
                require(key not in placements and p['level']==50,'spawn key')
                placements[key]=(g,p)
    enemies = stage['kills']
    for key,base,nameid,enemy,target in zip(ids,[2852,2852,3114,3115,3115,3116,3117],
                                             [2868]*5+[2869,2870],enemies,targets):
        g,p = placements[key]
        require(base==target['id']==enemy['bnpcBaseId']==g['bnpcBase']['value'] and
                nameid==enemy['bnpcNameId']==g['bnpcName']['id']['value'] and
                enemy['name']==g['bnpcName']['tcName']['value'],'spawn identity')
        event = enemy['eventEnemy']
        level = event['placement']
        if event['levelRow']==key:
            require(dist(level['position'],p['position'])<.01,'first placement')
        else:
            require(key in (4841638,4841642) and event['levelRow']==key-1,'duplicate base')
            level = dict(levelType=9,territoryId=141,mapId=21,object=base)
        level.update(levelId=key,position=p['position'])
        event.update(levelRow=key,placement=level,evidence='TC quest target and QST_GaiUse303 legacyQuest point')
        enemy.update(seq=1,level=50,qty=1,qtySource='one distinct placement',todoIndex=0,
                     counter=None,nameEvidence='legacy_layout_candidate')
    stage.update(type='station-proof',kills=[])
    original={v['headScene']:v for v in doc['interactions']}
    roles={s['scene']:s['role'] for it in original.values() for s in it['scenes']}
    roles.update({v['scene']:v['role'] for v in doc['unusedScenes']})
    doc['interactions']=[]
    for seq,head,slot in [(0,0,0),(1,2,2),(2,15,9),(255,21,21)]:
        st=steps[seq]
        it=original[slot]
        rule,=[v for v in st['interactions'] if v['headScene']==slot]
        aid=rule['actorId']
        require(it['actor']['id']==aid==st['targetEnpc'][0]['enpcBaseId'] and it['sequence']==seq and
                rule['completesStep']==it['completesStep']==(seq!=1),'talk slot')
        if seq in (1,2):
            it.update(scenes=original[head]['scenes'],basis=['NPC objective and Lua speaker, timing inferred'],
                      alignCost=None)
            for x in (it,rule):
                x.update(headScene=head,confidence='join',playPlan=[dict(scene=head,playAfter=None,when=None)])
        it['stepType']=st['type']
        it['placement']=rule['placement']=dict(territoryId=141,levelRow=actors[aid])
        require(it['playPlan']==rule['playPlan'] and
                [v['scene'] for v in it['playPlan']]==[s['scene'] for s in it['scenes']],'scene plan')
        st['interactions']=[rule]
        doc['interactions'].append(it)
    for v in doc['noScene']:
        if v['sequence']==1:
            v['stepType']='station-proof'
    doc['unusedScenes']=[dict(scene=i,role=roles[i]) for i in sorted(scenes) if i not in (0,1,2,15,21)]
    q.update(sceneMapFile='trial/scenes/69419.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_UPRISING',requires='OF_QUEST_TRIAL=69419',eventEnemies=enemies,
                        source='TC quest objectives, Lua, NPC layout and QST_GaiUse303 legacyQuest',
                        contract=['Block acceptance while 66980 active. Scene 2 prompts only.',
                                  'Seven unique defeats then scene 15 on 1009050. Only 21 reports.'],
                        unverified=['Single wave and all seven required are trial assumptions. No displayed counter.',
                                    'Names and level use legacy placements. Extra duplicate-base yaw unknown.',
                                    '15 and 22 share dialogue. Replay and live reward selection OPEN.']))
    doc.update(override='Trial only. Do not use log-only scene 9 as post-battle dialogue.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True,stepsWithOrderDpOnly=[])
    return {'trial/69419.json':q,'trial/scenes/69419.json':doc}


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
    print('PASS 69419: 7 distinct placements, separate post-battle talk, reward choices. Live OPEN.')
