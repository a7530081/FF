import json,pathlib
read=lambda f:json.loads(pathlib.Path(f).read_bytes())
if not __debug__:raise RuntimeError()
here=pathlib.Path(__file__).resolve().parent
ids=[67121,67123,67129,67138,67140,67144]
q={r['id']:r for r in read('work/codex/hw-base/abilities/quests.json') if r['id'] in ids}
assert read("work/codex/expansion-handoff/battle-coverage/queue.json")[:6]==ids
bindings=read('data/story/msq/enemy-bindings.json')['quests']
branches=read('work/codex/expansion-handoff/territory-branches/verified.json')['rows']
evidence=[]
for n,stage,count,marker in [(67121,2,3,5856617),(67123,4,3,5856623),(67129,1,3,None),(67138,2,1,5912488),(67140,1,1,5912488),(67140,5,2,5887493),(67144,1,2,5856635)]:
    r=q[n]
    t,=[t for t in r['todos'] if t['seq']==stage]
    assert t["qty"]==count
    slots={l["slot"]:l for l in r["listeners"]}
    params={p["instruction"]:p["value"] for p in r["params"]}
    row=dict(id=n,stage=stage,count=count,marker=marker,enabled=False,live=False,status="OPEN")
    if marker:
        p,=t["placements"]
        assert (p['type'],p['base'],p['level'],p['territory'])==(51,0,marker,433 if marker==5912488 else 397)
    if marker==5912488:
        b,=[v for v in branches if v["quest"]==n and v["stage"]==stage]
        slot,pc=(12,122) if n==67138 else (2,44)
        assert b['guard']==[pc-3,'SEQ_'+str(stage),stage] and b['basePc']==pc
        assert b['needsSeqZero'] and b['predicate']=='always' and b['slots']==[slot]
        assert slots[slot]['Listener']==5020000 and params['TERRITORYTYPE0']==433
        row.update(slot=slot,pc=pc,needsSeqZero=True)
    elif n==67129:
        actors=[]
        for s,p in zip([1,4,6],t["placements"],strict=True):
            assert (p['territory'],p['type'],p['base'])==(401,8,slots[s]['Listener'])
            actors.append([s,p["base"],p["level"]])
        assert actors==[[1,1013498,5885258],[4,1012359,5857497],[6,1012360,5857501]]
        assert "EMOTE0" not in params and params["ACTION_TIMELINE_TALK_JOKE"]==4220
        row.update(actors=actors)
    else:
        enemies=bindings[str(n)]["enemies"]
        first={67121:2,67123:5,67140:11,67144:3}[n]
        placed=n in (67123,67140)
        assert len(enemies)==(count if placed else 1)
        if placed:
            trigger=slots[first-1]
            assert trigger['Listener']==5000000 and trigger['ConditionValue']==params["EVENTRANGE0"]!=marker
            row.update(trigger=params["EVENTRANGE0"])
        else:
            assert params["ITEM0"]=={67121:2001572,67144:2001584}[n]
            row.update(item=params["ITEM0"])
        row["targets"]=[]
        for i in range(len(enemies)):
            key="ENEMY"+str(i)
            e=enemies[key]
            l=slots[first+i]
            assert l["Listener"]==e["bNpcBaseId"] and e["status"]=="unresolved"
            level=e.get("layoutInstanceId")
            if placed:
                assert level==params[key]==l["ConditionValue"]==e["placementEvidence"]["levelRow"]
                assert e["territory"]["id"]==397 and e["levelRowType"]==9 and len(e["position"])==3
            else:
                assert level is None and l["Listener"]==params[key] and l["ConditionType"]==1
                assert l["ConditionValue"]=={67121:3471,67144:3479}[n]
            row["targets"].append(dict(slot=first+i,base=l["Listener"],condition=l["ConditionValue"],level=level))
    evidence.append(row)
(here/"verified.json").write_bytes((json.dumps(evidence,indent=1)+"\n").encode())
print(len(evidence),sum(x["level"] is not None for r in evidence for x in r.get("targets",[])))
