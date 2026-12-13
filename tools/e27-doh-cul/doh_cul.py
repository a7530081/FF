"""e27 lane doh-CUL: Culinarian (烹調師) class quests Lv1-50, item requirements and a check of the Codex crafting/gathering packs.

Read-only against the project data and the installed TC sheets; writes only under --out. Run with: python -I -B -X utf8 doh_cul.py build|check|codex [...]
Evidence labels: MEASURED (a sheet row / project dataset row / Lua static decode read by this tool), INFERRED, OPEN.
Nothing here was run in the client or against a server.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import json
import re
import sys
from pathlib import Path

SCHEMA_ID = "e27-doh-cul-definition/1"
LANE = "doh-CUL"
SCOPE = [65727, 65807, 65790, 65791, 65793, 65794, 65795, 65796, 65802, 65803, 65804, 65805, 65806]
OUT_OF_SCOPE = {67579: "來自領班的委託 Lv50 is 蒼天伊修加爾德 (Expansion 1) and needs 65964; ARR class quests end at 65806"}
SERVED = ["cutscene", "event-abort-cleanup", "guild-join", "hand-over", "quest-battle", "quest-var-sync", "scene-zone-move"]
CUL_CLASSJOB = 15
CUL_CRAFTTYPE = 7
TC = Path(os.environ.get("E27_TC") or Path(__file__).resolve().parents[3] / "FINAL FANTASY XIV TC")
DEFAULT_EXD = Path(os.environ.get("E27_EXD") or TC / "素材提取/named_tables/exd")
DEFAULT_SCHEMA = Path(os.environ.get("E27_SCHEMA") or TC / "FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema")


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


# ---------------------------------------------------------------------------------------------------- sheets
class Sheets:
    """Reads TC sheets through tools/job_audit/local_excel.read_sheet; column names come from the R10 schema JSON and are accepted only when the
    EXH sha256 and every column's physical offset/type agree with it (the same guard as work/codex/systems/*/extract.py)."""

    def __init__(self, root: Path, exd: Path, schema: Path):
        sys.path.insert(0, str(root / "tools" / "job_audit"))
        from local_excel import read_sheet  # noqa: PLC0415
        self._read, self.root, self.exd, self.schema = read_sheet, root, exd, schema
        self.cache: dict = {}
        self.headers: dict = {}

    def table(self, name: str, keys: list[str], ids=None) -> dict:
        key = (name, tuple(keys), None if ids is None else tuple(sorted(ids)))
        if key in self.cache:
            return self.cache[key]
        layout = json.loads((self.schema / (name + ".json")).read_bytes())
        header = hashlib.sha256((self.exd / (name + ".exh")).read_bytes()).hexdigest()
        if header != layout["header_sha256"]:
            raise ValueError("EXH differs from schema: " + name)
        fields = {f["name"]: f for f in layout["fields"] if f["name"] in keys}
        if fields.keys() != set(keys):
            raise ValueError((name, set(keys) - fields.keys()))
        sheet = self._read(self.exd, name, row_ids=None if ids is None else set(ids),
                           source_columns={f["original_index"] for f in fields.values()})
        physical = {c["sourceColumn"]: c for c in sheet.columns}
        mapping = {}
        for k, f in fields.items():
            c = physical[f["original_index"]]
            if (c["offset"], c["type"]) != (f["original_offset"], f["original_type_code"]):
                raise ValueError(("column layout", name, k))
            mapping[k] = c["name"]
        self.headers[name] = header
        rows = {i: {k: d[v] for k, v in mapping.items()} for i, d in sheet.rows.items()}
        self.cache[key] = rows
        return rows

    def quest(self, ids) -> dict:
        """Quest sheet through work/quest-data/common.py (story schema yml); only the requested rows are returned."""
        sys.path.insert(0, str(self.root / "work" / "quest-data"))
        sys.path.insert(0, str(self.root / "tools" / "story"))
        import common as C  # noqa: PLC0415
        if "Quest" not in self.cache:
            self.cache["Quest"] = C.S.read(self.exd, "Quest", C.SCHEMAS["Quest"])
        return {i: self.cache["Quest"][i] for i in ids}


RECIPE_KEYS = (["CraftType", "ItemResult", "AmountResult", "RecipeLevelTable", "Quest", "ItemRequired", "StatusRequired", "SecretRecipeBook",
                "RequiredCraftsmanship", "RequiredControl", "RequiredQuality", "CanHq", "IsSpecializationRequired", "IsExpert", "MaxAdjustableJobLevel"]
               + [f"{k}[{i}]" for k in ("Ingredient", "AmountIngredient") for i in range(8)])
