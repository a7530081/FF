"""E27 lane job-BRD generator (data only, read-only on the repo).

Writes one file per BRD quest (Lv20-50 chain plus the Lv30 unlock and its prerequisites) and register.json into --out
(default data/original-client/quests/e27-job-BRD). Every value is copied from an existing local data file; nothing is invented.
Sources (repo-relative):
  A data/original-client/quests/class-ARC-BRD.json            (class file: rewards incl. actions, steps, battles, instances)
  B data/original-client/quests/definitions-e25d.json         (playable-shaped record of every typed quest, with capabilities)
  C data/original-client/quests/playable-blocked-e25d.json    (why the current builder holds the quest)
  D data/original-client/quests/kill-bindings-e25d.json       (BNpcBase -> BNpcName bindings with evidence tier)
  E data/original-client/quests/playable.json                 (what is already listed)
  F evidence/jobs/quest-gates-applied.json                    (TC Action.UnlockLink -> required quest)
  G work/original-client-run/event_flow.py                    (SUPPORTED_CAPABILITIES = what the front serves)
Run: python -I -B -X utf8 tools/e27-job-brd/build_job_brd.py [--root REPO] [--out DIR]
"""
import json, re, sys, argparse
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--root", default=".")
ap.add_argument("--out", default=None)
a = ap.parse_args()
ROOT = Path(a.root).resolve()
OUT = Path(a.out).resolve() if a.out else ROOT / "data/original-client/quests/e27-job-BRD"
OUT.mkdir(parents=True, exist_ok=True)
Q = ROOT / "data/original-client/quests"
J = lambda p: json.load(open(p, encoding="utf8"))

CHAIN = [65606, 65607, 65612, 66621, 66622, 66623, 66624, 66625, 66626, 66661, 67249]
EXTERNAL_PREREQ = {66049: "msq-arr (青葉的思考, Lv20)", 65964: "msq-arr (希望的燈火, Lv50)", 66241: "relic gate (傳說中的武器工匠, Lv50)"}

