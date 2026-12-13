"""E27 lane job-SCH generator (offline, read-only on existing data).

Reads the existing quest data and writes NEW files only:
  data/original-client/quests/e27-job-SCH/<questId>.json   disabled per-quest proposal (wrapper + definitions entry)
  data/original-client/quests/e27-job-SCH/inventory.json   chain table (ids, names, levels, NPCs, rewards, blockers)
  data/original-client/quests/e27-job-SCH/register.json    quests that need only served capabilities (integrator merges)
Usage: python -I -B -X utf8 build_job_sch.py --root <repo root> --out <output root>
Nothing here was run in the client or the server.
"""
import argparse, json, os

SERVED = set()   # filled in main() from ClientQuests.FrontServedCapabilities AND event_flow.SUPPORTED_CAPABILITIES
SCH_JOB = [66633, 66634, 66635, 66636, 66637, 66638, 66663, 67207]    # 學者 job quests (class file phase "job", abbr SCH)
PREREQ_ACN = [65995, 65996, 65997]                                    # 巴術士 Lv20-30 chain leading to 66633
PREREQ_OTHER = [66049]                                                # 青葉的思考 (MSQ Lv20), second previous quest of 66633
DEFS = SCH_JOB + PREREQ_ACN + PREREQ_OTHER
# Previous quests that live outside this lane (names from the class file previousQuests / coverage-arr-e25d.json).
EXTERNAL = {66241: "傳說中的武器工匠", 65964: "希望的燈火", 66219: "森林的意志給我指引", 66220: "直至大海吞噬一切", 66221: "為了財富為了國家"}
# Manual blocker notes (exact reasons beyond the computed capability gap). Labels: MEASURED = file/key cited.
NOTES = {
    66633: ["job unlock quest: needs quest battle 83 (territory 327) entered from step 3; prompt support requires a separate instance binding",
            "prerequisite 65997 is blocked (see its entry) so the quest is unreachable for a new character even with the battle prompt enabled",
            "scene map is mappedForPlay true (scenes/66633.json readiness); entry and actual battle completion remain OPEN"],
    66634: ["two interact-eobj steps in territory 180 (eobj 2002379-2002382, 2002383): eobj-interact not served; scenes/66634.json steps [1,2] are order-dp only (mappedButUnconfirmed)"],
    66635: ["quest battle 84 (territory 328); quest-battle instance OPEN; scene map mappedForPlay true", "listed as waitsForFront quest-battle in data-ready-e25d.json"],
    66636: ["seq 1 kill step: kill target BNpcName null (event enemies, area listener actor 1949), kill-bindings-e25d.json holds 4 rows, name not verbatim-bound",
            "eobj-interact (2002715/2002716/2002385) + 4 hand-over steps (crafting guild NPCs, territories 131/133)", "scenes/66636.json steps [2,6] order-dp only"],
    66637: ["seq 2 kill step is 'use 復原 on wounded soldiers' (event enemies BNpcBase 46..., K2 OPEN: kill requirement of event enemy + talk target not decided)",
            "gates: event enemy BNpcBase 46 name inferred, spawn membership and trigger unverified"],
    66638: ["quest battle 85 (territory 329); quest-battle instance OPEN; scenes/66638.json step 1 order-dp only; receiver 斯里托・卡里托 1007849 in territory 139"],
    66663: ["relic quest chain with 6 instance duties (cfc 74, 14, 75, 59, 61, 60) under the learner state requirement 'become 學者'; instance-duty, eobj-interact not served",
            "second previous quest 66241 傳說中的武器工匠 is outside the coverage tables (not typed here); 7 hand-over steps; EXP 0"],
    67207: ["kill step with event enemy (BNpcName null) and 2 eobj interactions (2005518/2005519); second previous quest 65964 希望的燈火 is listed-held:cutscene"],
    65995: ["quest battle 52 (territory 287) + eobj wait-at-location; prerequisite 65994 is blocked"],
    65996: ["emote x3 (跳舞), eobj-interact, kill step with BNpcName null; prerequisite chain blocked"],
    65997: ["quest battle 53 (territory 288) + 6 hand-over steps; scenes/65997.json steps [4,7] order-dp only", "reward other id 217 (systemRewards) has no name in the sheet export: OPEN"],
    66049: ["MSQ prerequisite; capability cutscene only (served), status data-ready:cutscene, already in playable.json (order 88)",
            "needs one of 66219/66220/66221 (join any) which are data-ready:cutscene, not yet frontServed in coverage"],
}

