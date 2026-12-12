"""Cross-check the two distinct TC quest objects and the nearby dungeon doors."""
from pathlib import Path
import sys, json, math, struct
HERE=Path(__file__).resolve().parent
w=HERE.parents[1]
h=w/"expansion-handoff"
sys.path.insert(0,str(h/"duty-batch"))
import verify as b
read=b.read
a=b.module(h/'quest-reward-quality-audit')
q={k:v[1] for k,v in a.proposals().items() if k in (68876,68877,69157,69158)}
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


PAIR=[68876,68877,69157,69158]
LEVELS={817:[7928011,7928412,7928413,7928008,7928010,7928433,7928009,7928435,7928437,7928436,7928698,7931394,7931395,7931396],
        815:[7931542,7935202,7980323,7935258,7935260,7935261,7935262,7935263,7935264]}

def geometry():
    tc=u.native("Level",set(sum(LEVELS.values(),[])),{"Type","Territory","Object","X","Y","Z"})
    byzone={}
    for zone,targets in LEVELS.items():
        name,buf,lvb,sets,layers=area_layout(zone)
        sel=154389 if zone==817 else 154385
        assert sets[sel]==zone
        rows={}
        for layer in layers:
            for obj in layer.get("objects",[]):
                key=obj["id"]
                if key not in targets:continue
                assert key not in rows
                ref=layer["at"]+local.u32(buf,layer["at"]+20)
                assert struct.unpack_from("<4I",buf,ref)==(1,12,1,sel)
                expected=243502 if zone==815 else 243233 if key in targets[:8] else 243237
                assert layer["id"]==expected
                off=obj["at"]
                row=tc[key]
                kind=row["Type"]
                assert row["Territory"]==zone and kind in (8,45)
                assert (local.u32(buf,off),local.u32(buf,off+4),local.u32(buf,off+48))==(kind,key,row["Object"])
                assert math.dist(struct.unpack_from("<3f",buf,off+12),[row[x] for x in "XYZ"])<.001
                rows[key]=dict(layer=expected,object=row["Object"],offset=off,kind=kind)
        assert set(rows)==set(targets)
        byzone[zone]=dict(layout=name,sha256=m.sha256(buf).hexdigest(),lvb=m.sha256(lvb).hexdigest(),
                          layerSet=sel,rows=rows)
    return byzone