GATE_FIELDS = ["RequiredQuality", "RequiredCraftsmanship", "RequiredControl", "Quest", "ItemRequired", "StatusRequired", "SecretRecipeBook",
               "IsSpecializationRequired", "IsExpert", "MaxAdjustableJobLevel"]   # Codex extract.py `gates`


def recipe_view(rid: int, r: dict, rlt: dict) -> dict:
    mats = [{"item": r[f"Ingredient[{i}]"], "quantity": r[f"AmountIngredient[{i}]"]} for i in range(8) if r[f"AmountIngredient[{i}]"]]
    return {"recipeId": rid, "craftType": r["CraftType"], "recipeLevelRow": r["RecipeLevelTable"],
            "recipeClassJobLevel": rlt[r["RecipeLevelTable"]]["ClassJobLevel"], "result": r["ItemResult"], "resultQuantity": r["AmountResult"],
            "materials": mats, "canHq": bool(r["CanHq"]), "gates": {k: r[k] for k in GATE_FIELDS if r[k]}, "simple": not any(r[k] for k in GATE_FIELDS)}


class World:
    """Everything read from the TC sheets that the build needs, loaded once."""

    def __init__(self, sh: Sheets, root: Path):
        self.sh, self.root = sh, root
        self.recipes = sh.table("Recipe", RECIPE_KEYS)
        self.rlt = sh.table("RecipeLevelTable", ["ClassJobLevel"])
        self.by_result: dict[int, list[int]] = {}
        for rid, r in self.recipes.items():
            if r["ItemResult"]:
                self.by_result.setdefault(r["ItemResult"], []).append(rid)
        self.gitem = sh.table("GatheringItem", ["Item", "GatheringItemLevel", "IsHidden"])
        self.gbase = sh.table("GatheringPointBase", ["GatheringType", "GatheringLevel"] + [f"Item[{i}]" for i in range(8)])
        self.gpoint = sh.table("GatheringPoint", ["GatheringPointBase", "TerritoryType", "PlaceName", "Type"])
        self.gtype = sh.table("GatheringType", ["Name"])
        self.place = sh.table("PlaceName", ["Name"])
        self.fishing = sh.table("FishingSpot", [f"Item[{i}]" for i in range(10)] + ["TerritoryType", "PlaceNameMain", "GatheringLevel"])
        shops = json.loads((root / "data/original-client/items/shops.json").read_text("utf-8"))
        self.shop_by_item: dict[int, list] = {}
        for s in shops["shops"]:
            for it in s["items"]:
                self.shop_by_item.setdefault(it["item"], []).append({"shop": s["shop"], "price": it.get("price"), "sellers": len(s.get("sellers") or [])})
        loot = json.loads((root / "data/original-client/items/loot.json").read_text("utf-8"))
        self.drop_by_item: dict[int, list] = {}
        for e in loot["mobDropRelations"]:
            self.drop_by_item.setdefault(e["item"], []).append({"bnpcName": e["bnpcName"], "bnpcNameTc": e["bnpcNameTc"]})
        self.items: dict[int, str] = {}

    def item_names(self, ids) -> dict[int, str]:
        need = {i for i in ids if i not in self.items}
        if need:
            rows = self.sh.table("Item", ["Name"], need)
            for i in need:
                self.items[i] = rows[i]["Name"]
        return {i: self.items[i] for i in ids}

    def name(self, i: int) -> str:
        return self.item_names([i])[i]

    def gathering(self, item: int) -> dict | None:
        rows = sorted(g for g, v in self.gitem.items() if v["Item"] == item)
        if not rows:
            return None
        bases = sorted(b for b, v in self.gbase.items() if any(v[f"Item[{i}]"] in rows for i in range(8)))
        points = sorted(p for p, v in self.gpoint.items() if v["GatheringPointBase"] in bases)
        terr = sorted({self.gpoint[p]["TerritoryType"] for p in points})
        return {"gatheringItemRows": rows, "pointBaseRows": bases,
                "gatheringTypes": sorted({self.gtype[self.gbase[b]["GatheringType"]]["Name"] for b in bases}),
                "minGatheringLevel": min((self.gbase[b]["GatheringLevel"] for b in bases), default=None),
                "pointCount": len(points), "pointRowsSample": points[:5], "territories": terr,
                "placeNamesSample": sorted({self.place[self.gpoint[p]["PlaceName"]]["Name"] for p in points if self.gpoint[p]["PlaceName"] in self.place})[:6]}

    def fishing_spots(self, item: int) -> list[int]:
        return sorted(s for s, v in self.fishing.items() if any(v[f"Item[{i}]"] == item for i in range(10)))

    def sources(self, item: int, seen=(), depth=0) -> dict:
        out: dict = {"item": item, "name": self.name(item)}
        if 2 <= item <= 19:
            out["kind"] = "crystal"
            return out
        recs = self.by_result.get(item, [])
        g = self.gathering(item)
        fs = self.fishing_spots(item)
        shop = self.shop_by_item.get(item, [])
        kinds = []
        shop_seller = [s for s in shop if s["sellers"] > 0]
        if recs:
            kinds.append("recipe")
            out["recipes"] = [recipe_view(r, self.recipes[r], self.rlt) for r in recs]
            if depth < 3 and item not in seen:
                r0 = out["recipes"][0]
                self.item_names([m["item"] for m in r0["materials"]])
                out["subIngredients"] = [dict(self.sources(m["item"], seen + (item,), depth + 1), quantity=m["quantity"]) for m in r0["materials"]]
        if g:
            kinds.append("gathering")
            out["gathering"] = g
        if fs:
            kinds.append("fishing")
            out["fishingSpotRows"] = fs
        if shop:
            kinds.append("gil-shop" if shop_seller else "gil-shop-no-placed-seller")
            out["gilShops"] = (shop_seller or shop)[:5]
            out["gilShopCount"] = len(shop)
            out["gilShopsWithSeller"] = len(shop_seller)
        drops = self.drop_by_item.get(item, [])
        if drops:
            kinds.append("mob-drop-reference")
            out["mobDropReference"] = {"edges": len(drops), "bnpcNameSample": sorted({(d["bnpcName"], d["bnpcNameTc"]) for d in drops})[:8],
                                       "evidence": "reference tier: data/original-client/items/loot.json mobDropRelations (community MobDrop edges; not TC-verified, no probability/placement)"}
        out["kind"] = "+".join(kinds) if kinds else "OPEN"
        if not kinds:
            out["note"] = "OPEN: no Recipe result, GatheringItem, FishingSpot, GilShopItem or MobDrop edge found locally"
        return out


