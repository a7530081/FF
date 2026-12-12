"""Verify TC bindings, original event placements and callbacks for Doma Castle. Never execute game bytecode."""
from pathlib import Path
import sys,json,math,struct
HERE=Path(__file__).resolve().parent
w=HERE.parents[1]
h=w/"expansion-handoff"
sys.path.insert(0,str(h/"duty-batch"))
import verify as b
read=b.read
a=b.module(h/"quest-reward-quality-audit")
q={k:v[1] for k,v in a.proposals().items() if k in (68060,68061)}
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

LEVELS={6843953:1020524,6851108:1019975,6851131:2007932,6851116:1020244,6851117:1020245,
        6851118:1020246,6851119:1020247,6870448:1021694,6870449:1021695,6870450:1021696,
        6851132:2007933,6851122:1020248,6851123:1020249,6851124:1020250,6851125:1020251,
        6851126:1020252,6851127:1020253,6851258:1019976,6797289:2007893}
CAST={(68060,1):[6851108],(68060,8):[6851117,6851118],(68060,11):[6870448,6870450,6870449],
      (68061,1):[6851124,6851123,6851258,6851127,6851126,6851125]}


def placements():
    name,buf,lvb,sets,layers=area_layout(614)
    assert sets[127112]==614 and sets[131962]==685 and sets[138849]==634
    tc=u.native("Level",set(LEVELS),{"Type","Object","Territory","X","Y","Z"})
    rows={}
    for layer in layers:
        for obj in layer.get("objects",[]):
            key=obj["id"]
            if key not in LEVELS:continue
            assert key not in rows
            ref=layer["at"]+local.u32(buf,layer["at"]+20)
            assert struct.unpack_from("<4I",buf,ref)==(1,12,1,127112)
            layer_id=132100 if key==6843953 else 132265 if key==6851258 else 131523
            assert layer["id"]==layer_id
            off=obj["at"]
            level=tc[key]
            kind=45 if LEVELS[key]>=2000000 else 8
            assert (level["Type"],level["Object"],level["Territory"])==(kind,LEVELS[key],614)
            assert (local.u32(buf,off),local.u32(buf,off+4),local.u32(buf,off+48))==(kind,key,LEVELS[key])
            assert math.dist(struct.unpack_from("<3f",buf,off+12),[level[x] for x in "XYZ"])<.001
            rows[key]=dict(layer=layer_id,object=LEVELS[key],offset=off,kind=kind)
    assert set(rows)==set(LEVELS)
    assert u.native("EventAction",{10})[10]["Column0"]=="等待"
    actions=u.native("EObj",{2007932,2007893,2007933},{"Column9"})
    assert [actions[i]["Column9"] for i in (2007932,2007893,2007933)]==[68060,68060,853566]
    return dict(layout=name,sha256=m.sha256(buf).hexdigest(),lvb=m.sha256(lvb).hexdigest(),layerSet=127112,rows=rows)


