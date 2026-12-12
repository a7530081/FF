"""Verify R10 binding and schema hints against the local TC script, EXH and EXD rows."""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent/"two-step-trades"))
from audit import core, ROOT, route, native, instructions

BASE = "0c2cde75d94e167ade812500e3dd057645554293"
ids = {67820, 67933, 67870}
run = route.run


def schema(sheet):
    return {v["original_index"]: v["name"] for v in core.read(native.SCHEMA/f"{sheet}.json")["fields"]}


def match(f, pc, *expected):
    ops = instructions(f)
    assert ops[pc:pc+len(expected)] == list(expected), (f.path, pc, ops[pc:pc+len(expected)])
    return pc


def method(functions, name):
    callback, = native.registered(functions, name)
    return callback


def ordinary(functions, qty):
    f = method(functions, "IsQualified")
    assert f.consts[8] == qty
    match(f, 5, ("GETTABLE",9,0,"SEQ_OFFER"), ("EQ",0,8,9), ("JMP",0,1,0), ("JMP",0,17,0),
          ("GETTABLE",9,0,"SEQ_FINISH"), ("EQ",0,8,9), ("JMP",0,14,0),
          ("GETTABLE",9,0,"ACTOR0"), ("EQ",0,3,9), ("JMP",0,11,0),
          ("SELF",9,1,"GetNumOfItems"), ("GETTABLE",11,0,"RITEM0"),
          ("GETTABLE",12,0,"NUM_OF_ITEMS_FILTER_NQ_OR_HQ"), ("LOADBOOL",13,0,0),
          ("LOADBOOL",14,1,0), ("CALL",9,6,2), ("LT",0,9,264), ("JMP",0,3,0),
          ("LOADBOOL",9,0,0), ("GETTABLE",10,0,"QUALIFICATION_ITEM"), ("RETURN",9,3,0),
          ("LOADBOOL",9,1,0), ("LOADK",10,0,0), ("RETURN",9,3,0))
    match(method(functions, "GetTodoArgs"), 13, ("SELF",5,1,"GetNumOfItems"),
          ("GETTABLE",7,0,"RITEM0"), ("GETTABLE",8,0,"NUM_OF_ITEMS_FILTER_NQ_OR_HQ"),
          ("LOADBOOL",9,0,0), ("LOADBOOL",10,1,0), ("CALL",5,6,2), ("LOADK",6,qty,0), ("RETURN",5,3,0))
    info = method(functions,"getNpcTradeItemInfo")
    assert info.consts[4] == 1
    match(info,3, ("GETTABLE",6,0,"SEQ_0"), ("EQ",0,2,6), ("JMP",0,1,0), ("JMP",0,25,0),
          ("GETTABLE",6,0,"SEQ_FINISH"), ("EQ",0,2,6), ("JMP",0,22,0),
          ("GETTABLE",6,0,"ACTOR0"), ("EQ",0,3,6), ("JMP",0,19,0), ("NEWTABLE",6,14,0),
          ("GETTABLE",7,0,"RITEM0"), ("LOADK",8,qty,0), ("LOADBOOL",9,0,0),
          *[("LOADK",i,0,0) for i in range(10,21)], ("SETLIST",6,14,1), ("SETTABLE",5,260,6),
          ("GETTABLE",6,5,1), ("RETURN",6,2,0))
    scene = method(functions,"OnScene00002")
    pc, = [i for i,row in enumerate(instructions(scene)) if row[-1]=="NpcTrade"]
    r = instructions(scene)[pc][1]
    match(scene,pc-22,("SELF",r-3,0,"GetQuestId"),("CALL",r-3,2,2),("SELF",r-2,1,"GetQuestSequence"),
          ("MOVE",r,r-3,0),("CALL",r-2,3,2),("LOADK",r-1,1,0),("LOADK",r,1,0),("MOVE",r+1,r-1,0),
          ("LOADK",r+2,1,0),("FORPREP",r,11,0),("SELF",r+4,0,"SetNpcTradeItem"),("MOVE",r+6,r+3,0),
          ("GETGLOBAL",r+7,"unpack",0),("SELF",r+8,0,"getNpcTradeItemInfo"),
          ("MOVE",r+10,r+3,0),("MOVE",r+11,r-2,0),("SELF",r+12,2,"GetBaseId"),
          ("CALL",r+12,2,0),("CALL",r+8,0,0),("CALL",r+7,0,0),("CALL",r+4,0,1),("FORLOOP",r,-12,0),
          ("SELF",r,0,"NpcTrade"),("GETTABLE",r+2,0,"NPC_TRADE_INVENTORY_MODE_NORMAL"),
          ("LOADNIL",r+3,r+4,0),("MOVE",r+5,r-1,0),("CALL",r,6,2),("EQ",0,r,1),
          ("JMP",0,2,0),("RETURN",r,2,0))
    assert native.decode_ins(scene.code[pc+5])[3] >= 256
    end = method(functions,"OnScene00003")
    reward, = [i for i,row in enumerate(instructions(end)) if row[-1]=="QuestReward"]
    r = instructions(end)[reward][1]
    delta = instructions(end)[reward+5][2]
    match(end,reward,("SELF",r,0,"QuestReward"),("MOVE",r+2,2,0),("MOVE",r+3,1,0),("CALL",r,4,3),
          ("TEST",r,0,0),("JMP",0,delta,0),("SELF",r+2,0,"QuestCompleted"),("CALL",r+2,2,1))
    cancel = match(end,reward+6+delta,("SELF",r+2,0,"CancelNpcTrade"),("CALL",r+2,2,1))
    return dict(trade=pc, reward=reward, completed=reward+6, cancel=cancel)