# ---------------------------------------------------------------------------------------------------- story data
def jload(p: Path):
    return json.loads(p.read_text("utf-8"))


SEQ_RE = re.compile(r"^p2 == SEQ_(\w+)$")
ACT_RE = re.compile(r"^p3 == (ACTOR\d+)$")
TRADE_RE = re.compile(r"(\d+)=\{1=(RITEM\d+), 2=(\d+), 3=(true|false)")
FILTER_RE = re.compile(r"GetNumOfItems\((RITEM\d+), (NUM_OF_ITEMS_FILTER_\w+)")


def trade_rows(scene: dict) -> list[dict]:
    """GetNpcTradeItemInfo (client-lua-static): per trade window the sequence, the NPC define, and {RITEM, count, hq-flag} rows."""
    defs = scene["defines"]
    out = []
    for st in scene["hooks"].get("GetNpcTradeItemInfo", {}).get("steps", []):
        if not st.get("args"):
            continue
        cond = [c.strip() for c in (st.get("condition") or "").split(" and ")]
        seq = next((SEQ_RE.match(c).group(1) for c in cond if SEQ_RE.match(c)), None)
        actor = next((ACT_RE.match(c).group(1) for c in cond if ACT_RE.match(c)), None)
        expr = st["args"][0].get("expr", "")
        rows = [{"slot": int(a), "ritem": r, "itemId": defs[r]["value"], "count": int(c), "hqFlag": f == "true"} for a, r, c, f in TRADE_RE.findall(expr)]
        out.append({"sequence": 255 if seq == "FINISH" else int(seq), "sequenceDefine": "SEQ_" + str(seq), "actor": actor,
                    "actorId": defs[actor]["value"] if actor in defs else None, "actorName": defs[actor].get("name") if actor in defs else None,
                    "items": rows, "evidence": "client-lua-static (scenes/%d.json hooks.GetNpcTradeItemInfo)" % scene["questId"]})
    return out


def todo_filters(scene: dict) -> dict[str, str]:
    """Item-count filter per RITEM (NQ_OR_HQ vs HQ) read from the GetTodoArgs expressions and the IsQualified conditions (client-lua-static)."""
    res: dict[str, set] = {}
    for hook in ("GetTodoArgs", "IsQualified"):
        for st in scene["hooks"].get(hook, {}).get("steps", []):
            texts = [a.get("expr", "") for a in st.get("args", []) if isinstance(a, dict)] + [st.get("condition") or ""]
            for tx in texts:
                for r, f in FILTER_RE.findall(tx):
                    res.setdefault(r, set()).add(f.replace("NUM_OF_ITEMS_FILTER_", ""))
    return {k: "+".join(sorted(v)) for k, v in sorted(res.items())}


