"""doh-GSM lane generator (read-only on the repo). Usage:
  python -I -B -X utf8 gen_lane.py <repo> <sheetdir> <stagedir>
<sheetdir> holds JSON dumps of the installed TC sheets (Recipe, RecipeLevelTable, Item, GatheringItem, GatheringPointBase,
GatheringPoint, GatheringType, CraftType, ClassJob, PlaceName) read with tools/job_audit/local_excel.py exactly like
work/codex/systems/crafting/extract.py (EXH sha256 + physical offset/type validated; sha256 are copied into recipes-gsm.json).
<stagedir> receives the files of the patch (paths relative to the repo root). Nothing under <repo> is written.
"""
import json, sys, re
from pathlib import Path

REPO = Path(sys.argv[1]); SHEETS = Path(sys.argv[2]); STAGE = Path(sys.argv[3])
FOLDER = "data/original-client/quests/e27-doh-GSM"
L = lambda n: json.load(open(SHEETS / (n + ".json"), encoding="utf8"))
HDR = {n: L(n)["hdr"][n] for n in ("Recipe", "RecipeLevelTable", "CraftType", "Item", "GatheringItem", "GatheringPoint", "GatheringPointBase", "ClassJob")}
rec, rlt, item, gpb, gi, gp, gt, ct, pn, cj = (L(n)["rows"] for n in ("Recipe", "RecipeLevelTable", "Item", "GatheringPointBase", "GatheringItem", "GatheringPoint", "GatheringType", "CraftType", "PlaceName", "ClassJob"))
# note: tuple order above is rec, rlt, item, gpb, gi, gp, gt, ct, pn, cj
nm = lambda i: item.get(str(i), {}).get("Name", "?")
jl = lambda p: json.load(open(REPO / p, encoding="utf8"))
chain = jl("data/story/jobquests/GSM.json")["chain"]
shops = jl("data/original-client/items/shops.json")["shops"]
loot = jl("data/original-client/items/loot.json")["mobDropRelations"]

shop_by_item, drop_by_item = {}, {}
for s in shops:
    for it in s["items"]:
        for se in s["sellers"]:
            shop_by_item.setdefault(it["item"], {})[(se["name"], tuple(sorted({t["id"] for t in se["territories"]})))] = it.get("price")
for r in loot:
    drop_by_item.setdefault(r["item"], set()).add((r["bnpcName"], r["bnpcNameTc"]))
byres = {}
for i, r in rec.items():
    if r["ItemResult"]:
        byres.setdefault(r["ItemResult"], []).append(int(i))
gitems, base_by_gi, pts_by_base = {}, {}, {}
for k, v in gi.items(): gitems.setdefault(v["Item"], []).append(int(k))
for b, v in gpb.items():
    for s in range(8):
        g = v["Item[%d]" % s]
        if g: base_by_gi.setdefault(g, []).append(int(b))
for p, v in gp.items(): pts_by_base.setdefault(v["GatheringPointBase"], []).append(int(p))

GATES = ("Quest", "ItemRequired", "StatusRequired", "SecretRecipeBook", "IsSpecializationRequired", "IsExpert", "RequiredCraftsmanship", "RequiredControl", "RequiredQuality")
CODEX_GATES = ["RequiredQuality", "RequiredCraftsmanship", "RequiredControl", "Quest", "ItemRequired", "StatusRequired", "SecretRecipeBook", "IsSpecializationRequired", "IsExpert", "MaxAdjustableJobLevel"]


def ing(r): return [(r["Ingredient[%d]" % k], r["AmountIngredient[%d]" % k]) for k in range(8) if r["AmountIngredient[%d]" % k]]


