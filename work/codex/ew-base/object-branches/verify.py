"""Verify five multi-stage routes against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="8afc931"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={
 69926:[[0,1],[4],[],[],[],[],[18],[23],[23],[23],[23],[32,33,34]],
 69928:[[0,1],[3],[4],[5],[6,7],[9]],
 69971:[[0,2]]+[[scene] for scene in (6,16,26,36) for _ in range(3)]+[[45]],
 69986:[[0,1],[3],[15],[26],[28,30,31],[34]],
 69996:[[0,1],[4],[8,9],[13],[18],[22],[25]]
}
trades={69926:(2003228,1)}
def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    lookup=read(HAND/"multi-coverage/verified.json")["objects"]
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        prior=k["requirements"]["previous"]
        assert prior==[n-1] and k["requirements"]["previousJoin"]=="all"
        assert t["ExpFactor"]==(400 if n<69996 else 20) and not k["enabled"] and not k["rewards"]["systemRewards"]
        fixed=[x["itemId"] for x in k["rewards"]["items"]]
        assert fixed=={69926:[35679]}.get(n,[])
        if fixed:assert (t['Reward[0]'],t['ItemCountReward[0]'],t['Unknown0'])==(fixed[0],1,False)
        opts=[dict(Id=a['itemId'],Count=a['count'],Hq=a['hq']) for a in k["rewards"]["optionalItems"]]
        assert not opts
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
        if n in trades:
            r=ops["getNpcTradeItemInfo"]
            pc,=[i for i,v in enumerate(r) if v[3] in ("ITEM0","ITEM1")]
            item=r[pc][3]
            assert tab[r[pc-4][3]]==t["TargetEnd"] and (tab[item],r[pc+1][2])==trades[n]
            inv=ops["GetEventItems"]
            fields=[(i,inv[i+1][3]) for i,x in enumerate(inv) if x[3]==item]
            assert fields[-1][1]=="GetQuestUI8BH"
            assert any(x[3]=="NpcTrade" for x in ops[f"OnScene{routes[n][-1][0]:05d}"])
            extra[n].update(trade=trades[n],tradePc=pc,fields=fields)
        contacts=[(s,a) for s in k["steps"] for a in s["targetEnpc"]+s["targetEobj"]]
        if n==69996:
            assert contacts[-1][1]['eobjId']==2012796 and tab['ACTOR10']==t['TargetEnd']==1041157 and ev[242][3]=='EOBJECT2'
            contacts.pop()
            extra[n]['alternate']=lookup[str(n)][-1]
            sys.path.insert(0,str(WORK/"systems/solo-round2"))
            from native import rows as native_rows
            levels=native_rows("Level",["Object","Territory","Type"])
            assert levels[8979212]["Type"]==51 and levels[9064391]["Object"]==2012796
            assert [i for i,v in levels.items() if v["Object"]==1041157]==[8961175]
        if n==69986:
            m=b.module(WORK/"sb-base/68005-intro")
            src=read(HAND/"objective-args/sources.json")[str(n)]
            path=(m.ARCH/src["raw"]).resolve()
            assert (m.ARCH/"raw/luac").resolve() in path.parents
            raw=path.read_bytes()
            assert m.sha256(raw).hexdigest()==src["sha256"]
            proto,=[f for f in u.iter_protos(u.parse(raw)) if f.path=="0.2"]
            defs={x[2]:x[3] for x in u.instructions(proto) if x[0]=="SETTABLE" and str(x[2]).startswith("PLANDEF_")}
            assert [defs[f"PLANDEF_BIND_ACTOR{i}"] for i in range(1,11)]==[8958957,*range(8958960,8958969)]
            assert not defs.keys() & tab.keys()
            extra[n]['plan']=defs
            tab.update(defs)
        if n==69928:
            assert [tab["ACTOR1"],tab["ACTOR2"]]==[1038790,1038791]
            assert [ev[i][3] for i in (38,42,59,63)]==["ACTOR1","GetQuestUI8BH","ACTOR2","GetQuestUI8AL"]
            assert [ops["IsTodoChecked"][i][3] for i in (12,23)]==["GetQuestUI8BH","GetQuestUI8AL"]
        for (step,a),scenes in zip(contacts,routes[n],strict=True):
            stage=step["seq"]
            obj="eobjId" in a
            actor,level,z=a["eobjId" if obj else "enpcBaseId"],a["levelRow"],a["territoryId"]
            if n==69996 and stage==255:level,z=8961175,960
            if obj:
                assert step["type"]=="interact-eobj" and [x["qty"] for x in step["todos"]]==[4 if n==69926 and stage==2 else 1]
                if n in (69926,69971):
                    pc,=[i for i,v in enumerate(ev) if v[0]=="GETTABLE" and tab.get(v[3])==actor]
                    assert ev[pc+3][2]==step["todos"][0]["qty"] and ev[pc+4][3]=="GetQuestUI8AL"
                    extra[n].setdefault("limits",[]).append([actor,pc,ev[pc+3][2],ev[pc+13][2]])
                todo=step["todos"][0]
                reader=ops["IsTodoChecked"][12+11*todo["index"]][3]
                assert reader=="GetQuestUI8AL"
                extra[n].setdefault("counter",{})[stage]=reader
                place,=[p for p in lookup[str(n)] if p["id"]==actor and p["seq"]==stage]
                (level,z,typ),=place["matches"]
                assert typ==45 and slots(actor,stage)==place["slots"]
                extra[n].setdefault("placements",[]).append(place)
            assert level,(n,stage,actor)
            l=u.native("Level",{level})[level]
            assert (l["Object"],l["Territory"],l["Type"])==(actor,z,45 if obj else 8)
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
            if stage==0:assert [x[2] for x in calls if x[2]!="Menu"]==["QuestOffer","QuestAccepted"]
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
                    extra[n].setdefault("menus",{}).setdefault(stage,[]).append(width)
                    menu=menu or width
            gate=any(x[2] in ("YesNo","YesNoQuestBattle") for x in calls)
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            has=any(v[3]==sym for v in ev)
            stages.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=indices[0] if indices else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,Has=has,Menu=extra[n].get('menus',{}).get(stage,[]),Gate=gate,Calls=calls))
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
    patch=walking.write_patch(HERE/"orbitobject.patch","OrbitObjectJourney",(HERE/"OrbitObjectJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"orbitobject.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes")]==[254,5],result

    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["listener-selection","69996-portal","69971-correct-object","69926-trade-source","multiple-menu-result","trade","object-use","movie-branches","dispatch","counter-timing","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
