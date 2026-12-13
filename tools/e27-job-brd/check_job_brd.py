"""Checker for the E27 job-BRD lane files (read-only). Run: python -I -B -X utf8 tools/e27-job-brd/check_job_brd.py [--root REPO] [--lane-dir DIR]
Fails (exit 1) on any mismatch between a lane file and the source data it was copied from, or if a quest is registered
while a capability it needs is not served by the front. Prints one line per check group."""
import json, re, sys, argparse
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument("--root", default="."); ap.add_argument("--lane-dir", default=None)
a = ap.parse_args()
ROOT = Path(a.root).resolve(); LANE = Path(a.lane_dir).resolve() if a.lane_dir else ROOT / "data/original-client/quests/e27-job-BRD"
Q = ROOT / "data/original-client/quests"
J = lambda p: json.load(open(p, encoding="utf8"))
fails = []
def check(ok, msg):
    if not ok: fails.append(msg)

CHAIN = [65606, 65607, 65612, 66621, 66622, 66623, 66624, 66625, 66626, 66661, 67249]
cls = {q["questId"]: q for q in J(Q / "class-ARC-BRD.json")["quests"]}
defs = {q["questId"]: q for q in J(Q / "definitions-e25d.json")["quests"]}
index = {q["questId"]: q for q in J(Q / "index-quests.json")["quests"]}
playable_ids = {q["questId"] for q in J(Q / "playable.json")["quests"]}
gates = J(ROOT / "evidence/jobs/quest-gates-applied.json")["gates"]
src = (ROOT / "work/original-client-run/event_flow.py").read_text(encoding="utf8")
SERVED = set(re.findall(r"'([a-z-]+)'", re.search(r"^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", src, re.M).group(1)))
cs = (ROOT / "src/Reimagined.Runs/ClientQuests.cs").read_text(encoding="utf8")
rules = set(re.findall(r'"([^"]+)"', re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>[^{]*\{([^}]*)\}", cs).group(1)))
if not SERVED or rules != SERVED:
    raise SystemExit("front and rules capability lists disagree")
check("quest-battle" in SERVED, "quest-battle handler missing")

reg = J(LANE / "register.json")
check(reg["register"] == [], "BRD register must remain empty")
check(reg["frontServed"] == sorted(SERVED), "stale served capabilities")
check(reg["enabled"] is False, "register.json must stay enabled:false")
listed = [e["questId"] for e in reg["register"]] + [e["questId"] for e in reg["held"]]
check(sorted(listed) == sorted(CHAIN), f"register+held ids {listed}")
for e in reg["register"]:
    check(not (set(e["capabilities"]) - SERVED), f"{e['questId']} registered but needs {set(e['capabilities']) - SERVED}")
for e in reg["held"]:
    source = defs[e["questId"]]
    check(e["capabilities"] == source["capabilities"] and e["missing"] == sorted(set(source["capabilities"]) - SERVED),
          f"{e['questId']} held capability mismatch")
check(not (set(CHAIN) & playable_ids) or all(e["questId"] in playable_ids for e in reg["register"]), "a chain quest is in playable.json while the lane holds it")

actions = {}
for qid in CHAIN:
    f = LANE / f"{qid}.json"
    check(f.exists(), f"missing {f.name}")
    if not f.exists(): continue
    d = J(f); e = d.pop("e27")
    check(d == defs[qid], f"{qid}: definition differs from definitions-e25d.json")
    c = cls[qid]
    check(e["frontServed"] == sorted(SERVED), f"{qid}: stale capability list")
    for qb in d["questBattles"]:
        check(f"OPEN: QB {qb['questBattleId']} entry and completion unverified" in e["blockers"],
              f"{qid}: missing battle hold")
    check(e["tcName"] == c["name"] == d["name"] == index[qid]["name"], f"{qid}: name not verbatim")
    check(e["level"] == c["level"] == d["level"], f"{qid}: level")
    check([p["id"] for p in e["requirements"]["previous"]] == [p["id"] for p in c["requirements"]["previousQuests"]] == d["requirements"]["previous"], f"{qid}: previous quests")
    for p in e["requirements"]["previous"]:
        check(p["id"] in cls or p["id"] in index or p["id"] == 66241, f"{qid}: prerequisite {p['id']} unknown")
        check(p["name"] is not None or p["id"] == 66241, f"{qid}: prerequisite {p['id']} has no TC name")
        if p["inThisLane"]: check(p["id"] in CHAIN and CHAIN.index(p["id"]) < CHAIN.index(qid), f"{qid}: prerequisite order")
    for k in ("issuer", "receiver"):
        x = e[k]; check(x and x["id"] and x["name"] and x["territoryId"] and len(x["position"] or []) == 3, f"{qid}: {k} placement")
    check(e["capabilities"] == d["capabilities"] and e["missingServedCapabilities"] == sorted(set(d["capabilities"]) - SERVED), f"{qid}: capabilities")
    check(e["rewards"]["expFactor"] == c["rewards"]["expFactor"] and e["rewards"]["gil"] == c["rewards"]["gil"], f"{qid}: rewards")
    ua = [x for jq in c["jobQuest"] for x in jq["unlockActions"] if jq["abbr"] == "BRD" and jq["phase"] == "job"]
    ra = c["rewards"]["action"]
    if qid >= 66621:
        check((ra is None) == (not ua) and (ra is None or ua[0]["id"] == ra["id"] and ua[0]["name"] == ra["name"]), f"{qid}: reward action vs jobQuest.unlockActions")
        if ra: actions[qid] = ra["id"]
    check(len(e["steps"]) == len(c["steps"]) and e["steps"][-1]["seq"] == 255, f"{qid}: steps")
    check(e["liveEvidence"].startswith("none") and e["status"].startswith("DATA ONLY"), f"{qid}: status text")
    check(len(e["blockers"]) >= 1, f"{qid}: no blocker text")
# the job unlock quest
u = J(LANE / "66621.json")["e27"]["rewards"]
check(u["jobQuest"][0]["unlocksJob"] == "BRD" and u["jobQuest"][0]["soulCrystal"]["itemId"] == 4546 and u["otherReward"]["id"] == 14, "66621 job unlock data")
check({p["instruction"] for p in u["unlockParams"]} >= {"HOW_TO_JOB", "UNLOCK_IMAGE_JOBCHANGE"}, "66621 unlockParams")
check(actions == {66621: 114, 66622: 3561, 66623: 116, 66624: 117, 66626: 118}, f"BRD quest actions {actions}")
brd = {g["requiredQuestId"] for g in gates if g["abilityId"].startswith("brd.")}
check(brd >= {66621, 66622, 66623, 66624, 66626}, f"quest-gates-applied BRD quests {brd}")
for qid in (66621, 66622, 66623, 66624, 66626):
    check(any(g["requiredQuestId"] == qid for g in J(LANE / f"{qid}.json")["e27"]["skillGates"]), f"{qid}: skillGates empty")
# chain continuity: each job quest's previous contains the preceding chain member
for i, qid in enumerate([66622, 66623, 66624, 66625, 66626]):
    prev = [66621, 66622, 66623, 66624, 66625][i]
    check(prev in defs[qid]["requirements"]["previous"], f"{qid}: chain link")
check(66626 in defs[66661]["requirements"]["previous"] and 66626 in defs[67249]["requirements"]["previous"], "level-50 quests need 66626")
print("job-BRD checks:", "OK" if not fails else "FAILED", f"({len(CHAIN)} quests, register={len(reg['register'])}, held={len(reg['held'])})")
for m in fails: print(" -", m)
sys.exit(1 if fails else 0)
