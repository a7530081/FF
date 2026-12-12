"""Static 69212 TC evidence; all dispatch/order and inventory effects need the host."""
from pathlib import Path
import sys,json,math,struct
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="dab5bf1"

def collect():
    source=b.module(HAND/"short-main")
    u=source.u
    n,t,k,line,ref,o,tab,seqs,digest=next(source.sources([69212]))
    assert not k["enabled"] and k["requirements"]["previous"]==[69211] and k["requirements"]["previousJoin"]=="all"
    assert (k["level"],t["ExpFactor"],t["GilReward"])==(80,20,1407)
    assert not any(k["rewards"][f] for f in ("items","optionalItems","systemRewards"))
    assert [(s["seq"],s["type"]) for s in k["steps"]]==[(0,"accept"),(1,"talk"),(2,"talk"),(3,"unresolved"),(4,"unresolved"),(255,"report")]
    ev=o["IsAcceptEvent"]
    assert [ev[i][3] for i in [122,125,135,141,145,152,162,166,173]]==["EOBJECT0","GetQuestBitFlag8","ENEMY0","EOBJECT1","GetQuestUI8AL","GetQuestBitFlag8","EOBJECT2","GetQuestUI8BH","GetQuestBitFlag8"]
    assert [ev[i][2] for i in (127,154,175)]==[1,2,3] and all(ev[i][2]==1 for i in (144,165))
    assert not any(v[3]=="GetQuestUI8AL" for v in ev[122:141])
    assert o["IsTodoChecked"][34][3]==o["GetTodoArgs"][29][3]=="GetQuestUI8AH" and k["steps"][3]["todos"][0]["qty"]==3
    assert tab["ENEMY0"]==t["QuestListenerParams[10].ConditionValue"]==8136782
    assert t["QuestListenerParams[10].Listener"]==11458 and t["QuestListenerParams[10].ActorSpawnSeq"]==3
    enemy=u.native("Level",{8136782})[8136782]
    assert (enemy["Type"],enemy["Object"],enemy["Territory"])==(9,11458,815)
    assert [o["OnScene00014"][i][3] for i in (0,6)]==["IsBattleNpcOwner","IsBattleNpcTriggerOwner"]
    r=o["GetEventItems"]
    assert [r[i][3] for i in (20,24,25,31,35,36)]==["SEQ_3","ITEM0","GetQuestUI8CH","SEQ_4","ITEM0","GetQuestUI8BH"]
    trade=o["getNpcTradeItemInfo"]
    assert (trade[19][3],tab[trade[22][3]],tab[trade[26][3]],trade[27][2])==("SEQ_4",1031732,2002905,3)
    assert o["OnScene00024"][73][3]=="NpcTrade" and o["OnScene00024"][78]==("EQ",0,8,1)
    assert o["OnScene00001"][223][3]=="IsQuestCompleted" and tab[o["OnScene00001"][224][3]]==68784
    for scene,pc,num in ((1,228,3),(1,236,2),(4,18,2),(25,161,2),(33,553,3)):
        r=o[f"OnScene{scene:05d}"]
        assert r[pc][3]=="Menu" and r[pc+num+2]==("CALL",r[pc][1],num+3,2)
    assert [o[f"OnScene{s:05d}"][pc][3] for s,pc in [(0,3),(1,877),(33,1175),(33,1181)]]==["QuestOffer","QuestAccepted","QuestReward","QuestCompleted"]
    audit=b.module(WORK/"sb-base/68060-intro")
    _,buf,_,_,layers=audit.area_layout(815)
    sites=[]
    for i,obj in enumerate(k["steps"][3]["targetEobj"]):
        npc=2010809+i
        lv=8132214+i
        assert npc==obj["eobjId"]==tab[f"EOBJECT{i}"]
        at,=[v["at"] for l in layers if l["name"]=="QST_LucKmg104" for v in l.get("objects",[]) if v["id"]==lv]
        point=u.native("Level",{lv})[lv]
        assert (point["Object"],point["Type"],point["Territory"])==(npc,45,815)
        assert (audit.local.u32(buf,at),audit.local.u32(buf,at+48))==(45,npc)
        assert math.dist(struct.unpack_from("<3f",buf,at+12),[point[x] for x in "XYZ"])<.002
        sites.append([npc,lv,at])
    assert len(sites)==3
    def actor(npc,lv,stage):
        pt=u.native("Level",{lv})[lv]
        assert (pt["Type"],pt["Object"],pt["Territory"])==(45 if stage==3 else 8,npc,815)
        slots=[i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==npc and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        assert len(slots)<=1
        return dict(Npc=npc,Level=lv,Area=815,Slot=slots[0] if slots else None)
    steps=[]
    for step,scenes,menu in zip(k["steps"],[[0,1],[4],[6],[],[24,25,26],[33]],[3,2,0,0,2,3],strict=True):
        stage=step["seq"]
        bound=[];made=[];movies=[]
        for scene in scenes:
            r=o[f"OnScene{scene:05d}"]
            for pc,ins in enumerate(r):
                if ins[0]!="SELF" or ins[3] not in ("CreateCharacter","BindCharacter","PlayCutScene"):continue
                key=tab[r[pc+1][3]]
                if ins[3]=="BindCharacter":bound.append(actor(u.native("Level",{key})[key]["Object"],key,stage))
                elif ins[3]=="CreateCharacter":made.append(key)
                else:movies.append(key)
        if stage==4:assert movies==[2189]
        targets=[(x,y) for x,y,_ in sites] if stage==3 else [(a["enpcBaseId"],a["levelRow"]) for a in step["targetEnpc"]]
        for npc,lv in targets:
            target=actor(npc,lv,stage)
            assert (target["Slot"]==None)==(stage==0)
            steps.append(dict(Stage=stage,Actor=target,Scenes=scenes,Bound=bound,Made=made,Movies=movies,Menu=menu))
    assert [s["Actor"]["Slot"] for s in steps]==[None,2,4,9,11,12,18,25]
    return [dict(Id=n,Steps=steps,Line=line,Sha=digest)],{n:dict(sites=sites,enemy=[11458,8136782,10],trade=[1031732,2002905,3],branch=68784)}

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
    patch=walking.write_patch(HERE/"mineproofroute.patch","MineProofRouteJourney",(HERE/"MineProofRouteJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        scope.BASE=scope.full.BASE=BASE
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"mineproofroute.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int prior,int level,bool alternate").replace("log.Completed.Add(prior);","log.Completed.Add(prior); if(alternate)log.Completed.Add(68784);")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes")]==[6,1],result

    assert result["trades"]==6 and result["sites"]==18,result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["object-dispatch","enemy-trigger-and-ownership","counter-timing","item-acquisition","inventory-transfer","movie-order","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
