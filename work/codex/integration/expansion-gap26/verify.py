"""Offline audit of one user-supplied quest chain. Never load game or server code."""
import argparse
import ast
import gzip
import json
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[4]
CLIENT = "data/original-client"
XDEF = CLIENT + "/quests/e28-xdef-hw-1"
STORY = "data/story/msq/quests"
MARKERS = "state/conversion-cache/territories"
PACKS = {401: ("a2f1", "field"), 419: ("r2t2", "town"), 433: ("r2e4", "indoor")}
# seq, NPC base, instance, zone, marker role; seq 2 retains a retry actor at the origin.
ACTORS = [(0,1012329,5853073,433,"issuer"), (1,1012353,5857242,419,"involved"),
          (2,1012353,5857242,419,"involved"), (3,1012351,5857447,401,"involved"),
          (255,1011952,5811436,401,"target")]
# seq, listener, slot, scenes, completesStep, nextSequenceOnComplete
SCENES = [(0,1012329,None,[0,1],True,1), (1,1012353,1,[3],False,None),
          (2,5020000,4,[6],False,None), (2,1012353,5,[7],False,None),
          (3,1012351,8,[10],True,255), (255,1011952,10,[12],True,None)]


def check(ok, why):
    if not ok:
        raise ValueError(why)


def one(rows, **criteria):
    matches = [r for r in rows if all(r[k] == v for k, v in criteria.items())]
    check(len(matches) == 1, f"ambiguous or absent {criteria}")
    return matches[0]


def local(root, rel):
    path = root / rel
    check(path.resolve(strict=True).is_relative_to(root), f"unexpected input outside {root.name}")
    check(path.is_file() and 0 < path.stat().st_size < 12_000_000, rel)
    return path


def read(rel):
    return json.loads(local(ROOT, rel).read_bytes())


def inputs():
    a = {"x": read(f"{XDEF}/67126.json"), "map": read(f"{XDEF}/scenes/67126.json"),
         "raw": read("data/story/scenes/67126.json"),
         "plan": read("work/codex/integration/expansion-quest/plans.json")["quests"],
         "prior": read("work/codex/hw-base/arrival-routes/verified.json"),
         "warps": read(f"{CLIENT}/travel/warps.json")["warps"],
         "room": read(f"{CLIENT}/travel/room-warps.json")["records"] +
                 read(f"{CLIENT}/travel/workshop-trial.json")["records"],
         "areas": read("data/territories/served-index.json")["territories"],
         "hw": read(f"{CLIENT}/e27-xter-hw/territories.json")["territories"]}
    for q in (67119, 67126, 67127, 67133):
        a[q] = read(f"{STORY}/{q}.json")
    for zone, (bg, _) in PACKS.items():
        a[zone] = read(f"{CLIENT}/npcs/{zone}.json")
        a[bg] = read(f"{MARKERS}/{bg}/scene/markers.json")["markers"]
    return a


def close(p, q, limit=.002):
    return len(p) == len(q) == 3 and math.dist(p, q) < limit


def marker(a, zone, group, instance):
    bg, kind = PACKS[zone]
    m = a["areas"][bg]
    check((m["territoryId"], m["served"]) == (zone, kind), f"served area {zone}")
    row = one(a[bg][group], InstanceId=instance)
    check(len(row["matrix"]) == 16 and close(row["matrix"][12:15], row["position"]), "marker transform")
    if group == "popRanges":
        doc = one(a["hw"], territory=zone, bg=bg)
        pin = one(doc["popPoints"]["markerPopRanges"], instanceId=instance)
        check(pin["layer"] == row["layer"] and close(pin["position"], row["position"]), "arrival index")
    return row


