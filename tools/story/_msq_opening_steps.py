"""Reference-derived step lists for the first 20 Ul'dah-route MSQ quests, plus chain-wide
local step classification and chore-stretch metrics.

Inputs: data/story/msq/chain.json and data/story/msq/quests/*.json (built by build_msq.py).
The authored STEPS below are reference-derived (sources per quest); every step is bound to
the local ToDo index it realises when one exists. Original names/NPCs come from the local
sheets, not from this file. Time estimates are derived with the stated assumptions.

Outputs: data/story/msq/uldah-opening-steps.json, evidence/story/msq-steps.json
"""
from __future__ import annotations

import collections
import json
import math
import re
import re
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
MSQ = PROJECT / "data/story/msq"
CGW = "https://ffxiv.consolegameswiki.com/wiki/"
THONKY = "https://www.thonky.com/final-fantasy-xiv/quests/"
GARLAND = "https://www.garlandtools.org/db/doc/quest/en/2/{}.json"

# Assumptions for the derived time estimate (original game, first-time player, no skipping).
RUN = 6.0           # m/s on foot (assumed base run speed)
PATH_FACTOR = 1.35  # straight line -> walked path
ZONE_CHANGE = 45.0  # s per scene change: LOWER BOUND (load + a short walk); real routes to the zone line are longer and unmeasured
LINE = 2.5          # s per dialogue line read
CUTSCENE = 60.0     # s per CUT_/NCUT reference (rough; true durations live in CUTB timelines)
KILL = 15.0         # s per low-level field enemy
SOLO_DUTY = 240.0   # s per solo instanced battle incl. entry/exit
MENU = 5.0          # s per accept / turn-in / hand-over dialog

