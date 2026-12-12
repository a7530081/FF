"""Cross-check licensed local quest scripts, table keys, and R10 route hints without executing scripts."""
from collections import Counter,defaultdict
from pathlib import Path
import gzip
import hashlib
import importlib.util
import json
import sys

HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
sys.path[:0]=[str(HAND/"territory-branches"),str(WORK/"sb-base/68089-route")]
import collect_branches as branch
import callbacks
old=branch.old
src=old.source
read=src.read
spec=importlib.util.spec_from_file_location("native_duty",HAND/"r10-roundcheck/duty-terms/verify.py")
terms=importlib.util.module_from_spec(spec)
spec.loader.exec_module(terms)
FAMILY="DIRECTOR_RESULT_ID_INSTANCE_CONTENT"


def director(raw,table,seqs):
    fs={f.path:f for f in src.iter_protos(src.parse(raw))}
    found=[]
    for f in fs.values():
        code=src.instructions(f)
        for a,b in zip(code,code[1:]):
            if a[0]=="CLOSURE" and b==("SETTABLE",0,"IsAcceptDirectorResult",a[1]):
                found.append(fs[f"{f.path}.{a[2]}"])
    fn,=found
    ops=src.instructions(fn)
    end=len(ops)-3
    assert ops[:6]==old.HEADER+[("LOADK",7,0,0)] and fn.nparams==4
    assert ops[end:]==[("LOADBOOL",8,0,0),("RETURN",8,2,0),("RETURN",0,1,0)]
    pc=6
    bindings={}
    while pc<end:
        key=ops[pc+8][3]
        symbol=ops[pc][3]
        seq=seqs[symbol]
        assert seq not in bindings and FAMILY not in table and table.get(symbol,seq)==seq
        if key=="QUESTBATTLE0":
            assert pc+13==end
            expected=callbacks.seq(seq,end,8)+[
                ("VARARG",8,2,0),("LOADK",9,1,0),("GETTABLE",10,0,FAMILY),
                ("EQ",0,3,10),("JMP",0,end,0),("GETTABLE",10,0,key),
                ("EQ",0,8,10),("JMP",0,end,0),("LOADBOOL",10,1,0),("RETURN",10,2,0)]
        else:
            assert key.startswith("INSTANCEDUNGEON")
            after=pc+21 if pc+21==end else pc+22
            expected=callbacks.duty(pc,seq,after,key)
            for i in (7,10):
                assert expected[i]==("JMP",0,49,0)
                expected[i]=("JMP",0,end,0)
            if after!=end:
                expected.append(("JMP",0,end,0))
            assert ops[pc+15][3] is True
            bindings[seq]=dict(pc=pc,constant=key,content=table[key])
        assert ops[pc:pc+len(expected)]==expected
        pc+=len(expected)
    assert pc==end
    return fn.path,bindings


def listener(native,r10,seq,base):
    slots=[j for j in range(64) if native[f"QuestListenerParams[{j}].Listener"]==base
           and native[f"QuestListenerParams[{j}].ActorSpawnSeq"]==seq]
    slot,=slots
    ref,=[r for r in r10["raw_listeners"] if r["slot"]==slot]
    cols={"listener_raw":"Listener","actor_spawn_seq":"ActorSpawnSeq","actor_despawn_seq":"ActorDespawnSeq",
          "condition":"ConditionBool","accept":"AcceptBool"}
    assert all(ref[k]==native[f"QuestListenerParams[{slot}].{v}"] for k,v in cols.items())
    return dict(slot=slot,end=ref["actor_despawn_seq"],condition=ref["condition"],accept=ref["accept"])