def gather(it):
    out = []
    for g in gitems.get(it, []):
        for b in base_by_gi.get(g, []):
            ps = pts_by_base.get(b, [])
            terr = {}
            for p in ps:
                key = gp[str(p)]["TerritoryType"]
                terr.setdefault(key, set()).add(pn.get(str(gp[str(p)]["PlaceName"]), {}).get("Name", "") or "(no PlaceName)")
            out.append({"gatheringItemRow": g, "gatheringPointBase": b, "gatheringType": gpb[str(b)]["GatheringType"], "typeName": gt[str(gpb[str(b)]["GatheringType"])]["Name"],
                        "gatheringLevel": gpb[str(b)]["GatheringLevel"], "hidden": gi[str(g)]["IsHidden"], "pointCount": len(ps),
                        "pointsByTerritory": {str(k): sorted(v) for k, v in sorted(terr.items())}})
    return out


def leaf(it):
    d = {"item": it, "name": nm(it)}
    if 2 <= it <= 19:
        d["kind"] = "crystal"; d["source"] = "OPEN: crystal/shard supply (Item 2-19) not traced"; return d
    g = gather(it)
    if g: d["gather"] = g
    if it in shop_by_item:
        d["npcShops"] = [{"seller": k[0], "territories": list(k[1]), "price": v} for k, v in sorted(shop_by_item[it].items(), key=lambda kv: (kv[0][0], kv[0][1]))][:8]
    if it in drop_by_item: d["mobDrops"] = [{"bnpcName": a, "name": b} for a, b in sorted(drop_by_item[it])][:10]
    if not (g or it in shop_by_item or it in drop_by_item): d["kind"] = "unresolved"; d["source"] = "OPEN: no GatheringItem row, no NPC shop row and no MobDrop row in the local indices"
    return d


def rinfo(rid):
    r = rec[str(rid)]
    return {"recipe": rid, "craftType": r["CraftType"], "craftName": ct[str(r["CraftType"])]["Name"], "level": rlt[str(r["RecipeLevelTable"])]["ClassJobLevel"],
            "resultQty": r["AmountResult"], "canHq": r["CanHq"], "gates": {k: r[k] for k in GATES if r[k]}}


def tree(it, seen=()):
    n = {"item": it, "name": nm(it)}
    rs = byres.get(it, [])
    if rs and it not in seen:
        n["recipes"] = []
        for rid in sorted(rs):
            x = rinfo(rid)
            x["ingredients"] = [dict({"item": a, "name": nm(a), "qty": q}, **({"sub": tree(a, seen + (it,))} if a > 19 else {})) for a, q in ing(rec[str(rid)])]
            n["recipes"].append(x)
    else:
        n.update(leaf(it))
    return n


def flat_recipes(n, acc):
    for x in n.get("recipes", []):
        acc[x["recipe"]] = x
        for a in x["ingredients"]:
            if "sub" in a: flat_recipes(a["sub"], acc)
    return acc


def leaves(n, acc):
    if "recipes" in n:
        for x in n["recipes"]:
            for a in x["ingredients"]:
                if "sub" in a: leaves(a["sub"], acc)
    else:
        acc[n["item"]] = n
    return acc


def lua_scenes(qid):
    s = jl("data/story/scenes/%d.json" % qid)
    out = []
    for sc in s["scenes"]:
        kinds = [st["kind"] for st in sc["steps"]]
        trade = [st for st in sc["steps"] if st.get("method") == "SetNpcTradeItem"]
        out.append({"scene": sc["scene"], "handler": sc["handler"],
                    "hasOffer": "quest_offer" in kinds, "hasAccepted": "quest_accepted" in kinds, "hasNpcTrade": any(st.get("method") == "NpcTrade" for st in sc["steps"]),
                    "tradeItemSource": "p0:GetNpcTradeItemInfo(loop, sequence, npcBaseId) (items not named in the Lua; they come from the Quest sheet RITEM rows)" if trade else None,
                    "hasReward": "quest_reward" in kinds, "hasComplete": "quest_completed" in kinds, "hasYesNo": "yes_no" in kinds,
                    "cameraOps": sum(1 for k in kinds if k in ("camera", "fade", "gaze", "position", "spawn")), "talkLines": kinds.count("talk"),
                    "speakers": sorted({st.get("speakerKey") for st in sc["steps"] if st.get("speakerKey")}),
                    "returns": [{"cond": st.get("condition"), "args": json.dumps(st["args"], ensure_ascii=False)} for st in sc["steps"] if st["kind"] == "return"]})
    return out


