"""Wine pair. Synthetic host updates and relog without game, services or saves."""
import os
from unittest.mock import patch
from test_companies import talk,ret
from test_sastasha_quest import entry,flow,scenes

HUNT,GIFT=69397,66273
SHOP,BAR=4250526,1146551
SW=dict.fromkeys(('OF_WINE','OF_QUEST_VARS','OF_SCENES_NEW','OF_QUEST_REPORT_TRADE','OF_QUEST_ALLOW_HANDOVER'),'1')


def state(q,n,paid=0):
    e=entry(1 if q==HUNT and n<3 and not paid else 255,q)
    e.update(reportTradeConfirmed=paid)
    e['vars'][1]=n*16
    return e


def make(q,e=None):
    f=flow(153 if q==GIFT and e else 139,0,[69396] if q==HUNT else [HUNT],23,q)
    if e:
        f.mirror.apply_entry(e)
    return f


def ack(f,op,e=None,ok=True):
    return f.on_rules(dict(type='quest-result',questId=op['questId'],ctx=op['ctx'],op=op['op'],accepted=ok,
                           **(dict(entry=e) if e else dict(cleared=True,completeFlag=True))))


def run():
    f=make(HUNT)
    f.mirror.apply_entry(entry(1,66270))
    assert not talk(f,HUNT,SHOP)
    for q,site,npc,item,count in ((HUNT,SHOP,1006193,2003009,3),(GIFT,BAR,1000590,2000594,1)):
        f=make(q)
        assert talk(f,q,SHOP)==[0] and not ret(f,q,0,0).rules and not f.open
        assert talk(f,q,SHOP)==[0]
        op,=ret(f,q,0,1).rules
        assert (op['op'],op['seq'],op['instance'],op['scene'])==('accept',0,SHOP,0)
        assert scenes(ack(f,op,state(q,int(q==GIFT))))==[1]
        assert not ret(f,q,1).rules
        if q==HUNT:
            for n in (1,1,2,2,3):
                assert not talk(f,q,SHOP)
                f.on_rules(dict(type='quest-update',questId=q,entry=state(q,n)))
                assert f.mirror.active[q]['vars'][1]==n*16
            assert f.mirror.active[q]['seq']==255
        for bad in (entry(255,q),state(q,0,1000000),state(q,count,npc)):
            assert not talk(make(q,bad),q,site)
        f=make(q,state(q,count))
        for args in ((),(0,),(1,0)):
            assert talk(f,q,site)==[2] and not ret(f,q,2,*args).rules and not f.open
        assert talk(f,q,site)==[2]
        assert not scenes(ack(f,ret(f,q,2,1).rules[0],state(q,count),False)) and not f.open
        assert talk(f,q,site)==[2]
        assert not scenes(ack(f,ret(f,q,2,1).rules[0],state(q,count))) and not f.open
        assert talk(f,q,site)==[2]
        step=ret(f,q,2,1)
        op,=step.rules
        assert not scenes(step) and not ret(f,q,2,1).rules
        assert (op['op'],op['scene'],op['instance'],op['npc'],op['eventItem'],op['result'])==(
            'hand-over',2,site,npc,item,1)
        assert op['items']==[dict(eventItemId=item,count=count)] and op['raw']==[1]
        assert scenes(ack(f,op,state(q,0,npc)))==[3]
        assert not ret(f,q,3,0).rules and not f.open
        for choice in ([-1] if q==HUNT else range(4)):
            f=make(q,state(q,0,npc))
            for args in ((),(0,),(1,4),((1,) if q==GIFT else (1,2))):
                assert talk(f,q,site)==[3] and not ret(f,q,3,*args).rules and not f.open
            assert talk(f,q,site)==[3]
            op,=ret(f,q,3,1,*([choice] if q==GIFT else [])).rules
            assert (op['op'],op['seq'],op['scene'],op['choice'])==('complete',255,3,choice)
            assert not ret(f,q,3,1,0).rules
            ack(f,op)
            assert q in f.mirror.completed and not talk(f,q,site)
        for key in [*SW,'OF_QUEST_VARS_SEED']:
            if key!='OF_WINE':
                with patch.dict(os.environ,{key:'off'}):
                    assert not talk(make(q),q,SHOP)
    print('PASS wine pair - three whiskers, one gift, cancellation, host receipt, reload and choices')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        run()
