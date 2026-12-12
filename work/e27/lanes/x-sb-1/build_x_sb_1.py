"""Lane x-sb-1 builder (read-only on the repo; writes only into <out>).

Run (repo root as cwd is not required):
  venv python -I -B -X utf8 build_x_sb_1.py <repo root> <out dir>

What it does:
  1. Stormblood main-scenario order: Quest rows of the installed TC sheet with JournalGenre 6 (紅蓮解放者) or 7 (解放戰爭戰後),
     Expansion 2, topologically ordered on PreviousQuest[0..2] (join all/any from data/story records), ties broken by
     ScenarioTree order key (data/story/quests/quests/<id>.json). Slice 1 of 4 = first ceil(n/4) quests.
  2. Per-quest record through the repo's own generator (work/quest-data/build_quest_steps.build_record) and the repo's own scene
     mapper (work/lane-scenes/build_scenes.build_one); both only read, nothing is written by them here.
  3. Served territories = data/original-client/npcs/<T>.json exists (front NpcTable, work/original-client-run/event_flow.py:298-306).
     Served capabilities = ClientQuests.FrontServedCapabilities (src/Reimagined.Runs/ClientQuests.cs) == event_flow.SUPPORTED_CAPABILITIES.
  4. Writes <out>/register.json and <out>/inventory.json.
"""
import json, sys, re, glob, os, math, collections
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "work/quest-data"))
sys.path.insert(0, str(ROOT / "work/lane-scenes"))
import common as C  # noqa: E402
import build_quest_steps as B  # noqa: E402
import build_scenes as BS  # noqa: E402
import scene_mapper as M  # noqa: E402
import sapphire_ref as SR  # noqa: E402

LANE = "x-sb-1"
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
slice_ids = order[:SIZE]

# ------------------------------------------------------------------ served sets
served_terr = sorted(int(Path(f).stem) for f in glob.glob(str(ROOT / "data/original-client/npcs/*.json")) if Path(f).stem.isdigit())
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
qexp_levels = len(jl(ROOT / "data/original-client/quests/quest-exp.json")["scaledQuestXp"])
scene_maps = {int(Path(f).stem) for f in glob.glob(str(ROOT / "data/original-client/quests/scenes/*.json")) if Path(f).stem.isdigit()}

# ------------------------------------------------------------------ records + scene maps (repo generators, read-only)
ctx = B.load_ctx()
by = SR.load_methods()
recs, smaps = {}, {}
for q in slice_ids:
    recs[q] = B.build_record(ctx, q, [{"group": "msq", "name": LANE}], None)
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


def npc_ref(a):
    return dict(enpcBaseId=a["id"], name=a.get("name"), territoryId=a.get("territoryId"), levelRow=a.get("levelId"), position=a.get("position"), evidence=a.get("placementLabel"))


def tier(caps):
    return "D" if "quest-battle" in caps else "C" if "hand-over" in caps else "B" if caps & {"cutscene", "scene-zone-move"} else "A"


def plan(qid, r, sd, caps):
    """Port of work/e25d/tools/build_playable_e25d.py plan() (playable-entry shape) for kill-free, battle-free quests.
    Differences: sceneDispatch/clientEvidenceComplete/routeOrder are null (index-quests.json and chain.json are ARR-only);
    groups = msq:stormblood (no ARR city route)."""
    steps = []
    for st in r["steps"]:
        if st.get("seq") is None:
            continue
        its = [m for m in sd["interactions"] if m["sequence"] == st["seq"] and m["actor"]["listenerKind"] in ("offer", "npc", "eobj", "duty")]
        flat = []
        if len(its) == 1 or st["seq"] in (0,):
            for m in its[:1]:
                flat = [dict(scene=x["scene"], offer=x["offer"], accepted=x["accepted"], reward=x["reward"], completed=x["completed"]) for x in m["scenes"]]
        steps.append(dict(
            seq=st["seq"], type=st["type"],
            targetEnpc=[npc_ref(a) for a in st.get("actors", []) if a.get("role") in ("issuer", "target", "area-target") and a.get("kind") == "ENpcResident"],
            todos=[dict(index=t["todoIndex"], text=t["text"], qty=t["qty"], counter=(t.get("luaCounter") or {}).get("var"), counterMax=(t.get("luaCounter") or {}).get("max")) for t in st.get("todos", [])],
            kills=[], scenes=flat,
            interactions=[dict(actorId=m["actor"]["id"], actorName=m["actor"]["name"], trigger=m["trigger"], headScene=m["headScene"],
                               confidence=m["confidence"], playPlan=m["playPlan"], hasCutscene=m["hasCutscene"], handsOverItems=m["handsOverItems"],
                               tradeItems=m["tradeItems"], startsQuestBattle=m["startsQuestBattle"], completesStep=m["completesStep"]) for m in its],
            targetEobj=[dict(eobjId=a["id"], name=a.get("name"), territoryId=a.get("territoryId"), levelRow=a.get("levelId"), position=a.get("position"),
                             radius=a.get("radius"), evidence=a.get("placementLabel")) for a in st.get("actors", []) if a.get("kind") == "EObj"],
            areaRows=[], journalText=(st.get("journalText") or {}).get("text")))
    req = dict(categoryName=r["requirements"]["classJobCategory"]["name"], categoryId=r["requirements"]["classJobCategory"]["id"],
               startClassJobId=(r["requirements"].get("startClassVariant") or {}).get("classJobId"),
               previous=[p["id"] for p in r["requirements"]["previousQuests"] if p and p.get("id")],
               previousJoin=r["requirements"]["previousQuestJoin"], evidence="client-sheet")
    return dict(
        questId=qid, name=r["name"], nativeId=r["nativeId"], level=r["level"], genre=r["genre"], groups=["msq:stormblood"],
        requirements=req, issuer=npc_ref(r["issuer"]), receiver=npc_ref(r["receiver"]), steps=steps,
        rewards=dict(gil=r["rewards"]["gil"], expFactor=r["rewards"]["expFactor"], expAmount=None,
                     items=[dict(itemId=i["itemId"], name=i["name"], count=i["count"]) for i in r["rewards"]["items"]],
                     optionalItems=[dict(itemId=i["itemId"], name=i["name"], count=i["count"]) for i in r["rewards"]["optionalItems"]],
                     systemRewards=r["rewards"]["systemRewards"], evidence="client-sheet"),
        sceneDispatch=None, clientEvidenceComplete=None, routeOrder=None, questBattles=[], instances=[],
        capabilities=sorted(caps), tier=tier(caps), sceneMapFile="scenes/%d.json" % qid, sceneSchema=2)


