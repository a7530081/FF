"""Opt-in 65620. No arguments verifies the trial in memory."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('65620: ' + what)


def build():
    q, = [v for v in read('definitions-e25d.json')['quests'] if v['questId'] == 65620]
    doc = read('scenes/65620.json')
    lua = read('../../story/scenes/65620.json')
    sheet = read('../../story/msq/quests/65620.json')
    require(sheet['id']==lua['questId']==doc['questId']==65620 and q['level']==50 and
            q['requirements']['previous']==[65618] and
            [v['id'] for v in read('../../story/msq/quests/65622.json')['requirements']['previousQuests']]==[65620],
            'handoff')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==3108 and rew['expFactor']==20 and not rew['items'] and not rew['optionalItems'],'reward')
    scenes={r['scene']:r['steps'] for r in lua['scenes']}
    steps={s['seq']:s for s in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,3,4,5,255],'route')
    defs={k:v.get('value') for k,v in lua['defines'].items()}
    for method,index in [('QuestOffer',0),('QuestAccepted',1),('QuestReward',13),('QuestCompleted',13)]:
        require([i for i,v in scenes.items() if any(s['method']==method for s in v)]==[index],method)
    require(not any(s['method']=='FadeOut' for v in scenes.values() for s in v),'explicit quest fades')
    for index,cid in [(3,621),(12,623)]:
        cut,=[v for v in scenes[index] if v['method']=='PlayCutScene']
        require(cut['cutsceneIds']==[cid] and scenes[index][-1]['method']=='return' and
                scenes[index][-1]['args']==[],'empty cutscene return')
    require(defs['TERRITORYTYPE0']==155 and defs['INSTANCEDUNGEON0']==20024 and
            defs['UNLOCK_DUNGEON_SIVA_HARD']==255 and
            any(s['method']=='ScreenImage' and s['args']==[dict(define='UNLOCK_DUNGEON_SIVA_HARD')]
                for s in scenes[7]) and any(s['method']=='LogMessageContentOpen' and
                s['args']==[dict(define='INSTANCEDUNGEON0')] for s in scenes[7]),'unlock presentation')
    native,=sheet['content']['instanceContent']
    duty,=q['instances']
    require(native['instanceContentId']==20024 and native['cfcId']==duty['cfcId']==79 and
            native['territoryId']==duty['territoryId']==377 and native['levelRequired']==duty['levelRequired']==50,
            'instance')
    contract=read('../duties/result-contracts/79.json')
    require((contract['quest'],contract['cfc'],contract['territory'],contract['partySize'],
             contract['clearSequence'])==(65620,79,377,8,[4]),'result contract')
    todos=sheet['objectives']['todos']
    for seq,result,zone in [(4,5010000,377),(5,5020000,155)]:
        obj,=[v for v in contract['objectives'] if v['seq']==seq]
        t=todos[seq-1]
        require(t['completesSeq']==seq and [v['id'] for v in t['targets']]==[result] and
                [v['territoryId'] for v in t['levelDetails']]==obj['territories']==[zone]
                and obj['result']==result and obj['acceptsClear']==(seq==4),'clear versus return')
    events=lua['hooks']['IsAcceptEvent']['steps']
    require(any(v['args']==[True] and v.get('condition','').endswith('== SEQ_5 and p3 == BASE_ID_TERRITORY_TYPE and p2 == OBJ_KIND_PC and p0:GetCurrentTerritoryType() == TERRITORYTYPE0')
                for v in events),'territory arrival')
    director=lua['hooks']['IsAcceptDirectorResult']['steps']
    require([v['args'] for v in director[:3]]==[[False],[True],[False]] and
            '== SEQ_4 and p3 == DIRECTOR_RESULT_ID_INSTANCE_CONTENT and ... == INSTANCEDUNGEON0'
            in director[1]['condition'] and director[0]['condition'].startswith(director[1]['condition'])
            and 'GetQuestBitFlag8(p0:GetQuestId(), 1) == true' in director[0]['condition'],'result replay gate')
    # DutyQuestResults.ValidReturn requires the second row to be instance-entry with NO dutyClearCfcId.
    require(steps[4]['type']==steps[5]['type']=='instance-entry' and 'dutyClearCfcId' not in steps[5] and
            not any(r['completesStep'] for r in steps[4]['interactions']),'no conversation grants victory')
    steps[4]['dutyClearCfcId']=79
    steps[5]['arrivalTerritory']=155
    require([v['scene'] for v in steps[5]['scenes']]==[12],'arrival scene')
    places={1008969:4725177,1009996:5036018,1010054:5041719,1010042:5036060}
    layouts={z:read(f'../npcs/{z}.json') for z in (351,155)}
    expected={0:(1008969,[0,1]),1:(1009996,[2,3]),2:(1009996,[5]),3:(1010054,[7]),255:(1010042,[13])}
    require(doc['unusedScenes']==[dict(scene=3,role='cutscene')] and
            scenes[2][-1]['method']=='return' and scenes[2][-1]['args']==[] and
            '乙太之光' in steps[2]['journalText'] and '重新啟動' in steps[2]['journalText'] and
            any('乙太之光' in s.get('text','') for s in scenes[5]),'reactivation before the second talk')
    doc['unusedScenes']=[]
    for seq,st in steps.items():
        for rule in st['interactions']:
            actor=rule['actorId']
            it,=[v for v in doc['interactions'] if v['sequence']==seq and v['actor']['id']==actor]
            require(rule['completesStep']==it['completesStep'] and
                    rule['playPlan']==it['playPlan'] and
                    [v['scene'] for v in rule['playPlan']]==[s['scene'] for s in it['scenes']],'scene mapping')
            if seq==1 and actor==1009996:
                require(rule['headScene']==2 and rule['completesStep'],'first Alphinaud talk')
                for x in (it,rule):
                    x.update(hasCutscene=True,confidence='e27-inferred',
                             playPlan=[dict(scene=2,playAfter=None,when=None),dict(scene=3,playAfter=2,
                                       when=dict(returnIndex=None,op='any',value=None,meaning='after dialogue'))])
                it['basis']=['INFERRED scene 3 between the two talks. The second objective already records reactivation.']
                it['scenes'].append(dict(scene=3,role='cutscene',returns=[dict(cond=None,args='[]')],
                    isCutscene=True,cutscenes=[dict(define='CUT_SCENE_N_01',id=621)],fadeOutWithoutFadeIn=False,
                    hasFade=False,handsOverItems=False,startsQuestBattle=None,speakers=[],talkLines=0,
                    offer=False,accepted=False,reward=False,completed=False,empty=False))
            if seq==5:
                require(actor==5020000 and rule['trigger']=='duty-entry' and rule['headScene']==12 and
                        not rule['completesStep'] and it['scenes'][0]['cutscenes'][0]['id']==623,'arrival handler')
                it.update(arrivalTerritory=155,basis=['Territory listener, return objective and cutscene 623'])
                continue
            key=places[actor]
            zone=351 if seq==0 else 155
            row,=[r for r in layouts[zone]['npcs'] if r['instanceId']==key and r['enpcBaseId']==actor]
            require(any(h.get('questId')==65620 for h in row['handlers']),'NPC handler')
            rule['placement']=it['placement']=dict(territoryId=zone,levelRow=key)
            if rule['completesStep']:
                npc,=st['targetEnpc']
                require(npc['territoryId']==zone and npc['levelRow']==key and npc['enpcBaseId']==actor and
                        dist(row['position'],npc['position'])<.01,'NPC layout')
        require([(r['actorId'],[s['scene'] for s in r['playPlan']]) for r in st['interactions']
                 if r['completesStep']]==([expected[seq]] if seq in expected else []),'progress')
    q.update(sceneMapFile='trial/scenes/65620.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_ICE',requires='OF_QUEST_TRIAL=65620',
                        source='TC quest objectives, Lua, NPC layouts and duty result contract 79',
                        contract=['Only sequence 4 accepts cleared eight-player CFC 79 in 377. Sequence 5 requires return to 155.',
                                  'Arrival 12 is a cutscene, never a second victory. Report at 13.'],
                        unverified=['No explicit Lua FadeOut. Internal 621/623 transitions need live confirmation.',
                                    'This definition establishes neither runtime boss identity nor a victory.',
                                    'Scene 3 timing inferred. Cut 622 is defined but has no PlayCutScene. Arrival and unlock UI OPEN.']))
    doc.update(override='Trial only. Separate clear result 5010000 and return listener 5020000.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
    return {'trial/65620.json':q,'trial/scenes/65620.json':doc}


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
    print('PASS 65620: CFC 79, result in 377, return to 155, 621/623 and report. Live OPEN.')
