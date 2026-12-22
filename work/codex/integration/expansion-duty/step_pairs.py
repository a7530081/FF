"""Produce offline result/return *correlations* for the reviewed batch MSQ steps.

Run with -I -S -B -X utf8. No writes. --rows emits only the numeric correlations,
--cs formats them for review. Nothing in this file grants admission, a victory,
a return, or a reward. A finalName/finalBase pair is at most a consistency check
on an independently proven kill. 0/0 means that even that check is unavailable.
"""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
CLIENT = ROOT / "data/original-client"
HANDOFF = ROOT / "work/codex/expansion-handoff"
TAGS = ("hw", "sb", "shb", "ew", "dt")

# Only these reviewed quest, lane, sequence and CFC combinations can be exported.
# Other quests with an extra instance-entry (e.g. 69945) require separate evidence.
SCOPE = {
    67890: ("hw-4", 6, 219), 69945: ("ew-2", 4, 789),
    67780: ("hw-4", 5, 171), 67878: ("hw-4", 3, 182), 68680: ("sb-4", 2, 585),
    68836: ("shb-1", 4, 676), 68856: ("shb-2", 2, 657), 69210: ("shb-3", 2, 692),
    69305: ("shb-4", 2, 714), 69547: ("shb-4", 4, 746), 69598: ("shb-4", 3, 777),
    69973: ("ew-3", 2, 787), 70065: ("ew-3", 1, 844), 70210: ("ew-4", 3, 896),
    70427: ("dt-1", 1, 824), 70430: ("dt-1", 4, 832),
}
HELD = {68680}
OPEN_REPORT = {69210, 69973}
EXTRA_TARGET = {69305: 2010953, 70065: 1039589, 70210: 1044263}
# Reviewed ContentTodo, group and first of the six consecutive UI text rows.
# This binds the sequence, not an encounter or an actual monster placement.
OBJECTIVES = {
    69945: (33, 0, 30200),
    68836: (6, 0, 22100), 69305: (14, 0, 24100), 69547: (20, 0, 25900),
    69598: (28, 0, 25100), 69973: (30, 0, 30300), 70065: (45, 0, 32800),
    70210: (58, 0, 35221), 70427: (72, 10, 38100),
}
CLEAR, RETURN = 5010000, 5020000
FIELDS = ("quest seq cfc content zone party entryZone entryLevel eobj handler option guide "
          "guideCount clearLevel clearSlot returnLevel returnZone returnSlot needsSeqZero "
          "receiver reportLevel reportScene finalName finalBase").split()


def require(condition, label):
    if not condition:
        raise ValueError(label)


def same(actual, expected, label):
    # In Python True == 1 == 1.0. These are different data types in the host.
    require(json.dumps(actual, sort_keys=True, allow_nan=False) ==
            json.dumps(expected, sort_keys=True, allow_nan=False), label)


def fields(obj, **values):
    for key, value in values.items():
        same(obj[key], value, "mismatch: " + key)


def unique(items, label):
    found = list(items)
    require(len(found) == 1, f"expected one {label}, found {len(found)}")
    return found[0]


def match(items, key, value):
    item = unique((v for v in items if v[key] == value), f"{key}={value}")
    same(item[key], value, key)
    return item


def distinct_keys(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def invalid_number(value):
    raise ValueError("non-finite JSON number")


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=distinct_keys, parse_constant=invalid_number)