def npc_in_dataset(root: Path, enpc: int):
    for f in sorted((root / "data/original-client/npcs").glob("*.json")):
        d = jload(f)
        for n in d.get("npcs", []):
            if n.get("enpcBaseId") == enpc:
                lr = n.get("levelRow") or {}
                return {"territory": d.get("territory", int(f.stem)), "name": n["name"], "position": n["position"],
                        "levelRow": lr.get("row"), "layer": n.get("layer"), "evidence": "project dataset data/original-client/npcs/%s" % f.name}
    return None


ACCEPT_RE = re.compile(r"SEQ_(\w+)")
UICOUNTER_RE = re.compile(r"GetQuestUI8(\w+)")


def accept_events(scene: dict) -> list[dict]:
    """IsAcceptEvent (client-lua-static): the actors whose talk counts as an accept event and the per-actor counter that stops it (65806 only)."""
    out = []
    for st in scene["hooks"].get("IsAcceptEvent", {}).get("steps", []):
        c = st.get("condition") or ""
        if st.get("args") == [False] and "1 <=" in c:
            seq = ACCEPT_RE.search(c)
            actor = [a for a in re.findall(r"p3 == (ACTOR\d+)", c)][-1]
            ctr = UICOUNTER_RE.search(c)
            out.append({"sequence": int(seq.group(1)) if seq and seq.group(1).isdigit() else seq.group(1) if seq else None, "actor": actor,
                        "actorName": scene["defines"][actor].get("name"), "stopsAtCounter": ctr.group(1) if ctr else None,
                        "evidence": "client-lua-static (scenes/%d.json hooks.IsAcceptEvent)" % scene["questId"]})
    return out


def scene_roles(scene: dict) -> dict[str, list[str]]:
    """Per scene number the static call kinds that matter for dispatch (NpcTrade = trade, QuestOffer, QuestReward, cutscene, YesNo, ScreenImage)."""
    keep = {"trade", "quest_offer", "quest_accepted", "quest_reward", "quest_completed", "cutscene", "yes_no", "screen_image"}
    return {str(sc["scene"]): sorted({st["kind"] for st in sc["steps"]} & keep) for sc in scene["scenes"]}


def scene_kinds(scene: dict) -> dict[str, int]:
    k: dict[str, int] = {}
    for sc in scene["scenes"]:
        for st in sc["steps"]:
            k[st["kind"]] = k.get(st["kind"], 0) + 1
    return dict(sorted(k.items()))


