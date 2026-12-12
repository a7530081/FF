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
A,B=70782,70783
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
from native import SCHEMA,Exh,load_page,read_col

LGB_ONLY={10560923}
OBJECTS={
    1186:{10414065:(8,1048083,281159,42756),
          **{k:(8,1052198+i,288609,47308+88*i) for i,k in enumerate(
              [11040229,11040230,11040232,11040239,11040241,11040243])}},
    1191:{**{k:(8,1052204+i,288610,44852+88*i) for i,k in enumerate(
              [11040491,11040563,11040623,11040793,11040805,11040818,11040822,11040828,11040830])},
          11107551:(8,1052240,288610,45964),11107555:(45,2014476,288610,46052)},
    1207:{10560923:(40,0,283087,180),10414091:(8,1048161,281170,1012)},
    1254:{11041016:(40,0,288615,2584),11053172:(40,0,288615,3500),
          **{k:(8,1052213+i,288615,2904+88*i) for i,k in enumerate(
              [11041018,11041020,11041021,11041022,11041023,11041024])}}}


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
        link={1186:[276487],1191:[276999],1207:[277337],1254:[287933,291343]}[area]
        assert all(sets[k]==area for k in link)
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
                    assert struct.unpack_from("<3I",buf,ref)==(1,12,len(link))
                    assert [num(buf,ref+12+4*i) for i in range(len(link))]==link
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
    h=Exh("QuestDefineClient")
    assert h.variant==2 and h.dsz==8 and list(h.cols)==[(0,0),(7,4)]
    assert sha256(h.raw).hexdigest()==read(SCHEMA/"QuestDefineClient.json")["header_sha256"]
    rows={}
    for page,_ in h.pages:
        for q,offset,_,count,body in load_page("QuestDefineClient",page)[3]:
            if q!=A:continue
            assert count==8
            for i in range(count):
                sub,delta,value=struct.unpack_from(">HII",body,i*10)
                pos=10*count+delta
                key=body[pos:body.index(0,pos)].decode("utf8")
                assert sub==i and key not in tab and i not in rows
                rows[i]=dict(key=key,value=value,offset=offset)
    assert len(rows)==8
    with gzip.open(SCHEMA.parent/"data/rows/questdefineclient.jsonl.gz","rt",encoding="utf8") as f:
        for line,s in enumerate(f,1):
            r=json.loads(s)
            if r["row_id"]!=A:continue
            one=rows[r["subrow_id"]]
            assert r["page_row_offset"]==one["offset"] and r["values"]==[one["key"],one["value"]]
            one["r10Line"]=line
    for r in rows.values():
        assert "r10Line" in r
        tab[r["key"]]=r["value"]
    assert [tab[f"BIND_ACTOR_{i:02d}"] for i in range(11,16)]==[11041020,11041021,11041022,11041023,11041024]
    assert tab["UNLOCK_IMAGE_01"]==1358 and tab["INVIS_ACTOR_01"]==1052240 and tab["LOG_MESSAGE_01"]==43
    return rows


def texts(sheet):
    h=Exh(sheet)
    assert h.cols==[(0,0),(0,4)]
    out={}
    for page,_ in h.pages:
        for idx,offset,_,_,body in load_page(sheet,page)[3]:
            if idx not in (59,64,70):continue
            start=h.dsz+struct.unpack_from(">I",body,4)[0]
            line=body[start:body.index(b"\0",start)].replace(b"\x02\x10\x01\x03",b"\n").decode("utf8")
            out[idx]=(offset,read_col(h,body,0),line)
    return out


def gated(a,pc,sym,flag,miss,end):
    assert c.old.selector(a,pc,3)==(sym,miss)
    assert a[pc+3:pc+21]==[
        ("LOADK",7,3,0),("SELF",8,1,"GetQuestUI8AL"),("MOVE",10,5,0),("CALL",8,3,2),
        ("LE",0,7,8),("JMP",0,pc+11,0),("LOADBOOL",9,0,0),("RETURN",9,2,0),
        ("SELF",9,1,"GetQuestBitFlag8"),("MOVE",11,5,0),("LOADK",12,flag,0),("CALL",9,4,2),
        ("EQ",1,9,False),("JMP",0,pc+18,0),("LOADBOOL",9,0,1),("LOADBOOL",9,1,0),
        ("RETURN",9,2,0),("JMP",0,end,0)]