def load():
    """Load each small index once. Never follow paths supplied in the input JSON."""
    duty = CLIENT / "duties"
    quests = CLIENT / "quests"
    catalog = read(CLIENT / "catalogue/duties.json")["duties"]
    matrix = read(HERE / "readiness.json")["rows"]
    entries = read(HANDOFF / "duty-dawn-bindings/verified.json")
    callbacks = read(HANDOFF / "duty-return/verified.json")
    objectives = read(HANDOFF / "duty-objective-roles/verified.json")
    receivers = read(HANDOFF / "duty-receivers/verified.json")
    fields(entries, hostDispatch="OPEN", physicalEntranceRequired="OPEN")
    fields(callbacks, registered=False, live=False, officialProgress=False)
    fields(objectives, registered=False, live=False, clearsProven=0)
    fields(receivers, registered=False, live=False)
    registers, books, layouts, cases = {}, {}, {}, {}
    for tag in sorted({lane.split("-")[0] for lane, _, _ in SCOPE.values()}):
        version = str(TAGS.index(tag) + 3) + "x"
        book = read(quests / f"msq-batch/{version}.json")
        fields(book, schema=1, version=version)
        books[tag] = book["quests"]
        registers[tag] = read(duty / f"e27-{tag}/register.json")
    for q, (lane, _, cfc) in SCOPE.items():
        tag = lane.split("-")[0]
        entry = match(entries["chains"], "cfc", cfc)
        area = entry["zone"]
        require(type(area) is int and 0 < area < 65536, "invalid exterior zone")
        if area not in layouts:
            layout = read(CLIENT / f"npcs/{area}.json")
            fields(layout, territory=area)
            layouts[area] = layout["eobjs"]
        # Other files, e.g. character data and historical patches, are never loaded.
        cases[q] = dict(
            ready=match(matrix, "cfc", cfc), catalog=match(catalog, "id", cfc),
            register=registers[tag],
            candidate=None if q in HELD else read(duty / f"e27-{tag}/cfc-{cfc}.json"),
            story=read(ROOT / f"data/story/msq/quests/{q}.json"),
            xdef=read(quests / f"e28-xdef-{lane}/{q}.json"),
            batch=match(books[tag], "id", q), entry=entry,
            layout=match(layouts[area], "instanceId", entry["level"]),
            callback=match(callbacks["bindings"], "cfc", cfc), objective=match(objectives["rows"], "cfc", cfc),
            receiver=match(receivers["rows"] + receivers["open"], "quest", q))
    return cases


