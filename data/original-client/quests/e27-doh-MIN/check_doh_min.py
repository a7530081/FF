"""Lane doh-MIN checker (read-only). MIN 採掘師: guild join 65728 + class quests to Lv50 (66133..66182) + the Lv50 hand-off 67616.

Derives every fact in register.json / <id>.json from project data files (data/story/**, data/original-client/**) and, when the installed TC
sheets are reachable, from the sheets (ClassJob, Item, GatheringItem/PointBase/Point/Type, PlaceName, Recipe, CraftType, ENpcResident), and
fails when the register went stale. Labels: MEASURED = read from a file/sheet row by this script; INFERRED; OPEN.
Usage: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/quests/e27-doh-MIN/check_doh_min.py [--root DIR] [--no-sheets] [--json]
"""
import argparse, json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
QDIR = "data/original-client/quests"
MY = QDIR + "/e27-doh-MIN"
# Installed TC sheets (read only). Override: env E27_TC_TABLES (the exd folder) or env E27_TC (the TC install root); defaults to the sibling TC directory.
TC_ROOT = Path(os.environ.get("E27_TC") or HERE.parents[4] / "FINAL FANTASY XIV TC")
TABLES = Path(os.environ.get("E27_TC_TABLES") or TC_ROOT / '素材提取/named_tables/exd')
GUILD = 65728
CHAIN = [66133, 66135, 66136, 66138, 66139, 66140, 66141, 66142, 66179, 66180, 66181, 66182]
OUT_OF_RANGE = [67616]          # Lv50 Heavensward hand-off (not an ARR class quest <= 50 chain step, listed so the boundary is explicit)
IDS = [GUILD] + CHAIN + OUT_OF_RANGE
# column evidence: [original_index, original_offset, original_type_code] (R10 schema JSON used for names only; validated against the local EXH at run time)
COLS = json.loads('{"ClassJob":{"Name":[0,0,0],"Abbreviation":[1,4,0],"UnlockQuest":[42,24,7]},"Item":{"Name":[9,12,0],"StackSize":[20,116,7]},"GatheringItem":{"Item":[0,8,6],"GatheringItemLevel":[1,12,5],"IsHidden":[6,19,27]},"GatheringPointBase":{"GatheringType":[0,0,6],"GatheringLevel":[1,36,3],"Item[0]":[2,4,6],"Item[1]":[3,8,6],"Item[2]":[4,12,6],"Item[3]":[5,16,6],"Item[4]":[6,20,6],"Item[5]":[7,24,6],"Item[6]":[8,28,6],"Item[7]":[9,32,6]},"GatheringPoint":{"GatheringPointBase":[3,0,6],"TerritoryType":[7,8,5],"PlaceName":[8,10,5],"Type":[0,14,3],"Count":[4,16,3]},"GatheringType":{"Name":[0,0,0]},"PlaceName":{"Name":[0,0,0]},"CraftType":{"Name":[2,0,0]},"Recipe":{"CraftType":[1,12,6],"ItemResult":[4,16,6],"AmountResult":[5,88,3],"Ingredient[0]":[6,20,6],"Ingredient[1]":[8,24,6],"Ingredient[2]":[10,28,6],"Ingredient[3]":[12,32,6],"Ingredient[4]":[14,36,6],"Ingredient[5]":[16,40,6],"Ingredient[6]":[18,44,6],"Ingredient[7]":[20,48,6],"AmountIngredient[0]":[7,89,3],"AmountIngredient[1]":[9,90,3],"AmountIngredient[2]":[11,91,3],"AmountIngredient[3]":[13,92,3],"AmountIngredient[4]":[15,93,3],"AmountIngredient[5]":[17,94,3],"AmountIngredient[6]":[19,95,3],"AmountIngredient[7]":[21,96,3]}}')


def jload(p):
    with open(p, encoding="utf8") as f:
        return json.load(f)


