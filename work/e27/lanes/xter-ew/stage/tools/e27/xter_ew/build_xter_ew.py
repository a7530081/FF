"""xter-ew: server-side territory data for the 曉月 (6.x) territories listed by lanes blk-npcs-ew and x-ew-1..4.

Writes NEW data files into <stage>/data/original-client/ew-territories/ (nothing in the repository tree is modified):
  served-index-ew.json   per bg, the record shape of data/territories/served-index.json (+ wouldServe, tied to the same classification rule)
  territories-ew.json    one record per TerritoryType: travel flags (shape of travel/territories.json) + weather + flight + aetheryte rows
                         + Warp rows + zone lines in/out (copied from lane blk-npcs-ew) + file presence
  spawns-ew/<id>.json    field monsters (schema of data/original-client/spawns/<id>.json: ambient[] loadable by ReadDatasetSpawns,
                         candidateClusters[], separate{}), built from Teamcraft Mappy observations (level, max HP) clustered, BNpcName
                         verbatim from the installed TC sheet, cross-checked against AkuTrack BattleNpc rows
Usage: python -I -B -X utf8 build_xter_ew.py <stage_dir> <scratch_dir>
All inputs are read-only. Labels: client-sheet / client-layout (read from the installed client tables) / observation_cluster (Mappy) /
implementation_choice (this lane's rule) / INFERRED.
"""
import sys, json, math, gzip, collections, hashlib, statistics
from pathlib import Path

ROOT = Path("D:/Download/remake")
stage = Path(sys.argv[1]).resolve()
scratch = Path(sys.argv[2]).resolve()
sys.path.insert(0, str(ROOT / "tools/original-client/travel"))
sys.path.insert(0, str(ROOT / "tools/job_audit"))
import _sheets as S  # noqa: E402
S.EXPANDED = scratch / "schemas"
from local_excel import read_sheet  # noqa: E402

PACK = ROOT / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence"
AKU = ROOT / "work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz"
TABLES = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
BLK = ROOT / "work/e27/lanes/blk-npcs-ew/stage/data/original-client"
OUT = stage / "data/original-client/ew-territories"
WANTED = [621, 635, 737, 813, 815, 817, 819, 820, 844, 952, 956, 957, 958, 959, 960, 961, 962, 963, 969, 970, 973, 974, 978, 987, 992, 995,
          997, 1010, 1011, 1012, 1013, 1014, 1024, 1026, 1027, 1028, 1029, 1030, 1031, 1050, 1056, 1057, 1070, 1071, 1077, 1078, 1089,
          1091, 1092, 1095, 1097, 1119, 1120, 1125, 1126, 1140, 1159, 1160, 1161, 1162, 1164, 1168, 1177, 1181, 1184]
TOOL = "xter-ew/2026-12-13.1"
CLUSTER_RADIUS_M = 15.0
MIN_CLUSTER_MEMBERS = 2
MAPPY_DROP_FLAGS = {"level_nonpositive", "bnpc_name_zero", "bnpc_name_not_in_tw_named_catalog", "bnpc_base_zero",
                    "bnpc_base_not_in_tw_catalog", "hp_nonpositive", "exact_duplicate_observation"}
# implementation_choice defaults (no EW source for any of them; medians/modes of the 17 ARR datasets, tools/original-client/build_spawns.py output)
DEFAULT_POP_INTERVAL_S = 60
DEFAULT_WANDER_M = 6
DEFAULT_ACTIVE_TYPE = 1   # reader: activeType 1 = passive
SYN_BASE = 900_000_000_000   # synthetic instance ids: SYN_BASE + territory * 1000 + cluster index (no LGB instance exists)


def r3(v):
    return round(float(v), 3)


def r4(v):
    return round(float(v), 4)


def wrap(value, source, tier, **extra):
    return {"value": value, "source": source, "tier": tier, **extra}


def jdump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


