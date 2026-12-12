"""xter-sb builder: serving data for the Stormblood (4.0-4.56) territories.

usage: build_xter_sb.py <repo> <npcs_sb_root> <out_root> <scratch> [--arr-test]

  repo          the main tree (read only)
  npcs_sb_root  a tree holding the blk-npcs-sb outputs (data/original-client/travel/{zone-lines-sb,aetherytes-sb}.json); the lane stage or the applied repo
  out_root      the stage tree of the patch (only data/ and tools/ paths are written here)
  scratch       a scratch directory outside the repo (sheet schema expansion, nothing else)

Reads only: TC sheets (named_tables/exd), nj4h96 completed index (assets.sqlite + raw/lgb through sblayout.py), the world evidence pack tables,
data/ of the repo. Writes only under <out_root> and <scratch>.  --arr-test runs the row / cluster generators on ARR territories and
compares with the committed files (parity), writes nothing to <out_root>.
"""
import sys, os, json, math, gzip, hashlib, sqlite3, collections, importlib.util
from pathlib import Path

REPO = Path(sys.argv[1]).resolve(); NPCS_SB = Path(sys.argv[2]).resolve(); OUT = Path(sys.argv[3]).resolve(); SCR = Path(sys.argv[4]).resolve()
ARR_TEST = "--arr-test" in sys.argv
HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import sblayout as L

EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
PACK = REPO / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence"
SCR.mkdir(parents=True, exist_ok=True)

# the 47 SB territories blk-npcs-sb lists (its 50 minus the three it also lists for ARR/HW bgs: 144 292 399)
SB_SET = [403, 612, 613, 614, 620, 621, 622, 628, 634, 635, 639, 659, 665, 670, 671, 674, 679, 680, 681, 682, 683, 684, 685, 686, 687, 688,
          719, 727, 737, 738, 744, 757, 759, 769, 778, 786, 797, 829, 830, 1142, 1143, 1144, 1145, 1146, 1172, 1173, 1174]
SB_FIELDS = [612, 613, 614, 620, 621, 622]
FIELD_BG = {612: "g3f1", 613: "e3f1", 614: "e3f2", 620: "g3f2", 621: "g3f3", 622: "e3f3"}
INTENDED = {0: "town", 1: "overworld", 2: "inn", 3: "dungeon", 4: "variant-dungeon", 5: "gold-saucer", 6: "opening", 7: "bountiful-fields", 8: "raid", 9: "trial", 10: "wedding",
            13: "housing-outdoor", 14: "housing-indoor", 15: "raid-2", 16: "alliance-raid", 17: "event?", 18: "pvp?", 20: "island?", 21: "?", 22: "?", 23: "?", 28: "?", 29: "quest-battle?"}


def load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path)); m = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(Path(path).parent)); spec.loader.exec_module(m); sys.path.pop(0); return m


def jload(p):
    return json.loads(Path(p).read_text("utf-8-sig"))


def jdump(p, obj):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")


def r4(v):
    return round(float(v), 4)


TV = load_mod("tv_sheets", REPO / "tools/original-client/travel/_sheets.py")
TT = TV.read("TerritoryType", named=False).rows
PN = TV.read("PlaceName").rows
AE = TV.read("Aetheryte").rows
WARP = TV.read("Warp").rows
TELEPO = TV.read("TerritoryTypeTelepo").rows
IUSE = TV.read("TerritoryIntendedUse").rows
WARPC = TV.read("WarpCondition").rows
db = sqlite3.connect(L.SQLITE, uri=True)


def pn(i):
    return PN.get(i, {}).get("Name", "") if i else ""


def bgshort(t):
    return TT[t]["Column1"].rsplit("/level/", 1)[0].rsplit("/", 1)[1] if "/level/" in TT[t]["Column1"] else TT[t]["Column1"].rsplit("/", 1)[-1]


def bgdir(t):
    return "bg/" + TT[t]["Column1"].rsplit("/", 1)[0]


# ------------------------------------------------------------------------------------------------ 1. travel-flag rows (build_travel_data.py:253-265 row logic)
def travel_row(t):
    r = TT[t]
    iu = IUSE.get(r.get("Column19", 0), {})
    return {
        "territory": t, "name": pn(r.get("Column9")), "bgCode": r.get("Column0"), "map": r.get("Column10"), "intendedUse": r.get("Column19", 0),
        "mountAllowed": bool(r.get("Column33", False)), "mountColumn": "TerritoryType +0x3b bit4 (name Mount is EXDSchema REFERENCE; pattern fits: set in fields 134-156, clear in city-states 128-133)",
        "mountSpeed": r.get("Column26", 0), "stealth": bool(r.get("Column32", False)), "enableRidePillion": bool(iu.get("EnableRidePillion")),
        "enableCompanion": bool(iu.get("EnableCompanion")), "enableReturn": bool(iu.get("EnableReturn")), "aetherCurrentCompFlgSet": r.get("Column25", 0),
        "flyingAllowed": None, "flyingNote": ("no TerritoryType column says 'flyable'; this ExVersion 2 row names AetherCurrentCompFlgSet %d (%s); what the client checks to allow flight is UNKNOWN. See flight-sb.json and flight.json"
                                              % (r.get("Column25", 0), "a set of 9 currents in flight.json" if r.get("Column25", 0) else "no set: no aether current")) if r.get("Column22") == 2 else
                                             "no ARR TerritoryType column says 'flyable'; ARR zones all share AetherCurrentCompFlgSet row 19 (1 current); what the client checks to allow flight is UNKNOWN. See flight.json (mount flying conditions) - what the client checks is UNKNOWN",
        "divingAllowed": None, "divingNote": "GAP: no sheet column found; diving needs water volume with collision flag 0x800000/0x1000000 (docs/territory-pipeline.md) - not scanned here",
        "label": "client-sheet (TerritoryType unnamed columns, TerritoryIntendedUse)"}


