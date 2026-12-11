# Character creation data for the original-client lobby (docs/original-client-charamake.md).
# Reads the installed TC sheets (read-only) with tools/job_audit/local_excel.read_sheet and writes
# data/original-client/charamake-tc.json. No network, no writes outside data/original-client.
#   work\original-client-study\venv\Scripts\python.exe -B work\original-client-run\sheets\gen_charamake.py
# Column names: xivdev EXDSchema (copy in work/world-evidence-pack, read as data only) where the column count matches the
# TC header; otherwise unnamed physical columns, recorded with their source column numbers and INFERRED meanings.
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/job_audit"))
from local_excel import read_sheet  # noqa: E402

EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
EXDSCHEMA = ROOT / "work/world-evidence-pack/v2/research_completion/combat_stats/repositories/xivdev__EXDSchema/source"
EXPANDED = ROOT / "tools/territory/npcs/schemas_expanded"
OUT = ROOT / "data/original-client/charamake-tc.json"
TRAVEL = ROOT / "data/territories/travel-index.json"


def clean(r):
    return {k: v for k, v in r.items() if not k.endswith("RawHex")}


def named(name, ids=None, schema=EXDSCHEMA):
    return read_sheet(EXD, name, schema, row_ids=ids)


def unnamed(name, ids=None):
    return read_sheet(EXD, name, None, row_ids=ids)


def col(sheet, label):
    return next(c["sourceColumn"] for c in sheet.columns if c["name"] == label)


sources = {}


def note_sources(sheet):
    for s in sheet.sources:
        sources[Path(s["path"]).name] = {"bytes": s["bytes"], "sha256": s["sha256"]}


def weapon_model(u):
    return {"raw": u, "id": u & 0xFFFF, "base": (u >> 16) & 0xFFFF, "variant": (u >> 32) & 0xFFFF,
            "u64ForSpawn": u & 0xFFFFFFFFFFFF}


def gear_model(u):
    return {"raw": u, "id": u & 0xFFFF, "variant": (u >> 16) & 0xFF, "u32ForSpawn": (u & 0xFFFF) | (((u >> 16) & 0xFF) << 16)}


# ---------------------------------------------------------------- sheets
cmce = named("CharaMakeClassEquip"); note_sources(cmce)
starting_classes = sorted({r["Class"] for r in cmce.rows.values()})
cj = named("ClassJob"); note_sources(cj)
race = named("Race"); note_sources(race)
tribe = named("Tribe"); note_sources(tribe)
gd = named("GuardianDeity"); note_sources(gd)
town = unnamed("Town"); note_sources(town)
osd = unnamed("OpeningSystemDefine"); note_sources(osd)
err = unnamed("Error", {13001, 13004, 13006}); note_sources(err)
tt_all = unnamed("TerritoryType"); note_sources(tt_all)
aet = unnamed("Aetheryte"); note_sources(aet)

item_ids = set()
for k in starting_classes:
    item_ids.add(cj.rows[k]["ItemStartingWeapon"])
for r in race.rows.values():
    for key in ("RSEMBody", "RSEMHands", "RSEMLegs", "RSEMFeet", "RSEFBody", "RSEFHands", "RSEFLegs", "RSEFFeet"):
        if r[key]:
            item_ids.add(r[key])
for r in osd.rows.values():
    if r["Column0"].startswith("ITEM_"):
        item_ids.add(r["Column1"])
try:
    items = named("Item", item_ids, EXPANDED)
except ValueError:
    items = unnamed("Item", item_ids)
note_sources(items)


def item_rec(i, weapon):
    r = items.rows[i]
    return {"itemRow": i, "name": r["Name"], "EquipSlotCategory": r["EquipSlotCategory"],
            "ModelMain": weapon_model(r["ModelMain"]) if weapon else gear_model(r["ModelMain"]),
            "ModelSub": weapon_model(r["ModelSub"]) if weapon else gear_model(r["ModelSub"]), "LevelEquip": r["LevelEquip"]}


# ---------------------------------------------------------------- start city chain
# ClassJob.StartingTown -> Town row (name). TerritoryType rows whose Name ends with "_opening" are the first-entry areas;
# their physical column 5 holds an Aetheryte row (8/9/2), and that Aetheryte row's column 21 is the same Town id
# (INFERRED meanings, consistent for all three). Aetheryte column 16 = TerritoryType of the aetheryte (the served city),
# column 9 = its first pop range (matches data/territories/travel-index.json).
TT_NAME = 0; TT_AETHERYTE = 5
AE_POP1, AE_TERRITORY, AE_TOWN = 9, 16, 21
def tt_col(r, n):          # n = physical (data-offset order) column index, as local_excel names unnamed columns
    return r["Column%d" % n]
def ae_col(r, n):
    return r["Column%d" % n]
def src_of(sheet, n):
    return sheet.columns[n]["sourceColumn"]

travel = json.loads(TRAVEL.read_text("utf-8"))
pops = {}
for a in travel["aetherytes"]:
    for p in a.get("pops", []):
        pops[p["popRangeId"]] = (a["aetheryteId"], a["territoryId"], p["position"], a.get("source"))

