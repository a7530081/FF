"""Checker for data/original-client/quests/e27-side-thanalan (lane side-thanalan). Engineering checks only; nothing is run in the client or server.

Run from the repo root:  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/quests/e27-side-thanalan/check_side_thanalan.py
Uses repository Quest extracts only. No raw EXD import, runtime registration or switch changes.
"""
import ast, json, re, sys
from pathlib import Path

# Freeze the reviewed candidate set. Static capability support is not permission to register quests.
EXPECTED_IDS = [65685, 65686, 65687, 65699, 65701, 65875, 65877, 65924, 65925, 65930, 65931, 66067, 66161, 66162, 66167, 66169, 66171, 66241, 66286, 66289, 66290, 66291, 66294, 66295, 66360, 66361, 66362, 66411, 66416, 66455, 66458, 66459, 66494, 66543, 66551, 66557, 66561, 66581, 66960, 67089]
EXPECTED_CAPS = ['cutscene', 'event-abort-cleanup', 'guild-join', 'hand-over', 'quest-battle', 'quest-var-sync', 'scene-zone-move']

def verify_snapshot(repo, reg, served, fail):
    front = (repo / "work/original-client-run/event_flow.py").read_text(encoding="utf8")
    declaration = re.search(r"(?m)^SUPPORTED_CAPABILITIES\s*=\s*(\{[^}]*\})", front)
    if not declaration or ast.literal_eval(declaration.group(1)) != set(EXPECTED_CAPS):
        fail("front capability snapshot drift")
    if served != set(EXPECTED_CAPS) or sorted(reg["servedCapabilities"]) != EXPECTED_CAPS:
        fail("rules or proposal capability snapshot drift")
    if reg.get("register") != [] or reg.get("quests", []) != []:
        fail("active registration is forbidden")
    if sorted(q["questId"] for q in reg["proposedRegister"]) != EXPECTED_IDS:
        fail("candidate set changed")

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[sys.argv.index("--root") + 1]).resolve() if "--root" in sys.argv else HERE.parents[3]
# --no-sheets is retained for offline wrapper compatibility.
errs, notes = [], []
def bad(m): errs.append(m)
def note(m): notes.append(m)
def load(p): return json.load(open(p, encoding="utf8"))

reg = load(HERE / "register.json"); blk = load(HERE / "blockers.json"); inv = load(HERE / "inventory.json")
ids = [q["questId"] for q in inv["quests"]]
if any(type(i) is not int for i in ids): raise ValueError("numeric quest id required")
if len(ids) != len(set(ids)): bad("inventory has duplicate quest ids")
if inv["selection"]["count"] != len(ids): bad("inventory count mismatch")

# ---- (1) selection recomputed
qdir = ROOT / "data/story/quests/quests"
T7 = {130, 131, 140, 141, 145, 146, 147}
def excluded(c): return c in ("新生艾奧傑亞主線任務", "無效分類", "季節活動", "第七星曆編年史：巴哈姆特") or "職業任務" in c or "特職" in c
ext = {}
if qdir.exists():
    now = []
    for f in qdir.glob("*.json"):
        q = load(f); ext[q["id"]] = q
        if q["expansion"]["id"] != 0 or q["requirements"]["classJobLevel"] > 50 or q.get("inMsq") or excluded(q["journal"]["category"]): continue
        t = ((q.get("issuer") or {}).get("placement") or {}).get("territoryId")
        if t in T7 or q["journal"]["category"] == "薩納蘭支線任務": now.append(q["id"])
    if sorted(now) != sorted(ids):
        bad(f"selection drift: only now {sorted(set(now) - set(ids))[:10]}, only inventory {sorted(set(ids) - set(now))[:10]}")
else:
    bad("data/story/quests/quests missing: selection and rewards not re-derived")

# ---- (2) partition
S = {"PROPOSED": set(), "HELD": set(), "BLOCKED": set(), "SKIPPED-OVERLAP": set()}
for q in inv["quests"]:
    S["HELD" if q["status"].startswith("HELD") else q["status"]].add(q["questId"])
if S["PROPOSED"] != {q["questId"] for q in reg["proposedRegister"]}: bad("register.json != inventory PROPOSED")
if S["HELD"] != {q["questId"] for q in blk["held"]}: bad("blockers.held != inventory HELD")
if S["BLOCKED"] != {q["questId"] for q in blk["blocked"]}: bad("blockers.blocked != inventory BLOCKED")
if S["SKIPPED-OVERLAP"] != {q["questId"] for q in blk["skippedOverlap"]}: bad("blockers.skippedOverlap != inventory SKIPPED-OVERLAP")
if reg["proposedCount"] != len(reg["proposedRegister"]): bad("register count")
e25d = {q["questId"]: q for q in load(ROOT / "data/original-client/quests/definitions-e25d.json")["quests"]}
listed = {q["questId"] for q in load(ROOT / "data/original-client/quests/playable.json")["quests"]}
for i in S["SKIPPED-OVERLAP"]:
    if i not in e25d: bad(f"{i}: skipped as overlap but not in definitions-e25d.json")