def check_steps(q, case, r):
    seq, cfc = r["seq"], r["cfc"]
    lane = SCOPE[q][0]
    story, x, b = case["story"], case["xdef"], case["batch"]
    level = story["requirements"]["classJobLevel"]
    fields(story, id=q, order=r["order"])
    fields(x, schema=f"e28-xdef-{lane}-quest/1", lane=f"xdef-{lane}", questId=q,
           nativeId=story["nativeId"], level=level)
    fields(x["e28"], lane=f"xdef-{lane}", registered=False)
    fields(b, id=q, order=r["order"], level=level, clears=[], checks=[],
           previous=sorted(p["id"] for p in story["requirements"]["previousQuests"]))
    for content in (story["content"], x["instances"]):
        fields(content, questBattles=[])
        ref = unique(content["instanceContent"], "quest duty")
        fields(ref, cfcId=cfc, instanceContentId=r["content"], territoryId=r["zone"])
    fields(story["content"]["instanceContent"][0], instruction="INSTANCEDUNGEON0",
           levelRequired=level)
    stages = b["steps"]
    for source in (x["steps"], stages):
        same([s["seq"] for s in source], [*range(seq + 2), 255], "stage order")
    require(stages[0]["op"] == "accept" and stages[-1]["op"] == "complete" and
            all(not s["block"] and s["op"] != "blocked" for s in stages[:seq] + stages[-1:]),
            "extra batch blocker")
    same(stages[-3:-1], [dict(seq=i, op="blocked", block="instance-entry", sites=[])
                         for i in (seq, seq + 1)], "batch pair")
    arrivals = {67890: [(351, 6487638, 3)], 69945: [(987, 8951434, 2), (957, 8951443, 4)]}.get(q, [])
    same([s["seq"] for s in x["steps"] if s["type"] == "instance-entry"],
         [*range(1, len(arrivals)+1), seq, seq + 1], "extra XDEF entry")
    for n, (zone, level, scene) in enumerate(arrivals, 1):
        fields(x["steps"][n], kinds=["zone-arrival"])
        fields(stages[n], op="arrival")
        fields(unique(stages[n]["sites"], "pre-duty marker"), kind="arrival", actor=RETURN,
               instance=level, territory=zone, scenes=[scene])
    story_rows = story["objectives"]
    fields(story_rows, todoCount=seq + 2)
    same([v["index"] for v in story_rows["todos"]], list(range(seq + 2)), "todo order")
    # Slot numbers address the whole listener table, not a per-step slice.
    slots = [(s["seq"], v) for s in story_rows["sequences"] for v in s["listeners"]]
    for slot, stage, actor, role in (
            (r["clearSlot"], seq, CLEAR, "content-result"),
            (r["returnSlot"], seq + 1, RETURN, "content-result"),
            (case["receiver"]["slot"], 255, case["receiver"]["npc"], "target")):
        require(type(slot) is int and 0 <= slot < len(slots), "listener slot")
        same(slots[slot][0], stage, "slot sequence")
        fields(slots[slot][1], id=actor, role=role)
    listeners = [(stage, v["id"], v["todoIndex"], v["uint8A"]) for stage, v in slots
                 if v["id"] in (CLEAR, RETURN) or v["role"] == "content-result"]
    expected = [(n, RETURN, n-1, 15) for n in range(1, len(arrivals)+1)]
    for index, (listener, level_key, zone_key) in enumerate(
            [(CLEAR, "clearLevel", "zone"), (RETURN, "returnLevel", "returnZone")]):
        n = seq + index
        task = match(story_rows["todos"], "completesSeq", n)
        marker, zone = r[level_key], r[zone_key]
        escort = q == 69945 and index == 1
        fields(task, qty=1, levels=[marker, 9058412] if escort else [marker])
        details = task["levelDetails"]
        if escort:
            fields(details[1], levelId=9058412, territoryId=957, levelType=8, object=1039684)
            details = [details[0], *details[2:]]
        fields(unique(details, "Type 51 result marker"), levelId=marker,
               levelType=51, territoryId=zone, object=0)
        extras = [1039684] if escort else [EXTRA_TARGET[q]] if index and q in EXTRA_TARGET else []
        same([(a["id"], a["role"]) for a in task["targets"]],
             [(listener, "content-result"), *((a, "target" if escort else "area-target") for a in extras)], "task targets")
        expected.append((n, listener, task["index"], 15 if index else 1))
        step = x["steps"][n]
        extra_kind = (["interact-eobj"] if q == 69305 else ["talk"]) if extras else []
        kinds = extra_kind + ["zone-arrival"] if index else ["duty-result" if q == 69210 else "other:special"]
        fields(step, type="instance-entry", kinds=kinds, alsoTypes=extra_kind)
        require(step.get("dutyClearCfcId") is None and step.get("questBattleId") is None and
                step["kills"] == [] and not any(step.get(k) for k in
                    ("emotes", "attunes", "tradeItems", "eventItem", "actionIds", "followAreas")) and
                all(a["completesStep"] is False for a in step["interactions"]), "competing action")
        fields(unique(step["todos"], "XDEF todo"), index=task["index"], qty=1)
        fields(unique(step["areaRows"], "XDEF marker"), todoIndex=task["index"],
               levelType=51, levelRow=marker, territoryId=zone)
        same([a["enpcBaseId"] for a in step["targetEnpc"]] +
             [a["eobjId"] for a in step["targetEobj"]], extras, "secondary target")
        no_scene = [a["actor"]["id"] for a in x["sceneDispatch"]["noScene"]
                    if a["sequence"] == n and a["actor"]["id"] in (CLEAR, RETURN)]
        triggered = [a for a in step["interactions"] if a["actorId"] in (CLEAR, RETURN)]
        for actor in triggered:
            fields(actor, trigger="duty-entry")
        same(no_scene + [a["actorId"] for a in triggered], [listener], "XDEF result listener")
    same(listeners, expected, "native listener sequence")
    return [item[2] for item in expected[-2:]]

