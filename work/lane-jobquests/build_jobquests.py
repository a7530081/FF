"""lane-jobquests builder: playable-plan data for all ARR class / job quests (9 base classes, 10 jobs, guild-join) and the
unlock quests of the later jobs, plus unlock-rules.json.  Offline only; reads existing repository data and the installed TC sheets
(read-only).  Writes ONLY under work/lane-jobquests/out/.   Run: python -I -B build_jobquests.py   (after build_cache.py)

Output shape: every family file is loadable by Reimagined.Runs.QuestCatalog.Load (schema original-client-playable-quests/2 fields kept
verbatim; fields are only added).  Unlike playable.json nothing is dropped: each quest carries capabilities + blockedBy.

Tags (per field group, `tags`): sheet (installed TC EXD), script (client Lua, static decode), pack:<path> (world-evidence-pack data),
inferred, missing.
"""
import sys, json, re, collections, glob
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "out"
sys.path.insert(0, str(ROOT / "tools/story")); sys.path.insert(0, str(ROOT / "tools/job_audit"))
sys.stdout.reconfigure(encoding="utf-8")
import _msq_schema as S          # noqa: E402  (story reader)
import local_excel as L          # noqa: E402  (job-audit reader)

EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
QSCHEMA = ROOT / "state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml"
UI8 = ["UI8AL", "UI8AH", "UI8BL", "UI8BH", "UI8CL", "UI8CH", "UI8DL", "UI8DH", "UI8EL", "UI8EH", "UI8FL", "UI8FH"]
TAG = {"client-sheet": "sheet", "client-lua-static": "script", "pack-reference": "pack:work/world-evidence-pack", "video-observation": "pack:work/world-evidence-pack/v5-runtime",
       "INFERRED": "inferred", "unknown": "missing", None: "missing"}


def jl(p):
    return json.load(open(p, encoding="utf8"))


# --------------------------------------------------------------------------------------------------------- sheets
QS = S.read(EXD, "Quest", QSCHEMA, want={"Name", "ActionReward", "ClassJobUnlock", "ClassJobLevel[0]", "ClassJobRequired", "OtherReward", "EmoteReward", "GeneralActionReward", "Expansion", "InstanceContentUnlock"})
CJ = L.read_sheet(EXD, "ClassJob", None).rows
ACT = L.read_sheet(EXD, "Action", ROOT / "tools/job_audit/schemas").rows
TRAIT = L.read_sheet(EXD, "Trait", ROOT / "tools/job_audit/schemas").rows
CJC = L.read_sheet(EXD, "ClassJobCategory", ROOT / "tools/job_audit/schemas").rows
ITEMS = {r["id"]: r for r in jl(ROOT / "data/original-client/items/items.json")["rows"]}     # derived from the TC Item sheet
QRO = S.read(EXD, "QuestRewardOther", None)
ABBR = {i: r["Column1"] for i, r in CJ.items() if r.get("Column1")}
ID_OF = {v: k for k, v in ABBR.items()}
NAME_TC = {i: r["Column0"] for i, r in CJ.items()}
# ClassJob (local_excel physical-column names, checked against known rows 1/7/19/25/32): Column5 soul crystal Item, Column6 unlock Quest,
# Column7 relic-weapon Quest, Column8 last job Quest, Column12 starter weapon Item, Column37 parent class (self for non-jobs),
# Column42 starting level, Column49 limited-job flag
BASE = ["GLA", "PGL", "MRD", "LNC", "ARC", "CNJ", "THM", "ACN", "ROG"]
JOBS = {"GLA": ["PLD"], "PGL": ["MNK"], "MRD": ["WAR"], "LNC": ["DRG"], "ARC": ["BRD"], "CNJ": ["WHM"], "THM": ["BLM"], "ACN": ["SMN", "SCH"], "ROG": ["NIN"]}
FAMILY = {"GLA": "GLA-PLD", "PGL": "PGL-MNK", "MRD": "MRD-WAR", "LNC": "LNC-DRG", "ARC": "ARC-BRD", "CNJ": "CNJ-WHM", "THM": "THM-BLM", "ACN": "ACN-SMN-SCH", "ROG": "ROG-NIN"}
LATER = ["DRK", "AST", "MCH", "SAM", "RDM", "GNB", "DNC", "RPR", "SGE", "VPR", "PCT", "BLU"]


def qname(qid):
    r = QS.get(qid)
    return r["Name"] if r else None


def iname(i):
    r = ITEMS.get(i)
    return r["name"] if r else None


# --------------------------------------------------------------------------------------------------------- repository data
records = jl(ROOT / "work/quest-data/cache/records.json")                       # 521 ARR records (existing project data)
later_records = jl(HERE / "cache/records-later.json")
SCENE_DIR = ROOT / "data/original-client/quests/scenes"
LSCENE_DIR = HERE / "cache/scenes-later"
index_q = {q["questId"]: q for q in jl(ROOT / "data/original-client/quests/index-quests.json")["quests"]}
catalogue = {j["abbreviation"]: j for j in jl(ROOT / "data/original-client/catalogue/job-quests.json")["jobs"]}
msq_ids = {q["id"] for q in jl(ROOT / "data/original-client/catalogue/msq.json").get("quests", [])}
served = {int(p.stem) for p in (ROOT / "data/original-client/npcs").glob("*.json")}
npc_place = {}
for f in (ROOT / "data/original-client/npcs").glob("*.json"):
    for n in jl(f)["npcs"]:
        npc_place.setdefault(n["enpcBaseId"], set()).add(int(f.stem))
spawn_terr = {}
for f in (ROOT / "data/original-client/spawns").glob("*.json"):
    if f.stem.isdigit():
        for g in jl(f).get("ambient", []):
            bn = g["bnpcName"]["id"]; bn = bn["value"] if isinstance(bn, dict) else bn
            spawn_terr.setdefault(int(bn), set()).add(int(f.stem))
battle_files = {int(p.stem) for p in (ROOT / "data/original-client/quest-battles").glob("*.json") if p.stem.isdigit()}
charamake = jl(ROOT / "data/original-client/charamake-tc.json")


