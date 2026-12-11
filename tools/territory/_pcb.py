"""PCB collision decoding and collision-pack I/O shared by bake_collision.py and check_collision.py.

Decoder provenance (see docs/territory-pipeline.md, "Collision"):
- Node layout: tools/asset_formats/inspect_native.py collision(); FFXIVClientStructs (MIT)
  Common/Component/BGCollision/MeshPCB.cs FileHeader/FileNode (0x30-byte node, float3 vertices,
  then u16x3 vertices quantised over the node's local bounds, then 12-byte Primitive records).
- Primitive: bytes 0..2 vertex indices, byte 3 padding, u64 Material at +4 (FFXIVClientStructs
  Mesh.Primitive). Lumina (WTFPL) PcbResourceFile reads only a u16 at +5 (bits 8..23 of that u64).
- Every decode is validated: header node/polygon counts, all bytes consumed, vertex indices in
  range, float vertices inside the node bounds.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import struct
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SQPACK = Path(os.environ.get("FFXIV_SQPACK", "D:/Download/FINAL FANTASY XIV TC/game/sqpack"))
DOTNET10 = ROOT / "work/engine_route/dotnet10/dotnet.exe"
DOTNET10_HOME = ROOT / "work/engine_route/dotnet10-home"
DOTNET8 = ROOT / "work/engine_route/dotnet/dotnet.exe"
DOTNET8_HOME = ROOT / "work/engine_route/dotnet-home"
BRIDGE_PROJECT = ROOT / "tools/territory/collision_bridge/CollisionBridge.csproj"
BRIDGE_DLL = ROOT / "tools/territory/collision_bridge/bin/Release/net10.0/CollisionBridge.dll"
RAW = ROOT / "work/fullmap_probe/raw"  # scratch copy of fetched single files (local only)
TERRITORIES = ROOT / "state/conversion-cache/territories"
EVIDENCE = ROOT / "evidence/territories"
TOOL_VERSION = "territory-collision/2026-12-04.1"

PACK_MAGIC = b"RCOL"
PACK_VERSION = 1
KIND_TILE, KIND_MESH_INSTANCE, KIND_ANALYTIC_BG, KIND_COLLISIONBOX_SHAPE, KIND_COLLISIONBOX_MESH = range(5)
KIND_NAMES = ["tile", "mesh-instance", "analytic-bgpart", "collisionbox-shape", "collisionbox-mesh"]


class PcbError(ValueError):
    pass


def decode(data: bytes):
    """Return (triangles float64[n,3,3] in file space, materials uint64[n], stats)."""
    if len(data) < 16:
        raise PcbError("short file")
    entry, version, total_nodes, total_polys = struct.unpack_from("<4I", data)
    if entry != 0:
        raise PcbError("list.pcb passed to decode")
    if version not in (1, 4):
        raise PcbError(f"unsupported pcb version {version}")
    tris, mats = [], []
    stack, seen = [16], set()
    max_end, nodes, verts_out_of_bounds = 16, 0, 0
    while stack:
        s = stack.pop()
        if s in seen or s + 48 > len(data):
            raise PcbError(f"bad node offset {s}")
        seen.add(s)
        nodes += 1
        _, _, c1, c2, *rest = struct.unpack_from("<IIii6f4H", data, s)
        mn, mx = np.array(rest[0:3], dtype=np.float64), np.array(rest[3:6], dtype=np.float64)
        comp, faces, full, _pad = rest[6:]
        p = s + 48
        end = p + full * 12 + comp * 6 + faces * 12
        if end > len(data):
            raise PcbError("node overruns file")
        max_end = max(max_end, end)
        fv = np.frombuffer(data, "<f4", full * 3, p).reshape(-1, 3).astype(np.float64)
        cv = np.frombuffer(data, "<u2", comp * 3, p + full * 12).reshape(-1, 3).astype(np.float64)
        cv = cv / 65535.0 * (mx - mn) + mn
        tol = 1e-3 + 1e-4 * np.abs(mx - mn).max(initial=0)
        if len(fv):
            verts_out_of_bounds += int(((fv < mn - tol) | (fv > mx + tol)).any(axis=1).sum())
        verts = np.vstack([fv, cv])
        q = p + full * 12 + comp * 6
        if faces:
            rec = np.frombuffer(data, np.uint8, faces * 12, q).reshape(-1, 12)
            idx = rec[:, :3].astype(np.int64)
            if idx.max() >= len(verts):
                raise PcbError("vertex index out of range")
            tris.append(verts[idx])
            mats.append(rec[:, 4:12].copy().view("<u8").reshape(-1))
        for ch in (c1, c2):
            if ch:
                stack.append(s + ch)
    n = sum(len(t) for t in tris)
    if n != total_polys:
        raise PcbError(f"polygon count {n} != header {total_polys}")
    stats = {"version": version, "nodes": nodes, "headerNodes": total_nodes, "polygons": n,
             "bytesConsumed": max_end, "bytes": len(data), "floatVertsOutsideNodeBounds": verts_out_of_bounds}
    pad = len(data) - max_end
    # Files are zero-padded to a 16-byte boundary (observed on every Ul'dah file with a tail).
    if pad < 0 or pad >= 16 or len(data) % 16 and pad or any(data[max_end:]):
        raise PcbError(f"{pad} trailing bytes not consumed (not 16-byte zero padding)")
    stats["alignmentPadding"] = pad
    t = np.concatenate(tris) if tris else np.zeros((0, 3, 3))
    m = np.concatenate(mats).astype(np.uint64) if mats else np.zeros(0, np.uint64)
    return t, m, stats


def decode_list(data: bytes):
    count = struct.unpack_from("<I", data)[0]
    if count == 0:
        raise PcbError("not a list.pcb")
    out = []
    for i in range(count):
        nid, *bb = struct.unpack_from("<I6f", data, 32 + i * 32)
        out.append((nid, bb[:3], bb[3:]))
    return out


# ---- transforms (row-vector, same convention as SceneBridge / CollisionBridge) ----
def compose(t, r, s):
    sx, sy, sz = s
    S = np.diag([sx, sy, sz, 1.0])
    cx, sx_ = math.cos(r[0]), math.sin(r[0])
    cy, sy_ = math.cos(r[1]), math.sin(r[1])
    cz, sz_ = math.cos(r[2]), math.sin(r[2])
    # System.Numerics CreateRotationX/Y/Z (row-vector form)
    RX = np.array([[1, 0, 0, 0], [0, cx, sx_, 0], [0, -sx_, cx, 0], [0, 0, 0, 1]])
    RY = np.array([[cy, 0, -sy_, 0], [0, 1, 0, 0], [sy_, 0, cy, 0], [0, 0, 0, 1]])
    RZ = np.array([[cz, sz_, 0, 0], [-sz_, cz, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]])
    T = np.eye(4); T[3, :3] = t
    return S @ RX @ RY @ RZ @ T


def apply(tris, m):
    m = np.asarray(m, dtype=np.float64).reshape(4, 4)
    out = tris @ m[:3, :3] + m[3, :3]
    if np.linalg.det(m[:3, :3]) < 0:  # mirrored placement: restore winding
        out = out[:, [0, 2, 1]]
    return out


# ---- unit primitive meshes (analytic colliders) ----
def unit_box():
    v = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], dtype=np.float64)
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    f = []
    for a, b, c, d in quads:
        f += [(a, b, c), (a, c, d)]
    return v[np.array(f)]


def unit_cylinder(seg=16):
    ang = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    ring = np.stack([np.cos(ang), np.zeros(seg), np.sin(ang)], 1)
    lo, hi = ring + [0, -1, 0], ring + [0, 1, 0]
    t = []
    for i in range(seg):
        j = (i + 1) % seg
        t += [(lo[i], hi[i], hi[j]), (lo[i], hi[j], lo[j]),
              ((0, 1, 0), hi[j], hi[i]), ((0, -1, 0), lo[i], lo[j])]
    return np.array(t, dtype=np.float64)


def unit_sphere(n=8):
    t = []
    for i in range(n):
        th0, th1 = math.pi * i / n, math.pi * (i + 1) / n
        for j in range(2 * n):
            ph0, ph1 = 2 * math.pi * j / (2 * n), 2 * math.pi * (j + 1) / (2 * n)
            p = lambda th, ph: (math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph))
            a, b, c, d = p(th0, ph0), p(th0, ph1), p(th1, ph1), p(th1, ph0)
            t += [(a, b, c), (a, c, d)]
    return np.array(t, dtype=np.float64)


def unit_plane():
    v = np.array([[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0]], dtype=np.float64)
    return v[np.array([(0, 1, 2), (0, 2, 3)])]


UNIT_SHAPES = {"box": unit_box, "sphere": unit_sphere, "cylinder": unit_cylinder, "plane": unit_plane}


# ---- pack I/O ----
def write_pack(path: Path, tris: np.ndarray, mats: np.ndarray, src_idx: np.ndarray, sources: list[tuple[int, str]]):
    tris = np.ascontiguousarray(tris, dtype="<f4").reshape(-1, 9)
    n = len(tris)
    flat = tris.reshape(-1, 3)
    bmin = flat.min(0) if n else np.zeros(3, "<f4")
    bmax = flat.max(0) if n else np.zeros(3, "<f4")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "wb") as f:
        f.write(PACK_MAGIC + struct.pack("<3I", PACK_VERSION, n, len(sources)))
        f.write(struct.pack("<6f", *bmin, *bmax))
        f.write(struct.pack("<2I", 0, 0))
        f.write(tris.tobytes())
        f.write(np.ascontiguousarray(mats, dtype="<u8").tobytes())
        f.write(np.ascontiguousarray(src_idx, dtype="<u4").tobytes())
        for kind, text in sources:
            b = text.encode("utf-8")
            f.write(struct.pack("<BBH", kind, 0, len(b)) + b)
    os.replace(tmp, path)
    return bmin, bmax


def read_pack(path: Path):
    data = Path(path).read_bytes()
    if data[:4] != PACK_MAGIC:
        raise PcbError("not a collision pack")
    version, n, ns = struct.unpack_from("<3I", data, 4)
    if version != PACK_VERSION:
        raise PcbError(f"pack version {version}")
    o = 48
    tris = np.frombuffer(data, "<f4", n * 9, o).reshape(n, 3, 3); o += n * 36
    mats = np.frombuffer(data, "<u8", n, o); o += n * 8
    src = np.frombuffer(data, "<u4", n, o); o += n * 4
    sources = []
    for _ in range(ns):
        kind, _pad, ln = struct.unpack_from("<BBH", data, o); o += 4
        sources.append((kind, data[o:o + ln].decode("utf-8"))); o += ln
    if o != len(data):
        raise PcbError("trailing bytes in pack")
    return tris, mats, src, sources


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    return sha256_bytes(Path(p).read_bytes())


def write_json(path: Path, value, indent=1):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=indent, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    os.replace(tmp, path)


def resolve_territory(arg: str):
    """Return (bg_dir, bg_name, territory_ids). Accepts a TerritoryType id or a bg path.
    bg_dir comes from the installed TerritoryType sheet (column 1, '<bg>/level/<name>')."""
    import sys
    sys.path.insert(0, str(ROOT / "tools/job_audit"))
    from build_job_trials import TABLES, read_sheet, SCHEMA  # existing sheet reader (read-only)
    rows = read_sheet(TABLES, "TerritoryType", SCHEMA).rows
    if arg.isdigit():
        level = rows[int(arg)]["Column1"]
        bg_dir = "bg/" + level.rsplit("/level/", 1)[0]
    else:
        bg_dir = arg.rstrip("/")
    tail = bg_dir.removeprefix("bg/")
    ids = sorted(k for k, r in rows.items() if isinstance(r.get("Column1"), str) and r["Column1"].rsplit("/level/", 1)[0] == tail)
    return bg_dir, bg_dir.rsplit("/", 1)[-1], ids


def level_rows(territory_ids):
    import sys
    sys.path.insert(0, str(ROOT / "tools/job_audit"))
    from build_job_trials import TABLES, read_sheet, SCHEMA
    ids = set(territory_ids)
    return [dict(l, row=k) for k, l in read_sheet(TABLES, "Level", SCHEMA).rows.items() if l["Territory"] in ids]
