"""Cross-check player arrival, optional guard, entrance and report for 69314."""
from pathlib import Path
import sys, json, math, struct
HERE=Path(__file__).resolve().parent
w=HERE.parents[1]
h=w/"expansion-handoff"
sys.path.insert(0,str(h/"duty-batch"))
import verify as b
read=b.read
a=b.module(h/'quest-reward-quality-audit')
q={k:v[1] for k,v in a.proposals().items() if k in (69314,69315)}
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



spots={819:{8370815:(8,1033854,254380),8370818:(8,1033855,254384),8370822:(8,1033856,254384),
            8370826:(8,1033860,254384),8401620:(40,0,254384)},
       931:{8386694:(45,2011103,254775),8401639:(40,0,254774)}}

def geometry():
    tc=u.native("Level",set().union(*spots.values()),{"Type","Object","Territory","X","Y","Z"})
    found={}
    for z,want in spots.items():
        name,buf,lvb,sets,layers=area_layout(z)
        sel=151951 if z==819 else 254690
        assert sets[sel]==z
        entries={}
        for layer in layers:
            for obj in layer.get("objects",[]):
                key=obj["id"]
                off=obj["at"]
                if key not in want:
                    if local.u32(buf,off)==8:assert local.u32(buf,off+48)!=1033855
                    continue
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
    for n,t,k,line,ref,fs,ops,tab,tx,seqs in sources([69314,69315]):
        assert t["PreviousQuest[0]"]==n-1 and t["PreviousQuest[1]"]==0 and k["requirements"]["previous"]==[n-1]
        assert t["ClassJobLevel[0]"]==80 and t["ClassJobCategory0"]==142 and not k["enabled"]
        assert (t["IssuerStart"],t["IssuerLocation"])==((1033854,8370815) if n==69314 else (1033860,8370826))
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
        assert at(0,"QuestOffer")==[3] and at(1,"QuestAccepted")==([125] if n==69314 else [24])
        meta=read(h/"objective-args/sources.json")[str(n)]
        qs[n]=dict(r10Line=line,sha256=meta["sha256"],issuer=t["IssuerStart"],level=t["IssuerLocation"],accepted=at(1,"QuestAccepted"))
        if n==69315:continue
        assert [slot(j) for j in (1,2,4,5,7,9,13)]==[
            [1,5020000],[1,1033855],[2,5010000],[2,1033855],[3,5020000],[255,1033856],[255,1033860]]
        _,trace=m.links.functions(k,meta)
        text={key:i for i,key,_ in read(m.ARCH/trace["textTable"])["rows"]}
        assert at(1,"Menu")==[21] and [text[scene(1)[i][3]] for i in (23,24)]==[51,52]
        assert [(i,v[2]) for i,v in enumerate(scene(1)) if v[0]=="JMP"]==[(30,73),(72,125)]
        for pc,i in [(35,0),(107,1)]:
            assert [target[pc+j][3] for j in (0,3,6,9,11,14)]==[
                "SEQ_1" if not i else "SEQ_3","BASE_ID_TERRITORY_TYPE","OBJ_KIND_PC",
                "GetCurrentTerritoryType","TERRITORYTYPE"+str(i),"GetQuestBitFlag8"]
            assert target[pc+16][2]==1 and target[pc+18][3] is False
        assert [tab["TERRITORYTYPE"+str(i)] for i in range(2)]==[931,819]
        assert [tab["POPRANGE"+str(i)] for i in range(2)]==[8401639,8401620]
        assert scene(5)==scene(7) and at(5,"YesNo")==[15] and at(5,"CancelEventScene")==[20]
        for j,p in [(62,44),(89,65)]:
            assert target[j][3]==ann[p][3]=="ACTOR2" and target[j+3][3]=="GetQuestUI8AL"
            assert fs["IsAcceptEvent"].consts[target[j+6][3]-256]==1 and ann[p+3]==("LOADBOOL",7,0,0)
        assert args(3,"PlayCutScene")==[2327,2328] and args(9,"PlayCutScene")==[2329]
        assert args(4,"ScreenImage")==[904] and args(4,"LogMessageContentOpen")==[20071]
        assert [ops["IsAcceptDirectorResult"][j][3] for j in (6,11,14,17)]==[
            "SEQ_2","DIRECTOR_RESULT_ID_INSTANCE_CONTENT","INSTANCEDUNGEON0","GetQuestBitFlag8"]
        assert target[143][3]==ann[95][3]=="ACTOR4"
        assert at(11,"QuestReward")==[71] and scene(11)[76][2]==79 and at(11,"QuestCompleted")==[77]
        assert t["GilReward"]==3575
        assert not {1,3}.intersection(v["sequence"] for v in ref["steps"])
    return dict(quests=qs,layout=geo,answers=[51,52],startArrival=[1,1,931,8401639],guard=[1033855,8370818,819,2,5],
                entry=[2011103,8386694,931,20071],endArrival=[3,7,819,8401620],
                registered=False,live=False,open=["SEQ_0","how-to-travel","guard-dispatch","actual-victory","live"])

if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    out=checked()
    (HERE/"verified.json").write_bytes((json.dumps(out,ensure_ascii=False,indent=1)+"\n").encode())
    print(out["startArrival"],out["guard"],out["endArrival"])
