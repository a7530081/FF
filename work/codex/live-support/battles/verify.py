"""E26 static TC cross-check. Replay the proposed observations in a private scratch tree only."""
from pathlib import Path
import gzip,hashlib,importlib.util,json,struct,subprocess,sys,tempfile
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
ROOT=WORK.parents[1]
DATA=ROOT/"data/original-client"
HAND=WORK/"expansion-handoff"
BASE="6f32a13"
sys.dont_write_bytecode=True
QUESTS=(65981,65665,66005,66086,65856,66079)
BATTLES=(11,15,29,37,18,35)
# Trial candidates only, not an automatic dispatch table.
PROMPT=[(1,2000953,3,16),(3,1000740,19,0),(4,1002647,19,6),
        (1,1003996,2,25),(4,1002955,17,0),(1,2001582,3,26)]
MARKERS={148:{2000953:3802075,2001194:4202446,2001232:3909042,1000740:1699226,
              **{1000512+i:1475678+i for i in range(5)}},
         134:{1002644:3949671,1002645:3949672,1002646:3949673,1002647:3949674,
              1002648:3949676,1002649:3949678,1002650:3949679,2001734:4164804,1002626:3906890,
              1003349:4145046,2001582:4081044},
         141:{1003996:3970361,2001853:4236105,1002955:3817007,1002952:3817003,2001851:4217146,
              1002947:3815997,1002948:3841638,1002949:3841641,1002950:3841642,1002951:3841645}}


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


lib=module("native_src",WORK/"sb-base/68005-intro/verify.py")
qb=module("battle_src",WORK/"arr-base/quest-battle-coverage/audit.py")
layout=module("local_layout",WORK/"hw-base/multi-talk-placements/collect.py")
u,c,read=lib.u,lib.c,lib.read
sha=lambda b:hashlib.sha256(b).hexdigest()


def check_layout():
    num=layout.u32
    want={"Object","Type","Territory","X","Y","Z"}
    level=qb.native("Level",{n for area in MARKERS.values() for n in area.values()},want)
    assert {n for area in MARKERS.values() for n in area.values()}-set(level)=={4145046,4164804}
    names={}
    for sheet,lower,upper in (("ENpcResident",1000000,2000000),("EObjName",2000000,3000000)):
        names.update({i:r["Column0"] for i,r in qb.native(sheet,{o for area in MARKERS.values() for o in area
                                                                  if lower<=o<upper},{"Column0"}).items()})
    found={}
    files=[]
    for zone,t in c.terms.rows("TerritoryType",["Bg"],set(MARKERS)).items():
        base="bg/"+t["Bg"]
        lvb,_=layout.archives.read(base+".lvb")
        head=20+num(lvb,32)
        first=head+num(lvb,head)
        sets={num(lvb,first+28*i+4):num(lvb,first+28*i+16) for i in range(num(lvb,head+4))}
        path=base.rsplit("/",1)[0]+("/planner.lgb" if zone==148 else "/planevent.lgb")
        table=20+num(lvb,40)
        assert path in [layout.cstr(lvb,table+num(lvb,table+4*i)) for i in range(num(lvb,44))]
        buf,_=layout.archives.read(path)
        files.append(dict(zone=zone,path=path,lgb=sha(buf),lvb=sha(lvb)))
        for group in layout.parse(buf,True)["groups"]:
            for layer in group["layers"]:
                for ob in layer.get("objects",[]):
                    lid=ob["id"]
                    if lid not in MARKERS[zone].values():continue
                    pos=ob["at"]
                    npc=num(buf,pos+48)
                    kind=45 if npc>=2000000 else 8
                    row=level.get(lid)
                    assert MARKERS[zone][npc]==lid and npc not in found and num(buf,pos)==kind
                    v=struct.unpack_from("<6f",buf,pos+12)
                    if row is not None:
                        assert (row["Type"],row["Object"],row["Territory"])==(kind,npc,zone)
                        assert max(abs(row[k]-x) for k,x in zip("XYZ",v))<0.002
                    else:
                        assert (npc,lid) in ((1003349,4145046),(2001734,4164804))
                    ref=layer["at"]+num(buf,layer["at"]+20)
                    assert struct.unpack_from("<3I",buf,ref)==(1,12,1)
                    link=num(buf,ref+12)
                    assert sets[link]==zone
                    found[npc]=dict(zone=zone,instanceId=lid,level=lid if row is not None else None,kind=kind,name=names.get(npc) or None,
                                    layer=layer["id"],layerName=layer["name"],offset=pos,link=link,
                                    xyz=[round(x,4) for x in v[:3]],yaw=v[4])
    assert len(found)==sum(map(len,MARKERS.values()))
    assert not names[1002649] and not names[1002650]
    assert not {1002649,1002650}.intersection(v["enpcBaseId"] for v in read(DATA/"npcs/134.json")["npcs"])
    planner=read(ROOT/"state/conversion-cache/territories/f1f1/scene/layers/planner.json")
    swords=[]
    for s,o in [(1,2000953),(3,2001194)]:
        m=found[o]
        row,=[v for v in planner["markers"] if v["InstanceId"]==m["level"]]
        assert row["nativeData"]["ParentData"]["BaseId"]==o and row["type"]=="EventObject"
        assert row["layerId"]==m["layer"]==83208 and row["layerSets"]==[3] and not row["effectiveFestivalId"]
        assert m["name"]=="插在殘樁上的劍"
        swords.append(dict(eobjBaseId=o,name=m["name"],instanceId=m["level"],layer=m["layerName"],
                           layerClass="base",layerSets=row["layerSets"],position=m["xyz"],yaw=m["yaw"],
                           questUses=[dict(questId=65981,seq=s,role="target")],
                           evidence=dict(name="TC EObjName",position="planner.lgb + TC Level",
                                         questUses="TC Quest listener and ToDoLocation")))
    return dict(files=files,placements=found),swords