def served_capabilities(root):
    """FrontServedCapabilities (ClientQuests.cs) and SUPPORTED_CAPABILITIES (event_flow.py) must agree; returns (set, notes)."""
    notes = []
    cs = (Path(root) / "src/Reimagined.Runs/ClientQuests.cs").read_text(encoding="utf8")
    m = re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>[^{]*\{([^}]*)\}", cs)
    a = set(re.findall(r'"([^"]+)"', m.group(1))) if m else set()
    py = (Path(root) / "work/original-client-run/event_flow.py").read_text(encoding="utf8")
    m = re.search(r"SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", py)
    b = set(re.findall(r"'([^']+)'", m.group(1))) if m else set()
    if not a or a != b:
        notes.append("served capability lists differ: ClientQuests.cs %s vs event_flow.py %s" % (sorted(a), sorted(b)))
    return a & b if (a and b) else (a or b), notes


# ------------------------------------------------------------------ project-data facts
def hand_over_qty(scn):
    t = json.dumps((scn.get("hooks") or {}).get("GetTodoArgs") or {}, ensure_ascii=False)
    m = re.search(r"GetNumOfItems\(RITEM0[^\"]*\"\}, (\d+)\]", t)
    return int(m.group(1)) if m else None


def trade_info(scn):
    scenes, mode = [], None
    for sc in scn.get("scenes", []):
        for st in sc.get("steps", []):
            if st.get("method") == "NpcTrade":
                scenes.append(sc["scene"])
                a = st.get("args") or []
                if a and isinstance(a[0], dict):
                    mode = a[0].get("define")
    return sorted(set(scenes)), mode


def npc(x):
    pl = x.get("placement") or {}
    return {"enpcBaseId": x["id"], "name": x["name"], "territoryId": pl.get("territoryId"), "levelRow": pl.get("levelId"), "position": pl.get("position")}


def facts(root, qid):
    root = Path(root)
    r = jload(root / ("data/story/quests/quests/%d.json" % qid))
    scn = jload(root / ("data/story/scenes/%d.json" % qid))
    smap = jload(root / "data/story/quests/scene-map.json")["quests"].get(str(qid))
    req = r["requirements"]
    params = {p["instruction"]: p["value"] for p in r.get("questParams", [])}
    ts, mode = trade_info(scn)
    f = {"questId": qid, "name": r["name"], "nativeId": r["nativeId"], "level": req["classJobLevel"],
         "genre": r["journal"]["genre"], "previous": [p["id"] for p in req["previousQuests"]],
         "previousJoin": req["previousQuestJoinMeaning"], "category": req["classJobCategory"], "classJobRequired": req["classJobRequired"],
         "issuer": npc(r["issuer"]), "target": npc(r["target"]),
         "rewards": {"gil": r["rewards"]["gil"], "expFactor": r["rewards"]["expFactor"],
                     "items": [{"itemId": i["itemId"], "name": i["name"], "count": i["count"]} for i in r["rewards"]["items"]],
                     "optionalItems": [{"itemId": i["itemId"], "name": i["name"], "count": i["count"]} for i in r["rewards"]["optionalItems"]],
                     "unlockParams": {k: v for k, v in params.items() if k.startswith(("UNLOCK_", "HOW_TO", "LOGMESSAGE", "GEARSET", "CLASSJOB"))}},
         "todos": [{"index": t["index"], "completesSeq": t["completesSeq"], "text": t["text"], "targets": [x["id"] for x in t["targets"]]} for t in r["objectives"]["todos"]],
         "ritem0": params.get("RITEM0"), "ritemQty": hand_over_qty(scn), "tradeScenes": ts, "tradeMode": mode,
         "eventItem0": params.get("ITEM0"), "sceneMap": smap,
         "journal": [j["text"] for j in (r["text"].get("journal") or []) if j["key"].startswith("SEQ_") and j["text"] != "空欄"]}
    return f


