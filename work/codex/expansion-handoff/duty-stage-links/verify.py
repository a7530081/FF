"""Read the shipped proposal subset, not a rebuilt full book. Never execute quest bytecode."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import json
import sys

HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
ROOT=WORK.parents[1]
sys.path.insert(0,str(HAND/"duty-return"))
import collect_pairs as c

u=c.src
read=c.read


def digest(q):
    return sha256(json.dumps(q,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()


def added_json(path):
    _,hunk=path.read_text(encoding="utf8").strip().rsplit("@@\n",1)
    lines=hunk.splitlines()
    assert lines and all(x.startswith("+") for x in lines)
    return json.loads("\n".join(x[1:] for x in lines))


def definitions(ids):
    subset={}
    sizes={}
    for ver in ("hw","sb","shb","ew","dt"):
        for patch in sorted((WORK/f"{ver}-base").glob("*definitions*/*definitions.patch")):
            book=added_json(patch)["quests"]
            sizes[patch.relative_to(WORK).as_posix()]=len(book)
            for q in book:
                key=q["questId"]
                if key in ids:
                    assert key not in subset and not q["enabled"] and not q["clientEvidenceComplete"]
                    subset[key]=q
    assert len(sizes)==6 and sum(sizes.values())==737 and set(subset)==ids
    solo=added_json(HAND/"solo-entry-progress/source-steps.patch")
    assert {int(k) for k in solo}&ids=={70000}
    assert (solo["70000"]["sequence"],solo["70000"]["originalType"])==(5,"unresolved")
    assert next(s["type"] for s in subset[70000]["steps"] if s["seq"]==5)=="unresolved"
    assert all(s["type"]!="instance-entry" for q in subset.values() for s in q["steps"])
    return subset,sizes


def targets(step):
    return [r["enpcBaseId"] for r in step["targetEnpc"]]+[r.get("eobjId",r.get("eobjBaseId")) for r in step["targetEobj"]]


def functions(q,meta):
    path=(c.branch.ARCHIVE/meta["raw"]).resolve()
    assert (c.branch.ARCHIVE/"raw/luac").resolve() in path.parents
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==meta["sha256"]
    fs={f.path:f for f in u.iter_protos(u.parse(raw))}
    events={}
    prompts=[]
    menu=[]
    for owner in fs.values():
        ops=u.instructions(owner)
        for a,b in zip(ops,ops[1:]):
            if a[0]!="CLOSURE" or b[0]!="SETTABLE" or b[1]!=0 or b[3]!=a[1]:continue
            name=b[2]
            child=fs[f"{owner.path}.{a[2]}"]
            if name in ("IsAcceptEvent","IsAnnounce"):
                assert name not in events and child.nparams==5
                events[name]=(child.path,c.callbacks.instructions(child))
            if not (isinstance(name,str) and name.startswith("OnScene") and name[7:].isdigit()):continue
            scene=int(name[7:])
            code=u.instructions(child)
            for pc,(op,following) in enumerate(zip(code,code[1:])):
                if op[0]!="SELF":continue
                if op[3]=="YesNo" and following[:3]==("GETTABLE",op[1]+2,0):
                    prompts.append((scene,pc,following[3]))
                if op[3]=="OpenDawnUI":
                    menu.append([scene,pc])
    assert len(events)==2
    ref=c.branch.ARCHIVE/"tables/quest"/q["nativeId"][-5:-2]/(q["nativeId"]+".json")
    assert (c.branch.ARCHIVE/"tables/quest").resolve() in ref.resolve().parents
    tc={key:(idx,value) for idx,key,value in read(ref)["rows"]}
    # A scene can be found in this quest without proving which actor dispatches it.
    found=[dict(scene=k,pc=p,textRow=tc[t][0],textKey=t) for k,p,t in prompts if t in tc]
    return events,dict(textTable=ref.relative_to(c.branch.ARCHIVE).as_posix(),yesNo=found,dawnUI=menu)


def path_for(events,key,seq,actor,table,seqs):
    fn,ops=events[key]
    assert ops[:5]==c.old.HEADER and ops[-3:]==c.old.FALSE_END
    pc=5
    zero=False
    while True:
        label,after=c.old.selector(ops,pc,6)
        assert label not in table
        if label=="SEQ_0":
            assert label not in seqs
            zero=True
        elif seqs[label]==seq:
            break
        pc=after
    stage_pc=pc
    pc+=3
    while pc<after:
        symbol,dest=c.old.selector(ops,pc,3)
        if symbol in table and table[symbol]==actor:
            break
        assert symbol in table or symbol in ("BASE_ID_TERRITORY_TYPE","BASE_ID_PLAYER")
        pc=dest
    else:
        raise ValueError((key,seq,actor))
    end=next(i for i in range(pc+3,len(ops)) if ops[i][0]=="RETURN")
    body=ops[pc+3:end+1]
    if body==[("LOADBOOL",7,1,0),("RETURN",7,2,0)]:
        outcome="true"
    elif key=="IsAnnounce" and body==[("LOADBOOL",7,0,0),("RETURN",7,2,0)]:
        outcome="false"
    elif key=="IsAnnounce" and body==[("LOADBOOL",7,1,0),("LOADBOOL",8,1,0),("RETURN",7,3,0)]:
        outcome="true,true"
    else:
        assert key=="IsAcceptEvent" and body==[
            ("SELF",7,1,"GetQuestUI8AL"),("MOVE",9,5,0),("CALL",7,3,2),("LT",1,7,1),
            ("JMP",0,pc+9,0),("LOADBOOL",7,0,1),("LOADBOOL",7,1,0),("RETURN",7,2,0)]
        outcome="UI8AL<1"
    return dict(function=fn,stagePC=stage_pc,actorPC=pc,symbol=symbol,needsSeqZero=zero,result=outcome)


def stage(step,kind,zone,tc,levels,events,table,seqs):
    seq=step["seq"]
    todo,=step["todos"]
    markers,=step["areaRows"]
    i=todo["index"]
    key=f"TodoParams[{i}]."
    assert not any(step[k] for k in ("interactions","kills","scenes"))
    assert todo["counter"] is None and todo["qty"]==1 and markers["todoIndex"]==i
    assert tc[key+"ToDoCompleteSeq"]==seq and tc[key+"ToDoQty"]==1
    assert markers["rows"]==[tc[key+f"ToDoLocation[{k}]"] for k in range(8) if tc[key+f"ToDoLocation[{k}]"]]
    ids=targets(step)
    assert len(set(ids))==len(ids)
    main,*extra=[levels[k] for k in markers["rows"]]
    assert main["Territory"]==zone
    if kind=="report":
        assert step["type"]=="report" and seq==255 and main["Type"]==8 and ids==[main["Object"]]==[tc["TargetEnd"]]
        assert not extra
    else:
        assert step["type"]=="unresolved" and main["Type"]==51 and main["Object"]==0
    for mark in extra:
        assert mark["Type"]==8 and mark["Territory"]!=zone and mark["Object"] in ids
    contacts=[]
    for actor in ids if kind!="report" else []:
        j,=[i for i in range(64) if tc[f"QuestListenerParams[{i}].Listener"]==actor and tc[f"QuestListenerParams[{i}].ActorSpawnSeq"]==seq]
        prefix=f"QuestListenerParams[{j}]."
        assert tc[prefix+"ConditionBool"] and not tc[prefix+"AnnounceBool"] and not tc[prefix+"AcceptBool"]
        accept=path_for(events,"IsAcceptEvent",seq,actor,table,seqs)
        hint=path_for(events,"IsAnnounce",seq,actor,table,seqs)
        contacts.append(dict(actor=actor,slot=j,behavior=tc[prefix+"Behavior"],accept=accept,announce=hint))
    return dict(seq=seq,type=step["type"],kind=kind,todoIndex=i,quantity=1,markers=markers["rows"],targets=ids,contacts=contacts)


def verify(compare_service):
    bindings=read(HAND/"duty-return/verified.json")["bindings"]
    ids={r["quest"] for r in bindings}
    assert len(ids)==62 and len(bindings)==73
    index=read(HAND/"objective-args/sources.json")
    quests,sizes=definitions(ids)
    rule=(ROOT/"src/Reimagined.Runs/ClientQuests.cs").read_text(encoding="utf8")
    assert 'q.Step(p.Seq) is { Type: "instance-entry" } step' in rule
    assert 'q.InstanceCfcIds.Contains(cfcId) && (step.DutyClearCfcId is null || step.DutyClearCfcId == cfcId)' in rule
    fields={f"QuestParams[{i}].{col}" for i in range(50) for col in ("ScriptInstruction","ScriptArg")}
    fields.update(f"QuestListenerParams[{i}].{col}" for i in range(64) for col in c.branch.COLUMNS)
    fields.update(f"TodoParams[{i}].{col}" for i in range(24) for col in ["ToDoCompleteSeq","ToDoQty"]+[f"ToDoLocation[{j}]" for j in range(8)])
    fields.add("TargetEnd")
    native=u.native("Quest",ids,fields)
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert "SEQ_0" not in seqs
    marks=set()
    for r in bindings:
        q=quests[r["quest"]]
        i,=[i for i,s in enumerate(q["steps"]) if s["seq"]==r["sequence"]]
        for st in q["steps"][i:i+2]:
            marks.update(st["areaRows"][0]["rows"])
    levels=u.native("Level",marks,{"Type","Object","Territory"})
    plan=[]
    traces={}
    counts=Counter()
    snaps={}
    for r in bindings:
        k=r["quest"]
        q=quests[k]
        assert r["sha256"]==index[str(k)]["sha256"]
        assert r["cfc"] in {v["cfcId"] for v in q["instances"]}
        tc=native[k]
        table=u.params(tc,"QuestParams",50,"ScriptArg")
        seq=r["sequence"]
        i,=[i for i,s in enumerate(q["steps"]) if s["seq"]==seq]
        before,after=q["steps"][i:i+2]
        assert after["seq"]==(r["area"]["stage"] if r["area"] else 255)
        events=None
        if targets(before) or (r["area"] and targets(after)):
            if k not in snaps:
                events,trace=functions(q,index[str(k)])
                traces[k]=dict(sha256=r["sha256"],**trace)
                snaps[k]=events
            events=snaps[k]
        d=stage(before,"result",r["instanceZone"],tc,levels,events,table,seqs)
        if r["area"]:
            a=stage(after,"return",r["area"]["territory"],tc,levels,events,table,seqs)
            following=q["steps"][i+2]
            boundary=dict(seq=following["seq"],type=following["type"])
            counts["afterReturn."+following["type"]]+=1
        else:
            a=stage(after,"report",q["receiver"]["territoryId"],tc,levels,events,table,seqs)
            boundary=None
            counts["directReport"]+=1
        for st in (d,a):
            if st["kind"]=="report":continue
            counts[st["kind"]+".steps"]+=1
            counts[st["kind"]+".extraTargetStages"]+=int(bool(st["contacts"]))
            counts[st["kind"]+".multipleTargets"]+=int(len(st["contacts"])>1)
            counts["twoMarkers"]+=int(len(st["markers"])>1)
            for x in st["contacts"]:
                counts["accept."+x["accept"]["result"]]+=1
                counts["announce."+x["announce"]["result"]]+=1
        plan.append(dict(quest=k,seq=seq,cfc=r["cfc"],sha256=digest(q),result=d,after=a,stopBefore=boundary))
    assert counts["result.steps"]==73 and counts["return.steps"]==71 and counts["directReport"]==2
    assert counts["accept.true"]==16 and counts["accept.UI8AL<1"]==54
    assert counts["announce.false"]==62 and counts["announce.true,true"]==6 and counts["announce.true"]==2
    assert counts["twoMarkers"]==4 and len(traces)==32
    assert {k for k,v in traces.items() if not v["yesNo"]}=={70415}
    assert {s for s,p in traces[70415]["dawnUI"]}>={13,14,17}
    if compare_service:
        scope=read(HAND/"duty-service/scope.json")
        def keys(rs):
            return sorted((x["quest"],x["seq"],x["cfc"],x["sha256"]) for x in rs)
        assert keys(scope)==keys(plan)
        print("73 service hashes match")
    data=dict(counts=counts,books=sizes,live=False,registered=False,levels=levels,scenes=traces,plan=plan)
    (HERE/"verified.json").write_text(json.dumps(data,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    output=["# 結果、地圖與交件步驟","","附帶對象只列相應階段的 NPC 或物件。尾欄為處理完地圖後應停下的位置，不可跳過。","",
            "|任務|CFC|結果階段|結果附帶對象|後續階段|後續對象|下一步|","|---|---:|---:|---|---:|---|---|"]
    for item in plan:
        d,a,limit=item["result"],item["after"],item["stopBefore"]
        def fmt(s):
            return "、".join(str(v) for v in s["targets"]) or "—"
        last=f'{limit["seq"]} {limit["type"]}' if limit else "交件另驗"
        output.append(f'|{item["quest"]} {quests[item["quest"]]["name"]}|{item["cfc"]}|{d["seq"]}|{fmt(d)}|{a["seq"]}|{fmt(a)}|{last}|')
    (HERE/"stages.md").write_text("\n".join(output)+"\n",encoding="utf8",newline="\n")
    print(dict(counts))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--compare-service",action="store_true")
    verify(parser.parse_args().compare_service)