# --------------------------------------------------------------------------------------------------------- server capability table
# status: live = measured in the client at least once (65881 only), code = code exists, never run live / behind a switch,
# partial, missing.  Source: docs/original-client-play.md E13/E15/E16, work/original-client-run/event_flow.py (read only).
CAP = {
    "talk": ("live", "E13 TESTAID questop on 65881; NPC talk path in event_flow"),
    "accept-report": ("live", "E13: accept/kill count/deliver on 65881 via TESTAID questop"),
    "kill-credit": ("code", "QuestRules kill credit; spawned BNpcName only; live only for 65881 (TESTAID)"),
    "cutscene": ("code", "OF_SCENES_NEW=1 SceneRun (E16 section 1 task 5), never run live; M1 EventPlay flags unmeasured"),
    "hand-over": ("code", "OF_QUEST_ALLOW_HANDOVER=1 (E16); M2 reply carrier unmeasured"),
    "scene-zone-move": ("code", "lane-scenes scene_flow travel op scene-zone-move (tier B of playable.json; 65881 is on the live list as tier B); M3 fade-out zone target unmeasured (E16 section 5)"),
    "quest-battle": ("partial", "QuestBattleRun / enter-quest-battle ops exist (lane-scenes); prompt not routed through SceneRun (E16); quest-battle files for 103 battles; never live"),
    "instance-entry": ("partial", "DutyHost (OF_DUTY=1) serves CFC 4 only; in-duty director/boss/door packets unknown (E16 task 6)"),
    "eobj-interact": ("partial", "EObj spawn exists (spawn_batch include_eobjs); no interaction route for quest EObj (event_flow comment line ~945: other client-initiated starts have no route)"),
    "area-trigger": ("missing", "enter-area / wait-at-location 'range' start has no route (event_flow ~945)"),
    "emote": ("missing", "emote-initiated EventStart has no route (event_flow ~945)"),
    "use-action": ("missing", "use-action-at-location: no hook"),
    "guild-join": ("missing", "no class-unlock logic: guild-join dialogue quests only typed (steps[0] guild-join-dialogue), server has no ClassJob unlock/ class-change"),
    "grant-action": ("missing", "quest-gated actions: client refuses until the quest-completed flag is set client-side; the packet that sets it is UNKNOWN (progression clientGates, play.md E5 gap 8)"),
    "job-unlock": ("missing", "no job change: soul crystal equip -> ClassJob switch packets UNMEASURED (progression jobStone.switchPackets), server never grants a job from a quest"),
    "class-change-by-equip": ("missing", "weapon / soul crystal equip does not change ClassJob in the server (REFERENCE Kawari change_class_based_on_weapon only)"),
    "territory-not-served": ("computed", "territory has no data/original-client/npcs/<id>.json"),
    "npc-not-placed": ("computed", "ENpcBase not in the served npc placement files"),
    "kill-no-bnpcname": ("computed", "kill target is a BNpcBase / layout Level row (listener ConditionType 3) with no BNpcName binding in the sheets (TC name unknown)"),
    "kill-no-counter": ("computed", "kill target has no Lua counter variable (todoIndex 255 / no UI8 nibble): kill credit cannot be counted"),
    "kill-qty-missing": ("computed", "kill target has ToDoQty 0/null and no Lua counter max: required count unknown"),
    "kill-unspawned": ("computed", "BNpcName has no spawn group in data/original-client/spawns"),
    "scene-map-unconfirmed": ("computed", "scene dispatch only order-dp / unmapped (lane-scenes), never counted as playable"),
    "instance-territory": ("computed", "territory is a duty / instance not served"),
}
BLOCKING = {k for k, v in CAP.items() if v[0] in ("partial", "missing", "computed")}

STEPCAP = {"kill": "kill-credit", "deliver-item": "hand-over", "interact-eobj": "eobj-interact", "quest-battle": "quest-battle", "instance-entry": "instance-entry",
           "wait-at-location": "area-trigger", "enter-area": "area-trigger", "investigate": "area-trigger", "use-emote": "emote", "use-action-at-location": "use-action",
           "guild-join-dialogue": "guild-join"}
STEPKIND = {"accept": "accept", "talk": "talk", "report": "report", "kill": "kill", "deliver-item": "hand-over", "interact-eobj": "eobj", "quest-battle": "quest-battle",
            "instance-entry": "instance", "wait-at-location": "wait-at-location", "enter-area": "zone-area", "investigate": "investigate", "use-emote": "emote",
            "use-action-at-location": "use-action", "guild-join-dialogue": "guild-join", "accept-and-complete": "accept-and-complete", "unknown": "unknown"}


def npc_ref(a):
    if not a:
        return None
    return dict(enpcBaseId=a["id"], kind=a.get("kind"), name=a.get("name"), territoryId=a.get("territoryId"), levelRow=a.get("levelId"), position=a.get("position"),
                evidence=TAG.get(a.get("placementLabel") or a.get("nameLabel"), "missing"))


# --------------------------------------------------------------------------------------------------------- quest-granted actions / traits
ACTIONS_BY_QUEST = collections.defaultdict(dict)   # quest -> action -> sources
for aid, a in ACT.items():
    ul = a.get("UnlockLink")
    if ul and ul in QS and a.get("Name") and a.get("ClassJob"):
        ACTIONS_BY_QUEST[ul].setdefault(aid, set()).add("Action.UnlockLink")
for qid, r in QS.items():
    ar = r.get("ActionReward")
    if ar and ar in ACT:
        ACTIONS_BY_QUEST[qid].setdefault(ar, set()).add("Quest.ActionReward")
TRAITS_BY_QUEST = collections.defaultdict(list)
for tid, t in TRAIT.items():
    if t.get("Quest") and t.get("Name"):
        TRAITS_BY_QUEST[t["Quest"]].append(dict(traitId=tid, name=t["Name"], level=t["Level"], classJob=t["ClassJob"], classJobAbbr=ABBR.get(t["ClassJob"]),
                                                  classJobCategory=t.get("ClassJobCategory"), label="sheet"))
