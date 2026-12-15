"""Rebuild only the experimental 65939 route from local project data."""
import json
from pathlib import Path

root = Path('data/original-client/quests')
def read(file):
    return json.loads((root/file).read_bytes())

q=next(i for i in read('definitions-e25d.json')['quests'] if i['questId']==65939)
doc=read('scenes/65939.json')
a=read('../../story/scenes/65939.json')
zone=read('../npcs/138.json')
m=read('../../story/msq/quests/65939.json')
params={x['instruction']:x['value'] for x in m['questParams']}
assert [params[k] for k in ('QST_ACCEPT_CHECK','ITEM0','EOBJECT0','EOBJECT1','ENEMY0','ITEM1')]==[
    65940,2000343,2001260,2001261,3929855,2000344]
assert q['requirements']['previous']==[65938] and q['level']==10
sc={r['scene']:r['steps'] for r in a['scenes']}
assert any('IsQuestAccepted(QST_ACCEPT_CHECK)' in s.get('condition','') for s in sc[0])
assert any(s['method']=='Inventory' for s in sc[2])
assert all(any(s['method']=='ScenarioMessage' for s in sc[n]) for n in (6,9))
assert any(s['method']=='NpcTrade' for s in sc[11])
assert [s['seq'] for s in q['steps']]==[0,1,2,3,4,5,255]
rows=[]
for step,head in zip(q['steps'],[0,1,2,9,11,17,18],strict=True):
    seq=step['seq']
    item,=[x for x in step['interactions'] if x['headScene']==head]
    row,=[x for x in doc['interactions'] if x['headScene']==head]
    assert row['sequence']==seq and row['actor']['id']==item['actorId']
    step.update(interactions=[item], targetEobj=[])
    if seq in (2,3):
        base,site=(2001260,3929792) if seq==2 else (2001261,3929797)
        obj,=[x for x in zone['eobjs'] if (x['eobjBaseId'],x['instanceId'])==(base,site)]
        assert item['actorId']==base
        step['targetEobj']=[dict(eobjId=base,name=obj['name'],levelRow=site,layoutInstanceId=site,
            territoryId=138,position=obj['position'],yaw=obj['yaw'],layer=obj['layer'],evidence='client-sheet')]
        # Inventory and scenario messages never count as successful objective completion by themselves.
        step['scenes']=[]
        item['completesStep']=False
        row.update(completesStep=False,nextSequenceOnComplete=None)
    elif seq==4:
        assert [p['scene'] for p in row['playPlan']]==[11,12] and row['playPlan'][1]['when']['value']==1
        trade,=item['tradeItems']
        assert trade['eventItemId']==2000344
        item['tradeItems']=row['tradeItems']=[dict(trade,count=1)]
    rows.append(row)
kill,=q['steps'][3]['kills']
assert (kill['bnpcBaseId'],kill['bnpcNameId'],kill['qty'],kill['counter'])==(17,963,1,'UI8AL')
doc.update(interactions=rows,override=dict(trial=True,source='SubSea106_00403 trial with separate item and ignition confirmation'))
q.pop('gates')
q.update(sceneMapFile='trial/scenes/65939.json',trial=dict(order='INFERRED',source='local quest, scene and NPC placement tables',
    unverified=['inventory selection reply','ignition trigger timing','enemy nameplate','two-stage trade']))
for path,obj in [('trial/65939.json',q),('trial/scenes/65939.json',doc)]:
    (root/path).write_bytes((json.dumps(obj,ensure_ascii=False,indent=1)+'\n').encode())
