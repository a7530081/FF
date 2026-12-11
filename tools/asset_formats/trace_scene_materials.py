"""Trace a rendered arena to cached native instances and material dependencies.

Reads existing manifests/caches only; never rescans or changes the installation.
Bounds use exported accessor positions, transformed with the scene row-vector matrix.
"""
import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path


def trace(cache, center, radius):
    manifest = cache / "scene-native.json"
    lookup_file = cache / "models/model-lookup.json"
    lookup = json.loads(lookup_file.read_text(encoding="utf-8"))
    lookup = lookup.get("models", lookup)
    rows = []
    for item in json.loads(manifest.read_text(encoding="utf-8"))["instances"]:
        matrix = item.get("matrix", [])
        entry = lookup.get(item.get("modelPath"))
        if len(matrix) != 16 or not entry:
            continue
        distance = math.dist(matrix[12:15], center)
        if distance > radius:
            continue
        model_path = Path(entry.get("model", entry.get("gltf")))
        gltf = json.loads(model_path.read_text(encoding="utf-8"))
        points = []
        for mesh in gltf["meshes"]:
            for primitive in mesh["primitives"]:
                accessor = gltf["accessors"][primitive["attributes"]["POSITION"]]
                for point in itertools.product(*zip(accessor["min"], accessor["max"])):
                    points.append([sum(point[k] * matrix[k * 4 + j] for k in range(3)) + matrix[12 + j] for j in range(3)])
        low = [min(p[j] for p in points) for j in range(3)]
        high = [max(p[j] for p in points) for j in range(3)]
        evidence_file = Path(entry.get("evidence", model_path.parent / "evidence.json"))
        evidence = json.loads(evidence_file.read_text(encoding="utf-8"))
        rows.append({"native_path": item["modelPath"], "instance_id": item.get("InstanceId"),
                     "layer": item.get("layer"), "source_visible": item.get("visible"),
                     "origin_distance": distance, "matrix": matrix, "world_bounds": {"min": low, "max": high},
                     "model": str(model_path), "model_sha256": hashlib.sha256(model_path.read_bytes()).hexdigest(),
                     "dependencies": evidence.get("dependencies", [])})
    return {"center": center, "origin_radius": radius, "instances": rows,
            "source_manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
            "limitation": "Origin-radius follows current client selection. Bounds are transformed accessor AABBs; native visibility predicates and original shader evaluation remain unresolved."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--center", type=float, nargs=3, default=[224, -39.29175, -144])
    parser.add_argument("--radius", type=float, default=55)
    args = parser.parse_args()
    report = trace(args.cache, args.center, args.radius)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"instances": len(report["instances"]), "output": str(args.output)}))