if ARR_TEST:
    committed = {x["territory"]: x for x in jload(REPO / "data/original-client/travel/territories.json")["territories"]}
    bad = [t for t in committed if travel_row(t) != committed[t]]
    print("ARR parity travel rows: %d rows, %d differ %s" % (len(committed), len(bad), bad[:10]))

EX2 = sorted(t for t, r in TT.items() if r.get("Column22") == 2)

# ------------------------------------------------------------------------------------------------ inputs of the sibling lane (blk-npcs-sb)
ZL_SB = jload(NPCS_SB / "data/original-client/travel/zone-lines-sb.json")["zoneLines"]
AE_SB = jload(NPCS_SB / "data/original-client/travel/aetherytes-sb.json")["aetherytes"]
SB_SET_S = set(SB_SET)
AE_SB = [a for a in AE_SB if a["territory"] in SB_SET_S]
ZL_SB = [z for z in ZL_SB if z["territory"] in SB_SET_S or any(c in SB_SET_S for c in z["territoryCandidates"])]

# ------------------------------------------------------------------------------------------------ layout cache (raw LGB through the completed index)
_lay = {}


def layout(bgd):
    if bgd not in _lay:
        r = {}
        for f in ("planevent", "planmap", "planlive", "bg"):
            b, why = L.read_raw(db, "%s/%s.lgb" % (bgd, f))
            if b is None:
                r[f] = (None, why); continue
            try:
                r[f] = (L.parse(b), None)
            except Exception as e:                      # noqa: BLE001
                r[f] = (None, "parse error: %s" % e)
        pl = db.execute("select 1 from assets where game_path=?", ("%s/planner.lgb" % bgd,)).fetchone()
        r["planner"] = (None, "listed in the index" if pl else "not in the completed index")
        _lay[bgd] = r
    return _lay[bgd]


def pops_of(bgd):
    out = []
    for f in ("planevent", "planmap", "planlive"):
        layers, _ = layout(bgd)[f]
        for l in layers or []:
            for i in l["instances"]:
                if i["type"] == "PopRange":
                    m = L.rot_matrix(i["rot"], i["scale"], i["pos"])
                    out.append({"instanceId": i["id"], "layer": l["name"], "layerSets": l["layerSets"], "file": f, "position": [r4(x) for x in i["pos"]],
                                "facing": round(math.atan2(m[8], m[10]), 4)})
    return out


# ------------------------------------------------------------------------------------------------ 2. supplement entries (lane-world-data build_territories.build)
sys.path.insert(0, str(REPO / "work/lane-world-data/tools"))
import sh as _sh                                         # noqa: E402  (named sheet reader of lane-world-data)
_sh.S.EXPANDED = SCR / "schemas_expanded"; _sh.S.EXPANDED.mkdir(parents=True, exist_ok=True)
_sh.S.SRC = REPO / "tools/territory/npcs/schemas_src"
bt = load_mod("build_territories_lwd", REPO / "work/lane-world-data/tools/build_territories.py")   # no main guard side effects: only defs + sheet reads


def sb_markers(bg_short):
    # synthetic scene-markers dict (popRanges only), built from the raw plan layouts; popType is not parsed by sblayout
    for t in SB_SET:
        if bgshort(t) == bg_short:
            return {"popRanges": [{"InstanceId": p["instanceId"], "layer": p["layer"], "layerSets": p["layerSets"], "nativeData": {}, "position": p["position"]}
                                  for p in pops_of(bgdir(t))]}
    return None


bt.markers = sb_markers
bt.coll_bounds = lambda bg: None
zl_by_bg = collections.defaultdict(list)
for z in ZL_SB:
    zl_by_bg[z["bg"]].append({"exitInstanceId": z["exitInstanceId"], "layerSets": z["layerSets"], "position": z["position"], "scale": z["scale"], "destTerritory": z["destTerritory"],
                              "destTerritoryName": z["destTerritoryName"], "destInstanceId": z["destInstanceId"], "destPosition": z["destPosition"], "destFacing": z["destFacing"],
                              "runningDirection": z.get("runningDirection")})
bt.zl_by_bg = zl_by_bg
npc_have = {t for t in SB_SET if (NPCS_SB / ("data/original-client/npcs/%d.json" % t)).exists() or (REPO / ("data/original-client/npcs/%d.json" % t)).exists()}

INSTANCE_USES = {3, 4, 8, 9, 15, 16, 29, 10, 17, 18, 20, 21, 22, 23, 28, 33, 41, 46, 31, 12}


