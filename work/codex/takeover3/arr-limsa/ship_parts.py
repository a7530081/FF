"""Reconcile ship part locations and item IDs without replacing the old station fixture."""
import json
from pathlib import Path

root = Path('data/original-client/quests')
def read(path):
    return json.loads((root/path).read_bytes())

q=read('trial/65951.json')
sheet=read('../../story/msq/quests/65951.json')
scene=read('../../story/scenes/65951.json')
placements=read('../spawns/135.json')['separate']['levelSheet']
objects=read('../npcs/135.json')['eobjs']
params={r['instruction']:r['value'] for r in sheet['questParams']}
listeners=next(r['listeners'] for r in sheet['objectives']['sequences'] if r['seq']==2)
step=q['steps'][2]
assert step['seq']==2 and step['type']=='kill'
assert len(step['targetEobj'])==len(step['kills'])==3
parts=[]
for n,(obj,enemy) in enumerate(zip(step['targetEobj'],step['kills'],strict=True)):
    site=obj['levelRow']
    base=obj['eobjId']
    assert params[f'EOBJECT{n}']==base
    npc,=[x for x in objects if (x['eobjBaseId'],x['instanceId'])==(base,site)]
    assert npc['name']==obj['name']
    obj.update(position=npc['position'],yaw=npc['yaw'],layer=npc['layer'],layoutInstanceId=site)
    item,=[x for x in sheet['itemsUsed'] if x['name']==obj['name']]
    level=params[f'ENEMY{n}']
    target=next(x for x in listeners if x['id']==base)
    guard=next(x for x in listeners if x.get('layoutInstanceId')==level)
    assert target['todoIndex']==n+1 and guard['id']==170 and guard['todoIndex']==255
    row,=[r for r in placements if r['levelRowId']==level]
    twin=row['legacyTwin']
    assert row['bnpcBase']['value']==170 and twin['instanceId']==level and twin['baseEqual']
    assert twin['distanceM']<=.002 and twin['bnpcNameId']==enemy['bnpcNameId']==570
    enemy['eventEnemy']['levelRow']=level
    enemy['eventEnemy']['placement'].update(levelId=level,position=row['position'],yaw=row['yaw'],radius=row['radius'])
    parts.append([base,site,level,item['eventItemId']])
assert parts==[[2000769,3781818,3781826,2000223],[2000770,3781824,3781831,2000224],[2000771,3781825,3781834,2000222]]
for n in (3,6,9,12,15,18):
    assert [x['method'] for x in scene['scenes'][n]['steps'] if x['kind']!='return']==['ScenarioMessage']
assert any(x['method']=='NpcTrade' for x in scene['scenes'][21]['steps'])
q['capabilities']=['event-enemies','eobj-interact','hand-over']
q['trial']=dict(order='INFERRED',source='SubSea118 local listeners, event items and Level rows',
                shipParts=parts,unverified=['ambush timing','collection after defeating each guard','enemy nameplates'])
(root/'trial/ship-parts').mkdir(exist_ok=True)
(root/'trial/ship-parts/65951.json').write_bytes((json.dumps(q,ensure_ascii=False,indent=1)+'\n').encode())