cls = {q["questId"]: q for q in J(Q / "class-ARC-BRD.json")["quests"]}
defs = {q["questId"]: q for q in J(Q / "definitions-e25d.json")["quests"]}
blocked = {q["questId"]: q for q in J(Q / "playable-blocked-e25d.json")["blocked"]}
kills = J(Q / "kill-bindings-e25d.json")["bindings"]
playable_ids = {q["questId"] for q in J(Q / "playable.json")["quests"]}
index = {q["questId"]: q for q in J(Q / "index-quests.json")["quests"]}
gates = J(ROOT / "evidence/jobs/quest-gates-applied.json")["gates"]
src = (ROOT / "work/original-client-run/event_flow.py").read_text(encoding="utf8")
SERVED = set(re.findall(r"'([a-z-]+)'", re.search(r"^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", src, re.M).group(1)))
cs = (ROOT / "src/Reimagined.Runs/ClientQuests.cs").read_text(encoding="utf8")
rules = set(re.findall(r'"([^"]+)"', re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>[^{]*\{([^}]*)\}", cs).group(1)))
if not SERVED or rules != SERVED:
    raise SystemExit("front and rules capability lists disagree")


def actor(a):
    return {k: a.get(k) for k in ("id", "name", "territoryId", "territoryName", "position", "placementLabel")} if a else None


def step_row(s):
    return {"seq": s["seq"], "type": s["type"],
            "actors": [{"id": x.get("id"), "name": x.get("name"), "territoryId": x.get("territoryId"), "position": x.get("position")} for x in s.get("actors", [])],
            "todos": [t["text"] for t in s.get("todos", [])],
            "scenesMapped": (s.get("scenes") or {}).get("mapped"),
            "evidence": s.get("evidence")}


def prereq(pid):
    if pid in cls:
        return {"id": pid, "name": cls[pid]["name"], "level": cls[pid]["level"], "source": "class-ARC-BRD.json", "inPlayableJson": pid in playable_ids,
                "inDefinitions": pid in defs, "inThisLane": pid in CHAIN}
    ix = index.get(pid)
    return {"id": pid, "name": ix["name"] if ix else None, "level": ix["level"] if ix else None, "source": ix["file"] if ix else None,
            "inPlayableJson": pid in playable_ids, "inDefinitions": pid in defs, "inThisLane": False,
            "note": EXTERNAL_PREREQ.get(pid, "")}


# per-quest hand-checked blocker texts; each cites the data it rests on. Anything the data cannot answer is OPEN.
EXTRA = {
    65606: ["quest battle 5 (territory per class file questBattles): entry and battle completion are unverified; entry scene is order-dp only (playable-blocked-e25d reasons)"],
    65607: ["quest battle 4: same as 65606; seq 3 wait-at-location 指定地點 (territory 153) needs eobj-interact"],
    65612: ["two quest battles (2 and 3); battle 3 has no aligned entry interaction (playable-blocked.json reasons); skill 風蝕箭 (113) is gated by this quest (quest-gates-applied.json arc.windbite)"],
    66621: ["unlocks the job (jobQuest.unlocksJob BRD) and grants the 吟遊詩人之證 via QuestRewardOther 14: the rules side has no verified hook for otherReward -> job change (OPEN; ClassAdvance.cs covers ids up to ARC Lv15 only)",
            "seq 3 interact-eobj 被盜的貨箱 (EObj 2002364) has no Level-sheet position (definitions targetEobj position null); steps 2-4 map scenes at order-dp only (playable-blocked-e25d.json)",
            "scenes [3,6,7,8,12] are mapped by more than one step (class file completeness.missing)"],
    66622: ["kill step is an event-enemy ambush at 指定地點 in territory 137 (3 Level rows); BNpcBase -> BNpcName 2051 徘徊之魂 rests on a community pairing (kill-bindings-e25d.json tier T3, INFERRED), not on a TC sheet row",
            "kill quantity unknown (todo qty 0, script counter max): when the server credits completion has no source (class file completeness.missing)"],
    66623: ["kill step is an event-enemy ambush (territory 145); targets 公洞山羊 (BNpcName 273, BNpcBase 193) and 母洞山羊 (274, 194) rest on legacy layout spawn groups in data/original-client/spawns/145.json (tier legacy_layout_candidate, not client-layout evidence)", "kill quantity unknown, same as 66622"],
    66624: ["quest battle 77 (territory 321): placement of the entry is INFERRED (definitions questBattles.placementCandidate), enemy skill schedule not in any source", "EObj 2002367 指定地點 in territory 154 (格爾莫拉遺跡): cross-territory trigger"],
    66625: ["four 舊麻袋 EObjs in four territories (138, 153, 147, 152) with Level positions; item 吟遊詩人裝束 grant on each is not typed in the definition (todo text only)"],
    66626: ["receiver 讓泰爾 1007891 stands in territory 155 (庫爾札斯中央高地): travel step; quest battle 78 (territory 322) behaviour not in any source"],
    66661: ["relic quest: 19 steps incl. 6 instance-entry steps for duties 74, 14, 75, 59, 61, 60 (cfc ids) which the project has not built as duty runs; prerequisite 66241 is not in any quest index here", "scenes [4..31] are shared by many deliver-item steps: step to scene dispatch is ambiguous (class file completeness)"],
    67249: ["event-enemy kill + rescue talk (K2, kill requirement OPEN in playable-blocked-e25d); BNpcBase 4684 -> BNpcName 4074 古橡樹妖 is a T3 community pairing (INFERRED)", "NPC 桑松 (receiver, territory 418) is not in the placement files (playable-blocked.json: 'receiver ENpc 1014208 is not in the placement files')", "scenes shared by many steps (class file completeness)"],
}

register, held, files = [], [], []
for qid in CHAIN:
    c, d = cls[qid], defs[qid]
    caps = d.get("capabilities", [])
    missing = sorted(set(caps) - SERVED)
    rw = c["rewards"]
    e27 = {
        "lane": "job-BRD", "status": "DATA ONLY; not registered; nothing here was run in the client or the server",
        "chainRole": "class-prerequisite" if qid in (65606, 65607, 65612) else ("job-unlock" if qid == 66621 else "job-quest"),
        "tcName": c["name"], "nativeId": c["nativeId"], "level": c["level"], "genre": c["genre"], "placeName": c["placeName"],
        "requirements": {"classJobCategory": c["requirements"]["classJobCategory"], "classJobRequiredId": c["requirements"].get("classJobRequiredId"),
                         "previous": [prereq(p["id"]) for p in c["requirements"]["previousQuests"]], "previousJoin": c["requirements"]["previousQuestJoin"],
                         "label": c["requirements"]["label"]},
        "issuer": actor(c["issuer"]), "receiver": actor(c["receiver"]),
        "rewards": {"gil": rw["gil"], "expFactor": rw["expFactor"], "expAmount": rw["expAmount"],
                    "items": [{"itemId": i["itemId"], "name": i["name"], "count": i["count"]} for i in rw["items"]],
                    "optionalItems": [{"itemId": i["itemId"], "name": i["name"], "count": i["count"]} for i in rw["optionalItems"]],
                    "action": rw["action"], "otherReward": rw["otherReward"], "unlocks": rw["unlocks"], "unlockParams": c["unlockParams"],
                    "jobQuest": c["jobQuest"], "label": rw["label"],
                    "note": "definition.rewards of definitions-e25d.json omits action/otherReward/unlockParams; this block is the complete class-file reward"},
        "skillGates": [g for g in gates if g["requiredQuestId"] == qid],
        "steps": [step_row(s) for s in c["steps"]],
        "questBattles": [{"questBattleId": b["questBattleId"], "territoryIds": b["territoryIds"], "entryScenes": b["entryScenes"], "layoutRows": len(b["layoutRows"]), "label": b["label"]} for b in c["questBattles"]],
        "instances": c["instances"],
        "killBindings": [{k: b[k] for k in ("seq", "bnpcBaseId", "layoutLevelRow", "bnpcNameId", "name", "tier")} for b in kills if b["questId"] == qid],
        "capabilities": caps, "missingServedCapabilities": missing, "frontServed": sorted(SERVED),
        "builderHold": (blocked.get(qid) or {}).get("reasons", []),
        "completenessMissing": c["completeness"]["missing"],
        "blockers": EXTRA[qid] + [f"OPEN: QB {qb['questBattleId']} entry and completion unverified" for qb in d["questBattles"]],
        "inPlayableJson": qid in playable_ids,
        "liveEvidence": "none (no client run recorded for this quest)",
    }
    doc = dict(d)               # playable-shaped record, verbatim from definitions-e25d.json
    doc["e27"] = e27
    (OUT / f"{qid}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    files.append(f"{qid}.json")
    (held if missing or e27["blockers"] else register).append({"questId": qid, "name": c["name"], "capabilities": caps, "missing": missing})

reg = {"schema": "e27-lane-register/1", "lane": "job-BRD", "enabled": False,
       "note": "Held if a capability is missing or quest-specific evidence is incomplete. See e27.blockers in each file.",
       "frontServed": sorted(SERVED), "definitionsDir": "data/original-client/quests/e27-job-BRD", "register": register, "held": held}
(OUT / "register.json").write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
print(f"wrote {len(files)} quest files + register.json to {OUT}; register={len(register)} held={len(held)}")
