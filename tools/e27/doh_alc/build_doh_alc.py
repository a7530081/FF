"""doh-ALC builder: writes alc-requirements.json, per-quest definition files and register.json into --out (never in place).
python -I -B -X utf8 build_doh_alc.py --root <repo> --out <dir>
Evidence labels: MEASURED (installed TC sheet row / data file / decoded client Lua) / INFERRED / OPEN. Nothing is run in the client."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import alc_lib as L

DEF_QUESTS = [65726, 66111, 66113, 66114, 66116, 66119, 66184, 66185]   # structurally clean scene lists; the other five stay closed (see CLOSED)
CLOSED = {
    66117: "two NPCs (塞文利安 seq 1, 阿爾達拉 seq 2) listen for the same two items and scenes 2,3,5,6,8 have no steps: scene dispatch for the second hand-over is unmapped",
    66118: "needs a melded item (extra GetNumOfItems arg) and scene 1 is empty between the offer and the trade scene 2: dispatch unmapped",
    66120: "two NPCs (塞文利安, 瓦・布莉亞) listen for the same 3 HQ items; scenes 2,3,5,6,8 empty; seq 2 target is in another placement set: dispatch unmapped",
    66183: "seq 1 and 2 are bare talks (迪特里希, 塞文利安) with empty scenes 1,2; the HQ hand-over is scene 3: dispatch unmapped",
    66186: "four NPC steps, three information NPCs in 130, empty scenes 2-6,8, cutscene scene 9, melded + HQ staff: dispatch unmapped",
}
SERVED = set(["cutscene", "event-abort-cleanup", "guild-join", "hand-over", "quest-battle", "quest-var-sync", "scene-zone-move"])
NEW_TAG = "inventory-item-hand-over"      # closed on purpose: the rules' HandOver never checks or consumes inventory items
CLASS_TAG = "doh-class-alc"  # The opt-in ID lookup does not implement class progression.


def stepdoc(root, qid):
    d = L.jload(root / f"data/story/quests/quests/{qid}.json")
    s = L.jload(root / f"data/story/scenes/{qid}.json")
    return d, s


def placement(a):
    p = a["placementCandidates"][0] if "placementCandidates" in a else a["placement"]
    return {"enpcBaseId": a["id"], "name": a["name"], "territoryId": p["territoryId"], "levelRow": p["levelId"], "position": p["position"], "evidence": "client-sheet"}


def item_requirements(root, qid, d, s):
    ritem = {p["instruction"]: p["value"] for p in d["questParams"] if p["instruction"].startswith("RITEM")}
    checks = L.lua_item_checks(s)
    listens = L.lua_listen_items(s)
    reqs = []
    for slot, item in sorted(ritem.items()):
        c = [x for x in checks if x["slot"] == slot]
        qty_lua = next((x["lessThan"] for x in c if x["lessThan"] is not None), None)
        qty_todo = next((x["todoArgsQty"] for x in c if x["todoArgsQty"] is not None), None)
        extra = next((x["extraArgs"] for x in c if x["extraArgs"]), [])
        flt = c[0]["filter"] if c else None
        lst = [l for l in listens if any(i["slot"] == slot for i in l["items"])]
        reqs.append({"slot": slot, "item": item, "filter": flt, "filterBasis": ("client-lua-static GetTodoArgs/IsQualified (filter name only; meaning INFERRED from the name)" if c else "OPEN (no GetNumOfItems check for this slot in the decoded Lua)"),
                     "qty": qty_lua if qty_lua is not None else qty_todo, "qtyBasis": ("client-lua-static" if (qty_lua is not None or qty_todo is not None) else "OPEN (no Lua count; journal text only)"),
                     "positionalExtraArgs": extra, "listenFlag": next((i["flag"] for l in lst for i in l["items"] if i["slot"] == slot), None),
                     "listenedAt": [l["condition"] for l in lst]})
    return reqs


def build_requirements(root, with_sheets=True):
    quests = {}
    needed = set()
    for q in L.ALC_QUESTS:
        d, s = stepdoc(root, q)
        reqs = item_requirements(root, q, d, s)
        needed |= {r["item"] for r in reqs}
        quests[str(q)] = {"name": d["name"], "level": d["requirements"]["classJobLevel"], "expansion": d["expansion"]["name"],
                          "previous": [p["id"] for p in d["requirements"]["previousQuests"]], "itemRequirements": reqs}
    out = {"schema": "e27-doh-ALC-requirements/1", "status": "DATA ONLY; nothing run in the client or a server",
           "labels": "MEASURED = installed TC sheet row (R10 column names are clues; EXH sha256 + offset/type verified) or decoded client Lua; INFERRED; OPEN",
           "craft": {"classJob": L.ALC_CLASSJOB, "craftType": L.ALC_CRAFTTYPE}, "quests": quests}
    if not with_sheets:
        return out
    ct = L.table("CraftType", ["Name"])
    cj = L.table("ClassJob", ["Name", "Abbreviation", "DohDolJobIndex", "UnlockQuest", "ClassJobCategory"], set(range(8, 20)))
    rec = L.table("Recipe", ["CraftType", "ItemResult", "AmountResult", "RecipeLevelTable", "RequiredQuality", "RequiredCraftsmanship", "RequiredControl", "Quest",
                             "ItemRequired", "StatusRequired", "SecretRecipeBook", "IsSpecializationRequired", "IsExpert", "CanHq"]
                  + [f"{k}[{i}]" for k in ("Ingredient", "AmountIngredient") for i in range(8)])
    lv = L.table("RecipeLevelTable", ["ClassJobLevel"])
    by_result = {}
    for rid, r in rec.items():
        if r["ItemResult"] > 0:
            by_result.setdefault(r["ItemResult"], []).append(rid)
    need = set(needed); frontier = set(needed); depth = 0
    while frontier and depth < 5:
        nxt = set()
        for it in frontier:
            for rid in by_result.get(it, []):
                r = rec[rid]
                for k in range(8):
                    x = r[f"Ingredient[{k}]"]
                    if r[f"AmountIngredient[{k}]"] > 0 and x > 1 and x not in need:
                        need.add(x); nxt.add(x)
        frontier = nxt; depth += 1
    names = L.table("Item", ["Name"], need | set(range(2, 20)))
    gi = L.table("GatheringItem", ["Item", "GatheringItemLevel", "IsHidden"])
    gb = L.table("GatheringPointBase", ["GatheringType", "GatheringLevel"] + [f"Item[{i}]" for i in range(8)])
    gp = L.table("GatheringPoint", ["GatheringPointBase", "TerritoryType", "PlaceName", "Type", "Count", "GatheringSubCategory", "GatheringPointBonus[0]", "GatheringPointBonus[1]"])
    gt = L.table("GatheringType", ["Name"])
    pn = L.table("PlaceName", ["Name"])
    gi_by_item = {}
    for g, v in gi.items():
        gi_by_item.setdefault(v["Item"], []).append(g)
    base_by_gi = {}
    for b, v in gb.items():
        for i in range(8):
            if v[f"Item[{i}]"]:
                base_by_gi.setdefault(v[f"Item[{i}]"], []).append(b)
    pts_by_base = {}
    for p, v in gp.items():
        pts_by_base.setdefault(v["GatheringPointBase"], []).append(p)
    shops = L.jload(root / "data/original-client/items/shops.json")["shops"]
    shop_of = {}
    for s_ in shops:
        if not s_["sellers"]:
            continue
        sellers = [{"enpcBase": x["enpcBase"], "name": x["name"], "territoryIds": sorted({t["id"] for t in x.get("territories", [])} | {t["territoryId"] for t in x.get("sceneTerritories", [])})} for x in s_["sellers"]]
        for it in s_["items"]:
            shop_of.setdefault(it["item"], []).append({"shop": s_["shop"], "price": it.get("price"), "sellers": sellers})
    loot = L.jload(root / "data/original-client/items/loot.json")["mobDropRelations"]
    drops = {}
    for r in loot:
        if r["item"] in need:
            drops.setdefault(r["item"], {})[r["bnpcName"]] = r.get("bnpcNameTc")

    def recipe_row(rid):
        r = rec[rid]
        gates = {k: r[k] for k in ("RequiredQuality", "RequiredCraftsmanship", "RequiredControl", "Quest", "ItemRequired", "StatusRequired", "SecretRecipeBook", "IsSpecializationRequired", "IsExpert") if r[k]}
        return {"recipe": rid, "craftType": r["CraftType"], "craftName": ct[r["CraftType"]]["Name"], "level": lv[r["RecipeLevelTable"]]["ClassJobLevel"], "amount": r["AmountResult"], "canHq": r["CanHq"],
                "simple": not gates, "gates": gates, "ingredients": [{"item": r[f"Ingredient[{k}]"], "qty": r[f"AmountIngredient[{k}]"]} for k in range(8) if r[f"AmountIngredient[{k}]"] > 0]}

    def gather_rows(item):
        res = []
        for g in gi_by_item.get(item, []):
            for b in base_by_gi.get(g, []):
                pts = [{"row": p, "territory": gp[p]["TerritoryType"], "place": pn.get(gp[p]["PlaceName"], {}).get("Name"), "plain": not (gp[p]["GatheringPointBonus[0]"] or gp[p]["GatheringPointBonus[1]"] or gp[p]["GatheringSubCategory"])}
                       for p in sorted(pts_by_base.get(b, []))]
                res.append({"gatheringItemRow": g, "hidden": gi[g]["IsHidden"], "base": b, "gatheringType": gb[b]["GatheringType"], "typeName": gt[gb[b]["GatheringType"]]["Name"], "gatheringLevel": gb[b]["GatheringLevel"],
                            "pointCount": len(pts), "plainPointCount": sum(1 for p in pts if p["plain"]), "points": pts})
        return res

    items = {}
    for it in sorted(need):
        row = {"name": names[it]["Name"] if it in names else None, "recipes": [recipe_row(r) for r in by_result.get(it, [])],
               "gilShops": shop_of.get(it, []), "gathering": gather_rows(it)}
        if it in drops:
            row["mobDrops"] = {"evidence": "pack-reference (LuminaSupplemental MobDrop via data/original-client/items/loot.json; community-merged, probability null; not TC sheet data)", "bnpcNameCount": len(drops[it]), "sample": [{"bnpcName": k, "name": v} for k, v in sorted(drops[it].items())[:6]]}
        row["sourceSummary"] = [k for k, v in (("recipe", row["recipes"]), ("gilShop", row["gilShops"]), ("gathering", row["gathering"]), ("mobDrop", drops.get(it))) if v] or ["NONE-FOUND (OPEN)"]
        items[str(it)] = row
    out["craft"].update({"craftTypeName": ct[L.ALC_CRAFTTYPE]["Name"], "classJobRow": cj[L.ALC_CLASSJOB], "dohDolJobIndexByClassJob": {str(k): [v["Abbreviation"], v["DohDolJobIndex"]] for k, v in sorted(cj.items())},
                         "craftTypes": {str(k): v["Name"] for k, v in ct.items()}, "gatheringTypes": {str(k): v["Name"] for k, v in gt.items()}})
    out["items"] = items
    out["headers"] = dict(L.HEADERS)
    # per-quest recipe level vs quest level (MEASURED from Recipe/RecipeLevelTable)
    for q, v in quests.items():
        for r in v["itemRequirements"]:
            rows = [x for x in items[str(r["item"])]["recipes"] if x["craftType"] == L.ALC_CRAFTTYPE]
            r["alcRecipes"] = [{"recipe": x["recipe"], "level": x["level"], "amount": x["amount"], "canHq": x["canHq"], "simple": x["simple"]} for x in rows]
            r["recipeLevelAboveQuestLevel"] = bool(rows) and min(x["level"] for x in rows) > v["level"]
            r["craftsNeeded"] = (-(-r["qty"] // rows[0]["amount"])) if (rows and r["qty"]) else None
    return out


def make_def(root, qid):
    d, s = stepdoc(root, qid)
    reqs = item_requirements(root, qid, d, s)
    iss = placement(d["scriptActors"][0] if qid != 65726 else {"id": d["issuer"]["id"], "name": d["issuer"]["name"], "placement": d["issuer"]["placement"]})
    if qid == 66111:
        iss = placement(next(a for a in d["scriptActors"] if a["id"] == d["issuer"]["id"]))
    tgt = placement(next((a for a in d["scriptActors"] if a["id"] == d["target"]["id"]), {"id": d["issuer"]["id"], "name": d["issuer"]["name"], "placement": d["issuer"]["placement"]})) if qid != 65726 else iss
    sc = {x["scene"]: x for x in L.scene_summary(s)}
    rw = d["rewards"]
    steps = []
    jt = {x["key"]: x["text"] for x in d["text"]["journal"]}
    todo = d["objectives"]["todos"]
    step_types = {}
    if qid == 65726:
        steps.append({"seq": 0, "type": "guild-join-dialogue", "targetEnpc": [iss], "todos": [], "kills": [],
                      "scenes": [{"scene": 0, "offer": False, "accepted": False, "reward": False, "completed": False}],
                      "interactions": [{"actorId": iss["enpcBaseId"], "actorName": iss["name"], "trigger": "talk-issuer", "headScene": 0, "confidence": "join",
                                        "playPlan": [{"scene": 0, "playAfter": None, "when": None}], "hasCutscene": False, "handsOverItems": False, "tradeItems": [], "startsQuestBattle": None, "completesStep": True}],
                      "journalText": None})
        caps, tier = ["guild-join", CLASS_TAG], "A"
    else:
        steps.append({"seq": 0, "type": "accept", "targetEnpc": [iss], "todos": [], "kills": [],
                      "scenes": [{"scene": 0, "offer": True, "accepted": True, "reward": False, "completed": False}],
                      "interactions": [{"actorId": iss["enpcBaseId"], "actorName": iss["name"], "trigger": "talk-issuer", "headScene": 0, "confidence": "structure",
                                        "playPlan": [{"scene": 0, "playAfter": None, "when": None}], "hasCutscene": False, "handsOverItems": False, "tradeItems": [], "startsQuestBattle": None, "completesStep": True}],
                      "targetEobj": [], "areaRows": [], "journalText": jt.get("SEQ_00")})
        if qid == 66111:
            # one talk step: scene 1 = YesNo (join?) + QuestReward; no hand-over
            steps.append({"seq": 255, "type": "report", "targetEnpc": [tgt], "todos": [{"index": 0, "text": todo[0]["text"], "qty": 1, "counter": "UI8AL", "counterMax": 0}], "kills": [],
                          "scenes": [{"scene": 1, "offer": False, "accepted": False, "reward": True, "completed": True}],
                          "interactions": [{"actorId": tgt["enpcBaseId"], "actorName": tgt["name"], "trigger": "talk", "headScene": 1, "confidence": "structure",
                                            "playPlan": [{"scene": 1, "playAfter": None, "when": None}], "hasCutscene": False, "handsOverItems": False, "tradeItems": [], "startsQuestBattle": None, "completesStep": True}],
                          "targetEobj": [], "areaRows": [], "journalText": jt.get("SEQ_01")})
            caps, tier = [CLASS_TAG], "A"
        else:
            trade = next(n for n, x in sc.items() if any(k[0] == "trade" and k[1] == "NpcTrade" for k in x["kinds"]))
            reward = next(n for n, x in sc.items() if any(k[0] == "quest_reward" for k in x["kinds"]))
            steps.append({"seq": 255, "type": "report", "targetEnpc": [tgt], "todos": [{"index": 0, "text": todo[0]["text"], "qty": 1, "counter": "UI8AL", "counterMax": 0}], "kills": [],
                          "scenes": [{"scene": trade, "offer": False, "accepted": False, "reward": False, "completed": False}, {"scene": reward, "offer": False, "accepted": False, "reward": True, "completed": True}],
                          "interactions": [{"actorId": tgt["enpcBaseId"], "actorName": tgt["name"], "trigger": "talk", "headScene": trade, "confidence": "structure",
                                            "playPlan": [{"scene": trade, "playAfter": None, "when": None},
                                                         {"scene": reward, "playAfter": trade, "when": {"returnIndex": 0, "op": "==", "value": 1, "meaning": "hand-over confirmed (ret#NpcTrade == 1 in the Lua)"}}],
                                            "hasCutscene": False, "handsOverItems": True, "tradeItems": [], "startsQuestBattle": None, "completesStep": True}],
                          "targetEobj": [], "areaRows": [], "journalText": jt.get("SEQ_01")})
            caps, tier = ["hand-over", NEW_TAG, CLASS_TAG], "C"
    rq = d["requirements"]
    blockers = []
    closed = [c for c in caps if c not in SERVED]
    if qid == 65726:
        blockers += [
            {"kind": "no-alc-guild-row", "evidence": "MEASURED", "detail": "guild-join-results.json classes = ACN ARC CNJ GLA LNC MRD PGL ROG THM; no ALC row. Scene 0 returns {select if 0 <= GetClassLevel(CLASS_JOB_ALCHEMIST) then result 7} (client-lua-static), same shape as the other guilds; the join answer would be the YesNo boolean (1) per GUILD_JOIN_RESULT."},
            {"kind": "quest-classjobunlock-zero", "evidence": "MEASURED", "detail": "Quest sheet row 65726 ClassJobUnlock = 0 (65719 has 7); RunService.GuildJoin unlocks a class only when q.ClassJobUnlock > 0 and ClassJobIds/catalog.Jobs know it: ALC 14 exists only in the OF_DOH=1 lookup, data/jobs has no ALC job, so joining unlocks nothing."},
            {"kind": "accept-qualification", "evidence": "MEASURED text / OPEN rule", "detail": "scene 0 branches on p1:IsQuestAcceptQualified(questId); the refusal text says a 10-level quest of the first-chosen battle class is needed. The Quest sheet row has no ToDo/accept check for it; the rule is not in AcceptBlock."}]
    else:
        blockers.append({"kind": "no-alc-class", "evidence": "MEASURED", "detail": "OF_DOH=1 supplies ALC 14 and category lookup only. Progression and guild registration are missing."})
        if qid == 66111:
            blockers.append({"kind": "class-change-by-equip", "evidence": "MEASURED", "detail": "scene 1 pays 風化蒸餾器 (item 2467) with UNLOCK_IMAGE_CLASS_ALC and the system text says the class changes by equipping it; no crafter equip/class-change path exists (WeaponClassChangeTarget covers battle classes only: INFERRED from ClassJobIds)."})
    if NEW_TAG in caps:
        blockers.append({"kind": "item-check-missing", "evidence": "MEASURED", "detail": "QuestRules.HandOver (ClientQuests.cs:548-560) only checks the NPC is a step target and removes nothing ('implementation_choice: the handed items are quest event items'); this quest hands real inventory Items (e27.itemRequirements), so a registered copy would complete empty-handed."})
        blockers.append({"kind": "crafting-not-wired", "evidence": "MEASURED", "detail": "no crafting, crafting EXP or gathering is served by the front/rules (CraftingRules.cs only in Codex's unapplied pack); the player cannot obtain the item except by gil-shop purchase where a shop sells it (alc-requirements.json)."})
        blockers.append({"kind": "handover-carrier", "evidence": "MEASURED", "detail": "hand-over is served only with OF_QUEST_ALLOW_HANDOVER=1 and the NpcTrade answer carrier is unmeasured (event_flow.py:350-374, M2)."})
    hq = [r for r in reqs if r["filter"] == "HQ"]
    if hq:
        blockers.append({"kind": "hq-required", "evidence": "MEASURED (client-lua-static filter name; HQ meaning INFERRED from the name)", "detail": "GetNumOfItems filter HQ for %s; the Codex crafting pack settles normal quality only (CompleteNormal) and every needed Recipe has CanHq true; no quality/CP model exists." % ",".join(r["slot"] for r in hq)})
    return {
        "questId": qid, "name": d["name"], "nativeId": d["nativeId"], "level": rq["classJobLevel"], "genre": d["journal"]["genre"], "groups": ["doh:ALC"],
        "requirements": {"categoryName": rq["classJobCategory"]["name"], "categoryId": rq["classJobCategory"]["id"], "startClassJobId": None,
                         "previous": [p["id"] for p in rq["previousQuests"]], "previousJoin": "all", "evidence": "client-sheet"},
        "issuer": iss, "receiver": dict(tgt, evidence="client-sheet" if qid != 65726 else "INFERRED"), "steps": steps,
        "rewards": {"gil": rw["gil"], "expFactor": rw["expFactor"], "expAmount": None, "items": [{"itemId": i["itemId"], "name": i["name"], "count": i["count"]} for i in rw["items"]],
                    "optionalItems": [{"itemId": i["itemId"], "name": i["name"], "count": i["count"]} for i in rw["optionalItems"]], "systemRewards": [], "evidence": "client-sheet"},
        "sceneDispatch": "inferred", "clientEvidenceComplete": False, "routeOrder": None, "capabilities": caps, "tier": tier, "sceneMapFile": None, "sceneSchema": 2,
        "needsTestGrant": [p["id"] for p in rq["previousQuests"]], "prerequisitesInList": False, "instances": [],
        "e27": {"lane": "doh-ALC", "enabled": False, "registered": False, "live": False,
                "note": "inert definition; nothing reads data/original-client/quests/e27-doh-ALC. The tags %s are deliberately outside FrontServedCapabilities so a loaded copy is never offered." % ", ".join(c for c in caps if c not in SERVED),
                "classJobRequired": 14 if rq["classJobCategory"]["id"] == 15 else None,
                "itemRequirements": reqs, "sceneStructure": L.scene_summary(s), "closedCapabilities": closed, "blockers": blockers,
                "labels": {"scenes": "client-lua-static (data/story/scenes); the scene-to-step mapping is structural INFERRED, no scene-map tool was run and no scene was played"}}}


CODEX_FINDINGS = [
    {"id": "crafting-sample-coverage", "label": "MEASURED", "detail": "work/codex/systems/crafting/out/recipes.json holds Recipe rows 1,2,3, all CraftType 1 (鍛造); extract.py hard-codes ids {1,2,3}. ALC (CraftType 6) has zero coverage; the Recipe rows the ALC chain needs are listed per quest in alc-requirements.json (alcRecipes)."},
    {"id": "no-classjob-craft-mapping", "label": "MEASURED", "detail": "CraftingRules.Start takes craftType as a caller argument and the patch never mentions ClassJob. The installed ClassJob sheet gives the mapping: ClassJob 8..15 (CRP BSM ARM GSM LTW WVR ALC CUL) have DohDolJobIndex 0..7 = CraftType rows 0..7, so ALC 14 -> 6 -> 鍊金."},
    {"id": "nq-only-vs-hq-quests", "label": "MEASURED", "detail": "CompleteNormal settles normal quality only; the client Lua filter is HQ for 66119, 66120, 66183, 66184, 66185, 66186 (every needed Recipe row has CanHq true). No quality/CP model exists to produce HQ."},
    {"id": "recipe-level-above-quest-level", "label": "MEASURED", "detail": "Start refuses level < Recipe level: 66117 needs 智力之藥 (recipe 1126, Lv16) and 巧力之藥 (1127, Lv17) at quest level 15; 66185 耐力之秘藥 (1179, Lv46) at quest level 45. Both 66117 items are also sold in gil shops (alc-requirements.json)."},
    {"id": "gather-tool-type-equality", "label": "INFERRED", "detail": "GatheringRules.Open requires node.Type == toolType where Type is GatheringPointBase.GatheringType (0 採掘, 1 碎石, 2 採伐, 3 割草). A class owns two types (MIN 0+1, BTN 2+3, grouped by the type names) while ClassJob.DohDolJobIndex is 0 (MIN) / 1 (BTN); one scalar toolType cannot express a class. The pack has no class-to-type table."},
    {"id": "gather-special-nodes-refused", "label": "MEASURED", "detail": "Open returns special-node-unverified for any node with a bonus row or GatheringSubCategory; materialAvailability.gatherPointsVsPlainPoints counts, per ALC-chain item, how many of its nodes stay refused."},
    {"id": "gather-sample-coverage", "label": "MEASURED", "detail": "gathering sample = points 30012, 30013 (採伐 Lv5, 148) and 32843 (採掘 Lv5, 134): none yields an ALC-chain material."},
    {"id": "no-source-items", "label": "MEASURED", "detail": "布丁的肉 (5558, 66185) has no recipe, shop, gathering row or mob-drop row locally: OPEN. 六識之血 (5494) and 惡精靈的翅膀 (5553) exist only as pack-reference mob drops without probability."}]
INTEGRATION = [
    "The default combat categories do not restrict quests to ALC. Keep them held.",
    "OF_DOH=1 supplies ALC (14) and its category only. No ALC progression track is registered.",
    "guild-join-results.json needs an ALC row for 65726 (issuer 迪特里希 1002281, territory 131) before the guild dialogue can be answered; the scene return is the decoded YesNo select (result index 7).",
    "QuestRules.HandOver verifies/consumes no inventory item; ALC hand-overs need an inventory-aware path (tag inventory-item-hand-over, closed here).",
    "Crafting/gathering EXP, class change by equipping the crafter tool (66111 text) and the recipe book unlock (UNLOCK_RECIPE_BOOK 17) have no served path."]


def build_register(root, req):
    quests = []
    for q in L.ALC_QUESTS:
        d, s = stepdoc(root, q)
        entry = {"questId": q, "name": d["name"], "level": d["requirements"]["classJobLevel"], "status": "defined-closed" if q in DEF_QUESTS else "closed-no-definition",
                 "definitionFile": f"{q}.json" if q in DEF_QUESTS else None, "reason": CLOSED.get(q)}
        quests.append(entry)
    extra = {}
    if "items" in req:
        its = req["items"]
        by_type = {}
        refused = {}
        for iid, v in its.items():
            if v["gathering"] and int(iid) > 19:
                for g in v["gathering"]:
                    by_type.setdefault(g["typeName"], set()).add(v["name"])
                refused[v["name"]] = {"gatherPoints": sum(g["pointCount"] for g in v["gathering"]), "plainPoints": sum(g["plainPointCount"] for g in v["gathering"])}
        extra = {"materialAvailability": {
                     "gatheredByTypeName": {k: sorted(x) for k, x in sorted(by_type.items())},
                     "gatherPointsVsPlainPoints": refused,
                     "noLocalSourceAtAll": sorted(v["name"] for v in its.values() if "NONE-FOUND (OPEN)" in v["sourceSummary"]),
                     "mobDropOnlyPackReference": sorted(v["name"] for v in its.values() if v["sourceSummary"] == ["mobDrop"]),
                     "labels": "MEASURED from GatheringItem/GatheringPointBase/GatheringPoint and data/original-client/items/shops.json (sellers non-empty); mob drops are pack-reference"}}
    return {"schema": "e27-doh-ALC-register/1", "lane": "doh-ALC", **extra,
            "codexPackFindings": CODEX_FINDINGS,
            "integrationNotes": INTEGRATION,
            "status": "INERT: register is empty; nothing reads this folder",
            "register": [],
            "whyEmpty": ["ALC lookup requires OF_DOH=1 and does not provide guild registration or progression",
                         "QuestRules.HandOver neither checks nor consumes inventory items; 8 of the 13 quests hand real Items (HQ-only from 66119)",
                         "crafting, gathering and crafting EXP are not wired (Codex packs are unapplied proposals)"],
            "servedCapabilities": sorted(SERVED), "servedSource": "work/original-client-run/event_flow.py SUPPORTED_CAPABILITIES = ClientQuests.cs FrontServedCapabilities",
            "closedTags": [NEW_TAG, CLASS_TAG], "quests": quests}


def main():
    a = sys.argv
    root = Path(a[a.index("--root") + 1]) if "--root" in a else L.ROOT_DEFAULT
    L.ROOT = root
    out = Path(a[a.index("--out") + 1])
    out.mkdir(parents=True, exist_ok=True)
    req = build_requirements(root, "--no-sheets" not in a)
    (out / "alc-requirements.json").write_text(json.dumps(req, ensure_ascii=False, indent=1, sort_keys=False) + "\n", encoding="utf-8", newline="\n")
    for q in DEF_QUESTS:
        (out / f"{q}.json").write_text(json.dumps(make_def(root, q), ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    (out / "register.json").write_text(json.dumps(build_register(root, req), ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("wrote", out, len(DEF_QUESTS), "definitions")


if __name__ == "__main__":
    main()
