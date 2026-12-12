"""Compare Codex's crafting and gathering rule packs (work/codex/systems/{crafting,gathering}, found via handoff/apply-order.md rows 6 and 8)
with the local Recipe / GatheringPoint / ClassJob / Item sheets and with the BSM quest item requirements. Read-only.

Each check: {id, topic, status (ok | mismatch | gap | open), detail, label}.
 ok = the pack agrees with the sheet; mismatch = the pack's behaviour or sample disagrees with a MEASURED fact for BSM;
 gap = the pack does not cover something BSM needs; open = nothing local settles it.
"""
from __future__ import annotations

import json
import re
from collections import defaultdict

import doh_bsm_common as C

PACK = C.ROOT / "work/codex/systems"


def chk(id_, topic, status, detail, label):
    return {"id": id_, "topic": topic, "status": status, "detail": detail, "label": label}


def regen_recipes(ids):
    """Same rows as work/codex/systems/crafting/extract.py (fields, order, derived 'simple')."""
    base = ["CraftType", "ItemResult", "AmountResult", "RecipeLevelTable", "RequiredQuality", "RequiredCraftsmanship", "RequiredControl", "Quest", "ItemRequired",
            "StatusRequired", "SecretRecipeBook", "IsSpecializationRequired", "IsExpert", "DifficultyFactor", "DurabilityFactor", "QualityFactor", "CanHq",
            "MaxAdjustableJobLevel"]
    keys = base + ["%s[%d]" % (k, i) for k in ("Ingredient", "AmountIngredient") for i in range(8)]
    rec = C.table("Recipe", keys, set(ids))
    lv = C.table("RecipeLevelTable", ["ClassJobLevel", "Difficulty", "Durability", "Quality", "ProgressDivider", "QualityDivider"], {r["RecipeLevelTable"] for r in rec.values()})
    types = C.table("CraftType", ["Name"], {r["CraftType"] for r in rec.values()})
    rows = []
    for id_, r in rec.items():
        mats = [{"item": r["Ingredient[%d]" % i], "quantity": r["AmountIngredient[%d]" % i]} for i in range(8) if r["AmountIngredient[%d]" % i]]
        gates = ["RequiredQuality", "RequiredCraftsmanship", "RequiredControl", "Quest", "ItemRequired", "StatusRequired", "SecretRecipeBook", "IsSpecializationRequired", "IsExpert",
                 "MaxAdjustableJobLevel"]
        rows.append({"id": id_, "craftType": r["CraftType"], "craftName": types[r["CraftType"]]["Name"], "level": lv[r["RecipeLevelTable"]]["ClassJobLevel"],
                     "result": r["ItemResult"], "quantity": r["AmountResult"], "materials": mats, "simple": not any(r[k] for k in gates),
                     "requirements": {k: r[k] for k in gates}, "levelRow": r["RecipeLevelTable"], "levelData": lv[r["RecipeLevelTable"]],
                     "factors": {k: r[k] for k in ["DifficultyFactor", "DurabilityFactor", "QualityFactor", "CanHq"]}})
    names = C.table("Item", ["Name"], {x["result"] for x in rows} | {m["item"] for x in rows for m in x["materials"]})
    for row in rows:
        row["name"] = names[row["result"]]["Name"]
        for m in row["materials"]:
            m["name"] = names[m["item"]]["Name"]
    return rows


