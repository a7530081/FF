"""Check TC placements, chained scenes, director result and two meetings for 70210."""
from pathlib import Path
import sys, json, math, struct
HERE=Path(__file__).resolve().parent
w=HERE.parents[1]
h=w/"expansion-handoff"
sys.path.insert(0,str(h/"duty-batch"))
import verify as b
read=b.read
a=b.module(h/'quest-reward-quality-audit')
q={k:v[1] for k,v in a.proposals().items() if k in (70210,70211)}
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



spots={958:{9553381:(8,1044259,270965),9553382:(8,1044260,270965),9553476:(45,2013224,270970),
            **{9553496+i:(8,1044263+i,270970) for i in range(7)},9553503:(45,2013225,270970)},
       1119:{9563510:(40,0,271177),9563513:(8,1044270,271177),9563514:(8,1044271,271177),
             9563573:(8,1044272,271177),9563574:(8,1044273,271177),9564169:(40,0,271177)}}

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
    for z,group in [(958,256750),(1119,270707)]:
        assert all(obj["sets"]==[group] for obj in found[z]["entries"].values())
    return found


def checked():
    geo=geometry()
    quests={}
    area=u.native("Level",{9564106,9564110},{"Type","Territory"})
    assert area=={9564106:dict(Type=51,Territory=1097),9564110:dict(Type=51,Territory=1119)}
    assert u.native("EObj",{2013224})[2013224]["Column9"]==70210
    for n,t,k,line,ref,fs,ops,tab,tx,seqs in sources([70210,70211]):
        assert t["PreviousQuest[0]"]==n-1 and t["PreviousQuest[1]"]==0 and k["requirements"]["previous"]==[n-1]
        assert t["ClassJobLevel[0]"]==90 and t["ClassJobCategory0"]==142 and not k["enabled"]
        assert (t["IssuerStart"],t["IssuerLocation"])==((1044260,9553382) if n==70210 else (1044271,9563514))
        target,ann=ops["IsAcceptEvent"],ops["IsAnnounce"]
        def scene(i):return ops[f"OnScene{i:05d}"]
        def at(i,key):return [pc for pc,v in enumerate(scene(i)) if v[0]=="SELF" and v[3]==key]
        def args(i,key):return [tab[scene(i)[pc+1][3]] for pc in at(i,key)]
        def slot(j):return [t[f"QuestListenerParams[{j}].ActorSpawnSeq"],t[f"QuestListenerParams[{j}].Listener"]]
        assert not any(slot(j)==[0,t["IssuerStart"]] for j in range(64))
        assert at(0,"QuestOffer")==([3] if n==70210 else [0])
        for fn in ("IsAcceptEvent","IsAnnounce"):
            assert m.post.branch(fs[fn],0,"ACTOR0",seqs,tab)["flagPC"]==19
        meta=read(h/"objective-args/sources.json")[str(n)]
        quests[n]=dict(r10Line=line,sha256=meta["sha256"],issuer=t["IssuerStart"],level=t["IssuerLocation"],
                       binds=args(1,"BindCharacter"),previous=n-1)
        if n==70211:
            assert at(1,"QuestAccepted")==[183] and args(1,"BindCharacter")==[9563513,9563573,9563574]
            assert [slot(i) for i in range(3)]==[[0,1044270],[0,1044272],[0,1044273]]
            quests[n]["acceptedPC"]=183
            continue
        assert at(1,"QuestAccepted")==[43] and args(1,"BindCharacter")==[9553381]
        quests[n]["acceptedPC"]=43
        assert [s["sequence"] for s in ref["steps"]]==[0,1,2,3,255]
        assert [slot(i) for i in (0,3,4,5,15,23,24,25,26,27,28,29)]==[
            [0,1044259],[1,2013224],[1,1044259],[1,1044260],[3,5010000],[4,5020000],[4,1044263],
            [255,1044270],[255,1044271],[255,1044272],[255,1044273],[255,1044263]]
        assert [slot(i+8) for i in range(7)]==[[2,1044263+i] for i in range(7)]
        for fn in ("IsAcceptEvent","IsAnnounce"):
            for step,actor,pc in [(1,"EOBJECT0",47),(2,"ACTOR4",95)]:
                gate=m.post.branch(fs[fn],step,actor,seqs,tab)
                assert (gate["pc"],gate["actorPC"],gate["uiPC"],gate["flagPC"])==(pc,pc+3,pc+7,pc+14)
        assert tab["EVENTACTION0"]==12 and not any("EVENTACTION" in str(x) for r in ops.values() for x in r)
        assert args(6,"BindCharacter")==[9553381,9553382]
        assert args(6,"CreateCharacter")==[1042980,1042980,1038047,1038072,1036120]
        assert args(11,"CreateCharacter")==args(27,"CreateCharacter")==[1042980]
        assert args(11,"BindCharacter")==list(range(9553497,9553503))
        assert args(11,"ScreenImage")==[1155] and args(11,"LogMessageContentOpen")==[tab["INSTANCEDUNGEON0"]]==[89]
        assert [ops["IsAcceptDirectorResult"][j][3] for j in (6,11,14,17)]==[
            "SEQ_3","DIRECTOR_RESULT_ID_INSTANCE_CONTENT","INSTANCEDUNGEON0","GetQuestBitFlag8"]
        assert [target[j][3] for j in (206,209,212,215,217,220)]==[
            "SEQ_4","BASE_ID_TERRITORY_TYPE","OBJ_KIND_PC","GetCurrentTerritoryType","TERRITORYTYPE0","GetQuestBitFlag8"]
        assert target[222][2]==1 and target[224][3] is False and tab["TERRITORYTYPE0"]==1119
        assert args(25,"PlayCutScene")==[2978]
        assert scene(26)==scene(31) and at(26,"YesNo")==[18] and scene(26)[22][2]==31
        assert target[242][3]==ann[224][3]=="ACTOR12" and tab["ACTOR12"]==1044270
        assert args(27,"BindCharacter")==[9563514,9563573,9563574]
        assert at(27,"QuestReward")==[710] and scene(27)[715][2]==733 and at(27,"QuestCompleted")==[716]
        options=[t[f"OptionalItemReward[{i}]"] for i in range(4)]
        assert options==[44275,44276,44277,0] and t["GilReward"]==5184
        assert [t[f"OptionalItemCountReward[{i}]"] for i in range(3)]==[1,1,1]
    return dict(quests=quests,geometry=geo,areas=area,choices=options[:3],samePrompt=[26,31],
                live=False,enabled=False,open=["SEQ_0","action-12","scene-dispatch","reentry","combat","live"])


if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    result=checked()
    (HERE/"verified.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=1)+"\n").encode())
    print(result["choices"],result["samePrompt"],result["quests"][70211]["acceptedPC"])