QUEST_OF_JOBUNLOCK = {CJ[i]["Column6"]: i for i in CJ if CJ[i].get("Column6") and i in ABBR}
QUEST_OF_RELIC = {CJ[i]["Column7"]: i for i in CJ if CJ[i].get("Column7") and i in ABBR}
QUEST_OF_LAST = {CJ[i]["Column8"]: i for i in CJ if CJ[i].get("Column8") and i in ABBR}


def action_rewards(qid):
    out = []
    for aid, srcs in sorted(ACTIONS_BY_QUEST.get(qid, {}).items()):
        a = ACT[aid]
        out.append(dict(actionId=aid, name=a["Name"], level=a["ClassJobLevel"], classJob=a["ClassJob"], classJobAbbr=ABBR.get(a["ClassJob"]),
                        actionCategory=a.get("ActionCategory"), sources=sorted(srcs), label="sheet",
                        agreement="both" if len(srcs) == 2 else "only " + sorted(srcs)[0]))
    return out


# --------------------------------------------------------------------------------------------------------- per quest plan
def scene_doc(qid, later):
    p = (LSCENE_DIR if later else SCENE_DIR) / f"{qid}.json"
    return jl(p) if p.exists() else None


def kind_of(rec, later):
    ph = {m.get("phase") for m in rec["memberships"] if m.get("group") == "class"}
    role = {m.get("role") for m in rec["memberships"]}
    if later:
        return "later-job-unlock" if "later-job-unlock" in role else "later-job-prerequisite"
    if "class-join" in ph:
        return "guild-join"
    if rec["questId"] in QUEST_OF_JOBUNLOCK:
        return "job-unlock"
    if rec["questId"] in QUEST_OF_RELIC:
        return "job-relic-weapon"
    if "job" in ph:
        return "job"
    return "class"


def kill_info(st, k):
    """(counter, qty, qtyTag, causes) of one kill entry of a step.  causes: no-bnpcname, no-counter, qty-missing."""
    lc = next((t["luaCounter"] for t in st["todos"] if t["todoIndex"] == k["todoIndex"] and t.get("luaCounter")), None)
    ctr = lc["var"] if lc and lc.get("var") in UI8 else None
    qty = k["toDoQty"] or (lc["max"] if lc and lc.get("max") else 0) or 0
    tag = "sheet ToDoQty" if k["toDoQty"] else ("script counter max" if qty else "missing")
    causes = []
    if not k.get("bnpcNameId"):
        causes.append("no-bnpcname")
    if ctr is None:
        causes.append("no-counter")
    if qty < 1:
        causes.append("qty-missing")
    return ctr, qty, tag, causes


def evaluate(rec, sd):
    caps, why = set(), []
    terrs = set()
    for st in rec["steps"]:
        t = st["type"]
        if st.get("seq") is None and t != "quest-battle":
            why.append(("untyped-step", "step without seq of type %s" % t))
        if t in STEPCAP:
            caps.add(STEPCAP[t])
        if t == "unknown":
            why.append(("untyped-step", "step %s has no type (Lua/sheet pattern unrecognised)" % st.get("seq")))
        for a in st.get("actors", []):
            if a.get("territoryId"):
                terrs.add(a["territoryId"])
            if a.get("role") in ("issuer", "target") and a.get("kind") == "ENpcResident" and a["id"] not in npc_place:
                caps.add("npc-not-placed"); why.append(("npc-not-placed", "%s %s" % (a["id"], a.get("name"))))
        for td in st.get("todos", []):
            for lv in td.get("areaLevelRows", []):
                if lv.get("territoryId"):
                    terrs.add(lv["territoryId"])
        for k in st.get("kill") or []:
            nid = k.get("bnpcNameId")
            ctr, qty, qtag, causes = kill_info(st, k)
            for cz in causes:
                caps.add("kill-" + cz); why.append(("kill-" + cz, "BNpcBase %s layout Level row %s (step seq %s)" % (k.get("bnpcBaseId"), k.get("layoutLevelRow"), st.get("seq"))))
            if causes:
                pass
            elif nid not in spawn_terr:
                caps.add("kill-unspawned"); why.append(("kill-unspawned", "%s (BNpcName %s) has no spawn group" % (k.get("bnpcName"), nid)))
        if t == "kill" and not (st.get("kill") or []):
            caps.add("kill-no-bnpcname"); why.append(("kill-no-bnpcname", "kill step seq %s has no kill target row at all" % st.get("seq")))
    for role in ("issuer", "receiver"):
        a = rec.get(role)
        if a and a.get("territoryId"):
            terrs.add(a["territoryId"])
        if a and a.get("id") and a["id"] not in npc_place:
            caps.add("npc-not-placed"); why.append(("npc-not-placed", "%s %s %s" % (role, a["id"], a.get("name"))))
    if (rec.get("receiver") or {}).get("kind") == "EObj":
        caps.add("eobj-interact")
    if rec.get("questBattles"):
        caps.add("quest-battle")
    if rec.get("instances"):
        caps.add("instance-entry")
    if sd is None:
        caps.add("scene-map-unconfirmed"); why.append(("scene-map-unconfirmed", "no scene map"))
    else:
        rd = sd["readiness"]
        if rd["stepsWithoutMapping"] or rd["stepsWithOrderDpOnly"]:
            caps.add("scene-map-unconfirmed")
            why.append(("scene-map-unconfirmed", "steps without mapping %s, order-dp only %s" % (rd["stepsWithoutMapping"], rd["stepsWithOrderDpOnly"])))
        if any(m["hasCutscene"] for m in sd["interactions"]):
            caps.add("cutscene")
        if any(m["needsFadeOrZoneMove"] for m in sd["interactions"]):
            caps.add("scene-zone-move")
        if any(m["handsOverItems"] for m in sd["interactions"]):
            caps.add("hand-over")
    notserved = sorted(t for t in terrs if t not in served)
    if notserved:
        caps.add("territory-not-served"); why.append(("territory-not-served", "territories %s" % notserved))
    rw = rec["rewards"]
    return caps, why, sorted(terrs), notserved


