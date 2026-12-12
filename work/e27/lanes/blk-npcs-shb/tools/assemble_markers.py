"""blk-npcs-shb step 2: markers.json per bg (same categories/items and exit pairing as tools/territory/build_scene.py steps 4, without the model
conversion) from the SceneBridge layer files of step 1. Everything in SCRATCH. Destination PopRanges of exits are read from the destination bg's
plan layers (cache copy, else one SceneBridge call per missing layer into scratch/dest).
Usage: python -I -B -X utf8 assemble_markers.py <scratch_root>"""
import sys, json, csv, subprocess, os
from collections import defaultdict
from pathlib import Path
ROOT = Path("D:/Download/remake")
SCR = Path(sys.argv[1])
DOTNET = ROOT / "work/engine_route/dotnet10/dotnet.exe"
BRIDGE = ROOT / "tools/scene_bridge/bin/Release/net10.0/SceneBridge.dll"
SQPACK = "D:/Download/FINAL FANTASY XIV TC/game/sqpack"
ENV = dict(os.environ, DOTNET_CLI_HOME=str(ROOT / "work/engine_route/dotnet-home"), DOTNET_NOLOGO="1")
CATS = {"ExitRange": "exits", "PopRange": "popRanges", "MapRangeBGM": "musicRanges", "MapRange": "mapRanges", "CollisionBox": "collisionBoxes",
        "EventNPC": "eventNpcs", "BattleNPC": "battleNpcs", "EventObject": "eventObjects", "EventRange": "eventRanges", "Aetheryte": "aetherytes",
        "PositionMarker": "positionMarkers", "PrefetchRange": "prefetchRanges", "GimmickRange": "gimmickRanges", "ChairMarker": "chairMarkers",
        "TargetMarker": "targetMarkers", "ClientPath": "clientPaths", "ServerPath": "serverPaths", "QuestMarker": "questMarkers",
        "FateRange": "fateRanges", "Treasure": "treasures", "Gathering": "gathering", "VFX": "vfx", "Sound": "sounds", "LineVFX": "lineVfx"}
rows = {r["territory_id"]: r for r in csv.DictReader(open(ROOT / "work/map_inventory/territories.csv", encoding="utf-8-sig"))}
def bgdir(row): return "bg/" + row["bg_path"].split("/level/")[0]
def jl(p): return json.load(open(p, encoding="utf8"))
dest_cache, dest_runs = {}, []
def dest_pops(t):
    if t in dest_cache: return dest_cache[t]
    row = rows.get(str(t)); found = {}
    if row:
        d = bgdir(row); name = d.split("/")[-1]
        for lf in ("planmap", "planevent", "planlive"):
            own = SCR / "cache" / name / "scene/layers" / (lf + ".json")
            if not own.exists():
                own = SCR / "dest" / (name + "-" + lf + ".json"); own.parent.mkdir(parents=True, exist_ok=True)
                if not own.exists():
                    r = subprocess.run([str(DOTNET), str(BRIDGE), SQPACK, f"{d}/level/{lf}.lgb", str(own), "--full-markers"], capture_output=True, text=True, env=ENV)
                    dest_runs.append(dict(bg=name, layer=lf, exit=r.returncode))
                    if not own.exists(): continue
            doc = jl(own)
            for m in doc["markers"]:
                if m["type"] == "PopRange":
                    found.setdefault(m["InstanceId"], dict(m, layerFile=lf, bg=d))
    dest_cache[t] = (row, found); return dest_cache[t]
summary = {}
for bgp in sorted((SCR / "cache").iterdir()):
    bg = bgp.name; layers = {}
    for lf in ("planevent", "planmap", "planlive"):
        p = bgp / "scene/layers" / (lf + ".json")
        if p.exists(): layers[lf] = jl(p)
    if not layers: continue
    d = None
    for r in rows.values():
        if r["bg_path"].split("/level/")[0].split("/")[-1] == bg and "/" + bg + "/level/" in "/" + r["bg_path"]:
            d = bgdir(r); break
    tts = sorted((int(k) for k, r in rows.items() if bgdir(r) == d))
    markers = defaultdict(list)
    for lf, doc in layers.items():
        for m in doc["markers"]:
            cat = CATS.get(m["type"], "other")
            item = {k: m.get(k) for k in ("id", "InstanceId", "Name", "type", "layer", "layerId", "rootLayerId", "festivalId", "effectiveFestivalId",
                                          "effectiveTemporary", "layerSets", "position", "matrix", "transform", "trigger")}
            item["layerFile"] = lf; nd = m.get("nativeData") or {}
            if m["type"] in ("MapRangeBGM", "MapRange"):
                item.update(situation=m.get("situation"), zoneInOnly=m.get("zoneInOnly"), shape=m.get("shape"), priority=m.get("Priority"), enabled=m.get("enabled"),
                            bgmEnabled=m.get("bgmEnabled"), map=nd.get("Map"), placeNameBlock=nd.get("PlaceNameBlock"), placeNameSpot=nd.get("PlaceNameSpot"),
                            weather=nd.get("Weather"), mapEnabled=nd.get("MapEnabled"), weatherEnabled=nd.get("WeatherEnabled"))
            else:
                item["nativeData"] = nd
            markers[cat].append(item)
    for k in CATS.values(): markers.setdefault(k, [])
    for e in markers["exits"]:
        nd = e["nativeData"]; row, pops = dest_pops(nd.get("TerritoryType")); pop = pops.get(nd.get("DestInstanceId"))
        e["destination"] = {"territoryType": nd.get("TerritoryType"), "zoneId": nd.get("ZoneId"), "destInstanceId": nd.get("DestInstanceId"),
                            "returnInstanceId": nd.get("ReturnInstanceId"), "exitType": nd.get("ExitType"), "index": nd.get("Index"),
                            "bg": row["bg_path"] if row else None, "placeName": row["place_name"] if row else None, "paired": pop is not None,
                            "popRange": None if pop is None else {k: pop.get(k) for k in ("id", "InstanceId", "position", "matrix", "transform", "layerFile", "nativeData")}}
    counts = {k: len(v) for k, v in markers.items()}
    (bgp / "scene").mkdir(parents=True, exist_ok=True)
    json.dump({"bg": d, "territoryTypes": tts, "counts": counts, "markers": markers}, open(bgp / "scene/markers.json", "w", encoding="utf8"), ensure_ascii=False)
    summary[bg] = dict(bg=d, territoryTypes=tts, counts={k: v for k, v in counts.items() if v and k in ("eventNpcs", "eventObjects", "aetherytes", "exits", "popRanges", "chairMarkers")})
    print(bg, summary[bg]["counts"], flush=True)
json.dump(dict(bgs=summary, destRuns=dest_runs), open(SCR / "markers-summary.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
