"""Static TC source checks and closed-by-default callback preview. No Lua or game execution."""
from dataclasses import replace
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1]
ROOT = WORK.parents[1]
RAW = ROOT.parent/"nj4h96"
sys.dont_write_bytecode = True
sys.path.insert(0,str(WORK/"expansion-handoff/two-step-scope"))
import audit as locator
from native import rows,SCHEMA
from luab_decode import decode_ins,iter_protos,parse
read = locator.tc.read
Q = 69987
NPC = (1039823,1039825,1039824,1041252,1041253,1041254,1039826,1041255,1041256)
LEVEL = (8959091,8959093,8959092,9061723,9061724,9061725,8959094,9061726,9061750)
EFFECT = (0,1,0,0,0,0,1,1,1)
MODE = (False,False,False,True,True,True,False,True,True)
GET = ("GetQuestUI8BH","GetQuestUI8AL")


def ops(f):
    # Resolve register-or-constant operands and absolute branch destinations only.
    for pc,word in enumerate(f.code):
        op,a,b,c=decode_ins(word)
        if op in ("GETTABLE","SETTABLE","SELF","EQ","LE"):
            if b>=256:
                b=f.consts[b-256]
            if c>=256:
                c=f.consts[c-256]
        if op=="LOADK":
            b=f.consts[b]
        if op=="JMP":
            b+=pc+1
        yield op,a,b,c


