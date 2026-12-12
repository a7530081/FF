"""Check TC placements, chained scenes, director result and two meetings for 70133."""
from pathlib import Path
import sys, json, math, struct
HERE=Path(__file__).resolve().parent
w=HERE.parents[1]
h=w/"expansion-handoff"
sys.path.insert(0,str(h/"duty-batch"))
import verify as b
read=b.read
a=b.module(h/'quest-reward-quality-audit')
q={k:v[1] for k,v in a.proposals().items() if k in (70133,70134)}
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



spots={1077:{9330409:(8,1043836,268683),9330410:(8,1043837,268683),9330411:(8,1043838,268683),
              9330412:(8,1043839,268683),9331459:(45,2013053,268734),9331562:(40,0,268734),
              9331480:(8,1043840,268734),9331481:(8,1043841,268734),9331482:(8,1043842,268734),9331483:(8,1043843,268734)},
       1092:{9331574:(45,2013052,268740),9331578:(40,0,268740)}}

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
    assert found[1092]["entries"][9331574]["sets"]==[268806]
    return found


def checked():
    geo=geometry()
    quests={}
    area=u.native("Level",{9968099,9331572,9331584},{"Type","Territory"})
    assert area=={9968099:dict(Type=51,Territory=1092),9331572:dict(Type=51,Territory=1071),9331584:dict(Type=51,Territory=1077)}
    assert u.native("EObj",{2013053})[2013053]["Column9"]==70133
    for n,t,k,line,ref,fs,ops,tab,tx,seqs in sources([70133,70134]):
        assert t["PreviousQuest[0]"]==n-1 and t["PreviousQuest[1]"]==0 and k["requirements"]["previous"]==[n-1]
        assert t["ClassJobLevel[0]"]==90 and t["ClassJobCategory0"]==142 and not k["enabled"]
        assert (t["IssuerStart"],t["IssuerLocation"])==((1043839,9330412) if n==70133 else (1043841,9331481))
        target,ann=ops["IsAcceptEvent"],ops["IsAnnounce"]
        def scene(i):return ops[f"OnScene{i:05d}"]
        def at(i,key):return [pc for pc,v in enumerate(scene(i)) if v[0]=="SELF" and v[3]==key]
        def args(i,key):return [tab[scene(i)[pc+1][3]] for pc in at(i,key)]
        def slot(j):return [t[f"QuestListenerParams[{j}].ActorSpawnSeq"],t[f"QuestListenerParams[{j}].Listener"]]
        assert not any(slot(j)==[0,t["IssuerStart"]] for j in range(64))
        assert at(0,"QuestOffer")==[3]
        for fn in ("IsAcceptEvent","IsAnnounce"):
            assert m.post.branch(fs[fn],0,"ACTOR0",seqs,tab)["flagPC"]==19
        meta=read(h/"objective-args/sources.json")[str(n)]
        quests[n]=dict(r10Line=line,sha256=meta["sha256"],issuer=t["IssuerStart"],level=t["IssuerLocation"],
                       binds=args(1,"BindCharacter"),previous=n-1)
        if n==70134:
            assert scene(1)[1226:1229]==[("LOADK",14,"QuestAccepted",0),("SELF",12,0,14),("CALL",12,2,1)]
            assert args(1,"BindCharacter")==[9331480,9331482,9331483] and args(1,"CreateCharacter")==[1043646,1026571]
            assert [slot(i) for i in range(3)]==[[0,1043840],[0,1043842],[0,1043843]]
            quests[n]["acceptedPC"]=1228
            continue
        assert at(1,"QuestAccepted")==[255] and args(1,"BindCharacter")==[9330409,9330410,9330411]
        quests[n]["acceptedPC"]=255
        assert [s["sequence"] for s in ref["steps"]]==[0,1,3,255]
        assert [slot(i) for i in (0,1,2,3,8,9,10,11,12,13,14)]==[
            [0,1043836],[0,1043837],[0,1043838],[1,2013053],[2,5020000],[2,2013053],
            [3,5010000],[3,2013053],[4,5020000],[255,1043840],[255,1043841]]
        for fn in ["IsAcceptEvent","IsAnnounce"]:
            gate=m.post.branch(fs[fn],1,"EOBJECT0",seqs,tab)
            assert (gate["pc"],gate["actorPC"],gate["uiPC"],gate["flagPC"])==(47,50,54,61)
        _,trace=m.links.functions(k,meta)
        text={key:j for j,key,_ in read(m.ARCH/trace["textTable"])["rows"]}
        assert at(1,"Menu")==[67] and [text[scene(1)[j][3]] for j in (69,70)]==[55,56]
        assert [(j,v[2]) for j,v in enumerate(scene(1)) if v[0]=="JMP"]==[(76,102),(101,123)]
        assert scene(12)==scene(13) and at(5,"CancelEventScene")==[5] and not at(12,"CancelEventScene")
        for i in [5,12,13]:
            assert at(i,"YesNo")==[0] and scene(i)[1][3]==scene(5)[1][3]
        assert scene(5)[3][3] is False and scene(5)[4][2]==7 and at(5,"FadeOut")==[7]
        for pc,i in [(95,0),(143,1)]:
            assert [target[pc+j][3] for j in (0,3,6,9,11,14)]==[
                "SEQ_2" if not i else "SEQ_4","BASE_ID_TERRITORY_TYPE","OBJ_KIND_PC",
                "GetCurrentTerritoryType","TERRITORYTYPE"+str(i),"GetQuestBitFlag8"]
            assert target[pc+16][2]==1 and target[pc+18][3] is False
        assert [tab[f"TERRITORYTYPE{i}"] for i in range(2)]==[1092,1077]
        assert [tab[f"POPRANGE{i}"] for i in range(2)]==[9331578,9331562]
        assert args(10,"PlayCutScene")==[2898] and args(14,"PlayCutScene")==[2899]
        assert args(11,"ScreenImage")==[1114] and args(11,"LogMessageContentOpen")==[tab["INSTANCEDUNGEON0"]]==[20084]
        assert [ops["IsAcceptDirectorResult"][j][3] for j in (6,11,14,17)]==[
            "SEQ_3","DIRECTOR_RESULT_ID_INSTANCE_CONTENT","INSTANCEDUNGEON0","GetQuestBitFlag8"]
        assert target[173][3]==ann[138][3]=="ACTOR5" and tab["ACTOR5"]==1043840
        assert at(15,"QuestReward")==[27] and scene(15)[32][2]==42 and at(15,"QuestCompleted")==[33] and t["GilReward"]==3718
    return dict(quests=quests,geometry=geo,areas=area,answers=[55,56],samePrompt=[5,12,13],explicitCancel=[5],
                live=False,enabled=False,open=["SEQ_0","arrival","scene-dispatch","warp","combat","live"])


if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    result=checked()
    (HERE/"verified.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=1)+"\n").encode())
    print(result["answers"],result["samePrompt"],result["explicitCancel"],result["quests"][70134]["acceptedPC"])
