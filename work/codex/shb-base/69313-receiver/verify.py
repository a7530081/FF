"""Re-read TC 69313 post-duty evidence, including the actor split in 2385. Never run game scripts."""
from hashlib import sha256
import gzip
import importlib.util
import json
import math
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
W=HERE.parents[1]
H=W/"expansion-handoff"
Q=69313
NEXT=69314


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,H/path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


contact=load("contacts","contact-receivers/verify.py")
intro=load("intro","contact-duty-intro/verify.py")
post=load("post","duty-post-talk/collect_post.py")
from exdio import Exh,load_page,read_col
rc=contact.rc
links=contact.links
p=contact.c
src=p.src
read=src.read
rows=p.terms.rows
XYZ=intro.xyz
POINTS={5:("ACTOR23",1033850,8370893,813,33),6:("ACTOR25",1033852,8370897,813,36),
        255:("ACTOR27",1033854,8370815,819,40)}


def dialogue(key):
    h=Exh(key)
    return {i:(read_col(h,b,0),read_col(h,b,1)) for pg,_ in h.pages for i,_,_,_,b in load_page(key,pg)[3]}


def raw_script(meta,ref):
    target=(p.branch.ARCHIVE/meta["raw"]).resolve()
    assert (p.branch.ARCHIVE/"raw/luac").resolve() in target.parents and target.suffix==".luac"
    raw=target.read_bytes()
    assert sha256(raw).hexdigest()==meta["sha256"] and meta["sha256"] in ref["callback_source_hashes"]
    return raw


def route(levels):
    refs={}
    with gzip.open(p.branch.ROUTES,"rt",encoding="utf8") as f:
        for line,s in enumerate(f,1):
            if line not in (3778,3779):continue
            r=json.loads(s)
            assert r["quest_id"]==line+65535 and r["official_server_progression_verified"] is False
            refs[r["quest_id"]]=r
    fixed=p.branch.ROUTES.with_name("native_fixed_reward_cases.jsonl.gz")
    with gzip.open(fixed,"rt",encoding="utf8") as f:
        case=json.loads(next(s for i,s in enumerate(f,1) if i==7114))
    assert case["quest_id"]==Q and case["kind"]=="fixed_reward_switch" and case["item_reward_type"]==1
    assert case["native_matches_portable"] and not case["native_display_items"]
    assert not case["portable"]["items"] and not case["portable"]["required_items"]
    points=[]
    with gzip.open(intro.local.R10,"rt",encoding="utf8") as f:
        for line,s in enumerate(f,1):
            if not 19228<=line<=19231:continue
            r=json.loads(s)
            quest,stage=[(Q,5),(Q,6),(Q,255),(NEXT,0)][line-19228]
            assert r["quest_id"]==quest and r["sequence_value"]==stage and r["runtime_verified"] is False
            assert r["client_waypoint_is_not_server_trigger_volume"] is True
            _,actor,level,area,_=POINTS[stage or 255]
            step=r["step"]
            hint,=[x for x in refs[quest]["steps"] if x["sequence"]==stage]
            assert step["DataId"]==actor and step["TerritoryId"]==area
            assert [a["actor_id"] for a in hint["remaining_consumers"] if a.get("actor_id")]==[actor]
            assert hint["interaction"]==step["InteractionType"]=={5:"Interact",6:"Interact",255:"CompleteQuest",0:"AcceptQuest"}[stage]
            distance=math.dist(XYZ(levels[level]),XYZ(step["Position"]))
            assert distance<.05
            points.append(dict(quest=quest,stage=stage,line=line,level=level,distance=round(distance,5)))
            if quest==NEXT:
                choice,=[v for v in hint["remaining_consumers"] if v["field"]=="DialogueChoices"]
                assert choice["value"]==step["DialogueChoices"]
    assert len(points)==4
    return refs,points,choice["value"]