SERVED = {"guild-join", "scene-zone-move", "hand-over", "cutscene"}
UNSERVED_NOTE = {
    "craft-item": "proposed tag only (not in SUPPORTED_CAPABILITIES): the front serves no crafting window/synthesis; Codex CraftingRules (work/codex/systems/crafting) is a rules-only pack with no front hook and BSM-only samples",
    "gather-nodes": "proposed tag only: the front serves no gathering node/tool interaction; Codex GatheringRules is rules-only (3 sample nodes, none an ore node)",
    "real-item-hand-over": "ClientQuests.HandOver does not read or consume inventory (event-item implementation_choice, ClientQuests.cs:548-552); a crafted RITEM would be accepted without being held",
    "hq-item": "quest text asks for a high-quality item; the Quest sheet columns / Lua for the required quality are not read (OPEN)",
    "materia-meld": "quest text asks for an item with materia melded; no meld model is served (OPEN)",
}

CFG = {  # per quest: hand-over wording and required-quality hints taken from the journal text (MEASURED text; reading INFERRED)
    66146: dict(count="1 (text: 製作一個)", hq=False, materia=False),
    66147: dict(count="3 (text: 做出3個)", hq=False, materia=False),
    66149: dict(count="12 (text: 製作12箱)", hq=False, materia=False),
    66150: dict(count="1 each (text names two items)", hq=False, materia=False),
    66151: dict(count="1", hq=False, materia=True),
    66152: dict(count="1", hq=True, materia=False),
    66153: dict(count="1", hq=True, materia=False),
    66191: dict(count="1", hq=False, materia=False),
    66192: dict(count="1", hq=False, materia=False),
    66193: dict(count="1 of each of three variants", hq=False, materia=False),
    66194: dict(count="1", hq=False, materia=False),
}

by_id = {c["id"]: c for c in chain}
def q_prev(r): return [p["id"] for p in r["requirements"]["previousQuests"]]
def nm_q(x):
    try: return jl("data/story/quests/quests/%d.json" % x)["name"]
    except Exception: return "?"
