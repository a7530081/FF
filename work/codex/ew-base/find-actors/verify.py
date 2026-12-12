"""Verify two NPC search routes against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="273b735"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={69902:[[0,1],[4],[7],[8]],69958:[[0,1],[3],[6],[9,10]]}
def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    plans=[]
    layout=b.module(WORK/"sb-base/68060-intro")
    locations={1038744:(8912071,956,"QST_AktKma110"),1040003:(8960250,961,"QST_AktKme104"),1040009:(8960264,961,"QST_AktKme104")}
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        prior=k["requirements"]["previous"]
        assert prior==[n-1] and k["requirements"]["previousJoin"]=="all"
        assert t["ExpFactor"]==400 and not k["enabled"] and not k["rewards"]["systemRewards"]
        assert not k["rewards"]["items"] and not k["rewards"]["optionalItems"]
        assert t["GilReward"]==k["rewards"]["gil"]
        assert not any(name.startswith(("ITEM","ENEMY","EVENT","EOBJ")) for name in tab)
        import hashlib
        rawmod=b.module(WORK/"sb-base/68005-intro")
        raw=(rawmod.ARCH/read(HAND/"objective-args/sources.json")[str(n)]["raw"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==digest
        todo=rawmod.registered(raw)["IsTodoChecked"]
        def slots(actor,stage):
            return [i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        ev=ops["IsAcceptEvent"]
        stages=[]
        extra[n]=dict(noDispatchBranch=[],todoAL=[],meeting=None)
        contacts=[(s,a) for s in k["steps"] for a in s["targetEnpc"]]
        for (step,a),scenes in zip(contacts,routes[n],strict=True):
            stage=step["seq"]
            actor,level,z=a["enpcBaseId"],a["levelRow"],a["territoryId"]
            if actor in locations:
                assert not level
                level,z,layer=locations[actor]
                marker=t[f"TodoParams[{step['todos'][0]['index']}].ToDoLocation[0]"]
                pt=u.native("Level",{marker})[marker]
                assert pt["Type"]==51 and pt["Territory"]==z and marker!=level
                _,buf,_,_,layers=layout.area_layout(z)
                at,=[o["at"] for group in layers if group["name"]==layer for o in group.get("objects",[]) if o["id"]==level]
                assert struct.unpack_from("<II",buf,at)==(8,level) and struct.unpack_from("<I",buf,at+48)[0]==actor
                extra[n].setdefault("locations",[]).append(dict(level=level,actor=actor,layer=layer,at=at,marker=marker))
            assert level and not step["targetEobj"] and not step["kills"]
            if stage not in (0,255):
                pc=12+11*(stage-1)
                r=ops["IsTodoChecked"]
                assert r[pc][3]=="GetQuestUI8AL" and r[pc+3][0]=="LE" and r[pc+3][2]>=256
                assert todo.consts[r[pc+3][2]-256]==step["todos"][0]["qty"]==1
                extra[n]["todoAL"].append([stage,pc,pc+3,1])
                if step["type"]=="unresolved":
                    extra[n]["meeting"]=[actor,level,step["todos"][0]["index"]]
                else:assert step["type"]=="talk"
            l=u.native("Level",{level})[level]
            assert (l["Object"],l["Territory"],l["Type"])==(actor,z,8)
            indices=slots(actor,stage)
            assert len(indices)==(0 if stage==0 else 1)
            bound=[];made=[];movies=[];calls=[]
            for scene in scenes:
                r=ops[f"OnScene{scene:05d}"]
                for i,v in enumerate(r[:-1]):
                    if v[0]!="SELF":continue
                    method=v[3]
                    if isinstance(method,int) and r[i-1][0]=="LOADK" and r[i-1][1]==method:
                        method=r[i-1][2]
                    if method in ["QuestReward","QuestCompleted","QuestOffer","QuestAccepted","YesNo","YesNoQuestBattle","CancelEventScene","Menu"]:
                        calls.append([scene,i,method])
                    if method not in ("BindCharacter","CreateCharacter","PlayCutScene"):continue
                    symbol=r[i+1][3]
                    key=tab[symbol]
                    if method=="BindCharacter":
                        bnd=u.native("Level",{key})[key]
                        assert bnd["Type"]==8
                        matches=slots(bnd["Object"],stage)
                        assert len(matches)<=1
                        bound.append(dict(Npc=bnd["Object"],Level=key,Area=bnd["Territory"],Slot=matches[0] if matches else None))
                    elif method=="CreateCharacter":made.append(key)
                    else:movies.append(key)
            if stage==0:assert [x[2] for x in calls if x[2]!="Menu"]==["QuestOffer","QuestAccepted"]
            if stage==255:assert [x[2] for x in calls][-2:]==["QuestReward","QuestCompleted"]
            menu=0
            for scene,pc,method in calls:
                if method=="Menu":
                    r=ops[f"OnScene{scene:05d}"]
                    width=next(x[2]-3 for x in r[pc:] if x[0]=="CALL")
                    end=next(j for j in range(pc+1,len(r)) if r[j][0]=="CALL")
                    assert width in (2,3,4) and r[end][1]==r[pc][1]
                    assert sum("_A1_" in str(x[2] if x[0]=="LOADK" else x[3]) for x in r[pc+1:end])==width
                    assert not menu
                    menu=width
            gate=any(x[2] in ("YesNo","YesNoQuestBattle") for x in calls)
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            has=any(v[3]==sym for v in ev)
            if not has:extra[n]["noDispatchBranch"].append(stage)
            elif stage!=255:
                pc=next(i for i,v in enumerate(ev) if v[3]==sym)
                assert tab[ev[pc+3][3]]==actor and ev[pc+7][3]=="GetQuestUI8AL" and ev[pc+14][3]=="GetQuestBitFlag8"
                assert ev[pc+16][2]==1
            stages.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=indices[0] if indices else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,Has=has,Menu=menu,Gate=gate,Calls=calls))
        assert extra[n]["noDispatchBranch"]=={69902:[2],69958:[]}[n]
        assert [s["Stage"] for s in stages if s["Kind"]=="unresolved"]==[2]
        assert stages[2]["Movies"]==([2602,2603] if n==69902 else [2669])
        assert stages[-1]["Menu"]==(2 if n==69958 else 0)
        if n==69902:
            assert ops["OnScene00007"][13][3]=="ContinueEventBGMUntilWarp"
            assert stages[-1]["Actor"]["Area"]==962
        else:
            assert ops["OnScene00009"][53][3]=="Menu" and ops["OnScene00009"][74][3]==1
            assert ops["OnScene00010"][1094][3]=="QuestReward" and ops["OnScene00010"][1100][3]=="QuestCompleted"
        plans.append(dict(Id=n,Level=k["level"],Factor=t["ExpFactor"],Prior=prior,Gil=t["GilReward"],Steps=stages,Line=line,Sha=digest))
    assert len(plans)==2
    return plans,extra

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
    patch=walking.write_patch(HERE/"find-ew.patch","FindEWJourney",(HERE/"FindEWJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"find-ew.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes")]==[3,2] and result["crossStage"]==9,result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["scene-chain","active-placement","host-meeting-dispatch","work-sync","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