def check_enemies(docs,table):
    rows=[(b,v) for b in BATTLES for v in docs[b]["enemies"]["layout"]]
    keys={v["levelRow"] for _,v in rows}
    assert len(keys)==len(rows)==30
    lv=qb.native("Level",keys|{3884691,3884694,4126749,4126755},{"Type","Object","Territory","X","Y","Z"})
    names=qb.native("BNpcName",{v["nameCandidate"]["bnpcNameId"] for _,v in rows}|{750},{"Column0"})
    assert names[750]["Column0"]=="？？？？"
    points=[]
    for z in MARKERS:
        local=read(DATA/f"spawns/{z}.json")
        for source,groups in local["separate"].items():
            if not isinstance(groups,list):continue
            for g in groups:
                if not isinstance(g,dict):continue
                points.extend((source,p.get("instanceId")) for p in g.get("points",[])
                              if isinstance(p,dict) and p.get("instanceId") in keys)
    assert not points
    out=[]
    for b,v in rows:
        t=qb.params(table[b],"QuestBattleParams",220,"ScriptValue")
        n=v["nameCandidate"]
        lid=v["levelRow"]
        row=lv[lid]
        assert t[v["param"]]==lid and row["Type"]==9 and row["Object"]==v["bnpcBaseId"]
        assert row["Territory"]==v["territoryTypeId"]
        assert max(abs(row[k]-x) for k,x in zip("XYZ",v["position"]))<0.0011
        assert n["tier"].startswith("REFERENCE") and names[n["bnpcNameId"]]["Column0"]==n["displayNameTC"]
        if b in (15,18,29):
            assert t["BNPC_NAME_01"]==750 and n["bnpcNameId"]==30
        out.append(dict(battle=b,param=v["param"],level=lid,territory=row["Territory"],base=row["Object"],
                        referenceOnly=n["bnpcNameId"],scriptName=t.get("BNPC_NAME_01"),boundName=None,enemyLevel=None))
    starts={}
    for b in BATTLES:
        start=docs[b]["adaptedProposal"]["start"]
        assert (start is None)==(b in (15,29))
        positions=[]
        if start is None:
            tab=qb.params(table[b],"QuestBattleParams",220,"ScriptValue")
            positions=[tab["LOC_POS_ACTOR0"],tab["LOC_POS_ACTOR1"]]
            assert all(lv[k]["Type"]==5 and lv[k]["Object"]==0 for k in positions)
            assert not docs[b]["allies"]["layout"]
        starts[b]=dict(existingProposal=bool(start),actorPositionsNotPlayerStart=positions,playerStart=None,
                       playerLevelSync=table[b]["LevelSync"],spawn=False)
    return dict(points=out,legacyMatches=len(points),starts=starts)