def scenes(reg,tab,texts):
    direct=src.instructions
    scene=lambda i:direct(reg[f"OnScene{i:05}"])
    for i,indices,ids in [(35,[12,18,24,38],[91,92,93,94]),(42,[17,32,38],[127,128,129])]:
        inst=scene(i)
        for pc,key in zip(indices,ids,strict=True):
            assert inst[pc-3]==("SELF",3,2,"Talk") and inst[pc]==("GETTABLE",7,0,texts[key][0])
            assert "_MYSTERYVOICE_" in texts[key][0] and texts[key][1]
    assert scene(42)[58:62]==[("SELF",5,0,"SystemTalk"),("GETTABLE",7,0,texts[130][0]),
                              ("LOADBOOL",8,1,0),("CALL",5,4,1)]
    assert scene(40)==[("RETURN",0,1,0)]
    assert scene(38)[2:5]==[("SELF",3,0,"PlayCutScene"),("GETTABLE",5,0,"NCUT_LUCKMI10750"),("CALL",3,3,1)]
    assert [i for i in range(44) if "NCUT_LUCKMI10750" in reg[f"OnScene{i:05}"].consts]==[38]
    assert not any("LOC_BIND_SOLDIER" in f.consts or "POPRANGE2" in f.consts for f in reg.values())
    for i in (35,38,42):
        assert not {"CancelEventScene","YesNo","Menu"}&set(reg[f"OnScene{i:05}"].consts)
    tc=src.native("Cutscene",{2385})[2385]
    assert tab["NCUT_LUCKMI10750"]==2385 and tc["Column0"]=="ex3/luckmi/luckmi10750/luckmi10750"
    trace=read(src.ROOT/"data/story/cutscenes/2385.json")
    assert trace["cutb"]=="cut/"+tc["Column0"]+".cutb" and trace["playedByQuests"]==[Q]
    assert trace["defines"]==["NCUT_LUCKMI10750"] and trace["questSheetRef"]==["quest/037/LucKmi107_03777"]
    assert trace["level"]==[rows("TerritoryType",["Bg"],{813})[813]["Bg"]]
    target=(p.branch.ARCHIVE/trace["raw"]).resolve()
    assert (p.branch.ARCHIVE/"raw/cutb").resolve() in target.parents
    raw=target.read_bytes()
    assert len(raw)==trace["bytes"]==372569
    lines=[a for a in trace["lines"] if (a.get("cutbSpeaker") or {}).get("enpcId")==1034132]
    assert [l["key"] for l in lines]==[texts[i][0] for i in (95,98,99)]
    offsets=[raw.index(l["key"].encode("ascii")) for l in lines]
    assert offsets==[238848,238898,238948]
    avatars={1034132:183844,1032776:183452,1028109:183648}
    for npc,at in avatars.items():assert int.from_bytes(raw[at:at+4],"little")==npc
    assert not any((l.get("cutbSpeaker") or {}).get("enpcId")==1033852 for l in trace["lines"])
    doc=read(src.ROOT/"data/story/scenes/69313.json")
    assert [s["scene"] for s in doc["scenes"] if any(x["method"]=="QuestReward" for x in s["steps"])]==[42]
    return dict(candidate=38,playPC=2,cutscene=2385,raw=trace["raw"],sha256=sha256(raw).hexdigest(),
                actors=avatars,fieldGuard=1033852,cutGuard=1034132,textRows=[95,98,99],keyOffsets=offsets,
                emptyScene=40,dispatch="OPEN",automaticTransfer="OPEN")


