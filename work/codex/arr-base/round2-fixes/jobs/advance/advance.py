"""Build the disabled 5-15 host evidence preflight from local projections."""
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[3]
ROOT=WORK.parents[1]
sys.path.insert(0,str(WORK/'expansion-handoff/multi-talk-flags'))
import driver
BASE="cab26b2"
def read(path):return json.loads(path.read_bytes())
def collect():
    p=ROOT/driver.BOOK
    defs={r['questId']:r for r in read(p/'definitions-e25d.json')['quests']}
    rules=[];notes={}
    for job in 'GLA PGL MRD LNC ARC CNJ THM ACN'.split():
        path,=p.glob(f'class-{job}-*.json')
        allrows=[x for x in read(path)['quests'] if 5<=x['level']<=15]
        tens={x['questId'] for x in allrows if x['level']==10}
        assert len(tens)==2
        for x in allrows:
            n=x["questId"];q=defs[n];req=x["requirements"];tags=x["defines"]
            prior=[a['id'] for a in req["previousQuests"]]
            assert prior==q["requirements"]["previous"] and req["previousQuestJoin"]==q["requirements"]["previousJoin"]
            assert q["level"]==x["level"] and q["issuer"]["enpcBaseId"]==x["issuer"]["id"] and q["receiver"]["enpcBaseId"]==x["receiver"]["id"]
            goals=[]
            def add(kind,targets,count=1,action=0,items=(),distinct=False):
                targets=sorted(set(targets))
                assert all(targets) and (not distinct or count<=len(targets)),(n,seq,targets,count)
                goals.append(dict(Seq=seq,Kind=kind,Targets=targets,Count=count,Action=action,Items=list(items),Distinct=distinct))
            for s in q["steps"]:
                seq=s["seq"];kind=s["type"];todos=s['todos']
                people=[a["enpcBaseId"] for a in s['targetEnpc']]
                objects=[a["eobjId"] for a in s['targetEobj']]
                if kind in ('accept','report'):add(kind,[x['issuer' if seq==0 else 'receiver']['id']])
                elif kind=='talk':
                    add("cry" if (n,seq)==(65886,2) else kind,people,len(set(people)),distinct=True)
                elif kind=='use-emote':
                    assert s['emoteIds']==[23]
                    add(kind,people,todos[0]['qty'],23,distinct=True)
                elif kind=='deliver-item':
                    trade=sorted(set(a["eventItemId"] for b in s["interactions"] for a in b["tradeItems"]))
                    assert trade
                    add(kind,people,items=trade)
                elif kind=='enter-area':add(kind,[a['levelId'] for t in s['areaRows'] for a in t["rows"]])
                elif kind=='wait-at-location':add(kind,objects,action=next(v for key,v in tags.items() if key.startswith('EVENT_ACTION_WAITING')))
                elif kind=='interact-eobj':
                    action=tags['ACTION0'] if job=='ARC' or n in (66091,66234) or n==65849 and seq in (3,5) else 0
                    count=todos[0]['counterMax'] or todos[0]['qty']
                    add(kind,objects,count,action,distinct=True)
                elif kind=='kill':
                    events=sorted(set(k['eventEnemy']['levelRow'] for k in s['kills'] if k.get('eventEnemy')))
                    if events:
                        if (n,seq) in [(65583,1),(65583,3),(66090,3),(65884,4),(65885,4)]:
                            add('open-event',events,0)
                        else:add('event-death',events,len(events),distinct=True)
                    elif n==65824:add('open-counter',[923],0)
                    else:
                        groups={}
                        for k in s['kills']:
                            groups.setdefault(k['counter'],[]).append(k)
                        for counter,rows in groups.items():
                            assert counter
                            t=next(a for a in todos if a['index']==rows[0]['todoIndex'])
                            count=t['counterMax'] or t['qty']
                            action=tags["ACTION1"] if n in (66091,66234) else 0
                            add(('skill-hit-' if action else 'kill-')+counter,[a['bnpcNameId'] for a in rows],count,action)
                else:raise ValueError((n,seq,kind))
            battles=[a['questBattleId'] for a in x['questBattles']]
            scenes=[i for a in x['questBattles'] for i in a['entryScenes']['scenes']]
            assert not battles or scenes
            r=x['rewards']
            assert len(q["rewards"]["optionalItems"])==len(r["optionalItems"])
            rules.append(dict(Id=n,Job=job,Level=x['level'],Prior=prior,Any=req['previousQuestJoin']=='any',Sibling=next(iter(tens-{n})) if n in tens else 0,
                Goals=goals,Battles=battles,EntryScenes=scenes,ChoiceCount=len(r["optionalItems"]),Skill=(r['action'] or {}).get('id',0),
                SystemRewards=[t["questRewardOtherId"] for t in r['systemRewards']]))
            notes[n]=dict(gates=q['gates'],native=x['nativeId'])
    assert len(rules)==33
    return rules,notes
def emit(x):
    if isinstance(x,dict):return 'new('+','.join(map(emit,x.values()))+')'
    if isinstance(x,list):return '['+','.join(map(emit,x))+']'
    return json.dumps(x)
def run():
    if not __debug__:raise ValueError("assertions required")
    rules,notes=collect()
    patch=driver.patch(HERE,"advance.patch","ClassAdvance.cs.in",["        "+str(r["Id"])+"=>"+emit(r)+"," for r in rules])
    def setup(tree):
        (tree/'rules.json').write_text(json.dumps(rules),encoding="utf8")
    result=driver.replay(HERE,BASE,[patch],setup)
    assert result['tested']==33
    (HERE/'verified.json').write_text(json.dumps(dict(base=BASE,rules=rules,notes=notes,result=result,live=False,registered=False),ensure_ascii=False,indent=1)+'\n',encoding='utf8',newline='\n')
    print(result)
if __name__=='__main__':run()
