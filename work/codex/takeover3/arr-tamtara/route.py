"""Rebuild the opt-in Tam-Tara route. A conversation can unlock CFC 2, never clear it."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
QUESTS = ROOT / 'data/original-client/quests'
# ManFst204, actor placements and speakers verified against the local quest and scene tables.
ACTORS = [
    (1000100,132,1140490,'MIOUNNE'), (1004612,148,4084697,'GODSQUIVERBOW'),
    (1004619,148,4089310,'ISILDAURE'), (1004620,148,4089311,'ALIANNE'),
    (1004613,148,4084782,'DOLOROUSBEAR'), (1004614,148,4084784,'EMANAFA'),
    (1004615,148,4084785,'KIKINA'),
]
PLAN = {0:[0],1:[1,2,3,4,5,6],2:[2,3,4,5,6,1],255:[0]}
CREDIT = {(0,0):1,(1,1):2,(255,0):None}


def require(ok, label):
    if not ok:
        raise ValueError('66213: '+label)


def read(name):
    return json.loads((QUESTS/name).read_bytes())


def build():
    q, = [x for x in read('definitions-e25d.json')['quests'] if x['questId']==66213]
    doc = read('scenes/66213.json')
    sheet = read('../../story/msq/quests/66213.json')
    script = read('../../story/scenes/66213.json')
    require(sheet['id']==q['questId']==doc['questId']==script['questId']==66213 and
            q['nativeId']=='ManFst204_00677' and q['level']==16 and
            q['requirements']['previous']==[66212] and q['requirements']['previousJoin']=='all','quest identity')
    require([(s['seq'],s['type']) for s in q['steps']]==list(zip(PLAN,
            ['accept','talk','instance-entry','report'])), 'objectives')
    require([(t['completesSeq'],t['targets'][0]['id'],t['levelDetails'][0]['territoryId'],
              t['levelDetails'][0]['levelId']) for t in sheet['objectives']['todos']]==[
                  (1,1004612,148,4084697),(2,5010000,1037,4217165),
                  (255,1000100,132,1140490)],'ToDo rows')
    duty, = [d for d in read('../catalogue/duties.json')['duties'] if d['id']==2]
    link, = q['instances']
    require((link['cfcId'],link['territoryId'],link['levelRequired'])==(2,1037,16) and
            duty['territoryType']==1037 and duty['instanceContent']['id']==2 and
            duty['instanceContent']['roundTripToCfc'] and duty['levelSync']==19 and
            any(r['quest']==66213 and r['param']=='INSTANCEDUNGEON0' for r in duty['msqRequiredBy']) and
            script['defines']['INSTANCEDUNGEON0']['value']==2,'CFC / InstanceContent')
    require(q['capabilities']==['instance-duty'] and doc['noScene'][0]['actor']['listenerKind']=='duty' and
            [(x['sequence'],x['actor']['id']) for x in doc['noScene']]==[(2,5010000)],'no dialogue clear')
    listeners = {i:row for i,row in enumerate((seq['seq'],x['id'],x['todoIndex'])
                 for seq in sheet['objectives']['sequences'] for x in seq['listeners'])}
    require(listeners.pop(6)==(2,5010000,1),'result listener')
    actors = {x['id']:x.get('placementCandidates',[]) for x in sheet['scriptActors']}
    scenes = {x['scene']:x['steps'] for x in script['scenes']}
    require(any(s['method']=='LogMessageContentOpen' and s['args']==[{'define':'INSTANCEDUNGEON0'}]
                for s in scenes[2]),'guard opens content')
    require(all(any(s['method']==method for s in scenes[n]) for n,method in
                [(0,'QuestOffer'),(1,'QuestAccepted'),(14,'QuestReward'),(14,'QuestCompleted')]),'offer and report')
    cursor = 0
    for step in q['steps']:
        seq = step['seq']
        if seq==2:
            require(not step['targetEnpc'] and not step['targetEobj'],'CFC only')
            step['dutyClearCfcId']=2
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
                require(listeners.pop(it['actor']['listenerRow'])==(seq,npc,{1:0,255:2}.get(seq,255) if (seq,idx) in CREDIT else 255),'listener '+key)
            chain = [0,1] if seq==0 else [cursor]
            cursor += len(chain)
            require([s['scene'] for s in it['scenes']]==[s['scene'] for s in it['playPlan']]==chain and
                    it['playPlan']==rule['playPlan'] and it['headScene']==rule['headScene']==chain[0] and
                    any(s.get('speakerKey')==speaker for s in scenes[chain[-1]]),'scene '+str(chain))
            require(it['completesStep']==rule['completesStep']==((seq,idx) in CREDIT) and
                    it['nextSequenceOnComplete']==CREDIT.get((seq,idx)), 'credit '+str(chain))
            it['placement']=rule['placement']=dict(territoryId=zone,levelRow=site)
    require(not listeners and len(doc['interactions'])==14 and set(scenes)==set(range(cursor)),'coverage')
    q.update(sceneMapFile='trial/scenes/66213.json',trial=dict(switch='OF_QUEST_TRIAL',
        source='ManFst204_00677, TC listeners, ToDo placements, script speakers and CFC 2',
        unverified=['cutscene and tutorial timing','entrance and exit','live duty clear']))
    return [('trial/66213.json',q),('trial/scenes/66213.json',doc)]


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
    print('PASS 66213: 14 NPC interactions, 15 scenes, seq 2 waits for CFC 2 / territory 1037')
