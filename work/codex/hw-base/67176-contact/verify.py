"""Read TC entries and registered functions; never execute a game script."""
from hashlib import sha256
from pathlib import Path
import gzip
import importlib.util
import json
import math
import struct
import sys

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
H=WORK/"expansion-handoff"
Q=67176
sys.dont_write_bytecode=True


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


rc=module("receivers",H/"duty-receivers/verify.py")
local=module("placements",WORK/"hw-base/multi-talk-placements/collect.py")
sys.path.insert(0,str(H/"duty-post-talk"))
import collect_post
c=rc.c
u=c.src
read=c.read
archive=c.branch.ARCHIVE


def placement(levels):
    expected={5841298:(1012212,110612,16508),5858369:(1013101,114339,34188),
              5865011:(1013227,114906,38268),5852706:(1012580,114374,37688)}
    root="bg/"+c.terms.rows("TerritoryType",["Bg"],{419})[419]["Bg"]
    lvb,_=local.archives.read(root+".lvb")
    u32=local.u32
    assert lvb[:4]==b"LVB1" and lvb[12:16]==b"SCN1"
    base=20+u32(lvb,32)
    first=base+u32(lvb,base)
    layerSets={u32(lvb,first+j*28+4):u32(lvb,first+j*28+16) for j in range(u32(lvb,base+4))}
    assert layerSets[108865]==419
    name=root.rsplit("/",1)[0]+"/planevent.lgb"
    table=20+u32(lvb,40)
    assert name in [local.cstr(lvb,table+u32(lvb,table+4*i)) for i in range(u32(lvb,44))]
    buf,_=local.archives.read(name)
    out={}
    group,=local.parse(buf,True)["groups"]
    for layer in group["layers"]:
        for obj in layer.get("objects",[]):
            i=obj["id"]
            if i not in expected:
                continue
            assert i not in out
            at=obj["at"]
            ref=layer["at"]+u32(buf,layer["at"]+20)
            assert struct.unpack_from("<4I",buf,ref)==(1,12,1,108865)
            level=levels[i]
            assert (u32(buf,at+48),layer["id"],at)==expected[i]
            assert (u32(buf,at),u32(buf,at+4),level["Territory"],level["Object"])==(8,i,419,expected[i][0])
            pos=struct.unpack_from("<3f",buf,at+12)
            assert math.dist(pos,[level[a] for a in "XYZ"])<.001
            out[i]=dict(npc=expected[i][0],layer=layer["id"],name=layer["name"],offset=at,position=pos)
    assert out.keys()==expected.keys() and out[5865011]["name"]=="QST_HeaVna404"
    return dict(territory=419,set=108865,path=name,lvb=sha256(lvb).hexdigest(),lgb=sha256(buf).hexdigest(),instances=out)