# type: talk | travel | fetch | kill | interact | instance | cutscene | system
# adapt: keep | auto (completes on arrival / from auto combat, no prompt) | condense (merged into
#        neighbouring step, original recorded) | chain (next quest offered in the same conversation)
STEPS = {
    66130: ("Coming to Ul'dah", [CGW + "Coming_to_Ul'dah", GARLAND.format(66130)], [
        ("talk", "維蒙德", None, "keep", "Quest offer in the opening; original text kept."),
        ("travel", "流沙屋", 0, "auto", "Auto-path up to the Quicksand."),
        ("cutscene", "冒險者登記 (CUT_EVENT)", 0, "keep", "Registration scene; native CUTB is still unplayable, excerpt meanwhile."),
        ("talk", "莫莫蒂", 0, "condense", "Original second talk for the city briefing merged into the registration talk.")]),
    66106: ("Close to Home (THM variant; 66104 GLA, 66105 PGL)", [CGW + "Close_to_Home_(Ul'dah)"], [
        ("interact", "乙太之光 (Aetheryte 9)", 0, "auto", "Attunes on arrival; unlocks Return/Aethernet in the original. Kept as the aetheryte unlock."),
        ("talk", "{guild}", 1, "keep", "Guild contact of the start class (local ToDo 1 target); links to the class quest line."),
        ("fetch", "莫莫蒂的介紹信 -> 塞塞羅加", 2, "auto", "Single-item hand-over completes on arrival; market explanation becomes an optional tip."),
        ("talk", "莫莫蒂", 3, "chain", "Report merged with the offer of 66131 (same NPC).")]),
    66131: ("We Must Rebuild", [CGW + "We_Must_Rebuild"], [
        ("travel", "烏爾達哈調車庫 (中薩納蘭)", 0, "auto", "First field: auto-travel, completes on arrival at 帕帕夏恩."),
        ("talk", "帕帕夏恩", 0, "chain", "Turn-in merged with the offer of 66207.")]),
    66207: ("Nothing to See Here", [CGW + "Nothing_to_See_Here", GARLAND.format(66207)], [
        ("fetch", "黃昏捲餅 x3 -> 三名銀胄團衛兵", 0, "condense", "Three single hand-overs become one auto-routed errand; each completes on arrival."),
        ("talk", "帕帕夏恩", 1, "chain", "Report merged with the offer of 66086.")]),
    66086: ("Underneath the Sultantree", [CGW + "Underneath_the_Sultantree", THONKY + "underneath-the-sultantree"], [
        ("cutscene", "CUT_SCENE_02", None, "keep", "Lilira has run away."),
        ("travel", "大霸王樹 (中薩納蘭)", 0, "auto", ""),
        ("talk", "穿袍子的少女 (莉莉菈)", 0, "keep", "Leads into the duty."),
        ("instance", "QuestBattle 37 (TerritoryType 270): Blanga + 6 Lesser Blanga, ally 桑克瑞德", 1, "keep", "Solo duty adapted to the party auto-combat battle format; labelled adaptation."),
        ("cutscene", "CUT_SCENE_03/04", 1, "keep", "Echo vision; Thancred and Lilira."),
        ("talk", "帕帕夏恩", 2, "auto", "Return trip auto-travelled; completes on arrival.")]),
    65839: ("Step Nine", [CGW + "Step_Nine", GARLAND.format(65839)], [
        ("fetch", "南瓜的兌換憑單 -> 佳佳莉", 0, "auto", "Hand-over on arrival."),
        ("fetch", "娜娜莫南瓜 -> 羅傑 (金庫靈柩亭)", 1, "auto", "Item relay; completes on arrival.")]),
    69388: ("Prudence at This Junction", [CGW + "Prudence_at_This_Junction"], [
        ("talk", "瓦林", 0, "condense", "Merged with the inspection."),
        ("system", "裝備檢查 (item level >= 5 in 5 slots)", 1, "auto", "Passes automatically with the default auto-equip of earned gear; no return trip when it fails.")]),
    65843: ("Out of House and Home", [CGW + "Out_of_House_and_Home", THONKY + "out-of-house-and-home", GARLAND.format(65843)], [
        ("travel", "黑塵驛站南方隧道", 0, "auto", ""),
        ("interact", "大塊銀礦石 -> 岩盤的裂痕", 0, "auto", "Placed on arrival."),
        ("kill", "3 spawned enemies (ENEMY0-2 layout 3785130/1/4; reference: Silver Coblyn x3)", 0, "auto", "Counted from normal auto-combat. BNpcName unresolved locally."),
        ("talk", "瓦林", 1, "auto", "Completes on arrival.")]),
    65856: ("Way Down in the Hole", [CGW + "Way_Down_in_the_Hole", THONKY + "way-down-in-the-hole", GARLAND.format(65856)], [
        ("talk", "維斯坦", 0, "keep", ""),
        ("fetch", "可愛的生薑餅乾 x4 -> 貧窮的小孩", 1, "condense", "Four hand-overs to children standing together become one action."),
        ("talk", "維斯坦", 2, "condense", "Repeated confirmation; merged with the next talk."),
        ("talk", "維斯坦 (希爾迪哈遺跡)", 3, "keep", "Leads into the duty."),
        ("instance", "QuestBattle 18 (TerritoryType 248): Clay Golem", 4, "keep", "Solo duty adapted to party auto-combat; labelled."),
        ("talk", "維斯坦", 5, "condense", "Return talk merged into the post-duty scene."),
        ("talk", "莫莫蒂", 6, "keep", "Story scene in the Quicksand; travel by unlocked aetheryte.")]),
    66159: ("Takin' What They're Givin'", [CGW + "Takin'_What_They're_Givin'"], [
        ("travel", "地平關 (西薩納蘭)", 0, "auto", "New zone: auto-travel, aetheryte attuned on arrival."),
        ("talk", "達達內恩", 0, "chain", "Second talk merged; offer of 65864 in the same conversation.")]),
    65864: ("Supply and Demands", [CGW + "Supply_and_Demands"], [
        ("fetch", "達達內恩的催促書 -> 德蘭肯・斯塔格 (銅鈴銅山)", 0, "auto", "Single delivery; completes on arrival and chains into 66039.")]),
    66039: ("Give It to Me Raw", [CGW + "Give_It_to_Me_Raw", THONKY + "give-it-to-me-raw", GARLAND.format(66039)], [
        ("interact", "礦石所在地 x3 (EObj 2001368/2001369/2001735)", 0, "auto", "Checked on pass-by along the auto-route. Local ToDoQty 2 vs reference 3: open question."),
        ("kill", "棱柱礦爬蟲 x3 (layout instances resolved via the w1f1 spawn capture)", 0, "auto", "Counted from auto-combat; each drops one stone."),
        ("fetch", "娜夏孔雀石原石 -> 德蘭肯・斯塔格", 1, "chain", "Turn-in merged with the offer of 65865.")]),
    65865: ("The Perfect Swarm", [CGW + "The_Perfect_Swarm", THONKY + "the-perfect-swarm", GARLAND.format(65865)], [
        ("kill", "光蚊群 x4 (ENEMY0 = BNpcBase 136; captured candidate 光蚊群; ToDo area marker)", 0, "auto", "Counted from auto-combat on the road back to Horizon."),
        ("talk", "弗弗魯帕", 1, "chain", "Completes on arrival; offer of 65866.")]),
    65866: ("Last Letter to Lost Hope", [CGW + "Last_Letter_to_Lost_Hope"], [
        ("talk", "塞塞莉", 0, "keep", "Short scene; auto-travel to her road."),
        ("fetch", "給利奧弗里克的密函 -> 利奧弗里克 (無望流民街)", 1, "chain", "Delivery on arrival; offer of 69389.")]),
    69389: ("Heir Today, Gone Tomorrow", [CGW + "Heir_Today,_Gone_Tomorrow", THONKY + "heir-today-gone-tomorrow", GARLAND.format(69389)], [
        ("travel", "屈伊伯龍宅邸", 0, "auto", ""),
        ("kill", "屈伊伯龍男爵三世 (field trigger, EVENTRANGE0 8371791, ENEMY0 4142933)", 0, "keep", "Field boss in the seamless map; auto-combat."),
        ("talk", "利奧弗里克", 1, "chain", "Completes on arrival; offer of 65868.")]),
    65868: ("Passing the Blade", [CGW + "Passing_the_Blade"], [
        ("fetch", "古董匕首 -> 弗弗魯帕 (地平關)", 0, "auto", "Central->Western Thanalan back-trip: aetheryte auto-travel; completes on arrival.")]),
    65869: ("Following Footfalls", [CGW + "Following_Footfalls"], [
        ("travel", "足跡谷", 0, "auto", "Pure travel; completes on arrival."),
        ("talk", "托托魯納", 0, "chain", "Turn-in merged with 努努佐夫's offer of 65870 next to him.")]),
    65870: ("Storms on the Horizon", [CGW + "Storms_on_the_Horizon", GARLAND.format(65870)], [
        ("travel", "新月灣", 0, "auto", "Pure travel; completes on arrival at 拉夫.")]),
    65872: ("Oh Captain, My Captain", [CGW + "Oh_Captain,_My_Captain", THONKY + "oh-captain-my-captain", GARLAND.format(65872)], [
        ("cutscene", "梅麗爾達 offer scene", None, "keep", ""),
        ("talk", "波德溫", 0, "keep", "Starts the duty."),
        ("instance", "QuestBattle 39 (TerritoryType 273): 2 archers, 屈伊伯龍男爵四世, 波德溫; ally 弗弗魯帕", 0, "keep", "Solo duty adapted to party auto-combat; labelled. Not visible in ToDo text; linked by QUESTBATTLE0."),
        ("talk", "弗弗魯帕", 1, "auto", "Completes on arrival in Horizon.")]),
    66164: ("Secrets and Lies", [CGW + "Secrets_and_Lies", GARLAND.format(66164)], [
        ("fetch", "給歐文的密函 -> 莫莫蒂", 0, "auto", "Return to Ul'dah by unlocked aetheryte; delivery on arrival."),
        ("cutscene", "莫莫蒂 reaction", 0, "keep", "")]),
}

