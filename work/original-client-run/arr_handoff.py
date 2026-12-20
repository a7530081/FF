"""Standalone handoff for the twelve reviewed ARR trials. No progress is seeded."""
from collections import Counter
import hashlib
import json
import math
import os

PROFILE = "arr-handoff"
# The order is the source route order. 65959 is a sibling of 65957.
# The external prerequisites are deliberate, even when the preset cannot grant them.
_ROUTE = (
    (65900, 65899, "OF_MARKET"), (65901, 65900, "OF_CRATE"),
    (65904, 69424, "OF_INTERCEPT"), (65965, 65905, "OF_OATH"),
    (65954, 65927, "OF_CROSSROADS"), (65956, 70127, "OF_SEARCH65956"),
    (65957, 65956, "OF_FORK65956"), (65958, 65957, "OF_FORK65956"),
    (65959, 65956, "OF_FORK65956"), (65960, 65959, "OF_FORK65956"),
    (65962, 65961, "OF_BANQUET"), (65963, 65962, "OF_BANQUET"),
)
IDS = tuple(row[0] for row in _ROUTE)
DEDICATED = frozenset(row[2] for row in _ROUTE)
FLAGS = dict.fromkeys(DEDICATED | {
    "OF_SCENES_NEW", "OF_QUEST_VARS", "OF_QUEST_VARS_SEED", "OF_QUEST_SCENE_FLAGS",
    "OF_QUEST_RANGE", "OF_QUEST_RANGE_FALLBACK", "OF_QUEST_EVENT_ENEMIES",
    "OF_QUEST_EOBJ", "OF_QUEST_EOBJ_SPAWN", "OF_QUEST_ALLOW_HANDOVER", "OF_QUEST_REPORT_TRADE",
}, "1")
FLAGS.update(OF_QUEST_TRIAL=",".join(map(str, IDS)), OF_QUEST_LOCK_INTERIM="0",
             OF_QUEST_CUTSCENE_FLAGS="0")
_ZONES = {129: "s1t2", 130: "w1t1", 131: "w1t2", 134: "s1f1", 137: "s1f3", 141: "w1f2",
          145: "w1f3", 147: "w1f5", 153: "f1f3", 155: "r1f1", 156: "l1f1", 351: "l1e1"}
_RANGES = [(65904, 3, 147, 5584274), (65904, 4, 147, 5584276),
           (65954, 4, 155, 5607357), (65954, 5, 155, 5607356)]
_GROUPS = {(65900, 2): 4, (65904, 3): 3, (65904, 4): 3, (65954, 4): 6, (65954, 5): 6,
           (65958, 3): 1, (65959, 4): 3, (65959, 7): 3, (65959, 10): 5}
# UTF-8 with LF, quest then trial scene for each id. Also checked by ArrHandoff.cs.
_DIGEST = "64bccf3cae8c1ccd63782256a1841e5680f9c6875f4454a9d9dd11c2fb2e9f64"


def enabled(env=None):
    """Check the effective child settings. The UI and rules must select exactly the same route."""
    env = os.environ if env is None else env
    return (env.get("OF_ARR_PROFILE") == PROFILE
            and all(env.get(k) == v for k, v in FLAGS.items())
            and not any(env.get(key) for key in (
                "OF_CONTENT_PROFILE", "OF_MSQ_BATCH", "OF_EXPANSION_QUEST_TRIAL",
                "OF_QUEST_VARS_COMPLETE", "OF_UNLOCK_ROUTE_TRIAL", "OF_JOB_EVENT_TRIAL",
                "OF_ARTISAN_ROUTE_TRIAL"))
            and env.get("OF_QUEST_BATTLE") in (None, "", "instance")
            and all(env.get(key) in (None, "", "0") for key in (
                "OF_PREGRANT", "OF_INV_TEST_KIT", "OF_NO_QUESTS", "OF_NO_TRAVEL",
                "OF_PILLARS", "OF_MARSHAL", "OF_THUNDER_REPLAY")))


def validate(dependency):
    """Read only reviewed project inputs through the existing size and path guard."""
    digest = hashlib.sha256()
    try:
        base = json.loads(dependency("quests/playable.json", 4*1024*1024))
        if set(IDS).intersection(q["questId"] for q in base["quests"]):
            raise ValueError("Handoff overlaps the ordinary quest catalogue")
        zones = {}
        for zone, bg in _ZONES.items():
            doc = json.loads(dependency(f"npcs/{zone}.json", 1024*1024))
            if (doc["territory"], doc["bg"]) != (zone, bg):
                raise ValueError("Incorrect handoff territory")
            zones[zone] = doc
        rows = json.loads(dependency("quests/range-triggers.json", 256*1024))["rows"]
        ranges = sorted((r["questId"], r["seq"], r["territory"], r["levelRow"], r["shape"])
                        for r in rows if r["questId"] in IDS)
        if ranges != [(*row, "cylinder") for row in _RANGES]:
            raise ValueError("Incomplete handoff ranges")
        groups = Counter()
        for qid, parent, switch in _ROUTE:
            docs = []
            for folder in ("trial", "trial/scenes"):
                raw = dependency(f"quests/{folder}/{qid}.json", 128*1024)
                digest.update(raw.decode("utf-8-sig").replace("\r\n", "\n").encode("utf-8"))
                docs.append(json.loads(raw))
            q, scene = docs
            req = q["requirements"]
            if (q["questId"] != qid or q["trial"]["switch"] != switch or q["level"] != 50
                    or req["previous"] != [parent] or req["previousJoin"] != "all"
                    or q["sceneMapFile"] != f"trial/scenes/{qid}.json" or q["questBattles"] or q["instances"]
                    or scene["questId"] != qid or scene["nativeId"] != q["nativeId"]
                    or scene["schema"] != "original-client-quest-scenes/1"):
                raise ValueError(f"Incorrect handoff quest {qid}")
            plans = []
            for step in q["steps"]:
                actors = []
                for key, field, actor_key, identity in (
                        ("targetEnpc", "npcs", "enpcBaseId", "enpcBaseId"),
                        ("targetEobj", "eobjs", "eobjId", "eobjBaseId")):
                    for actor in step[key]:
                        actors.append(actor[actor_key])
                        matches = [r for r in zones[actor["territoryId"]][field]
                                   if r["instanceId"] == actor["levelRow"]]
                        if (len(matches) != 1 or matches[0][identity] != actor[actor_key]
                                or not math.dist(matches[0]["position"], actor["position"]) <= 0.02):
                            raise ValueError(f"Missing or ambiguous handoff target {qid}")
                if step["scenes"]:
                    plans.append((step["seq"], [*actors], [p["scene"] for p in step["scenes"]]))
                elif (qid, step["seq"]) not in _GROUPS:
                    raise ValueError(f"Missing handoff scene {qid}")
            if plans != [(i["sequence"], [i["actor"]["id"]], [p["scene"] for p in i["playPlan"]])
                         for i in scene["interactions"]]:
                raise ValueError(f"Incorrect handoff scene order {qid}")
            for enemy in q["trial"].get("eventEnemies", []):
                groups[qid, enemy["seq"]] += 1
        if groups != _GROUPS or digest.hexdigest() != _DIGEST:
            raise ValueError("Unreviewed handoff trial or scene")
    except (KeyError, IndexError, TypeError, AttributeError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("Malformed handoff dependency") from exc