def next_quest(t,current,nxt,meta,ref,choice):
    assert nxt["routeOrder"]==current["routeOrder"]+10 and nxt["requirements"]["previous"]==[Q]
    assert [t[f"PreviousQuest[{j}]"] for j in range(3)]==[Q,0,0] and t["PreviousQuestJoin"]==1
    assert (t["IssuerStart"],t["IssuerLocation"],t["ClassJobLevel[0]"],t["ClassJobCategory0"])==(1033854,8370815,80,142)
    assert [nxt["issuer"][k] for k in ("enpcBaseId","levelRow","territoryId")]==[1033854,8370815,819]
    files={f.path:f for f in src.iter_protos(src.parse(raw_script(meta,ref)))}
    functions={}
    for f in files.values():
        ops=src.instructions(f)
        for a,b in zip(ops,ops[1:]):
            if a[0]=="CLOSURE" and b[0]=="SETTABLE" and b[3]==a[1]:
                functions[b[2]]=src.instructions(files[f"{f.path}.{a[2]}"])
    tab=src.params(t,"QuestParams",50,"ScriptArg")
    assert tab["ACTOR0"]==1033854 and "SEQ_0" not in tab
    assert functions["IsAnnounce"][8:29]==intro.guard(8,3,"ACTOR0",130)
    gate=functions["IsAcceptEvent"]
    assert gate[5:8]==[("GETTABLE",7,0,"SEQ_0"),("EQ",0,6,7),("JMP",0,35,0)]
    assert gate[8:29]==intro.guard(8,3,"ACTOR0",178) and gate[23][3] is False
    assert functions["OnScene00000"][3]==("SELF",3,0,"QuestOffer")
    texts=dialogue("quest/037/LucKmi108_03778")
    ask,a,b=[texts[i][0] for i in (50,51,52)]
    assert choice==[dict(Prompt=ask,Answer=a,Type="List")] and a!=b
    ops=functions["OnScene00001"]
    assert ops[21:26]==[("SELF",3,0,"Menu"),("GETTABLE",5,0,ask),("GETTABLE",6,0,a),
                        ("GETTABLE",7,0,b),("CALL",3,5,2)]
    assert ops[29:31]==[("EQ",0,3,1),("JMP",0,73,0)] and ops[72]==("JMP",0,125,0)
    assert [pc for pc,o in enumerate(ops[:125]) if o[0] in ("RETURN","JMP")]==[30,72]
    assert ops[125:127]==[("SELF",4,0,"QuestAccepted"),("CALL",4,2,1)]
    return dict(quest=NEXT,name=t["Name"],actor=1033854,area=819,level=8370815,previous=Q,minimum=80,
                classCategory=142,sha256=meta["sha256"],raw=meta["raw"],r10Line=3779,
                menuPC=21,choices=[51,52],r10Suggestion=51,acceptedPC=125,seqZero="OPEN",autoAccept=False)


