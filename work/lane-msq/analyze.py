"""Capability analysis, territory table and summary for the 2.0 MSQ plan (reads out/msq-2.0-plan.json; writes blockers.json/md, territories.md, summary.md,
out/msq-2.0-playable-subset.json). Run: python -I -B analyze.py"""
import sys
sys.path.insert(0, "D:/Download/remake/work/lane-msq")
import collections, json  # noqa: E402
from common import *  # noqa: E402,F403

sys.stdout.reconfigure(encoding="utf-8")
plan = jload(OUT / "msq-2.0-plan.json")
QS = [q for q in plan["quests"] if q["scope"].startswith("2.0")]
POST = [q for q in plan["quests"] if not q["scope"].startswith("2.0")]
BYID = {q["questId"]: q for q in plan["quests"]}
CITIES = plan["cityRoutes"]
CITY = plan["cityNames"]
TERR = jload(OUT / "territory-info.json")
SI = jload(ROOT / "data/territories/served-index.json")["territories"]
TODAY = "2026-12-07"

# category: engine-missing | engine-unmeasured | content-missing | data | soft ; severity hard/soft
CAPS = {
    "cutscene-play": dict(cat="engine-unmeasured", title="Play a cutscene scene (EventPlay with cutscene flags)",
        ev=["work/original-client-run/scene_flow.py:46 (CUTSCENE_FLAGS_CANDIDATE is a REFERENCE value, default 0)", "work/lane-scenes/PATCH.md section 5 item M1 (flags unmeasured)"]),
    "hand-over": dict(cat="engine-unmeasured", title="Item hand-over scene (NpcTrade answer carrier)",
        ev=["work/original-client-run/event_flow.py:293 (quest with capability hand-over is not offered unless OF_QUEST_ALLOW_HANDOVER=1)", "work/lane-scenes/PATCH.md section 5 item M2", "src/Reimagined.Runs/ClientQuests.cs:193-203 (rules side exists)"]),
    "quest-battle": dict(cat="engine-unmeasured", title="Quest battle (solo duty zone-in, director, result, waves)",
        ev=["work/original-client-run/scene_flow.py:262-310 (QuestBattleRun emits requests only; zone-in packets untraced, M4)", "work/lane-scenes/PATCH.md section 5 item M4 and 'Quest battle win/lose, waves, enemy AI: no source, adapted only'"]),
    "zone-move-scene": dict(cat="engine-unmeasured", title="Scripted zone move (FadeOut-only scene)",
        ev=["work/lane-scenes/PATCH.md section 5 item M3", "work/original-client-run/scene_flow.py:311 zone_move_hint (hint only)"]),
    "duty-entry": dict(cat="engine-missing", title="Enter an instanced duty / dungeon / trial from a quest step",
        ev=["work/original-client-run/event_flow.py:945 (client range/territory/duty starts have no route)", "work/original-client-run/duty_flow.py (engineering state machine; 'nothing accepted by a running client')",
            "data/original-client/duties/index.json (duty datasets for CFC 4, 2, 3, 56, 66 only)", "data/original-client/quests/playable.json selection.excludes (instance steps)"]),
    "eobj-interaction": dict(cat="engine-missing", title="Interact with an EObj (search/ground target) to progress a step",
        ev=["work/original-client-run/event_flow.py:360-364 (EObjs not spawned by default) and :945 (non-Talk starts unrouted)", "data/original-client/quests/playable.json selection.excludes (interact steps)"]),
    "emote-step": dict(cat="engine-missing", title="Emote-at-target step",
        ev=["work/original-client-run/event_flow.py:945 (client-initiated emote start has no route); no emote handling found in event_flow.py/scene_flow.py/ClientQuests.cs by grep 2026-12-07"]),
    "aetheryte-attune": dict(cat="engine-missing", title="Quest step satisfied by attuning an aetheryte",
        ev=["work/original-client-run/event_flow.py:874-875 (attune op exists for the aetheryte menu, not wired to quest step progress)", "data/original-client/quests/playable.json selection.excludes (attune steps)"]),
    "area-trigger": dict(cat="engine-missing", title="Reach-location / enter-area / investigate (range or territory event) step",
        ev=["work/original-client-run/event_flow.py:945 (range/territory/say starts answered by the unhandled-start safety net)"]),
    "other-unclassified-step": dict(cat="engine-missing", title="Step not classified by the quest-step generator (unknown)", ev=["data/original-client/quests/msq-arr.json step type 'unknown'"]),
    "guild-join-class-variant": dict(cat="engine-missing", title="Class-specific start variant / guild join (ClassJobUnlock, startClassVariant)",
        ev=["data/original-client/quests/playable.json selection.excludes (guild-join) and variantsNotListed", "work/lane-scenes/build_playable_scenes.py (start-class variant dropped unless THM)"]),
    "zone-not-served": dict(cat="content-missing", title="Territory is not served (no baked pack / not in served-index; sibling not listed)",
        ev=["data/territories/served-index.json", "src/Reimagined.Server/Territories.cs:94 (Map(id) exact ids only)", "src/Reimagined.OriginalFront/Program.cs:1457 ('territory is not served by this host')"]),
    "scene-map-unconfirmed": dict(cat="data", title="Scene-to-sequence mapping only by order (order-dp) or absent",
        ev=["work/lane-scenes/PATCH.md section 2 (order-dp precision about 0.55; never counted as playable)", "data/original-client/quests/scenes/<id>.json confidence"]),
    "kill-credit-unspawned-bnpcname": dict(cat="data", title="Kill target BNpcName is not placed in the territory by the spawn dataset (nothing to kill)",
        ev=["src/Reimagined.Runs/ClientQuests.cs:208 (credit by BNpcName id only)", "data/original-client/spawns/<territory>.json (legacy_layout_candidate / observation tiers; no client_layout)"]),
    "kill-name-unresolved": dict(cat="data", title="Kill target has no BNpcName in the sheet or the evidence pack",
        ev=["data/original-client/quests/msq-arr.json kill[].bnpcNameId null"]),
    "kill-count-missing": dict(cat="data", title="Kill/collect count unknown (ToDoQty 0 and no Lua counter maximum)", ev=["data/original-client/quests/msq-arr.json todos[].qty 0"]),
    "npc-placement-missing": dict(cat="data", title="Issuer/target NPC not in the server NPC dataset for its territory (or no Level placement)",
        ev=["data/original-client/npcs/<territory>.json (22 territories)"]),
    "reward-choice": dict(cat="soft", title="Optional reward item selection",
        ev=["work/original-client-run/event_flow.py:703-726 (_apply_quest_msg only applies reward.loot; no choice message)", "src/Reimagined.Runs/ClientQuests.cs:18 (OptionalItems carried, no selection API)"]),
    "reward-unlock-apply": dict(cat="soft", title="Apply reward unlocks (duty, emote, aetheryte, system feature, action)",
        ev=["grep 'unlock' in event_flow.py and ClientQuests.cs found none on 2026-12-07; duty unlock list is data only (catalogue unlocksDuties)"]),
    "level-gate": dict(cat="soft", title="Quest level above the current selection threshold (maxLevel 20)",
        ev=["work/lane-scenes/build_playable_scenes.py MAX_LEVEL = 20 (implementation_choice threshold); event_flow.py:_available also requires mirror.level >= quest level"]),
}
HARD = {k for k, v in CAPS.items() if v["cat"] != "soft"}