def regen_points(ids):
    points = C.table("GatheringPoint", ["GatheringPointBase", "TerritoryType", "PlaceName", "Type", "Count", "GatheringSubCategory", "GatheringPointBonus[0]", "GatheringPointBonus[1]"], set(ids))
    bases = C.table("GatheringPointBase", ["GatheringType", "GatheringLevel"] + ["Item[%d]" % i for i in range(8)], {p["GatheringPointBase"] for p in points.values()})
    gids = {b["Item[%d]" % i] for b in bases.values() for i in range(8)} - {0}
    items = C.table("GatheringItem", ["Item", "GatheringItemLevel", "IsHidden"], gids)
    names = C.table("Item", ["Name"], {v["Item"] for v in items.values()})
    types = C.table("GatheringType", ["Name"], {v["GatheringType"] for v in bases.values()})
    rows = []
    for id_, p in points.items():
        b = bases[p["GatheringPointBase"]]
        members = []
        for slot in range(8):
            v = b["Item[%d]" % slot]
            if v:
                it = items[v]["Item"]
                members.append({"slot": slot, "gatherRow": v, "item": it, "name": names[it]["Name"], "itemLevelRow": items[v]["GatheringItemLevel"], "hidden": items[v]["IsHidden"]})
        rows.append({"id": id_, "base": p["GatheringPointBase"], "territory": p["TerritoryType"], "type": b["GatheringType"], "typeName": types[b["GatheringType"]]["Name"],
                     "level": b["GatheringLevel"], "place": p["PlaceName"], "countColumn": p["Count"], "pointType": p["Type"],
                     "bonus": [p["GatheringPointBonus[%d]" % i] for i in range(2) if p["GatheringPointBonus[%d]" % i]], "subcategory": p["GatheringSubCategory"], "members": members})
    return rows


