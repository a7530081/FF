"""Check or stage the single reviewed DT private terrain. Local data, no host.

python -I -B -X utf8 tools/territory/stage_duty_geometry.py [--stage | --verify]
Default is a read-only preflight. Staging uses the existing local NumPy and
offline bridge compiler. Only two files survive in the ignored terrain cache.
No population, public registration, arrival, instance or quest result is implied.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import shutil
import struct
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "tools"
CHECKS = ROOT / "work/codex/integration/expansion-duty"
CLIENT = ROOT / "data/original-client"
CACHE = ROOT / "work/codex/cache/territories"
ZONE, CFC, CONTENT, QUEST, BG = 1193, 824, 92, 70427, "y6d2"
LAYER = "LVD_Route00_basic"
ANCHORS = {"object": (10148599, 2000182), "shortcut": (10148596, 2000700), "exit": (10148643, 2000139)}
FILES = ("scene/markers.json", "collision/collision.rcol")
LIMITS = (12 << 20, 64 << 20)
PINS = ("4ecdd3e4ea152b75e8d482bc364e1f361a4611a9c347502fdfd4aeb737764f5b",
        "0607aa9bd6cee7a35ceac3d7c47ca788e143b3654daaa8c97ad22c29d27f2ad3")
FACES = {"object": 66614, "shortcut": 65654, "exit": 529353, "disabledRange": 66276,
         "finalRoom": 529324, "clearArea": 529351}
CLEAR = (-53.9998, 378., -195.057)  # Level 10332460 is a radius, not a spawn.

sys.path[:0] = [str(TOOLS / "territory"), str(TOOLS / "job_audit"), str(CHECKS)]
import stage_expansion_geometry as stage
from shared_geometry import check, document, one, witness


def metadata():
    room = document(ROOT / "data/territories/served-index-dt.json")["territories"][BG]
    check((room["territoryId"], room["intendedUse"], room["siblings"], room["bgPath"]) ==
          (ZONE, 3, [ZONE], "ex5/02_ykt_y6/dun/y6d2"), "unexpected private territory")
    gate = one(g for g in document(CHECKS / "readiness.json")["rows"] if g["cfc"] == CFC)
    duty = document(CLIENT / "duties/e27-dt/cfc-824.json")
    check((gate["zone"], gate["content"], gate["quest"], gate["seq"], gate["returnZone"],
           gate["interiorMarker"]) == (ZONE, CONTENT, QUEST, 1, 1187, ANCHORS["object"][0]), "wrong quest gate")
    check((duty["territoryType"], duty["territoryName"], duty["instanceContent"], duty["cfc"],
           duty["party"]["total"], duty["levelRequired"], duty["itemLevelRequired"],
           duty["flow"]["lgbEventRange"]) == (ZONE, BG, CONTENT, CFC, 4, 93, 635, 10148590), "wrong duty")
    for kind, seq, listener, zone, level in (("clearSequence", 1, 5010000, ZONE, 10332460),
                                             ("postResult", 2, 5020000, 1187, 10284580)):
        row = one(duty["completion"][kind])
        check((row["quest"], row["completesSeq"], row["listener"], row["territory"], row["levelRow"]) ==
              (QUEST, seq, listener, zone, level), "wrong result binding")
    outside = one(gate["routes"])
    check((outside["zone"], outside["level"], outside["eobj"], outside["guide"]) ==
          (1187, 10284570, 2013642, 1900849), "wrong exterior")
    ext = one(v for v in document(CLIENT / "npcs/1187.json")["eobjs"]
              if v["instanceId"] == outside["level"] and v["eobjBaseId"] == outside["eobj"])
    check((ext["layer"], ext["layerSets"]) == ("QST_KinGmb112", [25]), "wrong exterior layer")
    props = document(CLIENT / "npcs/1193.json")
    check((props["territory"], props["territoryTypes"], props["bg"]) == (ZONE, [ZONE], BG), "wrong layout")
    sites = {}
    for name, (instance, base) in ANCHORS.items():
        v = one(x for x in props["eobjs"] if x["instanceId"] == instance)
        check((v["eobjBaseId"], v["layer"], v["layerSets"]) == (base, LAYER, [16]), "wrong layer")
        sites[name] = v["position"]
    return dict(territoryId=ZONE, cfc=CFC, content=CONTENT, quest=QUEST, bgName=BG,
                bgPath="bg/" + room["bgPath"], placeName=room["placeName"], sites=sites, exterior=ext["position"])


def check_native(plan):
    from build_job_trials import TABLES, SCHEMA, read_sheet
    def row(sheet, key):
        return read_sheet(TABLES, sheet, SCHEMA, row_ids={key}).rows[key]
    zone = row("TerritoryType", ZONE)
    cfc = row("ContentFinderCondition", CFC)
    content = row("InstanceContent", CONTENT)
    check((zone["Column0"], zone["Column1"], zone["Column11"], zone["Column19"]) ==
          (BG, plan["bgPath"][3:] + "/level/" + BG, CFC, 3), "native map mismatch")
    check((cfc["Column43"], cfc["Column53"], cfc["Column54"], cfc["Column55"], cfc["Column66"]) ==
          (BG, ZONE, CONTENT, 635, 93), "native content finder mismatch")
    check((content["Column35"], content["Column44"], content["Column47"]) ==
          (10148590, 90, CFC), "native instance mismatch")
    levels = read_sheet(TABLES, "Level", SCHEMA, row_ids={10284570, 10332460, 10284580}).rows
    for key, place, kind, obj, xyz in ((10284570, 1187, 45, 2013642, plan["exterior"]),
                                      (10332460, ZONE, 51, 0, CLEAR),
                                      (10284580, 1187, 51, 0, (-416.261, 103.965, 553.299))):
        value = levels[key]
        check((value["Territory"], value["Type"], value["Object"]) == (place, kind, obj) and
              math.dist([value[d] for d in "XYZ"], xyz) <= .002, "wrong native level binding")
    check((levels[10332460]["Radius"], levels[10284580]["Radius"]) == (3., 201.), "wrong result areas")
    return zone["Column1"]


def match_scene(plan, scene):
    check((scene["bg"], scene["territoryTypes"]) == (plan["bgPath"], [ZONE]), "wrong scene")
    groups = scene["markers"]
    check(all(len(values) == scene["counts"][key] for key, values in groups.items()), "marker count mismatch")
    def on_route(v):
        return (v["layerFile"], v["layer"], v["layerSets"]) == ("planmap", LAYER, [16]) and \
            not v["effectiveTemporary"] and not v["effectiveFestivalId"]

    points = {}
    for name, (instance, base) in ANCHORS.items():
        v = one(z for z in groups["eventObjects"] if z["InstanceId"] == instance)
        check(on_route(v) and v["nativeData"]["ParentData"]["BaseId"] == base and
              math.dist(v["position"], plan["sites"][name]) < .002, "unaligned " + name)
        if name == "object":
            bound = v["nativeData"]["BoundInstanceId"]
            check(bound == 10148587, "wrong lock ring")
            ring = one(z for z in groups["vfx"] if z["layer"] == "sgvf_w_lvd_b0095")
            check(ring["layerSets"] == [16] and int(ring["id"].split("/")[-3]) == bound and
                  ring["position"] == v["position"], "misaligned lock ring")
        points[name] = (instance, v["position"])
    event = one(v for v in groups["eventRanges"] if v["InstanceId"] == 10148590)
    check(on_route(event) and event["trigger"]["enabled"] is False, "unexpected active travel trigger")
    points["disabledRange"] = (event["InstanceId"], event["position"])
    pops = groups["popRanges"]
    end = one(p for p in pops if p["InstanceId"] == 10148641)
    check(on_route(end) and math.dist(end["position"], CLEAR) < .06, "wrong final room")
    points["finalRoom"] = (end["InstanceId"], end["position"])
    points["clearArea"] = (10332460, CLEAR)
    check(len(pops) == 13 and not groups["exits"] and
          all(math.dist(p["position"], points["object"][1]) > 300 for p in pops), "recheck arrival markers")
    return points


def collision_checks(plan, collision):
    v, counts = collision["validation"], collision["counts"]
    check((collision["territoryIds"], collision["bgName"], collision["bgPath"]) ==
          ([ZONE], BG, plan["bgPath"]), "wrong collision map")
    check(counts["triangles"] == 761380 and counts["tiles"] == counts["listEntries"] and
          not collision["excluded"].get("tileMissingOrUndecodable") and v["allBytesConsumed"] and
          not any(v[k] for k in ("decodeErrors", "bridgeErrors", "bridgeMissing",
                                 "tileVerticesOutsideListBounds", "floatVerticesOutsideNodeBounds")),
          "incomplete collision inputs " + str((counts, v))[:500])


def surfaces(blob, targets):
    check(len(blob) >= 48, "short header")
    magic, version, count, sources = struct.unpack_from("<4sIII", blob)
    check((magic, version, count, sources) == (b"RCOL", 1, 761380, 2364) and len(blob) >= 48 + 48*count,
          "invalid RCOL")
    check(targets.keys() == FACES.keys(), "missing or unexpected anchor")
    result = {}
    for key, (iid, (x, y, z)) in targets.items():
        # The lock effect is above the walkable surface. Use the independently
        # reviewed floor and report the real offset. Never move the source marker.
        reference = -10.0854 if key == "object" else y
        got = witness(blob, count, FACES[key], (x, reference, z))
        got["offset"] = round(got["floor"] - y, 5)
        if key == "object":
            check(-.66 < got["offset"] < -.65, "changed lock-ring height")
            for dx, dz in ((.4, 0), (-.4, 0), (0, .4), (0, -.4)):
                nearby = witness(blob, count, FACES[key], (x+dx, reference, z+dz))
                check(abs(nearby["offset"]) < .08, "unsupported ring footprint")
        result[key] = dict(instance=iid, **got)
    return count, result


def verify(folder, plan):
    files = [folder / rel for rel in FILES]
    for path, cap in zip(files, LIMITS):
        check(ROOT in path.parents and path.resolve() == path and path.is_file() and
              0 < path.stat().st_size <= cap, "missing, redirected or oversized file")
    raw, blob = [p.read_bytes() for p in files]
    hashes = hashlib.sha256(raw).hexdigest(), hashlib.sha256(blob).hexdigest()
    check(hashes == PINS, "terrain changed")
    scene = json.loads(raw)
    points = match_scene(plan, scene)
    count, found = surfaces(blob, points)
    return dict(**plan, markerBytes=len(raw), collisionBytes=len(blob), markerSha256=hashes[0],
                collisionSha256=hashes[1], triangles=count, surfaces=found,
                pops=scene["counts"].get("popRanges", 0), exits=scene["counts"].get("exits", 0),
                arrivalConfirmed=False,
                questAdvanced=False, liveClient=False)


def check_cache():
    check(CACHE.is_dir() and CACHE.resolve() == CACHE, "missing or redirected cache")
    target = CACHE / BG
    check(target.resolve() == target and not target.is_symlink(), "redirected duty cache")
    return target


def bake(tmp, plan, level):
    os.environ.update(BLK_ROOT=str(ROOT), FFXIV_SQPACK=str(stage.NATIVE), TEMP=str(tmp), TMP=str(tmp),
                      TMPDIR=str(tmp), DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tmp / "home"), DOTNET_NOLOGO="1",
                      DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",
                      DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="true", OPENBLAS_NUM_THREADS="1")
    import bake_collision
    import _pcb as pcb
    import _scene_common as common
    spec = importlib.util.spec_from_file_location("duty_markers",
            TOOLS / "e27/blk_territories_arr/bake_scratch_markers.py")
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    common.TERRITORY_CSV = tmp / "territories.csv"
    with common.TERRITORY_CSV.open("x", encoding="utf-8", newline="") as out:
        csv.writer(out).writerows([["territory_id", "bg_path", "place_name"], [ZONE, level, plan["placeName"]]])
    expected = (plan["bgPath"], BG, [ZONE])
    check(pcb.resolve_territory(str(ZONE)) == common.resolve_territory(str(ZONE)) == expected and
          reader.SQPACK == pcb.SQPACK == stage.NATIVE, "native background mismatch")
    stage.build(tmp / "bin")
    common.SCENE_BRIDGE = tmp / "bin/SceneBridge.dll"
    pcb.BRIDGE_DLL = tmp / "bin/CollisionBridge.dll"
    check(common.SCENE_BRIDGE.is_file() and pcb.BRIDGE_DLL.is_file(), "offline bridge missing")
    pcb.DOTNET10_HOME = tmp / "home"
    pcb.RAW = tmp / "raw"
    pcb.TERRITORIES = common.TERRITORIES = tmp / "travel/cache"
    folder = pcb.TERRITORIES / BG
    reader.bake(tmp, BG)
    match_scene(plan, document(folder / FILES[0]))
    collision = bake_collision.bake(str(ZONE))
    collision_checks(plan, collision)
    check(stage.sha(folder / FILES[1]) == collision["pack"]["sha256"], "pack digest mismatch")
    report = verify(folder, plan)
    check(report["triangles"] == collision["counts"]["triangles"], "triangle count changed")
    # Keep just the two runtime files. Move on the same volume, no copies.
    ready = tmp / "verified"
    for rel in FILES:
        dest = ready / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        (folder / rel).rename(dest)
    target = check_cache()
    check(not target.exists(), "would replace existing cache")
    ready.rename(target)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--stage", action="store_true", help="create once or verify the existing cache")
    options.add_argument("--verify", action="store_true", help="verify an existing pack only")
    args = parser.parse_args()
    plan = metadata()
    target = check_cache()
    if args.verify or (args.stage and target.exists()):
        result = verify(target, plan)
    elif args.stage:
        level = check_native(plan)
        check(stage.NATIVE.is_dir() and stage.NATIVE.resolve() == stage.NATIVE and
              shutil.disk_usage(CACHE).free > 2 << 30, "missing native files or scratch space")
        with tempfile.TemporaryDirectory(dir=CACHE, prefix=".duty-") as target_dir:
            tmp = Path(target_dir)
            check(tmp.parent == CACHE and tmp.resolve() == tmp, "unsafe scratch directory")
            result = bake(tmp, plan, level)
    else:
        check_native(plan)
        result = dict(**plan, cacheExists=target.exists(), mode="plan")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
