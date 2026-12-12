"""E25-D copy of work/e25c/tools/build_playable_e25c.py. E25-D changes, each labelled "E25-D":
  - "before" (R0 kept list) = work/e25d/out/playable-before-e25d.json (the installed 164-entry list, backed up before this batch);
  - spawn groups default to data/original-client/quests/spawn-groups-e25d.json (E25-D bindings); field spawn files and quest-placed groups
    are told apart: a counted kill whose BNpcName is only in a quest-placed group needs the front to spawn it -> capability "event-enemies";
  - the K1 gate "event enemies without a UI8 ToDo counter" is gone: QuestRules.EventEnemyKilled (E25-D rule K1, IC-E25D-K1-1) completes such a
    step when its group is dead; K2 (event enemies + talk target) stays blocked (OPEN);
  - data-ready.json entries carry no waitsForRules; event-enemy quests carry eventEnemyGroups (Level rows, names, spawn trigger hints) for A.
Run: venv python -X utf8 -B build_playable_e25d.py <outdir>

E25-C header:
E25-C successor of work/e24/quest-tools/build_playable_general.py (E24 GENERAL builder). E25-C changes, each labelled:
  - scene maps read from E25C_SCENES (default data/original-client/quests/scenes) so a refined map set can be tested before install;
  - overlays (generated, evidence per row): data/original-client/quests/kill-bindings.json (BNpcBase -> BNpcName, kill counters),
    data/original-client/quests/npc-placements-e25c.json (ENpc placements for missing territories / rows);
  - instance entry is a capability ("instance-duty") instead of a data block: the data is the ContentFinderCondition link + DutyCleared rule;
  - listing rule R0 (work/e25b/for-A.md): playable.json = the previously listed quests that still pass + new passing quests whose capabilities
    the front serves (FrontServedCapabilities); passing quests with an unserved capability go to data-ready.json ("waits for front: <cap>").
Run: venv python -X utf8 -B build_playable_e25c.py <outdir>

E24 header:
E24 GENERAL builder (owner direction 2026-12-08: whole 2.0 MSQ + every class/job quest Lv1-50, data-driven, no hand-wiring).
Copy of work/e19/quest-tools/build_playable_scenes.py with these gate changes (all implementation_choice, IC-QGEN-1):
  - path gate: any msq:* or class:* membership (was THM-in-Ul'dah only); routeOrder from any of the three MSQ routes;
  - class category: every category; the rules check it per job (ClientQuests.CategoryJobs, E24); start-class variants of every class kept;
  - level <= 50 (was 20);
  - EObj / location steps (interact-eobj, wait-at-location, investigate, enter-area) admitted with capability "eobj-interact" and a
    targetEobj list per step (rules: ClientQuests.Interact / quest-op interact); use-emote -> capability "emote"; attune-aetheryte -> "attune".
  - every gate-passing quest is listed in playable.json with its capability tags; the front's E20 D gate (event_flow._available /
    SUPPORTED_CAPABILITIES) keeps a quest whose capability it does not serve off the offer list, so it never stalls. playable-rules-ready.json
    lists those held quests with the missing capability (FRONT_SERVED below mirrors the front set plus the tags the E19 list already carried).
Unchanged gates: scene map (no unmapped step, no order-dp-only step), placements, kill BNpcName + spawn dataset, UI8 counters, instance entry,
grand company. Output: work/e24/quest-tools/out (install after diff check).

Original header:
Playable / blocked quest lists with the new scene map (lane-scenes). Same selection gates as work/lane-events/tools/build_playable.py
(placement, level <= 20, THM-in-Ul'dah paths, spawn dataset for kills, class variants) except the scene gates, which now use the scene map:
  - scene dispatch must be mapped at >= order-exact for every NPC-interaction step (order-dp-only quests are blocked with that reason);
  - cutscene scenes, item hand-over steps and quest battles are no longer excluded by type but tagged with the capability they need.
Capability tiers (cumulative): A talk/kill/report only (== the previous list's shape), B + cutscene scenes, C + item hand-over, D + quest battle.

E19 copy (work/e19/quest-tools; the lane-scenes original is unchanged). Inputs are the live data/original-client files (byte-identical to the
lane copies on 2026-12-07). Two selection changes, both implementation_choice:
  1. a quest whose only step is "guild-join-dialogue" (the class-guild dialogue, e.g. 65719) is playable with capability "guild-join": the
     front plays its scene and, on the join answer, the rules complete it without reward (RunService.QuestGuildJoin). Its Quest.ClassJobUnlock
     is the class the guild opens, not a start-class restriction: it is written as requirements.classJobUnlock, startClassJobId stays null.
  2. a join variant (no start class, e.g. 65880) is no longer dropped in favour of its start-class sibling (65881) when every previous quest
     of the variant is itself playable: both stay listed, the client offers the one that fits the character, the rules refuse accepting one
     while its alias is active or completed.
Run with the venv python, -I -B: build_playable_scenes.py [outdir] (default work/e19/quest-tools/out). Install = copy playable.json and
playable-blocked.json into data/original-client/quests after the diff check (diff_playable.py)."""
import json, sys, re, collections
from pathlib import Path

import os
HERE = Path(__file__).resolve().parent
ROOT = Path('D:/Download/remake')
OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "work/e25d/out/gen"
OUT.mkdir(parents=True, exist_ok=True)
SC = Path(os.environ.get("E25C_SCENES") or (ROOT / "data/original-client/quests/scenes"))
KB_PATH = Path(os.environ.get("E25C_KILLS") or (ROOT / "data/original-client/quests/kill-bindings.json"))
NP_PATH = Path(os.environ.get("E25C_PLACEMENTS") or (ROOT / "data/original-client/quests/npc-placements-e25d.json"))   # E25-D: + Level-row-only ENpcs
SPAWN_EXTRA = Path(os.environ.get("E25C_SPAWNS") or (ROOT / "data/original-client/quests/spawn-groups-e25d.json"))   # E25-D
NPCS = ROOT / "data/original-client/npcs"
GUILD_JOIN = "guild-join-dialogue"
sys.stdout.reconfigure(encoding="utf-8")

