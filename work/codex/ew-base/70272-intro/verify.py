"""Read the TC tables and registered callback instructions only. No game code is executed."""
from hashlib import sha256
import importlib.util
from pathlib import Path
import gzip
import json
import struct
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
H=WORK/"expansion-handoff"
A,B=70272,70273
import math


def module(name,path):
    s=importlib.util.spec_from_file_location(name,WORK/path)
    m=importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


x=module("sources","sb-base/68005-intro/verify.py")
local=module("placement","hw-base/multi-talk-placements/collect.py")
c,u,read=x.c,x.u,x.read
GATES=("IsAcceptEvent","IsAnnounce")


sys.path.insert(0,str(WORK/"systems/solo-round2"))
from native import SCHEMA,Exh,load_page

LGB_ONLY={9842559,9842560,9842561,9842562,9387215,9171549}
OBJECTS={
    1161:{9842198:(45,2013358,273903,108),9903525:(40,0,274991,568),
          9842216:(8,1045397,273906,968),9842217:(8,1045398,273906,1056),9842218:(8,1045399,273906,1144)},
    963:{9160179:(8,1039602,266100,47788),9332113:(8,1043847,268749,49756),9387215:(40,0,269409,51516),
         9836193:(8,1045400,273832,54252),9836195:(8,1045401,273832,54340),9836196:(8,1045402,273832,54428),
         9836197:(8,1045403,273832,54516),9171545:(8,1042488,266284,67532),9171549:(8,1042513,266284,67824)},
    956:{9842543:(8,1045407,273911,71120),9842545:(8,1045408,273911,71208),9842546:(8,1045409,273911,71296),
         9842556:(8,1045410,273911,71384),10011076:(8,1045766,273911,71912),
         **{9842558+i:(8,1045412+i,273911,71472+88*i) for i in range(5)}},
    962:{8929174:(8,1038588,262571,1716),8929010:(40,0,262710,52644),
         **{9837543+i:(8,1045404+i,273843,71060+88*i) for i in range(3)},
         **{9837546+i:(8,1045417+i,273843,71324+88*i) for i in range(5)},
         9837804:(45,2013359,273843,71764),9837805:(40,0,273843,71832),10065559:(40,0,273843,72152)}}


def layout(levels):
    assert not LGB_ONLY.intersection(levels)
    out={}
    num=local.u32
    for area,t in c.terms.rows("TerritoryType",["Bg"],set(OBJECTS)).items():
        base="bg/"+t["Bg"]
        lvb,_=local.archives.read(base+".lvb")
        header=20+num(lvb,32)
        first=header+num(lvb,header)
        sets={num(lvb,first+28*i+4):num(lvb,first+28*i+16) for i in range(num(lvb,header+4))}
        link={1161:267946,963:256915,956:257097,962:257034}[area]
        assert sets[link]==area
        name=base.rsplit("/",1)[0]+"/planevent.lgb"
        table=20+num(lvb,40)
        assert name in [local.cstr(lvb,table+num(lvb,table+4*i)) for i in range(num(lvb,44))]
        buf,_=local.archives.read(name)
        objs=[]
        for group in local.parse(buf,True)["groups"]:
            for layer in group["layers"]:
                ref=layer["at"]+num(buf,layer["at"]+20)
                for v in layer.get("objects",[]):
                    k=v["id"]
                    if k not in OBJECTS[area]:continue
                    kind,obj,lid,off=OBJECTS[area][k]
                    assert layer["id"]==lid and v["at"]==off
                    assert struct.unpack_from("<4I",buf,ref)==(1,12,1,link)
                    assert (num(buf,off),num(buf,off+4))==(kind,k)
                    if kind in (8,45):assert num(buf,off+48)==obj
                    if k in levels:
                        assert [levels[k][s] for s in ("Type","Object","Territory")]==[kind,obj,area]
                        xyz=struct.unpack_from("<3f",buf,off+12)
                        assert max(abs(levels[k][axis]-z) for axis,z in zip("XYZ",xyz))<0.01
                    else:assert k in LGB_ONLY
                    objs.append(dict(instance=k,level=None if k in LGB_ONLY else k,type=kind,base=obj,layer=lid,offset=off))
        assert sorted(v["instance"] for v in objs)==sorted(OBJECTS[area])
        out[area]=dict(file=name,sha256=sha256(buf).hexdigest(),layerSet=link,objects=objs)
    assert set(out)==set(OBJECTS)
    return out