def route_index(city, qid):
    r = CITIES[city]
    return r.index(qid) + 1 if qid in r else None


def earliest(cap):
    out = {}
    for city, r in CITIES.items():
        for i, qid in enumerate(r, 1):
            if cap in BYID[qid]["capabilities"]:
                out[city] = {"routeIndex": i, "questId": qid, "name": BYID[qid]["name"], "level": BYID[qid]["level"]}
                break
        else:
            out[city] = None
    return out


need = collections.defaultdict(list)
for q in QS:
    for c in q["capabilities"]:
        need[c].append(q["questId"])
sole = collections.defaultdict(list)
sole_hard = collections.defaultdict(list)
for q in QS:
    cs = set(q["capabilities"])
    if len(cs) == 1:
        sole[next(iter(cs))].append(q["questId"])
    hc = cs & HARD
    if len(hc) == 1:
        sole_hard[next(iter(hc))].append(q["questId"])
hard_blocked = [q["questId"] for q in QS if set(q["capabilities"]) & HARD]
free_now = [q["questId"] for q in QS if not set(q["capabilities"]) & HARD]
no_caps = [q["questId"] for q in QS if not q["capabilities"]]


def greedy(pool):
    done, order, left = set(), [], {q["questId"]: set(q["capabilities"]) & pool for q in QS}
    avail = set(pool)
    unblocked = {i for i, c in left.items() if not c}
    while avail:
        best = max(sorted(avail), key=lambda c: len({i for i, cs in left.items() if cs and cs <= (done | {c})}))
        gain = {i for i, cs in left.items() if cs and cs <= (done | {best})} - unblocked
        if not gain:
            break
        done.add(best)
        avail.discard(best)
        unblocked |= gain
        order.append({"capability": best, "newlyUnblockedQuests": len(gain), "cumulativeUnblocked": len(unblocked)})
    return order, len(unblocked)