def compare(S, quests, req):
    out = []
    cr_path = PACK / "crafting/out/recipes.json"
    ga_path = PACK / "gathering/out/points.json"
    # --- C1 crafting sample regenerated
    pack = json.loads(cr_path.read_text(encoding="utf-8"))["rows"]
    fresh = regen_recipes([r["id"] for r in pack])
    same = json.dumps(pack, sort_keys=True, ensure_ascii=False) == json.dumps(fresh, sort_keys=True, ensure_ascii=False)
    out.append(chk("crafting-sample", "crafting", "ok" if same else "mismatch",
                   "out/recipes.json rows %s regenerate byte-for-byte equal from the local sheets (recipes %s; all craftType %s)" % ("DO" if same else "DO NOT", [r["id"] for r in pack], sorted({r["craftType"] for r in pack})),
                   "MEASURED Recipe/RecipeLevelTable/CraftType/Item sheets"))
    # --- C2 ClassJob -> CraftType
    pairs = {k: (v["Abbreviation"], v["DohDolJobIndex"]) for k, v in S.cj.items() if 8 <= k <= 15}
    types = {k: v["Name"] for k, v in S.ct.items()}
    good = all(idx == k - 8 for k, (_, idx) in pairs.items()) and len(types) == 8
    out.append(chk("classjob-crafttype", "crafting", "ok" if good else "mismatch",
                   "ClassJob rows 8-15 %s: DohDolJobIndex equals CraftType row (BSM 9 -> index 1 -> CraftType 1 = %s). The pack leaves this mapping to the host (spec: 'craftType 不能當 ClassJob ID'); BSM needs ClassJob 9 -> craftType 1 in the host call"
                   % ([p[0] for p in pairs.values()], types.get(1)), "MEASURED ClassJob.DohDolJobIndex, CraftType sheet"))
    # --- C3 crystals
    items = C.table("Item", ["Name"], set(range(1, 21)))
    names = [items[i]["Name"] for i in range(2, 20)]
    ok = all(re.search("碎晶|水晶|晶簇", n) for n in names)
    out.append(chk("crystal-slot", "crafting", "ok" if ok else "mismatch",
                   "Item rows 2-19 are all crystals (%s ... %s); the rule's slot = item-2 on InvContainers.Crystals matches 18 crystal ids; Item 1 is %s (rule rejects Item<=1)" % (names[0], names[-1], items[1]["Name"]),
                   "MEASURED Item sheet; slot mapping is the pack's code (CraftingRules.TakeMaterials)"))
    # --- C4 starting weapon
    sw = S.cj[9]["ItemStartingWeapon"]
    out.append(chk("bsm-starting-weapon", "crafting", "ok", "ClassJob 9 ItemStartingWeapon = %d (none): the first hammer (風化橫頭錘 2340) is the reward of quest 65827, not a class grant" % sw,
                   "MEASURED ClassJob sheet + data/story/jobquests/BSM.json order 0 reward"))
    # --- C5 simple gate over the quest recipes
    quest_items = sorted({s["itemId"] for q in quests.values() for ir in q["e27"]["itemRequirements"] for s in ir["slots"]})
    rows = []
    for it in quest_items:
        rows += [r for r in req["items"][str(it)]["recipes"] if r["craftType"] == C.BSM_CRAFTTYPE]
    gated = [r["recipeId"] for r in rows if r["gates"]]
    out.append(chk("quest-recipes-simple", "crafting", "ok" if not gated else "mismatch",
                   "the %d BSM (CraftType 1) recipes of the %d quest items %s have no gate column set, so the pack's 'simple' rule accepts them; gated: %s. IsSecondary is true for %d of them and is not in the pack's gate list: its meaning is OPEN"
                   % (len(rows), len(quest_items), [r["recipeId"] for r in rows], gated, sum(1 for r in rows if r["isSecondary"])), "MEASURED Recipe sheet"))
    # --- C6 HQ requirement vs NQ-only settlement
    hq = {}
    for q in quests.values():
        for ir in q["e27"]["itemRequirements"]:
            for s in ir["slots"]:
                if s["hqRequired"]:
                    hq.setdefault(q["questId"], []).append(s["itemId"])
    out.append(chk("hq-required", "crafting", "mismatch",
                   "quests %s ask for HQ items (Lua FILTER_HQ / slot field 3 = true) but CraftingRules.CompleteNormal settles only NQ (inventory.Add without Hq) and TakeMaterials refuses HQ inputs; the pack's own text says quality, HQ chance and CP are unconfirmed. With the pack as is, the HQ-required quests cannot be satisfied through crafting"
                   % sorted(hq), "MEASURED client Lua (data/story/scenes/<id>.json hooks); pack code work/codex/systems/crafting/crafting.patch"))
    # --- C7 materia
    mat = [qid for qid, q in quests.items() for ir in q["e27"]["itemRequirements"] for s in ir["slots"] if any(s["materiaArgs"]) or any(f["tail"] and f["tail"][-1] for f in ir["filters"].values())]
    out.append(chk("materia-meld", "crafting", "gap",
                   "quests %s ask for a hammer with melded materia (GetNumOfItems tail ends in 1; 65838 also passes 16,2); ItemStack has Item/Quantity/Hq/Condition only, so no materia can be represented: needs a materia-slot model (INFERRED meaning of 16,2: Materia row 16 grade 2 or BaseParam 16; OPEN)" % sorted(set(mat)),
                   "MEASURED Lua args; MEASURED src/Reimagined.Runs/ClientInventory.cs:35-43"))
    # --- C8 quantity needs
    need = {qid: [(t["itemId"], t["count"]) for ir in q["e27"]["itemRequirements"] for t in ir["totals"]] for qid, q in quests.items() if q["e27"]["itemRequirements"]}
    big = {q: v for q, v in need.items() if any(c > 1 for _, c in v)}
    out.append(chk("quantities", "crafting", "ok",
                   "multi-piece requests (%s) need several settled crafts: each CraftAttempt yields AmountResult once, so 65829 = 3 crafts of recipe 11 and 65830 = 12 crafts of recipe 5 (65830 count from NpcTrade(...,RITEM0,12,false); 65829 from three GetNpcTradeItemInfo slots)" % big,
                   "MEASURED client Lua"))
    # --- C9 reward consumed as an ingredient
    out.append(chk("reward-as-ingredient", "crafting", "open",
                   "65835 rewards 白鋼鳥嘴錘 (2349) which is an ingredient of recipe 1186 (革柄白鋼鳥嘴錘 2350, the HQ item of 65836): the reward must be an NQ bag stack for TakeMaterials (bag-only, NQ-only) to use it; the reward grant path (quest reward items) and its stack quality are not shown in the pack",
                   "MEASURED Recipe 1186 + jobquests BSM.json; pack code"))
    # --- gathering
    gpack = json.loads(ga_path.read_text(encoding="utf-8"))["rows"]
    gfresh = regen_points([r["id"] for r in gpack])
    gsame = json.dumps(gpack, sort_keys=True, ensure_ascii=False) == json.dumps(gfresh, sort_keys=True, ensure_ascii=False)
    out.append(chk("gathering-sample", "gathering", "ok" if gsame else "mismatch",
                   "out/points.json rows %s regenerate equal from the local sheets (points %s; types %s)" % ("DO" if gsame else "DO NOT", [r["id"] for r in gpack], sorted({r["typeName"] for r in gpack})), "MEASURED GatheringPoint/Base/Item/Type sheets"))
    sample_items = {m["item"] for r in gpack for m in r["members"]}
    leaves = {}
    for k, v in req["items"].items():
        if v.get("availability", {}).get("gathering", {}).get("rows"):
            leaves[int(k)] = v["name"]
    miss = {k: n for k, n in leaves.items() if k not in sample_items}
    out.append(chk("gathering-coverage", "gathering", "gap",
                   "the three sample points carry none of the BSM quest-chain materials that are gatherable (%s): e.g. 銅礦 5106 = GatheringItem row 75 -> bases 153/154 (Lv5) -> %d point rows, 錫礦 5107 -> bases 155/156, 鐵礦 5111 -> base 158. The pack's rules are generic over GatheringPoint rows, but no BSM material was extracted or exercised"
                   % (sorted(miss.values()), sum(r["pointRows"] for r in req["items"]["5106"]["availability"]["gathering"]["rows"]) if "5106" in req["items"] else 0), "MEASURED sheets; pack sample"))
    cu = req["items"].get("5106", {}).get("availability", {}).get("gathering", {}).get("rows", [])
    terr1 = [r for r in cu if 1 in r["territories"]]
    out.append(chk("gathering-territory-1", "gathering", "open",
                   "copper/tin ore base rows list GatheringPoint.TerritoryType 1 beside real zones %s (INFERRED: a placeholder row; the pack requires the host to supply the real instance territory, so this is only a data caveat for any extractor that trusts the row)"
                   % sorted({t for r in cu for t in r["territories"]}), "MEASURED GatheringPoint sheet; INFERRED meaning"))
    out.append(chk("gathering-tool-class", "gathering", "open",
                   "BSM materials are gathered by MIN/BTN (GatheringType 0-3: %s); the pack takes the tool category from the host and has no class model, so the BSM quest chain does not exercise gathering rules itself; shards also appear as GatheringItem rows (e.g. 火之碎晶 row 1 in types 3)" % {k: v["Name"] for k, v in S.gt.items() if k < 4},
                   "MEASURED GatheringType sheet"))
    kinds = {"vendor": [], "gatherable": [], "drop-only": [], "craft-only": [], "no-source": []}
    for k, v in sorted(req["items"].items(), key=lambda kv: int(kv[0])):
        if v.get("crystal"):
            continue
        a = v["availability"]
        if a["vendors"]["count"]:
            kinds["vendor"].append(v["name"])
        elif a["gathering"]["rows"]:
            kinds["gatherable"].append(v["name"])
        elif a["mobDrops"]["count"] and not v["recipes"]:
            kinds["drop-only"].append(v["name"])
        elif v["recipes"]:
            kinds["craft-only"].append("%s(%s)" % (v["name"], "/".join(sorted({r["craftName"] for r in v["recipes"]}))))
        else:
            kinds["no-source"].append(v["name"])
    crys = [v["name"] for v in req["items"].values() if v.get("crystal")]
    out.append(chk("material-sources", "crafting", "open",
                   "every non-crystal item of the quest recipe trees by first local source (vendor rows in shops.json / GatheringItem rows / community mob drops / recipe only / none): %s. Crystals %s have no vendor row and come from gathering rows (and mob drops, community data); their actual supply for a crafter is OPEN. 銅礦/錫礦 from 斯密德海穆爾 (enpc 1000996, territory 128) is the quest text's own claim and shops.json agrees"
                   % ("; ".join("%s: %d (%s)" % (k, len(v), ", ".join(v)) for k, v in kinds.items() if v), crys),
                   "MEASURED sheets; shops.json = TC sheet data not client-verified; loot.json = community data"))
    return {"schema": "e27-doh-BSM-codex-compare/1", "status": "DATA ONLY; engineering comparison, nothing was run in the client or the server",
            "packs": {"order": "work/codex/systems/handoff/apply-order.md rows 6 (crafting) and 8 (gathering)", "craftingSample": "crafting/out/recipes.json", "gatheringSample": "gathering/out/points.json"},
            "counts": {s: sum(1 for c in out if c["status"] == s) for s in ("ok", "mismatch", "gap", "open")}, "checks": out}
