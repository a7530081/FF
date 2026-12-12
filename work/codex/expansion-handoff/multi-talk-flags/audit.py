"""Static pattern checks. No execution of client scripts or external artifacts."""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
ROOT=WORK.parents[1]
sys.path.insert(0,str(WORK/"hw-base/relic-scene-route"))
import generate as relic
core=relic.core
native=relic.prior.native
R10=native.SCHEMA.parents[3]/"modules"


def sections(f,seq,actors):
    # Convert operands only where the instruction mode permits a constant table entry.
    inst=[]
    for pc,(op,a,b,c) in enumerate(map(native.decode_ins,f.code)):
        if op=="JMP":
            b+=pc+1
        if op=="LOADK":
            b=f.consts[b]
        if op in ("GETTABLE","SELF","EQ","LE") and c>=256:
            c=f.consts[c-256]
        inst.append((op,a,b,c))
    assert inst[:5]==[("SELF",5,0,"GetQuestId"),("CALL",5,2,2),("SELF",6,1,"GetQuestSequence"),
                     ("MOVE",8,5,0),("CALL",6,3,2)]
    start,=[pc for pc,t in enumerate(inst) if t==("GETTABLE",7,0,f"SEQ_{seq}")]
    assert inst[start+1]==("EQ",0,6,7) and inst[start+2][0]=="JMP"
    end=inst[start+2][2]
    default=len(inst)-3
    assert inst[default:default+2]==[("LOADBOOL",7,0,0),("RETURN",7,2,0)]
    out={}
    for i in range(start+3,end):
        op,a,b,name=inst[i]
        if (op,a,b)!=("GETTABLE",7,0) or name not in actors:
            continue
        assert inst[i+1]==("EQ",0,3,7) and inst[i+2][0]=="JMP" and name not in out
        skip=inst[i+2][2]
        if inst[i+3:i+5]==[("LOADBOOL",7,1,0),("RETURN",7,2,0)]:
            assert skip in (i+6,default)
            out[name]=dict(actorPC=i,constant=True)
            continue
        j=i+3
        effect=None
        if inst[j]==("SELF",7,1,"IsQuestEffect"):
            effect=inst[j+1][3]
            assert effect in ("EFFECT0","EFFECT1")
            assert inst[j+1:j+7]==[("GETTABLE",9,0,effect),("MOVE",10,5,0),("LOADBOOL",11,0,0),
                    ("CALL",7,5,2),("TEST",7,0,0),("JMP",0,skip,0)]
            j+=7
        field=inst[j+1][3]
        bit=inst[j+10][2]
        assert field.startswith("GetQuestUI8") and bit in range(1,9) and type(bit)!=bool
        assert skip in (j+18,default) and inst[j:j+17]==[
            ("LOADK",7,1,0),("SELF",8,1,field),("MOVE",10,5,0),("CALL",8,3,2),("LE",0,7,8),
            ("JMP",0,j+8,0),("LOADBOOL",9,0,0),("RETURN",9,2,0),
            ("SELF",9,1,"GetQuestBitFlag8"),("MOVE",11,5,0),("LOADK",12,bit,0),("CALL",9,4,2),
            ("EQ",1,9,False),("JMP",0,j+15,0),("LOADBOOL",9,0,1),("LOADBOOL",9,1,0),("RETURN",9,2,0)]
        assert inst[j+12][3] is False and (j+17==default or inst[j+17][0]=="JMP")
        out[name]=dict(actorPC=i,constant=False,bitPC=j+8,counter=field[8:],bit=bit,effect=effect)
    assert set(out)==set(actors),(out,actors)
    return out