QIDS = [65723] + [c["id"] for c in chain if c["level"] <= 50]
QIDS_SET = set(QIDS)
quests_out, all_recipes = {}, {}
for qid in QIDS:
    r = jl("data/story/quests/quests/%d.json" % qid)
    params = r["questParams"]
    rit = [(p["instruction"], p["value"]) for p in params if re.fullmatch(r"RITEM\d+", p["instruction"])]
    ev = [{"param": p["instruction"], "eventItemId": p["value"]} for p in params if re.fullmatch(r"ITEM\d+", p["instruction"])]
    for e in ev:
        for u in r.get("itemsUsed", []):
            if u["instruction"] == e["param"]: e["name"] = u["name"]
    required = []
    trees = {}
    for pname, iid in rit:
        t = tree(iid); trees[iid] = t
        flat_recipes(t, all_recipes)
        required.append({"param": pname, "itemId": iid, "name": nm(iid), "craft": t})
    lv = {}
    for t in trees.values(): leaves(t, lv)
    blockers = []
    hand = bool(required)
    caps_needed = ["hand-over"] if hand else []
    if qid in (66146, 66147, 66149, 66150, 66151, 66152, 66153, 66191, 66192, 66193, 66194): caps_needed += ["craft-item"]
    if any(x.get("gather") for x in lv.values()): caps_needed.append("gather-nodes")
    caps_needed.append("real-item-hand-over") if hand else None
    cfg = CFG.get(qid, {})
    if cfg.get("hq"): caps_needed.append("hq-item")
    if cfg.get("materia"): caps_needed.append("materia-meld")
    caps_needed = [c for c in caps_needed if c]
    if any(len(lua_scenes(qid)) and s["cameraOps"] > 5 for s in lua_scenes(qid)): caps_needed.append("cutscene")
    unserved = [c for c in caps_needed if c not in SERVED and c not in ("real-item-hand-over",)]
    for c in caps_needed:
        if c in UNSERVED_NOTE: blockers.append({"kind": c, "detail": UNSERVED_NOTE[c], "evidence": "MEASURED (ClientQuests.cs:105, :548-552; work/codex/systems/*/spec.md) + INFERRED (reading of quest text)"})
    for iid, x in sorted(lv.items()):
        if x.get("kind") == "unresolved":
            blockers.append({"kind": "unresolved-material", "detail": "%d %s: %s" % (iid, x["name"], x["source"]), "evidence": "MEASURED absence in local indices"})
        elif not x.get("gather") and not x.get("npcShops") and x.get("mobDrops"):
            blockers.append({"kind": "drop-only-material", "detail": "%d %s: only MobDrop relations (BNpcName %s), no probability, no spawn binding to a field" % (iid, x["name"], ", ".join(m["name"] for m in x["mobDrops"][:4])), "evidence": "MEASURED (items/loot.json mobDropRelations; probability null)"})
    if qid == 65723:
        blockers.append({"kind": "no-typed-record", "detail": "class GSM is outside work/quest-data/scope.py FAMILIES: 65723 is not in work/quest-data/cache/records.json, playable.json, definitions-e25d.json or data/original-client/quests/scenes; ClassJobIds/CategoryJobs have no crafter row", "evidence": "MEASURED (scope.py:10-17, ClientQuests.cs:89, :367)"})
        blockers.append({"kind": "guild-join-accept-gate", "detail": "Lua scene 0 shows SYSTEM_000_23 'finish the Lv10 class quest of the first combat class' when IsQuestAcceptQualified is false; what that evaluates for a crafter guild is not in the Quest sheet columns read (acceptChecks empty)", "evidence": "MEASURED Lua text + OPEN rule"})
    if qid == 66144:
        blockers.append({"kind": "no-typed-record", "detail": "same as 65723: not in records.json/playable.json/scenes; prerequisite 65723 not reachable on the front", "evidence": "MEASURED"})
        blockers.append({"kind": "system-rewards", "detail": "QuestParams UNLOCK_RECIPE_BOOK 17, UNLOCK_IMAGE_RECIPE_BOOK 16, UNLOCK_IMAGE_CLASS_GLD 48, HOW_TO_CLASS_CHANGE 10, HOW_TO_GEAR_SET 38, UNLOCK_IMAGE_GEAR_SET 29, HOW_TO_JOB 94, LOGMESSAGE_CRAFT_NOTE_PAGE_UNLOCK 1193, GEARSET_UNLOCK 1905: meaning from names only; no server effect modelled", "evidence": "MEASURED params; effect OPEN"})
    if qid not in (65723,):
        for x in q_prev(r):
            if x in QIDS_SET and x not in (65723, 66144):
                blockers.append({"kind": "previous-quest-closed", "detail": "previous quest %d is a closed definition of this lane (needs crafting)" % x, "evidence": "MEASURED (register)"})
            elif x not in QIDS_SET:
                blockers.append({"kind": "previous-quest-outside-lane", "detail": "previous quest %d (%s) is not typed in the project (scope.py FAMILIES) and not a GSM class quest" % (x, nm_q(x)), "evidence": "MEASURED data/story + records.json absence"})
    if qid >= 66146:
        blockers.append({"kind": "scene-order", "detail": "which scene plays on which step (offer scene 0 / NpcTrade scene / reward cutscene) is order-dp only (no scene map built for crafter quests)", "evidence": "OPEN"})
    cx = by_id.get(qid)
    out = {
        "schema": "e27-doh-GSM-quest/1", "lane": "doh-GSM",
        "status": "INERT closed definition: nothing reads this folder; not registered; no client behaviour claimed",
        "questId": qid, "nativeId": r["nativeId"], "name": r["name"], "level": (cx or {"level": 1})["level"],
        "journal": {"genre": r["journal"]["genre"], "category": r["journal"]["category"]},
        "classJob": {"id": 11, "abbr": cj["11"]["Abbreviation"], "name": cj["11"]["Name"], "evidence": "MEASURED ClassJob sheet row 11 (TC name 金工師; the lane brief's 雕金匠 is not the installed TC name)"},
        "requirements": {"previous": [p["id"] for p in r["requirements"]["previousQuests"]], "previousJoin": r["requirements"]["previousQuestJoinMeaning"], "classJobRequired": r["requirements"]["classJobRequired"], "classJobCategory": r["requirements"]["classJobCategory"], "evidence": "MEASURED data/story/quests/quests/%d.json (local Quest sheet)" % qid},
        "issuer": {k: r["issuer"][k] for k in ("id", "name", "title")} | {"placement": r["issuer"]["placement"]},
        "target": {k: r["target"].get(k) for k in ("id", "name", "title")} | {"placement": r["target"].get("placement") or r["issuer"]["placement"]},
        "todos": [{"index": t["index"], "text": t["text"], "qty": t["qty"], "completesSeq": t["completesSeq"]} for t in r["objectives"]["todos"]],
        "sequences": [{"seq": s["seq"], "listeners": [{"id": l["id"], "name": l["name"], "kind": l["kind"], "todoIndex": l["todoIndex"]} for l in s["listeners"]]} for s in r["objectives"]["sequences"]],
        "journalText": [{"key": t["key"], "text": t["text"]} for t in r["text"]["journal"]],
        "requiredItems": required, "requiredItemCountText": cfg.get("count"),
        "eventItems": ev,
        "reward": {"gil": r["rewards"]["gil"], "expFactor": r["rewards"]["expFactor"], "items": [{"itemId": i["itemId"], "name": i["name"], "count": i["count"]} for i in r["rewards"]["items"]],
                   "optionalItems": [{"itemId": i["itemId"], "name": i["name"], "count": i["count"]} for i in r["rewards"]["optionalItems"]],
                   "unlocks": [x for x in r["rewards"]["unlocks"]], "actionOrTrait": (cx or {}).get("unlocks", {}),
                   "expAmount": None, "evidence": "MEASURED Quest sheet reward columns (expAmount needs ParamGrow, not mapped)"},
        "sceneLua": lua_scenes(qid),
        "capabilities": {"needed": caps_needed, "servedByFront": sorted(set(caps_needed) & SERVED), "unserved": unserved,
                         "frontServed": sorted(SERVED), "handOverSwitch": "OF_QUEST_ALLOW_HANDOVER=1 (+ OF_QUEST_TRADE_MULTI for multi-NPC)"},
        "rawMaterialLeaves": [{k: v for k, v in x.items()} for _, x in sorted(lv.items())],
        "blockers": blockers,
        "servable": False,
        "labels": "MEASURED = local sheet row / project data file; INFERRED = reading of text; OPEN = unknown",
    }
    quests_out[qid] = out

