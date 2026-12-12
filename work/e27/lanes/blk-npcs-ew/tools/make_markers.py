"""blk-npcs-ew step 1: SceneBridge layer JSON (work dir) -> <work>/cache/<bg>/scene/markers.json, same shape as
tools/territory/build_scene.py step 4 (markers only; no terrain/model conversion, no state/ write).

Usage: python -I -B -X utf8 make_markers.py <work_dir>
Reads  <work>/terr.json (TerritoryType id -> bg, bgPath, from the TC TerritoryType sheet), <work>/cache/<bg>/scene/layers/*.json
Writes <work>/cache/<bg>/scene/markers.json and a stub <work>/cache/<bg>/collision/gate-report.json (reachability NOT computed).
"""
import json, sys, collections
from pathlib import Path
sys.path.insert(0, "D:/Download/remake/tools/job_audit")
import local_excel as LE

CATS = {"ExitRange": "exits", "PopRange": "popRanges", "MapRangeBGM": "musicRanges", "MapRange": "mapRanges",
        "CollisionBox": "collisionBoxes", "EventNPC": "eventNpcs", "BattleNPC": "battleNpcs",
        "EventObject": "eventObjects", "EventRange": "eventRanges", "Aetheryte": "aetherytes",
        "PositionMarker": "positionMarkers", "PrefetchRange": "prefetchRanges", "GimmickRange": "gimmickRanges",
        "ChairMarker": "chairMarkers", "TargetMarker": "targetMarkers", "ClientPath": "clientPaths",
        "ServerPath": "serverPaths", "QuestMarker": "questMarkers", "FateRange": "fateRanges",
        "Treasure": "treasures", "Gathering": "gathering", "VFX": "vfx", "Sound": "sounds", "LineVFX": "lineVfx"}
KEYS = ("id", "InstanceId", "Name", "type", "layer", "layerId", "rootLayerId", "festivalId", "effectiveFestivalId",
        "effectiveTemporary", "layerSets", "position", "matrix", "transform", "trigger")
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")


def main(work):
    work = Path(work)
    terr = json.load(open(work / "terr.json", encoding="utf8"))
    allrows = LE.read_sheet(EXD, "TerritoryType", None).rows
    by_path = collections.defaultdict(list)
    for k, r in allrows.items():
        by_path[r["Column1"]].append(k)
    done = set()
    for t, v in terr.items():
        bgdir = "bg/" + v["bgPath"].rsplit("/level/", 1)[0]
        name = bgdir.rsplit("/", 1)[1]
        if name in done:
            continue
        done.add(name)
        ttypes = sorted(by_path[v["bgPath"]])
        scene = work / "cache" / name / "scene"
        markers = collections.defaultdict(list)
        for layer in ("bg", "planevent", "planmap", "planlive"):
            p = scene / "layers" / f"{layer}.json"
            doc = json.load(open(p, encoding="utf8"))
            for m in doc["markers"]:
                cat = CATS.get(m["type"], "other")
                item = {k: m.get(k) for k in KEYS}
                item["layerFile"] = layer
                nd = m.get("nativeData") or {}
                if m["type"] in ("MapRangeBGM", "MapRange"):
                    item.update(situation=m.get("situation"), shape=m.get("shape"), priority=m.get("Priority"),
                                map=nd.get("Map"), placeNameBlock=nd.get("PlaceNameBlock"), placeNameSpot=nd.get("PlaceNameSpot"))
                else:
                    item["nativeData"] = nd
                markers[cat].append(item)
        for c in ("eventNpcs", "chairMarkers", "aetherytes", "exits", "popRanges", "eventObjects"):
            markers.setdefault(c, [])
        out = {"bg": bgdir, "territoryTypes": ttypes, "counts": {k: len(x) for k, x in markers.items()}, "markers": markers,
               "madeBy": "work/e27/lanes/blk-npcs-ew/tools/make_markers.py (SceneBridge layers only)"}
        (scene / "markers.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
        gate = work / "cache" / name / "collision"
        gate.mkdir(parents=True, exist_ok=True)
        (gate / "gate-report.json").write_text(json.dumps({"variants": [{"levelPoints": [], "note": "reachability NOT computed (no collision pack for this bg)"}]}), encoding="utf-8")
        print(name, ttypes, {k: len(x) for k, x in markers.items() if k in ("eventNpcs", "aetherytes", "exits", "popRanges", "eventObjects")}, flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