def plan(rec, sd, later):
    qid = rec["questId"]
    caps, why, terrs, notserved = evaluate(rec, sd)
    ars = action_rewards(qid)
    trs = TRAITS_BY_QUEST.get(qid, [])
    cjs = QUEST_OF_JOBUNLOCK.get(qid)
    scv = (rec["requirements"].get("startClassVariant") or {}).get("classJobId")
    kind = kind_of(rec, later)
    if ars:
        caps.add("grant-action")
    if cjs:
        caps.add("job-unlock")
    if kind == "guild-join":
        caps.add("guild-join")
    blockers = sorted(caps & BLOCKING)
    steps = []
    qb_steps = {st["questBattleId"]: st for st in rec["steps"] if st.get("seq") is None and st["type"] == "quest-battle"}
    for st in [x for x in rec["steps"] if x.get("seq") is not None]:
        its = [m for m in (sd["interactions"] if sd else []) if m["sequence"] == st.get("seq") and m["actor"]["listenerKind"] in ("offer", "npc", "eobj", "duty")]
        flat = []
        if len(its) == 1 or st.get("seq") == 0:
            for m in its[:1]:
                flat = [dict(scene=x["scene"], offer=x["offer"], accepted=x["accepted"], reward=x["reward"], completed=x["completed"]) for x in m["scenes"]]
        kills_ok, kills_unb = [], []
        for k in st.get("kill") or []:
            ctr, qty, qtag, causes = kill_info(st, k)
            raw = [dict(conditionType=r.get("conditionType"), conditionValue=r.get("conditionValue"), listener=r.get("listener")) for r in (k.get("rawListenerRows") or [])]
            e = dict(bnpcNameId=k.get("bnpcNameId"), name=k.get("bnpcName"), qty=qty, qtyTag=qtag, todoIndex=k["todoIndex"], counter=ctr, bnpcBaseId=k["bnpcBaseId"],
                     nameEvidence=TAG.get(k.get("bnpcNameLabel")), layoutLevelRow=k.get("layoutLevelRow"), layoutTerritoryId=(k.get("layoutLevelRowDetail") or {}).get("territoryId"),
                     rawListenerRows=raw, spawnTerritories=sorted(spawn_terr.get(k.get("bnpcNameId"), [])),
                     spawnTerritoriesTag="reference (data/original-client/spawns, legacy_layout_candidate / Sapphire 3.3 reference tier)", causes=causes)
            (kills_unb if causes else kills_ok).append(e)
        trade = []
        for tt in st.get("luaTradeItems", []) or []:
            trade.append(dict(eventItemIds=[i["eventItemId"] for i in tt["items"]], names=[i.get("name") for i in tt["items"]], actorDefine=tt.get("actorDefine"),
                              idKind="EventItem", label="script"))
        step = dict(
            seq=st.get("seq"), type=st["type"], kind=STEPKIND.get(st["type"], st["type"]),
            targetEnpc=[npc_ref(a) for a in st.get("actors", []) if a.get("role") in ("issuer", "target") and a.get("kind") == "ENpcResident"],
            targetEobj=[dict(eobjBaseId=a["id"], name=a.get("name"), territoryId=a.get("territoryId"), position=a.get("position"), levelRow=a.get("levelId"),
                             evidence=TAG.get(a.get("placementLabel"), "missing")) for a in st.get("actors", []) if a.get("kind") == "EObj" and a.get("role") in ("target", "area-target")],
            todos=[dict(index=t["todoIndex"], text=t["text"], qty=t["qty"], counter=(t.get("luaCounter") or {}).get("var"), counterMax=(t.get("luaCounter") or {}).get("max"),
                        areas=[dict(territoryId=lv.get("territoryId"), position=lv.get("position"), radius=lv.get("radius"), levelRow=lv.get("levelId")) for lv in t.get("areaLevelRows", [])[:1]]) for t in st.get("todos", [])],
            kills=kills_ok, killsUnbound=kills_unb, handOver=trade, handOverTag=("script" if trade else ("missing" if st["type"] == "deliver-item" else None)),
            emote=dict(emoteIds=st.get("emoteIds"), name=st.get("emoteName"), label="inferred (emote id from the ToDo text name match against the Emote sheet)" if st.get("emoteIds") else "missing") if st["type"] == "use-emote" else None,
            questBattleIds=[b["questBattleId"] for b in rec.get("questBattles", [])] if st["type"] == "quest-battle" else [],
            scenes=flat,
            interactions=[dict(actorId=m["actor"]["id"], actorName=m["actor"]["name"], trigger=m["trigger"], headScene=m["headScene"], confidence=m["confidence"],
                               playPlan=m["playPlan"], hasCutscene=m["hasCutscene"], cutscenes=[c for s in m["scenes"] for c in (s.get("cutscenes") or [])],
                               handsOverItems=m["handsOverItems"], tradeItems=m["tradeItems"], startsQuestBattle=m["startsQuestBattle"], completesStep=m["completesStep"],
                               needsFadeOrZoneMove=m["needsFadeOrZoneMove"]) for m in its],
            journalText=(st.get("journalText") or {}).get("text"),
            evidence=dict(type=TAG.get((st.get("evidence") or {}).get("type")), actors=TAG.get((st.get("evidence") or {}).get("actors")),
                          scenes=TAG.get((st.get("evidence") or {}).get("scenes"))))
        steps.append(step)
    rq = rec["requirements"]
    rw = rec["rewards"]
    other = rw.get("otherReward")
    return dict(
        questId=qid, name=rec["name"], nativeId=rec["nativeId"], level=rec["level"], genre=rec["genre"], kind=kind,
        role=next((m.get("role") for m in rec["memberships"] if m.get("group") in ("class", "later-job")), None),
        classJobAbbr=(next((m.get("abbr") for m in rec["memberships"] if m.get("abbr") and m.get("abbr") != "?"), None) or ABBR.get(scv) or (rec["memberships"][0]["name"] if later else None)),
        phase=next((m.get("phase") for m in rec["memberships"] if m.get("phase")), None), isStartClassVariant=bool(scv and kind != "guild-join"),
        groups=[m["group"] + ":" + m["name"] for m in rec["memberships"]],
        requirements=dict(categoryName=rq["classJobCategory"]["name"], categoryId=rq["classJobCategory"]["id"], startClassJobId=scv,
                          previous=[p["id"] for p in rq["previousQuests"] if p and p.get("id")], previousJoin=rq["previousQuestJoin"], evidence="sheet",
                          previousNamed=[dict(id=p["id"], name=p.get("name")) for p in rq["previousQuests"] if p and p.get("id")],
                          classJobRequired=(dict(id=rq.get("classJobRequiredId"), abbr=ABBR.get(rq.get("classJobRequiredId")), label="sheet") if rq.get("classJobRequiredId") else None),
                          classLevel=dict(min=rec["level"], label="sheet", note="Quest.ClassJobLevel[0]; class level needed to accept (job quests: level of the base class / the job)"),
                          grandCompany=rq.get("grandCompany"), questLock=rq.get("questLock"), acceptChecks=rq.get("acceptChecks"),
                          inMsqPrerequisite=[p["id"] for p in rq["previousQuests"] if p and p.get("id") in msq_ids]),
        issuer=npc_ref(rec["issuer"]), receiver=npc_ref(rec["receiver"]), steps=steps,
        rewards=dict(gil=rw["gil"], expFactor=rw["expFactor"], expAmount=None, expAmountTag="missing", expNote="sheet gives ExpFactor only; the ParamGrow mapping is not done (docs/main-scenario.md section 9 item 7, docs/gap-ledger.md Q08). The server pays ToNext(level) x ExpFactor / 1000 as implementation_choice IC-QEXP-1 (src/Reimagined.Runs/RunService.Quests.cs lines ~71, 116)",
                     expAmountRule="implementation_choice IC-QEXP-1: ToNext(level) * ExpFactor / 1000 (server rule, not a sheet value)",
                     items=[dict(itemId=i["itemId"], name=i["name"], count=i["count"]) for i in rw["items"]],
                     optionalItems=[dict(itemId=i["itemId"], name=i["name"], count=i["count"]) for i in rw["optionalItems"]],
                     systemRewards=rw["systemRewards"], emote=rw.get("emote"), generalActions=rw.get("generalActions"),
                     actionRewards=ars, traitRewards=trs,
                     otherReward=other, unlocksClassJobAsJob=(dict(classJob=cjs, abbr=ABBR[cjs], soulCrystalItemId=CJ[cjs]["Column5"], soulCrystalName=iname(CJ[cjs]["Column5"]), label="sheet") if cjs else None),
                     unlocksClassJobAsClass=(dict(classJob=scv, abbr=ABBR.get(scv), label="sheet", note="Quest.ClassJobUnlock") if scv else None),
                     instanceContentUnlock=rw.get("instanceContentUnlock"), evidence="sheet"),
        unlockParams=[u for u in rec.get("unlockParams", [])],
        questBattles=[dict(questBattleId=b["questBattleId"], instruction=b.get("instruction"), territoryIds=b.get("territoryIds"), linkedQuest=b.get("linkedQuest"),
                           entryScenes=(b.get("entryScenes") or {}).get("scenes"), entryScenesTag="script",
                           placementAfterSeq=(qb_steps.get(b["questBattleId"], {}).get("placementCandidate") or {}).get("afterSeq"), placementTag="inferred (last non-report sequence; no source states the launching step)",
                           fileInQuestBattles=b["questBattleId"] in battle_files, tag="sheet (QuestBattle param) + script (YesNoQuestBattle scene)") for b in rec.get("questBattles", [])],
        questBattleIds=[b["questBattleId"] for b in rec.get("questBattles", [])], questBattleFilesPresent=[b["questBattleId"] in battle_files for b in rec.get("questBattles", [])],
        territories=terrs, territoriesNotServed=notserved,
        capabilities=sorted(caps), blockedBy=blockers, blockedDetail=[dict(cap=c, detail=d) for c, d in why],
        playableNow=(not blockers), sceneMapFile=(("scenes/%d.json" % qid) if sd else None), sceneSchema=2 if sd else None,
        clientEvidenceComplete=(index_q.get(qid, {}).get("clientEvidenceComplete") if not later else rec["completeness"].get("clientEvidenceComplete")),
        tags=dict(identity="sheet", requirements="sheet", issuer="sheet", receiver="sheet",
                  steps="sheet+script" + ("" if all(s["type"] != "unknown" for s in rec["steps"]) else "; some steps untyped (missing)"),
                  scenes=(("script (structure/join) " if any(m["confidence"] in ("structure", "join") for m in sd["interactions"]) else "") + ("inferred (order-exact/order-dp mapper, lane-scenes)" if any(m["confidence"] in ("order-exact", "order-dp", "reference") for m in sd["interactions"]) else "")).strip() if sd else "missing",
                  rewards="sheet", actionRewards=("sheet (Action.UnlockLink / Quest.ActionReward)" if ars else "none in sheet"),
                  killBinding=("inferred (BNpcBase->BNpcName binding, project records)" if any(s["kills"] for s in steps) else ("missing" if any(s["killsUnbound"] for s in steps) else "n/a")),
                  handOver=("script" if any(s["handOver"] for s in steps) else ("missing" if any(s["type"] == "deliver-item" for s in steps) else "n/a")),
                  emote=("inferred" if any(s["emote"] for s in steps) else "n/a"),
                  expAmount="missing (server rule IC-QEXP-1 = implementation_choice)", classChange="missing (server has no class unlock)"))