def gate(ops,at,symbol,var,limit,bit):
    for k in ("IsAcceptEvent","IsAnnounce"):
        a=ops[k]
        assert a[at:at+16]==[
            ("GETTABLE",7,0,symbol),("EQ",0,3,7),("JMP",0,at+21,0),("LOADK",7,limit,0),
            ("SELF",8,1,"GetQuest"+var),("MOVE",10,5,0),("CALL",8,3,2),("LE",0,7,8),
            ("JMP",0,at+11,0),("LOADBOOL",9,0,0),("RETURN",9,2,0),("SELF",9,1,"GetQuestBitFlag8"),
            ("MOVE",11,5,0),("LOADK",12,bit,0),("CALL",9,4,2),("EQ",1,9,False)]
    return [var,limit,bit]


def threshold(fs,ops,i,var,n):
    j=10+11*i
    a=ops["IsTodoChecked"]
    assert a[j]==("EQ",0,2,i) and a[j+2][3]=="GetQuest"+var
    chk=a[j+5]
    assert chk[0:2]==("LE",1) and chk[3]==5 and fs["IsTodoChecked"].consts[chk[2]-256]==n


def side(ops,pc,symbol):
    for k,answer in [("IsAcceptEvent",1),("IsAnnounce",0)]:
        a=ops[k]
        assert a[pc][3]==symbol and a[pc+3:pc+5]==[("LOADBOOL",7,answer,0),("RETURN",7,2,0)]


def not_targetable(ops,pc):
    assert ops["IsTargetingPossible"][pc][3]=="EOBJECT0"
    assert ops["IsTargetingPossible"][pc+3:pc+5]==[("LOADBOOL",7,0,0),("RETURN",7,2,0)]