def constants(f):
    return {f.consts[b-256]:f.consts[c-256] for op,a,b,c in map(native.decode_ins,f.code)
            if op=="SETTABLE" and b>=256 and c>=256}


def equipment(functions, sets, classjobs, members):
    f = method(functions,"OnScene00002")
    values = constants(functions["0.0"])
    assert set(values.values()) == set(sets[3].values())
    match(f,7,("SELF",6,0,"GetQuestAcceptClassJob"),("CALL",6,2,2),("MOVE",5,6,0))
    match(f,141,("LOADK",10,0,0),("RETURN",10,2,0))
    names = dict(KNIGHT="PLD",MONK="MNK",WARRIOR="WAR",DRAGON="DRG",BARD="BRD",WHITE="WHM",BLACK="BLM",
                 SUMMONER="SMN",SCHOLAR="SCH",NINJA="NIN",MACHINIST="MCH",DARKKNIGHT="DRK",ASTROLOGIAN="AST")
    selected = {}
    counted = {}
    opcodes = instructions(f)
    for i in range(143,466):
        op,a,b,c = opcodes[i]
        if op == "GETTABLE" and str(c).startswith("CLASS_JOB_"):
            job = names[c[10:]]
        if op == "SELF" and c=="GetNumOfItems":
            key = opcodes[i+1][3]
            assert f.consts[39]==1
            match(f,i+1,("GETTABLE",12,0,key),("CALL",10,3,2),("LE",0,295,10))
            counted.setdefault(job,[]).append(values[key])
        if i>=400 and op=="GETTABLE" and a in (6,7):
            selected.setdefault(job,[]).append(values[c])
    assert counted == selected and len(selected)==13
    match(f,467,("GETTABLE",11,0,"CLASS_JOB_KNIGHT"),("EQ",0,5,11),("JMP",0,12,0),
          ("SELF",11,0,"NpcTradeFake"),("GETTABLE",13,0,"NPC_TRADE_INVENTORY_MODE_NORMAL"),
          ("LOADNIL",14,15,0),("MOVE",16,6,0),("LOADK",17,1,0),("LOADBOOL",18,0,0),
          ("MOVE",19,7,0),("LOADK",20,1,0),("LOADBOOL",21,0,0),("CALL",11,11,2),("MOVE",10,11,0),
          ("JMP",0,8,0),("SELF",11,0,"NpcTradeFake"),("GETTABLE",13,0,"NPC_TRADE_INVENTORY_MODE_NORMAL"),
          ("LOADNIL",14,15,0),("MOVE",16,6,0),("LOADK",17,1,0),("LOADBOOL",18,0,0),
          ("CALL",11,8,2),("MOVE",10,11,0),("EQ",0,10,1),("JMP",0,2,0),("JMP",0,4,0),
          ("JMP",0,-28,0),("SELF",11,0,"CancelEventScene"))
    rewards = core.rows("QuestClassJobReward",schema("QuestClassJobReward").values(),{6})
    assert len(rewards)==13
    categories = core.rows("ClassJobCategory",list(classjobs.values()),{v["ClassJobCategory"] for v in rewards.values()})
    result = []
    for (_,sub),r in rewards.items():
        category = r["ClassJobCategory"]
        job, = [j for j,v in classjobs.items() if categories[category][v]]
        def row(prefix):
            cols=[(r[f"{prefix}Item[{i}]"],r[f"{prefix}Amount[{i}]"]) for i in range(4)]
            assert all((item>0 and qty==1) or (item==qty==0) for item,qty in cols)
            return [item for item,_ in cols if item]
        give,receive = row("Required"),row("Reward")
        assert selected[classjobs[job]]==give
        assert {k for k,v in sets[3].items() if v in give}=={k for k,v in sets[4].items() if v in receive}
        assert len(give)==len(receive)==(2 if job==19 else 1)
        result.append(dict(job=job,code=classjobs[job],sub=sub,category=category,give=give,receive=receive))
    assert {r["job"] for r in result} == set(members)
    return result

