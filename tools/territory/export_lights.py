"""Export the game's own local-light and environment-volume data of one territory as a sidecar.

    python tools/territory/export_lights.py w1t1 [w1t2 w1f1 f1r1 ...]   (bg name or TerritoryType id)

Inputs (read only, never rebuilt here): state/conversion-cache/territories/<bg>/scene/layers/{bg,planevent,planmap,planlive}.json
(SceneBridge output of build_scene.py; its `environments` list already holds every LayLight, EnvSet and EnvLocation
instance with the full native matrix, shared-group chain included) and scene/manifest.json (cell size and layer
conditions). The installed TC client is read through AssetBridge --raw, one file at a time, for the EnvSet ENVB
files and the EnvLocation AMB files. The bridges and build_scene.py are not touched.

Output: state/conversion-cache/territories/<bg>/lighting/lights.json (+ lighting/raw/<name>/native-lumina.mdl cache).
See docs/territory-pipeline.md, section "Lighting".
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "asset_formats"))
from _scene_common import (ASSET_BRIDGE, DOTNET, SQPACK, TERRITORIES, bridge_env,  # noqa: E402
                           read_json, resolve_territory, write_json)
from inspect_environment import inspect  # noqa: E402

TOOL_VERSION = "export_lights-1"
LAYER_FILES = ("bg", "planevent", "planmap", "planlive")
NOON = 43200.0
LIGHT_TYPES = {1: "directional", 2: "point", 3: "spot", 4: "plane", 5: "line", 6: "specular"}
ENV_SHAPES = {1: "ellipsoid", 2: "cuboid", 3: "cylinder"}


def matrix_scale(m):
    return [math.sqrt(m[i * 4] ** 2 + m[i * 4 + 1] ** 2 + m[i * 4 + 2] ** 2) for i in range(3)]


def inverse_rows(m):
    """Inverse of a native row-vector 4x4 (affine) matrix, as a flat list of 16."""
    a = [[m[r * 4 + c] for c in range(4)] for r in range(4)]
    n = 4
    aug = [a[r][:] + [1.0 if r == c else 0.0 for c in range(n)] for r in range(n)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(aug[r][col]))
        if abs(aug[pivot][col]) < 1e-12:
            return None
        aug[col], aug[pivot] = aug[pivot], aug[col]
        p = aug[col][col]
        aug[col] = [v / p for v in aug[col]]
        for r in range(n):
            if r != col:
                f = aug[r][col]
                aug[r] = [v - f * w for v, w in zip(aug[r], aug[col])]
    return [aug[r][n + c] for r in range(n) for c in range(n)]


def inside_volume(volume, point):
    inv = volume["inverse"]
    if inv is None:
        return False
    x = point[0] * inv[0] + point[1] * inv[4] + point[2] * inv[8] + inv[12]
    y = point[0] * inv[1] + point[1] * inv[5] + point[2] * inv[9] + inv[13]
    z = point[0] * inv[2] + point[1] * inv[6] + point[2] * inv[10] + inv[14]
    shape = volume["shape"]
    if shape == 2:
        return abs(x) <= 1 and abs(y) <= 1 and abs(z) <= 1
    if shape == 3:
        return x * x + z * z <= 1 and abs(y) <= 1
    return x * x + y * y + z * z <= 1


def root_layer_id(identity: str):
    parts = identity.split("/")
    # bg/ffxiv/.../level/bg.lgb/<rootLayerId>/<instanceId>[/<nested ...>]
    for i, part in enumerate(parts):
        if part.endswith(".lgb") and i + 1 < len(parts):
            try:
                return int(parts[i + 1])
            except ValueError:
                return None
    return None


def fetch(native: str, folder: Path) -> Path | None:
    file = folder / "native-lumina.mdl"
    if not file.is_file():
        folder.mkdir(parents=True, exist_ok=True)
        result = subprocess.run([str(DOTNET), str(ASSET_BRIDGE), str(SQPACK), native, str(folder), "--raw"],
                                capture_output=True, text=True, env=bridge_env())
        if result.returncode != 0 or not file.is_file():
            return None
    return file


def frame_values(frame):
    return {k: v for k, v in frame.items() if k not in ("offset",)}


def summarise_envb(report):
    owners = {}
    for section in report["sections"]:
        entry = {"cycleSeconds": section["cycle_seconds"], "kinds": {}}
        for timeline in section["timelines"]:
            entry["kinds"][str(timeline["kind"])] = {"frames": len(timeline["frames"])}
            if timeline["kind"] in (0, 13):
                entry["kinds"][str(timeline["kind"])]["keyframes"] = [frame_values(f) for f in timeline["frames"]]
        owners[str(section["owner_id"])] = entry
    return {"sha256": report["sha256"], "bytes": report["bytes"], "owners": owners}


def summarise_amb(report):
    slots = defaultdict(list)
    for frame in report["frames"]:
        slots[frame["weather_slot"]].append(frame)
    out = {}
    for slot, frames in slots.items():
        frames.sort(key=lambda f: f["time_seconds"])
        nearest = min(frames, key=lambda f: abs(f["time_seconds"] - NOON))
        out[str(slot)] = {"keyframeTimes": [f["time_seconds"] for f in frames], "noonNearest": {
            "time_seconds": nearest["time_seconds"], "red": nearest["red"], "green": nearest["green"], "blue": nearest["blue"]}}
    return {"sha256": report["sha256"], "bytes": report["bytes"], "skyVisibilitySh": report["sky_visibility_sh"], "slots": out}


def export(bg: str, force_fetch=False) -> dict:
    base = TERRITORIES / bg
    scene = base / "scene"
    manifest = read_json(scene / "manifest.json")
    cell_size = float(manifest.get("cellSize", 64.0))
    out_dir = base / "lighting"
    lights, volumes, locations, sources = [], [], [], {}
    gated = Counter()
    for name in LAYER_FILES:
        path = scene / "layers" / f"{name}.json"
        if not path.is_file():
            continue
        data = read_json(path)
        sources[name] = {"file": str(path.relative_to(TERRITORIES.parent.parent)).replace("\\", "/"),
                         "toolVersion": data.get("toolVersion"),
                         "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        roots = {int(layer["LayerId"]): layer for layer in data.get("layers", [])}
        for item in data.get("environments", []):
            kind = item["type"]
            native = item["nativeData"]
            m = item["matrix"]
            if kind == "LayLight":
                root = roots.get(root_layer_id(item["id"]) or -1, {})
                ref = root.get("layerSetReferenceType", "All")
                reasons = []
                if root.get("festivalId"):
                    reasons.append("festival")
                if root.get("temporary"):
                    reasons.append("temporary")
                # build_scene.py: a bg-file root layer with an Include layer-set is hidden by default
                # (visibleByDefault = ref in (All, Exclude)); plan-layer Include layers are fixtures and stay.
                if name == "bg" and ref == "Include":
                    reasons.append("layer-set include")
                colour = native["DiffuseColorHDRI"]
                scale = matrix_scale(m)
                record = {
                    "id": item["id"], "file": name, "layer": item["layer"], "rootLayerId": root_layer_id(item["id"]),
                    "type": native["LightType"], "typeName": LIGHT_TYPES.get(native["LightType"], "?"),
                    "pos": [round(v, 5) for v in m[12:15]], "basis": [round(v, 6) for v in m[0:3] + m[4:7] + m[8:11]],
                    "scale": [round(v, 4) for v in scale],
                    "rgb": [colour["Red"], colour["Green"], colour["Blue"]], "intensity": colour["Intensity"],
                    "attenuation": native["Attenuation"], "rangeRate": native["RangeRate"],
                    "pointLightType": native["PointLightType"], "coneDegree": native["ConeDegree"],
                    "coneCoefficient": native["AttenuationConeCoefficient"], "specular": bool(native["SpecularEnabled"]),
                    "bgShadow": bool(native["BGShadowEnabled"]), "characterShadow": bool(native["CharacterShadowEnabled"]),
                    "followsDirectional": bool(native["FollowsDirectionalLight"]),
                    "gatedOff": reasons,
                }
                if reasons:
                    gated[",".join(reasons)] += 1
                lights.append(record)
            elif kind == "EnvSet":
                inv = inverse_rows(m)
                volumes.append({"id": item["id"], "file": name, "layer": item["layer"], "asset": native["AssetPath"],
                                "shape": native["Shape"], "shapeName": ENV_SHAPES.get(native["Shape"], "?"),
                                "priority": native["Priority"], "effectiveRange": native["EffectiveRange"],
                                "interpolationMs": native["InterpolationTime"], "matrix": m, "inverse": inv,
                                "seasonal": "season" in native["AssetPath"].lower()})
            elif kind == "EnvLocation":
                locations.append({"id": item["id"], "pos": m[12:15], "amb": native.get("SHAmbientLightAssetPath"),
                                  "envMap": native.get("EnvMapAssetPath")})
    # Interior rule: inside an EnvSet volume of a local (non-seasonal) environment. Convention of the volume: the
    # unit shape [-1,1]^3 times the marker matrix (same as trigger volumes); checked against the Quicksand NPCs.
    interior_volumes = [i for i, v in enumerate(volumes) if not v["seasonal"]]
    for light in lights:
        inside = [i for i in interior_volumes if inside_volume(volumes[i], light["pos"])]
        light["volumes"] = inside
        light["interior"] = bool(inside)
        light["cell"] = [math.floor(light["pos"][0] / cell_size), math.floor(light["pos"][2] / cell_size)]
    for v in volumes:
        v["inverse"] = [round(x, 7) for x in v["inverse"]] if v["inverse"] else None
        v["matrix"] = [round(x, 6) for x in v["matrix"]]

    # Environment files, one at a time through AssetBridge --raw.
    envs, ambs, missing = {}, {}, []
    for asset in sorted({v["asset"] for v in volumes}):
        file = fetch(asset, out_dir / "raw" / Path(asset).stem)
        if file is None:
            missing.append(asset)
            continue
        try:
            envs[asset] = summarise_envb(inspect(file))
        except Exception as error:  # noqa: BLE001 - recorded, not hidden
            missing.append(f"{asset}: {error}")
    for loc in locations:
        asset = loc["amb"]
        if not asset:
            continue
        file = fetch(asset, out_dir / "raw" / Path(asset).stem)
        if file is None:
            missing.append(asset)
            continue
        try:
            ambs[asset] = summarise_amb(inspect(file))
        except Exception as error:  # noqa: BLE001
            missing.append(f"{asset}: {error}")

    active = [i for i, light in enumerate(lights) if not light["gatedOff"]]
    per_cell = defaultdict(lambda: [0, 0])
    for i in active:
        light = lights[i]
        key = f"{light['cell'][0]},{light['cell'][1]}"
        per_cell[key][0] += 1
        per_cell[key][1] += 1 if light["interior"] else 0
    stats = {
        "lights": len(lights), "gatedOff": dict(gated), "active": len(active),
        "activeInterior": sum(1 for i in active if lights[i]["interior"]),
        "activeExterior": sum(1 for i in active if not lights[i]["interior"]),
        "byType": dict(Counter(light["typeName"] for light in lights)),
        "withoutIntensity": sum(1 for light in lights if light["intensity"] <= 0),
        "scaleNotOne": sum(1 for light in lights if any(abs(s - 1.0) > 0.05 for s in light["scale"])),
        "cells": len(per_cell), "maxPerCell": max((v[0] for v in per_cell.values()), default=0),
        "maxInteriorPerCell": max((v[1] for v in per_cell.values()), default=0),
        "cellCellsOverSixteen": sum(1 for v in per_cell.values() if v[0] > 16),
        "volumes": len(volumes), "interiorVolumes": len(interior_volumes), "envLocations": len(locations),
    }
    sidecar = {
        "tool": TOOL_VERSION, "bg": bg, "cellSize": cell_size, "sources": sources,
        "coordinates": "native world coordinates, row-vector matrices; `basis` = matrix rows 0..2 (Godot Basis columns, as NativeScene)",
        "interiorRule": "light position inside an EnvSet volume whose ENVB is not a seasonal overlay; volume = unit shape [-1,1]^3 x matrix "
                        "(cuboid, cylinder = XZ disc with Y half-height, ellipsoid)",
        "gating": "root layer festival/temporary flag or a bg-file Include layer-set -> gatedOff (mirrors build_scene.py visibleByDefault); "
                  "festival/temporary flags inherited from shared-group parents are not in the environment records (not applied)",
        "lights": lights, "volumes": volumes, "envLocations": locations, "envb": envs, "amb": ambs,
        "stats": stats, "missingFiles": missing,
    }
    write_json(out_dir / "lights.json", sidecar)
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("territories", nargs="+")
    args = parser.parse_args()
    for arg in args.territories:
        bg = arg if (TERRITORIES / arg).is_dir() else resolve_territory(arg)[1] if isinstance(resolve_territory(arg), tuple) else arg
        print(bg, json.dumps(export(bg)), flush=True)


if __name__ == "__main__":
    main()
