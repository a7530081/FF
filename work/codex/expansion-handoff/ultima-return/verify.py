"""Verify stage-seven source conditions directly from archived TC quest bytecode and tables."""
from pathlib import Path
import gzip
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
CODEX = HERE.parents[1]
ROOT = CODEX.parents[1]
sys.path[:0] = [str(ROOT / "tools/story"), str(CODEX / "arr-base/quest-battle-coverage")]
from luab_decode import parse, iter_protos, decode_ins
from audit import native, params

read = lambda p: json.loads(p.read_bytes())


def instructions(fn):
    # Normalize RK/constant references, retaining explicit jump destinations.
    result = []
    for pc, word in enumerate(fn.code):
        op, a, b, c = decode_ins(word)
        if op in ("GETTABLE", "SETTABLE", "SELF", "EQ"):
            b = fn.consts[b-256] if b >= 256 else b
            c = fn.consts[c-256] if c >= 256 else c
        if op == "LOADK":
            b = fn.consts[b]
        if op == "JMP":
            b = pc + 1 + b
        result.append((op,a,b,c))
    return result


def branch_for(base, start, truth, exit_pc, final):
    # On mismatch try the next label, or return false at the end of the chain.
    end = start + 5 if final else start + 6
    block = [("GETTABLE",7,0,base), ("EQ",0,3,7), ("JMP",0,end,0),
             ("LOADBOOL",7,int(truth),0), ("RETURN",7,2,0)]
    if not final:
        block.append(("JMP",0,exit_pc,0))
    return block