# --- playable-shape candidates (talk-only head of the chain), scene maps ---
def npc(r_npc):
    pl = r_npc["placement"]
    return {"enpcBaseId": r_npc["id"], "name": r_npc["name"], "territoryId": pl["territoryId"], "levelRow": pl["levelId"], "position": pl["position"], "evidence": "client-sheet"}

def returns(qid, scene):
    return [x for x in lua_scenes(qid) if x["scene"] == scene][0]


def cand_65723():
    q = quests_out[65723]; ij = npc(q["issuer"])
    return {"questId": 65723, "name": q["name"], "nativeId": q["nativeId"], "level": 1, "genre": "", "groups": ["class:GSM"],
            "requirements": {"categoryName": "所有職業", "categoryId": 1, "previous": [], "previousJoin": "all", "evidence": "client-sheet"},
            "issuer": ij, "receiver": dict(ij, evidence="INFERRED"),
            "steps": [{"seq": 0, "type": "guild-join-dialogue", "targetEnpc": [ij], "todos": [], "kills": [],
                       "scenes": [{"scene": 0, "offer": False, "accepted": False, "reward": False, "completed": False}],
                       "interactions": [{"actorId": ij["enpcBaseId"], "actorName": ij["name"], "trigger": "talk-issuer", "headScene": 0, "confidence": "join",
                                         "playPlan": [{"scene": 0, "playAfter": None, "when": None}], "hasCutscene": False, "handsOverItems": False, "tradeItems": [], "startsQuestBattle": None, "completesStep": True}],
                       "targetEobj": [], "areaRows": [], "journalText": None}],
            "rewards": {"gil": 0, "expFactor": 0, "expAmount": None, "items": [], "optionalItems": [], "systemRewards": [], "evidence": "client-sheet"},
            "sceneDispatch": "incomplete", "clientEvidenceComplete": False, "routeOrder": None, "questBattles": [], "instances": [], "capabilities": ["guild-join"], "tier": "A",
            "sceneMapFile": "scenes/65723.json", "sceneSchema": 2, "gates": [],
            "e27": {"status": "CANDIDATE, not registered; modelled on definitions-e25d.json entry 65719", "open": ["no ClassJobUnlock (requirements.classJobUnlock) in the local sheet for 65723, so the front would join without a class effect", "GSM is not in QuestCatalog.ClassJobIds"]}}


