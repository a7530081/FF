"""Playable / blocked quest lists with the new scene map (lane-scenes). Same selection gates as work/lane-events/tools/build_playable.py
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

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / "out"
OUT.mkdir(parents=True, exist_ok=True)
(HERE / "results").mkdir(exist_ok=True)
SC = ROOT / "data/original-client/quests/scenes"
NPCS = ROOT / "data/original-client/npcs"
GUILD_JOIN = "guild-join-dialogue"
sys.stdout.reconfigure(encoding="utf-8")

records = json.load(open(ROOT / "work/quest-data/cache/records.json", encoding="utf8"))
index = {q["questId"]: q for q in json.load(open(ROOT / "data/original-client/quests/index-quests.json", encoding="utf8"))["quests"]}
chain = json.load(open(ROOT / "data/story/msq/chain.json", encoding="utf8"))
route = {q: i for i, q in enumerate(chain["routes"]["uldah"])}
before = json.load(open(ROOT / "data/original-client/quests/playable.json", encoding="utf8"))
before_blocked = json.load(open(ROOT / "data/original-client/quests/playable-blocked.json", encoding="utf8"))
THM_CATEGORY_NAMES = {"所有職業", "咒術士", "所有（除設限特職）"}
UI8_VARS = ["UI8AL", "UI8AH", "UI8BL", "UI8BH", "UI8CL", "UI8CH", "UI8DL", "UI8DH", "UI8EL", "UI8EH", "UI8FL", "UI8FH"]
MAX_LEVEL = 20
npc_by_base = {}
for f in NPCS.glob("*.json"):
    d = json.load(open(f, encoding="utf8"))
    for n in d["npcs"]:
        npc_by_base.setdefault(n["enpcBaseId"], []).append((d["territory"], n))
spawn_terr = {}
for f in (ROOT / "data/original-client/spawns").glob("*.json"):
    if f.stem.isdigit():
        d = json.load(open(f, encoding="utf8"))
        for g in d.get("ambient", []):
            bn = g["bnpcName"]["id"]; bn = bn["value"] if isinstance(bn, dict) else bn; spawn_terr.setdefault(int(bn), set()).add(int(f.stem))
battles = {b["questBattleId"]: b for b in json.load(open(ROOT / "data/original-client/quest-battles/index.json", encoding="utf8"))["battles"]}
RANK = {"structure": 4, "join": 3, "reference": 2, "order-exact": 2, "order-dp": 1}


def npc_ref(a):
    return dict(enpcBaseId=a["id"], name=a.get("name"), territoryId=a.get("territoryId"), levelRow=a.get("levelId"), position=a.get("position"), evidence=a.get("placementLabel"))


def evaluate(qid, r, sd):
    why = []
    caps = set()
    groups = {m["group"] + ":" + m["name"] for m in r["memberships"]}
    if not groups & {"class:THM-BLM", "msq:uldah"}:
        why.append("not on a THM-in-Ul'dah path (groups %s)" % sorted(groups))
    types = [s["type"] for s in r["steps"]]
    allowed = {"accept", "talk", "kill", "report", "accept-and-complete", "deliver-item", "quest-battle"}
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
            if not e:
                why.append("quest battle %d: no entry interaction aligned" % b["questBattleId"])
            elif RANK.get(e["confidence"], 0) < 2:
                why.append("quest battle %d: entry only at order-dp (owner check)" % b["questBattleId"])
    if r.get("instances"):
        why.append("instance entry")
    if r["level"] > MAX_LEVEL:
        why.append("level %d > %d (outside the first list)" % (r["level"], MAX_LEVEL))
    cat = r["requirements"]["classJobCategory"]["name"]
    scv = r["requirements"].get("startClassVariant")
    if cat not in THM_CATEGORY_NAMES:
        why.append("class category %s is not THM-compatible" % cat)
    if scv and scv["classJobId"] != 7:
        why.append(("guild-join quest of class %s" if "guild-join" in caps else "start-class variant of job %s") % scv["classJobId"])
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
    for st in r["steps"]:
        if st["type"] in ("talk", "deliver-item"):
            for a in st["actors"]:
                if a.get("role") == "target" and a["id"] not in npc_by_base:
                    why.append("%s target %s not placed" % (st["type"], a["id"]))
        for k in st.get("kill") or []:
            nid = k.get("bnpcNameId")
            if not nid:
                why.append("kill target BNpcBase %s has no BNpcName" % k["bnpcBaseId"])
            elif nid not in spawn_terr:
                why.append("kill target %s (BNpcName %s) has no spawn dataset group" % (k.get("bnpcName"), nid))
        if st["type"] == "kill":
            for t in st["todos"]:
                v = (t.get("luaCounter") or {}).get("var")
                if v not in UI8_VARS:
                    why.append("kill counter var %r not a UI8 nibble" % v)
    return why, caps


def tier(caps):
    return "D" if "quest-battle" in caps else "C" if "hand-over" in caps else "B" if caps & {"cutscene", "scene-zone-move"} else "A"


def plan(qid, r, sd, caps):
    steps = []
    for st in r["steps"]:
        its = [m for m in (sd["interactions"] if sd else []) if m["sequence"] == st["seq"] and m["actor"]["listenerKind"] in ("offer", "npc", "eobj", "duty")]
        flat = []
        if len(its) == 1 or st["seq"] in (0,):
            for m in its[:1]:
                flat = [dict(scene=x["scene"], offer=x["offer"], accepted=x["accepted"], reward=x["reward"], completed=x["completed"]) for x in m["scenes"]]
        steps.append(dict(
            seq=st["seq"], type=st["type"],
            targetEnpc=[npc_ref(a) for a in st["actors"] if a.get("role") in ("issuer", "target") and a.get("kind") == "ENpcResident"],
            todos=[dict(index=t["todoIndex"], text=t["text"], qty=t["qty"], counter=(t.get("luaCounter") or {}).get("var"), counterMax=(t.get("luaCounter") or {}).get("max")) for t in st["todos"]],
            kills=[dict(bnpcNameId=k["bnpcNameId"], name=k["bnpcName"], qty=k["toDoQty"], todoIndex=k["todoIndex"],
                        counter=next((t["luaCounter"]["var"] for t in st["todos"] if t["todoIndex"] == k["todoIndex"]), None),
                        bnpcBaseId=k["bnpcBaseId"], nameEvidence=k.get("bnpcNameLabel"), spawnTerritories=sorted(spawn_terr.get(k["bnpcNameId"], [])))
                   for k in (st.get("kill") or [])],
            scenes=flat,    # flat list only when the step has a single interaction (old consumers); otherwise read `interactions`
            interactions=[dict(actorId=m["actor"]["id"], actorName=m["actor"]["name"], trigger=m["trigger"], headScene=m["headScene"],
                               confidence=m["confidence"], playPlan=m["playPlan"], hasCutscene=m["hasCutscene"], handsOverItems=m["handsOverItems"],
                               tradeItems=m["tradeItems"], startsQuestBattle=m["startsQuestBattle"], completesStep=m["completesStep"]) for m in its],
            journalText=(st.get("journalText") or {}).get("text")))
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
        sceneDispatch=index[qid]["sceneDispatch"], clientEvidenceComplete=index[qid]["clientEvidenceComplete"], routeOrder=route.get(qid),
        capabilities=sorted(caps), tier=tier(caps), sceneMapFile="scenes/%d.json" % qid, sceneSchema=2)


playable, blocked = [], []
for qid in sorted(int(k) for k in records):
    r = records[str(qid)]
    sp = SC / f"{qid}.json"
    sd = json.load(open(sp, encoding="utf8")) if sp.exists() else None
    # step list must be typed: the previous gate stepListComplete is replaced by "every step typed and every NPC step mapped"; keep placements gate
    if not r["completeness"].get("stepsTyped"):
        continue
    why, caps = evaluate(qid, r, sd)
    if why:
        blocked.append(dict(questId=qid, name=r["name"], level=r["level"], reasons=why, groups=[m["group"] + ":" + m["name"] for m in r["memberships"]]))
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
json.dump(doc, open(OUT / "playable.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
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
json.dump(summary, open(HERE / "results/playable-before-after.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in summary.items()}, ensure_ascii=False, indent=1)[:3500])
