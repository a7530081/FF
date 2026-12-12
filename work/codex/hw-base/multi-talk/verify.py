"""Verify nineteen multi-stage routes against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="8facc53"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={
 67117:[[0,1,2],[7],[13],[19],[26]],67118:[[0,1],[7],[14],[19]],
 67127:[[0,1],[4],[7],[9]],67132:[[0,1],[7],[14],[16]],
 67133:[[0,1,2],[3],[5],[10,11],[16]],67134:[[0,1],[2],[8],[14]],
 67142:[[0,1],[5],[12],[16]],67160:[[0,1],[9],[17],[25]],67529:[[0,1],[3],[4],[6,7]],
 67187:[[0,1],[3],[5,6,7],[11]],67188:[[0,1],[3,4],[8],[12,13],[15]],
 67198:[[0,1],[9],[17],[19],[21],[35],[50]],
 67776:[[0,1,2],[7],[8],[25,26,27]],67778:[[0,1],[2],[4],[6]],
 67783:[[0,1],[2,3],[6,7],[8,9]],67886:[[0,1],[5],[7],[10,11],[16,17]],
 67889:[[0,1],[4,5],[6],[7]],67893:[[0,1],[3,4],[7,8],[12],[13]],
 67895:[[0,1],[5],[12],[22],[36,37]]
}
def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        prior=k["requirements"]["previous"]
        assert prior=={67133:[67125,67132],67529:[67174]}.get(n,[n-1]) and k["requirements"]["previousJoin"]=="all"
        assert t["ExpFactor"]==(400 if n<67776 else 20) and not k["enabled"] and not k["rewards"]["systemRewards"]
        fixed=[x["itemId"] for x in k["rewards"]["items"]]
        for i,x in enumerate(fixed):assert (t[f"Reward[{i}]"],t[f"ItemCountReward[{i}]"])==(x,1)
        opts=[dict(Id=a['itemId'],Count=a['count'],Hq=a['hq']) for a in k["rewards"]["optionalItems"]]
        assert not (fixed and opts)
        for i,item in enumerate(opts):
            assert list(item.values())==[t[f"{f}[{i}]"] for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
        def slots(actor,stage):
            return [i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        ev=ops["IsAcceptEvent"]
        stages=[]
        if n in (67133,67142):
            battle,scene,pc,sync=(105,10,25,52) if n==67133 else (108,5,75,53)
            qb=u.native("QuestBattle",{battle})[battle]
            assert (qb["Quest"],qb["LevelSync"],qb["TimeLimit"])==(n,sync,30)
            r=ops[f"OnScene{scene:05d}"]
            assert r[pc][3]=="YesNoQuestBattle" and tab[r[pc+1][3]]==battle
            extra[n]=dict(battle=battle,levelSync=sync,timeLimit=30)
        if n==67529:
            r=ops["getNpcTradeItemInfo"]
            assert tab[r[18][3]]==t["TargetEnd"] and tab[r[22][3]]==2001591 and r[23][2]==1
            assert ops["OnScene00006"][37][3]=="NpcTrade"
            assert ops["GetEventItems"][31][3]=="GetQuestUI8BH"
        if n==67198:
            r=ops["IsTodoChecked"]
            assert [r[i][3] for i in (23,34,45)]==["GetQuestUI8BL","GetQuestUI8AL","GetQuestUI8BH"]
            assert [a["enpcBaseId"] for a in k["steps"][2]["targetEnpc"]]==[1013167,1013161,1012251]
            assert [x["qty"] for x in k["steps"][2]["todos"]]==[1,1,1]
        contacts=[(s,a) for s in k["steps"] for a in s["targetEnpc"] if s["seq"]!=255 or a["enpcBaseId"]==t["TargetEnd"]]
        for (step,a),scenes in zip(contacts,routes[n],strict=True):
            stage=step["seq"]
            actor,level,z=a["enpcBaseId"],a["levelRow"],a["territoryId"]
            assert level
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
                    if method in ["QuestReward","QuestCompleted","QuestOffer","QuestAccepted","YesNo","YesNoQuestBattle","CancelEventScene","Menu"]:
                        calls.append([scene,i,method])
                    if method not in ("BindCharacter","CreateCharacter","PlayCutScene"):continue
                    key=tab[r[i+1][3]]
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
                    menu=3 if n==67127 else 2
                    assert r[pc+menu+2][0]=="CALL" and all("_A" in r[j][3] for j in range(pc+2,pc+menu+2))
            gate=any(x[2] in ("YesNo","YesNoQuestBattle") for x in calls)
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            has=any(v[3]==sym for v in ev)
            if menu:
                if n==67127:assert r[27]==("EQ",0,3,1) and r[39]==("EQ",0,3,2) and r[60][3]=="CancelEventScene"
                else:assert n==67776 and r[20]==("EQ",1,3,1) and r[21]==("JMP",0,30,0) and r[28][3]=="CancelEventScene"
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
    patch=walking.write_patch(HERE/"northerntalk.patch","NorthernTalkJourney",(HERE/"NorthernTalkJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    sys.path.insert(0,str(WORK/"systems/solo-round2"))
    from native import rows as item_rows
    missing={14396,14399,14400,20419}
    schema=dict(name="Name",canHq="CanBeHq",stack="StackSize",unique="IsUnique",untradable="IsUntradable",
                indisposable="IsIndisposable",ui="ItemUICategory",slotCat="EquipSlotCategory",cjc="ClassJobCategory",
                lvEquip="LevelEquip",ilvl="LevelItem")
    data=item_rows("Item",list(schema.values()),missing)
    assert set(data)==missing
    supplement=[dict(id=i,**{k:data[i][f] for k,f in schema.items()}) for i in sorted(data)]
    assert all(r["name"] and r["unique"] and r["untradable"] and r["stack"]==1 and not r["canHq"] and r["ilvl"]==240 for r in supplement)
    def setup(tree):
        doc=read(tree/"data/original-client/items/items.json")
        known={r["id"] for r in doc["rows"]}
        assert {p["Id"]:sorted(gap) for p in plans if (gap:=set(p["Fixed"]+[a["Id"] for a in p["Options"]])-known)}=={67776:sorted(missing)}
        doc["rows"].extend(supplement)
        (tree/"reward-catalog.json").write_text(json.dumps(doc),encoding="utf8")
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"northerntalk.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","battles")]==[56,2],result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,inventoryOnly=sorted(missing),plans=plans,placements=extra,
                open=["battle","trade","dispatch","counter-timing","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
