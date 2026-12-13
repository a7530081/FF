"""Lane x-sb-3 builder (E27): Stormblood (紅蓮) main scenario, slice 3 of 4. Read-only on the repo; writes only into <out dir>.

Run (cwd does not matter):
  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 build_x_sb_3.py <repo root> <out dir>
<out dir> normally is <repo root>/data/original-client/quests/e27-x-sb-3 (this file's own folder); the patch ships its output.

What it does (same method as work/e26/plan/msq-c.md and the sibling lanes x-sb-1/x-sb-2):
  1. Order: Quest rows of the installed TC sheet with JournalGenre 6 (紅蓮解放者) or 7 (解放戰爭戰後), Expansion 2, topologically ordered
     on PreviousQuest[0..2] (join all/any from data/story records), ties by ScenarioTree order key. 4 consecutive slices of ceil(n/4);
     this lane = slice 3.
  2. Per-quest record: the repo's own generator (work/quest-data/build_quest_steps.build_record) and scene mapper
     (work/lane-scenes/build_scenes.build_one). Nothing is written by them.
  3. Gate verdict: the E25-D builder's own overlay/evaluate/plan (work/e25d/tools/build_playable_e25d.py, its source is exec'd up to the
     list loop; nothing is written). A quest gets a definition file only if every gate it fails is one of: level > 50, ENpc missing from
     data/original-client/npcs (= territory not served). Anything else (untyped step, unserved capability, no/order-dp-only scene map,
     kill binding, quest battle, duty) stays OPEN with the exact blocker in register.json notRegistered.
  4. Writes register.json, inventory.json, <id>.json, scenes/<id>.json.
"""
import json, sys, re, glob, os, math, collections
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / 'work/codex/takeover3/sb-audit'))
from sb_profile import STATIC, OPT_IN, defaults, exd_path


ROOT = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "work/quest-data"))
sys.path.insert(0, str(ROOT / "work/lane-scenes"))
import common as C  # noqa: E402
C.EXD = exd_path()
import build_quest_steps as B  # noqa: E402
import build_scenes as BS  # noqa: E402
import scene_mapper as M  # noqa: E402
import sapphire_ref as SR  # noqa: E402

LANE = "x-sb-3"
E25D = ROOT / "work/e25d/tools/build_playable_e25d.py"
_src = open(E25D, encoding="utf-8").read()
_src = _src[:_src.index("playable, blocked, DEFS = [], [], []")]
_src = _src.replace("HERE = Path(__file__).resolve().parent", "HERE = Path(%r)" % str(E25D.parent)).replace("OUT.mkdir(parents=True, exist_ok=True)", "pass")
_ns = {"__name__": "e25d_lib", "__file__": str(E25D)}
_argv = sys.argv
sys.argv = ["e25d", str(OUT / "_unused")]
exec(compile(_src, str(E25D), "exec"), _ns)
sys.argv = _argv
assert _ns["FRONT_SERVED"] == STATIC, _ns["FRONT_SERVED"]
GENRES = {6: "紅蓮解放者", 7: "解放戰爭戰後"}
EOBJ_TYPES = {"interact-eobj", "wait-at-location", "investigate", "enter-area"}