def start(t,tab,levels,reg,seqs,texts,ref):
    assert [t[k] for k in ("PreviousQuest[0]","PreviousQuest[1]","PreviousQuest[2]","PreviousQuestJoin",
                           "ClassJobLevel[0]","ClassJobCategory0","IssuerStart","IssuerLocation")]==[
                           69312,0,0,1,80,142,1033829,8370975]
    assert tab["ACTOR0"]==1033829 and levels[8370975]["Object"]==1033829
    interactions=rows("ENpcBase",[f"ENpcData[{i}]" for i in range(32)],set(range(1033829,1033839)))
    assert all(Q in data.values() for data in interactions.values()) and 69312 in interactions[1033829].values()
    names=rows("ENpcResident",["Singular"],set(range(1033829,1033845))|{1028120})
    assert names[1033829]==names[1033838]==dict(Singular="雅・修朵拉")
    assert names[1033830]==names[1028120]==dict(Singular="采・努茲")
    scene=lambda i:src.instructions(reg[f"OnScene{i:05}"])
    assert scene(0)[3:14]==[("SELF",3,0,"QuestOffer"),("MOVE",5,2,0),("MOVE",6,1,0),
        ("CALL",3,4,2),("TEST",3,0,0),("JMP",0,12,0),("LOADK",3,1,0),("RETURN",3,2,0),
        ("JMP",0,14,0),("LOADK",3,0,0),("RETURN",3,2,0)]
    assert scene(1)[47:49]==[("SELF",3,0,"QuestAccepted"),("CALL",3,2,1)]
    assert [scene(2)[i][3] for i in (12,18)]==[texts[i][0] for i in (58,59)]
    assert scene(3)[3][3]==texts[55][0] and scene(20)[12][3]==texts[60][0]
    assert not any({"BindCharacter","CreateCharacter"}&set(f.consts) for f in reg.values())
    first=[]
    for stage,npc,level,slot,pc,sc in [(1,1033838,8371069,0,5,[2]),(2,1033830,8371070,9,77,[11,12])]:
        key=f"ACTOR{stage}"
        assert levels[level]["Object"]==tab[key]==npc and levels[level]["Territory"]==820
        assert names[npc]["Singular"] in texts[23+stage][1]
        assert t[f"TodoParams[{stage-1}].ToDoCompleteSeq"]==stage
        assert t[f"TodoParams[{stage-1}].ToDoLocation[0]"]==level
        assert p.listener(t,ref,stage,npc)==dict(slot=slot,end=stage-1,condition=True,accept=False)
        main={}
        for method in ("IsAcceptEvent","IsAnnounce"):
            main[method]=post.branch(reg[method],stage,key,seqs,tab)
            assert main[method]["pc"]==pc and "SEQ_0" not in main[method]["prior"]
            ops=src.instructions(reg[method])
            for j,num in enumerate(([2,3,4,5,6,7,8,9] if stage==1 else [3,4,5,6,7,8,9,1])):
                start=pc+24+6*j
                end=len(ops)-3
                assert ops[start:start+6]==p.callbacks.plain(f"ACTOR{num}",method=="IsAcceptEvent",
                                                            start+6 if j<7 else end,end)
                assert p.listener(t,ref,stage,tab[f"ACTOR{num}"])["slot"]==slot+1+j
        first.append(dict(stage=stage,npc=npc,level=level,zone=820,listener=slot,events=main,candidates=sc))
    assert scene(11)[2:5]==[("SELF",3,0,"PlayCutScene"),("GETTABLE",5,0,"NCUT_LUCKMI10710"),("CALL",3,3,1)]
    assert tab["NCUT_LUCKMI10710"]==2323
    assert scene(12)[32:35]==[("SELF",3,0,"LogMessageContentOpen"),("GETTABLE",5,0,"INSTANCEDUNGEON0"),("CALL",3,3,1)]
    assert [tab[scene(33)[i][3]] for i in (12,21,27)]==[2324,2325,2326]
    trace=read(src.ROOT/"data/story/cutscenes/2323.json")
    raw=(p.branch.ARCHIVE/trace["raw"]).resolve()
    assert (p.branch.ARCHIVE/"raw/cutb").resolve() in raw.parents
    data=raw.read_bytes()
    assert trace["level"]==[rows("TerritoryType",["Bg"],{820})[820]["Bg"]]
    assert int.from_bytes(data[435308:435312],"little")==1028120
    voices=[v["key"] for v in trace["lines"] if (v.get("cutbSpeaker") or {}).get("enpcId")==1028120]
    assert len(voices)==4 and all(v.endswith("CHAINUZZ") and v.encode("ascii") in data for v in voices)

    # Seven ancillary actors have layout instances but no Level row.
    side=[8371071,8371072,8371074,8371075,8371076,8371077,8371078]
    assert not src.native("Level",set(side))
    path="bg/"+trace["level"][0].rsplit("/",1)[0]+"/planevent.lgb"
    data,_=intro.local.archives.read(path)
    group,=intro.local.parse(data,objects=True)["groups"]
    guests=[]
    for layer in group["layers"]:
        for o in layer.get("objects",[]):
            if o["id"] not in side:continue
            assert o["type"]==8 and layer["id"]==254406
            j=side.index(o["id"])
            actor=intro.local.u32(data,o["at"]+48)
            assert actor==tab[f"ACTOR{j+3}"]==1033831+j
            guests.append(dict(instance=o["id"],npc=actor,layer=254406,offset=o["at"],level=None))
    assert len(guests)==7
    dawn=src.native("DawnContent",{9})[9]
    assert [dawn[f"Column{k}"] for k in (0,8,9,10,11)]==[737,Q,3,2011101,0]
    assert levels[8371144]["Type"]==45 and levels[8371144]["Object"]==2011101
    assert src.native("EObj",{2011101})[2011101]["Column9"]==854268
    assert src.native("ArrayEventHandler",{854268})[854268]["Column0"]==1900770
    assert src.native("InstanceContentGuide",{1900770})[1900770]["Column0"]==75
    team=[]
    assert [texts[i][1] for i in (62,63,64)]==["對話","編成小隊","取消"]
    for j,(level,pc) in enumerate(zip((8371080,8371082,8371083,8371084,8371086,8371087),(41,47,50,50,50,44))):
        npc=1033839+j
        assert dawn[f"Column{12+j}"]==levels[level]["Object"]==tab[f"ACTOR{11+j}"]==npc
        assert p.listener(t,ref,3,npc)["slot"]==19+j
        ops=scene(21+j)
        assert ops[3]==("SELF",3,0,"Menu") and [ops[k][3] for k in (4,5,6,7)]==[texts[k][0] for k in range(61,65)]
        assert ops[9:11]==[("EQ",0,3,1),("JMP",0,pc-5,0)]
        assert ops[pc-5:pc+2]==[("EQ",0,3,2),("JMP",0,pc+3,0),("SELF",4,0,"Wait"),
                                ("LOADK",6,10,0),("CALL",4,3,1),("SELF",4,0,"OpenDawnUI"),("CALL",4,2,1)]
        assert ops[26][3].split("_")[3]==["ALPHINAUD","ALISAIE","THANCRED","YSHTOLA","URIANGER","RYNE"][j]
        team.append(dict(npc=npc,name=names[npc]["Singular"],level=level,slot=19+j,scene=21+j,openPC=pc))
    hints=[]
    with gzip.open(intro.local.R10,"rt",encoding="utf8") as f:
        for line,s in enumerate(f,1):
            if not 19224<=line<=19227:continue
            r=json.loads(s)
            i=line-19224
            assert r["quest_id"]==Q and r["sequence_value"]==i and r["runtime_verified"] is False
            st=r["step"]
            assert st["TerritoryId"]==(814 if i==0 else 820)
            if i==3:
                assert st["DutyOptions"]==dict(ContentFinderConditionId=737,Enabled=False)
            else:
                level=(8370975,8371069,8371070)[i]
                assert st["DataId"]==levels[level]["Object"] and math.dist(XYZ(st["Position"]),XYZ(levels[level]))<.05
            hints.append(line)
    assert len(hints)==4
    return dict(previous=69312,minimum=80,category=142,issuer=1033829,level=8370975,zone=814,
                offerPC=3,acceptedPC=47,steps=first,guests=guests,team=team,routeLines=hints,
                scene11=dict(cut=2323,cutActor=1028120,raw=trace["raw"],sha256=sha256(raw.read_bytes()).hexdigest()),
                openMessage=[12,32,75],dawn=9,entrance=[2011101,8371144,820,854268,1900770],scene33=[2324,2325,2326],
                partyRequirement="OPEN",dispatch="OPEN")


