"""Checker for data/original-client/quests/e27-side-thanalan (lane side-thanalan). Engineering checks only; nothing is run in the client or server.

Run from the repo root:  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/quests/e27-side-thanalan/check_side_thanalan.py
Options: --root <repo root>  --no-sheets (skip the TC sheet re-reads)  --allow-drift (selection / overlap drift is reported, not an error)
Checks: (1) the selection is recomputed from data/story/quests/quests and equals inventory.json; (2) every quest is in exactly one of
register / held / blocked / skippedOverlap; (3) names, levels, categories, issuer/receiver ids are equal to the extract and (sheets) the
ENpcResident / BNpcName / Item names are verbatim TC; (4) rewards equal the Quest sheet (GilReward, ExpFactor, Reward[i], ItemCountReward[i],
OptionalItemReward[i]) and originalExp equals the formula over quest-exp.json; (5) registered quests: no open gate, every capability served by
ClientQuests.FrontServedCapabilities, not in definitions-e25d.json, every kill's spawn territory contains its area territory, scene map present.
"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[sys.argv.index("--root") + 1]).resolve() if "--root" in sys.argv else HERE.parents[3]
NOSHEETS = "--no-sheets" in sys.argv
DRIFT = "--allow-drift" in sys.argv
errs, notes = [], []
def bad(m): errs.append(m)
def note(m): notes.append(m)
def load(p): return json.load(open(p, encoding="utf8"))

reg = load(HERE / "register.json"); blk = load(HERE / "blockers.json"); inv = load(HERE / "inventory.json")
ids = [q["questId"] for q in inv["quests"]]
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
        (note if DRIFT else bad)(f"selection drift: only now {sorted(set(now) - set(ids))[:10]}, only inventory {sorted(set(ids) - set(now))[:10]}")
else:
    note("data/story/quests/quests missing: selection and rewards not re-derived")

# ---- (2) partition
S = {"REGISTERED": set(), "HELD": set(), "BLOCKED": set(), "SKIPPED-OVERLAP": set()}
for q in inv["quests"]:
    S["HELD" if q["status"].startswith("HELD") else q["status"]].add(q["questId"])
if S["REGISTERED"] != {q["questId"] for q in reg["quests"]}: bad("register.json != inventory REGISTERED")
if S["HELD"] != {q["questId"] for q in blk["held"]}: bad("blockers.held != inventory HELD")
if S["BLOCKED"] != {q["questId"] for q in blk["blocked"]}: bad("blockers.blocked != inventory BLOCKED")
if S["SKIPPED-OVERLAP"] != {q["questId"] for q in blk["skippedOverlap"]}: bad("blockers.skippedOverlap != inventory SKIPPED-OVERLAP")
if reg["count"] != len(reg["quests"]): bad("register count")
e25d = {q["questId"]: q for q in load(ROOT / "data/original-client/quests/definitions-e25d.json")["quests"]}
listed = {q["questId"] for q in load(ROOT / "data/original-client/quests/playable.json")["quests"]}
for i in S["SKIPPED-OVERLAP"]:
    if i not in e25d: bad(f"{i}: skipped as overlap but not in definitions-e25d.json")
for i in S["REGISTERED"] | S["HELD"] | S["BLOCKED"]:
    if i in e25d and not DRIFT: bad(f"{i}: now also defined in definitions-e25d.json (overlap)")
    if i in listed: bad(f"{i}: already in playable.json")

cs = (ROOT / "src/Reimagined.Runs/ClientQuests.cs").read_text(encoding="utf8")
served = set(re.findall(r'"([a-z-]+)"', re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}", cs).group(1)))
if set(reg["servedCapabilities"]) != served:
    (note if DRIFT else bad)(f"served capability set changed: register {reg['servedCapabilities']} vs now {sorted(served)}")

# ---- sheets
enpc = bnn = item = quest_sheet = None
if not NOSHEETS:
    try:
        sys.path.insert(0, str(ROOT / "work/quest-data"))
        import common as C   # noqa: E402  (read-only sheet loaders)
        quest_sheet = C.rd("Quest"); enpc = C.rd("ENpcResident"); bnn = C.rd("BNpcName", schema=False, want={"Column0"})
        item = C.rd("Item", schema=False, want={"Column9"})
    except Exception as e:  # noqa: BLE001
        note(f"sheets not readable here ({e!r}); sheet checks skipped")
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
    # sheets
    if quest_sheet is not None:
        row = quest_sheet.get(qid)
        if not row: bad(f"{qid}: not in Quest sheet")
        else:
            if row["Name"] != e["name"]: bad(f"{qid}: Quest sheet name {row['Name']!r}")
            if row["GilReward"] != e["rewards"]["gil"] or row["ExpFactor"] != e["rewards"]["expFactor"]: bad(f"{qid}: gil/expFactor differ from the Quest sheet")
            si = [(row[f"Reward[{k}]"], row[f"ItemCountReward[{k}]"]) for k in range(7) if row.get(f"Reward[{k}]")]
            if si != [(i["itemId"], i["count"]) for i in e["rewards"]["items"]]: bad(f"{qid}: reward items differ from the Quest sheet {si}")
            so = [(row[f"OptionalItemReward[{k}]"], row[f"OptionalItemCountReward[{k}]"]) for k in range(5) if row.get(f"OptionalItemReward[{k}]")]
            if so != [(i["itemId"], i["count"]) for i in e["rewards"]["optionalItems(choose one)"]]: bad(f"{qid}: optional items differ from the Quest sheet {so}")
            if row["IssuerStart"] != e["issuer"]["id"] or row["TargetEnd"] != (e["receiver"] or {}).get("id"): bad(f"{qid}: issuer/receiver ids differ from the Quest sheet")
            if row["ClassJobLevel[0]"] != e["level"]: bad(f"{qid}: level differs from the Quest sheet")
        for who in ("issuer", "receiver"):
            a = e[who]
            if a and a.get("id") and a.get("kind") == "ENpcResident" and enpc is not None and enpc.get(a["id"], {}).get("Singular") != a["name"]: bad(f"{qid}: {who} name {a['name']!r} is not the ENpcResident row text")
        if item is not None:
            for i in e["rewards"]["items"] + e["rewards"]["optionalItems(choose one)"]:
                if item.get(i["itemId"], {}).get("Column9") != i["name"]: bad(f"{qid}: item {i['itemId']} name {i['name']!r} is not the Item sheet text")
    d = e["definition"]
    if d is None:
        if not any(b["kind"] == "steps-not-typed" for b in e["blockers"]): bad(f"{qid}: no definition")
        continue
    if d["questId"] != qid or d["name"] != e["name"]: bad(f"{qid}: definition header")
    if d["sceneMapFile"] != f"e27-side-thanalan/scenes/{qid}.json": bad(f"{qid}: sceneMapFile")
    if (HERE / "scenes" / f"{qid}.json").exists():
        nsc += 1
        if load(HERE / "scenes" / f"{qid}.json")["questId"] != qid: bad(f"{qid}: scene map id")
    elif st in ("REGISTERED",) or st.startswith("HELD"): bad(f"{qid}: scene map missing")
    for s in d["steps"]:
        for k in s["kills"]:
            nkill += 1
            if bnn is not None and k.get("bnpcNameId") and bnn.get(k["bnpcNameId"], {}).get("Column0") != k["name"]: bad(f"{qid}: kill name {k['name']!r} is not BNpcName {k['bnpcNameId']}")
    # registered-only rules
    if st == "REGISTERED":
        if d["gates"]: bad(f"{qid}: registered with open gates {d['gates']}")
        miss = set(d["capabilities"]) - served
        if miss: bad(f"{qid}: capabilities not served {sorted(miss)}")
        rs = {m["questId"]: m for m in reg["quests"]}[qid]
        if rs["capabilities"] != d["capabilities"]: bad(f"{qid}: register capabilities differ")
        if e["grandCompany"]: bad(f"{qid}: grand company requirement")
        if e["sideEffects"]["unlockParams"] or e["rewards"]["systemRewards"]: bad(f"{qid}: unlock side effects must be held, not registered")
        if e["group"] in ("beast-tribe", "relic-weapon"): bad(f"{qid}: group {e['group']} must be held")
        if "event-enemies" in d["capabilities"]: bad(f"{qid}: event enemies not served")
        for s in d["steps"]:
            for k in s["kills"]:
                if not k["spawnTerritories"] or not k.get("counter"): bad(f"{qid}: kill {k['name']} has no spawn dataset territory or counter")
        for s in d["steps"]:
            if s["type"] in ("kill", "talk", "deliver-item") and not s["interactions"] and s["type"] != "kill": bad(f"{qid}: step {s['seq']} has no interaction")
        if not e["sceneConfidence"] or set(e["sceneConfidence"]) <= {"order-dp"}: bad(f"{qid}: only order-dp scene mapping")
        if "order-dp" in e["sceneConfidence"]: bad(f"{qid}: order-dp scene mapping inside a registered quest")
    if st == "BLOCKED" and not e["blockers"]: bad(f"{qid}: blocked without a recorded blocker")
    for b in e["blockers"]:
        if b["kind"] == "kill-name-unbound" and "bnpcBaseId" not in b: bad(f"{qid}: kill-name blocker without base id")

# kill-area territory (registered): the spawn dataset territories must contain a territory of the quest's ToDo areas or of its issuer
for q in reg["quests"]:
    e = load(HERE / q["file"])
    if not ext.get(q["questId"]): continue
    areas = {ld["territoryId"] for t in ext[q["questId"]]["objectives"]["todos"] for ld in t.get("levelDetails", [])} | {e["issuer"]["territoryId"]}
    for s in e["definition"]["steps"]:
        for k in s["kills"]:
            if not (set(k["spawnTerritories"]) & areas): bad(f"{q['questId']}: kill {k['name']} spawn territories {k['spawnTerritories']} miss the quest territories {sorted(areas)}")

# reachability claim
reg_ids = {q["questId"] for q in reg["quests"]}
def reach(i, memo={}):
    if i in memo: return memo[i]
    memo[i] = False
    pre = load(HERE / f"{i}.json")["prerequisites"]
    join = load(HERE / f"{i}.json")["prerequisiteJoin"]
    ok = [(p["questId"] in listed) or (p["questId"] in reg_ids and reach(p["questId"])) for p in pre]
    memo[i] = (not pre) or (any(ok) if join == "any" else all(ok)); return memo[i]
for q in reg["quests"]:
    if reach(q["questId"]) != q["reachableFromListedQuests"]: bad(f"{q['questId']}: reachability flag")
if reg["reachable"] != sum(1 for q in reg["quests"] if q["reachableFromListedQuests"]): bad("reachable count")

print(f"quests {len(ids)} registered {len(reg['quests'])} held {len(blk['held'])} blocked {len(blk['blocked'])} skipped {len(blk['skippedOverlap'])}; "
      f"files {nfiles} scene maps {nsc} kills {nkill}; sheets {'checked' if quest_sheet is not None else 'skipped'}")
for n in notes: print("NOTE", n)
for m in errs[:60]: print("FAIL", m)
print("PASS" if not errs else f"FAIL ({len(errs)})")
sys.exit(1 if errs else 0)