def supplemental(tab):
    # Quest's 50 slots end at LOC_ACTOR_05. Resolve the extra raw, variable-width subrows separately.
    h=Exh("QuestDefineClient")
    assert h.variant==2 and h.dsz==8 and list(h.cols)==[(0,0),(7,4)]
    assert sha256(h.raw).hexdigest()==read(SCHEMA/"QuestDefineClient.json")["header_sha256"]
    rows={}
    for page,_ in h.pages:
        for q,offset,_,count,body in load_page("QuestDefineClient",page)[3]:
            if q!=A:continue
            assert offset==4182 and count==16
            for i in range(count):
                sub,delta,value=struct.unpack_from(">HII",body,i*10)
                pos=10*count+delta
                key=body[pos:body.index(0,pos)].decode("utf8")
                assert sub==i and key not in tab and i not in rows
                rows[i]=dict(key=key,value=value,offset=offset)
    assert len(rows)==16 and len(tab)==50
    with gzip.open(SCHEMA.parent/"data/rows/questdefineclient.jsonl.gz","rt",encoding="utf8") as f:
        for line,s in enumerate(f,1):
            r=json.loads(s)
            if r["row_id"]!=A:continue
            i=r["subrow_id"]
            one=rows[i]
            assert line==126+i and r["page_row_offset"]==one["offset"]
            assert r["values"]==[one["key"],one["value"]]
            one["r10Line"]=line
    for i,r in rows.items():
        assert "r10Line" in r
        tab[r["key"]]=r["value"]
    assert [tab[f"BIND_ACTOR_{i:02d}"] for i in range(1,12)]==[
        9842217,9842218,9836196,9836197,9837543,9837544,9837545,10011076,9837547,9837548,9837550]
    assert [tab[k] for k in ("INVIS_ACTOR1","INVIS_ACTOR2","LOC_ACTION_01","LOC_ACTION_02","LOC_ACTOR_06")]==[
        1042488,1042513,6231,4674,1038067]
    return rows


def cast(t,ref,ops,tab,levels,nextQuest=False):
    # Ordered uses, not a set. Some hidden or temporary actors deliberately recur.
    todo=[(0,1,[0,1],[],[])] if nextQuest else [
        (0,1,[0,1],[],[]),
        (1,5,[],[1045400,1042488,1042513],[1043611,1043611,1042980]),
        (2,7,[6,7],[],[]),(3,10,[9,10,11],[],[]),
        (4,16,[],[1045408,1045409,1045410],[1043611,1042980,1043611,1042980,1026570]),
        (5,21,[23],[1045413],[1043611,1043611,1042980,1026570,1015833,1039161,1038067]),
        (255,39,[36,37,38],[],[])]
    reverse={v[1]:k for area in OBJECTS.values() for k,v in area.items() if v[0]==8}
    result={}
    for stage,scene,slots,hidden,created in todo:
        a=ops[f"OnScene{scene:05d}"]
        def calls(method):
            return [(i,tab[a[i+1][3]]) for i,v in enumerate(a) if v[3]==method]
        bd=calls("BindCharacter")
        assert len(bd)==len(slots) and [v for i,v in calls("InvisibleStandCharacter")]==hidden
        assert [v for i,v in calls("CreateCharacter")]==created
        bindings=[]
        for (pc,lid),slot in zip(bd,slots,strict=True):
            npc=levels[lid]["Object"]
            assert c.listener(t,ref,stage,npc)["slot"]==slot and levels[lid]["Type"]==8
            bindings.append(dict(pc=pc,npc=npc,level=lid,slot=slot,area=levels[lid]["Territory"]))
        result[scene]=dict(bindings=bindings,created=created,
                           hidden=[dict(npc=n,instance=reverse[n],level=reverse[n] if reverse[n] in levels else None)
                                   for n in hidden])
    return result


