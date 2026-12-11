"""Engineering check of a built territory scene (tools/territory/build_scene.py output).

    python tools/territory/check_scene.py 130     # or bg path / bg name
Writes evidence/territories/<bg-name>/scene.json. This verifies data completeness
(counts vs source layers, conversion, exit pairing, budgets, disk use); it is not a
rendered or visual acceptance.
"""
from __future__ import annotations

import argparse
import os
import struct
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _scene_common import EVIDENCE, ROOT, SHARED, TERRITORIES, model_dir, read_json, resolve_territory, write_json


def du(path: Path):
    total = files = 0
    for r, _d, fs in os.walk(path):
        for f in fs:
            total += os.path.getsize(os.path.join(r, f))
            files += 1
    return {"bytes": total, "mb": round(total / 2**20, 1), "files": files}


def png_size(path: Path):
    with open(path, "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("territory")
    a = p.parse_args()
    if a.territory.isdigit() or a.territory.startswith("bg/"):
        _bg, name, _ids = resolve_territory(a.territory)
    else:
        name = a.territory
    scene = TERRITORIES / name / "scene"
    manifest = read_json(scene / "manifest.json")
    inst_doc = read_json(scene / "instances.json")
    markers = read_json(scene / "markers.json")["markers"]
    problems = []
    models = {m["nativePath"]: m for m in manifest["models"]}

    # Source counts recomputed from the raw SceneBridge layer files.
    source = {}
    for layer_file in sorted((scene / "layers").glob("*.json")):
        doc = read_json(layer_file)
        inst = doc["instances"]
        c = Counter()
        for e in inst:
            c["total"] += 1
            if not e["festivalId"] and not e["temporary"]:
                c["nonFestivalByNearestLayerFlag"] += 1
            if e["effectiveFestivalId"]:
                c["festival"] += 1
            elif e["effectiveTemporary"]:
                c["temporary"] += 1
            else:
                c["base"] += 1
        err = Counter("festival shared group missing in this client" if e.get("festivalId") else "shared group missing"
                      for e in doc["errors"])
        source[layer_file.stem] = dict(c) | {
            "markers": len(doc["markers"]), "markerTypes": dict(Counter(m["type"] for m in doc["markers"])),
            "environments": len(doc["environments"]), "uniqueModelsBase": len({e["modelPath"] for e in inst if not e["effectiveFestivalId"] and not e["effectiveTemporary"]}),
            "bridgeErrors": dict(err), "unsupportedTypes": doc.get("unsupported", {}),
            "sha256": doc.get("sources", {}).get(doc["sourcePath"], {}).get("sha256")}
    base_source = sum(v.get("base", 0) for v in source.values())
    if base_source != len(inst_doc["instances"]):
        problems.append(f"base instances {len(inst_doc['instances'])} != source {base_source}")

    # Conversion coverage per instance.
    failed = {}
    for e in inst_doc["instances"] + inst_doc["plates"]:
        m = models.get(e["modelPath"])
        if m is None or m["status"] != "converted":
            failed.setdefault(e["modelPath"], {"reason": (m or {}).get("reason", "absent from model table"), "instances": 0})
            failed[e["modelPath"]]["instances"] += 1
    if failed:
        problems.append(f"{len(failed)} models not converted")

    # Pack coverage: every converted base instance and plate in exactly one pack.
    seen = Counter()
    cells = []
    tex_info = {}

    def texture_bytes(rel):
        if rel not in tex_info:
            w, h = png_size(SHARED / rel)
            tex_info[rel] = {"w": w, "h": h, "rgba8Mips": int(w * h * 4 * 4 / 3), "bc3Mips": int(w * h * 4 / 3)}
        return tex_info[rel]

    # Terrain plates live in the base pack unless the manifest says terrainPlates == "cells"
    # (build_scene.py --plates-in-cells): then each plate is in exactly one streaming cell whose
    # aabb contains it, with condition -1 and visibilityEnd 0, and the manifest carries radii.
    plate_mode = manifest.get("terrainPlates", "base")
    plate_ids = {pl["id"] for pl in inst_doc["plates"]}
    plate_pack = {}
    plate_errors = Counter()
    if plate_mode not in ("base", "cells"):
        problems.append(f"terrainPlates {plate_mode!r} unknown")
    if plate_mode == "cells":
        lr, ur = manifest.get("loadRadius"), manifest.get("unloadRadius")
        if not (isinstance(lr, (int, float)) and isinstance(ur, (int, float)) and 0 < lr < ur):
            problems.append(f"terrainPlates=cells needs 0 < loadRadius < unloadRadius (got {lr}, {ur})")
    if plate_ids & {e["id"] for e in inst_doc["instances"]}:
        problems.append("plate ids collide with base instance ids")

    def contains(outer, inner, eps=0.01):
        return all(outer[0][i] - eps <= inner[0][i] and inner[1][i] <= outer[1][i] + eps for i in range(3))

    packs = [("base", manifest["base"]["json"])] + [(k, v["json"]) for k, v in manifest["cells"].items()]
    for key, rel in packs:
        cell = read_json(scene / rel)
        draws = 0
        for g in cell["groups"]:
            for iid in g["instances"]:
                seen[iid] += 1
            if not contains(cell["aabb"], g["aabb"]):
                plate_errors["group aabb outside pack aabb"] += 1
            if plate_ids.intersection(g["instances"]):
                for iid in g["instances"]:
                    plate_pack[iid] = key
                if g["condition"] != -1 or g["visibilityEnd"] != 0:
                    plate_errors["plate group condition/visibilityEnd"] += 1
                if plate_mode == "cells":
                    if g["count"] != 1:
                        plate_errors["plate group count != 1"] += 1
                    cx, cz = (g["aabb"][0][0] + g["aabb"][1][0]) / 2, (g["aabb"][0][2] + g["aabb"][1][2]) / 2
                    if key != "base" and key != f"{int(cx // manifest['cellSize'])},{int(cz // manifest['cellSize'])}":
                        plate_errors["plate not in the cell of its XZ centre"] += 1
            draws += len(manifest["models"][g["model"]]["surfaces"])
        size = (scene / cell["bin"]).stat().st_size
        if size != cell["instances"] * 48:
            problems.append(f"{key}: bin size {size} != {cell['instances']}*48")
        texs = [texture_bytes(t) for t in cell["textures"]]
        cells.append({"cell": key, "instances": cell["instances"], "groups": len(cell["groups"]),
                      "surfaceDrawsUpperBound": draws, "triangles": cell["triangles"], "textures": len(texs),
                      "textureMBUncompressed": round(sum(t["rgba8Mips"] for t in texs) / 2**20, 1),
                      "textureMBBC3Estimate": round(sum(t["bc3Mips"] for t in texs) / 2**20, 1)})
    expected = [e["id"] for e in inst_doc["instances"] if models[e["modelPath"]]["status"] == "converted"] + \
               [pl["id"] for pl in inst_doc["plates"] if models[pl["modelPath"]]["status"] == "converted"]
    missing = [i for i in expected if seen[i] == 0]
    dupes = [i for i, n in seen.items() if n > 1]
    if missing or dupes:
        problems.append(f"pack coverage: {len(missing)} missing, {len(dupes)} duplicated")
    wrong_pack = [i for i, k in plate_pack.items() if (k == "base") != (plate_mode == "base")]
    if wrong_pack:
        problems.append(f"terrainPlates={plate_mode}: {len(wrong_pack)} plates in the wrong pack")
    for what, n in plate_errors.items():
        problems.append(f"{what}: {n}")
    plates_per_pack = Counter(plate_pack.values())

    # Exits.
    exits = []
    for e in markers.get("exits", []):
        d = e["destination"]
        exits.append({"id": e["id"], "position": e["position"], "shape": (e.get("trigger") or {}).get("shape"),
                      "destinationTerritory": d["territoryType"], "placeName": d["placeName"],
                      "destInstanceId": d["destInstanceId"], "paired": d["paired"],
                      "destinationPopRange": d["popRange"]["position"] if d["popRange"] else None})
        if not d["paired"]:
            if d["destInstanceId"] == 0 and d.get("returnInstanceId") == 0:
                # 132 ExitRange 4204868 and 133 ExitRange 4205073: unit-scale box, no destination, no return, direction 0
                # (see territory-pipeline.md, "Exits without a destination"). Reported, not counted as a problem.
                exits[-1]["placeholder"] = True
            else:
                problems.append(f"exit {e['id']} unpaired")

    # Material path histogram (per instance surface).
    shader_hist = Counter()
    for e in inst_doc["instances"] + inst_doc["plates"]:
        m = models[e["modelPath"]]
        for s in m.get("surfaces", []):
            shader_hist[s["path"]] += 1
    no_sidecar = sorted(m["nativePath"] for m in manifest["models"] if m["status"] == "converted" and not m["hasBgSidecar"])
    no_sidecar_instances = sum(1 for e in inst_doc["instances"] if e["modelPath"] in set(no_sidecar))

    # Conditions.
    cond_counts = Counter(e["condition"] for e in inst_doc["instances"])
    conditions = [c | {"instances": cond_counts[i]} for i, c in enumerate(inst_doc["conditions"])]

    # Disk use.
    used_models = [model_dir(m) for m in models]
    model_bytes = sum(du(d)["bytes"] for d in used_models)
    texture_set = {t for m in manifest["models"] for t in m.get("textures", [])}
    texture_disk = sum((SHARED / t).stat().st_size for t in texture_set)
    disk = {"sceneDir": du(scene), "sharedModelsForThisScene": {"mb": round(model_bytes / 2**20, 1), "models": len(used_models)},
            "sharedTexturesReferenced": {"mb": round(texture_disk / 2**20, 1), "textures": len(texture_set)},
            "sharedStoreTotal": {"models": du(SHARED / "models"), "textures": du(SHARED / "textures"),
                                 "texturesGodot": du(SHARED / "textures-godot") if (SHARED / "textures-godot").exists() else None}}
    old = ROOT / "state/conversion-cache/towns/uldah"
    if name == "w1t1" and old.exists():
        disk["previousCropCache_towns_uldah"] = du(old)

    music = markers.get("musicRanges", [])
    total_tex = [texture_bytes(t) for t in texture_set]
    report = {
        "scope": "Engineering data check of the offline scene build. Not rendered, not visual acceptance.",
        "checkedAt": time.strftime("%Y-%m-%dT%H:%M:%S"), "bg": manifest["bg"], "territoryTypes": manifest["territoryTypes"],
        "manifestToolVersion": manifest["toolVersion"], "sceneBridgeVersion": manifest["sceneBridgeVersion"],
        "ok": not problems, "problems": problems,
        "counts": {
            "sourceLayers": source,
            "baseInstances": len(inst_doc["instances"]), "baseModels": manifest["counts"]["baseModels"],
            "plates": len(inst_doc["plates"]), "tera": manifest["terrain"],
            "modelsConverted": sum(m["status"] == "converted" for m in models.values()), "modelsTotal": len(models),
            "packedInstances": sum(seen.values()), "expectedPacked": len(expected),
            "terrainPlates": plate_mode, "loadRadius": manifest.get("loadRadius"), "unloadRadius": manifest.get("unloadRadius"),
            "platesPerPack": dict(sorted(plates_per_pack.items())),
            "markers": {k: len(v) for k, v in markers.items()},
            "musicRanges": len(music), "musicSituations": sorted({m["situation"] for m in music}),
            "eventNpcs": len(markers.get("eventNpcs", [])),
        },
        "baseDefinition": "Instance excluded when its own layer or the root LGB layer that placed its shared group carries a festival id, or either layer is temporary. The historical nearest-layer flag alone counts festival shared-group contents as base (nonFestivalByNearestLayerFlag).",
        "conversionFailures": failed,
        "exits": exits,
        "materialPathPerInstanceSurface": dict(shader_hist.most_common()),
        "modelsWithoutBgSidecar": {"models": len(no_sidecar), "instances": no_sidecar_instances,
                                   "reason": "Models listed here have no bg-materials.json sidecar. AssetBridge emits the sidecar and COLOR_0 for native paths starting with 'bg/' or 'bgcommon/' (bgcommon accepted 2026-12-04); a model here was converted by an older bridge or a path outside both prefixes.",
                                   "examples": no_sidecar[:12]},
        "conditions": conditions,
        "budgets": {
            "cellSize": manifest["cellSize"],
            "maxCellInstances": max(c["instances"] for c in cells[1:]) if len(cells) > 1 else 0,
            "maxCellTriangles": max(c["triangles"] for c in cells[1:]) if len(cells) > 1 else 0,
            "maxCellTextureMBUncompressed": max(c["textureMBUncompressed"] for c in cells),
            "totalTextureMBUncompressed": round(sum(t["rgba8Mips"] for t in total_tex) / 2**20, 1),
            "totalTextureMBBC3Estimate": round(sum(t["bc3Mips"] for t in total_tex) / 2**20, 1),
            "basePack": cells[0], "cells": cells[1:],
        },
        "disk": disk,
    }
    out = EVIDENCE / name / "scene.json"
    write_json(out, report, indent=1)
    print(f"{name}: ok={report['ok']} problems={problems} base={len(inst_doc['instances'])} plates={len(inst_doc['plates'])} "
          f"models={report['counts']['modelsConverted']}/{len(models)} exits={sum(x['paired'] for x in exits)}/{sum(not x.get('placeholder') for x in exits)}(+{sum(bool(x.get('placeholder')) for x in exits)} placeholder) "
          f"cells={len(cells)-1} -> {out}")


if __name__ == "__main__":
    main()
