"""Opt-in 66895. No arguments verifies the trial in memory."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('66895: ' + what)


def build():
    q, = [v for v in read('definitions-e25d.json')['quests'] if v['questId'] == 66895]
    doc = read('scenes/66895.json')
    lua = read('../../story/scenes/66895.json')
    sheet = read('../../story/msq/quests/66895.json')
    require(sheet['id']==lua['questId']==doc['questId']==66895 and q['level']==50 and
            q['requirements']['categoryId']==142 and q['requirements']['previous']==[66894] and
            [v['id'] for v in read('../../story/msq/quests/66896.json')['requirements']['previousQuests']]==[66895],
            'handoff')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==2283 and rew['expFactor']==20 and not rew['items'] and
                [(r['itemId'],r['count']) for r in rew['optionalItems']]==[(6250,1),(6251,1),(5825,2)],'rewards')
    defs = {k:v.get('value') for k,v in lua['defines'].items()}
    scenes = {r['scene']:r['steps'] for r in lua['scenes']}
    steps = {s['seq']:s for s in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,3,4,255],'sequences')
    for i,method in [(0,'QuestOffer'),(1,'QuestAccepted'),(43,'Talk'),(50,'QuestCompleted'),(50,'QuestReward')]:
        require(any(v['method']==method for v in scenes[i]), f'scene {i}')
    for i in (1,44):
        require([v['method'] for v in scenes[i] if v['method'] in ('FadeIn','FadeOut')][-1]=='FadeOut',
                'tail fade')
    require([c for v in scenes[44] for c in v.get('cutsceneIds',[])]==[467,468] and
            any(v.get('speakerKey')=='YSHTOLA' for v in scenes[43]) and
            any(v.get('speakerKey')=='MERLWYB' for v in scenes[50]),'dialogue anchors')
    # Do not start clips 467/468 from an ambient soldier just because the order-based map says so.
    require(any(v['actorId']==1008698 and v['headScene']==44 and not v['completesStep']
                for v in steps[4]['interactions']),'unverified scene 44')
    steps[4]['interactions']=[v for v in steps[4]['interactions'] if v['headScene']!=44]
    doc['interactions']=[v for v in doc['interactions'] if v['headScene']!=44]
    doc['unusedScenes'].append(dict(scene=44,role='cutscene'))
    layout = read('../npcs/138.json')
    actors = {1006614:4266613,1008706:4628697,1008803:4629167,1008698:4628701}
    for seq,aid in ((0,1006614),(4,1008706),(255,1008803)):
        npc, = steps[seq]['targetEnpc']
        row, = [v for v in layout['npcs'] if v['enpcBaseId']==aid and v['instanceId']==actors[aid]]
        require((npc['enpcBaseId'],npc['territoryId'],npc['levelRow'])==(aid,138,actors[aid]) and
                dist(row['position'],npc['position'])<.01,'NPC site')
    todos = sheet['objectives']['todos']
    require([v['qty'] for v in todos]==[1,1,3,1,1] and
            [v['levels'] for v in todos]==[[4628761]*2,[4628763]*2,[4628765],[4628697],[4629167]], 'map markers')
    args = [v['args'] for v in lua['hooks']['GetTodoArgs']['steps']]
    require(args[1]==args[2]==[{'expr':'p1:GetQuestUI8AH(p0:GetQuestId())'},0] and args[3]==[0,0],
            'no per-enemy counter')
    # Each branch is contiguous in IsAcceptEvent and in Quest ToDo. The first two gates have
    # two alternatives apiece, not two copies of the same placement. One route per gate is inferred.
    branches = [
        (1,4628666,2, [4628675,4628676],[-235.494,-41.723,-234.434]),
        (1,4628667,5, [4628678,4628679],[-204.723,-42,-248.499]),
        (2,4628668,15,[4628680,4628681,4628682,4628683],[-241.603,-42,-305.382]),
        (2,4628669,20,[4628684,4628685,4628687,4628688],[-193.873,-41.34,-319.894]),
        (3,4628672,32,[4628692,4628693,4628694],[-296.694,-41.715,-329.537])]
    rings = [v for v in read('range-triggers.json')['rows'] if v['questId']==66895]
    require(len(rings)==len(branches)==5,'range count')
    ids = [k for _,_,_,keys,_ in branches for k in keys]
    require([defs[f'ENEMY{i}'] for i in range(15)]==ids and len(set(ids))==15,'distinct placements')
    bindings = {2890:2678,2891:2679,2892:2680,2893:2678,2894:2679,2895:2681,2896:2680,2897:2681,2898:2682}
    legacy = read('../spawns/138.json')['separate']['legacyQuest']
    groups = [g for g in read('spawn-groups-e25d.json')['groups'] if g['questId']==66895]
    hooks = lua['hooks']['IsAcceptEvent']['steps']
    enemies = []
    for seq in (1,2,3):
        st = steps[seq]
        subset = [(i,v) for i,v in enumerate(branches) if v[0]==seq]
        listeners = [v['condition'].split(' == ')[-1] for v in hooks if v['args']==[True] and
                     f'== SEQ_{seq} and' in v.get('condition','') and
                     v['condition'].split(' == ')[-1].startswith(('EVENTRANGE','ENEMY'))]
        expected = [token for i,(_,_,_,keys,_) in subset
                    for token in [f'EVENTRANGE{i}',*[f'ENEMY{ids.index(k)}' for k in keys]]]
        require(listeners==expected, 'listener grouping')
        targets = [v for v in todos[seq-1]['targets'] if v['kind']=='BNpcBase']
        require([v['layoutInstanceId'] for v in targets]==[k for _,(_,_,_,keys,_) in subset for k in keys] and
                len(targets)==len(st['kills']), 'ToDo membership')
        source = {v['layoutInstanceId']:(v,e) for v,e in zip(targets,st['kills'])}
        ranges = []
        for i,(_,trigger,scene,keys,centre) in subset:
            ring, = [r for r in rings if r['levelRow']==trigger]
            require((ring['seq'],ring['territory'],ring['layer'],ring['shape'],ring['serverEffect'])==
                    (seq,138,'QST_GaiUse215','cylinder','none') and ring['centre']==centre and
                    defs[f'EVENTRANGE{i}']==trigger and dist(centre,ring['matrix'][12:15])<.01 and
                    ring['matrix'][0]==ring['matrix'][10]>0 and ring['matrix'][5]>0,'ambush range')
            ranges.append(ring)
            obj, = [v for v in layout['eobjs'] if v['instanceId']==4628661+i and v['eobjBaseId']==2003591+i]
            require(defs[f'EOBJECT{i}']==2003591+i and dist(centre,obj['position'])<.25,'warning location')
            actors[2003591+i]=obj['instanceId']
            warning,ret = scenes[scene]
            require(any(v['headScene']==scene and v['actorId']==2003591+i for v in st['interactions']) and
                    warning['method']=='ScenarioMessage' and 'IsBattleNpcTriggerOwner' in warning['condition'] and
                    ret['method']=='return' and ret['args']==[],'warning only')
            for key in keys:
                target,enemy = source[key]
                base = target['id']
                (g,p), = [(g,p) for g in legacy if g['layer']=='QST_GaiUse215'
                          for p in g['points'] if p['instanceId']==key]
                require(p['level']==50 and base==enemy['bnpcBaseId']==g['bnpcBase']['value'] and
                        bindings[base]==enemy['bnpcNameId']==g['bnpcName']['id']['value'] and
                        enemy['name']==g['bnpcName']['tcName']['value'] and
                        dist(p['position'],centre)<min(dist(p['position'],r['centre']) for r in rings if r!=ring),
                        'identity and nearest range')
                event = enemy['eventEnemy']
                if i in (1,3):
                    # Both paths use the same bases. The old extraction repeats path A for path B.
                    first = branches[i-1][3][keys.index(key)]
                    require(event['levelRow']==first and first!=key and
                            not any(v['levelRow']==key for g0 in groups for v in g0['placements']),'duplicate source')
                    event.update(levelRow=key,placement=dict(levelId=key,territoryId=138,levelType=9,mapId=18,
                                 object=base,position=p['position']), evidence='TC listener + legacyQuest candidate position')
                else:
                    matches = [v for g0 in groups for v in g0['placements'] if v['levelRow']==key]
                    level = event['placement']
                    require(matches and event['levelRow']==level['levelId']==key and level['object']==base and
                            all(v['position']==level['position'] and v['bnpcBaseId']==base for v in matches) and
                            dist(level['position'],p['position'])<.01,'TC Level')
                enemy.update(seq=seq,rangeLevelRow=trigger,level=50,qty=1,qtySource='one distinct placement',
                             todoIndex=seq-1,counter=None,nameEvidence='legacy_layout_candidate')
                enemies.append(enemy)
        st.update(type='station-proof',eventRanges=ranges,kills=[],targetEobj=[])
    require([v['eventEnemy']['levelRow'] for v in enemies]==ids,'no duplicates')
    expected = {0:[(1006614,[0,1])],1:[],2:[],3:[],4:[(1008706,[43])],255:[(1008803,[50])]}
    for seq,st in steps.items():
        for rule in st['interactions']:
            actor = rule['actorId']
            it, = [v for v in doc['interactions'] if v['sequence']==seq and v['actor']['id']==actor]
            require(rule['playPlan']==it['playPlan'] and rule['completesStep']==it['completesStep'] and
                    [v['scene'] for v in rule['playPlan']]==[v['scene'] for v in it['scenes']], 'scene alignment')
            if actor in actors:
                rule['placement']=it['placement']=dict(territoryId=138,levelRow=actors[actor])
            it['stepType']=st['type']
        require([(v['actorId'],[p['scene'] for p in v['playPlan']]) for v in st['interactions']
                 if v['completesStep']]==expected[seq],'progress')
    for it in doc['noScene']:
        if it['sequence'] in (1,2,3):
            it['stepType']='station-proof'
    q.update(sceneMapFile='trial/scenes/66895.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_GATES',requires='OF_QUEST_TRIAL=66895',eventEnemies=enemies,
                        source='TC listeners, quest targets, range-triggers, Level rows and QST_GaiUse215 legacyQuest',
                        contract=['Inferred: lock one path per gate. Require 2, 4, 3 distinct defeats in order.',
                                  'No mixed paths or credit from proximity or warnings.'],
                        unverified=['Branch selection and reset, trigger timing, heights, names and levels.',
                                    'Second paths 4628667/69 use legacy positions with no distinct Level yaw.',
                                    'Scenes 1 and 44 end faded out. Scene 44 clips 467/468 trigger OPEN.']))
    doc.update(override='Trial. Hold scene 44. Require one selected path per gate and matching host defeats.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
    return {'trial/66895.json':q,'trial/scenes/66895.json':doc}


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
    print('PASS 66895: 5 ranges, 15 placements, 2/4/3 by selected path. Live OPEN.')