greedy_hard, greedy_total = greedy(set(HARD))
ranking = []
for c, ids in sorted(need.items(), key=lambda kv: (-len(kv[1]), kv[0])):
    ranking.append({"capability": c, "category": CAPS[c]["cat"], "severity": "hard" if c in HARD else "soft", "title": CAPS[c]["title"], "questsNeeding": len(ids),
                    "soleBlocker": len(sole.get(c, [])), "soleHardBlocker": len(sole_hard.get(c, [])), "earliestByCity": earliest(c), "evidence": CAPS[c]["ev"],
                    "checkedOn": TODAY, "quests": ids})
blockers = {"schema": "original-client-msq-blockers/1", "built": TODAY, "scope": "2.0 plan quests: %d (218 ScenarioTree patch-2.0 quests + legacy twin 66060)" % len(QS),
            "definitions": {"questsNeeding": "quests with at least one step needing the capability", "soleBlocker": "quests whose only capability need is this one",
                            "soleHardBlocker": "quests whose only non-soft capability need is this one", "categories": "engine-missing = no implementation; engine-unmeasured = rules/state machine exists but the client packet side is unmeasured or gated; content-missing = territory pack/serving; data = a data gap; soft = quest completes with reduced fidelity",
                            "hardBlockedQuests": len(hard_blocked), "quests with no hard blocker": len(free_now), "quests with no capability need at all": len(no_caps)},
            "ranking": ranking, "greedyUnblockOrderHardCapabilities": greedy_hard, "greedyTotalUnblocked": greedy_total,
            "questsWithNoHardBlocker": free_now, "perQuest": {str(q["questId"]): {"name": q["name"], "level": q["level"], "cities": q["cities"], "capabilities": q["capabilities"],
                                                                                 "hardCapabilities": sorted(set(q["capabilities"]) & HARD),
                                                                                 "detail": q["blockedBy"]} for q in plan["quests"]}}
jdump(blockers, LANE / "blockers.json")

# ------------------------------------------------------------------ blockers.md
L = ["# Blockers: capabilities the server lacks for the A Realm Reborn 2.0 main scenario", "",
     "Built %s by the lane-msq builder from `out/msq-2.0-plan.json`. Engineering analysis only; nothing was played. Server status is read from code and docs on %s (cited per capability); `src/` is being edited by other agents, re-check the citations before relying on them." % (TODAY, TODAY), "",
     "Scope: %d quests (218 patch-2.0 ScenarioTree quests plus 66060, see summary.md). Quests with no hard blocker: **%d**; with no capability need at all: **%d**." % (len(QS), len(free_now), len(no_caps)), "",
     "Categories: engine-missing (no implementation), engine-unmeasured (state machine exists, client side unmeasured or gated), content-missing (territory pack), data (data gap), soft (quest completes with reduced fidelity).", "",
     "## Ranking (quests needing the capability)", "", "| # | Capability | Cat | Quests needing | Sole blocker | Sole hard blocker | Earliest Ul'dah | Earliest Gridania | Earliest Limsa |", "|---|---|---|---:|---:|---:|---|---|---|"]


