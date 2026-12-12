"""Cross-check HW event trades against TC EXD, registered Lua callbacks and R10 digests."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
HW = HERE.parent
sys.path.insert(0, str(HW/"optional-talk-route"))
import verify as route

core = route.core
ROOT = core.ROOT
native = route.native


def instructions(f):
    result = []
    for word in f.code:
        op, a, b, c = native.decode_ins(word)
        if op in ("GETTABLE", "SELF", "EQ") and c >= 256:
            c = f.consts[c-256]
        if op in ("LOADK", "GETGLOBAL"):
            b = f.consts[b]
        result.append((op, a, b, c))
    return result


def item_info(f):
    # Exclude SEQ_0 before SEQ_FINISH. Slot 1 is the only entry in the return table.
    assert f.nparams == 4 and f.consts == ["GetQuestId","SEQ_0","SEQ_FINISH","ACTOR1",1,"ITEM0",0]
    assert list(map(native.decode_ins, f.code)) == [
        ("SELF",4,0,256), ("CALL",4,2,2), ("NEWTABLE",5,0,0),
        ("GETTABLE",6,0,257), ("EQ",0,2,6), ("JMP",0,1,0), ("JMP",0,25,0),
        ("GETTABLE",6,0,258), ("EQ",0,2,6), ("JMP",0,22,0),
        ("GETTABLE",6,0,259), ("EQ",0,3,6), ("JMP",0,19,0),
        ("NEWTABLE",6,14,0), ("GETTABLE",7,0,261), ("LOADK",8,4,0), ("LOADBOOL",9,0,0),
        *[("LOADK",reg,6,0) for reg in range(10,21)], ("SETLIST",6,14,1),
        ("SETTABLE",5,260,6), ("GETTABLE",6,5,1), ("RETURN",6,2,0), ("RETURN",0,1,0)]
    return f.consts[4]


def event_display(f):
    assert f.nparams == 2
    assert instructions(f)[:15] == [
        ("SELF",2,0,"GetQuestId"), ("CALL",2,2,2), ("SELF",3,1,"GetQuestSequence"),
        ("MOVE",5,2,0), ("CALL",3,3,2), ("GETTABLE",4,0,"SEQ_FINISH"), ("EQ",0,3,4),
        ("JMP",0,8,0), ("LOADBOOL",4,1,0), ("GETTABLE",5,0,"ITEM0"), ("SELF",6,1,"GetQuestUI8BH"),
        ("MOVE",8,2,0), ("CALL",6,3,2), ("LOADBOOL",7,0,0), ("RETURN",5,4,0)]


def scene_returns(functions):
    trade = instructions(functions["OnScene00002"])
    mark, = [i for i,r in enumerate(trade) if r == ("SELF",6,0,"NpcTrade")]
    assert trade[mark-22:] == [
        ("SELF",3,0,"GetQuestId"), ("CALL",3,2,2), ("SELF",4,1,"GetQuestSequence"),
        ("MOVE",6,3,0), ("CALL",4,3,2), ("LOADK",5,1,0), ("LOADK",6,1,0),
        ("MOVE",7,5,0), ("LOADK",8,1,0), ("FORPREP",6,11,0), ("SELF",10,0,"SetNpcTradeItem"),
        ("MOVE",12,9,0), ("GETGLOBAL",13,"unpack",0), ("SELF",14,0,"getNpcTradeItemInfo"),
        ("MOVE",16,9,0), ("MOVE",17,4,0), ("SELF",18,2,"GetBaseId"), ("CALL",18,2,0),
        ("CALL",14,0,0), ("CALL",13,0,0), ("CALL",10,0,1), ("FORLOOP",6,-12,0),
        ("SELF",6,0,"NpcTrade"), ("GETTABLE",8,0,"NPC_TRADE_INVENTORY_MODE_EVENT"), ("LOADNIL",9,10,0),
        ("MOVE",11,5,0), ("CALL",6,6,2), ("EQ",0,6,1), ("JMP",0,2,0),
        ("RETURN",6,2,0), ("JMP",0,0,0), ("RETURN",0,1,0)]
    assert native.decode_ins(functions["OnScene00002"].code[mark+5])[3] >= 256
    reward = instructions(functions["OnScene00003"])
    pc, = [i for i,r in enumerate(reward) if r[0]=="SELF" and r[3]=="QuestReward"]
    reg = reward[pc][1]
    jump = reward[pc+5][2]
    assert reward[pc:pc+8] == [
        ("SELF",reg,0,"QuestReward"), ("MOVE",reg+2,2,0), ("MOVE",reg+3,1,0), ("CALL",reg,4,3),
        ("TEST",reg,0,0), ("JMP",0,jump,0), ("SELF",reg+2,0,"QuestCompleted"), ("CALL",reg+2,2,1)]
    cancel = pc+6+jump
    assert reward[cancel:cancel+2] == [("SELF",reg+2,0,"CancelNpcTrade"), ("CALL",reg+2,2,1)]
    return dict(trade=mark,reward=pc,complete=pc+6,cancel=cancel)


def collect():
    # Reuse the earlier projection and its R10-to-TC callback digest comparison.
    doc, _, _ = core.build()
    audit = route.source(doc)
    selected = [r for r in doc["quests"] if len(r["steps"])==2]
    assert len(selected)==38
    ids = {r["questId"] for r in selected}
    quests = core.rows("Quest",core.fields(),ids)
    assert dict(core.scan("QuestSystemDefine",[0,1]))[24]==["SEQ_FINISH",255]
    groups = {}
    bindings = {}
    for row in selected:
        q = row["questId"]
        evidence = audit[q]
        methods = evidence["nativeItemMethods"]
        if "GetEventItems" not in methods:
            category = "other-trade" if "NpcTrade" in methods else "query" if methods else "no-item-method"
            groups[q] = dict(kind=category, name=row["name"], raw=evidence["rawSHA256"], methods=methods)
            continue
        scene = core.read(ROOT/f"data/story/scenes/{q}.json")
        raw = (ROOT.parent/"nj4h96"/scene["source"]["raw"]).read_bytes()
        assert sha256(raw).hexdigest()==evidence["rawSHA256"]
        fs = {f.path:f for f in native.iter_protos(native.parse(raw))}
        functions = {}
        for key in ("getNpcTradeItemInfo","GetEventItems","OnScene00002","OnScene00003"):
            functions[key], = native.registered(fs,key)
        qty = item_info(functions["getNpcTradeItemInfo"])
        event_display(functions["GetEventItems"])
        pcs = scene_returns(functions)
        native_quest = quests[q]
        params = {native_quest[f"QuestParams[{i}].ScriptInstruction"]:native_quest[f"QuestParams[{i}].ScriptArg"]
                  for i in range(50)}
        item = params["ITEM0"]
        receiver = evidence["endpoints"]["target"]
        assert params["ACTOR1"]==native_quest["TargetEnd"]==receiver["id"]
        assert native_quest["TodoParams[0].ToDoCompleteSeq"]==255
        assert native_quest["TodoParams[0].ToDoLocation[0]"]==receiver["level"]
        assert native_quest["TodoParams[0].ToDoQty"]==qty==1
        assert not row["enabled"] and [s["type"] for s in row["steps"]]==["accept","report"]
        assert row["steps"][1]["seq"]==255
        assert [t["enpcBaseId"] for t in row["steps"][1]["targetEnpc"]]==[receiver["id"]]
        bindings[q] = dict(quest=q, name=row["name"], receiver=receiver["id"], npcName=receiver["name"],
                           level=receiver["level"], item=item, quantity=qty, pcs=pcs,
                           prototype={k:f.path for k,f in functions.items()}, raw=evidence["rawSHA256"],
                           script=scene["source"]["raw"], category=row["requirements"]["categoryId"])
        groups[q] = dict(kind="event-item", name=row["name"])
    assert len(bindings)==9
    objects = core.rows("EventItem",["Singular","Quest"],{r["item"] for r in bindings.values()})
    levels = core.rows("Level",["Territory","Type","Object"],{r["level"] for r in bindings.values()})
    jobs = {24:"WHM",19:"PLD",8:"CRP",16:"MIN"}
    allowed = core.rows("ClassJobCategory",list(jobs.values()),{r["category"] for r in bindings.values()})
    for q,r in bindings.items():
        item = objects[r["item"]]
        assert item["Quest"]==q and item["Singular"]
        level = levels[r["level"]]
        assert level["Object"]==r["receiver"] and level["Type"]==8
        r.update(itemName=item["Singular"], territory=level["Territory"])
        c = allowed[r["category"]]
        r["fixtureJob"] = next(dict(id=i,code=name) for i,name in jobs.items() if c[name])
    assert bindings[67279]["item"]==2001806
    return [r for r in selected if r["questId"] in bindings], bindings, groups


if __name__=="__main__":
    _,result,group = collect()
    print(Counter(r["kind"] for r in group.values()))
    for q,r in result.items():
        print(q,r["itemName"],r["npcName"],r["level"],r["fixtureJob"])
