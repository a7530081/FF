"""66888 offline. Verify the selected scene chain, not the unplaced clip 463."""
import json
import os
from types import SimpleNamespace
from unittest.mock import patch
import station_flow as st
from test_beacon import accept,ack
from test_companies import talk,ret
from test_sastasha_quest import DATA,entry,flow,scenes

Q=66888
SW=dict.fromkeys(('OF_CARAVAN','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_EVENT_ENEMIES',
                  'OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN'),'1')
SW['OF_QUEST_TRIAL']=str(Q)
GIVER,FIRST,POST,CONTACT,REPORT=4622302,4622201,4622363,4622378,4620907


def state(seq,started=0):
    e=entry(seq,Q)
    if seq==2:
        e.update(counters=dict(caravanStarted=started))
    return e


def make(seq=0,started=0,done=(69417,),level=50):
    f=flow(130 if seq==255 else 140,0,done,level,Q)
    if seq:
        f.mirror.apply_entry(state(seq,started))
    return f


def audit():
    doc=json.loads((DATA.parent/'story/scenes/66888.json').read_bytes())
    steps={s['scene']:s['steps'] for s in doc['scenes']}
    assert doc['defines']['QST_ACCEPT_CHECK']['value']==66887
    for n in (0,1,3,10,17,26):
        assert not any(s.get('method') in ('FadeOut','WhiteFadeOut','PlayCutScene') for s in steps[n])
    assert any(s.get('method')=='PlayCutScene' for s in steps[18])


def visit(f,seq,site,head,nxt):
    assert talk(f,Q,site)==[head] and not f.on_scene_return(Q,head,53,[0,0]).rules
    assert talk(f,Q,site)==[head] and not ret(f,Q,head,1).rules
    assert talk(f,Q,site)==[head]
    op,=ret(f,Q,head).rules
    assert (op['op'],op['seq'],op['instance'],op['scene'],op['result'])==('talk',seq,site,head,1)
    assert not ret(f,Q,head).rules and not scenes(ack(f,op,state(nxt))) and not f.open


def raid(f):
    b=SimpleNamespace(evflow=f,in_world=True,zoning=False,a=SimpleNamespace(territory=140),
                      free=[1,2,3],next_id=0x40000001,c=SimpleNamespace(ipc=lambda *a,**kw:None),
                      L=lambda _:None,send=lambda *a,**kw:None)
    assert st.spawn_objects(b)==1 and not st.spawn_objects(b)
    assert not talk(f,Q,CONTACT) and not talk(f,Q,4620227)
    assert talk(f,Q,POST)==[10] and not f.on_scene_return(Q,10,53,[0,0]).rules
    assert talk(f,Q,POST)==[10] and not ret(f,Q,10,1).rules
    for ok in (False,True):
        assert scenes(f.on_talk(f.table.entity_of['eobj',POST],Q))==[10]
        op,=ret(f,Q,10).rules
        assert (op['op'],op['seq'],op['scene'],op['npc'],op['eobj'],op['instance'],op['result'])==(
            'interact',2,10,0,2003573,POST,1)
        assert not ret(f,Q,10).rules and not scenes(ack(f,op,state(2,int(ok)),ok))
    assert not st.spawn_objects(b) and ('eobj',POST) not in f.table.entity_of
    b.evflow=f=make(2,1)
    assert not st.spawn_objects(b) and not talk(f,Q,POST) and not talk(f,Q,CONTACT)
    f.on_rules(dict(type='quest-update',entry=state(3)))
    visit(f,3,CONTACT,17,255)
    f=make(2)
    assert talk(f,Q,POST)==[10]
    f.mirror.apply_entry(state(2,1))
    assert not ret(f,Q,10).rules


def run():
    audit()
    for key in (*SW,'OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE'):
        with patch.dict(os.environ,{key:{'OF_QUEST_VARS_SEED':'off','OF_QUEST_VARS_COMPLETE':'first'}.get(key,'0')}):
            assert not make().plans.get(Q),key
    assert not talk(make(done=[]),Q,GIVER) and not talk(make(level=49),Q,GIVER)
    f=make()
    assert talk(f,Q,GIVER)==[0]
    f.mirror.apply_entry(entry(1,66887))
    assert not ret(f,Q,0,1).rules and not talk(f,Q,GIVER)
    f=make()
    accept(f,Q,GIVER,state(1))
    visit(f,1,FIRST,3,2)
    raid(f)
    for choice in range(4):
        f=make(255)
        for args in ((),(0,),(1,),(1,4),(1,0xffffffff)):
            assert talk(f,Q,REPORT)==[26] and not ret(f,Q,26,*args).rules
        assert talk(f,Q,REPORT)==[26]
        op,=ret(f,Q,26,1,choice).rules
        assert (op['op'],op['scene'],op['instance'],op['choice'])==('complete',26,REPORT,choice)
        assert not ret(f,Q,26,1,choice).rules
        ack(f,op)
        assert Q in f.mirror.completed


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        run()
        print('PASS 66888 conflict, lookout, host defeat, reload and four choices. Scene 18 OPEN.')
