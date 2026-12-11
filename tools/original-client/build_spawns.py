"""Field-monster spawn + basic AI parameter dataset for the original-client route (ARR open-world maps).

Inputs (all read-only):
  * world evidence pack (work/world-evidence-pack/...): sapphire_legacy_layouts, sapphire_legacy_patrol_points,
    mappy_actor_observations, tw_client_placement_references (Level sheet type 9), stats_monster_hp_context_groups_community,
    hunt_mark_catalog
  * installed TC sheets through tools/job_audit/local_excel.py (BNpcName column 0, BNpcBase)
  * this project's existing server spawn tables state/conversion-cache/territories/<bg>/spawns/spawns.json (comparison only)
  * data/original-client/spawns/_client-layout-audit.json (tools/original-client/audit_client_layout.py)
  * cached SceneBridge layers (client layer id/name match) and the baked collision bounds

Tiers (nothing is labelled official):
  client_layout            record read from the installed client level files (none exist for ambient field monsters)
  legacy_layout_candidate  raw value of the old PS3-era placement export (Sapphire @620aed1, README targets 3.3)
  observation_cluster      Teamcraft Mappy observations (positions as seen by players; not spawn anchors)
  implementation_choice    interpretation or default chosen by this project to make the server run
A fifth label, client_sheet, marks plain TC sheet lookups (BNpcName text, BNpcBase row existence); it says nothing about placement.

Run: python -I -B -X utf8 tools/original-client/build_spawns.py [territoryId ...]   (default: all 16 ARR field maps)
"""
from __future__ import annotations

import collections
import gzip
import hashlib
import json
import math
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/job_audit"))
from local_excel import read_sheet  # noqa: E402

PACK = ROOT / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence"
TABLES = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
OUT = ROOT / "data/original-client/spawns"
CACHE = ROOT / "state/conversion-cache/territories"
TOOL = "original-client-spawns/2026-12-06.1"
TERRITORIES = [134, 135, 137, 138, 139, 140, 141, 145, 146, 147, 148, 152, 153, 154, 155, 156]
BG = {134: "s1f1", 135: "s1f2", 137: "s1f3", 138: "s1f4", 139: "s1f5", 140: "w1f1", 141: "w1f2", 145: "w1f3", 146: "w1f4",
      147: "w1f5", 148: "f1f1", 152: "f1f2", 153: "f1f3", 154: "f1f4", 155: "r1f1", 156: "l1f1"}
CLUSTER_RADIUS_M = 15.0
MAPPY_DROP_FLAGS = {"level_nonpositive", "bnpc_name_zero", "bnpc_name_not_in_tw_named_catalog", "bnpc_base_zero",
                    "bnpc_base_not_in_tw_catalog", "hp_nonpositive", "exact_duplicate_observation"}
SENSE_NAMES = {0: "none", 1: "vision", 2: "hearing", 3: "presence", 4: "vitality", 5: "magic", 6: "ability", 7: "weaponskill", 8: "poison"}

SRC_SAP = "sapphire_33_reference"
SRC_MAPPY = "teamcraft_mappy_live"
SRC_LEVEL = "tc_sheet:Level"
SRC_SHEET = "tc_sheet"
SRC_HP = "stats_monster_hp_context_groups_community"

