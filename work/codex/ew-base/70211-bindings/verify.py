"""70211 only. Reuse the static placement audit, replacing unresolved symbols with native subrows."""
from pathlib import Path
import sys,shutil,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="a5c5cda"

def collect():
    old,places=b.module(HERE.parent/"two-objects").collect()
    plan,=[p for p in old if p["Id"]==70211]
    native=b.module(WORK/"dt-base/70467-bindings")
    row,defs=native.parse_define((native.EXD/"QuestDefineClient.exh").read_bytes(),
        (native.EXD/"QuestDefineClient_0.exd").read_bytes(),70211)
    source=b.module(HAND/"short-main")
    _,t,q,_,_,ops,tab,_,digest=next(source.sources([70211]))
    assert not q["enabled"] and plan["Sha"]==digest and plan["Gil"]==1346
    assert [s["Stage"] for s in plan["Steps"]]==[0,1,2,3,4,5,255]
    assert [s["Actor"]["Area"] for s in plan["Steps"]]==[1119]*6+[958]
    assert [s["Actor"]["Npc"] for s in plan["Steps"]]==[1044271,1044274,2013232,2013233,2013234,2013235,1044284]
    assert [s["Actor"]["Level"] for s in plan["Steps"]]==[9563514,9563578,9563586,9563609,9563993,9563995,9553515]
    assert plan["Steps"][5]["Movies"]==[2979] and ops["OnScene00045"][3][3]=="ContinueEventBGMUntilWarp"
    assert plan["Steps"][-1]["Calls"]==[[48,626,"QuestReward"],[48,643,"QuestCompleted"]]
    assert ops["OnScene00048"][630:632]==[("TEST",9,0,0),("JMP",0,656,0)]
    # Other containers can be targeted. No evidence that they grant the objective.
    assert [tab[ops["IsAcceptEvent"][i][3]] for i in (116,137,143,149)]==[2013232,2013236,2013237,2013238]
    expected={"LOC_ACTOR_01":1042980,"BIND_ACTOR13":9563975,"BIND_ACTOR12":9553520}
    assert not set(expected)&set(tab) and {x:defs[x][1] for x in expected}==expected
    bindings=[]
    for step in plan["Steps"]:
        missing=step.pop("Missing")
        if not missing:continue
        bound,made=[],[]
        for scene in step["Scenes"]:
            op=ops[f"OnScene{scene:05d}"]
            for pc,ins in enumerate(op):
                if ins[0]!="SELF" or ins[3] not in ("BindCharacter","CreateCharacter"):continue
                arg=op[pc+1]
                assert arg[:3]==("GETTABLE",ins[1]+2,0)
                token=arg[3]
                if token in expected:
                    missing.remove(f"{scene}/{pc}/{ins[3]}/{token}")
                    sid,value=defs[token]
                    bindings.append([scene,pc,token,sid,value])
                else:value=tab[token]
                if ins[3]=="CreateCharacter":
                    assert value==1042980
                    made.append(value)
                else:
                    loc=source.u.native("Level",{value})[value]
                    assert loc["Type"]==8 and loc["Territory"]==step["Actor"]["Area"]
                    npc=loc["Object"]
                    slot,=[i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==npc
                        and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==step["Stage"]]
                    if token in expected:
                        assert (npc,slot)==((1044282,24) if scene==27 else (1044289,41))
                    bound.append(dict(Npc=npc,Level=value,Area=loc["Territory"],Slot=slot))
        assert not missing
        step.update(Bound=bound,Made=made)
    assert [x[:2] for x in bindings]==[[6,0],[27,0],[48,0],[48,31]]
    return [plan],{70211:dict(containers=places[70211],bindings=bindings,row=row)}

def run():
    scope.BASE=scope.full.BASE=BASE
    plans,extra=collect()
    def emit(v):
        if isinstance(v,dict):return "new("+",".join(emit(val) for key,val in v.items() if key not in ("Calls","Line","Sha"))+")"
        if isinstance(v,list):return "["+",".join(map(emit,v))+"]"
        return json.dumps(v)
    rows=",\n        ".join(str(p["Id"])+"=>"+emit(p) for p in plans)+","
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"lunarproof.patch","LunarProofJourney",(HERE/"LunarProofJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==[s["Stage"] for s in p["Steps"]]
        (tree/"lunarproof.json").write_text(json.dumps(plans),encoding="utf8")
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","menus","gates")]==[4,0,0],result
    assert result["arrivalDenied"]==32 and result["bindingDenied"]==16,result
    record=dict(base=BASE,replaces="two-objects/70211",live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["dispatch","arrival-host-proof","container-success","counter-timing","item-consumption","receipt-retention","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