def cand_66144():
    q = quests_out[66144]; ij = npc(q["issuer"]); tg = npc(q["target"])
    rw = q["reward"]
    return {"questId": 66144, "name": q["name"], "nativeId": q["nativeId"], "level": 1, "genre": "金工師任務", "groups": ["class:GSM"],
            "requirements": {"categoryName": "所有職業", "categoryId": 1, "startClassJobId": None, "previous": [65723], "previousJoin": "all", "evidence": "client-sheet"},
            "issuer": ij, "receiver": tg,
            "steps": [
                {"seq": 0, "type": "accept", "targetEnpc": [ij], "todos": [], "kills": [],
                 "scenes": [{"scene": 0, "offer": True, "accepted": True, "reward": False, "completed": False}],
                 "interactions": [{"actorId": ij["enpcBaseId"], "actorName": ij["name"], "trigger": "talk-issuer", "headScene": 0, "confidence": "structure",
                                   "playPlan": [{"scene": 0, "playAfter": None, "when": None}], "hasCutscene": False, "handsOverItems": False, "tradeItems": [], "startsQuestBattle": None, "completesStep": True}],
                 "targetEobj": [], "areaRows": [], "journalText": q["journalText"][0]["text"]},
                {"seq": 255, "type": "report", "targetEnpc": [tg], "todos": [{"index": 0, "text": q["todos"][0]["text"], "qty": 1, "counter": "UI8AL", "counterMax": 0}], "kills": [],
                 "scenes": [{"scene": 1, "offer": False, "accepted": False, "reward": True, "completed": True}],
                 "interactions": [{"actorId": tg["enpcBaseId"], "actorName": tg["name"], "trigger": "talk", "headScene": 1, "confidence": "structure",
                                   "playPlan": [{"scene": 1, "playAfter": None, "when": None}], "hasCutscene": False, "handsOverItems": False, "tradeItems": [], "startsQuestBattle": None, "completesStep": True}],
                 "targetEobj": [], "areaRows": [], "journalText": q["journalText"][1]["text"]}],
            "rewards": {"gil": rw["gil"], "expFactor": rw["expFactor"], "expAmount": None, "items": [{"itemId": i["itemId"], "count": i["count"], "name": i["name"]} for i in rw["items"]], "optionalItems": [], "systemRewards": [], "evidence": "client-sheet"},
            "sceneDispatch": "structure", "clientEvidenceComplete": False, "routeOrder": None, "questBattles": [], "instances": [], "capabilities": [], "tier": "A",
            "sceneMapFile": "scenes/66144.json", "sceneSchema": 2, "gates": [],
            "e27": {"status": "CANDIDATE, not registered; modelled on definitions-e25d.json entry 65882 (accept + report)",
                    "open": ["seq 1 of the journal (SEQ_01/SEQ_02 text) has no listener row: objectives.sequences lists only seq 255, so the step list is accept + report as for 65882 (INFERRED)",
                             "system rewards (recipe book etc.) are not modelled", "reward item 風化金工錘 2391 equip/ownership path for a crafter class is not modelled", "prerequisite 65723 is not reachable on the front"]}}


