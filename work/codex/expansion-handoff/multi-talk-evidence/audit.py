"""Cross-check callback reads without evaluating scripts or loading player state."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
ROOT=WORK.parents[1]
RAW=ROOT.parent/"nj4h96"
sys.path.insert(0,str(WORK/"hw-base/relic-scene-route"))
import generate as relic

core=relic.core
native=relic.prior.native
R10=native.SCHEMA.parents[3]/"modules"


def refs(file,keys):
    with gzip.open(R10/file,"rt",encoding="utf8") as stream:
        for line,s in enumerate(stream,1):
            data=json.loads(s)
            if data.get("quest_id") in keys:
                yield line,data


def audit():
    data={int(k):v for k,v in core.read(HERE/"sample.json").items()}
    quests=core.rows("Quest",core.fields(),set(data))
    levels=core.rows("Level",["Object","Type","Territory"],
              {quests[k][f"TodoParams[{t['index']}].ToDoLocation[0]"] for k,q in data.items() for t in q["todos"]})
    source={r["quest_id"]:(line,r) for line,r in refs("quest_execution/data/quest_progress_execution.jsonl.gz",data)}
    scripts={k:{} for k in data}
    for line,r in refs("quests/data/quest_script_bindings.jsonl.gz",data):
        assert r["kind"] not in scripts[r["quest_id"]]
        scripts[r["quest_id"]][r["kind"]]=(line,r["raw_sha256"])
    results={}
    for k,q in data.items():
        tc=quests[k]
        doc=core.read(ROOT/f"data/story/scenes/{k}.json")
        seq=q["seq"]
        path=(RAW/doc["source"]["raw"]).resolve()
        assert (RAW/"raw/luac").resolve() in path.parents
        raw=path.read_bytes()
        digest=sha256(raw).hexdigest()
        line,r=source[k]
        assert r["official_server_progression_verified"] is False
        assert q["name"]==doc["name"]==tc["Name"]==r["name_tc"]
        assert digest==scripts[k]["quest"][1]
        assert set(r["callback_source_hashes"])=={v[1] for v in scripts[k].values()}
        r10={c.get("actor_id") for t in r["steps"] if t["sequence"]==seq and t["interaction"]=="Interact"
             for c in t["remaining_consumers"]}
        args={tc[f"QuestParams[{i}].ScriptInstruction"]:tc[f"QuestParams[{i}].ScriptArg"] for i in range(50)}
        funcs={f.path:f for f in native.iter_protos(native.parse(raw))}
        methods={}
        for hook in ("GetTodoArgs","IsAnnounce","IsAcceptEvent"):
            f,=native.registered(funcs,hook)
            calls={}
            for pc,ins in enumerate(f.code):
                op,a,b,c=native.decode_ins(ins)
                if op=="SELF" and c>=256:
                    name=str(f.consts[c-256])
                    if name.startswith("GetQuestUI8") or name=="IsQuestEffect":
                        calls.setdefault(name,[]).append(pc)
            methods[hook]=calls
        people=[]
        for p,t in zip(q["targets"],q["todos"],strict=True):
            npc=p["enpcBaseId"]
            i=t["index"]
            assert npc in r10
            assert tc[f"TodoParams[{i}].ToDoCompleteSeq"]==seq and tc[f"TodoParams[{i}].ToDoQty"]==1
            listener=[j for j in range(64) if tc[f"QuestListenerParams[{j}].Listener"]==npc
                      and tc[f"QuestListenerParams[{j}].ActorSpawnSeq"]==seq
                      and tc[f"QuestListenerParams[{j}].ActorDespawnSeq"]==i]
            assert listener
            level=tc[f"TodoParams[{i}].ToDoLocation[0]"]
            loc=levels[level]
            placed=loc["Type"]==8 and loc["Object"]==npc
            if placed:
                assert p["levelRow"]==level and p["territoryId"]==loc["Territory"]
            else:
                assert k==67248 and loc==dict(Object=0,Type=51,Territory=418)
                assert p["levelRow"] is None
            actor,=[a for a,v in args.items() if v==npc and a.startswith("ACTOR")]
            todo,=[t0 for t0 in doc["hooks"]["GetTodoArgs"]["steps"] if
                    (t0.get("condition") or "").endswith(f"p2 == {i}")]
            value,no=todo["args"]
            assert no==0
            get=re.fullmatch(r"p1:GetQuest(UI8[A-Z][HL])\(p0:GetQuestId\(\)\)",value["expr"])
            assert get,(k,i,value)
            counter=get[1]
            assert t.get("counter") in (counter,None)
            getter="GetQuest"+counter
            assert getter in methods["GetTodoArgs"]
            decisions={}
            effect=None
            for hook in ("IsAnnounce","IsAcceptEvent"):
                hits=[]
                for step in doc["hooks"][hook]["steps"]:
                    cond=step.get("condition") or ""
                    if f"== SEQ_{seq} " not in cond or f"p3 == {actor} and " not in cond or step["args"]!=[False]:
                        continue
                    if cond.endswith("1 <= "+value["expr"]):
                        assert getter in methods[hook]
                        hits.append(step["i"])
                        if "p1:IsQuestEffect(" in cond:
                            assert "IsQuestEffect" in methods[hook]
                            key,=re.findall(r"p1:IsQuestEffect\((EFFECT[0-9]+),",cond)
                            assert effect in (None,key)
                            effect=key
                decisions[hook]=hits
            assert len(decisions["IsAnnounce"])==1,(k,npc,decisions)
            scenes=[]
            for inter in q["interactions"]:
                if inter["actor"]==npc and inter["completes"] and not inter["give"]:
                    play,=inter["plan"]
                    assert not play["when"] and not play["playAfter"]
                    s,=[s for s in doc["scenes"] if s["scene"]==play["scene"]]
                    assert any(evt["method"]=="Talk" for evt in s["steps"])
                    scenes.append(s["scene"])
            people.append(dict(npc=npc,actor=actor,todo=i,listener=listener,level=level,layout=loc,placed=placed,
                counter=counter,todoArg=todo["i"],decisions=decisions,effect=effect,sceneCandidates=scenes))
        assert len({p["counter"] for p in people})==len(people)
        results[k]=dict(name=q["name"],seq=seq,next=q["next"],r10Line=line,questBindingLine=scripts[k]["quest"][0],
                        digest=digest,callbackPCs=methods,people=people)
    people=[p for v in results.values() for p in v["people"]]
    count=dict(quests=len(results),targets=len(people),placed=sum(p["placed"] for p in people),
               announce=sum(bool(p["decisions"]["IsAnnounce"]) for p in people),
               accept=sum(bool(p["decisions"]["IsAcceptEvent"]) for p in people),
               effectGated=sum(bool(p["effect"]) for p in people),
               withScene=sum(bool(p["sceneCandidates"]) for p in people))
    assert count["targets"]==count["announce"]==36
    assert count["placed"]==32 and count["withScene"]==2 and count["effectGated"]==2
    assert [p["sceneCandidates"] for p in results[65855]["people"]]==[[3],[4]]
    return dict(base="9e64c56",live=False,counts=count,results=results)


if __name__=="__main__":
    output=audit()
    (HERE/"verified.json").write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print(output["counts"])
