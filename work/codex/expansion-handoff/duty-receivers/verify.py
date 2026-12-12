"""Verify the 49 terminal steps from native quest rows and registered callbacks without executing bytecode."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import gzip
import json
import sys

HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
sys.path[:0]=[str(HAND/"duty-stage-links"),str(WORK/"sb-base/tools")]
import importlib.util
spec=importlib.util.spec_from_file_location("stage_links",HAND/"duty-stage-links/verify.py")
links=importlib.util.module_from_spec(spec)
spec.loader.exec_module(links)
from routes import scan

c=links.c
u=c.src
old=c.old
read=c.read


def script(raw):
    functions={f.path:f for f in u.iter_protos(u.parse(raw))}
    entry={}
    for fn in functions.values():
        code=u.instructions(fn)
        for a,b in zip(code,code[1:]):
            if a[0]!="CLOSURE" or b[0]!="SETTABLE" or b[1]!=0 or b[3]!=a[1]:continue
            name=b[2]
            if name not in ("IsAcceptEvent","IsAnnounce") and not str(name).startswith("OnScene"):continue
            assert name not in entry
            entry[name]=functions[f"{fn.path}.{a[2]}"]
    reward,=[f for f in functions.values() if "QuestReward" in f.consts]
    done,=[f for f in functions.values() if "QuestCompleted" in f.consts]
    assert reward.path==done.path
    key,=[name for name,fn in entry.items() if fn.path==reward.path]
    assert key.startswith("OnScene") and key[7:].isdigit()
    ops=u.instructions(reward)
    pc,=[i for i,x in enumerate(ops) if x[0]=="SELF" and x[3]=="QuestReward"]
    finish,=[i for i,x in enumerate(ops) if x[0]=="SELF" and x[3]=="QuestCompleted"]
    reg=ops[pc][1]
    reject=ops[pc+5][2]
    assert finish==pc+6 and finish+2<=reject<len(ops)
    assert ops[pc:pc+8]==[
        ("SELF",reg,0,"QuestReward"),("MOVE",reg+2,2,0),("MOVE",reg+3,1,0),
        ("CALL",reg,4,3),("TEST",reg,0,0),("JMP",0,reject,0),
        ("SELF",reg+2,0,"QuestCompleted"),("CALL",reg+2,2,1)]
    assert not any(x[0]=="JMP" and x[2] in (finish,finish+1) for x in ops)
    assert not any(x[0]=="JMP" and x[2]<=finish+1 for x in ops[reject:])
    return entry,dict(scene=int(key[7:]),sceneFunction=reward.path,rewardPC=pc,completePC=finish,skipPC=reject)


def endpoint(fn,seqs,table,key):
    ops=u.instructions(fn)
    assert ops[:5]==old.HEADER and ops[-3:]==old.FALSE_END
    pc=5
    zero=False
    while dispatch:=old.selector(ops,pc,6):
        label,other=dispatch
        assert label not in table
        if label=="SEQ_FINISH":
            assert other==len(ops)-3
            assert ops[pc+3:pc+9]==c.callbacks.plain(key,True,pc+9,other)
            return dict(function=fn.path,stagePC=pc,receiverPC=pc+3,needsZero=zero)
        if label=="SEQ_0":
            zero=True
        else:
            assert 0<=seqs[label]<255
        pc=other
    assert pc==len(ops)-3 and "SEQ_FINISH" not in fn.consts
    return dict(function=fn.path,stagePC=None,receiverPC=None,needsZero=zero)


def collect():
    source=read(HAND/"duty-stage-links/verified.json")["plan"]
    scope=[r for r in source if r["after"]["kind"]=="report" or (r["stopBefore"] or {}).get("type")=="report"]
    ids={r["quest"] for r in scope}
    assert len(scope)==len(ids)==49
    all_defs,_=links.definitions({r["quest"] for r in source})
    quests=u.native("Quest",ids)
    index=read(HAND/"objective-args/sources.json")
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert seqs["SEQ_FINISH"]==255 and "SEQ_0" not in seqs
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as stream:
        refs={r["quest_id"]:(i,r) for i,line in enumerate(stream,1) if (r:=json.loads(line))["quest_id"] in ids}
    places={all_defs[k]["steps"][-1]["areaRows"][0]["rows"][0] for k in ids}
    # This report marker is an area. Locate distinct nearby named actors without guessing which one is the report marker.
    candidates=[lid for lid,(territory,kind,obj) in scan("Level",[9,5,6]) if kind==8 and obj==1031669]
    assert candidates==[8051701]
    levels=u.native("Level",places|{8051701,7921806},{"Object","Territory","Type","X","Y","Z","Radius"})
    rows=[]
    unresolved=[]
    for item in scope:
        k=item["quest"]
        rec=all_defs[k]
        assert links.digest(rec)==item["sha256"]
        rep=rec["steps"][-1]
        assert (rep["seq"],rep["type"])==(255,"report")
        tc=quests[k]
        npc=tc["TargetEnd"]
        assert rec["receiver"]["enpcBaseId"]==npc and links.targets(rep)==[npc]
        assert tc["GilReward"]==rec["rewards"]["gil"]
        ix,=[j for j in range(24) if tc[f"TodoParams[{j}].ToDoCompleteSeq"]==255]
        marker,=[tc[f"TodoParams[{ix}].ToDoLocation[{j}]"] for j in range(8) if tc[f"TodoParams[{ix}].ToDoLocation[{j}]"]]
        assert rep["areaRows"]==[dict(todoIndex=ix,rows=[marker])]
        point=levels[marker]
        line,ref=refs[k]
        assert ref["official_server_progression_verified"] is False
        finish,=[x for x in ref["steps"] if x["interaction"]=="CompleteQuest" and x["sequence"]==255]
        assert any(r.get("actor_id")==npc and r.get("value")=="CompleteQuest" for r in finish["remaining_consumers"])
        notes=[s["interaction"] for s in ref["steps"] if s["sequence"]==255 and s["interaction"]!="CompleteQuest"]
        live=c.listener(tc,ref,255,npc)
        slot=live["slot"]
        table=u.params(tc,"QuestParams",50,"ScriptArg")
        key,=[sym for sym,value in table.items() if value==npc]
        src=index[str(k)]
        file=(c.branch.ARCHIVE/src["raw"]).resolve()
        assert (c.branch.ARCHIVE/"raw/luac").resolve() in file.parents
        raw=file.read_bytes()
        assert sha256(raw).hexdigest()==src["sha256"] and src["sha256"] in ref["callback_source_hashes"]
        fs,details=script(raw)
        events={name:endpoint(fs[name],seqs,table,key) for name in ("IsAcceptEvent","IsAnnounce")}
        enabled=all(d["stagePC"] is not None for d in events.values())
        assert all((d["stagePC"] is not None)==enabled for d in events.values())
        assert live["condition"]==enabled
        row=dict(quest=k,name=tc["Name"],cfc=item["cfc"],sourceSeq=item["seq"],npc=npc,actorKey=key,slot=slot,
                 level=marker if point["Type"]==8 else None,area=point["Territory"],marker=marker,listener=live,
                 behavior=tc[f"QuestListenerParams[{slot}].Behavior"],needsZero=any(v["needsZero"] for v in events.values()),
                 gil=tc["GilReward"],extra=tc["OtherReward"],mandatoryCount=len(rec["rewards"]["items"]),
                 optionalCount=len(rec["rewards"]["optionalItems"]),events=events,r10Line=line,r10Additional=notes,
                 sha256=src["sha256"],definitionHash=item["sha256"],raw=src["raw"],**details)
        if k==68848:
            assert (point["Type"],point["Object"],marker,npc)==(51,0,8004087,1031669)
            assert rec["receiver"]["levelRow"] is None and rec["receiver"]["territoryId"] is None
            assert (levels[8051701]["Object"],levels[8051701]["Territory"])==(npc,816)
            assert table["BIND_ACTOR0"]==7921806 and levels[7921806]["Object"]==1029166
            row.update(reason="marker-is-area",candidate=8051701,boundOtherActor=7921806)
            unresolved.append(row)
            continue
        assert (point["Object"],point["Type"])==(npc,8)
        assert (rec["receiver"]["levelRow"],rec["receiver"]["territoryId"])==(marker,point["Territory"])
        if not enabled:
            row.update(reason="no-finish-predicate")
            unresolved.append(row)
        else:
            rows.append(row)
    assert {r["quest"] for r in unresolved}=={67170,68043,68848,69210,69934,69973,70213}
    counts=dict(selected=len(scope),rows=len(rows),open=len(unresolved),noItems=sum(not (r["mandatoryCount"] or r["optionalCount"]) for r in rows),
                needsZero=sum(r["needsZero"] for r in rows),otherRewards=Counter(r["extra"] for r in rows))
    return dict(counts=counts,live=False,registered=False,rows=rows,open=unresolved,levels=levels)


def main():
    proof=collect()
    (HERE/"verified.json").write_text(json.dumps(proof,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    lines=["# 副本後轉交的 49 個端點","","場景號只代表唯一的領獎與完成呼叫所在場景。實際派送仍待確認。","",
           "|任務|NPC|區域／Level|槽位|場景|需 SEQ_0|固定／選擇物品欄數|靜態狀態|",
           "|---|---:|---|---:|---:|---|---|---|"]
    for r in sorted(proof["rows"]+proof["open"],key=lambda r:r["quest"]):
        zero="是" if r["needsZero"] else "否"
        level=r["level"] or "OPEN"
        reason={None:"合成候選","no-finish-predicate":"OPEN，缺結束分支","marker-is-area":"OPEN，範圍標點"}[r.get("reason")]
        lines.append(f'|{r["quest"]} {r["name"]}|{r["npc"]}|{r["area"]}／{level}|{r["slot"]}|{r["scene"]}|{zero}|'
                     f'{r["mandatoryCount"]}／{r["optionalCount"]}|{reason}|')
    (HERE/"receivers.md").write_text("\n".join(lines)+"\n",encoding="utf8",newline="\n")
    print(proof["counts"])


if __name__=="__main__":
    main()
