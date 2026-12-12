"""Check TC placements, chained scenes, director result and two meetings for 70128."""
from pathlib import Path
import sys, json, math, struct
HERE=Path(__file__).resolve().parent
w=HERE.parents[1]
h=w/"expansion-handoff"
sys.path.insert(0,str(h/"duty-batch"))
import verify as b
read=b.read
a=b.module(h/'quest-reward-quality-audit')
q={k:v[1] for k,v in a.proposals().items() if k in (70128,70129)}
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



spots={
    963:{9160828:(8,1039645,266121)},
    957:{9160609:(8,1039627,266109),9327981:(8,1039655,269629),9328027:(8,1039656,269629),
         9328028:(8,1039657,269629),9328030:(8,1039658,269629),9438293:(40,0,269629),
         9169157:(8,1042310,266244),9169158:(8,1042311,266244),9169159:(8,1042312,266244)},
    1056:{9159691:(40,0,266074),9328217:(8,1039663,268663),9335151:(40,0,268663),9328257:(45,2013041,267160)},
    1089:{9328435:(40,0,268582),9328440:(8,1042063,268582),9328441:(8,1042064,268582)}}

def geometry():
    tc=u.native("Level",set().union(*spots.values()),{"Type","Object","Territory","X","Y","Z"})
    assert set().union(*spots.values())-set(tc)=={9169158,9169159}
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
    e=found[1056]["entries"]
    assert set(e[9328217]["sets"]) & set(e[9328257]["sets"])=={266983,268757,265594}
    assert set(e[9159691]["sets"]) & set(e[9328217]["sets"])=={265594}
    assert set(found[1089]["entries"][9328440]["sets"])=={268763,268273,270364}
    return found

