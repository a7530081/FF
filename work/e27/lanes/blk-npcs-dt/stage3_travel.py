"""blk-npcs-dt stage 3: zone lines and aetherytes of the Dawntrail/Endwalker territories of this lane, as SUPPLEMENT files with the entry shape
of data/original-client/travel/zone-lines.json and aetherytes.json (generator: tools/original-client/travel/build_travel_data.py, same rules,
same field names; run here on the stage-1 markers because state/conversion-cache has no marker file for these bgs).

Output (scratch): <scratch>/out/data/original-client/travel/zone-lines-dt.json and aetherytes-dt.json.
Run: python -I -B -X utf8 stage3_travel.py <scratch-dir>
"""
import collections, json, math, sys
from pathlib import Path

REPO = Path("D:/Download/remake")
LANE = Path(__file__).resolve().parent
sys.path.insert(0, str(LANE))
from territories import UNION, bg_table, rows as csv_rows  # noqa: E402


def facing(m):
    return round(math.atan2(m[8], m[10]), 4)


def main():
    scratch = Path(sys.argv[1]).resolve()
    root, out = scratch / "root", scratch / "out"
    # private copy of the travel sheet reader whose schema-expansion folder is in scratch (the original writes into work/lane-travel)
    tdir = root / "tools/original-client/travel"
    tdir.mkdir(parents=True, exist_ok=True)
    src = (REPO / "tools/original-client/travel/_sheets.py").read_text("utf-8")
    a1 = 'EXPANDED = ROOT / "work" / "lane-travel" / "build" / "schemas_expanded"'
    assert a1 in src
    src = src.replace(a1, f'EXPANDED = Path({str(scratch / "schemas_expanded")!r})')
    (tdir / "_sheets.py").write_text(src, "utf-8")
    sys.path.insert(0, str(tdir))
    import _sheets as S  # noqa: E402
    sys.dont_write_bytecode = True

    TT = S.read("TerritoryType", named=False).rows
    PN = S.read("PlaceName").rows
    AE = S.read("Aetheryte").rows
    TELEPO = S.read("TerritoryTypeTelepo").rows

    def pn(i):
        return PN.get(i, {}).get("Name", "") if i else ""

    bgs = bg_table()
    cache = root / "state/conversion-cache/territories"
    MARK, POP = {}, {}
    for bg in sorted(bgs):
        p = cache / bg / "scene/markers.json"
        if not p.exists():
            continue
        d = json.loads(p.read_text("utf-8"))
        MARK[bg] = d
        for q in d["markers"]["popRanges"]:
            POP[q["InstanceId"]] = {"bg": bg, "position": [round(x, 3) for x in q["position"]], "facing": facing(q["matrix"]), "layer": q.get("layer")}

    zone_lines, gaps = [], []
    for bg, d in sorted(MARK.items()):
        ids = d["territoryTypes"]
        owner = bgs[bg]["primary"]
        for e in d["markers"].get("exits", []):
            n = e["nativeData"]
            dpos = dface = None
            if n.get("DestInstanceId") in POP:
                dpos, dface = POP[n["DestInstanceId"]]["position"], POP[n["DestInstanceId"]]["facing"]
            rec = {"bg": bg, "territory": owner, "territoryCandidates": ids, "territoryName": pn(TT.get(owner, {}).get("Column9")),
                   "exitInstanceId": e["InstanceId"], "layer": e.get("layer"), "layerSets": e.get("layerSets"),
                   "position": [round(x, 3) for x in e["position"]], "scale": [round(x, 3) for x in e["transform"]["scale"]],
                   "rotation": [round(x, 4) for x in e["transform"]["rotation"]], "shape": (e.get("trigger") or {}).get("shape"),
                   "exitType": n.get("ExitType"), "destTerritory": n.get("TerritoryType"),
                   "destTerritoryName": pn(TT.get(n.get("TerritoryType"), {}).get("Column9")),
                   "destInstanceId": n.get("DestInstanceId"), "returnInstanceId": n.get("ReturnInstanceId"), "runningDirection": n.get("PlayerRunningDirection"),
                   "destPosition": dpos, "destFacing": dface, "paired": dpos is not None,
                   "label": "client-layout (LGB ExitRange + paired PopRange)"}
            if dpos is None:
                rec["gap"] = f"destination PopRange {n.get('DestInstanceId')} is not in the PopRange markers of the bgs of this lane"
                gaps.append({"exitInstanceId": e["InstanceId"], "bg": bg, "destTerritory": n.get("TerritoryType"), "reason": rec["gap"]})
            zone_lines.append(rec)
    served = {t for d in MARK.values() for t in d["territoryTypes"]}
    (out / "data/original-client/travel").mkdir(parents=True, exist_ok=True)
    (out / "data/original-client/travel/zone-lines-dt.json").write_text(json.dumps({
        "schema": 1, "kind": "zone-lines-supplement", "status": "DATA ONLY; engineering check, nothing run in the client",
        "supplementTo": "data/original-client/travel/zone-lines.json (same entry shape; entries are disjoint: bgs of Endwalker and Dawntrail)",
        "note": "exitType 1 = zone exit to another TerritoryType; exitType 2 (TerritoryType 0) = exit inside the same territory (paired by DestInstanceId). "
                "Client message 527 carries the exit-range layout instance id; equality with exitInstanceId is INFERRED (docs/original-client-travel-packets.md 5.4). "
                "territory = the TerritoryType row whose Name equals the bg code; siblings share the bg (territoryCandidates).",
        "counts": {"zoneLines": len(zone_lines), "withDestination": sum(1 for r in zone_lines if r["destPosition"]), "backgrounds": len(MARK),
                   "bgsWithZoneLines": len({r["bg"] for r in zone_lines})},
        "gaps": gaps, "zoneLines": zone_lines}, ensure_ascii=False, indent=1), "utf-8")

    crystal = collections.defaultdict(list)
    for bg, d in MARK.items():
        for a in d["markers"].get("aetherytes", []):
            crystal[a["nativeData"]["ParentData"]["BaseId"]].append({"bg": bg, "instanceId": a["InstanceId"], "position": [round(x, 3) for x in a["position"]]})

    def telepo(t):
        r = TELEPO.get(t)
        return {"x": r["X"], "y": r["Y"], "expansion": r["Expansion"], "relay": r["Relay"]} if r else None

    aeth, notcovered, housing = [], [], []
    for rid, r in sorted(AE.items()):
        t = r["Territory"]
        if not t or t not in TT or TT[t].get("Column22", 0) < 4 or not TT[t].get("Column9"):
            continue
        name, an = pn(r["PlaceName"]), pn(r["AethernetName"])
        if t not in served:
            if TT[t].get("Column22", 0) != 5:
                continue   # Endwalker (ExVersion 4) fields are not in the territory lists of the x-dt lanes
            notcovered.append({"aetheryteId": rid, "territory": t, "name": name or an, "reason": "territory not in the bgs of this lane (no marker file here)"})
            continue
        if name in ("公會房屋", "個人房屋"):
            housing.append({"aetheryteId": rid, "name": name, "territory": t})
            continue
        levels = []
        for k in range(4):
            lid = r["Level%d" % k]
            if not lid:
                continue
            p = POP.get(lid)
            levels.append({"slot": k, "levelId": lid, "position": p["position"] if p else None, "facing": p["facing"] if p else None,
                           "bg": p["bg"] if p else None, "source": "client-layout (PopRange marker with this InstanceId)" if p else None,
                           "gap": None if p else f"PopRange {lid} is in no PopRange marker of the bgs of this lane"})
        kind = "aetheryte" if r["IsAetheryte"] else "aethernet-shard"
        aeth.append({"aetheryteId": rid, "kind": kind, "name": name or an, "placeName": name, "aethernetName": an, "territory": t,
                     "territoryName": pn(TT[t].get("Column9")), "map": r["Map"], "aethernetGroup": r["AethernetGroup"], "order": r["Order"],
                     "invisible": bool(r["Invisible"]), "requiredQuest": r["RequiredQuest"] or None,
                     "teleportListed": bool(r["IsAetheryte"]) and r["Order"] != 0, "aetherstream": [r["AetherstreamX"], r["AetherstreamY"]],
                     "territoryTelepo": telepo(t), "arrival": next((l for l in levels if l["position"]), None), "levels": levels,
                     "crystal": crystal.get(rid, []), "label": "client-sheet (Aetheryte, PlaceName TC); positions client-layout"})
    groups = collections.defaultdict(list)
    for a in aeth:
        if a["aethernetGroup"] and (a["aethernetName"] or a["kind"] == "aetheryte"):
            groups[a["aethernetGroup"]].append(a["aetheryteId"])
    (out / "data/original-client/travel/aetherytes-dt.json").write_text(json.dumps({
        "schema": 1, "kind": "aetherytes-supplement", "status": "DATA ONLY; engineering check, nothing run in the client",
        "supplementTo": "data/original-client/travel/aetherytes.json (same entry shape; Aetheryte rows of the territories of this lane (ExVersion >= 4 in the TC TerritoryType sheet); Dawntrail rows of other territories are listed in notCovered)",
        "counts": {"rows": len(aeth), "teleportListed": sum(a["teleportListed"] for a in aeth), "aethernetShards": sum(1 for a in aeth if a["kind"] == "aethernet-shard"),
                   "withArrival": sum(1 for a in aeth if a["arrival"]), "withoutArrival": sum(1 for a in aeth if not a["arrival"]),
                   "withCrystalMarker": sum(1 for a in aeth if a["crystal"]), "housingExcluded": len(housing), "notCovered": len(notcovered)},
        "teleportListRule": "teleportListed = IsAetheryte and Order != 0 (client UpdateAetheryteList 0xa1b8d0, MEASURED in docs/original-client-travel-packets.md section 4); the attune bit index is the Aetheryte row id",
        "aethernetNote": "AethernetGroup is the sheet column; members of one group with an AethernetName (plus the main aetheryte) are one network. Invisible rows are gate/airship shards. Whether the client lists invisible shards is UNKNOWN (measure live).",
        "aethernetGroups": {str(g): sorted(v) for g, v in sorted(groups.items())},
        "teleportCost": "see data/original-client/travel/aetherytes.json (rule teleport-fee-v1 is project-wide; inputs per territory are the territoryTelepo fields here)",
        "housingExcluded": housing, "notCovered": notcovered, "aetherytes": aeth}, ensure_ascii=False, indent=1), "utf-8")
    print("zone lines", len(zone_lines), "gaps", len(gaps), "aetherytes", len(aeth), "notCovered", len(notcovered), "housing", len(housing))
    for a in aeth:
        print(a["aetheryteId"], a["territory"], a["kind"], a["name"], "arrival" if a["arrival"] else "NO-ARRIVAL", "crystal" if a["crystal"] else "")
    for n in notcovered:
        print("NOTCOVERED", n)


if __name__ == "__main__":
    main()
