"""Bake the installed PCB collision of one territory into a collision pack.

Usage: bake_collision.py <TerritoryType id | bg path> [--no-bridge]

Reads (read-only, single files through Lumina index lookups in tools/territory/collision_bridge):
  <bg>/collision/list.pcb, every tile tr####.pcb it names, <bg>/level/bg.lgb (+ shared groups) for
  per-instance collision, and planmap/planevent.lgb for ExitRange/PopRange markers.
Writes state/conversion-cache/territories/<bg-name>/collision/:
  collision.rcol   binary pack (format in docs/territory-pipeline.md, "Collision")
  manifest.json    sources + hashes, counts, bounds, exclusions, material-flag analysis, tool version
  placements.json  CollisionBridge output (instance matrices, analytic shapes, markers)
"""
from __future__ import annotations

import collections
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import _pcb as P  # noqa: E402

CONDITIONAL_BIT = 0x400  # vnavmesh: CollisionBox with (mat & 0x410) == 0x400 is conditionally active and skipped
SHAPES = {1: "box", 2: "sphere", 3: "cylinder", 4: "plane", 5: "mesh", 6: "plane"}
ANALYTIC_TYPES = {1: "box", 2: "sphere", 3: "cylinder", 4: "plane"}

# Bits whose behaviour has an external empirical reference (vnavmesh SceneExtractor comments; no licence,
# used as behavioural reference only). Everything else is "unknown" and treated as solid.
KNOWN_BITS = {
    0x1: "low nibble pattern 0x11 = zone boundary invisible wall (vnavmesh)",
    0x10: "low nibble pattern 0x11 = zone boundary invisible wall (vnavmesh); 0x10 alone also on some terrain",
    0x400: "conditionally active collider (vnavmesh; also on zone walls)",
    0x8000: "fishable surface (vnavmesh Fishable)",
    0x100000: "fly-through invisible wall around walkable areas (vnavmesh)",
    0x200000: "unlandable (vnavmesh)",
    0x800000: "invisible roof of divable zones (vnavmesh)",
    0x1000000: "dive/swim transition surface (vnavmesh)",
    0x2000000: "force unwalkable, seen on arena holes (vnavmesh)",
}


def run_bridge(bg_dir: str, out: Path):
    env = dict(__import__("os").environ, DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(P.DOTNET10_HOME), DOTNET_NOLOGO="1", DOTNET_CLI_TELEMETRY_OPTOUT="1")
    if not P.BRIDGE_DLL.exists():
        subprocess.run([str(P.DOTNET10), "build", str(P.BRIDGE_PROJECT), "-c", "Release", "-v", "q"], check=True, env=env)
    r = subprocess.run([str(P.DOTNET10), str(P.BRIDGE_DLL), str(P.SQPACK), bg_dir, str(P.RAW), str(out)],
                       capture_output=True, text=True, env=env)
    if r.returncode:
        raise SystemExit(f"CollisionBridge failed: {r.stderr[-2000:]}")
    return json.loads(r.stdout.strip().splitlines()[-1])


def normal_class(t):
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    ln = np.linalg.norm(n, axis=1)
    ny = np.where(ln > 0, n[:, 1] / np.maximum(ln, 1e-12), 0)
    cls = np.full(len(t), "slope", dtype=object)
    cls[ny >= 0.7] = "floor"          # <= ~45.6 deg
    cls[np.abs(ny) < 0.3] = "wall"
    cls[ny <= -0.7] = "ceiling"
    cls[ln < 1e-9] = "degenerate"
    return cls, ln / 2


def material_analysis(mats, tris, kinds):
    cls, area = normal_class(tris)
    by_value = collections.defaultdict(lambda: collections.Counter())
    for m, c in zip(mats.tolist(), cls):
        by_value[m][c] += 1
    values = []
    for m, cnt in sorted(by_value.items(), key=lambda kv: -sum(kv[1].values())):
        values.append({"value": hex(m), "count": sum(cnt.values()), "classes": dict(cnt)})
    bits = []
    for b in range(64):
        sel = (mats & np.uint64(1 << b)) != 0
        k = int(sel.sum())
        if not k:
            continue
        c = collections.Counter(cls[sel])
        ks = collections.Counter(kinds[sel].tolist())
        bits.append({"bit": hex(1 << b), "count": k, "areaM2": round(float(area[sel].sum()), 1),
                     "classes": dict(c), "sourceKinds": {P.KIND_NAMES[x]: v for x, v in ks.items()},
                     "reference": KNOWN_BITS.get(1 << b, "unknown: treated as solid")})
    return {"classRule": "ny>=0.7 floor, |ny|<0.3 wall, ny<=-0.7 ceiling, else slope (by face normal)",
            "overallClasses": dict(collections.Counter(cls)), "values": values, "bits": bits}


