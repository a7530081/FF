"""Check TC placements, chained scenes, director result and two meetings for 69547."""
from pathlib import Path
import sys, json, math, struct
HERE=Path(__file__).resolve().parent
w=HERE.parents[1]
h=w/"expansion-handoff"
sys.path.insert(0,str(h/"duty-batch"))
import verify as b
read=b.read
a=b.module(h/'quest-reward-quality-audit')
q={k:v[1] for k,v in a.proposals().items() if k in (69547,69548)}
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



spots={128:{8538286:(8,1035366,256682),8538287:(8,1035367,256682),8538288:(8,1035369,256683),8538289:(8,1035371,256683)},
       399:{8538294:(8,1035372,256685),8538295:(8,1035373,256685),8538296:(8,1035374,256685),
            8538297:(8,1035375,256685),8538303:(8,1035380,256685),8538304:(8,1035381,256685),
            8538305:(8,1035382,256685),8538306:(8,1035383,256685),8538307:(8,1035384,256685),
            8538313:(40,0,256685),8538323:(45,2011334,256685)},
       463:{5851082:(8,1012138,114316),8538327:(8,1035376,256688),8538328:(8,1035377,256688),
            8538329:(8,1035378,256688),8538330:(8,1035379,256688),8538331:(40,0,256688)}}

def geometry():
    tc=u.native("Level",set().union(*spots.values()),{"Type","Object","Territory","X","Y","Z"})
    found={}
    for z,want in spots.items():
        name,buf,lvb,sets,layers=area_layout(z)
        sel={128:73619,399:105225,463:114261}[z]
        assert sets[sel]==z
        entries={}
        for layer in layers:
            for obj in layer.get("objects",[]):
                key=obj["id"]
                off=obj["at"]
                if key not in want:continue
                assert key not in entries
                r=tc[key]
                assert (r["Type"],r["Object"],layer["id"])==want[key] and r["Territory"]==z
                assert local.u32(buf,off)==r["Type"] and local.u32(buf,off+4)==key
                if r["Type"]!=40:assert local.u32(buf,off+48)==r["Object"]
                ref=layer["at"]+local.u32(buf,layer["at"]+20)
                assert struct.unpack_from("<4I",buf,ref)==(1,12,1,sel)
                assert math.dist(struct.unpack_from("<3f",buf,off+12),[r[x] for x in "XYZ"])<.001
                entries[key]=dict(kind=r["Type"],obj=r["Object"],layer=layer["id"],offset=off)
        assert set(entries)==set(want)
        found[z]=dict(name=name,sha256=m.sha256(buf).hexdigest(),set=sel,entries=entries)
    return found