def first(t,tab,ops,ref,levels,scenes):
    assert tab["ACTOR3"]==1043847 and c.listener(t,ref,0,1043847)["slot"]==2
    assert tab["POPRANGE0"]==9903525 and tab["TERRITORYTYPE0"]==1161
    assert ops["IsAcceptEvent"][41][3]=="ACTOR3" and ops["IsAcceptEvent"][44][3]=="GetQuestUI8AL"
    assert ops["IsAnnounce"][41:47]==c.callbacks.plain("ACTOR3",False,379,379)
    assert ops["OnScene00004"][18][3]=="YesNo" and ops["OnScene00004"][22]==("JMP",0,34,0)
    assert ops["OnScene00004"][34]==("RETURN",3,2,0)
    gate=u.native("EObj",{2013358})[2013358]
    assert gate["Column9"]==131524
    warp=u.native("Warp",{131524})[131524]
    assert (warp["Column0"],warp["Column1"])==(9387215,963)
    assert 9387215 not in levels
    ask,=[s["text"] for s in scenes[4] if s["kind"]=="yes_no"]
    assert "房間" in ask and "拉札漢" in warp["Column11"] and ask!=warp["Column11"]
    assert not any(t[f"QuestListenerParams[{j}].Listener"]==2013358 for j in range(64))
    assert [v["remaining_consumers"][0]["actor_id"] for v in ref["steps"] if v["sequence"]==1]==[2013358,1039602]
    return dict(room=1161,member=1043847,memberSlot=2,memberLevel=9332113,memberArea=963,enterHint=4,
                popRange=9903525,exitObject=2013358,exitLevel=9842198,exitWarp=131524,exitArea=963,
                destinationInstance=9387215,destinationLevel=None,dispatch="OPEN")


def contacts(t,d,fs,ops,tab,seqs,ref,levels):
    targets=[]
    for stage,index,slot,lid,area,hint,npc in [(1,4,3,9160179,963,5,1039602),(2,6,5,9836195,963,7,1045401),
            (3,9,8,8929174,962,10,1038588),(4,13,12,9842543,956,16,1045407),
            (5,18,17,9842558,956,21,1045412),(6,24,24,9837546,962,29,1045417)]:
        k=f"ACTOR{index}"
        step=d["steps"][stage]
        assert tab[k]==npc and c.listener(t,ref,stage,npc)["slot"]==slot and x.links.targets(step)==[npc]
        assert [levels[lid][col] for col in ("Type","Object","Territory")]==[8,npc,area]
        mark=9842563 if stage==5 else lid
        assert t[f"TodoParams[{stage-1}].ToDoLocation[0]"]==mark and t[f"TodoParams[{stage-1}].ToDoQty"]==1
        assert step["areaRows"][0]["rows"]==[mark]
        assert step["type"]==("unresolved" if stage in (2,5) else "talk")
        assert any(s["sequence"]==stage and s["interaction"]=="Interact" and
                   s["remaining_consumers"][0]["actor_id"]==npc for s in ref["steps"])
        conditions={key:x.post.branch(fs[key],stage,k,seqs,tab) for key in GATES}
        targets.append(dict(stage=stage,type=step["type"],npc=npc,slot=slot,area=area,level=lid,
                            marker=mark,sceneHint=hint,conditions=conditions))
    assert d["steps"][2]["targetEnpc"][0]["levelRow"]==9836195
    assert d["steps"][5]["targetEnpc"][0]["levelRow"] is None
    bases=u.native("ENpcBase",{1045401,1045412,1045766})
    assert all(r["Column2"]==A for r in bases.values())
    mark=levels[9842563]
    assert [mark[k] for k in ("Type","Object","Territory","Radius")]==[51,0,956,304]
    def dist(a,b):
        return round(math.dist([levels[a][k] for k in "XYZ"],[levels[b][k] for k in "XYZ"]),6)
    targets[4].update(distanceToMarker=dist(9842558,9842563),distanceToBoundActor=dist(9842558,10011076))
    assert levels[10011076]["Object"]==1045766 and tab["BIND_ACTOR_08"]==10011076
    a=ops["OnScene00010"]
    assert a[73][3]=="YesNo" and a[79:83]==[("EQ",0,6,False),("JMP",0,83,0),
                                                   ("SELF",7,0,"CancelEventScene"),("CALL",7,2,1)]
    a=ops["OnScene00021"]
    assert [tab[a[i][3]] for i in (1150,1155)]==[70176,70296]
    assert a[1152:1154]==[("EQ",0,14,True),("JMP",0,1167,0)]
    assert a[1157:1159]==[("EQ",0,14,False),("JMP",0,1167,0)]
    assert a[1159][3]=="Talk" and a[1162][3].endswith("FOURCHENAULT_100_168")
    assert a[1167][3]=="PlayActionTimeline"
    for scene in (25,27):assert ops[f"OnScene{scene:05d}"]==[("RETURN",0,1,0)]
    return targets


