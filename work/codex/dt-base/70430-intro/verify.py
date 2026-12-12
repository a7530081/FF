"""Check TC placements, chained scenes, director result and two meetings for 70430."""
from pathlib import Path
import sys, json, math, struct
HERE=Path(__file__).resolve().parent
w=HERE.parents[1]
h=w/"expansion-handoff"
sys.path.insert(0,str(h/"duty-batch"))
import verify as b
read=b.read
a=b.module(h/'quest-reward-quality-audit')
q={k:v[1] for k,v in a.proposals().items() if k in (70430,70431)}
import gzip
m=b.module(w/'sb-base/68005-intro')
u=m.u
def sources(nums):
 tc=u.native("Quest",set(nums))
 seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
 meta=read(h/"objective-args/sources.json")
 with gzip.open(m.c.branch.ROUTES,"rt",encoding="utf8") as fd:
  refs={r["quest_id"]:(i,r) for i,s in enumerate(fd,1) if (r:=json.loads(s))["quest_id"] in tc}
 for n in nums:
  t=tc[n]; k=q[n]; line,ref=refs[n]
  src=meta[str(n)]
  path=(m.ARCH/src["raw"]).resolve()
  assert (m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
  raw=path.read_bytes()
  assert m.sha256(raw).hexdigest()==src["sha256"] in ref["callback_source_hashes"]
  fs=m.registered(raw)
  ops={k:u.instructions(f) for k,f in fs.items()}
  tab=u.params(t,"QuestParams",50,"ScriptArg")
  _,trace=m.links.functions(k,src)
  tx={k:v for i,k,v in read(m.ARCH/trace["textTable"])["rows"]}
  yield n,t,k,line,ref,fs,ops,tab,tx,seqs
import importlib.util
def modu(name,path):
 spec=importlib.util.spec_from_file_location(name,path)
 ret=importlib.util.module_from_spec(spec)
 spec.loader.exec_module(ret)
 return ret
local=modu("local",w/"hw-base/multi-talk-placements/collect.py")
def area_layout(zone):
 area=m.c.terms.rows("TerritoryType",["Bg"],{zone})[zone]["Bg"]
 name="bg/"+area.rsplit("/",1)[0]+"/planevent.lgb"
 buf,_=local.archives.read(name)
 num=local.u32
 lvb,_=local.archives.read("bg/"+area+".lvb")
 header=20+num(lvb,32)
 first=header+num(lvb,header)
 sets={num(lvb,first+28*i+4):num(lvb,first+28*i+16) for i in range(num(lvb,header+4))}
 table=20+num(lvb,40)
 assert name in [local.cstr(lvb,table+num(lvb,table+4*i)) for i in range(num(lvb,44))]
 group,=local.parse(buf,True)["groups"]
 return name,buf,lvb,sets,group["layers"]



spots={1187:{10284623:(8,1046892,279999),10284624:(8,1046893,279999),
             10284980:(8,1046894,280027),10284981:(8,1046895,280027),10284985:(8,1046896,280027),
             10284986:(8,1046897,280027),10284992:(8,1046898,280027),
             **{10285004+i:(8,1046909+i,280027) for i in range(7)},
             10285011:(45,2013643,280027),10285012:(40,0,280027),10285022:(40,0,280027)}}

def geometry():
    tc=u.native("Level",set().union(*spots.values()),{"Type","Object","Territory","X","Y","Z"})
    assert set().union(*spots.values())==set(tc)
    found={}
    for z,want in spots.items():
        name,buf,lvb,sets,layers=area_layout(z)
        entries={}
        for layer in layers:
            for obj in layer.get("objects",[]):
                key=obj["id"]
                off=obj["at"]
                if key not in want:continue
                assert key not in entries
                typ,objId,layerId=want[key]
                assert layer["id"]==layerId and local.u32(buf,off)==typ and local.u32(buf,off+4)==key
                if typ!=40:assert local.u32(buf,off+48)==objId
                if key in tc:
                    r=tc[key]
                    assert (r["Type"],r["Object"],r["Territory"])==(typ,objId,z)
                ref=layer["at"]+local.u32(buf,layer["at"]+20)
                mode,offset,count=struct.unpack_from("<3I",buf,ref)
                assert (mode,offset)==(1,12) and count in range(1,5)
                active=list(struct.unpack_from(f"<{count}I",buf,ref+offset))
                assert all(sets[s]==z for s in active)
                if key in tc:assert math.dist(struct.unpack_from("<3f",buf,off+12),[r[x] for x in "XYZ"])<.001
                entries[key]=dict(kind=typ,obj=objId,hasLevel=key in tc,layer=layer["id"],offset=off,sets=active)
        assert set(entries)==set(want)
        found[z]=dict(name=name,sha256=m.sha256(buf).hexdigest(),entries=entries)
    assert all(obj["sets"]==[277125] for obj in found[1187]["entries"].values())
    return found


def checked():
    geo=geometry()
    quests={}
    area=u.native("Level",{10513036,10285013},{"Type","Territory"})
    assert area=={10513036:dict(Type=51,Territory=1195),10285013:dict(Type=51,Territory=1187)}
    for n,t,k,line,ref,fs,ops,tab,tx,seqs in sources([70430,70431]):
        assert t["PreviousQuest[0]"]==n-1 and t["PreviousQuest[1]"]==0 and k["requirements"]["previous"]==[n-1]
        assert t["ClassJobLevel[0]"]==93 and t["ClassJobCategory0"]==142 and not k["enabled"]
        assert (t["IssuerStart"],t["IssuerLocation"])==((1046893,10284624) if n==70430 else (1046914,10285009))
        target,ann=ops["IsAcceptEvent"],ops["IsAnnounce"]
        def scene(i):return ops[f"OnScene{i:05d}"]
        def at(i,key):return [pc for pc,v in enumerate(scene(i)) if v[0]=="SELF" and v[3]==key]
        def args(i,key):return [tab[scene(i)[pc+1][3]] for pc in at(i,key)]
        def slot(j):return [t[f"QuestListenerParams[{j}].ActorSpawnSeq"],t[f"QuestListenerParams[{j}].Listener"]]
        assert not any(slot(j)==[0,t["IssuerStart"]] for j in range(64))
        assert at(0,"QuestOffer")==[0]
        for fn in ("IsAcceptEvent","IsAnnounce"):
            assert m.post.branch(fs[fn],0,"ACTOR0",seqs,tab)["flagPC"]==19
        meta=read(h/"objective-args/sources.json")[str(n)]
        quests[n]=dict(r10Line=line,sha256=meta["sha256"],issuer=t["IssuerStart"],level=t["IssuerLocation"],
                       binds=args(1,"BindCharacter"),previous=n-1)
        if n==70431:
            assert t["OtherReward"]==2 and at(1,"QuestAccepted")==[295]
            assert args(1,"BindCharacter")==[10285005,10285006,10285004,10285007,10285008,10285010]
            assert [slot(i) for i in range(6)]==[[0,id] for id in (1046909,1046910,1046911,1046912,1046913,1046915)]
            quests[n]["acceptedPC"]=295
            continue
        assert t["OtherReward"]==0 and at(1,"QuestAccepted")==[101] and args(1,"BindCharacter")==[10284623]
        quests[n]["acceptedPC"]=101
        assert [s["sequence"] for s in ref["steps"]]==[0]+[1]*8+[2,3,4,4,255]
        assert [slot(i) for i in (0,1,2,3,4,5,6,7,17,18,19,22,23)]==[
            [0,1046892],[1,1046894],[1,1046895],[2,1046896],[2,1046897],[3,1046898],[3,1046899],
            [4,5010000],[5,5020000],[255,1046909],[255,1046910],[255,1046913],[255,1046914]]
        assert [s["type"] for s in k["steps"]]==["accept","talk"]+["unresolved"]*4+["report"]
        people=[s["targetEnpc"][0] for s in k["steps"] if s["targetEnpc"]]
        assert {p["name"] for p in people}=={"艾倫維爾"}
        assert [a["levelRow"] for a in people]==[10284624,10284980,10284985,10284992,10285004]
        assert [a["enpcBaseId"] for a in people]==[1046893,1046894,1046896,1046898,1046909]
        for i,pc in enumerate([35,65,95],1):
            visit=k["steps"][i]
            assert not visit["kills"] and len(visit["todos"])==len(visit["targetEnpc"])==1
            assert visit["todos"][0]["qty"]==1 and visit["todos"][0]["counter"] is None
            assert visit["areaRows"]==[dict(todoIndex=i-1,rows=[people[i]["levelRow"]])]
            for fn in ("IsAcceptEvent","IsAnnounce"):
                gate=m.post.branch(fs[fn],i,"ACTOR"+str(i*2),seqs,tab)
                assert (gate["pc"],gate["actorPC"],gate["uiPC"],gate["flagPC"])==(pc,pc+3,pc+7,pc+14)
        assert args(3,"BindCharacter")==[10284981] and args(5,"BindCharacter")==[10284986]
        assert args(7,"PlayCutScene")==[3303] and args(19,"PlayCutScene")==[3304]
        assert args(8,"ScreenImage")==[1258] and args(8,"LogMessageContentOpen")==[tab["INSTANCEDUNGEON0"]]==[20093]
        assert [ops["IsAcceptDirectorResult"][j][3] for j in (6,11,14,17)]==[
            "SEQ_4","DIRECTOR_RESULT_ID_INSTANCE_CONTENT","INSTANCEDUNGEON0","GetQuestBitFlag8"]
        assert [target[j][3] for j in (188,191,194,197,199,202)]==[
            "SEQ_5","BASE_ID_TERRITORY_TYPE","OBJ_KIND_PC","GetCurrentTerritoryType","TERRITORYTYPE0","GetQuestBitFlag8"]
        assert target[204][2]==1 and target[206][3] is False and tab["TERRITORYTYPE0"]==1187
        assert target[218][3]==ann[200][3]=="ACTOR18" and tab["ACTOR18"]==1046909
        assert args(20,"BindCharacter")==[10285005,10285008]
        assert at(20,"QuestReward")==[75] and scene(20)[80][2]==83 and at(20,"QuestCompleted")==[81]
        assert t["GilReward"]==4055
    return dict(quests=quests,geometry=geo,areas=area,people=people,live=False,enabled=False,
                open=["SEQ_0","scene-dispatch","7-8-order","combat","live"])


if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    result=checked()
    (HERE/"verified.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=1)+"\n").encode())
    print([p["levelRow"] for p in result["people"]],result["quests"][70431]["acceptedPC"])
