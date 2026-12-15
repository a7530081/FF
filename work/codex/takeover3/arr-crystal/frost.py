"""Opt-in 66995. No arguments verifies the trial in memory."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('66995: ' + what)


def build():
    q = read('e27-gap-data-5/66995.json')
    doc = read('e27-gap-data-5/scenes/66995.json')
    originals = read('scenes/66995.json')
    lua = read('../../story/scenes/66995.json')
    sheet = read('../../story/msq/quests/66995.json')
    require(sheet['id']==lua['questId']==doc['questId']==q['questId']==66995 and q['level']==50 and
            q['requirements']['previous']==[66994] and
            [v['id'] for v in read('../../story/msq/quests/66996.json')['requirements']['previousQuests']]==[66995],
            'handoff')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==827 and rew['expFactor']==20 and not rew['items'] and
                [(r['itemId'],r['count']) for r in rew['optionalItems']]==[(7294,1),(7304,1),(7310,1),(5825,2)],
                'reward choices')
    defs = {k:v.get('value') for k,v in lua['defines'].items()}
    scenes = {r['scene']:r['steps'] for r in lua['scenes']}
    steps = {s['seq']:s for s in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,3,4,5,6,7,255],'route')
    hooks=lua['hooks']['IsAcceptEvent']['steps']
    for i,key in enumerate(('EVENTRANGE0','ENEMY0','ENEMY1'),6):
        require(hooks[i]['args']==[True] and '== SEQ_3 and' in hooks[i]['condition'] and
                hooks[i]['condition'].endswith('p4 == '+key),'range and targets')
    for seq in (4,5):
        require([s['condition'].split()[-1] for s in hooks if s['args']==[True] and
                 f'== SEQ_{seq} and' in s.get('condition','')]==
                [f'ACTOR{n}' for n in (10,3,4,5,6,7,8,9,11,2)],'listener order')
    stage=steps[3]
    ring,=[r for r in read('range-triggers.json')['rows'] if r['questId']==66995]
    require((ring['seq'],ring['territory'],ring['layer'],ring['eventType'],ring['shape'],ring['serverEffect'])==
            (3,155,'QST_GaiUse318',10,'cylinder','none') and ring['levelRow']==defs['EVENTRANGE0']==4867918
            and ring['levelRadius']==ring['matrix'][0]==ring['matrix'][5]==ring['matrix'][10]==7.5
            and ring['centre']==[-701.411,224.231,-31.663],'range')
    layout={z:read(f'../npcs/{z}.json') for z in (155,156)}
    warning,=[v for v in layout[155]['eobjs'] if v['eobjBaseId']==defs['EOBJECT0']==2004151
              and v['instanceId']==4867900 and v['layer']==ring['layer']]
    require(dist(warning['position'],ring['centre'])<.01 and dist(warning['position'],ring['matrix'][12:15])<.01,
            'warning object overlaps event range')
    msg,ret=scenes[6]
    require(msg['method']=='ScenarioMessage' and 'IsBattleNpcOwner' in msg['condition'] and
            'IsBattleNpcTriggerOwner' in msg['condition'] and ret['method']=='return' and ret['args']==[],
            'warning only')
    todo=sheet['objectives']['todos'][2]
    require(todo['completesSeq']==3 and todo['qty']==stage['todos'][0]['qty']==2 and
            lua['hooks']['GetTodoArgs']['steps'][3]['args']==[{'expr':'p1:GetQuestUI8AL(p0:GetQuestId())'},2],
            'counter')
    legacy=read('../spawns/155.json')['separate']['legacyQuest']
    enemies=stage['kills']
    targets=[v for v in todo['targets'] if v['kind']=='BNpcBase']
    for i,(enemy,target,key) in enumerate(zip(enemies,targets,[4867904,4867905],strict=True)):
        (g,p),=[(g,p) for g in legacy if g['layer']==ring['layer'] for p in g['points'] if p['instanceId']==key]
        event=enemy['eventEnemy']
        level=event['placement']
        require(key==target['layoutInstanceId']==defs[f'ENEMY{i}']==event['levelRow']==level['levelId'] and
                3119+i==g['bnpcBase']['value']==enemy['bnpcBaseId']==target['id']==level['object'] and
                2875==g['bnpcName']['id']['value']==enemy['bnpcNameId'] and
                enemy['name']==g['bnpcName']['tcName']['value'] and level['territoryId']==155 and
                p['level']==50 and dist(level['position'],p['position'])<.01,'distinct enemy')
        level['position']=p['position']
        event['evidence']='TC quest target, Level and QST_GaiUse318 legacyQuest point'
        enemy.update(seq=3,level=50,qty=1,qtySource='one distinct placement',todoIndex=2,
                     counter='UI8AL',nameEvidence='legacy_layout_candidate')
    stage.update(type='station-proof',eventRange=ring,kills=[],targetEobj=[])
    for method,index in [('QuestOffer',0),('QuestAccepted',1),('QuestReward',51),('QuestCompleted',51)]:
        require([i for i,v in scenes.items() if any(s['method']==method for s in v)]==[index],method)
    for index,cid in [(1,530),(19,531),(49,532)]:
        require([v['cutsceneIds'] for v in scenes[index] if v['method']=='PlayCutScene']==[[cid]],'cutscene')
    for i,key in [(2,'DRILLEMONT'),(4,'MERCHANT01459'),(18,'CAVALRYMAN01459'),(29,'CAVALRYMAN01459'),
                  (39,'DRILLEMONT'),(51,'SLAFBORN')]:
        require(any(v.get('speakerKey')==key for v in scenes[i]),'speaker')
    require('消失' in steps[5]['journalText'] and any('消失' in v.get('text','') for v in scenes[29]),'second talk')
    # e27 corrects slots but omits scene metadata. Restore actual returns, fade and cutscene IDs by scene.
    summaries={v['scene']:v for it in originals['interactions'] for v in it['scenes']}
    annotations={v['scene']:v['role'] for v in doc['unusedScenes']}
    annotations.update({s['scene']:s['role'] for it in doc['interactions'] for s in it['scenes']})
    route={0:(0,[0,1]),1:(1,[2]),2:(2,[4]),3:(None,[6]),4:(10,[18,19]),5:(10,[29]),
           6:(1,[39]),7:(0,[49]),255:(12,[51])}
    active=[]
    for seq,(idx,plan) in route.items():
        st=steps[seq]
        rule,=[r for r in st['interactions'] if r['headScene']==plan[0]]
        it,=[v for v in doc['interactions'] if v['sequence']==seq and v['headScene']==plan[0]]
        require(rule['playPlan']==it['playPlan'] and [p['scene'] for p in it['playPlan']]==plan and
                it['completesStep']==rule['completesStep']==(seq!=3),'scene route')
        if seq==3:
            require(rule['actorId']==it['actor']['id']==2004151,'original warning')
            rule.update(actorId=4867918,trigger='area-enter',confidence='e27-inferred')
            it.update(actor=dict(id=4867918,define='EVENTRANGE0',name=None,listenerKind='area'),
                      stepType=st['type'],trigger='area-enter',confidence='e27-inferred',
                      basis=['INFERRED warning at overlapping range, not an independent click'])
            site=dict(territoryId=155,levelRow=4867918)
        else:
            npc,=st['targetEnpc']
            aid=defs[f'ACTOR{idx}']
            zone=156 if seq==255 else 155
            site=dict(territoryId=zone,levelRow=npc['levelRow'])
            row,=[n for n in layout[zone]['npcs'] if n['enpcBaseId']==aid and n['instanceId']==npc['levelRow']]
            require(aid==npc['enpcBaseId']==it['actor']['id']==rule['actorId'] and
                    zone==npc['territoryId'] and dist(npc['position'],row['position'])<.01,'layout')
        rule['placement']=it['placement']=site
        it['scenes']=[summaries[i] for i in plan]
        require(all(not v['fadeOutWithoutFadeIn'] for v in it['scenes']),'unbalanced fade')
        st['interactions']=[rule]
        st['scenes']=[{k:summaries[i][k] for k in ('scene','offer','accepted','reward','completed')} for i in plan]
        active.append(it)
    doc['interactions']=active
    used={i for _,plan in route.values() for i in plan}
    doc['unusedScenes']=[dict(scene=i,role=annotations[i]) for i in sorted(scenes) if i not in used]
    doc['noScene']=[r for r in doc['noScene'] if r['sequence']!=3]
    q.pop('e27',None)
    q.update(sceneMapFile='trial/scenes/66995.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_FROST',requires='OF_QUEST_TRIAL=66995',eventEnemies=enemies,
                        source='e27-gap-data-5, TC quest objectives, Lua, range-triggers, NPC and legacy layouts',
                        contract=['Only range 4867918 starts the encounter. Warning 6 does not count.',
                                  'Two distinct defeats, cavalry 18 then 19, second visit 29, report 51.'],
                        unverified=['Warning timing, simultaneous spawns and nameplates inferred.',
                                    'Cutscene playback, 18 to 19 transition, and live reward selection OPEN.']))
    doc.update(override='Trial only. One encounter at EVENTRANGE0. Separate visits for cavalry dialogue.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True,stepsWithOrderDpOnly=[])
    return {'trial/66995.json':q,'trial/scenes/66995.json':doc}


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
    print('PASS 66995: range, two enemies, cavalry visits, cutscenes and choices. Live OPEN.')