def check_duty(q, case, r, todos):
    seq, cfc, zone, party = (r[key] for key in ("seq", "cfc", "zone", "party"))
    cat, register, candidate = case["catalog"], case["register"], case["candidate"]
    require(party in (4, 8), "unexpected duty size")
    fields(cat, id=cfc, territoryType=zone, expansion=TAGS.index(r["tag"]) + 1,
           msqRequiredDirect=True, dutyClass="dungeon" if party == 4 else "trial",
           classJobLevelRequired=case["batch"]["level"])
    match(cat["msqRequiredBy"], "quest", q)
    fields(cat["members"], parties=1, totalPlayers=party, playersPerParty=party)
    fields(cat["instanceContent"], id=r["content"], roundTripToCfc=True)
    fields(register, enabled=False, registered=False)
    row = match(register["duties"] + register["heldOrOpen"], "cfc", cfc)
    fields(row, quests=[q], clearSequence=[[q, seq]], state=r["state"])
    if q in HELD:
        fields(row, state="held", territoryType=zone, party=party)
        require(row in register["heldOrOpen"] and candidate is None and
                r["e27DeathFilter"] is None, "held candidate promoted")
        return
    require(row in register["duties"], "missing candidate")
    fields(row, state="registered-inert", file=f"cfc-{cfc}.json")
    fields(candidate, cfc=cfc, instanceContent=r["content"], territoryType=zone,
           dutyClass=cat["dutyClass"], levelRequired=cat["classJobLevelRequired"],
           levelSync=cat["levelSync"], itemLevelRequired=cat["itemLevelRequired"],
           itemLevelSync=cat["itemLevelSync"], timeLimitMin=cat["timeLimitMin"])
    fields(candidate["registration"], state="registered-inert", registered=False, enabled=False)
    fields(candidate["party"], total=party)
    entry = unique(candidate["entry"]["msqQuests"], "e27 entry")
    fields(entry, id=q, instruction="INSTANCEDUNGEON0")
    same(sorted(item["id"] for item in entry["previousQuests"]), case["batch"]["previous"],
         "e27 prerequisites")
    fields(candidate["boss"]["placement"], status="OPEN")
    fields(candidate["boss"]["finalBody"], kind="finalBody",
           bnpcNameId=row["bnpcNameId"], bnpcBase=row["bnpcBase"])
    same(r["e27DeathFilter"], [row["bnpcNameId"], row["bnpcBase"]], "e27 death filter")
    completion = candidate["completion"]
    fields(completion, enabled=False, mode="duty-clear-result", finalDeathBinding=None)
    fields(unique(completion["requires"], "e27 death requirement"), kind="final-boss-death", status="OPEN")
    clear = unique(completion["clearSequence"], "e27 result")
    after = unique(completion["postResult"], "e27 return")
    fields(clear, quest=q, listener=CLEAR, todoIndex=todos[0], levelRow=r["clearLevel"], territory=zone)
    fields(after, quest=q, listener=RETURN, todoIndex=todos[1],
           levelRow=r["returnLevel"], territory=r["returnZone"])
    # Three e27 schemas encode the same transition with different field names.
    if r["tag"] == "ew":
        fields(clear, atSeq=seq, nextSeq=seq + 1, otherTerritoriesOnTodo=[])
        fields(after, atSeq=seq + 1)
    else:
        fields(clear, completesSeq=seq)
        fields(after, completesSeq=seq + 1)
        if r["tag"] != "hw":
            fields(clear, acceptedAtSeq=seq, advancesToSeq=seq + 1)
        if r["tag"] == "shb":
            fields(after, otherTargets=[EXTRA_TARGET[q]] if q in EXTRA_TARGET else [])
    for item, n in ((clear, seq), (after, seq + 1)):
        for key in ("atSeq", "completesSeq", "acceptedAtSeq", "nextSeq", "advancesToSeq"):
            if key in item:
                same(item[key], n + int(key in ("nextSeq", "advancesToSeq")), key)


def check_entry(q, case, r):
    route = unique(r["routes"], "physical entry")
    fields(route, source="layout", matchesPrevious=True)
    shared = q == 68856
    fields(r, exterior="sharedGuideMenu" if shared else "oneLocationOneGuide")
    fields(route, option=0, guideCount=2 if shared else 1)
    fields(case["layout"], instanceId=route["level"], eobjBaseId=route["eobj"])
    fields(case["layout"]["evidence"], position="client-layout")
    prev = unique(case["batch"]["steps"][-4]["sites"], "previous site")
    fields(prev, territory=route["zone"])
    entry = case["entry"]
    fields(entry, quest=q, stage=r["seq"], cfc=r["cfc"], content=r["content"],
           instanceZone=r["zone"], slot=r["clearSlot"], located=True, previousZoneMatch=True,
           level=route["level"], zone=route["zone"], eobj=route["eobj"], handler=route["handler"],
           guide=route["guide"], arraySlot=route["option"])
    choices = [dict(arraySlot=route["option"], guide=route["guide"], content=r["content"])]
    if shared:
        choices.append(dict(arraySlot=1, guide=1900752, content=20063))
    same(entry["guideOptions"], choices, "physical entry selection")
    return route