def build_quest(root: Path, w: World, qid: int, qsheet: dict, smap: dict) -> dict:
    s = jload(root / f"data/story/quests/quests/{qid}.json")
    sc = jload(root / f"data/story/scenes/{qid}.json")
    req = s["requirements"]
    kinds = scene_kinds(sc)
    trades = trade_rows(sc)
    filt = todo_filters(sc)
    for t in trades:
        for it in t["items"]:
            it["name"] = w.name(it["itemId"])
            it["todoCountFilter"] = filt.get(it["ritem"])
            it["recipes"] = [recipe_view(r, w.recipes[r], w.rlt) for r in w.by_result.get(it["itemId"], [])]
            it["questLevel"] = req["classJobLevel"]
            if it["recipes"]:
                w.item_names([m["item"] for m in it["recipes"][0]["materials"]])
                it["ingredients"] = [dict(w.sources(m["item"]), quantity=m["quantity"]) for m in it["recipes"][0]["materials"]]
    caps = []
    if trades:
        caps.append("hand-over")
    if kinds.get("cutscene"):
        caps.append("cutscene")
    if qid == 65727:
        caps.append("guild-join")
    if qid == 65807:
        caps.append("guild-join-in-reward-scene")     # YesNo inside the reward scene + UNLOCK_IMAGE_CLASS_CUL (scene 1); not the single-step guild-join shape
    missing = sorted(c for c in caps if c not in SERVED)
    gates = [{"id": "cul-class-not-modelled",
              "text": "CUL 15 and its category are mapped only under OF_DOH=1. No CUL progression track validates the required CUL level %s" % req["classJobLevel"],
              "evidence": "MEASURED src/Reimagined.Runs/ClientQuests.cs ClassJobIds / CategoryJobs / AcceptBlock; re-read by doh_cul.py check"}]
    if qid == 65727:
        gates.append({"id": "guild-join-admits-no-class", "text": "Quest.ClassJobUnlock is 0 for 65727 (ARC/CNJ/THM join quests carry 5/6/7); RunService.GuildJoin unlocks a class only when ClassJobUnlock > 0 and the catalog has that job",
                      "evidence": "MEASURED Quest sheet row 65727 ClassJobUnlock=0"})
    if qid == 65807:
        gates.append({"id": "class-unlock-in-reward-scene", "text": "the class is announced (UNLOCK_IMAGE_CLASS_CUL, HOW_TO_CLASS_CHANGE) inside the reward scene 1 behind a YesNo; the front serves guild-join only for single-step quests",
                      "evidence": "MEASURED scenes/65807.json scene 1"})
    if trades:
        gates.append({"id": "hand-over-ignores-items",
                      "text": "QuestRules.HandOver (ClientQuests.cs) checks the step and NPC only, removes nothing and was written for EventItems (2000xxx); these are normal Item rows the player must craft, and crafting has no front entry (work/codex/systems/crafting README: not mounted). Registering would let the step complete without the dish.",
                      "evidence": "MEASURED ClientQuests.cs HandOver summary and body; Codex crafting README"})
    hq = [it["name"] for tr in trades for it in tr["items"] if it["hqFlag"] or "HQ" == (it["todoCountFilter"] or "")]
    if hq:
        gates.append({"id": "hq-dish-required",
                      "text": "the trade rows carry the HQ flag true and/or the Lua item-count filter is HQ for %s; the Codex crafting pack settles normal quality only (CompleteNormal) and its TakeMaterials refuses HQ inputs, so no HQ dish can be produced" % "、".join(hq),
                      "evidence": "MEASURED scenes hooks GetNpcTradeItemInfo / GetTodoArgs / IsQualified; meaning of the flag INFERRED; Codex CraftingRules.cs"})
    if smap.get("basis") == "inferred-order":
        gates.append({"id": "scene-map-inferred-order", "text": "scene-map basis is inferred-order (scene numbers per step not stated by the client script)", "evidence": "MEASURED data/story/quests/scene-map.json"})
    if not smap.get("complete"):
        gates.append({"id": "scene-map-incomplete", "text": "scene-map.json complete=false", "evidence": "MEASURED data/story/quests/scene-map.json"})

    def place(npc):
        p = npc.get("placement")
        return {"enpcBaseId": npc["id"], "name": npc["name"], **({"territoryId": p["territoryId"], "levelRow": p["levelId"], "position": p["position"]} if p else {}),
                "evidence": "client-sheet (data/story quest json, Quest Level row)"}
    actors = []
    for k, v in sorted(sc["defines"].items()):
        if k.startswith("ACTOR") and v.get("value"):
            actors.append({"define": k, "enpcBaseId": v["value"], "name": v["name"], "dataset": npc_in_dataset(root, v["value"])})
    reward = s["rewards"]
    return {
        "schema": SCHEMA_ID, "lane": LANE, "enabled": False, "registered": False, "live": False,
        "questId": qid, "name": s["name"], "nativeId": s["nativeId"], "level": req["classJobLevel"], "job": "CUL",
        "journal": s["journal"], "expansion": s["expansion"]["name"],
        "requirements": {"previous": [p["id"] for p in req["previousQuests"]], "previousJoin": req["previousQuestJoinMeaning"],
                         "classJobCategory": req["classJobCategory"], "classJobRequiredId": req["classJobRequired"],
                         "questSheet": {k: qsheet[k] for k in ("Name", "ClassJobRequired", "ClassJobUnlock", "ClassJobCategory0", "IssuerStart", "TargetEnd", "ExpFactor", "GilReward")},
                         "evidence": "MEASURED Quest sheet + data/story"},
        "issuer": place(s["issuer"]), "receiver": place(s["target"]),
        "actors": actors,
        "todos": [{"index": t["index"], "text": t["text"], "qty": t["qty"], "completesSeq": t["completesSeq"], "levelRows": t["levels"],
                   "targets": [x["name"] for x in t["targets"]]} for t in s["objectives"]["todos"]],
        "sequences": s["objectives"]["sequences"],
        "sceneKinds": kinds, "sceneRoles": scene_roles(sc), "acceptEvents": accept_events(sc), "sceneMap": smap,
        "rewards": {"expFactor": reward["expFactor"], "gil": reward["gil"], "items": reward["items"], "optionalItems": reward["optionalItems"],
                    "unlockParams": s["unlockParams"], "expAmount": reward["expAmount"]},
        "handOver": trades,
        "capabilitiesNeeded": sorted(caps), "missingCapabilities": missing,
        "allCapabilitiesServed": not missing, "gates": gates, "gateFree": False,
        "open": ["real client behaviour of every scene (nothing was played)", "CUL job level source and exp for the class (no CUL job exists in the rules)"]
                + (["HQ requirement: only the trade-row flag and the GetTodoArgs filter are read; the window text was not seen"] if trades else []),
    }


