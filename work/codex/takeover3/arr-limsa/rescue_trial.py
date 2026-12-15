"""Rebuild the opt-in 66002 route from local quest, scene and placement tables."""
import json
from pathlib import Path

root = Path('data/original-client/quests')
def read(name):
    return json.loads((root / name).read_bytes())

q = next(x for x in read('definitions-e25d.json')['quests'] if x['questId']==66002)
doc = read('scenes/66002.json')
zone = read('../npcs/134.json')
story = read('../../story/scenes/66002.json')
s = q['steps']
assert [x['seq'] for x in s]==[0,1,2,3,4,5,255] and s[1]['emoteIds']==[12]
assert s[2]['todos'][0]['counter']=='UI8AL' and s[2]['todos'][0]['qty']==3
assert all(k['todoIndex']==255 for k in s[2]['kills'])
s[2].update(type='talk', kills=[])
s[5]['type']='deliver-item'
for step, heads in zip(s, ((0,), (1,), (8,11,14), (24,), (31,), (33,), (36,)), strict=True):
    step['interactions']=[i for i in step['interactions'] if i['headScene'] in heads]
    assert tuple(i['headScene'] for i in step['interactions'])==heads
    step['targetEobj']=[]
bag = next(o for o in zone['eobjs'] if (o['eobjBaseId'],o['instanceId'])==(2001279,3929264))
s[4]['targetEobj']=[dict(eobjId=2001279,name=bag['name'],levelRow=3929264,layoutInstanceId=3929264,
                          territoryId=134,position=bag['position'],yaw=bag['yaw'],layer=bag['layer'],radius=1.0,evidence='client-sheet')]
rows = {i['headScene']:i for i in doc['interactions']}
for n, speaker in enumerate(('AYLMER','EYRIMHUS','SOZAIRARZAI')):
    target=s[2]['targetEnpc'][n]
    uid,slot,head=1002641+n,3929261+n,8+3*n
    npc=next(p for p in zone['npcs'] if (p['instanceId'],p['enpcBaseId'])==(slot,uid))
    assert target['enpcBaseId']==uid and target['name']==npc['name']
    steps=next(x['steps'] for x in story['scenes'] if x['scene']==head)
    assert any(x.get('speakerKey')==speaker for x in steps) and any(x['kind']=='walk_out' for x in steps)
    target.update(territoryId=134,levelRow=slot,position=npc['position'],evidence='client-sheet')
    row=rows[head]
    row['actor'].update(id=uid,name=npc['name'],define='ACTOR'+str(n+2),listenerKind='npc',listenerRow=n+3,condition=[0,0])
    row.update(stepType='talk',completesStep=True,nextSequenceOnComplete=None,confidence='INFERRED',
               basis=['speaker and walk-out, one rescue per actor, AL gate owned by rules'])
    s[2]['interactions'][n].update(actorId=uid,actorName=npc['name'],confidence='INFERRED',completesStep=True)
for step in s:
    for interaction in step['interactions']:
        row=rows[interaction['headScene']]
        row['stepType']=step['type']
        if step['seq'] in (5,255):
            item=2000356+int(step['seq']==255)
            trade=next(x for x in interaction['tradeItems'] if x['eventItemId']==item)
            row['tradeItems']=interaction['tradeItems']=[dict(trade,count=1)]
doc['interactions']=[rows[i['headScene']] for step in s for i in step['interactions']]
doc['noScene']=[i for i in doc['noScene'] if i['actor']['id']!=1002641]
doc['override']=dict(trial=True,source='INFERRED speaker + listener + placement; confirm on client')
q.pop('gates')
q.update(capabilities=['emote','eobj-interact'],sceneMapFile='trial/scenes/66002.json',
         trial=dict(order='INFERRED',source='definitions-e25d + SubSea054_00466 + npcs/134',
                    unverified=['rescue scene order','non-counting enemy placement and timing','bag interaction','both trades']))
for path, obj in [('trial/66002.json',q),('trial/scenes/66002.json',doc)]:
    (root/path).write_bytes((json.dumps(obj,ensure_ascii=False,indent=1)+'\n').encode())