def expected_kind(t):
    """build_served_index.py rule applied as if the pack were baked (collision/markers present)."""
    use = TT[t]["Column19"]; bg = bgshort(t)
    indoor_bg = ("/evt/" in TT[t]["Column1"]) or ("/twn/" in TT[t]["Column1"])
    if bg.endswith("fa"):
        return None, "solo-duty field variant (*fa): an instance"
    if use == 0:
        return "town", None
    if use == 1:
        return "field", None
    if indoor_bg:
        return "indoor", None
    return None, "intended use %s: instance (dungeon/raid/trial/quest battle)" % use


entries = []
for t in SB_SET:
    e = bt.build(t)
    e["npcFile"] = t in npc_have
    # build() takes exits from zone-lines.json by bg; the sb zone lines are keyed by the same bg codes
    kind, why = expected_kind(t)
    e["served"]["expectedKindWhenBaked"] = {"kind": kind, "reason": why, "tag": "tools/server/build_served_index.py rule applied to this row as canonical or sibling (canonical row: see served-expected-sb.json)"}
    e["pack"] = {"conversionCache": False, "tag": "state/conversion-cache/territories has no %s folder (no collision.rcol, no scene/markers.json): the catalog cannot serve this row" % bgshort(t)}
    entries.append(e)

# ------------------------------------------------------------------------------------------------ 3. served-expected fragment (per bg)
rows_by_bg = collections.defaultdict(list)
for t, r in TT.items():
    rows_by_bg[bgshort(t)].append(t)
served = {}
for bg in sorted({bgshort(t) for t in SB_SET}):
    rows = sorted(rows_by_bg[bg])
    uses = {r: TT[r]["Column19"] for r in rows}
    canonical, source = None, None
    for want in (0, 1):
        pick = [r for r in rows if uses[r] == want]
        if pick:
            canonical, source = pick[0], "lowest TerritoryType row with intended use %d" % want; break
    indoor = any(("/evt/" in TT[r]["Column1"]) or ("/twn/" in TT[r]["Column1"]) for r in rows[:1])
    if canonical is None and indoor:
        canonical, source = rows[0], "lowest TerritoryType row of an evt/twn bg"
    if canonical is None:
        canonical, source = rows[0], "lowest TerritoryType row (not an open map)"
    kind, why = expected_kind(canonical)
    served[bg] = {"territoryId": canonical, "canonicalSource": source, "intendedUse": uses[canonical], "bgPath": TT[canonical]["Column1"].split("/level/")[0], "placeName": pn(TT[canonical]["Column9"]),
                  "city": None, "served": None, "notServedReason": "collision or scene markers not baked", "expectedServedWhenBaked": kind, "expectedNotServedReason": why,
                  "siblings": rows, "siblingUses": {str(r): uses[r] for r in rows}, "collision": False, "markers": False}
served_doc = {"schema": 1, "kind": "served-index-expected", "status": "DATA ONLY. Not merged into data/territories/served-index.json (that file is generated from baked packs by tools/server/build_served_index.py and would regenerate without these rows). Records what the rule yields for the SB bgs once their packs exist.",
              "territories": served}

# ------------------------------------------------------------------------------------------------ 4. travel rows file
rows_doc = {"schema": 1, "kind": "territory-travel-flags", "status": "DATA ONLY", "note": "Same record schema as travel/territories.json for the 170 TerritoryType rows of ExVersion 2 (4.0-4.56). New file; merge into territories.json by `territory` (rows 612 613 614 620 621 622 are the same rows c5-sb-currents HOOKS H1 asks for).",
            "counts": {"territories": len(EX2), "mountAllowed": sum(travel_row(t)["mountAllowed"] for t in EX2)}, "territories": [travel_row(t) for t in EX2]}

# ------------------------------------------------------------------------------------------------ 5. travel-index fragment (TravelBook shape) + aethernet
tele_ae = []
groups = collections.defaultdict(list)
for a in AE_SB:
    if a["aethernetGroup"]:
        groups[a["aethernetGroup"]].append(a["aetheryteId"])
for a in AE_SB:
    if a["kind"] != "aetheryte":
        continue
    tele_ae.append({"aetheryteId": a["aetheryteId"], "name": a["name"], "territoryId": a["territory"],
                    "pops": [{"popRangeId": l["levelId"], "position": l["position"]} for l in a["levels"] if l["position"]],
                    "marker": a["crystal"][0]["position"] if a["crystal"] else None, "source": "data/original-client/travel/aetherytes-sb.json (blk-npcs-sb)",
                    "requiredQuestId": a["requiredQuest"], "order": a["order"], "teleportListed": a["teleportListed"]})
telepo = {}
for t in SB_SET + [144]:
    r = TELEPO.get(t)
    if r and r["X"]:
        telepo[str(t)] = {"x": r["X"], "y": r["Y"]}
shards = [{"aetheryteId": a["aetheryteId"], "name": a["name"], "aethernetName": a["aethernetName"], "territoryId": a["territory"], "aethernetGroup": a["aethernetGroup"],
           "position": a["arrival"]["position"] if a["arrival"] else None, "invisible": a["invisible"]} for a in AE_SB if a["kind"] != "aetheryte"]
