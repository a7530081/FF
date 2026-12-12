"""Read local tables, proposal rows, and registered functions. Never invoke game scripts."""
import gzip
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
H = HERE.parent
WORK = H.parent
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("receivers",H/"duty-receivers/verify.py")
rc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)
c = rc.c
u = c.src
read = c.read
links = rc.links
IDS = {67152,68025,68719,70907,69985}
OTHER = ("QuestRewardOtherDisplay","CurrencyReward","CurrencyRewardCount","EmoteReward","ActionReward",
         "OtherReward","GCTypeReward","InstanceContentUnlock","Tomestone","TomestoneReward",
         "TomestoneCountReward","ReputationReward","GeneralActionReward[0]","GeneralActionReward[1]",
         "SystemReward[0]","SystemReward[1]","ItemCatalyst[0]","ItemCatalyst[1]","ItemCatalyst[2]",
         "ItemCountCatalyst[0]","ItemCountCatalyst[1]","ItemCountCatalyst[2]")


def r10():
    routes = {}
    cases = {}
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as f:
        wanted = IDS | {k+1 for k in IDS}
        for i,s in enumerate(f,1):
            r = json.loads(s)
            if r["quest_id"] in wanted:
                assert r["quest_id"] not in routes
                routes[r["quest_id"]] = (i,r)
    with gzip.open(c.branch.ROUTES.with_name("native_fixed_reward_cases.jsonl.gz"),"rt",encoding="utf8") as f:
        for i,s in enumerate(f,1):
            r = json.loads(s)
            if r["kind"] != "fixed_reward_switch" or r["quest_id"] not in IDS:
                continue
            assert r["quest_id"] not in cases and r["item_reward_type"] == 1
            assert r["native_matches_portable"] and not r["native_display_items"]
            assert not r["portable"]["items"] and not r["portable"]["required_items"]
            cases[r["quest_id"]] = i
    assert set(cases) == IDS and set(routes) == wanted
    return routes,cases