def checked():
    zones=geometry()
    evidence={}
    physical=b.module(h/"duty-physical-entry").inputs()[0]
    meta=read(h/"objective-args/sources.json")
    for n,t,k,line,ref,fs,ops,tab,tx,seqs in sources(PAIR):
        cave=n<69000
        first=n in (68876,69157)
        zone=817 if cave else 815
        levels=zones[zone]["rows"]
        assert not k["enabled"] and t["PreviousQuest[0]"]==n-1 and t["PreviousQuest[1]"]==0
        assert t["ClassJobLevel[0]"]==k["level"]==(75 if cave else 77) and t["ClassJobCategory0"]==142
        assert t["IssuerStart"]==tab["ACTOR0"]==k["issuer"]["enpcBaseId"]
        assert t["IssuerLocation"]==k["issuer"]["levelRow"]
        def slot(stage,obj):
            found=[i for i in range(64) if t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage and
                   t[f"QuestListenerParams[{i}].Listener"]==obj]
            assert len(found)<=1
            return found[0] if found else None
        def actor(lv,stage):
            oid=levels[lv]["object"]
            return [oid,lv,zone,slot(stage,oid)]
        def scene(i):return ops[f"OnScene{i:05d}"]
        def call(i,key):
            return [j for j,v in enumerate(scene(i)) if v[0]=="SELF" and v[3]==key]
        def args(i,key):return [tab[scene(i)[j+1][3]] for j in call(i,key)]
        def cast(i,stage):
            binds=[actor(lv,stage) for lv in args(i,"BindCharacter")]
            created=args(i,"CreateCharacter")
            return dict(scene=i,bound=binds,created=created,bindPC=call(i,"BindCharacter"),createPC=call(i,"CreateCharacter"))
        start=actor(t["IssuerLocation"],0)
        assert start[0]==tab["ACTOR0"] and start[3] is None and "SEQ_0" not in seqs
        accept={68876:1003,68877:173,69157:812,69158:317}[n]
        assert len(call(0,"QuestOffer"))==1 and call(1,"QuestAccepted")==[accept]
        gates=[]
        for st,who,pc in ([(0,"ACTOR0",5),(1,"EOBJECT0",83 if cave else 59)] if first else [(0,"ACTOR0",5)]):
            for method in ("IsAcceptEvent","IsAnnounce"):
                gate=m.post.branch(fs[method],st,who,seqs,tab)
                assert (gate["pc"],gate["actorPC"],gate["uiPC"],gate["flagPC"])==(pc,pc+3,pc+7,pc+14)
                gates.append(dict(method=method,stage=st,actor=tab[who],**gate))
        adm=cast(1,0)
        assert [r[3] for r in adm["bound"]]=={68876:[4,5,1,3,7,2,6],68877:[0,1,2],69157:[],69158:[0,1,2,3,4]}[n]
        assert adm["created"]=={68876:[1026569],68877:[],69157:[1028873,1028873,1026570,1026571,1026568,1026567],69158:[]}[n]
        row=evidence[n]=dict(start=start,offer=call(0,"QuestOffer")[0],accept=accept,cast=adm,gates=gates,
                             r10Line=line,raw=meta[str(n)]["raw"],sha256=meta[str(n)]["sha256"])
        if not first:continue
        obj,action,tag,door,content,cfc,prompt,img,back,movie,end,amt=(
            (2009893,54,"實行",2009955,66,651,12,744,29,2014,30,4384) if cave else
            (2009922,50,"張望",2010511,69,656,8,745,21,2034,22,4580))
        assert obj==tab["EOBJECT0"] and action==tab["EVENTACTION0"]
        assert not any(v[0]=="GETTABLE" and v[3]=="EVENTACTION0" for body in ops.values() for v in body)
        assert u.native("EventAction",{action})[action]["Column0"]==tag
        assert u.native("EObj",{obj},{"Column9"})[obj]["Column9"]==n
        target=actor(k["steps"][1]["targetEobj"][0]["levelRow"],1)
        assert target[0]==obj and target[3]==(9 if cave else 5)
        promptCast=cast(prompt,1)
        assert args(prompt,"ScreenImage")==[img] and args(prompt,"LogMessageContentOpen")==[content]
        assert [r[3] for r in promptCast["bound"]]==([10] if cave else [])
        assert promptCast["created"]==([] if cave else [1027137,1026567,1028873,1026570,1026571,1026568])
        d,=[v for v in physical if v["quest"]==n]
        assert d["located"] and d["obj"]["eobj"]==door and d["obj"]["zone"]==zone
        assert levels[d["obj"]["level"]]["object"]==door!=obj
        assert d["expected"]["scene"]==prompt and d["content"]==tab["INSTANCEDUNGEON0"]==content
        assert d["stage"]==2 and d["cfc"]==cfc and d["slot"]==slot(2,5010000) and d["areaSlot"]==slot(3,5020000)
        assert [ops["IsAcceptDirectorResult"][i][3] for i in (6,11,14,17)]==[
            "SEQ_2","DIRECTOR_RESULT_ID_INSTANCE_CONTENT","INSTANCEDUNGEON0","GetQuestBitFlag8"]
        pc=212 if cave else 164
        ret=ops["IsAcceptEvent"]
        assert [ret[pc+i][3] for i in (0,3,6,9,11,14)]==[
            "SEQ_3","BASE_ID_TERRITORY_TYPE","OBJ_KIND_PC","GetCurrentTerritoryType","TERRITORYTYPE0","GetQuestBitFlag8"]
        assert tab["TERRITORYTYPE0"]==zone==d["area"] and ret[pc+16][2]==1 and ret[pc+18][3] is False
        assert args(back,"PlayCutScene")==[movie] and not any(s["sequence"]==3 for s in ref["steps"])
        endCast=cast(end,255)
        assert [a[3] for a in endCast["bound"]]==([] if cave else [21,22,23,24,25]) and not endCast["created"]
        pay=24 if cave else 98
        assert call(end,"QuestReward")==[pay] and call(end,"QuestCompleted")==[pay+6]
        assert scene(end)[pay+5]==("JMP",0,pay+8,0) and t["GilReward"]==amt
        who=actor(k["steps"][-1]["targetEnpc"][0]["levelRow"],255)
        assert who[3]==(28 if cave else 20)
        row.update(target=target,action=action,actionName=tag,actionRead=False,prompt=promptCast,door=d["obj"],cfc=cfc,
                   content=content,stage2=d["slot"],stage3=d["areaSlot"],returnPC=pc,back=back,movie=movie,
                   report=who,end=endCast,rewardPC=pay,gil=amt)
    return dict(quests=evidence,zones=zones,live=False,registered=False,
                open=["SEQ_0","scene-dispatch","interaction-success","temporary-actors","victory","travel"])


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    data=checked()
    (HERE/"verified.json").write_bytes((json.dumps(data,ensure_ascii=False,indent=1)+"\n").encode())
    print(sum(len(r["rows"]) for r in data["zones"].values()),[(n,r["accept"]) for n,r in data["quests"].items()])
