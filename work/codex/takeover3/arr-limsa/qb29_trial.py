"""Build the opt-in SubSea057 route from local listeners and decoded scene metadata."""
import json
from pathlib import Path
root = Path('data/original-client/quests')
def read(name):
    return json.loads((root/name).read_bytes())

q=next(i for i in read('definitions-e25d.json')['quests'] if i['questId']==66005)
doc=read('scenes/66005.json')
story=read('../../story/scenes/66005.json')
listeners=read('../../story/msq/quests/66005.json')['objectives']['sequences']
scenes={s['scene']:s['steps'] for s in story['scenes']}
def lines(n):
    return [s['textKey'] for s in scenes[n] if s['kind']=='talk']
assert lines(5)==lines(11) and lines(17)==lines(19)
assert any(s['kind']=='walk_out' for s in scenes[11])
assert [i for i,ss in scenes.items() if any(s['kind']=='yes_no_battle' for s in ss)]==[19]
assert [s['seq'] for s in q['steps']]==[0,1,2,3,4,5,6,7,255]
assert q['steps'][5]['questBattleId']==29 and q['requirements']['previous']==[66004]
rows={i['headScene']:i for i in doc['interactions']}
flat={i['headScene']:i for st in q['steps'] for i in st['interactions']}
kept=[]
for st,source in zip(q['steps'],[0,2,3,11,17,None,27,29,30],strict=True):
    st['targetEobj']=[]
    if source is None:
        assert st['type']=='quest-battle' and not st['interactions']
        continue
    row,i=rows[source],flat[source]
    seq=st['seq']
    if seq in (3,4):
        target,=st['targetEnpc']
        listener=next(x for x in listeners if x['seq']==seq)
        actual,=[x for x in listener['listeners'] if x['todoIndex']!=255]
        assert actual['id']==target['enpcBaseId']==1002643+seq and actual['uint8A']==1
        assert any('SEQ_'+str(seq) in x.get('condition','') and
                   'p3 == ACTOR'+str(seq+1)+' and 1 <= p1:GetQuestUI8AL' in x['condition']
                   for x in story['hooks']['IsAcceptEvent']['steps'])
        st['todos'][0]['qty']=1
        head=11 if seq==3 else 19
        scene,=[s for s in row['scenes'] if s['scene']==head]
        if seq==4:
            assert scene['startsQuestBattle']['questBattleId']==29
        actor=dict(id=actual['id'],name=actual['name'],define='ACTOR'+str(seq+1),
                   listenerKind='npc',listenerRow=8 if seq==3 else 14,condition=[0,0])
        row.update(sequence=seq,actor=actor,scenes=[scene],nextSequenceOnComplete=seq+1,
                   basis=['TC listener, speaker and Lua action. Scene alignment inferred.'])
        i.update(actorId=actor['id'],actorName=actor['name'])
        for obj in (row,i):
            obj.update(headScene=head,confidence='order-exact',completesStep=True,
                       playPlan=[dict(scene=head,playAfter=None,when=None)])
        st['scenes']=[{k:scene[k] for k in ('scene','offer','accepted','reward','completed')}]
    assert row['actor']['id']==i['actorId']==st['targetEnpc'][0]['enpcBaseId']
    st['interactions']=[i]
    kept.append(row)
doc['interactions']=kept
doc['noScene']=[m for m in doc['noScene'] if (m['sequence'],m['actor']['id'])!=(4,1002647)]
doc['override']=dict(trial=True,source='INFERRED listener + walk-out + sole YesNoQuestBattle')
q.pop('gates')
q.update(sceneMapFile='trial/scenes/66005.json',trial=dict(order='INFERRED',source='SubSea057_00469 and TC objective listeners',
    unverified=['NPC scenes and AL transitions','post-battle cutscene 26 timing','QB29 enemy nameplate']))
for path,obj in [('trial/66005.json',q),('trial/scenes/66005.json',doc)]:
    (root/path).write_bytes((json.dumps(obj,ensure_ascii=False,indent=1)+'\n').encode())
