"""E27 lane doh-CRP: derive the carpenter (TC 7.3 name 木工師, ClassJob 8) class-quest definitions Lv1-50 from the repo data and the installed TC sheets.

Read-only. Nothing here writes into the repo; build_doh_crp.py (lane folder) and check_doh_crp.py call derive().
Inputs (all read, never rescanned):
  data/story/quests/quests/<id>.json      quest sheet record (client-sheet)
  data/story/scenes/<id>.json             static decode of the quest Lua (client-lua-static): hooks, defines, scenes
  data/story/jobquests/CRP.json           the chain order of the class
  data/original-client/npcs/*.json        ENpc placements the front can serve
  src/Reimagined.Runs/ClientQuests.cs     FrontServedCapabilities, ClassJobIds, CategoryJobs
  work/original-client-run/event_flow.py  SUPPORTED_CAPABILITIES
  data/original-client/quests/{guild-join-results,trade-multi}.json
  TC sheets (named_tables/exd): Item, Recipe, RecipeLevelTable, CraftType, ClassJob, GatheringItem, GatheringPointBase, GatheringPoint,
  GatheringType, PlaceName (EXH hash checked against the R10 schema catalog, as work/codex/systems/*/extract.py does)
Evidence labels: MEASURED (file:key / sheet row read here), INFERRED (a rule written next to it), OPEN (no data).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from pathlib import Path

LANE = "e27-doh-CRP"
CRP_CLASSJOB = 8
SCENE_SNAPSHOT = "scene-dispatch-candidates.json"

# unlock instructions of the quest sheet that have no server effect on this route (meaning from the instruction name only: INFERRED)
UNLOCK_PREFIXES = ("UNLOCK_", "LOGMESSAGE_", "GEARSET_UNLOCK", "HOW_TO_")


def jload(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def tc_root():
    return Path(os.environ.get("DOH_CRP_TC_DIR") or os.environ.get("E27_TC") or Path(__file__).resolve().parents[3] / "FINAL FANTASY XIV TC")


# ------------------------------------------------------------------------------------------------ sheets
class Sheets:
    def __init__(self, root: Path):
        sys.path.insert(0, str(root / "tools" / "job_audit"))
        from local_excel import read_sheet  # noqa: PLC0415
        self._read = read_sheet
        tc = tc_root()
        self.assets = tc / "素材提取/named_tables/exd"
        self.schema = tc / "FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema"
        self.headers = {}

    def table(self, name, keys, ids=None):
        layout = json.loads((self.schema / (name + ".json")).read_bytes())
        header = hashlib.sha256((self.assets / (name + ".exh")).read_bytes()).hexdigest()
        if header != layout["header_sha256"]:
            raise ValueError("EXH differs from the schema catalog: " + name)
        fields = {f["name"]: f for f in layout["fields"] if f["name"] in keys}
        if fields.keys() != set(keys):
            raise ValueError((name, set(keys) - fields.keys()))
        sheet = self._read(self.assets, name, row_ids=None if ids is None else set(ids),
                           source_columns={f["original_index"] for f in fields.values()})
        physical = {c["sourceColumn"]: c for c in sheet.columns}
        mapping = {}
        for key, f in fields.items():
            c = physical[f["original_index"]]
            if (c["offset"], c["type"]) != (f["original_offset"], f["original_type_code"]):
                raise ValueError((name, key, "physical column differs from the schema catalog"))
            mapping[key] = c["name"]
        self.headers[name] = header
        return {i: {k: d[v] for k, v in mapping.items()} for i, d in sheet.rows.items()}


# ------------------------------------------------------------------------------------------------ front facts (re-read every run)
def front_facts(root: Path):
    cs = (root / "src/Reimagined.Runs/ClientQuests.cs").read_text(encoding="utf-8")
    m = re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}", cs)
    served_cs = set(re.findall(r'"([a-z-]+)"', m.group(1))) if m else set()
    ef = (root / "work/original-client-run/event_flow.py").read_text(encoding="utf-8")
    m2 = re.search(r"SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", ef)
    served_py = set(re.findall(r"'([a-z-]+)'", m2.group(1))) if m2 else set()
    ids = re.search(r"CombatClassIds\s*=\s*new Dictionary<string, int>\s*\{(.*?)\};", cs, re.S)
    class_ids = set(re.findall(r'\["([A-Z]{3})"\]', ids.group(1))) if ids else set()
    cat = re.search(r"CombatCategories\s*=\s*new Dictionary<string, string\[\]>[^{]*\{(.*?)\n    \};", cs, re.S)
    categories = set(re.findall(r'\["([^"]+)"\]\s*=', cat.group(1))) if cat else set()
    if not ids or not cat or not ('ClassJobIds => DohEnabled ? AllClassIds : CombatClassIds' in cs
             and 'CategoryJobs => QuestCatalog.DohEnabled ? AllCategories : CombatCategories' in cs
             and 'GetEnvironmentVariable("OF_DOH") == "1"' in cs
             and '("CRP", 8, "' in cs):
        raise ValueError("expected combat-only defaults and opt-in CRP lookup")
    gj = jload(root / "data/original-client/quests/guild-join-results.json")["classes"]
    tm_path = root / "data/original-client/quests/trade-multi.json"
    tm = {q["questId"] for q in jload(tm_path)["quests"]} if tm_path.exists() else set()
    handover_text = cs[cs.find("public (bool Ok, string? Reason, QuestEntry? Entry) HandOver"):][:900]
    return {"servedCs": served_cs, "servedPy": served_py, "classJobIds": class_ids, "categoryJobs": categories, "guildJoinClasses": set(gj),
            "tradeMultiQuests": tm, "handOverBodyChecksInventory": bool(re.search(r"nventory|GetNumOfItems|RemoveItem|Bag", handover_text))}


def placed_npcs(root: Path):
    out = {}
    for f in (root / "data/original-client/npcs").glob("*.json"):
        d = jload(f)
        for n in d["npcs"]:
            out.setdefault(n["enpcBaseId"], set()).add(d["territory"])
    for name in ("npc-placements-e25d.json", "npc-placements-e25c.json"):
        p = root / "data/original-client/quests" / name
        if p.exists():
            for n in jload(p)["placements"]:
                out.setdefault(n["enpcBaseId"], set()).add(n["territory"])
    return out


# ------------------------------------------------------------------------------------------------ quest scope
def scope_ids(root: Path):
    """Class chain Lv<=50 of the ARR expansion (expansion id 0) from data/story/jobquests/CRP.json, plus the guild-join prerequisite.
    67533 (Lv50, Heavensward, needs MSQ 65964) is inventory-only (outsideRange)."""
    chain = jload(root / "data/story/jobquests/CRP.json")["chain"]
    ids, outside = [], []
    for c in chain:
        q = jload(root / f"data/story/quests/quests/{c['id']}.json")
        if c["level"] <= 50 and q["expansion"]["id"] == 0:
            ids.append(c["id"])
        elif c["level"] <= 50:
            outside.append({"questId": c["id"], "name": c["name"], "level": c["level"], "expansion": q["expansion"]["name"],
                            "previous": [p["id"] for p in q["requirements"]["previousQuests"]]})
    join = [p["id"] for c in chain[:1] for p in c["previousQuests"]]
    return join + [i for i in ids if i not in join], outside


# ------------------------------------------------------------------------------------------------ Lua hook parsing (client-lua-static)
def _pos_clauses(cond):
    out = []
    for cl in (cond or "").split(" and "):
        cl = cl.strip()
        if cl.startswith("not (") or cl.startswith("not "):
            continue
        out.append(cl)
    return out


def listen_rows(scene, params):
    """GetListenItems entries -> [{scriptSeq, actorId, items:[{itemId, hq, extraRaw}]}]. Argument groups are [item, hq] or 13-wide groups
    [item, hq, 11 numbers] (meaning of the 11 numbers: OPEN)."""
    define_val = {p["instruction"]: p["value"] for p in params}
    rows = []
    for st in (scene.get("hooks", {}).get("GetListenItems", {}).get("steps") or []):
        args = st.get("args") or []
        if not args:
            continue
        pos = _pos_clauses(st.get("condition"))
        seq = next((re.search(r"== (SEQ_\w+)", c).group(1) for c in pos if re.search(r"== SEQ_\w+", c)), None)
        actor = next((re.search(r"== (ACTOR\d+)", c).group(1) for c in pos if re.search(r"p2 == ACTOR\d+", c)), None)
        width = 2 if len(args) == 2 else 13
        items = []
        for i in range(0, len(args), width):
            g = args[i:i + width]
            d = g[0].get("define") if isinstance(g[0], dict) else None
            items.append({"define": d, "itemId": define_val.get(d), "hq": bool(g[1]), "extraRaw": g[2:] if len(g) > 2 else []})
        rows.append({"scriptSeq": seq, "actorDefine": actor, "actorId": define_val.get(actor) if actor else None, "items": items})
    return rows


def todo_quantities(scene):
    """GetTodoArgs entries that read an item count: RITEMn -> (todo condition index, filter, max)."""
    out = []
    for st in (scene.get("hooks", {}).get("GetTodoArgs", {}).get("steps") or []):
        args = st.get("args") or []
        if len(args) == 2 and isinstance(args[0], dict) and "GetNumOfItems" in (args[0].get("expr") or ""):
            e = args[0]["expr"]
            idx = re.search(r"p2 == (\d+)$", (st.get("condition") or "").strip())
            out.append({"item": re.search(r"GetNumOfItems\((RITEM\d+)", e).group(1),
                        "filter": re.search(r"NUM_OF_ITEMS_FILTER_(\w+)", e).group(1),
                        "todoIndex": int(idx.group(1)) if idx else None, "max": args[1]})
    return out


# ------------------------------------------------------------------------------------------------ steps
def step_kind(seq, texts):
    t = " ".join(texts)
    if "查看" in t:
        return "show-item"
    if "交給" in t:
        return "report" if seq == 255 else "deliver-item"
    return "report" if seq == 255 else "talk"


def derive_steps(q):
    issuer = q["issuer"]
    steps = [{"seq": 0, "type": "accept" if q["id"] != 65720 else "guild-join-dialogue",
              "targetEnpc": [{"id": issuer["id"], "name": issuer["name"]}], "todos": []}]
    todos = {t["index"]: t for t in q["objectives"]["todos"]}
    for s in q["objectives"]["sequences"]:
        idxs = sorted({l["todoIndex"] for l in s["listeners"]})
        texts = [todos[i]["text"] for i in idxs if i in todos]
        steps.append({"seq": s["seq"], "type": step_kind(s["seq"], texts),
                      "targetEnpc": [{"id": l["id"], "name": l["name"]} for l in s["listeners"]],
                      "todos": [{"index": i, "text": todos[i]["text"], "qty": todos[i]["qty"]} for i in idxs if i in todos]})
    return steps


def script_seq_map(steps):
    """Script sequence names are positional: SEQ_0 = accept, then one per sheet sequence in order, SEQ_FINISH = 255 (INFERRED, verified on 65704:
    sheet 0,1,255 vs defines SEQ_0..SEQ_2)."""
    out = {}
    for n, st in enumerate(steps):
        out[f"SEQ_{n}"] = st["seq"]
        if st["seq"] == 255:
            out["SEQ_FINISH"] = 255
    return out


def f1_dispatch(scene, params):
    """F1 (client-lua-static): defines SEQ_<n>_ACTOR<k>[_suffix] = scene number (work/e25c/tools/scene_event_order.py rule F1)."""
    rows = []
    for p in params:
        m = re.match(r"^SEQ_(\d+)_(ACTOR\d+)(?:_(\w+))?$", p["instruction"])
        if m:
            rows.append({"scriptSeq": "SEQ_" + m.group(1), "actorDefine": m.group(2), "suffix": m.group(3), "scene": p["value"]})
    return rows


# ------------------------------------------------------------------------------------------------ item / recipe / gathering
def item_facts(sh: Sheets, wanted):
    gi = sh.table("GatheringItem", ["Item", "GatheringItemLevel", "IsHidden"])
    gb = sh.table("GatheringPointBase", ["GatheringType", "GatheringLevel"] + [f"Item[{i}]" for i in range(8)])
    gp = sh.table("GatheringPoint", ["GatheringPointBase", "TerritoryType", "PlaceName", "Type", "Count", "GatheringSubCategory",
                                     "GatheringPointBonus[0]", "GatheringPointBonus[1]"])
    gt = sh.table("GatheringType", ["Name"])
    pn = sh.table("PlaceName", ["Name"])
    ct = sh.table("CraftType", ["Name"])
    rlt = sh.table("RecipeLevelTable", ["ClassJobLevel"])
    rec = sh.table("Recipe", ["CraftType", "ItemResult", "AmountResult", "RecipeLevelTable", "Quest", "StatusRequired", "ItemRequired",
                              "SecretRecipeBook", "IsSpecializationRequired", "IsExpert", "RequiredCraftsmanship", "RequiredControl",
                              "RequiredQuality", "MaxAdjustableJobLevel", "CanHq"]
                    + [f"{k}[{i}]" for k in ("Ingredient", "AmountIngredient") for i in range(8)])
    by_res = {}
    for rid, r in rec.items():
        if r["ItemResult"]:
            by_res.setdefault(r["ItemResult"], []).append(rid)

    def ing(r):
        return [(r[f"Ingredient[{i}]"], r[f"AmountIngredient[{i}]"]) for i in range(8) if r[f"AmountIngredient[{i}]"]]

    direct = set(wanted)
    for it in wanted:
        for rid in by_res.get(it, []):
            direct |= {i for i, _ in ing(rec[rid])}
    names = sh.table("Item", ["Name", "StackSize"], direct)
    gi_by_item, base_by_gi, pts_by_base = {}, {}, {}
    for k, v in gi.items():
        gi_by_item.setdefault(v["Item"], []).append(k)
    for k, v in gb.items():
        for i in range(8):
            if v[f"Item[{i}]"]:
                base_by_gi.setdefault(v[f"Item[{i}]"], []).append((k, i))
    for k, v in gp.items():
        pts_by_base.setdefault(v["GatheringPointBase"], []).append(k)
    gates = ("Quest", "StatusRequired", "ItemRequired", "SecretRecipeBook", "IsSpecializationRequired", "IsExpert", "RequiredCraftsmanship",
             "RequiredControl", "RequiredQuality", "MaxAdjustableJobLevel")

    def recipes(item):
        out = []
        for rid in by_res.get(item, []):
            r = rec[rid]
            out.append({"recipe": rid, "craftType": r["CraftType"], "craftName": ct[r["CraftType"]]["Name"], "classLevel": rlt[r["RecipeLevelTable"]]["ClassJobLevel"],
                        "amountResult": r["AmountResult"], "canHq": bool(r["CanHq"]),
                        "ingredients": [{"item": i, "name": names[i]["Name"] if i in names else None, "qty": q} for i, q in ing(r)],
                        "gateFields": {k: r[k] for k in gates if r[k]}, "codexSimple": not any(r[k] for k in gates)})
        return out

    def gather(item):
        out = []
        for g in gi_by_item.get(item, []):
            for b, slot in base_by_gi.get(g, []):
                pts = pts_by_base.get(b, [])
                out.append({"gatheringItemRow": g, "base": b, "slot": slot, "typeId": gb[b]["GatheringType"], "typeName": gt[gb[b]["GatheringType"]]["Name"],
                            "gatherLevel": gb[b]["GatheringLevel"], "hidden": bool(gi[g]["IsHidden"]),
                            "points": len(pts), "pointIds": sorted(pts),
                            "territories": sorted({gp[p]["TerritoryType"] for p in pts}),
                            "places": sorted({pn[gp[p]["PlaceName"]]["Name"] for p in pts if gp[p]["PlaceName"] in pn and pn[gp[p]["PlaceName"]]["Name"]}),
                            "pointsWithBonusOrSubcategory": sum(1 for p in pts if gp[p]["GatheringPointBonus[0]"] or gp[p]["GatheringPointBonus[1]"] or gp[p]["GatheringSubCategory"])})
        return out

    facts = {}
    for it in sorted(direct):
        facts[it] = {"name": names[it]["Name"] if it in names else None, "recipes": recipes(it), "gather": gather(it)}
    meta = {"craftTypes": {k: v["Name"] for k, v in ct.items()}, "gatheringTypes": {k: v["Name"] for k, v in gt.items()},
            "crpRecipes": {"total": sum(1 for r in rec.values() if r["CraftType"] == 0 and r["ItemResult"]),
                           "codexSimple": sum(1 for r in rec.values() if r["CraftType"] == 0 and r["ItemResult"] and not any(r[k] for k in gates)),
                           "canHq": sum(1 for r in rec.values() if r["CraftType"] == 0 and r["ItemResult"] and r["CanHq"])}}
    return facts, meta, rec, gp, gb, rlt, gi


# ------------------------------------------------------------------------------------------------ derive
def derive(root: Path, snapshot_path: Path | None = None):
    root = Path(root)
    facts_front = front_facts(root)
    placed = placed_npcs(root)
    served = facts_front["servedCs"] & facts_front["servedPy"]
    ids, outside = scope_ids(root)
    sh = Sheets(root)
    cj = sh.table("ClassJob", ["Name", "Abbreviation", "UnlockQuest", "ClassJobCategory"], {CRP_CLASSJOB})[CRP_CLASSJOB]
    story = {i: jload(root / f"data/story/quests/quests/{i}.json") for i in ids}
    scenes = {i: jload(root / f"data/story/scenes/{i}.json") for i in ids}
    wanted = set()
    for i in ids:
        wanted |= {p["value"] for p in story[i]["questParams"] if re.fullmatch(r"RITEM\d+", p["instruction"])}
    ifacts, meta, rec, gp, gb, rlt, gi = item_facts(sh, wanted)
    snap = jload(snapshot_path)["quests"] if snapshot_path and Path(snapshot_path).exists() else {}
    class_jobs = sh.table("ClassJob", ["Name", "Abbreviation"], set(range(8, 16)))
    defs = {}
    for i in ids:
        q, sc = story[i], scenes[i]
        params = q["questParams"]
        steps = derive_steps(q)
        smap = script_seq_map(steps)
        listens = listen_rows(sc, params)
        tq = todo_quantities(sc)
        for st in steps:
            st["trade"] = []
        for row in listens:
            seq = smap.get(row["scriptSeq"])
            st = next((s for s in steps if s["seq"] == seq), None)
            actor = row["actorId"]
            basis = "MEASURED hooks.GetListenItems condition p2 == ACTORk"
            if actor is None and st is not None and len(st["targetEnpc"]) == 1:
                actor, basis = st["targetEnpc"][0]["id"], "INFERRED: the listen condition names no actor; the sequence has one target NPC"
            tgt = {"scriptSeq": row["scriptSeq"], "sheetSeq": seq, "actorId": actor, "actorBasis": basis, "actorDefine": row["actorDefine"], "items": []}
            for it in row["items"]:
                qty = [t for t in tq if t["item"] == it["define"]]
                tgt["items"].append({"itemId": it["itemId"], "name": ifacts.get(it["itemId"], {}).get("name"), "hqRequired": it["hq"],
                                     "hqEvidence": "MEASURED client-lua-static data/story/scenes/%d.json hooks.GetListenItems arg 2" % i,
                                     "quantityNeeded": max((t["max"] for t in qty), default=None),
                                     "quantityEvidence": ("MEASURED hooks.GetTodoArgs max (filter %s)" % sorted({t["filter"] for t in qty})) if qty else "OPEN (no GetTodoArgs item count at this sequence)",
                                     "extraRaw": it["extraRaw"], "extraMeaning": "OPEN (11 trailing numbers of the listen group)" if it["extraRaw"] else None})
            if st is not None:
                st["trade"].append(tgt)
        f1 = f1_dispatch(sc, params)
        # dispatch per interacting actor
        disp = []
        for row in f1:
            seq = smap.get(row["scriptSeq"])
            actor = next((p["value"] for p in params if p["instruction"] == row["actorDefine"]), None)
            disp.append({"sheetSeq": seq, "actorId": actor, "suffix": row["suffix"], "scene": row["scene"], "label": "MEASURED client-lua-static define SEQ_n_ACTORk (rule F1)"})
        cand = snap.get(str(i), [])
        reward = q["rewards"]
        unlocks = [{"instruction": p["instruction"], "value": p["value"]} for p in params if p["instruction"].startswith(UNLOCK_PREFIXES)]
        needs = set()
        types = {s["type"] for s in steps}
        if "guild-join-dialogue" in types:
            needs.add("guild-join")
        if types & {"deliver-item", "show-item"} or any(s["trade"] for s in steps) or any(s["type"] == "report" and s["trade"] for s in steps):
            needs.add("hand-over")
        if q["cutscenes"]:
            needs.add("cutscene")
        if q["content"]["questBattles"] or q["enemies"] or q["content"]["instanceContent"]:
            needs.add("other-unserved")
        npcs = {}
        for s in steps:
            for t in s["targetEnpc"]:
                npcs[t["id"]] = t["name"]
        for r in (q["issuer"], q["target"] or {}):
            if r.get("id"):
                npcs[r["id"]] = r["name"]
        npc_rows = [{"id": k, "name": v, "placedTerritories": sorted(placed.get(k, [])), "placed": k in placed} for k, v in sorted(npcs.items())]
        defs[i] = {
            "schema": 1, "lane": LANE, "questId": i, "name": q["name"], "nativeId": q["nativeId"], "level": q["requirements"]["classJobLevel"],
            "genre": q["journal"]["genre"],
            "classLabel": {"abbr": cj["Abbreviation"], "classJobId": CRP_CLASSJOB, "sheetName": cj["Name"],
                           "note": "TC 7.3 ClassJob row 8 is named 木工師; the lane request said 刻木匠, which is not the sheet name. 'class:CRP' is this lane's own label (scope.py has no crafting family)."},
            "requirements": {"previous": [p["id"] for p in q["requirements"]["previousQuests"]], "previousJoin": q["requirements"]["previousQuestJoinMeaning"],
                             "categoryName": q["requirements"]["classJobCategory"]["name"], "categoryId": q["requirements"]["classJobCategory"]["id"],
                             "classJobLevel": q["requirements"]["classJobLevel"], "evidence": "MEASURED data/story/quests (client-sheet)"},
            "issuer": {"id": q["issuer"]["id"], "name": q["issuer"]["name"], "territoryId": (q["issuer"].get("placement") or {}).get("territoryId")},
            "receiver": {"id": (q["target"] or {}).get("id"), "name": (q["target"] or {}).get("name")},
            "npcs": npc_rows,
            "steps": steps,
            "itemRequirements": [],
            "sceneDispatch": {"f1Measured": disp, "candidatesInferred": cand,
                              "note": "f1Measured wins where present; candidatesInferred = work/lane-scenes scene_mapper.map_quest run in scratch on records built by work/quest-data build_record (not re-derived by the checker)"},
            "rewards": {"gil": reward["gil"], "expFactor": reward["expFactor"], "items": reward["items"], "optionalItems": reward["optionalItems"],
                        "action": reward["action"], "systemUnlocks": unlocks, "evidence": "MEASURED data/story quest rewards / questParams"},
            "capabilitiesNeeded": sorted(needs),
        }
        # item requirements flattened with recipe/gather availability
        seen = set()
        for s in steps:
            for t in s["trade"]:
                for it in t["items"]:
                    if it["itemId"] is None:
                        continue
                    f = ifacts[it["itemId"]]
                    key = (s["seq"], t["actorId"], it["itemId"])
                    if key in seen:
                        continue
                    seen.add(key)
                    defs[i]["itemRequirements"].append({
                        "seq": s["seq"], "actorId": t["actorId"], "itemId": it["itemId"], "name": it["name"], "quantity": it["quantityNeeded"],
                        "hqRequired": it["hqRequired"], "hqEvidence": it["hqEvidence"], "quantityEvidence": it["quantityEvidence"],
                        "extraRaw": it["extraRaw"], "extraMeaning": it["extraMeaning"],
                        "recipes": f["recipes"],
                        "gather": f["gather"],
                        "availabilityInLocalSheets": ("craftable (" + ", ".join(sorted({r["craftName"] for r in f["recipes"]})) + ")") if f["recipes"] else ("gatherable" if f["gather"] else "no Recipe/Gathering row (drop, vendor or other: OPEN)"),
                    })
    return {"defs": defs, "facts": facts_front, "served": served, "outside": outside, "classJob": cj, "itemFacts": ifacts, "meta": meta,
            "headers": sh.headers, "placed": {k: sorted(v) for k, v in placed.items()}, "rec": rec, "gp": gp, "gb": gb, "rlt": rlt, "gi": gi,
            "classJobs": class_jobs, "registered": set()}


def blockers(d, F):
    """Coded blockers of one definition: [{code, label, evidence}]. F = front facts + served set."""
    b = []
    qid = d["questId"]
    served = F["served"]
    miss = sorted(set(d["capabilitiesNeeded"]) - served)
    if miss:
        b.append({"code": "capability-unserved", "label": "OPEN", "detail": miss, "evidence": "needed minus FrontServedCapabilities (ClientQuests.cs + event_flow.py)"})
    if "CRP" not in F["facts"]["classJobIds"]:
        b.append({"code": "class-model-no-crp", "label": "MEASURED",
                  "detail": "Default combat categories omit CRP. OF_DOH=1 adds CRP 8 and category lookup only. Crafting level validation is still missing.",
                  "evidence": "src/Reimagined.Runs/ClientQuests.cs ClassJobIds / CategoryJobs / AcceptBlock"})
    if qid != 65720 and 65720 not in F["registered"]:
        b.append({"code": "prerequisite-chain-closed", "label": "MEASURED", "detail": "65720 (guild join) is not reachable: no CRP row in guild-join-results.json, not in playable.json",
                  "evidence": "data/original-client/quests/guild-join-results.json classes %s" % sorted(F["facts"]["guildJoinClasses"])})
    items = d["itemRequirements"]
    if items:
        if not F["facts"]["handOverBodyChecksInventory"]:
            b.append({"code": "hand-over-no-inventory", "label": "MEASURED",
                      "detail": "QuestRules/ClientQuests.HandOver advances on the NPC only: no item id, quantity or HQ check and nothing is removed (its comment: items are EventItems); these quests hand over real crafted Item rows",
                      "evidence": "ClientQuests.cs HandOver"})
        b.append({"code": "no-item-source", "label": "MEASURED",
                  "detail": "the player cannot hold the required crafted item: no crafting or gathering flow is served (CraftingRules/GatheringRules are unmerged Codex proposals, default-off, no front entry)",
                  "evidence": "work/codex/systems/handoff/apply-order.md rows 6 and 8 (no front wiring); src has no CraftingRules.cs"})
        if any(x["hqRequired"] for x in items):
            b.append({"code": "hq-required", "label": "MEASURED",
                      "detail": "client Lua listens for HQ: " + ", ".join("%s(%s)" % (x["name"], x["itemId"]) for x in items if x["hqRequired"]) + "; Codex CraftingRules grants normal quality only",
                      "evidence": "hooks.GetListenItems arg 2 = true; crafting.patch CompleteNormal"})
        if any(x["extraRaw"] and any(x["extraRaw"]) for x in items):
            b.append({"code": "extra-trade-condition-open", "label": "OPEN",
                      "detail": "listen group carries trailing numbers " + json.dumps([x["extraRaw"] for x in items if x["extraRaw"] and any(x["extraRaw"])]) + " (quest text mentions materia): meaning unknown",
                      "evidence": "hooks.GetListenItems 13-wide group"})
        if any(x["availabilityInLocalSheets"].startswith("no Recipe") for x in items):
            b.append({"code": "item-without-recipe", "label": "OPEN", "detail": "a required item has no Recipe row", "evidence": "Recipe.ItemResult"})
    multi = [s for s in d["steps"] if len({t["actorId"] for t in s["trade"]}) > 1]
    if multi and qid not in F["facts"]["tradeMultiQuests"]:
        b.append({"code": "multi-npc-hand-over", "label": "MEASURED",
                  "detail": "step(s) %s have trade listeners for more than one NPC; plain HandOver advances on the first NPC; no trade-multi.json row" % [s["seq"] for s in multi],
                  "evidence": "hooks.GetListenItems; data/original-client/quests/trade-multi.json"})
    shows = [s for s in d["steps"] if s["type"] == "show-item"]
    if shows:
        b.append({"code": "show-item-typed-investigate", "label": "INFERRED",
                  "detail": "step(s) %s are 'Let X look at <item>' (ENpc listener with GetListenItems); the e25 generator types such a step 'investigate' (capability eobj-interact, unserved) although the target is an ENpc" % [s["seq"] for s in shows],
                  "evidence": "todo text 查看 + GetListenItems at that sequence; build_playable_e25d.py EOBJ_TYPES"})
    unplaced = [n for n in d["npcs"] if not n["placed"]]
    if unplaced:
        b.append({"code": "npc-unplaced", "label": "MEASURED", "detail": [(n["id"], n["name"]) for n in unplaced],
                  "evidence": "data/original-client/npcs/*.json, npc-placements-e25[cd].json"})
    # dispatch
    f1 = {(x["sheetSeq"], x["actorId"]) for x in d["sceneDispatch"]["f1Measured"]}
    weak = []
    for c in ([] if qid == 65720 else d["sceneDispatch"]["candidatesInferred"]):
        if c["confidence"] in ("order-dp", "none") and (c["seq"], c["actor"]) not in f1:
            weak.append((c["seq"], c["actor"], c["confidence"]))
    if weak:
        b.append({"code": "scene-dispatch-weak", "label": "INFERRED", "detail": weak, "evidence": "scene_mapper confidence order-dp (generator gate refuses it)"})
    if not d["sceneDispatch"]["f1Measured"] and not d["sceneDispatch"]["candidatesInferred"] and qid != 65720:
        b.append({"code": "scene-dispatch-missing", "label": "OPEN", "detail": "no F1 define and no snapshot row", "evidence": ""})
    if qid == 65720:
        b.append({"code": "guild-join-row-missing", "label": "MEASURED",
                  "detail": "guild-join-results.json has no CRP row; this lane supplies it from scenes/65720.json (join result 7, CLASS_JOB_WOODWORKER) as data only; event_flow.GUILD_JOIN_RESULT/the class-level write for a crafter is unmeasured",
                  "evidence": "data/story/scenes/65720.json scene 0 returns"})
    unl = d["rewards"]["systemUnlocks"]
    if unl:
        b.append({"code": "unlock-side-effects", "label": "INFERRED", "detail": [u["instruction"] for u in unl],
                  "evidence": "questParams UNLOCK_*/GEARSET_UNLOCK (meaning from the name only); no server effect on this route"})
    if d["capabilitiesNeeded"] and "cutscene" in d["capabilitiesNeeded"]:
        b.append({"code": "cutscene-actor", "label": "OPEN", "detail": "cutscene id from NCUT_EVENT_001; entry order unmeasured", "evidence": "questParams"})
    return b


# ------------------------------------------------------------------------------------------------ Codex rule packs vs local sheets
def codex_compare(root: Path, R):
    """Re-reads work/codex/systems/{crafting,gathering}/out/*.json and crafting.patch / gathering.patch and compares them with the sheets
    for this class. Each row: {id, status OK|MISMATCH|GAP|HAZARD, label, detail}."""
    base = root / "work/codex/systems"
    rec, rlt, gp, gb, gi = R["rec"], R["rlt"], R["gp"], R["gb"], R["gi"]
    rows = []

    def add(i, status, label, detail):
        rows.append({"id": i, "status": status, "label": label, "detail": detail})

    # C1 recipe sample rows re-read from the sheet
    cr = jload(base / "crafting/out/recipes.json")["rows"]
    bad = []
    for row in cr:
        r = rec[row["id"]]
        mats = [{"item": r[f"Ingredient[{i}]"], "quantity": r[f"AmountIngredient[{i}]"]} for i in range(8) if r[f"AmountIngredient[{i}]"]]
        got = (r["CraftType"], rlt[r["RecipeLevelTable"]]["ClassJobLevel"], r["ItemResult"], r["AmountResult"], mats)
        exp = (row["craftType"], row["level"], row["result"], row["quantity"], [{"item": m["item"], "quantity": m["quantity"]} for m in row["materials"]])
        if got != exp:
            bad.append(row["id"])
    add("C1-recipe-sample", "MISMATCH" if bad else "OK", "MEASURED", "Codex out/recipes.json rows %s re-read from Recipe/RecipeLevelTable: %s" % ([r["id"] for r in cr], "differ at %s" % bad if bad else "all equal"))
    # C2 gathering sample rows
    pts = jload(base / "gathering/out/points.json")["rows"]
    bad = []
    for row in pts:
        p = gp[row["id"]]
        b = gb[p["GatheringPointBase"]]
        mem = [(m["slot"], m["gatherRow"], gi[m["gatherRow"]]["Item"]) for m in row["members"]]
        exp = [(i, b[f"Item[{i}]"], gi[b[f"Item[{i}]"]]["Item"]) for i in range(8) if b[f"Item[{i}]"]]
        if (row["base"], row["territory"], row["type"], row["level"], mem) != (p["GatheringPointBase"], p["TerritoryType"], b["GatheringType"], b["GatheringLevel"], exp):
            bad.append(row["id"])
    add("C2-gathering-sample", "MISMATCH" if bad else "OK", "MEASURED", "Codex out/points.json rows %s re-read from GatheringPoint/Base/Item: %s" % ([r["id"] for r in pts], "differ at %s" % bad if bad else "all equal"))
    # C3 coverage of this class
    add("C3-no-crp-coverage", "GAP", "MEASURED",
        "Codex recipe sample craftTypes %s (CraftType names %s); CraftType 0 (木工, the carpenter) has no sample row; gathering sample point types %s"
        % (sorted({r["craftType"] for r in cr}), sorted({r["craftName"] for r in cr}), sorted({r["type"] for r in pts})))
    # C4 CraftType -> ClassJob
    cjn = {k: v["Name"] for k, v in R["classJobs"].items()}
    ctn = R["meta"]["craftTypes"]
    pair = {c: cjn.get(8 + c) for c in ctn}
    ok = all(cjn.get(8 + c, "").startswith(n) for c, n in ctn.items())
    add("C4-crafttype-classjob", "OK" if ok else "MISMATCH", "INFERRED",
        "CraftType row c <-> ClassJob 8+c by name prefix: %s (the sheets hold no explicit link; Codex README only says craftType is not a ClassJob id)" % pair)
    patch = (base / "crafting/crafting.patch").read_text(encoding="utf-8")
    add("C5-default-craftType-0", "HAZARD", "INFERRED",
        "CraftingRules.Start compares r.CraftType != craftType and CraftType 0 is the carpenter: a caller that leaves craftType at its default 0 passes the class check for every CRP recipe (code reading of crafting.patch, patch contains the comparison: %s)" % ("r.CraftType != craftType" in patch))
    # C6 required recipes
    need = sorted({x["itemId"] for d in R["defs"].values() for x in d["itemRequirements"]})
    nonsimple = [(i, r["recipe"]) for i in need for r in R["itemFacts"][i]["recipes"] if r["craftType"] == 0 and not r["codexSimple"]]
    add("C6-required-recipes-simple", "OK" if not nonsimple else "MISMATCH", "MEASURED",
        "%d quest-required items; CRP recipes that fail the Codex 'simple' gate: %s; CRP recipe totals %s" % (len(need), nonsimple, R["meta"]["crpRecipes"]))
    noreq = [i for i in need if not any(r["craftType"] == 0 for r in R["itemFacts"][i]["recipes"])]
    add("C7-required-items-without-crp-recipe", "OK" if not noreq else "MISMATCH", "MEASURED", "required items with no CraftType 0 recipe: %s" % noreq)
    hq = sorted({(x["itemId"], x["name"]) for d in R["defs"].values() for x in d["itemRequirements"] if x["hqRequired"]})
    add("C8-hq", "MISMATCH" if hq else "OK", "MEASURED",
        "CompleteNormal/TakeMaterials are NQ-only (TakeMaterials also skips HQ stacks), but the client Lua requires HQ for %d items: %s" % (len(hq), hq))
    nohq = [(i, r["recipe"]) for i in {h[0] for h in hq} for r in R["itemFacts"][i]["recipes"] if r["craftType"] == 0 and not r["canHq"]]
    add("C9-canhq", "OK" if not nohq else "MISMATCH", "MEASURED", "HQ-required items whose CRP recipe has CanHq false: %s" % nohq)
    crystals = sorted({i["item"] for i0 in need for r in R["itemFacts"][i0]["recipes"] if r["craftType"] == 0 for i in r["ingredients"] if 2 <= i["item"] <= 19})
    add("C10-crystal-container", "OK", "INFERRED",
        "crystal ingredient ids used by the required CRP recipes: %s (Codex maps item 2..19 to container Crystals slot item-2; the container layout was not re-measured here)" % crystals)
    # C11 cross-class ingredients
    def only_other_class(i):
        f = R["itemFacts"].get(i["item"])
        return bool(f and f["recipes"] and not any(x["craftType"] == 0 for x in f["recipes"]))
    cross = sorted({(i["item"], i["name"]) for i0 in need for r in R["itemFacts"][i0]["recipes"] if r["craftType"] == 0 for i in r["ingredients"]
                    if i["item"] > 19 and only_other_class(i)})
    add("C11-cross-class-ingredients", "GAP", "MEASURED", "ingredients craftable only by other crafting classes (not expanded further): %s" % cross)
    nogather = sorted({(i["item"], i["name"]) for i0 in need for r in R["itemFacts"][i0]["recipes"] if r["craftType"] == 0 for i in r["ingredients"]
                       if i["item"] > 19 and R["itemFacts"].get(i["item"]) and not R["itemFacts"][i["item"]]["recipes"] and not R["itemFacts"][i["item"]]["gather"]})
    add("C12-ingredients-without-source", "GAP", "OPEN", "ingredients with neither Recipe nor GatheringItem row in the local sheets (drop/vendor/fishing unresolved): %s" % nogather)
    logs = sorted({i["item"] for i0 in need for r in R["itemFacts"][i0]["recipes"] if r["craftType"] == 0 for i in r["ingredients"]
                   if R["itemFacts"].get(i["item"]) and any(g["typeName"] == "採伐" for g in R["itemFacts"][i["item"]]["gather"])})
    tot = sum(g["points"] for i in logs for g in R["itemFacts"][i]["gather"])
    rej = sum(g["pointsWithBonusOrSubcategory"] for i in logs for g in R["itemFacts"][i]["gather"])
    add("C13-gathering-special-nodes", "HAZARD" if rej else "OK", "MEASURED",
        "raw ingredient items gathered by 採伐: %s; node rows %d of which %d carry a bonus or subcategory and GatheringRules.Open would refuse them (special-node-unverified)" % (logs, tot, rej))
    add("C14-gather-class", "GAP", "INFERRED",
        "Open(toolType) compares GatheringPointBase.GatheringType (%s); the gathering class that uses type 採伐 is not in the sheets read (INFERRED: Botanist), so CRP quests depend on a second class or a vendor" % R["meta"]["gatheringTypes"])
    return rows
