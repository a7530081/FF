"""Build the 724-entry main-story delta from the local TC tables (ef63ec79 baseline).

Use the repository Python with -I -S -B -X utf8. The default is read-only.
A row is an inventory entry. Only individual, reviewed operations can be open.
"""
from __future__ import annotations

import argparse
from collections import Counter
from functools import lru_cache
import hashlib
import importlib
import json
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
QUESTS = Path("data/original-client/quests")
STORY = Path("data/story")
REVIEW = Path("work/codex/integration")
OUTPUT = QUESTS / "msq-batch"
VERSIONS = dict(arr="2x", hw="3x", sb="4x", shb="5x", ew="6x", dt="7x")
COUNTS = dict(zip(VERSIONS.values(), (22, 126, 148, 152, 152, 124)))
# Matches QuestCatalog.OfflineContinuation.cs, including the data variant of 66992.
ARR_FILES = {66726: "e27-gap-data-1", 66897: "e27-gap-cap-2", 66992: "e27-gap-data-4"}
BUILD = "2026.11.05.0000.0000"
# Frozen (id, story order, source lane, predecessors), independent of later host registrations.
BASELINE = "bcde7767365b43989d33dde084bc6de1e7e93a58dc1de119c5cab32cd2c9dac2"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def data_bytes(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read(root, relative, limit=2_000_000):
    path = root / relative
    require(path.resolve(strict=True) == path and path.is_relative_to(root) and
            0 < path.stat().st_size <= limit, f"unexpected input: {relative}")
    return json.loads(path.read_text(encoding="utf-8-sig"))


def indexed(rows, key):
    result = {}
    for row in rows:
        q = row[key]
        require(type(q) is int and q > 0 and q not in result, f"bad or duplicate {key}: {q}")
        result[q] = row
    return result


@lru_cache(maxsize=2)
def inventory(root):
    """Get IDs from the original partition, never by counting newly added trial files."""
    root = Path(root).resolve()
    chain = read(root, STORY / "msq/chain.json")
    counts = read(root, REVIEW / "story-coverage/counts.json")
    gaps = read(root, REVIEW / "expansion-gaps/quests.json")
    compiled = read(root, QUESTS / "expansion-routes.json")
    require(chain["schemaVersion"] == counts["schema"] == compiled["schema"] == 1 and
            chain["installedBuild"] == BUILD and gaps["schema"] == 3, "source version mismatch")
    rows = indexed(chain["quests"], "id")
    xdefs = indexed(gaps["rows"], "id")
    routes = set(indexed(compiled["quests"], "questId"))
    pending = {q for q, row in xdefs.items() if row["status"] == "unregistered"}
    denied = set(counts["ids"]["host_deny"])
    require(len(rows) == 1035 and len(xdefs) == 737 and len(denied) == 23 and
            len(pending) == 717 and len(routes) == 19 and routes <= pending and
            denied & xdefs.keys() == {q for q, row in xdefs.items() if row["status"] == "excluded"}
            and set(ARR_FILES) == set(counts["ids"]["arr_no_source"]) - {69421, 70057},
            "inconsistent MSQ partition")
    gaps = (pending - routes) | denied | set(ARR_FILES)
    require(len(gaps) == 724 and gaps <= rows.keys(), "invalid MSQ gap count")
    lanes = {q: xdefs[q]["lane"] if q in xdefs else "arr" for q in gaps}
    signature = [[q, rows[q]["order"], lanes[q], rows[q]["prev"]] for q in sorted(gaps)]
    require(digest(data_bytes(signature)) == BASELINE, "MSQ baseline changed")
    require(all(xdefs[q]["previous"] == rows[q]["prev"] for q in gaps & xdefs.keys()),
            "XDEF prerequisite mismatch")
    return {q: (lanes[q], rows[q]) for q in sorted(gaps, key=lambda n: rows[n]["order"])}


@lru_cache(maxsize=2)
def item_index(root):
    table = read(root, "data/original-client/items/items.json", 12_000_000)
    require(table["schema"] == "original-client-items/1", "unexpected item schema")
    return indexed(table["rows"], "id")


def context(root, id):
    """Read one baseline quest. Shared item data is read-only by convention."""
    root = Path(root).resolve()
    require(type(id) is int and id in inventory(root), f"not a baseline gap: {id}")
    lane, chain = inventory(root)[id]
    filename = f"{id}.json"
    directory = QUESTS / (ARR_FILES.get(id, "trial") if lane == "arr" else f"e28-xdef-{lane}")
    # The 19 trials carry reviewed dispatch overlays, including 65963's third offer scene.
    mapping = (QUESTS if id in ARR_FILES else directory) / "scenes" / filename
    story = read(root, STORY / "msq/quests" / filename)
    raw = read(root, STORY / "scenes" / filename)
    definition = read(root, directory / filename)
    if lane == "arr":
        require(definition["sceneMapFile"] == mapping.relative_to(QUESTS).as_posix(),
                f"unexpected ARR dispatch source: {id}")
    dispatch = read(root, mapping) if (root / mapping).is_file() else {}
    require(story["id"] == raw["questId"] == definition["questId"] == id and
            story["nativeId"] == raw["nativeId"] == definition["nativeId"] and
            story["order"] == chain["order"] and story["name"] == chain["name"] and
            story["requirements"]["classJobLevel"] == definition["level"] == chain["level"] and
            definition["requirements"]["previous"] == chain["prev"] and
            [p["id"] for p in story["requirements"]["previousQuests"]] == chain["prev"],
            f"quest identity or prerequisites changed: {id}")
    require(not dispatch or (dispatch["questId"] == id and dispatch["nativeId"] == story["nativeId"]),
            f"scene identity mismatch: {id}")
    return dict(root=root, id=id, story=story, raw=raw, definition=definition, dispatch=dispatch,
                lane=lane, items=item_index(root))


# Digest over the four parsed source records of every row in narrative order.
# No file-system timestamps, Git metadata or user configuration participate.
SOURCE_PIN = "4c296ea37a72442f0f14d3ccc4e8748b5edc4f9c907e9158d382c3f7d0bade4d"
CHECKS = {66992: [66990, 66991], 70127: [65955]}
CLEARS = {65899: [59, 60, 61]}
REQUIREMENT_FIELDS = {"previousQuests", "previousQuestJoin", "previousQuestJoinMeaning",
                      "classJobCategory", "classJobLevel", "acceptChecks"}
OTHER_GATES = {"questLock", "classJobLevel2", "classJobCategory1", "classJobRequired",
               "grandCompany", "grandCompanyRank", "startClassVariant"}


def criteria(ctx):
    q, story, definition = ctx["id"], ctx["story"], ctx["definition"]
    req, other = story["requirements"], definition["requirements"]
    require(set(req) == REQUIREMENT_FIELDS | OTHER_GATES and
            not any(req[k] or other.get(k) for k in OTHER_GATES) and not other.get("startClassJobId"),
            f"unsupported eligibility: {q}")
    prev = [e["id"] for e in req["previousQuests"]]
    category = req["classJobCategory"]["id"]
    require(type(req["previousQuestJoin"]) is int and req["previousQuestJoin"] == 1 and
            req["previousQuestJoinMeaning"] == other["previousJoin"] == "all" and
            1 <= len(prev) <= 3 and len(set(prev)) == len(prev) and q not in prev and
            all(p["isMsq"] is True and integer(p["id"], 65536, 99999) for p in req["previousQuests"])
            and prev == other["previous"] and
            category == other.get("categoryId", (other.get("classJobCategory") or {}).get("id")) == 142 and
            type(req["classJobLevel"]) is int and 50 <= req["classJobLevel"] <= 100,
            f"unsupported prerequisite: {q}")
    checks = sorted(e["questId"] for e in req["acceptChecks"])
    clears = sorted(e["cfcId"] for e in story["content"]["instanceContent"]
                    if e["instruction"] == "Quest.InstanceContent")
    require(checks == CHECKS.get(q, []) and clears == CLEARS.get(q, []) and
            (not clears or sorted(e["cfcId"] for e in definition["instances"]) == clears),
            f"unverified eligibility checks: {q}")
    return dict(id=q, order=story["order"], name=story["name"], level=req["classJobLevel"],
                category=category, previous=sorted(prev), checks=checks, clears=clears)


def blocked(seq, reason):
    return dict(seq=seq, op="blocked", sites=[], block=reason)


def integer(n, minimum=1, maximum=2_147_483_647):
    return type(n) is int and minimum <= n <= maximum


def code(value):
    return type(value) is str and (not value or re.fullmatch(r"[a-z0-9][A-Za-z0-9_-]{0,79}", value))


def validate_rewards(ctx, rewards):
    require(set(rewards) == {"gil", "expFactor", "items", "optional", "block"} and
            integer(rewards["gil"], 0, 10_000) and integer(rewards["expFactor"], 0, 400) and
            code(rewards["block"]),
            "invalid rewards")
    require(not rewards["block"] or not any(rewards[k] for k in ("gil", "expFactor", "items", "optional")),
            "blocked reward still carries payment")
    for key, cap in (("items", 4), ("optional", 5)):
        require(type(rewards[key]) is list and len(rewards[key]) <= cap and
                len({r["id"] for r in rewards[key]}) == len(rewards[key]), "invalid item list")
        for prize in rewards[key]:
            require(set(prize) == {"id", "count", "hq"} and integer(prize["id"]) and
                    integer(prize["count"]) and type(prize["hq"]) is bool, "invalid prize")
            item = ctx["items"].get(prize["id"])
            require(item and (not prize["hq"] or item.get("canHq")), "unknown or invalid HQ prize")


def _validate_move(move, seq):
    require(isinstance(move, dict) and set(move) == {"territory", "pop", "position", "yaw"}
            and integer(move["territory"]) and integer(move["pop"]) and 0 <= seq <= 255
            and type(move["position"]) is list and len(move["position"]) == 3
            and all(type(v) in (int, float) and math.isfinite(v) and abs(v) < 100000 for v in move["position"])
            and type(move["yaw"]) in (int, float) and abs(move["yaw"]) <= math.tau,
            f"invalid travel destination: {seq}")


def validate_stage(source, stage, script, *, verified_delivery=None, verified_hunt=None, verified_search=None,
                   verified_contact=None, trial_trade=False, quest_id=None):
    seq = source["seq"]
    fields = {"seq", "op", "sites", "block"}
    if stage["op"] in ("say", "probe"):
        # A hint click or standing on a marker cannot complete either operation.
        targets = stage["sites"]
        require(verified_contact == stage and seq == stage["seq"] and 0 < seq < 255
                and not stage["block"] and 1 <= len(targets) <= 5
                and len({t["instance"] for t in targets}) == len(targets)
                and set(stage) == fields | ({"counter"} if len(targets) > 1 else set())
                and all(len(t["scenes"]) == 1 and script[t["scenes"][0]] == 1
                        and not t["fade"] and "move" not in t and 0 < t["scenes"][0] < 65536
                        and t["clips"] in ([], t["scenes"]) for t in targets), "invalid action trigger")
        if stage["op"] == "say":
            require(source["type"] in ("talk", "interact-eobj")
                    and (len(targets)==1 or stage["counter"]=="UI8AL")
                    and sorted(t["sayBit"] for t in targets)==list(range(1,len(targets)+1))
                    and len({t["sayText"] for t in targets})==1
                    and all(t["kind"] in ("npc","eobj") and t["sayMode"]=="include"
                            and t["sayRadius"] == 1 and t["sayText"].strip()
                            and script[t["sayHint"]] == 1 and t["sayHint"]+1 == t["scenes"][0]
                            for t in targets), "invalid local speech")
        else:
            require(source["type"]=="unknown" and source["kinds"]==["other:special"] and len(targets)==1
                    and targets[0]["kind"]=="probe" and targets[0]["actor"]==5010000
                    and targets[0]["radius"]==(9 if targets[0]["probeItem"]==2002243 else 15)
                    and not targets[0]["clips"]
                    and integer(targets[0]["probeItem"], 2000000,2999999), "invalid event-item probe")
        return
    if stage.get("op") == "wild":
        require(source["type"] == "kill" and stage == verified_hunt and not stage["sites"]
                and stage["seq"] == seq and not stage["block"] and stage["objectives"], "unverified field hunt")
        return
    if stage.get("op") == "kill":
        sites = stage["sites"]
        if "triggers" in stage:
            # Some XDEF rows only list the first instance per base. A full
            # listener/placement check by the provider is mandatory instead.
            objects = stage["triggers"]
            require(stage == verified_hunt and type(objects) is list and 1 <= len(objects) <= 4
                    and stage["seq"] == seq and 1 <= seq < 255 and not stage["block"]
                    and 0 < len(sites) <= 8 and len({s["instance"] for s in sites + objects}) == len(sites + objects)
                    and {s["enemy"]["range"] for s in sites} == {t["instance"] for t in objects if "searchOnly" not in t}
                    and stage.get("huntGroupCounter") == ("UI8AH" if len(objects) > 1 else None),
                    "unverified trigger and encounter placement")
            for t in objects:
                order = t["scenes"]
                watch = t.get("eventAction") == 56
                require((watch and t["kind"] == "eobj" and order == [] and len(objects) == 1
                         and source["type"] == "station-proof" and not source["kills"] and "searchOnly" not in t
                         or not watch and t["kind"] == "eobj" and len(order) == 2 and order[1] == order[0]+1
                         or t["kind"] == "npc" and len(objects) == len(order) == 1 and "eventAction" not in t)
                        and not t["fade"] and not t["clips"] and
                        ("eventAction" not in t or integer(t["eventAction"]) and t["eventAction"] in (50, 56)) and
                        ("searchOnly" not in t and "searchCounter" not in t or t.get("searchOnly") is True
                         and t.get("searchCounter") in ("UI8AL","UI8BH") and "eventAction" in t) and
                        all(script[n] == 1 for n in order) and
                        all(s["enemy"]["center"] == t["position"] and s["enemy"]["scene"] == (-1 if watch else order[-1])
                            and (not watch or s["enemy"]["wave"] == 1 and s["enemy"]["counter"] == "")
                            and s["territory"] == t["territory"] for s in sites if s["enemy"]["range"] == t["instance"]),
                        "invalid trigger identity")
            return
        station = source["type"] == "station-proof" and not source["kills"] and verified_hunt == stage
        require(set(stage) == fields and stage["block"] == "" and stage["seq"] == seq
                and 1 <= seq < 255 and (station or source["type"] == "kill")
                and type(sites) is list and 0 < len(sites) <= 8 and (station or 0 < len(source["kills"]) <= len(sites)),
                "invalid encounter stage")
        # Station exports omit their kills. Only the independently replayed
        # binding may project the full, unique Type 9 placements.
        available = ({s["instance"]: dict(bnpcBaseId=s["actor"], territoryId=s["territory"], position=s["position"])
                      for s in sites} if station else {})
        for k in source["kills"]:
            if "levelRow" in k:
                require(k["levelRow"] not in available, "duplicate encounter row")
                available[k["levelRow"]] = k
                continue
            require(verified_hunt == stage and k["placement"]["levelRows"], "unreviewed nested encounter placement")
            for point in k["placement"]["levelRows"]:
                require(point["levelType"] == 9 and point.get("levelObject", k["bnpcBaseId"]) == k["bnpcBaseId"]
                        and point["levelRow"] not in available, "mismatched encounter placement")
                available[point["levelRow"]] = dict(point, bnpcBaseId=k["bnpcBaseId"])
        # XDEF can fold repeated actors into one slot. Only a full replay of
        # the reviewed listener/Level provider may supply the missing point.
        if len(available) < len(sites) and verified_hunt == stage:
            by_base = Counter(k["bnpcBaseId"] for k in available.values())
            for site in sites:
                if site["instance"] not in available and by_base[site["actor"]] == 1:
                    available[site["instance"]] = dict(bnpcBaseId=site["actor"], territoryId=site["territory"],
                                                       position=site["position"])
        require(len(available) == len(sites), "ambiguous encounter placement")
        for site in sites:
            k = available.pop(site.get("instance"), None)
            require(k and set(site) == {"kind", "actor", "instance", "territory", "position",
                                        "scenes", "clips", "fade", "enemy"} and site["kind"] == "enemy"
                    and all(integer(site[key]) for key in ("actor", "instance", "territory"))
                    and site["actor"] == k["bnpcBaseId"] and site["territory"] == k["territoryId"]
                    and site["position"] == k["position"] and site["scenes"] == site["clips"] == []
                    and site["fade"] is False, "invalid encounter placement")
            e = site["enemy"]
            human = e.get("human") is True
            keys = {"nameId", "name", "model", "scale", "yaw", "range", "center", "radius", "counter", "scene", "wave"}
            require(set(e) == (keys | {"human"} if human else keys) and isinstance(e["name"], str) and e["name"].strip()
                    and all(integer(e[key]) for key in ("nameId", "range", "scene", "wave"))
                    and (verified_hunt == stage and type(e["model"]) is int and e["model"] == 0
                         if human else integer(e["model"]))
                    and e["counter"] in ("", "UI8AL", "UI8BH") and e["wave"] <= 8
                    and len(e["center"]) == len(site["position"]) == 3
                    and all(type(v) in (int, float) and math.isfinite(v) and abs(v) < 100000
                            for v in (*e["center"], *site["position"], e["radius"], e["scale"], e["yaw"]))
                    and 0 < e["radius"] <= 100 and 0 < e["scale"] <= 10 and abs(e["yaw"]) <= math.tau,
                    "invalid encounter identity")
        return
    if "counter" in stage:
        sites = stage["sites"]
        grouped = stage["op"] == "mixed" and stage["counter"] == "" and verified_contact == stage
        rescue = grouped and all(t["kind"] == "npc" for t in sites)
        survey = (grouped and source["type"] == "investigate" and len(sites) == 4 and
                  Counter((s["kind"], s.get("flag")) for s in sites) ==
                  {("npc", "UI8AL"): 2, ("eobj", "UI8BH"): 2})
        split = stage["op"] == "deliver" and stage == verified_delivery and all("tradeCount" in t for t in sites)
        flags = [site["flag"] for site in sites if "flag" in site]
        require(set(stage) == fields | {"counter"} and type(sites) is list and
                1 <= seq < 255 and stage["op"] in ("talk", "interact", "deliver", "wait", "mixed") and
                stage["counter"] in ("", "UI8AL", "UI8AH") and 2 <= len(sites) <= 5 and
                ((bool(stage["counter"]) and len(source["todos"]) == 1 and source["todos"][0]["qty"] == len(sites))
                 or grouped and sorted(Counter(flags).values()) == sorted(v["qty"] for v in source["todos"])
                 or (not stage["counter"] and len(source["todos"]) == len(sites)
                     and all(todo["qty"] == 1 for todo in source["todos"]))) and
                len({s["actor"] for s in sites}) == len({s["instance"] for s in sites}) == len(sites) and
                len({s["territory"] for s in sites}) == 1, f"invalid counted objective: {seq}")
        if stage["op"] == "deliver":
            require(stage == verified_delivery and len({s.get("eventItem") for s in sites}) == 1
                    and len(source.get("targetEnpc", ())) == len(sites)
                    and not any(s.get("clips") or (s.get("fade") and not split) for s in sites), "invalid multiple delivery")
        if flags or not stage["counter"]:
            require((split or stage["op"] in ("talk", "wait", "mixed") or stage["op"] == "interact" and
                 verified_contact == stage and all("selectItem" in t for t in sites)) and len(flags) == len(sites)
                    and (len(set(flags)) == len(flags) or grouped) and
                    stage["counter"] not in flags and set(flags) <= {"UI8AL","UI8AH","UI8BL","UI8BH","UI8CL","UI8CH"},
                    "invalid per-target counter")
        shared = {k: stage[k] for k in fields}
        mixed = stage["op"] == "mixed"
        if mixed:
            require(survey or rescue and source["type"] == "talk"
                    and len(set(flags)) > 1 and {t.get("eventAction") for t in sites} == {None, 26}
                    or verified_contact == stage and stage["counter"] == "UI8AH" and len(flags) == len(sites)
                    and (len(sites) >= 3 or {(s["kind"], s["flag"], s.get("eventAction")) for s in sites}
                         == {("npc", "UI8AL", None), ("eobj", "UI8BH", 54)})
                    and {s["kind"] for s in sites} == {"npc","eobj"} and source["type"] == "interact-eobj"
                    and source.get("alsoTypes") == ["talk"], "unverified mixed objective")
        for site in sites:
            require("move" not in site, "movement on counted objective")
            effective = source
            if mixed:
                timed = "eventAction" in site
                require((rescue or timed == (site["kind"] == "eobj")) and not site["clips"] and not site["fade"] and
                        (len(site["scenes"]) == 2 and site["scenes"][1] == site["scenes"][0]+1
                         and site.get("eventAction") in ((26,) if rescue else (7,54) if survey else (2,31,41,54)) if timed else len(site["scenes"]) == 1),
                        "invalid mixed target")
                shared["op"] = "wait" if timed else "talk"
                effective = source if timed else dict(source, type="talk")
            part = dict(shared, sites=[{k:v for k,v in site.items() if k != "flag"}])
            validate_stage(effective, part, script, verified_delivery=verified_delivery,
                           verified_contact=part if verified_contact == stage else None)
        return
    if "departure" in stage:
        fields.add("departure")
        require((stage["op"] == "arrival" and source.get("kinds") == ["talk", "zone-arrival"])
                or (stage["op"] in ("talk", "complete") and seq > 0),
                "unexpected travel contact")
    require(set(stage) == fields and integer(stage["seq"], 0, 255) and
            stage["seq"] == seq and type(stage["sites"]) is list and code(stage["block"]),
            f"invalid step contract: {seq}")
    op = stage["op"]
    if op == "blocked":
        require(stage["block"] and not stage["sites"], f"unsafe closed step: {seq}")
        return
    expected = {"accept": "accept", "talk": "talk", "interact-eobj": "interact",
                "wait-at-location": "wait", "deliver-item": "deliver", "report": "complete"}
    if source["type"] == "enter-area" and op == "talk" and stage == verified_search:
        expected["enter-area"] = "talk"
    mixed_range = (source["type"] == "talk" and source.get("kinds") == ["kill", "talk"]
                   and source.get("kills") == [] and len(stage["sites"]) == 1 and "halfHeight" in stage["sites"][0])
    ride_range = (source["type"] == "talk" and source.get("kinds") == ["reach-target", "talk"]
                  and source.get("kills") == [] and len(stage["sites"]) == 1 and "halfHeight" in stage["sites"][0])
    if (source["type"] == "enter-area" or mixed_range or ride_range) and op == "arrival" and stage == verified_contact:
        expected[source["type"]] = "arrival"
    if source["type"] == "investigate" and op == "wait" and verified_contact == stage:
        expected["investigate"] = "wait"
    if source["type"] == "talk" and op == "wait" and verified_contact == stage:
        expected["talk"] = "wait"
    if source["type"] == "interact-eobj" and op == "wait":
        expected["interact-eobj"] = "wait"
    if seq == 255 and source["type"] == "interact-eobj" and verified_contact == stage:
        expected["interact-eobj"] = "complete"
    if (source["type"] == "instance-entry" and source.get("kinds") == ["zone-arrival"]
            and (quest_id, seq) in {(67890, 1), (69945, 1), (69945, 2)}):
        expected["instance-entry"] = "arrival"
    if source["type"] == "unknown" and (source.get("kinds") == ["zone-arrival"] or "departure" in stage
                                           or stage == verified_contact and source.get("kinds") == ["talk", "zone-arrival"]):
        expected["unknown"] = "arrival"
    if source.get("contentKind") == "zone-arrival-or-event-end" and source.get("kinds") == ["content-result"]:
        expected["content-result"] = "arrival"
    require(op == expected.get(source["type"]) and (op == "accept") == (seq == 0) and
            (op == "complete") == (seq == 255) and not stage["block"] and len(stage["sites"]) == 1,
            f"unverified operation: {seq}")
    site, = stage["sites"]
    fields = {"kind", "actor", "instance", "territory", "position", "scenes", "clips", "fade"}
    report_return = (op == "complete" and "departure" in stage and "rewardScene" in site and
                     site.get("move", {}).get("territory") == stage["departure"]["territory"] and
                     "prompt" not in site and site["fade"] and len(site["scenes"]) == 3 and
                     site["clips"] == site["scenes"][:1])
    timed_reward = op == "complete" and "eventAction" in site
    if timed_reward:
        fields.add("eventAction")
        require(verified_contact == stage and type(site["eventAction"]) is int and site["fade"]
                and "prompt" not in site and "eventItem" not in site and "rewardScene" in site
                and (site["kind"] == "eobj" and site["eventAction"] == 1
                     and site.get("move", {}).get("territory") == site["territory"]
                     or site["kind"] == "npc" and site["eventAction"] == 26 and "move" not in site),
                "unverified timed reward")
    cylinder = "halfHeight" in site
    if cylinder:
        fields.update(("radius", "halfHeight"))
        if ride_range:
            require(op == "arrival" and stage == verified_contact and "departure" not in stage and "move" not in site
                    and all(type(site[k]) in (int, float) and math.isfinite(site[k]) and 1 <= site[k] <= limit
                            for k, limit in (("radius", 145), ("halfHeight", 100))), "invalid riding zone")
        else:
            require(op == "arrival" and stage == verified_contact and "departure" not in stage
                    and (source["type"] == "enter-area" or mixed_range)
                    and site.get("move", {}).get("territory") == site["territory"]
                    and integer(site["radius"], 1, 145) and integer(site["halfHeight"], 1, 100), "invalid event cylinder")
    if "move" in site:
        require(cylinder or timed_reward or op in ("talk", "interact", "wait") or (op in ("accept", "deliver") and site["kind"] == "npc"
                and (site["clips"] == site["scenes"][-1:] or op == "deliver" and site.get("tradeCount") and
                     verified_delivery == stage and site["fade"] and not site["clips"] or op == "accept" and site["scenes"] == [0, 1]
                     and site["fade"] and not site["clips"] and site["move"]["territory"] != site["territory"]))
                or (op == "arrival" and seq == 1 and "departure" not in stage and verified_contact == stage
                and site["territory"] != site["move"]["territory"] or op == "arrival" and "departure" in stage
                and site["move"]["territory"] == stage["departure"]["territory"]) or (op == "complete" and site["kind"] == "npc"
                and (report_return or site["move"]["territory"] == site["territory"] or
                 "rewardScene" not in site and not site["fade"] and len(site["scenes"]) == 2 and
                 site["scenes"][1] == site["scenes"][0]+1 and site["clips"] == site["scenes"][1:] or
                 site.get("prompt") == "normal" and "rewardScene" in site and site["fade"] and
                 len(site["scenes"]) == 3 and site["clips"] == site["scenes"][1:2])), "unexpected movement objective")
        fields.add("move")
        _validate_move(site["move"], seq)
    # Another quest can use this very NPC without boarding a transport.
    transit_pair = (quest_id, seq) in ((69183, 4), (69318, 1))
    require(not transit_pair or "departure" in stage, "missing linked departure")
    if "departure" in stage:
        contact = stage["departure"]
        # The gap in the first passage consists of five bystander scenes.
        # The second passage continues onward after a fresh confirmation.
        linked = transit_pair and verified_contact == stage and type(contact) is dict and (
            (op == "arrival" and seq == 4 and site["actor"] == 5020000 and site["instance"] == 10810334
             and site["territory"] == 818 and site["scenes"] == site["clips"] == [24] and not site["fade"]
             and "move" not in site and contact.get("actor") == 1030333 and contact.get("instance") == 7937220
             and contact.get("territory") == 813 and contact.get("scenes") == [30] and not contact.get("fade")
             and contact.get("move", {}).get("pop") == 7954162) or
            (op == "talk" and seq == 1 and site["actor"] == 1033888 and site["instance"] == 8370933
             and site["territory"] == 844 and site["scenes"] == [3] and not site["clips"] and site["fade"]
             and site.get("prompt") == "normal" and site.get("move", {}).get("pop") == 8401635
             and site["move"]["territory"] == 351 and contact.get("actor") == 1030533
             and contact.get("instance") == 8049587 and contact.get("territory") == 819
             and contact.get("scenes") == [10] and contact.get("fade") is True
             and contact.get("move", {}).get("pop") == 8011414))
        require(not transit_pair or linked, "wrong linked departure")
        require(type(contact) is dict and set(contact) == fields | {"move"} and
                contact["kind"] == "npc" and contact["territory"] != site["territory"] and
                contact["move"]["territory"] == site["territory"] and
                contact["clips"] == [] and len(contact["scenes"]) == 1 and
                (linked or ((contact["scenes"] == [site["scenes"][-1] + 1] or verified_contact == stage and
                  contact["scenes"] == [site["scenes"][-1] + 2] and len(site["scenes"]) == 1 and
                  site["clips"] == site["scenes"] and not site["fade"] and "move" not in site) if op == "arrival" else
                 report_return and contact["scenes"][0] > site["scenes"][-1] or
                 op == "complete" and verified_contact == stage and "move" not in site and
                 site.get("rewardScene") == site["scenes"][-1] and len(site["scenes"]) == 2 and
                 not site["fade"] and site["clips"] == site["scenes"][-1:]
                 and contact["scenes"][0] > site["scenes"][-1] or
                 op == "talk" and len(site["scenes"]) == 2 and site["fade"] and
                 contact["scenes"][0] == site["scenes"][1] + 1 == site["scenes"][0] + 2 and
                 site["clips"] == site["scenes"][1:] and site.get("move", {}).get("territory") == contact["territory"] or
                 len(site["scenes"]) == 1 and contact["scenes"][0] > site["scenes"][0] and
                 (((contact["fade"] is True or op == "complete" and verified_contact == stage and
                     not site["fade"] and not site["clips"] and contact["scenes"][0] >= site["scenes"][0] + 2
                     or op == "talk" and contact["fade"] is False
                     and contact["scenes"][0] >= site["scenes"][0] + 2) and "move" not in site) or
                  (contact["scenes"][0] == site["scenes"][0] + 1 and
                   (site["clips"] == site["scenes"] or op == "talk" and verified_contact == stage and
                    site["fade"] and not site["clips"]) and
                   (op == "complete" and "move" not in site or op == "talk" and
                    site.get("move", {}).get("territory") == contact["territory"]))))),
                "invalid departure contact")
        # Travel through a gate never claims a reward, even at the report step.
        travel_seq = min(seq, 254)
        validate_stage(dict(source, type="talk", seq=travel_seq),
                       dict(seq=travel_seq, op="talk", block="", sites=[contact]), script)
    if "prompt" in site:
        fields.add("prompt")
        order = site["scenes"]
        normal = site["prompt"] == "normal"
        movie = len(order) == 2 and order[1] == order[0] + 1 and site["clips"] == order[1:]
        require((op == "talk" and site["kind"] == "npc" and
                 (movie and site["prompt"] in ("normal", "flag")
                  or len(order) == 1 and not site["clips"] and (
                      normal and site["fade"] and "move" in site or
                      verified_contact == stage and not site["fade"] and (
                         normal and "move" not in site or site["prompt"] == "direct" and "move" in site))
                  or normal and len(order) == 2 and
                   order[1] == order[0] + 1 and not site["clips"] and site["fade"] and "move" not in site
                  or normal and "move" in site and site["fade"] and order == list(range(order[0], order[0]+3))
                  and (site["clips"] == order[-1:] or not site["clips"] and
                       site["move"]["territory"] == site["territory"])))
                or (op == "wait" and normal and (site.get("eventAction") == 12 or
                    verified_contact == stage and site.get("eventAction") == 13 and movie and "move" in site) and
                (site["fade"] or verified_contact == stage and movie and "move" in site) and
                    len(order) in (2, 3) and order == sorted(order) and site["clips"] in ([], order[-1:]))
                or (op == "complete" and normal and "rewardScene" in site and
                    (movie or site["fade"] and ("move" in site or verified_contact == stage) and len(order) == 3 and site["clips"] == order[1:2])),
                "invalid prompt and movie")
    if "rewardScene" in site:
        fields.add("rewardScene")
        reward = site["rewardScene"]
        final_movie = (verified_contact == stage and "eventItem" in site and not site["fade"]
                       and site["scenes"] == [reward-2, reward-1, reward] and site["clips"] == [reward])
        opening_film = (verified_contact == stage and "eventItem" not in site and "prompt" not in site
                        and site.get("move", {}).get("territory") == site["territory"]
                        and site["scenes"] == [reward-1, reward] and site["clips"] == [reward-1])
        middle_film = (verified_contact == stage and "eventItem" not in site and not site["fade"]
                       and "prompt" not in site and site.get("move", {}).get("territory") == site["territory"]
                       and site["scenes"] == [reward-2, reward-1, reward] and site["clips"] == [reward-1])
        pair = site["scenes"] == [reward - 1, reward] and site["clips"] in ([], [reward])
        if timed_reward:
            require(site["eventAction"] == 1 and integer(reward, 4, 65535)
                    and site["scenes"] == list(range(reward-3, reward+1)) and site["clips"] == [reward]
                    or site["eventAction"] == 26 and integer(reward, 2, 65535) and pair and not site["clips"],
                    "invalid timed reward sequence")
        else:
            require(op == "complete" and site["kind"] == "npc" and ("move" not in site or "prompt" in site
                    or report_return or opening_film or middle_film or pair and "eventItem" not in site and
                    (site["fade"] and not site["clips"] or not site["fade"] and site["clips"] == [reward]
                     and site["move"]["territory"] == site["territory"]))
                    and integer(reward, 2, 65535) and (pair or opening_film or final_movie or
                        site["scenes"] == [reward - 1, reward] and site["clips"] == [reward - 1] and not site["fade"] or
                        site["scenes"] == [reward - 2, reward - 1, reward] and (report_return or site["clips"] == [reward - 1]
                        or "tradeItems" in site and (not site["clips"] or site["clips"] == [reward] and not site["fade"]))),
                    "invalid report prelude")
        if "tradeItems" in site:
            fields.add("tradeItems")
            items = site["tradeItems"]
            require(verified_contact == stage and len(items) in (1,2) and len(items) == len(set(items))
                    and all(integer(v, 2000000, 2999999) for v in items)
                    and not set(site).intersection(("prompt","eventItem","move")), "unverified field turn-in")
        if "eventItem" in site:
            fields.update(("eventItem", "heldFrom"))
            if "collectSeq" in site:
                fields.update(("collectSeq","collectStart","tradeCount"))
                if "collectInstance" in site:
                    fields.update(("collectInstance","collectField"))
                    require(integer(site["collectInstance"]) and site["collectField"]=="UI8CL"
                            and site["tradeCount"]==1 and site["collectStart"]==0, "invalid pickup station")
                require(verified_contact == stage and site["heldFrom"] == site["collectSeq"]
                        and integer(site["collectSeq"], 1, 254) and integer(site["collectStart"], 0, 14)
                        and integer(site["tradeCount"], site["collectStart"]+1, 15),
                        "unverified collection receipt")
            require((pair or final_movie) and integer(site["eventItem"], 2000000, 2999999)
                    and integer(site.get("heldFrom"), 1, 255) and "prompt" not in site
                    and "departure" not in stage, "invalid report item")
    if op == "deliver" and "tradeCount" in site:
        # Per-receiver Lua proofs override monotone scene estimates only for
        # a certified binding. A single ToDo unit can consume multiple items.
        fields.update(("eventItem","tradeCount","tradeCounter","heldFrom"))
        require(verified_delivery is not None and seq == verified_delivery["seq"] and
                any(site == {k:v for k,v in t.items() if k != "flag"} for t in verified_delivery["sites"])
                and site["kind"] == "npc" and integer(site["eventItem"], 2000000, 2999999)
                and integer(site["tradeCount"], 1, 15) and integer(site["heldFrom"], 1, seq)
                and site["tradeCounter"] in ("UI8BH", "UI8CH", "UI8DH")
                and site["scenes"] == [site["scenes"][0], site["scenes"][0]+1] and not site["clips"]
                and all(t.get("flag") != site["tradeCounter"] for t in verified_delivery["sites"])
                and any(t.get("enpcBaseId") == site["actor"] for t in source["targetEnpc"]),
                "uncertified split delivery")
    elif op == "deliver":
        fields.add("eventItem")
        scenes = site.get("scenes")
        targets = source.get("targetEnpc", ())
        interactions = source.get("interactions", ())
        trades = [v for v in interactions if v.get("completesStep") is True]
        qty = 1
        if verified_delivery is not None:
            # Extended shapes require independent revalidation against the script and listeners.
            require(op == verified_delivery["op"] and seq == verified_delivery["seq"] and
                    site in verified_delivery["sites"], "uncertified delivery site")
            qty = len(verified_delivery["sites"])
            targets = [a for a in targets if a.get("enpcBaseId") == site["actor"]]
            trades = [v for v in interactions if v.get("headScene") == scenes[0] and v.get("handsOverItems")]
        require(site.get("kind") == "npc" and integer(site.get("eventItem"), 2000000, 2999999)
                and (site.get("fade") is False or verified_delivery is not None and len(scenes) == 2)
                and type(scenes) is list and len(scenes) in (2, 3)
                and integer(scenes[0], 1, 65536-len(scenes))
                and scenes == list(range(scenes[0], scenes[0]+len(scenes)))
                and (site.get("clips") == scenes[2:] or verified_delivery is not None
                     and len(scenes) == 2 and site.get("clips") == scenes[1:] and not site["fade"])
                and len(source.get("todos", ())) == 1 and integer(source["todos"][0].get("qty"), qty, qty)
                and len(targets) == 1 and not source.get("targetEobj")
                and targets[0].get("enpcBaseId") == site.get("actor")
                and targets[0].get("levelRow") == site.get("instance")
                and targets[0].get("territoryId") == site.get("territory")
                and len(trades) == 1 and (trades[0].get("actorId") == site.get("actor")
                     or verified_delivery is not None and len(scenes) == 2 and site["clips"] == scenes[1:]
                     and trades[0].get("confidence") == "order-dp")
                and trades[0].get("trigger") == "talk" and not trades[0].get("startsQuestBattle")
                and trades[0].get("hasCutscene") is False
                and (trades[0].get("needsFadeOrZoneMove") is False or
                     trial_trade and "needsFadeOrZoneMove" not in trades[0] and verified_delivery == stage
                     and site["fade"] and not site["clips"] and len(scenes) == 2)
                and trades[0].get("handsOverItems") is True and trades[0].get("headScene") == scenes[0]
                and len(trades[0].get("tradeItems", ())) == 1
                and trades[0]["tradeItems"][0].get("eventItemId") == site["eventItem"],
                f"unverified delivery: {seq}")
    if "selectItem" in site:
        fields.update(("selectItem", "selectScene", "selectFrom", "selectCounter"))
        first = site["selectScene"]
        require(verified_contact == stage and op in ("talk", "interact") and
                integer(site["selectItem"], 2_000_000, 2_999_999) and integer(first, 1, 65533) and
                integer(site["selectFrom"], 1, seq) and site["selectCounter"] in ("UI8BH", "UI8CH") and
                not site["clips"] and not {"move", "prompt", "snipeScene"}.intersection(site) and
                site["scenes"] == list(range(first, first + (3 if site["fade"] else 2))),
                "invalid native item selection")
    if "snipeScene" in site:
        fields.add("snipeScene")
        n = site["snipeScene"]
        purchase = "consumeItem" in site
        if purchase:
            fields.add("consumeItem")
            require(verified_contact == stage and op == "talk" and site["kind"] == "npc"
                    and integer(site["consumeItem"], 2_000_000, 2_999_999) and seq > 0 and not site["clips"],
                    "unverified item consumption")
        require(integer(n, 2, 65534) and (purchase or op == "interact" and site["kind"] == "eobj"),
                "unverified snipe actor")
        if "snipeAgain" in site:
            fields.add("snipeAgain")
            require(verified_contact == stage and not purchase and integer(site["snipeAgain"], 4, 65534)
                    and site["snipeAgain"] == n+2 and site["scenes"] == list(range(n-1, n+4))
                    and not site["clips"] and site["fade"] and "move" not in site, "unverified second aim")
        else:
            require(site["scenes"] == [n-1, n, n+1] and
                    (site["clips"] == [n+1] and not site["fade"] and
                     site.get("move", {}).get("territory") == site["territory"] or
                     verified_contact == stage and not site["clips"] and site["fade"] and "move" not in site),
                    "unverified snipe scene")
    if op == "wait":
        fields.add("eventAction")
        require(integer(site.get("eventAction")) and
                (site.get("kind") == "eobj" and (site["eventAction"] in (2, 11, 12, 13, 21, 31, 41, 50, 54, 60)
                 or verified_contact == stage and (site["eventAction"] in (1, 3, 7, 20, 22, 23, 30, 55, 56, 68, 100) or site["eventAction"]==53 and len(site["scenes"])==3))
                 or verified_contact == stage and site["kind"] == "npc" and site["eventAction"] in (26,35,53,72)
                 and (site["eventAction"] == 35 or site["fade"] == (site["eventAction"] == 53))
                 and not site["clips"] and "move" not in site and
                 len(site["scenes"]) == 2 and site["scenes"][1] == site["scenes"][0]+1),
                f"unverified wait: {seq}")
    require(set(site) == fields
            and (site["kind"] == "arrival" if op == "arrival" else site["kind"] in ("npc", "eobj")) and
            (op != "talk" or site["kind"] == "npc") and (op != "interact" or site["kind"] == "eobj")
            and all(integer(site[k]) for k in ("actor", "instance", "territory"))
            and (site["actor"] == (5000000 if cylinder else 5020000) if op == "arrival" else
                 site["actor"] // 1_000_000 == (1 if site["kind"] == "npc" else 2))
            and type(site["fade"]) is bool, f"invalid site: {seq}")
    pos, scenes, clips = site["position"], site["scenes"], site["clips"]
    require(type(pos) is list and len(pos) == 3 and
            all(type(v) in (int, float) and math.isfinite(v) and abs(v) < 100_000 for v in pos),
            f"invalid location: {seq}")
    if op == "arrival":
        inline = (site["territory"], site["instance"], scenes[0] if scenes else None) in {
            (351, 6487638, 3), (987, 8951434, 2), (212, 6446152, 15), (212, 6433933, 8), (639, 6994561, 6), (433, 5912488, 14)}
        key = (site["territory"], site["instance"])
        if cylinder:
            require(len(scenes) == 1 and (not site["fade"] and not clips if ride_range else
                    site["fade"] and not clips if mixed_range else
                    not site["fade"] and scenes == clips), "invalid range scene")
        elif "departure" not in stage and "move" not in site and len(scenes) == 2:
            require(verified_contact == stage and site["fade"] and scenes[1] == scenes[0]+1
                    and clips == scenes[:1], "unverified territory continuation")
        elif "departure" not in stage and "move" in site:
            require(seq == 1 and verified_contact == stage and site["fade"] and not clips
                    and len(scenes) == 1 and site["territory"] != site["move"]["territory"],
                    "unverified return from entry")
        elif "departure" in stage and key in ((198, 9033359), (198, 5866511)):
            expected = ([9], [], True) if key[1] == 9033359 else ([3, 4], [3], False)
            require(site["fade"] and (scenes, clips, "move" in site) == expected, "invalid passage")
        else:
            require(len(scenes) == 1 and site["fade"] is inline and clips == ([] if inline else scenes)
                    and (not inline or "departure" not in stage) and "move" not in site, "invalid arrival")
    require(type(scenes) is list and scenes and type(clips) is list and
            ((scenes == list(range(len(scenes))) and len(scenes) <= 3 or
              verified_contact == stage and scenes == [0, 1, 2, 3] and clips == [3] and site["fade"] and
              (site["actor"], site["instance"], site["territory"]) == (1047521, 10306962, 1189) and
              site.get("move", {}).get("pop") == 10307193 and site["move"]["territory"] == 1189)
             if seq == 0 else 0 not in scenes) and
            all(integer(n, 0, 65535) and script[n] == 1 for n in scenes + clips) and
            len(set(scenes)) == len(scenes) and clips == [n for n in scenes if n in clips],
            f"invalid scene binding: {seq}")


def movie_scenes(ctx):
    return {s["scene"] for s in ctx["raw"]["scenes"]
            if any(call["method"] == "PlayCutScene" for call in s["steps"])}


def unbound_content(ctx, stages):
    """Do not call a linear route complete if its script still has a missing outcome."""
    content = ctx["story"]["content"]
    if content["questBattles"]:
        return "unbound-battle"
    if any(e["instruction"] != "Quest.InstanceContent" for e in content["instanceContent"]):
        return "unbound-duty"
    # Some cutscenes sit outside dispatch.unusedScenes, including scenes assigned
    # to a separate optional interaction. Do not guess that they are skippable.
    projected = {n for s in stages for site in s["sites"] for n in site["clips"]}
    return "unbound-clip" if movie_scenes(ctx) - projected else ""


def approach_arrivals(ctx, source, stages):
    """A territory listener before a duty pair cannot credit the duty itself."""
    plan = {
        67890: (6, 219, ((351, 6487638, 3, False),)),
        69945: (4, 789, ((987, 8951434, 2, False), (957, 8951443, 4, True))),
    }.get(ctx["id"])
    if not plan:
        return stages
    seq, cfc, visits = plan
    story = ctx["story"]
    require([v["cfcId"] for v in story["content"]["instanceContent"]] == [cfc] and
            [s["seq"] for s in stages if s["block"]] == [*range(1, len(visits)+1), seq, seq+1] and
            all(s["block"] == "instance-entry" for s in stages if s["block"]), "changed duty stages")
    out = list(stages)
    for n, (zone, level, scene, movie) in enumerate(visits, 1):
        step = source[n]
        marker, = step["areaRows"]
        actors, = (s["listeners"] for s in story["objectives"]["sequences"] if s["seq"] == n)
        active, = (a for a in actors if a["role"] != "present")
        event, = (v for v in step["interactions"] if v["actorId"] == 5020000)
        name = f"TERRITORYTYPE{n-1}"
        condition = (f"p1:GetQuestSequence(p0:GetQuestId()) == SEQ_{n} and p3 == BASE_ID_TERRITORY_TYPE"
                     f" and p2 == OBJ_KIND_PC and p0:GetCurrentTerritoryType() == {name}")
        hooks = ctx["raw"]["hooks"]["IsAcceptEvent"]["steps"]
        require(step["kinds"] == ["zone-arrival"] and active["id"] == 5020000 and active["uint8A"] == 15
                and marker["todoIndex"] == active["todoIndex"] and marker["levelType"] == 51
                and (marker["levelRow"], marker["territoryId"]) == (level, zone)
                and [v["value"] for v in story["questParams"] if v["instruction"] == name] == [zone]
                and event["scenes"] == [scene] and (scene in movie_scenes(ctx)) == movie
                and sum((h.get("condition") or "").endswith(condition) and h["method"] == "return"
                        and h["args"] == [True] for h in hooks) == 1, "invalid pre-duty arrival")
        out[n] = dict(seq=n, op="arrival", block="", sites=[dict(kind="arrival", actor=5020000,
                      instance=level, territory=zone, position=marker["position"], scenes=[scene],
                      clips=[scene] if movie else [], fade=not movie)])
    return out


def compile_row(ctx, adapters):
    sites, middle, pay = adapters
    q, source = ctx["id"], ctx["definition"]["steps"]
    entry = criteria(ctx)
    seqs = [s["seq"] for s in source]
    require(2 <= len(seqs) <= 256 and seqs == [*range(len(seqs) - 1), 255] and
            all(integer(n, 0, 255) for n in seqs), f"missing or duplicate stage: {q}")
    rewards = pay.make_rewards(ctx)
    validate_rewards(ctx, rewards)
    reviewed = None
    if q == 66726:
        stages = [blocked(seq, "reserved-escort") for seq in seqs]
    else:
        stages = [sites.make_offer(ctx), *middle.make_steps(ctx), sites.make_report(ctx)]
        require([s["seq"] for s in stages] == seqs, f"stage projection mismatch: {q}")
        # Nine definitions have a non-report objective at 255. A report would skip that work.
        if source[-1]["type"] != "report":
            stages[-1] = blocked(255, "final-objective")
        if rewards["block"]:
            stages[-1] = blocked(255, rewards["block"])
        candidate = stages
        if stages[-1]["block"] == "site-report-handover":
            candidate = middle.msq_report_trade.bind(ctx, stages) or stages
        candidate = middle.msq_chain_contacts.bind(ctx, candidate) or candidate
        candidate = middle.msq_chain_objects.bind(ctx, candidate) or candidate
        candidate = middle.msq_sequence_contacts.bind_sequence(ctx, candidate) or candidate
        candidate = middle.recover_single(ctx, candidate) or candidate
        candidate = middle.msq_area_evidence.bind_search(ctx, candidate) or candidate
        candidate = middle.msq_object_hunt.bind(ctx, candidate) or candidate
        candidate = middle.msq_multi_evidence.bind(ctx, candidate) or candidate
        candidate = middle.msq_stage_landing.bind(ctx, candidate) or candidate
        candidate = middle.msq_arrival_followups.bind(ctx, candidate) or candidate
        candidate = middle.msq_followup_objects.bind(ctx, candidate) or candidate
        candidate = middle.msq_rescue_wait.bind(ctx, candidate) or candidate
        candidate = middle.msq_sight.resolve(ctx, candidate) or candidate
        reviewed = middle.reviewed_route(ctx, stages, candidate)
        if reviewed is not None:
            candidate = reviewed
        # Keep the hunt, its optional opening and its inventory-aware
        # report atomic. A workspace without verified placements stays closed.
        if candidate[-2]["block"] == "kill":
            intro = middle.msq_wild.resolve_intro(ctx, candidate)
            draft = [candidate[0], intro, *candidate[2:]] if intro else candidate
            pair = middle.msq_wild.resolve(ctx, draft)
            if pair:
                candidate = [*draft[:-2], *pair]
                for target in candidate[-1]["sites"]:
                    if "tradeItems" in target:
                        target["rewardScene"] = target["scenes"][-1]
        if q in (65963, 68817, 69911):
            candidate = middle.msq_choice_stages.finish(ctx, candidate) or stages
        if q == 67895:
            candidate = middle.msq_contact_recovery.bind_gates(ctx, candidate) or stages
        candidate = middle.msq_room_routes.bind(ctx, candidate) or candidate
        candidate = middle.msq_report_films.bind(ctx, candidate) or candidate
        if q == 70070 and all(not s["block"] for s in candidate):
            candidate = middle.msq_branch_dialogue.bind_return(ctx, candidate) or stages
        # These recoveries also require a distinct report prelude. Never
        # enable the recovered route unless that binding succeeds as a unit.
        if q in (68504, 68606, 69209) and all(not s["block"] for s in candidate):
            evidence = middle.msq_branch_dialogue if q == 68504 else middle.msq_dialogue_evidence
            candidate = evidence.bind_report_intro(ctx, candidate) or stages
        if all(not s["block"] for s in candidate):
            if unbound_content(ctx, candidate) == "unbound-clip":
                candidate = middle.msq_dialogue_evidence.bind_movie_tail(ctx, candidate) or candidate
            if unbound_content(ctx, candidate) == "unbound-clip":
                candidate = middle.msq_sequence_film.bind_remaining(ctx, candidate) or candidate
            if unbound_content(ctx, candidate) == "unbound-clip" and candidate[-2]["op"] == "kill":
                candidate = middle.msq_hunt.bind_report(ctx, candidate) or candidate
            if not unbound_content(ctx, candidate):
                stages = candidate
    stages = approach_arrivals(ctx, source, stages)
    script = Counter(s["scene"] for s in ctx["raw"]["scenes"])
    movies = movie_scenes(ctx)
    riding = middle.msq_amaro_loan.loan(ctx, stages) if stages is reviewed and q == 68840 else None
    for pos, (original, stage) in enumerate(zip(source, stages, strict=True)):
        trade = None
        trial_trade = stage["op"] == "deliver" and stages is reviewed and middle.msq_arr_investigations.matches(ctx, stage)
        contact = stage if stages is reviewed else None
        following = seqs[seqs.index(stage["seq"]) + 1] if stage["seq"] != 255 else None
        if stage["op"] == "mixed":
            require(middle.msq_followup_objects.matches_mixed(ctx,stage) or
                    stages is reviewed and (middle.msq_grouped_flags.matches(ctx,stage) or
                    middle.msq_gate_contacts.matches(ctx,stage) or middle.msq_waiting_contacts.matches(ctx,stage)),
                    "mixed target mismatch")
            contact = stage
        if stage["op"] == "deliver" and ("counter" in stage or any(
                a["fade"] or len(a["scenes"]) == 2 and a["clips"] for a in stage["sites"])):
            trade = (stage if trial_trade or stages is reviewed and middle.msq_split_delivery.matches(ctx,stage)
                     else middle.msq_delivery.resolve(ctx, original, following))
            if trade is None:
                trade = middle.msq_arrival_followups.delivery(ctx,original,following)
            require(stage == trade, f"delivery history not verified: {q}/{stage['seq']}")
        if any("snipeScene" in s for s in stage["sites"]):
            native = middle.msq_local_minigame.resolve(ctx, original, following, "scene-role")
            if stage != native:
                require(stages is reviewed or middle.msq_followup_objects.matches_snipe(ctx,stage) or
                        middle.msq_sight.matches(ctx,stage), "uncertified snipe completion")
                contact = stage
        if stage["op"] == "wait" and (stages is reviewed or middle.msq_followup_objects.matches_wait(ctx,stage) or
                                      middle.msq_rescue_wait.matches(ctx,stage) or
                                      middle.msq_sight.matches(ctx,stage)):
            contact = stage
        elif stage["op"] == "wait" and original["type"] == "interact-eobj":
            if any(site["eventAction"] == 60 for site in stage["sites"]):
                require(middle.msq_stage_landing.matches_wait(ctx, stage), "unverified attunement")
            else:
                timed = middle.msq_object_evidence.resolve(
                    ctx, original, seqs[seqs.index(stage["seq"]) + 1], "special-objective")
                require(stage == timed, f"timed interaction not verified: {q}/{stage['seq']}")
        verified = None
        project_look = False
        if (stage["op"] == "kill" and stages is reviewed and
                any(provider.matches(ctx, stage) for provider in middle.ENCOUNTER_BINDERS)):
            verified = stage
            project_look = True
        elif stage["op"] == "kill" and stages is reviewed and (
                middle.msq_wave_search.matches(ctx,stage) or middle.msq_winter_search.matches(ctx,stage)
                or middle.msq_patrol_hunt.matches(ctx,stage)):
            verified = stage
        elif "triggers" in stage:
            require(middle.msq_object_hunt.matches(ctx,stage) or middle.msq_hunt_sequence.matches(ctx,stage)
                    or middle.msq_dt_hunt.matches(ctx,stage), f"unconfirmed trigger group: {q}/{stage['seq']}")
            verified = stage
        verified_search = None
        if stage["op"] == "arrival" and original["type"] == "unknown" and "departure" not in stage and \
                original.get("kinds") == ["talk", "zone-arrival"]:
            require(stages is reviewed and middle.msq_hw_entry.matches(ctx, stage) and pos > 0 and
                    stages[pos-1]["sites"][0]["move"]["pop"] == stage["sites"][0]["instance"],
                    "unverified gateway arrival")
        if stage["op"] == "arrival" and original.get("kinds") == ["reach-target", "talk"]:
            require(riding is not None, "unverified riding zone")
        if stage["op"] == "arrival" and original["type"] == "enter-area":
            require(stages is reviewed and (middle.msq_hinterlands_entry.matches(ctx, stage)
                    or middle.msq_reviewed_passages.matches_range(ctx, stage)), "unverified area activation")
        if original["type"] == "enter-area" and stage["op"] == "talk":
            before = [*stages[:-2], blocked(original["seq"], "enter-area"), sites.make_report(ctx)]
            require(middle.msq_area_evidence.bind_search(ctx,before) == stages, "unverified search or report")
            verified_search = stage
        if stages[-2]["op"] == "wild":
            if stage is stages[-2]:
                verified = stage
            if stage["seq"] in (1, 255):
                contact = stage
        validate_stage(original, stage, script, verified_delivery=trade, verified_hunt=verified,
                       verified_search=verified_search, verified_contact=contact, trial_trade=trial_trade, quest_id=q)
        if project_look:
            stages[pos] = middle.msq_actor_appearance.project(stage)
        for site in stage["sites"] + stage.get("triggers", []) + ([stage["departure"]] if "departure" in stage else []):
            require(site["clips"] == [n for n in site["scenes"] if n in movies],
                    f"missing scene acknowledgement: {q}/{stage['seq']}")
    if stages[-1]["sites"] and "heldFrom" in stages[-1]["sites"][0]:
        receipt = stages[-1]["sites"][0]
        start = receipt["heldFrom"]
        if "collectSeq" in receipt:
            pickup = next(s for s in stages if s["seq"] == start)
            if "collectInstance" in receipt:
                require(pickup["op"]=="talk" and pickup.get("counter")=="UI8AH"
                        and receipt["collectInstance"] in {t["instance"] for t in pickup["sites"]}
                        and all(t["flag"] != receipt["collectField"] for t in pickup["sites"]),
                        "invalid evidence station")
            else:
                require(pickup["op"] == "wait" and pickup.get("counter") == "UI8AL"
                        and receipt["collectStart"] + len(pickup["sites"]) == receipt["tradeCount"],
                        "wrong collection total")
        require(start in seqs and all(s["op"] not in ("blocked", "deliver") and
                (s["seq"] < start or ("departure" not in s and s["op"] != "kill" and
                 ("counter" not in s or stages is reviewed and s["seq"]==start and
                  ("collectInstance" in receipt or s["counter"]=="UI8AL" and all("flag" not in t for t in s["sites"])))))
                for s in stages), "ambiguous inventory during handover")
    if all(not s["block"] for s in stages):
        reason = unbound_content(ctx, stages)
        if reason:
            stages[-1] = blocked(255, reason)
    return dict(entry, steps=stages, rewards=rewards)



def providers():
    # -I omits sibling modules. Only make this directory visible during the imports.
    directory = Path(__file__).resolve().parent
    names = ("msq_sites", "msq_steps", "msq_rewards")
    sys.path.insert(0, str(directory))
    try:
        modules = []
        for name in names:
            path = directory / f"{name}.py"
            require(path.resolve(strict=True) == path, f"linked adapter: {name}")
            module = importlib.import_module(name)
            require(Path(module.__file__).resolve() == path, f"unexpected adapter: {name}")
            modules.append(module)
        return tuple(modules)
    finally:
        sys.path.pop(0)


def build(root=ROOT):
    """Validate the entire input and stage projection in memory before publishing the index."""
    root = Path(root).resolve()
    adapters = providers()
    groups = {version: [] for version in COUNTS}
    source = hashlib.sha256()
    for q, (lane, _) in inventory(root).items():
        ctx = context(root, q)
        for key in ("story", "raw", "definition", "dispatch"):
            source.update(data_bytes(ctx[key]))
            source.update(b"\0")
        try:
            entry = compile_row(ctx, adapters)
        except (ValueError, TypeError, KeyError, IndexError) as exc:
            raise ValueError(f"MSQ {q}: {exc}") from exc
        groups[VERSIONS[lane.split("-")[0]]].append(entry)
    require(source.hexdigest() == SOURCE_PIN, "local quest inputs changed: review sources first")
    rows = [row for group in groups.values() for row in group]
    require([r["id"] for r in rows] == list(inventory(root)) and
            sum(len(r["steps"]) for r in rows) == 4066 and
            all(a["order"] < b["order"] for a, b in zip(rows, rows[1:])), "incomplete MSQ projection")
    files, versions = {}, []
    for version, group in groups.items():
        require(len(group) == COUNTS[version], f"unexpected count: {version}")
        content = data_bytes(dict(schema=1, version=version, quests=group)) + b"\n"
        require(len(content) <= 2_000_000, f"oversized volume: {version}")
        files[f"{version}.json"] = content
        versions.append(dict(version=version, count=len(group), sha256=digest(content)))
    files["index.json"] = data_bytes(dict(schema=1, count=len(rows), versions=versions)) + b"\n"
    return files


def publish(files, *, write=False):
    """Check by default. Only refresh managed files, with the authorizing index last."""
    folder = ROOT / OUTPUT
    require(folder.resolve() == folder and list(files) == [f"{v}.json" for v in COUNTS] + ["index.json"],
            "unexpected batch destination")
    if write:
        folder.mkdir(exist_ok=True)
    paths = {folder / name: data for name, data in files.items()}
    require(all(path.resolve() == path and not path.is_symlink() for path in paths), "linked output")
    for path, data in paths.items():
        if write and (not path.exists() or path.read_bytes() != data):
            path.write_bytes(data)
        require(path.is_file() and path.read_bytes().replace(b"\r\n", b"\n") == data,
                f"missing or stale output: {path.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="publish six verified volumes and index")
    mode.add_argument("--id", type=int, help="inspect a single unregistered ID without writing")
    args = parser.parse_args()
    if args.id is not None:
        print(data_bytes(compile_row(context(ROOT, args.id), providers())).decode("utf-8"))
        return
    files = build()
    publish(files, write=args.write)
    for version in COUNTS:
        rows = json.loads(files[f"{version}.json"])["quests"]
        counts = Counter(s["op"] for row in rows for s in row["steps"])
        complete = sum(all(s["op"] != "blocked" for s in r["steps"]) for r in rows)
        print(version, len(rows), "rows", complete, "fully mapped", dict(sorted(counts.items())))
    print("index.json SHA-256", digest(files["index.json"]))


if __name__ == "__main__":
    main()