def fmt(e):
    return "-" if not e else "#%d %d %s" % (e["routeIndex"], e["questId"], e["name"])


for i, r in enumerate(ranking, 1):
    e = r["earliestByCity"]
    L.append("| %d | `%s` | %s | %d | %d | %d | %s | %s | %s |" % (i, r["capability"], r["category"], r["questsNeeding"], r["soleBlocker"], r["soleHardBlocker"], fmt(e["uldah"]), fmt(e["gridania"]), fmt(e["limsa"])))
L += ["", "Route index = position inside that city's 2.0 route (`cityRoutes` in the plan).", "",
      "Notes:", "",
      "- `hand-over` counts the quests with an item hand-over anywhere: 30 quests have a deliver-item step, the rest turn collected items in on the report step (the scene map flags the NpcTrade scene). `work/lane-scenes/build_playable_scenes.py` tags hand-over only for deliver-item steps, so its `capabilities` list is narrower than this one.",
      "- `reward-choice`, `reward-unlock-apply` and `level-gate` are soft: the quest can complete without them (existing playable.json quests such as 66131 already finish without a choice). They are listed because the user-visible reward is incomplete.",
      "- `scene-map-unconfirmed` is any step whose NPC interaction is mapped only by order alignment (order-dp, precision about 0.55) or not mapped; a client measurement or a better mapping removes it.",
      "- `kill-credit-unspawned-bnpcname` is judged against `data/original-client/spawns/<territory>.json`, whose placements are legacy/observation candidates (the installed client layout holds no BattleNPC instances); it says 'no source places this monster', not 'the monster cannot exist'.",
      "- Territory 212 (砂之家) is served as an indoor map but has no NPC dataset, so every step with an NPC there is `npc-placement-missing`; the opening territories 181/182/183 hold NPCs in layers the NPC dataset skips by policy (opening-only).",
      "- Statuses were read from code/docs on %s; no run in a client or server backs any of them." % TODAY, "", "## Greedy unblock order (hard capabilities only)", "",
      "Implementing the capabilities in this order unblocks the most additional quests at each step (a quest counts only when all its hard needs are covered).", "",
      "| Step | Capability | Newly unblocked | Cumulative unblocked (incl. %d with no hard need) |" % len(free_now), "|---|---|---:|---:|"]
for i, g in enumerate(greedy_hard, 1):
    L.append("| %d | `%s` | %d | %d |" % (i, g["capability"], g["newlyUnblockedQuests"], g["cumulativeUnblocked"] + 0))
L += ["", "## Capability evidence", ""]
for r in ranking:
    L += ["### `%s` (%s)" % (r["capability"], r["category"]), "", r["title"], ""] + ["- " + e for e in r["evidence"]] + ["- quests: %d" % r["questsNeeding"], ""]
L += ["## Per quest (needs)", "", "Full detail in `blockers.json` (`perQuest`). Hard needs per quest, route order of the longest city route:", "", "| Quest | Name | Lv | Hard needs |", "|---|---|---:|---|"]
seen = set()
for city in ("uldah", "gridania", "limsa"):
    for qid in CITIES[city]:
        if qid in seen:
            continue
        seen.add(qid)
        q = BYID[qid]
        L.append("| %d | %s | %d | %s |" % (qid, q["name"], q["level"], ", ".join(sorted(set(q["capabilities"]) & HARD)) or "-"))
(LANE / "blockers.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")