def topics(t,d,fs,ops,tab,ref,levels):
    step=d["steps"][1]
    assert step["type"]=="unresolved" and step["areaRows"]==[dict(todoIndex=0,rows=[11125603]*3)]
    ids=[1052204,1052205,1052206]
    assert x.links.targets(step)==ids and all(v["levelRow"] is None for v in step["targetEnpc"])
    assert [t[f"TodoParams[0].ToDoLocation[{j}]"] for j in range(3)]==[11125603]*3
    assert t["TodoParams[0].ToDoQty"]==3 and t["TodoParams[0].ToDoCompleteSeq"]==1
    mark=levels[11125603]
    assert [mark[k] for k in ("Type","Territory","Object","Radius")]==[51,1191,0,205]
    order=[r["remaining_consumers"][0]["actor_id"] for r in ref["steps"] if r["sequence"]==1 and r["interaction"]=="Interact"]
    assert order==[1052205,1052204,1052206]
    a,b=(ops[k] for k in GATES)
    assert c.old.selector(a,59,6)==("SEQ_1",95) and c.old.selector(b,59,6)==("SEQ_1",125)
    assert a[62:68]==c.callbacks.plain("ACTOR6",True,68,367)
    gated(a,68,"ACTOR7",2,89,367)
    assert a[89:95]==c.callbacks.plain("ACTOR8",True,367,367)
    assert fs["IsTodoChecked"].consts[261-256]==3
    done=ops["IsTodoChecked"]
    assert done[10]==("EQ",0,2,0) and done[12][3]=="GetQuestUI8AL" and done[15]==("LE",1,261,5)
    assert ops["GetTodoArgs"][13][3]=="GetQuestUI8AL"
    assert ops["OnScene00008"]==ops["OnScene00021"] and ops["OnScene00011"]==ops["OnScene00022"]
    for k,actor,slot,pc1,pc2,other1,other2 in [
        ("ACTOR6",1052204,15,155,185,161,191),("ACTOR8",1052206,16,161,191,367,373)]:
        assert c.listener(t,ref,2,actor)["slot"]==slot
        assert a[pc1:pc1+6]==c.callbacks.plain(k,True,other1,367)
        assert b[pc2:pc2+6]==c.callbacks.plain(k,False,other2,373)
    assert not any(t[f"QuestListenerParams[{i}].Listener"]==1052205 and
                   t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==2 for i in range(64))
    bases=u.native("ENpcBase",set(ids))
    names={r[0]:r[1] for r in read(x.ARCH/"tables/ENpcResident.json")["rows"] if r[0] in ids}
    assert len(set(names.values()))==3
    items=u.native("EventItem",{2003712,2003713,2003714})
    project=read(WORK.parents[1]/"data/story/quests/quests/70782.json")
    assert project["text"]["sheet"]=="quest/052/KinGmg103_05246"
    raw=texts(project["text"]["sheet"])
    display=ops["GetEventItems"]
    assert [display[k][3] for k in (10,31)]==["SEQ_1","SEQ_2"]
    observed=[]
    for j,(level,scene,pc,row,offset,ui) in enumerate([
        (11040491,7,43,59,6528,"BH"),(11040563,9,34,64,7384,"BL"),(11040623,10,55,70,8236,"CH")]):
        npc,key=ids[j],f"ACTOR{j+6}"
        assert bases[npc]["Column2"]==A and tab[key]==npc
        assert c.listener(t,ref,1,npc)["slot"]==j+5
        assert levels[level]["Object"]==npc and levels[level]["Territory"]==1191 and levels[level]["Type"]==8
        distance=math.dist([levels[level][axis] for axis in "XYZ"],[mark[axis] for axis in "XYZ"])
        assert distance<mark["Radius"]
        gated(b,62+j*21,key,j+1,[83,104,373][j],373)
        item=2003712+j
        sym=f"ITEM{j}"
        assert tab[sym]==item and items[item]["Column14"]==A
        assert project["itemsUsed"][j]==dict(instruction=sym,eventItemId=item,name=items[item]["Column0"])
        off,label,line=raw[row]
        assert off==offset and [n for n in ids if names[n] in line]==[npc]
        assert [k for k,v in items.items() if v["Column0"].removeprefix("話題") in line]==[item]
        copy,=[r for r in project["text"]["system"] if r["row"]==row]
        assert label.endswith("_"+copy["key"]) and copy["text"]==line
        sc=ops[f"OnScene{scene:05d}"]
        assert sc[pc-1][3]=="SystemTalk" and sc[pc][3]==label
        for start in (14,35):
            k=start+5*j
            assert display[k][3]==sym and display[k+1][3]=="GetQuestUI8"+ui
        observed.append(dict(npc=npc,slot=5+j,flag=j+1,level=level,area=1191,distance=round(distance,5),
                             sceneHint=scene,systemPC=pc-1,key=copy["key"],row=row,offset=off,item=item,display=ui,
                             acceptPC=[62,68,89][j],acceptChecksCount=j==1,announcePC=62+21*j,obtained="OPEN"))
    assert any(r[3]=="PathWalkOut" for r in ops["OnScene00009"])
    return dict(marker=11125603,qty=3,counter="AL",actors=observed,repeatedScenes=[[8,21],[11,22]],
                laterSlots=[15,16],hintOrder=order,requiredOrder="OPEN")


