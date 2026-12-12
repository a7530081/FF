"""Pin TC placement keys and exercise optional station logic in an isolated Runs project."""
from pathlib import Path
from hashlib import sha256
from difflib import unified_diff
import copy
import gzip
import importlib.util
import json
import math
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
W=HERE.parents[1]
H=W/"expansion-handoff"
ROOT=W.parents[1]
BASE="6f32a13"
Q,N=65917,65939
BOOK="data/original-client/quests/"
GROUPS=BOOK+"spawn-groups-e25d.json"
DEFS=BOOK+"definitions-e25d.json"
RUNS="src/Reimagined.Runs/"
SERVICE=RUNS+"RunService.Quests.cs"
sys.dont_write_bytecode=True
sys.path.insert(0,str(H/"multi-talk-flags"))
import driver
spec=importlib.util.spec_from_file_location("intro",H/"contact-duty-intro/verify.py")
intro=importlib.util.module_from_spec(spec)
spec.loader.exec_module(intro)
p=intro.prev
src=p.src
read=src.read


def base(file):
    return subprocess.check_output(["git","show",BASE+":"+file],cwd=ROOT).decode("utf8").replace("\r\n","\n")


def inspect_callbacks(q,ref):
    meta=read(H/"objective-args/sources.json")[str(q)]
    path=(p.branch.ARCHIVE/meta["raw"]).resolve()
    assert (p.branch.ARCHIVE/"raw/luac").resolve() in path.parents and path.suffix==".luac"
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==meta["sha256"] and meta["sha256"] in ref["callback_source_hashes"]
    tree={f.path:f for f in src.iter_protos(src.parse(raw))}
    fs={}
    constants={}
    for f in tree.values():
        ops=src.instructions(f)
        for a,b in zip(ops,ops[1:]):
            if a[0]=="CLOSURE" and b[0]=="SETTABLE" and b[3]==a[1]:
                fn=tree[f"{f.path}.{a[2]}"]
                assert b[2] not in fs
                fs[b[2]]=src.instructions(fn)
                constants[b[2]]=fn.consts
    key="quest/003/SubFst060_00381" if q==Q else "quest/004/SubSea106_00403"
    hdr=intro.Exh(key)
    text={i:(intro.read_col(hdr,b,0),intro.read_col(hdr,b,1))
          for page,_ in hdr.pages for i,_,_,_,b in intro.load_page(key,page)[3]}
    ops=fs["IsAcceptEvent"]
    todo=fs["IsTodoChecked"]
    if q==Q:
        assert fs["IsAnnounce"]==ops and ops[9][3]=="EOBJECT0"
        assert ops[12][3]=="GetQuestBitFlag8" and ops[14][2]==1 and ops[16][3] is False
        assert "蛋後" in text[2][1] and "北方兀鷲" in text[2][1]
        assert fs["OnScene00100"][1][3]==text[56][0] and len(fs["OnScene00001"])==1
        for j,pc in enumerate((22,40)):
            assert ops[pc:pc+2]==[("GETTABLE",8,0,f"ENEMY{j}"),("EQ",0,4,8)]
            assert ops[pc+3]==("LOADK",8,2,0)
            assert (ops[pc+4][3],ops[pc+7][3])==("GetQuestUI8AL","GetQuestUI8BH")
            assert ops[pc+10:pc+13]==[("MUL",10,10,268),("ADD",7,9,10),("LT",1,7,8)]
        assert constants["IsAcceptEvent"][12]==16
        assert todo[18:21]==[("MUL",6,6,262),("ADD",5,5,6),("LE",1,263,5)]
        assert list(constants["IsTodoChecked"][6:8])==[16,2]
    else:
        assert [ops[j][3] for j in (5,8,11,21,25,33,36,40,47)]==[
            "SEQ_3","EOBJECT1","GetQuestBitFlag8","ENEMY0","GetQuestUI8AL",
            "SEQ_4","ACTOR1","GetQuestUI8AL","GetQuestBitFlag8"]
        assert ops[22]==("EQ",0,4,7) and ops[24][2]==1 and ops[28]==("LT",1,8,7)
        assert not any(o[3] in ("SEQ_2","EOBJECT0") for o in ops if o[0]=="GETTABLE")
        assert "設定篝火鐵籠" in text[2][1] and "點燃燈火" in text[3][1] and "炸彈的小指" in text[4][1]
        assert fs["OnScene00002"]==[("SELF",3,0,"Inventory"),("LOADBOOL",5,1,0),("CALL",3,3,1),("RETURN",0,1,0)]
        assert fs["OnScene00006"]==fs["OnScene00009"] and fs["OnScene00006"][1][3]==text[64][0]
        events=fs["GetEventItems"]
        assert [events[i][3] for i in (19,22,23,29,37,38,44,52,53)]==[
            "SEQ_2","ITEM0","GetQuestUI8BH","SEQ_3","ITEM1","GetQuestUI8BL","SEQ_4","ITEM1","GetQuestUI8BL"]
        info=fs["GetNpcTradeItemInfo"]
        assert [info[i][3] for i in (19,22,26)]==["SEQ_4","ACTOR1","ITEM1"] and info[27][2]==1
        assert fs["OnScene00011"][32:40]==[("SELF",6,0,"NpcTrade"),("GETTABLE",8,0,"NPC_TRADE_INVENTORY_MODE_EVENT"),
            ("LOADNIL",9,10,0),("MOVE",11,5,0),("CALL",6,6,2),("EQ",0,6,1),("JMP",0,41,0),("RETURN",6,2,0)]
    return dict(quest=q,raw=meta["raw"],sha256=meta["sha256"],sheet=key)