def scene_map(qid, steps):
    q = quests_out[qid]
    inter = []
    for seq, actor, kind, stype, head, role, flags in steps:
        sc = returns(qid, head)
        inter.append({"sequence": seq, "actor": {"id": actor["id"], "define": None, "name": actor["name"], "listenerKind": kind, "listenerRow": None, "condition": None},
                      "trigger": "talk-issuer" if kind == "offer" else "talk", "stepType": stype, "headScene": head,
                      "scenes": [{"scene": head, "role": role, "returns": sc["returns"], "isCutscene": False, "cutscenes": [], "fadeOutWithoutFadeIn": False, "hasFade": False,
                                  "handsOverItems": False, "startsQuestBattle": None, "speakers": sc["speakers"], "talkLines": sc["talkLines"], **flags, "empty": False}],
                      "confidence": "join" if stype == "guild-join-dialogue" else "structure", "basis": ["structure:" + role], "alignCost": None, "completesStep": True,
                      "nextSequenceOnComplete": None, "playPlan": [{"scene": head, "playAfter": None, "when": None}], "hasCutscene": False, "needsFadeOrZoneMove": False,
                      "handsOverItems": False, "tradeItems": [], "startsQuestBattle": None,
                      "label": "client-lua-static (scene kinds) + INFERRED (alignment hand-set by the doh-GSM lane, not built by scene_mapper.py)"})
    return {"schema": "original-client-quest-scenes/1", "questId": qid, "nativeId": q["nativeId"], "name": q["name"], "level": q["level"],
            "method": "hand-authored by lane doh-GSM from data/story/scenes/%d.json (scene_mapper.py not run: it would write into data/)" % qid,
            "evidence": {"slots": "client-sheet", "scenes": "client-lua-static", "alignment": "INFERRED"},
            "sequences": [s[0] for s in steps], "interactions": inter, "noScene": [], "unusedScenes": [],
            "readiness": {"stepsWithoutMapping": [], "stepsWithOrderDpOnly": [], "mappedForPlay": True, "mappedButUnconfirmed": True},
            "alignCost": None, "previousBuildDisagreements": [], "override": None, "sapphireReferenceChain": {}, "questBattleIds": [], "eventItemVars": []}


def role_flags(offer=False, accepted=False, reward=False, completed=False):
    return {"offer": offer, "accepted": accepted, "reward": reward, "completed": completed}

iss65723 = quests_out[65723]["issuer"]; iss66144 = quests_out[66144]["issuer"]; tgt66144 = quests_out[66144]["target"]
sm = {65723: scene_map(65723, [(0, iss65723, "offer", "guild-join-dialogue", 0, "talk", role_flags())]),
      66144: scene_map(66144, [(0, iss66144, "offer", "accept", 0, "offer", role_flags(True, True)), (255, tgt66144, "npc", "report", 1, "reward", role_flags(False, False, True, True))])}

# --- recipes-gsm.json (same row shape as work/codex/systems/crafting/out/recipes.json) ---
rows = []
for rid in sorted(all_recipes):
    r = rec[str(rid)]
    lt = rlt[str(r["RecipeLevelTable"])]
    mats = [{"item": a, "quantity": q, "name": nm(a)} for a, q in ing(r)]
    req = {k: r[k] for k in CODEX_GATES}
    rows.append({"id": rid, "craftType": r["CraftType"], "craftName": ct[str(r["CraftType"])]["Name"], "level": lt["ClassJobLevel"], "result": r["ItemResult"], "quantity": r["AmountResult"],
                 "materials": mats, "simple": not any(req.values()), "requirements": req, "levelRow": r["RecipeLevelTable"],
                 "levelData": {k: lt[k] for k in ("ClassJobLevel", "Difficulty", "Durability", "Quality", "ProgressDivider", "QualityDivider")},
                 "factors": {k: r[k] for k in ("DifficultyFactor", "DurabilityFactor", "QualityFactor", "CanHq")}, "name": nm(r["ItemResult"])})
