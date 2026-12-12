"""Compare native terminal listener groups. No service changes or execution of game bytecode."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import importlib.util
import json
import sys

HERE=Path(__file__).resolve().parent
H=HERE.parent
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location("receivers",H/"duty-receivers/verify.py")
rc=importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)
u,c,old=rc.u,rc.c,rc.old
read=u.read
OPEN={67170,68043,69210,69934,69973,69985,70213}
SAME={69915,69944,69985,69987,70289}
NAMES=("IsAcceptEvent","IsAnnounce")


def registered(raw):
    fs={f.path:f for f in u.iter_protos(u.parse(raw))}
    out={}
    for f in fs.values():
        ops=u.instructions(f)
        for a,b in zip(ops,ops[1:]):
            if a[0]=="CLOSURE" and b[0]=="SETTABLE" and b[1]==0 and b[3]==a[1]:
                assert b[2] not in out
                out[b[2]]=fs[f"{f.path}.{a[2]}"]
    return out


def classify(fn,seqs):
    if fn is None:
        return "absent"
    a=u.instructions(fn)
    assert a[:5]==old.HEADER and a[-3:]==old.FALSE_END
    pc=5
    while pc<len(a)-3:
        key,nxt=old.selector(a,pc,6)
        assert pc<nxt<=len(a)-3
        if key=="SEQ_FINISH":
            return "branch"
        assert key=="SEQ_0" or 0<=seqs[key]<255
        pc=nxt
    assert pc==len(a)-3 and "SEQ_FINISH" not in fn.consts
    return "fallthrough"


def on_target(fn,seqs,tab,actor):
    result=rc.endpoint(fn,seqs,tab,actor)
    a=u.instructions(fn)
    result["falsePC"]=len(a)-3
    result["zeroMisses"]=[]
    if result["needsZero"]:
        # Even if the unresolved SEQ_0 equalled 255, this target misses each actor.
        assert old.selector(a,5,6)[0]=="SEQ_0"
        pc=8
        while pc<len(a)-3:
            symbol,nxt=old.selector(a,pc,3)
            assert pc<nxt<=len(a)-3 and symbol.startswith("ACTOR")
            assert tab[symbol]>0 and tab[symbol]!=tab[actor]
            result["zeroMisses"].append([pc,symbol,tab[symbol],nxt])
            pc=nxt
        assert pc==len(a)-3
    # A reused actor can occur in earlier stages even when the finish branch is absent.
    result["actorReads"]=[]
    pc=5
    while pc<len(a)-3:
        label,nxt=old.selector(a,pc,6)
        result["actorReads"].extend([label,i] for i in range(pc+3,nxt)
                                   if a[i][0]=="GETTABLE" and a[i][3]==actor)
        pc=nxt
    assert any(label=="SEQ_FINISH" for label,i in result["actorReads"])==(result["stagePC"] is not None)
    return result


def extra_dispatch(fs):
    used=sorted(k for k,f in fs.items() if "SEQ_FINISH" in f.consts)
    assert used in (["GetGimmickState"],["GetGimmickState","_GetFreeWorkInfo"])
    a=u.instructions(fs["GetGimmickState"])
    pc,=[i for i,x in enumerate(a) if x[0]=="GETTABLE" and x[3]=="SEQ_FINISH"]
    assert a[pc:pc+4]==[("GETTABLE",7,0,"SEQ_FINISH"),("EQ",0,4,7),("JMP",0,pc+3,0),
                        ("SELF",7,0,"IsBattleNpcTriggerOwner")]
    info={"gimmickPC":pc,"ownerPC":pc+3}
    if "_GetFreeWorkInfo" in used:
        b=u.instructions(fs["_GetFreeWorkInfo"])
        j,=[i for i,x in enumerate(b) if x[0]=="GETTABLE" and x[3]=="SEQ_FINISH"]
        assert b[j+3:j+6]==[("LOADK",2,1,0),("LOADK",3,4,0),("RETURN",2,3,0)]
        info["workPC"]=j
        info["values"]=[1,4]
    return info


def scene_evidence(fs,scene):
    a=u.instructions(fs[f"OnScene{scene:05d}"])
    calls={k:[i for i,x in enumerate(a) if x[0]=="SELF" and x[3]==k]
           for k in ("YesNo","CancelEventScene","QuestReward","QuestCompleted")}
    if calls["YesNo"]:
        i,=calls["YesNo"]
        j,=calls["CancelEventScene"]
        assert j==i+5 and a[i+2:i+5]==[("CALL",3,3,2),("EQ",0,3,False),("JMP",0,j+2,0)]
        assert a[j+1]==("CALL",a[j][1],2,1)
        assert j+2<=calls["QuestReward"][0]
        # CancelEventScene could terminate in the host; no unconditional Lua return here.
        assert a[j+2][0]=="SELF" and a[j+2][3] in ("Wait","QuestReward")
        calls["afterCancelCall"]=a[j+2][3]
        calls["prompt"]=a[i+1][3]
    else:
        assert not calls["CancelEventScene"]
    return calls


def extract():
    definitions={q["questId"]:q for name in ("hw","sb","shb","ew","dt")
                 for patch in (H.parent/f"{name}-base").glob("*definitions*/*definitions.patch")
                 for q in rc.links.added_json(patch)["quests"]}
    assert len(definitions)==737 and all(not q["enabled"] for q in definitions.values())
    sources=read(H/"objective-args/sources.json")
    prior=[read(H/name/"verified.json") for name in ("duty-receivers","contact-receivers")]
    candidates={r["quest"]:r for doc in prior for r in doc["rows"]}
    blocked={r["quest"]:r for doc in prior for r in doc["open"]}
    assert len(candidates)==46 and set(blocked)==OPEN|{68848}
    assert blocked[68848]["reason"]=="marker-is-area"
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert seqs["SEQ_FINISH"]==255 and "SEQ_0" not in seqs
    fields={"TargetEnd","Expansion"}|{f"QuestListenerParams[{i}].{k}" for i in range(64)
           for k in ("ActorSpawnSeq","Listener","VisibleBool","ConditionBool")}
    quests=u.native("Quest",set(definitions),fields)
    assert set(quests)==set(definitions)
    assert {q for q,t in quests.items() if t["TargetEnd"]==1038588}==SAME
    special=u.native("Quest",OPEN|SAME)
    bases=u.native("ENpcBase",{t["TargetEnd"] for t in special.values()})
    levels=u.native("Level",{8929174}|{blocked[q]["level"] for q in OPEN},{"Object","Type","Territory"})
    counts=defaultdict(Counter)
    groups=defaultdict(list)
    details=[]
    for q,t in sorted(quests.items()):
        src=sources[str(q)]
        path=(c.branch.ARCHIVE/src["raw"]).resolve()
        assert (c.branch.ARCHIVE/"raw/luac").resolve() in path.parents and path.suffix==".luac"
        raw=path.read_bytes()
        assert sha256(raw).hexdigest()==src["sha256"]
        fs=registered(raw)
        signatures=[classify(fs.get(k),seqs) for k in NAMES]
        assert signatures[0]==signatures[1]
        group=signatures[0]
        def slot(i,k):
            return t[f"QuestListenerParams[{i}].{k}"]
        slots=[i for i in range(64) if slot(i,"ActorSpawnSeq")==255 and slot(i,"Listener")]
        receiver,=[i for i in slots if slot(i,"Listener")==t["TargetEnd"]]
        assert (len(slots)>1)==(group=="branch")
        assert all(slot(receiver,k)==(group=="branch") for k in ("VisibleBool","ConditionBool"))
        counts[t["Expansion"]][group]+=1
        groups[group].append(q)
        if q in candidates or q==68848:
            assert group=="branch"
        if q not in special:
            continue
        tc=special[q]
        npc=tc["TargetEnd"]
        tab=u.params(tc,"QuestParams",50,"ScriptArg")
        actor,=[k for k,v in tab.items() if v==npc]
        assert "SEQ_0" not in tab
        events={k:on_target(fs[k],seqs,tab,actor) for k in NAMES}
        assert all((r["stagePC"] is not None)==(group=="branch") for r in events.values())
        repeated=[(i,slot(i,"ActorSpawnSeq")) for i in range(64) if slot(i,"Listener")==npc]
        expected={69915:[(18,5),(19,255)],70289:[(7,4),(10,5),(12,255)]}
        assert repeated==expected.get(q,[(receiver,255)])
        reads={69915:[["SEQ_5",227],["SEQ_FINISH",236]],69987:[["SEQ_FINISH",332]],
               70289:[["SEQ_4",101],["SEQ_5",152]]}
        assert all(v["actorReads"]==reads.get(q,[]) for v in events.values())
        ix,=[j for j in range(24) if tc[f"TodoParams[{j}].ToDoCompleteSeq"]==255]
        marker,=[v for j in range(8) if (v:=tc[f"TodoParams[{ix}].ToDoLocation[{j}]"])]
        point=levels[marker]
        assert point["Type"]==8 and point["Object"]==npc
        col,=[k for k,v in bases[npc].items() if v==q]
        rec=definitions[q]["receiver"]
        assert (rec["enpcBaseId"],rec["levelRow"],rec["territoryId"])==(npc,marker,point["Territory"])
        _,scene=rc.script(raw)
        calls=scene_evidence(fs,scene["scene"])
        assert bool(calls["YesNo"])==(q in {69915,69944,69985,69987})
        row=dict(quest=q,group=group,raw=src["raw"],sha256=src["sha256"],receiver=npc,
                 slot=receiver,allActorSlots=repeated,spawn255Count=len(slots),baseColumn=col,level=marker,zone=point["Territory"],
                 actor=actor,callbacks=events,scene=scene,calls=calls)
        if q in OPEN:
            priorRow=blocked[q]
            assert group=="fallthrough" and src["sha256"]==priorRow["sha256"]
            assert priorRow["slot"]==receiver and priorRow["npc"]==npc and priorRow["level"]==marker
            assert all(v==priorRow[k] for k,v in scene.items())
            assert all(not tc[f"QuestListenerParams[{receiver}].{k}"] for k in ("AcceptBool","AnnounceBool","Behavior"))
            assert all(v["needsZero"]==(q in {68043,69210,69973,69985}) for v in events.values())
            row["otherFinishUses"]=extra_dispatch(fs)
            row["ifInvokedWithTargetEndAt255"]=False
        if q in SAME:
            assert marker==8929174 and point["Territory"]==962
            assert (group=="branch")==(q in {69915,69987})
        details.append(row)
    totals={k:len(v) for k,v in groups.items()}
    assert totals=={"branch":644,"fallthrough":88,"absent":5}
    assert groups["absent"]==[67204,67532,68037,69298,70062]
    assert len(details)==11
    return dict(totals=totals,byExpansion=counts,groups=groups,details=details,open=sorted(OPEN),
                sameReceiver=sorted(SAME),candidateControls=sorted(candidates),excludedArea=68848,
                live=False,dispatch="OPEN",enabled=False)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    report=extract()
    (HERE/"verified.json").write_bytes((json.dumps(report,indent=1,ensure_ascii=False)+"\n").encode())
    print(report["totals"],len(report["candidateControls"]),len(report["open"]),report["sameReceiver"],report["dispatch"])