# ------------------------------------------------------------------ sheets
TT = S.read("TerritoryType", named=False).rows
PN = S.read("PlaceName").rows
AE = S.read("Aetheryte").rows
WARP = S.read("Warp").rows
INTENDED = S.read("TerritoryIntendedUse").rows
ACS = S.read("AetherCurrentCompFlgSet").rows
AC = S.read("AetherCurrent").rows
WR = S.read("WeatherRate").rows
WEATHER = S.read("Weather").rows


def pn(i):
    return PN.get(i, {}).get("Name", "") if i else ""


def bgname(path):
    return path.rsplit("/level/", 1)[0].rsplit("/", 1)[1] if "/level/" in path else path.rsplit("/", 1)[-1]


def bgdir(path):
    return path.split("/level/")[0] if "/level/" in path else path


rows_by_bg = collections.defaultdict(list)
for rid, row in TT.items():
    if row.get("Column1"):
        rows_by_bg[bgname(row["Column1"])].append(rid)
for v in rows_by_bg.values():
    v.sort()

weather_file = json.loads((ROOT / "data/original-client/weather/weather-rates.json").read_text("utf-8"))["territories"]
flight_e17 = json.loads((ROOT / "data/original-client/travel/flight-e17.json").read_text("utf-8"))
flight_main = json.loads((ROOT / "data/original-client/travel/flight.json").read_text("utf-8"))
zl_blk = json.loads((BLK / "travel/zone-lines-ew.json").read_text("utf-8"))["zoneLines"]
ae_blk = json.loads((BLK / "travel/aetherytes-ew.json").read_text("utf-8"))
ae_blk_by_id = {a["aetheryteId"]: a for a in ae_blk["aetherytes"]}
npc_blk = {t: (BLK / f"npcs/{t}.json").exists() for t in WANTED}
main_npc = {t: (ROOT / f"data/original-client/npcs/{t}.json").exists() for t in WANTED}
cache = ROOT / "state/conversion-cache/territories"


# ------------------------------------------------------------------ served-index-ew.json (one entry per bg of the wanted territories)
def classify(bg, rows):
    """Same rule as tools/server/build_served_index.py for an unbaked pack. Returns (canonical, source, use, would, reason)."""
    uses = {r: TT[r].get("Column19", 0) for r in rows}
    path = bgdir(TT[rows[0]]["Column1"])
    indoor_bg = "/evt/" in path or "/twn/" in path
    canonical, source = None, ""
    for want in (0, 1):
        pick = [r for r in rows if uses[r] == want]
        if pick:
            canonical, source = pick[0], f"lowest TerritoryType row with intended use {want}"
            break
    if canonical is None and indoor_bg:
        canonical, source = rows[0], "lowest TerritoryType row of an evt/twn bg"
    if canonical is None:
        canonical, source = rows[0], "lowest TerritoryType row (not an open map)"
    use = uses[canonical]
    if bg.endswith("fa"):
        would, reason = None, "solo-duty field variant (*fa): an instance"
    elif use == 0:
        would, reason = "town", None
    elif use == 1:
        would, reason = "field", None
    elif indoor_bg:
        would, reason = "indoor", None
    else:
        would, reason = None, f"intended use {use}: instance (dungeon/raid/trial/quest battle)"
    return canonical, source, use, would, reason


bgs = sorted({bgname(TT[t]["Column1"]) for t in WANTED})
served = {}
for bg in bgs:
    rows = rows_by_bg[bg]
    canonical, source, use, would, reason = classify(bg, rows)
    has_pack = (cache / bg / "collision/collision.rcol").exists() and (cache / bg / "scene/markers.json").exists()
    served[bg] = {
        "territoryId": canonical, "canonicalSource": source, "intendedUse": use, "bgPath": bgdir(TT[rows[0]]["Column1"]),
        "placeName": pn(TT[canonical].get("Column9")), "city": None,
        "served": would if has_pack else None,
        "notServedReason": None if has_pack and would else ("collision or scene markers not baked" if not has_pack else reason),
        "wouldServe": would, "wouldNotServeReason": reason,
        "siblings": rows, "siblingUses": {str(r): TT[r].get("Column19", 0) for r in rows},
        "wantedSiblings": [r for r in rows if r in WANTED],
        "collision": (cache / bg / "collision/collision.rcol").exists(), "markers": (cache / bg / "scene/markers.json").exists(),
        "spawns": False, "music": False, "transports": False,
        "npcs": any(npc_blk[r] for r in rows if r in npc_blk),
        "npcAppearance": False, "unbuiltSheetRow": False,
    }
