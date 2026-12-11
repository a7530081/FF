"""Prepare a small, local, source-backed starter district from selected native city plates and props."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def accessor(gltf, binary, index):
    entry = gltf["accessors"][index]
    view = gltf["bufferViews"][entry["bufferView"]]
    size = {"SCALAR": 1, "VEC3": 3}[entry["type"]]
    dtype = {5123: "<u2", 5125: "<u4", 5126: "<f4"}[entry["componentType"]]
    values = np.frombuffer(binary, dtype=dtype, count=entry["count"] * size,
                           offset=view.get("byteOffset", 0) + entry.get("byteOffset", 0))
    return values.reshape(-1, size) if size > 1 else values


def floor_triangles(entries, lookup, excluded_materials=frozenset()):
    triangles = []
    for entry in entries:
        path = Path(lookup[entry["modelPath"]]["model"])
        gltf = read_json(path)
        binary = (path.parent / gltf["buffers"][0]["uri"]).read_bytes()
        for mesh in gltf["meshes"]:
            for part in mesh["primitives"]:
                material = gltf["materials"][part["material"]]["name"].lower()
                if "wat0" in material or "dummy" in material or material in excluded_materials:
                    continue
                vertices = accessor(gltf, binary, part["attributes"]["POSITION"])
                indices = accessor(gltf, binary, part["indices"]).reshape(-1, 3)
                local = vertices[indices]
                matrix = np.array(entry["matrix"]).reshape(4, 4)
                t = local @ matrix[:3, :3] + matrix[3, :3]
                normals = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
                # Only surfaces with a walking slope under roughly 40 degrees.
                usable = np.abs(normals[:, 1]) > .77 * np.linalg.norm(normals, axis=1)
                triangles.extend(t[usable])
    return np.array(triangles)


def sample(triangles, x, z, preferred):
    a, b, c = triangles.transpose(1, 0, 2)
    u, v = b - a, c - a
    denom = u[:, 0] * v[:, 2] - u[:, 2] * v[:, 0]
    offset_x, offset_z = x - a[:, 0], z - a[:, 2]
    p = (offset_x * v[:, 2] - offset_z * v[:, 0]) / denom
    q = (u[:, 0] * offset_z - u[:, 2] * offset_x) / denom
    inside = (p >= -1e-5) & (q >= -1e-5) & (p + q <= 1.00001)
    heights = (a[:, 1] + p * u[:, 1] + q * v[:, 1])[inside]
    return float(heights[np.argmin(abs(heights - preferred))]) if len(heights) else None


# Native positions are relative to the city's own coordinate system. Gridania's
# player-facing view looks south from its timber platform toward the Canopy.
DISTRICTS = {
    "uldah": {"center": [-47, 4.0, -141], "facing": 1, "radius": 58,
              "plates": [1, 2, 3, 4, 7, 8, 9], "floors": [],
              "landmarks": ["w1t0_b0_twr4", "w1t0_b0_twr5"]},
    "gridania": {"center": [33, 1.2004, 30], "facing": -1, "radius": 61,
                 "plates": [46, 47, 48, 67, 68, 69, 88, 89, 90], "floors": ["f1t0_a1_qup01"],
                 "landmarks": ["f1t0_b0_caf00", "f1t0_b0_mok00", "f1t0_b0_brig1"]},
    "limsa": {"center": [-230.5, 8, -115], "facing": -1, "radius": 182,
              "plates": [10, 11, 12, 13, 14, 15, 16, 18, 19, 20, 21, 22, 23, 24, 25, 32, 33, 34],
              "floors": ["s1t0_b0_snm1", "s1t0_b0_snm4"],
              "landmarks": ["s1t0_u2_sea0", "s1t0_u2_sea1", "s1t0_u2_sea2",
                            "s1t0_u2_sea3", "s1t0_u2_sea4", "s1t0_u2_rimsa",
                            "s1t0_u2_miz1", "s1t0_u1_main1", "s1t0_b0_bwg1", "s1t0_b0_bwg2",
                            "s1t0_b0_bwg3", "s1t0_b0_bwp1", "s1t0_b0_bwp3", "s1t0_u2_tie0",
                            "s1t0_u2_tie1", "s1t0_u2_esb"], "landmarkRadius": 290,
              "halfWidth": 2.5},
}


def select_instances(root, recipe, lookup, include_landmarks=False):
    selected = []
    seen = set()
    placed = read_json(root / "bg-native.json")["instances"]
    if include_landmarks:
        placed.extend(read_json(root / "npc-planmap.json")["instances"])
    for entry in placed:
        source = entry["modelPath"]
        if source not in lookup or entry["festivalId"] or entry["temporary"]:
            continue
        if entry["layer"].endswith("_"):
            continue
        distance = math.dist(entry["matrix"][12:15], recipe["center"])
        landmark = Path(source).stem in recipe["landmarks"]
        if distance > (recipe.get("landmarkRadius", 90) if landmark else recipe["radius"]):
            continue
        key = (source, tuple(round(n, 4) for n in entry["matrix"]))
        if key not in seen:
            seen.add(key)
            selected.append(entry)
    return selected


def pack_models(lookup, instances, model_dir, output_name="district.gltf"):
    # Consolidate repeated native materials and keep only images that the
    # renderer will sample. Several city tiles share the same stone textures.
    result = {"asset": {"version": "2.0", "generator": "Reimagined local town district"},
              "buffers": [], "bufferViews": [], "accessors": [], "materials": [], "meshes": [],
              "images": [], "textures": [], "nodes": [], "scenes": [], "scene": 0,
              "samplers": [{"magFilter": 9729, "minFilter": 9987}]}
    meshes, materials, textures, water = {}, {}, {}, []
    for source in sorted({entry["modelPath"] for entry in instances}):
        path = Path(lookup[source]["model"])
        gltf = read_json(path)
        deps = read_json(path.parent / "evidence.json")["dependencies"]
        native_materials = {m["path"]: m for m in read_json(path.parent / "material-audit.json")["materials"]}
        paths = {d["converted"]: d["path"] for d in deps if d.get("path") and
                 isinstance(d.get("converted"), str) and d["converted"].endswith(".png")}
        buffer_base = len(result["buffers"])
        view_base = len(result["bufferViews"])
        accessor_base = len(result["accessors"])
        for buffer in gltf["buffers"]:
            result["buffers"].append(dict(buffer, uri=path.parent.name + "/" + buffer["uri"]))
        for view in gltf["bufferViews"]:
            result["bufferViews"].append(dict(view, buffer=buffer_base + view["buffer"]))
        for attr in gltf["accessors"]:
            result["accessors"].append(dict(attr, bufferView=view_base + attr["bufferView"]))
        def remap_texture(binding):
            index = gltf["textures"][binding["index"]]["source"]
            uri = gltf["images"][index]["uri"]
            key = paths.get(uri, str(path.parent / uri))
            if key not in textures:
                image_id = len(result["images"])
                result["images"].append({"uri": path.parent.name + "/" + uri})
                textures[key] = len(result["textures"])
                result["textures"].append({"source": image_id, "sampler": 0})
            binding["index"] = textures[key]
        def add_local_texture(key, filename):
            if key not in textures:
                image_id = len(result["images"])
                result["images"].append({"uri": path.parent.name + "/" + filename})
                textures[key] = len(result["textures"])
                result["textures"].append({"source": image_id, "sampler": 0})
            return textures[key]
        for material in gltf["materials"]:
            key = material["name"]
            if key in materials:
                continue
            pbr = material["pbrMetallicRoughness"]
            native = native_materials[key]
            keys = {q["id"]: q["value"] for q in native["shaderKeys"]}
            constants = {q["id"]: q["values"] for q in native["shaderConstants"]}
            if native["shader"] == "water.shpk":
                by_source = {v: k for k, v in paths.items()}
                waves = {t["sampler"]: path.parent.name + "/" + by_source[t["path"]]
                         for t in native["textures"] if t["path"] in by_source}
                if "g_SamplerWaveMap" in waves and "g_SamplerWaveMap1" in waves:
                    water.append({"material": len(result["materials"]), "source": native["path"],
                                  "wave0": waves["g_SamplerWaveMap"], "wave1": waves["g_SamplerWaveMap1"],
                                  "tint0": constants["d315e728"], "tint1": constants["ba163700"],
                                  "surfaceTint": constants["29fa2ac1"][:3]})
            if native["shader"] == "bg.shpk":
                # Native default ignores diffuse alpha. Applying a binary mask
                # to every surface perforates solid buildings and their shadows.
                if "a9a3ee25" not in keys:
                    material["alphaMode"] = "OPAQUE"
                    material.pop("alphaCutoff", None)
                if "baseColorTexture" in pbr:
                    common = constants.get("bb99cf76", [1, 1])
                    color = constants.get("a5d02c52", [1, 1])
                    scale = [common[i] * color[i] for i in (0, 1)]
                    if scale != [1, 1]:
                        used = result.setdefault("extensionsUsed", [])
                        if "KHR_texture_transform" not in used:
                            used.append("KHR_texture_transform")
                        pbr["baseColorTexture"]["extensions"] = {"KHR_texture_transform": {"scale": scale}}
            for obj in (pbr, material):
                for k, value in obj.items():
                    if k.endswith("Texture"):
                        remap_texture(value)
            if source.startswith("bgcommon/world/aet/"):
                # The gold colour map is intentionally featureless. The
                # engraving lives in the native normal's RG channels; blue is
                # packed shader data. Reconstruct Z for glTF normal mapping.
                by_source = {v:k for k,v in paths.items()}
                samplers = {t["sampler"]:t["path"] for t in native["textures"]}
                normal = samplers.get("g_SamplerNormalMap0")
                if normal in by_source:
                    filename = "town-normal-" + by_source[normal]
                    with Image.open(path.parent/by_source[normal]) as bitmap:
                        rg = np.array(bitmap.convert("RGB"), dtype=np.float32)[:, :, :2] / 127.5 - 1
                    nz = np.sqrt(np.maximum(0, 1 - (rg*rg).sum(axis=2)))
                    rgb = np.dstack((rg,nz))
                    Image.fromarray(np.round((rgb+1)*127.5).astype("uint8")).save(path.parent/filename)
                    material["normalTexture"] = {"index": add_local_texture("normal:"+normal, filename)}
                pbr["roughnessFactor"] = .42
                if native["shader"] == "crystal.shpk" and "baseColorTexture" in pbr:
                    material["alphaMode"] = "OPAQUE"
                    material.pop("alphaCutoff", None)
                    material["emissiveTexture"] = {"index":pbr["baseColorTexture"]["index"]}
                    emission = constants["38a64362"]
                    strength = max(emission)
                    if strength > 0:
                        material["emissiveFactor"] = [value/strength for value in emission]
                        material.setdefault("extensions", {})["KHR_materials_emissive_strength"] = {"emissiveStrength": strength}
                        used = result.setdefault("extensionsUsed", [])
                        if "KHR_materials_emissive_strength" not in used:
                            used.append("KHR_materials_emissive_strength")
            materials[key] = len(result["materials"])
            result["materials"].append(material)
        indices = []
        for mesh in gltf["meshes"]:
            for part in mesh["primitives"]:
                part["attributes"] = {k: accessor_base + v for k, v in part["attributes"].items()}
                part["indices"] += accessor_base
                part["material"] = materials[gltf["materials"][part["material"]]["name"]]
            indices.append(len(result["meshes"]))
            result["meshes"].append(mesh)
        meshes[source] = indices
    for entry in instances:
        for mesh_id in meshes[entry["modelPath"]]:
            result["nodes"].append({"mesh": mesh_id, "name": Path(entry["modelPath"]).stem,
                                    "matrix": entry["matrix"]})
    result["scenes"].append({"nodes": list(range(len(result["nodes"])))})
    (model_dir / output_name).write_text(json.dumps(result, separators=(",", ":")), encoding="utf-8")
    return list(meshes), list(materials), len(textures), water


def build(city, root, source_paths):
    recipe = DISTRICTS[city]
    lookup = read_json(root / "models/model-lookup.json")
    missing = [path for path in source_paths if lookup.get(path, {}).get("status") != "converted"]
    if missing:
        raise ValueError(f"Missing city models: {missing}")
    scenery = select_instances(root, recipe, set(source_paths), city == "gridania")
    terrain = read_json(root / "terrain-selected.json")
    plates = [entry for entry in terrain["instances"] if int(Path(entry["modelPath"]).stem) in recipe["plates"]]
    if len(plates) != len(recipe["plates"]):
        raise ValueError(f"Missing terrain for {city}")
    floor = plates + [e for e in scenery if Path(e["modelPath"]).stem in recipe["floors"]]
    triangles = floor_triangles(floor, lookup)
    cx, cy, cz = recipe["center"]
    sign = recipe["facing"]
    triangles = triangles[(triangles[:, :, 0].min(axis=1) <= cx + 7) &
                          (triangles[:, :, 0].max(axis=1) >= cx - 7) &
                          (triangles[:, :, 2].min(axis=1) <= cz + 10) &
                          (triangles[:, :, 2].max(axis=1) >= cz - 10)]
    # The raised wooden dais has central cut-outs. Save those as obstacles.
    heights = []
    half_width = recipe.get("halfWidth", 6)
    for z in range(-18, 17):
        for x in range(-int(2*half_width), int(2*half_width) + 1):
            near_dais = city == "gridania" and math.hypot(x/2, z/2) < 5.7
            ground = sample(triangles, cx + sign*x/2, cz + sign*z/2, cy + int(near_dais))
            if near_dais and (math.hypot(x/2,z/2) <= 1.65 or ground is None or ground < cy - .3 or ground > cy + 1.4):
                heights.append(None)
                continue
            if ground is None or abs(ground - cy) > (1.4 if near_dais else .65):
                raise ValueError(f"Missing walkable surface in {city} at {x/2:g}, {z/2:g}: {ground}")
            heights.append(round(ground - cy, 4))
    paths, materials, textures, water = pack_models(lookup, plates + scenery, root / "models")
    info = {"city": city, "center": recipe["center"], "facing": sign,
            "sourceScene": read_json(root / "bg-native.json")["sourcePath"],
            "sourceTerrain": terrain["sourcePath"], "modelPaths": paths, "materials": materials,
            "instanceCount": len(plates) + len(scenery), "textureCount": textures, "waterInputs": water,
            "heightGrid": {"xMin": -half_width, "zMin": -9, "step": .5,
                           "width": int(4*half_width) + 1, "height": 35, "values": heights}}
    if city == "gridania":
        info["sourceLandmarkScene"] = read_json(root / "npc-planmap.json")["sourcePath"]
    (root / "district.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(f"{city}: {len(paths)} native models, {info['instanceCount']} instances, {len(materials)} materials, {textures} textures")


def recover(city, root, source_paths, args):
    # Only read the already indexed city and requested MDLs. The original
    # installation is never modified or scanned for names.
    town = {"uldah": "wil_w1/twn/w1t1", "gridania": "fst_f1/twn/f1t1", "limsa": "sea_s1/twn/s1t1"}[city]
    prefix = "bg/ffxiv/" + town
    root.mkdir(parents=True, exist_ok=True)
    dotnet, bridge = str(args.dotnet.resolve()), str(args.bridge.resolve())
    sqpack = str(args.sqpack.resolve())
    if not (root / "bg-native.json").exists():
        scene = subprocess.run([dotnet, str(args.scene_bridge.resolve()), sqpack, prefix + "/level/bg.lgb",
                                str(root / "bg-native.json")])
        # SceneBridge returns 3 for unresolved dependencies in optional layers.
        # Validate each selected model below against the resulting manifest.
        if scene.returncode not in (0, 3):
            scene.check_returncode()
    raw = root / "terrain/native-lumina.mdl"
    source = prefix + "/bgplate/terrain.tera"
    if not raw.exists():
        subprocess.run([dotnet, bridge, sqpack, source, str(raw.parent), "--raw"], check=True)
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "asset_formats"))
    from terrain_manifest import parse
    manifest = parse(raw.read_bytes(), source)
    manifest["instances"] = [entry for i, entry in enumerate(manifest["instances"])
                             if i in DISTRICTS[city]["plates"]]
    (root / "terrain-selected.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    entries = read_json(root / "bg-native.json")["instances"]
    if city == "gridania":
        interactive = root / "npc-planmap.json"
        if not interactive.exists():
            subprocess.run([dotnet, str(args.scene_bridge.resolve()), sqpack, prefix + "/level/planmap.lgb",
                            str(interactive)], check=True)
        entries.extend(read_json(interactive)["instances"])
    known = {entry["modelPath"] for entry in entries}
    if set(source_paths) - known:
        raise ValueError("City recipe references missing native LGB models")
    wanted = source_paths + [e["modelPath"] for e in manifest["instances"]]
    selection = root / "district-selection.json"
    selection.write_text(json.dumps({"instances": [{"modelPath": path} for path in wanted]}), encoding="utf-8")
    subprocess.run([sys.executable, str(Path(__file__).with_name("convert_scene_models.py")), str(selection),
                    "--cache", str(root / "models"), "--limit", str(len(wanted)), "--dotnet", dotnet,
                    "--bridge", bridge, "--sqpack", sqpack], check=True)
    lookup = read_json(root / "models/model-lookup.json")
    for source in wanted:
        folder = Path(lookup[source]["model"]).parent
        if not (folder / "material-audit.json").is_file():
            subprocess.run([dotnet, bridge, sqpack, source, str(folder), "--material-audit"], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("city", choices=DISTRICTS)
    parser.add_argument("--cache", type=Path, default=Path("state/conversion-cache/towns"))
    parser.add_argument("--sqpack", type=Path, help="Recover missing selected models and material evidence from the installed source")
    parser.add_argument("--dotnet", type=Path, default=Path("work/engine_route/dotnet10/dotnet.exe"))
    parser.add_argument("--bridge", type=Path, default=Path("tools/engine_route/AssetBridge/bin/Release/net10.0/AssetBridge.dll"))
    parser.add_argument("--scene-bridge", type=Path, default=Path("tools/scene_bridge/bin/Release/net10.0/SceneBridge.dll"))
    args = parser.parse_args()
    recipe = Path(__file__).resolve().parents[2] / "config/towns" / (args.city + ".json")
    source_paths = read_json(recipe)["modelPaths"]
    if args.sqpack:
        recover(args.city, args.cache / args.city, source_paths, args)
    build(args.city, args.cache / args.city, source_paths)
