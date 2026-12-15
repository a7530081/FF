"""Build the opt-in silver ore trial from local quest and placement data."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
QUESTS = ROOT / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS/name).read_bytes())


def require(ok, message):
    if not ok:
        raise ValueError('65843: '+message)


def build():
    q, = [row for row in read('definitions-e25d.json')['quests'] if row['questId']==65843]
    sheet = read('../../story/msq/quests/65843.json')
    doc = read('scenes/65843.json')
    script = read('../../story/scenes/65843.json')
    require(q['requirements']['previous']==[69388] and [s['seq'] for s in q['steps']]==[0,1,255], 'route')
    require([q[k]['enpcBaseId'] for k in ('issuer','receiver')]==[1001447,1001447], 'issuer and receiver')
    step = q['steps'][1]
    todo = sheet['objectives']['todos'][0]
    point, = todo['levelDetails']
    require(step['type']=='kill' and (point['object'],point['levelId'],point['territoryId'])==(2000268,3505674,141)
            and todo['qty']==0 and todo['completesSeq']==1, 'target')
    require(sheet['itemsUsed'][0]['eventItemId']==2000212, 'ore item')
    site, = [r for r in read('../npcs/141.json')['eobjs'] if
             (r['eobjBaseId'],r['instanceId'])==(2000268,3505674)]
    require({(o['eobjId'],o['levelRow']) for o in step['targetEobj']}=={(2000268,3505674)}
            and [round(x,3) for x in site['position']]==point['position'], 'ore site')
    step['targetEobj']=[dict(step['targetEobj'][0],position=site['position'],yaw=site['yaw'],layer=site['layer'],
                             layoutInstanceId=site['instanceId'])]
    scenes = {s['scene']:s['steps'] for s in script['scenes']}
    require([(r['sequence'],r['headScene']) for r in doc['interactions']]==
            [(0,0),(1,1),(1,2),(1,5),(1,8),(1,11),(255,13)], 'scene map')
    for r in doc['interactions']:
        if r['sequence']!=1:
            continue
        head = r['headScene']
        require(not r['completesStep'] and [x['method'] for x in scenes[head] if x['kind']!='return']==
                ['Inventory' if head==1 else 'ScenarioMessage'], 'notification is not credit')
    actors = {r['actor']['listenerRow']:r['actor'] for r in doc['interactions'] if r['sequence']==1}
    rows = {x['instruction']:x['layoutInstanceId'] for x in sheet['enemies']}
    bindings = read('../../story/msq/enemy-bindings.json')['quests']['65843']['enemies']
    locations = read('../spawns/141.json')['separate']['levelSheet']
    source = step['kills'][0]
    require((source['bnpcNameId'],source['bnpcBaseId'])==(575,187), 'enemy name and base')
    summary = [k for k in read('../quest-kills.json')['kills'] if k['questId']==65843]
    require(len(summary)==3 and all((k['seq'],k['count'],k['counter'],k['bnpcNameId'],k['bnpcBaseId'])==
            (1,3,'AL',575,187) for k in summary), 'shared counter')
    kills=[]
    for n,level in enumerate((3785130,3785131,3785134)):
        key = f'ENEMY{n}'
        binding = bindings[key]
        actor = actors[n+2]
        require(rows[key]==actor['condition'][1]==binding['layoutInstanceId']==level
                and actor['id']==binding['bNpcBaseId']==187 and binding['bNpcNameId']==575
                and binding['territory']['id']==141, key+' listener')
        row, = [r for r in locations if r['levelRowId']==level]
        twin = row['legacyTwin']
        require(twin['instanceId']==level and twin['baseEqual'] and twin['distanceM']<=.002
                and row['bnpcBase']['value']==187 and twin['bnpcNameId']==575 and
                twin['groupKey']==site['layer'], key+' placement')
        placement = dict(levelId=level,territoryId=141,mapId=row['mapId'],position=row['position'],
                         yaw=row['yaw'],radius=row['radius'],levelType=9,object=187,eventId=row['eventIdRaw'])
        # A per-kill counter would make these ambient kills. Only the ToDo owns AL.
        kills.append(dict(source,qty=1,counter=None,qtySource='one credit per distinct listener',
                          eventEnemy=dict(levelRow=level,placement=placement,
                                          evidence='TC Level, enemy binding and exact legacy twin')))
    step['kills']=kills
    step['todos'][0].update(qty=3,counter='UI8AL',counterMax=3)
    q.pop('gates',None)
    q.update(sceneMapFile='trial/scenes/65843.json',capabilities=['event-enemies','eobj-interact'],
             trial=dict(switch='OF_QUEST_TRIAL',source='TC listeners, Level rows and enemy bindings',
                        order='INFERRED',oreItem=2000212,
                        waveBasis='Adapted 1+2 waves. Count all three placements on UI8AL.',
                        unverified=['initial ore seed','Inventory reply','spawn timing','nameplates']))
    doc['override']=dict(trial=True,source='Unchanged scene order. Only host placement and kills give credit.')
    return [('trial/65843.json',q),('trial/scenes/65843.json',doc)]


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    check = parser.parse_args().check
    for name,obj in build():
        path = QUESTS / name
        text = json.dumps(obj,ensure_ascii=False,indent=1)+'\n'
        if check:
            require(path.read_text(encoding='utf-8')==text,'stale '+name)
        else:
            path.write_bytes(text.encode())
    print('PASS 65843 ore site 3505674, three 187/575 placements and shared AL')