jdump(OUT / "served-index-ew.json", {
    "schema": 1, "generatedBy": TOOL,
    "description": "Entries in the shape of data/territories/served-index.json for the bgs of the 曉月 territories; merge into its `territories` object (by bg) "
                   "AFTER the bg packs (collision.rcol + scene/markers.json) are baked into state/conversion-cache/territories, then rerun tools/server/build_served_index.py "
                   "which regenerates the same fields. `served` is null today (no pack) exactly as that tool writes it; `wouldServe` is the value it will write once the pack exists "
                   "(same rule: town = use 0, field = 1, indoor = evt/twn bg, else instance). Extra keys wantedSiblings/wouldServe/wouldNotServeReason are ignored by TerritoryCatalog.Load.",
    "sources": {"TerritoryType": "installed TC sheet (tools/original-client/travel/_sheets.py, unnamed columns: Column1 bg, Column9 PlaceName, Column19 intended use)",
                "PlaceName": "installed TC sheet", "packs": "state/conversion-cache/territories directory listing"},
    "counts": {"bgs": len(served), "wouldServeTown": sum(1 for e in served.values() if e["wouldServe"] == "town"),
               "wouldServeField": sum(1 for e in served.values() if e["wouldServe"] == "field"),
               "wouldServeIndoor": sum(1 for e in served.values() if e["wouldServe"] == "indoor"),
               "instances": sum(1 for e in served.values() if e["wouldServe"] is None), "withPack": sum(1 for e in served.values() if e["collision"] and e["markers"])},
    "territories": served})

# ------------------------------------------------------------------ territories-ew.json
ACS_BY_TERR = collections.defaultdict(list)
for sid, s in ACS.items():
    if s.get("Territory"):
        ACS_BY_TERR[s["Territory"]].append(sid)
e17_sets = {int(k): v for k, v in flight_e17["sets"].items()}
warp_by_t = collections.defaultdict(list)
for wid, w in sorted(WARP.items()):
    if w.get("TerritoryType"):
        warp_by_t[w["TerritoryType"]].append((wid, w))
ae_by_t = collections.defaultdict(list)
for aid, a in sorted(AE.items()):
    if a.get("Territory"):
        ae_by_t[a["Territory"]].append(aid)

