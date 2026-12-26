"""blk-territories-arr: scene markers (PopRange / ExitRange / Aetheryte ...) of bgs that have no pack in state/conversion-cache, written to a SCRATCH cache.

Same method as tools/territory/build_scene.py step 4 (SceneBridge --full-markers on the four plan layers of the bg, markers grouped by the same
MARKER_CATEGORIES, exits paired with the destination PopRange). Nothing but those single-LGB lookups is read from the installation
(read-only); no model/texture conversion, nothing is written to the repository: output is SCRATCH/travel/cache/<bg>/scene/{layers,markers.json}.

  python -I -B -X utf8 bake_scratch_markers.py SCRATCH_DIR  bg [bg ...]
"""
import collections, json, os, subprocess, sys
from pathlib import Path

ROOT = Path(os.environ["BLK_ROOT"]).resolve() if os.environ.get("BLK_ROOT") else next(p for p in Path(__file__).resolve().parents if (p / "data/story/quests").is_dir())
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "tools/territory"))
import _scene_common as C  # read-only helpers (paths, csv reader)

SQPACK = Path(os.getenv("FFXIV_SQPACK") or Path(os.getenv("E27_TC") or ROOT.parent / "FINAL FANTASY XIV TC") / "game/sqpack").resolve()
MARKER_CATEGORIES = {   # copy of tools/territory/build_scene.py MARKER_CATEGORIES
    "ExitRange": "exits", "PopRange": "popRanges", "MapRangeBGM": "musicRanges", "MapRange": "mapRanges",
    "CollisionBox": "collisionBoxes", "EventNPC": "eventNpcs", "BattleNPC": "battleNpcs",
    "EventObject": "eventObjects", "EventRange": "eventRanges", "Aetheryte": "aetherytes",
    "PositionMarker": "positionMarkers", "PrefetchRange": "prefetchRanges", "GimmickRange": "gimmickRanges",
    "ChairMarker": "chairMarkers", "TargetMarker": "targetMarkers", "ClientPath": "clientPaths",
    "ServerPath": "serverPaths", "QuestMarker": "questMarkers", "FateRange": "fateRanges",
    "Treasure": "treasures", "Gathering": "gathering", "VFX": "vfx", "Sound": "sounds", "LineVFX": "lineVfx",
}
LAYERS = ["bg", "planevent", "planmap", "planlive"]


def bridge(scratch: Path, lgb: str, out: Path):
    if out.exists():
        return json.loads(out.read_text("utf-8-sig"))
    out.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, TEMP=str(scratch), TMP=str(scratch), TMPDIR=str(scratch), DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(scratch / "dotnet-home"), DOTNET_NOLOGO="1", DOTNET_CLI_TELEMETRY_OPTOUT="1")
    r = subprocess.run([str(C.DOTNET), str(C.SCENE_BRIDGE), str(SQPACK), lgb, str(out), "--full-markers"], capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    if r.returncode not in (0, 3, 4):
        raise SystemExit("SceneBridge %s exit %d: %s" % (lgb, r.returncode, (r.stderr or r.stdout)[-400:]))
    doc = json.loads(out.read_text("utf-8-sig"))
    if doc.get("parseFailed"):
        raise RuntimeError("marker parse failed: " + lgb)
    return doc


def bake(scratch: Path, bg_name: str):
    rows = C.territory_rows()
    ids = sorted(int(k) for k, r in rows.items() if r["bg_path"].split("/level/")[0].split("/")[-1] == bg_name)
    bg_dir, name, _ = C.resolve_territory(str(ids[0]))
    scene = scratch / "travel/cache" / name / "scene"
    scene.mkdir(parents=True, exist_ok=False)
    layer_docs = {l: bridge(scratch, "%s/level/%s.lgb" % (bg_dir, l), scene / "layers" / ("%s.json" % l)) for l in LAYERS}
    markers = collections.defaultdict(list)
    for layer, doc in layer_docs.items():
        for m in doc["markers"]:
            cat = MARKER_CATEGORIES.get(m["type"], "other")
            item = {k: m.get(k) for k in ("id", "InstanceId", "Name", "type", "layer", "layerId", "rootLayerId", "festivalId", "effectiveFestivalId",
                                          "effectiveTemporary", "layerSets", "position", "matrix", "transform", "trigger")}
            item["layerFile"] = layer
            nd = m.get("nativeData") or {}
            if m["type"] in ("MapRangeBGM", "MapRange"):
                item.update(situation=m.get("situation"), zoneInOnly=m.get("zoneInOnly"), shape=m.get("shape"), priority=m.get("Priority"),
                            enabled=m.get("enabled"), bgmEnabled=m.get("bgmEnabled"), map=nd.get("Map"), placeNameBlock=nd.get("PlaceNameBlock"),
                            placeNameSpot=nd.get("PlaceNameSpot"), weather=nd.get("Weather"), mapEnabled=nd.get("MapEnabled"), weatherEnabled=nd.get("WeatherEnabled"))
            else:
                item["nativeData"] = nd
            markers[cat].append(item)
    dest_cache = {}

    def dest_markers(territory):
        if territory in dest_cache:
            return dest_cache[territory]
        row = rows.get(str(territory))
        found = {}
        if row:
            dbg, dname, _ = C.resolve_territory(str(territory))
            for layer in ("planmap", "planevent", "planlive"):
                own = C.TERRITORIES / dname / "scene" / "layers" / ("%s.json" % layer)      # existing cache, read-only
                path = own if own.exists() else scratch / "travel/cache" / name / "scene/destinations" / ("%s-%s.json" % (dname, layer))
                try:
                    doc = bridge(scratch, "%s/level/%s.lgb" % (dbg, layer), path) if not own.exists() else json.loads(own.read_text("utf-8-sig"))
                except SystemExit:
                    continue
                for m in doc["markers"]:
                    if m["type"] == "PopRange":
                        found.setdefault(m["InstanceId"], dict(m, layerFile=layer, bg=dbg))
        dest_cache[territory] = (row, found)
        return dest_cache[territory]

    for exit_ in markers["exits"]:
        nd = exit_["nativeData"]
        dest_t = nd.get("TerritoryType")
        row, pops = dest_markers(dest_t)
        pop = pops.get(nd.get("DestInstanceId"))
        exit_["destination"] = {"territoryType": dest_t, "zoneId": nd.get("ZoneId"), "destInstanceId": nd.get("DestInstanceId"),
                                "returnInstanceId": nd.get("ReturnInstanceId"), "exitType": nd.get("ExitType"), "index": nd.get("Index"),
                                "bg": row["bg_path"] if row else None, "placeName": row["place_name"] if row else None, "paired": pop is not None,
                                "popRange": None if pop is None else {k: pop.get(k) for k in ("id", "InstanceId", "position", "matrix", "transform", "layerFile", "nativeData")}}
    counts = {k: len(v) for k, v in markers.items()}
    (scene / "markers.json").write_text(json.dumps({"bg": bg_dir, "territoryTypes": ids, "counts": counts, "markers": markers}, ensure_ascii=False, indent=1), "utf-8")
    return counts


if __name__ == "__main__":
    scratch = Path(sys.argv[1]).resolve()
    cache = scratch / "travel/cache"
    if cache.exists() or cache.is_symlink():
        raise SystemExit("refusing to overwrite scratch: %s" % cache)
    cache.mkdir(parents=True, exist_ok=False)
    for bg in sys.argv[2:]:
        print(bg, json.dumps(bake(scratch, bg)))
