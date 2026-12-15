"""Rebuild the opt-in Copperbell route, separating CFC 3 from the QB44 prompt."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
QUESTS = ROOT / 'data/original-client/quests'
ACTORS = [
    (1001353,130,3146810,'MOMODI'), (1004621,130,4088929,'PAINTEDMESA'),
    (1002285,140,3921235,'STONETORCH'), (1004623,140,4088938,'ISILDAURE'),
    (1004624,140,4088939,'ALIANNE'),
]
PLAN = {0:[0],1:[1],2:[2,3,4,1],3:[3,4,2],4:[1],5:[],255:[0]}
CREDIT = {(0,0):1,(1,1):2,(2,2):3,(255,0):None}


def require(ok, label):
    if not ok:
        raise ValueError('66196: '+label)


def read(name):
    return json.loads((QUESTS/name).read_bytes())


def split_prompt(q,doc,scenes):
    # Scene 9 speaks as the duty guard. Scene 10 has no speaker. Its ACTOR1
    # association follows the post-duty objective and is not yet live-confirmed.
    battle, = read('../quest-battles/instance-qb44.json')['battles']
    require((battle['questId'],battle['questBattleId'],battle['promptSeq'],battle['promptStepType'],
             battle['promptScene'],battle['battleSeq'],battle['hostTerritoryId'],battle['territoryTypeId'],
             battle['cfc'],battle['levelSync'])==(66196,44,4,'talk',10,5,130,274,338,21) and
            [(x['kind'],x['id']) for x in battle['promptActors']]==[('npc',1004621)],'QB44 binding')
    require(scenes[10][0]['method']=='YesNoQuestBattle' and scenes[10][0]['args']==[{'define':'QUESTBATTLE0'}]
            and [s['method'] for s in scenes[11]]==['return'] and
            any(s['method']=='PlayCutScene' for s in scenes[12]),'battle prompt and unassigned scenes')
    require([(x['sequence'],x['actor']['id']) for x in doc['noScene']]==
            [(3,5010000),(4,1004621),(5,5020000)],'original noScene rows')
    guard,obj=doc['interactions'][8:10]
    before,after=q['steps'][3:5]
    rule=before['interactions'][-1]
    require([s['scene'] for s in guard['scenes']]==[9,10] and guard['playPlan']==rule['playPlan'] and
            guard['actor']['id']==rule['actorId']==1002285 and rule['startsQuestBattle']['questBattleId']==44 and
            obj['headScene']==12 and obj['actor']['id']==2001854 and obj['actor']['listenerRow']==10 and
            [(x['actorId'],x['headScene']) for x in after['interactions']]==[(2001854,12)] and
            [(x['eobjId'],x['levelRow']) for x in after['targetEobj']]==[(2001854,None)],'original split')
    prompt=guard['scenes'].pop()
    require(prompt['startsQuestBattle']['questBattleId']==44 and not guard['scenes'][0]['startsQuestBattle'],'prompt identity')
    for row in [guard,rule]:
        row.update(startsQuestBattle=None,playPlan=row['playPlan'][:1],confidence='order-dp')
    guard.update(basis=['STONETORCH reminder only; QB44 requires post-duty ACTOR1'])
    for row in doc['interactions']:
        if row['sequence']==3:
            row['stepType']='instance-entry'
    actor=doc['noScene'].pop(1)['actor']
    actor.update(listenerRow=9)
    meta=dict(trigger='talk',headScene=10,confidence='order-dp',
              playPlan=[dict(scene=10,playAfter=None,when=None)],hasCutscene=False,handsOverItems=False,
              tradeItems=[],startsQuestBattle=prompt['startsQuestBattle'],completesStep=False)
    doc['interactions'][9]=dict(meta,sequence=4,actor=actor,stepType='talk',scenes=[prompt],
        basis=['INFERRED: post-duty ACTOR1 objective, listener 9, QB44 promptActors'],
        nextSequenceOnComplete=None,needsFadeOrZoneMove=False,label='INFERRED: awaiting live check')
    after.update(targetEobj=[],interactions=[dict(meta,actorId=actor['id'],actorName=actor['name'])],
                 scenes=[dict(scene=10,offer=False,accepted=False,reward=False,completed=False)])
    doc['noScene'][0]['stepType']='instance-entry'
    doc['noScene'].insert(1,dict(sequence=4,actor=obj['actor'],stepType='talk',reason='unknown EObj site and cutscene order'))
    doc['unusedScenes'].append(dict(scene=12,role='cutscene',reason='OPEN: no verified trigger'))
    doc['readiness'].update(stepsWithoutMapping=[],mappedForPlay=True,mappedButUnconfirmed=True)
    require(q['gates']==['steps [4] have no scene mapping'],'original mapping gate')
    q['gates']=[]


def build():
    q, = [x for x in read('definitions-e25d.json')['quests'] if x['questId']==66196]
    doc = read('scenes/66196.json')
    sheet = read('../../story/msq/quests/66196.json')
    script = read('../../story/scenes/66196.json')
    require(sheet['id']==q['questId']==doc['questId']==script['questId']==66196 and
            q['nativeId']=='ManFst205_00660' and q['level']==17 and
            q['requirements']['previous']==[66214] and q['requirements']['previousJoin']=='all','quest identity')
    require([(s['seq'],s['type']) for s in q['steps']]==list(zip(PLAN,
            ['accept','talk','talk','instance-entry','talk','quest-battle','report'])), 'objectives')
    require([(t['completesSeq'],t['targets'][0]['id'],[(p['territoryId'],p['levelId']) for p in t['levelDetails']])
             for t in sheet['objectives']['todos']]==[
                  (1,1004621,[(130,4088929)]),(2,1002285,[(140,3921235)]),
                  (3,5010000,[(1038,4217168)]),(4,1004621,[(130,4088929)]),
                  (5,5020000,[]),(255,1001353,[(130,3146810)])],'ToDo rows')
    duty, = [d for d in read('../catalogue/duties.json')['duties'] if d['id']==3]
    link, = q['instances']
    require((link['cfcId'],link['territoryId'],link['levelRequired'])==(3,1038,17) and
            duty['territoryType']==1038 and duty['instanceContent']['id']==3 and
            duty['instanceContent']['roundTripToCfc'] and duty['levelSync']==20 and
            any(r['quest']==66196 and r['param']=='INSTANCEDUNGEON0' for r in duty['msqRequiredBy']) and
            script['defines']['INSTANCEDUNGEON0']['value']==3,'CFC / InstanceContent')
    require(q['capabilities']==['instance-duty','quest-battle'] and
            script['defines']['QUESTBATTLE0']['value']==q['steps'][5]['questBattleId']==44 and
            doc['questBattleIds']==[44] and [b['questBattleId'] for b in q['questBattles']]==[44],'two separate clears')
    listeners = {i:row for i,row in enumerate((seq['seq'],x['id'],x['todoIndex'])
                 for seq in sheet['objectives']['sequences'] for x in seq['listeners'])}
    require(listeners.pop(5)==(3,5010000,2) and listeners.pop(11)==(5,5020000,4) and
            listeners.pop(10)==(4,2001854,255),'non-NPC listeners')
    actors = {x['id']:x.get('placementCandidates',[]) for x in sheet['scriptActors']}
    scenes = {x['scene']:x['steps'] for x in script['scenes']}
    require(any(s['method']=='LogMessageContentOpen' and s['args']==[{'define':'INSTANCEDUNGEON0'}]
                for s in scenes[3]),'guard opens content')
    require(all(any(s['method']==method for s in scenes[n]) for n,method in
                [(0,'QuestOffer'),(1,'QuestAccepted'),(13,'QuestReward'),(13,'QuestCompleted')]),'offer and report')
    split_prompt(q,doc,scenes)
    cursor = 0
    for step in q['steps']:
        seq = step['seq']
        if seq in (3,5):
            require(not step['targetEnpc'] and not step['targetEobj'],'result only')
            if seq==3:
                step['dutyClearCfcId']=3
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
                todo={1:0,2:1,4:3,255:5}[seq] if (seq,idx) in CREDIT or seq==4 else 255
                require(listeners.pop(it['actor']['listenerRow'])==(seq,npc,todo),'listener '+key)
            chain = [0,1] if seq==0 else [13] if seq==255 else [cursor]
            cursor += len(chain)
            require([s['scene'] for s in it['scenes']]==[s['scene'] for s in it['playPlan']]==chain and
                    it['playPlan']==rule['playPlan'] and it['headScene']==rule['headScene']==chain[0] and
                    (seq==4 or any(s.get('speakerKey')==speaker for s in scenes[chain[-1]])),'scene '+str(chain))
            require(it['completesStep']==rule['completesStep']==((seq,idx) in CREDIT) and
                    it['nextSequenceOnComplete']==CREDIT.get((seq,idx)), 'credit '+str(chain))
            it['placement']=rule['placement']=dict(territoryId=zone,levelRow=site)
    require(not listeners and len(doc['interactions'])==11 and cursor==12 and set(scenes)==set(range(14)),'coverage')
    q.update(sceneMapFile='trial/scenes/66196.json',trial=dict(switch='OF_QUEST_TRIAL',
        source='ManFst205_00660, TC listeners, ToDo placements, script speakers, CFC 3 and instance-qb44',
        unverified=['post-duty ACTOR1 prompt binding','cutscene 12 trigger and timing','entrance and exit','live clears']))
    return [('trial/66196.json',q),('trial/scenes/66196.json',doc)]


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
    print('PASS 66196: 11 NPC interactions, 12 mapped scenes, CFC 3 then QB44, scene 12 OPEN')
