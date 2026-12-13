"""Checker for the e27-job-PLD lane files. Run: python -I -B -X utf8 check_job_pld.py [--root <repo root>] [--negative-tests]
Verifies (engineering checks only, nothing is run in client or server): files agree with their source rows, names are verbatim,
blockers equal the capability gap against the front's served set, and register.json lists only quests that really need nothing more."""
import json, sys, re, hashlib
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[sys.argv.index("--root") + 1]).resolve() if "--root" in sys.argv else HERE.parents[3]
Q = ROOT / "data/original-client/quests"
IDS = [65799, 65800, 65801, 66591, 66592, 66593, 66594, 66595, 66596, 66656, 67568]
ALREADY_LISTED = {66595}   # in playable.json at tier D (capabilities not served, so not reachable); lane file kept as inventory, not registered
errs = []
def bad(m): errs.append(m)
def load(p): return json.loads(p.read_bytes())
cls = {q["questId"]: q for q in load(Q / "class-GLA-PLD.json")["quests"]}
defs = {q["questId"]: q for q in load(Q / "definitions-e25d.json")["quests"]}
playable = {q["questId"] for q in load(Q / "playable.json")["quests"]}
py = re.search(r"SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", (ROOT / "work/original-client-run/event_flow.py").read_text(encoding="utf8"))
cs = re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>[^{]*\{([^}]*)\}", (ROOT / "src/Reimagined.Runs/ClientQuests.cs").read_text(encoding="utf8"))
served_py = set(re.findall(r"'([a-z-]+)'", py.group(1))) if py else set()
served_cs = set(re.findall(r'"([a-z-]+)"', cs.group(1))) if cs else set()
if not served_py or not served_cs: bad("cannot parse served capability sets")
if served_py != served_cs: bad("front and rules capability lists disagree")
served = served_py & served_cs   # a quest is only servable if BOTH the front and the rules side serve each capability
locked = {a["action"]: a for a in load(ROOT / "evidence/jobs/quest-locked-actions.json")["jobs"]["PLD"]}
files = {}
for q in IDS:
    p = HERE / f"{q}.json"
    if not p.exists(): bad(f"missing {p.name}"); continue
    e = files[q] = load(p)
    c, d = cls[q], defs[q]
    if e["questId"] != q or e["name"] != c["name"] or e["level"] != c["level"]: bad(f"{q}: id/name/level differ from class-GLA-PLD.json")
    if e["definition"]["name"] != c["name"]: bad(f"{q}: definition name not verbatim")
    if e["definition"] != d: bad(f"{q}: embedded definition differs from definitions-e25d.json (source drifted: regenerate)")
    if e["definitionSha256"] != hashlib.sha256(json.dumps(d, ensure_ascii=False, sort_keys=True).encode("utf8")).hexdigest(): bad(f"{q}: sha mismatch")
    if sorted(e["blockers"]["capabilitiesNotServedByFront"]) != sorted(set(d["capabilities"]) - served): bad(f"{q}: blockers differ from capability gap against served {sorted(served)}")
    for k in e["blockers"]["capabilitiesNotServedByFront"]:
        if k not in e["blockers"]["needs"]: bad(f"{q}: no need text for {k}")
    for a in c["rewards"]["unlocks"]:
        if a["kind"] == "action" and a["name"] != (e["inventory"]["rewards"]["action"] or {}).get("name"): bad(f"{q}: reward action name differs")
    act = (e["inventory"]["rewards"]["action"] or {}).get("id")
    if act is not None and act in locked and locked[act]["quest"] != q: bad(f"{q}: action {act} is locked by quest {locked[act]['quest']} in quest-locked-actions.json")
    for a in e["inventory"]["jobQuest"]:
        for u in a["unlockActions"]:
            if u["id"] in locked and locked[u["id"]]["quest"] != q: bad(f"{q}: unlock action {u['id']} lock quest differs")
    prev = [x["id"] for x in e["inventory"]["previous"]]
    if prev != d["requirements"]["previous"]: bad(f"{q}: previous list differs between class file and definition")
    if q in playable and q not in ALREADY_LISTED: bad(f"{q}: already in playable.json (lane files would duplicate it)")