def family_of(rec):
    for m in rec["memberships"]:
        if m.get("group") == "class":
            return m["name"]
    return None


# --------------------------------------------------------------------------------------------------------- build ARR families
OUT.mkdir(exist_ok=True)
(OUT / "scenes").mkdir(exist_ok=True)
fam_plans = {f: [] for f in FAMILY.values()}
for qid, rec in sorted(records.items(), key=lambda kv: int(kv[0])):
    f = family_of(rec)
    if not f:
        continue
    sd = scene_doc(int(qid), False)
    if sd:
        json.dump(sd, open(OUT / "scenes" / f"{qid}.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    fam_plans[f].append(plan(rec, sd, False))
# aliases (start-class / join variants with the same name and issuer)
alias = collections.defaultdict(set)
allq = [q for v in fam_plans.values() for q in v]
for a in allq:
    for b in allq:
        if a["questId"] != b["questId"] and a["name"] == b["name"] and a["issuer"]["enpcBaseId"] == b["issuer"]["enpcBaseId"] and a["level"] == b["level"]:
            alias[a["questId"]].add(b["questId"])
for f, lst in fam_plans.items():
    order = {q["questId"]: i for i, q in enumerate(sorted(lst, key=lambda q: (q["level"], q["kind"] != "guild-join", q["questId"])))}
    lst.sort(key=lambda q: (q["level"], q["kind"] != "guild-join", q["questId"]))
    for i, q in enumerate(lst):
        q["order"] = i
    doc = dict(schema="original-client-playable-quests/2", lane="lane-jobquests", status="engineering data; nothing played; all quests listed, see capabilities/blockedBy",
               family=f, uiVarNibbles=UI8, aliases={str(k): sorted(v) for k, v in alias.items() if any(q["questId"] == k for q in lst)},
               tagVocabulary=["sheet", "script", "pack:<path>", "inferred", "missing"], quests=lst)
    json.dump(doc, open(OUT / f"jobquests-{f}.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)

# --------------------------------------------------------------------------------------------------------- later jobs
later_plans = []
for qid, rec in sorted(later_records.items(), key=lambda kv: int(kv[0])):
    sd = scene_doc(int(qid), True)
    if sd:
        json.dump(sd, open(OUT / "scenes" / f"{qid}.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    later_plans.append(plan(rec, sd, True))
later_plans.sort(key=lambda q: (q["level"], q["questId"]))
json.dump(dict(schema="original-client-playable-quests/2", lane="lane-jobquests", status="unlock quests of the later jobs and their direct prerequisite quests only (not the 31-100 job chains)",
               family="LATER-JOBS", uiVarNibbles=UI8, aliases={}, quests=later_plans), open(OUT / "jobquests-LATER-JOBS.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)

# --------------------------------------------------------------------------------------------------------- unlock rules
PLANS = {q["questId"]: q for q in allq + later_plans}


def cats_containing(abbr):
    """ClassJobCategory ids whose flag for the class/job is set; `own` = the categories naming at most two jobs (the class/job itself and its class-job pair)."""
    rows = [(cid, c["Name"]) for cid, c in sorted(CJC.items()) if c.get(abbr) is True and c.get("Name")]
    return dict(ids=[r[0] for r in rows], own=[dict(id=r[0], name=r[1]) for r in rows if len(r[1].split()) <= 2], label="sheet ClassJobCategory")


def questref(qid):
    p = PLANS.get(qid)
    iss = (p or {}).get("issuer") or {}
    return dict(id=qid, name=qname(qid), level=(QS[qid]["ClassJobLevel[0]"] if qid in QS else None), issuer=iss.get("name"), enpcBaseId=iss.get("enpcBaseId"),
                territoryId=iss.get("territoryId"), position=iss.get("position"), inPlanFiles=bool(p), label="sheet")


ITEM_CAT = {}
for f in glob.glob(str(ROOT / "data/original-client/progression/*.json")):
    d = jl(f)
    for lv in (d.get("companionLook") or {}).values():
        for e in lv.values():
            for it in (e.get("items") or {}).values():
                ITEM_CAT[it["item"]] = it.get("classJobCategory")
join_rules = []
for ab in BASE:
    cid = ID_OF[ab]
    cat = catalogue[ab]
    gj = cat.get("guildJoinQuest") or {}
    jq = [q for q in PLANS.values() if q["kind"] == "guild-join" and (q["requirements"]["startClassJobId"] == cid)]
    unlock_variants = [dict(id=x["id"], name=qname(x["id"]), level=x["level"], isMSQ=x["isMSQ"], label="sheet (Quest.ClassJobUnlock == class id)") for x in cat.get("classJobUnlockQuests", [])]
    join_script = {}
    gq = jq[0] if jq else None
    if gq:
        sc = jl(ROOT / f"data/story/scenes/{gq['questId']}.json")
        conds = set()
        for s in sc["scenes"]:
            for st in s["steps"]:
                c = st.get("condition")
                if c and ("GetClassLevel" in c or "IsQuestCompleted" in c):
                    c2 = re.sub(r"( and )?not \(ret#\d+ == (true|false)\)|( and )?ret#\d+ == (true|false)", "", c).strip()
                    if c2:
                        conds.add(c2)
        join_script = dict(conditions=sorted(conds), defines={k: v for k, v in (sc.get("defines") or {}).items() if k.startswith("QST_") or k.startswith("CLASS_JOB")}, label="script")
    starter = CJ[cid].get("Column12")
    join_rules.append(dict(
        classJob=cid, abbr=ab, nameTC=NAME_TC[cid],
        creatableAtCharacterCreation=(ab != "ROG"), creatableTag="sheet charamake-tc.json (ROG: ItemStartingWeapon 0, StartingTown 0)",
        guildJoinQuest=questref(gj["id"]) if gj else None, guildJoinNpcPlaced=bool(gq and gq["issuer"]["enpcBaseId"] in npc_place),
        guildJoinScriptConditions=join_script,
        guildJoinRequirementTag="inferred (reading of the script conditions; the conditions themselves are tagged script)",
        guildJoinRequirement=("script: the guild dialogue shows for any character (0 <= GetClassLevel(<class>)) and the Yes branch calls IsQuestAcceptQualified(quest); no class level number appears in the script; the Quest row carries previousQuests=[] and level 1" if ab != "ROG"
                              else "script: IsQuestAcceptQualified AND (IsQuestCompleted(QST_SUBSEA016) or IsQuestCompleted(QST_GAIUSE218)) - the city MSQ gate, see defines; no additional class level condition is in the script, the previous-quest columns, ClassJobLevel[1] or QuestAcceptAdditionCondition (missing)"),
        classJobUnlockQuests=unlock_variants, starterWeapon=dict(itemId=starter, name=iname(starter), classJobCategory=ITEM_CAT.get(starter), categoryTag=("sheet via progression companionLook" if ITEM_CAT.get(starter) else "missing: Item.ClassJobCategory not re-read"), label="sheet ClassJob.Column12") if starter else None,
        startingLevel=CJ[cid]["Column42"], parent=None,
        categoriesContaining=cats_containing(ab), jobs=JOBS[ab], tag="sheet+script"))

job_rules = []
for base, js in JOBS.items():
    for j in js:
        jid = ID_OF[j]; row = CJ[jid]
        uq = row["Column6"]
        actions = [dict(actionId=a["actionId"], name=a["name"], level=a["level"], viaQuest=q) for q in sorted(QS) for a in action_rewards(q) if a["classJob"] == jid and False]
        job_rules.append(dict(
            classJob=jid, abbr=j, nameTC=NAME_TC[jid], baseClass=ABBR[row["Column37"]], baseClassJob=row["Column37"], startingLevel=row["Column42"],
            requiredBaseClassLevel=(QS[uq]["ClassJobLevel[0]"] if uq in QS else None), requiredClassForQuest=dict(id=QS[uq]["ClassJobRequired"], abbr=ABBR.get(QS[uq]["ClassJobRequired"])) if uq in QS else None,
            unlockQuest=questref(uq), soulCrystal=dict(itemId=row["Column5"], name=iname(row["Column5"]), classJobCategory=ITEM_CAT.get(row["Column5"]), categoryTag=("sheet via progression" if ITEM_CAT.get(row["Column5"]) else "missing: Item.ClassJobCategory of the crystal not re-read (soul crystal item to job is the sheet ClassJob.Column5 only)"), label="sheet ClassJob.Column5"),
            relicWeaponQuest=questref(row["Column7"]) if row["Column7"] else None, lastJobQuest=questref(row["Column8"]) if row["Column8"] else None,
            categoriesContaining=cats_containing(j),
            soulCrystalGrantedBy="the unlock quest's Quest.OtherReward (QuestRewardOther %s -> %s) per quest sheet" % (QS[uq]["OtherReward"], (QRO.get(QS[uq]["OtherReward"]) or {}).get("Column0")) if uq in QS else None,
            jobChange=dict(mechanism="equip the soul crystal (job) / equip a base-class weapon (class)", tag="inferred (REFERENCE Kawari change_class_based_on_weapon; not read from a TC sheet)",
                           serverStatus="missing", note="a permanent job change is only ever granted by this unlock quest + crystal, never by a run-level offer (AGENTS.md)")))

later_rules = []
for j in LATER:
    jid = ID_OF[j]; row = CJ[jid]; uq = row["Column6"]
    p = PLANS.get(uq)
    pre = []
    for pq in (p["requirements"]["previousNamed"] if p else []):
        pp = PLANS.get(pq["id"])
        pre.append(dict(id=pq["id"], name=pq["name"], isMSQ=pq["id"] in msq_ids, issuer=(pp or {}).get("issuer"), previous=(pp or {}).get("requirements", {}).get("previousNamed"), steps=[s["type"] for s in (pp or {}).get("steps", [])], label="sheet"))
    later_rules.append(dict(
        classJob=jid, abbr=j, nameTC=NAME_TC[jid], startingLevel=row["Column42"], limitedJob=bool(row["Column49"]), role=catalogue[j]["role"],
        unlockQuest=dict(id=uq, name=qname(uq), level=QS[uq]["ClassJobLevel[0]"], label="sheet"), soulCrystal=dict(itemId=row["Column5"], name=iname(row["Column5"]), label="sheet"),
        startNpc=(p or {}).get("issuer"), receiver=(p or {}).get("receiver"), startTerritoryServed=bool(p and p["issuer"]["territoryId"] in served),
        prerequisiteQuests=pre, requiredClass=("any combat class Lv%s (ClassJobCategory %s)" % (QS[uq]["ClassJobLevel[0]"], p["requirements"]["categoryName"]) if p else None),
        rewardItems=(p or {}).get("rewards", {}).get("items"), capabilities=(p or {}).get("capabilities"), blockedBy=(p or {}).get("blockedBy"),
        lastJobQuest=questref(row["Column8"]) if row["Column8"] else None, relicWeaponQuest=questref(row["Column7"]) if row["Column7"] else None,
        categoriesContaining=cats_containing(j)))

# quest-granted actions / traits for all ARR classes and jobs (and later jobs, by sheet)
GRANTED = []
quest_gated_jobs = [ID_OF[a] for a in BASE] + [ID_OF[j] for js in JOBS.values() for j in js] + [ID_OF[j] for j in LATER]
for qid in sorted(ACTIONS_BY_QUEST):
    for a in action_rewards(qid):
        if a["classJob"] in quest_gated_jobs:
            GRANTED.append(dict(a, quest=dict(id=qid, name=qname(qid), level=QS[qid]["ClassJobLevel[0]"], inPlanFiles=qid in PLANS)))
traits_granted = []
for qid in sorted(TRAITS_BY_QUEST):
    for t in TRAITS_BY_QUEST[qid]:
        if t["classJob"] in quest_gated_jobs:
            traits_granted.append(dict(t, quest=dict(id=qid, name=qname(qid), level=QS[qid]["ClassJobLevel[0]"], inPlanFiles=qid in PLANS)))
disagree = [g for g in GRANTED if g["agreement"] != "both"]

# per-class action level table: which actions come by level, which by quest
by_level = {}
for ab in BASE + [j for js in JOBS.values() for j in js] + LATER:
    jid = ID_OF[ab]
    qg = sorted({(aid) for aid, a in ACT.items() if a.get("ClassJob") == jid and a.get("Name") and a.get("UnlockLink") and a["UnlockLink"] in QS})
    by_level[ab] = dict(actionsWithQuestLink=len(qg), questLinkedActionIds=qg)

QA = S.read(EXD, "QuestAcceptAdditionCondition", None)
join_ids = [b["guildJoinQuest"]["id"] for b in join_rules if b["guildJoinQuest"]] + [q["questId"] for q in later_plans] + [r["unlockQuest"]["id"] for r in job_rules]
accept_extra = dict(sheetRows=len(QA), rowsForThesQuests={str(q): QA[q] for q in join_ids if q in QA}, label="sheet QuestAcceptAdditionCondition (no schema)",
                    note="none of the guild-join, job-unlock or later-job quests has a row: no extra accept condition is stored in the sheet for them")
for b in join_rules:
    for k, v in (b["guildJoinScriptConditions"].get("defines") or {}).items():
        v["questName"] = qname(v["value"]) if isinstance(v, dict) and v.get("value") else None
def instr_quests(name):
    out = []
    for qid, rec in sorted(records.items(), key=lambda kv: int(kv[0])):
        if not any(m["group"] == "class" for m in rec["memberships"]):
            continue
        for u in rec.get("unlockParams", []):
            if isinstance(u, dict) and u.get("instruction") == name:
                out.append(dict(id=int(qid), name=rec["name"], level=rec["level"], value=u.get("value"), classJobAbbr=PLANS[int(qid)]["classJobAbbr"] if int(qid) in PLANS else None))
    return out
tutorial = dict(
    UNLOCK_IMAGE_CLASS_CANGE=dict(quests=instr_quests("UNLOCK_IMAGE_CLASS_CANGE"), label="sheet QuestParams instruction presence; meaning INFERRED from the name (class-change tutorial image): on the Lv10 quest of each of the 8 starting classes"),
    HOW_TO_CLASS_CHANGE=dict(count=len(instr_quests("HOW_TO_CLASS_CHANGE")), label="sheet presence; meaning INFERRED"),
    HOW_TO_JOB=dict(quests=instr_quests("HOW_TO_JOB"), label="sheet presence; first quest of each class + each ARR job unlock quest; meaning INFERRED"),
    UNLOCK_IMAGE_JOBCHANGE=dict(quests=instr_quests("UNLOCK_IMAGE_JOBCHANGE"), label="sheet presence; job unlock quests of PLD MNK WAR DRG BRD WHM BLM SMN SCH; meaning INFERRED"))

rules = dict(
    schema="lane-jobquests-unlock-rules/1", generated="2026-12-07", status="engineering data; no rule was run in a server or client",
    tagLegend={"sheet": "installed TC EXD sheet", "script": "client Lua, static decode", "pack:<path>": "world-evidence-pack data", "inferred": "this lane", "missing": "no source"},
    principle="Permanent class/job change comes from the original quests only: guild-join quest (class), unlock quest + soul crystal (job). Never from a run-level offer (AGENTS.md V3.1).",
    classJobSheetColumns="tools/job_audit/local_excel physical columns of ClassJob: Column5 soul crystal Item, Column6 unlock Quest, Column7 relic-weapon Quest, Column8 last job Quest, Column12 starter weapon Item, Column37 parent class, Column42 starting level, Column49 limited job",
    baseClasses=join_rules, jobs=job_rules, laterJobs=later_rules,
    baseToJob={ab: JOBS[ab] for ab in BASE}, jobToBase={j: ab for ab, js in JOBS.items() for j in js},
    startingLevels={ab: CJ[ID_OF[ab]]["Column42"] for ab in BASE + [j for js in JOBS.values() for j in js] + LATER},
    startingLevelNote="sheet ClassJob.Column42; jobs of ARR start at 30 only through the quest (class level >= 30 required by the unlock quest), the sheet value 1 for PLD..NIN is the row default; later jobs: 30/50/60/70/80, BLU 1 (limited)",
    equipRules=dict(
        weaponChangesClass=dict(rule="equipping a main-hand weapon whose ClassJobCategory belongs to a class switches the active ClassJob to that class (or to the job when the soul crystal of that job is also equipped / the job is unlocked)", tag="inferred (REFERENCE Kawari change_class_based_on_weapon)", serverStatus="missing"),
        soulCrystalChangesJob=dict(rule="equipping the soul crystal Item of a job (ClassJob.Column5) while the base-class weapon is equipped switches the ClassJob to the job; the crystal is granted by the job unlock quest (Quest.OtherReward)", tag="inferred; item ids = sheet", serverStatus="missing"),
        itemCategoryEvidence="starter weapons: Item.ClassJobCategory taken from data/original-client/progression companionLook where present (ITEM_CAT); soul crystals: not available there (gap, recorded per job); ClassJobCategory rows containing each class/job are listed per entry as categoriesContaining (sheet)"),
    questGrantedActions=GRANTED, questGrantedActionDisagreements=disagree, questGrantedTraits=traits_granted,
    questGrantedActionCounts=dict(total=len(GRANTED), arrClassesAndJobs=len([g for g in GRANTED if g["quest"]["inPlanFiles"]]), outsidePlanFiles=len([g for g in GRANTED if not g["quest"]["inPlanFiles"]]),
                                  bothSources=len([g for g in GRANTED if g["agreement"] == "both"]), onlyUnlockLink=len([g for g in GRANTED if g["agreement"] == "only Action.UnlockLink"]),
                                  onlyActionReward=len([g for g in GRANTED if g["agreement"] == "only Quest.ActionReward"])),
    actionsByLevelVsQuest=by_level,
    classUnlockSources=dict(
        questAcceptAdditionCondition=accept_extra, classJobLevel1OnRogJoinQuest=dict(quest=65637, value=QS[65637].get("ClassJobLevel[1]") if 65637 in QS else None, label="sheet (Quest.ClassJobLevel[1], 0 = unused)"),
        tutorialUnlockParams=tutorial,
        rogJoinLevelCondition="missing: no sheet column or script value states an additional class level for the Rogue guild; only the MSQ gate quests in guildJoinScriptConditions.defines (resolved names in questName) appear. Not used."),
    guildJoinScriptNote="the ACN join script (65987) names CLASS_JOB_GOLDSMITH in its GetClassLevel condition; the sheet ClassJobUnlock of the quest is ACN (26): script oddity recorded, sheet wins",
)
json.dump(rules, open(OUT / "unlock-rules.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
json.dump(dict(caps={k: dict(status=v[0], note=v[1]) for k, v in CAP.items()}, blocking=sorted(BLOCKING)), open(OUT / "capabilities.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
print("families", {f: len(v) for f, v in fam_plans.items()}, "later", len(later_plans), "granted", len(GRANTED), "disagree", len(disagree))