def chain(a):
    x, book = a["x"], a[67126]
    for q, ids in ((67119,[67118]), (67126,[67118]), (67127,[67126]), (67133,[67125,67132])):
        req = a[q]["requirements"]
        check(a[q]["id"] == q and req["previousQuestJoinMeaning"] == "all" and
              [r["id"] for r in req["previousQuests"]] == ids, f"prerequisite {q}")
    for q in (67126,67127):
        req = a[q]["requirements"]
        check(req["classJobCategory"]["id"] == 142 and req["classJobLevel"] == 50 and not req["questLock"], "level / class")
    req = x["requirements"]
    check((req["previous"], req["previousJoin"], req["categoryId"], req["classJobLevel"]) ==
          ([67118], "all", 142, 50), "converted prerequisite")
    for prize in (x["items"]["rewards"], book["rewards"]):
        check((prize["gil"], prize["expFactor"], prize["items"], prize["optionalItems"]) ==
              (517, 400, [], []), "reward")
    check(x["zone"]["aetherytes"] == [] and x["items"]["eventItems"] == [] and
          not a["map"]["questBattleIds"], "ancillary route conditions need review")
    check((book["target"]["id"], book["target"]["placement"]["levelId"]) ==
          (a[67127]["issuer"]["id"], a[67127]["issuer"]["placement"]["levelId"]) == (1011952,5811436), "handoff")
    n = one(a["plan"], questId=67127)
    site = n["steps"][0]
    check(n["previous"] == [67126] and (site["seq"], site["op"], site["npc"], site["instance"],
          site["territory"], site["scenes"]) == (0,"accept",1011952,5811436,401,[0,1]), "next plan")
    check(close(site["position"], x["steps"][-1]["targetEnpc"][0]["position"]), "next position")
    npc = one(a[401]["npcs"], instanceId=5811436)
    one(npc["handlers"], kind="Quest", handlerId=67127, role="issuer+target")


def actors(a):
    x = a["x"]
    check([s["type"] for s in x["steps"]] == ["accept","talk","unknown","talk","report"], "new step type")
    for step, (seq, npc, row, zone, role) in zip(x["steps"], ACTORS, strict=True):
        actor = one(step["targetEnpc"], enpcBaseId=npc, levelRow=row, territoryId=zone)
        n = one(a[zone]["npcs"], enpcBaseId=npc, instanceId=row)
        m = marker(a, zone, "eventNpcs", row)
        check(a[zone]["territory"] == zone and step["seq"] == seq and len(step["targetEnpc"]) == 1 and
              n["levelRow"]["row"] == row and n["levelRow"]["territory"] == zone and
              close(actor["position"], n["position"]) and close(n["position"], m["position"]), f"placement {seq}")
        one(n["handlers"], kind="Quest", handlerId=67126, questId=67126, role=role, level=50)
        spawn = n["spawn"]
        check((spawn["policy"] == "standing" if seq == 255 else
               spawn["policy"] == "quest-gated" and 67126 in spawn["questIds"]), f"NPC gate {seq}")
    for stage in x["steps"][1:3]:
        area = one(stage["areaRows"], levelRow=5857263, territoryId=419, levelType=51)
        check(area["levelRow"] != stage["targetEnpc"][0]["levelRow"], "search area is not an actor")
    one(a[433]["eobjs"] + a[433]["levelOnlyEobjs"], eobjBaseId=2005334, instanceId=5822002)
    generic = one(a[419]["npcs"], enpcBaseId=1011211, instanceId=5583054)
    ticket = one(a[419]["npcs"], enpcBaseId=1012353, instanceId=5857242)
    check(generic["spawn"]["policy"] == "standing" and generic["position"] == ticket["position"] and
          ticket["spawn"]["questIds"] == [67126], "overlap")
    one(generic["handlers"], kind="Warp", handlerId=131188)
    check(not any(h["kind"] == "Warp" for h in ticket["handlers"]), "ticket handler changed")