towns = {}
for tid, trow in tt_all.rows.items():
    nm = tt_col(trow, TT_NAME)
    if not nm.endswith("_opening"):
        continue
    ae_id = tt_col(trow, TT_AETHERYTE)
    ar = aet.rows.get(ae_id)
    if not ar:
        continue
    town_id = ae_col(ar, AE_TOWN)
    pop = ae_col(ar, AE_POP1)
    p = pops.get(pop)
    towns[town_id] = {
        "town": town_id, "townName": town.rows[town_id]["Column0"],
        "openingTerritory": {"territoryType": tid, "name": nm, "bg": tt_col(trow, 1),
                             "source": "TerritoryType row %d physical columns 0 (Name) / 1 (Bg) / 5 (Aetheryte, INFERRED); source columns %d/%d/%d" % (
                                 tid, src_of(tt_all, 0), src_of(tt_all, 1), src_of(tt_all, TT_AETHERYTE)),
                             "served": False},
        "homeAetheryte": {"aetheryte": ae_id, "territoryType": ae_col(ar, AE_TERRITORY), "popRange": pop,
                          "position": p[2] if p else None, "positionSource": p[3] if p else None,
                          "source": "Aetheryte row %d physical columns 9 (first pop range), 16 (TerritoryType), 21 (Town) - meanings INFERRED; source columns %d/%d/%d" % (
                              ae_id, src_of(aet, AE_POP1), src_of(aet, AE_TERRITORY), src_of(aet, AE_TOWN))},
    }

# ---------------------------------------------------------------- classes
classes = {}
for k in starting_classes:
    r = cj.rows[k]
    pre = next(clean(v) for v in cmce.rows.values() if v["Class"] == k)
    t = r["StartingTown"]
    classes[str(k)] = {
        "classJob": k, "abbreviation": r["Abbreviation"], "name": r["Name"], "nameEnglish": r["NameEnglish"],
        "expArrayIndex": r["ExpArrayIndex"], "startingTown": t, "startingTownName": town.rows[t]["Column0"],
        "startingLevel": r["StartingLevel"],
        "weapon": item_rec(r["ItemStartingWeapon"], True),
        "offHand": None,
        "creationPreview": {"row": next(i for i, v in cmce.rows.items() if v["Class"] == k), **pre,
                            "use": "CharaMakeClassEquip: model ids the client's creation screen dresses the preview in (INFERRED); not the starter kit (GLA preview weapon %d != Item %d ModelMain)." % (
                                cmce.rows[0]["Weapon"], items.rows[cj.rows[1]["ItemStartingWeapon"]]["ModelMain"])},
        "sources": {"ItemStartingWeapon": "ClassJob row %d source column %d" % (k, col(cj, "ItemStartingWeapon")),
                    "StartingTown": "ClassJob row %d source column %d" % (k, col(cj, "StartingTown")),
                    "ExpArrayIndex": "ClassJob row %d source column %d" % (k, col(cj, "ExpArrayIndex")),
                    "offHand": "ClassJob source column %d (next to ItemStartingWeapon) is 0 for every starting class: no starting off-hand in the sheet" % (col(cj, "ItemStartingWeapon") + 1)},
    }

races = {}
for k, r in race.rows.items():
    if k == 0:
        continue
    races[str(k)] = {"race": k, "name": r["Masculine"], "tribes": [2 * k - 1, 2 * k], "expansion": r["ExPac"],
                     "starterClothes": {g: {slot: item_rec(r["RSE%s%s" % (g[0].upper(), slot)], False) for slot in ("Body", "Hands", "Legs", "Feet")}
                                        for g in ("male", "female")}}
tribes = {str(k): {"tribe": k, "name": v["Masculine"]} for k, v in tribe.rows.items() if k}
guardians = {str(k): v["Name"] for k, v in gd.rows.items() if k}
initial_items = {r["Column0"]: {"item": r["Column1"], "name": items.rows[r["Column1"]]["Name"] if r["Column1"] in items.rows else None}
                 for r in osd.rows.values() if r["Column0"].startswith("ITEM_")}

doc = {
    "tool": "work/original-client-run/sheets/gen_charamake.py",
    "sheetsRoot": "D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd (TC, read-only)",
    "schemaNames": "xivdev EXDSchema copy in work/world-evidence-pack (names only, read as data) for ClassJob, Race, Tribe, GuardianDeity, CharaMakeClassEquip; tools/territory/npcs/schemas_expanded for Item; others unnamed",
    "startingClasses": classes,
    "notCreatable": {"29": "ROG: not in CharaMakeClassEquip, ItemStartingWeapon 0, StartingTown 0"},
    "races": races, "tribes": tribes, "guardians": guardians,
    "towns": {str(k): v for k, v in sorted(towns.items()) if k in {c["startingTown"] for c in classes.values()}},
    "openingSystemDefineItems": {"rows": initial_items,
                                 "use": "OpeningSystemDefine names four initial rings; which one is granted is a choice in the opening (REFERENCE Kawari FIXME), so none is equipped at creation (gap)."},
    "errors": {str(k): v["Column0"] for k, v in err.rows.items()},
    "gearOrder": ["Head", "Body", "Hands", "Legs", "Feet", "Ears", "Neck", "Wrists", "RightRing", "LeftRing"],
    "sources": sources,
}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1), "utf-8")
print("wrote", OUT, "classes", [c["abbreviation"] for c in classes.values()], "towns", sorted(towns))