# ------------------------------------------------------------------ territories
tq = collections.defaultdict(lambda: {"quests": set(), "kills": collections.defaultdict(set), "firstByCity": {}, "stepKinds": collections.Counter()})
for q in QS:
    for s in q["steps"]:
        for t in s["territories"]:
            tq[t]["quests"].add(q["questId"])
            tq[t]["stepKinds"][s["kind"]] += 1
        for k in s["kills"]:
            if k["territory"] is not None and k["bnpcNameId"]:
                tq[k["territory"]]["kills"][(k["bnpcNameId"], k["name"])].add((q["questId"], k["nameTag"].split("(")[0], k["spawnedInServerDataset"]))
    for b in q["questBattles"]:
        for t in b.get("territoryIds") or []:
            tq[t]["quests"].add(q["questId"])
            tq[t]["stepKinds"]["quest-battle(territory)"] += 1
    for t in (q["issuer"].get("territory"), q["receiver"].get("territory")):
        if t is not None:
            tq[t]["quests"].add(q["questId"])
for t, d in tq.items():
    for city, r in CITIES.items():
        for i, qid in enumerate(r, 1):
            if qid in d["quests"]:
                d["firstByCity"][city] = (i, qid)
                break
tinfo_all = {}
import sys as _s  # noqa: E402
# territory facts (re-derived from TerritoryType + served-index; same logic as the builder)
SH_TT = S.read(EXD, "TerritoryType", SD / "TerritoryType.yml", want={"Name", "Bg", "PlaceName", "ContentFinderCondition", "QuestBattle", "TerritoryIntendedUse"})
SH_PN = {k: v["Name"] for k, v in S.read(EXD, "PlaceName", SD / "PlaceName.yml", want={"Name"}).items()}
NPCF = {int(p.stem) for p in (ROOT / "data/original-client/npcs").glob("*.json") if p.stem.isdigit()}
SPF = {int(p.stem) for p in (ROOT / "data/original-client/spawns").glob("*.json") if p.stem.isdigit()}
ZONE_C_MAP = {128, 129, 130, 131, 132, 133, 138, 140, 141, 145, 146, 147, 148, 152}
TRAVEL = jload(ROOT / "data/original-client/travel/territories.json")["territories"]
TRV = {t["territory"]: t for t in TRAVEL}
rows = []
for t in sorted(tq):
    r = SH_TT.get(t)
    bg = bg_code(r["Bg"]) if r else None
    e = SI.get(bg) if bg else None
    served = e["served"] if e and e.get("served") else None
    canon = e["territoryId"] if e and served else None
    sib = (t in (e.get("siblings") or [])) if e and served else False
    if served and canon == t:
        s_txt = "yes (%s, exact)" % served
    elif served and sib:
        s_txt = "yes via bg sibling of %d (%s; INFERRED)" % (canon, served)
    elif served:
        s_txt = "bg %s served as %d, this id not listed as sibling" % (bg, canon)
    else:
        s_txt = "no (%s)" % ((e or {}).get("notServedReason") or ("bg %s absent from served-index" % bg))
    cbase = canon or t
    rows.append((t, SH_PN.get(r["PlaceName"]) if r else None, r["Name"] if r else None, bg, t in ZONE_C_MAP, TRV.get(t, {}).get("map"), s_txt, bool(canon and canon in NPCF) or (t in NPCF), cbase in SPF,
                 len(tq[t]["quests"]), tq[t]))
L = ["# Territories visited by the 2.0 main scenario", "",
     "Built %s from `out/msq-2.0-plan.json`. Sources per column: TerritoryType/PlaceName (installed TC sheets), `zone_c.TERRITORY_MAP` (work/original-client-run/zone_c.py:77, 14 ids, replaced at runtime by travel_flow with `data/original-client/travel/territories.json` Map), `data/territories/served-index.json` (what `TerritoryCatalog.Load` serves; `Map(id)` is an exact-id lookup, Territories.cs:94), `data/original-client/npcs/<id>.json` (22 NPC datasets), `data/original-client/spawns/<id>.json` (BNpc candidate datasets)." % TODAY, "",
     "A territory counts as **served** only when its bg pack is in served-index with collision and markers; a sibling id (e.g. 182 Ul'dah opening of 130) is listed as served via sibling with tag INFERRED, because no code was found that maps a sibling id to the canonical map.", "",
     "| Territory | PlaceName | TT name | bg | zone_c MAP | travel Map | Served by server | NPC data | Spawn data | Quests visiting | First (route index, quest) U / G / L |", "|---:|---|---|---|---|---:|---|---|---|---:|---|"]