def check_return(q, case, r):
    ret, seq = case["callback"], r["seq"]
    fields(ret, quest=q, sequence=seq, cfc=r["cfc"], version=r["tag"], content=r["content"],
           instanceZone=r["zone"], constant="INSTANCEDUNGEON0")
    fields(ret["listener"], slot=r["clearSlot"], end=seq - 1, condition=True, accept=False)
    fields(ret["area"], stage=seq + 1, territory=r["returnZone"], bit=1, needsSeqZero=r["needsSeqZero"])
    fields(ret["area"]["listener"], slot=r["returnSlot"], end=seq, accept=False)
    require(type(r["needsSeqZero"]) is bool and r["clearSlot"] < r["returnSlot"] and
            r["zone"] != r["returnZone"] and r["clearLevel"] != r["returnLevel"], "ambiguous return")
    # A return may lead to a different zone from the physical entrance.
    report = case["receiver"]
    npc, level, scene, area = report["npc"], report["level"], report["scene"], r["returnZone"]
    fields(report, quest=q, sourceSeq=seq, cfc=r["cfc"], area=area, marker=level,
           needsZero=r["needsSeqZero"], sha256=ret["sha256"], r10Line=ret["r10Line"])
    fields(report["listener"], slot=report["slot"], end=seq + 1, accept=False, condition=q not in OPEN_REPORT)
    same(report.get("reason"), "no-finish-predicate" if q in OPEN_REPORT else None, "finish predicate")
    x, story, b = case["xdef"], case["story"], case["batch"]
    fields(story["target"], id=npc)
    fields(story["target"]["placement"], levelId=level, territoryId=area, levelType=8, object=npc)
    task = match(story["objectives"]["todos"], "completesSeq", 255)
    fields(task, levels=[level], qty=1)
    fields(unique(task["targets"], "report target"), id=npc, role="target")
    fields(x["receiver"], enpcBaseId=npc, levelRow=level, territoryId=area)
    fields(x["steps"][-1], type="report")
    fields(match(x["steps"][-1]["scenes"], "role", "reward"), scene=scene)
    fields(unique(b["steps"][-1]["sites"], "report site"), kind="npc",
           actor=npc, instance=level, territory=area, scenes=[scene])
    fields(b["rewards"], block="", gil=report["gil"])
    fields(report, mandatoryCount=len(b["rewards"]["items"]), optionalCount=len(b["rewards"]["optional"]))
    return npc, level, scene


def check_objective(q, case, r):
    obj = case["objective"]
    fields(obj, cfc=r["cfc"], ic=r["content"], binding=[q, r["seq"], r["content"], r["zone"]],
           candidate=r["objectivePair"], mode=r["objectiveMode"])
    if q not in OBJECTIVES:
        fields(obj, mode="noTodo", todo=0, objectives=[], candidate=None)
        if q == 67890:
            same(r["e27DeathFilter"], [5564, 6461], "Baelsar actor")
            return 5564, 6461
        return 0, 0
    todo, group, first = OBJECTIVES[q]
    fields(obj, todo=todo, group=group, mode="lookup" if q in (68836, 69305) else "literal")
    same([o["id"] for o in case["candidate"]["objectiveText"]["rows"]],
         list(range(first, first + 6)), "e27 objective text")
    same([o["text"] for o in obj["objectives"]], list(range(first, first + 6)), "objective text")
    pair = obj["candidate"]
    require(obj["mode"] in ("lookup", "literal") and len(pair) == 2 and
            all(type(n) is int and n > 0 for n in pair) and obj["todo"] > 0, "unresolved final target")
    same(pair, r["e27DeathFilter"], "objective and e27 body")
    same([o["sub"] for o in obj["objectives"]], list(range(len(obj["objectives"]))), "objective order")
    fields(obj["objectives"][-1], pairs=[pair], kind=obj["mode"])
    fields(obj["objectives"][-1], nameId=pair[0] if obj["mode"] == "lookup" else None)
    return pair


