"""WP04: proposals (not decisions) for the original NPC/EObj behind the three invented town stations and the aetheryte.

Reads data/territories/npcs/<bg>.json (build_npcs.py output), the cached scene markers and the Aetheryte/PlaceName sheets.
Writes data/territories/npcs/station-proposals.json.  Run after build_npcs.py:  python -I -X utf8 propose_stations.py
"""
from __future__ import annotations
import json, math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "transport"))
import _sheets as S  # noqa: E402
S.SRC = HERE / "schemas_src"
S.EXPANDED = HERE / "schemas_expanded"
OUT = ROOT / "data/territories/npcs"

# invented points of the client (TerritoryTown.gd STATION_NATIVE, world metres) and the spawn
INVENTED = {"quest": [-138.7239, -3.2868, -162.7647], "gear": [-149.0090, -3.2864, -161.8649], "route": [-135.3327, -3.2865, -167.2003]}
SPAWN = [-47.0, 4.0, -136.0]
docs = {bg: json.loads((OUT / f"{bg}.json").read_text("utf-8")) for bg in ("w1t1", "w1t2", "w1f1", "w1f2")}


def find(bg, base_id, classes=("generic", "quest")):
    d = docs[bg]
    out = []
    for n in d["npcs"]:
        if n["baseId"] == base_id and n["layerClass"] in classes:
            out.append(n)
    return out


def card(bg, n, why):
    bi = docs[bg]["bases"][str(n["baseId"])]
    return {"territory": bg, "baseId": n["baseId"], "name": n["name"], "title": n["title"], "instanceId": n["instanceId"],
            "levelRow": n["levelRow"]["row"] if n["levelRow"] else None, "layer": n["layer"], "layerClass": n["layerClass"], "layerSets": n["layerSets"],
            "position": n["position"], "yaw": n["yaw"], "reachableByUnionFlood": n["reachable"].get("reachable"),
            "functions": n["functions"], "appearanceComplete": bi["appearance"]["complete"],
            "distanceToSpawn": round(math.dist(n["position"], SPAWN), 1),
            "distanceToInventedPoint": {k: round(math.dist(n["position"], v), 1) for k, v in INVENTED.items()}, "why": why}


def nearest(bg, point, k=6, radius=40.0):
    res = []
    for n in docs[bg]["npcs"]:
        if n["layerClass"] in ("festival", "test", "opening-only"):
            continue
        d = math.dist(n["position"], point)
        if d <= radius and n["reachable"].get("reachable") and n["role"] in ("service", "quest-or-story"):
            res.append((d, n))
    res.sort(key=lambda x: x[0])
    return [{"distance": round(d, 1), "name": n["name"], "baseId": n["baseId"], "role": n["role"], "functions": n["functions"][:6], "position": n["position"]} for d, n in res[:k]]


mk = json.loads((ROOT / "state/conversion-cache/territories/w1t1/scene/markers.json").read_text("utf-8"))["markers"]
ex = {e["InstanceId"]: e for e in mk["exits"]}
aeth = S.read("Aetheryte", {9, 33, 34}).rows
place = S.read("PlaceName", {r["PlaceName"] for r in aeth.values()} | {r["AethernetName"] for r in aeth.values()}).rows
aeth_markers = [a for a in mk["aetherytes"] if not a["effectiveFestivalId"]]