for i in S["PROPOSED"] | S["HELD"] | S["BLOCKED"]:
    if i in e25d: bad(f"{i}: now also defined in definitions-e25d.json (overlap)")
    if i in listed: bad(f"{i}: already in playable.json")

cs = (ROOT / "src/Reimagined.Runs/ClientQuests.cs").read_text(encoding="utf8")
served = set(re.findall(r'"([a-z-]+)"', re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}", cs).group(1)))
verify_snapshot(ROOT, reg, served, bad)
if reg["count"] or reg["reachable"] or reg["quests"]:
    bad("expected zero active registrations")
if inv["counts"]["byStatus"]["PROPOSED"] != len(EXPECTED_IDS):
    bad("proposed inventory count")
exp = load(ROOT / "data/original-client/quests/quest-exp.json")
def orig_exp(level, f):
    i = min(max(level, 1), len(exp["scaledQuestXp"])) - 1
    return f * exp["scaledQuestXp"][i] * exp["questExpModifier"][i] // 100

nfiles = nsc = nkill = 0
by_id = {q["questId"]: q for q in inv["quests"]}
for qid in ids:
    st = by_id[qid]["status"]
    if st == "SKIPPED-OVERLAP":
        if (HERE / f"{qid}.json").exists(): bad(f"{qid}: overlap quest must not have a definition file")
        continue
    p = HERE / f"{qid}.json"
    if not p.exists(): bad(f"{qid}: missing file"); continue
    nfiles += 1
    e = load(p)
    if e["schema"] != "e27-side-thanalan-quest/1" or e["questId"] != qid or e["status"] != st: bad(f"{qid}: header/status mismatch"); continue
    for pre in e["prerequisites"]:
        if pre.get("state") == "registered-by-this-lane" or (pre.get("state") == "proposed-by-this-lane") != (pre["questId"] in EXPECTED_IDS):
            bad(f"{qid}: invalid prerequisite proposal state")
    # extract
    x = ext.get(qid)
    if x:
        if (e["name"], e["level"], e["journalCategory"]) != (x["name"], x["requirements"]["classJobLevel"], x["journal"]["category"]): bad(f"{qid}: name/level/category differs from the extract")
        if e["issuer"]["id"] != x["issuer"]["id"]: bad(f"{qid}: issuer id differs")
        r = x["rewards"]
        if (e["rewards"]["gil"], e["rewards"]["expFactor"]) != (r["gil"], r["expFactor"]): bad(f"{qid}: gil/expFactor differ from the extract")
        if [(i["itemId"], i["count"]) for i in e["rewards"]["items"]] != [(i["itemId"], i["count"]) for i in r["items"]]: bad(f"{qid}: reward items differ")
        if [(i["itemId"], i["count"]) for i in e["rewards"]["optionalItems(choose one)"]] != [(i["itemId"], i["count"]) for i in r["optionalItems"]]: bad(f"{qid}: optional items differ")
        if e["rewards"]["originalExp"] != orig_exp(e["level"], e["rewards"]["expFactor"]): bad(f"{qid}: originalExp formula")
        if [p_["questId"] for p_ in e["prerequisites"]] != [p_["id"] for p_ in x["requirements"]["previousQuests"]]: bad(f"{qid}: prerequisites differ")
        for key, field in (("issuer", "issuer"), ("receiver", "target")):
            actor = e[key] or {}
            ref = x.get(field) or {}
            if actor.get("id") != ref.get("id") or (actor.get("kind") == "ENpcResident" and actor.get("name") != ref.get("name")):
                bad(f"{qid}: {key} mismatch")
        for key, field in (("items", "items"), ("optionalItems(choose one)", "optionalItems")):
            if [j["name"] for j in e["rewards"][key]] != [j["name"] for j in r[field]]:
                bad(f"{qid}: {field} name mismatch")
    d = e["definition"]
    if d is None:
        if not any(b["kind"] == "steps-not-typed" for b in e["blockers"]): bad(f"{qid}: no definition")
        continue
    if d["questId"] != qid or d["name"] != e["name"]: bad(f"{qid}: definition header")
    if d["sceneMapFile"] != f"e27-side-thanalan/scenes/{qid}.json": bad(f"{qid}: sceneMapFile")
    if (HERE / "scenes" / f"{qid}.json").exists():
        nsc += 1
        if load(HERE / "scenes" / f"{qid}.json")["questId"] != qid: bad(f"{qid}: scene map id")
    elif st in ("PROPOSED",) or st.startswith("HELD"): bad(f"{qid}: scene map missing")
    for s in d["steps"]:
        for k in s["kills"]:
            nkill += 1
            if x and k.get("bnpcNameId") and not any((n["bnpcNameId"], n["name"]) == (k["bnpcNameId"], k["name"])
                for enemy in x["enemies"] for n in enemy.get("bnpcNameCandidates", [])):
                bad(f"{qid}: kill name missing from local candidates")
    # proposed-only rules
    if st == "PROPOSED":
        if d["gates"]: bad(f"{qid}: proposed with open gates {d['gates']}")
        miss = set(d["capabilities"]) - served
        if miss: bad(f"{qid}: capabilities not served {sorted(miss)}")
        rs = {m["questId"]: m for m in reg["proposedRegister"]}[qid]
        if rs["capabilities"] != d["capabilities"]: bad(f"{qid}: register capabilities differ")
        if e["grandCompany"]: bad(f"{qid}: grand company requirement")
        if e["sideEffects"]["unlockParams"] or e["rewards"]["systemRewards"]: bad(f"{qid}: unlock side effects must be held, not proposed")
        if e["group"] in ("beast-tribe", "relic-weapon"): bad(f"{qid}: group {e['group']} must be held")
        if "event-enemies" in d["capabilities"]: bad(f"{qid}: event enemies not served")
        for s in d["steps"]:
            for k in s["kills"]:
                if not k["spawnTerritories"] or not k.get("counter"): bad(f"{qid}: kill {k['name']} has no spawn dataset territory or counter")
        for s in d["steps"]:
            if s["type"] in ("kill", "talk", "deliver-item") and not s["interactions"] and s["type"] != "kill": bad(f"{qid}: step {s['seq']} has no interaction")
        if not e["sceneConfidence"] or set(e["sceneConfidence"]) <= {"order-dp"}: bad(f"{qid}: only order-dp scene mapping")
        if "order-dp" in e["sceneConfidence"]: bad(f"{qid}: order-dp scene mapping inside a proposed quest")
    if st == "BLOCKED" and not e["blockers"]: bad(f"{qid}: blocked without a recorded blocker")
    for b in e["blockers"]:
        if b["kind"] == "kill-name-unbound" and "bnpcBaseId" not in b: bad(f"{qid}: kill-name blocker without base id")

# kill-area territory (proposed): the spawn dataset territories must contain a territory of the quest's ToDo areas or of its issuer
for q in reg["proposedRegister"]:
    if q["file"] != f"{q['questId']}.json" or q["questId"] not in EXPECTED_IDS:
        bad("invalid proposal file")
        continue
    e = load(HERE / f"{int(q['questId'])}.json")
    if not ext.get(q["questId"]): continue
    areas = {ld["territoryId"] for t in ext[q["questId"]]["objectives"]["todos"] for ld in t.get("levelDetails", [])} | {e["issuer"]["territoryId"]}
    for s in e["definition"]["steps"]:
        for k in s["kills"]:
            if not (set(k["spawnTerritories"]) & areas): bad(f"{q['questId']}: kill {k['name']} spawn territories {k['spawnTerritories']} miss the quest territories {sorted(areas)}")

# reachability claim
reg_ids = {q["questId"] for q in reg["proposedRegister"]}
def reach(i, memo={}):
    if i in memo: return memo[i]
    memo[i] = False
    pre = load(HERE / f"{i}.json")["prerequisites"]
    join = load(HERE / f"{i}.json")["prerequisiteJoin"]
    ok = [(p["questId"] in listed) or (p["questId"] in reg_ids and reach(p["questId"])) for p in pre]
    memo[i] = (not pre) or (any(ok) if join == "any" else all(ok)); return memo[i]
for q in reg["proposedRegister"]:
    if reach(q["questId"]) != q["reachableFromListedQuests"]: bad(f"{q['questId']}: reachability flag")
if reg["proposedReachable"] != sum(1 for q in reg["proposedRegister"] if q["reachableFromListedQuests"]): bad("reachable count")

print(f"quests {len(ids)} proposed {len(reg['proposedRegister'])} held {len(blk['held'])} blocked {len(blk['blocked'])} skipped {len(blk['skippedOverlap'])}; "
      f"files {nfiles} scene maps {nsc} kills {nkill}; local extracts only; active 0")
for n in notes: print("NOTE", n)
for m in errs[:60]: print("FAIL", m)
print("PASS" if not errs else f"FAIL ({len(errs)})")
sys.exit(1 if errs else 0)