def jl(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


# ------------------------------------------------------------------ order
qsheet = C.rd("Quest", want={"Name", "ClassJobLevel[0]", "JournalGenre", "PreviousQuest[0]", "PreviousQuest[1]", "PreviousQuest[2]", "Expansion"})
story = {}
for f in glob.glob(str(ROOT / "data/story/quests/quests/*.json")):
    d = jl(f)
    story[d["id"]] = d
msq = {k: v for k, v in qsheet.items() if v["JournalGenre"] in GENRES and v["Expansion"] == 2 and v["Name"]}
prev = {k: [p for p in (v["PreviousQuest[0]"], v["PreviousQuest[1]"], v["PreviousQuest[2]"]) if p] for k, v in msq.items()}
join = {k: story[k]["requirements"]["previousQuestJoinMeaning"] for k in msq}
okey = {k: story[k]["scenarioTree"]["orderKey"] for k in msq}
order, placed = [], set()
pend = sorted(msq, key=lambda k: okey[k])
while pend:
    for k in pend:
        ps = [p for p in prev[k] if p in msq]
        if all(p in placed for p in ps) or (join[k] == "any" and any(p in placed for p in ps)):
            order.append(k); placed.add(k); pend.remove(k); break
    else:
        raise SystemExit("order: cycle")
assert all(okey[a] < okey[b] for a, b in zip(order, order[1:])), "topological order disagrees with ScenarioTree order key"
N = len(order)
SIZE = math.ceil(N / 4)
slice_ids = order[2 * SIZE:3 * SIZE]

# ------------------------------------------------------------------ served sets
served_terr = sorted(defaults(ROOT))
cs = open(ROOT / "src/Reimagined.Runs/ClientQuests.cs", encoding="utf-8").read()
served_caps = sorted(set(re.findall(r'"([a-z-]+)"', re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}", cs).group(1))))
ef = open(ROOT / "work/original-client-run/event_flow.py", encoding="utf-8").read()
front_caps = sorted(set(re.findall(r"'([a-z-]+)'", re.search(r"^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", ef, re.M).group(1))))
assert served_caps == front_caps, (served_caps, front_caps)
npc_base_terr = collections.defaultdict(set)
for f in glob.glob(str(ROOT / "data/original-client/npcs/*.json")):
    d = jl(f)
    for n in d["npcs"]:
        npc_base_terr[n["enpcBaseId"]].add(d["territory"])
qb_files = {int(Path(f).stem) for f in glob.glob(str(ROOT / "data/original-client/quest-battles/*.json")) if Path(f).stem.isdigit()}
cfc_files = {int(Path(f).stem.split("-")[1]) for f in glob.glob(str(ROOT / "data/original-client/duties/cfc-*.json"))}
scene_maps = {int(Path(f).stem) for f in glob.glob(str(ROOT / "data/original-client/quests/scenes/*.json")) if Path(f).stem.isdigit()}

# ------------------------------------------------------------------ records + scene maps (repo generators, read-only)
ctx = B.load_ctx()
by = SR.load_methods()
recs, smaps = {}, {}
for q in slice_ids:
    recs[q] = B.build_record(ctx, q, [{"group": "msq", "name": "stormblood"}], None)
    smaps[q] = BS.build_one(str(q), recs[q], M.load_scene(q), by, None)

tt = C.rd("TerritoryType", want={"Name", "Bg", "PlaceName", "TerritoryIntendedUse", "QuestBattle", "ContentFinderCondition"})
pn = C.rd("PlaceName", schema=False, want={"Column0"})
qbs = C.rd("QuestBattle")
enpc = C.rd("ENpcResident", want={"Singular"})
eobjn = C.rd("EObjName", schema=False, want={"Column0"})


def actor(a):
    o = {"kind": a.get("kind"), "id": a.get("id"), "name": a.get("name"), "role": a.get("role")}
    if a.get("territoryId"):
        o["territoryId"] = a["territoryId"]
    if a.get("levelId"):
        o["levelRow"] = a["levelId"]
    return o


terr_use = collections.defaultdict(lambda: {"quests": set(), "uses": set()})
inventory = []
not_registered = []
for pos, q in enumerate(slice_ids, 2 * SIZE + 1):
    r, sd, st_rec = recs[q], smaps[q], story[q]
    terr = {}

    def addt(t, use):
        if t:
            terr.setdefault(t, set()).add(use)

    for role in ("issuer", "receiver"):
        if r.get(role):
            addt(r[role].get("territoryId"), role)
    steps, caps, blockers = [], set(), []
    for s in r["steps"]:
        if s.get("seq") is None:
            continue
        tg = [actor(a) for a in s.get("actors", []) if a.get("role") in ("issuer", "target", "area-target") or a.get("kind") in ("EObj", "special")]
        for a in s.get("actors", []):
            if a.get("role") in ("issuer", "target", "area-target") and a.get("territoryId"):
                addt(a["territoryId"], "step-target")
        for t in s.get("todos", []):
            for ar in t.get("areaLevelRows") or []:
                addt(ar.get("territoryId"), "todo-area")
        row = {"seq": s["seq"], "type": s["type"], "alsoTypes": s.get("alsoTypes") or [], "typeEvidence": (s.get("evidence") or {}).get("type"),
               "todos": [{"index": t["todoIndex"], "text": t.get("text"), "qty": t.get("qty")} for t in s.get("todos", [])],
               "targets": tg, "presentActors": sum(1 for a in s.get("actors", []) if a.get("role") == "present")}
        if s.get("kill"):
            row["kills"] = [{"bnpcBaseId": k.get("bnpcBaseId"), "todoIndex": k.get("todoIndex"), "layoutLevelRow": k.get("layoutLevelRow"),
                             "conditionType": (k.get("rawListenerRows") or [{}])[0].get("conditionType"),
                             "conditionValue": (k.get("rawListenerRows") or [{}])[0].get("conditionValue"),
                             "displayName": "OPEN"} for k in s["kill"]]
        if s["type"] == "unknown":
            row["rawListeners"] = [l for l in r["listenerParamsRaw"] if l.get("actorSpawnSeq") == s["seq"] or l["listener"] in {a.get("id") for a in s.get("actors", [])}]
            blockers.append({"kind": "untyped-step", "seq": s["seq"], "detail": s.get("typeWhy")})
        steps.append(row)
        if s["type"] in EOBJ_TYPES:
            caps.add("eobj-interact")
        if s["type"] == "use-emote":
            caps.add("emote")
        if s["type"] == "attune-aetheryte":
            caps.add("attune")
        if s["type"] == "instance-entry":
            caps.add("instance-duty")
        if s["type"] == "use-action-at-location":
            caps.add("use-action")
        if s["type"] == "deliver-item" or "deliver-item" in (s.get("alsoTypes") or []):
            caps.add("hand-over")
        if s["type"] == "quest-battle":
            caps.add("quest-battle")
        if s["type"] == "kill" or s.get("kill"):
            caps.add("event-enemies" if any(k.get("todoIndex") == 255 for k in s.get("kill") or []) else "kill")
    for tp in st_rec["content"]["territoryParams"]:
        addt(tp["territoryId"], "territory-param " + tp["instruction"])
    qbl = []
    for b in r["questBattles"]:
        caps.add("quest-battle")
        row = qbs.get(b["questBattleId"])
        qbl.append({"questBattleId": b["questBattleId"], "instruction": b.get("instruction"), "territoryIds": b.get("territoryIds"),
                    "sheetRow": row is not None, "linkedQuest": b.get("linkedQuest"), "servedFile": b["questBattleId"] in qb_files})
        for t in b.get("territoryIds") or []:
            addt(t, "quest-battle %d" % b["questBattleId"])
        if row is None:
            blockers.append({"kind": "data-open", "detail": "QUESTBATTLE0 value %d is not a QuestBattle sheet row (MEASURED: QuestBattle row %d absent); what the value names is OPEN" % (b["questBattleId"], b["questBattleId"])})
        if b["questBattleId"] not in qb_files:
            blockers.append({"kind": "quest-battle-data", "detail": "no data/original-client/quest-battles/%d.json" % b["questBattleId"]})
    inst = []
    for i in r.get("instances") or []:
        caps.add("instance-duty")
        inst.append({"cfcId": i.get("cfcId"), "instanceContentId": i.get("instanceContentId"), "name": i.get("name"), "territoryId": i.get("territoryId"),
                     "contentType": i.get("contentType"), "levelRequired": i.get("levelRequired"), "servedFile": i.get("cfcId") in cfc_files, "bosses": "OPEN"})
        addt(i.get("territoryId"), "instance cfc %s" % i.get("cfcId"))
        if i.get("cfcId") not in cfc_files:
            blockers.append({"kind": "duty-data", "detail": "no data/original-client/duties/cfc-%s.json (boss BNpcName/placement OPEN)" % i.get("cfcId")})
    for m in sd["interactions"]:
        if m["completesStep"] or m["sequence"] in (0, 255):
            if m["hasCutscene"]:
                caps.add("cutscene")
            if m["needsFadeOrZoneMove"]:
                caps.add("scene-zone-move")
    unserved_caps = sorted(caps - (set(served_caps) - OPT_IN) - {"kill"})
    if "kill" in caps:
        blockers.append({"kind": "kill-binding", "detail": "kill target BNpcName/spawn group not bound for this slice (ids are BNpcBase or Level objects; displayed names OPEN)"})
    for c in unserved_caps:
        blockers.append({"kind": "capability", "detail": c})
    unserved_t = sorted(t for t in terr if t not in served_terr)
    for t in unserved_t:
        blockers.append({"kind": "territory", "territoryId": t, "uses": sorted(terr[t])})
    for t, u in terr.items():
        terr_use[t]["quests"].add(q); terr_use[t]["uses"] |= u
    # ENpc placement in served territories
    for s in r["steps"]:
        for a in s.get("actors", []):
            if a.get("kind") == "ENpcResident" and a.get("role") in ("issuer", "target", "area-target"):
                t = a.get("territoryId")
                if t in served_terr and t not in npc_base_terr.get(a["id"], set()):
                    blockers.append({"kind": "npc-placement", "detail": "ENpc %d %s not in npcs/%d.json" % (a["id"], a.get("name"), t)})
    rd_ = sd["readiness"]
    if rd_["stepsWithoutMapping"]:
        blockers.append({"kind": "scene-map", "detail": "steps %s have no completing scene mapping (scene_mapper run in scratch)" % rd_["stepsWithoutMapping"]})
    if rd_["stepsWithOrderDpOnly"]:
        blockers.append({"kind": "scene-map", "detail": "steps %s mapped by order alone (order-dp)" % rd_["stepsWithOrderDpOnly"]})
    if q not in scene_maps:
        blockers.append({"kind": "scene-map-file", "detail": "no data/original-client/quests/scenes/%d.json" % q})
    if r["level"] > 50:
        blockers.append({"kind": "level", "detail": "Lv%d; every installed playable quest is <=50 and the e25d builder gates MAX_LEVEL=50 (rules-side level gate for 60+ unmeasured)" % r["level"]})
    pv = prev[q]
    inventory.append({
        "station": pos, "questId": q, "name": r["name"], "sheetName": qsheet[q]["Name"], "nativeId": r["nativeId"], "level": r["level"],
        "genre": GENRES[qsheet[q]["JournalGenre"]], "previous": pv, "previousJoin": join[q], "scenarioOrderKey": okey[q],
        "issuer": actor(r["issuer"]) if r.get("issuer") else None, "receiver": actor(r["receiver"]) if r.get("receiver") else None,
        "territories": {str(t): sorted(u) for t, u in sorted(terr.items())}, "unservedTerritories": unserved_t,
        "steps": steps, "cutscenes": [c["cutsceneId"] for c in r["cutscenes"]], "questBattles": qbl, "instances": inst,
        "capabilities": sorted(caps), "unservedCapabilities": unserved_caps,
        "sceneMapReadiness": rd_, "stepListComplete": r["completeness"]["stepListComplete"],
        "evidence": {"order": "client-sheet Quest JournalGenre/PreviousQuest + data/story ScenarioTree orderKey", "steps": "work/quest-data generator (client-sheet + client-lua-static + INFERRED typing)",
                     "sceneMap": "work/lane-scenes scene_mapper (INFERRED alignment), run in scratch only"}})
    kinds = sorted({b["kind"] for b in blockers})
    not_registered.append({"questId": q, "name": r["name"], "station": pos, "blockerKinds": kinds, "blockers": blockers})

# ------------------------------------------------------------------ definitions (E25-D gate verdict)
SERVED_CAPS = set(served_caps) - OPT_IN
ALLOWED_GATE = ("level ", )
def gate_class(w):
    if w.startswith("level ") and w.endswith("(outside the first list)"):
        return "level"
    if "is not in the placement files" in w or w.endswith(" not placed"):
        return "placement"
    return None
elig, definitions, scene_files, verdicts = [], {}, {}, {}
for q in slice_ids:
    r2 = _ns["overlay"](q, recs[q], smaps[q])
    _ns["index"][q] = {"sceneDispatch": recs[q]["completeness"]["sceneDispatch"], "clientEvidenceComplete": recs[q]["completeness"]["clientEvidenceComplete"]}
    why, caps = _ns["evaluate"](q, r2, smaps[q])
    classes = [gate_class(w) for w in why]
    other = [w for w, c in zip(why, classes) if c is None]
    # placement gate is only waived when it comes from an unserved territory and the record carries a Level-sheet position
    unplaced = []
    for role in ("issuer", "receiver"):
        a = r2.get(role)
        if not a or not a.get("territoryId") or not a.get("position") or not a.get("levelId") or a.get("kind") != "ENpcResident":
            unplaced.append("%s %s has no ENpcResident Level-row placement (kind %s)" % (role, a and a.get("name"), a and a.get("kind")))
    for st in r2["steps"]:
        for a in st.get("actors", []):
            if a.get("role") in ("issuer", "target", "area-target") and a.get("kind") == "ENpcResident" and not (a.get("territoryId") and a.get("position") and a.get("levelId")):
                unplaced.append("step %s target %s %s has no Level-row placement" % (st.get("seq"), a.get("id"), a.get("name")))
    bad_caps = sorted(set(caps) - SERVED_CAPS)
    verdicts[q] = {"gates": why, "capabilities": sorted(caps), "otherGates": other, "unplaced": unplaced, "unservedCaps": bad_caps}
    if not other and not unplaced and not bad_caps and "no scene map" not in why and q in smaps:
        elig.append(q)
        d = _ns["plan"](q, r2, smaps[q], caps)
        d["gates"] = why
        d["sceneMapFile"] = "%s/scenes/%d.json" % ("e27-x-sb-3", q)
        d["e27"] = {"lane": LANE, "station": slice_ids.index(q) + 2 * SIZE + 1, "status": "DEFINED (E27 x-sb-3), inert: not in playable.json; engineering data, nothing was played in the client",
                    "source": "work/e25d/tools/build_playable_e25d.py overlay/evaluate/plan over work/quest-data build_record + work/lane-scenes build_one",
                    "waivedGates": [w for w, c in zip(why, classes) if c]}
        definitions[q] = d
        sm = json.loads(json.dumps(smaps[q]))
        scene_files[q] = sm

# ------------------------------------------------------------------ cross-checks of the order (clues, not sources)
_chain = jl(ROOT / "data/story/msq/chain.json")["routes"]["uldah"]
_pos = [_chain.index(q) if q in _chain else None for q in slice_ids]
CHAIN_CHECK = {"source": "data/story/msq/chain.json routes.uldah (ARR-era repo chain, extends through 4.x)", "allFound": None not in _pos,
               "positions": [_pos[0], _pos[-1]], "contiguousAndInOrder": None not in _pos and _pos == list(range(_pos[0], _pos[0] + len(_pos)))}
_cx = ROOT / "work/codex/sb-base/routes/main.json"
if _cx.exists():
    _cxl = jl(_cx)
    _cxid = [x["id"] for x in _cxl]
    CODEX_CHECK = {"source": "work/codex/sb-base/routes/main.json (Codex clue)", "totalCodex": len(_cxid), "totalLocal": N,
                   "sliceIdsEqualToCodexSameRange": _cxid[2 * SIZE:3 * SIZE] == slice_ids,
                   "fullOrderEqual": _cxid == order,
                   "nameMismatches": [x["id"] for x in _cxl if x["id"] in msq and x["name"] != msq[x["id"]]["Name"]],
                   "codexVersionRange": sorted({x.get("version") for x in _cxl if x["id"] in slice_ids})}
else:
    CODEX_CHECK = "OPEN: work/codex/sb-base/routes/main.json absent"
CODEX_VERSION = {x["id"]: x.get("version") for x in _cxl} if _cx.exists() else {}
terr_rows = []
for t in sorted(terr_use):
    row = tt[t]
    terr_rows.append({"territoryId": t, "served": t in served_terr, "name": row["Name"], "bg": row["Bg"], "placeNameId": row["PlaceName"],
                      "placeName": pn.get(row["PlaceName"], {}).get("Column0"), "intendedUse": row["TerritoryIntendedUse"],
                      "kind": "instance" if any(u.startswith(("quest-battle", "instance")) for u in terr_use[t]["uses"]) else
                              ("territory-param" if all(u.startswith("territory-param") for u in terr_use[t]["uses"]) else "field/town"),
                      "uses": sorted(terr_use[t]["uses"]), "quests": sorted(terr_use[t]["quests"]), "evidence": "client-sheet TerritoryType row %d" % t})

OPEN_Q = []
for x in not_registered:
    if x["questId"] in definitions:
        continue
    v = verdicts[x["questId"]]
    for g in v["otherGates"] + v["unplaced"]:
        x["blockers"].append({"kind": "gate", "detail": g})
    x["blockerKinds"] = sorted({b["kind"] for b in x["blockers"]})
    OPEN_Q.append(x)
head = {"schema": "e27-lane-register/1", "lane": LANE, "status": "DATA ONLY; nothing here was run in the client or the server",
        "installedBuild": "2026.11.05.0000.0000 (TC 7.3, sheets under named_tables/exd)"}
register = dict(head,
    scope={"expansion": "紅蓮解放者 (Stormblood 4.0-4.56)", "rule": "Quest rows with JournalGenre in {6 紅蓮解放者, 7 解放戰爭戰後}, Expansion 2, topological on PreviousQuest[0..2] (ties: ScenarioTree orderKey)",
           "total": N, "sliceRule": "4 consecutive slices of ceil(n/4)=%d (last slice %d)" % (SIZE, N - 3 * SIZE), "slice": 3, "range": [2 * SIZE + 1, min(3 * SIZE, N)],
           "first": slice_ids[0], "last": slice_ids[-1], "previousSliceEnds": order[2 * SIZE - 1], "nextSliceStarts": order[3 * SIZE], "ids": slice_ids,
           "externalPrevious": sorted({p for k in slice_ids for p in prev[k] if p not in msq}),
           "codexCrossCheck": CODEX_CHECK, "chainJsonCrossCheck": CHAIN_CHECK},
    served={"territoriesRule": "NPC placement file coverage with expansion and supplementary ARR flags off. No runtime availability or playability is implied.",
            "territories": served_terr, "capabilities": served_caps, "capabilitiesSource": "src/Reimagined.Runs/ClientQuests.cs FrontServedCapabilities == work/original-client-run/event_flow.py SUPPORTED_CAPABILITIES"},
    quests=[], notRegistered=OPEN_Q, unservedTerritories=[x for x in terr_rows if not x["served"]], servedTerritoriesUsed=[x for x in terr_rows if x["served"]],
    proposals=[],
    merge=[])
reg_q = []
by_inv = {x["questId"]: x for x in inventory}
for q in elig:
    iv = by_inv[q]
    blocked = [{"kind": "territory", "territoryId": t, "placeName": tt[t]["Name"] and pn.get(tt[t]["PlaceName"], {}).get("Column0")} for t in iv["unservedTerritories"]]
    blocked.append({"kind": "level", "detail": "Lv%d > 50: E25-D builder MAX_LEVEL=50 and the front refuses a quest while mirror.level < quest level; rules-side Lv51+ gate unmeasured" % iv["level"]})
    blocked.append({"kind": "previous", "detail": "requirements.previous %s: %s" % (definitions[q]["requirements"]["previous"], "none of the predecessors is in playable.json" )})
    reg_q.append({"questId": q, "name": definitions[q]["name"], "level": definitions[q]["level"], "station": iv["station"],
                  "previous": definitions[q]["requirements"]["previous"], "capabilities": definitions[q]["capabilities"], "tier": definitions[q]["tier"],
                  "enabled": False, "file": "e27-x-sb-3/%d.json" % q, "sceneMapFile": "e27-x-sb-3/scenes/%d.json" % q, "blockedBy": blocked})
register["quests"] = reg_q
register["merge"] = [
    "DO NOT merge any quest into playable.json yet: every entry carries blockedBy (territory not served, Lv>50, predecessor not playable)",
    "when blockedBy is empty for an entry: append the quest object to playable.json quests, copy scenes/<id>.json to quests/scenes/<id>.json and set sceneMapFile to scenes/<id>.json",
    "nothing reads data/original-client/quests/e27-x-sb-3/ before that; rerun check_x_sb_3.py after any served territory or capability is added"]
for k in ("notRegistered",):
    pass
inv = dict(head, quests=inventory)
for iv in inventory:
    iv["verdict"] = verdicts[iv["questId"]]
    iv["codexVersionClue"] = CODEX_VERSION.get(iv["questId"])
    iv["definitionFile"] = ("e27-x-sb-3/%d.json" % iv["questId"]) if iv["questId"] in definitions else None
(OUT / "scenes").mkdir(exist_ok=True)
for q, d in definitions.items():
    json.dump(d, open(OUT / ("%d.json" % q), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    json.dump(scene_files[q], open(OUT / "scenes" / ("%d.json" % q), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
json.dump(register, open(OUT / "register.json", "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
json.dump(inv, open(OUT / "inventory.json", "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print("slice", SIZE, "of", N, "defined", len(definitions), "open", len(register["notRegistered"]), "unserved territories", len(register["unservedTerritories"]))
