"""Alpha-keeping BC3 (DXT5) bake of the normal maps that height-blend materials read.

Usage: bake_height_normals.py [territory-id-or-bg ...]   (no argument: every built territory)

A height-blend material is a bg.shpk sidecar row with key b616dc5a=941820be and a g_SamplerColorMap1 sampler
(NativeBgMaterial.classify -> LAYER_HEIGHT). Its normal maps are g_SamplerNormalMap0 and g_SamplerNormalMap1 (Map0 stands in
for a missing Map1), the same ones NativeBgMaterial.build loads as kind "normal_height". The PNGs live in the shared texture store;
the baked copy is written next to the existing Godot cache:
    state/conversion-cache/shared/textures-godot/<texture rel path>.rgba.res      (Image, FORMAT_DXT5, mipmaps)
i.e. compressed_path(png).trim_suffix(".res") + ".rgba.res". The list per territory is evidence/territories/<bg>/height-normals.json.
The Godot bake runs headless on the main thread, after which no existing cache entry is changed.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _pcb as P  # noqa: E402
from _scene_common import EVIDENCE, ROOT, SHARED, TERRITORIES, read_json  # noqa: E402

GODOT = "D:/Download/remake/work/engine_route/godot/Godot_v4.7.2-stable_win64_console.exe"
GD = ROOT / "tools/territory/bake_height_normals.gd"
HEIGHT_MODE = "941820be"


def height_normals(sidecar: Path) -> set[Path]:
    doc = json.loads(sidecar.read_text(encoding="utf-8"))
    out = set()
    for m in doc["materials"]:
        if m.get("shader") != "bg.shpk" or m.get("keys", {}).get("b616dc5a") != HEIGHT_MODE:
            continue
        smp = {t["sampler"]: t for t in m.get("textures", [])}
        if "g_SamplerColorMap1" not in smp:
            continue
        for layer in (0, 1):
            t = smp.get(f"g_SamplerNormalMap{layer}") or smp.get("g_SamplerNormalMap0")
            if t:
                out.add((sidecar.parent / t["file"]).resolve())
    return out


def out_path(png: Path) -> Path:
    rel = png.relative_to((SHARED / "textures").resolve())
    return SHARED / "textures-godot" / (rel.with_suffix("").as_posix() + ".rgba.res")


def main(bgs: list[str]) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from sidecar_flags import territory_sidecars
    union: dict[Path, Path] = {}
    for bg in bgs:
        pngs = set()
        for s in territory_sidecars(bg):
            pngs |= height_normals(s)
        rows = []
        for p in sorted(pngs):
            union[p] = out_path(p)
            rows.append({"png": p.relative_to(SHARED.resolve()).as_posix(), "out": union[p].relative_to(SHARED).as_posix(), "pngBytes": p.stat().st_size})
        d = EVIDENCE / bg
        d.mkdir(parents=True, exist_ok=True)
        (d / "height-normals.json").write_text(json.dumps({"tool": "bake-height-normals/2026-12-05.1", "count": len(rows),
                                                          "uncompressedRgba8MipBytesEstimate": None, "files": rows}, indent=1), encoding="utf-8")
        print(bg, len(rows), "height-blend normal maps")
    todo = [{"png": str(p).replace("\\", "/"), "out": str(o).replace("\\", "/")} for p, o in sorted(union.items())]
    work = SHARED / "height-normals-list.tmp.json"
    work.write_text(json.dumps(todo), encoding="utf-8")
    rep = SHARED / "height-normals-report.json"
    r = subprocess.run([GODOT, "--headless", "--path", str(ROOT / "src/Reimagined.Client"), "--script", str(GD), "--", str(work), str(rep)],
                       capture_output=True, text=True, errors="replace")
    work.unlink(missing_ok=True)
    print(r.returncode, (r.stdout or "")[-500:])
    if rep.exists():
        print(rep.read_text(encoding="utf-8"))


if __name__ == "__main__":
    names = sys.argv[1:]
    bgs = [P.resolve_territory(n)[1] for n in names] if names else sorted(p.name for p in TERRITORIES.iterdir() if (p / "scene/manifest.json").exists())
    main(bgs)