def checked():
    native=placements()
    quests=[]
    for n,t,k,line,ref,fs,ops,tab,tx,seqs in sources([68060,68061]):
        first=n==68060
        assert not k["enabled"] and t["PreviousQuest[0]"]==n-1 and t["PreviousQuest[1]"]==0
        assert t["ClassJobLevel[0]"]==k["level"]==67 and t["ClassJobCategory0"]==142
        assert t["IssuerStart"]==tab["ACTOR0"]==k["issuer"]["enpcBaseId"]
        assert t["IssuerLocation"]==k["issuer"]["levelRow"]==(6843953 if first else 6851122)
        def slot(stage,obj):
            found=[i for i in range(64) if t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage and
                   t[f"QuestListenerParams[{i}].Listener"]==obj]
            assert len(found)<=1
            return found[0] if found else None
        assert slot(0,tab["ACTOR0"]) is None
        staff={}
        for (quest,scene),ids in CAST.items():
            if quest!=n:continue
            body=ops[f"OnScene{scene:05d}"]
            pcs=[i for i,x in enumerate(body) if x[0]=="SELF" and x[3]=="BindCharacter"]
            assert [tab[body[i+1][3]] for i in pcs]==ids
            stage={1:0,8:2,11:3}[scene]
            slots=[slot(stage,LEVELS[i]) for i in ids]
            assert slots==({1:[0],8:[6,7],11:[10,12,11]}[scene] if first else [1,0,5,4,3,2])
            staff[scene]=[dict(level=lid,npc=LEVELS[lid],slot=s,pc=pc) for lid,s,pc in zip(ids,slots,pcs,strict=True)]
        gates=[]
        for stage,actor,pc in ([(0,"ACTOR0",5),(1,"EOBJECT0",35),(2,"ACTOR5",77),(3,"ACTOR8",113)]
                               if first else [(0,"ACTOR0",5)]):
            for method in ("IsAcceptEvent","IsAnnounce"):
                gate=m.post.branch(fs[method],stage,actor,seqs,tab)
                assert (gate["pc"],gate["actorPC"],gate["uiPC"],gate["flagPC"])==(pc,pc+3,pc+7,pc+14)
                gates.append(dict(method=method,stage=stage,actor=tab[actor],**gate))
        assert ops["OnScene00000"][3][3]=="QuestOffer"
        accept=ops["OnScene00001"]
        if first:
            assert accept[197]==("SELF",4,0,"QuestAccepted")
            assert [slot(i,tab[x]) for i,x in [(1,"EOBJECT0"),(2,"ACTOR5"),(3,"ACTOR8"),(255,"ACTOR13")]]==[1,5,8,20]
            assert slot(4,5010000)==13 and slot(5,5020000)==19
            assert tab["EOBJECT0"]==2007932 and tab["EVENTACTION0"]==10
            assert tab["EOBJECT1"]==2007893 and [slot(i,2007893) for i in (3,4)]==[9,18]
            for method,flag in [("IsAcceptEvent",1),("IsAnnounce",0)]:
                assert ops[method][137][3]=="EOBJECT1" and ops[method][140]==("LOADBOOL",7,flag,0)
            assert ops["OnScene00003"]==ops["OnScene00012"]==[("RETURN",0,1,0)]
            for i,clips in [(4,[1452,1453,1454,1455]),(21,[1456,1457])]:
                body=ops[f"OnScene{i:05d}"]
                assert [tab[body[j+1][3]] for j,v in enumerate(body) if v[0]=="SELF" and v[3]=="PlayCutScene"]==clips
            body=ops["OnScene00011"]
            assert [body[i][3] for i in (143,149)]==["ScreenImage","LogMessageContentOpen"]
            assert [tab[body[i][3]] for i in (144,150)]==[494,54]
            assert [ops["IsAcceptDirectorResult"][i][3] for i in (6,11,14,17)]==[
                "SEQ_4","DIRECTOR_RESULT_ID_INSTANCE_CONTENT","INSTANCEDUNGEON0","GetQuestBitFlag8"]
            ret=ops["IsAcceptEvent"]
            assert [ret[i][3] for i in (200,203,206,209,211,214)]==[
                "SEQ_5","BASE_ID_TERRITORY_TYPE","OBJ_KIND_PC","GetCurrentTerritoryType","TERRITORYTYPE0","GetQuestBitFlag8"]
            assert tab["TERRITORYTYPE0"]==614 and ret[216][2]==1 and ret[218][3] is False
            assert ret[224:226]==[("LOADBOOL",7,1,0),("RETURN",7,2,0)]
            finish=ops["OnScene00022"]
            assert finish[20][3]=="QuestReward" and finish[25][2]==28 and finish[26][3]=="QuestCompleted"
            assert t["GilReward"]==4583
            assert not any(v["sequence"]==5 for v in ref["steps"])
        else:
            assert accept[1485:1489]==[("LOADK",13,"QuestAccepted",0),("SELF",11,0,13),
                                        ("CALL",11,2,1),("RETURN",0,1,0)]
            assert not any(t[0]=="SELF" and t[3]=="QuestAccepted" for t in accept)
        src=read(h/"objective-args/sources.json")[str(n)]
        quests.append(dict(id=n,raw=src["raw"],sha256=src["sha256"],r10Line=line,binds=staff,
                           gates=gates,acceptedSelf=197 if first else 1486,indirect=not first))
    return dict(live=False,registered=False,layout=native,quests=quests,
                wait=dict(slot=1,eobj=2007932,level=6851131,action=10,sceneCandidate=4,movies=[1452,1453,1454,1455]),
                returnCandidate=dict(stage=5,zone=614,slot=19,movies=[1456,1457],scene=21),
                open=["SEQ_0","live-layout","waiting-success","stage-selection","progress","travel"])


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    data=checked()
    (HERE/"verified.json").write_bytes((json.dumps(data,ensure_ascii=False,indent=1)+"\n").encode())
    print(len(data["layout"]["rows"]),[(q["id"],q["acceptedSelf"],q["indirect"]) for q in data["quests"]])
