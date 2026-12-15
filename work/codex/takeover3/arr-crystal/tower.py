"""Opt-in 65902. No arguments verifies the trial in memory."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('65902: ' + what)


def build():
    q, = [v for v in read('definitions-e25d.json')['quests'] if v['questId'] == 65902]
    doc = read('scenes/65902.json')
    lua = read('../../story/scenes/65902.json')
    sheet = read('../../story/msq/quests/65902.json')
    require(sheet['id']==lua['questId']==doc['questId']==65902 and q['level']==50 and
            q['requirements']['previous']==[v['id'] for v in sheet['requirements']['previousQuests']]==[65901] and
            q['requirements']['categoryId']==142 and q['capabilities']==['instance-duty'] and
            [v['id'] for v in read('../../story/msq/quests/69424.json')['requirements']['previousQuests']]==[65902],
            'handoff')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==2486 and rew['expFactor']==20 and not rew['items'] and not rew['optionalItems'] and
                not rew.get('systemReward') and not rew.get('systemRewards'),'reward')
    scenes={r['scene']:r['steps'] for r in lua['scenes']}
    steps={s['seq']:s for s in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,3,4,5,6,255],'route')
    defs={k:v.get('value') for k,v in lua['defines'].items()}
    for method,index in [('QuestOffer',0),('QuestAccepted',1),('QuestReward',32),('QuestCompleted',32)]:
        require([i for i,v in scenes.items() if any(s['method']==method for s in v)]==[index],method)
    fades={i:[v['method'] for v in rows if v['method'] in ('FadeIn','FadeOut')] for i,rows in scenes.items()}
    require({i:f for i,f in fades.items() if f}=={6:['FadeIn','FadeOut'],11:['FadeIn','FadeOut'],
            19:['FadeOut'],20:['FadeIn']},'fade tails')
    require([v['scene'] for v in doc['unusedScenes']]==[5,18,26],'unbound scenes')
    for index,ids in [(5,[695]),(19,[697]),(26,[698,699])]:
        cuts=[v['cutsceneIds'] for v in scenes[index] if v['method']=='PlayCutScene']
        require(cuts==[[cid] for cid in ids] and scenes[index][-1]['method']=='return' and
                scenes[index][-1]['args']==[],'empty cutscene return')
    require(defs['TERRITORYTYPE0']==156 and defs['INSTANCEDUNGEON0']==32 and
            defs['UNLOCK_DUNGEON_TOWER_OF_SECRET']==266 and
            any(s['method']=='ScreenImage' and s['args']==[dict(define='UNLOCK_DUNGEON_TOWER_OF_SECRET')]
                for s in scenes[11]) and any(s['method']=='LogMessageContentOpen' and
                s['args']==[dict(define='INSTANCEDUNGEON0')] for s in scenes[11]),'unlock presentation')
    native,=sheet['content']['instanceContent']
    duty,=q['instances']
    require(native['instanceContentId']==native['cfcId']==duty['cfcId']==32 and
            native['territoryId']==duty['territoryId']==1063 and native['levelRequired']==duty['levelRequired']==50,
            'instance')
    contract=read('../duties/result-contracts/32.json')
    require((contract['quest'],contract['cfc'],contract['territory'],contract['partySize'],
             contract['clearSequence'])==(65902,32,1063,4,[3]),'result contract')
    todos=sheet['objectives']['todos']
    for seq,result,zone in [(3,5010000,1063),(4,5020000,156)]:
        obj,=[v for v in contract['objectives'] if v['seq']==seq]
        t=todos[seq-1]
        require(t['completesSeq']==seq and [v['id'] for v in t['targets']]==[result] and
                [v['territoryId'] for v in t['levelDetails']]==obj['territories']==[zone]
                and obj['result']==result and obj['acceptsClear']==(seq==3),'clear versus return')
    events=lua['hooks']['IsAcceptEvent']['steps']
    require(any(v['args']==[True] and v.get('condition','').endswith('== SEQ_4 and p3 == BASE_ID_TERRITORY_TYPE and p2 == OBJ_KIND_PC and p0:GetCurrentTerritoryType() == TERRITORYTYPE0')
                for v in events),'territory arrival')
    director=lua['hooks']['IsAcceptDirectorResult']['steps']
    require([v['args'] for v in director[:3]]==[[False],[True],[False]] and
            '== SEQ_3 and p3 == DIRECTOR_RESULT_ID_INSTANCE_CONTENT and ... == INSTANCEDUNGEON0'
            in director[1]['condition'] and director[0]['condition'].startswith(director[1]['condition'])
            and 'GetQuestBitFlag8(p0:GetQuestId(), 1) == true' in director[0]['condition'],'result replay gate')
    # DutyQuestResults.ValidReturn requires the second row to be instance-entry with NO dutyClearCfcId.
    require(steps[3]['type']==steps[4]['type']=='instance-entry' and 'dutyClearCfcId' not in steps[4] and
            not any(r['completesStep'] for r in steps[3]['interactions']),'no conversation grants victory')
    steps[3]['dutyClearCfcId']=32
    steps[4]['arrivalTerritory']=156
    require([v['scene'] for v in steps[4]['scenes']]==[20],'arrival scene')
    require(contract['finalDeathBinding'] is None and not contract['registered'],'review new runtime evidence')
    require(any(s['method']=='SystemTalk' for s in scenes[20]),'presentation only')
    places={1010891:5579029,1010855:5578843,1011122:5578845,1011123:5578846,1008969:4725177,
            1010854:5578574,1010881:5572581,1010857:5578855,1011124:5578859,1010856:5584401,1010858:5578527}
    layouts={zone:read(f'../npcs/{zone}.json') for zone in (156,351)}
    expected={0:(1010891,[0,1]),1:(1008969,[6]),2:(1010881,[11]),5:(1010881,[21]),
              6:(1010857,[25]),255:(1010858,[32])}
    require(any(v['args']==[True] and v.get('condition','').endswith('== SEQ_5 and p3 == ACTOR6')
                for v in events) and defs['ACTOR6']==1010881 and
            any(s.get('speakerKey')=='DOMANPEOPLE00366' for s in scenes[21]),'return speaker')
    require([v['headScene'] for v in steps[3]['interactions'] if v['actorId']==1010881]==[19],
            'unconfirmed conversation must not advance')
    for seq,st in steps.items():
        for rule in st['interactions']:
            actor=rule['actorId']
            it,=[v for v in doc['interactions'] if v['sequence']==seq and v['actor']['id']==actor]
            require(rule['completesStep']==it['completesStep'] and
                    rule['playPlan']==it['playPlan'] and
                    [v['scene'] for v in rule['playPlan']]==[s['scene'] for s in it['scenes']],'scene mapping')
            if rule['headScene'] in (6,11,19):
                it['scenes'][-1]['fadeOutWithoutFadeIn']=True
                for sc in st['scenes']:
                    if sc['scene']==rule['headScene']:
                        sc['fadeOutWithoutFadeIn']=True
            if seq==4:
                require(actor==5020000 and rule['trigger']=='duty-entry' and rule['headScene']==20 and
                        not rule['completesStep'] and it['scenes'][0]['role']=='system-message','arrival handler')
                it.update(arrivalTerritory=156,basis=['Territory listener and return objective. Scene 20 inferred.'])
                continue
            zone=156 if actor==1010881 else 351
            key=places[actor]
            row,=[r for r in layouts[zone]['npcs'] if r['instanceId']==key and r['enpcBaseId']==actor]
            require(any(h.get('questId')==65902 for h in row['handlers']),'NPC handler')
            rule['placement']=it['placement']=dict(territoryId=zone,levelRow=key)
            if rule['completesStep']:
                npc,=st['targetEnpc']
                require(npc['territoryId']==zone and npc['levelRow']==key and npc['enpcBaseId']==actor and
                        dist(row['position'],npc['position'])<.01,'NPC layout')
        require([(r['actorId'],[s['scene'] for s in r['playPlan']]) for r in st['interactions']
                 if r['completesStep']]==([expected[seq]] if seq in expected else []),'progress')
    q.update(sceneMapFile='trial/scenes/65902.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_TOWER',requires='OF_QUEST_TRIAL=65902',
                        source='TC objectives, Lua, NPC layouts and duty result contract 32',
                        contract=['Sequence 3 requires CFC 32 in 1063. Return to 156 only at sequence 4.',
                                  'Actor 1010881 handles the next talk. Report at 32 to 1010858.'],
                        unverified=['Scenes 5 (695) and 26 (698 then 699) have no confirmed trigger. Do not attach by order.',
                                    'Scene 19 is unconfirmed and cannot complete the duty.',
                                    'Scene 20 is a candidate return message only. No companion grant.',
                                    'Verify fades at 6, 11 and 19, timing at 20 and Doman dialogue 21.',
                                    'No runtime boss binding. Offline only.']))
    doc.update(override='Trial only. Keep 5010000 and 5020000 separate. Scene 19 is not proof of victory.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
    return {'trial/65902.json':q,'trial/scenes/65902.json':doc}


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
    print('PASS 65902: CFC 32, result in 1063, return to 156. Live OPEN.')
