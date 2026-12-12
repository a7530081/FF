"""Validate the context supplied to R10 traces. Do not treat VM outputs as a selector."""
from collections import Counter,defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
ARR=HERE.parent
ROOT=ARR.parents[2]
sys.path.insert(0,str(ARR.parent/"hw-base/relic-scene-route"))
import generate as g
read=g.core.read
native=g.prior.native
R10=native.SCHEMA.parents[3]/"modules/quest_dispatch/data"


def lines(file):
    with gzip.open(R10/(file+".jsonl.gz"),"rt",encoding="utf8") as stream:
        for n,text in enumerate(stream,1):
            if FILTER.search(text):
                yield n,json.loads(text)


plans={int(i):v["plan"] for i,v in read(ARR/"three-talks/verified.json")["native"].items()}
plans[66711]=dict(sequence=1,people=read(ARR/"five-sages/verified.json")["simulatedContacts"])
FILTER=re.compile(r'"quest_id"\s*:\s*(?:'+"|".join(map(str,plans))+r')\b')


def evidence():
    audit={}
    inputs=defaultdict(list)
    for k,plan in plans.items():
        sc=read(ROOT/f"data/story/scenes/{k}.json")
        path=(ROOT.parent/"nj4h96"/sc["source"]["raw"]).resolve()
        assert (ROOT.parent/"nj4h96/raw/luac").resolve() in path.parents
        data=path.read_bytes()
        funcs={p.path:p for p in native.iter_protos(native.parse(data))}
        selected=[n["scene"] for n in plan["people"]]
        if k==66614:
            assert selected==[-1,-1,-1]
            selected=[16,17,18]
        for num in selected:
            handler,=[m["handler"] for m in sc["scenes"] if m["scene"]==num]
            f,=native.registered(funcs,handler)
            assert len(f.code)>0
        audit[k]=dict(sequence=plan["sequence"],actors=[r["npc"] for r in plan["people"]],
                      zones=sorted({p["territory"] for p in plan["people"]}),
                      scenes=selected,sha=sha256(data).hexdigest(),proven=False)
    for no,row in lines("quest_event_graph"):
        k=row["quest_id"]
        if k not in audit:
            continue
        assert row["server_dispatch_proven"] is False
        audit[k]["graphLine"]=no
    assert all("graphLine" in e for e in audit.values())
    hashes={}
    for group in ("all_scene_vm","shared_scene_vm","scene_profile_attempts","native_scene_corpus_cases"):
        for file in sorted(R10.glob(group+"*.jsonl.gz")):
            for no,row in lines(file.name.split(".")[0]):
                k=row["quest_id"]
                if k not in audit or row["scene_id"] not in audit[k]["scenes"] or row["raw_sha256"]!=audit[k]["sha"]:
                    continue
                p=row["profile"]
                match=p.get("sequence")==audit[k]["sequence"] and p.get("target_base_id") in audit[k]["actors"] and p.get("territory_type") in audit[k]["zones"]
                entry=dict(file=file.name,line=no,scene=row["scene_id"],sequence=p.get("sequence"),actor=p.get("target_base_id"),
                           territory=p.get("territory_type"),inScope=match)
                if group=="all_scene_vm":
                    vm=row["original_VM"]
                    entry.update(trace=vm["trace_sha256"],returnCount=len(vm.get("return_values") or []))
                    if k==66614:
                        hashes[row["scene_id"]]=vm["trace_sha256"]
                inputs[k].append(entry)
    target=66614
    assert set(inputs)==set(audit)
    for k in plans:
        cases=inputs[k]
        audit[k].update(matchingContext=sum(x["inScope"] for x in cases),profiles=cases)
    primary=[r for r in inputs[target] if r["file"].startswith("all_scene_vm")]
    assert sorted(r["line"] for r in primary)==list(range(6455,6461))
    assert {r["sequence"] for r in primary}=={0,255}
    assert all(r["actor"]==1006753 and r["territory"]==0 and r["returnCount"]==0 for r in primary)
    assert all(not r["inScope"] for r in inputs[target])
    existing=read(ROOT/"data/original-client/quests/scenes/66614.json")
    collisions={}
    for v in existing["interactions"]:
        for p in v["playPlan"]:
            if p["scene"] in (16,17,18):
                assert v["sequence"]==2 and v["confidence"]=="order-dp"
                collisions[p["scene"]]=v["actor"]["id"]
    assert collisions=={16:1007889,17:1007890,18:1004597}
    assert {r["actor"]["id"] for r in existing["noScene"] if r["sequence"]==3}==set(audit[target]["actors"])
    names=g.core.rows("ENpcResident",["Singular"],set(audit[target]["actors"])|set(collisions.values()))
    trace={}
    docs=read(ROOT/"data/story/scenes/66614.json")
    for no,r in lines("original_scene_traces_0"):
        sample=r["representative_case"]
        num=sample["scene_id"]
        if sample["quest_id"]!=target or num not in hashes:
            continue
        assert not r["native_client_engine_executed"] and r["exact_trace_replay_sha_match"]
        assert hashes[num]==r["trace_sha256"] and not r["return_values"]
        talks=[c["args"] for c in r["ordered_calls"] if c["method"]=="Talk"]
        assert talks and all(t[1]==dict(object="SELF") for t in talks)
        scene,=[s for s in docs["scenes"] if s["scene"]==num]
        textKeys={t["args"][2]["define"] for t in scene["steps"] if t["method"]=="Talk"}
        assert {t[2] for t in talks}<=textKeys
        tags={t[2].split("_")[3] for t in talks}
        trace[num]=dict(line=no,existingStageTwoActor=collisions[num],symbolicSpeaker="SELF",tags=sorted(tags))
    assert trace.keys()==collisions.keys()
    return dict(gameTested=False,selectedByServer=False,cases=audit,conflict=trace,names=names)


if __name__=="__main__":
    result=evidence()
    (HERE/"verified.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print({k:(len(v["profiles"]),v["matchingContext"]) for k,v in result["cases"].items()})
    print(result["conflict"])