def checked():
    geo=geometry()
    qs={}
    for n,t,k,line,ref,fs,ops,tab,tx,seqs in sources([69547,69548]):
        assert t["PreviousQuest[0]"]==n-1 and t["PreviousQuest[1]"]==0 and k["requirements"]["previous"]==[n-1]
        assert t["ClassJobLevel[0]"]==80 and t["ClassJobCategory0"]==142 and not k["enabled"]
        assert (t["IssuerStart"],t["IssuerLocation"])==((1035367,8538287) if n==69547 else (1035381,8538304))
        target=ops["IsAcceptEvent"]
        ann=ops["IsAnnounce"]
        for fn in ["IsAcceptEvent","IsAnnounce"]:
            gate=m.post.branch(fs[fn],0,"ACTOR0",seqs,tab)
            assert (gate["pc"],gate["actorPC"],gate["uiPC"],gate["flagPC"])==(5,8,12,19)
        def scene(i):return ops[f"OnScene{i:05d}"]
        def at(i,key):return [pc for pc,v in enumerate(scene(i)) if v[0]=="SELF" and v[3]==key]
        def args(i,key):return [tab[scene(i)[pc+1][3]] for pc in at(i,key)]
        def slot(j):return [t[f"QuestListenerParams[{j}].ActorSpawnSeq"],t[f"QuestListenerParams[{j}].Listener"]]
        assert not any(slot(j)==[0,t["IssuerStart"]] for j in range(64))
        assert at(0,"QuestOffer")==[3] and at(1,"QuestAccepted")==([36] if n==69547 else [29])
        meta=read(h/"objective-args/sources.json")[str(n)]
        qs[n]=dict(r10Line=line,sha256=meta["sha256"],issuer=t["IssuerStart"],level=t["IssuerLocation"],accepted=at(1,"QuestAccepted"))
        if n==69548:
            assert [slot(i) for i in (0,1)]==[[0,1035382],[0,1035384]]
            assert args(1,"BindCharacter")==[8538305,8538307]
            continue
        assert "SEQ_0" not in seqs
        groups=[(1,[8538286,8538288,8538289]),(5,[8538294,8538295,8538297]),
                (10,[8538327,8538328,8538329,8538330]),(15,[8538304,8538305,8538306,8538307])]
        gates=[]
        actors={level:obj for zone in spots.values() for level,(_,obj,_) in zone.items()}
        for stage,((i,levels),actor,pc,first) in enumerate(zip(groups,["ACTOR0","ACTOR4","ACTOR8","ACTOR13"],
                                                                [5,47,89,137],[0,4,8,13],strict=True)):
            assert args(i,"BindCharacter")==levels
            assert [slot(first+j) for j in range(len(levels))]==[[stage,actors[v]] for v in levels]
            for fn in ("IsAcceptEvent","IsAnnounce"):
                gate=m.post.branch(fs[fn],stage,actor,seqs,tab)
                assert (gate["pc"],gate["actorPC"],gate["uiPC"],gate["flagPC"])==(pc,pc+3,pc+7,pc+14)
            gates.append([stage,i,tab[actor],pc,levels])
        assert [slot(i) for i in [3,7,12,18,25,27]]==[[1,1035374],[2,1012138],[3,1035380],[4,5010000],[5,5020000],[255,1035381]]
        assert [s["type"] for s in k["steps"]]==["accept","talk","talk","talk","unresolved","unresolved","report"]
        assert [tab["POPRANGE0"],tab["POPRANGE1"],tab["TERRITORYTYPE0"]]==[8538331,8538313,399]
        assert args(6,"PlayCutScene")==[2432] and args(27,"PlayCutScene")==[2433]
        assert args(15,"ScreenImage")==[938] and args(15,"LogMessageContentOpen")==[tab["INSTANCEDUNGEON0"]]==[76]
        assert [ops["IsAcceptDirectorResult"][j][3] for j in (6,11,14,17)]==[
            "SEQ_4","DIRECTOR_RESULT_ID_INSTANCE_CONTENT","INSTANCEDUNGEON0","GetQuestBitFlag8"]
        assert [target[j][3] for j in (236,239,242,245,247,250)]==[
            "SEQ_5","BASE_ID_TERRITORY_TYPE","OBJ_KIND_PC","GetCurrentTerritoryType","TERRITORYTYPE0","GetQuestBitFlag8"]
        assert target[252][2]==1 and target[254][3] is False and target[272][3]==ann[254][3]=="ACTOR14"
        assert at(29,"QuestReward")==[18] and scene(29)[23][2]==36 and at(29,"QuestCompleted")==[24]
        assert t["GilReward"]==4000 and [s["sequence"] for s in ref["steps"]]==[0,1,2,3,4,255]
    return dict(quests=qs,layout=geo,gates=gates,entry=[2011334,8538323,399,76],returnSlot=25,
                registered=False,live=False,open=["SEQ_0","scene-5-6-order","real-entry","real-end","live"])

if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    out=checked()
    (HERE/"verified.json").write_bytes((json.dumps(out,ensure_ascii=False,indent=1)+"\n").encode())
    print(out["gates"],out["entry"],out["returnSlot"])