def served_caps(root):
    """Served set = ClientQuests.cs FrontServedCapabilities AND event_flow.py SUPPORTED_CAPABILITIES, read from the files (no snapshot)."""
    import re
    cs = open(os.path.join(root, "src/Reimagined.Runs/ClientQuests.cs"), encoding="utf8").read()
    m = re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}", cs)
    py = open(os.path.join(root, "work/original-client-run/event_flow.py"), encoding="utf8").read()
    m2 = re.search(r"^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", py, re.M)
    if not m or not m2: raise SystemExit("served capability declaration not found (ClientQuests.cs / event_flow.py)")
    rules = set(re.findall(r'"([^"]+)"', m.group(1)))
    front = set(re.findall(r"'([^']+)'", m2.group(1)))
    if rules != front:
        raise ValueError("Front and rules capability sets differ")
    return rules

def load(root, rel):
    with open(os.path.join(root, rel), encoding="utf8") as f:
        return json.load(f)

def from_definition(d):
    """66049 is an MSQ quest (not in the class file): rebuild the class-file fields from the definitions entry (client-sheet labels)."""
    req = d["requirements"]
    return {"nativeId": d["nativeId"], "name": d["name"], "level": d["level"], "journalCategory": d["genre"],
            "requirements": {"classJobCategory": {"name": req["categoryName"]}, "previousQuests": [{"id": i, "name": EXTERNAL.get(i, "")} for i in req["previous"]],
                             "previousQuestJoin": req["previousJoin"]},
            "issuer": {"id": d["issuer"]["enpcBaseId"], "name": d["issuer"]["name"], "territoryId": d["issuer"]["territoryId"]},
            "receiver": {"id": d["receiver"]["enpcBaseId"], "name": d["receiver"]["name"], "territoryId": d["receiver"]["territoryId"]},
            "steps": [{"seq": s["seq"], "type": s["type"], "todos": [{"text": t["text"]} for t in s.get("todos", [])],
                       "actors": [{"name": n["name"]} for n in s.get("targetEnpc", [])]} for s in d["steps"]],
            "questBattles": [], "instances": [], "unlockParams": [],
            "rewards": {"gil": d["rewards"]["gil"], "expFactor": d["rewards"]["expFactor"], "items": d["rewards"]["items"],
                        "optionalItems": d["rewards"]["optionalItems"], "action": None, "systemRewards": d["rewards"]["systemRewards"]}}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--root", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    SERVED.update(served_caps(a.root))
    cls = load(a.root, "data/original-client/quests/class-ACN-SMN-SCH.json")
    defs = {q["questId"]: q for q in load(a.root, "data/original-client/quests/definitions-e25d.json")["quests"]}
    cov = {q["questId"]: q for q in load(a.root, "data/original-client/quests/coverage-arr-e25d.json")["quests"]}
    plist = {q["questId"] for q in load(a.root, "data/original-client/quests/playable.json")["quests"]}
    clsq = {q["questId"]: q for q in cls["quests"] if q["questId"] in DEFS}
    outdir = os.path.join(a.out, "data/original-client/quests/e27-job-SCH")
    os.makedirs(outdir, exist_ok=True)
    inv = []
    register = []
    bound = {b["questId"] for b in load(a.root, "data/original-client/quest-battles/instance-bindings.json")["battles"]}
    for qid in DEFS:
        c, d = cov[qid], defs[qid]
        k = clsq.get(qid) or from_definition(d)
        caps = list(d["capabilities"])
        unserved = [x for x in caps if x not in SERVED]
        sc = load(a.root, f"data/original-client/quests/scenes/{qid}.json")["readiness"]
        rq = k["requirements"]; rw = k["rewards"]
        row = {
            "questId": qid, "nativeId": k["nativeId"], "name": k["name"], "level": k["level"], "journalCategory": k["journalCategory"],
            "role": "sch-job" if qid in SCH_JOB else ("prerequisite-acn" if qid in PREREQ_ACN else "prerequisite-msq"),
            "classCategory": rq["classJobCategory"]["name"] if rq["classJobCategory"] else None,
            "previous": [p["id"] for p in rq["previousQuests"]], "previousNames": [p["name"] for p in rq["previousQuests"]],
            "previousJoin": rq.get("previousQuestJoin"),
            "issuer": {"id": k["issuer"]["id"], "name": k["issuer"]["name"], "territoryId": k["issuer"]["territoryId"]},
            "receiver": {"id": k["receiver"]["id"], "name": k["receiver"]["name"], "territoryId": k["receiver"]["territoryId"]},
            "stepTypes": c["stepTypes"], "steps": [{"seq": s["seq"], "type": s["type"], "todo": [t["text"] for t in s.get("todos", [])],
                                                     "npcs": [x.get("name") for x in s.get("actors", []) if x.get("name")][:4]} for s in k["steps"]],
            "questBattles": [{"id": b["questBattleId"], "territoryIds": b["territoryIds"]} for b in k["questBattles"]],
            "instances": [{"cfcId": i["cfcId"], "name": i["name"]} for i in k["instances"]],
            "rewards": {"gil": rw["gil"], "expFactor": rw["expFactor"], "items": [{"id": i["itemId"], "name": i["name"], "count": i["count"]} for i in rw["items"]],
                        "optionalItems": [{"id": i["itemId"], "name": i["name"]} for i in rw["optionalItems"]],
                        "action": rw["action"], "systemRewards": rw["systemRewards"], "label": "client-sheet (Quest reward columns)"},
            "unlockParams": [[u["instruction"], u["value"]] for u in k["unlockParams"]],
            "capabilities": caps, "unservedCapabilities": unserved,
            "coverageStatus": c["status"], "coverageBlockedBy": c["blockedBy"], "definitionGates": d.get("gates", []),
            "sceneReadiness": sc, "inPlayableJson": qid in plist, "frontServed": c["frontServed"], "liveVerified": c["liveVerified"],
            "blockers": NOTES.get(qid, []),
        }
        row["instanceBlockers"] = []
        for battle in row["questBattles"]:
            bid = battle["id"]
            source = load(a.root, f"data/original-client/quest-battles/{bid}.json")
            if source["quest"]["id"] != qid or qid in bound:
                raise ValueError(f"QB{bid}: review changed ownership or instance binding")
            entry = source["entry"]
            battle["entry"] = {key: entry[key] for key in ("headScene", "promptScene", "confidence")}
            row["instanceBlockers"].append(f"QB{bid}: absent from instance-bindings.json even with OF_QB_PROMPT=1, OF_QUEST_BATTLE=instance and OF_DUTY=1. Fight and completion OPEN.")
        inv.append(row)
        doc = {"schema": "e27-job-SCH-quest/1", "lane": "job-SCH", "enabled": False, "registered": False, "live": False,
               "note": "Disabled proposal. definition = definitions-e25d.json entry copied verbatim (plan() shape, e25c-quest-definitions/1). Never load as an offer list.",
               "evidence": {"definition": "data/original-client/quests/definitions-e25d.json", "class": "data/original-client/quests/class-ACN-SMN-SCH.json",
                            "coverage": "data/original-client/quests/coverage-arr-e25d.json", "scenes": f"data/original-client/quests/scenes/{qid}.json",
                            "labels": "client-sheet / client-lua-static as carried by the sources; nothing was run in the client"},
               "inventory": row, "definition": d}
        with open(os.path.join(outdir, f"{qid}.json"), "w", encoding="utf8", newline="\n") as f:
            json.dump(doc, f, ensure_ascii=False, indent=1); f.write("\n")
        if not row["instanceBlockers"] and not row["blockers"] and not unserved and c["status"].startswith("playable") is False and not c["blockedBy"] and qid not in plist:
            register.append(qid)   # would be a new listing; none today
    reg = {"schema": "e27-register/1", "lane": "job-SCH",
           "register": [{"questId": q, "file": f"e27-job-SCH/{q}.json"} for q in register],
           "why": "A quest is registerable only when every capability is in the shared capability set, instance and lane blockers are cleared, "
                  "coverage blockedBy is empty and it is not already in playable.json. None of the SCH job quests qualifies; 66049 (cutscene only) is already in playable.json.",
           "held": [{"questId": r["questId"], "name": r["name"], "unservedCapabilities": r["unservedCapabilities"], "coverageBlockedBy": r["coverageBlockedBy"], "instanceBlockers": r["instanceBlockers"]} for r in inv if r["questId"] not in register],
           "externalPrerequisites": {str(k): v for k, v in EXTERNAL.items()}}
    for name, doc in (("inventory.json", {"schema": "e27-job-SCH-inventory/1", "servedCapabilities": sorted(SERVED), "quests": inv}), ("register.json", reg)):
        with open(os.path.join(outdir, name), "w", encoding="utf8", newline="\n") as f:
            json.dump(doc, f, ensure_ascii=False, indent=1); f.write("\n")
    print("wrote", len(inv), "quests, register", register)

if __name__ == "__main__":
    main()
