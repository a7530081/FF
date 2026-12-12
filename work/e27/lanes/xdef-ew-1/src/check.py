"""Checker for data/original-client/quests/e28-xdef-ew-1 (Endwalker main story slice 1, 39 quests).
Usage: python -I -B -X utf8 check.py [--root REPO] [--dir QUEST_DIR] [--npc-root TREE]  (TREE = a tree holding the blk-npcs-ew tables; default REPO)   exit 0 ok / 1 errors.
Read-only. Standard library only. Compares the definitions with data/story/msq/chain.json, data/story/quests/quests/<id>.json,
the served capability sets (event_flow.py / ClientQuests.cs) and, when present, data/original-client/npcs/<T>.json."""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARGS = sys.argv[1:]


def opt(name, default):
    return Path(ARGS[ARGS.index(name) + 1]) if name in ARGS else default


ROOT = opt("--root", HERE.parents[3]).resolve()
D = opt("--dir", HERE).resolve()
NPCROOT = opt("--npc-root", ROOT).resolve()
EXPANSION = "曉月之終途"
SIZES = [39, 39, 39, 38]
PINNED = {"structure", "join", "order-exact", "reference"}
OPEN_KINDS = {"scene-pin-open", "kill-name-open", "kill-target-open", "quest-battle-data", "npc-not-placed", "hand-over-item", "step-completion-open", "kill-placement-open", "duty-data"}
BOUND = {"bound-text-macro", "bound-journal-macro", "bound-reference-binding", "bound-reference-observation"}
err = []


def E(msg):
    err.append(msg)


