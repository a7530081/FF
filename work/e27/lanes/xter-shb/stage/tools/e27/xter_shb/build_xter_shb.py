"""E27 lane xter-shb: territory data the server needs to SERVE the Shadowbringers (5.0-5.55) territories, as new data files.

Writes (under --out, default = the repository root):
  data/original-client/travel/territories-xter-shb.json   TerritoryType travel flags (shape of travel/territories.json) + teleport-fee inputs
  data/territories/served-index-xter-shb.json             served-index rows (shape of data/territories/served-index.json), per bg
  data/original-client/spawns/<id>.json                   field monster datasets (shape of the ARR spawns files) for the open-field territories
  data/territories/xter-shb-coverage.json                 per-territory coverage / blockers (zone lines, aetherytes, weather, flight, spawns)
Sources (read only): local TC sheets (tools/job_audit/local_excel.py), the world evidence pack sqlite (Mappy observations), the existing data
files named in the output. Nothing is scanned or extracted; nothing in state/ is read except through the files named.
Run: python -I -B -X utf8 tools/e27/xter_shb/build_xter_shb.py [--root REPO] [--out DIR] [--scratch DIR]
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import math
import sqlite3
import sys
import tempfile
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--root", default=None)
ap.add_argument("--out", default=None)
ap.add_argument("--scratch", default=None)
args = ap.parse_args()
ROOT = Path(args.root).resolve() if args.root else Path(__file__).resolve().parents[3]
OUT = Path(args.out).resolve() if args.out else ROOT
SCRATCH = Path(args.scratch) if args.scratch else Path(tempfile.mkdtemp(prefix="xter_shb_"))
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "tools" / "job_audit"))
from local_excel import read_sheet  # noqa: E402

EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
PACK = ROOT / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence"
SRC_DIRS = [ROOT / "tools/territory/transport/schemas_src", ROOT / "tools/territory/npcs/schemas_src", ROOT / "tools/engine_route/travel_schemas",
            ROOT / "work/world-evidence-pack/v2/research_completion/combat_stats/repositories/xivdev__EXDSchema/source"]

# Territories of the Shadowbringers lanes (blk-npcs-shb unserved.json = union of the x-shb-1..4 lists) minus the four Heavensward rows
# (399 402 419 463, blk-npcs-hw) and the two Stormblood fields 612 / 621 (lane xter-sb owns their territory rows, served-index rows and spawn files).
FIELDS = [813, 814, 815, 816, 817, 818]
TOWNS = [819, 820]
OTHER = [821, 822, 823, 836, 837, 838, 842, 844, 845, 846, 847, 859, 860, 861, 862, 863, 864, 877, 880, 881, 884, 893, 898, 914, 916, 918, 922,
         931, 933, 938, 954, 932, 977]
LIST = FIELDS + TOWNS + [t for t in OTHER]
HW_EXCLUDED = [399, 402, 419, 463]


def expand(text):
    names, blocks, cur = [], [], None
    for line in text.splitlines():
        if line.startswith("  - name: "):
            cur = [line]; blocks.append(cur)
        elif cur is not None and line.startswith("   "):
            cur.append(line)
    for b in blocks:
        name = b[0][len("  - name: "):].strip()
        count = next((int(l.split(":")[1]) for l in b if l.startswith("    count:")), None)
        sub = [l.split(": ", 1)[1].strip() for l in b if l.startswith("      - name: ")]
        if count is None: names.append(name)
        elif sub: names += [f"{name}{k}_{s}" for k in range(count) for s in sub]
        else: names += [f"{name}{k}" for k in range(count)]
    return names


def read(sheet, named=True, **kw):
    schema = None
    src = next((d / f"{sheet}.yml" for d in SRC_DIRS if (d / f"{sheet}.yml").exists()), None) if named else None
    if src is not None:
        SCRATCH.mkdir(parents=True, exist_ok=True)
        (SCRATCH / f"{sheet}.yml").write_text("\n".join(f"  - name: {n}" for n in expand(src.read_text("utf-8"))) + "\n", "utf-8")
        schema = SCRATCH
    try:
        return read_sheet(EXD, sheet, schema, **kw)
    except ValueError as e:
        if "Schema mismatch" not in str(e): raise
        return read_sheet(EXD, sheet, None, **kw)


def dump(rel, obj):
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1 if "spawns" not in rel else None, separators=None if "spawns" not in rel else (",", ":")) + "\n", "utf-8", newline="\n")
    print("wrote", rel, p.stat().st_size)


TT = read("TerritoryType", named=False).rows
PN = read("PlaceName").rows
INTENDED = read("TerritoryIntendedUse").rows
TELEPO = read("TerritoryTypeTelepo").rows
AE = read("Aetheryte").rows
NAMES = read_sheet(EXD, "BNpcName", None, source_columns={0})
BASES = read_sheet(EXD, "BNpcBase", None)


def pn(i):
    return PN.get(i, {}).get("Name", "") if i else ""


def text(row, col):
    raw = row.get(col + "RawHex")
    return bytes.fromhex(raw).decode("utf-8", "replace") if raw is not None else row.get(col)


# ------------------------------------------------------------------ 1. territories (travel flags, same shape as travel/territories.json)
terr, fee = [], {}
for t in sorted(LIST):
    r = TT[t]
    iu = INTENDED.get(r.get("Column19", 0), {})
    terr.append({
        "territory": t, "name": pn(r.get("Column9")), "bgCode": r.get("Column0"), "map": r.get("Column10"), "intendedUse": r.get("Column19", 0),
        "mountAllowed": bool(r.get("Column33", False)), "mountColumn": "TerritoryType +0x3b bit4 (same column as travel/territories.json)",
        "mountSpeed": r.get("Column26", 0), "stealth": bool(r.get("Column32", False)), "enableRidePillion": bool(iu.get("EnableRidePillion")),
        "enableCompanion": bool(iu.get("EnableCompanion")), "enableReturn": bool(iu.get("EnableReturn")),
        "aetherCurrentCompFlgSet": r.get("Column25", 0), "exVersion": r.get("Column22", 0), "weatherRate": r.get("Column20", 0),
        "flyingAllowed": None, "flyingNote": "no TerritoryType column says 'flyable'; flight is the AetherCurrentCompFlgSet attunement of config/travel/flight.json (groups 13-18 for 813-818)",
        "divingAllowed": None, "divingNote": "GAP: no sheet column found",
        "label": "client-sheet (TerritoryType unnamed columns, TerritoryIntendedUse)"})
    if t in TELEPO:
        e = TELEPO[t]
        fee[str(t)] = {"x": e["X"], "y": e["Y"], "expansion": e["Expansion"], "relay": e["Relay"]}
dump("data/original-client/travel/territories-xter-shb.json", {
    "schema": 1, "kind": "territory-travel-flags", "status": "DATA ONLY; engineering check, nothing run in the client",
    "supplementTo": "data/original-client/travel/territories.json (same record shape; adds exVersion and weatherRate)",
    "counts": {"territories": len(terr), "mountAllowed": sum(t["mountAllowed"] for t in terr)},
    "teleportCostInputs": {"supplementTo": "aetherytes.json teleportCost.inputsPerTerritory (same shape; ClientTravel.Load reads x/y only)", "inputsPerTerritory": fee},
    "territories": terr})

# ------------------------------------------------------------------ 2. served-index rows (shape of data/territories/served-index.json)
served_old = json.loads((ROOT / "data/territories/served-index.json").read_text("utf-8"))["territories"]
def bg_key(row):
    path = row.get("Column1") or ""
    return path.split("/level/")[0].rsplit("/", 1)[-1] if "/level/" in path else path.rsplit("/", 1)[-1]


def bg_dir(row):
    path = row.get("Column1") or ""
    return path.split("/level/")[0] if "/level/" in path else path


bg_rows = collections.defaultdict(list)
for t, r in TT.items():
    if r.get("Column1"): bg_rows[bg_key(r)].append(t)       # the rule of tools/server/build_served_index.py (bg_name of the TerritoryType Bg path)
packs = {p.name for p in (ROOT / "state/conversion-cache/territories").glob("*")} if (ROOT / "state/conversion-cache/territories").exists() else set()
idx = {}
for t in sorted(LIST):
    bg = bg_key(TT[t])
    if bg in idx or bg in served_old: continue
    rows = sorted(bg_rows[bg])
    uses = {rid: TT[rid].get("Column19", 0) for rid in rows}
    path = bg_dir(TT[rows[0]])
    indoor_bg = "/evt/" in path or "/twn/" in path
    canonical, source = None, None
    for want in (0, 1):                                      # TOWN_USE, FIELD_USE
        pick = [r for r in rows if uses[r] == want]
        if pick: canonical, source = pick[0], "lowest TerritoryType row with intended use %d" % want; break
    if canonical is None and indoor_bg: canonical, source = rows[0], "lowest TerritoryType row of an evt/twn bg"
    if canonical is None: canonical, source = rows[0], "lowest TerritoryType row (not an open map)"
    use = uses[canonical]
    # what build_served_index.py would answer once the pack is baked
    if bg.endswith("fa"): intended, why = None, "solo-duty field variant (*fa): an instance"
    elif use == 0: intended, why = "town", None
    elif use == 1: intended, why = "field", None
    elif indoor_bg: intended, why = "indoor", None
    else: intended, why = None, "intended use %d: instance (dungeon/raid/trial/quest battle)" % use
    idx[bg] = {"territoryId": canonical, "canonicalSource": source, "intendedUse": use, "bgPath": path, "placeName": pn(TT[canonical].get("Column9")), "city": None,
               "served": None, "notServedReason": ("collision or scene markers not baked" if bg not in packs else "baked pack present: rerun tools/server/build_served_index.py"),
               "intendedServed": intended, "intendedNotServedReason": why, "siblings": rows, "siblingUses": {str(r): uses[r] for r in rows},
               "collision": False, "markers": False, "spawns": False, "music": False, "transports": False, "npcs": False, "npcAppearance": False, "unbuiltSheetRow": False}
dump("data/territories/served-index-xter-shb.json", {
    "schema": 1, "generatedBy": "tools/e27/xter_shb/build_xter_shb.py",
    "description": "Rows in the shape of data/territories/served-index.json for the Shadowbringers bgs the main index lacks. served stays null until the pack is baked "
                   "(collision + scene markers) and tools/server/build_served_index.py is rerun; intendedServed is the kind the authority would serve (field = intended use 1, "
                   "town = 0). The existing catalog skips a null served row without an issue line.",
    "sources": {"TerritoryType": "local TC sheet", "PlaceName": "local TC sheet", "packs": "state/conversion-cache/territories directory listing (read at build time)"},
    "territories": idx})

# ------------------------------------------------------------------ 3. field spawn datasets from Mappy observations
con = sqlite3.connect("file:%s?mode=ro" % (PACK / "world_evidence.sqlite").as_posix(), uri=True)
hunt = {r[0] for r in con.execute("select bnpc_name_id from records where dataset='hunt_mark_catalog'") if r[0]}
notorious = {r[0] for r in con.execute("select bnpc_name_id from records where dataset='client_notorious_monster_groups_tw'") if r[0]}
SRC_MAPPY = {"id": "teamcraft_mappy_live", "url": "https://us-central1-ffxivteamcraft.cloudfunctions.net/getMappyData", "pack": "world_evidence.sqlite dataset mappy_actor_observations",
             "sourceSha256": None}

# modal raw values of the existing ARR placements: the stated implementation_choice defaults for what Mappy cannot give
modal = {k: collections.Counter() for k in ("pop", "wander", "active", "sense", "range", "territory")}
ARR = [134, 135, 137, 138, 139, 140, 141, 145, 146, 147, 148, 152, 153, 154, 155, 156]      # the 16 Sapphire-layout files only (never our own output)
for f in [ROOT / ("data/original-client/spawns/%d.json" % i) for i in ARR]:
    d = json.loads(Path(f).read_text("utf-8"))
    for g in d["ambient"]:
        for p in g["points"]:
            a = p["aggroRaw"]
            modal["pop"][p["popIntervalRaw"]] += 1; modal["wander"][p["wanderingRangeRaw"]] += 1; modal["active"][a["activeType"]] += 1
            modal["sense"][tuple(a["sense"])] += 1; modal["range"][tuple(a["senseRange"])] += 1; modal["territory"][a["senseTerritoryRange"]] += 1
DEFAULT = {k: v.most_common(1)[0][0] for k, v in modal.items()}
DEFAULT_COUNTS = {k: v.most_common(3) for k, v in modal.items()}
print("ARR modal defaults", DEFAULT)

LEVEL_BAND = (55, 82)      # a field monster of the 4.x-5.x open fields; level 0 / 1-5 and 85-100 rows are not field placements (listed under separate)
MIN_SIGHTINGS = 3          # distinct sightings at the kept level before a pair becomes a placement group
DEDUP_M = 3.0              # sightings closer than this (same name/base/level) are one placement
CLUSTER_M = 15.0           # same rule as tools/original-client/build_spawns.py
ID_BASE = 3_900_000_000    # synthetic instance ids: ID_BASE + territory * 100000 + n  (layout ids are < 10^7; stays below 2^32)


def cluster(points):
    clusters = []
    for p in points:
        best, best_d = None, CLUSTER_M
        for c in clusters:
            d = math.dist(c["centroid"], p["pos"])
            if d <= best_d: best, best_d = c, d
        if best is None: clusters.append({"members": [p], "centroid": list(p["pos"])})
        else:
            best["members"].append(p)
            n = len(best["members"]); best["centroid"] = [sum(m["pos"][i] for m in best["members"]) / n for i in range(3)]
    return clusters


def r4(v): return round(v, 4)


def wrap(value, source, tier, **extra): return {"value": value, "source": source, "tier": tier, **extra}


spawn_summary = {}
for t in FIELDS:
    bg = bg_key(TT[t])
    obs = [json.loads(r[0]) for r in con.execute("select record_json from records where dataset='mappy_actor_observations' and territory_id=?", (t,))]
    hp_rows = [json.loads(r[0]) for r in con.execute("select record_json from records where dataset='stats_monster_hp_observations_community' and territory_id=?", (t,))]
    separate = collections.defaultdict(list)
    dropped = collections.Counter()
    keep = collections.defaultdict(list)
    for o in obs:
        nid, bid, lvl = o["bnpc_name_id"], o["bnpc_base_id"], o["actor_level_raw"]
        why = None
        if o["fate_id"]: why = "fate"
        elif o["duplicate_of"] or "exact_duplicate_observation" in o["quality_flags"]: why = "duplicate-observation"
        elif o["quality_flags"]: why = "quality-flag:" + ",".join(o["quality_flags"])
        elif not nid or nid not in NAMES.rows or not NAMES.rows[nid].get("Column0"): why = "no-BNpcName-text"
        elif bid not in BASES.rows: why = "no-BNpcBase-row"
        elif nid in hunt or nid in notorious: why = "hunt-mark"
        elif "衛兵" in NAMES.rows[nid]["Column0"] or "guard" in NAMES.rows[nid]["Column0"].lower(): why = "guard"
        elif not (LEVEL_BAND[0] <= lvl <= LEVEL_BAND[1]): why = "level-outside-field-band"
        if why:
            dropped[why] += 1
            separate[why].append({"observationId": o["observation_id"], "bnpcName": nid, "bnpcBase": bid, "level": lvl})
            continue
        keep[(nid, bid, lvl)].append(o)
    groups, sparse, n = [], [], 0
    pair_levels = collections.defaultdict(list)
    for (nid, bid, lvl), rs in sorted(keep.items()):
        pair_levels[(nid, bid)].append((lvl, rs))
    cluster_groups = []
    for (nid, bid), per_level in sorted(pair_levels.items()):
        tc = NAMES.rows[nid]["Column0"]
        points, used = [], []
        for lvl, rs in sorted(per_level, key=lambda x: x[0]):
            if len(rs) < MIN_SIGHTINGS:
                sparse.append({"bnpcName": nid, "tcName": tc, "bnpcBase": bid, "level": lvl, "sightings": len(rs), "reason": "fewer than %d sightings at this level" % MIN_SIGHTINGS})
                continue
            kept = []
            for o in sorted(rs, key=lambda o: o["observation_id"]):
                pos = [o["world_x"], o["world_y"], o["world_z"]]
                if any(math.dist(pos, q["pos"]) < DEDUP_M for q in kept): continue
                kept.append({"pos": pos, "o": o})
            used.append((lvl, rs, kept))
        if not used: continue
        cl_out = []
        allk = [k for _, _, ks in used for k in ks]
        for i, c in enumerate(sorted(cluster(allk), key=lambda q: -len(q["members"]))):
            cen = c["centroid"]
            cl_out.append({"clusterId": "obs:%d:%d:%d:%d" % (t, bid, nid, i), "centroid": [r4(v) for v in cen], "members": len(c["members"]),
                           "memberRadiusM": round(max(math.dist(cen, m["pos"]) for m in c["members"]), 2),
                           "levels": sorted({m["o"]["actor_level_raw"] for m in c["members"]}), "observationIds": [m["o"]["observation_id"] for m in c["members"]][:50]})
        cluster_groups.append({"groupKey": "obs:%d:%d:%d" % (t, nid, bid), "bnpcBase": wrap(bid, SRC_MAPPY["id"], "observation_cluster", rowInTcSheet=True),
                               "bnpcName": {"id": wrap(nid, SRC_MAPPY["id"], "observation_cluster"), "tcName": wrap(tc, "tc_sheet:BNpcName", "client_sheet")},
                               "levelsObserved": sorted({l for l, _, _ in used}), "rows": sum(len(rs) for _, rs, _ in used), "clusters": cl_out,
                               "note": "Observed positions only; not spawn anchors (Mappy records actors seen in view)."})
        pts = []
        for lvl, rs, ks in used:
            for k in ks:
                n += 1
                o = k["o"]
                pts.append({"instanceId": ID_BASE + t * 100000 + n, "position": [r4(v) for v in k["pos"]], "rotationRad": 0.0, "level": lvl,
                            "layer": "observed", "layerGroupId": 0, "wanderingRangeRaw": DEFAULT["wander"], "popIntervalRaw": DEFAULT["pop"], "nonpopRaw": 0,
                            "invalidRepopRaw": 0, "horizontalPopRangeRaw": 0.0,
                            "aggroRaw": {"activeType": DEFAULT["active"], "sense": list(DEFAULT["sense"]), "senseRange": list(DEFAULT["range"]), "senseRangeRate": 0.0,
                                         "senseTerritoryRange": DEFAULT["territory"]},
                            "moveAiRaw": 0, "normalAiRaw": 0, "behaviorTerritoryRangeRaw": 0, "serverPathId": 0,
                            "linkRaw": {"linkCountLimit": 0, "linkFamily": 0, "linkGroup": 0, "linkOverride": 0, "linkParent": 0, "linkRange": 0, "linkReply": 0},
                            "dropItemRaw": 0, "qualityFlags": ["synthetic-instance-id", "position-observed-not-anchor"],
                            "sourceRow": "mappy_actor_observations/" + o["observation_id"], "observationId": o["observation_id"]})
        hp_by_level = collections.defaultdict(list)
        for h in hp_rows:
            if int(h["bnpc_name_id"]) == nid and int(h["bnpc_base_id"]) == bid and int(h["fate_id"] or 0) == 0:
                hp_by_level[int(h["level"])].append(int(h["observed_max_hp"]))
        hp_val = [{"level": l, "distinctMaxHp": sorted(set(v)), "minMaxHp": min(v), "maxMaxHp": max(v), "records": len(v), "sourceFlags": []}
                  for l, v in sorted(hp_by_level.items()) if l in {x for x, _, _ in used} and all(0 < x < 2**31 for x in v)]
        groups.append({"groupKey": "%d.ambient.%d.%d" % (t, nid, bid), "bnpcBase": wrap(bid, SRC_MAPPY["id"], "observation_cluster", rowInTcSheet=True),
                       "bnpcName": {"id": wrap(nid, SRC_MAPPY["id"], "observation_cluster"), "tcName": wrap(tc, "tc_sheet:BNpcName", "client_sheet")},
                       "levelRange": wrap([min(l for l, _, _ in used), max(l for l, _, _ in used)], SRC_MAPPY["id"], "observation_cluster"), "count": len(pts),
                       "layers": ["observed"],
                       "interpreted": {"respawnSeconds": {"byRawValue": {str(DEFAULT["pop"]): len(pts)}, "tier": "implementation_choice", "rule": "popInterval default = modal ARR placement value, read as seconds"},
                                       "wanderRadiusM": {"byRawValue": {str(DEFAULT["wander"]): len(pts)}, "tier": "implementation_choice", "rule": "wanderingRange default = modal ARR value, metres around the observed position"},
                                       "aggro": {"byAssumedValue": {"passive" if DEFAULT["active"] == 1 else "sense": len(pts)}, "tier": "implementation_choice",
                                                 "rule": "no source for aggression: the modal ARR activeType/sense values are used"}},
                       "points": pts, "hp": {"value": hp_val or None, "levelsWithoutObservation": [l for l, _, _ in used if l not in {h['level'] for h in hp_val}], "source": "teamcraft_mappy_live (stats_monster_hp_observations_community)", "tier": "observation_cluster"},
                       "observedInMappy": {"rows": sum(len(rs) for _, rs, _ in used), "levels": sorted({l for l, _, _ in used}), "source": SRC_MAPPY["id"], "tier": "observation_cluster"}})
    doc = {"schemaVersion": 1, "tool": "tools/e27/xter_shb/build_xter_shb.py", "generated": "2026-12-13",
           "territory": {"territoryType": t, "bg": bg, "placeNameId": TT[t]["Column9"], "placeName": pn(TT[t]["Column9"]), "collisionBounds": None,
                         "collisionBoundsSource": "none: no baked collision pack for %s (state/conversion-cache/territories/%s absent); the server cannot place these until the pack is baked" % (bg, bg)},
           "status": "candidate-data; positions are Mappy sightings, every behaviour field is an implementation_choice default; nothing official; runtime_ready=false",
           "clientLayoutFinding": {"summary": "No client layout placements exist for field monsters (the 7.x client keeps them server side, docs/original-client-spawns.md section 1, MEASURED for the 16 ARR maps; not re-measured for %s). There is no legacy Sapphire layout for this territory (3.3 export), so ambient[] below is PROMOTED from observation clusters." % bg},
           "sources": {"teamcraft_mappy_live": SRC_MAPPY, "tc_sheets": "BNpcName column 0 (displayed name), BNpcBase row existence"},
           "fieldProvenance": {
               "ambient[].bnpcBase / bnpcName.id / points[].position / points[].level": {"source": "teamcraft_mappy_live", "tier": "observation_cluster", "note": "actor seen at this position and level; not a spawn anchor"},
               "ambient[].bnpcName.tcName": {"source": "tc_sheet:BNpcName column 0", "tier": "client_sheet"},
               "points[].instanceId": {"source": "synthetic", "tier": "implementation_choice", "note": "%d + territory*100000 + n; no layout instance id exists" % ID_BASE},
               "points[].rotationRad / wanderingRangeRaw / popIntervalRaw / aggroRaw / ...": {"source": "modal value of data/original-client/spawns/<ARR>.json ambient points", "tier": "implementation_choice", "defaults": {k: (list(v) if isinstance(v, tuple) else v) for k, v in DEFAULT.items()}},
               "ambient[] promotion": {"tier": "implementation_choice", "rule": "a (BNpcName, BNpcBase, level) with >= %d distinct sightings becomes an ambient group; sightings within %s m are one point; band %s; fate / duplicate / flagged / hunt-mark / guard rows excluded" % (MIN_SIGHTINGS, DEDUP_M, list(LEVEL_BAND))}},
           "ambient": groups, "candidateClusters": cluster_groups,
           "separate": {"excludedObservations": {k: {"count": len(v), "sample": v[:5]} for k, v in sorted(separate.items())}, "sparsePairs": sparse},
           "counts": {"ambientGroups": len(groups), "ambientPoints": n, "candidateClusterGroups": len(cluster_groups), "mappyRows": len(obs),
                      "excluded": dict(dropped), "sparsePairs": len(sparse),
                      "tiers": {"legacy_layout_candidate": 0, "observation_cluster": len(groups), "client_layout": 0, "implementation_choice": "interpreted/default values only"}}}
    dump("data/original-client/spawns/%d.json" % t, doc)
    spawn_summary[t] = {"groups": len(groups), "points": n, "excluded": dict(dropped), "sparse": len(sparse), "mappyRows": len(obs)}

# ------------------------------------------------------------------ 4. coverage (what exists where; blockers)
def load(rel):
    p = ROOT / rel
    return json.loads(p.read_text("utf-8")) if p.exists() else None

lane_travel = ROOT / "work/e27/lanes/blk-npcs-shb/stage/data/original-client/travel"
zl = (load("data/original-client/travel/zone-lines.json") or {"zoneLines": []})["zoneLines"]
zl_shb = json.loads((lane_travel / "zone-lines-shb.json").read_text("utf-8"))["zoneLines"] if (lane_travel / "zone-lines-shb.json").exists() else (load("data/original-client/travel/zone-lines-shb.json") or {"zoneLines": []})["zoneLines"]
ae_shb = json.loads((lane_travel / "aetherytes-shb.json").read_text("utf-8"))["aetherytes"] if (lane_travel / "aetherytes-shb.json").exists() else (load("data/original-client/travel/aetherytes-shb.json") or {"aetherytes": []})["aetherytes"]
weather = (load("data/original-client/weather/weather-rates.json") or {"territories": {}})["territories"]
flight = (load("config/travel/flight.json") or {"groups": []})["groups"]
fl_by_t = {tt["id"] if "id" in tt else tt["Id"]: g for g in flight for tt in (g.get("territories") or g.get("Territories"))}
cover = {}
for t in sorted(LIST):
    out_lines = [z for z in zl_shb + zl if z["territory"] == t]
    cover[str(t)] = {
        "name": pn(TT[t]["Column9"]), "bg": bg_key(TT[t]), "intendedUse": TT[t].get("Column19"), "kind": "field" if t in FIELDS else "town" if t in TOWNS else "other",
        "zoneLinesOut": [{"exit": z["exitInstanceId"], "to": z["destTerritory"], "exitType": z["exitType"]} for z in out_lines],
        "aetherytes": [a["aetheryteId"] for a in ae_shb if a["territory"] == t],
        "aetheryteSheetRows": sorted(i for i, r in AE.items() if r.get("Territory") == t),
        "weatherRate": TT[t].get("Column20"), "weatherEntries": len(weather.get(str(t), {}).get("entries", [])),
        "flightGroup": (fl_by_t.get(t) or {}).get("id", (fl_by_t.get(t) or {}).get("Id")),
        "spawns": spawn_summary.get(t),
        "blockers": ["no baked collision/marker pack for %s (served-index row is served:null)" % bg_key(TT[t])] if bg_key(TT[t]) not in packs else []}
dump("data/territories/xter-shb-coverage.json", {"schema": 1, "generatedBy": "tools/e27/xter_shb/build_xter_shb.py", "hwExcluded": HW_EXCLUDED,
                                                  "note": "zoneLinesOut counts lines of data/original-client/travel/zone-lines.json plus the blk-npcs-shb supplement when present; weather and flight are existing data (not re-emitted)",
                                                  "territories": cover})
print("spawn summary", json.dumps(spawn_summary, ensure_ascii=False))
