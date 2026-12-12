"""blk-npcs-ew step 4: zone-line and aetheryte SUPPLEMENT files for the territories of <work>/terr.json.
Same record shape as tools/original-client/travel/build_travel_data.py (zone-lines.json / aetherytes.json), which stays untouched.
Inputs: <work>/cache/<bg>/scene/markers.json (make_markers.py), TC sheets TerritoryType/PlaceName/Aetheryte/TerritoryTypeTelepo/Level
(tools/original-client/travel/_sheets.py), destination PopRange markers (own bgs; other bgs through SceneBridge into <work>/cache-dest).
Usage: python -I -B -X utf8 build_travel_supplements.py <work_dir>
"""
import sys, json, math, os, subprocess, collections
from pathlib import Path
ROOT = Path("D:/Download/remake")
work = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ROOT / "tools/original-client/travel"))
import _sheets as S  # noqa: E402
S.EXPANDED = work / "schemas_travel"

TT = S.read("TerritoryType", named=False).rows
PN = S.read("PlaceName").rows
AE = S.read("Aetheryte").rows
TELEPO = S.read("TerritoryTypeTelepo").rows
LEVEL = None


def pn(i):
    return PN.get(i, {}).get("Name", "") if i else ""


def facing(matrix):
    return round(math.atan2(matrix[8], matrix[10]), 4)


def level_row(i):
    global LEVEL
    if LEVEL is None:
        LEVEL = S.read("Level").rows
    return LEVEL.get(i)


terr = {int(k): v for k, v in json.load(open(work / "terr.json", encoding="utf8")).items()}
bgname = lambda path: path.rsplit("/level/", 1)[0].rsplit("/", 1)[1]
MARK, POP = {}, {}


def load_bg(name):
    p = work / "cache" / name / "scene/markers.json"
    if p.exists():
        d = json.load(open(p, encoding="utf8"))
        MARK[name] = d
        for pr in d["markers"].get("popRanges", []):
            POP.setdefault(pr["InstanceId"], {"bg": name, "position": [round(x, 3) for x in pr["position"]], "facing": facing(pr["matrix"]), "layer": pr.get("layer")})
        return True
    return False


for t, v in terr.items():
    load_bg(bgname(v["bgPath"]))

DEST_BG = {}


def dest_pops(territory):
    """PopRange markers of a destination territory that is not one of ours: SceneBridge on its planmap/planevent/planlive (read-only sqpack)."""
    row = TT.get(territory)
    if not row:
        return
    path = row["Column1"]
    name = bgname(path)
    if name in MARK or name in DEST_BG:
        return
    DEST_BG[name] = path
    env = dict(os.environ, DOTNET_CLI_HOME=str(ROOT / "work/engine_route/dotnet-home"), DOTNET_NOLOGO="1", DOTNET_CLI_TELEMETRY_OPTOUT="1")
    for layer in ("planmap", "planevent", "planlive"):
        out = work / "cache-dest" / name / f"{layer}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        if not out.exists():
            subprocess.run([str(ROOT / "work/engine_route/dotnet10/dotnet.exe"), str(ROOT / "tools/scene_bridge/bin/Release/net10.0/SceneBridge.dll"),
                            "D:/Download/FINAL FANTASY XIV TC/game/sqpack", f"bg/{path.rsplit('/level/', 1)[0]}/level/{layer}.lgb", str(out), "--full-markers"],
                           capture_output=True, text=True, env=env)
        if out.exists():
            for m in json.load(open(out, encoding="utf8"))["markers"]:
                if m["type"] == "PopRange":
                    POP.setdefault(m["InstanceId"], {"bg": name, "position": [round(x, 3) for x in m["position"]], "facing": facing(m["matrix"]), "layer": m.get("layer")})


# ----------------------------------------------------------------------------------------------------------- zone lines
zone_lines, gaps = [], []
for name, d in sorted(MARK.items()):
    ttypes = d["territoryTypes"]
    owner = next((t for t in sorted(terr) if bgname(terr[t]["bgPath"]) == name and TT[t]["Column0"] == name), None) or min(t for t in terr if bgname(terr[t]["bgPath"]) == name)
    for e in d["markers"].get("exits", []):
        n = e["nativeData"]
        dest_t = n.get("TerritoryType")
        if n.get("DestInstanceId") not in POP:
            dest_pops(dest_t)
        p = POP.get(n.get("DestInstanceId"))
        rec = {"bg": name, "territory": owner, "territoryCandidates": ttypes, "territoryName": pn(TT.get(owner, {}).get("Column9")),
               "exitInstanceId": e["InstanceId"], "layer": e.get("layer"), "layerSets": e.get("layerSets"),
               "position": [round(x, 3) for x in e["position"]], "scale": [round(x, 3) for x in e["transform"]["scale"]],
               "rotation": [round(x, 4) for x in e["transform"]["rotation"]], "shape": (e.get("trigger") or {}).get("shape"),
               "exitType": n.get("ExitType"), "destTerritory": dest_t, "destTerritoryName": pn(TT.get(dest_t, {}).get("Column9")),
               "destInstanceId": n.get("DestInstanceId"), "returnInstanceId": n.get("ReturnInstanceId"), "runningDirection": n.get("PlayerRunningDirection"),
               "destPosition": p["position"] if p else None, "destFacing": p["facing"] if p else None, "paired": p is not None,
               "label": "client-layout (LGB ExitRange + paired PopRange)"}
        if p is None:
            rec["gap"] = "destination PopRange %s is in no layout file read (destination territory %s)" % (n.get("DestInstanceId"), dest_t)
            gaps.append({"exitInstanceId": e["InstanceId"], "bg": name, "destTerritory": dest_t, "reason": rec["gap"]})
        zone_lines.append(rec)
