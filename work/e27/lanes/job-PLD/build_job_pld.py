"""Lane job-PLD generator (reads repo data only; writes under stage/ in this lane folder). Run: venv python -I -B -X utf8 build_job_pld.py <repo_root>"""
import json, sys, re, hashlib
from pathlib import Path
ROOT = Path(sys.argv[1]).resolve()
HERE = Path(__file__).resolve().parent
OUT = HERE / "stage/data/original-client/quests/e27-job-PLD"
OUT.mkdir(parents=True, exist_ok=True)
Q = ROOT / "data/original-client/quests"
def load(p): return json.load(open(p, encoding="utf8"))
cls = {q["questId"]: q for q in load(Q / "class-GLA-PLD.json")["quests"]}
defs = {q["questId"]: q for q in load(Q / "definitions-e25d.json")["quests"]}
cov = {q["questId"]: q for q in load(Q / "coverage-arr-e25d.json")["quests"]}
story = {q["id"]: q for q in load(ROOT / "data/story/jobquests/PLD.json")["chain"]}
IDS = [65799, 65800, 65801, 66591, 66592, 66593, 66594, 66595, 66596, 66656, 67568]
PART = {65799: "class-prerequisite (Lv20, GLA class chain)", 65800: "class-prerequisite (Lv25, GLA class chain)", 65801: "class-prerequisite (Lv30, last GLA class quest; previous of the job-unlock quest)", 66591: "job-unlock (unlocks PLD)", 66656: "job-relic-weapon (Lv50 Kotana relic, not the main job chain)", 67568: "job-chain (Lv50 holy sword search, previous of the Lv54+ quests)"}
NEEDS = {
 "eobj-interact": "front routing of EObj EventStart plus the rules Interact path (E24 builder comment: rules only; front arrival rule OPEN)",
 "quest-battle": "quest-battle director on the original route (E24 builder comment: not built; spec work/e26/specs/wp-quest-battle.md; battle schedule/waves/win-lose/timer not in any source)",
 "event-enemies": "front/rules event-enemy spawn and kill credit (kill requirement OPEN for K2 'event enemies + talk target')",
 "instance-duty": "duty entry/instance flow for the listed instances",
 "cutscene": "served", "hand-over": "served (needs OF_QUEST_ALLOW_HANDOVER=1)", "scene-zone-move": "served",
}
src_py = (ROOT / "work/original-client-run/event_flow.py").read_text(encoding="utf8")
served = sorted(re.findall(r"'([a-z-]+)'", re.search(r"SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", src_py).group(1)))
def actor(a): return {k: a.get(k) for k in ("id", "kind", "name", "territoryId", "position", "role") if k in a}
for qid in IDS:
    c, d = cls[qid], defs[qid]
    cv, st = cov[qid], story[qid]
    r = c["rewards"]
    steps = [{"seq": s.get("seq"), "type": s["type"], "actors": [actor(a) for a in s.get("actors", []) if a.get("role") != "present"],
              "todo": [t.get("text") for t in s.get("todos", []) if isinstance(t, dict)]} for s in c["steps"]]
    caps = list(d["capabilities"])
    missing = sorted(set(caps) - set(served))
    ent = {
      "schema": "e27-job-PLD-quest/1",
      "status": "HELD (inert: not in playable.json, not registered)",
      "questId": qid, "name": c["name"], "nameLabel": "client-sheet (class-GLA-PLD.json, verbatim)", "level": c["level"],
      "lanePart": PART.get(qid, "job-chain"),
      "inventory": {
        "nativeId": c["nativeId"], "genre": c["genre"], "placeName": c["placeName"],
        "previous": c["requirements"]["previousQuests"], "previousJoin": c["requirements"]["previousQuestJoin"],
        "classJobCategory": c["requirements"]["classJobCategory"], "classJobRequiredId": c["requirements"]["classJobRequiredId"],
        "issuer": actor(c["issuer"]), "receiver": actor(c["receiver"]),
        "steps": steps,
        "questBattles": [{"questBattleId": b["questBattleId"], "territoryIds": b["territoryIds"], "entryScenes": b.get("entryScenes")} for b in c["questBattles"]],
        "instances": c["instances"], "cutscenes": c["cutscenes"],
        "rewards": {"gil": r["gil"], "expFactor": r["expFactor"], "items": r["items"], "optionalItems": r["optionalItems"], "action": r["action"],
                    "otherReward": r["otherReward"], "unlocks": r["unlocks"], "label": r["label"]},
        "jobQuest": c["jobQuest"],
        "evidence": "MEASURED client-sheet rows via data/original-client/quests/class-GLA-PLD.json; story cross-read data/story/jobquests/PLD.json",
      },
      "blockers": {
        "capabilities": caps, "capabilitiesNotServedByFront": missing,
        "needs": {k: NEEDS[k] for k in missing},
        "definitionGates": d["gates"], "coverageStatus": cv["status"], "coverageBlockedBy": cv.get("blockedBy"),
        "classFileCompleteness": {k: c["completeness"].get(k) for k in ("sceneDispatch", "unassignedContentScenes", "stepListComplete", "clientEvidenceComplete", "battleBehaviourComplete", "questBattleEntryPlaced")},
        "storyRunnable": st["runnable"],
        "label": "MEASURED (coverage-arr-e25d.json, definitions-e25d.json gates, data/story/jobquests/PLD.json runnable; the story value is a python mirror, not server output)",
      },
      "definition": d,
      "definitionSha256": hashlib.sha256(json.dumps(d, ensure_ascii=False, sort_keys=True).encode("utf8")).hexdigest(),
      "definitionSource": "data/original-client/quests/definitions-e25d.json (quest %d, verbatim)" % qid,
    }
    (OUT / f"{qid}.json").write_text(json.dumps(ent, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
reg = {
  "schema": "e27-job-PLD-register/1",
  "note": "Integrator merge list. 'register' = quests that need only front-served capabilities and have no open gate; EMPTY for the whole PLD chain (see held).",
  "frontServedCapabilities": served,
  "register": [],
  "held": [{"questId": q, "file": f"e27-job-PLD/{q}.json", "missingCapabilities": sorted(set(defs[q]["capabilities"]) - set(served)), "gates": defs[q]["gates"]} for q in IDS],
}
(OUT / "register.json").write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
print("served", served); print("files", len(IDS) + 1)