# Variants 66104/66105 share 66106's steps with their own guild contact (local ToDo 1).
VARIANT_OF = {66104: 66106, 66105: 66106}
ADAPTED_ATTENTION = {"keep": 1.0, "auto": 0.0, "condense": 0.0, "chain": 0.3}


def load(qid):
    return json.loads((MSQ / "quests" / f"{qid}.json").read_text("utf-8"))


def positions(q):
    """Issuer position, then each ToDo's first Level row, in ToDo order."""
    pts = []
    ip = q["issuer"].get("placement")
    if ip:
        pts.append((ip["territoryId"], ip["position"]))
    for t in q["objectives"]["todos"]:
        if t["levelDetails"]:
            d = t["levelDetails"][0]
            pts.append((d["territoryId"], d["position"]))
    return pts


def travel_time(pts, scene_of):
    total, changes = 0.0, 0
    for (ta, pa), (tb, pb) in zip(pts, pts[1:]):
        if scene_of(ta) == scene_of(tb):
            total += math.dist(pa, pb) * PATH_FACTOR / RUN
        else:
            changes += 1
            total += ZONE_CHANGE
    return total, changes


def main():
    chain = json.loads((MSQ / "chain.json").read_text("utf-8"))
    route = chain["routes"]["uldah"]
    terr_scene = {}
    for qid in route[:40]:
        for t in load(qid)["territories"]:
            terr_scene[t["id"]] = t["name"]
    # territories of one scene (e.g. 130/182/274) share one walkable map
    bg = {}
    names = {}
    for e in chain["uldahTerritoryOrder"]:
        bg[e["territoryId"]] = e["bg"].split("/level/")[0]
        names.setdefault(bg[e["territoryId"]], (e["territoryId"], e["name"]))
    first_of_scene = {}
    for t, b in bg.items():
        first_of_scene.setdefault(b, t)
    scene_of = lambda t: first_of_scene.get(bg.get(t), t)
    terr_scene_name = lambda t: dict((v[0], v[1]) for v in names.values()).get(t, str(t))
    out = []
    prev_target = None
    visited_before = set()

    def guild(q):
        t = next((t for t in q["objectives"]["todos"] if t["index"] == 1), None)
        names = [x["name"] for x in (t or {}).get("targets", []) if x.get("name")]
        return (names[0] if names else "?") + " (" + ((t or {}).get("text") or "") + ")"

    def chore_tags(step, q, prev_tgt):
        """Derived chore tags (rule-based): pure-travel, single-item-fetch, multi-recipient-handout,
        repeated-confirmation (condensed talk), return-trip (recipient met before, step auto/chained), gate-check."""
        typ, target, _, adapt, _ = step
        tags = []
        if typ == "travel" and adapt in ("auto",):
            tags.append("pure-travel")
        if typ == "fetch" and " x" not in target:
            tags.append("single-item-fetch")
        if typ == "fetch" and " x" in target:
            tags.append("multi-recipient-handout")
        if typ == "talk" and adapt == "condense":
            tags.append("repeated-confirmation")
        recipient = target.split("->")[-1].split("(")[0].strip()
        if typ in ("talk", "fetch") and adapt in ("auto", "chain") and recipient in visited_before:
            tags.append("return-trip")
        if typ == "system":
            tags.append("gate-check")
        return tags

    for qid in route[:22]:
        q = load(qid)
        key = VARIANT_OF.get(qid, qid)
        en, srcs, steps = STEPS[key]
        trv, changes = travel_time(positions(q), scene_of)
        lines = len(q["text"].get("dialogue", []))
        cuts = len(q["cutscenes"])
        kills = sum(int(next(g for g in re.search(r"x(\d+)|^(\d+)", s[1]).groups() if g)) if re.search(r"x(\d+)|^(\d+)", s[1]) else 1 for s in steps if s[0] == "kill")
        duties = sum(1 for s in steps if s[0] == "instance")
        menus = 2 + sum(1 for s in steps if s[0] in ("fetch", "talk"))
        original = trv + lines * LINE + cuts * CUTSCENE + kills * KILL + duties * SOLO_DUTY + menus * MENU
        # adapted: travel is automatic (counted as elapsed but not attention); condensed talks drop menus;
        # dialogue and cutscenes kept (skippable); duties kept.
        kept_menus = sum(1 for s in steps if s[0] in ("fetch", "talk") and s[3] == "keep") + 1
        adapted_elapsed = trv * 0.6 + lines * LINE + cuts * CUTSCENE + kills * KILL + duties * SOLO_DUTY + kept_menus * MENU
        adapted_attention = lines * LINE + cuts * CUTSCENE + duties * SOLO_DUTY + kept_menus * MENU
        rec = {"questId": qid, "name": q["name"], "englishName": en, "basis": "reference-derived steps; NPC/item/place names local-sheet",
               "sources": srcs, "variantOf": VARIANT_OF.get(qid),
               "monsterNamesBasis": "English monster names in step targets are reference-derived (CGW/Thonky); TC BNpcName for solo-duty enemies is unresolved until the QuestBattle params are traced as tools/story/build_battles.py did for QuestBattle 112. Field kill names come from the local kill listeners (BNpcBase) and spawn captures.",
               "steps": [{"type": s[0], "target": s[1].replace("{guild}", guild(q)), "localTodoIndex": s[2],
                          "choreTags": chore_tags(s, q, prev_target),
                          "localTodoText": next((t.get("text", "") for t in q["objectives"]["todos"] if t["index"] == s[2]), None) if s[2] is not None else None,
                          "adaptation": s[3], "note": s[4]} for s in steps],
               "estimateSeconds": {"original": round(original), "adaptedElapsed": round(adapted_elapsed), "adaptedAttention": round(adapted_attention),
                                   "inputs": {"travelSeconds": round(trv), "zoneChanges": changes, "dialogueLines": lines, "cutsceneRefs": cuts,
                                              "kills": kills, "soloDuties": duties},
                                   "basis": "derived estimate (assumptions in tools/story/_msq_opening_steps.py); not measured play"}}
        out.append(rec)
        prev_target = q["target"]["name"]
        # NPCs met so far (issuers, targets and talk/fetch recipients), for the return-trip tag
        if qid in VARIANT_OF:
            continue  # alternatives of one another: a character plays only one of them
        visited_before.update({q["issuer"]["name"], q["target"]["name"]})
        visited_before.update(st["target"].split("->")[-1].split("(")[0].strip() for st in rec["steps"] if st["type"] in ("talk", "fetch"))
    doc = {"generatedBy": "tools/story/_msq_opening_steps.py", "route": "uldah", "quests": out,
           "assumptions": {"runSpeed": RUN, "pathFactor": PATH_FACTOR, "zoneChangeSeconds": ZONE_CHANGE, "secondsPerDialogueLine": LINE,
                           "secondsPerCutsceneRef": CUTSCENE, "secondsPerKill": KILL, "secondsPerSoloDuty": SOLO_DUTY, "secondsPerMenu": MENU,
                           "adaptedTravelFactor": 0.6}}
    (MSQ / "uldah-opening-steps.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), "utf-8")

    # ---- chain-wide local classification of ToDos -------------------------------------
    by_genre = collections.OrderedDict()
    lvl_gates, trips = [], []
    prev_level, prev_scene = None, None
    transitions_within = transitions_between = 0
    hub_visits = collections.Counter()
    for c in chain["quests"]:
        if c["id"] not in set(route):
            continue
        q = load(c["id"])
        g = by_genre.setdefault(c["genre"], collections.Counter())
        g["quests"] += 1
        kinds = []
        for t in q["objectives"]["todos"]:
            tk = {x["kind"] for x in t["targets"]}
            types = {d["levelType"] for d in t["levelDetails"]}
            if "special" in tk and any(x["id"] in (5010000, 5020000) for x in t["targets"]):
                k = "instance/battle"
            elif any(x["id"] == 5000000 for x in t["targets"]) or "BNpcBase" in tk:
                k = "kill (enemy group / BNpcBase)"
            elif "Aetheryte" in tk:
                k = "interact (EObj)"
            elif tk == {"ENpcResident"}:
                k = "talk/deliver (NPC)"
            elif "EObj" in tk:
                k = "interact (EObj)"
            elif 51 in types:
                k = "area objective (kill/search)"
            else:
                k = "other"
            kinds.append(k)
            g["todo:" + k] += 1
        if kinds and all(k == "talk/deliver (NPC)" for k in kinds):
            g["talkOnlyQuests"] += 1
        if q["content"]["instanceContent"]:
            g["instanceQuests"] += 1
        if q["content"]["questBattles"]:
            g["questBattleQuests"] += 1
        lv = c["level"]
        if prev_level is not None and lv - prev_level >= 3:
            lvl_gates.append({"questId": c["id"], "name": c["name"], "from": prev_level, "to": lv})
        prev_level = max(prev_level or 0, lv)
        # scene transitions in objective order: issuer -> ToDo levels (in ToDo order); plus the hop from the
        # previous quest's turn-in scene to this quest's issuer scene.
        seq_scenes = [scene_of(t) for t, _ in positions(q)]
        if prev_scene is not None and seq_scenes and seq_scenes[0] != prev_scene:
            transitions_between += 1
        transitions_within += sum(1 for a, b in zip(seq_scenes, seq_scenes[1:]) if a != b)
        for sc in set(seq_scenes):
            hub_visits[sc] += 1
        prev_scene = seq_scenes[-1] if seq_scenes else prev_scene
    ev = {"generatedBy": "tools/story/_msq_opening_steps.py",
          "uldahOpening": [{"id": r["questId"], "name": r["name"], **r["estimateSeconds"]["inputs"],
                            "original": r["estimateSeconds"]["original"], "adaptedElapsed": r["estimateSeconds"]["adaptedElapsed"],
                            "adaptedAttention": r["estimateSeconds"]["adaptedAttention"]} for r in out],
          "routeTodoClassificationByGenre": {k: dict(v) for k, v in by_genre.items()},
          "levelJumpsOf3OrMore": lvl_gates,
          "sceneTransitions": {"withinQuests": transitions_within, "betweenQuests": transitions_between,
                               "basis": "territories folded to their walkable scene; issuer then ToDo Level rows in ToDo order"},
          "mostVisitedScenes": [{"territoryId": t, "name": terr_scene_name(t), "quests": n} for t, n in hub_visits.most_common(15)],
          "classificationBasis": "derived from local listener/ToDo data: ENpc targets=talk/deliver, EObj=interact, Level.Type 51 area markers=kill/search area, pseudo listeners 5010000/5020000=instance or battle result, 5000000=enemy group"}
    (PROJECT / "evidence/story/msq-steps.json").write_text(json.dumps(ev, ensure_ascii=False, indent=1), "utf-8")
    for r in ev["uldahOpening"]:
        print(r)
    print(json.dumps(ev["routeTodoClassificationByGenre"], ensure_ascii=False))
    print(len(lvl_gates), lvl_gates[:40])
    print(ev["sceneTransitions"], ev["mostVisitedScenes"])


if __name__ == "__main__":
    main()