def evidence():
    routes={}
    with gzip.open(p.branch.ROUTES,"rt",encoding="utf8") as f:
        for i,line in enumerate(f,1):
            if i>404:break
            if i not in (382,404):continue
            r=json.loads(line)
            assert r["quest_id"]==i+65535 and r["official_server_progression_verified"] is False
            routes[r["quest_id"]]=r
    quests=src.native("Quest",{Q,N})
    levels=src.native("Level",{3838947,3838969,3838970,3929792,3929797,3929855,3921240})
    assert [(levels[lv]["Object"],levels[lv]["Territory"],levels[lv]["Type"]) for lv in
            (3838947,3929792,3929797,3921240)]==[(2001006,148,45),(2001260,138,45),(2001261,138,45),(1003246,138,8)]
    refs={2137:(Q,1,3838947,12),2205:(N,2,3929792,None),2206:(N,3,3929797,17),2207:(N,4,3921240,None)}
    hints=[]
    with gzip.open(intro.local.R10,"rt",encoding="utf8") as f:
        for i,line in enumerate(f,1):
            if i>2207:break
            if i not in refs:continue
            n,stage,lv,enemy=refs[i]
            r=json.loads(line)
            step=r["step"]
            assert (r["quest_id"],r["sequence_value"],r["runtime_verified"])==(n,stage,False)
            assert (step["DataId"],step["TerritoryId"])==(levels[lv]["Object"],levels[lv]["Territory"])
            assert math.dist(intro.xyz(step["Position"]),intro.xyz(levels[lv]))<.06
            if enemy is not None:assert step["KillEnemyDataIds"]==[enemy] and step["EnemySpawnType"]=="AfterInteraction"
            if i==2205:assert step["ItemId"]==2000343
            hints.append(i)
    assert len(hints)==4
    names=intro.rows("BNpcName",["Singular"],{590,963})
    assert [names[i]["Singular"] for i in (590,963)]==["北方兀鷲","炬光炸彈"]
    items=intro.rows("EventItem",["Singular"],{2000343,2000344})
    assert [items[i]["Singular"] for i in (2000343,2000344)]==["篝火鐵籠","炸彈的小指"]
    assert {i:r["Column9"] for i,r in src.native("EObj",{2001006,2001260,2001261},{"Column9"}).items()}=={
        2001006:Q,2001260:N,2001261:N}
    table={n:src.params(quests[n],"QuestParams",50,"ScriptArg") for n in (Q,N)}
    assert [table[N][k] for k in ("ITEM0","ITEM1","EOBJECT0","EOBJECT1","ACTOR1")]==[2000343,2000344,2001260,2001261,1003246]
    assert [table[Q][k] for k in ("EOBJECT0","SEQ_1_EOBJECT0_EVENTACTIONOK","SEQ_1_EOBJECT0_EVENTACTIONNO")]==[2001006,100,99]
    def listener(n,slot,values):
        fields=["ActorSpawnSeq","ActorDespawnSeq","Listener","ConditionType","ConditionValue"]
        assert [quests[n][f"QuestListenerParams[{slot}].{k}"] for k in fields]==values
    listener(Q,0,[1,0,2001006,0,0])
    for slot,x in [(1,[2,255,2001260,0,0]),(2,[2,1,2001260,0,0]),(3,[3,2,2001261,0,0]),(5,[4,3,1003246,0,0])]:
        listener(N,slot,x)
    groups=json.loads(base(GROUPS))["groups"]
    approved=[]
    for q,zone,seq,drop,enemy,name,first,targets in [(Q,148,1,0,12,590,1,[3838969,3838970]),(N,138,3,2,17,963,4,[3929855])]:
        doc=json.loads(base(f"data/original-client/spawns/{zone}.json"))
        g,=[g for g in groups if g["questId"]==q]
        assert g["kind"]=="quest-placed kill" and g["bnpcNameId"]==name and g["seq"]==seq and g["territoryId"]==zone
        assert g["tcName"]==names[name]["Singular"] and [v["levelRow"] for v in g["placements"]]==targets
        assert quests[q][f"TodoParams[{seq-1}].ToDoQty"]==len(targets)
        for j,v in enumerate(g["placements"]):
            lv=v["levelRow"]
            row=levels[lv]
            assert v["bnpcBaseId"]==enemy and v["spawnAtSeq"]==[seq] and v["despawnAtSeq"]==[drop]
            assert table[q][f"ENEMY{j}"]==lv
            listener(q,first+j,[seq,drop,enemy,3,lv])
            assert (row["Object"],row["Territory"],row["Type"])==(enemy,zone,9)
            assert math.dist(intro.xyz(row),v["position"])<.002 and abs(row["Yaw"]-v["yaw"])<.0001
            links={(x["bnpcBase"]["value"],x["bnpcName"]["id"]["value"])for x in doc["separate"]["legacyQuest"]
                   for pt in x["points"] if pt["instanceId"]==lv}
            assert links=={(enemy,name)}
            approved.append([q,seq,zone,lv,enemy,name,g["tcName"],seq,drop,*v["position"],v["yaw"]])
    return dict(rows=approved,hints=hints,callbacks=[inspect_callbacks(n,routes[n]) for n in (Q,N)])


