"""70127 offline proposal. No arguments check the inputs in memory only."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('70127: ' + what)


def build():
    q = read('e27-gap-data-3/70127.json')
    doc = read('scenes/70127.json')
    lua = read('../../story/scenes/70127.json')
    sheet = read('../../story/msq/quests/70127.json')
    require(sheet['id']==lua['questId']==doc['questId']==70127 and q['level']==50 and
            q['requirements']['previous']==[v['id'] for v in sheet['requirements']['previousQuests']]==[65954] and
            q['requirements']['categoryId']==142 and q['capabilities']==['cutscene','quest-battle'] and
            [v['id'] for v in read('../../story/msq/quests/65956.json')['requirements']['previousQuests']]==[70127],
            'handoff')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==3306 and rew['expFactor']==20 and not rew['items'] and
                [(v['itemId'],v['count']) for v in rew['optionalItems']]==[(5717,1),(5722,1)] and
                not rew.get('systemReward') and not rew.get('systemRewards'),'reward')
    scenes = {r['scene']:r['steps'] for r in lua['scenes']}
    steps = {s['seq']:s for s in q['steps']}
    require(doc['sequences']==[0,1,3,255] and list(steps)==[0,1,2,3,255],'route')
    defs = {k:v.get('value') for k,v in lua['defines'].items()}
    prior=read('../../../work/codex/takeover2/70127-return/verified.json')['checks']
    result=prior['result']
    back=prior['returnEvent']
    require(prior['quest']==70127 and prior['sourceScene']==2 and
            (result['stage'],result['family'],result['content'],result['cfc'],result['area'])==
            (1,'DIRECTOR_RESULT_ID_INSTANCE_CONTENT',5063,885,1068) and
            (back['stage'],back['listener'],back['slot'])==(2,5020000,6) and
            back['player']==dict(area=155,bitIndex=1,bitExpected=False),'director and return contract')
    require((defs['ACTOR0'],defs['QUESTBATTLE0'],defs['TERRITORYTYPE0'],defs['TERRITORYTYPE1'])==
            (1006454,5063,1068,155) and not q['instances'] and not q['questBattles'],'defines')
    raw,=[v['listenerParamsRaw'] for v in read('msq-arr.json')['quests'] if v['questId']==70127]
    for slot,seq,actor in [(0,1,1006454),(6,2,5020000),(7,3,1010978)]:
        require((raw[slot]['listener'],raw[slot]['actorSpawnSeq'])==(actor,seq) and
                any(s['seq']==seq and s['listeners'][0]['id']==actor for s in sheet['objectives']['sequences']),
                'listener and sequence')
    for method,index in [('QuestOffer',0),('QuestAccepted',1),('YesNoQuestBattle',2),
                         ('QuestReward',23),('QuestCompleted',23)]:
        require([i for i,v in scenes.items() if any(s['method']==method for s in v)]==[index],method)
    require([v['args'] for v in scenes[0] if v['method']=='return']==[[1],[0],[]] and
            all([v['args'] for v in scenes[i] if v['method']=='return']==[[]] for i in (1,2,10)),'responses')
    prompt=scenes[2]
    require(prompt[1]['method']=='CancelEventScene' and prompt[1]['condition'].endswith(' < 50') and
            prompt[5]['speakerKey']=='MARCELAIN' and prompt[6]['args']==[dict(define='QUESTBATTLE0'),True]
            and prompt[7]['method']=='CancelEventScene' and prompt[7]['condition']==f"ret#{prompt[6]['id']} == false",
            'prompt and cancellation')
    director=lua['hooks']['IsAcceptDirectorResult']['steps']
    require([v['args'] for v in director]==[[True],[False],[]] and director[0]['condition'].endswith(
            '== SEQ_1 and p3 == DIRECTOR_RESULT_ID_INSTANCE_CONTENT and ... == QUESTBATTLE0'),'result gate')
    require(any('== SEQ_2 and p3 == BASE_ID_TERRITORY_TYPE and p2 == OBJ_KIND_PC and '
                'p0:GetCurrentTerritoryType() == TERRITORYTYPE1' in v.get('condition','')
                for v in lua['hooks']['IsAcceptEvent']['steps']),'return')
    require(steps[2]['interactions'][0]['headScene']==9 and
            steps[2]['interactions'][0]['territoryTypeId']==155,'review return dispatch')
    steps[2].update(type='instance-entry',arrivalTerritory=155,interactions=[],scenes=[])
    active=[]
    roles={s['scene']:s['role'] for it in doc['interactions'] for s in it['scenes']}
    roles.update({s['scene']:s['role'] for s in doc['unusedScenes']})
    for seq,actor,zone,key,plan in [(0,1006454,155,4262396,[0,1]),(1,1006454,155,4262396,[2]),
                                    (3,1010978,155,5607325,[10]),(255,1010897,351,5579058,[23])]:
        st=steps[seq]
        rule,=[r for r in st['interactions'] if r['completesStep']]
        it,=[v for v in doc['interactions'] if v['sequence']==seq and v['actor']['id']==actor]
        row,=[r for r in read(f'../npcs/{zone}.json')['npcs'] if r['instanceId']==key and r['enpcBaseId']==actor]
        npc,=st['targetEnpc']
        require(npc['territoryId']==zone and npc['levelRow']==key and npc['enpcBaseId']==actor and
                dist(row['position'],npc['position'])<.01 and rule['actorId']==actor,'NPC')
        if seq==1:
            require(it['headScene']==3 and rule['headScene']==2 and
                    [v['scene'] for v in rule['playPlan']]==[2,3] and
                    rule['startsQuestBattle']['questBattleId']==5063,'review prompt mapping')
            st.update(dutyClearCfcId=885,targetEobj=[])
            rule.update(playPlan=rule['playPlan'][:1],hasCutscene=False,completesStep=False)
            scene=dict(scene=2,role=roles[2],returns=[dict(cond=None,args='[]')],isCutscene=False,
                       cutscenes=[],fadeOutWithoutFadeIn=False,hasFade=False,handsOverItems=False,
                       startsQuestBattle=rule['startsQuestBattle'],speakers=rule['speakers'],talkLines=1,
                       offer=False,accepted=False,reward=False,completed=False,empty=False)
            it.update(headScene=2,playPlan=rule['playPlan'],scenes=[scene],hasCutscene=False,
                      startsQuestBattle=rule['startsQuestBattle'],completesStep=False,nextSequenceOnComplete=None,
                      confidence='e27-inferred',basis=['Prompt only. IC 5063 result required.'])
        require(it['playPlan']==rule['playPlan'] and
                [v['scene'] for v in rule['playPlan']]==[s['scene'] for s in it['scenes']]==plan,'scene mapping')
        if seq in (0,3):
            require([v['method'] for v in scenes[plan[-1]] if v['method'] in ('FadeIn','FadeOut')]==
                    ['FadeIn','FadeOut'],'fade order')
            it['scenes'][-1]['fadeOutWithoutFadeIn']=True
            it['needsFadeOrZoneMove']=True
        rule['placement']=it['placement']=dict(territoryId=zone,levelRow=key)
        st['interactions']=[rule]
        st['scenes']=[{k:v[k] for k in ('scene','offer','accepted','reward','completed')} for v in it['scenes']]
        active.append(it)
    used={s['scene'] for it in active for s in it['scenes']}
    doc.update(interactions=active,unusedScenes=[dict(scene=i,role=roles[i]) for i in sorted(scenes) if i not in used],
               override='Prompt only at 2. Withhold scenes 3 and 9 pending observation.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True,stepsWithOrderDpOnly=[3])
    q.pop('e27')
    q.update(sceneMapFile='trial/scenes/70127.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_BRIDGE5063',requires='OF_QUEST_TRIAL=70127',
                        source='TC listeners, scenes, layouts, gap-data-3 and check_bridge5063.py',
                        contract=['Scene 2 cannot grant victory. Require IC 5063 clear, CFC 885 in 1068 at sequence 1.',
                                  'Sequence 2 requires player return to 155, listener 5020000, bit 1 false.'],
                        unverified=['Dispatch inferred. Verify scene 1 and 10 fades, scene 2 prompt and scenes 3 and 9.',
                                    'No combat or live result verified.']))
    return {'trial/70127.json':q,'trial/scenes/70127.json':doc}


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
    print('PASS 70127: prompt 2, IC 5063, return 155. Live OPEN.')