def exchange(t,d,fs,ops,tab,seqs,ref):
    assert d["steps"][2]["type"]=="unresolved" and x.links.targets(d["steps"][2])==[1048161]
    assert t["TodoParams[1].ToDoLocation[0]"]==10414091 and c.listener(t,ref,2,1048161)["slot"]==8
    assert [r["remaining_consumers"][0]["actor_id"] for r in ref["steps"]
            if r["sequence"]==2 and r["interaction"]=="Interact"]==[1048083,1048161]
    assert not any(t[f"QuestListenerParams[{j}].Listener"]==1048083 for j in range(64))
    assert u.native("ENpcBase",{1048083})[1048083]["Column3"]==131558
    warp=u.native("Warp",{131558})[131558]
    assert (warp["Column0"],warp["Column1"])==(10560923,1207)
    assert tab["ACTOR9"]==1048161
    gates={k:x.post.branch(fs[k],2,"ACTOR9",seqs,tab) for k in GATES}
    a=ops["getNpcTradeItemInfo"]
    assert a[11:17]==[("GETTABLE",6,0,"SEQ_2"),("EQ",0,2,6),("JMP",0,71,0),
                      ("GETTABLE",6,0,"ACTOR9"),("EQ",0,3,6),("JMP",0,86,0)]
    slots=[]
    for i,pc in enumerate([18,35,52]):
        assert a[pc]==("GETTABLE",7,0,f"ITEM{i}") and a[pc+1]==("LOADK",8,1,0)
        assert a[pc+15]==("SETTABLE",5,i+1,6)
        slots.append(dict(slot=i+1,item=tab[f"ITEM{i}"],count=1))
    b=ops["GetNpcTradeItems"]
    assert [b[i][3] for i in (9,12,22,30)]==["SEQ_2","ACTOR9","getNpcTradeItemInfo","getNpcTradeItemInfo"]
    assert b[15]==("LOADK",4,3,0)
    sc=ops["OnScene00012"]
    assert [sc[i][3] for i in (26,34,37,40,46,47)]==["GetQuestSequence","SetNpcTradeItem","getNpcTradeItemInfo",
                                                       "GetBaseId","NpcTrade","NPC_TRADE_INVENTORY_MODE_EVENT"]
    assert sc[29:34]==[("LOADK",5,3,0),("LOADK",6,1,0),("MOVE",7,5,0),("LOADK",8,1,0),("FORPREP",6,11,0)]
    assert sc[45]==("FORLOOP",6,-12,0)
    assert sc[51:]==[("EQ",0,6,1),("JMP",0,55,0),("RETURN",6,2,0),("JMP",0,55,0),("RETURN",0,1,0)]
    return dict(npc=1048161,slot=8,area=1207,level=10414091,scene=12,tradePC=46,items=slots,
                gates=gates,mode="event",result=1,receipt="OPEN",
                travelHint=dict(npc=1048083,level=10414065,area=1186,warp=131558,destination=10560923,
                                destinationLevel=None,required="OPEN"))


def bindings(t,ref,ops,tab,levels,stage,scene,firstSlot,expected):
    sc=ops[f"OnScene{scene:05d}"]
    seen=[(i,tab[sc[i+1][3]]) for i,r in enumerate(sc) if r[3]=="BindCharacter"]
    assert [level for _,level in seen]==expected
    result=[]
    for i,(pc,lid) in enumerate(seen):
        npc=levels[lid]["Object"]
        slot=c.listener(t,ref,stage,npc)["slot"]
        assert slot==firstSlot+i and levels[lid]["Type"]==8
        result.append(dict(pc=pc,npc=npc,level=lid,area=levels[lid]["Territory"],slot=slot))
    return result