ti_doc = {"schema": 1, "kind": "travel-index-sb", "status": "DATA ONLY. Fragment in the shape of data/territories/travel-index.json (`aetherytes`, `telepo`, `warps`, `grants`); the .NET TravelBook.Load reads only that file, so the integrator appends these arrays (HOOKS).",
          "aetherytes": tele_ae, "telepo": telepo, "warps": [], "grants": [],
          "aethernet": {"groups": {str(k): sorted(v) for k, v in sorted(groups.items())},
                        "note": "AethernetGroup column of the Aetheryte sheet over the SB territories. Group ids 1-5 belong to ARR (aetherytes.json); 7 = Kugane (+ ruby sea / airship shards), 8 = Rhalgr's Reach (+ Fringes / Peaks shards), 9 = Doma Enclave (+ Yanxia shard). A group's teleport-listed member is its main aetheryte. Whether the client lists invisible shards is UNKNOWN (as aetherytes.json).",
                        "shards": shards}}

# ------------------------------------------------------------------------------------------------ 6. inbound Warp rows (Warp.TerritoryType = destination)
tdb = jload(REPO / "data/territories/travel-index.json")
holder = {w["warpRow"]: w for w in tdb["warps"]}
levelrows = {}
lj = REPO / "work/lane-world-data/build/level.json"
if lj.exists():
    for r in json.loads(lj.read_text("utf-8")):
        levelrows[r[0]] = r


def arrival(dest, pop):
    if not pop:
        return None, "Warp.PopRange is 0"
    bgd = bgdir(dest) if dest in TT else None
    if bgd:
        for p in pops_of(bgd):
            if p["instanceId"] == pop:
                return {"position": p["position"], "facing": p["facing"], "bg": bgshort(dest), "source": "client-layout (PopRange %s of the raw %s.lgb)" % (p["layer"], p["file"])}, None
    lr = levelrows.get(pop)
    if lr and lr[8] == dest:
        return {"position": [r4(lr[1]), r4(lr[2]), r4(lr[3])], "facing": r4(lr[4]), "bg": bgshort(dest) if dest in TT else None, "source": "sheet (Level row %d)" % pop}, None
    return None, "PopRange %d is in neither the raw plan layouts of territory %d nor the Level sheet cache" % (pop, dest)


inbound = []
for rid, w in sorted(WARP.items()):
    d = w.get("TerritoryType")
    if d not in SB_SET_S:
        continue
    arr, gap = arrival(d, w["PopRange"])
    c = WARPC.get(w["WarpCondition"], {})
    inbound.append({"warpRow": rid, "name": w["Name"] or None, "question": w["Question"] or None, "destTerritory": d, "destTerritoryName": pn(TT[d]["Column9"]),
                    "destPopRangeId": w["PopRange"], "arrival": arr, "gap": gap, "warpCondition": w["WarpCondition"], "warpConditionRow": c or None,
                    "inTravelIndexWarps": rid in holder, "sourceOfRowKnown": rid in holder,
                    "label": "client-sheet (Warp); arrival client-layout or sheet"})
zl_main = jload(REPO / "data/original-client/travel/zone-lines.json")["zoneLines"]
into_sb = [z for z in zl_main if z.get("destTerritory") in SB_SET_S]
inb_doc = {"schema": 1, "kind": "inbound-sb", "status": "DATA ONLY",
           "note": "Every Warp-sheet row whose destination (Warp.TerritoryType) is one of the SB territories, with the arrival resolved from the raw layouts. `sourceOfRowKnown` = the row already has a holder in data/territories/travel-index.json (departure placements are not part of this file; rows without a holder are OPEN). Zone lines of the existing zone-lines.json that enter SB: %d (MEASURED, list below)." % len(into_sb),
           "counts": {"rows": len(inbound), "withArrival": sum(1 for r in inbound if r["arrival"]), "gaps": sum(1 for r in inbound if not r["arrival"]), "knownHolder": sum(1 for r in inbound if r["sourceOfRowKnown"])},
           "zoneLinesIntoSbInExistingFile": [{"bg": z["bg"], "exitInstanceId": z["exitInstanceId"], "destTerritory": z["destTerritory"]} for z in into_sb],
           "warps": inbound}

# ------------------------------------------------------------------------------------------------ 7. flight
fl = jload(REPO / "data/original-client/travel/flight.json")
fe = jload(REPO / "data/original-client/travel/flight-e17.json")
sets_by_terr = {s["territory"]: s for s in fl["compFlgSets"] if s["territory"] in SB_SET_S or s["exVersion"] == 2}
cur_path = REPO / "data/original-client/e27-sb-currents/sb-currents.json"
flight_rows = []
for t in EX2:
    r = TT[t]
    sset = sets_by_terr.get(t)
    flight_rows.append({"territory": t, "name": pn(r["Column9"]), "intendedUse": r["Column19"], "mountAllowed": bool(r.get("Column33", False)), "aetherCurrentCompFlgSet": r.get("Column25", 0),
                        "compFlgSet": None if not sset else {"row": sset["compFlgSetRow"], "currents": [c["aetherCurrentRow"] for c in sset["currents"]],
                                                              "questCurrents": [c["quest"] for c in sset["currents"] if c["quest"]], "source": "data/original-client/travel/flight.json compFlgSets"},
                        "flightAllowedOriginal": None, "milestone": None,
                        "note": "no TerritoryType column says flyable (UNKNOWN as flight.json); a milestone exists only when a local sheet links one: none for these sets in flight-e17.json (its only milestone is set 19). The all-9-currents model is the INFERRED reference of c5-sb-currents (HOOKS H2), not asserted here." if sset else
                        "no AetherCurrentCompFlgSet (0): no current and no flight data for this row"})