def patch(path,old,new):
    assert old!=new
    return f"diff --git a/{path} b/{path}\n"+"".join(unified_diff(old.splitlines(True),new.splitlines(True),
        fromfile="a/"+path,tofile="b/"+path))


def write(name,text):
    path=HERE/name
    if name.endswith(".patch"):text=text.replace("\n \n","\n\n")
    path.write_bytes(text.encode("utf8"))
    return path


def generate(proof):
    rows=["        new("+",".join(json.dumps(v,ensure_ascii=False) for v in row)+")," for row in proof["rows"]]
    code=(HERE/"StationField.cs.in").read_text(encoding="utf8").replace("{{POINTS}}","\n".join(rows)).splitlines()
    path=RUNS+"StationField.cs"
    added="\n".join([f"diff --git a/{path} b/{path}","new file mode 100644","--- /dev/null","+++ b/"+path,
                    f"@@ -0,0 +1,{len(code)} @@",*["+"+line for line in code]])+"\n"
    old=base(SERVICE)
    updated=old
    for needle,replacement in [
        ("        foreach (var (id, progress) in log.Active)\n",
         "        AddStationField(operation,log,result);\n        foreach (var (id, progress) in log.Active)\n"),
        ("QRules().Kill(LogOf(Own(state, operation)), bnpcNameId).Select(k => k.Entry).ToList()",
         "AmbientFieldKill(LogOf(Own(state, operation)), bnpcNameId)"),
        *[(f"        var (ok, reason, entry) = rules.{action}(LogOf(career), q, ",
           f'        if(stationField!=null && questId==65939)return Refuse("{label}",questId,"station-proof-required");\n'
           f"        var (ok, reason, entry) = rules.{action}(LogOf(career), q, ")
          for action,label in (("Interact","interact"),("HandOver","hand-over"))]]:
        assert updated.count(needle)==1,needle
        updated=updated.replace(needle,replacement)
    rules=write("field.patch",added+patch(SERVICE,old,updated))
    old=base(DEFS)
    q,=[x for x in json.loads(old)["quests"] if x["questId"]==N]
    changed=copy.deepcopy(q)
    step=changed["steps"][2]
    left,right=step["targetEobj"]
    assert left==right and (left["eobjId"],left["levelRow"])==(2001260,3929792)
    step["targetEobj"]=[left]
    assert [v["headScene"] for v in step["interactions"]]==[2,6]
    for v in step["interactions"]:
        assert v["actorId"]==2001260 and v["completesStep"] is True
        v["completesStep"]=False
    def format_record(record):
        return json.dumps(record,ensure_ascii=False,indent=1).replace("\n","\n  ")
    assert old.count(format_record(q))==1
    new=old.replace(format_record(q),format_record(changed))
    data=write("lighthouse.patch",patch(DEFS,old,new))
    return [rules,data]