def query(fs,sets):
    f=method(fs,"OnScene00000")
    assert not any(row[-1] in {"QuestOffer","QuestAccepted","QuestCompleted","QuestReward","NpcTrade"}
                   for callback in fs.values() for row in instructions(callback))
    match(f,17,("SELF",8,0,"IsAnimaEquipCheck"),("MOVE",10,1,0),("MOVE",11,2,0),("MOVE",12,3,0),
          ("MOVE",13,4,0),("MOVE",14,5,0),("CALL",8,7,2),("EQ",0,8,False),("JMP",0,15,0))
    match(f,54,("EQ",1,8,2),("JMP",0,15,0))
    match(f,68,("SELF",9,0,"CancelEventScene"),("CALL",9,2,1),("JMP",0,136,0),("SELF",9,0,"CloseUIAnimaWeapon5"))
    assert f.consts[45]==0
    match(f,131,("EQ",0,9,1),("JMP",0,33,0),("SELF",10,1,"GetNumOfItems"),("GETTABLE",12,0,"QUEST_ITEM_0"),
          ("CALL",10,3,2),("MOVE",6,10,0),("LE",0,301,6),("JMP",0,17,0),
          ("SELF",10,0,"OpenAnimaWeapon5StatusReallocation"),("CALL",10,2,1),
          ("SELF",10,1,"GetNumOfItems"),("GETTABLE",12,0,"QUEST_ITEM_0"),("CALL",10,3,2),
          ("LT",0,10,6),("JMP",0,1,0),("LOADBOOL",7,1,0),("SELF",10,0,"FinishTalk"))
    match(f,166,("EQ",0,9,2),("JMP",0,3,0),("SELF",10,0,"OpenAnimaWeapon5TradeItem"),
          ("CALL",10,2,1),("JMP",0,-47,0))
    match(f,207,("LOADK",8,1,0),("LOADK",9,0,0),("RETURN",8,3,0))
    eq = method(fs,"IsAnimaEquipCheck")
    match(eq,1,("GETTABLE",7,0,"CLASS_JOB_KNIGHT"),("EQ",0,3,7),("JMP",0,32,0))
    values = constants(fs["0.0"])
    assert {k for k in values if type(k)==int}==set(range(1,49))
    assert {values[i] for i in range(1,49)} == {v for k in range(5,9) for col,v in sets[k].items() if col not in ("Item[0]","Item[13]")}
    match(eq,41,("GETTABLE",11,0,"ANIMAWEPON_ITEM"),("GETTABLE",11,11,10),("EQ",0,4,11),
          ("JMP",0,2,0),("LOADBOOL",6,1,0))
    pairs=[]
    for i,rank in enumerate((330,345,350,355)):
        m,s=[f"ANIMAWEPON_KNIGHT_{letter}_{rank}" for letter in "MS"]
        match(eq,4+i*8,("GETTABLE",7,0,m),("EQ",0,4,7))
        match(eq,7+i*8,("GETTABLE",7,0,s),("EQ",0,5,7))
        assert [values[m],values[s]] == [sets[5+i]["Item[0]"],sets[5+i]["Item[13]"]]
        pairs.append([values[m],values[s]])
    exchange=[]
    for key,row in core.rows("AnimaWeapon5TradeItem",schema("AnimaWeapon5TradeItem").values()).items():
        if key==0:
            assert not any(row.values())
            continue
        assert row["CrystalSand"]==15841 and row["ReceiveQuantity"]==2
        pay=[]
        for i in range(8):
            item,qty=row[f"Item[{i}]"],row[f"Quantity[{i}]"]
            assert (item==0 and qty==0) or (item>0 and qty>0)
            if qty: pay.append([item,qty])
        assert pay and len({k for k,v in pay})==len(pay)
        exchange.append(dict(id=key,order=row["Order"],category=row["Category"],cost=pay,sand=2))
    assert len(exchange)==13
    return dict(knight=pairs,other=sorted(values[i] for i in range(1,49)),exchange=exchange)


