"""Quest scope sets, computed from data (not memory). Importable; `python -I -B scope.py` prints a summary."""
# E27 lane side-north: vendored copy of work/quest-data/scope.py (repo working tree); only the marked lines differ (see PIPELINE-DIFF.txt). Paths come from E27SN_REPO / E27SN_OUT.
from __future__ import annotations
import json
import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from common import *  # noqa: F401,F403

# starting classes at character creation (ClassJob rows 1..: GLA PGL MRD LNC ARC CNJ THM ACN). ROG is NOT a starting class
# (unlocked at Lv10 in another class), so it is emitted as an extra group, outside the eight.
FAMILIES = [
    ("GLA-PLD", ["GLA", "PLD"], False), ("PGL-MNK", ["PGL", "MNK"], False), ("MRD-WAR", ["MRD", "WAR"], False),
    ("LNC-DRG", ["LNC", "DRG"], False), ("ARC-BRD", ["ARC", "BRD"], False), ("CNJ-WHM", ["CNJ", "WHM"], False),
    ("THM-BLM", ["THM", "BLM"], False), ("ACN-SMN-SCH", ["ACN", "SMN", "SCH"], False),
    ("ROG-NIN", ["ROG", "NIN"], True),
]
MAX_LEVEL = 50


def class_scope(quests):
    """family -> ordered list of {id, phase, abbr, role}. Level<=50. Includes the guild-join prerequisite and alternatives."""
    out = {}
    for fam, abbrs, extra in FAMILIES:
        seen = {}
        for ab in abbrs:
            d = jload(PROJECT / f"data/story/jobquests/{ab}.json")
            for c in d["chain"]:
                if c["level"] > MAX_LEVEL:
                    continue
                for qid in [c["id"]] + list(c.get("alternatives") or []):
                    if qid not in seen:
                        seen[qid] = {"id": qid, "phase": c["phase"], "abbr": ab, "role": "chain" if qid == c["id"] else "alternative-of-%d" % c["id"]}
            # guild-join prerequisites of the first chain entry (not in the chain: "inChain": false)
            first = d["chain"][0]
            for p in first.get("previousQuests", []):
                if p["id"] not in seen:
                    seen[p["id"]] = {"id": p["id"], "phase": "class-join", "abbr": ab, "role": "guild-join-prerequisite"}
            uq = d["classJob"].get("unlockQuestId")
            if uq and uq in quests and uq not in seen and quests[uq]["requirements"]["classJobLevel"] <= MAX_LEVEL:
                seen[uq] = {"id": uq, "phase": "job-unlock", "abbr": ab, "role": "job-unlock-quest"}
        # Lv50 ARR relic weapon quest of each job (name 復甦的上古武器（…）, genre = job name + 任務); the pack's THM/BLM matrix lists 66659
        for ab in abbrs:
            jn = jload(PROJECT / f"data/story/jobquests/{ab}.json")["classJob"]["name"]
            for qq in quests.values():
                if qq["name"].startswith("復甦的上古武器") and qq["journal"]["genre"] == jn + "任務" and qq["id"] not in seen and qq["requirements"]["classJobLevel"] <= MAX_LEVEL:
                    seen[qq["id"]] = {"id": qq["id"], "phase": "relic-weapon", "abbr": ab, "role": "relic-weapon-quest"}
        # the previous quests of alternatives that are guild-join too
        for qid in list(seen):
            for p in quests[qid]["requirements"]["previousQuests"]:
                if p["id"] not in seen and "行會" in p["name"]:
                    seen[p["id"]] = {"id": p["id"], "phase": "class-join", "abbr": "?", "role": "guild-join-prerequisite"}
        # topological order on in-scope previous quests (stable w.r.t. the chain order), guild-join first
        order = []
        placed = set()
        pending = list(seen.values())
        while pending:
            progressed = False
            for x in list(pending):
                prev = [p["id"] for p in quests[x["id"]]["requirements"]["previousQuests"] if p["id"] in seen]
                if all(p in placed for p in prev) or (quests[x["id"]]["requirements"]["previousQuestJoinMeaning"] == "any" and any(p in placed for p in prev)):
                    order.append(x); placed.add(x["id"]); pending.remove(x); progressed = True
                    break
            if not progressed:
                order.extend(pending); break
        out[fam] = {"extra": extra, "quests": order}
    return out


def msq_scope():
    c = jload(PROJECT / "data/story/msq/chain.json")
    qs = {q["id"]: q for q in c["quests"]}
    routes = {}
    for r, lst in c["routes"].items():
        routes[r] = [i for i in lst if qs[i]["expansion"] == "新生艾奧傑亞"]
    # longest common suffix of the ARR routes = the convergence stretch
    names = list(routes)
    suf = []
    for items in zip(*[reversed(routes[n]) for n in names]):
        if len(set(items)) == 1:
            suf.append(items[0])
        else:
            break
    suf.reverse()
    return {"chain": c, "bySheet": qs, "routes": routes, "convergence": suf}


def unlock_scope(quests):
    """dungeon unlocks (ARR levelling dungeons), company chocobo, aetheryte/teleport tutorials."""
    cfc = rd("ContentFinderCondition")
    out = {"dungeon": {}, "chocobo": {}, "aetheryte": {}}
    return out, cfc


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    qs = load_quests()
    cs = class_scope(qs)
    for fam, v in cs.items():
        print(fam, len(v["quests"]), v["extra"])
    m = msq_scope()
    print({k: len(v) for k, v in m["routes"].items()}, len(m["convergence"]), m["convergence"][:3])


