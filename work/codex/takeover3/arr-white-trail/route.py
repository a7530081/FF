"""Opt-in 66728. No arguments verifies the trial in memory."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('66728: ' + what)


def build():
    q, = [v for v in read('definitions-e25d.json')['quests'] if v['questId'] == 66728]
    doc = read('scenes/66728.json')
    lua = read('../../story/scenes/66728.json')
    sheet = read('../../story/msq/quests/66728.json')
    playable = {v['questId']:v for v in read('playable.json')['quests']}
    require(sheet['id']==lua['questId']==doc['questId']==66728 and q['level']==50 and
            q['requirements']['categoryId']==142 and q['requirements']['previous']==[66727] and
            playable[66727]['requirements']['previous']==[66726] and
            playable[69414]['requirements']['previous']==[66728], 'handoff')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==2642 and rew['expFactor']==20 and not rew['optionalItems'] and
                [(r['itemId'],r['count']) for r in rew['items']]==[(6154,2)], 'rewards')
    defs = {k:v.get('value') for k,v in lua['defines'].items()}
    scenes = {r['scene']:r['steps'] for r in lua['scenes']}
    for i, method in [(0,'QuestOffer'),(1,'QuestAccepted'),(2,'Talk'),(4,'Dismount'),(4,'FadeOut'),
                      (34,'QuestCompleted'),(34,'QuestReward')]:
        require(any(v['method']==method for v in scenes[i]), f'scene {i}')
    for i, clips in [(3,[437,438,439]),(30,[440])]:
        require([c for v in scenes[i] for c in v.get('cutsceneIds',[])]==clips, 'cutscene')
    for clip in (437,438,439):
        rec = read(f'../../story/cutscenes/{clip}.json')
        require(66728 in rec['playedByQuests'] and rec['level']==['ffxiv/wil_w1/evt/w1e6/level/w1e6'], 'room')
    hooks = lua['hooks']['IsAcceptEvent']['steps']
    for seq, key in [(2,'EVENTRANGE0'),(7,'ACTOR4')]:
        require(any(v['args']==[False] and f'== SEQ_{seq} and' in v.get('condition','') and
                    f'== {key} and 1 <= p1:GetQuestUI8AL' in v['condition'] for v in hooks), 'repeat gate')
    require([v['args'][-1] for v in lua['hooks']['GetTodoArgs']['steps']
             if 'GetQuestUI8AL' in str(v['args'])]==[0,0,3,0,2,4,0,0], 'counters')
    steps = {v['seq']:v for v in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,3,4,5,6,7,255], 'steps')
    layouts = {z:read(f'../npcs/{z}.json') for z in (140,212)}
    actors = {1006693:(212,4497337),1007478:(212,4330030),1007750:(140,4502880),1007751:(140,4504923)}
    for aid,(zone,instance) in actors.items():
        row, = [v for v in layouts[zone]['npcs'] if v['enpcBaseId']==aid and v['instanceId']==instance]
        for st in steps.values():
            for npc in st['targetEnpc']:
                if npc['enpcBaseId']==aid:
                    require((npc['territoryId'],npc['levelRow'])==(zone,instance) and
                            dist(npc['position'],row['position'])<.01,'npc')
    rings = {r['seq']:r for r in read('range-triggers.json')['rows'] if r['questId']==66728}
    ids = [4502922,4502923,4502924,4502925,4502927,4502928,4502929,4502930,4502931,4502932]
    require([defs[f'ENEMY{i}'] for i in range(10)]==ids, 'layout ids')
    placements = {}
    for g in read('../spawns/140.json')['separate']['legacyQuest']:
        if g['layer']!='QST_GaiUse118':
            continue
        for p in g['points']:
            key = p['instanceId']
            if key in ids:
                require(key not in placements and p['level']==50,'spawn key')
                placements[key]=(g,p)
    enemies = []
    todos = sheet['objectives']['todos']
    require([t['levels'] for t in todos]==[[4330030],[4502966],[4502970],[4502971],[4502972],[4502973],
                                          [4504923],[4497337]], 'todo map')
    for seq,(row,scene,indices) in enumerate([(4502916,4,[]),(4502918,9,[0,1,2]),(4502919,14,[3]),
                                              (4502920,19,[4,5]),(4502921,24,[6,7,8,9])],2):
        st, ring = steps[seq],rings[seq]
        require(ring['levelRow']==row==defs[f'EVENTRANGE{seq-2}'] and ring['shape']=='cylinder' and
                ring['territory']==140 and ring['layer']=='QST_GaiUse118' and
                ring['serverEffect']==('set-counter' if seq==2 else 'none') and
                dist(ring['centre'],ring['matrix'][12:15])<.01, 'range')
        for token in [f'EVENTRANGE{seq-2}',*[f'ENEMY{i}' for i in indices]]:
            require(any(v['args']==[True] and f'== SEQ_{seq} and' in v.get('condition','') and
                        v['condition'].endswith('p4 == '+token) for v in hooks),'listener')
        if seq>2:
            require(any(v['method']=='ScenarioMessage' and 'IsBattleNpcOwner' in v['condition'] and
                        'IsBattleNpcTriggerOwner' in v['condition'] for v in scenes[scene]), 'warning')
        actor = 1007750 if seq==2 else defs[f'EOBJECT{seq-3}']
        require(any(r['headScene']==scene and r['actorId']==actor for r in st['interactions']), 'scene actor')
        targets = [v for v in todos[seq-1]['targets'] if v['kind']=='BNpcBase']
        require([v['layoutInstanceId'] for v in targets]==[ids[i] for i in indices] and
                len(st['kills'])==len(indices), 'unique enemies')
        for i,enemy,target in zip(indices,st['kills'],targets):
            key = ids[i]
            g,p = placements[key]
            base,name = ([(2477,692)]*3 + [(2478,693)] + [(2479,694)]*2 + [(2480,695)]*2 + [(2481,697)]*2)[i]
            require(base==target['id']==enemy['bnpcBaseId']==g['bnpcBase']['value'] and
                    name==target['bnpcName']['id']==enemy['bnpcNameId']==g['bnpcName']['id']['value'] and
                    enemy['name']==target['bnpcName']['name']==g['bnpcName']['tcName']['value'],'spawn identity')
            # Source repeats the first Level of each base. Never reuse that row's orientation for another point.
            event = enemy['eventEnemy']
            level = event['placement']
            if event['levelRow']==key:
                require(dist(level['position'],p['position'])<.01,'first placement')
            else:
                level = dict(levelType=9,territoryId=140,mapId=20,object=base)
            level.update(levelId=key,position=p['position'])
            event.update(levelRow=key,placement=level,evidence='TC quest target and QST_GaiUse118 legacyQuest point')
            enemy.update(seq=seq,level=50,qty=1,qtySource='one distinct placement',todoIndex=seq-1,
                         counter='UI8AL' if seq!=4 else None,nameEvidence='legacy_layout_candidate')
            enemies.append(enemy)
        st.update(type='station-proof',eventRange=ring,kills=[],targetEobj=[])
    for st in steps.values():
        seq = st['seq']
        for rule in st['interactions']:
            actor = rule['actorId']
            it, = [v for v in doc['interactions'] if v['sequence']==seq and v['actor']['id']==actor]
            require(rule['playPlan']==it['playPlan'] and
                    [v['scene'] for v in rule['playPlan']]==[v['scene'] for v in it['scenes']], 'scene match')
            if actor in actors:
                zone,instance = actors[actor]
                rule['placement']=it['placement']=dict(territoryId=zone,levelRow=instance)
            it['stepType']=st['type']
        expected = {0:[(1006693,[0,1])],1:[(1007478,[2])],7:[(1007751,[30])],255:[(1006693,[34])]}
        require([(v['actorId'],[p['scene'] for p in v['playPlan']]) for v in st['interactions']
                 if v['completesStep']]==expected.get(seq,[]), 'only approved progress')
    for it in doc['noScene']:
        if it['sequence'] in rings:
            it['stepType']='station-proof'
    q.update(sceneMapFile='trial/scenes/66728.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_WHITE_TRAIL',requires='OF_QUEST_TRIAL=66728',eventEnemies=enemies,
                        source='definitions-e25d, TC quest targets, hooks, range-triggers and legacyQuest',
                        contract=['Sequence 2 scene 4 only. Warnings 9/14/19/24 cannot advance.',
                                  'Require distinct live defeats 3/1/2/4. Last wave requires two of each base.'],
                        unverified=['Scene 3 clips 437-439 in w1e6 remain unassigned.',
                                    'Range timing, warning ownership, vertical limits, scene 4 fade recovery.',
                                    'Level 50 and nameplates are legacy candidates. Extra point yaw unknown.',
                                    'No physical placements for 2002858-61. Do not spawn or credit on click.',
                                    'Sequence 4 has no UI8AL maximum. One defeat inferred from the sole target.']))
    doc.update(override='Trial only. Range scenes 4/9/14/19/24 inferred. Progress requires host proof.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
    return {'trial/66728.json':q,'trial/scenes/66728.json':doc}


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
    print('PASS 66728: 5 ranges, 10 unique candidate spawns, 6154 x2. Live OPEN.')