recipes_doc = {"schema": "e27-doh-GSM-recipes/1", "note": "rows for the recipes (any CraftType) that the GSM class quests Lv1-50 + 66153's chain need; row shape = work/codex/systems/crafting/out/recipes.json; read by the same validated method (EXH sha256 below)",
               "headers": {k: HDR[k] for k in ("Recipe", "RecipeLevelTable", "CraftType", "Item")}, "rows": rows}

# --- register.json ---
reg_q = []
for qid in QIDS:
    q = quests_out[qid]
    reg_q.append({"questId": qid, "name": q["name"], "level": q["level"], "previous": q["requirements"]["previous"], "previousJoin": q["requirements"]["previousJoin"],
                  "issuer": {"id": q["issuer"]["id"], "name": q["issuer"]["name"], "territoryId": q["issuer"]["placement"]["territoryId"]},
                  "target": {"id": q["target"]["id"], "name": q["target"]["name"], "territoryId": q["target"]["placement"]["territoryId"]},
                  "definitionFile": "%s/%d.json" % (FOLDER, qid),
                  "candidateFile": ("%s/%d.playable.json" % (FOLDER, qid)) if qid in (65723, 66144) else None,
                  "requiredItems": [{"param": x["param"], "itemId": x["itemId"], "name": x["name"], "recipes": [{"recipe": y["recipe"], "craftName": y["craftName"], "level": y["level"], "gates": y["gates"]} for y in x["craft"].get("recipes", [])]} for x in q["requiredItems"]],
                  "capabilitiesNeeded": q["capabilities"]["needed"], "unserved": q["capabilities"]["unserved"],
                  "blockers": [{"kind": b["kind"], "detail": b["detail"]} for b in q["blockers"]],
                  "status": "closed"})
register = {"schema": "e27-doh-GSM-register/1", "lane": "doh-GSM",
            "status": "INERT: no definition is registered; `register` is empty on purpose (see STATUS.md)",
            "servedCapabilities": sorted(SERVED), "servedSource": "work/original-client-run/event_flow.py SUPPORTED_CAPABILITIES (= ClientQuests.cs FrontServedCapabilities)",
            "classJob": {"id": 11, "abbr": "GSM", "name": "金工師", "craftTypeRow": 3, "craftTypeName": ct["3"]["Name"], "dohDolJobIndex": cj["11"]["DohDolJobIndex"], "evidence": "MEASURED ClassJob row 11 + CraftType row 3 (local sheets)"},
            "register": [],
            "candidatesIfIntegratorWantsTheTalkOnlyHead": [65723, 66144],
            "candidateRequirements": ["a typed record for the quest (scope.py FAMILIES has no crafter family; records.json lacks it)", "the scene map files in %s/scenes/ copied to data/original-client/quests/scenes/" % FOLDER,
                                       "QuestCatalog.ClassJobIds / CategoryJobs get GSM rows if the job switch is wanted", "a live check that the join dialogue (scene 0) and the 66144 offer/reward scenes play on the stated NPCs"],
            "sheetHeaders": {k: HDR[k] for k in HDR},
            "quests": reg_q}

files = {}
for qid, q in quests_out.items(): files["%s/%d.json" % (FOLDER, qid)] = q
files["%s/65723.playable.json" % FOLDER] = cand_65723()
files["%s/66144.playable.json" % FOLDER] = cand_66144()
files["%s/scenes/65723.json" % FOLDER] = sm[65723]
files["%s/scenes/66144.json" % FOLDER] = sm[66144]
files["%s/recipes-gsm.json" % FOLDER] = recipes_doc
files["%s/register.json" % FOLDER] = register
for rel, doc in files.items():
    p = STAGE / rel; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
print(len(files), "files;", len(rows), "recipe rows")
for qid, q in quests_out.items():
    print(qid, q["name"], "needed", q["capabilities"]["needed"], "blockers", [b["kind"] for b in q["blockers"]])
