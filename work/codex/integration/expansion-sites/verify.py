"""Cross-check two reviewed field quests without accessing a character or starting the game."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OC = "data/original-client"
QDIR = f"{OC}/quests/e28-xdef-hw-1"
BINDINGS = "data/story/msq/enemy-bindings.json"
MODELS = f"{OC}/bnpc-models.json"
# Scope is explicit. The layout numbers and the references below must agree independently.
META = {
    67120: (397, "HeaVna105_01584", "patrol-search", (1011231, 5787359), (1011236, 5787491)),
    67128: (401, "HeaVna113_01592", "encounter-routes", (1011952, 5811436), (1012060, 5814139)),
}
# Object, instance, candidate scene, slot, counter, limit, (placement, base) in listener order.
GROUPS = {
    67120: (
        (2005403, 5856575, 5, 2, "BL", 2, ((5856610, 4376), (5856611, 4376))),
        (2005404, 5856576, 11, 5, "AL", 3, ((5856612, 4376), (5856613, 4376), (5856614, 4376))),
        (2005405, 5856577, 19, 9, "BH", 2, ((5856615, 4376), (5856616, 4376))),
    ),
    67128: (
        (2005409, 5857517, 5, 2, "BL", 2, ((5857532, 4381), (5857533, 4382))),
        (2005410, 5857520, 11, 5, "BH", 2, ((5857535, 4380), (5857536, 4382))),
        (2005411, 5857522, 17, 8, "AL", 1, ()),
    ),
}
# This is an index convention, not a message layout. See README for sources.
FIELDS = {"AL": 1, "AH": 2, "BL": 3, "BH": 4}
COMMUNITY_NAMES = {4381: 3895, 4380: 3896, 4382: 3897}


class Mismatch(ValueError):
    pass


def need(ok, reason):
    if not ok:
        raise Mismatch(reason)


def one(items, reason):
    values = list(items)
    need(len(values) == 1, reason)
    return values[0]


def unique(items):
    value = dict(items)
    need(len(value) == len(items), "duplicate JSON key")
    return value


def encode(data):
    return (json.dumps(data, ensure_ascii=True, indent=2, allow_nan=False) + "\n").encode()


def normal(path):
    need(path.is_file() and not path.is_symlink() and path.stat().st_size <= 4_000_000,
         f"invalid static source {path.name}")
    return path.read_bytes().removeprefix(b"\xef\xbb\xbf").replace(b"\r\n", b"\n")


def load():
    sources = {}

    def read(name):
        raw = normal(ROOT / name)
        sources[name] = hashlib.sha256(raw).hexdigest()
        return json.loads(raw, object_pairs_hook=unique)

    binds = read(BINDINGS)["quests"]
    models = read(MODELS)["bases"]
    books = {}
    for n, (area, _, lane, _, _) in META.items():
        books[n] = dict(
            main=read(f"data/story/msq/quests/{n}.json"),
            task=read(f"{QDIR}/{n}.json"),
            scenes=read(f"{QDIR}/scenes/{n}.json"),
            story=read(f"data/story/scenes/{n}.json"),
            locations=read(f"{OC}/npcs/{area}.json"),
            spawns=read(f"{OC}/e27-xter-hw/spawns/{area}.json"),
            prior=read(f"work/codex/hw-base/{lane}/verified.json"),
            bindings=binds[str(n)]["enemies"], models=models)
    return books, dict(sorted(sources.items()))


def position(row):
    p = row["position"]
    need(len(p) == 3 and all(type(x) in (int, float) and math.isfinite(x) for x in p), "coordinate")
    return p


def anchors(n, source):
    area, native, _, issuer, receiver = META[n]
    q, m, sc, story = (source[k] for k in ("task", "main", "scenes", "story"))
    loc = source["locations"]
    need(m["id"] == n and m["nativeId"] == native and
         all(d["questId"] == n and d["nativeId"] == native for d in (q, sc, story)), "quest")
    need(q["requirements"]["previous"] == [n-1] and q["requirements"]["categoryId"] == 142 and
         [row["id"] for row in m["requirements"]["previousQuests"]] == [n-1] and
         q["level"] == sc["level"] == m["requirements"]["classJobLevel"] == 50, "prerequisites")
    need(loc["territory"] == area == source["spawns"]["territory"]["territoryType"], "territory")
    need([(s["seq"], s["type"]) for s in q["steps"]] ==
         [(0, "accept"), (1, "talk"), (2, "kill"), (255, "report")], "stage order")
    need(q["definition"]["complete"] is False and sorted(o["kind"] for o in q["definition"]["open"]) ==
         (["eobj-not-placed"] * 3 + ["scene-pin-open"] if n == 67120 else
          ["eobj-not-placed"] * 2 + ["kill-name-open"] * 3), "source readiness")
    need(m["issuer"]["id"] == issuer[0] and m["target"]["id"] == receiver[0], "speaker")
    for i, (actor, where) in ((0, issuer), (1, receiver), (3, receiver)):
        row = one(q["steps"][i]["targetEnpc"], "stage actor")
        npc = one((r for r in loc["npcs"] if r["instanceId"] == where), "actor instance")
        need(row["enpcBaseId"] == npc["enpcBaseId"] == actor and row["levelRow"] == where and
             row["territoryId"] == area and math.dist(position(row), position(npc)) < 0.02, "actor link")
        action = one((a for a in q["steps"][i]["interactions"] if a["actorId"] == actor), "actor action")
        scene = one((a for a in sc["interactions"] if a["sequence"] == q["steps"][i]["seq"]
                     and a["actor"]["id"] == actor), "actor scene")
        done = i != 1 or n == 67128
        expected = {0: [0, 1], 1: [2], 3: [25 if n == 67120 else 19]}[i]
        need(action["scenes"] == [c["scene"] for c in scene["scenes"]] == expected and
             action["completesStep"] is scene["completesStep"] is done and
             action["nextSequenceOnComplete"] == scene["nextSequenceOnComplete"] ==
             (1 if i == 0 else 2 if i == 1 and done else None), "NPC progress")
    step = q["steps"][2]
    todo = m["objectives"]["todos"][1]
    need(step["alsoTypes"] == ["interact-eobj"] and todo["completesSeq"] == 2 and
         todo["qty"] == step["todos"][0]["qty"] == 3 and
         [(a["todoIndex"], a["var"], a["max"]) for a in step["counters"]] == [(1, "UI8AH", 3)],
         "total counts sites")
    return step, todo


def verify_objects(n, source, step, todo):
    area, native = META[n][:2]
    layer = "QST_" + native.split("_")[0]
    objs = [r for r in source["locations"]["eobjs"] if r["layer"] == layer]
    pairs = [(g[0], g[1]) for g in GROUPS[n]]
    need(sorted((r["eobjBaseId"], r["instanceId"]) for r in objs) == pairs, "event layer")
    need([r["eobjId"] for r in step["targetEobj"]] == [a for a, _ in pairs], "object count/order")
    rows = todo["levelDetails"]
    expected = ([(5856578+i, 51, 0) for i in range(3)] if n == 67120
                else [(where, 45, actor) for actor, where in pairs])
    need([(r["levelId"], r["levelType"], r["object"]) for r in rows] == expected and
         all(r["territoryId"] == area for r in rows), "search vs interaction IDs")
    for target in step["targetEobj"]:
        levels = target["levelRows"]
        need([(p["levelRow"], p["levelType"], p["eobjObject"]) for p in levels] == expected and
             all(p["territoryId"] == area and position(p) == position(r) for p, r in zip(levels, rows)),
             "cross-check object rows")
    points = {}
    for (obj, where), r in zip(pairs, rows):
        point = position(one((x for x in objs if x["instanceId"] == where), "missing object"))
        if n == 67120:
            old = source["prior"]["placements"][str(n)]["sites"][str(obj)]
            need(old["type"] == 45 and old["instance"] == where and math.dist(point, old["pos"]) < 0.001
                 and r["radius"] == 204 and math.dist(point, position(r)) < r["radius"], "search/object")
        else:
            need(math.dist(point, position(r)) < 0.001, "placement mismatch")
        points[obj] = point
    return points



def verify_action(source, step, actor, number, obj):
    n = source["task"]["questId"]
    row = one((r for r in step["interactions"] if r["headScene"] == number), "scene row")
    ref = one((r for r in source["scenes"]["interactions"] if r["sequence"] == 2 and
               r["headScene"] == number), "scene reference")
    story = one((s for s in source["story"]["scenes"] if s["scene"] == number), "story scene")
    confidence = "order-dp" if n == 67120 else "order-exact"
    need(actor == row["actorId"] == ref["actor"]["id"] and row["scenes"] == [number] and
         row["listenerKind"] == ("eobj" if obj else "area") and
         [p["scene"] for p in ref["scenes"]] == [number] and row["pinned"] is (n == 67128) and
         row["confidence"] == ref["confidence"] == confidence and
         row["completesStep"] is ref["completesStep"] is False and
         row["nextSequenceOnComplete"] is ref["nextSequenceOnComplete"] is None and
         row["trigger"] == ref["trigger"] == ("interact-eobj" if obj else "area-enter"), "scene pairing")
    call = story["steps"][0]
    if actor == 2005411:
        need(call["method"] == "SystemTalk" and
             call["textKey"] == "TEXT_HEAVNA113_01592_SYSTEM_000_020", "empty patrol")
    else:
        need(call["method"] == "LogMessage" and call["args"] == [{"define": "LOG_MSG_EVENT_POP_MESSAGE"}]
             and "IsBattleNpcTriggerOwner" in call["condition"], "battle notice")


def enemy(n, source, step, points, obj, index, row, base, slot):
    zone = META[n][0]
    name = f"ENEMY{index}"
    binding = source["bindings"][name]
    old = source["main"]["enemies"][index]
    label = source["story"]["defines"][name]
    need(old["instruction"] == name and
         old["layoutInstanceId"] == label["value"] == binding["layoutInstanceId"] == row and
         binding["bnpcBaseId"] == base and binding["territory"]["id"] == zone and
         binding["levelRowType"] == 9 and binding["bnpcNameId"] is None, "enemy link")
    kill = one((r for r in step["kills"] if r["bnpcBaseId"] == base), "kill")
    member = one((r for r in kill["placement"]["levelRows"] if r["levelRow"] == row), "kill marker")
    loc = one((p for p in source["spawns"]["separate"]["levelSheet"] if p["levelRowId"] == row), "layout")
    pos = position(loc)
    need(member["levelObject"] == loc["bnpcBase"]["value"] == base and member["levelType"] == 9 and
         member["listenerRow"] == slot and slot in kill["listenerRows"] and member["territoryId"] == zone and
         math.dist(pos, position(member)) < 0.001 and math.dist(pos, position(binding)) < 0.001 and
         abs(loc["yaw"]-binding["yaw"]) < 0.0001, "layout/slot")
    need(math.dist(pos, points[obj]) < (6 if n == 67120 else 23) and
         all(math.dist(pos, p) > 90 for key, p in points.items() if key != obj), "wrong patrol")
    model = binding["identityEvidence"]
    identity = (382, 3) if n == 67120 else (1101, 2)
    need(model["bnpcBaseRow"] == base and (model["modelCharaId"], model["modelType"]) == identity and
         model["scale"] == 1, "model")
    live = source["models"].get(str(base))
    if live is not None:
        need((live.get("modelChara"), live.get("modelType")) == identity and live.get("scale") == 1,
             "conflicting registered model")
    if n == 67120:
        macro = one((a for a in step["todos"][0]["textMacros"] if a["sheet"] == "BNpcName"), "name macro")
        candidate = one(kill["names"], "name link")
        need(kill["nameStatus"] == "bound-text-macro" and
             candidate["bnpcNameId"] == macro["id"] == 3893 and candidate["name"] == macro["name"], "name")
        name_id = macro["id"]
    else:
        need(not kill["names"] and kill["nameStatus"] == "unresolved", "review local names")
        name_id = COMMUNITY_NAMES[base]
    # Level 50 is separately supported by the community references, not inferred from quest level.
    return dict(instance=row, base=base, name=name_id, level=50, slot=slot, position=pos, yaw=loc["yaw"],
                model=identity[0], modelType=identity[1], scale=1, registeredModel=int(live is not None),
                nameEvidence=1 if n == 67120 else 3, levelEvidence=2)


def project(n, source):
    area, _, _, _, receiver = META[n]
    step, todo = anchors(n, source)
    points = verify_objects(n, source, step, todo)
    prior = source["prior"]
    place = prior["placements"][str(n)]
    groups = place["groups"]
    previous = one((p for p in prior["plans"] if p["Id"] == n), "previous plan")
    prior_steps = [s for s in previous["Steps"] if s["Stage"] == 2]
    need(len(groups) == len(prior_steps) == 3, "previous groups")
    summary = source["main"]
    story = source["story"]
    pairs = [(key, value) for key, value in ((p["instruction"], p["value"]) for p in summary["questParams"])
             if key.startswith(("EOBJECT", "ENEMY"))]
    hooks = story["hooks"]["IsAcceptEvent"]["steps"]
    actions = [h.get("condition", "") for h in hooks if h.get("args") == [True] and
               "== SEQ_2" in h.get("condition", "")]
    need(len(actions) == len(pairs)+1 and actions[-1].endswith("p3 == ACTOR1"), "callback coverage")
    need(len(step["interactions"]) == len(actions) and
         step["interactions"][-1]["actorId"] == receiver[0] and
         step["interactions"][-1]["completesStep"] is False, "talk does not clear")
    listeners = []
    targets = []
    sites = []
    cursor = 0
    for i, (obj, where, candidate, slot, field, limit, members) in enumerate(GROUPS[n]):
        g = groups[i]
        old = prior_steps[i]
        bit = i+1
        name = f"EOBJECT{i}"
        need(story["defines"][name]["value"] == obj and
             place["objects"][name]["slots"] == [[slot, 2]] and place["objects"][name]["id"] == obj,
             "object listener")
        need((g["actor"], g["instance"], g["area"], g["slot"], g["flag"]) ==
             (obj, where, area, slot, bit) and old["Actor"] ==
             dict(Npc=obj, Level=where, Area=area, Slot=slot) and old["Scenes"] == [], "previous placement")
        old_group = old["Group"]
        need((old_group["Field"], old_group["Limit"], old_group["Bit"]) == (field, limit, bit)
             and len(g["enemies"]) == len(old_group["Enemies"]) == len(members), "counter or limit")
        need(actions[len(listeners)].endswith("p3 == " + name), "object sequence")
        listeners.append((name, obj))
        targets.append(("EObj", obj, None))
        verify_action(source, step, obj, candidate, True)
        if not members:
            need(n == 67128 and obj == 2005411 and
                 any(h.get("args") == [False] and "== SEQ_2" in h.get("condition", "") and
                     "p3 == EOBJECT2 and 1 <= p1:GetQuestUI8AL" in h["condition"] for h in hooks),
                 "missing empty-site flag")
        enemies = []
        for j, (row, base) in enumerate(members):
            s = slot + j + 1
            expected = [row, base, s, "GetQuestUI8" + field, limit]
            record = g["enemies"][j]
            need(record[:5] == expected and g["pc"] < record[5] and
                 (i == 2 or record[5] < groups[i+1]["pc"]) and
                 old_group["Enemies"][j] == dict(Level=row, Base=base, Slot=s), "prior enemy count")
            need(actions[len(listeners)].endswith(f"p4 == ENEMY{cursor}"), "enemy order")
            listeners.append((f"ENEMY{cursor}", row))
            targets.append(("BNpcBase", base, row))
            verify_action(source, step, base, candidate + 2*(j+1), False)
            enemies.append(enemy(n, source, step, points, obj, cursor, row, base, s))
            cursor += 1
        sites.append(dict(object=obj, instance=where, position=points[obj], slot=slot, bit=bit,
                          counter=FIELDS[field], limit=limit, counterEvidence=4 if enemies else 1,
                          scene=0 if n == 67120 else candidate, candidateScene=candidate,
                          sceneEvidence=3 if n == 67120 else 1, enemies=enemies))
    need(listeners == pairs and targets ==
         [(p["kind"], p["id"], p.get("layoutInstanceId")) for p in todo["targets"]], "quest order")
    for k in step["kills"]:
        expected = [e["slot"] for s in sites for e in s["enemies"] if e["base"] == k["bnpcBaseId"]]
        need(expected and k["listenerRows"] == expected and k["qty"] == 3 and k["todoIndex"] == 1,
             "listener coverage")
    need(cursor == len(summary["enemies"]) == len(source["bindings"]) ==
         sum(len(k["placement"]["levelRows"]) for k in step["kills"]), "unaccounted enemy")
    need(not any(r["bnpcBase"]["value"] in {b for k, b, _ in targets if k == "BNpcBase"}
                 for r in source["spawns"]["ambient"]), "ambient/event collision")
    return dict(quest=n, territory=area, seq=2, required=3, progressCounter=FIELDS["AH"],
                sourceComplete=0, talkToSecondStage=int(n == 67128), sites=sites)



def self_test(books):
    """Each rejection must come from the intended constraint before any fingerprint is checked."""
    count = 0
    for n, d in books.items():
        def reject(parent, key, bad, reason):
            nonlocal count
            orig = parent[key]
            try:
                parent[key] = bad
                project(n, d)
            except Mismatch as e:
                need(str(e) == reason, f"{n} expected {reason}, got {e}")
                count += 1
            else:
                raise Mismatch(f"{n} accepted {reason}")
            finally:
                parent[key] = orig

        step = d["task"]["steps"][2]
        place = d["prior"]["placements"][str(n)]
        groups = place["groups"]
        obj = one((e for e in d["locations"]["eobjs"] if e["instanceId"] == groups[0]["instance"]), "obj")
        reject(d["task"]["requirements"], "previous", [], "prerequisites")
        reject(d["task"]["definition"], "complete", True, "source readiness")
        reject(step["counters"][0], "max", len(d["bindings"]), "total counts sites")
        reject(step["counters"][0], "var", "UI8BL", "total counts sites")
        reject(step["interactions"][0], "pinned", n == 67120, "scene pairing")
        reject(step["interactions"][0], "completesStep", True, "scene pairing")
        reject(step["interactions"][-1], "completesStep", True, "talk does not clear")
        reject(obj, "instanceId", 5856578 if n == 67120 else groups[1]["instance"], "event layer")
        reject(obj, "layer", "other", "event layer")
        reject(groups[0], "flag", 2, "previous placement")
        reject(groups[0]["enemies"][0], 3, "GetQuestUI8BH", "prior enemy count")
        reject(groups[0]["enemies"][1], 4, 1, "prior enemy count")
        reject(groups[0]["enemies"], 1, groups[0]["enemies"][0], "prior enemy count")
        reject(step["kills"][0], "listenerRows", step["kills"][0]["listenerRows"] + [42], "listener coverage")
        reject(d["bindings"]["ENEMY0"], "layoutInstanceId", groups[1]["enemies"][0][0], "enemy link")
        reject(d["bindings"]["ENEMY0"]["identityEvidence"], "modelCharaId", 0, "model")
        if n == 67120:
            reject(step["kills"][0]["names"][0], "bnpcNameId", 3895, "name")
            reject(d["main"]["objectives"]["todos"][1]["levelDetails"][0], "levelType", 45,
                   "search vs interaction IDs")
        else:
            reject(groups[2], "enemies", [groups[0]["enemies"][0]], "counter or limit")
            reject(step["kills"][0], "names", [{"bnpcNameId": 3895}], "review local names")
            reject(d["bindings"]["ENEMY1"], "layoutInstanceId", d["bindings"]["ENEMY3"]["layoutInstanceId"],
                   "enemy link")
            hooks = d["story"]["hooks"]["IsAcceptEvent"]["steps"]
            guard = one((h for h in hooks if "p3 == EOBJECT2 and 1 <= p1:GetQuestUI8AL"
                         in h.get("condition", "")), "empty-site guard")
            reject(guard, "condition", "", "missing empty-site flag")
    return count


def run():
    options = argparse.ArgumentParser(description=__doc__)
    mode = options.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="Regenerate reviewed numeric index and hashes")
    mode.add_argument("--check", action="store_true", help="Compare without writing (default)")
    options.add_argument("--self-test", action="store_true", help="Try corruptions entirely in memory")
    args = options.parse_args()
    books, sources = load()
    index = encode(dict(schema=1, quests=[project(n, d) for n, d in books.items()]))
    if args.self_test:
        count = self_test(books)
        need(index == encode(dict(schema=1, quests=[project(n, d) for n, d in books.items()])), "test isolation")
        print(f"rejected {count} negative cases")
    fingerprint = encode(dict(schema=1, algorithm="sha256-utf8-lf", sources=sources,
                              sitesSha256=hashlib.sha256(index).hexdigest()))
    outputs = {HERE / "sites.json": index, HERE / "fingerprints.json": fingerprint}
    if args.write:
        need(all(not p.is_symlink() and (not p.exists() or p.stat().st_nlink == 1) for p in outputs),
             "output must be local")
        for p, data in outputs.items():
            p.write_bytes(data)
    for p, data in outputs.items():
        saved = normal(p)
        if p.name == "fingerprints.json" and saved != data:
            previous = json.loads(saved, object_pairs_hook=unique)["sources"]
            for name in sorted(set(previous) | set(sources)):
                if previous.get(name) != sources.get(name):
                    print(f"source changed: {name}")
        need(saved == data, "review change to " + p.name)
    print(f"verified {len(sources)} sources, 2 quests, 6 sites, 11 enemy placements (static only)")


if __name__ == "__main__":
    try:
        run()
    except (Mismatch, OSError, ValueError, KeyError, IndexError, TypeError) as error:
        raise SystemExit(f"verification failed: {error}")
