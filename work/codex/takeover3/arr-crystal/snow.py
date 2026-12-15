"""Opt-in 65611. No arguments verifies the trial in memory."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('65611: ' + what)


def build():
    q, = [v for v in read('definitions-e25d.json')['quests'] if v['questId'] == 65611]
    doc = read('scenes/65611.json')
    lua = read('../../story/scenes/65611.json')
    sheet = read('../../story/msq/quests/65611.json')
    require(sheet['id']==lua['questId']==doc['questId']==65611 and q['level']==50 and
            q['requirements']['previous']==[65610] and
            [v['id'] for v in read('../../story/msq/quests/65613.json')['requirements']['previousQuests']]==[65611],
            'handoff')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==2908 and rew['expFactor']==20 and not rew['items'] and not rew['optionalItems'],'reward')
    scenes={r['scene']:r['steps'] for r in lua['scenes']}
    steps={s['seq']:s for s in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,3,4,5,255],'route')
    defs={k:v.get('value') for k,v in lua['defines'].items()}
    for method,index in [('QuestOffer',0),('QuestAccepted',1),('QuestReward',27),('QuestCompleted',27)]:
        require([i for i,v in scenes.items() if any(s['method']==method for s in v)]==[index],method)
    require(not any(s['method']=='FadeOut' for v in scenes.values() for s in v),'explicit quest fades')
    for index,cid in [(8,611),(26,612)]:
        cut,=[v for v in scenes[index] if v['method']=='PlayCutScene']
        require(cut['cutsceneIds']==[cid] and scenes[index][-1]['method']=='return' and
                scenes[index][-1]['args']==[],'empty cutscene return')
    require(defs['TERRITORYTYPE0']==155 and defs['INSTANCEDUNGEON0']==27 and
            defs['UNLOCK_DUNGEON_SNOWCLOAK']==254 and
            any(s['method']=='ScreenImage' and s['args']==[dict(define='UNLOCK_DUNGEON_SNOWCLOAK')]
                for s in scenes[14]) and any(s['method']=='LogMessageContentOpen' and
                s['args']==[dict(define='INSTANCEDUNGEON0')] for s in scenes[14]),'unlock presentation')
    native,=sheet['content']['instanceContent']
    duty,=q['instances']
    require(native['instanceContentId']==native['cfcId']==duty['cfcId']==27 and
            native['territoryId']==duty['territoryId']==1062 and native['levelRequired']==duty['levelRequired']==50,
            'instance')
    contract=read('../duties/result-contracts/27.json')
    require((contract['quest'],contract['cfc'],contract['territory'],contract['partySize'],
             contract['clearSequence'])==(65611,27,1062,4,[4]),'result contract')
    todos=sheet['objectives']['todos']
    for seq,result,zone in [(4,5010000,1062),(5,5020000,155)]:
        obj,=[v for v in contract['objectives'] if v['seq']==seq]
        t=todos[seq-1]
        require(t['completesSeq']==seq and [v['id'] for v in t['targets']]==[result] and
                [v['territoryId'] for v in t['levelDetails']]==obj['territories']==[zone]
                and obj['result']==result and obj['acceptsClear']==(seq==4),'clear versus return')
    events=lua['hooks']['IsAcceptEvent']['steps']
    require(any(v['args']==[True] and v.get('condition','').endswith('== SEQ_5 and p3 == BASE_ID_TERRITORY_TYPE')
                for v in events),'territory arrival')
    director=lua['hooks']['IsAcceptDirectorResult']['steps']
    require([v['args'] for v in director[:3]]==[[False],[True],[False]] and
            '== SEQ_4 and p3 == DIRECTOR_RESULT_ID_INSTANCE_CONTENT and ... == INSTANCEDUNGEON0'
            in director[1]['condition'] and director[0]['condition'].startswith(director[1]['condition'])
            and 'GetQuestBitFlag8(p0:GetQuestId(), 1) == true' in director[0]['condition'],'result replay gate')
    # DutyQuestResults.ValidReturn requires the second row to be instance-entry with NO dutyClearCfcId.
    require(steps[4]['type']==steps[5]['type']=='instance-entry' and 'dutyClearCfcId' not in steps[5] and
            not any(r['completesStep'] for r in steps[4]['interactions']),'no conversation grants victory')
    steps[4]['dutyClearCfcId']=27
    steps[5]['arrivalTerritory']=155
    require([v['scene'] for v in steps[5]['scenes']]==[26],'arrival scene')
    places={1006444:4261568,1010001:5036005,1009996:5036018,1010054:5041719,1010002:5036017,1009997:5036019}
    layout=read('../npcs/155.json')
    expected={0:(1006444,[0,1]),1:(1010001,[2]),2:(1009996,[8]),3:(1010054,[14]),255:(1009996,[27])}
    for seq,st in steps.items():
        for rule in st['interactions']:
            actor=rule['actorId']
            it,=[v for v in doc['interactions'] if v['sequence']==seq and v['actor']['id']==actor]
            require(rule['completesStep']==it['completesStep'] and
                    rule['playPlan']==it['playPlan'] and
                    [v['scene'] for v in rule['playPlan']]==[s['scene'] for s in it['scenes']],'scene mapping')
            if seq==5:
                require(actor==5020000 and rule['trigger']=='duty-entry' and rule['headScene']==26 and
                        not rule['completesStep'] and it['scenes'][0]['cutscenes'][0]['id']==612,'arrival handler')
                it.update(arrivalTerritory=155,basis=['Territory listener, return objective and cutscene 612'])
                continue
            key=places[actor]
            row,=[r for r in layout['npcs'] if r['instanceId']==key and r['enpcBaseId']==actor]
            require(any(h.get('questId')==65611 for h in row['handlers']),'NPC handler')
            rule['placement']=it['placement']=dict(territoryId=155,levelRow=key)
            if rule['completesStep']:
                npc,=st['targetEnpc']
                require(npc['territoryId']==155 and npc['levelRow']==key and npc['enpcBaseId']==actor and
                        dist(row['position'],npc['position'])<.01,'NPC layout')
        require([(r['actorId'],[s['scene'] for s in r['playPlan']]) for r in st['interactions']
                 if r['completesStep']]==([expected[seq]] if seq in expected else []),'progress')
    q.update(sceneMapFile='trial/scenes/65611.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_SNOW',requires='OF_QUEST_TRIAL=65611',
                        source='TC quest objectives, Lua, NPC layouts and duty result contract 27',
                        contract=['Only sequence 4 accepts cleared CFC 27 in 1062. Sequence 5 requires return to 155.',
                                  'Arrival 26 is a cutscene, never a second victory. Report at 27.'],
                        unverified=['No explicit Lua FadeOut. Internal 611/612 transitions need live confirmation.',
                                    'This definition establishes neither runtime boss identity nor a victory.',
                                    'Arrival timing and unlock UI need live checks.']))
    doc.update(override='Trial only. Separate clear result 5010000 and return listener 5020000.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
    return {'trial/65611.json':q,'trial/scenes/65611.json':doc}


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
    print('PASS 65611: CFC 27, result in 1062, return to 155, 611/612 and report. Live OPEN.')