def build(root: Path, exd: Path, schema: Path) -> dict[str, dict]:
    sh = Sheets(root, exd, schema)
    w = World(sh, root)
    qs = sh.quest(SCOPE)
    smap = jload(root / "data/story/quests/scene-map.json")["quests"]
    files: dict[str, dict] = {}
    for q in SCOPE:
        files[f"{q}.json"] = build_quest(root, w, q, qs[q], smap[str(q)])
    reg_rows = []
    for q in SCOPE:
        d = files[f"{q}.json"]
        reg_rows.append({"questId": q, "name": d["name"], "level": d["level"], "file": f"e27-doh-CUL/{q}.json", "capabilitiesNeeded": d["capabilitiesNeeded"],
                         "missingCapabilities": d["missingCapabilities"], "allCapabilitiesServed": d["allCapabilitiesServed"],
                         "gateIds": [g["id"] for g in d["gates"]], "gateFree": d["gateFree"]})
    files["register.json"] = {
        "schema": "e27-doh-cul-register/1", "lane": LANE, "enabled": False,
        "note": "Inert until a writer merges it. 'registered' = gate-free quests (empty on purpose). 'allCapabilitiesServed' only says the front serves every capability name; every quest still carries the gates in its file.",
        "servedCapabilities": SERVED, "registered": [], "quests": reg_rows,
        "outOfScope": [{"questId": k, "reason": v} for k, v in OUT_OF_SCOPE.items()],
        "sheetHeaders": dict(sorted(sh.headers.items()))}
    return files