def branches(fn,doc):
    for method in ("IsAcceptEvent","IsAnnounce"):
        b=list(ops(fn[method]))
        assert b[:5]==[("SELF",5,0,"GetQuestId"),("CALL",5,2,2),("SELF",6,1,"GetQuestSequence"),
                      ("MOVE",8,5,0),("CALL",6,3,2)]
        for seq,pc,after in ((1,5,35),(2,35,89),(3,89,137),(4,137,329)):
            assert b[pc:pc+3]==[("GETTABLE",7,0,f"SEQ_{seq}"),("EQ",0,6,7),("JMP",0,after,0)]
        assert b[409:411]==[("LOADBOOL",7,0,0),("RETURN",7,2,0)]
        previous={step["i"]:step for step in doc["hooks"][method]["steps"]}
        for i,pc in enumerate((140,168,196,209,222,235,248,261,274)):
            actor=f"ACTOR{i+5}"
            effect=f"EFFECT{EFFECT[i]}"
            after=pc+(28 if i<2 else 13)
            assert b[pc:pc+10]==[("GETTABLE",7,0,actor),("EQ",0,3,7),("JMP",0,after,0),
                ("SELF",7,1,"IsQuestEffect"),("GETTABLE",9,0,effect),("MOVE",10,5,0),
                ("LOADBOOL",11,int(MODE[i]),0),("CALL",7,5,2),("TEST",7,0,0),("JMP",0,after,0)]
            if i<2:
                assert b[pc+10:after]==[("LOADK",7,1,0),("SELF",8,1,GET[i]),("MOVE",10,5,0),
                    ("CALL",8,3,2),("LE",0,7,8),("JMP",0,pc+18,0),("LOADBOOL",9,0,0),
                    ("RETURN",9,2,0),("SELF",9,1,"GetQuestBitFlag8"),("MOVE",11,5,0),
                    ("LOADK",12,i+1,0),("CALL",9,4,2),("EQ",1,9,False),("JMP",0,pc+25,0),
                    ("LOADBOOL",9,0,1),("LOADBOOL",9,1,0),("RETURN",9,2,0),("JMP",0,409,0)]
                # Lua false is a Boolean constant. Python's 0 == False must not hide a type change.
                assert b[pc+22][3] is False
                rejected=previous[16+i*2]
                assert rejected["args"]==[False] and f"1 <= p1:{GET[i]}" in rejected["condition"]
                projection=previous[17+i*2]
                assert projection["args"]==[True] and "GetQuestBitFlag8" not in projection["condition"]
            else:
                assert b[pc+10:after]==[("LOADBOOL",7,int(method=="IsAcceptEvent"),0),
                                        ("RETURN",7,2,0),("JMP",0,409,0)]
                projection=previous[18+i]
                assert projection["args"]==[method=="IsAcceptEvent"]
            key=f"p3 == {actor} and p1:IsQuestEffect({effect}, p0:GetQuestId(), {str(MODE[i]).lower()})"
            assert key in projection["condition"]
        # The remaining sequence-4 arms discriminate only other actors, then return false.
        assert [b[p][3] for p in range(287,329,6)]==["ACTOR2","ACTOR3","ACTOR4","ACTOR0",
                                                       "EOBJECT0","EOBJECT1","EOBJECT2"]
        for pc in range(287,329,6):
            assert b[pc+1:pc+3]==[("EQ",0,3,7),("JMP",0,pc+6 if pc<323 else 409,0)]
    args=list(ops(fn["GetTodoArgs"]))
    checked=list(ops(fn["IsTodoChecked"]))
    common=[("SELF",3,0,"GetQuestId"),("CALL",3,2,2),("SELF",4,1,"GetQuestSequence"),
            ("MOVE",6,3,0),("CALL",4,3,2),("GETTABLE",5,0,"SEQ_0"),("EQ",0,4,5)]
    assert args[:11]==common+[("JMP",0,11,0),("LOADK",5,0,0),("LOADK",6,0,0),("RETURN",5,3,0)]
    assert checked[:10]==common+[("JMP",0,10,0),("LOADBOOL",5,0,0),("RETURN",5,2,0)]
    for i in range(2):
        p=35+8*i
        assert args[p:p+7]==[("EQ",0,2,3+i),("JMP",0,p+8,0),("SELF",5,1,GET[i]),
            ("MOVE",7,3,0),("CALL",5,3,2),("LOADK",6,0,0),("RETURN",5,3,0)]
        p=43+11*i
        assert checked[p:p+10]==[("EQ",0,2,3+i),("JMP",0,p+11,0),("SELF",5,1,GET[i]),
            ("MOVE",7,3,0),("CALL",5,3,2),("LE",1,1,5),("JMP",0,p+8,0),
            ("LOADBOOL",5,0,1),("LOADBOOL",5,1,0),("RETURN",5,2,0)]
        assert doc["hooks"]["GetTodoArgs"]["steps"][4+i]["args"]==[
            {"expr":f"p1:{GET[i]}(p0:GetQuestId())"},0]
    assert list(ops(fn["_GetFreeWorkInfo"]))[21:27]==[("GETTABLE",2,0,"SEQ_4"),("EQ",0,1,2),
        ("JMP",0,28,0),("LOADK",2,2,0),("LOADK",3,3,0),("RETURN",2,3,0)]