def bake(arg: str, use_bridge=True):
    t0 = time.time()
    bg_dir, bg_name, territory_ids = P.resolve_territory(arg)
    out_dir = P.TERRITORIES / bg_name / "collision"
    placements_path = out_dir / "placements.json"
    bridge_summary = run_bridge(bg_dir, placements_path) if use_bridge or not placements_path.exists() else None
    pl = json.loads(placements_path.read_text(encoding="utf-8"))

    T, M, S = [], [], []          # triangle blocks, material blocks, source-index blocks
    sources: list[tuple[int, str]] = []
    decode_stats, source_files, excluded = {}, {}, collections.defaultdict(list)
    errors = []

    def raw_bytes(native):
        p = P.RAW / native
        b = p.read_bytes()
        meta = pl["sources"].get(native)
        h = P.sha256_bytes(b)
        if meta and meta["sha256"] != h:
            raise SystemExit(f"hash mismatch for {native}")
        source_files[native] = {"bytes": len(b), "sha256": h}
        return b

    pcb_cache = {}

    def pcb(native):
        if native not in pcb_cache:
            try:
                t, m, st = P.decode(raw_bytes(native))
                pcb_cache[native] = (t, m)
                decode_stats[native] = st
            except (P.PcbError, FileNotFoundError) as e:
                pcb_cache[native] = None
                errors.append({"file": native, "error": str(e)})
        return pcb_cache[native]

    def add(tris, mats, kind, label):
        sources.append((kind, label))
        T.append(tris.astype(np.float32)); M.append(np.asarray(mats, dtype=np.uint64))
        S.append(np.full(len(tris), len(sources) - 1, dtype=np.uint32))

    # tiles
    if (P.RAW / pl["listPath"]).exists():
        listing = P.decode_list(raw_bytes(pl["listPath"]))
    else:   # instanced interiors (w1e4, w1e6) have no collision/list.pcb: instance PCBs and CollisionBoxes only
        listing = []
        excluded["noTerrainTilesListPcbAbsent"].append(pl["listPath"])
    tile_outside = 0
    for tile in pl["tiles"]:
        d = pcb(tile["path"]) if tile["present"] else None
        if d is None:
            excluded["tileMissingOrUndecodable"].append(tile["path"]); continue
        t, m = d
        lo, hi = np.array(tile["boundsMin"]) - 0.05, np.array(tile["boundsMax"]) + 0.05
        v = t.reshape(-1, 3)
        tile_outside += int(((v < lo) | (v > hi)).any(axis=1).sum())
        add(t, m, P.KIND_TILE, tile["path"])

    def skip_layer(e, what):
        if e["festivalId"]:
            excluded[f"{what}FestivalLayer"].append(e["id"]); return True
        if e["temporary"]:
            excluded[f"{what}TemporaryLayer"].append(e["id"]); return True
        return False

    def eff(prim, mid, mask):
        mid, mask = np.uint64(mid), np.uint64(mask)
        return (prim & ~mask) | (mid & mask)

    # Replace-type BG instances (mesh PCB placed by the instance matrix)
    for e in pl["meshInstances"]:
        if skip_layer(e, "mesh"):
            continue
        if not e["collisionPath"]:
            excluded["meshNoPath"].append(e["id"]); continue
        d = pcb(e["collisionPath"])
        if d is None:
            excluded["meshUndecodable"].append(e["id"]); continue
        t, m = d
        add(P.apply(t, e["matrix"]), eff(m, e["materialId"], e["materialMask"]), P.KIND_MESH_INSTANCE,
            f"{e['id']}|{e['collisionPath']}")

    # Box(Analytic)-type BG instances: unit primitive * bounds * shape transform * instance matrix
    for e in pl["analyticInstances"]:
        if skip_layer(e, "analytic"):
            continue
        a = e.get("analytic")
        if not a or a["type"] not in ANALYTIC_TYPES:
            excluded["analyticUnresolved"].append(e["id"]); continue
        bmin, bmax = np.array(a["boundsMin"]), np.array(a["boundsMax"])
        if not (np.isfinite(bmin).all() and np.isfinite(bmax).all() and (bmax >= bmin).all()):
            excluded["analyticBadBounds"].append(e["id"]); continue
        half = (bmax - bmin) / 2
        shape = ANALYTIC_TYPES[a["type"]]
        if shape == "cylinder":
            half[2] = half[0]
        mb = np.diag([*half, 1.0]); mb[3, :3] = (bmin + bmax) / 2
        full = mb @ P.compose(a["translation"], a["rotation"], a["scale"]) @ np.array(e["matrix"]).reshape(4, 4)
        unit = P.UNIT_SHAPES[shape]()
        mat = np.full(len(unit), np.uint64(a["materialId"]), dtype=np.uint64)
        add(P.apply(unit, full), mat, P.KIND_ANALYTIC_BG, f"{e['id']}|{e['AssetPath']}|analytic-{shape}")

    # LGB CollisionBox entries
    for e in pl["collisionBoxes"]:
        if skip_layer(e, "collisionBox"):
            continue
        if not e["activeByDefault"]:
            excluded["collisionBoxInactiveByDefault"].append(e["id"]); continue
        if (e["materialId"] & 0x410) == CONDITIONAL_BIT:
            excluded["collisionBoxConditional0x400"].append(e["id"]); continue
        shape = SHAPES.get(e["shape"])
        if shape is None:
            excluded["collisionBoxUnknownShape"].append(e["id"]); continue
        if shape == "mesh":
            d = pcb(e["collisionPath"]) if e["collisionPath"] else None
            if d is None:
                excluded["collisionBoxMeshUndecodable"].append(e["id"]); continue
            t, m = d
            add(P.apply(t, e["matrix"]), eff(m, e["materialId"], e["materialMask"]), P.KIND_COLLISIONBOX_MESH,
                f"{e['id']}|{e['collisionPath']}")
        else:
            unit = P.UNIT_SHAPES[shape]()
            add(P.apply(unit, e["matrix"]), np.full(len(unit), np.uint64(e["materialId"] & 0xFFFFFFFFFFFFFFFF), np.uint64),
                P.KIND_COLLISIONBOX_SHAPE, f"{e['id']}|collisionbox-{shape}")

    tris = np.concatenate(T); mats = np.concatenate(M); src = np.concatenate(S)
    kinds = np.array([sources[i][0] for i in src], dtype=np.int64)
    pack = out_dir / "collision.rcol"
    bmin, bmax = P.write_pack(pack, tris, mats, src, sources)
    unknown_bits = sorted({1 << b for b in range(64) if ((mats >> np.uint64(b)) & np.uint64(1)).any()} - set(KNOWN_BITS))
    kind_counts = collections.Counter(kinds.tolist())
    manifest = {
        "tool": P.TOOL_VERSION, "bridge": pl["tool"], "bgPath": bg_dir, "bgName": bg_name, "territoryIds": territory_ids,
        "builtUtc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "seconds": round(time.time() - t0, 1),
        "pack": {"path": str(pack.relative_to(P.ROOT)).replace("\\", "/"), "sha256": P.sha256_file(pack), "bytes": pack.stat().st_size,
                 "format": "RCOL v1, see docs/territory-pipeline.md#collision"},
        "counts": {"triangles": int(len(tris)), "sources": len(sources),
                   "trianglesByKind": {P.KIND_NAMES[k]: v for k, v in sorted(kind_counts.items())},
                   "sourcesByKind": dict(collections.Counter(P.KIND_NAMES[k] for k, _ in sources)),
                   "tiles": len(pl["tiles"]), "listEntries": len(listing),
                   "uniquePcbDecoded": sum(1 for v in pcb_cache.values() if v is not None),
                   "bridgeCounts": pl["counts"]},
        "bounds": {"min": [round(float(x), 3) for x in bmin], "max": [round(float(x), 3) for x in bmax]},
        "validation": {
            "decodeErrors": errors,
            "tileVerticesOutsideListBounds": tile_outside,
            "floatVerticesOutsideNodeBounds": sum(s["floatVertsOutsideNodeBounds"] for s in decode_stats.values()),
            "allBytesConsumed": all(s["bytesConsumed"] + s["alignmentPadding"] == s["bytes"] for s in decode_stats.values()),
            "filesWithZeroPaddingTo16": sum(1 for s in decode_stats.values() if s["alignmentPadding"]),
            "nodeCountMatchesHeader": sum(1 for s in decode_stats.values() if s["nodes"] == s["headerNodes"]),
            "nodeCountHeaderOffByOne": sum(1 for s in decode_stats.values() if s["nodes"] == s["headerNodes"] + 1),
            "decodedFiles": len(decode_stats),
            "pcbVersions": dict(collections.Counter(s["version"] for s in decode_stats.values())),
            "bridgeMissing": pl["missing"], "bridgeErrors": pl["errors"],
        },
        "excluded": {k: {"count": len(v), "ids": v[:50]} for k, v in excluded.items()},
        "materialRule": {
            "effective": "(primitive & ~instanceMask) | (instanceId & instanceMask); analytic shapes use their own MaterialId (inferred, see docs)",
            "unknownBitsTreatedSolid": [hex(b) for b in unknown_bits],
        },
        "materialAnalysis": material_analysis(mats, tris.astype(np.float64), kinds),
        "sources": dict(sorted(source_files.items())),
        "markers": [{"type": m["type"], "id": m["id"], "festivalId": m["festivalId"], "matrix": m["matrix"],
                     "nativeData": m["nativeData"]} for m in pl["markers"]],
    }
    P.write_json(out_dir / "manifest.json", manifest)
    print(json.dumps({"bg": bg_dir, "territories": territory_ids, "triangles": len(tris), "sources": len(sources),
                      "byKind": manifest["counts"]["trianglesByKind"], "errors": len(errors),
                      "excluded": {k: len(v) for k, v in excluded.items()}, "seconds": manifest["seconds"]}))
    return manifest


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if not a:
        raise SystemExit(__doc__)
    for target in a:
        bake(target, use_bridge="--no-bridge" not in sys.argv)
