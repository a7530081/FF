"""65905 offline proposal. No arguments check the inputs in memory only."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('65905: ' + what)


def build():
    gap = read('e27-gap-cap-3/65905.json')
    q, = [v for v in read('definitions-e25d.json')['quests'] if v['questId'] == 65905]
    require(q == gap['definition'], 'input definition drift')
    doc = read('scenes/65905.json')
    lua = read('../../story/scenes/65905.json')
    sheet = read('../../story/msq/quests/65905.json')
    require(sheet['id']==lua['questId']==doc['questId']==65905 and q['level']==50 and
            q['requirements']['previous']==[v['id'] for v in sheet['requirements']['previousQuests']]==[65904] and
            q['requirements']['categoryId']==142 and q['capabilities']==['cutscene','instance-duty'] and
            [v['id'] for v in read('../../story/msq/quests/65965.json')['requirements']['previousQuests']]==[65905],
            'handoff')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==2064 and rew['expFactor']==20 and not rew['items'] and
                [(v['itemId'],v['count']) for v in rew['optionalItems']]==[(5667,1),(5672,1),(5677,1)] and
                not rew.get('systemReward') and not rew.get('systemRewards'),'reward')
    scenes = {r['scene']:r['steps'] for r in lua['scenes']}
    steps = {s['seq']:s for s in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,3,4,255],'route')
    defs = {k:v.get('value') for k,v in lua['defines'].items()}
    for method,index in [('QuestOffer',0),('QuestAccepted',1),('QuestReward',18),('QuestCompleted',18)]:
        require([i for i,v in scenes.items() if any(s['method']==method for s in v)]==[index],method)
    require([v['scene'] for v in doc['unusedScenes']]==[13,14,15,16,17],'unused scenes')
    for index,ids in [(2,[701]),(6,[702]),(12,[703,704])]:
        cuts=[v['cutsceneIds'] for v in scenes[index] if v['method']=='PlayCutScene']
        require(cuts==[[cid] for cid in ids] and scenes[index][-1]['method']=='return' and
                scenes[index][-1]['args']==[],'cutscene and empty return')
    require(defs['TERRITORYTYPE0']==351 and defs['INSTANCEDUNGEON0']==20029 and
            defs['UNLOCK_DUNGEON_ASIEN_BATTLE_0']==270 and
            any(s['method']=='ScreenImage' and s['args']==[dict(define='UNLOCK_DUNGEON_ASIEN_BATTLE_0')]
                for s in scenes[7]) and any(s['method']=='LogMessageContentOpen' and
                s['args']==[dict(define='INSTANCEDUNGEON0')] for s in scenes[7]),'unlock presentation')
    native,=sheet['content']['instanceContent']
    duty,=q['instances']
    local=read('../duties/cfc-84.json')['duty']
    require(native['instanceContentId']==local['instanceContentRow']==20029 and
            native['cfcId']==duty['cfcId']==local['cfc']==84 and
            native['territoryId']==duty['territoryId']==local['territoryType']==426 and
            native['levelRequired']==duty['levelRequired']==50 and local['totalPlayers']==8,'instance')
    contract=read('../duties/result-contracts/84.json')
    require((contract['quest'],contract['cfc'],contract['territory'],contract['partySize'],
             contract['clearSequence'])==(65905,84,426,8,[3]) and contract['finalDeathBinding'] is None
            and not contract['registered'],'result contract')
    todos=sheet['objectives']['todos']
    for seq,index,result,zone in [(2,2,5020000,351),(3,4,5010000,426),(4,8,5020000,351)]:
        obj,=[v for v in contract['objectives'] if v['seq']==seq]
        listener,=[v for v in gap['listenersRaw'] if v['index']==index]
        t=todos[seq-1]
        require(t['completesSeq']==listener['actorSpawnSeq']==seq and [v['id'] for v in t['targets']]==[result] and
                [v['territoryId'] for v in t['levelDetails']]==obj['territories']==[zone]
                and obj['result']==listener['listener']==result and obj['acceptsClear']==(seq==3),'arrival, result, return')
    events=lua['hooks']['IsAcceptEvent']['steps']
    for cond in ['== SEQ_2 and p3 == BASE_ID_TERRITORY_TYPE',
                 '== SEQ_4 and p3 == BASE_ID_TERRITORY_TYPE and p2 == OBJ_KIND_PC and p0:GetCurrentTerritoryType() == TERRITORYTYPE0']:
        require(any(v['args']==[True] and v.get('condition','').endswith(cond) for v in events),'territory arrival')
    director=lua['hooks']['IsAcceptDirectorResult']['steps']
    require([v['args'] for v in director[:3]]==[[False],[True],[False]] and
            '== SEQ_3 and p3 == DIRECTOR_RESULT_ID_INSTANCE_CONTENT and ... == INSTANCEDUNGEON0' in director[1]['condition']
            and 'GetQuestBitFlag8' in director[0]['condition'],'result replay gate')
    # The source mapper puts the unlock screen on return and omits the first
    # 5020000. Keep those scenes out of this trial until the order is observed.
    require([v['headScene'] for v in steps[4]['interactions'] if v['actorId']==5020000]==[7],
            'review revised return mapping')
    for seq in (2,3,4):
        st=steps[seq]
        require(st['type']=='instance-entry' and 'dutyClearCfcId' not in st and
                not any(r['completesStep'] for r in st['interactions']),'no conversation grants victory')
        st.update(interactions=[],scenes=[])
    steps[2]['arrivalTerritory']=351
    steps[3]['dutyClearCfcId']=84
    steps[4]['arrivalTerritory']=351
    doc['interactions']=[v for v in doc['interactions'] if v['sequence'] not in (2,3,4)]
    places={0:(1006646,147,4269938,[0,1]),1:(1010879,147,5579267,[2]),255:(1011000,351,5580856,[18])}
    for seq,(actor,zone,key,plan) in places.items():
        st=steps[seq]
        rule,=[r for r in st['interactions'] if r['completesStep']]
        it,=[v for v in doc['interactions'] if v['sequence']==seq and v['actor']['id']==actor]
        require(rule['actorId']==actor and it['completesStep'] and rule['playPlan']==it['playPlan'] and
                [v['scene'] for v in rule['playPlan']]==[s['scene'] for s in it['scenes']]==plan,'scene mapping')
        row,=[r for r in read(f'../npcs/{zone}.json')['npcs'] if r['instanceId']==key and r['enpcBaseId']==actor]
        npc,=st['targetEnpc']
        require(npc['territoryId']==zone and npc['levelRow']==key and npc['enpcBaseId']==actor and
                dist(row['position'],npc['position'])<.01 and any(h.get('questId')==65905 for h in row['handlers']),'NPC')
        rule['placement']=it['placement']=dict(territoryId=zone,levelRow=key)
        if seq==255:
            require([v['method'] for v in scenes[18] if v['method'] in ('FadeIn','FadeOut')][-1]=='FadeOut','report fade')
            it['scenes'][-1]['fadeOutWithoutFadeIn']=True
    q.update(sceneMapFile='trial/scenes/65905.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_RIFT',requires='OF_QUEST_TRIAL=65905',
                        source='TC objectives, Lua, NPC layouts, gap-cap-3 and duty result contract 84',
                        contract=['First arrival at 351 only at sequence 2, before registration.',
                                  'Sequence 3 requires a trusted CFC 84 clear in 426, IC 20029.',
                                  'Sequence 4 requires a return receipt from that session at 351.'],
                        unverified=['Sequence 2 to 4 scenes withheld. Scene 7 unlock is not return evidence.',
                                    'Verify cutscenes 702 through 704, report fade and reward selection.',
                                    'No runtime boss binding. Offline only.']))
    doc.update(override='Trial only. Keep pre-entry 5020000 separate from post-clear 5020000.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
    return {'trial/65905.json':q,'trial/scenes/65905.json':doc}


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
    print('PASS 65905: arrival 351, CFC 84 in 426, return 351. Live OPEN.')