open(work / "zone-lines-ew.json", "w", encoding="utf-8", newline="\n").write(json.dumps({
    "schema": 1, "kind": "zone-lines", "status": "DATA ONLY; engineering check, nothing run in the client",
    "note": "SUPPLEMENT to data/original-client/travel/zone-lines.json (same record shape, not merged): ExitRange markers of the Shadowbringers/Endwalker-era "
            "layouts of work/e27/lanes/blk-npcs-ew. Client message 527 carries the exit-range layout instance id (MEASURED layout); equality with exitInstanceId is INFERRED "
            "(docs/original-client-travel-packets.md 5.4). territory = the TerritoryType whose Name equals the bg code, else the lowest id on the bg; siblings share the bg (territoryCandidates).",
    "counts": {"zoneLines": len(zone_lines), "withDestination": sum(1 for r in zone_lines if r["destPosition"]), "backgrounds": len(MARK)},
    "gaps": gaps, "zoneLines": zone_lines}, ensure_ascii=False, indent=1))

# ----------------------------------------------------------------------------------------------------------- aetherytes
def telepo(t):
    r = TELEPO.get(t)
    return {"x": r["X"], "y": r["Y"], "expansion": r["Expansion"], "relay": r["Relay"]} if r else None


crystal = collections.defaultdict(list)
for name, d in MARK.items():
    for a in d["markers"].get("aetherytes", []):
        crystal[a["nativeData"]["ParentData"]["BaseId"]].append({"bg": name, "instanceId": a["InstanceId"], "position": [round(x, 3) for x in a["position"]]})
aeth, housing = [], []
for rid, r in sorted(AE.items()):
    t = r["Territory"]
    if t not in terr:
        continue
    name = pn(r["PlaceName"])
    an = pn(r["AethernetName"])
    levels = []
    for k in range(4):
        lid = r["Level%d" % k]
        if not lid:
            continue
        p = POP.get(lid)
        src, pos, face = None, None, None
        if p:
            src, pos, face = "client-layout (PopRange marker with this InstanceId)", p["position"], p["facing"]
        else:
            lr = level_row(lid)
            if lr:
                src, pos, face = "client-sheet (Level row %d)" % lid, [round(lr["X"], 3), round(lr["Y"], 3), round(lr["Z"], 3)], round(lr["Yaw"], 4)
        levels.append({"slot": k, "levelId": lid, "position": pos, "facing": face, "bg": p["bg"] if p else None, "source": src,
                       "gap": None if pos else "PopRange %d is in no layout file read and the Level sheet has no such row" % lid})
    aeth.append({"aetheryteId": rid, "kind": "aetheryte" if r["IsAetheryte"] else "aethernet-shard", "name": name or an, "placeName": name, "aethernetName": an,
                 "territory": t, "territoryName": pn(TT[t].get("Column9")), "map": r["Map"], "aethernetGroup": r["AethernetGroup"], "order": r["Order"],
                 "invisible": bool(r["Invisible"]), "requiredQuest": r["RequiredQuest"] or None,
                 "teleportListed": bool(r["IsAetheryte"]) and r["Order"] != 0,
                 "aetherstream": [r["AetherstreamX"], r["AetherstreamY"]], "territoryTelepo": telepo(t),
                 "arrival": next((l for l in levels if l["position"]), None), "levels": levels,
                 "crystal": crystal.get(rid, []), "label": "client-sheet (Aetheryte, PlaceName TC); positions client-layout"})
groups = collections.defaultdict(list)
for a in aeth:
    if a["aethernetGroup"] and (a["aethernetName"] or a["kind"] == "aetheryte"):
        groups[a["aethernetGroup"]].append(a["aetheryteId"])
open(work / "aetherytes-ew.json", "w", encoding="utf-8", newline="\n").write(json.dumps({
    "schema": 1, "kind": "aetherytes", "status": "DATA ONLY; engineering check, nothing run in the client",
    "note": "SUPPLEMENT to data/original-client/travel/aetherytes.json (same record shape, not merged): Aetheryte sheet rows whose Territory is one of the territories of "
            "work/e27/lanes/blk-npcs-ew. aethernetGroups lists only the members that lie in these territories (a group may continue in territories outside this supplement).",
    "counts": {"rows": len(aeth), "teleportListed": sum(a["teleportListed"] for a in aeth), "aethernetShards": sum(1 for a in aeth if a["kind"] == "aethernet-shard"),
               "withArrival": sum(1 for a in aeth if a["arrival"]), "withoutArrival": sum(1 for a in aeth if not a["arrival"])},
    "teleportListRule": "teleportListed = IsAetheryte and Order != 0 (client UpdateAetheryteList 0xa1b8d0, MEASURED in docs/original-client-travel-packets.md section 4)",
    "aethernetGroups": {str(g): sorted(v) for g, v in sorted(groups.items())},
    "teleportCostInputsPerTerritory": {str(t): telepo(t) for t in sorted({a["territory"] for a in aeth}) if telepo(t)},
    "aetherytes": aeth}, ensure_ascii=False, indent=1))
print("zone lines", len(zone_lines), "gaps", len(gaps), "aetheryte rows", len(aeth), "withArrival", sum(1 for a in aeth if a["arrival"]), "destBgs", sorted(DEST_BG))
