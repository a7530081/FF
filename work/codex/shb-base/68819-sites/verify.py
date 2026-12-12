"""Verify selected multi-stage routes against local source rows and the isolated service."""
from pathlib import Path
import sys,json,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="3d40859"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={68819:[[0,1],[2,3],[5],[],[],[19],[22],[25],[27,28,29]]}
def locate(u):
    from collections import defaultdict
    import math,struct,zlib,csv,zipfile,hashlib
    root=WORK.parents[1].parent/"FINAL FANTASY XIV TC/素材提取"
    zones={814}
    byzip=defaultdict(dict)
    for zone,r in u.native("TerritoryType",zones).items():
        bg=r["Column1"]
        ex,group=bg.split("/")[:2]
        assert ex in ("ex1","ex2","ex3","ex4","ex5") and group[:2].isdigit()
        path="bg/"+bg.rsplit("/",1)[0]+"/planevent.lgb"
        key=f"{zlib.crc32(path.lower().encode())^0xffffffff:08x}"
        byzip[root/ex/("020"+ex[-1]+group[:2])][key]=(zone,path)
    def extract(data):
        def word(p):return struct.unpack_from("<I",data,p)[0]
        if not (data[:4]==b"LGB1" and data[12:16]==b"LGP1" and word(4)==len(data) and word(8)==1):return None
        start=20+word(28)
        out=defaultdict(list)
        assert start+word(32)*4<=len(data)
        for i in range(word(32)):
            layer=start+word(start+i*4)
            base=layer+word(layer+8)
            assert base+word(layer+12)*4<=len(data)
            for j in range(word(layer+12)):
                p=base+word(base+4*j)
                if word(p) not in (8,45):continue
                pos=struct.unpack_from("<3f",data,p+12)
                assert all(math.isfinite(v) for v in pos)
                out[word(p+48)].append(dict(type=word(p),instance=word(p+4),pos=pos,offset=p,layer=word(layer)))
        return out
    sources={}
    results={}
    for file,keys in byzip.items():
        with file.with_suffix(".csv").open(encoding="utf-8-sig") as f:
            matches=[r for r in csv.DictReader(f) if r["hash"] in keys and r["status"]=="ok"]
        assert len(matches)==len(set(m["hash"] for m in matches))
        with zipfile.ZipFile(file.with_suffix(".zip")) as archive:
            for m in matches:
                key=m["hash"]
                zone,path=keys[key]
                info=archive.getinfo(m["archive_file"])
                assert info.file_size==int(m["bytes"])<16000000
                data=archive.read(info)
                sources[zone]=dict(archive=file.name,path=path,key=key,sha256=hashlib.sha256(data).hexdigest())
                results[zone]=extract(data)
    return sources[814],results[814]