records = []
for t in WANTED:
    r = TT[t]
    bg = bgname(r["Column1"])
    iu = INTENDED.get(r.get("Column19", 0), {})
    cs = r.get("Column25", 0)
    wrate = r.get("Column20", 0)
    wnote = weather_file.get(str(t))
    entries = []
    if wrate in WR:
        for i in range(8):
            if WR[wrate][f"Rate{i}"]:
                wid = WR[wrate][f"Weather{i}"]
                entries.append([wid, WR[wrate][f"Rate{i}"], WEATHER.get(wid, {}).get("Column0", WEATHER.get(wid, {}).get("Name", ""))])
    cum, acc = [], 0
    for e in entries:
        acc += e[1]
        cum.append([e[0], acc, e[2]])
    ex = {
        "territory": t, "name": pn(r.get("Column9")), "bgCode": r.get("Column0"), "bg": bg, "bgPath": bgdir(r["Column1"]), "map": r.get("Column10"),
        "intendedUse": r.get("Column19", 0), "exVersion": r.get("Column22", 0), "placeNameRegion": pn(r.get("Column7")),
        "canonicalOfBg": served[bg]["territoryId"] == t, "wouldServe": served[bg]["wouldServe"] if served[bg]["territoryId"] == t else None,
        "mountAllowed": bool(r.get("Column33", False)), "mountSpeed": r.get("Column26", 0), "stealth": bool(r.get("Column32", False)),
        "enableRidePillion": bool(iu.get("EnableRidePillion")), "enableCompanion": bool(iu.get("EnableCompanion")), "enableReturn": bool(iu.get("EnableReturn")),
        "aetherCurrentCompFlgSet": cs,
        "weather": {"weatherRateId": wrate, "entries": entries, "cumulativeEntries": cum, "inWeatherRatesJson": wnote is not None,
                    "equalsWeatherRatesJson": wnote is not None and [list(e) for e in wnote["entries"]] == [list(e) for e in cum] and wnote["weatherRate"] == wrate,
                    "label": "client-sheet (TerritoryType Column20 -> WeatherRate; same read as data/original-client/weather/weather-rates.json, which already holds this territory)"},
        "flight": None,
        "aetheryteRowOfTerritory": r.get("Column5", 0) if r.get("Column5", 0) > 0 else None,
        "aetherytes": [{"aetheryteId": a, "isAetheryte": bool(AE[a]["IsAetheryte"]), "aethernetGroup": AE[a]["AethernetGroup"], "order": AE[a]["Order"],
                        "invisible": bool(AE[a]["Invisible"]), "name": pn(AE[a]["PlaceName"]), "aethernetName": pn(AE[a]["AethernetName"]),
                        "arrival": (ae_blk_by_id.get(a) or {}).get("arrival"), "source": "client-sheet (Aetheryte); arrival from lane blk-npcs-ew aetherytes-ew.json"}
                       for a in ae_by_t.get(t, [])],
        "warps": [{"warpRow": wid, "name": w["Name"] or None, "popRange": w["PopRange"], "warpCondition": w["WarpCondition"], "warpLogic": w["WarpLogic"],
                   "arrival": None, "arrivalGap": "PopRange marker position not resolved by this lane (marker files of the destination bg are not in the repository)"}
                  for wid, w in warp_by_t.get(t, [])],
        "zoneLinesOut": [{k: z[k] for k in ("exitInstanceId", "destTerritory", "destTerritoryName", "destInstanceId", "returnInstanceId", "destPosition", "destFacing", "paired")}
                         for z in zl_blk if z["territory"] == t],
        "zoneLinesIn": [{"fromTerritory": z["territory"], "exitInstanceId": z["exitInstanceId"], "destInstanceId": z["destInstanceId"], "destPosition": z["destPosition"]}
                        for z in zl_blk if z["destTerritory"] == t],
        "files": {"npcsInMain": main_npc[t], "npcsInLaneBlkNpcsEw": npc_blk[t]},
        "label": "client-sheet (TerritoryType unnamed columns, TerritoryIntendedUse, Aetheryte, Warp, WeatherRate)"}
    sets = ACS_BY_TERR.get(t, [])
    if cs:
        row = ACS.get(cs)
        currents = [{"aetherCurrentRow": row[f"AetherCurrents{i}"], "quest": AC.get(row[f"AetherCurrents{i}"], {}).get("Quest")} for i in range(15) if row and row.get(f"AetherCurrents{i}")]
        ex["flight"] = {
            "compFlgSetRow": cs, "setTerritory": row.get("Territory") if row else None, "setNamesThisTerritory": bool(row) and row.get("Territory") == t,
            "currents": len(currents), "currentsWithQuest": sum(1 for c in currents if c["quest"]), "questIds": sorted({c["quest"] for c in currents if c["quest"]}),
            "mainFlightJsonHasSet": any(s["compFlgSetRow"] == cs for s in flight_main["compFlgSets"]),
            "e17SetTerritories": (e17_sets.get(cs) or {}).get("territories"),
            "flyingAllowed": None,
            "note": "what the client checks to allow flight is UNKNOWN (as travel/territories.json); the sheet data are the set row and its currents. Shared sets (e.g. 19) list several territories.",
            "label": "client-sheet (TerritoryType Column25 -> AetherCurrentCompFlgSet -> AetherCurrent)"}
    records.append(ex)
