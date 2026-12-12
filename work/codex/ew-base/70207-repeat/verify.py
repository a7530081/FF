"""70207 only. Scene dispatch and both conversation receipts remain host obligations."""
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="5d3ce6a"

def collect():
    source=b.module(HAND/"short-main")
    native=b.module(WORK/"dt-base/70467-bindings")
    n,t,k,line,ref,o,tab,seqs,digest=next(source.sources([70207]))
    row,defs=native.parse_define((native.EXD/"QuestDefineClient.exh").read_bytes(),
        (native.EXD/"QuestDefineClient_0.exd").read_bytes(),n)
    assert defs["BIND_ACTOR09"]==(3,9723271) and not set(defs)&set(tab)
    tab={**tab,**{name:x[1] for name,x in defs.items()}}
    assert not k["enabled"] and k["requirements"]["previous"]==[70206] and k["requirements"]["previousJoin"]=="all"
    assert (k["level"],t["ExpFactor"],t["GilReward"])==(90,20,2772)
    assert not any(k["rewards"][f] for f in ("items","optionalItems","systemRewards"))
    assert [(s["seq"],s["type"]) for s in k["steps"]]==[(0,"accept"),(1,"talk"),(2,"talk"),(3,"talk"),(4,"unresolved"),(5,"talk"),(255,"report")]
    ev=o["IsAcceptEvent"]
    assert [ev[i][3] for i in (185,188,192,199)]==["SEQ_4","ACTOR17","GetQuestUI8AL","GetQuestBitFlag8"]
    assert ev[191][2]==ev[201][2]==1 and tab["ACTOR17"]==1045227
    assert o["IsTodoChecked"][45][3]==o["GetTodoArgs"][37][3]=="GetQuestUI8AL" and k["steps"][4]["todos"][0]["qty"]==1
    assert o["OnScene00019"][:3]==[("SELF",4,0,"BindCharacter"),("GETTABLE",6,0,"BIND_ACTOR09"),("CALL",4,3,2)]
    assert [o[f"OnScene{s:05d}"][pc][3] for s,pc in [(0,3),(1,84),(16,3),(26,1172),(26,1189)]]==["QuestOffer","QuestAccepted","ContinueEventBGMUntilWarp","QuestReward","QuestCompleted"]
    for scene,pc,prior in ((5,2,70118),(5,8,69609),(9,1,69609)):
        r=o[f"OnScene{scene:05d}"]
        assert r[pc][3]=="IsQuestCompleted" and tab[r[pc+1][3]]==prior
    ranges=[tab["POPRANGE0"],tab["POPRANGE1"]]
    assert ranges==[9723265,9723274]
    assert all((p["Type"],p["Object"],p["Territory"])==(40,0,958) for p in source.u.native("Level",set(ranges)).values())
    def actor(lv,stage):
        pt=source.u.native("Level",{lv})[lv]
        assert pt["Type"]==8 and pt["Territory"]==(963 if stage==0 else 958)
        npc=pt["Object"]
        slots=[i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==npc and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        assert len(slots)<=1
        return dict(Npc=npc,Level=lv,Area=pt["Territory"],Slot=slots[0] if slots else None)
    steps=[]
    for step,scenes in zip(k["steps"],[[0,1],[5],[9],[16],[19],[22],[26]],strict=True):
        stage=step["seq"]
        a,=step["targetEnpc"]
        target=actor(a["levelRow"],stage)
        assert (target["Npc"],target["Area"])==(a["enpcBaseId"],a["territoryId"])
        bound=[];made=[];movies=[];hidden=[]
        for scene in scenes:
            r=o[f"OnScene{scene:05d}"]
            for pc,ins in enumerate(r):
                if ins[0]!="SELF" or ins[3] not in ("BindCharacter","CreateCharacter","InvisibleStandCharacter","PlayCutScene"):continue
                key=tab[r[pc+1][3]]
                if ins[3]=="BindCharacter":bound.append(actor(key,stage))
                elif ins[3]=="CreateCharacter":made.append(key)
                elif ins[3]=="InvisibleStandCharacter":hidden.append(key)
                else:movies.append(key)
        steps.append(dict(Stage=stage,Actor=target,Scenes=scenes,Bound=bound,Made=made,Movies=movies,Hidden=hidden))
    assert [s["Actor"]["Slot"] for s in steps]==[None,3,7,14,17,20,24]
    assert [s["Movies"] for s in steps]==[[],[2969],[3044],[2970],[],[],[]]
    assert steps[3]["Actor"]==dict(Npc=1044241,Level=9553107,Area=958,Slot=14)
    assert steps[4]["Actor"]==dict(Npc=1045227,Level=9723266,Area=958,Slot=17)
    assert steps[4]["Bound"]==[dict(Npc=1045247,Level=9723271,Area=958,Slot=18)]
    assert steps[-1]["Hidden"]==[1042808,1042809,1042733,1042734,1042735]
    return [dict(Id=n,Steps=steps,Line=line,Sha=digest)],{n:dict(row=row,definitions=defs,ranges=ranges,flags=[70118,69609])}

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
    patch=walking.write_patch(HERE/"repeat70207.patch","Repeat70207Journey",(HERE/"Repeat70207Journey.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        scope.BASE=scope.full.BASE=BASE
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"repeat70207.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int prior,int level,int flags").replace("log.Completed.Add(prior);","log.Completed.Add(prior); if((flags&1)!=0)log.Completed.Add(70118);if((flags&2)!=0)log.Completed.Add(69609);")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes")]==[4,1],result

    assert result["repeats"]==4 and result["receiptRejects"]>=40,result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["scene-dispatch","host-dialogue-receipts","receipt-retention","warp-landing","poprange-role","movie-arguments","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