def J(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


PLAYABLE_KINDS = set()
for _q in J(ROOT / "data/original-client/quests/playable.json")["quests"]:
    _p = ROOT / "data/story/scenes" / ("%d.json" % _q["questId"])
    if _p.is_file():
        PLAYABLE_KINDS |= {x["kind"] for sc_ in J(_p)["scenes"] for x in sc_["steps"]}
reg = J(D / "register.json")
chain = [q for q in J(ROOT / "data/story/msq/chain.json")["quests"] if q["expansion"] == EXPANSION]
if len(chain) != sum(SIZES):
    E(f"chain has {len(chain)} {EXPANSION} quests, expected {sum(SIZES)}")
ids = [q["id"] for q in chain][:SIZES[0]]
byid = {q["id"]: q for q in chain}
if reg["slice"]["ids"] != ids:
    E("register slice ids differ from the first 39 chain ids")
if [q["id"] for q in reg["quests"]] != ids:
    E("register quests[] order/ids differ from the chain order")
if reg.get("registered") or reg.get("enabled") or reg.get("live"):
    E("register must be inert (registered/enabled/live false)")
if reg["slice"].get("lastPosition") != SIZES[0] or reg["slice"].get("firstPosition") != 1:
    E("slice positions must be 1..39")
# served capabilities from the two code sites
ef = (ROOT / "work/original-client-run/event_flow.py").read_text(encoding="utf-8")
front = set(re.findall(r"'([a-z-]+)'", re.search(r"^SUPPORTED_CAPABILITIES = \{([^}]*)\}", ef, re.M).group(1)))
cs = (ROOT / "src/Reimagined.Runs/ClientQuests.cs").read_text(encoding="utf-8")
rules = set(re.findall(r'"([a-z-]+)"', re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}", cs).group(1)))
BASE = {"cutscene", "guild-join", "hand-over", "scene-zone-move"}
if not (BASE <= front and BASE <= rules and front <= rules and rules - front <= {"quest-var-sync"}):
    E("front and rules served capability sets differ beyond the switch-gated quest-var-sync")
front = BASE
if sorted(front) != reg["servedCapabilities"]:
    E("register servedCapabilities differ from the code")
served_idx = J(ROOT / "data/territories/served-index.json")["territories"]
served = {e["territoryId"] for e in served_idx.values() if isinstance(e.get("served"), str)}
open_total = 0
for qid in ids:
    f = D / f"{qid}.json"
    sf = D / "scenes" / f"{qid}.json"
    if not f.exists() or not sf.exists():
        E(f"{qid}: definition or scene map file missing")
        continue
    d, sc, ch = J(f), J(sf), byid[qid]
    story = J(ROOT / f"data/story/quests/quests/{qid}.json")
    if d["questId"] != qid or d["name"] != ch["name"] or d["name"] != story["name"]:
        E(f"{qid}: id/name differ from chain/story record")
    if d["level"] != ch["level"]:
        E(f"{qid}: level {d['level']} != chain {ch['level']}")
    if d["requirements"]["previous"] != ch["prev"]:
        E(f"{qid}: previous {d['requirements']['previous']} != chain {ch['prev']}")
    if d["chain"]["position"] != ids.index(qid) + 1:
        E(f"{qid}: chain position wrong")
    if d["issuer"]["enpcBaseId"] != ch["issuer"]["id"] or d["issuer"]["name"] != ch["issuer"]["name"]:
        E(f"{qid}: issuer differs from chain")
    if d["receiver"]["enpcBaseId"] != ch["target"]["id"] or d["receiver"]["name"] != ch["target"]["name"]:
        E(f"{qid}: receiver differs from chain")
    seqs = [s["seq"] for s in d["steps"]]
    if not seqs or seqs[0] != 0 or seqs[-1] != 255 or seqs != sorted(seqs, key=lambda v: (v == 255, v)) or len(set(seqs)) != len(seqs):
        E(f"{qid}: steps must be ascending, start at 0, end at 255: {seqs}")
    todo_n = sum(len(s["todos"]) for s in d["steps"])
    if todo_n != len(story["objectives"]["todos"]):
        E(f"{qid}: {todo_n} todos in steps, {len(story['objectives']['todos'])} in the story record")
    caps = set(d["capabilities"])
    if d["closedCapabilities"] != sorted(caps - front):
        E(f"{qid}: closedCapabilities != capabilities - served")
    if d["servedCapabilities"] != sorted(front):
        E(f"{qid}: servedCapabilities stale")
    for st in d["steps"]:
        if st["areaRows"] and st["type"] != "instance-entry" and "eobj-interact" not in caps:
            E(f"{qid}: step {st['seq']} has area rows (arrival) but the capability list lacks eobj-interact")
    lua_kinds = {x["kind"] for sc_ in J(ROOT / f"data/story/scenes/{qid}.json")["scenes"] for x in sc_["steps"]} - PLAYABLE_KINDS
    gk = [g for g in d["definition"]["gates"] if g["kind"] == "script-kind-unverified"]
    if (sorted(lua_kinds) or None) != (gk[0]["scriptKinds"] if gk else None):
        E(f"{qid}: script-kind-unverified gate {gk[0]['scriptKinds'] if gk else None} != recomputed {sorted(lua_kinds)}")
    sb_n = sum(1 for t in story["objectives"]["todos"] if t.get("standingBy"))
    sg = [g for g in d["definition"]["gates"] if g["kind"] == "standby-step"]
    if bool(sb_n) != bool(sg):
        E(f"{qid}: standby-step gate does not match the {sb_n} standingBy todos")
    open_items = d["definition"]["open"]
    if d["definition"]["openCount"] != len(open_items) or d["definition"]["complete"] != (not open_items):
        E(f"{qid}: definition openCount/complete inconsistent")
    for o in open_items:
        if o["kind"] not in OPEN_KINDS:
            E(f"{qid}: unknown open kind {o['kind']}")
    open_total += len(open_items)
    # scenes
    if sc["questId"] != qid:
        E(f"{qid}: scene map questId")
    cc = d["sceneDispatch"]["confidenceCounts"]
    n_dp = sum(1 for s in d["steps"] for i in s["interactions"] if not i["pinned"])
    n_open_pin = sum(1 for o in open_items if o["kind"] == "scene-pin-open" and "alignment is order-dp" in o["datum"])
    for s in d["steps"]:
        for i in s["interactions"]:
            if i["pinned"] != (i["confidence"] in PINNED):
                E(f"{qid} seq {s['seq']}: pinned flag inconsistent with confidence {i['confidence']}")
    if n_open_pin != n_dp:
        E(f"{qid}: {n_dp} unpinned interactions but {n_open_pin} scene-pin-open items")
    if sum(cc.values()) != sum(len(s["interactions"]) for s in d["steps"]):
        E(f"{qid}: confidenceCounts do not add up to the interactions")
    # npc claims
    for s in d["steps"]:
        for n in s["targetEnpc"]:
            st = n["npcTable"]["status"]
            if st == "ok":
                t = n["npcTable"]["territory"]
                p = NPCROOT / f"data/original-client/npcs/{t}.json"
                if p.exists():
                    tb = J(p)
                    iid = n["npcTable"].get("instanceId")
                    if not any(x["enpcBaseId"] == n["enpcBaseId"] and x.get("instanceId") == iid for x in tb["npcs"]):
                        E(f"{qid}: ENpc {n['enpcBaseId']} {n['name']} claimed placed in {t} instance {iid} but no such row in the table in the tree")
                if n["levelRow"] is not None and n["npcTable"].get("instanceId") != n["levelRow"]:
                    E(f"{qid}: ENpc {n['enpcBaseId']} Level row {n['levelRow']} != table instance {n['npcTable'].get('instanceId')}")
                if n["levelRow"] is None or n["territoryId"] is None or not n.get("position"):
                    E(f"{qid}: ENpc {n['enpcBaseId']} ok without territory/levelRow/position")
                if n["evidence"] != "client-sheet" and not str(n["evidence"]).startswith("INFERRED"):
                    E(f"{qid}: ENpc {n['enpcBaseId']} placement evidence label {n['evidence']!r}")
            elif not any(o["kind"] == "npc-not-placed" for o in open_items):
                E(f"{qid}: npc status {st} without npc-not-placed open item")
        for fa in s.get("followAreas", []):
            if not fa["completedByInteraction"] and not any(o["kind"] == "step-completion-open" and o.get("sequence") == s["seq"] and o.get("todoIndex") == fa["todoIndex"] for o in open_items):
                E(f"{qid}: follow-area step {s['seq']} todo {fa['todoIndex']} without a completing interaction and without step-completion-open item")
            for ci in fa["completedByInteraction"]:
                if not any(i["actorId"] == ci["actorId"] and i["completesStep"] for i in s["interactions"]):
                    E(f"{qid}: follow-area step {s['seq']} names a completing interaction that is not in the step")
        if s["type"] == "unknown" and not any(o["kind"] == "step-completion-open" and o.get("sequence") == s["seq"] for o in open_items):
            E(f"{qid}: unknown-type step {s['seq']} without step-completion-open item")
        for k in s["kills"]:
            if not k["placement"]["levelRows"] and not any(o["kind"] == "kill-placement-open" and o.get("bnpcBaseId") == k["bnpcBaseId"] for o in open_items):
                E(f"{qid}: kill {k['bnpcBaseId']} without Level row and without kill-placement-open item")
            if k["nameStatus"] in BOUND:
                if len(k["names"]) != 1 or not k["names"][0].get("name") or not k["names"][0].get("bnpcNameId"):
                    E(f"{qid}: bound kill {k['bnpcBaseId']} without exactly one named BNpcName")
            elif not any(o["kind"] == "kill-name-open" and o.get("bnpcBaseId") == k["bnpcBaseId"] for o in open_items):
                E(f"{qid}: unbound kill {k['bnpcBaseId']} has no kill-name-open item")
    # gates
    zg = [g for g in d["definition"]["gates"] if g["kind"] == "zone-not-served"]
    for g in zg:
        if g["territoryId"] in served:
            E(f"{qid}: gate for territory {g['territoryId']} that is served")
    want = sorted(t for t in d["territories"]["all"] if t not in served)
    if want != sorted(g["territoryId"] for g in zg):
        E(f"{qid}: gates differ from unserved territories")
    for b in d["instances"]["questBattles"]:
        if not b["dataFilePresent"] and not any(o["kind"] == "quest-battle-data" for o in open_items):
            E(f"{qid}: quest battle {b['questBattleId']} without data file and no open item")
        if (ROOT / b["dataFile"]).exists() != b["dataFilePresent"]:
            E(f"{qid}: dataFilePresent stale for QB {b['questBattleId']}")
if reg["totals"]["openItems"] != open_total:
    E("register totals.openItems wrong")
if reg["totals"]["quests"] != len(ids):
    E("register totals.quests wrong")
# joins
for q, prev in reg["slice"]["joins"].items():
    if byid[int(q)]["prev"] != prev:
        E(f"join {q} differs from chain")
# inertness
for base in ("src", "work/original-client-run"):
    for p in (ROOT / base).rglob("*"):
        if p.suffix in (".cs", ".py", ".json", ".csproj") and p.is_file() and "bin" not in p.parts and "obj" not in p.parts:
            try:
                if "e28-xdef-ew-1" in p.read_text(encoding="utf-8", errors="ignore"):
                    E(f"inert folder referenced from {p.relative_to(ROOT)}")
            except OSError:
                pass
print("quests", len(ids), "open items", open_total, "errors", len(err))
for e in err[:60]:
    print("ERROR", e)
sys.exit(1 if err else 0)