terr_use = collections.defaultdict(lambda: {"quests": set(), "uses": set()})
inventory = []
not_registered = []
for pos, q in enumerate(slice_ids, 1):
    r, sd, st_rec = recs[q], smaps[q], story[q]
    terr = {}

    def addt(t, use):
        if t:
            terr.setdefault(t, set()).add(use)

    for role in ("issuer", "receiver"):
        if r.get(role):
            addt(r[role].get("territoryId"), role)
    steps, caps, blockers = [], set(), []
    has_field_kill = False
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
            if any(k.get("todoIndex") == 255 for k in s.get("kill") or []):
                caps.add("event-enemies")
            else:
                has_field_kill = True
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
    unserved_caps = sorted(caps - set(served_caps))
    if has_field_kill:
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
    if r["level"] > qexp_levels:
        blockers.append({"kind": "quest-exp-table", "detail": "Lv%d is above data/original-client/quests/quest-exp.json levels 1..%d; QuestExpTable.Original clamps the level (src/Reimagined.Runs/ClientQuests.cs:271), so the reward EXP would be the Lv%d value" % (r["level"], qexp_levels, qexp_levels)})
    rd_ = sd["readiness"]
    if rd_["stepsWithoutMapping"]:
        blockers.append({"kind": "scene-map", "detail": "steps %s have no completing scene mapping (scene_mapper run in scratch)" % rd_["stepsWithoutMapping"]})
    if rd_["stepsWithOrderDpOnly"]:
        blockers.append({"kind": "scene-map", "detail": "steps %s mapped by order alone (order-dp)" % rd_["stepsWithOrderDpOnly"]})
    draft = (not unserved_caps and not has_field_kill and rd_["mappedForPlay"] and not r["questBattles"] and not r.get("instances")
             and not any(s["type"] == "unknown" for s in r["steps"] if s.get("seq") is not None))
    if draft:
        entry = plan(q, r, sd, caps)
        entry["e27"] = {"lane": LANE, "status": "DRAFT, NOT REGISTERED (territory blocker)", "registered": False,
                        "gatesAtSource": [b for b in blockers], "needsTestGrant": [p for p in prev[q] if p in msq],
                        "prerequisitesInList": False, "station": pos,
                        "sceneMapBasis": "work/lane-scenes/build_scenes.build_one run in scratch on the work/quest-data record (alignment INFERRED)"}
        (OUT / "scenes").mkdir(exist_ok=True)
        json.dump(entry, open(OUT / ("%d.json" % q), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
        json.dump(sd, open(OUT / "scenes" / ("%d.json" % q), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    elif q not in scene_maps:
        blockers.append({"kind": "scene-map-file", "detail": "no data/original-client/quests/scenes/%d.json" % q})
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
    not_registered.append({"questId": q, "name": r["name"], "station": pos, "blockerKinds": kinds, "blockers": blockers,
                           **({"definitionFile": "%d.json" % q, "sceneMapFile": "scenes/%d.json" % q} if draft else {})})

# ------------------------------------------------------------------ territories
terr_rows = []
for t in sorted(terr_use):
    row = tt[t]
    terr_rows.append({"territoryId": t, "served": t in served_terr, "name": row["Name"], "bg": row["Bg"], "placeNameId": row["PlaceName"],
                      "placeName": pn.get(row["PlaceName"], {}).get("Column0"), "intendedUse": row["TerritoryIntendedUse"],
                      "kind": "instance" if any(u.startswith(("quest-battle", "instance")) for u in terr_use[t]["uses"]) else
                              ("territory-param" if all(u.startswith("territory-param") for u in terr_use[t]["uses"]) else "field/town"),
                      "uses": sorted(terr_use[t]["uses"]), "quests": sorted(terr_use[t]["quests"]), "evidence": "client-sheet TerritoryType row %d" % t})

# 68004 proposal (not registered): speaker-key evidence for seq 2
spk = {}
for f in glob.glob(str(ROOT / "data/story/scenes/*.json")):
    d = jl(f)
    for k in ("HOMEI", "HOZAN", "HIGIRI", "HOUZAN"):
        s = (d.get("speakers") or {}).get(k)
        if s and s.get("name"):
            spk.setdefault(k, set()).add((s["name"], d["questId"]))
proposal = {
    "questId": 68004, "name": "訴說多瑪的人", "status": "NOT REGISTERED (proposal)",
    "why": "the only slice quest whose issuer, receiver and every step target sit in served territories (128, 156, 351) with all ENpcs in npcs/<T>.json and no unserved capability token",
    "seq2": {"targets": [{"enpc": 1020499, "name": "寶明"}, {"enpc": 1020528, "name": "寶山"}, {"enpc": 1020529, "name": "緋桐"}],
             "mapperResult": [(m["actor"]["name"], m["headScene"], m["confidence"]) for m in smaps[68004]["interactions"] if m["sequence"] == 2] if 68004 in smaps else None,
             "speakerKeysByScene": {"6": "HOMEI", "7": "HOMEI", "8": "HOZAN", "9": "HOZAN", "10": "HIGIRI", "11": "HIGIRI", "13": "HOMEI", "14": "HOZAN", "15": "HIGIRI"},
             "speakerJoinsElsewhere": {k: sorted(v) for k, v in spk.items()},
             "measured": "HIGIRI -> 緋桐 (R3 reward-scene join in 67011 and 67135, data/story/scenes)",
             "inferred": "HOMEI -> 寶明, HOZAN -> 寶山 (romanisation only; no local data join; 69417 uses the different key HOUZAN for 寶山)",
             "open": ["which of 6/7 (8/9, 10/11) is the counting talk and which the repeat", "the mapper's order-dp result (寶明->9, 寶山->10, 緋桐->11) contradicts the speaker keys"]},
    "alsoNeeds": ["test grant of 68003 (68003 is blocked by territory 612)", "quest-exp.json rows for Lv61 (table stops at 60)", "a scene map file scenes/68004.json"]}

head = {"schema": "e27-lane-register/1", "lane": LANE, "status": "DATA ONLY; nothing here was run in the client or the server",
        "installedBuild": "2026.11.05.0000.0000 (TC 7.3, sheets under D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd)"}
register = dict(head,
    scope={"expansion": "紅蓮解放者 (Stormblood 4.0-4.56)", "rule": "Quest rows with JournalGenre in {6 紅蓮解放者, 7 解放戰爭戰後}, Expansion 2, topological on PreviousQuest[0..2] (ties: ScenarioTree orderKey)",
           "total": N, "sliceRule": "4 consecutive slices of ceil(n/4)=%d (last slice %d)" % (SIZE, N - 3 * SIZE), "slice": 1, "range": [1, SIZE],
           "first": slice_ids[0], "last": slice_ids[-1], "nextSliceStarts": order[SIZE], "ids": slice_ids,
           "externalPrevious": sorted({p for k in slice_ids for p in prev[k] if p not in msq}),
           "codexCrossCheck": "work/codex/sb-base/routes/main.json first %d ids equal (MEASURED)" % SIZE},
    served={"territoriesRule": "data/original-client/npcs/<T>.json exists (front NpcTable, work/original-client-run/event_flow.py:298-306)",
            "territories": served_terr, "capabilities": served_caps, "capabilitiesSource": "src/Reimagined.Runs/ClientQuests.cs FrontServedCapabilities == work/original-client-run/event_flow.py SUPPORTED_CAPABILITIES"},
    quests=[], notRegistered=not_registered, unservedTerritories=[x for x in terr_rows if not x["served"]], servedTerritoriesUsed=[x for x in terr_rows if x["served"]],
    proposals=[proposal],
    merge=["nothing to merge into playable.json: quests[] is empty", "keep this folder as the slice-1 inventory; rerun check.py after any served territory or capability is added"])
inv = dict(head, quests=inventory)
json.dump(register, open(OUT / "register.json", "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
json.dump(inv, open(OUT / "inventory.json", "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print("slice", SIZE, "of", N, "registered 0, open", len(not_registered), "unserved territories", len(register["unservedTerritories"]))