def check():
    rows=[r for r in core.read(HERE.parent/"multi-talk-audit/verified.json")["rows"] if r["tag"]=="independent-first"]
    keys={(r["quest"],r["seq"],p["npc"]) for r in rows for p in r["tests"]}
    route={}
    with gzip.open(R10/"quests/data/route_steps.jsonl.gz","rt",encoding="utf8") as fp:
        for no,s in enumerate(fp,1):
            r=json.loads(s)
            key=r["quest_id"],r["sequence_value"],r["step"].get("DataId")
            if key not in keys or r["step"]["InteractionType"]!="Interact":continue
            assert key not in route and r["runtime_verified"] is False
            mask=r["step"].get("CompletionQuestVariablesFlags")
            if mask is not None:
                assert mask[:5]==5*[None] and len(mask)==6
            route[key]=(no,mask[-1] if mask else None)
    assert route.keys()==keys
    ids={r["quest"] for r in rows}
    fields=core.fields()+[f"QuestListenerParams[{i}].ConditionBool" for i in range(64)]
    tc=core.rows("Quest",fields,ids)
    hashes={r["quest_id"]:r["raw_sha256"] for r in native.records(R10/"quests/data/quest_script_bindings.jsonl.gz")
            if r["quest_id"] in ids and r["kind"]=="quest"}
    results=[]
    for r in rows:
        k,seq=r["quest"],r["seq"]
        sheet=tc[k]
        names={sheet[f"QuestParams[{i}].ScriptInstruction"]:sheet[f"QuestParams[{i}].ScriptArg"] for i in range(50)}
        actors={a:n for a,n in names.items() if str(n) in r["bindings"] and a.startswith("ACTOR")}
        doc=core.read(ROOT/f"data/story/scenes/{k}.json")
        root=ROOT.parent/"nj4h96"
        path=(root/doc["source"]["raw"]).resolve()
        assert (root/"raw/luac").resolve() in path.parents
        raw=path.read_bytes()
        assert hashes[k]==sha256(raw).hexdigest()
        funcs={p.path:p for p in native.iter_protos(native.parse(raw))}
        hits=[]
        for method in ("IsAnnounce","IsAcceptEvent"):
            f,=native.registered(funcs,method)
            hits.append(sections(f,seq,actors))
        announce,accept=hits
        for a,npc in actors.items():
            b=announce[a]
            c=accept[a]
            assert not b["constant"]
            if not c["constant"]:
                assert all(b[t]==c[t] for t in ("bit","counter","effect"))
            idx,=r["bindings"][str(npc)]
            assert any(t["args"]==[{"expr":"p1:GetQuest"+b["counter"]+"(p0:GetQuestId())"},0]
                       and (t.get("condition") or "").endswith(f"p2 == {idx}") for t in doc["hooks"]["GetTodoArgs"]["steps"])
            slot,=[j for j in range(64) if sheet[f"QuestListenerParams[{j}].Listener"]==npc
                   and sheet[f"QuestListenerParams[{j}].ActorSpawnSeq"]==seq
                   and sheet[f"QuestListenerParams[{j}].ActorDespawnSeq"]==idx]
            cond=sheet[f"QuestListenerParams[{slot}].ConditionBool"]
            line,mask=route[k,seq,npc]
            status="none" if mask is None else ("consistent" if mask==256>>b["bit"] else "conflict")
            results.append(dict(quest=k,seq=seq,npc=npc,actor=a,todo=idx,condition=cond,counter=b["counter"],bit=b["bit"],
                                effect=b["effect"],announcePC=b["bitPC"],acceptChecksBit=not c["constant"],
                                acceptPC=c.get("bitPC",c["actorPC"]+3),routeLine=line,mask=mask,relation=status))
    assert len(results)==len(keys)==56
    return dict(registered=False,live=False,stages=len(rows),quests=len(ids),targets=len(results),
                routeMasks=Counter(x["relation"] for x in results),checksOnAccept=sum(x["acceptChecksBit"] for x in results),
                conditions=sum(x["condition"] for x in results),rows=results)


if __name__=="__main__":
    data=check()
    print({k:v for k,v in data.items() if k!="rows"})
    print([(r["quest"],r["seq"],r["npc"],r["bit"],r["mask"]) for r in data["rows"] if r["relation"]!="consistent"])
    (HERE/"evidence.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
