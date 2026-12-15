"""Build opt-in ManWil200 from local listeners, trade hooks and verified boarding placements."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'work/original-client-run'))
from envoy_scenes import project

QUESTS = ROOT / 'data/original-client/quests'
TARGETS = {
    0:(1004004,4077648,130,[0,1]), 1:(1001353,3146810,130,[2]),
    2:(1004433,4077455,130,[4]), 3:(2001667,4103454,130,[7,8]),
    4:(1002693,4081264,128,[11]), 5:(1001029,4054953,129,[16,17,18]),
    6:(1002695,4081477,128,[24]), 7:(2001670,4103492,128,[29,30]),
    8:(1002830,4081627,132,[35]), 255:(1000460,3854439,133,[42,43,44,45]),
}


def read(path):
    return json.loads((QUESTS/path).read_bytes())


def require(ok, label):
    if not ok:
        raise ValueError('66064: '+label)


def boarding(obj, seq):
    actor, site, zone, _ = TARGETS[seq]
    require((obj['eobjId'],obj['levelRow'],obj['territoryId'])==(actor,site,zone), 'boarding target')
    if seq==3:
        marker, = [e for e in read('../npcs/130.json')['eobjs'] if e['instanceId']==site]
        require(marker['eobjBaseId']==actor and marker['layer']=='QST_Man200' and marker['yaw']==0 and
                all(abs(a-b)<.00056 for a,b in zip(marker['position'],obj['position'],strict=True)), 'Ul dah layout')
        layer = marker['layer']
    else:
        # TC s1t1 planner.lgb transform at 4103492. The conversion cache is optional on other checkouts.
        layer = 'QST_MAN200'
        require(obj['position']==[-11.105,92.043,17.185], 'Limsa site')
        path = ROOT/'state/conversion-cache/territories/s1t1/scene/layers/planner.json'
        if path.is_file():
            marker, = [x for x in json.loads(path.read_bytes())['markers'] if x.get('InstanceId')==site]
            require(marker['type']=='EventObject' and marker['nativeData']['ParentData']['BaseId']==actor and
                    marker['layer']==layer and marker['transform']['rotation'][1]==0 and
                    [round(x,3) for x in marker['position']]==obj['position'], 'Limsa layout')
    obj.update(layoutInstanceId=site,layer=layer,yaw=0.0)


def build():
    q, = [row for row in read('definitions-e25d.json')['quests'] if row['questId']==66064]
    script = read('../../story/scenes/66064.json')
    doc = project(read('e27-gap-order-5/scenes/66064.json'), script, q)
    require(q['requirements']['previous']==[66088] and q['nativeId']=='ManWil200_00528', 'identity')
    require([s['seq'] for s in q['steps']]==list(TARGETS), 'sequence')
    scenes = {s['scene']:s['steps'] for s in script['scenes']}
    selected = []
    for step in q['steps']:
        seq = step['seq']
        actor, site, zone, plan = TARGETS[seq]
        row, = [r for r in doc['interactions'] if r['sequence']==seq and r['actor']['id']==actor]
        if seq in (3,7):
            obj, = [e for e in step['targetEobj'] if e.get('levelRow')]
            boarding(obj,seq)
            require(not row['completesStep'] and
                    row['pendingArrival']==dict(levelRow=site,origin=zone,destination=TARGETS[seq+1][2]), 'arrival')
            step.update(type='envoy-flight',targetEobj=[obj])
        else:
            npc, = step['targetEnpc']
            require((npc['enpcBaseId'],npc['levelRow'],npc['territoryId'])==(actor,site,zone), 'NPC')
            key = {0:0,1:1,2:2,4:3,5:5,6:6,8:7,255:9}[seq]
            require(script['defines']['ACTOR'+str(key)]['value']==actor and row['completesStep'], 'listener')
            step['targetEobj']=[]
        if seq in (4,8):
            speaker = '_STORMA_' if seq==4 else '_SERPENT_'
            lines = [r['textKey'] for r in scenes[plan[0]] if r['method']=='Talk']
            require(lines and all(speaker in line for line in lines), 'greeting')
        if seq in (5,255):
            require([it['eventItemId'] for it in row['tradeItems']]==[2000445 if seq==5 else 2000446], 'letter')
            if seq==5:
                step['type']='deliver-item'
        require([s['scene'] for s in row['playPlan']]==[s['scene'] for s in row['scenes']]==plan,'scene order')
        fields = ('trigger','headScene','confidence','playPlan','hasCutscene','handsOverItems',
                  'tradeItems','startsQuestBattle','completesStep')
        step['scenes']=[]
        step['interactions']=[dict(actorId=actor,actorName=row['actor']['name'],**{k:row[k] for k in fields})]
        selected.append(row)
    doc['interactions']=selected
    q.update(sceneMapFile='trial/scenes/66064.json',capabilities=['cutscene','hand-over'],
             trial=dict(switch='OF_QUEST_TRIAL',source='definitions-e25d.json + e27-gap-order-5 scenes + envoy_scenes.project',
                        order='INFERRED',unverified=['boarding and arrival timing','fare gates','cutscene fades']))
    return [('trial/66064.json',q),('trial/scenes/66064.json',doc)]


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
    print('PASS 66064 130->128->132, scenes 7/8 and 29/30, 2000445 and 2000446')