def duty(t,d,raw,fs,ops,tab,seqs,ref,levels):
    assert d["steps"][3]["type"]=="talk" and x.links.targets(d["steps"][3])==[1052207]
    assert tab["ACTOR16"]==1052207 and c.listener(t,ref,3,1052207)["slot"]==17
    assert t["TodoParams[2].ToDoLocation[0]"]==11040793
    gates={k:x.post.branch(fs[k],3,"ACTOR16",seqs,tab) for k in GATES}
    cast=bindings(t,ref,ops,tab,levels,3,23,18,[11040805,11040818,11040822,11040828,11040830])
    a=ops["OnScene00023"]
    assert a[74][3]=="InvisibleStandCharacter" and tab[a[75][3]]==1052240
    assert a[92][3]=="CreateCharacter" and tab[a[93][3]]==1047302
    assert a[428][3]=="InstanceDungeonOpenDisplay" and [tab[a[i][3]] for i in (429,430)]==[100,1358]
    _,result=c.director(raw,tab,seqs)
    assert result=={4:dict(pc=6,constant="INSTANCEDUNGEON0",content=100)}
    e,=[r for r in read(H/"duty-dawn-bindings/verified.json")["chains"] if r["quest"]==A]
    assert e["located"] and [e[k] for k in ("stage","cfc","content","slot","instanceZone","eobj",
        "handler","level","zone","arraySlot","guide")]==[4,1008,100,25,1242,2014476,854936,11107555,1191,0,1900859]
    assert u.native("EObj",{2014476})[2014476]["Column9"]==854936
    f,=[s["remaining_consumers"][0]["known_step_fields"] for s in ref["steps"] if s["interaction"]=="Duty"]
    assert f["DutyOptions"]["ContentFinderConditionId"]==1008 and f["TerritoryId"]==1191
    assert not any(s["sequence"]==5 for s in ref["steps"])
    for stage,event,slot,level,area in [(4,5010000,25,11041012,1242),(5,5020000,33,11041072,1254)]:
        assert c.listener(t,ref,stage,event)["slot"]==slot
        assert [levels[level][k] for k in ("Type","Object","Territory")]==[51,0,area]
        assert t[f"TodoParams[{stage-1}].ToDoLocation[0]"]==level
    r,=[v for v in read(H/"duty-objective-roles/verified.json")["rows"] if v["cfc"]==1008]
    ids=[z["text"] for z in r["objectives"]]
    assert ids==list(range(40900,40906)) and r["candidate"]==[13610,17996] and r["todo"]==87
    assert r["binding"]==[A,4,100,1242]
    for scene,cut in [(14,3523),(38,3524)]:
        a=ops[f"OnScene{scene:05d}"]
        assert a[2][3]=="PlayCutScene" and tab[a[3][3]]==cut
    assert tab["TERRITORYTYPE0"]==1254
    assert ops["IsAcceptEvent"][284:307]==[
        ("GETTABLE",7,0,"SEQ_5"),("EQ",0,6,7),("JMP",0,323,0),
        ("GETTABLE",7,0,"BASE_ID_TERRITORY_TYPE"),("EQ",0,3,7),("JMP",0,311,0),
        ("GETTABLE",7,0,"OBJ_KIND_PC"),("EQ",0,2,7),("JMP",0,308,0),
        ("SELF",7,0,"GetCurrentTerritoryType"),("CALL",7,2,2),("GETTABLE",8,0,"TERRITORYTYPE0"),
        ("EQ",0,7,8),("JMP",0,367,0),("SELF",8,1,"GetQuestBitFlag8"),("MOVE",10,5,0),
        ("LOADK",11,1,0),("CALL",8,4,2),("EQ",1,8,False),("JMP",0,305,0),
        ("LOADBOOL",8,0,1),("LOADBOOL",8,1,0),("RETURN",8,2,0)]
    assert ops["IsAnnounce"][317:323]==c.callbacks.plain("BASE_ID_TERRITORY_TYPE",True,323,373)
    assert tab["ACTOR22"]==1052240 and [c.listener(t,ref,i,1052240)["slot"] for i in (3,4,5,255)]==[23,32,34,41]
    assert ops["IsAnnounce"][323:329]==c.callbacks.plain("ACTOR22",False,373,373)
    ask=ops["OnScene00046"]
    assert ask[18][3]=="YesNo" and ask[21]==("EQ",0,3,False) and ask[23][3]=="CancelEventScene"
    return dict(contact=dict(npc=1052207,slot=17,level=11040793,area=1191,conditions=gates,bindings=cast,
                             hide=1052240,create=1047302,sceneHint=23),
                entry=e,range=11041012,objectives=ids,candidate=r["candidate"],screen=1358,
                movies={14:3523,38:3524},arrival=dict(stage=5,slot=33,range=11041072,area=1254,bitClear=1),
                reentryHint=dict(npc=1052240,area=1191,level=11107551,scene=46,required="OPEN"))