def duty(t,d,raw,fs,ops,tab,seqs,ref,levels):
    _,result=c.director(raw,tab,seqs)
    assert result=={7:dict(pc=6,constant="INSTANCEDUNGEON0",content=90)}
    e,=[r for r in read(H/"duty-dawn-bindings/verified.json")["chains"] if r["quest"]==A]
    assert e["located"] and [e[k] for k in ("stage","cfc","content","slot","instanceZone","eobj",
        "handler","level","zone","arraySlot","guide")]==[7,822,90,28,1126,2013359,854675,9837804,962,0,1900831]
    assert u.native("EObj",{2013359})[2013359]["Column9"]==854675
    f,=[s["remaining_consumers"][0]["known_step_fields"] for s in ref["steps"] if s["interaction"]=="Duty"]
    assert f["DutyOptions"]["ContentFinderConditionId"]==822 and not f["DutyOptions"]["Enabled"]
    assert not any(s["sequence"]==8 for s in ref["steps"])
    for stage,event,slot,level,area in [(7,5010000,28,9904791,1126),(8,5020000,34,9837807,962)]:
        assert c.listener(t,ref,stage,event)["slot"]==slot
        assert [levels[level][k] for k in ("Type","Object","Territory")]==[51,0,area]
        assert t[f"TodoParams[{stage-1}].ToDoLocation[0]"]==level
        assert d["steps"][stage]["type"]=="unresolved"
    assert not t["QuestListenerParams[34].ConditionBool"] and not t["QuestListenerParams[34].VisibleBool"]
    r,=[v for v in read(H/"duty-objective-roles/verified.json")["rows"] if v["cfc"]==822]
    ids=[z["text"] for z in r["objectives"]]
    assert ids==list(range(36600,36606)) and r["candidate"]==[12334,16042] and r["todo"]==64
    assert r["binding"]==[A,7,90,1126]
    for scene,pc,cut in [(11,4,3051),(28,4,3052),(38,12,3053)]:
        a=ops[f"OnScene{scene:05d}"]
        assert a[pc][3]=="PlayCutScene" and tab[a[pc+1][3]]==cut
    a=ops["OnScene00029"]
    assert a[22][3]=="ScreenImage" and tab[a[23][3]]==1173
    assert a[30][3]=="LogMessageContentOpen" and tab[a[31][3]]==90
    assert tab["TERRITORYTYPE1"]==962
    assert ops["IsAcceptEvent"][350:373]==[
        ("GETTABLE",7,0,"SEQ_8"),("EQ",0,6,7),("JMP",0,377,0),
        ("GETTABLE",7,0,"BASE_ID_TERRITORY_TYPE"),("EQ",0,3,7),("JMP",0,403,0),
        ("GETTABLE",7,0,"OBJ_KIND_PC"),("EQ",0,2,7),("JMP",0,374,0),
        ("SELF",7,0,"GetCurrentTerritoryType"),("CALL",7,2,2),("GETTABLE",8,0,"TERRITORYTYPE1"),
        ("EQ",0,7,8),("JMP",0,403,0),("SELF",8,1,"GetQuestBitFlag8"),("MOVE",10,5,0),
        ("LOADK",11,1,0),("CALL",8,4,2),("EQ",1,8,False),("JMP",0,371,0),
        ("LOADBOOL",8,0,1),("LOADBOOL",8,1,0),("RETURN",8,2,0)]
    assert ops["IsAnnounce"][347:353]==c.callbacks.plain("BASE_ID_TERRITORY_TYPE",True,379,379)
    return dict(entry=e,range=9904791,objectives=ids,candidate=r["candidate"],screen=1173,openScene=29,
                movies={11:3051,28:3052,38:3053},arrival=dict(stage=8,slot=34,range=9837807,area=962,bitClear=1))