def unlock_groups(quests):
    """data-driven unlock sets (ARR, level<=50). Returns {group: [{id, role, note}]}.
    dungeon-unlock: quests whose Quest.InstanceContentUnlock row is a ContentType 2 (迷宮挑戰) duty (role instance-unlock), plus quests that only
    reference such a duty through an INSTANCEDUNGEON param (role instance-requires: the duty is entered/required, not unlocked).
    grand-company: quests carrying HOW_TO_GRANDCOMPANY (enlistment). mounts: QuestRewardOther 17 / HOW_TO_CHOCOBO / REWARD_MOUNT_OPEN / UNLOCK_FARMING_CHOCOBO."""
    import common as C
    cfc = C.rd("ContentFinderCondition", want={"ContentType", "Name"})
    ctype = C.rd("ContentType", schema=False, want={"Column0"})
    def is_dungeon(cfc_id):
        r = cfc.get(cfc_id)
        return bool(r) and ctype.get(r.get("ContentType"), {}).get("Column0") == "迷宮挑戰"
    g = {"dungeon-unlock": [], "grand-company": [], "mounts": [], "aetheryte-tutorial": []}
    for q in sorted(quests.values(), key=lambda q: q["id"]):
        if q["expansion"]["id"] != 0 or q["requirements"]["classJobLevel"] > MAX_LEVEL:
            continue
        icu = q["rewards"].get("instanceContentUnlock")
        ups = {u["instruction"] for u in q.get("unlockParams", [])}
        if icu and is_dungeon(icu.get("cfcId")):
            g["dungeon-unlock"].append({"id": q["id"], "role": "instance-unlock", "note": f"Quest.InstanceContentUnlock -> CFC {icu['cfcId']} {icu['name']} (ContentType 迷宮挑戰)"})
        else:
            for ic in q["content"]["instanceContent"]:
                if ic.get("contentType") == "迷宮挑戰" and ic.get("levelRequired", 99) <= MAX_LEVEL:
                    g["dungeon-unlock"].append({"id": q["id"], "role": "instance-requires", "note": f"INSTANCEDUNGEON param -> InstanceContent {ic['instanceContentId']} CFC {ic['cfcId']} {ic['name']}; no InstanceContentUnlock on this quest (the duty is entered by it, not unlocked by it)"})
                    break
        if "HOW_TO_GRANDCOMPANY" in ups:
            g["grand-company"].append({"id": q["id"], "role": "grand-company-enlistment", "note": "unlock param HOW_TO_GRANDCOMPANY (name only; meaning derived from the instruction name)"})
        mk = [x for x in ("HOW_TO_CHOCOBO", "REWARD_MOUNT_OPEN", "UNLOCK_FARMING_CHOCOBO") if x in ups]
        if 17 in (q["rewards"].get("systemReward") or []) or mk:
            g["mounts"].append({"id": q["id"], "role": "mount-unlock", "note": "QuestRewardOther 17 and/or " + ", ".join(mk)})
        if any(x["kind"] == "Aetheryte" for t in q["objectives"]["todos"] for x in t["targets"]):
            g["aetheryte-tutorial"].append({"id": q["id"], "role": "aetheryte-todo-target", "note": "ToDo target is an Aetheryte (attune)"})
    # the chocobo quests' own previous-quest columns lead to the enlistment quests; include the previous quest of each enlistment quest as prerequisite
    ids = {x["id"] for x in g["grand-company"]}
    for x in list(g["grand-company"]):
        for pq in quests[x["id"]]["requirements"].get("previousQuests", []) or []:
            pid = pq if isinstance(pq, int) else pq.get("id")
            if pid in quests and pid not in ids and quests[pid]["expansion"]["id"] == 0:
                ids.add(pid)
                g["grand-company"].append({"id": pid, "role": "enlistment-prerequisite", "note": f"previous quest of {x['id']}"})
    return g


def all_scope(quests=None):
    quests = quests or load_quests()
    cs = class_scope(quests)
    ms = msq_scope()
    ug = unlock_groups(quests)
    ids = {}
    for fam, v in cs.items():
        for x in v["quests"]:
            ids.setdefault(x["id"], []).append(("class", fam, x))
    for r, lst in ms["routes"].items():
        for i in lst:
            ids.setdefault(i, []).append(("msq", r, None))
    for grp, lst in ug.items():
        for x in lst:
            ids.setdefault(x["id"], []).append(("unlock", grp, x))
    return {"classes": cs, "msq": ms, "unlocks": ug, "ids": ids}


def needed_actor_ids(quests, ids):
    out = set()
    for i in ids:
        q = quests[i]
        for k in ("issuer", "target"):
            if q.get(k):
                out.add(q[k]["id"])
        for a in q.get("scriptActors", []):
            out.add(a["id"])
        for e in q.get("scriptEventObjects", []):
            out.add(e["id"]) if isinstance(e, dict) and "id" in e else None
        for t in q["objectives"]["todos"]:
            for x in t["targets"]:
                out.add(x["id"])
            for x in t.get("standingBy", []):
                out.add(x["id"])
        for p in q.get("questParams", []):
            if p["instruction"].startswith(("ACTOR", "EOBJECT", "POPRANGE")) and isinstance(p["value"], int):
                out.add(p["value"])
    return out