def scenes(a):
    x, doc, raw, book = a["x"], a["map"], a["raw"], a[67126]
    check(all(t["questId"] == 67126 and t["nativeId"] == book["nativeId"] for t in (x,doc,raw)), "quest identity")
    check(x["capabilities"] == ["cutscene","scene-zone-move"] and x["definition"]["complete"] and
          doc["readiness"]["stepsWithoutMapping"] == [1] and not doc["readiness"]["mappedForPlay"], "reassess readiness")
    check(not doc["questBattleIds"] and x["steps"][2]["kinds"] == ["talk","zone-arrival"], "arrival kind")
    entries = book["objectives"]["sequences"]
    listeners = [(s["seq"], v["id"], v["todoIndex"], v["uint8A"]) for s in entries for v in s["listeners"]]
    check([(t["completesSeq"], t["levels"]) for t in book["objectives"]["todos"]] ==
          [(1,[5857263]), (2,[5857263]), (3,[5857447]), (255,[5811436])], "todo placement")
    check(listeners[4:6] == [(2,5020000,1,15),(2,1012353,1,1)], "arrival vs ticket")
    for seq, actor, slot, ids, done, after in SCENES:
        it = one(doc["interactions"], sequence=seq, headScene=ids[0])
        act = one(one(x["steps"], seq=seq)["interactions"], actorId=actor)
        check(it["actor"]["id"] == actor and it["actor"]["listenerRow"] == slot and
              (slot is None or listeners[slot][:2] == (seq, actor)), f"listener {seq}")
        check([j["scene"] for j in it["scenes"]] == act["scenes"] == ids and
              [j["scene"] for j in it["playPlan"]] == ids and
              all(s["completesStep"] is done and s["nextSequenceOnComplete"] == after for s in (act,it)), f"scene {ids}")
    check(not any(it["completesStep"] for it in doc["interactions"] if it["sequence"] in (1,2)), "transition changed")
    for key, value in (("ACTOR2",1012353), ("TERRITORYTYPE0",401), ("POPRANGE0",5858677), ("CUT_SCENE_N_01",793)):
        check(raw["defines"][key]["value"] == value == one(book["questParams"], instruction=key)["value"], key)
    for hook in ("IsAcceptEvent","IsAnnounce"):
        tests = [i["condition"] for i in raw["hooks"][hook]["steps"] if i["args"] == [True]]
        for suffix in ("SEQ_1 and p3 == ACTOR2", "SEQ_2 and p3 == BASE_ID_TERRITORY_TYPE",
                       "SEQ_2 and not (p3 == BASE_ID_TERRITORY_TYPE) and p3 == ACTOR2"):
            check(any(c.endswith(suffix) for c in tests), hook)
    calls = {s["scene"]: s["steps"] for s in raw["scenes"]}
    first, again = (one(calls[i], method="YesNo") for i in (3,7))
    check(first["textKey"] == again["textKey"] and first["args"][-1]["define"] == "DEFAULT_NO", "same prompt")
    one(calls[3], method="CancelEventScene", condition=f"ret#{first['id']} == false")
    check(all(not t["args"] for t in calls[3] if t["method"] == "return") and
          any(t["method"] == "return" and t["args"] == [{"result":again["id"]}] for t in calls[7]), "distinct returns")
    check([t["method"] for t in calls[6]] == ["BeginCutScene","PlayCutScene","EndCutScene","return"], "arrival clip")
    one(calls[6], method="PlayCutScene", args=[{"define":"CUT_SCENE_N_01"}])
    one(one(doc["interactions"], headScene=6)["scenes"][0]["cutscenes"], id=793)
    for i, method in ((0,"QuestOffer"),(1,"QuestAccepted"),(12,"QuestReward"),(12,"QuestCompleted")):
        one(calls[i], method=method)
    prior = a["prior"]
    old = one(prior["plans"], Id=67126)
    check(prior["registered"] is False and prior["synthetic"] is True and
          prior["placements"]["67126"]["travel"][1:] == [419,401,4,5857242] and
          [s["Scenes"] for s in old["Steps"]] == [[0,1],[3],[6],[10],[12]] and
          old["Steps"][2]["Actor"]["Slot"] == 5 and old["Steps"][2]["Movies"] == [793], "old synthetic assumptions")


