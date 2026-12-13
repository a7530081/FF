"""Offline observation completeness only. Never grants progression."""
from pathlib import Path
from copy import deepcopy
import runpy, json
HERE=Path(__file__).resolve().parent
SOURCE=HERE.parents[1]/'ew-base/69931-intro'


def pattern(q,route):
    guide=q['guidance']
    if route not in ('guided','alreadyBelow'):
        raise ValueError(route)
    events=[]
    def add(event,stage,**fields):
        events.append(dict(quest=69931,zone=q['area'],stage=stage,event=event,**fields))
    issuer=dict(target=q['issuer'],instance=q['level'])
    add('offer',0,**issuer,scene=0,priorComplete=q['previous'])
    add('accepted',0,**issuer,scene=q['acceptScene'],success=True)
    for c in q['contacts']:
        stage=c['stage']
        actor=dict(target=c['target'],instance=c['level'],slot=c['slot'])
        if stage==3:
            if route=='guided':
                add('guide',3,target=guide['actor'],instance=guide['level'],slot=21)
            add('below',3,route=route,nearInstance=c['level'])
        add('interaction',stage,**actor,accepted=True)
        if stage==3:
            for op in ['waitStart','waitResult']:
                add(op,3,**actor,action=guide['waitAction'],**({'success':True} if op=='waitResult' else {}))
        add('dispatch',stage,**actor,scene=c['sceneHint'])
        add('sceneEnd',stage,**actor,scene=c['sceneHint'],success=True)
        add('observedChange',stage,after=stage+1)
    return events


def review(q,route,trace):
    expected=pattern(q,route)
    def missing(i,field):
        return dict(status='OPEN',index=i,field=field,grant=False)
    if type(trace)!=list:return missing(0,'trace')
    session=None
    last=-1
    for i,need in enumerate(expected):
        if i>=len(trace):return missing(i,need['event'])
        row=trace[i]
        if type(row)!=dict:return missing(i,'row')
        key=row.get('attempt')
        if type(key)!=str or not key.strip() or (i and key!=session):return missing(i,'attempt')
        session=key
        seq=row.get('ordinal')
        if type(seq)!=int or seq<=last:return missing(i,'ordinal')
        last=seq
        for field,value in need.items():
            if type(row.get(field))!=type(value) or row[field]!=value:return missing(i,field)
        if set(row)!=set(need)|{'attempt','ordinal'}:return missing(i,'unexpected')
    if len(trace)!=len(expected):return missing(len(expected),'extra')
    return dict(status='MATCH_ONLY',grant=False)


def test():
    data=runpy.run_path(str(SOURCE/'verify.py'))['collect']()
    assert json.loads(json.dumps(data))==json.loads((SOURCE/'verified.json').read_bytes())
    q=data['quests'][69931] if 69931 in data['quests'] else data['quests']['69931']
    checks=0
    for route in ('guided','alreadyBelow'):
        trace=[dict(e,attempt='synthetic',ordinal=i) for i,e in enumerate(pattern(q,route))]
        assert [e['event'] for e in trace]==[
            'offer','accepted',*(['interaction','dispatch','sceneEnd','observedChange']*2),
            *(['guide'] if route=='guided' else []),'below','interaction','waitStart','waitResult',
            'dispatch','sceneEnd','observedChange']
        assert [(e['target'],e['instance'],e['scene']) for e in trace if e['event']=='dispatch']==[
            (1039942,8951263,11),(1039946,8951657,17),(2012112,8951668,24)]
        assert trace[-5]['action']==12 and trace[-1]['after']==4
        checks+=3
        assert review(q,route,trace)==dict(status='MATCH_ONLY',grant=False)
        checks+=1
        def reject(rows):
            nonlocal checks
            result=review(q,route,rows)
            assert result['status']=='OPEN' and not result['grant']
            checks+=1
        for i,e in enumerate(trace):
            reject(trace[:i]+trace[i+1:])
            reject(trace[:i]+[e]+trace[i:])
            for field,value in e.items():
                bad=deepcopy(trace)
                bad[i][field]=not value if type(value)==bool else value+100 if type(value)==int else 'different'
                if field=='ordinal' and i==len(trace)-1:bad[i][field]=0
                reject(bad)
            if e['event']=='waitResult':
                for change in [dict(success=1),dict(event='unlockNotice'),dict(instance=9024249),dict(action=13)]:
                    reject(trace[:i]+[dict(e,**change)]+trace[i+1:])
            if e['event']=='dispatch' and e['stage']==3:
                reject(trace[:i]+[dict(e,scene=23)]+trace[i+1:])
        reject(trace[::-1])
    print('69931',checks,'synthetic checks, no grants; dispatch OPEN')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    test()