fl_doc = {"schema": 1, "kind": "flight-sb", "status": "DATA ONLY; engineering check, nothing run in the client",
          "mountFlyingConditionsFromFlightJson": fl["mountFlyingConditions"], "setsInFlightE17": sorted(k for k, v in fe["sets"].items() if v["owner"] in SB_SET_S),
          "milestonesInFlightE17": sorted(fe["milestones"]), "territories": flight_rows}

# ------------------------------------------------------------------------------------------------ 8. weather check data (existing weather-rates.json is authoritative)
W = jload(REPO / "data/original-client/weather/weather-rates.json")["territories"]
weather_cover = {str(t): (str(t) in W) for t in SB_SET}

# ------------------------------------------------------------------------------------------------ 9. spawns
def rows_gz(table):
    with gzip.open(PACK / "tables" / (table + ".jsonl.gz"), "rt", encoding="utf-8") as h:
        return [json.loads(l) for l in h]


sys.path.insert(0, str(REPO / "tools/job_audit"))
from local_excel import read_sheet                       # noqa: E402
names = read_sheet(EXD, "BNpcName", source_columns={0})
bases = read_sheet(EXD, "BNpcBase")
mappy_all = rows_gz("mappy_actor_observations")
level_all = rows_gz("tw_client_placement_references")
hp_all = rows_gz("stats_monster_hp_context_groups_community")
hunt = {r["bnpc_name_id"]: r for r in rows_gz("hunt_mark_catalog") if r["bnpc_name_id"]}
MAPPY_DROP_FLAGS = {"level_nonpositive", "bnpc_name_zero", "bnpc_name_not_in_tw_named_catalog", "bnpc_base_zero", "bnpc_base_not_in_tw_catalog", "hp_nonpositive", "exact_duplicate_observation"}
CLUSTER_RADIUS_M = 15.0
TOOL = "xter-sb-spawns/2026-12-13.1"


def wrap(value, source, tier, **extra):
    return {"value": value, "source": source, "tier": tier, **extra}


def cluster(points):
    clusters = []
    for p in sorted(points, key=lambda q: (round(q["pos"][0], 1), round(q["pos"][2], 1), q["pos"][1])):
        best, best_d = None, CLUSTER_RADIUS_M
        for c in clusters:
            d = math.dist(c["centroid"], p["pos"])
            if d <= best_d:
                best, best_d = c, d
        if best is None:
            clusters.append({"members": [p], "centroid": list(p["pos"])})
        else:
            best["members"].append(p)
            n = len(best["members"])
            best["centroid"] = [sum(m["pos"][i] for m in best["members"]) / n for i in range(3)]
    return clusters


def hp_index_for(tid):
    idx = collections.defaultdict(list)
    for h in hp_all:
        if int(h["territory_id"]) == tid and int(h["fate_id"]) == 0:
            idx[(int(h["bnpc_base_id"]), int(h["bnpc_name_id"]), int(h["level"]))].append(h)
    return idx


def hp_for(idx, base, name, level_list):
    out, missing = [], []
    for lv in sorted(set(level_list)):
        groups = idx.get((base, name, lv), [])
        if not groups:
            missing.append(lv); continue
        distinct = sorted({int(v) for g in groups for v in json.loads(g["distinct_observed_max_hp"])})
        out.append({"level": lv, "distinctMaxHp": distinct, "minMaxHp": min(distinct), "maxMaxHp": max(distinct), "records": sum(int(g["observation_record_count"]) for g in groups),
                    "sourceFlags": sorted({f for g in groups for f in json.loads(g["quality_flags"])})})
    return {"value": out or None, "levelsWithoutObservation": missing, "source": "stats_monster_hp_context_groups_community", "tier": "observation_cluster"}