def report(t,d,raw,fs,ops,tab,seqs,ref):
    assert t["TargetEnd"]==tab["ACTOR27"]==1045420
    assert [c.listener(t,ref,stage,1045420)["slot"] for stage in (6,7,255)]==[27,32,35]
    assert t["TodoParams[8].ToDoLocation[0]"]==9837549 and x.links.targets(d["steps"][-1])==[1045420]
    ends={k:x.rc.endpoint(fs[k],seqs,tab,"ACTOR27") for k in GATES}
    assert [ends[k]["stagePC"] for k in GATES]==[377,353] and all(z["needsZero"] for z in ends.values())
    _,paid=x.rc.script(raw)
    assert [paid[k] for k in ("scene","rewardPC","completePC","skipPC")]==[39,81,87,146]
    assert ops["OnScene00039"][133][3]=="SystemTalk"
    assert d["rewards"]["gil"]==t["GilReward"]==6276 and not d["rewards"]["items"] and not t["OtherReward"]
    assert t["ItemRewardType"]==1
    ids=[33917,33921,33928,33929]
    assert [t[f"OptionalItemReward[{i}]"] for i in range(5)]==ids+[0]
    items=c.terms.rows("Item",["Name","CanBeHq"],set(ids))
    prev,=[v for v in read(H/"duty-reward-quality/verified.json")["rows"] if v["id"]==A]
    assert prev["gil"]==6276 and not prev["items"]
    optional=d["rewards"]["optionalItems"]
    assert len(optional)==len(prev["optionalItems"])==4
    for i,key in enumerate(ids):
        assert t[f"OptionalItemCountReward[{i}]"]==1 and t[f"OptionalItemStainReward[{i}]"]==0
        assert not t[f"OptionalItemIsHQReward[{i}]"] and not items[key]["CanBeHq"]
        assert optional[i]==dict(itemId=key,name=items[key]["Name"],count=1,hq=False)
        assert prev["optionalItems"][i]==dict(item=key,count=1,hq=False)
    return dict(npc=1045420,level=9837549,slot=35,area=962,conditions=ends,reward=paid,gil=6276,
                optional=optional,stain=0,paid=False)


