"""Build the offline scene half of a territory: full instance manifest, markers,
terrain plates, shared model/texture conversion and streaming cell packs.

    python tools/territory/build_scene.py 130            # TerritoryType id
    python tools/territory/build_scene.py bg/ffxiv/wil_w1/twn/w1t2
    options: --cell-size 64 (towns) / 128 (fields), --workers 8, --force-layers,
             --retry-failed, --skip-convert

Output: state/conversion-cache/territories/<bg-name>/scene/ (keyed by bg name, since
several TerritoryType rows share one bg scene). Native files are fetched only through
SceneBridge/AssetBridge single-file lookups; the TC installation is read-only.
"""
from __future__ import annotations

import argparse
import math
import struct
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "asset_formats"))
from _scene_common import (ASSET_BRIDGE, DOTNET, LAYER_FILES, PROFILE, PYTHON_TOOL_VERSION, ROOT, SCENE_BRIDGE,
                           SHARED, SQPACK, TERRITORIES, bridge_env, model_dir, read_json, resolve_territory,
                           sha256_file, territory_rows, write_json)
import _scene_convert  # noqa: E402
from terrain_manifest import parse as parse_tera  # noqa: E402

SCENE_BRIDGE_VERSION = "scene-bridge/2026-12-04.3"
TOWN_CATEGORIES = {"city", "town", "inn", "housing"}

# Marker categories in markers.json (native LayerEntryType -> category).
MARKER_CATEGORIES = {
    "ExitRange": "exits", "PopRange": "popRanges", "MapRangeBGM": "musicRanges", "MapRange": "mapRanges",
    "CollisionBox": "collisionBoxes", "EventNPC": "eventNpcs", "BattleNPC": "battleNpcs",
    "EventObject": "eventObjects", "EventRange": "eventRanges", "Aetheryte": "aetherytes",
    "PositionMarker": "positionMarkers", "PrefetchRange": "prefetchRanges", "GimmickRange": "gimmickRanges",
    "ChairMarker": "chairMarkers", "TargetMarker": "targetMarkers", "ClientPath": "clientPaths",
    "ServerPath": "serverPaths", "QuestMarker": "questMarkers", "FateRange": "fateRanges",
    "Treasure": "treasures", "Gathering": "gathering", "VFX": "vfx", "Sound": "sounds", "LineVFX": "lineVfx",
}