def extract():
    doc=read(DATA/"quests/definitions-e25d.json")
    defs={d["questId"]:d for d in doc["quests"] if d["questId"] in QUESTS}
    docs={b:read(DATA/f"quest-battles/{b}.json") for b in BATTLES}
    data,swords=check_layout()
    levels=data["placements"]
    tc=qb.native("Quest",set(QUESTS))
    table=qb.native("QuestBattle",set(BATTLES))
    data["enemies"]=check_enemies(docs,table)
    meta=read(HAND/"objective-args/sources.json")
    picked={}
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as fd:
        for i,line in enumerate(fd,1):
            if i>551:break
            r=json.loads(line)
            if r["quest_id"] in QUESTS:picked[r["quest_id"]]=(i,r)
    routes=[]
    proof={}
    for q,b,(stage,actor,scene,pc) in zip(QUESTS,BATTLES,PROMPT,strict=True):
        t=tc[q]
        line,r10=picked[q]
        assert r10["official_server_progression_verified"] is False
        hint,=[v for v in r10["steps"] if v["interaction"]=="SinglePlayerDuty"]
        assert hint["sequence"]==stage and hint["remaining_consumers"][0]["known_step_fields"]["DataId"]==actor
        path=(lib.ARCH/meta[str(q)]["raw"]).resolve()
        assert (lib.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
        raw=path.read_bytes()
        assert sha(raw)==meta[str(q)]["sha256"] in r10["callback_source_hashes"]
        fs=lib.registered(raw)
        o={k:u.instructions(f) for k,f in fs.items()}
        tab=qb.params(t,"QuestParams",50,"ScriptArg")
        script=lambda n:o[f"OnScene{n:05d}"]
        assert tab["QUESTBATTLE0"]==b and table[b]["Quest"]==q
        reg=7 if q==66079 else 3
        assert script(scene)[pc:pc+3]==[("SELF",reg,0,"YesNoQuestBattle"),("GETTABLE",reg+2,0,"QUESTBATTLE0"),("CALL",reg,3,2)]
        if q!=66086:assert script(scene)[pc+3]==("RETURN",reg,2,0)
        battle,=[s for s in defs[q]["steps"] if s["type"]=="quest-battle"]
        assert battle["seq"]==stage+1 and battle["questBattleId"]==b
        result=c.listener(t,r10,stage+1,5020000)
        mapping=read(DATA/f"quests/scenes/{q}.json")["interactions"]
        prior,=[v for v in mapping if any(a["scene"]==scene for a in v["scenes"])]
        item=proof[q]=dict(raw=meta[str(q)]["raw"],sha256=sha(raw),battle=b,scene=scene,promptPC=pc,
                            original=[prior["sequence"],prior["actor"]["id"]],r10Line=line,
                            candidate=[stage,actor],slot=c.listener(t,r10,stage,actor)["slot"],
                            resultStage=stage+1,resultSlot=result["slot"],hostDispatch="OPEN")
        def add(s,n,scenes,g=None,trade=None):
            slot=c.listener(t,r10,s,n)["slot"]
            assert all(len(script(i))>1 for i in scenes)
            d=levels[n]
            assert d["level"] is not None
            row=dict(quest=q,stage=s,actor=n,area=d["zone"],level=d["level"],slot=slot,
                     scenes=scenes,gate=g,trade=trade,prompt=b if scene in scenes else None)
            routes.append(row)
        def text_key(s):
            return next(v[3].split("_")[3] for v in script(s)
                        if v[0]=="GETTABLE" and str(v[3]).startswith("TEXT_"))
        if q==65981:
            for i,(s,n,sc) in enumerate([(1,2000953,3),(3,2001194,5)]):
                assert tab[f"EOBJECT{i}"]==n and t[f"TodoParams[{s-1}].ToDoLocation[0]"]==levels[n]["level"]
                assert any(v["sequence"]==s and v["actor"]["id"]==n and v["headScene"]==sc for v in mapping)
                add(s,n,[sc])
            assert "IsAcceptEvent" not in o and "IsAnnounce" not in o
        elif q==65665:
            assert t["TodoParams[1].ToDoQty"]==5
            threshold(fs,o,1,"UI8AL",5)
            for i,name in enumerate(["KIKOKUA","KIKOKUB","KIKOKUC","CONJURERA","CONJURERB"]):
                key=f"ACTOR{i+2}"
                assert tab[key]==1000512+i and text_key(4+3*i)==name
                add(2,tab[key],[4+3*i],gate(o,8+21*i,key,"UI8AL",5,i+1))
            side(o,113,"ACTOR7")
            side(o,142,"EOBJECT0")
            not_targetable(o,18)
            assert tab["EOBJECT0"]==2001232 and text_key(18)=="CONJURERC"
            add(3,actor,[18,19],gate(o,121,"ACTOR7","UI8AL",1,1))
        elif q==66005:
            assert t["TodoParams[2].ToDoQty"]==2
            threshold(fs,o,2,"UI8AL",1)
            item["conflict"]=dict(questQty=2,checkedAt=1,acceptBelow=1,unresolved=True)
            assert [text_key(i) for i in (3,4,5,6,7,11,13,14,17,19,20,23,27,28)]==[
                "AYLMER","SEVRIN","EYRIMHUS","SOZAIRARZAI","IREZUMI","EYRIMHUS","SEVRIN","IREZUMI",
                "SOZAIRARZAI","SOZAIRARZAI","IREZUMI","SEVRIN","STAELWYRN","SEVRIN"]
            for s,j,key,scenes in [(2,8,"ACTOR2",[3]),(3,67,"ACTOR4",[11]),(4,120,"ACTOR5",[17,19]),
                                   (6,173,"ACTOR0",[27])]:
                add(s,tab[key],scenes,gate(o,j,key,"UI8AL",1,1))
            side(o,94,"ACTOR6")
            side(o,141,"ACTOR6")
            side(o,165,"EOBJECT0")
            assert [v["actor"]["id"] for v in mapping if v["headScene"]==26]==[2001734]
            item["optionalTalkHints"]=[[2,1002644,4],[2,1002646,5],[2,1002647,6],[2,1002648,7],
                                       [3,1002644,13],[3,1002648,14],[4,1002648,20],[4,1002644,23],[6,1003349,28]]
            for s,n,num in item["optionalTalkHints"]:
                assert c.listener(t,r10,s,n)["slot"]>=0 and len(script(num))>1
        elif q==66086:
            side(o,29,"EOBJECT0")
            not_targetable(o,10)
            assert tab["EOBJECT0"]==2001853 and text_key(2)=="LILILA"
            assert script(2)[28:37]==[("TEST",3,0,0),("JMP",0,36,0),("SELF",4,0,"Skip"),
                ("GETTABLE",6,0,"SKIP_FINALIZE_AUTO_FADE_IN"),("CALL",4,3,1),("SELF",4,0,"FadeOut"),
                ("GETTABLE",6,0,"FADE_DEFAULT"),("CALL",4,3,1),("RETURN",3,2,0)]
            assert any(v["scene"]==2 and v["fadeOutWithoutFadeIn"] for v in prior["scenes"])
            item["positiveFadePC"]=33
            add(1,actor,[2],gate(o,8,"ACTOR1","UI8AL",1,1))
        elif q==65856:
            assert tab["ITEM0"]==2000239 and qb.native("EventItem",{2000239},{"Column0"})[2000239]["Column0"]=="可愛的生薑餅乾"
            threshold(fs,o,1,"UI8AH",4)
            assert o["GetEventItems"][15][3]=="GetQuestUI8BH" and o["GetEventItems"][26][3]=="GetQuestUI8CL"
            trade=o["GetNpcTradeItemInfo"]
            assert trade[11][3]=="SEQ_2"
            for i,var in enumerate(("UI8AL","UI8BH","UI8BL","UI8CH")):
                j,sc,key=14+22*i,3+3*i,f"ACTOR{2+i}"
                assert trade[j][3]==key and trade[j+4][3]=="ITEM0" and trade[j+5]==("LOADK",8,1,0)
                assert text_key(sc)==text_key(sc+1)=="KODOMO"+"ABCD"[i]
                assert script(sc)[37:45]==[("SELF",6,0,"NpcTrade"),("GETTABLE",8,0,"NPC_TRADE_INVENTORY_MODE_EVENT"),
                    ("LOADNIL",9,10,0),("MOVE",11,5,0),("CALL",6,6,2),("EQ",0,6,1),("JMP",0,46,0),("RETURN",6,2,0)]
                add(2,tab[key],[sc,sc+1],gate(o,8+21*i,key,var,1,i+1),[2000239,1])
            assert tab["EOBJECT0"]==2001851 and text_key(15)==text_key(16)=="WYSTAN"
            side(o,121,"ACTOR7")
            side(o,157,"EOBJECT0")
            not_targetable(o,22)
            threshold(fs,o,3,"UI8AH",1)
            add(4,actor,[16,17],gate(o,100,"ACTOR6","UI8AL",1,1))
        else:add(1,actor,[3])
    data["evidence"]=proof
    return data,dict(enabled=False,swords=swords,routes=routes)


def new_file(path,source):
    lines=source.splitlines()
    return (f"diff --git a/{path} b/{path}\nnew file mode 100644\n--- /dev/null\n+++ b/{path}\n"
            f"@@ -0,0 +1,{len(lines)} @@\n"+"".join("+"+s+"\n" for s in lines))


def replay(check,catalog):
    from copy import deepcopy
    base=read(DATA/"npcs/148.json")
    before=deepcopy(base)
    assert check.placement(base,65981,1,active=True) is None
    assert check.placement(base,65981,2,active=True,enabled=True) is None
    assert check.placement(base,65981,1,active=None,enabled=True) is None
    for seq,n in [(1,2000953),(3,2001194)]:
        trial=check.placement(base,65981,seq,active=True,enabled=True)
        assert trial["eobjs"][-1]["eobjBaseId"]==n and len(trial["eobjs"])==len(base["eobjs"])+1
        assert trial["counts"]["eobjsNamed"]==base["counts"]["eobjsNamed"]+1
        assert check.placement(trial,65981,seq,active=True,enabled=True) is None
    assert base==before
    cases={}
    for r in catalog["routes"]:
        key=("host-character",11,r["quest"],r["stage"])
        items=cases.setdefault(key,[])
        e={f:r[f] for f in ("area","level","slot","actor","scenes","prompt","trade")}
        e.update(route=key,serial=len(items)+1,inReach=True,hostAccepted=True,dispatched=True,finished=True,cancelled=False)
        if r["gate"]:
            var,limit,bit=r["gate"]
            e.update(var=var,value=len(items) if limit==5 else 0,bit=bit,priorBit=False)
        if r["trade"]:e.update(eventMode=True,tradeResult=1,itemSettled=True)
        if r["prompt"]:e.update(answer=True)
        items.append(e)
    accepted=denied=0
    expected={(65981,1):[2000953],(65981,3):[2001194],(65665,2):list(range(1000512,1000517)),
              (65665,3):[1000740],(66005,2):[1002645],(66005,3):[1002646],(66005,4):[1002647],
              (66005,6):[1002626],(66086,1):[1003996],(65856,2):list(range(1002948,1002952)),
              (65856,4):[1002955],(66079,1):[2001582]}
    assert {key[2:]:[v["actor"] for v in events] for key,events in cases.items()}==expected
    for key,events in cases.items():
        assert check.assess(key,events) is None
        yes=check.assess(key,events,enabled=True)
        assert yes["observed"]==len(events) and not any(yes[k] for k in ("progress","entry","victory"))
        accepted+=1
        assert check.assess(key,events[:-1],enabled=True) is None
        assert check.assess(key,events+events[-1:],enabled=True) is None
        denied+=3
        for i,e in enumerate(events):
            bad=[dict(route=(key[0],10,*key[2:])),dict(inReach=False),dict(hostAccepted=None),dict(dispatched=False),
                 dict(scenes=[]),dict(cancelled=True),dict(slot=-1),dict(level=e["level"]+1),dict(area=0)]
            if "var" in e:bad+=[dict(priorBit=True),dict(bit=0),dict(value=5)]
            if e["prompt"]:bad+=[dict(answer=None),dict(answer=False),dict(prompt=99)]
            if e["trade"]:bad+=[dict(trade=[2000239,2]),dict(eventMode=False),dict(itemSettled=None),
                                dict(tradeResult=None),dict(tradeResult=0)]
            if key[2:] in ((66086,1),(65856,4),(66005,4)):
                bad.append(dict(actor={66086:2001853,65856:1002952,66005:1002648}[key[2]]))
            for change in bad:
                wrong=events[:i]+[{**e,**change}]+events[i+1:]
                assert check.assess(key,wrong,enabled=True) is None
                denied+=1
    return dict(synthetic=True,cases=accepted,denied=denied,swords=2,progress=0,entry=0,victory=0)


def main():
    data,catalog=extract()
    dst="work/e26/tools/station_battle_support.py"
    fields="data/original-client/quests/station-battle-observations.json"
    patch=new_file(dst,(HERE/"support.py.in").read_text(encoding="utf8"))
    patch+=new_file(fields,json.dumps(catalog,indent=1,ensure_ascii=False))
    target=HERE/"station-battles.patch"
    target.write_bytes(patch.encode())
    with tempfile.TemporaryDirectory(dir=HERE) as folder:
        root=Path(folder)
        for flag in [["--check"],[]]:
            subprocess.run(["git","apply","--whitespace=error",*flag,str(target)],cwd=root,check=True,
                           env={**__import__("os").environ,"GIT_CEILING_DIRECTORIES":str(HERE)})
        assert read(root/fields)==catalog
        result=replay(module("station_observations",root/dst),catalog)
    report=dict(base=BASE,live=False,enabled=False,patchSha256=sha(patch.encode()),result=result,**data)
    (HERE/"verified.json").write_bytes((json.dumps(report,indent=1,ensure_ascii=False)+"\n").encode())
    print(result,len(data["placements"]),len(data["enemies"]["points"]))


if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    main()