def rewards(k,tc,q,items,quote):
    assert tc["ItemRewardType"] == quote["type"] == 1
    assert all(not tc[key] for key in OTHER)
    full = read(u.ROOT/f"data/story/quests/quests/{k}.json")["rewards"]
    rw = q["rewards"]
    for field in ("gil","expFactor","expAmount","items","optionalItems"):
        assert full[field] == rw[field]
    assert tc["ExpFactor"] == rw["expFactor"] and tc["GilReward"] == rw["gil"]
    assert not any(full[x] for x in ("emote","action","generalActions","currency","instanceContentUnlock",
                                     "systemReward","otherReward","gcTypeReward","unlocks"))
    assert rw["expAmount"] is None and not rw["systemRewards"] and not quote["open"]
    assert not rw["items"] and not quote["fixed"]
    for i in range(7):
        assert not any(tc[name] for name in (f"Reward[{i}]",f"ItemCountReward[{i}]",f"Unknown{i}",f"RewardStain[{i}]"))
    optional = []
    for i in range(5):
        item,count,hq,stain = (tc[f"{field}[{i}]"] for field in
                              ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward","OptionalItemStainReward"))
        if not item:
            assert not (count or hq or stain)
            continue
        assert count > 0 and not stain and (not hq or items[item]["CanBeHq"])
        optional.append(dict(slot=i,itemId=item,count=count,hq=hq,stain=stain,name=items[item]["Name"]))
    assert optional == quote["optional"]
    assert [{a:b for a,b in row.items() if a not in ("stain","slot")} for row in optional] == rw["optionalItems"]
    assert [(e["itemId"],e["count"],e["hq"]) for e in optional] == (
        [(18208,1,True),(18214,1,True),(18220,1,True),(18232,1,True),(5633,3,False)] if k == 68025 else [])
    return optional


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    prior = {r["quest"]:r for r in read(H/"duty-post-talk/verified.json")["rows"] if r["quest"] in IDS}
    assert set(prior) == IDS and all(r["nextStage"] == 255 for r in prior.values())
    plan = read(H/"duty-stage-links/verified.json")["plan"]
    source = {}
    for k in IDS:
        row, = [s for s in plan if s["quest"] == k and s["cfc"] == prior[k]["cfc"]]
        assert row["stopBefore"] == dict(seq=prior[k]["stage"],type="talk")
        source[k] = row
    defs = {}
    for ver in ("hw","sb","ew","dt"):
        for patch in (WORK/f"{ver}-base").glob("*definitions*/*definitions.patch"):
            for q in links.added_json(patch)["quests"]:
                if q["questId"] in IDS or any(a in IDS for a in q["requirements"]["previous"]):
                    assert q["questId"] not in defs and not q["enabled"]
                    defs[q["questId"]] = q
    next_ids = {k+1 for k in IDS}
    assert set(defs) == IDS | next_ids
    native = u.native("Quest",set(defs)|{67333,67338})
    routes,cases = r10()
    seqs = {r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert seqs["SEQ_FINISH"] == 255 and "SEQ_0" not in seqs
    quotes = read(H/"quest-reward-items/quotes.json")
    # Pinned Item column names are supplied by the checked EXH reader in systems/solo-round2/native.py.
    items = c.terms.rows("Item",["Name","CanBeHq"],{18208,18214,18220,18232,5633})
    assert not any(r["Quest"] in IDS for r in c.terms.rows("AetherCurrent",["Quest"]).values())
    markers = {r["finish"]["target"]["level"] for r in prior.values()} | {r["level"] for r in prior.values()}
    markers |= {native[k]["IssuerLocation"] for k in next_ids | {67333,67338}}
    levels = u.native("Level",markers|{4498853},{"Object","Territory","Type","X","Y","Z","Radius"})
    idx = read(H/"objective-args/sources.json")
    rows = []
    unresolved = []
    for k in sorted(IDS):
        q = defs[k]
        m = prior[k]
        tc = native[k]
        npc = tc["TargetEnd"]
        assert links.digest(q) == source[k]["sha256"] and m["cfc"] == source[k]["cfc"]
        talk,report = q["steps"][-2:]
        assert (talk["seq"],talk["type"],report["seq"],report["type"]) == (m["stage"],"talk",255,"report")
        assert links.targets(talk) == [m["npc"]] and links.targets(report) == [npc] and npc != m["npc"]
        assert (levels[m["level"]]["Object"],levels[m["level"]]["Territory"]) == (m["npc"],m["zone"])
        ix, = [i for i in range(24) if tc[f"TodoParams[{i}].ToDoCompleteSeq"] == 255]
        key = f"TodoParams[{ix}]."
        level, = [v for j in range(8) if (v:=tc[key+f"ToDoLocation[{j}]"])]
        assert tc[key+"ToDoQty"] == 1 and report["areaRows"] == [dict(todoIndex=ix,rows=[level])]
        loc = levels[level]
        area = loc["Territory"]
        assert (loc["Object"],loc["Type"]) == (npc,8)
        assert m["finish"]["target"] == dict(Object=npc,Type=8,Territory=area,level=level)
        assert [q["receiver"][name] for name in ("enpcBaseId","levelRow","territoryId")] == [npc,level,area]
        line,ref = routes[k]
        assert ref["official_server_progression_verified"] is False
        end, = [r for r in ref["steps"] if r["sequence"] == 255 and r["interaction"] == "CompleteQuest"]
        assert any(t.get("actor_id") == npc and t.get("value") == "CompleteQuest" for t in end["remaining_consumers"])
        extra = [r for r in ref["steps"] if r["sequence"] == 255 and r["interaction"] != "CompleteQuest"]
        status = c.listener(tc,ref,255,npc)
        slot = status["slot"]
        visible = tc[f"QuestListenerParams[{slot}].VisibleBool"]
        assert status == m["finish"]["listener"] and not status["accept"]
        assert c.listener(tc,ref,m["stage"],m["npc"]) == m["listener"]
        assert next(r["visible"] for r in ref["raw_listeners"] if r["slot"] == slot) == visible
        tab = u.params(tc,"QuestParams",50,"ScriptArg")
        actor, = [a for a,b in tab.items() if b == npc]
        meta = idx[str(k)]
        file = (c.branch.ARCHIVE/meta["raw"]).resolve()
        assert (c.branch.ARCHIVE/"raw/luac").resolve() in file.parents and file.suffix == ".luac"
        raw = file.read_bytes()
        assert sha256(raw).hexdigest() == m["sha256"] == meta["sha256"] and meta["sha256"] in ref["callback_source_hashes"]
        reg,details = rc.script(raw)
        events = {name:rc.endpoint(reg[name],seqs,tab,actor) for name in ("IsAcceptEvent","IsAnnounce")}
        eligible = k != 69985
        assert all((e["stagePC"] is not None) == eligible for e in events.values())
        assert events["IsAcceptEvent"]["stagePC"] == m["finish"]["pc"]
        assert all(e["needsZero"] == (k != 67152) for e in events.values())
        assert visible == status["condition"] == eligible
        scene = details["scene"]
        assert scene == m["finish"]["rewardScene"] and scene != m["scene"]["number"]
        talk_fn = reg[f'OnScene{m["scene"]["number"]:05d}']
        assert talk_fn.path == m["scene"]["path"] and not {"QuestReward","QuestCompleted"} & set(talk_fn.consts)
        doc = read(u.ROOT/f"data/story/scenes/{k}.json")
        assert doc["defines"][actor]["value"] == npc
        assert [s["scene"] for s in doc["scenes"] if any(x["method"] == "QuestReward" for x in s["steps"])] == [scene]
        optional = rewards(k,tc,q,items,quotes[str(k)])
        successor, = [d for d in defs.values() if k in d["requirements"]["previous"]]
        n = successor["questId"]
        after = native[n]
        assert n == k+1 and successor["routeOrder"] == q["routeOrder"] + 10
        assert [after[f"PreviousQuest[{j}]"] for j in range(3)] == [k,0,0]
        assert after["PreviousQuestJoin"] == 1 and successor["requirements"]["previousJoin"] == "all"
        assert successor["requirements"]["previous"] == [k]
        target = successor["issuer"]
        place = after["IssuerLocation"]
        obj = after["IssuerStart"]
        assert (target["enpcBaseId"],target["levelRow"]) == (obj,place)
        assert (levels[place]["Type"],levels[place]["Object"],levels[place]["Territory"]) == (8,obj,target["territoryId"])
        assert any(s["sequence"] == 0 and s["interaction"] == "AcceptQuest" and
                   any(x.get("actor_id") == obj for x in s["remaining_consumers"]) for s in routes[n][1]["steps"])
        nxt = dict(quest=n,name=after["Name"],npc=obj,level=place,area=target["territoryId"],previous=k,
                   sameLocation=(obj,place)==(npc,level),r10Line=routes[n][0],autoAccept=False)
        row = dict(quest=k,name=tc["Name"],cfc=m["cfc"],sourceSeq=source[k]["seq"],npc=npc,actorKey=actor,
                   slot=slot,level=level,area=area,marker=level,listener=status,visible=visible,
                   behavior=tc[f"QuestListenerParams[{slot}].Behavior"],needsZero=events["IsAcceptEvent"]["needsZero"],
                   gil=tc["GilReward"],extra=tc["OtherReward"],expFactor=tc["ExpFactor"],
                   mandatoryCount=0,optionalCount=len(optional),optional=optional,events=events,
                   r10Line=line,r10FixedLine=cases[k],r10Additional=[r["interaction"] for r in extra],
                   sha256=meta["sha256"],definitionHash=source[k]["sha256"],raw=meta["raw"],**details,
                   talk=dict(stage=m["stage"],npc=m["npc"],area=m["zone"],level=m["level"],slot=m["listener"]["slot"],
                             scene=m["scene"]["number"]),next=nxt)
        if k == 67152:
            assert row["r10Additional"] == ["AcceptQuest"]*2 + ["WalkTo"]*3
            side = []
            for s in extra[:2]:
                parts = {v["field"]:v for v in s["remaining_consumers"]}
                short, = parts["SkipConditions"]["value"]["AetheryteShortcutIf"]["QuestsCompleted"]
                side_id = short+65536
                other = native[side_id]
                lv = other["IssuerLocation"]
                assert other["IssuerStart"] == parts["InteractionType"]["actor_id"] == levels[lv]["Object"]
                assert levels[lv]["Territory"] == 398 and levels[lv]["Type"] == 8
                assert other["PreviousQuest[0]"] == 67150 and other["IssuerStart"] != npc
                assert all(tc[f"QuestListenerParams[{i}].Listener"] != other["IssuerStart"] for i in range(64))
                side.append(dict(quest=side_id,npc=other["IssuerStart"],level=lv,previous=67150))
            assert {v["quest"] for v in side} == {67333,67338}
            row["sideQuestHints"] = side
        elif k == 68719:
            assert row["r10Additional"] == ["Interact"]
            warp = {v["field"]:v for v in extra[0]["remaining_consumers"]}
            eobj = warp["DataId"]["actor_id"]
            assert eobj == 2002881 and warp["TargetTerritoryId"]["value"] == area == 351
            assert (levels[4498853]["Object"],levels[4498853]["Type"],levels[4498853]["Territory"]) == (eobj,45,156)
            assert all(tc[f"QuestListenerParams[{i}].Listener"] != eobj for i in range(64))
            row["travelHint"] = dict(object=eobj,level=4498853,fromArea=156,toArea=351,required="OPEN")
        else:
            assert not extra
        if eligible:
            assert not {"YesNo","CancelEventScene"} & set(reg[f"OnScene{scene:05d}"].consts)
            rows.append(row)
        else:
            prompt = "TEXT_AKTKMF111_04449_Q4_000_344"
            choice, = [t for t in end["remaining_consumers"] if t["field"] == "DialogueChoices"]
            assert choice["value"] == [{"Prompt":prompt,"Type":"YesNo","Yes":True}]
            fn = reg["OnScene00053"]
            assert {"YesNo",prompt,"CancelEventScene"} <= set(fn.consts)
            commands = u.instructions(fn)
            yes, = [pc for pc,op in enumerate(commands) if op[0]=="SELF" and op[3]=="YesNo"]
            cancel, = [pc for pc,op in enumerate(commands) if op[0]=="SELF" and op[3]=="CancelEventScene"]
            assert yes < cancel < row["rewardPC"]
            assert all("SEQ_FINISH" not in reg[name].consts for name in events)
            row.update(reason="no-finish-predicate",yesNoPC=yes,cancelPC=cancel)
            unresolved.append(row)
    assert {r["quest"] for r in rows} == IDS-{69985} and [r["quest"] for r in unresolved] == [69985]
    counts = dict(selected=5,rows=4,open=1,noItems=sum(not r["optionalCount"] for r in rows),
                  needsZero=sum(r["needsZero"] for r in rows),differentArea=sum(r["talk"]["area"]!=r["area"] for r in rows),
                  sameNextLocation=sum(r["next"]["sameLocation"] for r in rows),optionalSlots=sum(r["optionalCount"] for r in rows))
    assert list(counts.values()) == [5,4,1,3,3,2,3,5]
    report = dict(counts=counts,live=False,registered=False,rows=rows,open=unresolved,levels=levels)
    (HERE/"verified.json").write_bytes((json.dumps(report,indent=2,ensure_ascii=False)+"\n").encode("utf8"))
    print(counts)


if __name__ == "__main__":
    main()
