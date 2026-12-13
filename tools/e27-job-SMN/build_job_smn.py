"""E27 lane job-SMN: build per-quest inventory definitions for the ACN->SMN class/job quest chain (Lv20-50).

Reads (read-only): data/original-client/quests/{class-ACN-SMN-SCH,definitions-e25d,coverage-arr-e25d,playable}.json,
data/original-client/quest-battles/{N}.json, data/original-client/duties/cfc-{N}.json.
Writes: <out>/data/original-client/quests/e27-job-SMN/{questId}.json, index.json, register.json.
Every fact is copied from those files; nothing is invented. Labels are copied through, own judgements are INFERRED/OPEN.
Usage: python build_job_smn.py <repo_root> <out_root>
"""
import json, os, sys

repo, out = sys.argv[1], sys.argv[2]
Q = os.path.join(repo, "data/original-client/quests")
from pathlib import Path
import re
ROOT = Path(repo)
src = (ROOT / 'work/original-client-run/event_flow.py').read_text(encoding="utf8")
SERVED = set(re.findall(r"'([a-z-]+)'", re.search(r"^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", src, re.M).group(1)))
cs = (ROOT / "src/Reimagined.Runs/ClientQuests.cs").read_text(encoding="utf8")
rules = set(re.findall(r'"([^"]+)"', re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>[^{]*\{([^}]*)\}", cs).group(1)))
if not SERVED or rules != SERVED:
    raise SystemExit("front and rules capability lists disagree")
SERVED = sorted(SERVED)


def load(p):
    with open(os.path.join(repo, p), encoding="utf8") as f:
        return json.load(f)


cls = {q["questId"]: q for q in load("data/original-client/quests/class-ACN-SMN-SCH.json")["quests"]}
defs = {q["questId"]: q for q in load("data/original-client/quests/definitions-e25d.json")["quests"]}
cov = {q["questId"]: q for q in load("data/original-client/quests/coverage-arr-e25d.json")["quests"]}
play = {q["questId"] for q in load("data/original-client/quests/playable.json")["quests"]}

# prerequisite class quests (ACN Lv20-30) + the SMN job chain (Lv30-50) + the Lv50 relic quest
CHAIN = [65995, 65996, 65997, 66627, 66628, 66629, 66630, 66631, 66632, 67636, 66662]
# prerequisites outside the lane (reference only, not authored here)
EXTERNAL_PREREQ = {
    66049: "青葉的思考 (MSQ Lv20, in playable.json, capability cutscene, requires one of 66219/66220/66221)",
    66219: "森林的意志給我指引 (MSQ Lv20, data-ready:cutscene)",
    66220: "直至大海吞噬一切 (MSQ Lv20, data-ready:cutscene)",
    66221: "為了財富為了國家 (MSQ Lv20, data-ready:cutscene)",
    65964: "希望的燈火 (MSQ Lv50, listed-held:cutscene)",
    66241: "傳說中的武器工匠 (name from class-ACN-SMN-SCH.json previousQuests; absent from index-quests.json / coverage / definitions: OPEN)",
}


def compact_step(s):
    return {
        "seq": s["seq"], "type": s["type"],
        "todos": [t["text"] for t in s["todos"]],
        "targetEnpc": [{"id": e["enpcBaseId"], "name": e["name"], "territoryId": e["territoryId"], "position": e["position"], "evidence": e["evidence"]} for e in s["targetEnpc"]],
        "targetEobj": [{"eobjId": e["eobjId"], "name": e["name"], "evidence": e["evidence"]} for e in s["targetEobj"]],
        "kills": [{"bnpcNameId": k.get("bnpcNameId"), "name": k.get("name"), "qty": k.get("qty"), "eventEnemy": bool(k.get("eventEnemy"))} for k in s["kills"]],
        "interactions": [{"trigger": i["trigger"], "actorId": i["actorId"], "headScene": i["headScene"], "confidence": i["confidence"],
                          "startsQuestBattle": i["startsQuestBattle"]["questBattleId"] if i.get("startsQuestBattle") else None} for i in s["interactions"]],
        "journalText": s.get("journalText"),
    }


def qb_summary(n):
    p = os.path.join(repo, "data/original-client/quest-battles/%d.json" % n)
    if not os.path.exists(p):
        return {"questBattleId": n, "file": None, "status": "OPEN: no quest-battles file"}
    d = json.load(open(p, encoding="utf8"))
    names = []
    for e in d["enemies"]["layout"]:
        nc = e.get("nameCandidate") or {}
        names.append({"param": e["param"], "bnpcBaseId": e.get("bnpcBaseId"), "nameCandidate": nc.get("displayNameTC"), "bnpcNameIdCandidate": nc.get("bnpcNameId"), "level": nc.get("level"), "wave": e.get("wave")})
    return {
        "questBattleId": n, "file": "data/original-client/quest-battles/%d.json" % n, "questId": d["quest"]["id"],
        "territoryTypeIds": d["territory"]["territoryTypeIds"], "sheetName": d["territory"]["sheetName"],
        "levelSync": d["sheet"]["levelSync"], "timeLimit": d["sheet"]["timeLimit"],
        "entry": {"questSequence": d["entry"]["questSequence"], "actor": d["entry"]["actor"]["name"], "scenes": d["entry"]["scenes"], "confidence": d["entry"]["confidence"]},
        "allyLayoutCount": len(d["allies"]["layout"]), "enemyLayoutCount": len(names),
        "enemyNameCandidates": names,
        "labels": {"sheet": "MEASURED client-sheet", "layout": "pack-reference (Level rows)", "names": "reference candidate only, NOT bound as placement evidence (AGENTS.md BNpcName rule)",
                   "enemyActions": "OPEN: owner/schedule UNKNOWN in every local source", "timeLimitUnit": "INFERRED minutes"},
    }


def duty_summary(cfc):
    p = os.path.join(repo, "data/original-client/duties/cfc-%d.json" % cfc)
    if not os.path.exists(p):
        return {"cfcId": cfc, "file": None, "status": "OPEN: no duties/cfc-%d.json (not extracted by the duty lane)" % cfc}
    d = json.load(open(p, encoding="utf8"))["duty"]
    return {"cfcId": cfc, "file": "data/original-client/duties/cfc-%d.json" % cfc, "tcName": d["tcName"], "dutyClass": d["dutyClass"], "territoryType": d["territoryType"],
            "totalPlayers": d["totalPlayers"], "levelRequired": d["levelRequired"], "levelSync": d["levelSync"],
            "label": "MEASURED duty file (candidate-data; engineering only)"}


files = {}
index = []
for qid in CHAIN:
    c, d, v = cls[qid], defs[qid], cov[qid]
    jq = (c.get("jobQuest") or [{}])[0]
    rw = dict(d["rewards"])
    cr = c["rewards"]
    rw["action"] = cr["action"]
    rw["unlockActions"] = jq.get("unlockActions", [])
    rw["unlockTraits"] = jq.get("unlockTraits", [])
    rw["unlocksJob"] = jq.get("unlocksJob")
    rw["optionalItems"] = [{"name": i["name"], "count": i.get("count", 1)} for i in cr["optionalItems"]]
    rw["unlockParams"] = c["unlockParams"]
    rw["evidence"] = "client-sheet (class-ACN-SMN-SCH.json rewards + jobQuest)"
    caps = v["capabilities"]
    unserved = [x for x in caps if x not in SERVED]
    blockers = list(v["blockedBy"]) + [g for g in d["gates"] if g not in v["blockedBy"]]
    blockers.extend(f"OPEN: QB {qb['questBattleId']} entry and completion unverified" for qb in d["questBattles"])
    prev_blocked = [p for p in d["requirements"]["previous"] if p in CHAIN or p in EXTERNAL_PREREQ]
    qbs = [qb_summary(b["questBattleId"]) for b in d["questBattles"]]
    inst = [duty_summary(i["cfcId"]) for i in d["instances"]]
    # SMN tail: instances listed from the quest Lua (COMPLETED_CONTENTS / instance-entry steps); meaning of the listing is INFERRED
    obj = {
        "schema": "e27-job-smn-quest/1", "lane": "job-SMN",
        "status": "inventory-only; no capability was run; nothing here was played in the client; not registered",
        "definition": {k: d[k] for k in ("questId", "name", "nativeId", "level", "genre", "groups", "requirements", "issuer", "receiver", "sceneDispatch", "clientEvidenceComplete", "routeOrder", "capabilities", "tier", "sceneMapFile", "sceneSchema")},
        "steps": [compact_step(s) for s in d["steps"]],
        "rewards": rw,
        "questBattles": qbs,
        "instances": inst,
        "inventory": {
            "role": [o["role"] for o in load("data/original-client/quests/class-ACN-SMN-SCH.json")["order"] if o["questId"] == qid][0],
            "phase": c["memberships"][0]["phase"], "abbr": c["memberships"][0]["abbr"],
            "coverageStatus": v["status"], "capabilities": caps, "unservedCapabilities": unserved, "servedCapabilities": SERVED,
            "frontServedByThisQuestAlone": not unserved and not blockers,
            "blockers": blockers, "stepDataGaps": v["stepDataGaps"],
            "alreadyInPlayableJson": qid in play,
            "previousQuests": d["requirements"]["previous"], "previousJoin": d["requirements"]["previousJoin"],
            "previousOutsideLane": {str(p): EXTERNAL_PREREQ[p] for p in d["requirements"]["previous"] if p in EXTERNAL_PREREQ},
            "evidenceLabels": {"sheet rows (name, level, issuer, receiver, rewards, previous)": "MEASURED", "step list / todos": "MEASURED client-sheet + client-lua-static",
                               "scene mapping": "INFERRED (order-dp / join / order-exact per interaction confidence)", "quest battle / instance meaning": "INFERRED (see questBattles labels)",
                               "client behaviour": "OPEN: never run"},
        },
    }
    files[qid] = obj
    index.append({"questId": qid, "name": c["name"], "level": c["level"], "abbr": obj["inventory"]["abbr"], "phase": obj["inventory"]["phase"],
                  "previous": d["requirements"]["previous"], "capabilities": caps, "unservedCapabilities": unserved, "coverageStatus": v["status"],
                  "blockers": blockers, "alreadyInPlayableJson": qid in play,
                  "rewardAction": (cr["action"] or {}).get("name"), "questBattles": [b["questBattleId"] for b in d["questBattles"]], "cfcIds": [i["cfcId"] for i in d["instances"]]})

reg_ok = [q for q, o in files.items() if o["inventory"]["frontServedByThisQuestAlone"] and not o["inventory"]["alreadyInPlayableJson"]]
register = {
    "schema": "e27-lane-register/1", "lane": "job-SMN", "register": [],
    "registerNote": "empty on purpose: none of the lane quests needs only the served capabilities %s with every gate closed. Integrators must not add any id to playable.json from this lane." % SERVED,
    "computedRegistrable": reg_ok,
    "alreadyInPlayableJson": [i["questId"] for i in index if i["alreadyInPlayableJson"]],
    "held": [{"questId": i["questId"], "name": i["name"], "unservedCapabilities": i["unservedCapabilities"], "blockers": i["blockers"]} for i in index if i["questId"] not in reg_ok],
    "unlisted": {str(k): v for k, v in EXTERNAL_PREREQ.items() if k == 66241},
}

base = os.path.join(out, "data/original-client/quests/e27-job-SMN")
os.makedirs(base, exist_ok=True)
def dump(path, obj):
    with open(path, "w", encoding="utf8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, sort_keys=False)
        f.write("\n")
for qid, o in files.items():
    dump(os.path.join(base, "%d.json" % qid), o)
dump(os.path.join(base, "index.json"), {"schema": "e27-job-smn-index/1", "lane": "job-SMN", "count": len(index), "externalPrerequisites": {str(k): v for k, v in EXTERNAL_PREREQ.items()}, "quests": index})
dump(os.path.join(base, "register.json"), register)
print("wrote", len(files), "quests;", "registrable:", reg_ok)