for (t, pn, nmx, bg, zc, mp, s_txt, npcd, spd, nq, d) in rows:
    f = d["firstByCity"]
    first = " / ".join("%s" % ("#%d %d" % f[c] if c in f else "-") for c in ("uldah", "gridania", "limsa"))
    L.append("| %d | %s | %s | %s | %s | %s | %s | %s | %s | %d | %s |" % (t, pn, nmx, bg, "yes" if zc else "no", mp if mp is not None else "-", s_txt, "yes" if npcd else "no", "yes" if spd else "no", nq, first))
unserved = [r for r in rows if r[6].startswith(("no", "bg "))]
L += ["", "## Not served today (%d of %d territories)" % (len(unserved), len(rows)), ""]
for (t, pn, nmx, bg, zc, mp, s_txt, npcd, spd, nq, d) in unserved:
    kinds = ", ".join("%s %d" % kv for kv in sorted(d["stepKinds"].items()))
    L.append("- %d %s (%s, bg %s): %s; %d quests; step kinds %s" % (t, pn, nmx, bg, s_txt, nq, kinds))
L += ["", "## Monsters (BNpcName) that must spawn per territory for kill steps", "",
      "Name tags: sheet = from the TC quest text SeString macro; evidence-pack = bound through a 3.x spawn capture; inferred = listener ConditionType 1. `spawn data` shows whether `data/original-client/spawns/<territory>.json` (candidate tier, not client layout) places that BNpcName. Counts/targets are in the plan.", ""]
for (t, pn, nmx, bg, zc, mp, s_txt, npcd, spd, nq, d) in rows:
    if not d["kills"]:
        continue
    L.append("### %d %s (%s)" % (t, pn, "served" if s_txt.startswith("yes") else "NOT served"))
    L.append("")
    L.append("| BNpcName | Name (TC) | Quests | Name tag | In spawn dataset |")
    L.append("|---:|---|---|---|---|")
    for (bid, bnm), us in sorted(d["kills"].items()):
        qs = sorted({u[0] for u in us})
        tags = sorted({u[1] for u in us})
        sp = sorted({str(u[2]) for u in us})
        L.append("| %d | %s | %s | %s | %s |" % (bid, bnm, ", ".join(str(x) for x in qs), "/".join(tags), "/".join(sp)))
    L.append("")
unres = [(q["questId"], q["name"], s["seq"], k["bnpcBaseId"], k["territory"]) for q in QS for s in q["steps"] for k in s["kills"] if not k["bnpcNameId"]]
L += ["### Kill targets with no BNpcName (cannot be placed)", "", "| Quest | Name | Seq | BNpcBase | Territory |", "|---:|---|---:|---:|---:|"]
for u in unres:
    L.append("| %d | %s | %s | %s | %s |" % u)
(LANE / "territories.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")

# ------------------------------------------------------------------ summary numbers
steps = [(q, s) for q in QS for s in q["steps"]]
kinds = collections.Counter(s["kind"] for q, s in steps)
alsok = collections.Counter(a for q, s in steps for a in s["alsoKinds"])
derived = collections.Counter()
for q, s in steps:
    its = s["scenes"]["interactions"]
    if any(m["hasCutscene"] for m in its) or s["cutscenes"]:
        derived["cutscene"] += 1
    if s["handOverItems"] or any(m["handsOverItems"] for m in its):
        derived["hand-over (scene/Lua)"] += 1
    if any(m["needsFadeOrZoneMove"] for m in its):
        derived["zone-move scene"] += 1
    if any(m["startsQuestBattle"] for m in its):
        derived["quest-battle entry scene"] += 1
