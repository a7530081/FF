"""Opt-in 66979. No arguments verifies the trial in memory."""
import argparse
from copy import deepcopy
from itertools import permutations
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('66979: ' + what)


def build():
    q, = [v for v in read('definitions-e25d.json')['quests'] if v['questId'] == 66979]
    doc = read('scenes/66979.json')
    lua = read('../../story/scenes/66979.json')
    sheet = read('../../story/msq/quests/66979.json')
    require(sheet['id']==lua['questId']==doc['questId']==66979 and q['level']==50 and
            q['requirements']['previous']==[66978] and
            [v['id'] for v in read('../../story/msq/quests/69419.json')['requirements']['previousQuests']]==[66979],
            'handoff')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==517 and rew['expFactor']==20 and not rew['items'] and
                [(r['itemId'],r['count']) for r in rew['optionalItems']]==[(7303,1),(7319,1),(7329,1),(5825,2)],
                'reward choice')
    steps = {v['seq']:v for v in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,3,4,5,255], 'steps')
    actors = {1008623:4620907,1008700:4620906,1004576:4101490,1001484:2464927,
              1001605:3955852,1006359:4264496,1009049:4841545}
    places = {}
    for zone in (130,141):
        for row in read(f'../npcs/{zone}.json')['npcs']:
            aid = row['enpcBaseId']
            if aid in actors and row['instanceId']==actors[aid]:
                require(aid not in places,'duplicate actor')
                places[aid]=(zone,row['position'])
    require([lua['defines'][f'ACTOR{i}']['value'] for i in range(7)]==list(actors),'speaker ids')
    for i,st in steps.items():
        for npc in st['targetEnpc']:
            aid = npc['enpcBaseId']
            zone,pos = places[aid]
            require(npc['territoryId']==zone==(130 if i<3 else 141) and npc['levelRow']==actors[aid]
                    and dist(pos,npc['position'])<.01,'layout')
    scenes = {r['scene']:r['steps'] for r in lua['scenes']}
    talks = {i:[s for s in v if s['method']=='Talk'] for i,v in scenes.items()}
    for i,speaker in [(1,'ALPHINAUD'),(2,'RAUBAHN'),(3,'SWIFT'),(4,'AMALBERGA'),(6,'LEOFRIC'),
                      (9,'ZAZAWAKA'),(13,'TREMBLEMAN01443'),(15,'TREMBLEMAN01443'),
                      (16,'TREMBLEMAN01443'),(17,'TREMBLEMAN01443')]:
        require(talks[i][0]['speakerKey']==speaker, f'speaker {i}')
    for i in (4,6):
        require(len(talks[i])==3 and len(talks[i+1])==1 and talks[i+1][0]['text']==talks[i][1]['text']
                and talks[i+1][0]['speakerKey']==talks[i][1]['speakerKey'],'repeat')
    for method,index in [('QuestOffer',0),('QuestAccepted',1),('QuestReward',16),('QuestCompleted',16)]:
        require([i for i,v in scenes.items() if any(s['method']==method for s in v)]==[index],method)
    counter = lua['hooks']['GetTodoArgs']['steps'][3]
    require(counter['condition'].endswith('p2 == 2') and
            counter['args']==[{'expr':'p1:GetQuestUI8AL(p0:GetQuestId())'},2] and
            steps[3]['todos'][0]['qty']==sheet['objectives']['todos'][2]['qty']==2,'guard count')
    emote = read('../e27-sys-emotes/emotes.json')['emotes']['35']
    require(emote['name']=='安撫' and emote['timeline0']==732 and emote['unlockLink']==0 and
            all('安撫' in text for text in (steps[255]['todos'][0]['text'],talks[15][0]['text'],
                                           sheet['objectives']['todos'][5]['text'])),'soothe')
    steps[255]['emoteIds']=[35]
    original={v['headScene']:v for v in doc['interactions']}
    rules={v['headScene']:v for st in steps.values() for v in st['interactions']}
    doc['interactions']=[]
    doc['unusedScenes']=[]
    # Use the listener slot from the original mapping, but the local Lua speaker and dialogue for the scene.
    order = {0:[0],1:[2],2:[3],3:[4,6,5,7,8],4:[9,10,11,12],5:[13,14],255:[16,15,17,18]}
    progress = {0,2,3,4,6,9,13,16}
    for seq,heads in order.items():
        st=steps[seq]
        st['interactions']=[]
        for head in heads:
            slot={2:3,3:4,4:5,6:7,15:17}.get(head,head)
            it,rule=deepcopy(original[slot]),deepcopy(rules[slot])
            aid=rule['actorId']
            require(it['sequence']==seq and it['actor']['id']==aid and it['playPlan']==rule['playPlan'],'slot')
            if head!=slot:
                v,=it['scenes']
                require(scenes[head][-1]['method']=='return' and scenes[head][-1]['args']==[],'talk return')
                fades=[s['method'] for s in scenes[head] if s['method'] in ('FadeIn','FadeOut')]
                require(fades==(['FadeIn','FadeOut'] if head==2 else []),'fade')
                v.update(scene=head,speakers=list(dict.fromkeys(s['speakerKey'] for s in talks[head])),
                         talkLines=len(talks[head]),fadeOutWithoutFadeIn=bool(fades),hasFade=bool(fades))
                it.update(needsFadeOrZoneMove=bool(fades),basis=['Lua speaker and quest target, inferred timing'],
                          alignCost=None)
                it.pop('e25cPrevious',None)
                for x in (it,rule):
                    x.update(headScene=head,confidence='join',playPlan=[dict(scene=head,playAfter=None,when=None)])
            if head not in progress:
                it['nextSequenceOnComplete']=None
            for x in (it,rule):
                x.update(completesStep=head in progress,placement=dict(territoryId=places[aid][0],levelRow=actors[aid]))
            st['interactions'].append(rule)
            doc['interactions'].append(it)
        if seq in (1,2):
            st['scenes'][0]['scene']=heads[0]
        require([v['actorId'] for v in st['interactions'] if v['completesStep']]==
                [v['enpcBaseId'] for v in st['targetEnpc']],f'targets {seq}')
    require(sorted(s['scene'] for it in doc['interactions'] for s in it['scenes'])==sorted(scenes),'scene set')
    guards={v['actorId']:v['headScene'] for v in steps[3]['interactions'] if v['completesStep']}
    require(guards=={1001484:4,1001605:6},'guards')
    for a,b in permutations(guards):
        seen=set()
        for actor,scene,expected in [(a,guards[a],1),(a,guards[a]+1,1),(1004576,8,1),(b,guards[b],2)]:
            rule,=[r for r in steps[3]['interactions'] if r['actorId']==actor and r['headScene']==scene]
            if rule['completesStep']:
                seen.add(actor)
            require(len(seen)==expected,'unique guards')
    q.update(sceneMapFile='trial/scenes/66979.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_UNREST',requires='OF_QUEST_TRIAL=66979',
                        source='TC quest objectives, NPC layout, Lua dialogue and GetTodoArgs, emote catalogue',
                        contract=['Count both distinct guards via 4 and 6 in either order. 5 and 7 never count.',
                                  'Require soothe 35 on 1009049 before scene 16. Neither 15 nor 17 completes.'],
                        unverified=['Scene 2 ends faded out. Client recovery and reward choices need a live check.',
                                    'Guard repeat dispatch, prompt 15 and wrong emote 17 are inferred.',
                                    'QST_COMP_CHK_01 66409 is not a sheet prerequisite. Branch use OPEN.']))
    doc.update(override='Trial only. Prioritize speakers over inferred ordering. Only scene 16 reports.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True,stepsWithOrderDpOnly=[])
    return {'trial/66979.json':q,'trial/scenes/66979.json':doc}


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
    print('PASS 66979: seven NPCs, both guard orders, soothe 35, reward choices. Live OPEN.')
