"""Offline CFC 56. Real finder, director, zone changes and exit prompt with synthetic host replies.
No services or timers. Client response 929 and the exit answer are simulated, not live measurements.
"""
import os
import struct
from threading import RLock
from types import SimpleNamespace
from unittest.mock import patch

import bridge_front as bf
import duty_finder as df
import event_packets as ep
from test_ifrit_quest import make, guide, SW

TOKENS={'finder','finder-797','finder-929'}


def bridge():
    b=object.__new__(bf.BridgeConn)
    b.evflow=make(146,4)
    b.lock=RLock()
    b.logs=[]
    b.L=b.logs.append
    b.requests=[]
    b.link=SimpleNamespace(send=lambda **msg:b.requests.append(msg))
    b.a=SimpleNamespace(territory=146,char_class=2,e3_party='both',weather=1)
    b.packets=[]
    b.c=SimpleNamespace(zs=SimpleNamespace(chara={}),
                        ipc=lambda name,p,**kw:b.packets.append((name,bytes(p))))
    b.send=b.c.ipc
    b._conditions_release=lambda *a,**kw:None
    b._e17_zone_change=lambda m,iz:iz
    b.pending=[]
    b.status_lists={}
    b.status_sent={}
    b.free=list(range(1,90))
    b.next_id=0x40000100
    b.player=0x10000001
    b.actors={}
    b.party_ids=[]
    b.in_world,b.zoning=True,False
    return b


def enter(b):
    assert guide(b.evflow)==[dict(type='trial-duty-guide',cfc=56)]
    assert df.register_guide(b,56,TOKENS)
    assert b.requests==[dict(type='duty-op',ctx=df.FINDER_CTX,op='register',cfc=56)]
    with patch.object(df,'timeout_s',return_value=0):
        assert df.on_result(b,dict(ctx=df.FINDER_CTX,op='register',action='ready',accepted=True,cfc=56),TOKENS)
    assert df.state(b)==df.READY and len(b.requests)==1
    assert df.on_client(b,929,bytes(8),TOKENS)
    assert b.requests[-1]==dict(type='duty-op',ctx=df.FINDER_CTX,op='commence',answer='commence')
    assert df.state(b)==df.COMMENCING and not df.on_client(b,929,bytes(8),TOKENS)
    msg=dict(ctx=df.FINDER_CTX,op='commence',action='enter',accepted=True,cfc=56,
             territory=1045,x=-16,y=0,z=0,rot=0)
    assert not df.on_result(b,msg,TOKENS) and df.state(b)==df.ENTERING
    assert not df.register_guide(b,56,TOKENS) and len(b.requests)==2
    z=b.duty_enter_zone(msg)
    assert struct.unpack_from('<HHH',z['_initZone'],2)==(1045,1,56)
    b._duty_zone_in(z)
    assert df.state(b)==df.IDLE and len(b.requests)==2
    st=b.duty_director
    assert b.a.territory==1045 and st.row==20001 and st.inited
    b.in_world,b.zoning=True,False
    b._duty_client_trigger(struct.pack('<HxxIIII',bf.e3.TRIGGER_FINISH_ZONING,0,0,0,0))
    assert st.commenced and not st.completed
    return st


def test():
    b=bridge()
    st=enter(b)
    for ally in ('tank','healer','ranged'):
        b.r_spawn(dict(kind='ally',id=ally,jobId='GLA',level=20,name=ally,x=0,y=0,z=0,hp=50,hpMax=50))
    assert len(b.actors)==3 and sum(n=='NpcSpawn' for n,_ in b.packets)==3
    b.party_ids=list(b.actors)
    aid,e=next((k,v) for k,v in b.duty_eobjs.items() if v['gtype']==6)
    assert (e['base'],e['layout'],e['shown'])==(2000139,4177870,False)
    pos=(16,0,0)
    b._duty_exit_proximity(pos,1)
    assert not getattr(b,'duty_gimmick_talk',None)
    b.r_duty_result(dict(op='event',action='award',accepted=True,cfc=56,coffers=0))
    assert st.completed and e['shown']
    for answer in (1,0):
        b._duty_exit_proximity((-16,0,0),2)
        b._duty_exit_proximity(pos,3)
        assert b.duty_gimmick_talk[-1]==aid
        reply=struct.pack('<IHBBi',e['handler'],1,0,1,answer)
        assert b._duty_event(ep.EVENT_RETURN[0][1],reply)
        assert sum(m.get('op')=='leave' for m in b.requests)==int(answer==0)
    assert b.requests[-1]==dict(type='duty-op',ctx=0,op='leave',mode='alone')
    b.r_duty_result(dict(op='leave',action='return',accepted=True,cfc=56,returnTerritory=146))
    assert b.duty_director is None
    b.packets.clear()
    b.zone_change(dict(territory=146,x=-51.9767,y=-23.0941,z=-573.1554,rot=0))
    assert b.a.territory==146 and not b.party_ids and not b.actors and not b.duty_eobjs
    assert [p for n,p in b.packets if n=='PartyList']==[bytes(3672)]
    names=[n for n,_ in b.packets]
    assert names.count('DeleteActor')==3 and names.index('PartyList')<names.index('PrepareZoning')
    acs=[struct.unpack_from('<HxxIII',p) for n,p in b.packets if n=='ActorControlSelf']
    for slot in range(4):
        assert (276,slot,0,0) in acs and (257,b.player,slot,bf.INVALID) in acs
    print('PASS CFC56 register, ready, manual confirm, enter, exit hidden until clear, cancel, leave, director and party cleanup')


if __name__=='__main__':
    with patch.dict(os.environ,dict(SW,OF_DUTY_WIRE=','.join(sorted(TOKENS)),OF_DUTY_INTRO='0',
                                    OF_DUTY_EXIT_DELAY_S='0',OF_DUTY_TERMINATE='acs',OF_WEATHER='0'),clear=True),\
            patch('threading.Timer'):
        test()