def scenes(fn,funcs,doc,params):
    fields=("PLANDEF_FWINDEX_U8_1_ALIS_CHECKED","PLANDEF_FWINDEX_U8_1_ALPH_CHECKED")
    defs=funcs["0.2"]
    assert defs.consts==["AktKmg102",fields[0],1,fields[1],2]
    assert list(map(decode_ins,defs.code))==[("GETGLOBAL",0,0,0),("SETTABLE",0,257,258),
        ("GETGLOBAL",0,0,0),("SETTABLE",0,259,260),("RETURN",0,1,0)]
    linked=rows("Cutscene",["Path"],{2706,2707})
    speakers=rows("ENpcResident",["Singular"],{1036119,1036118})
    candidates=[]
    writes=[]
    talks={"ALISAIE":[],"ALPHINAUD":[]}
    for method,f in fn.items():
        if not method.startswith("OnScene"):
            continue
        inst=list(ops(f))
        calls=[c for op,a,b,c in inst if op=="SELF"]
        if "SetFreeWorkBitFlag" in calls:
            writes.append(int(method[-5:]))
        if "Talk" in calls:
            for name,items in talks.items():
                if any(op=="GETTABLE" and str(c).startswith("TEXT_AKTKMG102_04451_"+name+"_")
                       for op,a,b,c in inst):
                    items.append(int(method[-5:]))
    assert sorted(writes)==[17,18]
    assert {k:sorted(v) for k,v in talks.items()}=={"ALISAIE":[20,35],"ALPHINAUD":[24,37]}
    for i,(scene,pc,speaker) in enumerate(((17,7,1036119),(18,14,1036118))):
        inst=list(ops(fn[f"OnScene{scene:05d}"]))
        assert inst[2:5]==[("SELF",3,0,"PlayCutScene"),("GETTABLE",5,0,f"CUTSCENE{i+1}"),("CALL",3,3,1)]
        assert inst[pc-2:pc+6]==[("SELF",3,0,"EndCutScene"),("CALL",3,2,1),("SELF",3,0,"SetFreeWorkBitFlag"),
            ("GETTABLE",5,0,fields[i]),("LOADK",6,1,0),("CALL",3,4,1),("SELF",3,0,"SyncWorkOperation"),("CALL",3,2,1)]
        projection,=[s for s in doc["scenes"] if s["scene"]==scene]
        call,=[s for s in projection["steps"] if s["method"]=="SetFreeWorkBitFlag"]
        assert call["args"]==[{"define":fields[i]},1]
        cut=params[f"CUTSCENE{i+1}"]
        assert cut==2706+i
        trace=read(ROOT/f"data/story/cutscenes/{cut}.json")
        assert trace["cutb"]=="cut/"+linked[cut]["Path"]+".cutb" and trace["playedByQuests"]==[Q]
        raw=(RAW/trace["raw"]).resolve()
        assert (RAW/"raw/cutb").resolve() in raw.parents
        source=raw.read_bytes()
        assert len(source)==trace["bytes"]
        ids=[(r.get("cutbSpeaker") or {}).get("enpcId") for r in trace["lines"]]
        assert ids.count(speaker)==(2,21)[i] and not set(NPC).intersection(ids)
        candidates.append(dict(scene=scene,cutscene=cut,cutSHA256=sha256(source).hexdigest(),
            writePC=pc,syncPC=pc+4,index=i+1,define=fields[i],cutSpeaker=speaker,
            name=speakers[speaker]["Singular"],fieldNpc=NPC[i],dispatch="OPEN"))
    return dict(candidates=candidates,sameNameDialogue=talks)