def transport(a):
    for warp, origin, base, instance, destination, pop in (
            (131192,419,1011217,5583546,433,5822004), (131195,433,2005334,5822002,419,5827750),
            (131188,419,1011211,5583054,401,5835987)):
        route = one(a["warps"], warpRow=warp, destTerritory=destination, popRange=pop)
        holder = one(route["holders"], sourceId=base, territory=origin, destPopRangeId=pop)
        placement = one(holder["placements"], instanceId=instance)
        pin = marker(a, origin, "eventObjects" if origin == 433 else "eventNpcs", instance)
        check(close(placement["position"], pin["position"]), f"origin {warp}")
        to = marker(a, destination, "popRanges", pop)
        if holder["destPosition"] is not None:
            check(close(holder["destPosition"], to["position"]), f"destination {warp}")
    check(not a["r2e4"]["exits"], "new walking exit")
    other = {e["InstanceId"]: e["destination"]["destInstanceId"] for e in a["r2t2"]["exits"]
             if e["destination"]["territoryType"] == 401}
    check(other == {5866200:5866155, 5866213:5866152}, "other exits")
    landing = one(a["x"]["zone"]["popRanges"], levelRow=5858677, territoryId=401, instruction="POPRANGE0")
    quest = marker(a, 401, "popRanges", 5858677)
    normal = marker(a, 401, "popRanges", 5835987)
    check(quest["layer"] == "QST_HeaVna111" and normal["layer"] == "QST_WARP_01" and
          close(quest["matrix"][12:15], landing["position"]) and 5858677 not in other.values(), "mission landing")
    return round(math.dist(quest["position"], normal["position"]), 4)


def audit(a):
    chain(a)
    actors(a)
    scenes(a)
    return transport(a)


def registration(a):
    # Read the two selectors as source text. Do not import client code.
    front = local(ROOT, "work/original-client-run/expansion_quests.py").read_text("utf-8-sig")
    allowed, = [ast.literal_eval(v.value) for v in ast.parse(front).body if isinstance(v, ast.Assign) and
                any(isinstance(n,ast.Name) and n.id=="ALLOWED" for n in v.targets)]
    host = local(ROOT, "src/Reimagined.Runs/ExpansionQuestTrials.cs").read_text("utf-8-sig")
    reviewed = host.split(" Reviewed = ",1)[1].split("};",1)[0]
    approved = set(map(int, re.findall(r'\[(\d{5})\]\s*=\s*"[0-9a-fA-F]{64}"', reviewed)))
    plans = {p["questId"] for p in a["plan"]}
    check(all(67127 in ids for ids in (plans,approved,allowed)), "67127 is not registered")
    return dict(plan=67126 in plans, front=67126 in allowed, host=67126 in approved,
                roomExit=any(r["warpRow"]==131195 and r["instanceId"]==5822002 for r in a["room"]))


def reference(a):
    # This optional reference is untrusted. Only inspect fixed files as data, by bounded lines.
    root = ROOT.parent / "FFXIV_TW73_R10_2026-12-10"
    check(not root.is_symlink() and root.resolve() == root, "indirect reference directory")
    def rows(label, expected):
        rel = "modules/quest_execution/data/" + label + ".jsonl.gz"
        total, found = 0, []
        with gzip.open(local(root,rel), "rb") as stream:
            for n in range(1, 12001):
                line = stream.readline(1_000_001)
                if not line:
                    break
                total += len(line)
                check(len(line) <= 1_000_000 and total <= 100_000_000, "reference input bound")
                if b"67126" in line and (row := json.loads(line)).get("quest_id") == 67126:
                    found.append((n,row))
                    if len(found) == expected:
                        return found
        raise ValueError("missing reference " + label)
    gates = rows("objective_gates",3)
    check([(g["sequence"],g["territory_id"],g["actor_id"]) for _,g in gates] ==
          [(1,433,2005334),(1,419,1012353),(3,401,1012351)] and
          all(g["server_transition_proven"] is False for _,g in gates), "reference gates")
    prompt = one(a["raw"]["scenes"], scene=3)
    choice, = gates[1][1]["remaining_conditions"][0]["value"]
    check(choice["Yes"] is True and choice["Type"]=="YesNo" and
          choice["Prompt"] == one(prompt["steps"],method="YesNo")["textKey"], "reference confirmation")
    (p, progress), = rows("quest_progress_execution",1)
    (r, catalog), = rows("quest_runtime_catalog",1)
    check(progress["official_server_progression_verified"] is False and
          catalog["official_server_transition_verified"] is False, "review source confidence")
    check([(v["sequence_value"],v["step"].get("DataId"),v["step"]["InteractionType"]) for v in catalog["route_steps"]] ==
          [(0,1012329,"AcceptQuest"),(1,2005334,"Interact"),(1,None,"WalkTo"),(1,1012353,"Interact"),
           (3,1012351,"Interact"),(255,None,"AttuneAetheryte"),(255,1011952,"CompleteQuest")], "reference order")
    return dict(gateLines=[n for n,_ in gates], progressLine=p, routeLine=r)