def inventory(ids):
    # TC projection used by ItemCatalog.Load, keyed by original EXH column; validate R10 offsets first.
    schema_cols=schema("Item")
    table=core.rows("Item",schema_cols.values(),ids)
    assert table.keys()==ids and len(schema_cols)==91
    job_slots=dict(core.scan("EquipSlotCategory",list(range(14))))
    groups={
        "ui":15, "slotCat":17, "cjc":43, "lvEquip":40, "stack":20, "sell":26, "buy":25,
        "phys":51, "mag":52, "delayMs":53, "blockRate":55, "block":56, "defPhys":57,
        "defMag":58, "materia":86, "advMeld":87, "unique":21, "untradable":22,
        "indisposable":23, "canHq":27, "icon":10, "rarity":12, "action":30,
        "series":45, "gc":44, "restrict":42, "pvpRank":41, "pvp":88, "glam":90,
        "classJobUse":49, "repairJob":33, "desynth":36, "baseParamModifier":46}
    projected={}
    for i in sorted(ids):
        row=table[i]
        v=[row[schema_cols[c]] for c in range(91)]
        slots=job_slots[v[17]]
        r=dict(id=i,name=v[9],ilvl=v[11])
        r.update({k:v[n] for k,n in groups.items() if v[n]})
        for label,t in (("slots",1),("blocked",-1)):
            if t in slots:r[label]=[j for j,code in enumerate(slots) if code==t]
        for label,k in (("mainModel",47),("subModel",48)):
            if v[k]:r[label]=str(v[k])
        params=[[v[k],v[k+1]] for k in range(59,71,2) if v[k]]
        special=[[v[k],v[k+1]] for k in range(73,85,2) if v[k]]
        if params:r["params"]=params
        if v[71]:r["setBonus"]=[v[71],v[72]]
        if special:
            if v[71]==1:r["hq"]=special
            else:r["special"]=dict(kind=v[71],param=v[72],values=special)
        projected[i]=r
    present={r["id"]:r for r in json.loads(run(["git","show",BASE+":data/original-client/items/items.json"],ROOT))["rows"]
             if r["id"] in ids}
    for i,r in present.items():
        assert all(r.get(k)==projected[i].get(k) for k in ("id","name","stack","canHq","unique","slots","cjc"))
    return table,[projected[i] for i in sorted(ids-present.keys())]


def bindings(selected):
    # Compare only this scope. Earlier optional quest counts can change after another layer lands.
    import struct
    paths=native.SCHEMA.parents[3]/"modules/quests/data"
    files={}
    for q,r in selected.items():
        scene=core.read(ROOT/f"data/story/scenes/{q}.json")
        p=(ROOT.parent/"nj4h96"/scene["source"]["raw"]).resolve()
        assert (ROOT.parent/"nj4h96/raw/luac").resolve() in p.parents
        files[q]=hashlib.sha256(p.read_bytes()).hexdigest()
    matches=[b["quest_id"] for b in native.records(paths/"quest_script_bindings.jsonl.gz")
             if b["kind"]=="quest" and b["quest_id"] in selected and b["raw_sha256"]==files[b["quest_id"]]
             and Path(b["logical_path"]).stem.lower()==selected[b["quest_id"]]["nativeId"].lower()]
    assert sorted(matches)==sorted(ids)
    callbacks={(r["raw_sha256"],r["member"]):r for r in native.records(paths/"quest_callback_contracts.jsonl.gz")
               if r["raw_sha256"] in files.values()}
    def check(q,scene,fs):
        for key in [s["handler"] for s in scene["scenes"]]+list(scene["hooks"]):
            for f in native.registered(fs,key):
                r=callbacks[files[q],key]
                assert f.path.replace(".","/")==r["function_prototype_path"]
                assert hashlib.sha256(struct.pack("<"+"I"*len(f.code),*f.code)).hexdigest()==r["instruction_bytes_sha256"]
    return files,check


