"""Sheet-only transport inventory for base-game territories that are not built (ids 128-212, 250, 339-341).

Sources: Warp (destination TerritoryType; source ENpc/EObj with Level rows of that territory), Aetheryte rows by Territory,
ChocoboTaxiStand ENpcs by Level row territory. No LGB data (these territories have no scene cache).
Writes data/territories/transports/unbuilt.json.
"""
import json, sys, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _sheets as S
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "data/territories/transports"
built = set()
for f in OUT.glob("*.json"):
    if f.name not in ("index.json", "unbuilt.json"):
        built |= set(json.loads(f.read_text("utf-8"))["siblingTerritories"])
warp = S.read("Warp").rows; aeth = S.read("Aetheryte").rows; level = S.read("Level").rows
tt = S.read("TerritoryType").rows; pn = S.read("PlaceName").rows; npcb = S.read("ENpcBase").rows; npcn = S.read("ENpcResident").rows
eobj = S.read("EObj").rows; eon = S.read("EObjName").rows; stand = S.read("ChocoboTaxiStand").rows; wc = S.read("WarpCondition").rows
scope = {t for t in tt if (128 <= t <= 212 or t in (250, 339, 340, 341)) and t not in built and tt[t]["Column1"]}
def tn(t): r = tt.get(t); return pn.get(r["Column9"], {}).get("Name") if r else None
npc_h = collections.defaultdict(list)
for k, r in npcb.items():
    for i in range(32):
        if r[f"ENpcData{i}"]: npc_h[k].append(r[f"ENpcData{i}"])
eo_h = {k: r["Column0"] for k, r in eobj.items() if r["Column0"]}
res = {}
for t in sorted(scope):
    r = tt[t]
    e = {"territory": t, "name": r["Column0"], "bg": r["Column1"], "placeName": tn(t), "built": False, "aetherytes": [], "warpSources": [], "warpArrivalsFrom": [], "chocoboStands": []}
    for k, a in aeth.items():
        if a["Territory"] == t and (a["IsAetheryte"] or a["AethernetName"]):
            e["aetherytes"].append({"aetheryteRow": k, "kind": "aetheryte" if a["IsAetheryte"] else "aethernet-shard", "name": pn.get(a["PlaceName"] if a["IsAetheryte"] else a["AethernetName"], {}).get("Name"),
                                    "aethernetGroup": a["AethernetGroup"], "invisible": a["Invisible"], "requiredQuestId": a["RequiredQuest"] or None, "popRangeIds": [a[f"Level{i}"] for i in range(4) if a[f"Level{i}"]]})
    seen = set()
    for k, lr in level.items():
        if lr["Territory"] != t: continue
        if lr["Type"] == 8 and lr["Object"] in npc_h:
            for h in npc_h[lr["Object"]]:
                if h in warp and (lr["Object"], h) not in seen:
                    seen.add((lr["Object"], h)); w = warp[h]
                    e["warpSources"].append({"type": "ENpc", "baseId": lr["Object"], "displayName": npcn.get(lr["Object"], {}).get("Singular"), "levelRow": k, "position": [round(lr[a], 1) for a in "XYZ"],
                                             "warpRow": h, "question": w["Question"] or None, "name": w["Name"] or None, "destTerritory": w["TerritoryType"], "destName": tn(w["TerritoryType"]),
                                             "gil": wc.get(w["WarpCondition"], {}).get("Gil"), "requiredQuests": [wc[w["WarpCondition"]][f"RequiredQuest{i}"] for i in range(1, 5) if wc.get(w["WarpCondition"], {}).get(f"RequiredQuest{i}")]})
                if h in stand and (lr["Object"], h) not in seen:
                    seen.add((lr["Object"], h))
                    e["chocoboStands"].append({"baseId": lr["Object"], "displayName": npcn.get(lr["Object"], {}).get("Singular"), "stand": h, "standName": stand[h]["PlaceName"], "levelRow": k, "position": [round(lr[a], 1) for a in "XYZ"]})
        elif lr["Type"] == 45 and lr["Object"] in eo_h and eo_h[lr["Object"]] in warp and (lr["Object"], eo_h[lr["Object"]]) not in seen:
            h = eo_h[lr["Object"]]; seen.add((lr["Object"], h)); w = warp[h]
            e["warpSources"].append({"type": "EObj", "baseId": lr["Object"], "displayName": eon.get(lr["Object"], {}).get("Singular"), "levelRow": k, "position": [round(lr[a], 1) for a in "XYZ"],
                                     "warpRow": h, "question": w["Question"] or None, "name": w["Name"] or None, "destTerritory": w["TerritoryType"], "destName": tn(w["TerritoryType"]),
                                     "gil": wc.get(w["WarpCondition"], {}).get("Gil"), "requiredQuests": [wc[w["WarpCondition"]][f"RequiredQuest{i}"] for i in range(1, 5) if wc.get(w["WarpCondition"], {}).get(f"RequiredQuest{i}")]})
    e["warpArrivalsFrom"] = [{"warpRow": h, "popRangeId": w["PopRange"], "question": w["Question"] or None, "name": w["Name"] or None} for h, w in warp.items() if w["TerritoryType"] == t]
    res[t] = e
(OUT / "unbuilt.json").write_text(json.dumps({"note": "Sheet-only. Source placement comes from Level rows of the territory (Type 8 ENpc, 45 EObj); LGB placements are not available for unbuilt territories, so sources placed only in LGB are missing.", "territories": res}, ensure_ascii=False, indent=1), "utf-8")
for t, e in res.items():
    print(t, e["name"], e["placeName"], "aeth", len(e["aetherytes"]), "warpSrc", len(e["warpSources"]), "arrivals", len(e["warpArrivalsFrom"]), "choc", len(e["chocoboStands"]))