def validate(q, case):
    require(type(q) is int and q in SCOPE, "unreviewed quest")
    lane, seq, cfc = SCOPE[q]
    r = case["ready"]
    fields(r, quest=q, tag=lane.split("-")[0], seq=seq, cfc=cfc, stepType="instance-entry",
           followingType="instance-entry", stepCfc=None, victoryBound=False,
           encounterGroups=0, arrivalConfirmed=False)
    todos = check_steps(q, case, r)
    check_duty(q, case, r, todos)
    entry = check_entry(q, case, r)
    report = check_return(q, case, r)
    final = check_objective(q, case, r)
    values = (q, seq, cfc, r["content"], r["zone"], r["party"], entry["zone"], entry["level"],
              entry["eobj"], entry["handler"], entry["option"], entry["guide"], entry["guideCount"],
              r["clearLevel"], r["clearSlot"], r["returnLevel"], r["returnZone"], r["returnSlot"],
              int(r["needsSeqZero"]), *report, *final)
    row = dict(zip(FIELDS, values, strict=True))
    for key, n in row.items():
        minimum = 0 if key in ("option", "needsSeqZero", "finalName", "finalBase") else 1
        require(type(n) is int and minimum <= n < 2**31, "invalid number: " + key)
    return row


def generate(cases):
    require(set(cases) == set(SCOPE), "scope changed")
    rows = []
    for q in sorted(SCOPE):
        try:
            rows.append(validate(q, cases[q]))
        except (KeyError, IndexError, TypeError, ValueError, AttributeError) as error:
            raise ValueError(f"{q}: {error}") from error
    for key in ("cfc", "content", "zone", "entryLevel"):
        require(len({r[key] for r in rows}) == len(rows), "duplicate " + key)
    return rows


def describe(rows, cases):
    objectives = {}
    for q in sorted(OBJECTIVES):
        obj = cases[q]["objective"]
        objectives[q] = dict(todo=obj["todo"], group=obj["group"], texts=[v["text"] for v in obj["objectives"]])
    return dict(
        schema=1, listeners=[CLEAR, RETURN], reportSequence=255,
        sources=["story/msq/quests", "original-client/quests/e28-xdef-*", "original-client/quests/msq-batch",
                 "original-client/catalogue/duties", "original-client/duties/e27-*", "original-client/npcs",
                 "expansion-duty/readiness", "expansion-handoff/duty-{dawn-bindings,return,objective-roles,receivers}"],
        held=sorted(HELD), missingFinishPredicate=sorted(OPEN_REPORT),
        reportSlots={q: cases[q]["receiver"]["slot"] for q in sorted(cases)},
        objectiveRows=objectives,
        nameInferred=[q for q in sorted(cases) if cases[q]["objective"]["mode"] == "literal"],
        sharedMenu=[r["quest"] for r in rows if r["guideCount"] > 1],
        missingFinalPair=[r["quest"] for r in rows if not r["finalName"]],
        secondaryTargets=EXTRA_TARGET, verifiedAdmissions=0, verifiedVictories=0, verifiedPayments=0, rows=rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--rows", action="store_true", help="JSON array of numeric correlations only")
    modes.add_argument("--cs", action="store_true", help="numeric C# rows in FIELDS order, stdout only")
    args = parser.parse_args(argv)
    try:
        cases = load()
        rows = generate(cases)
    except (KeyError, IndexError, TypeError, ValueError, AttributeError, OSError) as error:
        print(f"step_pairs: {error}", file=sys.stderr)
        return 1
    if args.cs:
        for row in rows:
            print("new(" + ", ".join(str(row[k]) for k in FIELDS) + "),")
    else:
        print(json.dumps(rows if args.rows else describe(rows, cases), separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
