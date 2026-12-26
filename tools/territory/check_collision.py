"""Collision gate for a baked territory pack.

Usage: check_collision.py <TerritoryType id> [--sweep] [--no-build]

Writes evidence/territories/<bg-name>/collision.json. Movement, flood fill, exit and standability
results come from tests/Reimagined.Geometry.Checks --report, i.e. from the same C# mover the server
will use (one movement rule); this script only prepares inputs and applies the gate thresholds.

Gates:
  decode       every referenced PCB decodes (validated node/polygon counts, bytes, bounds) and the pack hash matches
  level        >= 95% of the territory's Level placement rows of the gated types (8 ENpc, 9 BNpc, 40 PopRange)
               have a standable floor within 0.1 m (other types are reported, not gated)
  exits        flood fill from every non-festival PopRange reaches every non-festival ExitRange (feet or body
               centre inside the exit box, taken as the unit cube [-0.5,0.5]^3 times the instance matrix)
  area         reachable area is reported (m2 of 0.5 m cells)
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import _pcb as P  # noqa: E402

CHECKS_PROJECT = P.ROOT / "tests/Reimagined.Geometry.Checks/Reimagined.Geometry.Checks.csproj"
CHECKS_EXE = P.ROOT / "tests/Reimagined.Geometry.Checks/bin/Release/net8.0/Reimagined.Geometry.Checks.exe"
GATED_TYPES = {8: "ENpc", 9: "BNpc", 40: "PopRange"}
TYPE_NAMES = {1008: "LGB EventNPC", 1009: "LGB BattleNPC", 1045: "LGB EventObject", 5: "PositionMarker", 8: "ENpc", 9: "BNpc", 12: "Aetheryte", 40: "PopRange", 43: "MapRange", 45: "EventObject",
              49: "EventRange", 51: "QuestMarker", 65: "ClientPath", 67: "GimmickRange", 68: "TargetMarker"}
# Chosen movement rule (justified in docs/territory-pipeline.md#collision from the --sweep evidence).
FINAL = {"name": "final", "stepHeight": 0.5, "maxSlopeDegrees": 50, "ledge": "Drop"}
MAX_NODES = None  # --max-nodes N raises the flood cap of every variant (the checks exe default is 3,000,000)
EXTENT = False    # --extent: flood only inside the Map-sheet rectangle (tools/territory/flood_bound.py); for the coastal fields 135/138
FLOOD_PACK = None


def build_checks():
    env = dict(os.environ, DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(P.DOTNET8_HOME), DOTNET_NOLOGO="1", DOTNET_CLI_TELEMETRY_OPTOUT="1")
    subprocess.run([str(P.DOTNET8), "build", str(CHECKS_PROJECT), "-c", "Release", "-v", "q", "-nologo"], check=True, env=env,
                   stdout=subprocess.DEVNULL)


def closed_door_labels(cdir, sources):
    pl = json.loads((cdir / "placements.json").read_text(encoding="utf-8"))
    ids = {e["id"] for k in ("meshInstances", "analyticInstances", "collisionBoxes") for e in pl[k]
           if any(s["doorState"] == "Closed" for s in e.get("sharedGroups", []))}
    return [label for _, label in sources if label.split("|")[0] in ids]


def variants(sweep: bool, diagnose=False, door_labels=()):
    cap = {} if MAX_NODES is None else {"maxNodes": MAX_NODES}
    if FLOOD_PACK:
        cap = dict(cap, floodPack=str(FLOOD_PACK))
    FINAL_ = dict(FINAL, **cap)
    v = [FINAL_,
         dict(FINAL_, name="final-ledge-block", ledge="Block"),
         dict(FINAL_, name="final-require-0x2000", requireAnyMask=0x2000)]
    if sweep:
        for s in [0.3, 0.4, 0.45, 0.55, 0.6, 0.65, 0.7, 0.8, 1.0, 1.3]:
            v.append(dict(FINAL_, name=f"step-{s}", stepHeight=s))
        for a in [40, 45, 55, 60]:
            v.append(dict(FINAL_, name=f"slope-{a}", maxSlopeDegrees=a))
    if diagnose:
        v += [dict(FINAL_, name="diag-no-closed-door-sgb", dropSources=list(door_labels)),
              dict(FINAL_, name="diag-ignore-0x400", ignoreAnyMask=0x400),
              dict(FINAL_, name="diag-no-analytic-bgparts", dropSourceKinds=[2]),
              dict(FINAL_, name="diag-no-collisionbox", dropSourceKinds=[3, 4])]
    return v


def check(territory: str, sweep=False, build=True, diagnose=False):
    bg_dir, bg_name, ids = P.resolve_territory(territory)
    tid = int(territory) if territory.isdigit() else ids[0]
    cdir = P.TERRITORIES / bg_name / "collision"
    manifest = json.loads((cdir / "manifest.json").read_text(encoding="utf-8"))
    pack = P.ROOT / manifest["pack"]["path"]
    pack_ok = P.sha256_file(pack) == manifest["pack"]["sha256"]
    tris, mats, src, sources = P.read_pack(pack)
    val = manifest["validation"]
    decode_ok = (pack_ok and not val["decodeErrors"] and val["allBytesConsumed"] and val["tileVerticesOutsideListBounds"] == 0
                 and not any(k.endswith("Undecodable") or k.startswith("tileMissing") for k in manifest["excluded"]))
    markers = [m for m in manifest["markers"] if not m["festivalId"]]
    starts = [{"id": m["id"], "position": m["matrix"][12:15]} for m in markers if m["type"] == "PopRange"]
    start_source = "PopRange"
    if not starts:
        # Territories with no non-festival PopRange (1046 s1fa has none, in any layer): the gate had no start and reported "no start snapped".
        # Fall back to the placements a player is brought to: EventNPC, then EventObject (LGB markers, non-festival). Recorded in the evidence.
        for kind in ("EventNPC", "EventObject"):
            starts = [{"id": m["id"], "position": m["matrix"][12:15]} for m in markers if m["type"] == kind]
            if starts:
                start_source = f"fallback:{kind} (no non-festival PopRange in the LGB layers)"
                break
    placeholder_exits = [m["id"] for m in markers if m["type"] == "ExitRange" and m["nativeData"].get("DestInstanceId") == 0
                         and m["nativeData"].get("ReturnInstanceId") == 0]   # no destination and no return: not a real exit
    exits = [{"id": m["id"], "territoryType": m["nativeData"].get("TerritoryType"), "matrix": m["matrix"],
              "shape": m["nativeData"]["ParentData"]["TriggerBoxShape"]} for m in markers
             if m["type"] == "ExitRange" and m["id"] not in placeholder_exits]
    levels = [{"row": r["row"], "type": r["Type"], "position": [r["X"], r["Y"], r["Z"]]} for r in P.level_rows([tid])]
    # LGB actor placements (planmap/planevent BattleNPC 9, EventNPC 8, EventObject 45), reported as types 1000+entry type
    lgb_types = {"BattleNPC": 1009, "EventNPC": 1008, "EventObject": 1045}
    levels += [{"row": m["id"], "type": lgb_types[m["type"]], "position": m["matrix"][12:15]} for m in markers if m["type"] in lgb_types]
    global FLOOD_PACK
    flood_bound = None
    if EXTENT:
        import flood_bound as FB
        FB.main(str(tid))
        flood_bound = json.loads((cdir / "flood-bound.json").read_text(encoding="utf-8"))
        FLOOD_PACK = P.ROOT / flood_bound["pack"]
    gate_input = {"bgName": bg_name, "territoryId": tid, "pack": str(pack), "starts": starts, "exits": exits,
                  "levelPoints": levels, "variants": variants(sweep, diagnose, closed_door_labels(cdir, sources) if diagnose else ())}
    P.write_json(cdir / "gate-input.json", gate_input)
    if build or not CHECKS_EXE.exists():
        build_checks()
    suffix = "-sweep" if sweep else "-diagnose" if diagnose else ""
    out = cdir / f"gate-report{suffix}.json"
    t0 = time.time()
    r = subprocess.run([str(CHECKS_EXE), "--report", str(cdir / "gate-input.json"), str(out)], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stdout + r.stderr)
    print(r.stdout.strip())
    rep = json.loads(out.read_text(encoding="utf-8"))
    final = next(v for v in rep["variants"] if v["name"] == "final")

    by_type = final["levelByType"]
    gated_rows = sum(by_type.get(str(t), {}).get("rows", 0) for t in GATED_TYPES)
    gated_ok = sum(by_type.get(str(t), {}).get("standableFloorWithin0_1", 0) for t in GATED_TYPES)
    pct = 100.0 * gated_ok / gated_rows if gated_rows else None
    misses = [p for p in final["levelPoints"] if p["type"] in GATED_TYPES and not p["standableFloorWithin0_1"]]
    exits_ok = final["exitsReachedStrict"] == len(exits) and len(exits) > 0
    snapped = [s for s in final["starts"] if s["snapped"]]
    starts_all = all(len(s["exitsReached"]) == len(exits) for s in snapped) if exits else None
    # start-to-start components (directed reach; a start's group = the set of starts it reaches, incl. itself)
    groups = {}
    for i, s in enumerate(final["starts"]):
        if s["snapped"]:
            key = tuple(sorted(set(s["startsReached"]) | {i}))
            groups.setdefault(key, []).append({"index": i, "position": [round(x, 1) for x in starts[i]["position"]],
                                               "reachableNodes": s["reachableNodes"], "exits": len(s["exitsReached"])})
    # Start groups that are small closed pockets (<= 2 % of the largest group's nodes, no exit): reported with coordinates, so
    # "not every start reaches every exit" can be told apart from a real routing failure. perStartPass itself is unchanged.
    main_group = max(groups.values(), key=lambda g: g[0]["reachableNodes"]) if groups else []
    main_nodes = main_group[0]["reachableNodes"] if main_group else 0
    isolated = [m for g in groups.values() if g is not main_group for m in g
                if m["exits"] == 0 and m["reachableNodes"] <= 0.02 * main_nodes]
    main_pass = bool(main_group) and all(m["exits"] == len(exits) for m in main_group) if exits else None
    evidence = {
        "tool": P.TOOL_VERSION, "checkedUtc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "seconds": round(time.time() - t0, 1),
        "territoryId": tid, "bgPath": bg_dir, "bgName": bg_name, "sharedBgTerritoryIds": ids,
        "pack": manifest["pack"], "triangles": int(len(tris)), "sources": len(sources),
        "gates": {
            "decode": {"pass": decode_ok, "packHashMatches": pack_ok, "decodedFiles": val.get("decodedFiles"),
                       "decodeErrors": len(val["decodeErrors"]), "tileVerticesOutsideListBounds": val["tileVerticesOutsideListBounds"],
                       "excluded": {k: v["count"] for k, v in manifest["excluded"].items()}},
            "level": {"pass": pct is not None and pct >= 95.0 and gated_rows >= 20, "enpcOnly": by_type.get("8"), "percent": None if pct is None else round(pct, 2),
                      "gatedTypes": {str(k): v for k, v in GATED_TYPES.items()}, "gatedRows": gated_rows, "withFloor": gated_ok,
                      "insufficientRows": gated_rows < 20,
                      "byType": {f"{k} {TYPE_NAMES.get(int(k), '?')}": v for k, v in by_type.items()},
                      "misses": misses},
            "exits": {"pass": (exits_ok and bool(starts_all)) if exits else None, "unionPass": exits_ok if exits else None, "perStartPass": starts_all,
                      "everyStartReachesEveryExit": starts_all, "mainGroupPass": main_pass, "isolatedPockets": isolated,
                      "startSource": start_source,
                      "startGroups": [{"starts": len(g), "reachesStarts": len(k), "members": g[:12]} for k, g in sorted(groups.items(), key=lambda kv: -len(kv[1]))], "exitCount": len(exits), "placeholderExitsExcluded": placeholder_exits,
                      "reached": final["exitsReachedStrict"], "detail": final["exits"],
                      "startsSnapped": sum(1 for s in final["starts"] if s["snapped"]), "startCount": len(starts),
                      "startsNotReachingAll": [s for s in final["starts"] if s["snapped"] and len(s["exitsReached"]) != len(exits)]},
            "lgbActors": {k: by_type[str(v)] for k, v in {"BattleNPC": 1009, "EventNPC": 1008, "EventObject": 1045}.items() if str(v) in by_type},
            "area": {"reachableM2": final["areaM2"], "graphNodes": final["graphNodes"], "truncated": final["truncated"]},
        },
        "floodBound": flood_bound,
        "startSource": start_source,
        "areaSupport": {"landM2": final.get("areaLandSupportM2"), "waterOnlyM2": final.get("areaWaterOnlyM2"),
                        "definition": "per 0.5 m cell of the flood: land = at least one node with a non-water floor triangle; waterOnly = every node's floor is a water-flag (0x800/0x8000) triangle or an LGB CollisionBox plane. Water-flag semantics of 0x800 are from external references, not proven."},
        "finalRule": final["settings"], "graphProvenance": rep["graphProvenance"],
        "variants": [{k: v[k] for k in ("name", "settings", "policy", "graphNodes", "areaM2", "exitsReachedStrict", "floodMs", "truncated")}
                     | {"lgbEventNpcReachable": v["levelByType"].get("1008", {}).get("reachable"),
                        "lgbEventObjectReachable": v["levelByType"].get("1045", {}).get("reachable"),
                        "levelGatedWithFloor": sum(v["levelByType"].get(str(t), {}).get("standableFloorWithin0_1", 0) for t in GATED_TYPES),
                        "levelGatedReachable": sum(v["levelByType"].get(str(t), {}).get("reachable", 0) for t in GATED_TYPES),
                        "exitsDetail": [{"id": e["id"].rsplit("/", 1)[-1], "tt": e["territoryType"], "reached": e["reachedStrict"],
                                         "nearestM": e["nearestReachableToCentreM"]} for e in v["exits"]]}
                     for v in rep["variants"]],
        "note": "Engineering evidence from baked PCB collision and the C# mover. Not rendered-client or human playtest evidence.",
    }
    name = f"collision{suffix}.json"
    P.write_json(P.EVIDENCE / bg_name / name, evidence)
    g = evidence["gates"]
    print(json.dumps({"territory": tid, "bg": bg_name, "decode": g["decode"]["pass"], "level%": g["level"]["percent"],
                      "levelRows": gated_rows, "exits": f'{g["exits"]["reached"]}/{g["exits"]["exitCount"]}',
                      "everyStart": starts_all, "areaM2": g["area"]["reachableM2"]}))
    return evidence


if __name__ == "__main__":
    if "--max-nodes" in sys.argv:
        k = sys.argv.index("--max-nodes")
        MAX_NODES = int(sys.argv[k + 1])
        del sys.argv[k:k + 2]
    if "--extent" in sys.argv:
        EXTENT = True
        sys.argv.remove("--extent")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        raise SystemExit(__doc__)
    for a in args:
        check(a, sweep="--sweep" in sys.argv, build="--no-build" not in sys.argv, diagnose="--diagnose" in sys.argv)