def spawn_docs(tid, bg, placename_id, placename, layout_finding):
    mappy = [r for r in mappy_all if r["territory_id"] == tid]
    levels = [r for r in level_all if r["territory_type_id"] == tid and r["object_type"] == 9]
    drop = collections.Counter(); kept, fate_rows = [], []
    for r in mappy:
        flags = set(r["quality_flags"])
        if r["fate_id"]:
            fate_rows.append(r); continue
        bad = flags & MAPPY_DROP_FLAGS
        if bad or r["duplicate_of"]:
            for f in (bad or {"duplicate_of"}):
                drop[f] += 1
            continue
        kept.append(r)
    pairs = collections.defaultdict(list)
    for r in kept:
        pairs[(r["bnpc_name_id"], r["bnpc_base_id"])].append(r)
    hp_idx = hp_index_for(tid)
    cand, hunts = [], []
    mismatch = 0
    for (name_id, base_id), rs in sorted(pairs.items()):
        tc = names.rows.get(name_id, {}).get("Column0")
        levels_seen = sorted({r["actor_level_raw"] for r in rs})
        hp_block = hp_for(hp_idx, base_id, name_id, levels_seen)
        if rs[0]["name_tw"] and tc and rs[0]["name_tw"] != tc:
            mismatch += 1
        common = {"bnpcBase": wrap(base_id, "teamcraft_mappy_live", "observation_cluster", rowInTcSheet=base_id in bases.rows),
                  "bnpcName": {"id": wrap(name_id, "teamcraft_mappy_live", "observation_cluster"), "tcName": wrap(tc, "tc_sheet:BNpcName", "client_sheet")},
                  "levelsObserved": levels_seen, "rows": len(rs)}
        if name_id in hunt:
            h = hunt[name_id]
            hunts.append({**common, "reason": "in hunt_mark_catalog (rank %s); elite-hunt marks are not ambient" % h["rank"], "huntSource": h["source_id"], "hp": hp_block})
            continue
        cl_out = []
        for i, c in enumerate(sorted(cluster([{"pos": [r["world_x"], r["world_y"], r["world_z"]], "row": r} for r in rs]), key=lambda q: -len(q["members"]))):
            mem = c["members"]; cen = c["centroid"]
            cl_out.append({"clusterId": "obs:%d:%d:%d:%d" % (tid, base_id, name_id, i), "centroid": [r4(v) for v in cen], "members": len(mem),
                           "memberRadiusM": round(max(math.dist(cen, m["pos"]) for m in mem), 2), "levels": sorted({m["row"]["actor_level_raw"] for m in mem}),
                           "levelMode": collections.Counter(m["row"]["actor_level_raw"] for m in mem).most_common(1)[0][0],
                           "observationIds": [m["row"]["observation_id"] for m in mem][:50]})
        cand.append({"groupKey": "obs:%d:%d:%d" % (tid, name_id, base_id), **common, "clusters": cl_out,
                     "wanderRadiusM": wrap(None, "teamcraft_mappy_live", "observation_cluster", note="no source"),
                     "respawnSeconds": wrap(None, "teamcraft_mappy_live", "observation_cluster", note="no source"),
                     "aggro": wrap(None, "teamcraft_mappy_live", "observation_cluster", note="no source"), "hp": hp_block,
                     "note": "Observed positions only; not spawn anchors (Mappy records actors seen in view)."})
    base_to_names = collections.defaultdict(set)
    for r in kept:
        base_to_names[r["bnpc_base_id"]].add(r["bnpc_name_id"])
    level_out = [{"levelRowId": lr["level_row_id"], "bnpcBase": wrap(lr["bnpc_base_id"], "tc_sheet:Level", "client_layout"),
                  "position": [r4(lr["world_x"]), r4(lr["world_y"]), r4(lr["world_z"])], "radius": lr["placement_radius_raw"], "yaw": lr["yaw_raw"], "mapId": lr["map_id"], "eventIdRaw": lr["event_id_raw"],
                  "bnpcName": {"id": None, "note": "Level rows carry no BNpcName"},
                  "sameBaseObservedAs": [{"nameId": n, "tcName": names.rows.get(n, {}).get("Column0")} for n in sorted(base_to_names.get(lr["bnpc_base_id"], []))]}
                 for lr in sorted(levels, key=lambda q: q["level_row_id"])]
    cc = sum(len(g["clusters"]) for g in cand)
    base = {"schemaVersion": 1, "tool": TOOL, "generated": "2026-12-13",
            "territory": {"territoryType": tid, "bg": bg, "placeNameId": placename_id, "placeName": placename},
            "status": "candidate-data; nothing is official; runtime_ready=false",
            "clientLayoutFinding": layout_finding,
            "sources": {"teamcraft_mappy_live": {"url": "https://us-central1-ffxivteamcraft.cloudfunctions.net/getMappyData", "sha256": mappy[0]["source_sha256"] if mappy else None,
                                                 "scope": "community observations; no version or time; positions are where actors were seen"},
                        "tc_sheet:Level": {"sheet": "Level (TC), via tables/tw_client_placement_references.jsonl.gz", "commit": level_all[0]["source_commit"] if level_all else None},
                        "tc_sheet:BNpcName": {"sheet": "BNpcName (TC) column 0, installed exd"},
                        "stats_monster_hp_context_groups_community": {"scope": "observed max HP per (territory, base, name, level); no sample count or patch stamp"},
                        "sapphire_33_reference": {"scope": "NOT USED: the old PS3-era export has no Stormblood zone (tw_territory_candidate_ids empty above 399: MEASURED over the 12683 rows)"}}}
    return base, cand, hunts, level_out, kept, fate_rows, dict(drop), mismatch, cc


SPAWN_DEFAULTS = {"activeType": 1, "sense": [2, 0], "senseRange": [10, 10], "senseTerritoryRange": 40, "popIntervalRaw": 60, "wanderingRangeRaw": 6}