def source():
    doc=read(ROOT/f"data/story/scenes/{Q}.json")
    q=read(ROOT/f"data/story/quests/quests/{Q}.json")
    sample=read(WORK/"expansion-handoff/multi-talk-evidence/sample.json")[str(Q)]
    assert sample["seq"]==4 and sample["next"]==255 and not sample["interactions"]
    tc=rows("Quest",[f["name"] for f in read(SCHEMA/"Quest.json")["fields"]],{Q})[Q]
    assert (tc["Id"],tc["Name"],tc["Expansion"])==("AktKmg102_04451","最後的小憩",4)
    assert doc["nativeId"]==q["nativeId"]==tc["Id"] and doc["name"]==sample["name"]==tc["Name"]
    params={tc[f"QuestParams[{i}].ScriptInstruction"]:tc[f"QuestParams[{i}].ScriptArg"] for i in range(50)}
    defines={s:v for _,(s,v) in locator.tc.scan("QuestSystemDefine",[0,1])}
    assert [defines[f"SEQ_{i}"] for i in range(1,5)]==[1,2,3,4]
    assert not {"SEQ_0","EFFECT0","EFFECT1"}.intersection(set(params)|set(defines))
    links=rows("QuestEffectDefine",["Effect"],{Q})
    assert links=={(Q,0):dict(Effect=60),(Q,1):dict(Effect=61)}
    schema=read(SCHEMA/"QuestEffect.json")["fields"]
    fields=[r["name"] for r in schema]
    effects=rows("QuestEffect",fields,{60,61})
    assert fields[:3]==["UnknownStruct[0].Unknown1","UnknownStruct[0].Unknown_70","UnknownStruct[0].Unknown2"]
    for i in range(2):
        values=list(effects[60+i].values())
        assert values[:3]==[1,0,9+i] and not any(values[3:])
    script=(RAW/doc["source"]["raw"]).resolve()
    assert (RAW/"raw/luac").resolve() in script.parents
    raw=script.read_bytes()
    digest=sha256(raw).hexdigest()
    bindings,contracts,progress=locator.reference({Q})
    line,=[ln for ln,h,p in bindings[Q] if h==digest and Path(p).stem==tc["Id"]]
    progress_line,hint=progress[Q]
    assert hint["callback_source_hashes"]==[digest] and hint["official_server_progression_verified"] is False
    interactions=[s for s in hint["steps"] if s["sequence"]==4 and s["interaction"]=="Interact"]
    assert {c["actor_id"] for s in interactions for c in s["remaining_consumers"]
            if c["consumer"]=="actor_sequence_to_scene"}==set(NPC[:2])
    assert all(not s["native_server_mutation_commands"] for s in interactions)
    funcs={f.path:f for f in iter_protos(parse(raw))}
    fn=dict(locator.registered(raw))
    lines={}
    for name in ("IsAcceptEvent","IsAnnounce","GetTodoArgs","IsTodoChecked","_GetFreeWorkInfo",
                 "OnScene00017","OnScene00018","OnScene00020","OnScene00024","OnScene00035","OnScene00037"):
        f=fn[name]
        sig=(name,f.path,f.nparams,len(f.code),sha256(struct.pack(f"<{len(f.code)}I",*f.code)).hexdigest())
        lines[name]=contracts[digest][sig]
    branches(fn,doc)
    scene_info=scenes(fn,funcs,doc,params)
    locs=rows("Level",["Type","Object","Territory","Map"],set(LEVEL))
    names=rows("ENpcResident",["Singular"],set(NPC))
    bases=rows("ENpcBase",["ENpcData[0]"],set(NPC))
    actors=[]
    for i,npc in enumerate(NPC):
        slot=13+i
        lid=LEVEL[i]
        assert params[f"ACTOR{5+i}"]==npc
        assert bases[npc]["ENpcData[0]"]==Q
        assert locs[lid]==dict(Type=8,Object=npc,Territory=962,Map=693)
        obj,=[a for a in q["scriptActors"] if a["id"]==npc]
        assert obj["name"]==names[npc]["Singular"]
        assert [a["levelId"] for a in obj["placementCandidates"]]==[lid]
        listener,=[r for r in hint["raw_listeners"] if r["slot"]==slot]
        for field,rname in locator.LISTENER.items():
            assert tc[f"QuestListenerParams[{slot}].{field}"]==listener[rname]
        assert listener["visible"] is True and listener["condition"] is True and listener["announce"] is False
        assert (listener["listener_raw"],listener["actor_spawn_seq"],listener["actor_despawn_seq"])==(
            npc,4,3+i if i<2 else 255)
        if i<2:
            p=f"TodoParams[{3+i}]."
            assert (tc[p+"ToDoCompleteSeq"],tc[p+"ToDoQty"],tc[p+"ToDoLocation[0]"])==(4,1,lid)
            assert sample["targets"][i]==dict(enpcBaseId=npc,levelRow=lid,territoryId=962)
            assert sample["todos"][i]["index"]==3+i
        actors.append(dict(actor=i+5,npc=npc,name=obj["name"],level=lid,listener=slot,
            effect=f"EFFECT{EFFECT[i]}",argument=MODE[i],effectPC=(143,171,199,212,225,238,251,264,277)[i],
            todo=i+3 if i<2 else None,counter=GET[i] if i<2 else None,bit=i+1 if i<2 else None))
    return dict(id=Q,stage=4,scriptSHA256=digest,script=doc["source"]["gamePath"],
                r10=dict(binding=line,progress=progress_line,callbacks=lines),actors=actors,
                effectDefine=[links[(Q,i)]["Effect"] for i in range(2)],effectFields=effects,
                scenes=scene_info,live="OPEN")