def scene_evidence(reg,tab):
    native=u.native("quest/016/HeaVna404_01640",{83,84,85,87,88,89},{"Column0","Column1"})
    text=read(archive/"tables/quest/016/HeaVna404_01640.json")["rows"]
    archive_keys={n:(k,v) for n,k,v in text}
    keys={i:v["Column0"] for i,v in native.items()}
    assert all(archive_keys[i][0]==k for i,k in keys.items())
    assert keys[87].endswith("TEMPLEKNIGHT01640_000_040") and keys[88].endswith("TEMPLEKNIGHT01640_000_041")
    assert native[87]["Column1RawHex"]==native[88]["Column1RawHex"] and native[87]["Column1RawHex"]
    assert archive_keys[87][1]==archive_keys[88][1]
    assert len({native[k]["Column1RawHex"] for k in keys})==5
    other=u.native("DefaultTalk",{592565},{"Column20"})[592565]
    assert other["Column20"] and other["Column20RawHex"]!=native[87]["Column1RawHex"]
    scenes={r["scene"]:r["steps"] for r in read(u.ROOT/"data/story/scenes/67176.json")["scenes"]}
    def fn(n):
        return reg[f"OnScene{n:05d}"]
    actors={}
    for n,lines in [(15,[83,84]),(17,[85]),(21,[87]),(22,[89]),(24,[88])]:
        texts=[v["textKey"] for v in scenes[n] if v.get("actor")=="target" and v.get("textKey")]
        assert [keys[i] for i in lines]==texts and all(k in fn(n).consts for k in texts)
        assert not {"QuestReward","QuestCompleted"} & set(fn(n).consts)
        actors[n]=dict(path=fn(n).path,textRows=lines)
    assert {"LogMessageContentOpen","INSTANCEDUNGEON0"} <= set(fn(15).consts)
    assert tab["INSTANCEDUNGEON0"]==34
    assert "FadeOut" in fn(22).consts and "Skip" in fn(22).consts
    left,right=[u.instructions(fn(n)) for n in (21,24)]
    diff=[i for i,(a,b) in enumerate(zip(left,right,strict=True)) if a!=b]
    k,=diff
    assert left[k][:3]==right[k][:3] and left[k][3]==keys[87] and right[k][3]==keys[88]
    for n in (21,24):
        assert [v["method"] for v in scenes[n]]==["TurnTo","WaitForTurn","PlayActionTimeline","Talk","return"]
    # Paths referenced by the actual CUTB files describe scenery, not the current character's territory.
    paths=dict(rc.scan("TerritoryType",[1]))
    cuts={}
    for n,cid,label in [(19,856,"CUT_SCENE_N_01"),(23,857,"CUT_SCENE_N_02")]:
        assert {"PlayCutScene",label}<=set(fn(n).consts) and tab[label]==cid
        assert [v["cutsceneIds"] for v in scenes[n] if v["method"]=="PlayCutScene"]==[[cid]]
        cut=read(u.ROOT/f"data/story/cutscenes/{cid}.json")
        assert Q in cut["playedByQuests"]
        path=(archive/cut["raw"]).resolve()
        assert (archive/"raw/cutb").resolve() in path.parents
        data=path.read_bytes()
        bg,=cut["level"]
        assert data[:4]==b"CUTB" and bg.encode() in data
        zones=sorted(i for i,v in paths.items() if v[0]==bg)
        assert zones==([513,1018,1066] if n==19 else [433])
        cuts[n]=dict(cutscene=cid,raw=cut["raw"],sha256=sha256(data).hexdigest(),offset=data.index(bg.encode()),
                     background=bg,territories=zones)
    return dict(actors=actors,cutscenes=cuts,sameText=[87,88],
                textSha256=sha256(bytes.fromhex(native[87]["Column1RawHex"])).hexdigest(),
                instructionCount=len(left),differentPC=k,dispatch="OPEN")


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    prev,=[r for r in read(H/"duty-post-talk/verified.json")["rows"] if r["quest"]==Q]
    assert (prev["stage"],prev["npc"],prev["level"],prev["scene"]["number"])==(5,1012212,5841298,21)
    meta=read(H/"objective-args/sources.json")[str(Q)]
    file=(archive/meta["raw"]).resolve()
    assert (archive/"raw/luac").resolve() in file.parents
    data=file.read_bytes()
    assert sha256(data).hexdigest()==prev["sha256"]==meta["sha256"]
    reg,finish=rc.script(data)
    assert finish["scene"]==25 and finish["scene"]==prev["finish"]["rewardScene"]
    native=u.native("Quest",{Q})[Q]
    tab=u.params(native,"QuestParams",50,"ScriptArg")
    assert [tab[f"ACTOR{i}"] for i in (1,7,10,11,12,13,14)]==[
        1012776,1012212,1013101,1013227,1012580,1012377,1012337]
    assert native["TargetEnd"]==tab["ACTOR11"]
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert "SEQ_0" not in seqs and seqs["SEQ_5"]==5
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as f:
        line,ref=next((i,r) for i,s in enumerate(f,1) if (r:=json.loads(s))["quest_id"]==Q)
    assert line==1641 and ref["official_server_progression_verified"] is False
    assert meta["sha256"] in ref["callback_source_hashes"]
    for s,npc in [(2,1012212),(5,1012212),(6,1013101),(255,1013227)]:
        step,=[x for x in ref["steps"] if x["sequence"]==s]
        assert any(y.get("actor_id")==npc for y in step["remaining_consumers"])
        if s==6:
            assert any(y["field"]=="TargetTerritoryId" and y["value"]==433 for y in step["remaining_consumers"])
    slots={}
    for s,npc,j in [(2,1012212,13),(3,1012212,16),(5,1012212,20),(6,1013101,21),(6,1012212,22),
                    (255,1013227,23),(255,1012580,24),(255,1012377,25),(255,1012337,26)]:
        m=c.listener(native,ref,s,npc)
        assert m["slot"]==j and m["condition"]==native[f"QuestListenerParams[{j}].VisibleBool"]==(j!=20)
        slots[j]=dict(stage=s,npc=npc,**m)
    assert [i for i in range(64) if native[f"QuestListenerParams[{i}].Listener"]==1012212]==[13,16,20,22]
    for i,stage,level in [(1,2,5841298),(4,5,5841298),(5,6,5858369),(6,255,5865011)]:
        assert native[f"TodoParams[{i}].ToDoCompleteSeq"]==stage and native[f"TodoParams[{i}].ToDoLocation[0]"]==level
        assert meta["arms"][str(i)]["pair"]==["AL",0]
    levels=u.native("Level",{5841298,5858369,5865011,5852706,5853384,5874750,5864726},{"Type","Object","Territory","X","Y","Z"})
    assert [(levels[i]["Object"],levels[i]["Territory"]) for i in (5853384,5874750,5864726)]==[
        (1012377,433),(1012337,433),(1012776,418)]
    names={i:v[0] for i,v in rc.scan("ENpcResident",[0])}
    same=sorted(k for k,v in names.items() if v==names[1012212])
    assert same==[1012212,1012783] and names[1012776]==names[1013227]
    assert not any(kind==8 and obj==1012783 for _,(kind,obj) in rc.scan("Level",[5,6]))
    base={k:[n for n in v if n] for k,v in rc.scan("ENpcBase",list(range(2,34))) if k in same+[1013101,1013227]}
    assert base[1012212]==[592565,Q] and not base[1012783] and Q in base[1013101] and Q in base[1013227]
    events={}
    for key,old,stage6,exitpc in [("IsAcceptEvent","accept",209,265),("IsAnnounce","announce",191,247)]:
        fn=reg[key]
        ops=u.instructions(fn)
        no5=collect_post.branch(fn,5,"ACTOR7",seqs,tab)
        assert no5==prev[old] and no5["pc"] is None and "SEQ_5" not in fn.consts
        assert c.old.selector(ops,176,6)==("SEQ_4",stage6)
        first=collect_post.branch(fn,2,"ACTOR7",seqs,tab)
        guard=collect_post.branch(fn,6,"ACTOR10",seqs,tab)
        assert first["pc"]==125 and guard["pc"]==stage6
        prior=stage6+24
        for pc,after in [(164,170),(prior,exitpc)]:
            assert ops[pc:pc+6]==c.callbacks.plain("ACTOR7",key=="IsAcceptEvent",after,exitpc)
        last=rc.endpoint(fn,seqs,tab,"ACTOR11")
        assert last["stagePC"]==stage6+30
        events[key]=dict(quest2=first,secondary3=164,quest5=no5,quest6=guard,secondary6=prior,finish=last)
    out=dict(quest=Q,raw=meta["raw"],sha256=meta["sha256"],line=line,slots=slots,npcData=base,events=events,
             sameName=same,layout=placement(levels),scenes=scene_evidence(reg,tab),finish=finish,
             open=["SEQ_0","stage5-default-handler","21-or-24","stage6-warp","scene-success"],
             stage5Accepted=False,live=False,registered=False)
    (HERE/"verified.json").write_bytes((json.dumps(out,indent=2,ensure_ascii=False)+"\n").encode())
    print(Q,same,out["scenes"]["differentPC"],out["scenes"]["cutscenes"][23]["territories"],finish,out["open"])


if __name__=="__main__":
    main()