def ambient_from_clusters(tid, cand):
    """Loader-shaped ambient groups (FieldWorld.OriginalSpawns.cs) from the observation clusters: one point per cluster."""
    amb, seq = [], 0
    for g in cand:
        pts = []
        for c in g["clusters"]:
            seq += 1
            pts.append({"instanceId": 2000000000 + tid * 10000 + seq, "position": c["centroid"], "rotationRad": 0.0, "level": c["levelMode"], "layer": "observation-cluster", "layerGroupId": 0,
                        "wanderingRangeRaw": SPAWN_DEFAULTS["wanderingRangeRaw"], "popIntervalRaw": SPAWN_DEFAULTS["popIntervalRaw"], "nonpopRaw": 0, "invalidRepopRaw": 0, "horizontalPopRangeRaw": 0.0,
                        "aggroRaw": {"activeType": SPAWN_DEFAULTS["activeType"], "sense": SPAWN_DEFAULTS["sense"], "senseRange": SPAWN_DEFAULTS["senseRange"], "senseRangeRate": 0.0,
                                     "senseTerritoryRange": SPAWN_DEFAULTS["senseTerritoryRange"]},
                        "moveAiRaw": 1, "normalAiRaw": 0, "behaviorTerritoryRangeRaw": 0, "serverPathId": 0, "dropItemRaw": 0, "qualityFlags": ["implementation_choice"],
                        "sourceCluster": c["clusterId"], "clusterMembers": c["members"], "levelsObserved": c["levels"]})
        lv = sorted({p["level"] for p in pts})
        amb.append({"groupKey": "%d.ambient.%d.%d" % (tid, g["bnpcName"]["id"]["value"], g["bnpcBase"]["value"]),
                    "bnpcBase": {**g["bnpcBase"]}, "bnpcName": {"id": {**g["bnpcName"]["id"]}, "tcName": {**g["bnpcName"]["tcName"]}},
                    "levelRange": wrap([lv[0], lv[-1]], "teamcraft_mappy_live", "observation_cluster"), "count": len(pts), "layers": ["observation-cluster"],
                    "interpreted": {"respawnSeconds": {"byRawValue": {str(SPAWN_DEFAULTS["popIntervalRaw"]): len(pts)}, "tier": "implementation_choice", "rule": "no source for Stormblood field monsters: ARR-typical 60 s"},
                                    "wanderRadiusM": {"byRawValue": {str(SPAWN_DEFAULTS["wanderingRangeRaw"]): len(pts)}, "tier": "implementation_choice", "rule": "no source: ARR-typical 6 m"},
                                    "aggro": {"byAssumedValue": {"passive": len(pts)}, "tier": "implementation_choice", "rule": "no source: passive (activeType 1), so nothing here is an aggro claim"}},
                    "points": pts, "hp": g["hp"], "observedInMappy": {"rows": g["rows"], "levels": g["levelsObserved"], "source": "teamcraft_mappy_live", "tier": "observation_cluster"}})
    return amb


def field_layout_finding(t):
    bgd = bgdir(t)
    lay = layout(bgd)
    per = {}
    bn = 0
    for f in ("bg", "planevent", "planmap", "planlive"):
        layers, why = lay[f]
        if layers is None:
            per[f] = why; continue
        n = sum(1 for l in layers for i in l["instances"] if i["type"] == "BattleNPC")
        bn += n
        per[f] = {"objects": sum(len(l["instances"]) for l in layers), "battleNpc": n}
    per["planner"] = lay["planner"][1]
    return {"battleNpcObjectsInLevelLgb": bn, "files": per,
            "summary": "No BattleNPC (type 9) instance in the raw bg/planevent/planmap/planlive layouts of the completed index; planner.lgb is %s. Ambient placement therefore has no client_layout tier here: the Sapphire export has no Stormblood zone, so only Level type-9 rows (no names), Mappy sightings and hunt candidates exist." % lay["planner"][1]}


spawn_out = {}
if ARR_TEST:
    for tid in (140, 141, 148):
        com = jload(REPO / ("data/original-client/spawns/%d.json" % tid))
        pid = com["territory"]["placeNameId"]
        base, cand, hunts, level_out, kept, fate_rows, drop, mismatch, cc = spawn_docs(tid, com["territory"]["bg"], pid, com["territory"]["placeName"], {})
        mine = {g["groupKey"]: g for g in cand}
        diff = [g["groupKey"] for g in com["candidateClusters"] if g["groupKey"] not in mine or [{k: v for k, v in c.items() if k != "levelMode"} for c in mine[g["groupKey"]]["clusters"]] != g["clusters"] or mine[g["groupKey"]]["hp"] != g["hp"]]
        hdiff = [g["bnpcName"]["id"]["value"] for g in com["separate"]["observedHuntMarks"] if g["bnpcName"]["id"]["value"] not in {h["bnpcName"]["id"]["value"] for h in hunts}]
        lv = {r["levelRowId"]: r for r in com["separate"]["levelSheet"]}
        ldiff = [k for k, r in lv.items() if k not in {x["levelRowId"] for x in level_out}]
        print("ARR parity spawns %d: %d committed candidate groups, %d differ %s; hunt marks missing %d; level rows missing %d" % (tid, len(com["candidateClusters"]), len(diff), diff[:3], len(hdiff), len(ldiff)))
