"""Rebuild the opt-in Sastasha route. A conversation can unlock CFC 4, never clear it."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
QUESTS = ROOT / 'data/original-client/quests'
# ACTOR0..9 in ManSea203. Position keys identify distinct NPC instances, not entity IDs.
ACTORS = [
    (1000972,128,1673081,'BADERON'), (1003621,129,4203677,'VMELLPA'),
    (1017075,138,6238941,'AIDE00675'), (1004472,138,4082815,'YELLOWJACKET'),
    (1004473,138,4082876,'AVERE'), (1004474,138,4082878,'LIAVINNE'),
    (1004475,138,4082920,'PAIYOREIYO'), (1004476,138,4082923,'EDDA'),
    (1004477,138,4082962,'ISILDAURE'), (1004478,138,4082963,'ALIANNE'),
]
# The actor order here follows the verified speakers, not just the row count.
PLAN = {0:[0],1:[1],2:[2,1],3:[3,2,4,5,6,7,8,9,1],4:[4,5,6,7,8,9,3],255:[0]}
CREDIT = {(0,0):1,(1,1):2,(2,2):3,(3,3):4,(255,0):None}


def require(ok, label):
    if not ok:
        raise ValueError('65781: '+label)


def read(name):
    return json.loads((QUESTS/name).read_bytes())


def build():
    q = read('e27-gap-cap-2/65781.json')
    lane = q.pop('e27')
    doc = read('scenes/65781.json')
    sheet = read('../../story/msq/quests/65781.json')
    script = read('../../story/scenes/65781.json')
    require(sheet['id']==q['questId']==doc['questId']==script['questId']==65781 and
            q['nativeId']=='ManSea203_00245' and q['level']==15 and
            q['requirements']['previous']==[66209,66210] and q['requirements']['previousJoin']=='any','quest identity')
    require([(s['seq'],s['type']) for s in q['steps']]==list(zip(PLAN,
            ['accept','talk','talk','talk','instance-entry','report'])), 'objectives')
    require([(t['completesSeq'],t['targets'][0]['id'],t['levelDetails'][0]['territoryId'],
              t['levelDetails'][0]['levelId']) for t in sheet['objectives']['todos']]==[
                  (1,1003621,129,4203677),(2,1017075,138,6238941),(3,1004472,138,4082815),
                  (4,5010000,1036,4217161),(255,1000972,128,1673081)],'ToDo rows')
    duty, = [d for d in read('../catalogue/duties.json')['duties'] if d['id']==4]
    link, = q['instances']
    require((link['cfcId'],link['territoryId'],link['levelRequired'])==(4,1036,15) and
            duty['territoryType']==1036 and duty['instanceContent']['id']==4 and
            duty['instanceContent']['roundTripToCfc'] and duty['levelSync']==18 and
            any(r['quest']==65781 and r['param']=='INSTANCEDUNGEON0' for r in duty['msqRequiredBy']) and
            script['defines']['INSTANCEDUNGEON0']['value']==4,'CFC / InstanceContent')
    require(q['capabilities']==['instance-duty'] and script['defines']['ACTOR10']['value']==5010000 and
            [(x['sequence'],x['actor']['id']) for x in doc['noScene']]==[(4,5010000)],'no dialogue clear')
    listeners = {x['index']:(x['ActorSpawnSeq'],x['Listener']) for x in lane['questListeners']}
    require(listeners.pop(12)==(4,5010000),'result listener')
    actors = {x['id']:x.get('placementCandidates',[]) for x in sheet['scriptActors']}
    scenes = {x['scene']:x['steps'] for x in script['scenes']}
    require(any(s['method']=='LogMessageContentOpen' and s['args']==[{'define':'INSTANCEDUNGEON0'}]
                for s in scenes[5]),'guard opens content')
    require(all(any(s['method']==method for s in scenes[n]) for n,method in
                [(0,'QuestOffer'),(1,'QuestAccepted'),(21,'QuestReward'),(21,'QuestCompleted')]),'offer and report')
    cursor = 0
    for step in q['steps']:
        seq = step['seq']
        if seq==4:
            require(not step['targetEnpc'] and not step['targetEobj'],'CFC only')
            step['dutyClearCfcId']=4
        else:
            npc,zone,site,_=ACTORS[PLAN[seq][0]]
            require([(p['enpcBaseId'],p['territoryId'],p['levelRow']) for p in step['targetEnpc']]==
                    [(npc,zone,site)],'objective NPC')
        rows = [it for it in doc['interactions'] if it['sequence']==seq]
        for idx,it,rule in zip(PLAN[seq],rows,step['interactions'],strict=True):
            npc,zone,site,speaker = ACTORS[idx]
            key = 'ACTOR'+str(idx)
            require(it['actor']['define']==key and script['defines'][key]['value']==npc and
                    npc==it['actor']['id']==rule['actorId'] and
                    [(p['territoryId'],p['levelId']) for p in actors[npc]]==[(zone,site)],'placement '+key)
            if seq:
                require(listeners.pop(it['actor']['listenerRow'])==(seq,npc),'listener '+key)
            chain = [0,1] if seq==0 else [cursor]
            cursor += len(chain)
            require([s['scene'] for s in it['scenes']]==[s['scene'] for s in it['playPlan']]==chain and
                    it['playPlan']==rule['playPlan'] and it['headScene']==rule['headScene']==chain[0] and
                    any(s.get('speakerKey')==speaker for s in scenes[chain[-1]]),'scene '+str(chain))
            require(it['completesStep']==rule['completesStep']==((seq,idx) in CREDIT) and
                    it['nextSequenceOnComplete']==CREDIT.get((seq,idx)), 'credit '+str(chain))
            it['placement']=rule['placement']=dict(territoryId=zone,levelRow=site)
    require(not listeners and len(doc['interactions'])==21 and set(scenes)==set(range(cursor)),'coverage')
    q.update(sceneMapFile='trial/scenes/65781.json',trial=dict(switch='OF_QUEST_TRIAL',
        source='ManSea203_00245, TC listeners, ToDo placements, script speakers and CFC 4',
        unverified=['cutscene and tutorial timing','entrance and exit','live duty clear']))
    return [('trial/65781.json',q),('trial/scenes/65781.json',doc)]


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    check=parser.parse_args().check
    for name,obj in build():
        path=QUESTS/name
        text=json.dumps(obj,ensure_ascii=False,indent=1)+'\n'
        if check:
            require(path.read_text(encoding='utf-8')==text,'stale '+name)
        else:
            path.write_bytes(text.encode())
    print('PASS 65781: 21 NPC interactions, 22 scenes, seq 4 waits for CFC 4 / territory 1036')