p = {
    "status": "PROPOSALS ONLY: not applied to src/. Positions are original LGB EventNPC placements (territory 130/131 world metres); 'reachableByUnionFlood' is the "
              "per-marker result of the existing collision gate (union of all PopRange starts), not a rendered or played check.",
    "inventedPoints": INVENTED, "spawn": SPAWN,
    "quest": {
        "meaning": "client station 'quest' = 冒險委託 (quest board) in the Steps of Nald",
        "primary": card("w1t1", find("w1t1", 1001353)[0], "ENpc 莫莫蒂 (流沙屋總管, The Quicksand): quest sheet IssuerStart/TargetEnd of the Ul'dah main-scenario hub (66131 前往烏爾達哈調車庫, 66159 前往地平關, 66087, 66088, 66045, 66196, 65963 ...; 15 of the 17 MSQ quests linked to her have her as issuer or target (29 quest links in total), per the Quest sheet and data/story/msq/chain.json). Opening quests 66130..66106 use the opening-only variant 1003988 on layer EVT_OP_ONLY_ENPC at the same spot (21.08, 7.45, -78.81)."),
        "alternatives": [
            card("w1t1", find("w1t1", 1001310)[0], "ENpc 帕帕斯: CustomTalk RegWikAdvGuild_00059 (adventurers' guild counter); the only NPC tagged adventurers-guild in the 130 base layers (other guild masters are class guilds); reached by the flood."),
            card("w1t1", find("w1t1", 1001794)[0], "ENpc 尤斯塔斯 理符發行人: GuildleveAssignment 行會理符發行處 (levequest issuer).")],
        "openingOnly": [card("w1t1", n, "opening-only variant (layer EVT_OP_ONLY_ENPC, territory 182)") for b in (1003987, 1003988) for n in find("w1t1", b, ("opening-only",))],
        "caveat": "莫莫蒂 and 尤斯塔斯 are flagged unreachable by the union flood (interior/counter floors, see docs/territory-pipeline.md 'Unreachable NPCs'); 帕帕斯 and the aetheryte-side NPCs are reachable. A client must either accept the original counter placement or relax the gate for these interiors."},
    "gear": {
        "meaning": "client station 'gear' = 裝備整備 (equipment menu), the old selection used 扎吉爾斯維爾德 (weapon shop)",
        "primary": card("w1t1", find("w1t1", 1004417)[0], "ENpc 勞力士 (阿修迦納貿易公司): GilShop rows 262164 (17 general items), 262671-262676, 263007/263008 (one Lv1 clothing shop per race family, 12 items each) and 262640 (4 crafter/gatherer accessories); the only reachable GilShop NPC in 130 selling worn equipment (all Lv1)."),
        "alternatives": [
            card("w1t1", find("w1t1", 1001975)[0], "ENpc 扎吉爾斯維爾德 (角鬥士武器百貨店主): GilShop 262215 購買武器, 4 weapons Lv 7-31 (青銅維京劍, 黑鐵短劍, 白鋼寬刃劍, 白鋼彎刃刀)."),
            card("w1t1", find("w1t1", 1001974)[0], "ENpc 里安妮 (服裝店): GilShop 262213/262214/262488, armour Lv 21-35 and wedding clothes."),
            card("w1t2", find("w1t2", 1001970)[0], "ENpc 捷勒斯・加格諾特 (武器商, Steps of Thal 131): GilShop 262715-262724, weapons Lv 1-9 up to 40-49 per class family (starter weapons live here, not in 130)."),
            card("w1t2", find("w1t2", 1001965)[0], "ENpc 格瓦爾特 (防具商, 131): GilShop 262700-262714, armour Lv 1-8 up to 40-49.")],
        "caveat": "Starter (Lv 1-9) weapons and armour are sold in the Steps of Thal (131) by 捷勒斯・加格諾特 and 格瓦爾特, both unreachable in the current flood; in 130 only 勞力士 is reachable. Item levels are Item.LevelEquip from the TC sheet."},
    "route": {
        "meaning": "client station 'route' = 出發 (depart to the fields), the old selection used the airship agent 艾麗艾諾拉",
        "primary": card("w1t1", find("w1t1", 1001978)[0], "ENpc 米米古恩 (陸行鳥廄): ChocoboTaxiStand 烏爾達哈 plus a fare-transport Warp to 141 中薩納蘭 (80 Gil, class Lv 10, data/territories/transports/w1t1.json); reachable and 100 m from the spawn."),
        "alternatives": [card("w1t1", find("w1t1", 1004433)[0], "ENpc 艾麗艾諾拉 (登艇接待員): airship fare Warps to 132/128/419/144/963 (120-300 Gil, MSQ 66043/66064/66082 required) on the isolated airship landing y=83; not a field route.")],
        "walkExits": {"toWesternThanalan140": {"exitRange": 2377075, "position": [round(x, 1) for x in ex[2377075]["position"]], "returnPopRange": 2377077, "nearestReachableNpcs": nearest("w1t1", ex[2377075]["position"])},
                      "toCentralThanalan141": {"exitRange": 2377056, "position": [round(x, 1) for x in ex[2377056]["position"]], "nearestReachableNpcs": nearest("w1t1", ex[2377056]["position"])}},
        "caveat": "The original has no 'route' NPC for the walk to Western Thanalan: it is the ExitRange 2377075 (EObj-free). The porter NPC is the closest in-data analogue for a 'depart' station; MSQ 66159 (前往地平關) sends the player to that gate."},
    "aetheryte": {
        "meaning": "client station 'aetheryte' (server point (-3.8, 0, 3.1) next to the spawn, no crystal)",
        "primary": {"aetheryteRow": 9, "placeNameId": aeth[9]["PlaceName"], "placeName": place[aeth[9]["PlaceName"]]["Name"], "aethernetName": place[aeth[9]["AethernetName"]]["Name"],
                    "aethernetGroup": aeth[9]["AethernetGroup"], "popRange": aeth[9]["Level0"],
                    "marker": [{"instanceId": a["InstanceId"], "layer": a["layer"], "position": [round(x, 2) for x in a["position"]], "baseId": a["nativeData"]["ParentData"]["BaseId"]} for a in aeth_markers if a["nativeData"]["ParentData"]["BaseId"] == 9],
                    "why": "EObj Aetheryte marker with BaseId 9 = Aetheryte row 9 (Territory 130); the crystal the client already uses (LVD_aetheryte_01)."},
        "shards": [{"aetheryteRow": r, "aethernetName": place[aeth[r]["AethernetName"]]["Name"], "popRange": aeth[r]["Level0"], "group": aeth[r]["AethernetGroup"],
                    "marker": [{"instanceId": a["InstanceId"], "layer": a["layer"], "position": [round(x, 2) for x in a["position"]]} for a in aeth_markers if a["nativeData"]["ParentData"]["BaseId"] == r]} for r in (33, 34)]},
    "nearestReachableNpcsToInventedPoints": {k: nearest("w1t1", v, 5, 30.0) for k, v in INVENTED.items()},
}
(OUT / "station-proposals.json").write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
print("written", OUT / "station-proposals.json")
for k in ("quest", "gear", "route"):
    c = p[k]["primary"]
    print(k, c["name"], c["position"], c["reachableByUnionFlood"], c["distanceToSpawn"])