def classify(f, served, chain_status):
    """-> (capabilities needed, blockers, servable?)"""
    caps, blk = [], []
    if f["questId"] == GUILD:
        caps = ["guild-join"]
    elif f["tradeMode"] == "NPC_TRADE_INVENTORY_MODE_NORMAL":
        caps = ["hand-over", "inventory-item-hand-over", "inventory-item-count-todo", "gather-node"]
        blk.append(("inventory-hand-over", "the trade window hands over %s x%s from the bag (NpcTrade mode NORMAL, ToDo counter = GetNumOfItems(RITEM0)); the served hand-over (QuestRules.HandOver) neither checks nor removes bag items and only models event items" % (f["ritem0"], f["ritemQty"])))
        blk.append(("gather-node", "no served path produces the item: nodes need GatheringPoint placement + a gather loop (Codex gathering pack = rules only, no node instances); see gathering[]"))
    elif f["tradeMode"] == "NPC_TRADE_INVENTORY_MODE_EVENT":
        caps = ["hand-over"]
    else:
        caps = []   # plain talk/report steps need no capability (definitions-e25d: 65848 has none)
    for p in f["previous"]:
        if p not in chain_status and p not in IDS:
            blk.append(("previous-out-of-lane", "previous quest %d is outside this lane's data (not definition-modelled)" % p))
        elif p in chain_status and not chain_status[p]:
            blk.append(("previous-blocked", "previous quest %d is blocked" % p))
    return caps, blk


# ------------------------------------------------------------------ sheets
class Sheets:
    def __init__(self, root, enabled=True):
        self.ok = False
        self.reason = "disabled (--no-sheets)"
        if not enabled:
            return
        if not (TABLES / "Item.exh").exists():
            self.reason = "installed TC tables not found: %s" % TABLES
            return
        try:
            sys.path.insert(0, str(Path(root) / "tools/job_audit"))
            from local_excel import read_sheet
        except Exception as e:  # pragma: no cover
            self.reason = "local_excel import failed: %s" % e
            return
        self._read, self.root, self.cache, self.ok, self.reason = read_sheet, Path(root), {}, True, ""

    def table(self, name, keys, ids=None):
        key = (name, tuple(keys), None if ids is None else tuple(sorted(ids)))
        if key in self.cache:
            return self.cache[key]
        spec = COLS[name]
        sheet = self._read(TABLES, name, row_ids=set(ids) if ids is not None else None, source_columns={spec[k][0] for k in keys})
        phys = {c["sourceColumn"]: c for c in sheet.columns}
        mp = {}
        for k in keys:
            c = phys[spec[k][0]]
            if (c["offset"], c["type"]) != (spec[k][1], spec[k][2]):
                raise ValueError("column evidence mismatch %s.%s" % (name, k))
            mp[k] = c["name"]
        out = {i: {k: d[v] for k, v in mp.items()} for i, d in sheet.rows.items()}
        self.cache[key] = out
        return out

    def enpc(self, ids):
        sheet = self._read(TABLES, "ENpcResident", self.root / "tools/engine_route/town_schemas", row_ids=set(ids))
        return {i: d["Singular"] for i, d in sheet.rows.items()}


def gathering_for(sh, item_ids):
    """item id -> list of {gatherRow, itemLevelRow, hidden, base, type, typeName, baseLevel, points:[{id,territory,place,pointType,count}], templatePoints:int}"""
    gi = sh.table("GatheringItem", ["Item", "GatheringItemLevel", "IsHidden"])
    gb = sh.table("GatheringPointBase", ["GatheringType", "GatheringLevel"] + ["Item[%d]" % i for i in range(8)])
    gp = sh.table("GatheringPoint", ["GatheringPointBase", "TerritoryType", "PlaceName", "Type", "Count"])
    gt = sh.table("GatheringType", ["Name"])
    pn = sh.table("PlaceName", ["Name"])
    pts_of = {}
    for pid, v in gp.items():
        pts_of.setdefault(v["GatheringPointBase"], []).append(pid)
    out = {}
    for it in item_ids:
        rows = []
        for g in sorted(k for k, v in gi.items() if v["Item"] == it):
            for b in sorted(k for k, v in gb.items() if g in [v["Item[%d]" % i] for i in range(8)]):
                real = [p for p in sorted(pts_of.get(b, [])) if gp[p]["TerritoryType"] > 1]
                tmpl = [p for p in pts_of.get(b, []) if gp[p]["TerritoryType"] <= 1]
                rows.append({"gatherRow": g, "itemLevelRow": gi[g]["GatheringItemLevel"], "hidden": gi[g]["IsHidden"], "base": b,
                             "type": gb[b]["GatheringType"], "typeName": gt[gb[b]["GatheringType"]]["Name"], "baseLevel": gb[b]["GatheringLevel"],
                             "points": [{"id": p, "territory": gp[p]["TerritoryType"], "place": pn.get(gp[p]["PlaceName"], {}).get("Name"),
                                         "pointType": gp[p]["Type"], "count": gp[p]["Count"]} for p in real],
                             "templatePointRows": len(tmpl)})
        out[it] = rows
    return out