else:
    for t in SB_FIELDS:
        bg = FIELD_BG[t]
        assert bgshort(t) == bg
        pid = TT[t]["Column9"]
        base, cand, hunts, level_out, kept, fate_rows, drop, mismatch, cc = spawn_docs(t, bg, pid, pn(pid), field_layout_finding(t))
        amb = ambient_from_clusters(t, cand)
        main = {**base, "fieldProvenance": {"ambient[]": {"state": "empty", "note": "EMPTY on purpose: FieldWorld.OriginalSpawns.cs stamps every ambient placement 'legacy_layout_candidate' (StatSource and template text, lines 99 and 108 of the file at HEAD) and the checker tiers it; clusters are sightings, not layout. The loader-shaped proposal is spawns-sb/%d.ambient.json." % t},
                                      "candidateClusters[]": {"source": "teamcraft_mappy_live", "tier": "observation_cluster", "note": "Greedy leader clusters (radius %.0f m, implementation_choice) of observed actor positions. Not spawn anchors; wander and respawn are null." % CLUSTER_RADIUS_M},
                                      "separate.levelSheet[]": {"source": "tc_sheet:Level", "tier": "client_layout", "note": "Level type 9 rows: client placement references with a BNpcBase and no name (not proof of a standing spawn)"}},
                "ambient": [], "candidateClusters": cand,
                "separate": {"legacyFate": [], "legacyQuest": [], "legacyGuard": [], "legacyTrainingDummy": [], "legacyOther": [], "ambientWithoutBnpcNameBinding": [],
                             "levelSheet": level_out, "observedHuntMarks": hunts, "observedPairsOnlyInSapphireNonAmbient": []},
                "counts": {"ambientGroups": 0, "ambientPoints": 0, "candidateClusterGroups": len(cand), "candidateClusters": cc,
                           "tiers": {"legacy_layout_candidate": 0, "observation_cluster": len(cand), "client_layout": 0, "implementation_choice": "only inside spawns-sb ambient proposals"},
                           "separate": {"legacyFate": 0, "legacyQuest": 0, "legacyGuard": 0, "legacyTrainingDummy": 0, "legacyOther": 0, "levelSheet": len(level_out), "observedHuntMarks": len(hunts),
                                        "observedPairsOnlyInSapphireNonAmbient": 0},
                           "mappy": {"rows": sum(1 for r in mappy_all if r["territory_id"] == t), "kept": len(kept), "fateRows": len(fate_rows), "droppedByFlag": drop, "keptRowNameTextDiffersFromTc": mismatch}}}
        prop = {**base, "status": "PROPOSAL ONLY, behind a switch (see HOOKS S1): loader-shaped ambient groups made from the observation clusters of the sibling file; positions are sightings (observation_cluster), respawn/wander/aggro/one-point-per-cluster/instance ids are implementation_choice.",
                "ambient": amb, "candidateClusters": [], "separate": {},
                "counts": {"ambientGroups": len(amb), "ambientPoints": sum(g["count"] for g in amb), "instanceIdRange": "2000000000 + territory*10000 + n (synthetic, below 2^31 and above every layout id, implementation_choice; no layout instance ids exist)"}}
        spawn_out[t] = (main, prop)

# ------------------------------------------------------------------------------------------------ write
if ARR_TEST:
    print("ARR test done")
    sys.exit(0)

D = OUT / "data/original-client"
jdump(D / "travel/territories-sb.json", rows_doc)
jdump(D / "territories-supplement-sb.json", {"schema": "original-client-territories-supplement/1", "status": "engineering data; nothing run in a client", "counts": {"territories": len(entries)},
                                              "note": "keyed by TerritoryType id; same record shape as territories-supplement.json (lane-world-data build_territories.build). Exits come from travel/zone-lines-sb.json (blk-npcs-sb), pop ranges from the raw plan layouts.", "territories": entries})
jdump(OUT / "data/territories/served-expected-sb.json", served_doc)
jdump(OUT / "data/territories/travel-index-sb.json", ti_doc)
jdump(D / "travel/inbound-sb.json", inb_doc)
jdump(D / "travel/flight-sb.json", fl_doc)
for t, (main, prop) in spawn_out.items():
    jdump(D / ("spawns-sb/%d.json" % t), main)
    jdump(D / ("spawns-sb/%d.ambient.json" % t), prop)
summary = {"schema": 1, "kind": "xter-sb-summary", "territories": len(SB_SET), "ex2Rows": len(EX2), "fields": SB_FIELDS, "weatherCoveredInWeatherRates": weather_cover,
           "spawns": {str(t): {"candidateGroups": m["counts"]["candidateClusterGroups"], "clusters": m["counts"]["candidateClusters"], "ambientProposalPoints": p["counts"]["ambientPoints"], "levelRows": len(m["separate"]["levelSheet"]),
                               "huntMarks": len(m["separate"]["observedHuntMarks"])} for t, (m, p) in spawn_out.items()},
           "inbound": inb_doc["counts"], "aetherytes": len(tele_ae), "shards": len(shards)}
jdump(D / "xter-sb-summary.json", summary)
print(json.dumps(summary, ensure_ascii=False))