def collect():
    quest=core.rows("Quest",core.fields()+["IssuerLocation","IsRepeatable"],ids)
    raw_quests={q:core.read(ROOT/f"data/story/quests/quests/{q}.json") for q in ids}
    selected={q:core.check_and_project(q,raw_quests[q],quest[q]) for q in ids}
    files,check=bindings(selected)
    npcs=core.rows("ENpcResident",["Singular"],{v["IssuerStart"] for v in quest.values()})
    levels=core.rows("Level",["Object","Type","Territory"],{v["IssuerLocation"] for v in quest.values()})
    jobs={k:v for k,(v,) in core.scan("ClassJob",[1]) if v}
    categories=core.rows("ClassJobCategory",list(jobs.values()),{34,107,1})
    assert dict(core.scan("QuestSystemDefine",[0,1]))[24]==["SEQ_FINISH",255]
    sets=core.rows("AnimaWeaponItem",[f"Item[{i}]" for i in range(14)],set(range(3,9)))
    result={}
    for q,row in sorted(selected.items()):
        assert not row["enabled"] and [s["type"] for s in row["steps"]]==["accept","report"]
        src=quest[q]
        params={src[f"QuestParams[{i}].ScriptInstruction"]:src[f"QuestParams[{i}].ScriptArg"] for i in range(50)}
        scene=core.read(ROOT/f"data/story/scenes/{q}.json")
        raw=(ROOT.parent/"nj4h96"/scene["source"]["raw"]).read_bytes()
        digest=hashlib.sha256(raw).hexdigest()
        assert digest==files[q]
        fs={f.path:f for f in native.iter_protos(native.parse(raw))}
        check(q,scene,fs)
        loc=src["IssuerLocation"]
        npc=src["IssuerStart"]
        assert src["TargetEnd"]==params["ACTOR0"]==npc==levels[loc]["Object"] and levels[loc]["Type"]==8
        assert raw_quests[q]["issuer"]["placement"]["levelId"]==loc
        assert raw_quests[q]["issuer"]["name"]==npcs[npc]["Singular"]
        assert src["IsRepeatable"] and src["ClassJobLevel[0]"]==60
        entry=dict(quest=q,name=row["name"],raw=digest,script=scene["source"]["raw"],
                   receiver=npc,npc=npcs[npc]["Singular"],level=loc,territory=levels[loc]["Territory"],
                   previous=src["PreviousQuest[0]"],repeatable=True,
                   jobs=[k for k,v in jobs.items() if categories[src["ClassJobCategory0"]][v]])
        if q==67870:
            assert params["QUEST_ITEM_0"]==15841 and not src["TodoParams[0].ToDoCompleteSeq"]
            entry.update(query(fs,sets),item=15841)
        else:
            assert src["TodoParams[0].ToDoCompleteSeq"]==255 and src["TodoParams[0].ToDoQty"]==1
            assert src["TodoParams[0].ToDoLocation[0]"]==loc
            qty=5 if q==67820 else 15
            assert params["RITEM0"]==(14899 if q==67820 else 16933)
            entry.update(item=params["RITEM0"],quantity=qty,pcs=ordinary(fs,qty),todoQty=1,gil=src["GilReward"])
            if q==67820:
                assert (src["ItemRewardType"],src["Reward[0]"],entry["gil"])==(6,6,518)
                entry.update(gear=equipment(fs,sets,jobs,entry["jobs"]))
            else:
                assert (src["ItemRewardType"],src["Reward[0]"],src["ItemCountReward[0]"],entry["gil"])==(1,16932,1,0)
                entry.update(reward=16932)
        result[q]=entry
    gear={v for d in sets.values() for v in d.values()}
    inputs={i for row in result[67870]["exchange"] for i,_ in row["cost"]}
    table,missing=inventory(gear|inputs|{16932,14899,15841,16933})
    assert all(not table[k]["CanBeHq"] and table[k]["StackSize"]==999 for k in (14899,15841,16933))
    for k in gear|{16932}:
        assert table[k]["IsUnique"] and not table[k]["CanBeHq"] and table[k]["StackSize"]==1
    for r in result[67820]["gear"]:
        assert all(table[i]["ClassJobCategory"]==r["category"] for i in r["give"]+r["receive"])
    for r in result.values():
        r["itemName"]=table[r["item"]]["Name"]
    return selected, result, missing, {i:r["Name"] for i,r in sorted(table.items())}