def sheet_facts(sh, fs):
    """MEASURED sheet facts for the lane: class, item names, gathering availability, recipe usage."""
    res = {"classJob": sh.table("ClassJob", ["Name", "Abbreviation", "UnlockQuest"], {16})[16]}
    ritems = sorted({f["ritem0"] for f in fs if f["ritem0"]})
    res["items"] = {i: d for i, d in sh.table("Item", ["Name", "StackSize"], set(ritems)).items()}
    res["gathering"] = gathering_for(sh, ritems)
    rc = sh.table("Recipe", ["CraftType", "ItemResult"] + ["Ingredient[%d]" % i for i in range(8)] + ["AmountIngredient[%d]" % i for i in range(8)])
    res["recipeUse"] = {i: {"asIngredient": sum(1 for r in rc.values() if any(r["Ingredient[%d]" % k] == i and r["AmountIngredient[%d]" % k] > 0 for k in range(8))),
                            "asResult": sum(1 for r in rc.values() if r["ItemResult"] == i)} for i in ritems}
    names = sh.enpc({x for f in fs for x in (f["issuer"]["enpcBaseId"], f["target"]["enpcBaseId"])})
    res["enpc"] = names
    return res


# ------------------------------------------------------------------ check
def check(root, use_sheets=True, register=None):
    root = Path(root)
    errors, notes = [], []
    served, n2 = served_capabilities(root)
    errors.extend(n2)
    notes += n2
    reg = register if register is not None else jload(HERE / "register.json")
    fs = {q: facts(root, q) for q in IDS}
    status = {}
    rq = {q["questId"]: q for q in reg["quests"]}
    if sorted(rq) != sorted(IDS):
        errors.append("register quest ids %s != lane ids %s" % (sorted(rq), sorted(IDS)))
        return errors, notes, []
    if sorted(reg.get("servedCapabilities", [])) != sorted(served):
        errors.append("register.servedCapabilities %s != code %s (regenerate)" % (reg.get("servedCapabilities"), sorted(served)))
    servable = []
    for q in IDS:
        f = fs[q]
        caps, blk = classify(f, served, status)
        ok = all(c in served for c in caps) and not blk
        status[q] = ok
        if q in OUT_OF_RANGE:
            blk.append(("out-of-range", "Lv50 Heavensward hand-off: previous 65964 and territory 418 are outside the ARR chain (jobquests/MIN.json runnable.category = %s)" % None))
            ok = False
        if ok:
            servable.append(q)
        r = rq[q]
        for k in ("name", "level", "previous", "previousJoin", "nativeId"):
            if r[k] != f[k]:
                errors.append("%d %s: register %r data %r" % (q, k, r[k], f[k]))
        for who in ("issuer", "target"):
            if r[who] != f[who]:
                errors.append("%d %s: register %r data %r" % (q, who, r[who], f[who]))
        if r["capabilitiesNeeded"] != caps:
            errors.append("%d capabilities: register %r derived %r" % (q, r["capabilitiesNeeded"], caps))
        if (r["status"] == "servable") != ok:
            errors.append("%d status %r but derived servable=%s" % (q, r["status"], ok))
        if r["status"] == "servable" and any(c not in served for c in r["capabilitiesNeeded"]):
            errors.append("%d marked servable with unserved capability" % q)
        ri = r.get("requiredItem")
        if f["ritem0"]:
            if not ri or ri["itemId"] != f["ritem0"] or ri["qty"] != f["ritemQty"]:
                errors.append("%d requiredItem: register %r data RITEM0 %r qty %r" % (q, ri, f["ritem0"], f["ritemQty"]))
        elif ri:
            errors.append("%d has requiredItem but the script has no RITEM0" % q)
        if r.get("rewards") != f["rewards"]:
            errors.append("%d rewards differ from data/story record" % q)
        df = r.get("definitionFile")
        if df:
            d = jload(HERE / df)
            if d["questId"] != q or d["issuer"]["enpcBaseId"] != f["issuer"]["enpcBaseId"] or d["receiver"]["enpcBaseId"] != f["target"]["enpcBaseId"]:
                errors.append("%d definition file disagrees with data" % q)
            if sorted(d["capabilities"]) != sorted(caps):
                errors.append("%d definition capabilities %r != %r" % (q, d["capabilities"], caps))
            if d.get("requiredItems") != ([ri] if ri else []):
                errors.append("%d definition requiredItems differ from register" % q)
            if (not ok) and "inert" not in d.get("status", ""):
                errors.append("%d blocked definition is not marked inert" % q)
    if sorted(reg.get("servable", [])) != sorted(servable):
        errors.append("register.servable %s != derived %s" % (reg.get("servable"), sorted(servable)))
    # not colliding with existing lists
    for name in ("playable.json", "definitions-e25d.json"):
        txt = (root / QDIR / name).read_text(encoding="utf8")
        for q in IDS:
            if re.search(r'"(?:questId|id)":\s*%d\b' % q, txt):
                notes.append("note: %d already present in %s" % (q, name))
    # items.json knows the items the lane hands over / rewards
    items = {r["id"]: r for r in jload(root / "data/original-client/items/items.json")["rows"]}
    for q in IDS:
        for it in [fs[q]["ritem0"]] + [i["itemId"] for i in fs[q]["rewards"]["items"]]:
            if it and it not in items:
                errors.append("%d item %s missing from data/original-client/items/items.json" % (q, it))
    sh = Sheets(root, use_sheets)
    if not sh.ok:
        notes.append("sheet checks SKIPPED: " + sh.reason)
    else:
        sf = sheet_facts(sh, [fs[q] for q in IDS])
        if reg["classJob"] != {"id": 16, "name": sf["classJob"]["Name"], "abbr": sf["classJob"]["Abbreviation"], "unlockQuest": sf["classJob"]["UnlockQuest"]}:
            errors.append("classJob: register %r sheet %r" % (reg["classJob"], sf["classJob"]))
        for q in IDS:
            r = rq[q]
            for who in ("issuer", "target"):
                nm = sf["enpc"].get(fs[q][who]["enpcBaseId"])
                if nm != fs[q][who]["name"]:
                    errors.append("%d %s ENpcResident sheet %r data %r" % (q, who, nm, fs[q][who]["name"]))
            ri = r.get("requiredItem")
            if ri:
                row = sf["items"].get(ri["itemId"])
                if not row or row["Name"] != ri["name"] or row["StackSize"] != ri["stackSize"]:
                    errors.append("%d item sheet %r register %r" % (q, row, ri))
                g = sf["gathering"][ri["itemId"]]
                if json.loads(json.dumps(g)) != r["gathering"]:
                    errors.append("%d gathering availability differs from the sheets" % q)
                if r["recipeUse"] != sf["recipeUse"][ri["itemId"]]:
                    errors.append("%d recipeUse differs from the Recipe sheet" % q)
    return errors, notes, servable


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(HERE.parents[3]))
    ap.add_argument("--no-sheets", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    errors, notes, servable = check(a.root, not a.no_sheets)
    if a.json:
        print(json.dumps({"errors": errors, "notes": notes, "servable": servable}, ensure_ascii=False, indent=1))
    else:
        for n in notes:
            print(n)
        print("servable quests:", servable or "none")
        print("errors: %d" % len(errors))
        for e in errors:
            print("  ERROR", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
