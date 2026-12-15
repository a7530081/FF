"""Opt-in 66882. No arguments verifies the trial in memory."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('66882: ' + what)


def build():
    q, = [v for v in read('definitions-e25d.json')['quests'] if v['questId'] == 66882]
    doc = read('scenes/66882.json')
    lua = read('../../story/scenes/66882.json')
    sheet = read('../../story/msq/quests/66882.json')
    require(sheet['id']==lua['questId']==doc['questId']==66882 and q['level']==50 and
            q['requirements']['categoryId']==142 and q['requirements']['previous']==[69415] and
            [v['id'] for v in read('../../story/msq/quests/66883.json')['requirements']['previousQuests']]==[66882],
            'handoff')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==939 and rew['expFactor']==20 and not rew['items'] and
                [(r['itemId'],r['count']) for r in rew['optionalItems']]==[(6240,1),(6241,1),(5825,2)], 'choice')
    defs = {k:v.get('value') for k,v in lua['defines'].items()}
    scenes = {r['scene']:r['steps'] for r in lua['scenes']}
    steps = {s['seq']:s for s in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,3,255], 'steps')
    for i,method in [(0,'QuestOffer'),(1,'QuestAccepted'),(3,'Talk'),(11,'Talk'),
                     (14,'QuestCompleted'),(14,'QuestReward')]:
        require(any(v['method']==method for v in scenes[i]), f'scene {i}')
    for i,speaker in [(3,'FUFULUPA'),(11,'YSHTOLA'),(14,'FUFULUPA')]:
        require(any(v.get('speakerKey')==speaker for v in scenes[i]), 'speaker')
    msg,ret = scenes[7]
    require(msg['method']=='ScenarioMessage' and 'IsBattleNpcOwner' in msg['condition'] and
            'IsBattleNpcTriggerOwner' in msg['condition'] and ret['method']=='return' and ret['args']==[],
            'warning is not a kill')
    hooks = lua['hooks']['IsAcceptEvent']['steps']
    for seq,key in [(0,'ACTOR0'),(1,'ACTOR2'),(3,'ACTOR3')]:
        require(any(v['args']==[False] and f'== SEQ_{seq} and' in v.get('condition','') and
                    f'== {key} and 1 <= p1:GetQuestUI8AL' in v['condition'] for v in hooks), 'repeat gate')
    for key in ('EOBJECT0','ENEMY0','ENEMY1','ENEMY2','ENEMY3'):
        require(any(v['args']==[True] and '== SEQ_2 and' in v.get('condition','') and
                    v['condition'].endswith('== '+key) for v in hooks), 'listener '+key)
    counter = lua['hooks']['GetTodoArgs']['steps'][2]
    require(counter['condition'].endswith('p2 == 1') and counter['args']==[0,0], 'no kill UI counter')
    actors = {1008597:4620221,1008702:4620222,1002058:3629823,1008598:4620226,1008599:4620225}
    layout = read('../npcs/140.json')
    require([defs[f'ACTOR{i}'] for i in range(5)]==list(actors), 'actors')
    for aid,instance in actors.items():
        row, = [v for v in layout['npcs'] if v['enpcBaseId']==aid and v['instanceId']==instance]
        for st in steps.values():
            for npc in st['targetEnpc']:
                if npc['enpcBaseId']==aid:
                    require((npc['territoryId'],npc['levelRow'])==(140,instance) and
                            dist(npc['position'],row['position'])<.01, 'NPC')
    stage = steps[2]
    todo = sheet['objectives']['todos'][1]
    level, = todo['levelDetails']
    require(todo['qty']==stage['todos'][0]['qty']==4 and todo['completesSeq']==2 and
            (level['levelId'],level['object'],level['levelType'],level['territoryId'])==(4620227,2003561,45,140),
            'watch location')
    watch,background = stage['targetEobj']
    require([watch['eobjId'],background['eobjId']]==[defs['EOBJECT0'],defs['EOBJECT1']]==[2003561,2003562],
            'separate watch and ambient object')
    for aid,key in [(2003561,4620227),(2003562,4620228)]:
        row, = [v for v in layout['eobjs'] if v['eobjBaseId']==aid and v['instanceId']==key]
        require(row['layer']=='QST_GaiUse202','object layer')
        if aid==2003561:
            require(dist(level['position'],row['position'])<.01, 'watch position')
            watch.update(territoryId=140,levelRow=key,layoutInstanceId=key,layer=row['layer'],yaw=row['yaw'],
                         position=row['position'],radius=level['radius'],evidence='client-layout')
    ids = [4620255,4620256,4620257,4620258]
    require([defs[f'ENEMY{i}'] for i in range(4)]==ids,'layout ids')
    targets = [v for v in todo['targets'] if v['kind']=='BNpcBase']
    require([v['layoutInstanceId'] for v in targets]==ids and len(stage['kills'])==4,'four targets')
    placements = {}
    for g in read('../spawns/140.json')['separate']['legacyQuest']:
        if g['layer']!='QST_GaiUse202':
            continue
        for p in g['points']:
            key = p['instanceId']
            if key in ids:
                require(key not in placements and p['level']==50,'spawn key')
                placements[key]=(g,p)
    enemies = stage['kills']
    for key,base,enemy,target in zip(ids,[2853,2853,2877,2877],enemies,targets):
        g,p = placements[key]
        require(base==target['id']==enemy['bnpcBaseId']==g['bnpcBase']['value'] and
                2670==target['bnpcName']['id']==enemy['bnpcNameId']==g['bnpcName']['id']['value'] and
                enemy['name']==target['bnpcName']['name']==g['bnpcName']['tcName']['value'],'spawn identity')
        event = enemy['eventEnemy']
        level = event['placement']
        if event['levelRow']==key:
            require(dist(level['position'],p['position'])<.01,'first placement')
        else:
            # Definition repeats the first point per base. Do not inherit its yaw or radius.
            level = dict(levelType=9,territoryId=140,mapId=20,object=base)
        level.update(levelId=key,position=p['position'])
        event.update(levelRow=key,placement=level,evidence='TC quest target and QST_GaiUse202 legacyQuest point')
        enemy.update(seq=2,level=50,qty=1,qtySource='one distinct placement',todoIndex=1,
                     counter=None,nameEvidence='legacy_layout_candidate')
    stage.update(type='station-proof',kills=[],targetEobj=[watch])
    steps[3]['targetEobj']=[]
    expected = {0:[(1008597,[0,1])],1:[(1002058,[3])],2:[],3:[(1008598,[11])],255:[(1002058,[14])]}
    require(any(it['actorId']==2003561 and it['headScene']==7 for it in stage['interactions']), 'watch scene')
    actors.update({2003561:4620227,2003562:4620228})
    for seq,st in steps.items():
        for rule in st['interactions']:
            actor = rule['actorId']
            it, = [v for v in doc['interactions'] if v['sequence']==seq and v['actor']['id']==actor]
            require(rule['playPlan']==it['playPlan'] and rule['completesStep']==it['completesStep'] and
                    [v['scene'] for v in rule['playPlan']]==[v['scene'] for v in it['scenes']], 'scene match')
            rule['placement']=it['placement']=dict(territoryId=140,levelRow=actors[actor])
            it['stepType']=st['type']
        require([(v['actorId'],[p['scene'] for p in v['playPlan']]) for v in st['interactions']
                 if v['completesStep']]==expected[seq], 'progress anchors')
    for it in doc['noScene']:
        if it['sequence']==2:
            it['stepType']='station-proof'
    q.update(sceneMapFile='trial/scenes/66882.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_CRYSTAL_THEFT',requires='OF_QUEST_TRIAL=66882',eventEnemies=enemies,
                        source='definitions-e25d, TC quest targets, hooks, layouts and legacyQuest',
                        contract=['Only 2003561 at 4620227 starts the watch. Warning 7 never advances.',
                                  'Require four distinct live defeats. No kill counter in GetTodoArgs.'],
                        unverified=['Trigger timing and warning ownership. 2003562 remains ambient.',
                                    'Level and nameplates are legacy candidates. Extra point yaw unknown.',
                                    'Dialogue fades and reward selection need live confirmation.']))
    doc.update(override='Trial only. Require watch and four host defeats for sequence 2.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
    return {'trial/66882.json':q,'trial/scenes/66882.json':doc}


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
    print('PASS 66882: watch, 4 distinct candidate spawns, reward choices. Live OPEN.')
