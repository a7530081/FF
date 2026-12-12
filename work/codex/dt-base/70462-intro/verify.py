"""Check TC placements, chained scenes, director result and two meetings for 70462."""
from pathlib import Path
import sys, json, math, struct
HERE=Path(__file__).resolve().parent
w=HERE.parents[1]
h=w/"expansion-handoff"
sys.path.insert(0,str(h/"duty-batch"))
import verify as b
read=b.read
a=b.module(h/'quest-reward-quality-audit')
q={k:v[1] for k,v in a.proposals().items() if k in (70462,70463)}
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



spots={1190:{10443958:(8,1047358,281575),10444718:(45,2013816,281576),10771771:(8,1051420,281565)},
       1219:{10497594:(8,1047367,282013),10497638:(45,2013687,282013),10497641:(40,0,282013)},
       1191:{10411599:(40,0,281118),10411610:(8,1047371,281118),10411616:(8,1047372,281118),
             10411617:(8,1047373,281118),10411618:(8,1047374,281118),10411620:(8,1047375,281118)}}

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
    for z,group in [(1190,277004),(1219,280729),(1191,276999)]:
        assert all(obj["sets"]==[group] for obj in found[z]["entries"].values())
    return found


def checked():
    geo=geometry()
    quests={}
    area=u.native("Level",{10514784,10497693,10411607},{"Type","Territory"})
    assert area=={10514784:dict(Type=51,Territory=1219),10497693:dict(Type=51,Territory=1198),10411607:dict(Type=51,Territory=1191)}
    assert u.native("EObj",{2013816})[2013816]["Column9"]==70462
    for n,t,k,line,ref,fs,ops,tab,tx,seqs in sources([70462,70463]):
        assert t["PreviousQuest[0]"]==n-1 and t["PreviousQuest[1]"]==0 and k["requirements"]["previous"]==[n-1]
        assert t["ClassJobLevel[0]"]==97 and t["ClassJobCategory0"]==142 and not k["enabled"]
        assert (t["IssuerStart"],t["IssuerLocation"])==((1047358,10443958) if n==70462 else (1047375,10411620))
        target,ann=ops["IsAcceptEvent"],ops["IsAnnounce"]
        def scene(i):return ops[f"OnScene{i:05d}"]
        def at(i,key):return [pc for pc,v in enumerate(scene(i)) if v[0]=="SELF" and v[3]==key]
        def args(i,key):return [tab[scene(i)[pc+1][3]] for pc in at(i,key)]
        def slot(j):return [t[f"QuestListenerParams[{j}].ActorSpawnSeq"],t[f"QuestListenerParams[{j}].Listener"]]
        assert not any(slot(j)==[0,t["IssuerStart"]] for j in range(64))
        assert at(0,"QuestOffer")==([3] if n==70462 else [0])
        for fn in ("IsAcceptEvent","IsAnnounce"):
            assert m.post.branch(fs[fn],0,"ACTOR0",seqs,tab)["flagPC"]==19
        meta=read(h/"objective-args/sources.json")[str(n)]
        quests[n]=dict(r10Line=line,sha256=meta["sha256"],issuer=t["IssuerStart"],level=t["IssuerLocation"],
                       binds=args(1,"BindCharacter"),previous=n-1)
        if n==70463:
            assert at(1,"QuestAccepted")==[859] and args(1,"BindCharacter")==[10411610,10411616,10411617,10411618]
            assert [slot(i) for i in range(4)]==[[0,1047371+i] for i in range(4)]
            quests[n]["acceptedPC"]=859
            continue
        assert at(1,"QuestAccepted")==[24] and not args(1,"BindCharacter")
        quests[n]["acceptedPC"]=24
        assert [s["sequence"] for s in ref["steps"]]==[0,1,3,255]
        assert [slot(i) for i in (6,13,14,21,25,28,29,30,31,32,33,34,35,36)]==[
            [1,2013816],[2,5020000],[2,2013816],[3,5010000],[3,1047367],[3,1051420],[4,5020000],
            [4,1047367],[4,1051420],[255,1047371],[255,1047372],[255,1047373],[255,1047374],[255,1047375]]
        for fn in ("IsAcceptEvent","IsAnnounce"):
            gate=m.post.branch(fs[fn],1,"EOBJECT0",seqs,tab)
            assert (gate["pc"],gate["actorPC"],gate["uiPC"],gate["flagPC"])==(65,68,72,79)
        assert tab["EVENTACTION0"]==13 and not any("EVENTACTION" in str(x) for r in ops.values() for x in r)
        assert at(8,"YesNo")==[0] and at(8,"CancelEventScene")==[5] and scene(8)[4][2]==7 and scene(8)[7][0]=="RETURN"
        assert at(30,"YesNo")==[18] and at(30,"CancelEventScene")==[26] and at(30,"FadeOut")==[28]
        assert tx[scene(8)[1][3]]!=tx[scene(30)[19][3]]
        for pc,i in [(125,0),(257,1)]:
            assert [target[pc+j][3] for j in (0,3,6,9,11,14)]==[
                "SEQ_2" if not i else "SEQ_4","BASE_ID_TERRITORY_TYPE","OBJ_KIND_PC",
                "GetCurrentTerritoryType","TERRITORYTYPE"+str(i),"GetQuestBitFlag8"]
            assert target[pc+16][2]==1 and target[pc+18][3] is False
        assert [tab["TERRITORYTYPE0"],tab["TERRITORYTYPE1"]]==[1219,1191]
        assert [tab["POPRANGE0"],tab["POPRANGE1"]]==[10497641,10411599]
        assert args(16,"PlayCutScene")==[3345,3346] and args(31,"PlayCutScene")==[3347]
        assert at(16,"PlayCutScene")==[2,10] and at(16,"ScreenImage")==[44] and at(16,"LogMessageContentOpen")==[52]
        assert args(16,"ScreenImage")==[1252] and args(16,"LogMessageContentOpen")==[tab["INSTANCEDUNGEON0"]]==[97]
        assert [ops["IsAcceptDirectorResult"][j][3] for j in (6,11,14,17)]==[
            "SEQ_3","DIRECTOR_RESULT_ID_INSTANCE_CONTENT","INSTANCEDUNGEON0","GetQuestBitFlag8"]
        assert target[311][3]==ann[251][3]=="ACTOR15" and tab["ACTOR15"]==1047371
        assert args(34,"BindCharacter")==[10411616,10411617,10411618,10411620]
        assert at(34,"QuestReward")==[81] and scene(34)[86][2]==96 and at(34,"QuestCompleted")==[87] and t["GilReward"]==3000
    return dict(quests=quests,geometry=geo,areas=area,waitQuestion=8,travelQuestion=30,
                live=False,enabled=False,open=["SEQ_0","action-13","scene-dispatch","boss","travel","combat","live"])


if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    result=checked()
    (HERE/"verified.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=1)+"\n").encode())
    print(result["areas"],result["waitQuestion"],result["travelQuestion"],result["quests"][70463]["acceptedPC"])
