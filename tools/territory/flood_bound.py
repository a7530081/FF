"""Clip a baked collision pack to the territory's Map-sheet extent (flood bound for coastal fields).

Usage: flood_bound.py <TerritoryType id or bg path>

Why: in the coastal fields (135 s1f2, 138 s1f4) the default flood walks off the cliffs onto flat sea-level collision (LGB CollisionBox
planes and water-flag terrain tiles) and hits any node cap (12,000,000 nodes). A wading-depth rule was measured first
(docs/territory-pipeline.md, "Coastal flood bound") and cannot bound it: the sea plane lies at the same height as the beaches.
The remaining data-backed bound is the playable map rectangle.

Extent (Map sheet, the row most Level rows of the territory use; Column3 = SizeFactor, Column8/Column9 = OffsetX/OffsetY, source
order from the physical EXH layout, verified against 3 fields where both offsets are 0): the map image is 2048 px, c = SizeFactor / 100,
pixel = (world + offset) * c + 1024, so world in [-1024 / c - offset, 1024 / c - offset] on X and Z.

Output (state/conversion-cache/territories/<bg>/collision/): collision-extent.rcol (every triangle clipped to the rectangle in XZ,
Sutherland-Hodgman, material and source index unchanged) and flood-bound.json. The original pack is untouched. check_collision.py --extent
passes the clipped pack to the flood only (variant field `floodPack`); Level points, standability and the support classes are still
evaluated on the full pack.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _pcb as P  # noqa: E402


def map_extent(tid: int):
    sys.path.insert(0, str(P.ROOT / "tools/job_audit"))
    from build_job_trials import TABLES, SCHEMA, read_sheet
    maps = read_sheet(TABLES, "Map", SCHEMA).rows
    votes = Counter(r["Map"] for r in P.level_rows([tid]))
    if not votes:
        raise SystemExit(f"no Level rows for territory {tid}: no Map row to take the extent from")
    mid, n = votes.most_common(1)[0]
    row = maps[mid]
    size_factor, off_x, off_y = row["Column3"], row["Column8"], row["Column9"]
    c = size_factor / 100.0
    ext = {"x": [-1024 / c - off_x, 1024 / c - off_x], "z": [-1024 / c - off_y, 1024 / c - off_y]}
    return {"mapRow": mid, "mapName": row["Column0"], "levelRowsUsingMap": n, "levelRowsTotal": sum(votes.values()),
            "sizeFactor": size_factor, "offsetX": off_x, "offsetY": off_y, "extent": ext}


def clip_polygon(poly, axis, bound, keep_greater):
    out = []
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        ina = (a[axis] >= bound) if keep_greater else (a[axis] <= bound)
        inb = (b[axis] >= bound) if keep_greater else (b[axis] <= bound)
        if ina:
            out.append(a)
        if ina != inb:
            t = (bound - a[axis]) / (b[axis] - a[axis])
            out.append(tuple(a[k] + t * (b[k] - a[k]) for k in range(3)))
    return out


def clip_pack(tris, mats, src, ext):
    x0, x1 = ext["x"]
    z0, z1 = ext["z"]
    t = np.asarray(tris, dtype=np.float64).reshape(-1, 3, 3)
    inside = ((t[:, :, 0] >= x0) & (t[:, :, 0] <= x1) & (t[:, :, 2] >= z0) & (t[:, :, 2] <= z1)).all(axis=1)
    outside = ((t[:, :, 0] < x0).all(axis=1) | (t[:, :, 0] > x1).all(axis=1) | (t[:, :, 2] < z0).all(axis=1) | (t[:, :, 2] > z1).all(axis=1))
    straddle = np.nonzero(~inside & ~outside)[0]
    new_t, new_m, new_s = [t[inside]], [np.asarray(mats)[inside]], [np.asarray(src)[inside]]
    extra_t, extra_m, extra_s = [], [], []
    for i in straddle:
        poly = [tuple(v) for v in t[i]]
        for axis, bound, greater in ((0, x0, True), (0, x1, False), (2, z0, True), (2, z1, False)):
            poly = clip_polygon(poly, axis, bound, greater)
            if len(poly) < 3:
                break
        for k in range(1, len(poly) - 1):
            extra_t.append([poly[0], poly[k], poly[k + 1]])
            extra_m.append(mats[i])
            extra_s.append(src[i])
    if extra_t:
        new_t.append(np.asarray(extra_t, dtype=np.float64))
        new_m.append(np.asarray(extra_m, dtype=np.uint64))
        new_s.append(np.asarray(extra_s, dtype=np.uint32))
    return (np.concatenate(new_t).astype(np.float32), np.concatenate(new_m).astype(np.uint64), np.concatenate(new_s).astype(np.uint32),
            {"trianglesIn": int(len(t)), "inside": int(inside.sum()), "outside": int(outside.sum()), "straddling": int(len(straddle)),
             "clippedTrianglesOut": int(len(extra_t))})


def main(arg: str):
    bg_dir, bg_name, ids = P.resolve_territory(arg)
    tid = int(arg) if arg.isdigit() else ids[0]
    cdir = P.TERRITORIES / bg_name / "collision"
    tris, mats, src, sources = P.read_pack(cdir / "collision.rcol")
    info = map_extent(tid)
    nt, nm, ns, stats = clip_pack(tris, mats, src, info["extent"])
    out = cdir / "collision-extent.rcol"
    P.write_pack(out, nt, nm, ns, sources)
    rec = dict(info, territoryId=tid, bg=bg_name, pack=str(out.relative_to(P.ROOT)).replace("\\", "/"), sha256=P.sha256_file(out), **stats,
               trianglesOut=int(len(nt)),
               formula="world in [-1024/c - offset, 1024/c - offset], c = SizeFactor/100 (map image 2048 px)")
    P.write_json(cdir / "flood-bound.json", rec)
    print(json.dumps(rec, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