def probe(mod):
    s=mod.Scope("sample","accept-1",7,Q,4,962)
    total=0
    for i,npc in enumerate(NPC):
        level=LEVEL[i]
        sym=f"EFFECT{EFFECT[i]}"
        mode=MODE[i]
        def lookup(reading):
            result=mod.preview(s,npc,level,reading,enabled=True)
            assert result is not None and result.visible is None and result.scene is None and result.credit is None
            return result
        good=mod.Observation(s,(sym,mode,True),(GET[i],0) if i<2 else None,(i+1,False) if i<2 else None,0)
        assert mod.preview(s,npc,level,good) is None
        assert mod.preview(s,npc,level,good,enabled=1) is None
        assert mod.preview(s,npc,level+1,good,enabled=True) is None
        for other in (replace(s,character="other"),replace(s,acceptance="accept-2"),replace(s,revision=6),
                      replace(s,quest=Q+1),replace(s,sequence=255),replace(s,territory=963)):
            assert mod.preview(other,npc,level,good,enabled=True) is None
        assert lookup(good).accept_event is True
        assert lookup(good).announce is (i<2)
        assert lookup(replace(good,effect=(sym,mode,False))).accept_event is False
        for wrong in (None,(sym,not mode,True),(sym,mode,1),(f"EFFECT{1-EFFECT[i]}",mode,True)):
            assert lookup(replace(good,effect=wrong)).accept_event is None
        if i>=2:
            assert lookup(good).todo is None and lookup(good).args is None
            continue
        for effect,bit,count in product((True,False),(True,False),range(16)):
            obs=mod.Observation(s,(sym,mode,effect),(GET[i],count),(i+1,bit),0)
            out=lookup(obs)
            expect=effect and count<1 and bit is False
            assert out.accept_event is expect and out.announce is expect
            assert out.args==(count,0) and out.checked is (count>=1) and out.todo==i+3
            unknown=lookup(replace(obs,seq_zero=None))
            assert unknown.args is None and unknown.checked is None and unknown.accept_event is expect
            first=lookup(replace(obs,seq_zero=4))
            assert first.args==(0,0) and first.checked is False
            total+=1
        for bad in (None,(GET[1-i],0),(GET[i],16),(GET[i],-1),(GET[i],False)):
            assert lookup(replace(good,counter=bad)).accept_event is None
        for bad in (None,(2-i,False),(i+1,0)):
            assert lookup(replace(good,bit=bad)).accept_event is None
        assert lookup(replace(good,counter=(GET[i],1),bit=None)).accept_event is False
    assert total==128 and set(mod.ACTORS)==set(NPC)
    return dict(targetCombinations=total,placements=len(NPC),defaultOff=True,dispatch=False)


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    report=source()
    path="tools/ew-effect-talk/effect_talk_69987.py"
    lines=(HERE/"effect.py").read_text(encoding="utf8").rstrip().splitlines()
    patch=HERE/"effect.patch"
    contents=[f"diff --git a/{path} b/{path}","new file mode 100644","--- /dev/null","+++ b/"+path,
              f"@@ -0,0 +1,{len(lines)} @@",*["+"+x for x in lines]]
    patch.write_bytes(("\n".join(contents)+"\n").encode())
    with TemporaryDirectory(dir=HERE) as td:
        tree=Path(td)
        import os
        env=os.environ|dict(GIT_CEILING_DIRECTORIES=str(HERE))
        for flags in (["--check"],[]):
            subprocess.run(["git","apply","--no-index","--whitespace=error",*flags,str(patch)],cwd=tree,env=env,check=True)
        sys.path.insert(0,str((tree/path).parent))
        import effect_talk_69987 as rule
        assert Path(rule.__file__).resolve()==(tree/path).resolve()
        report["preview"]=probe(rule)
    (HERE/"verified.json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print(report["preview"])


if __name__=="__main__":
    main()
