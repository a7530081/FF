"""Opt-in 65614. No arguments verifies the trial in memory."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('65614: ' + what)


def build():
    q, = [v for v in read('definitions-e25d.json')['quests'] if v['questId'] == 65614]
    doc = read('scenes/65614.json')
    lua = read('../../story/scenes/65614.json')
    sheet = read('../../story/msq/quests/65614.json')
    require(sheet['id']==lua['questId']==doc['questId']==65614 and q['level']==50 and
            q['requirements']['previous']==[65613] and
            [v['id'] for v in read('../../story/msq/quests/69422.json')['requirements']['previousQuests']]==[65614],
            'handoff')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==1101 and rew['expFactor']==20 and
                [(r['itemId'],r['count']) for r in rew['items']]==[(9334,1)] and
                [(r['itemId'],r['count']) for r in rew['optionalItems']]==[(7295,1),(7305,1),(7311,1),(5825,2)],
                'fixed reward and options')
    scenes={r['scene']:r['steps'] for r in lua['scenes']}
    steps={s['seq']:s for s in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,3,4,255],'route')
    defs={k:v.get('value') for k,v in lua['defines'].items()}
    for method,index in [('QuestOffer',0),('QuestAccepted',1),('QuestReward',11),('QuestCompleted',11)]:
        require([i for i,v in scenes.items() if any(s['method']==method for s in v)]==[index],method)
    require([v['args'] for v in scenes[0] if v['method']=='return']==[[1],[0],[]] and
            [v['method'] for v in scenes[1] if v['method'] in ('FadeIn','FadeOut')][-1]=='FadeOut','offer and fade')
    for i,key in [(2,'ALPHINAUD'),(4,'ALPHINAUD'),(6,'DOORMANLOTUS'),(10,'ALPHINAUD'),(11,'ILBERD')]:
        require(any(v.get('speakerKey')==key for v in scenes[i]),'speaker')
    pop,=sheet['content']['popRanges']
    require(pop['id']==defs['POPRANGE0']==3878860 and pop['levelRow']['territoryId']==133,'return marker')
    require(doc['unusedScenes']==[dict(scene=6,role='talk')],'original gap')
    prompt,cancel,ret=scenes[6][-3:]
    require(prompt['method']=='YesNo' and prompt['args'][-1]==dict(define='DEFAULT_NO') and
            prompt['texts'][1:]==['是','否'] and '芙蓉圓桌' in prompt['text'] and
            cancel['method']=='p0.CancelEventScene' and cancel['condition']==f"ret#{prompt['id']} == false" and
            ret['method']=='return' and ret['args']==[],'default no, local cancellation and empty return')
    require([v['cutsceneIds'] for v in scenes[7] if v['method']=='PlayCutScene']==[[615],[616],[617]]
            and scenes[7][-1]['method']=='return' and scenes[7][-1]['args']==[],'three cuts')
    hooks=lua['hooks']['IsAcceptEvent']['steps']
    listener='== SEQ_3 and p3 == ACTOR4'
    require(any(v['args']==[True] and v.get('condition','').endswith(listener) for v in hooks) and
            any(v['args']==[False] and listener+' and 1 <= p1:GetQuestUI8AL' in v.get('condition','') for v in hooks),
            'doorman listener')
    # Trial handshake only. Lua does not return the YesNo value. Missing confirmation must never mean yes.
    gate=dict(returnIndex=0,op='==',value=1,meaning='INFERRED explicit confirmation only, no fallback on []')
    for raw,ok in [([],False),([0],False),([-1],False),([2],False),([1],True)]:
        require((bool(raw) and raw[gate['returnIndex']]==gate['value'])==ok,'confirmation')
    plan=[dict(scene=6,playAfter=None,when=None),dict(scene=7,playAfter=6,when=gate)]
    route={0:(1010191,[0,1]),1:(1010191,[2]),2:(1009130,[4]),3:(1000460,[6,7]),
           4:(1009130,[10]),255:(1010010,[11])}
    sites={1010191:(155,5040743),1010369:(155,5110399),1009130:(133,4867572),1010009:(133,5054066),
           1000460:(133,3854439),1010010:(132,5054069),1010011:(132,5054070)}
    require([defs[f'ACTOR{i}'] for i in range(7)]==list(sites),'actor order')
    layout={zone:read(f'../npcs/{zone}.json')['npcs'] for zone in (155,133,132)}
    todos={v['completesSeq']:v for v in sheet['objectives']['todos']}
    for seq,step in steps.items():
        for rule in step['interactions']:
            actor=rule['actorId']
            zone,key=sites[actor]
            row,=[v for v in layout[zone] if v['enpcBaseId']==actor and v['instanceId']==key]
            require(any(h.get('questId')==65614 for h in row['handlers']),'quest handler')
            it,=[v for v in doc['interactions'] if v['sequence']==seq and v['actor']['id']==actor]
            require(rule['completesStep']==it['completesStep'] and rule['playPlan']==it['playPlan'],'alignment')
            rule['placement']=it['placement']=dict(territoryId=zone,levelRow=key)
            if not rule['completesStep']:
                continue
            npc,=step['targetEnpc']
            require((npc['enpcBaseId'],npc['territoryId'],npc['levelRow'])==(actor,zone,key) and
                    dist(npc['position'],row['position'])<.01,'target placement')
            if seq:
                require([v['id'] for v in todos[seq]['targets']]==[actor] and
                        [v['levelId'] for v in todos[seq]['levelDetails']]==[key],'objective')
            if seq==0:
                when=rule['playPlan'][1]['when']
                require((when['returnIndex'],when['op'],when['value'])==(0,'==',1),'offer confirm')
                it['scenes'][-1]['fadeOutWithoutFadeIn']=True
                it['needsFadeOrZoneMove']=True
            if seq==3:
                require(rule['headScene']==7 and [v['id'] for v in it['scenes'][0]['cutscenes']]==[615,616,617],
                        'original ungated cutscene')
                for r in (it,rule):
                    r.update(headScene=6,playPlan=plan,confidence='e27-inferred')
                it['basis']=['INFERRED doorman prompt before the three council cuts. Explicit trial consent required.']
                it['scenes'].insert(0,dict(scene=6,role='confirm',returns=[dict(cond=None,args='[]')],
                    isCutscene=False,cutscenes=[],fadeOutWithoutFadeIn=False,hasFade=False,handsOverItems=False,
                    startsQuestBattle=None,speakers=['DOORMANLOTUS','Q1'],talkLines=1,offer=False,
                    accepted=False,reward=False,completed=False,empty=False))
            require([s['scene'] for s in it['scenes']]==[p['scene'] for p in rule['playPlan']],'scene chain')
        require([(r['actorId'],[v['scene'] for v in r['playPlan']]) for r in step['interactions']
                 if r['completesStep']]==[route[seq]],'single progress interaction')
    q.update(sceneMapFile='trial/scenes/65614.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_COUNCIL',requires='OF_QUEST_TRIAL=65614',
                        source='TC quest objectives, original scene map, Lua YesNo and three NPC layouts',
                        contract=['Trial requires explicit [1] from 6 before scene 7. Cancel, no and [] stop.',
                                  'Finish all cuts 615, 616, 617 before returning to Alphinaud. Report in 132.'],
                        unverified=['Scene 6 has a local YesNo and empty return. Explicit [1] is a trial assumption.',
                                    'Live use blocked pending scene 1 fade recovery and confirmation evidence.',
                                    'Return marker and internal cutscene transitions not verified live.']))
    doc.update(override='Trial only. Restore missing prompt. Do not infer success from a missing answer.',
               unusedScenes=[])
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True,stepsWithOrderDpOnly=[])
    return {'trial/65614.json':q,'trial/scenes/65614.json':doc}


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
    print('PASS 65614: route 155/133/132, explicit trial confirmation, cuts 615-617 and rewards. Live OPEN.')