def collect():
    defs={q["questId"]:q for fp in sorted(HERE.parent.glob("*definitions*/*definitions.patch"))
          for q in x.links.added_json(fp)["quests"] if q["questId"] in (A,B)}
    meta=read(H/"objective-args/sources.json")
    tc=u.native("Quest",{A,B})
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert seqs["SEQ_FINISH"]==255 and "SEQ_0" not in seqs
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as fd:
        refs={r["quest_id"]:(i,r) for i,s in enumerate(fd,1) if (r:=json.loads(s))["quest_id"] in tc}
    levels=u.native("Level",{9842563,9904791,9837807,9023112}|{k for d in OBJECTS.values() for k in d},
                    {"Type","Object","Territory","X","Y","Z","Radius"})
    out={}
    for q,issuer,lid,offerPC,acceptPC in [(A,1045397,9842216,0,113),(B,1045420,9837549,3,109)]:
        t,d=tc[q],defs[q]
        assert not d["enabled"] and d["requirements"]["previous"]==[q-1]
        assert t["PreviousQuest[0]"]==q-1 and not t["PreviousQuest[1]"] and t["PreviousQuestJoin"]==1
        assert t["ClassJobLevel[0]"]==d["level"]==90 and t["ClassJobCategory0"]==142 and t["Expansion"]==4
        src=meta[str(q)]
        path=(x.ARCH/src["raw"]).resolve()
        assert (x.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
        raw=path.read_bytes()
        line,ref=refs[q]
        assert line==q-65535 and not ref["official_server_progression_verified"]
        assert sha256(raw).hexdigest()==src["sha256"] in ref["callback_source_hashes"]
        assert any(r["interaction"]=="AcceptQuest" and r["remaining_consumers"][0]["actor_id"]==issuer for r in ref["steps"])
        fs=x.registered(raw)
        ops={k:u.instructions(f) for k,f in fs.items()}
        tab=u.params(t,"QuestParams",50,"ScriptArg")
        assert t["IssuerStart"]==tab["ACTOR0"]==issuer and t["IssuerLocation"]==lid
        assert x.links.targets(d["steps"][0])==[issuer] and ops["OnScene00000"][offerPC][3]=="QuestOffer"
        assert ops["OnScene00001"][acceptPC][3]=="QuestAccepted"
        assert not any(t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==0 and
                       t[f"QuestListenerParams[{i}].Listener"]==issuer for i in range(64))
        gates={k:x.post.branch(fs[k],0,"ACTOR0",seqs,tab) for k in GATES}
        rec=out[q]=dict(raw=src["raw"],sha256=src["sha256"],r10Line=line,previous=q-1,issuer=issuer,slot=None,
                        level=lid,area=levels[lid]["Territory"],conditions=gates,offerPC=offerPC,acceptScene=1,acceptPC=acceptPC)
        if q==B:
            rec["cast"]=cast(t,ref,ops,tab,levels,True)
            assert c.listener(t,ref,1,1040824)["slot"]==2 and t["TodoParams[0].ToDoLocation[0]"]==9023112
            assert [levels[9023112][k] for k in ("Object","Territory","Type")]==[1040824,958,8]
            rec["following"]=dict(npc=1040824,slot=2,level=9023112,area=958)
            continue
        rec["supplemental"]=supplemental(tab)
        scenes={s["scene"]:s["steps"] for s in read(WORK.parents[1]/"data/story/scenes/70272.json")["scenes"]}
        rec["cast"]=cast(t,ref,ops,tab,levels)
        rec["room"]=first(t,tab,ops,ref,levels,scenes)
        rec["contacts"]=contacts(t,d,fs,ops,tab,seqs,ref,levels)
        rec["duty"]=duty(t,d,raw,fs,ops,tab,seqs,ref,levels)
        rec["report"]=report(t,d,raw,fs,ops,tab,seqs,ref)
    return dict(live=False,enabled=False,dispatch="OPEN",quests=out,layout=layout(levels))


if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    data=collect()
    (HERE/"verified.json").write_bytes((json.dumps(data,ensure_ascii=False,indent=2)+"\n").encode())
    q=data["quests"][A]
    print(list(data["quests"]),len(q["supplemental"]),q["contacts"][4]["distanceToMarker"],
          [v["itemId"] for v in q["report"]["optional"]],data["dispatch"])