def self_test(a):
    # One change at a time in memory. No edits to the project or save state.
    attacks = [
        (a[67126]["requirements"]["previousQuests"][0], "id", 67125),
        (a[67133]["requirements"], "previousQuestJoinMeaning", "any"),
        (a[67127]["issuer"], "id", 1012351),
        (one(a["plan"],questId=67127)["steps"][0], "instance", 5857447),
        (a["x"]["items"]["rewards"], "gil", 0),
        (a["x"]["requirements"], "categoryId", 0),
        (a["x"]["steps"][2], "type", "talk"),
        (a["x"]["steps"][1]["targetEnpc"][0], "levelRow", 5857263),
        (one(a[419]["npcs"],instanceId=5857242), "enpcBaseId", 1011211),
        (one(a[419]["npcs"],instanceId=5857242)["spawn"], "questIds", []),
        (a["map"]["readiness"], "mappedForPlay", True),
        (a["map"], "questBattleIds", [1]),
        (a["raw"]["defines"]["POPRANGE0"],"value",5835987),
        (one(a["raw"]["scenes"],scene=6)["steps"][1], "args", []),
        (one(one(a["raw"]["scenes"], scene=3)["steps"],method="CancelEventScene"),"condition","ret#4 == true"),
        (one(a["warps"],warpRow=131195), "popRange", 5822004),
        (one(a["warps"],warpRow=131188), "popRange", 5858677),
        (one(a["a2f1"]["popRanges"], InstanceId=5858677), "layer", "QST_WARP_01"),
        (a["x"]["zone"]["popRanges"][0], "position", [-738.3898,-105.0891,463.7454]),
        (a["prior"]["placements"]["67126"]["travel"], 3, 5),
        (a["prior"], "registered", True),
        (a["x"]["zone"], "aetherytes", [1]),
        (a[67126]["objectives"]["sequences"][2]["listeners"][0], "uint8A", 1),
        (a["x"]["steps"][2]["interactions"][0], "nextSequenceOnComplete", 3),
        (one(a["warps"],warpRow=131188)["holders"][0], "sourceId", 1012353),
        (one(a["r2t2"]["exits"],InstanceId=5866200)["destination"], "destInstanceId", 5858677),
        (one(a["a2f1"]["popRanges"],InstanceId=5858677), "matrix", [0]*16),
        (one(a["map"]["interactions"],headScene=6)["scenes"][0]["cutscenes"][0], "id", 0),
    ]
    for seq, _, _, ids, done, _ in SCENES:
        event = one(a["map"]["interactions"],headScene=ids[0])
        attacks.extend([(event,"completesStep",not done), (event,"sequence",seq + 1),
                        (event["actor"],"listenerRow",99), (event["scenes"][0],"scene",127)])
    for n,(container, key, value) in enumerate(attacks):
        before = container[key]
        try:
            container[key] = value
            audit(a)
        except ValueError:
            pass
        else:
            raise ValueError(f"undetected drift {n}")
        finally:
            container[key] = before
    audit(a)
    return len(attacks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--r10", action="store_true", help="also cross-check three fixed offline reference tables")
    parser.add_argument("--self-test", action="store_true", help="test memory-only source mutations")
    args = parser.parse_args()
    data = inputs()
    result = dict(quest=67126, landingSeparation=audit(data), registration=registration(data),
                  nextQuest=67127, nextInstance=5811436, measuredLive=False)
    if args.r10:
        result["reference"] = reference(data)
    if args.self_test:
        result["rejectedChanges"] = self_test(data)
    print(json.dumps(result,sort_keys=True))
