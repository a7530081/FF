"""Validate both end sequences without executing the supplied game scripts."""
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"duty-return"))
import collect_pairs as pairs

u=pairs.src
old=pairs.old
terms=pairs.terms


def check():
    verified=pairs.collect()
    quests=[r for r in verified["bindings"] if not r["area"]]
    ids={67881,69179}
    assert {r["quest"] for r in quests}==ids
    entries=u.native("Quest",ids)
    index=u.read(HERE.parent/"objective-args/sources.json")
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert seqs["SEQ_FINISH"]==255 and "SEQ_0" not in seqs
    result=[]
    with pairs.gzip.open(pairs.branch.ROUTES,"rt",encoding="utf8") as stream:
        refs={r["quest_id"]:r for line in stream if (r:=json.loads(line))["quest_id"] in ids}
    for item in quests:
        q=item["quest"]
        last=item["sequence"]
        scene,key,slot=(49,"ACTOR23",40) if q==67881 else (30,"ACTOR11",28)
        tc=entries[q]
        table=u.params(tc,"QuestParams",50,"ScriptArg")
        npc=table[key]
        assert npc==tc["TargetEnd"]
        assert [tc[f"TodoParams[{i}].ToDoCompleteSeq"] for i in range(24)]==list(range(1,last+1))+[255]+[0]*(23-last)
        assert not any(last<tc[f"QuestListenerParams[{i}].ActorSpawnSeq"]<255 for i in range(64))
        assert pairs.listener(tc,refs[q],255,npc)["slot"]==slot
        step=refs[q]["steps"][-1]
        assert step["sequence"]==255 and step["interaction"]=="CompleteQuest"
        assert any(r.get("actor_id")==npc and r.get("value")=="CompleteQuest" for r in step["remaining_consumers"])
        level=tc[f"TodoParams[{last}].ToDoLocation[0]"]
        location=u.native("Level",{level},{"Object","Type","Territory"})[level]
        assert location["Type"]==8 and location["Object"]==npc
        raw=(pairs.branch.ARCHIVE/index[str(q)]["raw"]).read_bytes()
        assert pairs.hashlib.sha256(raw).hexdigest()==item["sha256"]
        fs={f.path:f for f in u.iter_protos(u.parse(raw))}
        def attached(name):
            matches=[]
            for f in fs.values():
                ops=u.instructions(f)
                matches.extend(fs[f"{f.path}.{a[2]}"] for a,b in zip(ops,ops[1:])
                               if a[0]=="CLOSURE" and b==("SETTABLE",0,name,a[1]))
            fn,=matches
            return u.instructions(fn)
        pcs={}
        for name in ("IsAcceptEvent","IsAnnounce"):
            ops=attached(name)
            assert ops[:5]==old.HEADER and ops[-3:]==old.FALSE_END
            pos=5
            for i in range(last+1):
                label,after=old.selector(ops,pos,6)
                assert label==f"SEQ_{i}" and label not in table and (i==0 or seqs[label]==i)
                pos=after
            assert old.selector(ops,pos,6)==("SEQ_FINISH",len(ops)-3) and "SEQ_FINISH" not in table
            assert ops[pos+3:pos+9]==pairs.callbacks.plain(key,True,pos+9,len(ops)-3)
            pcs[name]=pos
        reward=attached(f"OnScene{scene:05d}")
        start,=[i for i,v in enumerate(reward) if v[0]=="SELF" and v[3]=="QuestReward"]
        actor=reward[start][1]
        assert reward[start:start+8]==[
            ("SELF",actor,0,"QuestReward"),("MOVE",actor+2,2,0),("MOVE",actor+3,1,0),
            ("CALL",actor,4,3),("TEST",actor,0,0),("JMP",0,start+11,0),
            ("SELF",actor+2,0,"QuestCompleted"),("CALL",actor+2,2,1)]
        assert [i for i,v in enumerate(reward) if v[0]=="SELF" and v[3]=="QuestCompleted"]==[start+6]
        result.append(dict(quest=q,stage=last,cfc=item["cfc"],content=item["content"],zone=item["instanceZone"],
                           slot=item["listener"]["slot"],receiverSlot=slot,npc=npc,area=location["Territory"],
                           level=level,scene=scene,gil=tc["GilReward"],extra=tc["OtherReward"],pcs=pcs,
                           rewardPC=start,completePC=start+6,r10Line=item["r10Line"],sha256=item["sha256"]))
    assert [r["extra"] for r in result]==[0,2]
    assert terms.rows("QuestRewardOther",["Name"],{2})[2]["Name"]=="風脈泉"
    assert {k:r["Quest"] for k,r in terms.rows("AetherCurrent",["Quest"]).items() if r["Quest"] in ids}=={2818233:69179}
    group=terms.rows("AetherCurrentCompFlgSet",["Territory"]+[f"AetherCurrents[{i}]" for i in range(15)],{16})[16]
    assert group["Territory"]==814 and group["AetherCurrents[0]"]==2818233 and sum(bool(v) for v in group.values())==10
    return result


if __name__=="__main__":
    print(json.dumps(check()))
