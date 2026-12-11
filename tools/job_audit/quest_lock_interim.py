"""E23 OF_QUEST_LOCK_INTERIM evidence: every gate quest (catalog ability RequiredQuestId from TC Action.UnlockLink) that is not playable on the
original route (absent from data/original-client/quests/playable.json) and why it is not playable yet. The server satisfies such a gate in the
interim (改編 / implementation_choice, RunService.QuestLockInterim); the gate locks again by itself once the quest is in playable.json.
Run: py -B tools/job_audit/quest_lock_interim.py   (after tools/job_audit/spec_rotations.py)"""
import json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
P = lambda *a: os.path.join(ROOT, *a)
ql = json.load(open(P("evidence", "jobs", "quest-locked-actions.json"), encoding="utf-8"))
playable = {q["questId"] for q in json.load(open(P("data", "original-client", "quests", "playable.json"), encoding="utf-8"))["quests"]}
records = json.load(open(P("work", "quest-data", "cache", "records.json"), encoding="utf-8")) if os.path.exists(P("work", "quest-data", "cache", "records.json")) else {}
index = {q["questId"]: q for q in json.load(open(P("data", "original-client", "quests", "index-quests.json"), encoding="utf-8"))["quests"]}
SUPPORTED = {"accept", "talk", "kill", "report", "guild-join-dialogue", "deliver-item"}
gates = {}
for job, rows in ql["jobs"].items():
    for r in rows:
        for a in r["catalogAbilities"]:
            g = gates.setdefault(r["quest"], {"questId": r["quest"], "questName": r["questName"], "level": r["level"], "jobs": set(), "abilities": set()})
            g["jobs"].add(job); g["abilities"].add(a); g["level"] = min(g["level"], r["level"])
out = []
for q in sorted(gates.values(), key=lambda g: (g["level"], g["questId"])):
    rec = records.get(str(q["questId"])); ix = index.get(q["questId"]) or {}
    steps = [s["type"] for s in rec["steps"]] if rec else []
    out.append({"questId": q["questId"], "questName": q["questName"], "skillLevel": q["level"], "jobs": sorted(q["jobs"]), "abilities": sorted(q["abilities"]),
                "playable": q["questId"] in playable, "interimSatisfied": q["questId"] not in playable,
                "record": "work/quest-data/cache/records.json" if rec else "none (no local quest record: research needed)",
                "questLevel": rec["level"] if rec else None, "steps": steps,
                "unsupportedSteps": sorted(set(steps) - SUPPORTED), "questBattle": bool(rec and rec["questBattles"]),
                "stepListComplete": ix.get("stepListComplete"), "sceneDispatch": ix.get("sceneDispatch"), "missing": ix.get("missing", [])})
doc = {"schemaVersion": 1, "rule": "original-quest-lock-interim-v1 (改編 / implementation_choice, OF_QUEST_LOCK_INTERIM default on, '0' turns it off)",
       "meaning": "interimSatisfied: the server treats this gate as complete because the quest cannot be played on the original route yet; "
                  "it stops by itself per quest once the quest is in data/original-client/quests/playable.json",
       "count": len(out), "interimCount": sum(1 for o in out if o["interimSatisfied"]), "quests": out}
json.dump(doc, open(P("evidence", "jobs", "quest-lock-interim.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("gate quests", len(out), "interim", doc["interimCount"], "with quest battle", sum(o["questBattle"] for o in out),
      "no record", sum(1 for o in out if o["record"].startswith("none")))