def dump(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


# ---------------------------------------------------------------------------------------------------- check
class Result:
    def __init__(self):
        self.passed, self.failed, self.open = 0, [], []

    def ok(self, cond, msg):
        if cond:
            self.passed += 1
        else:
            self.failed.append(msg)


def served_set(cc: str):
    m = re.search(r"FrontServedCapabilities[^{]*\{([^}]*)\}", cc)
    return sorted(re.findall(r'"([^"]+)"', m.group(1))) if m else None


def check(root: Path, exd: Path, schema: Path, data: Path) -> Result:
    r = Result()
    sh = Sheets(root, exd, schema)
    w = World(sh, root)
    fresh = build(root, exd, schema)
    for name, obj in fresh.items():
        p = data / name
        r.ok(p.exists() and p.read_text("utf-8") == dump(obj), f"{name}: missing or differs from a fresh build (stale)")
    extra = {p.name for p in data.glob("*.json")} - set(fresh)
    r.ok(not extra, f"unexpected files in {data}: {sorted(extra)}")
    cc = (root / "src/Reimagined.Runs/ClientQuests.cs").read_text("utf-8")
    flow = (root / "work/original-client-run/event_flow.py").read_text("utf-8")
    front = re.search(r"^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", flow, re.M)
    r.ok(front is not None and sorted(re.findall(r"'([a-z-]+)'", front.group(1))) == SERVED, "front capability list drifted")
    r.ok(('ClassJobIds => DohEnabled ? AllClassIds : CombatClassIds' in cc
             and 'CategoryJobs => QuestCatalog.DohEnabled ? AllCategories : CombatCategories' in cc
             and 'GetEnvironmentVariable("OF_DOH") == "1"' in cc
             and '("CUL", 15, "' in cc), "expected opt-in CUL lookup")
    r.ok(served_set(cc) == sorted(SERVED), f"served capability set drifted: ClientQuests.cs has {served_set(cc)}")
    ids = re.search(r"CombatClassIds\s*=\s*new Dictionary<string, int>\s*\{(.*?)\};", cc, re.S)
    r.ok(ids is not None and '["THM"] = 7' in ids.group(1) and '["SCH"] = 28' in ids.group(1), "ClassJobIds declaration not found / known members missing (guard would be vacuous)")
    r.ok(ids is not None and "15" not in re.findall(r"=\s*(\d+)", ids.group(1)), "ClassJobIds now has a CUL entry: re-evaluate gate cul-class-not-modelled")
    cj_m = re.search(r"CombatCategories\s*=\s*new Dictionary<string, string\[\]>[^{]*\{(.*?)\};", cc, re.S)
    r.ok(cj_m is not None and '["咒術士"]' in cj_m.group(1) and '["學者"]' in cj_m.group(1), "CategoryJobs declaration not found / known members missing (guard would be vacuous)")
    r.ok(cj_m is not None and "烹調師" not in cj_m.group(1), "CategoryJobs now lists 烹調師: re-evaluate gate cul-class-not-modelled")
    reg = jload(data / "register.json") if (data / "register.json").exists() else {"quests": [], "registered": [None]}
    gate_free = {q["questId"] for q in reg["quests"] if q["gateFree"]}
    r.ok(all(x in gate_free for x in reg["registered"]), "register lists a quest with open gates")
    for q in reg["quests"]:
        p = data / f"{q['questId']}.json"
        if not p.exists():
            r.ok(False, f"{q['questId']}.json missing")
            continue
        d = jload(p)
        r.ok(d["enabled"] is False and d["registered"] is False and d["live"] is False, f"{q['questId']}: not inert")
        r.ok(bool(d["gates"]) or d["gateFree"], f"{q['questId']}: no gates and not gate-free")
    qsheet = sh.quest(SCOPE)
    for q in SCOPE:
        p = data / f"{q}.json"
        if not p.exists():
            continue
        d = jload(p)
        st = jload(root / f"data/story/quests/quests/{q}.json")
        r.ok(d["name"] == qsheet[q]["Name"], f"{q}: name {d['name']!r} != Quest sheet {qsheet[q]['Name']!r}")
        r.ok(qsheet[q]["IssuerStart"] == d["issuer"]["enpcBaseId"] and qsheet[q]["TargetEnd"] == d["receiver"]["enpcBaseId"], f"{q}: issuer/target differ from the Quest sheet")
        r.ok(d["requirements"]["previous"] == [x["id"] for x in st["requirements"]["previousQuests"]], f"{q}: previous quests")
        for who in ("issuer", "receiver"):
            ds_ = next((a["dataset"] for a in d["actors"] if a["enpcBaseId"] == d[who]["enpcBaseId"]), None)
            if ds_ is not None and "position" in d[who]:
                r.ok(all(abs(x - y) <= 0.5 for x, y in zip(ds_["position"], d[who]["position"])), f"{q}: {who} position differs from the npcs dataset by > 0.5")
        for a in d["actors"]:
            ds = a["dataset"]
            r.ok(ds is not None and ds["name"] == a["name"], f"{q}: {a['define']} {a['name']} not found with the same name in the npcs datasets")
        if d["handOver"]:
            names = sh.table("Item", ["Name"], {it["itemId"] for t in d["handOver"] for it in t["items"]})
            for t in d["handOver"]:
                for it in t["items"]:
                    r.ok(names[it["itemId"]]["Name"] == it["name"], f"{q}: item {it['itemId']} name")
                    r.ok(len(it["recipes"]) == 1, f"{q}: item {it['itemId']} has {len(it['recipes'])} recipes (expected exactly 1)")
                    for rec in it["recipes"]:
                        row = w.recipes[rec["recipeId"]]
                        r.ok(row["ItemResult"] == it["itemId"] and row["CraftType"] == CUL_CRAFTTYPE, f"{q}: recipe {rec['recipeId']} is not a CraftType 7 recipe for the item")
                        r.ok(rec["simple"] is True, f"{q}: recipe {rec['recipeId']} has a special gate {rec['gates']}")
                        if rec["recipeClassJobLevel"] > d["level"]:
                            r.open.append(f"{q}: recipe {rec['recipeId']} level {rec['recipeClassJobLevel']} is above the quest level {d['level']}")
                    for ing in it.get("ingredients", []):
                        if ing["kind"] == "OPEN":
                            r.open.append(f"{q}: ingredient {ing['item']} {ing['name']} has no sheet or reference source")
    ct = sh.table("CraftType", ["Name"])
    cj = sh.table("ClassJob", ["Name", "Abbreviation"])
    r.ok(all(cj[8 + k]["Name"].startswith(ct[k]["Name"]) for k in range(8)), "CraftType 0-7 vs ClassJob 8-15 name pairing")
    r.ok(ct[CUL_CRAFTTYPE]["Name"] == "烹調" and cj[CUL_CLASSJOB]["Abbreviation"] == "CUL" and cj[CUL_CLASSJOB]["Name"].startswith(ct[CUL_CRAFTTYPE]["Name"]),
         "CraftType 7 / ClassJob 15 pairing")
    return r


def codex_compare(root: Path, exd: Path, schema: Path) -> dict:
    """Compare work/codex/systems/{crafting,gathering}/out samples with fresh sheet reads and with the CUL recipes."""
    sh = Sheets(root, exd, schema)
    w = World(sh, root)
    out: dict = {"mismatches": [], "coverageGaps": [], "agreements": [],
                 "fieldsCompared": {"crafting": ["craftType", "level (RecipeLevelTable.ClassJobLevel)", "result", "quantity (AmountResult)", "materials (item, quantity)", "simple"],
                                    "gathering": ["GatheringPointBase", "TerritoryType", "GatheringLevel", "members (slot, gatherRow)"]}}
    cr = root / "work/codex/systems/crafting/out/recipes.json"
    gr = root / "work/codex/systems/gathering/out/points.json"
    if cr.exists():
        for row in jload(cr)["rows"]:
            fresh = recipe_view(row["id"], w.recipes[row["id"]], w.rlt)
            fm = [(m["item"], m["quantity"]) for m in fresh["materials"]]
            cm = [(m["item"], m["quantity"]) for m in row["materials"]]
            ok = (row["craftType"], row["level"], row["result"], row["quantity"], cm, row["simple"]) == (fresh["craftType"], fresh["recipeClassJobLevel"], fresh["result"], fresh["resultQuantity"], fm, fresh["simple"])
            (out["agreements"] if ok else out["mismatches"]).append(f"crafting recipe {row['id']} ({row['craftName']})")
        out["coverageGaps"].append("crafting pack samples recipes %s with CraftType(s) %s; CraftType 7 (烹調) has %d recipe rows in the sheet and 0 in the pack"
                                   % ([x["id"] for x in jload(cr)["rows"]], sorted({x["craftType"] for x in jload(cr)["rows"]}), sum(1 for v in w.recipes.values() if v["CraftType"] == 7)))
    if gr.exists():
        for row in jload(gr)["rows"]:
            b = w.gbase[row["base"]]
            p = w.gpoint[row["id"]]
            mem = [(i, b[f"Item[{i}]"]) for i in range(8) if b[f"Item[{i}]"]]
            ok = (p["GatheringPointBase"], p["TerritoryType"], b["GatheringLevel"], [(m["slot"], m["gatherRow"]) for m in row["members"]]) == (row["base"], row["territory"], row["level"], mem)
            (out["agreements"] if ok else out["mismatches"]).append(f"gathering point {row['id']}")
        out["coverageGaps"].append("gathering pack samples points %s; none is a fishing spot (FishingSpot sheet has %d rows listing items directly, no GatheringPoint)" % ([x["id"] for x in jload(gr)["rows"]], len(w.fishing)))
        out["gatheringSampleItems"] = sorted({m["item"] for row in jload(gr)["rows"] for m in row["members"]})
    cul = {i: v for i, v in w.recipes.items() if v["CraftType"] == CUL_CRAFTTYPE}
    gated = sorted(i for i, v in cul.items() if any(v[k] for k in GATE_FIELDS))
    bad = sorted(i for i, v in cul.items() if any(v[f"AmountIngredient[{k}]"] and (v[f"Ingredient[{k}]"] <= 1 or v[f"AmountIngredient[{k}]"] < 0) for k in range(8)))
    crystals = sorted({v[f"Ingredient[{k}]"] for v in cul.values() for k in range(8) if v[f"AmountIngredient[{k}]"] and 2 <= v[f"Ingredient[{k}]"] <= 19})
    cn = w.item_names(list(range(2, 20)))
    out["cul"] = {"recipeRows": len(cul), "recipesWithGate": len(gated), "gatedRecipeIdsSample": gated[:10], "recipesThatWouldMakeExtractRaise": bad,
                  "crystalItemsUsed": {str(c): cn[c] for c in crystals}, "crystalNames2to19": {str(k): v for k, v in cn.items()}}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "check", "codex"])
    ap.add_argument("--root", type=Path, default=repo_root())
    ap.add_argument("--exd", type=Path, default=DEFAULT_EXD)
    ap.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA)
    ap.add_argument("--out", type=Path, default=None, help="build/check: the e27-doh-CUL folder (default under --root)")
    a = ap.parse_args(argv)
    out = a.out or a.root / "data/original-client/quests/e27-doh-CUL"
    if a.cmd == "build":
        files = build(a.root, a.exd, a.schema)
        out.mkdir(parents=True, exist_ok=True)
        for n, o in files.items():
            (out / n).write_text(dump(o), encoding="utf-8", newline="\n")
        print(f"wrote {len(files)} files to {out}")
        return 0
    if a.cmd == "codex":
        print(dump(codex_compare(a.root, a.exd, a.schema)))
        return 0
    r = check(a.root, a.exd, a.schema, out)
    for f in r.failed:
        print("FAIL", f)
    for o in r.open:
        print("OPEN", o)
    print(f"{r.passed} passed, {len(r.failed)} failed, {len(r.open)} open")
    return 1 if r.failed else 0


if __name__ == "__main__":
    sys.exit(main())
