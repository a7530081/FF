"""blk-npcs-dt stage 1: layout markers + territory NPC source files for the Dawntrail bgs, built ONLY in a scratch tree.

Nothing is written to the repository. The repository tools are copied into <scratch>/root (the tools derive ROOT from their own
path, so every output lands in the scratch tree), the layer JSONs of each bg come from the existing SceneBridge single-file lookup
(planevent.lgb + planmap.lgb through Lumina on the read-only installation, the same call tools/territory/build_scene.py makes),
then tools/territory/npcs/build_npcs.py (the producer of data/territories/npcs/<bg>.json) runs on those bgs.

Two edits are made to the COPY of build_npcs.py (asserted anchors, listed in STATUS.md):
  * EXTRA_BGS gets the Dawntrail/Endwalker bgs of this lane;
  * the collision gate report (per-marker reachability) is not available for these bgs (no collision cache is built), so the
    reachability field is the existing "evaluated: false" branch.

Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 stage1_source.py <scratch-dir>
"""
import csv, hashlib, json, os, re, shutil, subprocess, sys
from pathlib import Path

REPO = Path("D:/Download/remake")
LANE = Path(__file__).resolve().parent
sys.path.insert(0, str(LANE))
from territories import UNION, bg_table  # noqa: E402

SQPACK = "D:/Download/FINAL FANTASY XIV TC/game/sqpack"
DOTNET = REPO / "work/engine_route/dotnet10/dotnet.exe"
SCENE_BRIDGE = REPO / "tools/scene_bridge/bin/Release/net10.0/SceneBridge.dll"
MARKER_CATEGORIES = {
    "ExitRange": "exits", "PopRange": "popRanges", "MapRangeBGM": "musicRanges", "MapRange": "mapRanges",
    "CollisionBox": "collisionBoxes", "EventNPC": "eventNpcs", "BattleNPC": "battleNpcs",
    "EventObject": "eventObjects", "EventRange": "eventRanges", "Aetheryte": "aetherytes",
    "PositionMarker": "positionMarkers", "PrefetchRange": "prefetchRanges", "GimmickRange": "gimmickRanges",
    "ChairMarker": "chairMarkers", "TargetMarker": "targetMarkers", "ClientPath": "clientPaths",
    "ServerPath": "serverPaths", "QuestMarker": "questMarkers", "FateRange": "fateRanges",
    "Treasure": "treasures", "Gathering": "gathering", "VFX": "vfx", "Sound": "sounds", "LineVFX": "lineVfx",
}
COPY = ["tools/territory/npcs", "tools/territory/transport", "tools/story/_msq_schema.py", "tools/job_audit/local_excel.py"]
DATA_COPY = ["data/story/msq/chain.json", "data/jobs/job-quests.json", "data/territories/npcs/index.json",
             "state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml"]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def env(scratch):
    e = dict(os.environ)
    e["DOTNET_CLI_HOME"] = str(scratch / "dotnet-home")
    e["DOTNET_NOLOGO"] = "1"
    e["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
    return e


def fetch_layer(scratch, bg_dir, layer, out):
    """SceneBridge --full-markers for one lgb. exit 0 ok, 3 unresolved shared groups, 4 parser rejected."""
    if out.exists():
        return json.loads(out.read_text("utf-8")), "cached"
    out.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([str(DOTNET), str(SCENE_BRIDGE), SQPACK, f"{bg_dir}/level/{layer}.lgb", str(out), "--full-markers"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=env(scratch))
    if r.returncode not in (0, 3, 4) or not out.exists():
        return None, f"exit {r.returncode}: {(r.stderr or r.stdout)[-300:]}"
    return json.loads(out.read_text("utf-8")), f"exit {r.returncode}"


def main():
    scratch = Path(sys.argv[1]).resolve()
    root = scratch / "root"
    for rel in COPY:
        src, dst = REPO / rel, root / rel
        if src.is_dir():
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__"), dirs_exist_ok=True)
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    for rel in DATA_COPY:
        dst = root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO / rel, dst)
    (root / "data/territories/transports").mkdir(parents=True, exist_ok=True)
    for f in (REPO / "data/territories/transports").glob("*.json"):
        shutil.copy2(f, root / "data/territories/transports" / f.name)

    bgs, report = bg_table(), {}
    cache = root / "state/conversion-cache/territories"
    for bg, b in sorted(bgs.items()):
        layers, notes = {}, {}
        for layer in ("planevent", "planmap"):
            doc, how = fetch_layer(scratch, b["bgDir"], layer, cache / bg / "scene/layers" / f"{layer}.json")
            notes[layer] = how
            if doc is not None:
                layers[layer] = doc
        report[bg] = {"bgDir": b["bgDir"], "fetch": notes, "sources": {}}
        for layer, doc in layers.items():
            for path, info in doc.get("sources", {}).items():
                if path.endswith(f"/level/{layer}.lgb"):
                    report[bg]["sources"][path] = info
        if "planevent" not in layers or "planmap" not in layers:
            report[bg]["missing"] = [x for x in ("planevent", "planmap") if x not in layers]
            continue
        markers = {}
        for layer in ("planevent", "planmap"):
            for m in layers[layer]["markers"]:
                cat = MARKER_CATEGORIES.get(m["type"], "other")
                item = {k: m.get(k) for k in ("id", "InstanceId", "Name", "type", "layer", "layerId", "rootLayerId", "festivalId",
                                              "effectiveFestivalId", "effectiveTemporary", "layerSets", "position", "matrix", "transform", "trigger")}
                item["layerFile"] = layer
                item["nativeData"] = m.get("nativeData") or {}
                markers.setdefault(cat, []).append(item)
        for cat in ("eventNpcs", "chairMarkers", "exits", "popRanges", "eventObjects", "aetherytes"):
            markers.setdefault(cat, [])
        sc = cache / bg / "scene"
        (sc / "markers.json").write_text(json.dumps({"bg": b["bgDir"], "territoryTypes": b["ids"], "counts": {k: len(v) for k, v in markers.items()},
                                                     "markers": markers}, ensure_ascii=False), "utf-8")
        report[bg]["counts"] = {k: len(v) for k, v in markers.items() if k in ("eventNpcs", "eventObjects", "aetherytes", "exits", "popRanges")}
        (cache / bg / "collision").mkdir(parents=True, exist_ok=True)
        print(bg, report[bg]["counts"], notes, flush=True)

    # patch the copy of build_npcs.py
    p = root / "tools/territory/npcs/build_npcs.py"
    s = p.read_text("utf-8")
    anchor = '"f1f2": 152, "f1f3": 153,'
    assert anchor in s
    extra = ", ".join(f'"{bg}": {b["primary"]}' for bg, b in sorted(bgs.items()) if report[bg].get("counts") is not None)
    s = s.replace('EXTRA_BGS = {', 'EXTRA_BGS = {' + extra + ', ', 1)
    g_old = 'gate = json.loads((CACHE / bg / "collision/gate-report.json").read_text("utf-8"))["variants"][0]\n        reach = {p["row"]: p for p in gate["levelPoints"] if p["type"] == 1008}'
    assert g_old in s
    s = s.replace(g_old, 'reach = {}   # blk-npcs-dt: no collision cache / gate report for these bgs')
    r_old = '"festival/temporary layers are excluded from the collision pack and gate"'
    assert r_old in s
    s = s.replace(r_old, '"no collision gate report is built for this bg (blk-npcs-dt); reachability not evaluated"')
    p.write_text(s, "utf-8")

    todo = [bg for bg in sorted(bgs) if report[bg].get("counts") is not None]
    (scratch / "stage1-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), "utf-8")
    r = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(p), "--bgs", ",".join(todo)], cwd=str(root), capture_output=True,
                       text=True, encoding="utf-8", errors="replace", env=env(scratch))
    print(r.stdout[-3000:])
    print(r.stderr[-3000:])
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
