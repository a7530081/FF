"""Pure front adapter exercises. No real host, client, network or persisted state."""
from copy import deepcopy
from functools import lru_cache
from itertools import permutations
from pathlib import Path
import os
import sys

here = Path(__file__).resolve().parent
root = here.parents[3]
wire = 'work/original-client-run'
sys.path.insert(0,str(root/wire))
for name in [n for n in os.environ if n.startswith('OF_')]:
    del os.environ[name]
import event_flow as ev
import hw_quests as hw
import hw_job_view
import inventory_flow as inv
import quest_trial as qt

assert all(Path(m.__file__).resolve().is_relative_to(root/wire) for m in (ev,hw,qt))
def plans():
    obj = ev.QuestPlans(dict(quests=[]), scenes_new=True)
    qt.apply(obj)
    return obj

assert not hw.enabled() and not plans().quests
os.environ.update(dict.fromkeys(hw.GATES, '1'))
os.environ.update(OF_HW_ENTRY='1', OF_HW_QUALIFICATION='1', OF_OPTIONAL_JOBS='MCH,DRK,AST',
                  OF_SOUL_CRYSTALS='1', OF_QUEST_LOCK_INTERIM='0')
os.environ['OF_QUEST_TRIAL'] = ','.join(str(i) for i in hw.ALLOWED)
assert qt.enabled() and not qt.ids()
for key in hw.GATES:
    os.environ[key] = '0'
    assert not hw.enabled() and not plans().quests
    os.environ[key] = '1'
orig = hw.DIGEST
hw.DIGEST = '0'*64
assert not plans().quests
hw.DIGEST = orig
all_plans = plans()
assert all_plans.quests.keys() == hw.ALLOWED
if sys.argv[1:]==['--frames']:
    del os.environ['OF_QUEST_TRIAL']
    os.environ['OF_MSQ_BATCH']='1'
    all_plans = ev.QuestPlans.load(root / 'data/original-client/quests/playable.json')
    qt.apply(all_plans)
    assert hw.ALLOWED <= all_plans.quests.keys() and getattr(all_plans,'msq_runtime',None) is not None
scene_docs = qt.scene_docs(ev.sf.SceneDocs(str(root / 'data/original-client/quests/scenes')))
rules = all_plans.hw_quests
assert len(rules.stages) == 19

@lru_cache(None)
def table(zone):
    return ev.NpcTable.load_runtime(root / 'data/original-client',zone)

def flow(mirror, inventory, site):
    v = ev.EventFlow(table(site['territory']),all_plans,mirror,scene_docs=scene_docs)
    v.attune_position = tuple(site['position'])
    v.unlock_inventory = lambda:inventory
    return v

def new_mirror():
    m = ev.QuestMirror()
    m.apply_sync(dict(jobId=7, level=50, completed=[65964,67116], active=[], classBlocked=[]))
    return m

def click(v, q, p):
    return v.on_talk((1 << 32) | p['instance'],q)

def names(step):
    return [p[0] for p in step.packets]

def ask(v,q,site):
    start=click(v,q,site)
    assert names(start)==['EventStart'] and len(start.rules)==1,(q,start.notes)
    assert not click(v,q,site).rules
    ask=start.rules[0]
    assert ask['op']=='hw-begin' and ask['questId']==q and ask['instance']==site['instance']
    assert not v.on_scene_return(q,site['scenes'][0],0,[1,0,0,0]).rules
    return dict(type='quest-result',op='hw-begin',questId=q,ctx=ask['ctx'],accepted=True,nonce='a'*32)

def begin(v,q,site):
    response=ask(v,q,site)
    assert v.on_rules(dict(response,ctx=response['ctx']+1)).ignored_reply
    play=v.on_rules(response)
    assert names(play)==['EventPlay'] and not play.rules,(q,play.notes)
    assert v.on_rules(response).ignored_reply
    return response