records = json.load(open('C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/st/records-side.json', encoding='utf8'))
index = {q["questId"]: q for q in json.load(open(ROOT / "data/original-client/quests/index-quests.json", encoding="utf8"))["quests"]}
chain = json.load(open(ROOT / "data/story/msq/chain.json", encoding="utf8"))
route = {}
for _rk in ("uldah", "gridania", "limsa"):
    for i, q in enumerate(chain["routes"][_rk]):
        route.setdefault(q, i)
# E25-C: the list before E25-C's install (pinned backup) so a re-run judges the 41 added quests again instead of keeping them by R0
_BEFORE = ROOT / "work/e25d/out/playable-before-e25d.json"   # E25-D: the installed 164-entry list
before = json.load(open(_BEFORE if _BEFORE.exists() else ROOT / "data/original-client/quests/playable.json", encoding="utf8"))
before_blocked = json.load(open(ROOT / "data/original-client/quests/playable-blocked.json", encoding="utf8"))
before["quests"] = []
THM_CATEGORY_NAMES = {"所有職業", "咒術士", "所有（除設限特職）"}
UI8_VARS = ["UI8AL", "UI8AH", "UI8BL", "UI8BH", "UI8CL", "UI8CH", "UI8DL", "UI8DH", "UI8EL", "UI8EH", "UI8FL", "UI8FH"]
MAX_LEVEL = 50
EOBJ_TYPES = {"interact-eobj", "wait-at-location", "investigate", "enter-area"}
# capabilities the original-client front serves now (E24). eobj-interact: rules only (front EObj EventStart routing / arrival rule OPEN);
# emote, attune: no quest-step rule; quest-battle: QB director on the original route not built (kept as in E19 for the existing list).
_cs = open(ROOT / "src/Reimagined.Runs/ClientQuests.cs", encoding="utf8").read()
FRONT_SERVED = set(re.findall(r'"([a-z-]+)"', re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}", _cs).group(1)))
npc_by_base = {}
for f in NPCS.glob("*.json"):
    d = json.load(open(f, encoding="utf8"))
    for n in d["npcs"]:
        npc_by_base.setdefault(n["enpcBaseId"], []).append((d["territory"], n))
if NP_PATH.exists():   # E25-C overlay: ENpc placements from Level rows of territories the npcs/*.json files do not cover
    for n in json.load(open(NP_PATH, encoding="utf8"))["placements"]:
        npc_by_base.setdefault(n["enpcBaseId"], []).append((n["territory"], n))
spawn_terr = {}
for f in (ROOT / "data/original-client/spawns").glob("*.json"):
    if f.stem.isdigit():
        d = json.load(open(f, encoding="utf8"))
        for g in d.get("ambient", []):
            bn = g["bnpcName"]["id"]; bn = bn["value"] if isinstance(bn, dict) else bn; spawn_terr.setdefault(int(bn), set()).add(int(f.stem))
field_names = set(spawn_terr)   # E25-D: names the field spawn files already place (the front's field spawner serves them)
quest_groups = {}
if SPAWN_EXTRA.exists():   # E25-C: spawn groups built from verified placements (spawn-groups-e25c.json); E25-D: -e25d.json
    for g in json.load(open(SPAWN_EXTRA, encoding="utf8"))["groups"]:
        spawn_terr.setdefault(int(g["bnpcNameId"]), set()).add(int(g["territoryId"]))
        quest_groups.setdefault((g["questId"], g["seq"]), []).append(g)
KB = json.load(open(KB_PATH, encoding="utf8")) if KB_PATH.exists() else {"bindings": [], "counters": []}
KBIND = {(b["questId"], b["seq"], b["bnpcBaseId"]): b for b in KB["bindings"] if b.get("bnpcNameId")}
KCOUNT = {(c["questId"], c["seq"], c["todoIndex"]): c for c in KB["counters"] if c.get("var")}


def held_counter_reasons():
    # Binding overlays can supply research candidates. The installed policy still governs admission.
    canonical = ROOT / "data/original-client/quests/kill-bindings.json"
    base = json.loads(canonical.read_bytes()) if KB_PATH.resolve() != canonical.resolve() and canonical.exists() else KB
    reasons = collections.defaultdict(list)
    historical_ids = {q["questId"] for q in before["quests"]}
    held = {(c["questId"], c["seq"], c["todoIndex"]): c["reason"] for c in KB.get("blockedCounters", [])}
    held.update({(c["questId"], c["seq"], c["todoIndex"]): c["reason"] for c in base.get("blockedCounters", [])})
    for (qid, seq, index), reason in held.items():
        if str(qid) not in records: continue
        target = [t for s in records.get(str(qid), {}).get("steps", []) if s.get("seq") == seq
                  for t in s.get("todos", []) if t["todoIndex"] == index]
        tag = f"counter policy OPEN: quest {qid}, seq {seq}, ToDo {index}"
        if len(target) != 1:
            raise ValueError(f"{tag}: expected exactly one native ToDo; review policy")
        if (target[0].get("luaCounter") or {}).get("var"):
            raise ValueError(f"{tag}: source Lua counter conflicts; review source and policy")
        if (qid, seq, index) in KCOUNT:
            raise ValueError(f"{tag}: binding overlay conflicts; review binding and policy")
        if qid in historical_ids:
            raise ValueError(f"{tag}: R0 retention conflicts; review historical entry and policy")
        reasons[qid].append(f"{tag}: {reason}")
    return reasons


COUNTER_HOLDS = held_counter_reasons()


def is_rammbroes_talk(st, sd):
    # 67636 seq1: 調查 belongs to the place name in the ToDo. The quest names ACTOR1,
    # a placed NPC; scene 2 is its completing talk. No EObj is an objective here.
    targets = [(a["kind"], a["id"], a.get("levelId")) for a in st["actors"]
               if a.get("role") in ("target", "area-target")]
    todos = [(t["text"], t["qty"]) for t in st["todos"]]
    return (st.get("seq") == 1 and st["type"] in ("investigate", "talk")
            and targets == [("ENpcResident", 1006725, 4272588)]
            and todos == [("和聖寇伊納克調查地的拉姆布魯斯對話", 1)]
            and any(it["sequence"] == 1 and it["actor"]["id"] == 1006725
                    and it["trigger"] == "talk" and it["headScene"] == 2 and it["completesStep"]
                    for it in (sd or {}).get("interactions", [])))


def totorak_result_binding(qid, step):
    if qid != 66050 or step.get("seq") not in (2, 3):
        return {}
    quest = json.loads((ROOT / "data/story/msq/quests/66050.json").read_bytes())
    duty, = quest["content"]["instanceContent"]
    seq = step["seq"]
    todo, = [t for t in quest["objectives"]["todos"] if t["completesSeq"] == seq]
    expected = (5010000, 1039) if seq == 2 else (5020000, 153)
    result, = [a["id"] for a in todo["targets"] if a["role"] == "content-result"]
    area, = todo["levelDetails"]
    if (duty["cfcId"], duty["territoryId"]) != (1, 1039) or (result, area["territoryId"]) != expected:
        raise ValueError("66050 result conflicts with the native duty or outdoor objective")
    return {"dutyClearCfcId": 1 if seq == 2 else 0}


def correct_copperbell_step(record):
    quest = json.loads((ROOT / "data/story/msq/quests/66196.json").read_bytes())
    content = quest["content"]
    duties = [(i["cfcId"], i["territoryId"]) for i in content["instanceContent"]]
    battles = [(i["questBattleId"], i["territoryIds"]) for i in content["questBattles"]]
    results = [(t["completesSeq"], a["id"]) for t in quest["objectives"]["todos"]
               for a in t["targets"] if a["role"] == "content-result"]
    todo, = [t for t in quest["objectives"]["todos"] if t["index"] == 2]
    areas = [(a["levelId"], a["territoryId"]) for a in todo["levelDetails"]]
    step, = [s for s in record["steps"] if s.get("seq") == 3]
    if (quest["id"] != 66196 or duties != [(3, 1038)] or battles != [(44, [274])]
            or results != [(3, 5010000), (5, 5020000)] or areas != [(4217168, 1038)]
            or step["type"] not in ("quest-battle", "instance-entry")):
        raise ValueError("66196 result conflicts with source objectives for Copperbell and QB44")
    step["type"] = "instance-entry"


def overlay(qid, r, sd):
    """E25-C: BNpcName bindings and kill counters from kill-bindings.json (evidence per row); records.json stays untouched"""
    import copy
    r = copy.deepcopy(r)
    if qid == 66196:
        correct_copperbell_step(r)
    for st in r["steps"]:
        if qid == 67636 and st.get("seq") == 1 and is_rammbroes_talk(st, sd):
            st["type"] = "talk"
        for k in st.get("kill") or []:
            b = KBIND.get((qid, st.get("seq"), k.get("bnpcBaseId")))
            if b and not k.get("bnpcNameId"):
                k["bnpcNameId"], k["bnpcName"], k["bnpcNameLabel"] = b["bnpcNameId"], b["name"], b["evidence"]
                if b.get("rule") == "IC-E25D-KILL-E4":
                    k["nameOnlyBinding"] = True
        for t in st.get("todos", []):
            c = KCOUNT.get((qid, st.get("seq"), t["todoIndex"]))
            if c and (t.get("luaCounter") or {}).get("var") not in UI8_VARS:
                t["luaCounter"] = dict(var=c["var"], max=c.get("max"), evidence=c["evidence"])
    return r


battles = {b["questBattleId"]: b for b in json.load(open(ROOT / "data/original-client/quest-battles/index.json", encoding="utf8"))["battles"]}
RANK = {"structure": 4, "join": 3, "reference": 2, "order-exact": 2, "order-dp": 1}


def level_row_only(eid, terr):
    """E25-D: the ENpc's placements in this territory come only from a quest Level row (npc-placements-e25d.json source=level-row), which the
    front does not load (it reads npcs/<T>.json): the quest needs the front to spawn it (capability event-npc)"""
    ps = [n for t, n in npc_by_base.get(eid, []) if t == terr]
    return bool(ps) and all(n.get("source") == "level-row" for n in ps)


def npc_ref(a):
    return dict(enpcBaseId=a["id"], name=a.get("name"), territoryId=a.get("territoryId"), levelRow=a.get("levelId"), position=a.get("position"), evidence=a.get("placementLabel"))


def evaluate(qid, r, sd):
    why = list(COUNTER_HOLDS.get(qid, ()))
    caps = set()
    groups = {m["group"] + ":" + m["name"] for m in r["memberships"]}
    if not any(g.startswith(("msq:", "class:", "side:")) for g in groups):
        why.append("not an MSQ or class/job quest (groups %s)" % sorted(groups))
    types = [s["type"] for s in r["steps"]]
    allowed = {"accept", "talk", "kill", "report", "accept-and-complete", "deliver-item", "quest-battle"} | EOBJ_TYPES | {"use-emote", "attune-aetheryte"}
    if set(types) & EOBJ_TYPES:
        caps.add("eobj-interact")
    if "use-emote" in types:
        caps.add("emote")
    if "attune-aetheryte" in types:
        caps.add("attune")
    # E25-C: step types the E25-B rules handle (QuestRules.DutyCleared, use-action-at-location) are admitted with their front capability
    allowed = allowed | {"instance-entry", "use-action-at-location"}
    if "instance-entry" in types:
        caps.add("instance-duty")
    if "use-action-at-location" in types:
        caps.add("use-action")
    if types == [GUILD_JOIN]:      # E19: single-step guild dialogue (scene + rules QuestGuildJoin)
        caps.add("guild-join")
        allowed = allowed | {GUILD_JOIN}
    if not set(types) <= allowed:
        why.append("step types %s need systems not available (interact/instance/attune/guild-join)" % sorted(set(types) - allowed))
    if "deliver-item" in types:
        caps.add("hand-over")
    if "quest-battle" in types or r["questBattles"]:
        caps.add("quest-battle")
        for b in r["questBattles"]:
            e = (battles.get(b["questBattleId"]) or {}).get("entry")
            # E25-C: the (refined) scene map's battle-prompt interaction counts when it reaches order-exact
            sm = [m for m in (sd or {}).get("interactions", []) if (m.get("startsQuestBattle") or {}).get("questBattleId") == b["questBattleId"]]
            if sm and max(RANK.get(m["confidence"], 0) for m in sm) >= 2:
                e = dict(confidence="order-exact", source="scene map " + ",".join("%s:%s" % (m["sequence"], m["headScene"]) for m in sm))
            if not e:
                why.append("quest battle %d: no entry interaction aligned" % b["questBattleId"])
            elif RANK.get(e["confidence"], 0) < 2:
                why.append("quest battle %d: entry only at order-dp (owner check)" % b["questBattleId"])
    if r.get("instances"):
        caps.add("instance-duty")   # E25-C: data = Quest.InstanceContent -> ContentFinderCondition + DutyCleared rule; front: duty entry/clear (R6)
    if r["level"] > MAX_LEVEL:
        why.append("level %d > %d (outside the first list)" % (r["level"], MAX_LEVEL))
    cat = r["requirements"]["classJobCategory"]["name"]
    scv = r["requirements"].get("startClassVariant")
    if r["requirements"].get("grandCompany"):
        why.append("grand company requirement")
    # scene gate
    if sd is None:
        why.append("no scene map")
    else:
        if sd["readiness"]["stepsWithoutMapping"]:
            why.append("steps %s have no scene mapping" % sd["readiness"]["stepsWithoutMapping"])
        if sd["readiness"]["stepsWithOrderDpOnly"]:
            why.append("steps %s are mapped by order alone (order-dp): measure in the client first" % sd["readiness"]["stepsWithOrderDpOnly"])
        if any(m["hasCutscene"] for m in sd["interactions"] if m["completesStep"] or m["sequence"] in (0, 255)):
            caps.add("cutscene")
        if any(m["needsFadeOrZoneMove"] for m in sd["interactions"] if m["completesStep"] or m["sequence"] in (0, 255)):
            caps.add("scene-zone-move")
    # actors
    for role in ("issuer", "receiver"):
        a = r.get(role)
        if not a or not a.get("territoryId") or not a.get("position"):
            why.append("%s has no placement" % role); continue
        placed = npc_by_base.get(a["id"], [])
        if not placed:
            why.append("%s ENpc %s (%s) is not in the placement files (territory %s)" % (role, a["id"], a.get("name"), a["territoryId"]))
        elif a["territoryId"] not in {t for t, _ in placed}:
            why.append("%s ENpc %s is placed in territory %s but the quest row sits in %s (opening/instance variant)" % (role, a["id"], sorted({t for t, _ in placed}), a["territoryId"]))
        elif level_row_only(a["id"], a["territoryId"]):
            caps.add("event-npc")   # E25-D
    for st in r["steps"]:
        if st["type"] in EOBJ_TYPES and not [a for a in st.get("actors", []) if a.get("kind") == "EObj"] and not any(t.get("areaLevelRows") for t in st.get("todos", [])):
            why.append("%s step %d has no EObj target or area row" % (st["type"], st["seq"]))
        if st["type"] in ("talk", "deliver-item"):
            for a in st.get("actors", []):
                if a.get("role") == "target" and a["id"] not in npc_by_base:
                    why.append("%s target %s not placed" % (st["type"], a["id"]))
                elif a.get("role") == "target" and a.get("territoryId") and level_row_only(a["id"], a["territoryId"]):
                    caps.add("event-npc")   # E25-D
        kills = st.get("kill") or []
        for k in kills:
            nid = k.get("bnpcNameId")
            if k.get("todoIndex") == 255:
                # E25-C: ToDo-255 listeners are event enemies spawned at a Level row (client-sheet listener + Level), not ToDo counters
                caps.add("event-enemies")
                if k.get("nameOnlyBinding"):
                    why.append("event enemy BNpcBase %s: name inferred, spawn membership and trigger unverified" % k["bnpcBaseId"])
                if not nid:
                    why.append("kill target BNpcBase %s has no BNpcName" % k["bnpcBaseId"])
                if not k.get("layoutLevelRow"):
                    why.append("event enemy BNpcBase %s has no Level row (no spawn placement)" % k["bnpcBaseId"])
                continue
            if not nid:
                why.append("kill target BNpcBase %s has no BNpcName" % k["bnpcBaseId"])
            elif nid not in spawn_terr:
                why.append("kill target %s (BNpcName %s) has no spawn dataset group" % (k.get("bnpcName"), nid))
            elif nid not in field_names:
                caps.add("event-enemies")   # E25-D: only a quest-placed group (Level row) places it: the front must spawn it
            kv = next(((t.get("luaCounter") or {}).get("var") for t in st.get("todos", []) if t["todoIndex"] == k["todoIndex"]), None)
            if kv not in UI8_VARS:   # E24: the kill's own ToDo must carry a UI8 counter (66335, 66537 had none)
                why.append("kill target %s: ToDo %s has no UI8 counter" % (k.get("bnpcName"), k["todoIndex"]))
        if st["type"] == "kill" and kills and all(k.get("todoIndex") == 255 for k in kills):
            # E25-C: event-enemy-only kill step. K1 = no ENpc target in the step: the step completes when the listed event enemies die
            # (INFERRED; Sapphire 3.3 66054 onBNpcKill layout Enemy0 -> setUI8 + setSeq, reference). K2 = the step also has an ENpc target:
            # talk after an ambush -- whether the kills are required is OPEN (server script), so the quest stays blocked.
            if any(a.get("kind") == "ENpcResident" and a.get("role") in ("target", "area-target") for a in st.get("actors", [])):
                why.append("kill: event enemies + talk target (K2): kill requirement OPEN")
            # E25-D: K1 without a ToDo counter is served by QuestRules.EventEnemyKilled (IC-E25D-K1-1): no gate
        elif st["type"] == "kill":
            for t in st.get("todos", []):
                v = (t.get("luaCounter") or {}).get("var")
                if v not in UI8_VARS:
                    why.append("kill counter var %r not a UI8 nibble" % v)
    return why, caps


def tier(caps):
    return "D" if "quest-battle" in caps else "C" if "hand-over" in caps else "B" if caps & {"cutscene", "scene-zone-move"} else "A"


def kqty(st, k):
    """E24: same rule as work/lane-batch2-prep/tools/build_batch2.py (sheet ToDoQty, else the Lua counter max)."""
    if k.get("toDoQty"):
        return k["toDoQty"]
    for t in st.get("todos", []):
        if t["todoIndex"] == k["todoIndex"]:
            return (t.get("luaCounter") or {}).get("max") or 0
    return 0


def plan(qid, r, sd, caps):
    steps = []
    for st in r["steps"]:
        if st.get("seq") is None:   # E24: quest-battle placement record without a sequence (written to questBattles below, not a step)
            continue
        its = [m for m in (sd["interactions"] if sd else []) if m["sequence"] == st["seq"] and m["actor"]["listenerKind"] in ("offer", "npc", "eobj", "duty")]
        flat = []
        if len(its) == 1 or st["seq"] in (0,):
            for m in its[:1]:
                flat = [dict(scene=x["scene"], offer=x["offer"], accepted=x["accepted"], reward=x["reward"], completed=x["completed"]) for x in m["scenes"]]
        steps.append(dict(
            seq=st["seq"], type=st["type"],
            **totorak_result_binding(qid, st),
            targetEnpc=[npc_ref(a) for a in st.get("actors", []) if a.get("role") in ("issuer", "target", "area-target") and a.get("kind") == "ENpcResident"],  # E25-C: + area-target (talk to N NPCs)
            todos=[dict(index=t["todoIndex"], text=t["text"], qty=t["qty"], counter=(t.get("luaCounter") or {}).get("var"), counterMax=(t.get("luaCounter") or {}).get("max")) for t in st.get("todos", [])],
            kills=[dict(bnpcNameId=k.get("bnpcNameId"), name=k.get("bnpcName"), qty=kqty(st, k), qtySource=("sheet ToDoQty" if k.get("toDoQty") else "script counter max (Lua GetTodoArgs)"), todoIndex=k["todoIndex"],
                        counter=next(((t.get("luaCounter") or {}).get("var") for t in st.get("todos", []) if t["todoIndex"] == k["todoIndex"]), None),
                        **({"eventEnemy": dict(levelRow=k.get("layoutLevelRow"), placement=k.get("layoutLevelRowDetail"), evidence="client-sheet listener (ToDo 255) + Level row")} if k.get("todoIndex") == 255 else {}),
                        bnpcBaseId=k["bnpcBaseId"], nameEvidence=k.get("bnpcNameLabel"), spawnTerritories=sorted(spawn_terr.get(k["bnpcNameId"], [])))
                   for k in (st.get("kill") or [])],
            scenes=flat,    # flat list only when the step has a single interaction (old consumers); otherwise read `interactions`
            interactions=[dict(actorId=m["actor"]["id"], actorName=m["actor"]["name"], trigger=m["trigger"], headScene=m["headScene"],
                               confidence=m["confidence"], playPlan=m["playPlan"], hasCutscene=m["hasCutscene"], handsOverItems=m["handsOverItems"],
                               tradeItems=m["tradeItems"], startsQuestBattle=m["startsQuestBattle"], completesStep=m["completesStep"]) for m in its],
            targetEobj=[dict(eobjId=a["id"], name=a.get("name"), territoryId=a.get("territoryId"), levelRow=a.get("levelId"), position=a.get("position"),
                             radius=a.get("radius"), evidence=a.get("placementLabel")) for a in st.get("actors", []) if a.get("kind") == "EObj"],
            areaRows=[dict(todoIndex=t["todoIndex"], rows=t.get("areaLevelRows")) for t in st.get("todos", []) if t.get("areaLevelRows")] if st["type"] in EOBJ_TYPES else [],
            journalText=(st.get("journalText") or {}).get("text"),
            # E25-B: emote / action ids and the step's quest battle (records, client-lua-static / client-sheet) for the generic step rules
            **({"emoteIds": st["emoteIds"]} if st.get("emoteIds") else {}), **({"actionIds": st["actionIds"]} if st.get("actionIds") else {}),
            **({"questBattleId": st["questBattleId"]} if st.get("questBattleId") else {})))
    req = dict(categoryName=r["requirements"]["classJobCategory"]["name"], categoryId=r["requirements"]["classJobCategory"]["id"],
               startClassJobId=(r["requirements"].get("startClassVariant") or {}).get("classJobId"),
               previous=[p["id"] for p in r["requirements"]["previousQuests"] if p and p.get("id")],
               previousJoin=r["requirements"]["previousQuestJoin"], evidence="client-sheet")
    if "guild-join" in caps:
        # E19: Quest.ClassJobUnlock on a guild-join quest names the class the guild opens (lane-jobquests isStartClassVariant=False for this kind);
        # the rules read startClassJobId as a start-class restriction, so it is not written there (implementation_choice IC-Q-GUILD-1)
        req["classJobUnlock"] = req.pop("startClassJobId")
        req["startClassJobId"] = None
        req["classJobUnlockNote"] = "client-sheet Quest.ClassJobUnlock; read as the class the guild opens, not a start class (implementation_choice IC-Q-GUILD-1)"
    return dict(
        questId=qid, name=r["name"], nativeId=r["nativeId"], level=r["level"], genre=r["genre"],
        groups=[m["group"] + ":" + m["name"] for m in r["memberships"]],
        requirements=req,
        issuer=npc_ref(r["issuer"]), receiver=npc_ref(r["receiver"]), steps=steps,
        rewards=dict(gil=r["rewards"]["gil"], expFactor=r["rewards"]["expFactor"], expAmount=None,
                     items=[dict(itemId=i["itemId"], name=i["name"], count=i["count"]) for i in r["rewards"]["items"]],
                     optionalItems=[dict(itemId=i["itemId"], name=i["name"], count=i["count"]) for i in r["rewards"]["optionalItems"]],
                     systemRewards=r["rewards"]["systemRewards"], evidence="client-sheet"),
        sceneDispatch=(index.get(qid) or {}).get('sceneDispatch'), clientEvidenceComplete=(index.get(qid) or {}).get('clientEvidenceComplete'), routeOrder=route.get(qid),
        questBattles=[dict(questBattleId=st.get("questBattleId"), placementCandidate=st.get("placementCandidate"), evidence=st.get("evidence"))
                      for st in r["steps"] if st.get("seq") is None and st["type"] == "quest-battle"],
        instances=[dict(cfcId=i.get("cfcId"), name=i.get("name"), territoryId=i.get("territoryId"), levelRequired=i.get("levelRequired"), evidence=i.get("label"))
                   for i in (r.get("instances") or [])],   # E25-B: instance-entry steps advance on QuestRules.DutyCleared(cfcId)
        capabilities=sorted(caps), tier=tier(caps), sceneMapFile="scenes/%d.json" % qid, sceneSchema=2)


import gzip
_QA = collections.defaultdict(set)   # E25-D: Questionable (community, T3) spawn trigger per (quest, seq): a hint for the front, never a rule
_qa_path = ROOT / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/stats_questionable_combat_targets_community.jsonl.gz"
if _qa_path.exists():
    for _l in gzip.open(_qa_path, "rt", encoding="utf8"):
        _x = json.loads(_l)
        if _x.get("quest_id", "").isdigit() and str(_x.get("sequence", "")).isdigit():
            _QA[(int(_x["quest_id"]), int(_x["sequence"]))].add(_x.get("enemy_spawn_type"))


def EVG(q):
    """E25-D: per step, the event enemies the front must spawn (distinct Level rows) and what may trigger the spawn"""
    out = []
    for st in q["steps"]:
        mem = {}
        for k in st.get("kills", []):
            lr = (k.get("eventEnemy") or {}).get("levelRow")
            if lr:
                mem.setdefault(lr, dict(levelRow=lr, bnpcNameId=k["bnpcNameId"], name=k["name"], bnpcBaseId=k["bnpcBaseId"], placement=k["eventEnemy"].get("placement")))
        placed = {}
        observations = []
        for group in quest_groups.get((q["questId"], st["seq"]), []):
            if group["kind"] == "event-enemy":
                continue
            for p in group["placements"]:
                row = p["levelRow"]
                member = dict(levelRow=row, bnpcNameId=group["bnpcNameId"], name=group["tcName"], bnpcBaseId=p["bnpcBaseId"],
                              position=p["position"], territoryId=group["territoryId"])
                if group["kind"] == "quest-gated field group" and row is None:
                    observations.append(member)
                    continue
                if type(row) is not int or row <= 0 or placed.setdefault(row, member) != member:
                    raise ValueError(f"invalid or conflicting counted placement: quest {q['questId']}, sequence {st['seq']}, Level {row}")
        groups = []
        if mem:
            groups.append(dict(kind="K1 event enemies (rules: quest-op event-enemy-kill by Level row)", members=list(mem.values())))
        if placed:
            groups.append(dict(kind="counted kill placed by a quest Level row (rules: ordinary kill credit by BNpcName)", members=list(placed.values())))
        if observations:
            groups.append(dict(kind="quest-gated field observations (no native Level row)", members=[], fieldObservations=observations))
        for group in groups:
            out.append(dict(seq=st["seq"], **group, stepEobjTargets=[e["eobjId"] for e in st.get("targetEobj", [])],
                            todo=[t["text"] for t in st.get("todos", [])],
                            questionableSpawnType=sorted(x for x in _QA.get((q["questId"], st["seq"]), ()) if x),
                            spawnWindowNote="Quest listener actorSpawnSeq/actorDespawnSeq per member in spawn-groups-e25d.json"))
    return out


playable, blocked, DEFS = [], [], []
for qid in sorted(int(k) for k in records):
    r = records[str(qid)]
    sp = SC / f"{qid}.json"
    if not sp.exists():     # E25-C: an overlay scene dir holds only the refined files
        sp = ROOT / "data/original-client/quests/scenes" / f"{qid}.json"
    sd = json.load(open(sp, encoding="utf8")) if sp.exists() else None
    # step list must be typed: the previous gate stepListComplete is replaced by "every step typed and every NPC step mapped"; keep placements gate
    if not r["completeness"].get("stepsTyped"):
        continue
    r = overlay(qid, r, sd)
    why, caps = evaluate(qid, r, sd)
    try:   # E25-C: a step definition for every typed quest (rules-loadable; gates recorded), definitions.json
        _d = plan(qid, r, sd, caps); _d["gates"] = why; DEFS.append(_d)
    except Exception as _e:  # noqa: BLE001
        DEFS.append(dict(questId=qid, name=r["name"], definitionError=repr(_e), gates=why))
    if why:
        blocked.append(dict(questId=qid, name=r["name"], level=r["level"], reasons=why, capabilities=sorted(caps), groups=[m["group"] + ":" + m["name"] for m in r["memberships"]]))
    else:
        playable.append(plan(qid, r, sd, caps))
ids = {q["questId"] for q in playable}
aliases = {}
for qid, r in records.items():
    scv = r["requirements"].get("startClassVariant")
    if scv:
        for oid, o in records.items():
            if oid != qid and o["name"] == r["name"] and o["issuer"]["id"] == r["issuer"]["id"] and not o["requirements"].get("startClassVariant"):
                aliases.setdefault(int(oid), set()).add(int(qid)); aliases.setdefault(int(qid), set()).add(int(oid))
variant_dropped = []
for q in list(playable):
    for o in aliases.get(q["questId"], []):
        if o in ids and records[str(o)]["requirements"].get("startClassVariant") and not records[str(q["questId"])]["requirements"].get("startClassVariant"):
            prev = q["requirements"]["previous"]
            if prev and all(p in ids for p in prev):   # E19: the join variant's own chain is playable (65880 after 65719): keep both
                q["variantOf"] = dict(questId=o, kept=True, why="join variant for a character coming from another class (start-class variant %d); its previous quests %s are playable, so both are listed (E19, implementation_choice)" % (o, prev))
                continue
            playable.remove(q); variant_dropped.append(dict(questId=q["questId"], name=q["name"], alternativeOf=o, why="join variant for a character coming from another class; the THM start-class variant is %d" % o))
            ids.discard(q["questId"])
            break
def key(q):
    return (q["level"], 0, q["routeOrder"], q["questId"]) if q["routeOrder"] is not None else (q["level"], 1, 0, q["questId"])
ordered, seen = [], set()
def visit(q):
    if q["questId"] in seen:
        return
    seen.add(q["questId"])
    for p in q["requirements"]["previous"]:
        for cand in [p] + sorted(aliases.get(p, [])):
            if cand in ids and cand not in seen:
                visit(next(x for x in playable if x["questId"] == cand))
    ordered.append(q)
for q in sorted(playable, key=key):
    visit(q)
done = set()
for i, q in enumerate(ordered):
    need = []
    for p in q["requirements"]["previous"]:
        if not (({p} | aliases.get(p, set())) & done):
            need.append(p)
    join_any = q["requirements"]["previousJoin"] == "any"
    prev = q["requirements"]["previous"]
    q["order"] = i
    q["needsTestGrant"] = [] if (not prev or (join_any and len(need) < len(prev))) else need
    q["prerequisitesInList"] = not q["needsTestGrant"]
    done.add(q["questId"])
tiers = collections.Counter(q["tier"] for q in ordered)
cum = {t: sum(tiers[x] for x in "ABCD"[:"ABCD".index(t) + 1]) for t in "ABCD"}
before_ids = [q["questId"] for q in before["quests"]]
doc = dict(schema="original-client-playable-quests/2", status="engineering data; selection thresholds are implementation_choice; no scene was played; order-dp mappings are excluded",
           selection=dict(maxLevel=MAX_LEVEL, classCategories=sorted(THM_CATEGORY_NAMES), stepTypes=["accept", "talk", "kill", "report", "deliver-item", "quest-battle", GUILD_JOIN + " (single-step only)"],
                          sceneGate="every NPC step mapped at >= order-exact (structure, join, reference override, order-exact); cutscene / hand-over / quest battle / guild-join tagged as capabilities",
                          excludes="interact/instance/attune steps, guild-join inside a longer step list, unplaced issuer/receiver/target, kill target without BNpcName or spawn dataset group, issuer placed only in another territory variant, order-dp-only scene mapping",
                          joinVariants="E19: a join variant is listed next to its start-class sibling when its previous quests are playable (variantOf); otherwise it is in variantsNotListed",
                          builder="work/e19/quest-tools/build_playable_scenes.py (E19 copy of work/lane-scenes/build_playable_scenes.py)"),
           uiVarNibbles=before["uiVarNibbles"], variantsNotListed=variant_dropped,
           aliases={str(k): sorted(v) for k, v in aliases.items() if k in ids or any(x in ids for x in v)},
           tiers=dict(A="talk/kill/report (previous list's shape)", B="+ cutscene scenes / fade-zone-move scenes (scene_flow)", C="+ item hand-over (scene_flow, carrier M2)", D="+ quest battle (QuestBattleRun, M4)"),
           quests=ordered)
served = [q for q in ordered if set(q["capabilities"]) <= FRONT_SERVED]
rules_ready = [dict(questId=q["questId"], name=q["name"], level=q["level"], groups=q["groups"], frontMissing=sorted(set(q["capabilities"]) - FRONT_SERVED))
               for q in ordered if not set(q["capabilities"]) <= FRONT_SERVED]
doc["selection"].update(maxLevel=MAX_LEVEL, classCategories="all (rules check per job: ClientQuests.CategoryJobs)", frontServed=sorted(FRONT_SERVED),
                        builder="work/e24/quest-tools/build_playable_general.py (E24 general copy of the E19 builder, IC-QGEN-1)")
# E25-C R0: keep every previously listed quest that still passes; add a new one only when the front serves all its capabilities
before_listed = set(before_ids)
data_ready = [q for q in ordered if q["questId"] not in before_listed and not set(q["capabilities"]) <= FRONT_SERVED]
ordered = [q for q in ordered if q["questId"] in before_listed or set(q["capabilities"]) <= FRONT_SERVED]
# R0: a previously listed quest that no longer passes keeps its old entry (the live front's list never shrinks behind its back);
# it is placed before the first listed quest that names it as previous, so order / test-grant flags stay right
kept_ids = {q["questId"] for q in ordered}
for q in before["quests"]:
    if q["questId"] not in kept_ids:
        q = dict(q); q["e25cKept"] = "previously listed; current gates: %s" % "; ".join(next((b["reasons"] for b in blocked if b["questId"] == q["questId"]), ["not evaluated"]))
        pos = next((i for i, x in enumerate(ordered) if q["questId"] in x["requirements"]["previous"]), len(ordered))
        ordered.insert(pos, q)
done = set()
for i, q in enumerate(ordered):     # E25-C: order / test-grant flags recomputed over the listed quests only
    need = [p for p in q["requirements"]["previous"] if not (({p} | aliases.get(p, set())) & done)]
    prev = q["requirements"]["previous"]
    q["order"] = i
    q["needsTestGrant"] = [] if (not prev or (q["requirements"]["previousJoin"] == "any" and len(need) < len(prev))) else need
    q["prerequisitesInList"] = not q["needsTestGrant"]
    done.add(q["questId"])
# E25-C: a previously listed entry stays as installed (E21/E24/E25-B keys untouched); only the list-level order / test-grant flags follow the new list
old_by = {q["questId"]: q for q in before["quests"]}
for i, q in enumerate(ordered):
    if q["questId"] in old_by:
        keep = dict(old_by[q["questId"]])
        if q["questId"] == 67636:
            # R0 preserves the installed record. Carry only the verified correction across
            # that merge, retaining old-only keys and every other step and capability.
            corrected = next((s for s in q["steps"] if s["seq"] == 1 and s["type"] == "talk"), None)
            if corrected is not None and "eobj-interact" not in q["capabilities"]:
                keep["capabilities"] = [c for c in keep["capabilities"] if c != "eobj-interact"]
                keep["steps"] = [dict(s, type="talk", areaRows=corrected["areaRows"]) if s["seq"] == 1 else s
                                 for s in keep["steps"]]
        for k in ("order", "needsTestGrant", "prerequisitesInList"):
            if k in q:
                keep[k] = q[k]
        if "e25cKept" in q:
            keep["e25cKept"] = q["e25cKept"]
        ordered[i] = keep
    ordered[i]["order"] = i
if before.get("enrichedBy"):
    doc["enrichedBy"] = before["enrichedBy"]
# R0 can restore a step from a list predating the result ID. Reconcile both catalogs
# only after the retained entries have been merged. This is a result binding, not entry authorization.
def bind_seagrot_result():
    quest = json.loads((ROOT / "data/story/msq/quests/66079.json").read_bytes())
    battle = json.loads((ROOT / "data/original-client/quest-battles/35.json").read_bytes())
    links = [(b["instruction"], b["questBattleId"], b["linkedQuest"]) for b in quest["content"]["questBattles"]]
    results = [(t["completesSeq"], a["id"]) for t in quest["objectives"]["todos"]
               for a in t["targets"] if a["role"] == "content-result"]
    listeners = [(r["sequence"], r["listener"]) for r in battle["dutyListenerRows"]]
    if (quest["id"] != 66079 or links != [("QUESTBATTLE0", 35, 66079)] or battle["quest"]["id"] != 66079
            or battle["questBattleId"] != 35 or battle["resultSequence"] != 2 or results != [(2, 5020000)] or listeners != results):
        raise ValueError("66079 result binding no longer matches quest and battle sources")
    for catalog in (DEFS, ordered):
        target, = [q for q in catalog if q["questId"] == 66079]
        step, = [st for st in target["steps"] if st["type"] == "quest-battle"]
        if step["seq"] != 2 or step.get("questBattleId", 35) != 35:
            raise ValueError("66079 generated result step conflicts with the verified binding")
        step["questBattleId"] = 35


def bind_verified_battle_result(quest):
    """Bind a victory only to one native quest battle, result listener, journal ToDo and generated battle step."""
    qid = quest["questId"]
    record = records[str(qid)]
    links = record.get("questBattles") or []
    steps = [step for step in quest["steps"] if step["type"] == "quest-battle"]
    if len(links) != 1 or len(steps) != 1:
        return
    link, step = links[0], steps[0]
    battle_id = link["questBattleId"]
    if battle_id not in battles:
        return
    battle = json.loads((ROOT / f"data/original-client/quest-battles/{battle_id}.json").read_bytes())
    if (link.get("instruction") != "QUESTBATTLE0" or link.get("linkedQuest") != qid
            or record["defines"].get("QUESTBATTLE0") != battle_id or (battle.get("quest") or {}).get("id") != qid
            or not (battle.get("sheet") or {}).get("levelSync")):
        return
    listeners = [(row["index"], row["actorSpawnSeq"]) for row in record["listenerParamsRaw"] if row["listener"] == 5020000]
    battle_listeners = [(row["row"], row["sequence"]) for row in battle["dutyListenerRows"] if row["listener"] == 5020000]
    seq = step["seq"]
    if len(listeners) != 1 or listeners != battle_listeners or listeners[0][1] != seq or battle.get("resultSequence") != seq:
        return
    todos = [todo for source_step in record["steps"] if source_step.get("seq") == seq
             for todo in source_step.get("todos", []) if todo.get("completesSeq") == seq]
    if len(todos) != 1 or todos[0]["todoIndex"] not in {todo["index"] for todo in step["todos"]}:
        return
    if step.get("questBattleId") not in (None, 0, battle_id):
        raise ValueError(f"{qid} sequence {seq}: generated result conflicts with native battle {battle_id}")
    step["questBattleId"] = battle_id


pass
for quest in DEFS + ordered:
    bind_verified_battle_result(quest)
doc["quests"] = ordered
json.dump(dict(schema="e25c-quest-definitions/1", note="plan() of every typed quest (playable.json shape per quest) with its open gates; rules-loadable for engine checks, NOT an offer list",
               count=len(DEFS), quests=DEFS), open(OUT / "definitions.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
json.dump(dict(schema="e25c-quests-data-ready/1", note="every data gate passes; not listed in playable.json because the front does not serve a capability yet (R0)",
               frontServed=sorted(FRONT_SERVED), count=len(data_ready),
               quests=[dict(questId=q["questId"], name=q["name"], level=q["level"], groups=q["groups"], waitsForFront=sorted(set(q["capabilities"]) - FRONT_SERVED),
                           **({"eventEnemyGroups": EVG(q)} if "event-enemies" in q["capabilities"] else {})) for q in data_ready]),
          open(OUT / "data-ready.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
json.dump(doc, open(OUT / "playable.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
json.dump(dict(schema="original-client-playable-rules-ready/1", note="every gate passes; one capability is not served by the front yet", count=len(rules_ready), quests=rules_ready),
          open(OUT / "playable-rules-ready.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
json.dump(dict(schema="original-client-playable-blocked/2", count=len(blocked), blocked=blocked), open(OUT / "playable-blocked.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
reasons = collections.Counter()
for b in blocked:
    for w in b["reasons"]:
        reasons[re.sub(r"\d+", "N", w)[:90]] += 1
summary = dict(before=dict(stepListCompleteQuests=112, playable=len(before["quests"]), blocked=before_blocked["count"], playableIds=before_ids),
               after=dict(playable=len(ordered), tiers=dict(tiers), cumulativeTiers=cum, blockedOfScoped=len(blocked), playableIds=[q["questId"] for q in ordered],
                          previousPlayableStillPlayable=sorted(set(before_ids) & {q["questId"] for q in ordered}),
                          previousPlayableLost=sorted(set(before_ids) - {q["questId"] for q in ordered})),
               topBlockReasons=reasons.most_common(14))
json.dump(summary, open(OUT / "playable-before-after.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in summary.items()}, ensure_ascii=False, indent=1)[:3500])
