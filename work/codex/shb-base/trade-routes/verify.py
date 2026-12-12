"""Verify selected multi-stage routes against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="0ec1949"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={69154:[[0,1],[3],[6,7,8],[14]],69307:[[0,1],[2],[3],[12],[22],[],[],[],[44,45],[53]],69310:[[0,1],[3,4],[5,6,7],[10]],69316:[[0,1],[5],[15,16],[23]]}
trades={69154:[2,2002565,1],69307:[6,2003000,3],69310:[2,2003003,1],69316:[2,2003004,1]}
def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    lookup=read(HAND/"object-coverage/verified.json")["unresolved"]
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        prior=k["requirements"]["previous"]
        assert prior==[68016 if n==68217 else n-1] and k["requirements"]["previousJoin"]=="all"
        assert t["ExpFactor"]==(20 if n in (68088,69307,69310,69316) else 400) and not k["enabled"] and not k["rewards"]["systemRewards"]
        fixed=[x["itemId"] for x in k["rewards"]["items"]]
        assert fixed=={70409:[43479],70476:[43517]}.get(n,[])
        if fixed:assert (t["Reward[0]"],t["ItemCountReward[0]"],t["Unknown0"])==(fixed[0],1,False)
        opts=[dict(Id=a['itemId'],Count=a['count'],Hq=a['hq']) for a in k["rewards"]["optionalItems"]]
        assert not (fixed and opts)
        for i,item in enumerate(opts):
            assert list(item.values())==[t[f"{f}[{i}]"] for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
        def slots(actor,stage):
            return [i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        ev=ops["IsAcceptEvent"]
        stages=[]
        objects={name:dict(id=value,slots=[(i,t[f"QuestListenerParams[{i}].ActorSpawnSeq"]) for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==value],
                   callbacks=[f for f,r in ops.items() if any(x[3]==name for x in r)])
                   for name,value in tab.items() if name.startswith("EOBJECT")}
        if n==69307:
            m=b.module(WORK/"sb-base/68005-intro")
            path=(m.ARCH/read(HAND/"objective-args/sources.json")[str(n)]["raw"]).resolve()
            assert (m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
            raw=path.read_bytes()
            assert m.sha256(raw).hexdigest()==digest
            init,=[f for f in u.iter_protos(u.parse(raw)) if f.path=="0.0"]
            defs={x[2]:x[3] for x in u.instructions(init) if x[0]=="SETTABLE" and (str(x[2]).startswith("QST_CHECK_") or x[2]=="REWARD_MOUNT_OPEN")}
            assert defs["REWARD_MOUNT_OPEN"]==17 and [defs[f"QST_CHECK_{j:02d}"] for j in range(1,7)]==[66031,66735,67245,66236,66237,66238]
            assert not defs.keys() & tab.keys()
            tab.update(defs)
            offer=ops["OnScene00000"]
            assert [offer[i][3] for i in (66,69,70,102,105,106,143)]==["CancelEventScene","IsReward","REWARD_MOUNT_OPEN","CancelEventScene","IsQuestCompleted","QST_CHECK_01","CancelEventScene"]
            assert offer[72]==("EQ",0,3,False) and offer[73][2]==105 and offer[108]==("EQ",0,3,False) and offer[109][2]==145
        checks=[(name,i,tab[r[i+1][3]]) for name,r in ops.items() for i,x in enumerate(r) if x[3]=="IsQuestCompleted"]
        extra[n]=dict(objects=objects,completionChecks=checks)
        if n==69307:extra[n]["offerConditions"]=defs
        if n in trades:
            seq,token,count=trades[n]
            r=ops["getNpcTradeItemInfo"]
            pc,=[i for i,v in enumerate(r) if v[3] in ("ITEM0","ITEM1")]
            assert r[pc-7][3]==f"SEQ_{seq}" and r[pc+1][0]=="LOADK"
            item=r[pc][3]
            assert tab[r[pc-4][3]]==k["steps"][seq]["targetEnpc"][0]["enpcBaseId"] and (tab[item],r[pc+1][2])==(token,count)
            inv=ops["GetEventItems"]
            fields=[(i,inv[i+1][3]) for i,x in enumerate(inv) if x[3]==item]
            assert fields[-1][1]=="GetQuestUI8BH"
            target=seq+sum(max(0,len(s["targetEobj"])-1) for s in k["steps"][:seq])
            assert any(v[3]=="NpcTrade" for scene in routes[n][target] for v in ops[f"OnScene{scene:05d}"])
            extra[n].update(trade=trades[n],tradePc=pc,fields=fields)
        contacts=[(s,a) for s in k["steps"] for a in s["targetEnpc"]+s["targetEobj"]]
        for (step,a),scenes in zip(contacts,routes[n],strict=True):
            stage=step["seq"]
            obj="eobjId" in a
            actor,level,z=a["eobjId" if obj else "enpcBaseId"],a["levelRow"],a["territoryId"]
            if obj:
                level,z={2008245:(6862016,622),2008246:(6862017,622),2008247:(6862019,622),2008248:(6862020,622),2011071:(8370621,819),2011072:(8370622,819),2011073:(8370623,819)}[actor]
                assert step["type"]=="interact-eobj" and step["todos"][0]["qty"]==len(step["targetEobj"])==count
                assert ops["IsTodoChecked"][12+11*step["todos"][0]["index"]][3]=="GetQuestUI8AL"
            if n==68041 and stage==2:
                assert actor==1020549
                level,z=6860161,622
            if stage==seq:
                assert step["type"]=="unresolved" and lookup[str(n)][0]["npcs"][str(actor)]==[[level,z]]
            assert level
            l=u.native("Level",{level})[level]
            assert (l["Object"],l["Territory"],l["Type"])==(actor,z,45 if obj or (n==69312 and stage==0) else 8)
            indices=slots(actor,stage)
            assert len(indices)==(0 if stage==0 else 1),(n,actor,stage,indices)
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
            if stage==0:assert [x[2] for x in calls if x[2] not in ("Menu","CancelEventScene")]==["QuestOffer","QuestAccepted"]
            if stage==255:assert [x[2] for x in calls][-2:]==["QuestReward","QuestCompleted"]
            menu=0
            for scene,pc,method in calls:
                if method=="Menu":
                    r=ops[f"OnScene{scene:05d}"]
                    width=next(x[2]-3 for x in r[pc:] if x[0]=="CALL")
                    end=next(j for j in range(pc+1,len(r)) if r[j][0]=="CALL")
                    assert width in (2,3,4) and r[end][1]==r[pc][1]
                    keys=[str(x[2] if x[0]=="LOADK" else x[3]).split("_") for x in r[pc+1:end]]
                    assert sum(len(a)>3 and a[3].startswith("A") for a in keys)==width,(n,scene,keys)
                    assert not menu
                    menu=width
            gate=any(x[2] in ("YesNo","YesNoQuestBattle") for x in calls)
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            has=any(v[3]==sym for v in ev)
            stages.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=indices[0] if indices else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,Has=has,Menu=menu,Gate=gate,Calls=calls))
        plans.append(dict(Id=n,Level=k["level"],Factor=t["ExpFactor"],Fixed=fixed,Prior=prior,Gil=t["GilReward"],Options=opts,Steps=stages,Line=line,Sha=digest))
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
    patch=walking.write_patch(HERE/"firstdelivery.patch","FirstDeliveryJourney",(HERE/"FirstDeliveryJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"firstdelivery.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes")]==[56,4],result

    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["trade-source","inventory-debit","trade","object-use","movie-branches","dispatch","counter-timing","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