jdump(OUT / "territories-ew.json", {
    "schema": 1, "kind": "territory-travel-flags-ew", "status": "DATA ONLY; engineering check, nothing run in the client", "generatedBy": TOOL,
    "note": "Records extend the travel/territories.json shape (territory, name, bgCode, map, intendedUse, mountAllowed, ...). Merge by territory id or load beside it. Zone lines and aetheryte arrivals are copies of lane blk-npcs-ew data (client-layout); duplicates the integrator drops if it merges that lane's travel files instead.",
    "counts": {"territories": len(records), "weatherInJson": sum(1 for x in records if x["weather"]["inWeatherRatesJson"]),
               "weatherEqual": sum(1 for x in records if x["weather"]["equalsWeatherRatesJson"]), "withFlightSet": sum(1 for x in records if x["flight"]),
               "mountAllowed": sum(1 for x in records if x["mountAllowed"]), "withAetherytes": sum(1 for x in records if x["aetherytes"]),
               "withWarps": sum(1 for x in records if x["warps"]), "withZoneLinesOut": sum(1 for x in records if x["zoneLinesOut"])},
    "territories": records})

# ------------------------------------------------------------------ spawns-ew/<id>.json
names = read_sheet(TABLES, "BNpcName", source_columns={0})
bases = read_sheet(TABLES, "BNpcBase")
SPAWN_T = sorted(t for t in WANTED if TT[t].get("Column19") == 1 and served[bgname(TT[t]["Column1"])]["territoryId"] == t)


def jrows(path):
    with gzip.open(path, "rt", encoding="utf-8") as h:
        for line in h:
            yield json.loads(line)


mappy = collections.defaultdict(list)
for r in jrows(PACK / "tables/mappy_actor_observations.jsonl.gz"):
    if r["territory_id"] in SPAWN_T:
        mappy[r["territory_id"]].append(r)
aku = collections.defaultdict(list)
for r in jrows(AKU):
    if r["zone_id"] in SPAWN_T:
        aku[r["zone_id"]].append(r)
hunt = {r["bnpc_name_id"] for r in jrows(PACK / "tables/hunt_mark_catalog.jsonl.gz") if r["bnpc_name_id"]}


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


