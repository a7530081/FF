"""Write the material backface flag into the bg-materials.json sidecars (no mesh or texture is regenerated).

Usage: sidecar_flags.py [territory-id-or-bg ...]     (no argument: every built territory)

The flag words come from the .mtrl header (MtrlFlags tool, one Lumina process for all paths, cached in
state/conversion-cache/shared/mtrl-flags.json). xivModdingFramework EMaterialFlags1.HideBackfaces = 0x01: set means the
material is one-sided (back faces culled); clear means two-sided. Each material row gets
  "materialFlags": int, "materialFlags2": int, "hideBackfaces": bool, "twoSided": bool, "mtrlSha256Checked": bool
(the last is true when the header read hashes to the row's sourceSha256). A sidecar is replaced atomically and only when
a row changed. Report: evidence/territories/<bg>/sidecar-flags.json.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _pcb as P  # noqa: E402
from _scene_common import DOTNET, EVIDENCE, ROOT, SHARED, SQPACK, TERRITORIES, bridge_env, read_json  # noqa: E402

TOOL = ROOT / "tools/territory/mtrl_flags/bin/Release/net10.0/MtrlFlags.dll"
CACHE = SHARED / "mtrl-flags.json"
VERSION = "sidecar-flags/2026-12-05.1"


def territory_sidecars(bg: str) -> list[Path]:
    manifest = read_json(TERRITORIES / bg / "scene/manifest.json")
    out = []
    for m in manifest["models"]:
        gltf = m.get("gltf")
        if gltf:
            side = SHARED / Path(gltf).parent / "bg-materials.json"
            if side.exists():
                out.append(side)
    return out


def mtrl_flags(paths: list[str]) -> dict:
    cache = read_json(CACHE) if CACHE.exists() else {}
    todo = sorted({p for p in paths if p not in cache})
    if todo:
        tmp = CACHE.parent / "mtrl-paths.tmp.txt"
        tmp.write_text("\n".join(todo), encoding="utf-8")
        out = CACHE.parent / "mtrl-flags.new.json"
        r = subprocess.run([str(c) for c in (DOTNET, TOOL, SQPACK, tmp, out)], capture_output=True, text=True, env=bridge_env(), errors="replace")
        if r.returncode:
            raise SystemExit("MtrlFlags failed: " + (r.stderr or r.stdout)[-400:])
        cache.update(read_json(out))
        tmp.unlink(); out.unlink()
        tmp2 = CACHE.with_suffix(".tmp")
        tmp2.write_text(json.dumps(cache, sort_keys=True), encoding="utf-8")
        os.replace(tmp2, CACHE)
    return cache


def annotate(bgs: list[str]) -> dict:
    per_bg = {bg: territory_sidecars(bg) for bg in bgs}
    sides = {s for v in per_bg.values() for s in v}
    docs = {s: json.loads(s.read_text(encoding="utf-8")) for s in sides}
    flags = mtrl_flags(sorted({m["name"] for d in docs.values() for m in d["materials"] if m["name"].endswith(".mtrl")}))
    changed = 0
    for s, d in docs.items():
        dirty = False
        for m in d["materials"]:
            f = flags.get(m["name"])
            if not f or "error" in f:
                continue
            new = {"materialFlags": f["flags"], "materialFlags2": f["flags2"], "hideBackfaces": bool(f["flags"] & 1),
                   "twoSided": not (f["flags"] & 1), "mtrlSha256Checked": f["sha256"] == m.get("sourceSha256")}
            if any(m.get(k) != v for k, v in new.items()):
                m.update(new); dirty = True
        if dirty:
            tmp = s.with_name("bg-materials.json.tmp")
            tmp.write_text(json.dumps(d, indent=1), encoding="utf-8")
            os.replace(tmp, s); changed += 1
    report = {}
    for bg, ss in per_bg.items():
        rows = [m for s in ss for m in docs[s]["materials"]]
        uniq = {m["name"]: m for m in rows}
        two = [m for m in uniq.values() if m.get("twoSided")]
        info = {
            "tool": VERSION, "sidecars": len(ss), "materialRows": len(rows), "uniqueMaterials": len(uniq),
            "twoSidedUnique": len(two), "oneSidedUnique": sum(1 for m in uniq.values() if m.get("hideBackfaces")),
            "withoutFlag": sum(1 for m in uniq.values() if "twoSided" not in m),
            "twoSidedRows": sum(1 for m in rows if m.get("twoSided")),
            "hashMismatch": sum(1 for m in uniq.values() if m.get("mtrlSha256Checked") is False),
            "flagValues": {str(k): sum(1 for m in uniq.values() if m.get("materialFlags") == k) for k in sorted({m.get("materialFlags") for m in uniq.values() if "materialFlags" in m})},
            "byShader": {sh: [sum(1 for m in uniq.values() if m["shader"] == sh and m.get("twoSided")), sum(1 for m in uniq.values() if m["shader"] == sh)] for sh in sorted({m["shader"] for m in uniq.values()})},
            "sidecarsRewritten": changed,
        }
        report[bg] = info
        d = EVIDENCE / bg
        d.mkdir(parents=True, exist_ok=True)
        (d / "sidecar-flags.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    return report


if __name__ == "__main__":
    names = sys.argv[1:]
    if names:
        bgs = [P.resolve_territory(n)[1] for n in names]
    else:
        bgs = sorted(p.name for p in TERRITORIES.iterdir() if (p / "scene/manifest.json").exists())
    rep = annotate(bgs)
    for bg, i in rep.items():
        print(bg, {k: i[k] for k in ("uniqueMaterials", "twoSidedUnique", "oneSidedUnique", "withoutFlag", "hashMismatch")}, i["flagValues"])
