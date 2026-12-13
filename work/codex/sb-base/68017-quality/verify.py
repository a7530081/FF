"""Standalone replacement for 68017-pirate. Do not stack both route patches."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="3c9ff4b2"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={68017:[[0,1],[],[5],[9],[14],[21],[23],[26]]}
def encounters(n,t,k,ops,tab,u):
    ev=ops["IsAcceptEvent"]
    assert [ops["IsTodoChecked"][i][3] for i in (12,23,34,45,56)]==["GetQuestUI8AL","GetQuestUI8AH"]+["GetQuestUI8AL"]*3
    assert tab["ITEM0"]==2002093
    assert [ops["GetEventItems"][i][3] for i in (10,21)]==["SEQ_1","SEQ_2"]
    assert [ops["GetEventItems"][i][3] for i in (14,15,25,26)]==["ITEM0","GetQuestUI8BH","ITEM0","GetQuestUI8BL"]
    use=ops["IsEventItemUsable"]
    assert [use[i][3] for i in (9,12,15,28,31,37,40,53,56)]==["SEQ_2","EOBJECT1","ITEM0","ENEMY0","ITEM0","EOBJECT2","ITEM0","ENEMY1","ITEM0"]
    assert use[20][2]==1 and use[45][2]==2
    assert all(ops[f"OnScene{i:05d}"][17][3]=="Inventory" for i in (5,9))
    db=read(HAND/"event-layouts/verified.json")["rows"]
    area=u.native("Level",{6829469})[6829469]
    assert (area["Object"],area["Type"],area["EventId"],area["Territory"])==(5000000,49,n,613)
    assert tab["EVENTRANGE0"]==t["QuestListenerParams[9].ConditionValue"]==6829469
    groups={}
    for j,(stage,slots,pc,actor,level,i) in enumerate([(2,[2,3],38,2007912,6829452,51),(2,[5,6],64,2007913,6829453,77),(3,[9],99,5000000,6829469,112)]):
        if stage==2:
            row,=[v for v in db if v["quest"]==n and v["id"]==actor and v["stage"]==2]
            loc,=row["found"]
            assert loc["zone"]==613 and loc["instance"]==level and row["slots"]==slots
        flag=2 if j==1 else 1
        assert ev[pc+3][3]=="GetQuestBitFlag8" and ev[pc+5][2]==flag
        assert tab[ev[pc][3]]==(level if stage==3 else actor)
        enemy=tab[ev[i][3]]
        v=u.native("Level",{enemy})[enemy]
        assert (v["Type"],v["Territory"])==(9,613)
        assert [t[f"QuestListenerParams[{slots[-1]+1}].{a}"] for a in ("ActorSpawnSeq","ConditionType","Listener","ConditionValue")]==[stage,3,v["Object"],enemy]
        assert ev[i+3][2]==1 and ev[i+4][3]==("GetQuestUI8BH" if j==0 else "GetQuestUI8AL")
        groups[actor]=dict(actor=actor,instance=level,area=613,slots=slots,pc=pc,flag=flag,enemies=[[enemy,v["Object"],slots[-1]+1,ev[i+4][3],1,i]])
    return groups
def collect():
    short=b.module(HAND/"short-main")
    u=short.u

    extra={}
    lookup=read(HAND/"object-coverage/verified.json")["unresolved"]
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        prior=k["requirements"]["previous"]
        assert prior==[68215,68217,68489] and k["requirements"]["previousJoin"]=="all"
        assert t["ExpFactor"]==400 and not k["enabled"] and not k["rewards"]["systemRewards"]
        fixed=[x["itemId"] for x in k["rewards"]["items"]]
        assert fixed==[19822]
        if fixed:assert (t["Reward[0]"],t["ItemCountReward[0]"],t["Unknown0"])==(fixed[0],1,False)
        opts=[dict(Id=a['itemId'],Count=a['count'],Hq=a['hq']) for a in k["rewards"]["optionalItems"]]
        assert len(opts)==4
        for i,item in enumerate(opts):
            assert list(item.values())==[t[f"{f}[{i}]"] for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
        def slots(actor,stage):
            return [i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        ev=ops["IsAcceptEvent"]
        stages=[]
        objects={name:dict(id=value,slots=[(i,t[f"QuestListenerParams[{i}].ActorSpawnSeq"]) for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==value],
                   callbacks=[f for f,r in ops.items() if any(x[3]==name for x in r)])
                   for name,value in tab.items() if name.startswith("EOBJECT")}
        checks=[(name,i,tab[r[i+1][3]]) for name,r in ops.items() for i,x in enumerate(r) if x[3]=="IsQuestCompleted"]
        extra[n]=dict(objects=objects,completionChecks=checks)
        contacts=[(s,a) for s in k["steps"] for a in s["targetEnpc"]+s["targetEobj"]]
        assert not (k["steps"][3]["targetEnpc"] or k["steps"][3]["targetEobj"])
        contacts.insert(4,(k["steps"][3],dict(eobjId=5000000,levelRow=6829469,territoryId=613)))
        groups=extra[n]["groups"]=encounters(n,t,k,ops,tab,u)
        for (step,a),scenes in zip(contacts,routes[n],strict=True):
            stage=step["seq"]
            obj="eobjId" in a
            actor,level,z=a["eobjId" if obj else "enpcBaseId"],a["levelRow"],a["territoryId"]
            if actor in groups:
                g=groups[actor]
                assert g["actor"]==actor and slots(actor,stage)==g["slots"]
                level,z=g["instance"],g["area"]
            else:
                loc=u.native("Level",{level})[level]
                assert (loc["Object"],loc["Territory"],loc["Type"])==(actor,z,45 if obj else 8)
            indices=slots(actor,stage)
            assert len(indices)==(0 if stage==0 else 2 if stage==2 else 1),(n,actor,stage,indices)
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
            if stage==0:assert [x[2] for x in calls if x[2] not in ("Menu","CancelEventScene","YesNo")]==["QuestOffer","QuestAccepted"]
            if stage==255:assert [x[2] for x in calls][-2:]==["QuestReward","QuestCompleted"]
            menu=0
            for scene,pc,method in calls:
                if method=="Menu":
                    r=ops[f"OnScene{scene:05d}"]
                    width=next(x[2]-3 for x in r[pc:] if x[0]=="CALL")
                    end=next(j for j in range(pc+1,len(r)) if r[j][0]=="CALL")
                    if (n,scene) in ((69917,12),(70780,4)):
                        assert r[end][3]==0 and r[end+1][:3]==("CALL",r[pc][1],0)
                        keys=[v for x in r[:pc] for v in x[2:] if "_A3_" in str(v)]
                        assert len(set(keys))==len(keys)==(3 if n==69917 else 5)
                        extra[n]["dynamic"]=keys
                        width=len(keys)
                    else:
                        assert width in (2,3,4) and r[end][1]==r[pc][1]
                        keys=[str(x[2] if x[0]=="LOADK" else x[3]).split("_") for x in r[pc+1:end]]
                        assert sum(len(a)>3 and a[3].startswith("A") for a in keys)==width,(n,scene,keys)
                    assert not menu
                    menu=width
            gate=any(x[2] in ("YesNo","YesNoQuestBattle") for x in calls)
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            has=any(v[3]==sym for v in ev)
            stages.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=indices[0] if len(indices)==1 else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,Has=has,Menu=menu,Gate=gate,Calls=calls,
                Group=dict(Bit=g["flag"],Field=g["enemies"][0][3][-2:] if g["enemies"] else "AL",Limit=len(g["enemies"]) or 1,
                    Enemies=[dict(Level=e[0],Base=e[1],Slot=e[2]) for e in g["enemies"]]) if actor in groups else None))
        plans.append(dict(Id=n,Level=k["level"],Factor=t["ExpFactor"],Fixed=fixed,Prior=prior,Gil=t["GilReward"],Options=opts,Steps=stages,Line=line,Sha=digest))
    return plans,extra

import subprocess
def reviewed_catalog(tree):
    import shutil
    from hashlib import sha256
    stable=scope.full.stable
    temp=tree/"book"
    temp.mkdir()
    shutil.copyfile(stable.HERE/"stable.patch",tree/"stable.patch")
    stable.HERE=tree
    shared=stable.isolate(temp)
    full=shared.module("full",HAND/"full-named-catalog/verify.py")
    assert full.common is shared
    def compose(ref,name):
        full.BASE=ref
        dst=tree/name
        dst.mkdir()
        book,_,_,report=full.compose(dst)
        return shared.read(book/"catalog.json"),report["sha256"]
    old,original=compose("052d98a7","reviewed")
    assert original in {read(HAND/"multi-talk-audit/verified.json")["fullDigest"],"cb11a72a78e3f95847b7f8e4a7a8a060652ea86fe7dd6581dd216cd0be22dffc"}
    rows,current=compose(BASE,"whole")
    def playable(ref):
        return json.loads(subprocess.check_output(["git","show",ref+":data/original-client/quests/playable.json"],cwd=WORK))
    a,c=playable("052d98a7"),playable(BASE)
    extra=c["quests"][len(a["quests"]):]
    assert [x["questId"] for x in extra]==[66284,66086]
    assert dict(c,quests=c["quests"][:-2])==a
    replaced={x["questId"]:x for x in extra}
    assert len(rows["quests"])==5239 and rows["registered"] is False
    diff=[x["questId"] for x,y in zip(old["quests"],rows["quests"],strict=True) if x!=y]
    print("catalog diff",diff,original,current,flush=True)
    assert set(diff)==set(replaced)
    assert dict(old,quests=[replaced.get(x["questId"],x) for x in old["quests"]])==rows
    (tree/driver.BOOK).mkdir(exist_ok=True,parents=True)
    shared.write(tree/driver.BOOK/"complete.json",rows)
    (HERE/"catalog-check.json").write_text(json.dumps(dict(source="052d98a7",base=BASE,original=original,current=current,changed=diff,unchanged=5239-len(diff)),indent=1)+"\n",encoding="utf8")
scope.full.catalog=reviewed_catalog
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
    patch=walking.write_patch(HERE/"supply68017route.patch","Supply68017RouteJourney",(HERE/"Supply68017RouteJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[HAND/"fixed-quality-15/quality.patch",patch]
    def setup(tree):
        scope.BASE=scope.full.BASE=BASE
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"supply68017route.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes")]==[64,1],result

    record=dict(base=BASE,replaces="sb-base/68017-pirate",amountCases=[[1,1,1],[2,2,1],[5,5,3],[15,15,15]],live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["amount-acquired","use-consumption","snapshot-order","active-placement","event-item-use","range-trigger","enemy-group-assignment","death-attribution","object-use","movie-branches","dispatch","counter-timing","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