def main():
    quest = native("Quest",{70058})[70058]
    constants = params(quest,"QuestParams",50,"ScriptArg")
    labels = ["ACTOR2","ACTOR3","EOBJECT0","EOBJECT1","ACTOR5"]
    assert [constants[k] for k in labels] == [1006669,1006670,2002544,2012580,1039201]
    assert (constants["TERRITORYTYPE2"], constants["ACTOR6"], quest["TargetEnd"]) == (212,1006692,1006692)
    for sheet, ids, expected in (("EventSystemDefine",{428,476},[("BASE_ID_TERRITORY_TYPE",5020000),("OBJ_KIND_PC",1)]),
                                 ("QuestSystemDefine",{7,24},[("SEQ_7",7),("SEQ_FINISH",255)])):
        d = native(sheet,ids)
        assert [(d[k]["Column0"],d[k]["Column1"]) for k in sorted(ids)] == expected
    scene = read(ROOT / "data/story/scenes/70058.json")
    raw = (ROOT.parent / "nj4h96" / scene["source"]["raw"]).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    fs = {f.path:f for f in iter_protos(parse(raw))}
    def attached(parent, name):
        ops = instructions(parent)
        hits = [a[2] for a,b in zip(ops,ops[1:]) if a[0]=="CLOSURE" and b[0]=="SETTABLE" and b[2]==name and b[3]==a[1]]
        child, = hits
        return fs[f"{parent.path}.{child}"]
    event = attached(fs["0.1"],"IsAcceptEvent")
    announce = attached(fs["0.1"],"IsAnnounce")
    accept = instructions(event)
    hint = instructions(announce)
    first = [("SELF",5,0,"GetQuestId"),("CALL",5,2,2),("SELF",6,1,"GetQuestSequence"),("MOVE",8,5,0),("CALL",6,3,2)]
    assert accept[:5] == hint[:5] == first and event.nparams == announce.nparams == 5
    assert accept[263:290] == [
        ("GETTABLE",7,0,"SEQ_7"),("EQ",0,6,7),("JMP",0,319,0),
        ("GETTABLE",7,0,"BASE_ID_TERRITORY_TYPE"),("EQ",0,3,7),("JMP",0,290,0),
        ("GETTABLE",7,0,"OBJ_KIND_PC"),("EQ",0,2,7),("JMP",0,287,0),
        ("SELF",7,0,"GetCurrentTerritoryType"),("CALL",7,2,2),("GETTABLE",8,0,"TERRITORYTYPE2"),
        ("EQ",0,7,8),("JMP",0,319,0),("SELF",8,1,"GetQuestBitFlag8"),("MOVE",10,5,0),
        ("LOADK",11,1,0),("CALL",8,4,2),("EQ",1,8,False),("JMP",0,284,0),
        ("LOADBOOL",8,0,1),("LOADBOOL",8,1,0),("RETURN",8,2,0),("JMP",0,319,0),
        ("LOADBOOL",7,1,0),("RETURN",7,2,0),("JMP",0,319,0)]
    assert hint[227:230] == [("GETTABLE",7,0,"SEQ_7"),("EQ",0,6,7),("JMP",0,265,0)]
    for i, name in enumerate(labels):
        start = 290 + 6*i
        block = branch_for(name,start,True,319,i==4)
        assert accept[start:start+len(block)] == block
    for i, name in enumerate(["BASE_ID_TERRITORY_TYPE",*labels]):
        start = 230 + 6*i
        block = branch_for(name,start,name in ("BASE_ID_TERRITORY_TYPE","EOBJECT1"),265,i==5)
        assert hint[start:start+len(block)] == block
    default = [("LOADBOOL",7,0,0),("RETURN",7,2,0),("RETURN",0,1,0)]
    assert accept[319:] == hint[265:] == default
    ending = instructions(attached(fs["0.0"], "OnScene00036"))
    assert ending[255:263] == [("SELF",4,0,"QuestReward"),("MOVE",6,2,0),("MOVE",7,1,0),("CALL",4,4,3),
                              ("TEST",4,0,0),("JMP",0,309,0),("SELF",6,0,"QuestCompleted"),("CALL",6,2,1)]
    assert ending[283:286] == [("SELF",6,0,"ScreenImage"),("GETTABLE",8,0,"SCREEN_IMAGE_FLYING"),("CALL",6,3,1)]
    assert ending[335:338] == [("MOVE",6,4,0),("MOVE",7,5,0),("RETURN",6,3,0)]
    expected = [5020000,*(constants[k] for k in labels),1006692]
    listeners = []
    for slot in range(29,36):
        key = f"QuestListenerParams[{slot}]."
        row = {k:quest[key+k] for k in ("Listener","ActorSpawnSeq","ActorDespawnSeq","ConditionOperator","QuestUInt8A")}
        assert (row["Listener"],row["ActorSpawnSeq"]) == (expected[slot-29],7 if slot<35 else 255)
        listeners.append(dict(slot=slot,**row))
    location_ids = [quest[f"TodoParams[{index}].ToDoLocation[0]"] for index in (6,7)]
    assert location_ids == [10107838,4259227] and [quest[f"TodoParams[{i}].ToDoCompleteSeq"] for i in (6,7)] == [7,255]
    levels = native("Level",set(location_ids),{"Territory","Type","Object","X","Y","Z","Radius"})
    assert [(levels[i]["Territory"],levels[i]["Type"],levels[i]["Object"]) for i in location_ids] == [(212,51,0),(212,8,1006692)]
    archive = ROOT.parent / "FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/modules/quest_execution/data/quest_progress_execution.jsonl.gz"
    with gzip.open(archive,"rt",encoding="utf8") as file:
        line, ref = next((i,r) for i,t in enumerate(file,1) if (r:=json.loads(t))["quest_id"]==70058)
    assert ref["callback_source_hashes"] == [digest] and ref["official_server_progression_verified"] is False
    for x in listeners:
        r = ref["raw_listeners"][x["slot"]]
        assert (r["slot"],r["listener_raw"],r["actor_spawn_seq"],r["actor_despawn_seq"]) == (x["slot"],x["Listener"],x["ActorSpawnSeq"],x["ActorDespawnSeq"])
    for i, locus in zip((6,7),location_ids):
        assert json.loads(ref["raw_todos"][i]["world_location_slots_json"]) == [[0,str(locus)]]
    script = (HERE / "rule.py").read_text(encoding="utf8").splitlines()
    path = "tools/quest-return-observation/ultima_return.py"
    patch = HERE / "return-observation.patch"
    patch.write_text("\n".join([f"diff --git a/{path} b/{path}","new file mode 100644","--- /dev/null","+++ b/"+path,
                                f"@@ -0,0 +1,{len(script)} @@",*["+"+s for s in script]])+"\n",encoding="utf8",newline="\n")
    cases = 0
    with TemporaryDirectory(dir=HERE) as temp:
        subprocess.run(["git","apply","--no-index",str(patch)],cwd=temp,env=os.environ|{"GIT_CEILING_DIRECTORIES":str(HERE)},check=True)
        spec = importlib.util.spec_from_file_location("stage_seven_probe",Path(temp)/path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        for base in [*expected,1]:
            for territory in (1052,1053,212,None):
                for flag in (True,False,None):
                    for kind in (1,5,None):
                        view = module.stage_seven(70058,7,base,kind=kind,territory=territory,flag1=flag,enabled=True)
                        if base == 5020000:
                            ok = None if kind is None else True if kind == 5 else None if territory is None else False if territory != 212 else None if flag is None else not flag
                        else:
                            ok = base in expected[1:-1]
                        assert view.accept is ok and view.announce is (base in (5020000,2012580))
                        cases += 1
            assert module.stage_seven(70058,7,base) is None
            for seq in (0,6,255):
                assert module.stage_seven(70058,seq,base,enabled=True) is None
        assert module.stage_seven(66060,7,5020000,enabled=True) is None
        assert module.stage_seven(70058,7,True,enabled=True) is None
    result = dict(quest=70058,source=scene["source"]["raw"],sha256=digest,accept=dict(function=event.path,pc=[263,320]),
                  announce=dict(function=announce.path,pc=[227,266]),listeners=listeners,levels=levels,
                  itemScene=dict(scene=36,questReward=255,questCompleted=261,flyingImage=284),
                  r10Line=line,r10ServerProgress=ref["official_server_progression_verified"],callbackCases=cases)
    (HERE/"verified.json").write_text(json.dumps(result,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(f"{cases} actor, territory and flag combinations; R10 line {line}; native return area 212")


if __name__ == "__main__":
    main()