def collect():
    data={}
    skipped=[]
    for version in ["hw","sb","shb","ew","dt"]:
        for row in read(WORK/f"{version}-base/quest-status.json"):
            if row["group"]!="main" or not row["duties"]: continue
            assigned={}
            for d in row["duties"]:
                stages=d["sequence"] if "sequence" in d else [d["seq"]]
                if not stages:
                    skipped.append([row["id"],d["cfc"]])
                for seq in stages:
                    assert seq not in assigned
                    assigned[seq]=d["cfc"]
            if assigned:
                data[row["id"]]=(version,row["name"],assigned)
    ids={c for _,_,dt in data.values() for c in dt.values()}|{c for _,c in skipped}
    cfc,where,_=terms.crosscheck("ContentFinderCondition",["Content","ContentLinkType","TerritoryType"],ids,
                                  "contentfindercondition_tc.jsonl.gz")
    instances,pos,_=terms.crosscheck("InstanceContent",["ContentFinderCondition"],
                                    {d["Content"] for d in cfc.values()},"instancecontent.jsonl.gz")
    names=terms.rows("ContentFinderCondition",["Name"],ids)
    index=read(HAND/"objective-args/sources.json")
    seqs={r["Column0"]:r["Column1"] for r in src.native("QuestSystemDefine",None).values()}
    fields={f"QuestParams[{i}].{c}" for i in range(50) for c in ("ScriptInstruction","ScriptArg")}
    fields.update(f"QuestListenerParams[{i}].{c}" for i in range(64) for c in branch.COLUMNS)
    native=src.native("Quest",set(data),fields)
    areas={(r["quest"],r["stage"]):r for p,field in [("territory-callbacks","matched"),("territory-branches","rows")]
           for r in read(HAND/p/"verified.json")[field]}
    refs={}
    with gzip.open(branch.ROUTES,"rt",encoding="utf8") as f:
        for line,text in enumerate(f,1):
            r=json.loads(text)
            if r["quest_id"] in data:
                assert r["quest_id"] not in refs
                refs[r["quest_id"]]=(line,r)
    counts=defaultdict(Counter)
    pairs=[]
    for q,(v,name,assigned) in data.items():
        line,ref=refs[q]
        meta=index[str(q)]
        file=(branch.ARCHIVE/meta["raw"]).resolve()
        assert (branch.ARCHIVE/"raw/luac").resolve() in file.parents
        raw=file.read_bytes()
        assert hashlib.sha256(raw).hexdigest()==meta["sha256"] and meta["sha256"] in ref["callback_source_hashes"]
        assert ref["official_server_progression_verified"] is False
        table=src.params(native[q],"QuestParams",50,"ScriptArg")
        fn,rules=director(raw,table,seqs)
        assert set(rules)==set(assigned)
        for excluded,c in skipped:
            if excluded==q:
                assert c not in assigned.values() and cfc[c]["Content"] not in {x["content"] for x in rules.values()}
        for seq,c in sorted(assigned.items()):
            rule=rules[seq]
            content=rule["content"]
            assert cfc[c]["ContentLinkType"]==1 and cfc[c]["Content"]==content
            assert instances[content]["ContentFinderCondition"]==c
            steps=[s for s in ref["steps"] if s["sequence"]==seq]
            duty,=[s for s in steps if s["interaction"]=="Duty"]
            hints=[t["known_step_fields"]["DutyOptions"]["ContentFinderConditionId"]
                   for t in duty["remaining_consumers"] if "DutyOptions" in (t.get("known_step_fields") or {})]
            assert hints==[c] and not any(s["sequence"]==seq+1 for s in ref["steps"])
            a=areas.get((q,seq+1))
            area=None
            if a:
                assert a["sha256"]==meta["sha256"] and a["bit"]==1 and a["predicate"]=="territory_and_unset_bit"
                if a.get("category")=="conditional":
                    x=branch.analyze(q,a["function"],a["basePc"],meta,native[q],seqs)
                    assert x["guard"][2]==a["stage"] and x["territory"]==a["territory"] and x["bit"]==a["bit"]
                    slot,=x["slots"]
                    assert x["needsSeqZero"]
                else:
                    cb,=old.callbacks(raw)
                    assert cb.path==a["function"]
                    x=old.reachable(src.instructions(cb),table,seqs)[a["basePc"]]
                    assert all(x[k]==a[k] for k in x)
                    slot=a["listenerSlot"]
                info=listener(native[q],ref,seq+1,5020000)
                assert info["slot"]==slot
                area=dict(stage=seq+1,territory=a["territory"],pc=a["basePc"],bit=a["bit"],
                          needsSeqZero=bool(a.get("needsSeqZero")),listener=info)
            counts[v]["duty"]+=1
            counts[v]["area" if area else "noAdjacentArea"]+=1
            pairs.append(dict(quest=q,name=name,version=v,sequence=seq,cfc=c,dutyName=names[c]["Name"],
                             instanceZone=cfc[c]["TerritoryType"],function=fn,**rule,sha256=meta["sha256"],
                             listener=listener(native[q],ref,seq,5010000),area=area,r10Line=line,
                             cfcLineOffset=where[c],icLineOffset=pos[content],
                             parallelHints=[s["interaction"] for s in steps if s["interaction"]!="Duty"]))
    assert len(pairs)==73 and len(data)==62 and len(skipped)==3
    assert [(p["quest"],p["sequence"]) for p in pairs if not p["area"]]==[(67881,8),(69179,5)]
    assert [(r["quest"],r["parallelHints"]) for r in pairs if r["parallelHints"]]==[(70430,["AttuneAetherCurrent"])]
    return dict(questCount=len(data),counts=counts,excluded=skipped,bindings=pairs)