def collect():
    tc=src.native("Quest",{Q,NEXT})
    t=tc[Q]
    tab=src.params(t,"QuestParams",50,"ScriptArg")
    quests=links.added_json(W/"shb-base/definitions/definitions.patch")["quests"]
    current,=[x for x in quests if x["questId"]==Q]
    nxt,=[x for x in quests if Q in x["requirements"]["previous"]]
    assert nxt["questId"]==NEXT and not current["enabled"] and not nxt["enabled"]
    previous,=[r for r in read(H/"duty-post-talk/verified.json")["rows"] if r["quest"]==Q]
    source,=[r for r in read(H/"duty-service/scope.json") if r["quest"]==Q]
    assert links.digest(current)==source["sha256"] and source["cfc"]==737 and source["steps"][-1]["seq"]==5
    meta=read(H/"objective-args/sources.json")
    seqs={r["Column0"]:r["Column1"] for r in src.native("QuestSystemDefine",None).values()}
    assert seqs["SEQ_FINISH"]==255 and "SEQ_0" not in seqs
    intro.LAYOUT={814:[8370975],820:[8371069,8371070,8371080,8371082,8371083,8371084,8371086,8371087,8371144],813:[8370893,8370897,8370898],819:[8370815,8401616]}
    levels=src.native("Level",set().union(*intro.LAYOUT.values(),{8371933,8371183}))
    assert levels[8371933]["Territory"]==813 and levels[8371183]["Territory"]==916
    assert tab["LOC_BIND_SOLDIER"]==8370898 and tab["ACTOR26"]==levels[8370898]["Object"]==1033853
    assert tab["POPRANGE2"]==8401616 and levels[8401616]["Type"]==40
    refs,points,choice=route(levels)
    raw=raw_script(meta[str(Q)],refs[Q])
    assert previous["sha256"]==sha256(raw).hexdigest()
    reg,finish=rc.script(raw)
    assert [finish[k] for k in ("scene","rewardPC","completePC","skipPC")]==[42,47,53,65]
    _,rules=p.director(raw,tab,seqs)
    assert set(rules)=={3} and rules[3]["content"]==75
    assert rows("ContentFinderCondition",["Content","TerritoryType"],{737})[737]==dict(Content=75,TerritoryType=916)
    assert rows("InstanceContent",["ContentFinderCondition"],{75})[75]["ContentFinderCondition"]==737
    assert p.listener(t,refs[Q],3,5010000)["slot"]==18 and p.listener(t,refs[Q],4,5020000)["slot"]==31
    ret=src.instructions(reg["IsAcceptEvent"])
    assert ret[230]==("GETTABLE",7,0,"SEQ_4") and ret[233]==("GETTABLE",7,0,"BASE_ID_TERRITORY_TYPE")
    assert ret[239:248]==[("SELF",7,0,"GetCurrentTerritoryType"),("CALL",7,2,2),("GETTABLE",8,0,"TERRITORYTYPE0"),
        ("EQ",0,7,8),("JMP",0,355,0),("SELF",8,1,"GetQuestBitFlag8"),("MOVE",10,5,0),
        ("LOADK",11,1,0),("CALL",8,4,2)]
    assert ret[248][3] is False and tab["TERRITORYTYPE0"]==813
    assert t["TargetEnd"]==1033854
    texts=dialogue("quest/037/LucKmi107_03777")
    names=rows("ENpcResident",["Singular"],{1033850,1033852,1033854,1034132,1032776})
    assert names[1033850]==names[1033854]==names[1032776]==dict(Singular="水晶公")
    assert names[1033852]==names[1034132]==dict(Singular="表情緊張的衛兵")
    npcs=rows("ENpcBase",[f"ENpcData[{i}]" for i in range(32)],{1033850,1033852,1033854})
    assert NEXT in npcs[1033854].values()
    stages=[]
    for j,(seq,(key,npc,i,zone,slot)) in enumerate(POINTS.items(),4):
        step=current["steps"][j-7]
        assert (step["seq"],step["type"])==(seq,"report" if seq==255 else "talk")
        assert step["areaRows"]==[dict(todoIndex=j,rows=[i])] and links.targets(step)==[npc]
        prefix=f"TodoParams[{j}]."
        assert t[prefix+"ToDoCompleteSeq"]==seq and t[prefix+"ToDoQty"]==1
        assert [v for k in range(8) if (v:=t[prefix+f"ToDoLocation[{k}]"])]==[i]
        assert tab[key]==npc and Q in npcs[npc].values()
        assert (levels[i]["Type"],levels[i]["Object"],levels[i]["Territory"])==(8,npc,zone)
        assert names[npc]["Singular"] in texts[24+j][1] and names[npc]["Singular"] in texts[j+1][1]
        listener=p.listener(t,refs[Q],seq,npc)
        assert listener==dict(slot=slot,end=j,condition=True,accept=False)
        assert t[f"QuestListenerParams[{slot}].VisibleBool"] is True
        methods=["IsAcceptEvent","IsAnnounce"]
        if seq!=255:
            events=[post.branch(reg[n],seq,key,seqs,tab) for n in methods]
            assert [e["pc"] for e in events]==([263,245] if seq==5 else [299,281])
            if seq==5:assert events==[previous["accept"],previous["announce"]]
        else:
            events=[rc.endpoint(reg[n],seqs,tab,key) for n in methods]
            assert [e["stagePC"] for e in events]==[341,323] and not any(e["needsZero"] for e in events)
        stages.append(dict(stage=seq,npc=npc,key=key,level=i,area=zone,slot=slot,listener=listener,
                      events=dict(zip(methods,events)),candidate={5:35,6:38,255:42}[seq]))
    assert t["GilReward"]==5353 and t["ExpFactor"]==20
    assert not contact.rewards(Q,t,current,{},read(H/"quest-reward-items/quotes.json")[str(Q)])
    assert not any(v["Quest"]==Q for v in rows("AetherCurrent",["Quest"]).values())
    return dict(baseline="e16aa51",registered=False,live=False,quest=Q,raw=meta[str(Q)]["raw"],sha256=previous["sha256"],
                definitionHash=source["sha256"],r10Line=3778,r10FixedLine=7114,routePoints=points,
                cfc=737,content=75,instance=916,returnZone=813,returnSlot=31,stages=stages,levels=levels,
                intro=start(t,tab,levels,reg,seqs,texts,refs[Q]),layout=intro.layout(levels),cutscene=scenes(reg,tab,texts),finish=finish,
                gil=5353,expFactor=20,fixed=[],optional=[],next=next_quest(tc[NEXT],current,nxt,meta[str(NEXT)],refs[NEXT],choice),
                open=["scene dispatch","guard completion","arrival 819","award persistence","SEQ_0 of 69314"])


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    result=collect()
    (HERE/"verified.json").write_text(json.dumps(result,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print([(r["stage"],r["npc"],r["candidate"]) for r in result["stages"]],result["finish"],result["next"]["quest"])