def run(command, check_codes=(0,)):
    r = subprocess.run([str(c) for c in command], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=bridge_env(), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if r.returncode not in check_codes:
        raise RuntimeError(f"{command[2:4]} exit {r.returncode}: {r.stderr[-800:] or r.stdout[-800:]}")
    return r


def scene_layer(lgb: str, out: Path, force=False):
    """Run SceneBridge --full-markers for one LGB; cached by tool version."""
    if out.exists() and not force:
        try:
            cached = read_json(out)
            if cached.get("toolVersion") == SCENE_BRIDGE_VERSION and cached.get("fullMarkers"):
                return cached, "cached"
        except ValueError:
            pass
    # 3 = unresolved shared groups (festival chi/kor in TC); 4 = parser rejected file.
    r = run([DOTNET, SCENE_BRIDGE, SQPACK, lgb, out, "--full-markers"], check_codes=(0, 3, 4))
    return read_json(out), f"exit {r.returncode}"


def tera_manifest(bg_dir: str, scene: Path):
    source = bg_dir + "/bgplate/terrain.tera"
    raw = scene / "terrain/native-lumina.mdl"
    if not raw.exists():
        try:
            run([DOTNET, ASSET_BRIDGE, SQPACK, source, raw.parent, "--raw"])
        except RuntimeError as exc:
            if "FileNotFoundException" not in str(exc):
                raise
            # Instanced interiors (e.g. w1e4) have no bgplate/terrain.tera: the scene is bg.lgb instances only.
            print(f"  terrain: {source} not in the installation, building without plates", flush=True)
            return {"instances": [], "sources": {}, "sourcePath": source, "plateCount": 0, "plateSize": None, "missing": True}
    return parse_tera(raw.read_bytes(), source)


def gltf_stats(folder: Path):
    gltf = read_json(folder / "model.gltf")
    lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
    tris = 0
    surfaces = []
    for mesh in gltf["meshes"]:
        for prim in mesh["primitives"]:
            acc = gltf["accessors"][prim["attributes"]["POSITION"]]
            lo = np.minimum(lo, acc["min"])
            hi = np.maximum(hi, acc["max"])
            tris += gltf["accessors"][prim["indices"]]["count"] // 3
            surfaces.append(gltf["materials"][prim["material"]]["name"] if "material" in prim else None)
    images = [i["uri"] for i in gltf.get("images", [])]
    return lo.tolist(), hi.tolist(), tris, surfaces, images


def png_size(path: Path):
    with open(path, "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])


def bg_support(material: dict) -> str:
    """Mirror NativeBgMaterial.gd's acceptance test (same rule, evaluated offline)."""
    if material["shader"] != "bg.shpk":
        return "fallback:" + material["shader"]
    keys = material.get("keys", {})
    if keys.get("4f4f0636", "7c6fa05b") != "7c6fa05b" or "a9a3ee25" in keys:
        return "fallback:bg.shpk-variant"
    if not any(t["sampler"] == "g_SamplerColorMap0" for t in material.get("textures", [])):
        return "fallback:bg.shpk-no-map0"
    return "bg.shpk-adapter"


def model_table(paths, records):
    table = {}
    for native in sorted(paths):
        rec = records.get(native) or {}
        folder = model_dir(native)
        entry = {"nativePath": native, "status": rec.get("status", "missing")}
        if entry["status"] != "converted":
            entry["reason"] = rec.get("reason", "not converted")
            table[native] = entry
            continue
        lo, hi, tris, surfaces, images = gltf_stats(folder)
        bgm = read_json(folder / "bg-materials.json") if (folder / "bg-materials.json").exists() else {"materials": []}
        support = {m["name"]: bg_support(m) for m in bgm["materials"]}
        textures = set()
        for uri in images:
            textures.add((folder / uri).resolve())
        for m in bgm["materials"]:
            if support[m["name"]] == "bg.shpk-adapter":
                for t in m["textures"]:
                    textures.add((folder / t["file"]).resolve())
        tex_rel = sorted(Path(t).relative_to(SHARED.resolve()).as_posix() for t in textures)
        entry.update({
            "gltf": (folder / "model.gltf").relative_to(SHARED).as_posix(),
            "aabb": [lo, hi], "radius": float(np.linalg.norm(np.array(hi) - np.array(lo)) / 2),
            "triangles": tris, "surfaces": [{"material": s, "path": support.get(s, "fallback:no-bg-sidecar")} for s in surfaces],
            "hasBgSidecar": (folder / "bg-materials.json").exists(),
            "textures": tex_rel, "sourceSha256": (rec.get("source") or {}).get("sha256"),
            "outputSha256": rec.get("outputSha256"),
        })
        table[native] = entry
    return table


def world_aabb(matrix, lo, hi):
    m = np.array(matrix, dtype=np.float64).reshape(4, 4)
    corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    world = corners @ m[:3, :3] + m[3, :3]
    return world.min(axis=0), world.max(axis=0)


def multimesh_row(matrix):
    """Native row-vector matrix -> Godot MultiMesh TRANSFORM_3D buffer order (12 floats).

    Same mapping as NativeScene.gd: basis columns are the native rows 0..2."""
    m = matrix
    return [m[0], m[4], m[8], m[12], m[1], m[5], m[9], m[13], m[2], m[6], m[10], m[14]]


def visibility_end(radius, large):
    if large:
        return 0.0  # unlimited
    return float(min(1200.0, max(80.0, 30.0 * radius)))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("territory")
    p.add_argument("--cell-size", type=float, default=None, help="64 for towns, 128 for fields (default by category)")
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--force-layers", action="store_true")
    p.add_argument("--retry-failed", action="store_true")
    p.add_argument("--skip-convert", action="store_true")
    p.add_argument("--reconvert-prefix", action="append", default=[], metavar="PREFIX",
                   help="re-run AssetBridge for models whose native path starts with PREFIX (repeatable), e.g. bgcommon/")
    p.add_argument("--plates-in-cells", action="store_true",
                   help="opt-in: put each terrain plate in the streaming cell containing its XZ centre instead of the "
                        "always-loaded base pack; writes terrainPlates='cells' and loadRadius/unloadRadius (metres)")
    p.add_argument("--load-radius", type=float, default=None,
                   help="with --plates-in-cells: manifest loadRadius in metres (default 2.5 x cell size)")
    p.add_argument("--unload-radius", type=float, default=None,
                   help="with --plates-in-cells: manifest unloadRadius in metres (default loadRadius + 100)")
    a = p.parse_args()
    t0 = time.time()
    bg_dir, name, territory_ids = resolve_territory(a.territory)
    rows = territory_rows()
    category = next((rows[str(i)]["category"] for i in territory_ids if str(i) in rows), "")
    cell_size = a.cell_size or (64.0 if category.lower() in TOWN_CATEGORIES else 128.0)
    scene = TERRITORIES / name / "scene"
    (scene / "layers").mkdir(parents=True, exist_ok=True)
    print(f"{bg_dir} ({name}) territories={territory_ids} category={category} cell={cell_size}", flush=True)

    # 1. Layers -----------------------------------------------------------------
    layer_docs, layer_runs = {}, {}
    for layer in LAYER_FILES:
        doc, how = scene_layer(f"{bg_dir}/level/{layer}.lgb", scene / "layers" / f"{layer}.json", a.force_layers)
        layer_docs[layer], layer_runs[layer] = doc, how
        print(f"  layer {layer}: {len(doc['instances'])} BG, {len(doc['markers'])} markers, {len(doc['errors'])} errors ({how})", flush=True)

    # 2. Terrain ----------------------------------------------------------------
    tera = tera_manifest(bg_dir, scene)
    plates = tera["instances"]

    # 3. Instance manifest --------------------------------------------------------
    instances, festival_counts, source_counts = [], Counter(), {}
    conditions, cond_index = [], {}
    for layer, doc in layer_docs.items():
        layer_info = {l["LayerId"]: l for l in doc.get("layers", [])}
        counts = Counter()
        for e in doc["instances"]:
            counts["total"] += 1
            if e["effectiveFestivalId"]:
                counts["festival"] += 1
                festival_counts[e["effectiveFestivalId"]] += 1
                if not e["festivalId"]:
                    counts["festivalViaRootLayer"] += 1
                continue
            if e["effectiveTemporary"]:
                counts["temporary"] += 1
                continue
            counts["base"] += 1
            root = layer_info.get(e["rootLayerId"], {})
            ref = root.get("layerSetReferenceType", "All")
            key = (layer, e["rootLayer"], ref, tuple(root.get("layerSets", [])), root.get("versionMask", 0))
            if key not in cond_index:
                cond_index[key] = len(conditions)
                conditions.append({
                    "layerFile": layer, "rootLayer": e["rootLayer"], "rootLayerId": e["rootLayerId"],
                    "layerSetReferenceType": ref, "layerSets": list(key[3]), "versionMask": key[4],
                    "underscoreSuffix": e["rootLayer"].endswith("_"),
                    # Inferred default (not verified against LVB/TerritoryType layer sets):
                    # unconditional and Exclude-type layers shown, Include-type hidden.
                    "visibleByDefault": ref in ("All", "Exclude"),
                })
            instances.append({
                "id": e["id"], "layerFile": layer, "modelPath": e["modelPath"], "matrix": e["matrix"],
                "layer": e["layer"], "rootLayer": e["rootLayer"], "condition": cond_index[key],
                "festivalId": e["festivalId"], "temporary": e["temporary"],
                "sharedGroups": e.get("sharedGroups", []), "collisionPath": e.get("collisionPath"),
                "collisionType": e.get("collisionType"), "renderShadow": e.get("renderShadow"),
                "nativeVisibleFlag": e.get("visible"),
            })
        source_counts[layer] = dict(counts)
    # Plan-layer Include conditions (LVD_aetheryte_01, LVD_townportal_01, ...) hold the
    # aetheryte crystal, aethernet shards and similar fixtures: shown by default. When two
    # conditions place identical instances (e.g. LVD_5th_etc duplicates LVD_aetheryte_01),
    # only the one with the lowest layer-set id is shown. Inferred policy, not LVB-verified.
    signature = defaultdict(set)
    for e in instances:
        signature[e["condition"]].add((e["modelPath"], tuple(round(v, 2) for v in e["matrix"][12:15])))
    for i, c in enumerate(conditions):
        c["defaultReason"] = "unconditional/Exclude layer" if c["visibleByDefault"] else "Include layer-set (bg)"
        if c["layerFile"] != "bg" and c["layerSetReferenceType"] == "Include":
            c["visibleByDefault"], c["defaultReason"] = True, "plan-layer Include fixture"
    shown = sorted((i for i, c in enumerate(conditions) if c["visibleByDefault"] and c["layerFile"] != "bg"),
                   key=lambda i: (min(conditions[i]["layerSets"] or [0]), conditions[i]["rootLayer"]))
    for n, i in enumerate(shown):
        for j in shown[:n]:
            if conditions[j]["visibleByDefault"] and signature[i] and signature[i] == signature[j]:
                conditions[i]["visibleByDefault"] = False
                conditions[i]["defaultReason"] = "duplicate of " + conditions[j]["rootLayer"]
                break
    for plate in plates:
        plate["condition"] = None
    base_models = sorted({e["modelPath"] for e in instances})
    plate_models = sorted({pl["modelPath"] for pl in plates})
    print(f"  base instances {len(instances)} ({len(base_models)} models), plates {len(plates)}", flush=True)

    # 4. Markers -------------------------------------------------------------------
    markers = defaultdict(list)
    for layer, doc in layer_docs.items():
        for m in doc["markers"]:
            cat = MARKER_CATEGORIES.get(m["type"], "other")
            item = {k: m.get(k) for k in ("id", "InstanceId", "Name", "type", "layer", "layerId", "rootLayerId",
                                          "festivalId", "effectiveFestivalId", "effectiveTemporary", "layerSets",
                                          "position", "matrix", "transform", "trigger")}
            item["layerFile"] = layer
            nd = m.get("nativeData") or {}
            if m["type"] in ("MapRangeBGM", "MapRange"):
                item.update(situation=m.get("situation"), zoneInOnly=m.get("zoneInOnly"), shape=m.get("shape"),
                            priority=m.get("Priority"), enabled=m.get("enabled"), bgmEnabled=m.get("bgmEnabled"),
                            map=nd.get("Map"), placeNameBlock=nd.get("PlaceNameBlock"), placeNameSpot=nd.get("PlaceNameSpot"),
                            weather=nd.get("Weather"), mapEnabled=nd.get("MapEnabled"), weatherEnabled=nd.get("WeatherEnabled"))
            else:
                item["nativeData"] = nd
            markers[cat].append(item)
    # Exit pairing: destination PopRange in the destination territory's plan layers.
    dest_cache = {}

    def dest_markers(territory):
        if territory in dest_cache:
            return dest_cache[territory]
        row = rows.get(str(territory))
        found = {}
        if row:
            dbg, dname, _ = resolve_territory(str(territory))
            for layer in ("planmap", "planevent", "planlive"):
                own = TERRITORIES / dname / "scene" / "layers" / f"{layer}.json"
                path = own if own.exists() else scene / "destinations" / f"{dname}-{layer}.json"
                try:
                    doc, _how = scene_layer(f"{dbg}/level/{layer}.lgb", path)
                except RuntimeError:
                    continue
                for m in doc["markers"]:
                    if m["type"] == "PopRange":
                        found.setdefault(m["InstanceId"], dict(m, layerFile=layer, bg=dbg))
        dest_cache[territory] = (row, found)
        return dest_cache[territory]

    for exit_ in markers["exits"]:
        nd = exit_["nativeData"]
        dest_t = nd.get("TerritoryType")
        row, pops = dest_markers(dest_t)
        pop = pops.get(nd.get("DestInstanceId"))
        exit_["destination"] = {
            "territoryType": dest_t, "zoneId": nd.get("ZoneId"), "destInstanceId": nd.get("DestInstanceId"),
            "returnInstanceId": nd.get("ReturnInstanceId"), "exitType": nd.get("ExitType"), "index": nd.get("Index"),
            "bg": row["bg_path"] if row else None, "placeName": row["place_name"] if row else None,
            "paired": pop is not None,
            "popRange": None if pop is None else {k: pop.get(k) for k in ("id", "InstanceId", "position", "matrix", "transform", "layerFile", "nativeData")},
        }
    marker_counts = {k: len(v) for k, v in markers.items()}
    print(f"  markers {marker_counts}", flush=True)

    # 5. Conversion ------------------------------------------------------------------
    all_models = sorted(set(base_models) | set(plate_models))
    if a.skip_convert:
        records = {}
        for native in all_models:
            rp = model_dir(native) / "conversion.json"
            records[native] = read_json(rp) if rp.exists() else {"status": "missing", "reason": "not converted (--skip-convert)"}
    else:
        records = _scene_convert.convert_all(all_models, a.workers, retry_failed=a.retry_failed, progress=True,
                                                reconvert_prefixes=a.reconvert_prefix)
    table = model_table(all_models, records)
    model_ids = {path: i for i, path in enumerate(all_models)}

    # 6. Cells -----------------------------------------------------------------------
    cells = defaultdict(lambda: defaultdict(list))   # cell -> (model, cond) -> [instance]
    base_pack = defaultdict(list)
    skipped = Counter()
    for e in instances:
        m = table[e["modelPath"]]
        if m["status"] != "converted":
            skipped[e["modelPath"]] += 1
            continue
        lo, hi = world_aabb(e["matrix"], *m["aabb"])
        radius = float(np.linalg.norm(hi - lo) / 2)
        center = (lo + hi) / 2
        rec = (e, lo, hi, radius)
        if radius > cell_size:
            base_pack[(model_ids[e["modelPath"]], e["condition"])].append(rec)
        else:
            cells[(math.floor(center[0] / cell_size), math.floor(center[2] / cell_size))][(model_ids[e["modelPath"]], e["condition"])].append(rec)
    for pl in plates:
        m = table[pl["modelPath"]]
        if m["status"] != "converted":
            skipped[pl["modelPath"]] += 1
            continue
        lo, hi = world_aabb(pl["matrix"], *m["aabb"])
        rec = (pl, lo, hi, float(np.linalg.norm(hi - lo) / 2))
        if a.plates_in_cells:
            # Cell = XZ centre of the plate; write_pack's cell aabb is the union of its group aabbs,
            # so it grows to contain the whole plate (TerritoryStream selects by cell-AABB distance).
            center = (lo + hi) / 2
            key = (math.floor(center[0] / cell_size), math.floor(center[2] / cell_size))
            cells[key][(model_ids[pl["modelPath"]], -1)].append(rec)
        else:
            base_pack[(model_ids[pl["modelPath"]], -1)].append(rec)

    pack_dir = scene / "cells"
    pack_dir.mkdir(exist_ok=True)
    for old in pack_dir.glob("*"):
        old.unlink()

    def write_pack(stem, groups, large):
        floats, out_groups = [], []
        offset = 0
        tris = 0
        textures = set()
        lo_all, hi_all = np.full(3, np.inf), np.full(3, -np.inf)
        for (mid, cond), recs in sorted(groups.items()):
            model = table[all_models[mid]]
            g_lo = np.min([r[1] for r in recs], axis=0)
            g_hi = np.max([r[2] for r in recs], axis=0)
            lo_all, hi_all = np.minimum(lo_all, g_lo), np.maximum(hi_all, g_hi)
            radius = max(r[3] for r in recs)
            for r in recs:
                floats.extend(multimesh_row(r[0]["matrix"]))
            out_groups.append({"model": mid, "condition": cond, "offset": offset, "count": len(recs),
                               "aabb": [g_lo.round(3).tolist(), g_hi.round(3).tolist()],
                               "visibilityEnd": visibility_end(radius, large or cond == -1),
                               "maxInstanceRadius": round(radius, 3),
                               "instances": [r[0]["id"] for r in recs]})
            offset += len(recs)
            tris += model["triangles"] * len(recs)
            textures.update(model["textures"])
        data = np.array(floats, dtype="<f4").tobytes()
        (pack_dir / f"{stem}.bin").write_bytes(data)
        info = {"bin": f"cells/{stem}.bin", "binSha256": sha256_file(pack_dir / f"{stem}.bin"), "groups": out_groups,
                "instances": offset, "triangles": tris, "textures": sorted(textures),
                "aabb": [lo_all.round(3).tolist(), hi_all.round(3).tolist()] if out_groups else [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]}   # empty pack (no base instances, e.g. interiors without plates): +/-inf is not JSON
        write_json(pack_dir / f"{stem}.json", info)
        return {k: info[k] for k in ("instances", "triangles", "aabb")} | {"groups": len(out_groups), "textures": len(textures), "json": f"cells/{stem}.json"}

    base_info = write_pack("base", base_pack, True)
    cell_index = {}
    for (cx, cz), groups in sorted(cells.items()):
        cell_index[f"{cx},{cz}"] = write_pack(f"c_{cx}_{cz}", groups, False) | {"cell": [cx, cz]}

    # 7. Outputs ---------------------------------------------------------------------
    write_json(scene / "instances.json", {"bg": bg_dir, "territoryTypes": territory_ids, "conditions": conditions,
                                          "instances": instances, "plates": plates}, indent=None)
    write_json(scene / "markers.json", {"bg": bg_dir, "territoryTypes": territory_ids, "counts": marker_counts,
                                        "markers": markers}, indent=1)
    sources = {}
    for layer, doc in layer_docs.items():
        for path, info in doc.get("sources", {}).items():
            sources[path] = info
    sources.update(tera["sources"])
    manifest = {
        "toolVersion": PYTHON_TOOL_VERSION, "sceneBridgeVersion": SCENE_BRIDGE_VERSION, "builtAt": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "bg": bg_dir, "name": name, "territoryTypes": territory_ids, "category": category,
        "tools": {"sceneBridgeSha256": sha256_file(SCENE_BRIDGE), "assetBridgeSha256": sha256_file(ASSET_BRIDGE),
                  "profile": PROFILE},
        "sharedRoot": "../../../shared", "cellSize": cell_size,
        "coordinateConvention": "Native world coordinates (row-vector matrices). Cell bins hold Godot MultiMesh TRANSFORM_3D rows: basis columns = native matrix rows 0..2, origin = row 3 (same as NativeScene.gd).",
        "layerRuns": layer_runs, "sourceCounts": source_counts, "festivalInstanceCounts": dict(sorted(festival_counts.items())),
        "terrain": {"source": tera["sourcePath"], "plateCount": tera["plateCount"], "plateSize": tera["plateSize"]},
        "counts": {"baseInstances": len(instances), "baseModels": len(base_models), "plates": len(plates),
                   "modelsConverted": sum(m["status"] == "converted" for m in table.values()),
                   "modelsFailed": sum(m["status"] != "converted" for m in table.values()),
                   "instancesSkippedUnconverted": sum(skipped.values()), "cells": len(cell_index), "markers": marker_counts},
        "conditions": conditions,
        "models": [table[path] for path in all_models],
        "base": base_info, "cells": cell_index, "sources": sources,
        "visibilityPolicy": "visibilityEnd = clamp(30 x max instance bounding radius, 80, 1200) m; models larger than one cell and all terrain plates are in the always-loaded base pack with no range. Inferred engineering values, not native LOD distances.",
        "limitations": [
            "Layer-set conditions (LVB/TerritoryType layer sets), festival phases, door states and shared-group overrides are preserved, not evaluated.",
            "Native IsVisible flag reads 0 for every BG instance with the current parser and is not used.",
            "EventObject (EObj) and EventNPC models are placements only; their models come from sheets and are not part of these packs.",
            "Lights, VFX, sounds and environment sets are carried in the layer files, not rendered by the cell packs.",
        ],
    }
    if a.plates_in_cells:
        load_radius = a.load_radius if a.load_radius is not None else 2.5 * cell_size
        unload_radius = a.unload_radius if a.unload_radius is not None else load_radius + 100.0
        plate_cells = Counter(f"{k[0]},{k[1]}" for k, groups in cells.items()
                              for (mid, cond), recs in groups.items() if cond == -1 for _ in recs)
        manifest.update({
            "terrainPlates": "cells", "loadRadius": load_radius, "unloadRadius": unload_radius,
            "platesPerCell": dict(sorted(plate_cells.items())),
            "visibilityPolicy": "visibilityEnd = clamp(30 x max instance bounding radius, 80, 1200) m; models larger than one cell are in the always-loaded base pack with no range. Terrain plates (--plates-in-cells) are in the streaming cell containing their XZ centre (condition -1, visibilityEnd 0) and that cell's aabb contains the whole plate. Inferred engineering values, not native LOD distances.",
            "radiusPolicy": f"loadRadius {load_radius:g} m / unloadRadius {unload_radius:g} m: XZ distance from the focus to the cell aabb, applied to every streaming cell (props and plates). A plate's mesh lies in its {cell_size:g} m plate square, so every plate within {load_radius:g} m ({load_radius / cell_size:g} cells) of the focus is resident; the {unload_radius - load_radius:g} m gap is hysteresis against load/unload churn at cell borders. Engineering choice, not a native streaming distance.",
        })
    # Without the flag the manifest is unchanged (no terrainPlates key = plates in base, as before).
    write_json(scene / "manifest.json", manifest, indent=1)
    try:  # material backface flag into the bg-materials.json sidecars (docs/territory-pipeline.md, "Sidecar cull flag")
        import sidecar_flags
        flags = sidecar_flags.annotate([name])[name]
        print(f"  sidecar flags: {flags['twoSidedUnique']} of {flags['uniqueMaterials']} materials two-sided", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"  sidecar flags failed: {exc}", flush=True)
    try:  # BC3 bake of the height-blend normal maps (docs/territory-pipeline.md, "Height-blend normal maps, BC3 bake")
        import subprocess
        r = subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "bake_height_normals.py"), name],
                           capture_output=True, text=True, errors="replace")
        first = (r.stdout or "").strip().splitlines()[:1]
        print(f"  height-normal bake exit {r.returncode}: {first[0] if first else (r.stderr or '')[-200:]}", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"  height-normal bake failed: {exc}", flush=True)
    print(f"done in {time.time()-t0:.0f}s: {manifest['counts']}", flush=True)


if __name__ == "__main__":
    main()