FIELD_PROVENANCE = {
    "ambient[].bnpcBase / points[].*raw": {"source": SRC_SAP, "tier": "legacy_layout_candidate",
                                         "note": "Old PS3-era placement export at Sapphire 620aed1 (README targets 3.3). Raw values; nothing here is verified for the installed 7.3 client."},
    "ambient[].bnpcName.id": {"source": SRC_SAP, "tier": "legacy_layout_candidate"},
    "ambient[].bnpcName.tcName": {"source": f"{SRC_SHEET}:BNpcName column 0 (installed TC exd)", "tier": "client_sheet"},
    "ambient[].points[].position / level / instanceId / wanderingRangeRaw / popIntervalRaw / nonpopRaw / aggroRaw / serverPathId": {
        "source": SRC_SAP, "tier": "legacy_layout_candidate"},
    "ambient[].points[].patrol": {"source": "sapphire_33_reference (paths)", "tier": "legacy_layout_candidate",
                                "note": "world = origin + relative control point, as computed by the pack from the same repository"},
    "ambient[].interpreted.*": {"source": "project rules named in each entry", "tier": "implementation_choice",
                              "note": "popInterval read as seconds, activeType 1 read as passive, SenseType names, wander radius read as metres. Sapphire's own hard-coded 20 s idle, 40 m leash and 75 degree cone are deliberately not adopted."},
    "ambient[].hp": {"source": SRC_HP, "tier": "observation_cluster",
                   "note": "Observed maximum HP (Mappy) per (territory, base, name, level, fate 0). No sample count or patch stamp in the source."},
    "candidateClusters[]": {"source": SRC_MAPPY, "tier": "observation_cluster",
                          "note": f"Greedy leader clusters (radius {CLUSTER_RADIUS_M} m, implementation_choice) of observed actor positions. Not spawn anchors; wander and respawn are null."},
    "separate.levelSheet[]": {"source": SRC_LEVEL, "tier": "client_layout",
                              "note": "Client Level sheet rows of type 9 (quest/event placements, Object = BNpcBase). Not LGB layout; never used to raise an ambient entry."},
    "separate.legacy*[]": {"source": SRC_SAP, "tier": "legacy_layout_candidate", "note": "FATE/quest/guard/dummy/other groups; not ambient."},
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(table: str):
    with gzip.open(PACK / "tables" / f"{table}.jsonl.gz", "rt", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle]


def categorize(layer: str) -> str:
    # same split as tools/territory/build_spawns.py (what the server spawns today)
    if layer.startswith("LVD_BNPC"):
        return "ambient"
    if layer.startswith("FATE"):
        return "fate"
    if layer.startswith(("QST", "QB")):
        return "quest"
    if layer.startswith("LVD_guard"):
        return "guard"
    if layer.startswith("LVD_kakashi"):
        return "training-dummy"
    return "other"


def dist2(a, b):
    return math.hypot(a[0] - b[0], a[2] - b[2])


def r4(v):
    return round(float(v), 4)


def wrap(value, source, tier, **extra):
    return {"value": value, "source": source, "tier": tier, **extra}


def pct(values, p):
    if not values:
        return None
    ordered = sorted(values)
    return round(ordered[min(len(ordered) - 1, int(p * len(ordered)))], 2)


def cluster(points):
    """Greedy leader clustering in 3D. points: list of dict(pos, ...). Returns list of lists."""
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


def main(argv):
    wanted = [int(a) for a in argv[1:]] or TERRITORIES
    OUT.mkdir(parents=True, exist_ok=True)
    names = read_sheet(TABLES, "BNpcName", source_columns={0})
    bases = read_sheet(TABLES, "BNpcBase")
    sheet_sources = {s["path"].replace("\\", "/").rsplit("/", 1)[-1]: s["sha256"] for sheet in (names, bases) for s in sheet.sources}

    sap_all = rows("sapphire_legacy_layouts")
    path_all = rows("sapphire_legacy_patrol_points")
    mappy_all = rows("mappy_actor_observations")
    level_all = rows("tw_client_placement_references")
    hp_all = rows("stats_monster_hp_context_groups_community")
    hunt = {r["bnpc_name_id"]: r for r in rows("hunt_mark_catalog") if r["bnpc_name_id"]}
    audit = json.loads((OUT / "_client-layout-audit.json").read_text("utf-8"))
    pack_summary = json.loads((PACK / "summary.json").read_text("utf-8-sig"))
    sap_by_t = collections.defaultdict(list)
    for r in sap_all:
        if r["territory_id"] in TERRITORIES:
            sap_by_t[r["territory_id"]].append(r)
    mappy_by_t = collections.defaultdict(list)
    for r in mappy_all:
        if r["territory_id"] in TERRITORIES:
            mappy_by_t[r["territory_id"]].append(r)
    level_by_t = collections.defaultdict(list)
    for r in level_all:
        if r["territory_type_id"] in TERRITORIES and r["object_type"] == 9:
            level_by_t[r["territory_type_id"]].append(r)
    hp_by_t = collections.defaultdict(list)
    for r in hp_all:
        if int(r["territory_id"]) in TERRITORIES:
            hp_by_t[int(r["territory_id"])].append(r)
    paths_by_zone = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in path_all:
        paths_by_zone[r["source_zone_code"]][r["server_path_id"]].append(r)

    comparison = {}
    for tid in wanted:
        bg = BG[tid]
        existing = json.loads((CACHE / bg / "spawns/spawns.json").read_text("utf-8-sig"))
        sap = sap_by_t[tid]
        mappy = mappy_by_t[tid]
        levels = level_by_t[tid]
        collision = json.loads((CACHE / bg / "collision/manifest.json").read_text("utf-8-sig"))["bounds"]

        def inside(pos, margin=2.0):
            return all(collision["min"][i] - margin <= pos[i] <= collision["max"][i] + margin for i in range(3))

        # ---------------------------------------------------------- Sapphire groups
        def sap_pos(r):
            return [r4(r["world_x"]), r4(r["world_y"]), r4(r["world_z"])]

        cat_rows = collections.defaultdict(list)
        for r in sap:
            cat_rows[categorize(r["group_key"])].append(r)
        ambient_by_pair = collections.defaultdict(list)
        unbound = []
        for r in cat_rows["ambient"]:
            tc = names.rows.get(r["bnpc_name_id"], {}).get("Column0") if r["bnpc_name_id"] else None
            if not tc:
                unbound.append(r)
            else:
                ambient_by_pair[(r["bnpc_name_id"], r["bnpc_base_id"])].append(r)
        sap_pairs_all = {(r["bnpc_name_id"], r["bnpc_base_id"]) for r in sap}
        sap_pairs_ambient = set(ambient_by_pair)
        sap_pairs_nonambient = sap_pairs_all - sap_pairs_ambient

        # ---------------------------------------------------------- Mappy filtering
        drop = collections.Counter()
        kept, fate_rows = [], []
        for r in mappy:
            flags = set(r["quality_flags"])
            if r["fate_id"]:
                fate_rows.append(r)
                continue
            bad = flags & MAPPY_DROP_FLAGS
            if bad or r["duplicate_of"]:
                for f in (bad or {"duplicate_of"}):
                    drop[f] += 1
                continue
            kept.append(r)
        mappy_pairs = collections.defaultdict(list)
        for r in kept:
            mappy_pairs[(r["bnpc_name_id"], r["bnpc_base_id"])].append(r)

        # HP groups keyed by (base, name, level) with fate 0
        hp_index = collections.defaultdict(list)
        for h in hp_by_t[tid]:
            if int(h["fate_id"]) == 0:
                hp_index[(int(h["bnpc_base_id"]), int(h["bnpc_name_id"]), int(h["level"]))].append(h)

        def hp_for(base, name, level_list):
            out, missing = [], []
            for lv in sorted(set(level_list)):
                groups = hp_index.get((base, name, lv), [])
                if not groups:
                    missing.append(lv)
                    continue
                distinct = sorted({int(v) for g in groups for v in json.loads(g["distinct_observed_max_hp"])})
                out.append({"level": lv, "distinctMaxHp": distinct, "minMaxHp": min(distinct), "maxMaxHp": max(distinct),
                            "records": sum(int(g["observation_record_count"]) for g in groups),
                            "sourceFlags": sorted({f for g in groups for f in json.loads(g["quality_flags"])})})
            return {"value": out or None, "levelsWithoutObservation": missing, "source": SRC_HP, "tier": "observation_cluster"}

        # ---------------------------------------------------------- patrol paths
        zone_paths = paths_by_zone.get(bg, {})
        path_hits = path_miss = 0

        def patrol(path_id):
            nonlocal path_hits, path_miss
            if not path_id:
                return None
            pts = zone_paths.get(path_id)
            if not pts:
                path_miss += 1
                return {"serverPathId": path_id, "points": None, "note": "path id not present in the pack's path export"}
            path_hits += 1
            return {"serverPathId": path_id,
                    "points": [[r4(p["world_x"]), r4(p["world_y"]), r4(p["world_z"])] for p in sorted(pts, key=lambda q: q["point_index"])]}

        def point_record(r):
            raw = r["raw_pop_info"]
            rec = {"instanceId": r["layout_instance_id"], "position": sap_pos(r), "rotationRad": r4(r["rotation_raw"]), "level": r["level_raw"],
                   "layer": r["group_key"], "layerGroupId": r["group_id"],
                   "wanderingRangeRaw": r["wandering_range_raw"], "popIntervalRaw": r["raw_pop_info"]["popInterval"],
                   "nonpopRaw": r["nonpop_raw"], "invalidRepopRaw": r["invalid_repop_raw"], "horizontalPopRangeRaw": raw["horizontalPopRange"],
                   "aggroRaw": {"activeType": r["raw_base_info"]["activeType"], "sense": r["sense_type_raw"], "senseRange": r["sense_range_raw"],
                                "senseRangeRate": r["sense_range_rate_raw"], "senseTerritoryRange": r["sense_territory_range_raw"]},
                   "moveAiRaw": r["move_ai_raw"], "normalAiRaw": r["normal_ai_raw"], "behaviorTerritoryRangeRaw": r["behavior_territory_range_raw"],
                   "serverPathId": r["server_path_id"], "linkRaw": r["raw_link_data"], "dropItemRaw": r["raw_behavior"]["dropItem"],
                   "qualityFlags": r["quality_flags"], "sourceRow": r["source_row"]}
            pp = patrol(r["server_path_id"])
            if pp:
                rec["patrol"] = pp
            return rec

        def aggro_assumed(rep):
            a = rep["aggroRaw"]
            if a["activeType"] == 1:
                return "passive"
            kinds = [f"{SENSE_NAMES.get(s, f'sense-{s}')} {rng} m" for s, rng in zip(a["sense"], a["senseRange"]) if s]
            return "+".join(kinds) if kinds else "none"

        ambient = []
        name_mismatch_pack = 0
        for (name_id, base_id), group in sorted(ambient_by_pair.items(), key=lambda kv: (names.rows[kv[0][0]]["Column0"], kv[0][1])):
            pts = [point_record(r) for r in sorted(group, key=lambda q: q["layout_instance_id"])]
            tc = names.rows[name_id]["Column0"]
            if group[0]["name_tw"] and group[0]["name_tw"] != tc:
                name_mismatch_pack += 1
            lv = sorted({p["level"] for p in pts})
            aggro_counts = collections.Counter(aggro_assumed(p) for p in pts)
            respawn_counts = collections.Counter(p["popIntervalRaw"] for p in pts)
            wander_counts = collections.Counter(p["wanderingRangeRaw"] for p in pts)
            mappy_rows = mappy_pairs.get((name_id, base_id), [])
            ambient.append({
                "groupKey": f"{tid}.ambient.{name_id}.{base_id}",
                "bnpcBase": wrap(base_id, SRC_SAP, "legacy_layout_candidate", rowInTcSheet=base_id in bases.rows),
                "bnpcName": {"id": wrap(name_id, SRC_SAP, "legacy_layout_candidate"),
                             "tcName": wrap(tc, f"{SRC_SHEET}:BNpcName", "client_sheet")},
                "levelRange": wrap([lv[0], lv[-1]], SRC_SAP, "legacy_layout_candidate"),
                "count": len(pts),
                "layers": sorted({p["layer"] for p in pts}),
                "interpreted": {
                    "respawnSeconds": {"byRawValue": {str(k): v for k, v in sorted(respawn_counts.items())}, "tier": "implementation_choice",
                                       "rule": "popInterval read as seconds (unit not stated by the export; Sapphire Territory.cpp compares seconds)"},
                    "wanderRadiusM": {"byRawValue": {str(k): v for k, v in sorted(wander_counts.items())}, "tier": "implementation_choice",
                                      "rule": "wanderingRange read as metres around the anchor; 0 = stationary"},
                    "aggro": {"byAssumedValue": dict(aggro_counts), "tier": "implementation_choice",
                              "rule": "activeType 1 = passive, otherwise the Sense/SenseRange pairs (SenseType names after Sapphire Common.h); no level-difference shrink or cone applied"}},
                "points": pts,
                "hp": hp_for(base_id, name_id, [p["level"] for p in pts]),
                "observedInMappy": {"rows": len(mappy_rows), "levels": sorted({r["actor_level_raw"] for r in mappy_rows}), "source": SRC_MAPPY,
                                    "tier": "observation_cluster"},
            })

        # ---------------------------------------------------------- Mappy-only pairs
        hunt_pairs, nonambient_pairs, cluster_groups = [], [], []
        for (name_id, base_id), rs in sorted(mappy_pairs.items()):
            if (name_id, base_id) in sap_pairs_ambient:
                continue
            tc = names.rows.get(name_id, {}).get("Column0")
            levels_seen = sorted({r["actor_level_raw"] for r in rs})
            hp_block = hp_for(base_id, name_id, levels_seen)
            entry_common = {"bnpcBase": wrap(base_id, SRC_MAPPY, "observation_cluster", rowInTcSheet=base_id in bases.rows),
                            "bnpcName": {"id": wrap(name_id, SRC_MAPPY, "observation_cluster"), "tcName": wrap(tc, f"{SRC_SHEET}:BNpcName", "client_sheet")},
                            "levelsObserved": levels_seen, "rows": len(rs)}
            if name_id in hunt:
                h = hunt[name_id]
                hunt_pairs.append({**entry_common, "reason": f"in hunt_mark_catalog (rank {h['rank']}); elite-hunt marks are not ambient", "huntSource": h["source_id"], "hp": hp_block})
                continue
            if (name_id, base_id) in sap_pairs_nonambient:
                groups = sorted({r["group_key"] for r in sap if (r["bnpc_name_id"], r["bnpc_base_id"]) == (name_id, base_id)})
                nonambient_pairs.append({**entry_common, "reason": "Sapphire has this pair only in non-ambient groups", "sapphireGroupKeys": groups, "hp": hp_block})
                continue
            clusters = cluster([{"pos": [r["world_x"], r["world_y"], r["world_z"]], "row": r} for r in rs])
            cl_out = []
            for i, c in enumerate(sorted(clusters, key=lambda q: -len(q["members"]))):
                members = c["members"]
                cen = c["centroid"]
                cl_out.append({"clusterId": f"obs:{tid}:{base_id}:{name_id}:{i}", "centroid": [r4(v) for v in cen],
                               "members": len(members),
                               "memberRadiusM": round(max(math.dist(cen, m["pos"]) for m in members), 2),
                               "levels": sorted({m["row"]["actor_level_raw"] for m in members}),
                               "observationIds": [m["row"]["observation_id"] for m in members][:50]})
            cluster_groups.append({"groupKey": f"obs:{tid}:{name_id}:{base_id}", **entry_common,
                                   "clusters": cl_out,
                                   "wanderRadiusM": wrap(None, SRC_MAPPY, "observation_cluster", note="no source"),
                                   "respawnSeconds": wrap(None, SRC_MAPPY, "observation_cluster", note="no source"),
                                   "aggro": wrap(None, SRC_MAPPY, "observation_cluster", note="no source"),
                                   "hp": hp_block,
                                   "note": "Observed positions only; not spawn anchors (Mappy records actors seen in view)."})

        # ---------------------------------------------------------- separate sections
        def legacy_groups(cat):
            by_key = collections.defaultdict(list)
            for r in cat_rows[cat]:
                by_key[(r["group_key"], r["bnpc_name_id"], r["bnpc_base_id"])].append(r)
            out = []
            for (key, name_id, base_id), grp in sorted(by_key.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2])):
                lv = sorted({r["level_raw"] for r in grp})
                out.append({"groupKey": f"{tid}.{cat}.{key}.{name_id}.{base_id}", "layer": key,
                            "bnpcBase": wrap(base_id, SRC_SAP, "legacy_layout_candidate"),
                            "bnpcName": {"id": wrap(name_id, SRC_SAP, "legacy_layout_candidate"),
                                         "tcName": wrap(names.rows.get(name_id, {}).get("Column0") or None, f"{SRC_SHEET}:BNpcName", "client_sheet")},
                            "levelRange": [lv[0], lv[-1]], "count": len(grp),
                            "points": [{"instanceId": r["layout_instance_id"], "position": sap_pos(r), "level": r["level_raw"],
                                        "nonpopRaw": r["nonpop_raw"], "popIntervalRaw": r["raw_pop_info"]["popInterval"],
                                        "wanderingRangeRaw": r["wandering_range_raw"]} for r in sorted(grp, key=lambda q: q["layout_instance_id"])]})
            return out

        sap_by_instance = {r["layout_instance_id"]: r for r in sap}
        level_out = []
        for lr in sorted(levels, key=lambda q: q["level_row_id"]):
            twin = sap_by_instance.get(lr["level_row_id"])
            level_out.append({"levelRowId": lr["level_row_id"], "bnpcBase": wrap(lr["bnpc_base_id"], SRC_LEVEL, "client_layout"),
                              "position": [r4(lr["world_x"]), r4(lr["world_y"]), r4(lr["world_z"])], "radius": lr["placement_radius_raw"],
                              "yaw": lr["yaw_raw"], "mapId": lr["map_id"], "eventIdRaw": lr["event_id_raw"],
                              "bnpcName": {"id": None, "note": "Level rows carry no BNpcName"},
                              "legacyTwin": None if twin is None else {"instanceId": twin["layout_instance_id"], "groupKey": twin["group_key"],
                                                                      "baseEqual": twin["bnpc_base_id"] == lr["bnpc_base_id"],
                                                                      "distanceM": round(math.dist(sap_pos(twin), [lr["world_x"], lr["world_y"], lr["world_z"]]), 3),
                                                                      "bnpcNameId": twin["bnpc_name_id"],
                                                                      "tcName": names.rows.get(twin["bnpc_name_id"], {}).get("Column0")}})

        # ---------------------------------------------------------- comparison numbers
        # client layer id/name match for Sapphire groups
        layer_ids = {}
        for f in ("planmap", "planevent", "planlive", "bg", "planner"):
            p = CACHE / bg / "scene/layers" / f"{f}.json"
            if p.exists():
                for l in json.loads(p.read_text("utf-8-sig"))["layers"]:
                    layer_ids[l["LayerId"]] = l["Name"]
        groups_seen = {(r["group_id"], r["group_key"]) for r in sap}
        layer_match = sum(1 for gid, key in groups_seen if layer_ids.get(gid) == key)
        layer_id_only = sum(1 for gid, key in groups_seen if gid in layer_ids and layer_ids[gid] != key)

        ex_ids = {p["instanceId"] for g in existing["groups"] for p in g["points"]}
        sap_ids = {r["layout_instance_id"] for r in sap}
        ex_amb = {(g["bnpcName"]["id"], g["bnpcBase"]["id"]) for g in existing["groups"] if g["category"] == "ambient"}
        ex_amb_points = sum(len(g["points"]) for g in existing["groups"] if g["category"] == "ambient")
        # Mappy vs Sapphire distance (same pair)
        dists, levels_ok, levels_tot = [], 0, 0
        for pair, rs in mappy_pairs.items():
            if pair not in ambient_by_pair:
                continue
            sp = [sap_pos(r) for r in ambient_by_pair[pair]]
            slv = {r["level_raw"] for r in ambient_by_pair[pair]}
            for r in rs:
                dists.append(min(dist2([r["world_x"], r["world_y"], r["world_z"]], q) for q in sp))
                levels_tot += 1
                if min(slv) <= r["actor_level_raw"] <= max(slv):
                    levels_ok += 1
        lvl_in_sap = sum(1 for lr in levels if lr["level_row_id"] in sap_ids)
        lvl_base_eq = sum(1 for o in level_out if o["legacyTwin"] and o["legacyTwin"]["baseEqual"])
        lvl_d = [o["legacyTwin"]["distanceM"] for o in level_out if o["legacyTwin"]]
        mappy_name_diff = sum(1 for r in kept if r["name_tw"] and r["name_tw"] != names.rows.get(r["bnpc_name_id"], {}).get("Column0"))
        cmp_t = {
            "territory": tid, "bg": bg,
            "sapphire": {"rows": len(sap), "sha256": sorted({r["source_sha256"] for r in sap}), "rowsWithQualityFlags": sum(1 for r in sap if r["quality_flags"]),
                         "rowsByCategory": {k: len(v) for k, v in sorted(cat_rows.items())},
                         "pairsAll": len(sap_pairs_all), "pairsAmbient": len(sap_pairs_ambient), "pairsOnlyNonAmbient": len(sap_pairs_nonambient),
                         "ambientRowsWithoutBoundName": len(unbound), "ambientNameTextDiffersFromPack": name_mismatch_pack},
            "projectServerSpawnsJson": {"groups": len(existing["groups"]), "points": len(ex_ids), "ambientGroups": len(ex_amb), "ambientPoints": ex_amb_points,
                                        "placementSha256": existing["placementReference"].get("sha256"),
                                        "sameInstanceIdsAsSapphire": ex_ids == sap_ids, "onlyInServer": len(ex_ids - sap_ids), "onlyInSapphire": len(sap_ids - ex_ids),
                                        "sameAmbientPairs": ex_amb == sap_pairs_ambient,
                                        "note": "Same Sapphire file (sha256 equal) reached through two paths: one source, not two."},
            "clientLayout": {"battleNpcObjectsInLevelLgb": audit["cachedLayers"][str(tid)]["battleNpcMarkersTotal"],
                             "sapphireGroupsMatchingClientLayerIdAndName": layer_match, "sapphireGroupsWithIdButOtherName": layer_id_only,
                             "sapphireGroups": len(groups_seen), "sapphireInstanceIdsFoundInSvb": audit.get("rawFiles", {}).get(str(tid), {}).get("files", {}).get("svb", {}).get("sapphireLegacyInstanceIdsInSvb"),
                             "note": "svb check only run for 140/141/145 (null = not measured)"},
            "levelSheetType9": {"rows": len(levels), "instanceIdAlsoInSapphire": lvl_in_sap, "baseEqualToSapphire": lvl_base_eq,
                                "distanceMedianM": pct(lvl_d, 0.5), "distanceMaxM": max(lvl_d) if lvl_d else None,
                                "notInSapphire": len(levels) - lvl_in_sap,
                                "notInSapphireBaseIdsAlsoInMappy": len({lr["bnpc_base_id"] for lr in levels if lr["level_row_id"] not in sap_ids} & {r["bnpc_base_id"] for r in mappy})},
            "mappy": {"rows": len(mappy), "fateRows": len(fate_rows), "droppedByFlag": dict(drop), "kept": len(kept),
                      "pairsKept": len(mappy_pairs), "pairsInSapphireAmbient": len(set(mappy_pairs) & sap_pairs_ambient),
                      "pairsOnlyInMappy": len(set(mappy_pairs) - sap_pairs_all),
                      "pairsInSapphireNonAmbientOnly": len(set(mappy_pairs) & sap_pairs_nonambient),
                      "pairsHuntMark": len(hunt_pairs), "pairsClustered": len(cluster_groups), "clusters": sum(len(g["clusters"]) for g in cluster_groups),
                      "keptRowNameTextDiffersFromTc": mappy_name_diff,
                      "sapphireAmbientPairsNeverObserved": len(sap_pairs_ambient - set(mappy_pairs)),
                      "distanceToNearestSapphirePointSamePair": {"n": len(dists), "medianM": pct(dists, 0.5), "p90M": pct(dists, 0.9), "within30M": sum(1 for d in dists if d <= 30), "over100M": sum(1 for d in dists if d > 100)},
                      "mappyLevelInsideSapphireRange": [levels_ok, levels_tot]},
            "patrolPaths": {"pointsWithServerPathId": sum(1 for r in sap if r["server_path_id"]), "pathIdsResolved": path_hits, "pathIdsMissing": path_miss},
        }
        comparison[str(tid)] = cmp_t

        # ---------------------------------------------------------- write
        bnpc_marker = audit["cachedLayers"][str(tid)]
        doc = {
            "schemaVersion": 1, "tool": TOOL, "generated": "2026-12-06",
            "territory": {"territoryType": tid, "bg": bg, "placeNameId": existing["territory"]["placeNameId"], "placeName": existing["territory"]["placeName"],
                          "collisionBounds": collision, "collisionBoundsSource": f"state/conversion-cache/territories/{bg}/collision/manifest.json"},
            "status": "candidate-data; nothing is official; runtime_ready=false",
            "clientLayoutFinding": {
                "battleNpcObjectsInLevelLgb": bnpc_marker["battleNpcMarkersTotal"],
                "summary": ("The installed TC level files list no BattleNPC instance for this map: the LVD_BNPC*/NM layers exist as empty shells. "
                            "Ambient placement therefore comes from the legacy export (tier legacy_layout_candidate) and observations."),
                "audit": "data/original-client/spawns/_client-layout-audit.json"},
            "sources": {
                SRC_SAP: {"repository": "https://github.com/SapphireServer/Sapphire", "commit": "620aed104d06943b229c1dd2d18e60fd5088d76d",
                          "licence": "AGPL-3.0", "scope": "README targets international 3.3; capture build unknown",
                          "viaPack": "tables/sapphire_legacy_layouts.jsonl.gz, tables/sapphire_legacy_patrol_points.jsonl.gz",
                          "fileSha256": sorted({r["source_sha256"] for r in sap})},
                SRC_MAPPY: {"url": "https://us-central1-ffxivteamcraft.cloudfunctions.net/getMappyData", "sha256": mappy[0]["source_sha256"] if mappy else None,
                            "scope": "community observations; no version or time; positions are where actors were seen"},
                SRC_LEVEL: {"sheet": "Level (TC), via tables/tw_client_placement_references.jsonl.gz", "commit": "8adc04cbe4eb469017025a80d9a439451805523d"},
                SRC_HP: {"table": "tables/stats_monster_hp_context_groups_community.jsonl.gz", "origin": "Mappy observations grouped by territory/base/name/level/fate"},
                SRC_SHEET: {"installedSheets": {k: v for k, v in sheet_sources.items()}},
                "pack": {"summarySha256": sha256(PACK / "summary.json"), "packVersionNote": pack_summary.get("title") or pack_summary.get("name")}},
            "fieldProvenance": FIELD_PROVENANCE,
            "ambient": ambient,
            "candidateClusters": cluster_groups,
            "separate": {
                "legacyFate": legacy_groups("fate"), "legacyQuest": legacy_groups("quest"), "legacyGuard": legacy_groups("guard"),
                "legacyTrainingDummy": legacy_groups("training-dummy"), "legacyOther": legacy_groups("other"),
                "ambientWithoutBnpcNameBinding": [{"instanceId": r["layout_instance_id"], "layer": r["group_key"], "bnpcBase": r["bnpc_base_id"],
                                                    "bnpcNameIdRaw": r["bnpc_name_id"], "reason": "BNpcName id 0 or row has no TC text"} for r in unbound],
                "levelSheet": level_out,
                "observedHuntMarks": hunt_pairs,
                "observedPairsOnlyInSapphireNonAmbient": nonambient_pairs,
                "observedFateRows": [{"fateId": f, "bnpcBase": b, "bnpcNameId": n, "tcName": names.rows.get(n, {}).get("Column0"), "rows": c}
                                     for (f, b, n), c in sorted(collections.Counter((r["fate_id"], r["bnpc_base_id"], r["bnpc_name_id"]) for r in fate_rows).items())]},
            "counts": {"ambientGroups": len(ambient), "ambientPoints": sum(g["count"] for g in ambient),
                       "candidateClusterGroups": len(cluster_groups), "candidateClusters": sum(len(g["clusters"]) for g in cluster_groups),
                       "tiers": {"legacy_layout_candidate": len(ambient), "observation_cluster": len(cluster_groups), "client_layout": 0,
                                 "implementation_choice": "interpreted values inside ambient[].interpreted only"},
                       "separate": {k: len(v) for k, v in (("legacyFate", legacy_groups("fate")), ("legacyQuest", legacy_groups("quest")),
                                                           ("legacyGuard", legacy_groups("guard")), ("legacyTrainingDummy", legacy_groups("training-dummy")),
                                                           ("legacyOther", legacy_groups("other")), ("levelSheet", level_out),
                                                           ("observedHuntMarks", hunt_pairs), ("observedPairsOnlyInSapphireNonAmbient", nonambient_pairs))}},
        }
        (OUT / f"{tid}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(tid, bg, "ambient", len(ambient), "points", doc["counts"]["ambientPoints"], "clusters", doc["counts"]["candidateClusters"],
              "groups", len(cluster_groups), "inside-bounds", all(inside(p["position"]) for g in ambient for p in g["points"]))

    path = OUT / "_comparison.json"
    previous = json.loads(path.read_text("utf-8")) if path.exists() and len(wanted) < len(TERRITORIES) else {}
    previous.update(comparison)
    path.write_text(json.dumps(dict(sorted(previous.items(), key=lambda kv: int(kv[0]))), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv)