def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    source,index=locate(u)
    plans=[];extra={}
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        prior=k["requirements"]["previous"]
        assert prior==[68818] and k["requirements"]["previousJoin"]=="all"
        assert t["ExpFactor"]==400 and k["level"]==70 and not k["enabled"]
        assert not any(k["rewards"][kind] for kind in ("systemRewards","items","optionalItems"))
        assert t["GilReward"]==k["rewards"]["gil"]==1080
        fixed=[];opts=[]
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
        assert tab["ITEM0"]==2002574 and tab["ACTOR1"]==1027286
        trade=ops["getNpcTradeItemInfo"]
        assert [trade[i][3] for i in (7,10,14)]==["SEQ_1","ACTOR1","ITEM0"] and trade[15][2]==1
        assert [ops["OnScene00002"][i][3] for i in (30,33,42,43)]==["SetNpcTradeItem","getNpcTradeItemInfo","NpcTrade","NPC_TRADE_INVENTORY_MODE_EVENT"]
        assert ops["OnScene00002"][47][:2]==("EQ",0) and ops["OnScene00002"][47][3]==1
        assert [ops["GetEventItems"][i][3] for i in (5,9,10,16,20,21)]==["SEQ_0","ITEM0","GetQuestUI8BH","SEQ_1","ITEM0","GetQuestUI8BH"]
        assert [ops["IsTodoChecked"][i][3] for i in (12,23,34,45,56,67)]==["GetQuestUI8AL"]*2+["GetQuestUI8AH"]+["GetQuestUI8AL"]*3
        assert [s["todos"][0]["qty"] for s in k["steps"][1:]]==[1,1,2,1,1,1,1]
        assert [ev[i+2][2] for i,x in enumerate(ev) if x[3]=="GetQuestBitFlag8"]==[1,1,2,1,1,1]
        assert [x[3] for x in ev if str(x[3]).startswith("EOBJECT")]==["EOBJECT0","EOBJECT1","EOBJECT2","EOBJECT3","EOBJECT3","EOBJECT3"]
        assert objects["EOBJECT3"]["slots"]==[(9,4),(11,5),(13,6)]
        assert tab["EOBJECT3"]==2009959 and tab["CUTSCENE0"]==1963
        assert all(ops[f"OnScene{i:05d}"][j][3]=="PlaySE" for i,j in [(19,0),(22,0),(25,50)])
        assert [x[3] for x in ops["OnScene00025"] if str(x[3]).startswith("LOC_SE")]==["LOC_SE_01","LOC_SE_03","LOC_SE_02","LOC_SE_04","LOC_SE_05"]
        marker,=k["steps"][1]["areaRows"][0]["rows"]
        area=u.native("Level",{marker})[marker]
        assert (marker,area["Territory"],area["Type"])==(7929465,814,51)
        extra[n].update(source=source,sites={},marker=marker,area=area,trade=[2002574,1,1027286,"BH"])
        groups=extra[n]["groups"]={}
        for bit,actor,level,slot,pc,field,pcs in [(1,2009957,7929393,3,38,"BH",[51]),(2,2009958,7929425,5,64,"AL",[77,90])]:
            assert tab[ev[pc][3]]==actor and ev[pc+3][3]=="GetQuestBitFlag8" and ev[pc+5][2]==bit
            enemies=[]
            for j,i in enumerate(pcs):
                enemy=tab[ev[i][3]]
                v=u.native("Level",{enemy})[enemy]
                assert (v["Type"],v["Territory"])==(9,814)
                assert [t[f"QuestListenerParams[{slot+j+1}].{a}"] for a in ("ActorSpawnSeq","ConditionType","Listener","ConditionValue")]==[3,3,v["Object"],enemy]
                assert ev[i+3][2]==len(pcs) and ev[i+4][3]=="GetQuestUI8"+field
                enemies.append([enemy,v["Object"],slot+j+1,"GetQuestUI8"+field,len(pcs),i])
            groups[actor]=dict(actor=actor,instance=level,area=814,slot=slot,pc=pc,flag=bit,enemies=enemies)
        for (step,a),scenes in zip(contacts,routes[n],strict=True):
            stage=step["seq"]
            obj="eobjId" in a
            actor,level,z=a["eobjId" if obj else "enpcBaseId"],a["levelRow"],a["territoryId"]
            if stage in (1,3):
                site,=index[actor]
                level,z=site["instance"],814
                assert site["type"]==(45 if obj else 8)
                extra[n]["sites"][actor]=site
                if stage==1:
                    assert (actor,level)==(1027286,7790352)
                    assert math.dist([area[a] for a in "XYZ"],site["pos"])<area["Radius"]
                else:
                    g=groups[actor]
                    assert slots(actor,stage)==[g["slot"]] and level==g["instance"]
            loc=u.native("Level",{level})[level]
            assert (loc["Object"],loc["Territory"],loc["Type"])==(actor,z,45 if obj else 8)
            if stage in (1,3):assert math.dist([loc[a] for a in "XYZ"],site["pos"])<0.001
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
            if stage==0:assert [x[2] for x in calls if x[2] not in ("Menu","CancelEventScene","YesNo")]==["QuestOffer","QuestAccepted"]
            if stage==255:assert [x[2] for x in calls][-2:]==["QuestReward","QuestCompleted"]
            menu=0
            for scene,pc,method in calls:
                if method=="Menu":
                    r=ops[f"OnScene{scene:05d}"]
                    width=next(x[2]-3 for x in r[pc:] if x[0]=="CALL")
                    end=next(j for j in range(pc+1,len(r)) if r[j][0]=="CALL")
                    assert stage==2 and scene==5 and width==3 and r[end][1]==r[pc][1]
                    assert [x[3].split("_")[3] for x in r[pc+1:end]]==["Q1","A1","A1","A1"]
                    assert not menu
                    menu=width
            gate=any(x[2] in ("YesNo","YesNoQuestBattle") for x in calls)
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            has=any(v[3]==sym for v in ev)
            stages.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=indices[0] if indices else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,Has=has,Menu=menu,Gate=gate,Calls=calls,
                Group=dict(Bit=g["flag"],Field=g["enemies"][0][3][-2:] if g["enemies"] else "AL",Limit=len(g["enemies"]) or 1,
                    Enemies=[dict(Level=e[0],Base=e[1],Slot=e[2]) for e in g["enemies"]]) if stage==3 else None))
        assert stages[-1]["Movies"]==[1963] and sum(s["Menu"] for s in stages)==3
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
    patch=walking.write_patch(HERE/"tide68819route.patch","Tide68819RouteJourney",(HERE/"Tide68819RouteJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        scope.BASE=scope.full.BASE=BASE
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"tide68819route.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes")]==[12,1],result

    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["active-placement","trade","knock-timing","enemy-group-assignment","death-attribution","object-use","movie-branches","dispatch","counter-timing","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
