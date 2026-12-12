"""Verify selected multi-stage routes against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="656efaf"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={70476:[[0,1],[],[],[],[],[],[15,16],[20,21],[25,26]]}
trades={70476:[2,2003578,5]}
def placements(u):
    import zlib,csv,zipfile,hashlib
    zone=u.native("TerritoryType",{1191})[1191]
    assert zone["Column0"]=="x6f2" and zone["Column1"]=="ex5/01_xkt_x6/fld/x6f2/level/x6f2"
    path="bg/"+zone["Column1"].rsplit("/",1)[0]+"/planevent.lgb"
    key=f"{zlib.crc32(path.encode())^0xffffffff:08x}"
    folder=WORK.parents[1].parent/"FINAL FANTASY XIV TC/素材提取/ex5"
    with (folder/"020501.csv").open(encoding="utf-8-sig") as f:
        m,=[r for r in csv.DictReader(f) if r["hash"]==key and r["status"]=="ok"]
    with zipfile.ZipFile(folder/"020501.zip") as archive:
        info=archive.getinfo(m["archive_file"])
        assert info.file_size==int(m["bytes"])==62679
        data=archive.read(info)
    def word(p):return struct.unpack_from("<I",data,p)[0]
    assert data[:4]==b"LGB1" and data[12:16]==b"LGP1" and word(4)==len(data) and word(8)==1
    start=20+word(28)
    result={}
    for i in range(word(32)):
        layer=start+word(start+i*4)
        base=layer+word(layer+8)
        for j in range(word(layer+12)):
            p=base+word(base+4*j)
            if word(p)!=45:continue
            obj=word(p+48)
            if obj not in range(2013843,2013848):continue
            assert obj not in result and word(layer)==281176
            xyz=struct.unpack_from("<3f",data,p+12)
            assert all(math.isfinite(v) for v in xyz)
            result[obj]=dict(instance=word(p+4),pos=xyz,offset=p,layer=word(layer))
    assert [result[k]["instance"] for k in range(2013843,2013848)]==list(range(10414157,10414162))
    return dict(path=path,key=key,sha256=hashlib.sha256(data).hexdigest(),objects=result)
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
        checks=[(name,i,tab[r[i+1][3]]) for name,r in ops.items() for i,x in enumerate(r) if x[3]=="IsQuestCompleted"]
        extra[n]=dict(objects=objects,completionChecks=checks)
        layout=placements(u)
        extra[n]["layout"]=layout
        marks=k["steps"][1]["areaRows"][0]["rows"]
        assert marks==[10414164,10414164,10414165,10414165,10414166]
        for key,v in u.native("Level",set(marks)).items():
            assert v["Type"]==51 and v["Territory"]==1191 and v["Object"]==0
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
                level,z=layout["objects"][actor]["instance"],1191
                j=actor-2013843
                assert slots(actor,stage)==[j+1]
                pc0=38+j*21
                assert tab[ev[pc0][3]]==actor and ev[pc0+3][2]==5 and ev[pc0+13][2]==j+1
                assert step["type"]=="interact-eobj" and step["todos"][0]["qty"]==len(step["targetEobj"])==count
                assert ops["IsTodoChecked"][12+11*step["todos"][0]["index"]][3]=="GetQuestUI8AL"
            if n==68041 and stage==2:
                assert actor==1020549
                level,z=6860161,622
            if stage==seq:
                assert step["type"]=="unresolved" and lookup[str(n)][0]["npcs"][str(actor)]==[[level,z]]
            assert level
            if not obj:
                l=u.native("Level",{level})[level]
                assert (l["Object"],l["Territory"],l["Type"])==(actor,z,8)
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
    patch=walking.write_patch(HERE/"otisdelivery.patch","OtisDeliveryJourney",(HERE/"OtisDeliveryJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        scope.BASE=scope.full.BASE=BASE
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"otisdelivery.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes")]==[4,1] and result['orders']==120,result

    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["trade-source","inventory-debit","trade","object-use","movie-branches","dispatch","counter-timing","active-placements","actual-choice","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
