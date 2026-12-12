"""Verify 69544 conditional encounter, event trade and settlement against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="b0fb1bd"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={69544:[[0,1],[3,4],[6,7],[10,11],[20],[22,23,24,25]]}
def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        prior=k["requirements"]["previous"]
        assert prior==[n-1] and k["requirements"]["previousJoin"]=="all"
        assert t["ExpFactor"]==20 and not k["enabled"] and not k["rewards"]["systemRewards"]
        fixed=[x["itemId"] for x in k["rewards"]["items"]]
        assert not fixed and t["GilReward"]==0
        opts=[dict(Id=a['itemId'],Count=a['count'],Hq=a['hq']) for a in k["rewards"]["optionalItems"]]
        assert [list(x.values()) for x in opts]==[[29497,3,True],[29504,3,True],[29506,3,True],[5825,2,False]]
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
        import hashlib
        m=b.module(WORK/"sb-base/68005-intro")
        raw=(m.ARCH/read(HAND/"objective-args/sources.json")[str(n)]["raw"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==digest
        cmp=ops["IsTodoChecked"][37]
        assert ops["IsTodoChecked"][34][3]=="GetQuestUI8AL" and cmp[0]=="LE" and cmp[2]>=256
        assert m.registered(raw)["IsTodoChecked"].consts[cmp[2]-256]==k["steps"][3]["todos"][0]["qty"]==3
        assert ev[104][3]=="EOBJECT0" and ev[107][3]=="GetQuestBitFlag8" and ev[109][2]==1
        assert (tab["EOBJECT0"],tab["EOBJECT1"],tab["EOBJECT2"])==(2011330,2011329,2011331)
        for i in range(3):
            pc=117+i*13
            assert ev[pc][3]==f"ENEMY{i}" and tab[ev[pc][3]]==8537813+i
            assert ev[pc+3][2]==3 and ev[pc+4][3]=="GetQuestUI8AL" and ev[pc+7][0]=="LT"
            assert [t[f"QuestListenerParams[{7+i}].{key}"] for key in ("ActorSpawnSeq","ConditionType","Listener","ConditionValue")]==[3,3,12661,8537813+i]
            loc=u.native("Level",{8537813+i})[8537813+i]
            assert (loc["Type"],loc["Object"],loc["Territory"])==(9,12661,402)
        for i in (11,13,15,17):
            r=ops[f"OnScene{i:05d}"]
            assert [r[p][3] for p in (0,6,14)]==["IsBattleNpcOwner","IsBattleNpcTriggerOwner","LogMessage"]
        r=ops["GetEventItems"]
        assert [r[i][3]for i in (25,29,30,36,40,41)]==["SEQ_4","ITEM0","GetQuestUI8BH","SEQ_FINISH","ITEM0","GetQuestUI8BH"]
        r=ops["getNpcTradeItemInfo"]
        assert [r[i][3]for i in (23,26,30)]==["SEQ_FINISH","ACTOR4","ITEM0"] and r[31][2]==1 and tab["ITEM0"]==2003056
        r=ops["OnScene00022"]
        assert r[52][3]=="NpcTrade" and r[53][3]=="NPC_TRADE_INVENTORY_MODE_EVENT" and r[57]==("EQ",0,7,1)
        assert [ops["OnScene00025"][i][3]for i in (4,24,30,36)]==["PlayCutScene","QuestReward","QuestCompleted","CancelNpcTrade"]
        extra[n].update(enemyLevels=[8537813,8537814,8537815],slots=[7,8,9],alThreshold=3,eventItem=2003056)
        for step,scenes in zip(k["steps"],routes[n],strict=True):
            stage=step["seq"]
            if stage in (3,4):
                a,=step["targetEobj"]
                actor=a["eobjId"]
                assert actor==(2011330 if stage==3 else 2011331)
                level,z=(8537810,402) if stage==3 else (a["levelRow"],a["territoryId"])
            else:
                a,=step["targetEnpc"]
                actor,level,z=a["enpcBaseId"],a["levelRow"],a["territoryId"]
            l=u.native("Level",{level})[level]
            assert (l["Object"],l["Territory"],l["Type"])==(actor,402,45 if stage in (3,4) else 8) and z==402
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
                    assert sum("_A" in str(x[2] if x[0]=="LOADK" else x[3]) for x in r[pc+1:end])==width
                    assert not menu
                    menu=width
            gate=any(x[2] in ("YesNo","YesNoQuestBattle") for x in calls)
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            has=any(v[3]==sym for v in ev)
            stages.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=indices[0] if indices else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,Has=has,Menu=menu,Gate=gate,Calls=calls))
        plans.append(dict(Id=n,Level=k["level"],Factor=t["ExpFactor"],Fixed=fixed,Prior=prior,Gil=t["GilReward"],Options=opts,Steps=stages,Line=line,Sha=digest))
    assert [(s["Stage"],s["Actor"]["Slot"],s["Menu"],s["Has"]) for s in stages]==[(0,None,0,True),(1,1,0,True),(2,3,0,True),(3,6,0,True),(4,11,3,True),(255,13,0,True)]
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
    patch=walking.write_patch(HERE/"storm69544.patch","Storm69544Journey",(HERE/"Storm69544Journey.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"storm69544.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes")]==[72,1],result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["battle-spawn","active-placement","host-kill-sync","event-debit","rollback","movie-branches","dispatch","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
