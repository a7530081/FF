"""Client layout truth for field monsters (BattleNPC placements in the installed TC level files).

Part A (no install access): counts BattleNPC markers and LVD_BNPC*/NM layer object counts in the cached SceneBridge
layer JSONs of every ARR field map (state/conversion-cache/territories/<bg>/scene/layers/*.json), citing the source
sha256 the cache recorded.
Part B (--raw, single-file reads only): for w1f1/w1f2/w1f3 fetches the .lvb, every .lgb it lists, .svb and .lcb through
the existing AssetBridge --raw (one file per call, install read-only), hashes them, counts object types with the
project's lgb_probe (type 9 = BattleNPC is the only type used), decodes planner.lgb BattleNPC records with the variant
SceneBridge, and reports what PopRange / EventNPC carry.

Run:  python -I -B -X utf8 tools/original-client/audit_client_layout.py [--raw] [--scratch DIR]
Output: data/original-client/spawns/_client-layout-audit.json
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/scene_bridge"))
SQPACK = "D:/Download/FINAL FANTASY XIV TC/game/sqpack"
DOTNET = ROOT / "work/engine_route/dotnet10/dotnet.exe"
ASSET_BRIDGE = ROOT / "tools/engine_route/AssetBridge/bin/Release/net10.0/AssetBridge.dll"
SCENE_BRIDGE_VARIANT = ROOT / "work/scene_bridge_variant/out/SceneBridge.dll"
OUT = ROOT / "data/original-client/spawns/_client-layout-audit.json"
TERRITORIES = ROOT / "state/conversion-cache/territories"
# territory id -> (bg dir, cached bg name)
MAPS = {134: "s1f1", 135: "s1f2", 137: "s1f3", 138: "s1f4", 139: "s1f5", 140: "w1f1", 141: "w1f2", 145: "w1f3", 146: "w1f4",
        147: "w1f5", 148: "f1f1", 152: "f1f2", 153: "f1f3", 154: "f1f4", 155: "r1f1", 156: "l1f1"}
RAW_TERRITORIES = {140: "w1f1", 141: "w1f2", 145: "w1f3"}
BG_ROOT = {"s1": "sea_s1", "w1": "wil_w1", "f1": "fst_f1", "r1": "roc_r1", "l1": "lak_l1"}


def bg_dir(bg):
    return f"bg/ffxiv/{BG_ROOT[bg[:2]]}/fld/{bg}"


def cached_audit():
    result = {}
    for tid, bg in MAPS.items():
        entry = {"bg": bg, "files": {}}
        for name in ("bg", "planevent", "planmap", "planlive", "planner"):
            path = TERRITORIES / bg / "scene/layers" / f"{name}.json"
            if not path.exists():
                continue
            data = json.loads(path.read_text("utf-8-sig"))
            source = data["sources"].get(data["sourcePath"], {})
            types = collections.Counter(str(m.get("type")) for m in data.get("markers", []))
            bnpc_layers = {l["Name"]: l["instanceObjects"] for l in data.get("layers", [])
                           if "BNPC" in l["Name"].upper() or l["Name"].startswith(("LVD_NM", "NM_"))}
            nonzero_types = collections.defaultdict(collections.Counter)   # object types found inside BNPC/NM-named layers
            for m in data.get("markers", []) + data.get("instances", []):
                if bnpc_layers.get(m.get("layer")):
                    nonzero_types[m["layer"]][str(m.get("type"))] += 1
            entry["files"][name] = {
                "sourcePath": data["sourcePath"], "bytes": source.get("bytes"), "sha256": source.get("sha256"),
                "parseFailed": bool(data.get("parseFailed")), "layoutVariant": data.get("layoutVariant"),
                "layers": len(data.get("layers", [])), "markers": sum(types.values()),
                "battleNpcMarkers": types.get("BattleNPC", 0), "eventNpcMarkers": types.get("EventNPC", 0),
                "bnpcNamedLayers": bnpc_layers,
                "objectTypesInNonEmptyBnpcNamedLayers": {k: dict(v) for k, v in nonzero_types.items()}}
        entry["battleNpcMarkersTotal"] = sum(f["battleNpcMarkers"] for f in entry["files"].values())
        entry["bnpcNamedLayerObjectsTotal"] = sum(sum(f["bnpcNamedLayers"].values()) for f in entry["files"].values())
        result[str(tid)] = entry
    return result


def fetch(native, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "DOTNET_ADD_GLOBAL_TOOLS_TO_PATH": "false", "DOTNET_CLI_HOME": str(ROOT / "work/engine_route/dotnet-home"), "DOTNET_NOLOGO": "1"}
    proc = subprocess.run([str(DOTNET), str(ASSET_BRIDGE), SQPACK, native, str(out_dir), "--raw"], capture_output=True, text=True, env=env)
    target = out_dir / "native-lumina.mdl"
    if proc.returncode != 0 or not target.exists():
        return None
    return target.read_bytes()


def scene_bridge(native, out_json):
    env = {**os.environ, "DOTNET_ADD_GLOBAL_TOOLS_TO_PATH": "false", "DOTNET_CLI_HOME": str(ROOT / "work/engine_route/dotnet-home"), "DOTNET_NOLOGO": "1"}
    subprocess.run([str(DOTNET), str(SCENE_BRIDGE_VARIANT), SQPACK, native, str(out_json), "--full-markers"], capture_output=True, text=True, env=env)
    return json.loads(out_json.read_text("utf-8-sig")) if out_json.exists() else None


PACK = ROOT / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence"


def legacy_instance_ids(tid):
    import gzip
    ids = set()
    with gzip.open(PACK / "tables/sapphire_legacy_layouts.jsonl.gz", "rt", encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            if row["territory_id"] == tid:
                ids.add(row["layout_instance_id"])
    return ids


def raw_audit(scratch):
    import lgb_probe
    out = {}
    for tid, bg in RAW_TERRITORIES.items():
        base = bg_dir(bg) + "/level/"
        lvb = fetch(base + bg + ".lvb", scratch / bg / "lvb")
        lgbs = sorted(set(m.decode() for m in re.findall(rb"bg/ffxiv/[a-z0-9_]+/fld/%s/level/[a-z0-9_]+\.lgb" % bg.encode(), lvb)))
        # The installed LVB lists these; the probe set below also includes planner.lgb, which only the w1f3 LVB lists.
        names = sorted(set([Path(p).stem for p in lgbs] + ["planner"]))
        entry = {"lvb": {"path": base + bg + ".lvb", "bytes": len(lvb), "sha256": hashlib.sha256(lvb).hexdigest(), "listedLgb": lgbs},
                 "files": {}}
        for name in names:
            raw = fetch(base + name + ".lgb", scratch / bg / name)
            rec = {"path": base + name + ".lgb", "listedByLvb": base + name + ".lgb" in lgbs}
            if raw is None:
                rec["missing"] = True
                entry["files"][name] = rec
                continue
            probe = lgb_probe.parse(raw, True)
            types, bnpc_layers = collections.Counter(), collections.Counter()
            layers = []
            for group in probe["groups"]:
                for layer in group["layers"]:
                    layers.append({"name": layer["name"], "declaredObjects": layer["instanceCount"]})
                    for obj in layer.get("objects", []):
                        types[obj["type"]] += 1
                        if obj["type"] == 9:
                            bnpc_layers[layer["name"]] += 1
            rec.update({"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "fileHeaderBytes": probe["fileHeader"],
                        "layers": len(layers), "objectsByTypeId": {str(k): v for k, v in sorted(types.items())},
                        "battleNpcObjects": types.get(9, 0), "battleNpcLayers": dict(bnpc_layers),
                        "bnpcNamedLayers": {l["name"]: l["declaredObjects"] for l in layers
                                            if "BNPC" in (l["name"] or "").upper() or (l["name"] or "").startswith(("LVD_NM", "NM_"))}})
            entry["files"][name] = rec
        for ext in ("svb", "lcb"):
            raw = fetch(base + f"{bg}.{ext}", scratch / bg / ext)
            rec = {"path": base + f"{bg}.{ext}", "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "magic": raw[:4].decode("latin1")}
            if ext == "svb":
                count = struct.unpack_from("<I", raw, 0x1C)[0]
                ids = {struct.unpack_from("<I", raw, 32 + 12 * i)[0] for i in range(count)}
                sapphire_ids = legacy_instance_ids(tid)
                rec["sapphireLegacyInstanceIdsInSvb"] = len(ids & sapphire_ids)
                rec["sapphireLegacyInstanceIdsTotal"] = len(sapphire_ids)
                rec.update({"entries": count, "layout": "32-byte header + 12-byte entries (instanceId, u32, float): size matches" if 32 + 12 * count == len(raw) else "size mismatch",
                            "distinctIds": len(ids)})
            entry["files"][ext] = rec
        # decode PopRange / EventNPC / planner BattleNPC with SceneBridge (variant build handles the planner layouts)
        pop, enpc, planner_b = collections.Counter(), [], []
        for name in ("planmap", "planevent", "planlive", "planner"):
            data = scene_bridge(base + name + ".lgb", scratch / bg / f"sb-{name}.json")
            if not data:
                continue
            for m in data["markers"]:
                nd = m.get("nativeData") or {}
                if m["type"] == "PopRange":
                    pop[json.dumps({k: v for k, v in nd.items() if k not in ("RelativePositions", "_RelativePositions")}, sort_keys=True)] += 1
                elif m["type"] == "EventNPC":
                    enpc.append(nd["ParentData"]["ParentData"]["BaseId"])
                elif m["type"] == "BattleNPC" and name == "planner":
                    p = nd["ParentData"]
                    planner_b.append({"instanceId": int(m["id"].rsplit("/", 1)[-1]),
                                      "layer": m["layer"], "position": [round(v, 3) for v in m["position"]], "baseId": p["ParentData"]["BaseId"],
                                      "nameId": nd["NameId"], "level": nd["Level"], "moveAi": p["MoveAi"], "wanderingRange": p["WanderingRange"],
                                      "serverPathId": nd["ServerPathId"], "normalAi": nd["NormalAI"], "popInterval": nd["PopInterval"]})
        entry["popRangeFieldSets"] = [{"fields": json.loads(k), "count": v} for k, v in pop.items()]
        entry["eventNpcBaseIdRange"] = [min(enpc), max(enpc), len(enpc)] if enpc else None
        entry["plannerBattleNpc"] = planner_b
        out[str(tid)] = entry
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", action="store_true")
    ap.add_argument("--scratch", default=None)
    args = ap.parse_args()
    report = {"tool": "audit_client_layout/2026-12-06.1",
              "scope": "ARR field maps; cached SceneBridge layers (bg, planevent, planmap, planlive, planner when present). No archive scan.",
              "cachedLayers": cached_audit()}
    if args.raw:
        scratch = Path(args.scratch or os.environ.get("TEMP", ".")) / "client-layout-audit"
        raw = raw_audit(scratch)
        report["rawFiles"] = raw
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    for tid, e in report["cachedLayers"].items():
        print(tid, e["bg"], "BattleNPC markers", e["battleNpcMarkersTotal"], "objects in BNPC/NM layers", e["bnpcNamedLayerObjectsTotal"],
              "files", list(e["files"]))
    for tid, e in report.get("rawFiles", {}).items():
        print(tid, {k: v.get("battleNpcObjects", "-") for k, v in e["files"].items()}, "planner BattleNPC", len(e["plannerBattleNpc"]))


if __name__ == "__main__":
    main()
