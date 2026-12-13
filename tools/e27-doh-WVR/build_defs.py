"""E27 lane doh-WVR: regenerate data/original-client/quests/e27-doh-WVR/* (裁衣匠 class quests Lv1-50) from read-only local sources.

Usage: python -I -B -X utf8 tools/e27-doh-WVR/build_defs.py [--repo <repo root, inputs>] [--out <output root>] [--tc <TC install root>]
Inputs (read only): data/story/quests/quests/<id>.json and data/story/scenes/<id>.json (decoded TC quest sheet and quest Lua, static),
  data/original-client/{npcs,items/shops.json,items/loot.json}, the installed TC EXD sheets (Recipe, RecipeLevelTable, CraftType, ClassJob, Item,
  GatheringItem, GatheringPointBase, GatheringPoint, GatheringType, PlaceName, ENpcResident, Quest) read through tools/job_audit/local_excel.py,
  and the Codex samples work/codex/systems/{crafting,gathering}/out. Column NAMES come from the R10 schema clue folder and are used only when the
  EXH SHA-256 equals the clue's header hash and every used field's offset/type equals the physical column (same rule as Codex extract.py).
Nothing is written outside --out. Needs the TC install; check_defs.py does not.
Labels: MEASURED (sheet row / file read), INFERRED (reasoning), OPEN (needs a live session)."""
import argparse
import collections
import hashlib
import json
import os
import re
import sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--repo", default=str(Path(__file__).resolve().parents[2]))
ap.add_argument("--out", default=None)
ap.add_argument("--tc", default=os.environ.get("E27_TC"), help="installed TC root (read only); default env E27_TC")
args = ap.parse_args()
if not args.tc:
    ap.error("--tc <TC install root> (or env E27_TC) is required")
REPO = Path(args.repo)
OUT = Path(args.out) if args.out else REPO
QDIR = OUT / "data/original-client/quests/e27-doh-WVR"
sys.path.insert(0, str(REPO / "tools/job_audit"))
from local_excel import read_sheet  # noqa: E402

TC = Path(args.tc)
EXD = TC / "素材提取/named_tables/exd"
SCHEMA = TC / "FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema"
HEADERS = {}

QUESTS = [65725, 66070, 66071, 66123, 66125, 66126, 66127, 66128, 66129, 66187, 66188, 66189, 66190]
REGISTRABLE = {65725, 66070}
FILTERS = {}


def table(name, keys, ids=None):
    layout = json.loads((SCHEMA / (name + ".json")).read_bytes())
    header = hashlib.sha256((EXD / (name + ".exh")).read_bytes()).hexdigest()
    if header != layout["header_sha256"]:
        raise ValueError("EXH differs from the R10 clue: " + name)
    fields = {f["name"]: f for f in layout["fields"] if f["name"] in keys}
    if set(keys) - fields.keys():
        raise ValueError((name, set(keys) - fields.keys()))
    sheet = read_sheet(EXD, name, row_ids=set(ids) if ids is not None else None, source_columns={f["original_index"] for f in fields.values()})
    physical = {c["sourceColumn"]: c for c in sheet.columns}
    mapping = {}
    for key, f in fields.items():
        c = physical[f["original_index"]]
        if (c["offset"], c["type"]) != (f["original_offset"], f["original_type_code"]):
            raise ValueError((name, key, "offset/type"))
        mapping[key] = c["name"]
    HEADERS[name] = header
    return {i: {k: d[v] for k, v in mapping.items()} for i, d in sheet.rows.items()}


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf8"))


