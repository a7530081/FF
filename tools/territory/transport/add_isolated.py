"""Attach the collision-isolated areas to each transports/<bg>.json and name the transport that arrives there.

Inputs (read-only): state/conversion-cache/territories/<bg>/collision/gate-report.json (levelPoints with reachable flags),
evidence/territories/<bg>/collision.json (gates.exits.startGroups = PopRange/aetheryte start positions per connected group).
Method: unreached Level rows (Type 8 ENpc, 9 BNpc, ...) and start groups other than the main group are clustered
(XZ 40 m, Y 25 m) and each cluster is matched to the nearest arrival point (warp PopRange, aetheryte PopRange,
ExitRange) in the same bg. The match is geometric (inferred); the arrival rows are sheet facts.
"""
import json, math, sys, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _sheets as S

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "data/territories/transports"
level = S.read("Level").rows; npcn = S.read("ENpcResident").rows; eon = S.read("EObjName").rows; bnn = None
BG = ["w1t1", "w1t2", "w1f1", "w1f2", "f1r1", "f1t1", "f1t2", "f1f1", "s1t1", "s1t2", "s1f1"]

def pts_of(d):
    pts = []
    for a in d["arrivals"]:
        dp = a["destPopRange"]; p = dp["lgbPopRange"]
        if dp["resolvedPosition"]: pts.append({"ref": f"Warp {a['warpRow']}", "kind": "warp-arrival", "subtype": a["subtype"], "text": a["question"] or a["name"],
                          "sources": a["sources"], "position": dp["resolvedPosition"], "positionSource": dp["positionSource"], "layer": p["layer"] if p else None, "layerSets": p["layerSets"] if p else None, "festivalId": p["festivalId"] if p else None})
    for a in d["aetherytes"]:
        for p in a["popRanges"]:
            if p["resolvedPosition"]:
                q = p["lgbPopRange"] or {}
                pts.append({"ref": f"Aetheryte {a['aetheryteRow']}", "kind": a["kind"], "text": a["displayName"], "invisible": a["invisible"],
                            "position": p["resolvedPosition"], "positionSource": p["positionSource"], "layer": q.get("layer"), "layerSets": q.get("layerSets"), "festivalId": q.get("festivalId")})
    for e in d["exitRanges"]:
        pts.append({"ref": f"ExitRange {e['instanceId']}", "kind": "exit-range", "text": (e["destination"] or {}).get("placeName"), "position": e["position"], "layer": e["layer"], "layerSets": e["layerSets"], "festivalId": e["festivalId"]})
    return pts

def cluster(items, key):
    cl = []
    for it in items:
        for c in cl:
            q = c["members"][0]["position"]
            if math.hypot(q[0] - it["position"][0], q[2] - it["position"][2]) < 40 and abs(q[1] - it["position"][1]) < 25:
                c["members"].append(it); break
        else: cl.append({"members": [it]})
    return cl

for bg in BG:
    f = OUT / f"{bg}.json"; d = json.loads(f.read_text("utf-8"))
    pts = pts_of(d)
    gr = ROOT / f"state/conversion-cache/territories/{bg}/collision/gate-report.json"
    ev = json.loads((ROOT / f"evidence/territories/{bg}/collision.json").read_text("utf-8"))
    unreached = []
    if gr.exists():
        g = json.loads(gr.read_text("utf-8"))
        v = g["variants"][0]
        for lp in v.get("levelPoints", []):
            if lp.get("reachable") is False and lp["row"] in level:
                r = level[lp["row"]]
                nm = npcn.get(r["Object"], {}).get("Singular") if r["Type"] == 8 else (eon.get(r["Object"], {}).get("Singular") if r["Type"] == 45 else None)
                unreached.append({"levelRow": lp["row"], "type": r["Type"], "object": r["Object"], "displayName": nm, "position": [round(r[a], 2) for a in "XYZ"],
                                  "hasFloor": lp.get("standableFloorWithin0_1"), "floorModel": (lp.get("floorSource") or "").split("|")[-1].split("/")[-1]})
        d["isolatedAreas"] = {"variant": v.get("name"), "note": "Level rows the collision flood did not reach, clustered; nearest arrival is geometric (inferred)"}
    else:
        d["isolatedAreas"] = {"note": "no gate-report"}
    groups = ev["gates"]["exits"].get("startGroups", [])
    allstarts = [(m["position"], gi) for gi, grp in enumerate(groups) for m in grp["members"]]
    def walk_group(position):
        for sp, gi in allstarts:
            if math.dist(sp, position) < 0.6: return gi
        return None
    for p_ in pts: p_["walkGroup"] = walk_group(p_["position"])
    d["startGroups"] = [{"group": gi, "starts": grp["starts"], "reachableNodes": grp["members"][0]["reachableNodes"], "exitsReached": grp["members"][0]["exits"],
                         "positions": [m["position"] for m in grp["members"]][:12]} for gi, grp in enumerate(groups)]
    for a_ in d["arrivals"]:
        rp = a_["destPopRange"]["resolvedPosition"]; a_["walkGroup"] = walk_group(rp) if rp else None
    for a_ in d["aetherytes"]:
        for q_ in a_["popRanges"]:
            if q_["resolvedPosition"]: q_["walkGroup"] = walk_group(q_["resolvedPosition"])
    starts = []
    for gi, grp in enumerate(groups):
        if gi == 0: continue
        for m in grp["members"]:
            starts.append({"position": m["position"], "group": gi, "reachableNodes": m["reachableNodes"], "exits": m["exits"]})
    clusters = []
    for c in cluster(unreached, "position"):
        ms = c["members"]; cx = [sum(m["position"][i] for m in ms) / len(ms) for i in range(3)]
        best = sorted(pts, key=lambda p: math.dist(p["position"], cx))[:2]
        nd = best[0]["distance"] if False else round(math.dist(best[0]["position"], cx), 1) if best else None
        cls = ("no-arrival-within-25m" if nd is None or nd > 25 else "arrival-in-main-group" if best[0]["walkGroup"] == 0 else
               "arrival-in-isolated-group" if best[0]["walkGroup"] else "arrival-group-unknown")
        clusters.append({"classification": cls, "centre": [round(x, 1) for x in cx], "count": len(ms), "floorModels": dict(collections.Counter(m["floorModel"] for m in ms)),
                         "npcs": sorted({m["displayName"] or str(m["object"]) for m in ms})[:12],
                         "nearestArrivals": [{**{k: v for k, v in b.items() if k != 'sources'}, "distance": round(math.dist(b["position"], cx), 1), "sources": b.get("sources")} for b in best]})
    sclusters = []
    for c in cluster([{"position": s["position"], **s} for s in starts], "position"):
        ms = c["members"]; cx = ms[0]["position"]
        best = sorted(pts, key=lambda p: math.dist(p["position"], cx))[:2]
        sclusters.append({"startPositions": [m["position"] for m in ms], "group": ms[0]["group"], "reachableNodes": ms[0]["reachableNodes"],
                          "nearestArrivals": [{k: v for k, v in b.items() if k != "sources"} | {"distance": round(math.dist(b["position"], cx), 1), "sources": b.get("sources")} for b in best]})
    d["isolatedAreas"]["unreachedLevelClusters"] = clusters
    d["isolatedAreas"]["isolatedStartGroups"] = sclusters
    d["isolatedAreas"]["unreachedLevelRows"] = len(unreached)
    f.write_text(json.dumps(d, ensure_ascii=False, indent=1), "utf-8")
    print(bg, len(unreached), len(clusters), len(sclusters))