spawn_counts = {}
for t in SPAWN_T:
    bg = bgname(TT[t]["Column1"])
    drop = collections.Counter()
    kept, fate_rows, hunt_rows = [], [], []
    for r in mappy[t]:
        flags = set(r["quality_flags"])
        if r["fate_id"]:
            fate_rows.append(r)
            continue
        bad = flags & MAPPY_DROP_FLAGS
        if bad or r["duplicate_of"]:
            for f in (bad or {"duplicate_of"}):
                drop[f] += 1
            continue
        if r["bnpc_name_id"] in hunt:
            hunt_rows.append(r)
            continue
        kept.append(r)
    pairs = collections.defaultdict(list)
    for r in kept:
        pairs[(r["bnpc_name_id"], r["bnpc_base_id"])].append(r)
    aku_by_name = collections.defaultdict(list)
    for a in aku[t]:
        aku_by_name[(int(a["nid"]), int(a["base_id"]))].append(a)
    ambient, cands, unnamed = [], [], 0
    idx = 0
    for (name_id, base_id), rs in sorted(pairs.items(), key=lambda kv: (names.rows.get(kv[0][0], {}).get("Column0", ""), kv[0][1])):
        tc = names.rows.get(name_id, {}).get("Column0")
        if not tc:
            unnamed += 1
            continue
        akus = aku_by_name.get((name_id, base_id), [])
        clusters = cluster([{"pos": [r["world_x"], r["world_y"], r["world_z"]], "row": r} for r in rs])
        clusters.sort(key=lambda c: (-len(c["members"]), round(c["centroid"][0], 2), round(c["centroid"][2], 2)))
        hp_by_level = collections.defaultdict(set)
        for r in rs:
            if r["max_hp_observed_raw"] and r["max_hp_observed_raw"] > 0:
                hp_by_level[r["actor_level_raw"]].add(int(r["max_hp_observed_raw"]))
        hp_block = {"value": [{"level": lv, "distinctMaxHp": sorted(v), "minMaxHp": min(v), "maxMaxHp": max(v),
                               "records": sum(1 for r in rs if r["actor_level_raw"] == lv and r["max_hp_observed_raw"])} for lv, v in sorted(hp_by_level.items())] or None,
                    "levelsWithoutObservation": sorted({r["actor_level_raw"] for r in rs} - set(hp_by_level)), "source": "teamcraft_mappy_live max_hp_observed_raw",
                    "tier": "observation_cluster"}
        pts, cl_out = [], []
        for ci, c in enumerate(clusters):
            m = c["members"]
            cen = c["centroid"]
            radius = round(max(math.dist(cen, x["pos"]) for x in m), 2)
            lv_count = collections.Counter(x["row"]["actor_level_raw"] for x in m)
            level = sorted(lv_count.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
            near = min((math.dist([a["x"], a["y"], a["z"]], cen) for a in akus), default=None)
            cid = f"obs:{t}:{base_id}:{name_id}:{ci}"
            cl_out.append({"clusterId": cid, "centroid": [r4(v) for v in cen], "members": len(m), "memberRadiusM": radius,
                           "levels": sorted(lv_count), "observationIds": [x["row"]["observation_id"] for x in m][:50],
                           "akuTrackNearestM": None if near is None else round(near, 2)})
            if len(m) >= MIN_CLUSTER_MEMBERS:
                idx += 1
                pts.append({
                    "instanceId": SYN_BASE + t * 1000 + idx, "instanceIdKind": "synthetic (no LGB instance exists; cluster index)", "clusterId": cid,
                    "position": [r4(v) for v in cen], "rotationRad": 0.0, "level": level, "layer": f"obs:{t}", "layerGroupId": 0,
                    "wanderingRangeRaw": max(DEFAULT_WANDER_M, math.ceil(radius)), "popIntervalRaw": DEFAULT_POP_INTERVAL_S, "nonpopRaw": 0, "invalidRepopRaw": 0,
                    "horizontalPopRangeRaw": 0,
                    "aggroRaw": {"activeType": DEFAULT_ACTIVE_TYPE, "sense": [], "senseRange": [], "senseRangeRate": 0.0, "senseTerritoryRange": 0},
                    "moveAiRaw": 0, "normalAiRaw": 0, "behaviorTerritoryRangeRaw": 0, "serverPathId": 0, "linkRaw": 0, "dropItemRaw": 0,
                    "qualityFlags": ["synthetic_instance_id", "defaults_are_implementation_choice"], "sourceRow": None})
        key = f"{t}.ambient.{name_id}.{base_id}"
        entry_common = {"bnpcBase": wrap(base_id, "teamcraft_mappy_live", "observation_cluster", rowInTcSheet=base_id in bases.rows),
                        "bnpcName": {"id": wrap(name_id, "teamcraft_mappy_live", "observation_cluster"), "tcName": wrap(tc, "tc_sheet:BNpcName", "client_sheet")}}
        levels_seen = sorted({r["actor_level_raw"] for r in rs})
        cands.append({"groupKey": f"obs:{t}:{name_id}:{base_id}", **entry_common, "levelsObserved": levels_seen, "rows": len(rs), "clusters": cl_out,
                      "akuTrack": {"rows": len(akus), "note": "AkuTrack BattleNpc rows with the same (BNpcName, BNpcBase) in this territory (international build, unverified for TW 7.3)"},
                      "hp": hp_block, "note": "Observed positions only; not spawn anchors (Mappy records actors seen in view)."})
        if pts:
            ambient.append({
                "groupKey": key, **entry_common, "levelRange": wrap([min(p["level"] for p in pts), max(p["level"] for p in pts)], "teamcraft_mappy_live", "observation_cluster"),
                "count": len(pts), "layers": [f"obs:{t}"],
                "interpreted": {
                    "respawnSeconds": {"byAssumedValue": {str(DEFAULT_POP_INTERVAL_S): len(pts)}, "tier": "implementation_choice",
                                       "rule": "no EW source; median popInterval of the 17 ARR datasets (60 s), read as seconds"},
                    "wanderRadiusM": {"byAssumedValue": {"max(6, ceil(memberRadiusM))": len(pts)}, "tier": "implementation_choice",
                                      "rule": "6 m = mode of the ARR datasets, widened to the observed spread of the cluster"},
                    "aggro": {"byAssumedValue": {"passive": len(pts)}, "tier": "implementation_choice",
                              "rule": "no sense/active data for EW monsters in any local source; passive is the conservative default (OPEN: real aggro of each monster)"}},
                "points": pts, "hp": hp_block,
                "observedInMappy": {"rows": len(rs), "levels": levels_seen, "source": "teamcraft_mappy_live", "tier": "observation_cluster"}})
    n_pts = sum(len(g["points"]) for g in ambient)
    spawn_counts[t] = {"ambientGroups": len(ambient), "ambientPoints": n_pts, "candidatePairs": len(cands), "mappyRows": len(mappy[t]), "kept": len(kept),
                       "dropped": dict(drop), "fateRows": len(fate_rows), "huntRows": len(hunt_rows), "unnamedPairs": unnamed, "akuRows": len(aku[t])}
    jdump(OUT / f"spawns-ew/{t}.json", {
        "schemaVersion": 1, "tool": TOOL, "generated": "2026-12-13",
        "territory": {"territoryType": t, "bg": bg, "placeNameId": TT[t].get("Column9"), "placeName": pn(TT[t].get("Column9")),
                      "collisionBounds": None, "collisionBoundsSource": "no baked collision pack for this bg (state/conversion-cache/territories has none)"},
        "status": "candidate-data; nothing is official; runtime_ready=false; points are Mappy observation clusters, not spawn anchors",
        "clientLayoutFinding": "Level files of the installed client hold no ambient BattleNPC for field maps (docs/original-client-spawns.md section 1, measured for ARR maps 140/141/145); EW layouts not re-measured by this lane (OPEN).",
        "sources": {"teamcraft_mappy_live": "world evidence pack tables/mappy_actor_observations (level, max HP, position seen)",
                    "akutrack": "v5-objects AkuTrack BattleNpc rows (cross-check only: count and nearest distance)",
                    "tc_sheet:BNpcName": "installed TC sheet column 0, verbatim"},
        "fieldProvenance": {"ambient[].points[] position/level": {"source": "teamcraft_mappy_live", "tier": "observation_cluster", "note": "cluster centroid / most common observed level (15 m greedy leader clustering, >= 2 members)"},
                            "ambient[].points[] wandering/pop/aggro": {"tier": "implementation_choice"},
                            "ambient[].bnpcName.tcName": {"source": "tc_sheet:BNpcName column 0", "tier": "client_sheet"}},
        "ambient": ambient, "candidateClusters": cands,
        "separate": {"observedFateRows": len(fate_rows), "observedHuntMarkRows": len(hunt_rows), "droppedByQualityFlag": dict(drop)},
        "counts": spawn_counts[t]})

jdump(OUT / "spawns-ew/_summary.json", {"tool": TOOL, "territories": spawn_counts, "clusterRadiusM": CLUSTER_RADIUS_M, "minClusterMembers": MIN_CLUSTER_MEMBERS,
                                         "defaults": {"popIntervalS": DEFAULT_POP_INTERVAL_S, "wanderM": DEFAULT_WANDER_M, "activeType": DEFAULT_ACTIVE_TYPE}})
print("wrote", OUT, "territories", len(records), "bgs", len(served), "spawn fields", SPAWN_T)
for t, c in spawn_counts.items():
    print(t, c)