for q in QS:
    if q["rewards"]["choiceItems"]:
        derived["choose-reward (report step)"] += 1
    if "guild-join-class-variant" in q["capabilities"]:
        derived["guild-join / class variant (quest)"] += 1
    if any(u["kind"] == "emote" for u in q["rewards"]["unlocks"]):
        derived["emote reward"] += 1
status = collections.Counter(s["status"] for q, s in steps)
per_city = {}
for city, r in CITIES.items():
    kc, sc = collections.Counter(), collections.Counter()
    for qid in r:
        for s in BYID[qid]["steps"]:
            kc[s["kind"]] += 1
            sc[s["status"]] += 1
    per_city[city] = {"quests": len(r), "steps": sum(kc.values()), "kinds": dict(kc), "status": dict(sc)}
common = set.intersection(*[set(r) for r in CITIES.values()])
uniq = {c: [x for x in r if x not in common] for c, r in CITIES.items()}
by_kind_status = collections.defaultdict(collections.Counter)
for q, s in steps:
    by_kind_status[s["kind"]][s["status"]] += 1
tag_pos = collections.Counter()
for q, s in steps:
    for t in s["targets"]:
        if t["role"] in ("issuer", "target", "area-target"):
            tag_pos[t.get("positionTag", "missing").split("(")[0]] += 1
kill_tags = collections.Counter(k["nameTag"].split("(")[0] for q, s in steps for k in s["kills"])
kill_count_tags = collections.Counter(k["countTag"].split("(")[0] for q, s in steps for k in s["kills"])
conf = collections.Counter(m["confidence"] for q, s in steps for m in s["scenes"]["interactions"])
exp_tags = collections.Counter(q["rewards"]["expAmount"]["tag"].split("(")[0] for q in QS)
q_resolved = sum(1 for q in QS if all(s["status"] == "resolved" for s in q["steps"]))
miss_cat = collections.Counter()
for q, s in steps:
    for m in s["missing"]:
        miss_cat[" ".join(m.split(" ")[:2])] += 1
NEXT_ENGINE = [r for r in ranking if r["severity"] == "hard"][:10]
summ = {"quests": len(QS), "steps": len(steps), "kinds": dict(kinds), "alsoKinds": dict(alsok), "derived": dict(derived), "status": dict(status), "perCity": per_city,
        "common": len(common), "uniquePerCity": {c: len(v) for c, v in uniq.items()}, "byKindStatus": {k: dict(v) for k, v in by_kind_status.items()}, "positionTags": dict(tag_pos),
        "killNameTags": dict(kill_tags), "killCountTags": dict(kill_count_tags), "sceneConfidence": dict(conf), "expTags": dict(exp_tags), "questsFullyResolved": q_resolved,
        "missingCategories": dict(miss_cat), "post20Quests": len(POST), "hardBlocked": len(hard_blocked), "freeNow": len(free_now), "noCaps": len(no_caps), "unservedTerritories": [r[0] for r in unserved],
        "territoriesVisited": len(rows)}
jdump(summ, OUT / "summary-numbers.json")
# strict subsets
sub = {"schema": "original-client-msq-playable-subset/1", "status": "engineering selection from the plan; nothing played",
       "noHardBlocker": free_now, "noCapabilityNeedAtAll": no_caps,
       "onlyUnmeasuredEngine": [q["questId"] for q in QS if (set(q["capabilities"]) & HARD) and all(CAPS[c]["cat"] == "engine-unmeasured" for c in set(q["capabilities"]) & HARD)],
       "alreadyInPlayableJson": sorted(PLAYABLE_IDS_ := {x["questId"] for x in jload(DQ / "playable.json")["quests"]} & {q["questId"] for q in QS})}
jdump(sub, OUT / "msq-2.0-playable-subset.json")
print(json.dumps({k: summ[k] for k in ("quests", "steps", "kinds", "status", "questsFullyResolved", "hardBlocked", "freeNow", "noCaps", "unservedTerritories", "territoriesVisited")}, ensure_ascii=False))
print([(r["capability"], r["questsNeeding"], r["soleHardBlocker"]) for r in ranking])
print(greedy_hard, greedy_total)
