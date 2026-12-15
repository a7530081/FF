"""Opt-in 66888. No arguments verifies the trial in memory."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('66888: ' + what)


def build():
    q, = [v for v in read('definitions-e25d.json')['quests'] if v['questId'] == 66888]
    doc = read('scenes/66888.json')
    lua = read('../../story/scenes/66888.json')
    sheet = read('../../story/msq/quests/66888.json')
    require(sheet['id']==lua['questId']==doc['questId']==66888 and q['level']==50 and
            q['requirements']['categoryId']==142 and q['requirements']['previous']==[69417] and
            [v['id'] for v in read('../../story/msq/quests/69418.json')['requirements']['previousQuests']]==[66888],
            'handoff')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==1220 and rew['expFactor']==20 and not rew['items'] and
                [(r['itemId'],r['count']) for r in rew['optionalItems']]==[(6242,1),(6243,1),(6244,1),(5825,2)], 'choice')
    defs = {k:v.get('value') for k,v in lua['defines'].items()}
    scenes = {r['scene']:r['steps'] for r in lua['scenes']}
    steps = {s['seq']:s for s in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,3,255], 'steps')
    for i,method in [(0,'QuestOffer'),(1,'QuestAccepted'),(3,'Talk'),(17,'Talk'),
                     (26,'QuestCompleted'),(26,'QuestReward')]:
        require(any(v['method']==method for v in scenes[i]), f'scene {i}')
    for i,speaker in [(3,'GYOSHA01348'),(17,'GYOSHA01348'),(26,'ALPHINAUD')]:
        require(any(v.get('speakerKey')==speaker for v in scenes[i]), 'speaker')
    msg,ret = scenes[10]
    require(msg['method']=='ScenarioMessage' and 'IsBattleNpcOwner' in msg['condition'] and
            'IsBattleNpcTriggerOwner' in msg['condition'] and ret['method']=='return' and ret['args']==[],
            'warning is not a kill')
    hooks = lua['hooks']['IsAcceptEvent']['steps']
    for seq,key in [(0,'ACTOR0'),(1,'ACTOR2'),(3,'ACTOR7')]:
        require(any(v['args']==[False] and f'== SEQ_{seq} and' in v.get('condition','') and
                    f'== {key} and 1 <= p1:GetQuestUI8AL' in v['condition'] for v in hooks), 'repeat gate')
    for key in ('EOBJECT1','ENEMY0'):
        require(any(v['args']==[True] and '== SEQ_2 and' in v.get('condition','') and
                    v['condition'].endswith('== '+key) for v in hooks), 'listener '+key)
    counter = lua['hooks']['GetTodoArgs']['steps'][2]
    require(counter['condition'].endswith('p2 == 1') and counter['args']==[{'expr':'p1:GetQuestUI8AL(p0:GetQuestId())'},0],
            'no positive maximum for the single enemy')
    actors = {1008639:(140,4622302),1008632:(140,4622201),1008640:(140,4622378),1008623:(130,4620907)}
    layouts = {z:read(f'../npcs/{z}.json') for z in (130,140)}
    for st in steps.values():
        for npc in st['targetEnpc']:
            aid = npc['enpcBaseId']
            zone,key = actors[aid]
            row, = [v for v in layouts[zone]['npcs'] if v['instanceId']==key and v['enpcBaseId']==aid]
            require((npc['territoryId'],npc['levelRow'])==(zone,key) and dist(npc['position'],row['position'])<.01,
                    'NPC placement')
    require([t['levels'] for t in sheet['objectives']['todos']]==[[4622201],[4622363],[4622378],[4620907]],
            'two coachmen and report')
    require([defs[k] for k in ('ACTOR2','ACTOR7','ACTOR15')]==[1008632,1008640,1008648] and
            {v['id'] for v in sheet['scriptActors'] if v['name']==steps[1]['targetEnpc'][0]['name']}==
            {1008632,1008640,1008648}, 'same name is not same actor')
    stage = steps[2]
    todo = sheet['objectives']['todos'][1]
    level, = todo['levelDetails']
    require(todo['qty']==stage['todos'][0]['qty']==1 and todo['completesSeq']==2 and
            (level['levelId'],level['object'],level['levelType'],level['territoryId'])==(4622363,2003573,45,140),
            'watch location')
    watch,background = stage['targetEobj']
    require([watch['eobjId'],background['eobjId']]==[defs['EOBJECT1'],defs['EOBJECT0']]==[2003573,2003570],
            'separate watch and ambient object')
    layout = layouts[140]
    row, = [v for v in layout['eobjs'] if v['eobjBaseId']==2003573 and v['instanceId']==4622363]
    require(row['layer']=='QST_GaiUse208' and dist(level['position'],row['position'])<.01 and
            any(u['questId']==66888 and u['seq']==2 and u['role']=='target' for u in row['questUses']), 'watch')
    watch.update(territoryId=140,levelRow=4622363,layoutInstanceId=4622363,layer=row['layer'],yaw=row['yaw'],
                 position=row['position'],radius=level['radius'],evidence='client-layout')
    actors[2003573]=(140,4622363)
    for aid in (2003570,2003571,2003572):
        rows = [v for v in layout['eobjs'] if v['eobjBaseId']==aid and v['layer']=='QST_GaiUse208']
        require(len(rows)>=2 and not any(v['questUses'] for v in rows),'ambiguous decorative object')
    require(all([p['method'] for p in scenes[i]]==['return'] for i in (8,16,25,37)), 'empty object scripts')
    require([c for v in scenes[18] for c in v.get('cutsceneIds',[])]==[463] and
            66888 in read('../../story/cutscenes/463.json')['playedByQuests'], 'unassigned clip')
    target, = [v for v in todo['targets'] if v['kind']=='BNpcBase']
    enemy, = stage['kills']
    event = enemy['eventEnemy']
    placement = event['placement']
    group, = [v for v in read('spawn-groups-e25d.json')['groups'] if v['questId']==66888 and v['seq']==2]
    point, = group['placements']
    require(group['territoryId']==140 and point['spawnAtSeq']==[2] and
            point['levelRow']==defs['ENEMY0']==event['levelRow']==target['layoutInstanceId']==placement['levelId']==4622373 and
            placement['levelType']==9 and placement['object']==target['id']==point['bnpcBaseId']==enemy['bnpcBaseId']==2848 and
            'client-sheet Level row 4622373' in point['evidence'] and
            point['position']==placement['position']==[194.879,52.368,18.414] and
            point['yaw']==placement['yaw']==-.758 and point['radius']==placement['radius']==6, 'TC Level placement')
    g,p = next((g,p) for g in read('../spawns/140.json')['separate']['legacyQuest']
               if g['layer']=='QST_GaiUse208' for p in g['points'] if p['instanceId']==4622373)
    require(g['bnpcBase']['value']==2848 and p['level']==50 and
            g['bnpcName']['id']['value']==target['bnpcName']['id']==enemy['bnpcNameId']==2672 and
            g['bnpcName']['tcName']['value']==target['bnpcName']['name']==enemy['name'] and
            p['position']==sheet['enemies'][0]['position']==[186.0929,52.2498,21.663] and
            dist(point['position'],p['position'])>9, 'legacy candidate discrepancy')
    enemy.update(seq=2,level=50,qty=1,qtySource='single TC quest target',todoIndex=1,counter='UI8AL',
                 nameEvidence='legacy_layout_candidate')
    stage.update(type='station-proof',kills=[])
    # Do not map an unnamed actor to a playable cutscene on order alignment alone.
    held = {8,16,18,25,37}
    doc['unusedScenes'].extend(dict(scene=i,role='cutscene' if i==18 else 'empty-handler') for i in sorted(held))
    doc['interactions']=[v for v in doc['interactions'] if v['headScene'] not in held]
    expected={0:[(1008639,[0,1])],1:[(1008632,[3])],2:[],3:[(1008640,[17])],255:[(1008623,[26])]}
    require(any(v['actorId']==2003573 and v['headScene']==10 for v in stage['interactions']), 'watch scene')
    for seq,st in steps.items():
        st['targetEobj']=[watch] if seq==2 else []
        st['interactions']=[v for v in st['interactions'] if v['headScene'] not in held]
        for rule in st['interactions']:
            actor = rule['actorId']
            it, = [v for v in doc['interactions'] if v['sequence']==seq and v['actor']['id']==actor]
            require(rule['playPlan']==it['playPlan'] and rule['completesStep']==it['completesStep'] and
                    [v['scene'] for v in rule['playPlan']]==[v['scene'] for v in it['scenes']], 'scene match')
            if actor in actors:
                zone,key=actors[actor]
                rule['placement']=it['placement']=dict(territoryId=zone,levelRow=key)
            it['stepType']=st['type']
        require([(v['actorId'],[p['scene'] for p in v['playPlan']]) for v in st['interactions']
                 if v['completesStep']]==expected[seq], 'progress anchors')
    for it in doc['noScene']:
        if it['sequence']==2:
            it['stepType']='station-proof'
    q.update(sceneMapFile='trial/scenes/66888.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_CARAVAN',requires='OF_QUEST_TRIAL=66888',eventEnemies=[enemy],
                        source='TC Quest, Level via spawn-groups-e25d, layout and quest hooks',
                        legacyPositionCandidate=p['position'],
                        contract=['Only 2003573 at 4622363 starts the watch. Scene 10 cannot advance.',
                                  'Require one live defeat at layout 4622373. Prefer TC Level coordinates.'],
                        unverified=['Warning timing, ownership, nameplate, level and disagreement with legacy position.',
                                    '2003570/71/72 have duplicate placements and empty handlers.',
                                    'Scene 17 inferred from coachman dialogue. Scene 18 clip 463 timing and move OPEN.',
                                    'Reward selection needs live confirmation.']))
    doc.update(override='Trial only. Require watch and host defeat. Hold scene 18 for live verification.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
    return {'trial/66888.json':q,'trial/scenes/66888.json':doc}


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
    print('PASS 66888: watch, TC Level, legacy conflict, two coachmen, rewards. Live OPEN.')
