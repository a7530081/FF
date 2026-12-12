"""Lane c5-sb-optional builder (read-only on the repo; writes only into <out>).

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

LANE = "c5-sb-optional"

# Reward rows with linkType 6 (QuestClassJobReward / BeastRankBonus subrow link) carry no itemId; the repo generator would raise KeyError.
# Keep such rows as link records (no item name is invented); everything else goes through the repo's own function unchanged.
_orig_rewards = B.sheet_names_for_rewards


def _rewards(ctx, q):
    rw = q["rewards"]
    links = [i for i in rw["items"] if "itemId" not in i]
    if links:
        q = dict(q, rewards=dict(rw, items=[i for i in rw["items"] if "itemId" in i]))
    out = _orig_rewards(ctx, q)
    out["unexpandedLinkRewards"] = [{"linkType": i.get("linkType"), "id": i.get("id"), "count": i.get("count"), "note": i.get("note")} for i in links]
    return out


B.sheet_names_for_rewards = _rewards
GENRES = {6: "紅蓮解放者", 7: "解放戰爭戰後"}
EOBJ_TYPES = {"interact-eobj", "wait-at-location", "investigate", "enter-area"}


def jl(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


# ------------------------------------------------------------------ set (Codex list as CLUE, every row re-read from the sheets)
qsheet = C.rd("Quest", want={"Name", "ClassJobLevel[0]", "JournalGenre", "PreviousQuest[0]", "PreviousQuest[1]", "PreviousQuest[2]", "Expansion"})
jgsheet = C.rd("JournalGenre", schema=False, want={"Column3"})
story = {}
for f in glob.glob(str(ROOT / "data/story/quests/quests/*.json")):
    d = jl(f)
    story[d["id"]] = d
codex_inv = jl(ROOT / "work/codex/sb-base/optional-quests/inventory.json")
codex_new = {int(k): v for k, v in codex_inv["new"].items()}
msq = {k: v for k, v in qsheet.items() if v["Expansion"] == 2 and v["Name"]}
assert all(k in msq for k in codex_new), "a Codex id is not a named Expansion-2 Quest row"
JOB_IDS = sorted(k for k, v in codex_new.items() if v["group"] == "job")
slice_ids = sorted(k for k, v in codex_new.items() if v["group"] == "other")
prev = {k: [p for p in (qsheet[k]["PreviousQuest[0]"], qsheet[k]["PreviousQuest[1]"], qsheet[k]["PreviousQuest[2]"]) if p] for k in msq}
join = {k: story[k]["requirements"]["previousQuestJoinMeaning"] if k in story else None for k in msq}
okey = {}
N = len(slice_ids)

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
        questId=qid, name=r["name"], nativeId=r["nativeId"], level=r["level"], genre=r["genre"], groups=["optional:stormblood"],
        requirements=req, issuer=npc_ref(r["issuer"]), receiver=npc_ref(r["receiver"]), steps=steps,
        rewards=dict(gil=r["rewards"]["gil"], expFactor=r["rewards"]["expFactor"], expAmount=None,
                     items=[dict(itemId=i["itemId"], name=i["name"], count=i["count"]) for i in r["rewards"]["items"]], unexpandedLinkRewards=r["rewards"].get("unexpandedLinkRewards", []),
                     optionalItems=[dict(itemId=i["itemId"], name=i["name"], count=i["count"]) for i in r["rewards"]["optionalItems"]],
                     systemRewards=r["rewards"]["systemRewards"], evidence="client-sheet"),
        sceneDispatch=None, clientEvidenceComplete=None, routeOrder=None, questBattles=[], instances=[],
        capabilities=sorted(caps), tier=tier(caps), sceneMapFile="scenes/%d.json" % qid, sceneSchema=2)


RAID_GENRES = {21, 23, 24, 102}   # genre names verbatim from the sheet: 歐米茄時空狹縫, 重返伊瓦利斯, 四聖獸奇譚, 天之御柱 (raid / alliance / trial chains)


def tags_of(qid, r, caps):
    t = []
    rf = r["rewards"]
    g = qsheet[qid]["JournalGenre"]
    if g in RAID_GENRES:
        t.append("raid-alliance-chain")
    if rf.get("instanceContentUnlock") or any(u.get("kind") == "instance" for u in rf.get("unlocks") or []):
        t.append("instance-unlock")
    if rf.get("emote"):
        t.append("emote-unlock")
    if any(u.get("kind") == "system" for u in rf.get("unlocks") or []) or rf.get("otherReward"):
        t.append("system-unlock")
    if g == 75:
        t.append("beast-tribe")
    if any(s["type"] == "deliver-item" or "deliver-item" in (s.get("alsoTypes") or []) for s in r["steps"] if s.get("seq") is not None):
        t.append("delivery")
    if r["requirements"]["classJobCategory"]["name"] == "能工巧匠 大地使者":
        t.append("crafter-gatherer-category")
    if not t:
        t.append("side-quest")
    return t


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
        "genre": jgsheet[qsheet[q]["JournalGenre"]]["Column3"], "genreId": qsheet[q]["JournalGenre"], "previous": pv, "previousJoin": join[q], "codexGroup": codex_new[q]["group"],
        "issuer": actor(r["issuer"]) if r.get("issuer") else None, "receiver": actor(r["receiver"]) if r.get("receiver") else None,
        "territories": {str(t): sorted(u) for t, u in sorted(terr.items())}, "unservedTerritories": unserved_t,
        "steps": steps, "cutscenes": [c["cutsceneId"] for c in r["cutscenes"]], "questBattles": qbl, "instances": inst,
        "rewardFeatures": {k: r["rewards"].get(k) for k in ("instanceContentUnlock", "systemRewards", "otherReward", "unlocks", "emote", "action", "generalActions", "gcTypeReward") if r["rewards"].get(k)},
        "rewardGil": r["rewards"]["gil"], "rewardExpFactor": r["rewards"]["expFactor"], "unexpandedLinkRewards": r["rewards"].get("unexpandedLinkRewards", []),
        "requirementCategory": r["requirements"]["classJobCategory"], "startClass": (r["requirements"].get("startClassVariant") or {}).get("classJobId"),
        "capabilities": sorted(caps), "unservedCapabilities": unserved_caps,
        "sceneMapReadiness": rd_, "stepListComplete": r["completeness"]["stepListComplete"],
        "evidence": {"order": "client-sheet Quest JournalGenre/PreviousQuest + data/story ScenarioTree orderKey", "steps": "work/quest-data generator (client-sheet + client-lua-static + INFERRED typing)",
                     "sceneMap": "work/lane-scenes scene_mapper (INFERRED alignment), run in scratch only"}})
    kinds = sorted({b["kind"] for b in blockers})
    inventory[-1]["tags"] = tags_of(q, r, caps)
    not_registered.append({"questId": q, "name": r["name"], "station": pos, "tags": inventory[-1]["tags"], "blockerKinds": kinds, "blockers": blockers,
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

proposal = None

head = {"schema": "e27-lane-register/1", "lane": LANE, "status": "DATA ONLY; nothing here was run in the client or the server",
        "installedBuild": "2026.11.05.0000.0000 (TC 7.3, sheets under D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd)"}
register = dict(head,
    scope={"expansion": "紅蓮解放者 (Stormblood) named non-main quests", "rule": "work/codex/sb-base/optional-quests/inventory.json new[] with group=other (CLUE list); each id re-read from the Quest sheet (Expansion 2, named). group=job rows are left to the job lanes.",
           "total": N, "ids": slice_ids, "codexJobGroupLeftOut": JOB_IDS,
           "externalPrevious": sorted({p for k in slice_ids for p in prev[k] if p not in codex_new})},
    served={"territoriesRule": "data/original-client/npcs/<T>.json exists (front NpcTable, work/original-client-run/event_flow.py:298-306)",
            "territories": served_terr, "capabilities": served_caps, "capabilitiesSource": "src/Reimagined.Runs/ClientQuests.cs FrontServedCapabilities == work/original-client-run/event_flow.py SUPPORTED_CAPABILITIES"},
    quests=[], notRegistered=not_registered, unservedTerritories=[x for x in terr_rows if not x["served"]], servedTerritoriesUsed=[x for x in terr_rows if x["served"]],
    proposals=[],
    merge=["nothing to merge into playable.json: quests[] is empty (no quest has served territories + served capabilities + a confirmed scene map)",
           "drafts (notRegistered[].definitionFile, registered false, enabled never) become registrable only after every territory they touch has data/original-client/npcs/<T>.json; then re-run check.py and move the quest from notRegistered to quests[]",
           "quest-exp-61-70.json is data only; merging it into quest-exp.json (levels 1..70) is an owner decision, see STATUS.md",
           "keep this folder inert; rerun check.py --sheets after any served territory or capability is added"])
inv = dict(head, quests=inventory)
json.dump(register, open(OUT / "register.json", "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
json.dump(inv, open(OUT / "inventory.json", "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print("set", N, "registered 0, open", len(not_registered), "unserved territories", len(register["unservedTerritories"]))

# ------------------------------------------------------------------ quest EXP rows 61..70 (proposal data, not loaded by anything)
pg = C.rd("ParamGrow", schema=False)
qe = jl(ROOT / "data/original-client/quests/quest-exp.json")
for lv in range(1, 61):  # mapping check: installed quest-exp.json == raw ParamGrow Column0 / Column3 / Column7 at every level 1..60
    assert (qe["expToNext"][lv - 1], qe["scaledQuestXp"][lv - 1], qe["questExpModifier"][lv - 1]) == (pg[lv]["Column0"], pg[lv]["Column3"], pg[lv]["Column7"]), lv
ext = {"schema": "original-client-quest-exp-ext-v1", "status": "PROPOSAL DATA, not loaded by any code (QuestExpTable reads quest-exp.json only)",
       "levels": "61..70", "mapping": "quest-exp.json levels 1..60 equal ParamGrow raw Column0 (expToNext), Column3 (scaledQuestXp), Column7 (questExpModifier) at every level (asserted by the builder); rows 61..70 read with the same columns",
       "note": "the installed quest-exp.json header names columns 6 and 14 (schema names); the raw columns that reproduce its values are 3 and 7. Which raw column is the real ScaledQuestXP for Lv61+ quests stays OPEN until one Lv61+ quest reward is measured in the client",
       "expToNext": [pg[l]["Column0"] for l in range(61, 71)], "scaledQuestXp": [pg[l]["Column3"] for l in range(61, 71)],
       "questExpModifier": [pg[l]["Column7"] for l in range(61, 71)], "alt": {"column6": [pg[l]["Column6"] for l in range(61, 71)], "column14": [pg[l]["Column14"] for l in range(61, 71)]}}
json.dump(ext, open(OUT / "quest-exp-61-70.json", "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
