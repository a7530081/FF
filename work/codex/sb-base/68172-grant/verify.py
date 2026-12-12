"""68172. Keep the event-item count separate from the four-site objective."""
from pathlib import Path
import sys,json,hashlib,math,struct
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="dda6e22"

def collect():
    short=b.module(HAND/"short-main")
    n,t,k,line,ref,ops,tab,seqs,digest=next(short.sources([68172]))
    previous=HERE.parent/"object-routes/verified.json"
    old=read(previous)
    assert not old["live"] and not old["registered"] and "68172-quantity" in old["open"]
    plan,=[p for p in old["plans"] if p["Id"]==68172]
    assert plan["Sha"]==digest and plan["Line"]==line and not k["enabled"]
    assert plan["Prior"]==k["requirements"]["previous"]==[67997]
    assert plan["Gil"]==t["GilReward"]==615 and plan["Factor"]==t["ExpFactor"]==400 and plan["Level"]==k["level"]==60
    assert not any(k["rewards"][key] for key in ("items","optionalItems","systemRewards"))
    meta=read(HAND/"objective-args/sources.json")[str(n)]
    raw=(short.m.ARCH/meta["raw"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==digest
    _,trace=short.m.links.functions(k,meta)
    path=trace["textTable"]
    assert path=="tables/quest/026/StmBdz002_02636.json"
    text=short.m.ARCH/path
    tx={i:(key,val) for i,key,val in read(text)["rows"]}
    grant=ops["OnScene00002"]
    assert tx[51][0]==grant[12][3]=="TEXT_STMBDZ002_02636_TEBBE_000_010"
    assert tx[52][0]==grant[33][3]=="TEXT_STMBDZ002_02636_TEBBE_000_011"
    assert "只有2束" in tx[51][1] and "先把這些給你" in tx[51][1] and "剩下的4束" in tx[52][1]
    for pc,actor in ((15,2),(21,1)):
        assert grant[pc]==("SELF",3,actor,"PlayActionTimeline") and grant[pc+1][3]=="ACTION_TIMELINE_EVENT_ITEM"
    assert tab["ACTOR1"]==1019471 and tab["ITEM0"]==2002077
    item=short.u.native("EventItem",{2002077})[2002077]
    assert item["Column14"]==n and item["Column12"]==6
    items=ops["GetEventItems"]
    for pc,seq in [(14,"SEQ_1"),(25,"SEQ_2"),(36,"SEQ_FINISH")]:
        assert items[pc-4][3]==seq and items[pc][3]=="ITEM0" and items[pc+1][3]=="GetQuestUI8BH"
    todo=ops["IsTodoChecked"]
    assert todo[23][3]=="GetQuestUI8AL" and todo[26]==("LE",1,262,5)
    assert short.m.registered(raw)["IsTodoChecked"].consts[6]==4
    assert k["steps"][2]["todos"][0]["qty"]==t["TodoParams[1].ToDoQty"]==4
    assert [x["eobjId"] for x in k["steps"][2]["targetEobj"]]==list(range(2007951,2007955))
    trade=ops["getNpcTradeItemInfo"]
    assert [trade[i][3] for i in (15,18,22)]==["SEQ_FINISH","ACTOR0","ITEM0"] and trade[23][2]==6
    assert ops["OnScene00014"][-10][3]=="NpcTrade" and ops["OnScene00014"][-5]==("EQ",0,6,1)
    assert [ops["OnScene00015"][i][3] for i in (42,48)]==["QuestReward","QuestCompleted"]
    assert ops["OnScene00015"][47]==("JMP",0,51,0)
    steps=plan["Steps"]
    assert [s["Stage"] for s in steps]==[0,1,2,2,2,2,255]
    assert [s["Scenes"] for s in steps]==[[0,1],[2],[],[],[],[],[14,15]]
    assert [s["Actor"]["Slot"] for s in steps]==[None,0,2,3,4,5,8]
    assert [s["Actor"]["Npc"] for s in steps]==[1019476,1019471,*range(2007951,2007955),1019476]
    assert all(not any(s[x] for x in ("Gate","Movies","Bound","Made","Menu")) for s in steps)
    audit=b.module(WORK/"sb-base/68060-intro")
    layout,buf,lvb,sets,layers=audit.area_layout(635)
    u32=audit.local.u32
    levels=short.u.native("Level",{s["Actor"]["Level"] for s in steps})
    loc=[]
    for j,s in enumerate(steps):
        a=s["Actor"]
        row=a["Level"]
        l=levels[row]
        assert (l["Type"],l["Object"],l["Territory"])==(45 if s["Stage"]==2 else 8,a["Npc"],635)
        assert a["Area"]==635
        if j>0:
            p=f"QuestListenerParams[{a['Slot']}]."
            assert (t[p+"Listener"],t[p+"ActorSpawnSeq"])==(a["Npc"],s["Stage"])
        if s["Stage"]==2:
            i=j-2
            assert row==[6869657,6869658,6869659,6869662][i]
            assert tab[f"EOBJECT{i}"]==a["Npc"]
            for name in ("IsAnnounce","IsAcceptEvent"):
                pc=38+i*21
                r=ops[name]
                assert r[pc][3]==f"EOBJECT{i}" and r[pc+3][2]==4 and r[pc+4][3]=="GetQuestUI8AL"
                assert r[pc+11][3]=="GetQuestBitFlag8" and r[pc+13][2]==i+1 and r[pc+15][3] is False
        (layer,obj),=[(l,o) for l in layers for o in l.get("objects",[]) if o["id"]==row]
        off=obj["at"]
        start=layer["at"]
        assert struct.unpack_from("<4I",buf,start+u32(buf,start+20))==(1,12,1,129261) and sets[129261]==635
        assert (u32(buf,off),u32(buf,off+4),u32(buf,off+48))==(l["Type"],row,a["Npc"])
        assert math.dist(struct.unpack_from("<3f",buf,off+12),[l[x] for x in "XYZ"])<.002
        loc.append(dict(id=a["Npc"],level=row,layer=layer["id"],offset=off))
    return [plan],dict(previousSha256=hashlib.sha256(previous.read_bytes()).hexdigest(),table=path,
        tableSha256=hashlib.sha256(text.read_bytes()).hexdigest(),grant=dict(scene=2,rows=[51,52],pc=[12,33],
        itemMotionPC=[16,22],actor=1019471,amount=2,remaining=4),item=2002077,stock="BH",objective="AL",
        placements=loc,layout=layout,sha256=hashlib.sha256(buf).hexdigest(),lvbSha256=hashlib.sha256(lvb).hexdigest())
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
    patch=walking.write_patch(HERE/"herb68172.patch","Herb68172Journey",(HERE/"Herb68172Journey.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"herb68172.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0
    assert [result[k] for k in ("paid","routes","orders","grants","gathers","trades")]==[24,1,24,24,96,24],result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["actual-grant-timing","positive-per-site-assumption","event-item-deltas","active-placements","independent-host-source","dispatch","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