def checked():
    geo=geometry()
    quests={}
    area=u.native("Level",{9328290,9328438},{"Type","Territory"})
    assert area=={9328290:dict(Type=51,Territory=1070),9328438:dict(Type=51,Territory=1089)}
    for n,t,k,line,ref,fs,ops,tab,tx,seqs in sources([70128,70129]):
        prev=70071 if n==70128 else 70128
        assert t["PreviousQuest[0]"]==prev and t["PreviousQuest[1]"]==0 and k["requirements"]["previous"]==[prev]
        assert t["ClassJobLevel[0]"]==90 and t["ClassJobCategory0"]==142 and not k["enabled"]
        assert (t["IssuerStart"],t["IssuerLocation"])==((1039645,9160828) if n==70128 else (1042064,9328441))
        target=ops["IsAcceptEvent"]
        ann=ops["IsAnnounce"]
        def scene(i):return ops[f"OnScene{i:05d}"]
        def at(i,key):return [pc for pc,v in enumerate(scene(i)) if v[0]=="SELF" and v[3]==key]
        def args(i,key):return [tab[scene(i)[pc+1][3]] for pc in at(i,key)]
        def slot(j):return [t[f"QuestListenerParams[{j}].ActorSpawnSeq"],t[f"QuestListenerParams[{j}].Listener"]]
        assert not any(slot(j)==[0,t["IssuerStart"]] for j in range(64))
        assert at(0,"QuestOffer")==[3] and at(1,"QuestAccepted")==([62] if n==70128 else [776])
        meta=read(h/"objective-args/sources.json")[str(n)]
        quests[n]=dict(r10Line=line,sha256=meta["sha256"],issuer=t["IssuerStart"],level=t["IssuerLocation"],
                       accepted=at(1,"QuestAccepted"),previous=prev)
        if n==70129:
            assert slot(0)==[0,1042063] and args(1,"CreateCharacter")==[1026571,1036120]
            assert at(1,"FadeOut")==[841]
            for fn in ["IsAcceptEvent","IsAnnounce"]:
                assert m.post.branch(fs[fn],0,"ACTOR0",seqs,tab)["flagPC"]==19
            continue
        assert [s["sequence"] for s in ref["steps"]]==[0,1,2,3,4,255]
        assert [slot(i) for i in (0,1,2,3,4,9,23,24,38,39,40,41,42)]==[
            [1,1039655],[1,1039656],[1,1039657],[1,1039658],[2,1039627],[3,1039663],[3,1039627],
            [4,5010000],[4,1039627],[5,5020000],[5,1039627],[255,1042063],[255,1042064]]
        for fn in ["IsAcceptEvent","IsAnnounce"]:
            assert "SEQ_0" not in fs[fn].consts and "ACTOR0" not in fs[fn].consts
            for i,actor,pc in [(1,1,5),(2,5,47),(3,10,95)]:
                gate=m.post.branch(fs[fn],i,"ACTOR"+str(actor),seqs,tab)
                assert (gate["pc"],gate["actorPC"],gate["uiPC"],gate["flagPC"])==(pc,pc+3,pc+7,pc+14)
        raw=(m.ARCH/meta["raw"]).read_bytes()
        assert m.sha256(raw).hexdigest()==meta["sha256"]
        init,=[p for p in u.iter_protos(u.parse(raw)) if p.path=="0.2"]
        planned={v[2]:v[3] for v in u.instructions(init) if v[:2]==("SETTABLE",0) and str(v[2]).startswith("PLANDEF_LOC_ACTOR_")}
        assert not set(planned).intersection(tab)
        created=[planned[scene(2)[i+1][3]] for i in at(2,"CreateCharacter")]
        assert created==[1011900,1019564,1012125,1012492,1036523,1019564]
        assert args(2,"InvisibleStandCharacter")==[1042310,1042311,1042312]
        assert args(2,"BindCharacter")==[9328028,9328027,9328030]
        assert at(2,"IsQuestCompleted")==[1187] and args(2,"IsQuestCompleted")==[68693] and scene(2)[1191][2]==1291
        assert args(3,"PlayCutScene")==[2885] and args(12,"PlayCutScene")==[2886] and args(42,"PlayCutScene")==[2887]
        for i in [7,27,41,43,53]:
            assert at(i,"YesNo")==[18] and tx[scene(i)[19][3]]=="要前往封寶之間嗎？"
            assert scene(i)[22][2]==(32 if i==7 else 31) and scene(i)[23][3]=="FadeOut"
            assert at(i,"CancelEventScene")==([32] if i==7 else [])
        assert args(13,"ScreenImage")==[1113] and args(13,"LogMessageContentOpen")==[tab["INSTANCEDUNGEON0"]]==[88]
        assert [ops["IsAcceptDirectorResult"][j][3] for j in (6,11,14,17)]==[
            "SEQ_4","DIRECTOR_RESULT_ID_INSTANCE_CONTENT","INSTANCEDUNGEON0","GetQuestBitFlag8"]
        assert [target[j][3] for j in (302,305,308,311,313,316)]==[
            "SEQ_5","BASE_ID_TERRITORY_TYPE","OBJ_KIND_PC","GetCurrentTerritoryType","TERRITORYTYPE1","GetQuestBitFlag8"]
        assert tab["TERRITORYTYPE1"]==1089 and target[318][2]==1 and target[320][3] is False
        assert target[344][3]==ann[314][3]=="ACTOR28" and tab["ACTOR28"]==1042063
        assert at(44,"QuestReward")==[27] and scene(44)[32][2]==46 and at(44,"QuestCompleted")==[33] and t["GilReward"]==5572
    return dict(quests=quests,geometry=geo,areas=area,created=created,samePrompt=[7,27,41,43,53],explicitCancel=[7],
                live=False,enabled=False,open=["issuer-callback","quest-68693","scene-dispatch","warp","combat","live"])

if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    result=checked()
    (HERE/"verified.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=1)+"\n").encode())
    print(result["created"],result["samePrompt"],result["explicitCancel"])