def report(t,d,raw,fs,ops,tab,seqs,ref):
    assert t["TargetEnd"]==tab["ACTOR24"]==1052213
    assert c.listener(t,ref,255,1052213)["slot"]==35
    assert t["TodoParams[5].ToDoLocation[0]"]==11041018 and x.links.targets(d["steps"][-1])==[1052213]
    ends={k:x.rc.endpoint(fs[k],seqs,tab,"ACTOR24") for k in GATES}
    assert [ends[k]["stagePC"] for k in GATES]==[323,329] and all(z["needsZero"] for z in ends.values())
    _,paid=x.rc.script(raw)
    assert [paid[k] for k in ("scene","rewardPC","completePC","skipPC")]==[40,75,81,97]
    assert ops["OnScene00040"][86][3]=="SystemTalk"
    assert d["rewards"]["gil"]==t["GilReward"]==3261 and not d["rewards"]["items"] and not t["OtherReward"]
    assert t["ItemRewardType"]==1
    ids=[41757,41761,41768,41769]
    assert [t[f"OptionalItemReward[{i}]"] for i in range(5)]==ids+[0]
    items=c.terms.rows("Item",["Name","CanBeHq"],set(ids))
    prev,=[v for v in read(H/"duty-reward-quality/verified.json")["rows"] if v["id"]==A]
    assert prev["gil"]==3261 and not prev["items"]
    optional=d["rewards"]["optionalItems"]
    assert len(optional)==len(prev["optionalItems"])==4
    for i,key in enumerate(ids):
        assert t[f"OptionalItemCountReward[{i}]"]==1 and t[f"OptionalItemStainReward[{i}]"]==0
        assert not t[f"OptionalItemIsHQReward[{i}]"] and not items[key]["CanBeHq"]
        assert optional[i]==dict(itemId=key,name=items[key]["Name"],count=1,hq=False)
        assert prev["optionalItems"][i]==dict(item=key,count=1,hq=False)
    return dict(npc=1052213,level=11041018,slot=35,area=1254,conditions=ends,reward=paid,gil=3261,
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
    levels=u.native("Level",{11125603,11041012,11041072,11171659}|{k for d in OBJECTS.values() for k in d},
                    {"Type","Object","Territory","X","Y","Z","Radius"})
    out={}
    for q,issuer,lid,offerPC,acceptPC in [(A,1052202,11040241,3,72),(B,1052217,11041023,3,117)]:
        t,d=tc[q],defs[q]
        assert not d["enabled"] and d["requirements"]["previous"]==[q-1]
        assert t["PreviousQuest[0]"]==q-1 and not t["PreviousQuest[1]"] and t["PreviousQuestJoin"]==1
        assert t["ClassJobLevel[0]"]==d["level"]==100 and t["ClassJobCategory0"]==142 and t["Expansion"]==5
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
            rec["bindings"]=bindings(t,ref,ops,tab,levels,0,1,0,[11041018,11041020,11041021,11041022,11041024])
            assert c.listener(t,ref,1,2014471)["slot"]==6 and t["TodoParams[0].ToDoLocation[0]"]==11171659
            assert [levels[11171659][k] for k in ("Object","Territory","Type")]==[0,1254,51]
            rec["following"]=dict(eobj=2014471,slot=6,range=11171659,area=1254,dispatch="OPEN")
            continue
        rec["supplemental"]=supplemental(tab)
        rec["bindings"]=bindings(t,ref,ops,tab,levels,0,1,0,[11040229,11040230,11040232,11040239,11040243])
        rec["topics"]=topics(t,d,fs,ops,tab,ref,levels)
        rec["exchange"]=exchange(t,d,fs,ops,tab,seqs,ref)
        rec["duty"]=duty(t,d,raw,fs,ops,tab,seqs,ref,levels)
        rec["report"]=report(t,d,raw,fs,ops,tab,seqs,ref)
        rec["report"]["bindings"]=bindings(t,ref,ops,tab,levels,255,40,36,[11041020,11041021,11041022,11041023,11041024])
    return dict(live=False,enabled=False,dispatch="OPEN",quests=out,layout=layout(levels))


if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    data=collect()
    (HERE/"verified.json").write_bytes((json.dumps(data,ensure_ascii=False,indent=2)+"\n").encode())
    q=data["quests"][A]
    print(list(data["quests"]),[(v["sceneHint"],v["row"],v["item"]) for v in q["topics"]["actors"]],
          q["exchange"]["tradePC"],q["duty"]["entry"]["cfc"],q["report"]["reward"]["scene"],data["dispatch"])