def finish(v,q,stage,p):
    auth=begin(v,q,p)
    op=stage['op']
    for i,scene in enumerate(p['scenes']):
        args=([1,0] if op=='complete' and i==len(p['scenes'])-1 else
              [1] if op=='accept' and i==0 else [])
        result=v.on_scene_return(q,scene,0,args+[0,0])
        if i+1 < len(p['scenes']):
            assert names(result)==['EventPlay'] and not result.rules,(q,scene,result.notes)
    assert len(result.rules)==1 and not result.packets,(q,p,result.notes)
    request=result.rules[0]
    expected=dict(type='quest-op',op=op,questId=q,seq=stage['seq'],npc=p['actor'],instance=p['instance'],
                  ctx=request['ctx'],nonce=auth['nonce'],scene=scene,scenes=p['scenes'],result=1)
    if op=='accept':expected['args']=[1]
    if op=='complete':expected['args']=[1,0]
    if p['clips']:expected['cutsceneDone']=p['clips']
    if stage['seq']==255:expected['choice']=-1
    assert request==expected and auth['ctx']!=request['ctx'],(request,expected)
    assert not v.on_scene_return(q,scene,0,args+[0,0]).rules
    return request


def host_response(req,next_seq,mask=0,bags=False):
    # A host-shaped fixture only. This never claims production credit.
    q=req['questId']
    out=dict(type='quest-result',op=req['op'],questId=q,ctx=req['ctx'],slot=0,entry=None,updated=[],
             reward=None,cleared=False,completeFlag=False,accepted=True)
    if q not in hw.PAYMENTS:
        out.update(slot=-1,completeFlag=True)
    elif req['op']=='complete':
        drops=[dict(item=item,qty=1) for item in hw.PAYMENTS[q]]
        changed=[]
        for i,(item,slot) in enumerate(zip(hw.PAYMENTS[q],(13,0,3,6),strict=True)):
            change=dict(c=0 if bags else inv.ip.armoury_for_equip_slot(slot),s=i,item=item,qty=1,
                        hq=False,cond=30000,primary=True)
            if item in (3102,3370):
                change.update(glamour=0,stains=[6,0])
            changed.append(change)
        loot=dict(type='inv-loot',source='quest',accepted=True,gil=0,changed=changed[::-1],drops=drops[::-1])
        out.update(cleared=True,completeFlag=True,reward=dict(gil=0,exp=1,items=drops,loot=loot))
    else:
        flags=(0,128,64,192,32,160,96)[mask]
        out['entry']=dict(quest=q,seq=next_seq,slot=0,acceptJob=7,vars=[mask.bit_count(),0,0,0,0,flags],
                          counters=dict(hwSeen=mask) if mask else {})
    return out


def playback(q,order,bags=False):
    mirror,inventory=new_mirror(),inv.InventoryMirror({})
    count=0
    for quest in (hw.LEADS[q],q):
        assert ev._available(all_plans,mirror,quest)
        stages=rules.routes[quest]['steps']
        for stage in stages:
            seq,sites=stage['seq'],stage['sites']
            mask=0
            for index in order if len(sites)==3 else (0,):
                p=sites[index]
                v=flow(mirror,inventory,p)
                assert v.table.by_instance[p['instance']] in v.table.visible(mirror,all_plans)
                req=finish(v,quest,stage,p)
                old=(deepcopy(mirror.active),mirror.completed.copy(),deepcopy(inventory.slots))
                if len(sites)>1:mask|=1<<index
                next_seq=seq if 0<mask<7 else all_plans.next_seq(quest,seq)
                ans=host_response(req,next_seq,mask%7,bags=bags)
                assert v.on_rules(dict(ans,ctx=req['ctx']+1)).ignored_reply
                assert v.on_rules(dict(ans,op='talk' if req['op']!='talk' else 'accept')).ignored_reply
                assert v.on_rules(dict(ans,type='quest-update')).ignored_reply
                if ans['entry'] is not None:
                    bad=deepcopy(ans)
                    bad['entry']['vars'][5]^=128
                    assert v.on_rules(bad).ignored_reply
                    bad=deepcopy(ans)
                    bad['entry']['counters']['hwSeen']=1 if mask%7!=1 else 4
                    assert v.on_rules(bad).ignored_reply
                    bad=deepcopy(ans)
                    bad['entry']['acceptJob']=19
                    assert v.on_rules(bad).ignored_reply
                if seq==255:
                    for key,val in (('item',0),('qty',2),('cond',0),('primary',False),('hq',True),('s',-1),('c',1000)):
                        bad=deepcopy(ans)
                        bad['reward']['loot']['changed'][0][key]=val
                        assert v.on_rules(bad).ignored_reply
                assert old==(mirror.active,mirror.completed,inventory.slots)
                released=v.on_rules(ans)
                assert not released.ignored_reply and names(released)[-1]=='EventFinish' and not v.open,(ans,released.notes)
                assert v.on_rules(ans).ignored_reply
                if seq==255:
                    assert not inventory.slots
                    assert rules.sync_inventory(v,ans)
                    assert not rules.sync_inventory(v,ans)
                    assert {s['item'] for s in inventory.slots.values()}==set(hw.PAYMENTS[quest])
                if next_seq==seq:
                    assert not click(v,quest,p).rules
                    # Resume from a fresh sync without assuming any local actor was credited.
                    resume=ev.QuestMirror()
                    resume.apply_sync(dict(jobId=7,level=50,classBlocked=[],completed=list(mirror.completed),active=[ans['entry']]))
                    mirror=resume
                count+=1
        assert quest in mirror.completed and quest not in mirror.active
    assert len(inventory.slots)==4
    return count


