"""E27 lane doh-FSH: builds fsh-data.json = the 漁師 (FSH, ClassJob 18) class quests to Lv50 with the measured hand-over requirement of each
quest and where its items can come from, all from project data files + installed TC sheets (read-only).
run: python -I -B -X utf8 fsh_data.py [--root REPO] [--out PATH]
Labels in the output: MEASURED = read from a sheet row / data file named in the record; INFERRED / OPEN are written where they apply."""
import hashlib, json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
arg = lambda k, d: Path(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
REPO = arg('--root', Path(os.environ.get('E27_ROOT', HERE.parents[3])))
OUT = arg('--out', HERE / 'fsh-data.json')
sys.path.insert(0, str(REPO / 'tools/job_audit'))
from local_excel import read_sheet  # noqa: E402
HEADERS = {}
TC_ROOT = Path(os.environ.get("E27_TC") or REPO.resolve().parent / "FINAL FANTASY XIV TC")
DEFAULT_EXD = TC_ROOT / "素材提取/named_tables/exd"
DEFAULT_SCHEMA = TC_ROOT / "FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema"


def sheet_dirs():
    """E27_EXD / E27_SCHEMA override the default read-only install-folder locations (blank = default)."""
    return (Path(os.environ.get("E27_EXD", "").strip() or DEFAULT_EXD), Path(os.environ.get("E27_SCHEMA", "").strip() or DEFAULT_SCHEMA))


def table(name, keys, ids=None):
    """Same validation as work/codex/systems/crafting/extract.py: EXH sha256 vs the R10 schema header, physical offset/type per field."""
    ASSETS, SCHEMA = sheet_dirs()
    layout = json.loads((SCHEMA / (name + ".json")).read_bytes())
    h = hashlib.sha256((ASSETS / (name + ".exh")).read_bytes()).hexdigest()
    if h != layout["header_sha256"]:
        raise ValueError("EXH differs: " + name)
    fields = {f["name"]: f for f in layout["fields"] if f["name"] in keys}
    if fields.keys() != set(keys):
        raise ValueError((name, set(keys) - fields.keys()))
    sheet = read_sheet(ASSETS, name, row_ids=None if ids is None else set(ids), source_columns={f["original_index"] for f in fields.values()})
    phys = {c["sourceColumn"]: c for c in sheet.columns}
    mp = {}
    for k, f in fields.items():
        c = phys[f["original_index"]]
        if (c["offset"], c["type"]) != (f["original_offset"], f["original_type_code"]):
            raise ValueError((name, k))
        mp[k] = c["name"]
    HEADERS[name] = h
    return {i: {k: d[v] for k, v in mp.items()} for i, d in sheet.rows.items()}


def jload(p):
    return json.loads(Path(p).read_text("utf-8"))


QIDS = [66670, 66643, 66644, 66645, 66646, 66647, 66648, 66649, 66650, 66651, 66652, 66653, 66654]
# the Lv<=50 FSH chain by the project's own scope rule (work/quest-data/scope.py MAX_LEVEL=50) and Quest.ExVersion = 新生艾奧傑亞
EXCLUDED = [67621]   # 回歸故鄉 level 50 but expansion 蒼天伊修加爾德 (story record expansion.id 1)


def main():
    Q = {q: jload(REPO / f"data/story/quests/quests/{q}.json") for q in QIDS + EXCLUDED}
    S = {q: jload(REPO / f"data/story/scenes/{q}.json") for q in QIDS}
    chain = jload(REPO / "data/story/jobquests/FSH.json")
    cj = table("ClassJob", ["Name", "Abbreviation", "NameEnglish", "UnlockQuest", "StartingLevel", "DohDolJobIndex", "ClassJobCategory", "StartingTown"], {18})
    qs = table("Quest", ["ClassJobUnlock", "ClassJobCategory0", "ClassJobLevel[0]"], set(QIDS))
    rec = table("Recipe", ["CraftType", "ItemResult"])
    fs = table("FishingSpot", ["GatheringLevel", "FishingSpotCategory", "TerritoryType", "PlaceNameMain", "PlaceNameSub", "X", "Z", "Radius", "Rare", "PlaceName"] + [f"Item[{i}]" for i in range(10)])
    fp = table("FishParameter", ["Item", "GatheringItemLevel", "FishingSpot", "GatheringSubCategory", "IsHidden", "IsInLog"])
    gi = table("GatheringItem", ["Item", "GatheringItemLevel", "IsHidden"])
    ccat = table("ClassJobCategory", ["Name"], {1, 19, 32, 33})
    pn = table("PlaceName", ["Name"])
    shops = jload(REPO / "data/original-client/items/shops.json")["shops"]
    shop_of = {}
    for s in shops:
        sellers = sorted({(x["name"], x.get("title") or "", tuple(t["id"] for t in x.get("territories") or []) or tuple(t["territoryId"] for t in x.get("sceneTerritories") or []))
                          for x in s.get("sellers") or []})
        for it in s["items"]:
            shop_of.setdefault(it["item"], []).append({"shop": s["shop"], "price": it.get("price"), "sellerCount": len(s.get("sellers") or []),
                                                       "sellersSample": [{"name": n, "title": t, "territories": list(tr)} for n, t, tr in sellers[:3]]})
    # ---- per quest
    quests = {}
    allitems = set()
    for q in QIDS:
        d, sc = Q[q], S[q]
        defs = {k: v for k, v in sc["defines"].items()}
        params = {p["instruction"]: p["value"] for p in d["questParams"]}
        # trade rows: {1=RITEMn, 2=count, 3=hq, ...} under 'SEQ_x' and 'ACTORn' conditions of GetNpcTradeItemInfo (hook name differs in case on 66654)
        trades = []
        for hn in ("GetNpcTradeItemInfo", "getNpcTradeItemInfo"):
            for st in sc["hooks"].get(hn, {}).get("steps", []):
                m = re.search(r"\{1=\{1=(RITEM\d), 2=(\d+), 3=(true|false)", json.dumps(st.get("args"), ensure_ascii=False))
                if not m:
                    continue
                cond = st.get("condition") or ""
                seq = re.findall(r"p2 == (SEQ_\w+)", cond)
                seq = [s for s in seq if "not (p2 == %s)" % s not in cond]
                actor = re.findall(r"p3 == (ACTOR\d)", cond)
                aid = defs[actor[0]]["value"] if actor else None
                trades.append({"seq": 255 if seq == ["SEQ_FINISH"] else (int(seq[0][4:]) if seq else None), "seqToken": seq, "ritem": m.group(1), "item": params.get(m.group(1)),
                               "count": int(m.group(2)), "hqFlag": m.group(3), "npc": aid, "npcName": defs[actor[0]].get("name") if actor else None, "label": "MEASURED data/story/scenes/%d.json hooks.%s" % (q, hn)})
        # bait / fish ids in the journal Item macros (ff05 49 74656d ff 08 e38080 <ascii digits> 0103)
        jitems = []
        for j in d["text"]["journal"]:
            for m in re.finditer(r"e38080((?:3[0-9])+)0103", j.get("rawHex") or ""):
                jitems.append(int(bytes.fromhex(m.group(1)).decode()))
        allitems |= {p for k, p in params.items() if k.startswith("RITEM")} | set(jitems)
        for k in ("items", "optionalItems"):
            allitems |= {i["itemId"] for i in d["rewards"][k]}
        quests[str(q)] = {"name": d["name"], "native": d["nativeId"], "level": d["requirements"]["classJobLevel"], "previous": [p["id"] for p in d["requirements"]["previousQuests"]],
            "previousJoin": d["requirements"]["previousQuestJoinMeaning"], "sheetClassJobCategory0": qs[q]["ClassJobCategory0"], "sheetClassJobUnlock": qs[q]["ClassJobUnlock"],
            "issuer": d["issuer"] and {"id": d["issuer"]["id"], "name": d["issuer"]["name"], "territory": d["issuer"]["placement"]["territoryId"], "levelRow": d["issuer"]["placement"]["levelId"]},
            "target": d["target"] and {"id": d["target"]["id"], "name": d["target"]["name"]},
            "questParams": [(p["instruction"], p["value"]) for p in d["questParams"]],
            "ritem": {k: v for k, v in params.items() if k.startswith("RITEM")}, "trades": trades, "journalItems": jitems,
            "journal": [j["text"] for j in d["text"]["journal"]],
            "todos": [{"seq": t["completesSeq"], "text": t["text"], "targets": [x["name"] for x in t["targets"]], "territories": [l["territoryId"] for l in t["levelDetails"]]} for t in d["objectives"]["todos"]],
            "rewardGil": d["rewards"]["gil"], "expFactor": d["rewards"]["expFactor"],
            "rewardItems": [(i["itemId"], i["name"], i["count"]) for i in d["rewards"]["items"]],
            "optionalItems": [(i["itemId"], i["name"], i["count"]) for i in d["rewards"]["optionalItems"]],
            "cutscenes": d["cutscenes"], "sceneMapFile": (REPO / f"data/original-client/quests/scenes/{q}.json").exists(),
            "scenes": [s["scene"] for s in sc["scenes"]]}
    items = table("Item", ["Name", "StackSize"], allitems)
    by_result = {}
    for i, r in rec.items():
        if r["ItemResult"] > 0:
            by_result.setdefault(r["ItemResult"], []).append((i, r["CraftType"]))
    src = {}
    for it in sorted(allitems):
        spots = [{"spot": i, "level": s["GatheringLevel"], "territory": s["TerritoryType"], "place": pn.get(s["PlaceName"], {}).get("Name"), "slot": k}
                 for i, s in fs.items() for k in range(10) if s[f"Item[{k}]"] == it]
        src[str(it)] = {"name": items[it]["Name"],
                        "fishingSpotRows": [x for x in spots if x["territory"]],
                        "fishingSpotRowsWithTerritory0": [x for x in spots if not x["territory"]],   # empty-territory rows: listed, never used as a source
                        "fishParameterRows": [{"row": i, "gatheringItemLevel": v["GatheringItemLevel"], "fishingSpot": v["FishingSpot"], "hidden": v["IsHidden"], "inLog": v["IsInLog"]} for i, v in fp.items() if v["Item"] == it],
                        "gatheringItemRows": [g for g, v in gi.items() if v["Item"] == it],
                        "recipes": by_result.get(it, []), "gilShops": shop_of.get(it, [])}
    for q in quests.values():
        q["rewardItemNameOk"] = all(items[i[0]]["Name"] == i[1] for i in q["rewardItems"] + q["optionalItems"])
    data = {"schema": "doh-FSH-data/1", "generatedBy": "data/original-client/quests/e27-doh-FSH/fsh_data.py", "headers": HEADERS,
            "classJob": cj[18], "classJobCategories": {str(k): v["Name"] for k, v in ccat.items()},
            "scope": {"quests": QIDS, "excluded": [{"id": q, "name": Q[q]["name"], "level": Q[q]["requirements"]["classJobLevel"], "expansion": Q[q]["expansion"], "label": "MEASURED data/story/quests/quests/%d.json expansion" % q} for q in EXCLUDED]},
            "quests": quests, "itemNames": {str(i): items[i]["Name"] for i in sorted(allitems)}, "itemSources": src,
            "sheetCounts": {"FishingSpot": len(fs), "FishParameter": len(fp), "Recipe": len(rec), "recipeCraftTypes": sorted({v["CraftType"] for v in rec.values()}), "GatheringItem": len(gi)}}
    Path(OUT).write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("ok", OUT, "quests", len(quests), "items", len(allitems))


if __name__ == "__main__":
    main()