def jdump(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")


# ------------------------------------------------------------------ sheets
recipe_keys = ["CraftType", "ItemResult", "AmountResult", "RecipeLevelTable", "RequiredQuality", "RequiredCraftsmanship", "RequiredControl", "Quest",
               "ItemRequired", "StatusRequired", "SecretRecipeBook", "IsSpecializationRequired", "IsExpert", "MaxAdjustableJobLevel", "CanHq"] + \
              [f"{k}[{i}]" for k in ("Ingredient", "AmountIngredient") for i in range(8)]
GATES = ["RequiredQuality", "RequiredCraftsmanship", "RequiredControl", "Quest", "ItemRequired", "StatusRequired", "SecretRecipeBook", "IsSpecializationRequired", "IsExpert", "MaxAdjustableJobLevel"]
rec = table("Recipe", recipe_keys)
rlt = table("RecipeLevelTable", ["ClassJobLevel", "Stars"])
crt = table("CraftType", ["Name"])
cj = table("ClassJob", ["Name", "Abbreviation", "NameEnglish", "UnlockQuest", "DohDolJobIndex", "StartingLevel"])
item = table("Item", ["Name", "CanBeHq", "StackSize", "IsUntradable", "MateriaSlotCount"])
gitem = table("GatheringItem", ["Item", "GatheringItemLevel", "IsHidden"])
gbase = table("GatheringPointBase", ["GatheringType", "GatheringLevel"] + [f"Item[{i}]" for i in range(8)])
gpoint = table("GatheringPoint", ["GatheringPointBase", "TerritoryType", "PlaceName", "Type", "GatheringSubCategory", "GatheringPointBonus[0]", "GatheringPointBonus[1]"])
gtype = table("GatheringType", ["Name"])
place = table("PlaceName", ["Name"])
enpc = table("ENpcResident", ["Singular", "Title"])

by_result = collections.defaultdict(list)
for rid, r in rec.items():
    if r["ItemResult"] > 0:
        by_result[r["ItemResult"]].append(rid)
base_by_gitem = collections.defaultdict(list)
for bid, b in gbase.items():
    for i in range(8):
        if b[f"Item[{i}]"]:
            base_by_gitem[b[f"Item[{i}]"]].append(bid)
gitems_by_item = collections.defaultdict(list)
for gid, g in gitem.items():
    gitems_by_item[g["Item"]].append(gid)
points_by_base = collections.defaultdict(list)
for pid, p in gpoint.items():
    points_by_base[p["GatheringPointBase"]].append(pid)

shops = jload(REPO / "data/original-client/items/shops.json")["shops"]
shop_by_id = {s["shop"]: s for s in shops}
shops_of_item = collections.defaultdict(list)
for s in shops:
    for it in s["items"]:
        shops_of_item[it["item"]].append(s["shop"])
loot = jload(REPO / "data/original-client/items/loot.json")
drops_of_item = collections.defaultdict(list)
for k in ("mobDropRelations", "mobDropUnresolved"):
    for r in loot[k]:
        drops_of_item[r["item"]].append({"bnpcName": r["bnpcName"], "name": r["bnpcNameTc"], "csvLine": r["csvLine"], "resolved": k == "mobDropRelations"})
npcs_cache = {}


def npc_file(t):
    if t not in npcs_cache:
        p = REPO / f"data/original-client/npcs/{t}.json"
        npcs_cache[t] = jload(p) if p.exists() else None
    return npcs_cache[t]


def nm(i):
    return item[i]["Name"] if i in item else None


def recipe_row(rid):
    r = rec[rid]
    mats = [{"item": r[f"Ingredient[{i}]"], "name": nm(r[f"Ingredient[{i}]"]), "qty": r[f"AmountIngredient[{i}]"]} for i in range(8) if r[f"AmountIngredient[{i}]"]]
    gates = {k: r[k] for k in GATES if r[k]}
    lv = rlt[r["RecipeLevelTable"]]
    return {"recipe": rid, "craftType": r["CraftType"], "craftName": crt[r["CraftType"]]["Name"], "level": lv["ClassJobLevel"], "stars": lv["Stars"],
            "result": r["ItemResult"], "resultName": nm(r["ItemResult"]), "amount": r["AmountResult"], "canHq": bool(r["CanHq"]), "gates": gates,
            "simpleForCodexRule": not gates, "materials": mats}


SNAP_ITEMS = {}
SNAP_RECIPES = {}
SNAP_LEAVES = {}


def note_item(i):
    if i in item and i not in SNAP_ITEMS:
        it = item[i]
        SNAP_ITEMS[i] = {"name": it["Name"], "canBeHq": bool(it["CanBeHq"]), "stack": it["StackSize"], "untradable": bool(it["IsUntradable"]), "materiaSlots": it["MateriaSlotCount"]}


def gather_sources(i):
    out = []
    for gid in gitems_by_item.get(i, []):
        for b in base_by_gitem.get(gid, []):
            bb = gbase[b]
            plain, bonus, dummy = [], 0, []
            for p in points_by_base.get(b, []):
                row = gpoint[p]
                entry = {"point": p, "territory": row["TerritoryType"], "place": place.get(row["PlaceName"], {}).get("Name")}
                if row["TerritoryType"] <= 1:
                    dummy.append(p)   # territory 0/1 rows are not world placements (advisor/Codex README: a table row is not a map placement)
                elif row["GatheringPointBonus[0]"] or row["GatheringPointBonus[1]"] or row["GatheringSubCategory"]:
                    bonus += 1
                else:
                    plain.append(entry)
            out.append({"gatheringRow": gid, "base": b, "gatheringType": bb["GatheringType"], "typeName": gtype[bb["GatheringType"]]["Name"], "gatheringLevel": bb["GatheringLevel"],
                        "hidden": bool(gitem[gid]["IsHidden"]), "plainPoints": plain, "bonusOrSubcategoryPoints": bonus, "nonWorldRowsIgnored": dummy})
    return out


def shop_sources(i):
    out = []
    for sid in shops_of_item.get(i, []):
        s = shop_by_id[sid]
        out.append({"shop": sid, "nameTc": s["nameTc"], "questGate": s["questGate"],
                    "sellers": [{"enpcBase": x["enpcBase"], "name": x["name"], "territories": sorted({t["territoryId"] for t in x.get("sceneTerritories", [])} | {t["id"] for t in x.get("territories", [])})} for x in s["sellers"]]})
    return out


def classify(i, depth=0, seen=frozenset()):
    """Resolution of one item id. Returns a compact tree node; fills the snapshot tables."""
    note_item(i)
    node = {"item": i, "name": nm(i)}
    if 2 <= i <= 19:
        node["kind"] = "crystal"
        return node
    leaf = SNAP_LEAVES.setdefault(i, {"item": i, "name": nm(i)})
    g = gather_sources(i)
    if g:
        leaf["gather"] = g
    sh = shop_sources(i)
    if sh:
        leaf["gilShop"] = sh
    dr = drops_of_item.get(i)
    if dr and not g and not sh:
        leaf["mobDropCommunity"] = dr
    node["kind"] = "item"
    if by_result.get(i) and i not in seen and depth < 8:
        recs = []
        for rid in by_result[i]:
            row = recipe_row(rid)
            SNAP_RECIPES[rid] = row
            recs.append(rid)
            for m in row["materials"]:
                classify(m["item"], depth + 1, seen | {i})
        node["recipes"] = recs
        leaf["recipes"] = recs
    return node


# ------------------------------------------------------------------ Lua facts
RITEM = re.compile(r"RITEM\d+")


def lua_trade(scene):
    """Verbatim hook/args facts of the hand-over: GetListenItems, GetNpcTradeItemInfo, GetNumOfItems, NpcTrade calls."""
    hooks = scene["hooks"]
    facts = {"getListenItems": [], "getNpcTradeItemInfo": [], "getNumOfItems": [], "npcTrade": []}
    for st in hooks.get("GetListenItems", {}).get("steps", []):
        if st["args"]:
            facts["getListenItems"].append({"args": st["args"], "condition": st.get("condition")})
    for st in hooks.get("GetNpcTradeItemInfo", {}).get("steps", []):
        if st["args"]:
            facts["getNpcTradeItemInfo"].append({"expr": st["args"][0].get("expr"), "condition": st.get("condition")})
    for hk in ("GetTodoArgs", "IsQualified"):
        for st in hooks.get(hk, {}).get("steps", []):
            for a in st["args"]:
                if isinstance(a, dict) and "GetNumOfItems" in a.get("expr", ""):
                    facts["getNumOfItems"].append({"hook": hk, "expr": a["expr"], "condition": st.get("condition")})
            cond = st.get("condition") or ""
            if hk == "IsQualified" and "GetNumOfItems" in cond:
                facts["getNumOfItems"].append({"hook": hk, "expr": re.search(r"p1:GetNumOfItems\([^)]*\)", cond).group(0), "condition": None})
    for sc in scene["scenes"]:
        for x in sc["steps"]:
            if x["method"] == "NpcTrade":
                facts["npcTrade"].append({"scene": sc["scene"], "args": x["args"], "condition": x.get("condition")})
    return facts


def parse_items(facts, defines):
    """[{ritem, item, qty, hqRequired, melded?}] from the verbatim facts. qty/hq from NpcTrade args or GetNpcTradeItemInfo; tail from GetListenItems."""
    items = []
    # 1) GetListenItems entries: define, hq flag, 11 numbers (66071 and 66125 carry only the first two)
    listen = []
    if facts["getListenItems"]:
        toks = facts["getListenItems"][0]["args"]
        cur = None
        for t in toks:
            if isinstance(t, dict) and str(t.get("define", "")).startswith("RITEM"):
                cur = {"ritem": t["define"], "vals": []}
                listen.append(cur)
            elif cur is not None:
                cur["vals"].append(t)
    # 2) quantity: NpcTrade direct triples, else GetNpcTradeItemInfo table
    qty = {}
    for call in facts["npcTrade"]:
        a = call["args"][3:]
        j = 0
        while j < len(a):
            t = a[j]
            if isinstance(t, dict) and str(t.get("define", "")).startswith("RITEM"):
                qty.setdefault(t["define"], 0)
                qty[t["define"]] += a[j + 1]
                j += 3
            else:
                j += 1
    for ent in facts["getNpcTradeItemInfo"]:
        for m in re.finditer(r"(\d+)=\{1=(RITEM\d+), 2=(\d+), 3=(true|false)", ent["expr"]):
            qty.setdefault(m.group(2), 0)
            qty[m.group(2)] += int(m.group(3))
    for e in listen:
        r = e["ritem"]
        tail = e["vals"][1:]
        items.append({"ritem": r, "item": defines[r]["value"], "name": nm(defines[r]["value"]), "qty": qty.get(r),
                      "hqRequired": bool(e["vals"][0]) if e["vals"] else None,
                      "listenTailNonzero": [k for k, v in enumerate(tail) if v not in (0, False)]})
    return items


def scene_roles(scene):
    out = []
    for sc in scene["scenes"]:
        calls = [x["method"] for x in sc["steps"]]
        roles = []
        for tag, name in (("offer", "QuestOffer"), ("accepted", "QuestAccepted"), ("reward", "QuestReward"), ("completed", "QuestCompleted"),
                          ("trade", "NpcTrade"), ("cutscene", "PlayCutScene"), ("yesno", "YesNo")):
            if name in calls:
                roles.append(tag)
        out.append({"scene": sc["scene"], "roles": roles, "talkLines": sum(1 for x in sc["steps"] if x["method"] == "Talk"),
                    "returns": [{"cond": x.get("condition"), "args": json.dumps(x["args"], ensure_ascii=False)} for x in sc["steps"] if x["kind"] == "return"]})
    return out


def npc_presence(story, scene):
    rows = {}
    for a in story["scriptActors"]:
        cands = a.get("placementCandidates") or []
        terr = sorted({c["territoryId"] for c in cands})
        entry = {"enpcBase": a["id"], "name": a["name"], "territories": terr, "levelRows": [c["levelId"] for c in cands]}
        found = []
        for t in terr:
            f = npc_file(t)
            hit = None
            if f:
                for n in f["npcs"]:
                    if n["enpcBaseId"] == a["id"]:
                        hit = {"territory": t, "spawnPolicy": n["spawn"]["policy"], "questIds": n["spawn"]["questIds"], "instanceId": n["instanceId"]}
                        break
            found.append(hit or {"territory": t, "inNpcFile": False})
        entry["npcFile"] = found
        rows[a["id"]] = entry
    return rows


# ------------------------------------------------------------------ per quest
quest_sheet = table("Quest", ["Name", "Id", "GilReward", "ExpFactor", "IssuerStart", "IssuerLocation", "TargetEnd", "PreviousQuest[0]", "PreviousQuestJoin",
                              "ClassJobLevel[0]", "ClassJobRequired", "ClassJobCategory0", "ClassJobUnlock", "CanCancel", "Expansion", "JournalGenre"], set(QUESTS))
SNAP_QUESTS = {}
LUA = {}
PRESENCE = {}
records = {}
for q in QUESTS:
    story = jload(REPO / f"data/story/quests/quests/{q}.json")
    scene = jload(REPO / f"data/story/scenes/{q}.json")
    sh = quest_sheet[q]
    assert sh["Name"] == story["name"] and sh["Id"] == story["nativeId"], q
    SNAP_QUESTS[q] = {k: sh[k] for k in sh}
    facts = lua_trade(scene)
    LUA[q] = facts
    PRESENCE[q] = npc_presence(story, scene)
    req = story["requirements"]
    items = parse_items(facts, scene["defines"]) if facts["getListenItems"] else []
    qparams = {p["instruction"]: p["value"] for p in story["questParams"]}
    for it_ in items:
        classify(it_["item"])
    rec_q = {"questId": q, "name": story["name"], "nativeId": story["nativeId"], "level": req["classJobLevel"], "genre": story["journal"]["genre"], "groups": ["doh:WVR"],
             "status": "registrable" if q in REGISTRABLE else "held", "registrable": q in REGISTRABLE,
             "requirements": {"categoryName": req["classJobCategory"]["name"], "categoryId": req["classJobCategory"]["id"], "classJobRequired": req["classJobRequired"],
                              "startClassJobId": None, "previous": [p["id"] for p in req["previousQuests"]], "previousJoin": "all", "evidence": "client-sheet (Quest row, read this session)"},
             "issuer": {"enpcBaseId": story["issuer"]["id"], "name": story["issuer"]["name"], "territoryId": story["issuer"]["placement"]["territoryId"],
                        "levelRow": story["issuer"]["placement"]["levelId"], "position": story["issuer"]["placement"]["position"], "evidence": "client-sheet"},
             "receiver": {"enpcBaseId": story["target"]["id"], "name": story["target"]["name"], "territoryId": story["target"]["placement"]["territoryId"] if story["target"].get("placement") else story["issuer"]["placement"]["territoryId"],
                          "levelRow": story["target"]["placement"]["levelId"] if story["target"].get("placement") else story["issuer"]["placement"]["levelId"],
                          "position": story["target"]["placement"]["position"] if story["target"].get("placement") else story["issuer"]["placement"]["position"], "evidence": "client-sheet"},
             "rewards": {"gil": story["rewards"]["gil"], "expFactor": story["rewards"]["expFactor"], "expAmount": None, "items": [{"itemId": x["itemId"], "name": x["name"], "count": x["count"]} for x in story["rewards"]["items"]],
                         "optionalItems": story["rewards"]["optionalItems"], "systemRewards": [], "unlocks": story["rewards"]["unlocks"], "evidence": "client-sheet"},
             "todos": [{"index": t["index"], "completesSeq": t["completesSeq"], "text": t["text"], "qty": t["qty"], "targets": [{"id": x["id"], "name": x["name"]} for x in t["targets"]],
                        "levelRows": [{"levelId": l["levelId"], "territoryId": l["territoryId"], "position": l["position"]} for l in t["levelDetails"]]} for t in story["objectives"]["todos"]],
             "cutscenes": story["cutscenes"],
             "luaFacts": {"questParams": qparams, "trade": facts, "scenes": scene_roles(scene)},
             "npcPresence": PRESENCE[q]}
    if items:
        rec_q["itemRequirements"] = {"items": items, "evidence": "client-lua-static: GetListenItems / NpcTrade / GetNpcTradeItemInfo (verbatim in luaFacts.trade); quantities are NOT the sheet ToDoQty (1 or 0)",
                                     "hqFlagMeaning": "INFERRED: GetListenItems value 2 and GetNpcTradeItemInfo field 3 is true exactly for 66128 and later, where GetNumOfItems uses NUM_OF_ITEMS_FILTER_HQ (MEASURED correlation, meaning INFERRED)"}
        rec_q["itemRequirements"]["craftTrees"] = {str(x["item"]): classify(x["item"]) for x in items}
    records[q] = rec_q

# ------------------------------------------------------------------ per-quest facts that need hand reading (MEASURED text / Lua, recorded verbatim above where possible)
FILTER_RE = re.compile(r"NUM_OF_ITEMS_FILTER_\w+")
for q, r in records.items():
    fl = sorted({m.group(0) for e in LUA[q]["getNumOfItems"] for m in FILTER_RE.finditer(e["expr"])})
    if "itemRequirements" in r:
        r["itemRequirements"]["numOfItemsFilters"] = fl
        r["itemRequirements"]["meldedItemRequired"] = None

# 66127: the ToDo text names a materia-melded item and both Lua calls carry a trailing 1 that every other quest has as 0
if 66127 in records:
    r = records[66127]
    tail = r["itemRequirements"]["items"][0]["listenTailNonzero"]
    r["itemRequirements"]["meldedItemRequired"] = {"value": bool(tail), "evidence": "MEASURED todo text '將鑲有魔晶石的〔…〕交給雷多倫特・羅斯' + GetListenItems/GetNumOfItems 13th value 1; what the 13th value means is INFERRED (at least one materia)"}

# ------------------------------------------------------------------ item resolution totals and Codex pack check
tree_recipe_ids = sorted(SNAP_RECIPES)
by_class = collections.Counter(SNAP_RECIPES[i]["craftName"] for i in tree_recipe_ids)
wvr = {i: r for i, r in rec.items() if r["CraftType"] == 5 and r["ItemResult"] > 0}
lvl = lambda r: rlt[r["RecipeLevelTable"]]["ClassJobLevel"]
w50 = [i for i, r in wvr.items() if lvl(r) <= 50]
g50 = collections.Counter(k for i in w50 for k in GATES if wvr[i][k])
codex_c = jload(REPO / "work/codex/systems/crafting/out/recipes.json")
codex_g = jload(REPO / "work/codex/systems/gathering/out/points.json")
c_mis = []
for row in codex_c["rows"]:
    r = rec[row["id"]]
    mats = [{"item": r[f"Ingredient[{i}]"], "quantity": r[f"AmountIngredient[{i}]"]} for i in range(8) if r[f"AmountIngredient[{i}]"]]
    mine = {"craftType": r["CraftType"], "level": rlt[r["RecipeLevelTable"]]["ClassJobLevel"], "result": r["ItemResult"], "quantity": r["AmountResult"], "materials": mats}
    theirs = {"craftType": row["craftType"], "level": row["level"], "result": row["result"], "quantity": row["quantity"], "materials": [{"item": m["item"], "quantity": m["quantity"]} for m in row["materials"]]}
    if mine != theirs:
        c_mis.append(row["id"])
g_mis = []
for row in codex_g["rows"]:
    p = gpoint[row["id"]]
    b = gbase[p["GatheringPointBase"]]
    if (row["base"], row["territory"], row["type"], row["level"]) != (p["GatheringPointBase"], p["TerritoryType"], b["GatheringType"], b["GatheringLevel"]):
        g_mis.append(row["id"])
    for m in row["members"]:
        gid = b[f"Item[{m['slot']}]"]
        if gid != m["gatherRow"] or gitem[gid]["Item"] != m["item"]:
            g_mis.append((row["id"], m["slot"]))
leaf_bases = collections.defaultdict(lambda: {"plain": 0, "bonus": 0})
for i, lf in SNAP_LEAVES.items():
    for g in lf.get("gather", []):
        leaf_bases[i]["plain"] += len(g["plainPoints"])
        leaf_bases[i]["bonus"] += g["bonusOrSubcategoryPoints"]
hq_quests = sorted(q for q, r in records.items() if "itemRequirements" in r and any(x["hqRequired"] for x in r["itemRequirements"]["items"]))
level_gap = []
for q, r in records.items():
    if "itemRequirements" not in r:
        continue
    for rid in {rr for t in r["itemRequirements"]["craftTrees"].values() for rr in t.get("recipes", [])}:
        row = SNAP_RECIPES[rid]
        if row["craftType"] == 5 and row["level"] > r["level"]:
            level_gap.append({"quest": q, "questLevel": r["level"], "recipe": rid, "recipeLevel": row["level"], "item": row["resultName"]})
classjob = {i: {"abbr": cj[i]["Abbreviation"], "name": cj[i]["Name"], "dohDolJobIndex": cj[i]["DohDolJobIndex"], "unlockQuest": cj[i]["UnlockQuest"]} for i in range(8, 19)}
codex_check = {
    "craftingSample": {"rows": [r["id"] for r in codex_c["rows"]], "craftTypesInSample": sorted({r["craftType"] for r in codex_c["rows"]}), "mismatchVsSheet": c_mis,
                       "label": "MEASURED: 3 sample rows re-read from the installed sheets with an independent loader; identical"},
    "gatheringSample": {"points": [r["id"] for r in codex_g["rows"]], "gatheringTypesInSample": sorted({r["type"] for r in codex_g["rows"]}), "mismatchVsSheet": g_mis,
                        "label": "MEASURED: 3 sample points re-read; identical"},
    "wvrRecipeStats": {"craftType5RecipesWithResult": len(wvr), "levelLe50": len(w50), "simpleForCodexRuleLe50": sum(1 for i in w50 if not any(wvr[i][k] for k in GATES)),
                       "gateCountsLe50": dict(g50), "canHqLe50": sum(1 for i in w50 if wvr[i]["CanHq"])},
    "questTreeRecipes": {"count": len(tree_recipe_ids), "byCraftName": dict(by_class), "allSimple": all(SNAP_RECIPES[i]["simpleForCodexRule"] for i in tree_recipe_ids),
                         "inCodexSample": [i for i in tree_recipe_ids if i in {r["id"] for r in codex_c["rows"]}]},
    "hqRequiredQuests": hq_quests,
    "recipeLevelAboveQuestLevel": level_gap,
    "classJobRows": classjob,
    "gatheringTypeNames": {i: gtype[i]["Name"] for i in gtype},
    "leafGatherPointCounts": {str(i): v for i, v in leaf_bases.items()},
}

# ------------------------------------------------------------------ input plan per item (what a player could do with local data)
def routes(i):
    """Routes to obtain item i from the snapshot tables: crystal / gil-shop / gather / craft:<name> L<level> / drop-community."""
    if 2 <= i <= 19:
        return ["crystal"]
    lf = SNAP_LEAVES.get(i, {})
    out = []
    if lf.get("gilShop"):
        out.append("gil-shop")
    if any(g["plainPoints"] for g in lf.get("gather", [])):
        out.append("gather")
    elif lf.get("gather"):
        out.append("gather-bonus-or-nonworld-points-only")
    for rid in lf.get("recipes", []):
        out.append(f"craft:{SNAP_RECIPES[rid]['craftName']}:L{SNAP_RECIPES[rid]['level']}")
    if lf.get("mobDropCommunity"):
        out.append("mob-drop-community")
    return out


def plan(i, seen=()):
    """Leaves of the crafting tree of item i that are NOT crystals: {item: routes}."""
    out = {}
    lf = SNAP_LEAVES.get(i, {})
    if 2 <= i <= 19:
        return out
    out[i] = routes(i)
    for rid in lf.get("recipes", []):
        if rid in seen:
            continue
        for m in SNAP_RECIPES[rid]["materials"]:
            if m["item"] not in out:
                out.update(plan(m["item"], seen + (rid,)))
    return out


def blockers_for(q, r):
    out = []
    ir = r.get("itemRequirements")
    if ir:
        total = sum(x["qty"] or 0 for x in ir["items"])
        out.append({"id": "hand-over-inventory-item",
                    "need": [{"item": x["item"], "name": x["name"], "qty": x["qty"], "hqRequired": x["hqRequired"]} for x in ir["items"]],
                    "detail": f"{total} item(s) of the Item sheet (not EventItems) are handed over from the bag. QuestRules.HandOver (src/Reimagined.Runs/ClientQuests.cs:548-560) is written for quest event items, "
                              "checks only step type and NPC, and removes nothing; tagging this quest 'hand-over' would let it finish without any item. No bag check, no HQ/quantity/materia check exists.",
                    "label": "MEASURED (Lua args in luaFacts.trade; ClientQuests.cs read this session)"})
        out.append({"id": "craft-or-buy-path-not-wired",
                    "detail": "Producing the items needs a synthesis path (CraftingRules is only an unmerged Codex proposal, its sample has 3 CraftType-1 recipes) or GilShop buying in the front; neither is registered. "
                              "Shops: items.shops.json rows exist as data only.",
                    "label": "MEASURED (work/codex/systems/crafting/out/recipes.json rows 1-3; work/e26/plan/systems-wiring.md:58-60)"})
        pl = {}
        for x in ir["items"]:
            pl.update(plan(x["item"]))
        no_route = {i: v for i, v in pl.items() if not v}
        other_class = {i: v for i, v in pl.items() if v and all(s.startswith("craft:") and not s.startswith("craft:裁縫") for s in v)}
        drop_only = {i: v for i, v in pl.items() if v == ["mob-drop-community"]}
        if other_class or drop_only or no_route:
            out.append({"id": "input-sources",
                        "otherCraftClassOnly": {str(i): {"name": nm(i), "routes": v} for i, v in other_class.items()},
                        "mobDropOnly": {str(i): {"name": nm(i), "bnpcNames": sorted({d['name'] for d in SNAP_LEAVES[i]['mobDropCommunity'] if d['name']})} for i, v in drop_only.items()},
                        "noLocalRoute": {str(i): nm(i) for i in no_route},
                        "label": "MEASURED for the sheet rows (Recipe, GilShop rows of shops.json, GatheringItem chain); mob drops are community MobDrop edges (Global data, no probability, not TC-verified) = INFERRED/OPEN"})
    if q in hq_quests:
        out.append({"id": "hq-output", "detail": "GetListenItems value 2 true and GetNumOfItems filter NUM_OF_ITEMS_FILTER_HQ: only HQ items count. CraftingRules.CompleteNormal grants normal quality only and TakeMaterials refuses HQ stacks.",
                    "label": "MEASURED (Lua) / MEASURED (crafting.patch CompleteNormal, TakeMaterials)"})
    if q == 66127:
        out.append({"id": "melded-item", "detail": "ToDo text: 將鑲有魔晶石的〔…〕交給雷多倫特・羅斯; Lua 13th value 1 (INFERRED: at least one materia). No materia/meld model is a hand-over check.", "label": "MEASURED text, INFERRED meaning"})
    if q != 65725 and q != 66070:
        out.append({"id": "class-wvr-unmodelled",
                    "detail": "OF_DOH=1 enables WVR 13 and its category filter in tests. The job grant and real inventory hand-over remain OPEN.",
                    "label": "MEASURED"})
    if r.get("cutscenes"):
        out.append({"id": "cutscene", "detail": f"cutscene {[c['cutsceneId'] for c in r['cutscenes']]} ({[c['path'] for c in r['cutscenes']]}); cutscene capability is served but the scene order of this quest is unmapped", "label": "MEASURED"})
    out.append({"id": "scene-map-not-built", "detail": "no data/original-client/quests/scenes/<id>.json and no playPlan: the work/lane-scenes mapper reads work/quest-data/cache/records.json which holds only 521 combat-class/MSQ records; luaFacts.scenes lists the Lua scenes and their roles (facts, not a play plan)", "label": "MEASURED"})
    return out


for q, r in records.items():
    if q in REGISTRABLE:
        continue
    r["blockers"] = blockers_for(q, r)
    r["capabilitiesNeeded"] = ["hand-over-inventory-item"] if "itemRequirements" in r else []

# ------------------------------------------------------------------ registrable records (playable.json shape; integrator merges register.json)
def enpc_ref(story_actor, evidence="client-sheet"):
    p = story_actor["placement"]
    return {"enpcBaseId": story_actor["id"], "name": story_actor["name"], "territoryId": p["territoryId"], "levelRow": p["levelId"], "position": p["position"], "evidence": evidence}


def scene_entry(sc_roles, offer=False, accepted=False, reward=False, completed=False):
    return {"scene": sc_roles["scene"], "offer": offer, "accepted": accepted, "reward": reward, "completed": completed}


def returns_of(scene_doc, n):
    return [x for x in scene_roles(scene_doc) if x["scene"] == n][0]["returns"]


def scene_doc(q, story, scene, interactions, order_dp):
    return {"schema": "original-client-quest-scenes/1", "questId": q, "nativeId": story["nativeId"], "name": story["name"], "level": story["requirements"]["classJobLevel"],
            "method": "tools/e27-doh-WVR/build_defs.py: structure mapping read directly from data/story/scenes/<id>.json (QuestOffer / QuestAccepted / QuestReward calls); NOT work/lane-scenes/scene_mapper.py",
            "evidence": {"slots": "client-sheet", "scenes": "client-lua-static", "alignment": "INFERRED" if order_dp else "structure (forced by a unique client call)",
                         "validationKeys": "none run: the lane-scenes answer keys (Sapphire 3.3 / previous build) do not cover crafter quests"},
            "sequences": sorted({i["sequence"] for i in interactions}), "interactions": interactions, "noScene": [], "unusedScenes": [],
            "readiness": {"stepsWithoutMapping": [], "stepsWithOrderDpOnly": [i["sequence"] for i in interactions if i["confidence"] == "order-dp"],
                          "mappedForPlay": not order_dp, "mappedButUnconfirmed": order_dp},
            "alignCost": 0.0, "previousBuildDisagreements": [], "override": None, "sapphireReferenceChain": {}, "questBattleIds": [], "eventItemVars": []}


def scene_obj(roles, scene_no, role, **flags):
    sc = [x for x in roles if x["scene"] == scene_no][0]
    return {"scene": scene_no, "role": role, "returns": sc["returns"], "isCutscene": False, "cutscenes": [], "fadeOutWithoutFadeIn": False, "hasFade": False,
            "handsOverItems": False, "startsQuestBattle": None, "speakers": flags.pop("speakers"), "talkLines": sc["talkLines"], "offer": flags.get("offer", False),
            "accepted": flags.get("accepted", False), "reward": flags.get("reward", False), "completed": flags.get("completed", False), "empty": False}


SCENES = {}
REGISTER = []
story65725 = jload(REPO / "data/story/quests/quests/65725.json")
scene65725 = jload(REPO / "data/story/scenes/65725.json")
story66070 = jload(REPO / "data/story/quests/quests/66070.json")
scene66070 = jload(REPO / "data/story/scenes/66070.json")
iss = enpc_ref(story65725["issuer"])
roles25 = scene_roles(scene65725)
inter25 = [{"sequence": 0, "actor": {"id": iss["enpcBaseId"], "define": None, "name": iss["name"], "listenerKind": "offer", "listenerRow": None, "condition": None}, "trigger": "talk-issuer",
            "stepType": "guild-join-dialogue", "headScene": 0, "scenes": [scene_obj(roles25, 0, "talk", speakers=["MARONNE", "Q1"])], "confidence": "order-dp", "basis": [], "alignCost": 0.0,
            "completesStep": True, "nextSequenceOnComplete": None, "playPlan": [{"scene": 0, "playAfter": None, "when": None}], "hasCutscene": False, "needsFadeOrZoneMove": False,
            "handsOverItems": False, "tradeItems": [], "startsQuestBattle": None, "label": "client-sheet (slot) + client-lua-static (scene); one scene, single step"}]
SCENES[65725] = scene_doc(65725, story65725, scene65725, inter25, True)
q25 = {"questId": 65725, "name": story65725["name"], "nativeId": story65725["nativeId"], "level": 1, "genre": "", "groups": ["doh:WVR"],
       "requirements": {"categoryName": "所有職業", "categoryId": 1, "previous": [], "previousJoin": "all", "evidence": "client-sheet", "classJobUnlock": 0, "startClassJobId": None,
                        "classJobUnlockNote": "client-sheet Quest.ClassJobUnlock = 0 for 65725 (ROG 65637 has 29): the rules unlock no class here; the WVR class itself is CLASSJOB param 13 of 66070"},
       "issuer": iss, "receiver": dict(iss, evidence="INFERRED"),
       "steps": [{"seq": 0, "type": "guild-join-dialogue", "targetEnpc": [iss], "todos": [], "kills": [],
                  "scenes": [{"scene": 0, "offer": False, "accepted": False, "reward": False, "completed": False}],
                  "interactions": [{"actorId": iss["enpcBaseId"], "actorName": iss["name"], "trigger": "talk-issuer", "headScene": 0, "confidence": "order-dp", "playPlan": [{"scene": 0, "playAfter": None, "when": None}],
                                    "hasCutscene": False, "handsOverItems": False, "tradeItems": [], "startsQuestBattle": None, "completesStep": True}],
                  "targetEobj": [], "areaRows": [], "journalText": None}],
       "rewards": {"gil": 0, "expFactor": 0, "expAmount": None, "items": [], "optionalItems": [], "systemRewards": [], "evidence": "client-sheet"},
       "sceneDispatch": "incomplete", "clientEvidenceComplete": False, "routeOrder": None, "questBattles": [], "instances": [], "capabilities": ["guild-join"], "tier": "A",
       "sceneMapFile": "scenes/65725.json", "sceneSchema": 2, "gates": ["steps [0] are mapped by order alone (order-dp): measure in the client first"]}
iss2, tgt2 = enpc_ref(story66070["issuer"]), enpc_ref(story66070["target"])
roles70 = scene_roles(scene66070)
inter70 = [
    {"sequence": 0, "actor": {"id": iss2["enpcBaseId"], "define": "ACTOR0", "name": iss2["name"], "listenerKind": "offer", "listenerRow": None, "condition": None}, "trigger": "talk-issuer", "stepType": "accept",
     "headScene": 0, "scenes": [scene_obj(roles70, 0, "offer", speakers=["MARONNE"], offer=True, accepted=True)], "confidence": "structure", "basis": ["structure:offer", "join:speaker-name"], "alignCost": 0.0,
     "completesStep": True, "nextSequenceOnComplete": 255, "playPlan": [{"scene": 0, "playAfter": None, "when": None}], "hasCutscene": False, "needsFadeOrZoneMove": False, "handsOverItems": False,
     "tradeItems": [], "startsQuestBattle": None, "label": "client-sheet (slot) + client-lua-static (scene)"},
    {"sequence": 255, "actor": {"id": tgt2["enpcBaseId"], "define": "ACTOR1", "name": tgt2["name"], "listenerKind": "npc", "listenerRow": None, "condition": None}, "trigger": "talk", "stepType": "report",
     "headScene": 1, "scenes": [scene_obj(roles70, 1, "reward", speakers=["REDOLENTROSE", "SYSTEM"], reward=True, completed=True)], "confidence": "structure", "basis": ["structure:reward", "join:speaker-name"], "alignCost": 0.0,
     "completesStep": True, "nextSequenceOnComplete": None, "playPlan": [{"scene": 1, "playAfter": None, "when": None}], "hasCutscene": False, "needsFadeOrZoneMove": False, "handsOverItems": False,
     "tradeItems": [], "startsQuestBattle": None, "label": "client-sheet (slot) + client-lua-static (scene)"}]
SCENES[66070] = scene_doc(66070, story66070, scene66070, inter70, False)
td = story66070["objectives"]["todos"][0]
q70 = {"questId": 66070, "name": story66070["name"], "nativeId": story66070["nativeId"], "level": 1, "genre": "裁縫師任務", "groups": ["doh:WVR"],
       "requirements": {"categoryName": "所有職業", "categoryId": 1, "startClassJobId": None, "previous": [65725], "previousJoin": "all", "evidence": "client-sheet"},
       "issuer": iss2, "receiver": tgt2,
       "steps": [{"seq": 0, "type": "accept", "targetEnpc": [iss2], "todos": [], "kills": [], "scenes": [{"scene": 0, "offer": True, "accepted": True, "reward": False, "completed": False}],
                  "interactions": [{"actorId": iss2["enpcBaseId"], "actorName": iss2["name"], "trigger": "talk-issuer", "headScene": 0, "confidence": "structure", "playPlan": [{"scene": 0, "playAfter": None, "when": None}],
                                    "hasCutscene": False, "handsOverItems": False, "tradeItems": [], "startsQuestBattle": None, "completesStep": True}],
                  "targetEobj": [], "areaRows": [], "journalText": story66070["text"]["journal"][0]["text"]},
                 {"seq": 255, "type": "report", "targetEnpc": [tgt2], "todos": [{"index": 0, "text": td["text"], "qty": td["qty"], "counter": "UI8AL", "counterMax": 0}], "kills": [],
                  "scenes": [{"scene": 1, "offer": False, "accepted": False, "reward": True, "completed": True}],
                  "interactions": [{"actorId": tgt2["enpcBaseId"], "actorName": tgt2["name"], "trigger": "talk", "headScene": 1, "confidence": "structure", "playPlan": [{"scene": 1, "playAfter": None, "when": None}],
                                    "hasCutscene": False, "handsOverItems": False, "tradeItems": [], "startsQuestBattle": None, "completesStep": True}],
                  "targetEobj": [], "areaRows": [], "journalText": story66070["text"]["journal"][1]["text"]}],
       "rewards": {"gil": story66070["rewards"]["gil"], "expFactor": story66070["rewards"]["expFactor"], "expAmount": None,
                   "items": [{"itemId": x["itemId"], "name": x["name"], "count": x["count"]} for x in story66070["rewards"]["items"]], "optionalItems": [], "systemRewards": [], "evidence": "client-sheet"},
       "sceneDispatch": "structure", "clientEvidenceComplete": False, "routeOrder": None, "questBattles": [], "instances": [], "capabilities": [], "tier": "A",
       "sceneMapFile": "scenes/66070.json", "sceneSchema": 2, "gates": ["no client evidence: the reward scene (YesNo then QuestReward) and the class / recipe-book unlocks of CLASSJOB 13 and UNLOCK_RECIPE_BOOK 17 are unmeasured"]}
for qq, pq, st, sc in ((65725, q25, story65725, scene65725), (66070, q70, story66070, scene66070)):
    rec_q = records[qq]
    pq["e27"] = {"status": "registrable", "capabilitiesNeeded": pq["capabilities"], "servedBy": "event_flow.SUPPORTED_CAPABILITIES / ClientQuests.FrontServedCapabilities",
                 "luaFacts": rec_q["luaFacts"], "npcPresence": rec_q["npcPresence"],
                 "open": ["no client evidence for this quest (docs/original-client-quests coverage: liveVerified null)",
                          "OPEN 65725: Quest.ClassJobUnlock 0 and job-quests.json guildJoinQuest null: the rules unlock no class; nothing but the Completed flag changes",
                          "OPEN 66070: its reward scene carries CLASSJOB 13 / UNLOCK_IMAGE_CLASS_WVR 49 / UNLOCK_RECIPE_BOOK 17 / GEARSET_UNLOCK 1905; WVR 13 is test-only under OF_DOH=1. The listed rewards include gil 115, exp factor 100 and item 風化縫針 x1; what the client does on the class-change YesNo answer is unmeasured"]}
    records[qq] = pq
    REGISTER.append(qq)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_defs import served_from_repo
cap_sets, notes = served_from_repo(REPO)
if notes or not cap_sets.get("event_flow.py") or cap_sets.get("ClientQuests.cs") != cap_sets["event_flow.py"]:
    raise ValueError("served capability literals absent or inconsistent")

register = {"schema": "e27-doh-WVR-register/1", "lane": "doh-WVR", "status": "INERT until an integrator merges `register` (these are playable.json-shaped entries) and copies scenes/<id>.json into data/original-client/quests/scenes/. "
            "This folder does not register playable quests.",
            "servedCapabilities": sorted(cap_sets["event_flow.py"]),
            "register": [records[q] for q in REGISTER],
            "registerSceneFiles": {str(q): f"scenes/{q}.json" for q in REGISTER},
            "mergeNotes": ["needsTestGrant / prerequisitesInList / order are recomputed by work/e24/quest-tools/merge_install.py; they are deliberately absent here",
                           "66070 lists 65725 as previous; 65725 has no previous"],
            "held": [{"questId": q, "name": r["name"], "level": r["level"], "capabilitiesNeeded": r["capabilitiesNeeded"], "blockers": [b["id"] for b in r["blockers"]]} for q, r in records.items() if q not in REGISTER]}

# ------------------------------------------------------------------ outputs
for q, r in records.items():
    jdump(QDIR / f"{q}.json", r)
for q, d in SCENES.items():
    jdump(QDIR / "scenes" / f"{q}.json", d)
jdump(QDIR / "register.json", register)
snapshot = {"schema": "e27-doh-WVR-snapshot/1", "headers": HEADERS, "quests": SNAP_QUESTS, "items": SNAP_ITEMS, "recipes": SNAP_RECIPES, "leaves": SNAP_LEAVES,
            "crystals": {i: nm(i) for i in range(2, 20)}, "codexCheck": codex_check, "lua": {str(k): v for k, v in LUA.items()},
            "enpcResident": {str(a): enpc[a]["Singular"] for r in PRESENCE.values() for a in r if a in enpc}}
jdump(QDIR / "sheet-snapshot.json", snapshot)
print("records", len(records), "recipes", len(SNAP_RECIPES), "items", len(SNAP_ITEMS), "leaves", len(SNAP_LEAVES))