@lru_cache(None)
def bridge_callback():
    # Compile just the existing response callback. Never import a live bridge,
    # construct its connection or expose a listener.
    import ast
    source=(root/wire/'bridge_front.py').read_text(encoding='utf-8-sig')
    node,=[n for n in ast.walk(ast.parse(source)) if isinstance(n,ast.FunctionDef) and n.name=='_events_rules']
    scope=dict(qtr=None,ffl=None)
    exec(compile(ast.Module(body=[node],type_ignores=[]),'<isolated-_events_rules>','exec'),scope)
    return scope['_events_rules']


def bridge_reply(v,answer):
    from types import SimpleNamespace
    sent,steps=[],[]
    fake=SimpleNamespace(evflow=v,link=SimpleNamespace(send=lambda **p:sent.append(p)),
                         _events_apply=steps.append,_events_spawn=lambda:None)
    bridge_callback()(fake,answer)
    assert sent==([dict(type='quest-sync')] if answer.get('completeFlag') else [])
    step,=steps
    return step


def cross_check(frames,job=7,level=50,gil=0):
    """Consume one complete positive host trace. Same request fields, actual host replies."""
    import json
    assert frames and len(frames)%2 == 0, 'Expected begin and commit pairs'
    def same(expected,actual):
        dump=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'))
        assert dump(expected)==dump(actual), ('request mismatch',set(expected)^set(actual),
                                             [k for k in expected if k in actual and expected[k]!=actual[k]])
    first=frames[0]['request']['questId']
    chosen=next(q for q,lead in hw.LEADS.items() if lead==first)
    mirror=ev.QuestMirror()
    mirror.apply_sync(dict(jobId=job,level=level,classBlocked=[],completed=[65964,67116],active=[]))
    inventory=inv.InventoryMirror(dict(gil=gil))
    for head,commit in zip(frames[::2],frames[1::2],strict=True):
        begin_request,request=head['request'],commit['request']
        q,seq=begin_request['questId'],begin_request['seq']
        assert q in (first,chosen)
        p,=[s for s in rules.stages[q,seq]['sites'] if s['actor']==begin_request['npc']]
        v=flow(mirror,inventory,p)
        visible=v.table.visible(mirror,all_plans)
        assert any(n['instanceId']==p['instance'] and n['enpcBaseId']==p['actor'] for n in visible),(q,seq,'NPC hidden')
        v._ctx=iter((begin_request['ctx'],request['ctx']))
        step=click(v,q,p)
        assert len(step.rules)==1,(q,seq,step.notes)
        same(step.rules[0],begin_request)
        start=bridge_reply(v,head['reply'])
        assert names(start)==['EventPlay'] and not start.ignored_reply,(q,seq,'host begin',start.notes)
        for i,scene in enumerate(p['scenes']):
            args=([1,0] if request['op']=='complete' and i==len(p['scenes'])-1 else
                  [1] if request['op']=='accept' and i==0 else [])
            step=v.on_scene_return(q,scene,0,args+[0,0])
        assert len(step.rules)==1,(q,seq,'no commit',step.notes)
        same(step.rules[0],request)
        reply=commit['reply']
        result=bridge_reply(v,reply)
        assert not result.ignored_reply and names(result)[-1]=='EventFinish' and not v.open,(
            q,seq,'host rejected',result.notes,reply.get('reason'))
        if seq==255:
            assert not rules.sync_inventory(v,reply),(q,'inventory duplicate')
    assert {chosen,first} <= mirror.completed and not mirror.active
    assert {s['item'] for s in inventory.slots.values()}==set(hw.PAYMENTS[chosen])
    return dict(quest=chosen,contacts=len(frames)//2,items=len(inventory.slots))

def refusals():
    checks=0
    for q in hw.ALLOWED:
        site=rules.stages[q,0]['sites'][0]
        mirror=new_mirror()
        if q in hw.LEADS:
            mirror.completed.add(hw.LEADS[q])
        v=flow(mirror,inv.InventoryMirror({}),site)
        for key,val in [('level',49),('level',101),('job_id',0),('job_id',8),
                        ('job_id',31),('job_id',36),('job_id',True),('offers_job',19)]:
            original=getattr(mirror,key)
            setattr(mirror,key,val)
            assert not click(v,q,site).rules and not v.open
            setattr(mirror,key,original)
            checks+=1
        for prereq in {65964,*rules.routes[q]['previous']}:
            mirror.completed.remove(prereq)
            assert not click(v,q,site).rules and not v.open
            mirror.completed.add(prereq)
            checks+=1
        v.attune_position=None
        assert not click(v,q,site).rules and not v.open
        v.attune_position=site['position']
        assert not v.on_talk(site['actor'],q).rules and not v.open
        assert not v.on_talk(site['instance'],q).rules and not v.open
        checks+=3
        for bad in [dict(accepted=False),dict(nonce=''),dict(nonce='A'*32),dict(nonce='0'*33),
                    dict(nonce=None),dict(entry=dict(quest=q)),dict(completeFlag=True),dict(reward=dict(exp=1))]:
            a=ask(v,q,site)
            r=v.on_rules(dict(a,**bad))
            assert r.ignored_reply and names(r)==['EventFinish'] and not r.rules and not v.open
            checks+=1
        for status,args in [(0,[]),(0,[1,0]),(0,[0,0,1,0]),(0,[True,0,1,0]),(0,[1.0,0,1,0]),
                            (0,[1,1,0,0]),(1,[1,0,0,0]),(1,[1,0,0]),(True,[1,0,0])]:
            begin(v,q,site)
            r=v.on_scene_return(q,0,status,args)
            assert not r.rules and names(r)==['EventFinish'] and not v.open
            checks+=1
        begin(v,q,site)
        r=v.on_scene_return(q,1,0,[0,0])
        assert not r.rules and not v.open
        begin(v,q,site)
        v.attune_position=tuple(site['position'][i]+8 for i in range(3))
        assert not v.on_scene_return(q,0,0,[1,0,0,0]).rules and not v.open
        v.attune_position=site['position']
        begin(v,q,site)
        state=v.open[q].ctx
        assert v.expire(now=state['hw_started']+1201).finished==[q] and not v.open
        begin(v,q,site)
        state=v.open[q].ctx
        state['hw_started']-=1201
        assert not v.on_scene_return(q,0,0,[1,0,0,0]).rules and not v.open
        begin(v,q,site)
        mirror.job_id=19
        assert not v.on_scene_return(q,0,0,[1,0,0,0]).rules and not v.open
        mirror.job_id=7
        request=finish(v,q,rules.stages[q,0],site)
        rejected=dict(type='quest-result',accepted=False,questId=q,ctx=request['ctx'],op=request['op'],reason='scope')
        assert names(v.on_rules(rejected))==['EventFinish'] and not v.open
        assert not mirror.active and q not in mirror.completed
        checks+=6
    # A detached or disabled adapter cannot apply a late update.
    v=ev.EventFlow(table(418),ev.QuestPlans(dict(quests=[])),new_mirror(),scene_docs=object())
    stale=dict(type='quest-result',ctx=1,accepted=True,op='complete',questId=67645,completeFlag=True)
    assert v.on_rules(stale).ignored_reply and 67645 not in v.mirror.completed
    print('PASS denied or stale adapter checks',checks+1)


def main():
    if sys.argv[1:]==['--frames']:
        import json
        request=json.loads(sys.stdin.buffer.read().decode('utf-8-sig'))
        print(json.dumps(cross_check(**request)))
        return
    refusals()
    total=0
    for q in hw.PAYMENTS:
        orders=list(permutations(range(3))) if q!=67589 else [(0,1,2)]
        for order in orders:
            total+=playback(q,order,bags=order[0]==2)
        print('PASS',q,len(orders),'site permutations')
    print('PASS complete stage exchanges',total)

if __name__=='__main__':
    main()