def run():
    proof=evidence()
    patches=generate(proof)
    def setup(tree):
        defs={q["questId"]:q for q in read(tree/DEFS)["quests"]}
        doc=read(tree/BOOK/"playable.json")
        assert not set((Q,N,65938)) & {x["questId"] for x in doc["quests"]}
        for n in (Q,N,65938):
            doc["quests"].append(defs[n])
        assert len(defs[N]["steps"][2]["targetEobj"])==1
        assert not any(x["completesStep"] for x in defs[N]["steps"][2]["interactions"])
        for n,stage,count in [(Q,1,2),(N,3,1)]:
            step=defs[n]["steps"][stage]
            assert len(step["kills"])==count and step["type"]=="kill"
            assert all(x["counter"]=="UI8AL" and x["qty"]==count and not x.get("eventEnemy") for x in step["kills"])
        (tree/BOOK/"field-only.json").write_bytes(json.dumps(doc,ensure_ascii=False).encode())
        broken=read(tree/GROUPS)
        r,=[r for r in broken["groups"] if r["questId"]==Q]
        r["placements"][1]["levelRow"]=3838969
        (tree/"wrong.json").write_bytes(json.dumps(broken,ensure_ascii=False).encode())
        shutil.copyfile(W/"ew-base/70284-service/BeforeChain.cs.in",tree/RUNS/"BeforeChain.cs")
    result=driver.replay(HERE,BASE,patches,setup,["data/jobs",GROUPS,DEFS,BOOK+"playable.json",BOOK+"quest-exp.json"])
    assert result["orders"]==2 and result["trades"]==1 and result["reloaded"]==3
    out=dict(base=BASE,registered=False,live=False,synthetic=True,
             patches=[f.name for f in patches],**proof,result=result,
             open=["host-attachment","trigger-dispatch","stage-2-completion-scene","field-floor",
                   "actual-event-item-acquisition","repeat-spawn","live"])
    write("verified.json",json.dumps(out,ensure_ascii=False,indent=2)+"\n")
    print(result)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
