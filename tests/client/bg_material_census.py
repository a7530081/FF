"""Census of background material variants in territory scene packs (read-only).

Counts instance-surfaces (group count x model surface) and unique model-surfaces by shader package,
shader keys, sampler set, glTF vertex attributes and by NativeBgMaterial outcome (old acceptance rule
and the current NativeBgMaterial.classify rule, mirrored here).

Usage: python -I tests/client/bg_material_census.py f1r1 w1f1 w1t1 w1t2 [--json out.json]
"""
import json
import os
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TERR = os.path.join(ROOT, "state", "conversion-cache", "territories")

def old_outcome(src):
    if src is None:
        return "fallback:no-sidecar-entry"
    if src["shader"] != "bg.shpk":
        return "fallback:shader " + src["shader"]
    k = src.get("keys", {})
    if k.get("4f4f0636", "7c6fa05b") != "7c6fa05b":
        return "fallback:4f4f0636=" + k["4f4f0636"]
    if "a9a3ee25" in k:
        return "fallback:a9a3ee25"
    if not any(t["sampler"] == "g_SamplerColorMap0" for t in src.get("textures", [])):
        return "fallback:no ColorMap0"
    return "adapter"

# Mirror of NativeBgMaterial.classify() (keep in step with the GDScript).
DRAWN = {"bg.shpk", "bgprop.shpk"}
def new_outcome(src):
    if src is None:
        return "fallback:no-sidecar-entry"
    shader = src["shader"]
    keys = src.get("keys", {})
    samplers = {t["sampler"] for t in src.get("textures", [])}
    if shader not in DRAWN:
        return "fallback:shader " + shader
    if "g_SamplerColorMap0" not in samplers:
        return "fallback:no ColorMap0"
    alpha = keys.get("a9a3ee25") == "72aaa9ae"
    paint = layer = False
    if shader == "bg.shpk":
        paint = keys.get("4f4f0636") == "bd94649a"
        mode = keys.get("b616dc5a", "669a451b")
        if mode in ("1df2985c", "941820be") and "g_SamplerColorMap1" in samplers:
            layer = 2 if mode == "941820be" else 1
    return ("adapter:" + shader + (" paint" if paint else "") + (" alpha-test" if alpha else "")
            + ["", " layers-vertex-alpha", " layers-height"][int(layer)])

def blend_change(src):
    """Dual-layer surfaces whose layer rule changed from the old adapter (old: blend whenever ColorMap1 exists)."""
    if src is None or src["shader"] != "bg.shpk":
        return None
    samplers = {t["sampler"] for t in src.get("textures", [])}
    if "g_SamplerColorMap1" not in samplers:
        return None
    mode = src.get("keys", {}).get("b616dc5a", "669a451b")
    return {"669a451b": "dual->single (default texture mode)", "1df2985c": "vertex-alpha (unchanged)",
            "941820be": "vertex-alpha->height"}.get(mode, mode)

def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def census(bg):
    scene = os.path.join(TERR, bg, "scene")
    manifest = load(os.path.join(scene, "manifest.json"))
    shared = os.path.normpath(os.path.join(scene, manifest.get("sharedRoot", "../../../shared")))
    models = manifest["models"]
    counts = Counter()
    for entry in [manifest["base"]] + list(manifest["cells"].values()):
        cell = load(os.path.join(scene, entry["json"]))
        for g in cell["groups"]:
            counts[g["model"]] += int(g["count"])
    rows = defaultdict(lambda: [0, 0])  # key -> [instance-surfaces, unique model-surfaces]
    by = {"shader": rows}
    tables = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    materials_seen = {}
    for mid, n in counts.items():
        info = models[mid]
        if "gltf" not in info:
            continue
        gpath = os.path.join(shared, info["gltf"])
        side = os.path.join(os.path.dirname(gpath), "bg-materials.json")
        mats = {}
        if os.path.exists(side):
            for m in load(side)["materials"]:
                mats[m["name"]] = m
        doc = load(gpath)
        gmats = doc.get("materials", [])
        for mesh in doc.get("meshes", [])[:1]:
            for prim in mesh["primitives"]:
                mname = gmats[prim["material"]]["name"] if "material" in prim else None
                src = mats.get(mname)
                attrs = prim["attributes"]
                shader = src["shader"] if src else "(none)"
                keys = ",".join(f"{k}={v}" for k, v in sorted((src or {}).get("keys", {}).items()))
                samplers = ",".join(sorted(t["sampler"].replace("g_Sampler", "") for t in (src or {}).get("textures", [])))
                vattr = ("C" if "COLOR_0" in attrs else "-") + ("U1" if "TEXCOORD_1" in attrs else "--")
                for table, key in [("shader", shader), ("keys", shader + " | " + (keys or "(no keys)")),
                                   ("samplers", shader + " | " + samplers), ("vertex", shader + " | " + vattr),
                                   ("old", old_outcome(src)), ("new", new_outcome(src)),
                                   ("layerchange", str(blend_change(src)))]:
                    tables[table][key][0] += n
                    tables[table][key][1] += 1
                if src:
                    materials_seen[mname] = src
    return {k: {kk: vv for kk, vv in sorted(v.items(), key=lambda x: -x[1][0])} for k, v in tables.items()}, materials_seen

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = None
    if "--json" in sys.argv:
        out = sys.argv[sys.argv.index("--json") + 1]
        args = [a for a in args if a != out]
    result = {}
    for bg in args:
        tables, mats = census(bg)
        result[bg] = {"tables": tables, "materials": len(mats)}
        print(f"== {bg} ({len(mats)} distinct materials)")
        for name, t in tables.items():
            print(f"-- {name}  [instance-surfaces, unique model-surfaces]")
            for k, v in t.items():
                print(f"   {v[0]:7d} {v[1]:5d}  {k}")
    if out:
        with open(out, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=1, ensure_ascii=False)

if __name__ == "__main__":
    main()