if files:
    if not any(a.get("unlocksJob") == "PLD" for a in files[66591]["inventory"]["jobQuest"]): bad("66591 must be the PLD unlock quest")
    for q in IDS:
        if q != 66591 and any(a.get("unlocksJob") for a in files[q]["inventory"]["jobQuest"]): bad(f"{q}: unexpected job unlock")
    if 65801 not in [x["id"] for x in files[66591]["inventory"]["previous"]]: bad("66591 previous must include 65801")
reg = load(HERE / "register.json")
if sorted(reg["frontServedCapabilities"]) != sorted(served): bad(f"register.json served set {reg['frontServedCapabilities']} != parsed {sorted(served)}")
for r in reg["register"]:
    q = r["questId"]; d = defs.get(q)
    if q not in files: bad(f"register {q}: no file"); continue
    if set(d["capabilities"]) - served: bad(f"register {q}: needs capabilities {sorted(set(d['capabilities']) - served)}")
    if d["gates"]: bad(f"register {q}: open gates {d['gates']}")
    if not d.get("clientEvidenceComplete", False) and d["sceneDispatch"] not in ("structure", "join", "reference", "order-exact"): bad(f"register {q}: scene dispatch {d['sceneDispatch']}")
    for p in d["requirements"]["previous"]:
        if p not in playable and p not in {x["questId"] for x in reg["register"]}: bad(f"register {q}: previous {p} neither playable nor registered")
held = {h["questId"] for h in reg["held"]}; regd = {r["questId"] for r in reg["register"]}
if held | regd != set(IDS) or held & regd: bad("register/held must partition the 11 quests")
for h in reg["held"]:
    d = defs[h["questId"]]
    if h["missingCapabilities"] != sorted(set(d["capabilities"]) - served) or h["gates"] != d["gates"]: bad(f"held {h['questId']}: stale")

def inventory_errors(register, rows):
    issues = []
    if register.get("register") != []:
        issues.append("nonempty registration")
    if sorted(register["frontServedCapabilities"]) != sorted(served):
        issues.append("stale capabilities")
    if sorted(h["questId"] for h in register["held"]) != sorted(IDS):
        issues.append("held membership")
    for h in register["held"]:
        q = h["questId"]
        if q not in rows or q not in IDS:
            issues.append("unknown inventory")
            continue
        source = defs[q]
        blocked = rows[q]["blockers"]
        missing = sorted(set(source["capabilities"]) - served)
        battles = [b["questBattleId"] for b in source.get("questBattles", [])]
        if battles != [b["questBattleId"] for b in cls[q].get("questBattles", [])]:
            issues.append(f"{q}: battle list differs from class sheet")
        if h.get("unverifiedQuestBattles") != battles or blocked.get("unverifiedQuestBattles") != battles:
            issues.append(f"{q}: unverified battles changed")
        if h["missingCapabilities"] != missing or blocked["capabilitiesNotServedByFront"] != missing:
            issues.append(f"{q}: capability drift")
        if blocked["definitionGates"] != source["gates"] or h["gates"] != source["gates"]:
            issues.append(f"{q}: gate drift")
        if not (missing or source["gates"] or battles):
            issues.append(f"{q}: no reason to hold")
    return issues


def test_inventory():
    from copy import deepcopy
    q = next(q for q in IDS if defs[q].get("questBattles"))
    for name in ("registration", "front", "duplicate", "held-battle", "row-battle", "gates", "missing"):
        testreg, rows = deepcopy(reg), deepcopy(files)
        h = next(h for h in testreg["held"] if h["questId"] == q)
        if name == "registration":
            testreg["register"].append({"questId": q})
        elif name == "front":
            testreg["frontServedCapabilities"].remove("quest-battle")
        elif name == "duplicate":
            testreg["held"].append(h)
        elif name == "held-battle":
            h["unverifiedQuestBattles"] = []
        elif name == "row-battle":
            rows[q]["blockers"]["unverifiedQuestBattles"] = []
        elif name == "gates":
            h["gates"].append("unexpected")
        else:
            h["missingCapabilities"].append("quest-battle")
        if not inventory_errors(testreg, rows):
            bad(f"mutation accepted: {name}")
    print("negative inventory cases: 7")


for issue in inventory_errors(reg, files):
    bad(issue)
if "--negative-tests" in sys.argv and not errs:
    test_inventory()

print("served (front AND rules):", sorted(served), "| files:", len(files), "| registered:", len(regd), "| held:", len(held))
for e in errs: print("FAIL", e)
print("RESULT", "FAIL %d" % len(errs) if errs else "PASS")
sys.exit(1 if errs else 0)
