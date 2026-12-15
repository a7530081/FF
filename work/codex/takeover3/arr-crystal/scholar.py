"""Opt-in 65618. No arguments verifies the trial in memory."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('65618: ' + what)


def build():
    q, = [v for v in read('definitions-e25d.json')['quests'] if v['questId'] == 65618]
    doc = read('scenes/65618.json')
    lua = read('../../story/scenes/65618.json')
    sheet = read('../../story/msq/quests/65618.json')
    require(sheet['id']==lua['questId']==doc['questId']==65618 and q['level']==50 and
            q['requirements']['previous']==[69423] and
            [v['id'] for v in read('../../story/msq/quests/65620.json')['requirements']['previousQuests']]==[65618],
            'handoff')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==658 and rew['expFactor']==20 and
                [(r['itemId'],r['count']) for r in rew['items']]==[(9335,1)] and
                not rew['optionalItems'],'fixed reward')
    scenes={r['scene']:r['steps'] for r in lua['scenes']}
    steps={s['seq']:s for s in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,255],'route')
    defs={k:v.get('value') for k,v in lua['defines'].items()}
    for method,index in [('QuestOffer',0),('QuestAccepted',1),('QuestReward',16),('QuestCompleted',16)]:
        require([i for i,v in scenes.items() if any(s['method']==method for s in v)]==[index],method)
    require(len(scenes[2])==1 and scenes[2][0]['method']=='return' and scenes[2][0]['args']==[],'empty handler')
    for index,cid in [(3,619),(15,620)]:
        cut,=[v for v in scenes[index] if v['method']=='PlayCutScene']
        require(cut['cutsceneIds']==[cid] and scenes[index][-1]['method']=='return' and
                scenes[index][-1]['args']==[],'empty cutscene return')
    require(any(v['method']=='FadeOut' for v in scenes[15]) and
            any(v['method']=='Skip' and v['args']==[dict(define='SKIP_FINALIZE_AUTO_FADEIN')] for v in scenes[15])
            and scenes[16][0]['method']=='FadeIn' and scenes[16][2]['method']=='QuestReward' and
            scenes[16][3]['condition']=='ret#2','report transition')
    require(any(v.get('speakerKey')=='MINFILIA' and '回到石之家' in v.get('text','') for v in scenes[9]) and
            '穆恩布瑞達' in steps[2]['journalText'] and '石之家' in steps[255]['journalText'],'handoff dialogue')
    layouts={z:read(f'../npcs/{z}.json') for z in (156,351)}
    hooks=lua['hooks']['IsAcceptEvent']['steps']
    require(hooks[0]['args']==[False] and 'SEQ_1 and p3 == EOBJECT0 and 1 <= p1:GetQuestUI8AL' in hooks[0]['condition']
            and hooks[1]['args']==[True] and hooks[1]['condition'].endswith('SEQ_1 and p3 == EOBJECT0'),'wait gate')
    obj,=steps[1]['targetEobj']
    row,=[v for v in layouts[156]['eobjs'] if v['instanceId']==5035253 and v['eobjBaseId']==2004661]
    loc,=sheet['objectives']['todos'][0]['levelDetails']
    ref=read('e27-gap-cap-1/65618.json')['e27gc1']['eobjPlacements']['2004661']
    candidate,=ref['layoutCandidates']
    require(steps[1]['type']=='wait-at-location' and defs['EOBJECT0']==obj['eobjId']==loc['object']==2004661
            and loc['levelId']==obj['levelRow']==ref['levelRow']==candidate['instanceId']==5035253 and
            candidate['territory']==loc['territoryId']==obj['territoryId']==156 and loc['levelType']==45 and
            row['layer']==candidate['layer']=='QST_GaiUse414' and dist(row['position'],obj['position'])<.01 and
            dist(row['position'],loc['position'])<.01,'wait location')
    obj.update(layoutInstanceId=5035253,layer=row['layer'],position=row['position'],yaw=row['yaw'])
    lookup=read('../../../work/codex/lookups/05-event-actions.json')['declared_parameter_ids']
    symbol='EVENT_ACTION_WAITING2_MIDDLE'
    wait,=[v for v in lookup if v['id']==defs[symbol]==12]
    action=wait['row']
    require(any(v['quest']==65618 and v['symbol']==symbol for v in wait['uses']) and
            (action['Name'],action['CastTime'],action['StartAnimation'],action['LoopAnimation'],action['EndAnimation'])
            ==('等待',5,175,176,177),'native action')
    steps[1].update(eventActionId=12,eventAction=action)
    require([s['scene'] for s in doc['unusedScenes']]==[2,15],'original unbound scenes')
    doc['unusedScenes']=[v for v in doc['unusedScenes'] if v['scene']==2]
    for seq,actor,zone,key,plan in [(0,1010147,351,5034809,[0,1]),(1,2004661,156,5035253,[3]),
                                    (2,1010039,156,5035260,[9]),(255,1010147,351,5034809,[15,16])]:
        step=steps[seq]
        rule,=[r for r in step['interactions'] if r['actorId']==actor]
        it,=[r for r in doc['interactions'] if r['sequence']==seq and r['actor']['id']==actor]
        require(it['playPlan']==rule['playPlan'] and it['completesStep']==rule['completesStep']==(seq!=1),
                'original binding')
        if seq!=1:
            npc,=step['targetEnpc']
            placed,=[v for v in layouts[zone]['npcs'] if v['enpcBaseId']==actor and v['instanceId']==key]
            require((npc['enpcBaseId'],npc['territoryId'],npc['levelRow'])==(actor,zone,key) and
                    any(h.get('questId')==65618 for h in placed['handlers']) and
                    dist(npc['position'],placed['position'])<.01,'NPC')
        if seq==0:
            when=rule['playPlan'][1]['when']
            require((when['returnIndex'],when['op'],when['value'])==(0,'==',1),'acceptance')
        if seq==1:
            require(it['scenes'][0]['cutscenes'][0]['id']==619,'arrival cutscene')
            rule.update(completesStep=True,confidence='e27-inferred')
            it.update(completesStep=True,confidence='e27-inferred',nextSequenceOnComplete=2,
                      basis=['INFERRED wait completes only after arrival scene 3. Scene 2 is empty.'])
        if seq==255:
            require(rule['headScene']==16,'original report')
            for r in (rule,it):
                r.update(headScene=15,hasCutscene=True,confidence='e27-inferred',
                         playPlan=[dict(scene=15,playAfter=None,when=None),dict(scene=16,playAfter=15,
                                   when=dict(returnIndex=None,op='any',value=None,meaning='after cutscene 620 returns'))])
            it.update(needsFadeOrZoneMove=True,basis=['INFERRED scene 15 fade-out before scene 16 fade-in.'])
            it['scenes'].insert(0,dict(scene=15,role='cutscene',returns=[dict(cond=None,args='[]')],
                isCutscene=True,cutscenes=[dict(define='CUT_SCENE_N_02',id=620)],fadeOutWithoutFadeIn=True,
                hasFade=True,handsOverItems=False,startsQuestBattle=None,speakers=[],talkLines=0,
                offer=False,accepted=False,reward=False,completed=False,empty=False))
        rule['placement']=it['placement']=dict(territoryId=zone,levelRow=key)
        require([s['scene'] for s in it['scenes']]==[p['scene'] for p in rule['playPlan']]==plan and
                sum(v['completesStep'] for v in step['interactions'])==1,'progress')
    q.update(sceneMapFile='trial/scenes/65618.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_SCHOLAR',requires='OF_QUEST_TRIAL=65618',
                        source='TC objectives, Lua, NPC layouts, e27-gap-cap-1 and 05-event-actions',
                        contract=['Wait at 5035253, action 12 CastTime 5. Scene 3 completes the wait.',
                                  'Talk in 156 then return to 351. Only scene 16 reports.'],
                        unverified=['Scene 2 is empty. Wait timing units and on-screen completion OPEN.',
                                    '15 to 16 inferred. Verify cutscene 620 fade recovery and reward response live.']))
    doc.update(override='Trial only. Inferred wait credit and cutscene before report.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True,stepsWithOrderDpOnly=[])
    return {'trial/65618.json':q,'trial/scenes/65618.json':doc}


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
    print('PASS 65618: wait at 5035253, action 12, cutscenes 619/620, reward. Live OPEN.')
