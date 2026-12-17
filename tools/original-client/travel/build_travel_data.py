"""Travel lane data generator (offline, read-only sources). Writes work/lane-travel/changed/data/original-client/travel/*.json.

Sources (all read-only):
  TC sheets  D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd  (via tools/_sheets.py -> tools/job_audit/local_excel.py)
  scene markers  state/conversion-cache/territories/<bg>/scene/markers.json  (PopRange / ExitRange / Aetheryte LGB markers; the same
                 files Territories.cs reads, so they are the existing indexed source, no new extraction)
  data/territories/travel-index.json (Warp rows with holders; telepo coordinates), data/territories/transports/*.json (chocobo porters)
  data/original-client/quests/unlocks.json (mount-unlock quests)
Labels: client-sheet = read from the TC sheet; client-layout = LGB marker of the installed client; schema-name = column name from
EXDSchema (REFERENCE, not measured from the exe); implementation_choice = no source.
"""
import glob
import json
import math
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import _sheets as S  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
OUT = os.path.join(ROOT, "work/lane-travel/changed/data/original-client/travel")
os.makedirs(OUT, exist_ok=True)


def dump(name, obj):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    print("wrote", name, os.path.getsize(os.path.join(OUT, name)))


def facing(matrix):
    # Territories.cs: Facing is atan2 of the matrix local +Z axis (x over z) = elements 8 and 10 of the row-major 4x4
    return round(math.atan2(matrix[8], matrix[10]), 4)


# ---------------------------------------------------------------- sheets
TT = S.read("TerritoryType", named=False).rows           # unnamed; column map from work/travel-re/m_cols.txt (MEASURED offsets, schema names)
PN = S.read("PlaceName").rows
AE = S.read("Aetheryte").rows
MT = S.read("Mount").rows
IA = S.read("ItemAction").rows
ITEM = S.read("Item")
TELEPO = S.read("TerritoryTypeTelepo").rows
INTENDED = S.read("TerritoryIntendedUse").rows
MFC = S.read("MountFlyingCondition").rows
AC = S.read("AetherCurrent").rows
ACS = S.read("AetherCurrentCompFlgSet").rows
CT = S.read("ChocoboTaxi").rows
CTS = S.read("ChocoboTaxiStand").rows
WARP = S.read("Warp").rows


def pn(i):
    return PN.get(i, {}).get("Name", "") if i else ""


TT_COLS = {"name": "Column0", "bg": "Column1", "aetheryte": "Column5", "fixedTime": "Column6", "placeNameRegion": "Column7", "placeName": "Column9",
           "map": "Column10", "cfc": "Column11", "bgm": "Column12", "questBattle": "Column13", "weatherRate": "Column20",
           "intendedUse": "Column19", "exVersion": "Column22", "aetherCurrentCompFlgSet": "Column25", "mountSpeed": "Column26",
           "stealth": "Column32", "mount": "Column33", "pcSearch": "Column31"}
ARR = {k for k, v in TT.items() if v.get("Column22", 0) == 0 and v.get("Column9", 0)}

# ---------------------------------------------------------------- markers (client-layout)
MARK = {}            # bg short -> dict
POP = {}             # InstanceId -> {bg, position, facing}
for f in sorted(glob.glob(ROOT + "/state/conversion-cache/territories/*/scene/markers.json")):
    d = json.load(open(f, encoding="utf-8"))
    short = f.replace("\\", "/").split("/")[-3]
    MARK[short] = d
    for p in d["markers"].get("popRanges", []):
        POP[p["InstanceId"]] = {"bg": short, "position": [round(x, 3) for x in p["position"]], "facing": facing(p["matrix"]), "layer": p.get("layer")}
ARR_BG = {k: v for k, v in MARK.items() if v["bg"].startswith("bg/ffxiv/")}


def primary_territory(short, d):
    ids = [t for t in d["territoryTypes"] if TT.get(t, {}).get("Column0") == short and t in ARR]
    return min(ids) if ids else (min(d["territoryTypes"]) if d["territoryTypes"] else None)


# ---------------------------------------------------------------- zone lines
zone_lines, zl_gaps = [], []
for short, d in sorted(ARR_BG.items()):
    owner = primary_territory(short, d)
    for e in d["markers"].get("exits", []):
        n = e["nativeData"]; dest = e.get("destination") or {}
        pop = dest.get("popRange") or {}
        dpos = pop.get("position")
        dface = facing(pop["matrix"]) if pop.get("matrix") else None
        if dpos is None and n.get("DestInstanceId") in POP:
            dpos = POP[n["DestInstanceId"]]["position"]; dface = POP[n["DestInstanceId"]]["facing"]
        rec = {
            "bg": short, "territory": owner, "territoryCandidates": d["territoryTypes"],
            "territoryName": pn(TT.get(owner, {}).get("Column9")),
            "exitInstanceId": e["InstanceId"], "layer": e.get("layer"), "layerSets": e.get("layerSets"),
            "position": [round(x, 3) for x in e["position"]], "scale": [round(x, 3) for x in e["transform"]["scale"]],
            "rotation": [round(x, 4) for x in e["transform"]["rotation"]], "shape": (e.get("trigger") or {}).get("shape"),
            "exitType": n.get("ExitType"), "destTerritory": n.get("TerritoryType"),
            "destTerritoryName": pn(TT.get(n.get("TerritoryType"), {}).get("Column9")) or dest.get("placeName"),
            "destInstanceId": n.get("DestInstanceId"), "returnInstanceId": n.get("ReturnInstanceId"), "runningDirection": n.get("PlayerRunningDirection"),
            "destPosition": dpos, "destFacing": dface, "paired": bool(dest.get("paired")) or dpos is not None,
            "label": "client-layout (LGB ExitRange + paired PopRange)",
        }
        if dpos is None:
            rec["gap"] = "destination PopRange %s is not in any indexed pack marker file (destination territory %s not served)" % (n.get("DestInstanceId"), n.get("TerritoryType"))
            zl_gaps.append({"exitInstanceId": e["InstanceId"], "bg": short, "destTerritory": n.get("TerritoryType"), "reason": rec["gap"]})
        zone_lines.append(rec)
covered = {r["territory"] for r in zone_lines}
arr_walk = sorted(t for t in ARR if t < 400 or 1000 < t < 1400)
missing_zl = sorted(t for t in arr_walk if TT[t].get("Column19") in (0, 1, 2) and t not in covered and not any(t in d["territoryTypes"] for d in ARR_BG.values()))
dump("zone-lines.json", {
    "schema": 1, "kind": "zone-lines", "status": "DATA ONLY; engineering check, nothing run in the client",
    "note": "Client message 527 carries the exit-range layout instance id (MEASURED layout); equality with exitInstanceId is INFERRED (docs/original-client-travel-packets.md 5.4, open unknown 2). "
            "territory = the lowest ARR TerritoryType whose Name equals the bg code; siblings share the bg (see territoryCandidates).",
    "counts": {"zoneLines": len(zone_lines), "withDestination": sum(1 for r in zone_lines if r["destPosition"]), "backgrounds": len(ARR_BG)},
    "gaps": zl_gaps,
    "arrTerritoriesWithoutPack": [{"territory": t, "name": pn(TT[t].get("Column9")), "bgCode": TT[t].get("Column0")} for t in missing_zl],
    "zoneLines": zone_lines})

# ---------------------------------------------------------------- aetherytes
tele_ix = json.load(open(ROOT + "/data/territories/travel-index.json", encoding="utf-8"))
telepo_old = tele_ix["telepo"]
crystal = defaultdict(list)
for short, d in MARK.items():
    for a in d["markers"].get("aetherytes", []):
        crystal[a["nativeData"]["ParentData"]["BaseId"]].append({"bg": short, "instanceId": a["InstanceId"], "position": [round(x, 3) for x in a["position"]]})


def telepo(t):
    r = TELEPO.get(t)
    return {"x": r["X"], "y": r["Y"], "expansion": r["Expansion"], "relay": r["Relay"]} if r else None


aeth, housing = [], []
for rid, r in sorted(AE.items()):
    t = r["Territory"]
    if not t or t not in ARR:
        continue
    name = pn(r["PlaceName"]); an = pn(r["AethernetName"])
    if name in ("公會房屋", "個人房屋"):
        housing.append({"aetheryteId": rid, "name": name, "territory": t}); continue
    levels = []
    for k in range(4):
        lid = r["Level%d" % k]
        if not lid:
            continue
        p = POP.get(lid)
        levels.append({"slot": k, "levelId": lid, "position": p["position"] if p else None, "facing": p["facing"] if p else None,
                       "bg": p["bg"] if p else None, "source": "client-layout (PopRange marker with this InstanceId)" if p else None,
                       "gap": None if p else "PopRange %d is in no indexed pack (territory %d has no marker file) and the Level sheet has no such row" % (lid, t)})
    kind = "aetheryte" if r["IsAetheryte"] else "aethernet-shard"
    aeth.append({
        "aetheryteId": rid, "kind": kind, "name": name or an, "placeName": name, "aethernetName": an,
        "territory": t, "territoryName": pn(TT[t].get("Column9")), "map": r["Map"], "aethernetGroup": r["AethernetGroup"], "order": r["Order"],
        "invisible": bool(r["Invisible"]), "requiredQuest": r["RequiredQuest"] or None,
        "teleportListed": bool(r["IsAetheryte"]) and r["Order"] != 0,
        "aetherstream": [r["AetherstreamX"], r["AetherstreamY"]], "territoryTelepo": telepo(t),
        "arrival": next((l for l in levels if l["position"]), None), "levels": levels,
        "crystal": crystal.get(rid, []), "label": "client-sheet (Aetheryte, PlaceName TC); positions client-layout"})
groups = defaultdict(list)
for a in aeth:
    if a["aethernetGroup"] and (a["aethernetName"] or a["kind"] == "aetheryte"):
        groups[a["aethernetGroup"]].append(a["aetheryteId"])
fee_inputs = {str(t): telepo(t) for t in sorted({a["territory"] for a in aeth}) if telepo(t)}
dump("aetherytes.json", {
    "schema": 1, "kind": "aetherytes", "status": "DATA ONLY; engineering check, nothing run in the client",
    "counts": {"rows": len(aeth), "teleportListed": sum(a["teleportListed"] for a in aeth), "aethernetShards": sum(1 for a in aeth if a["kind"] == "aethernet-shard"),
               "withArrival": sum(1 for a in aeth if a["arrival"]), "withoutArrival": sum(1 for a in aeth if not a["arrival"]), "housingExcluded": len(housing)},
    "teleportListRule": "teleportListed = IsAetheryte and Order != 0 (client UpdateAetheryteList 0xa1b8d0, MEASURED in docs/original-client-travel-packets.md section 4); the attune bit index is the Aetheryte row id",
    "aethernetNote": "AethernetGroup is the sheet column; members of one group with an AethernetName (plus the main aetheryte) are one network. Invisible rows are gate/airship shards. Whether the client lists invisible shards is UNKNOWN (measure live).",
    "aethernetGroups": {str(g): sorted(v) for g, v in sorted(groups.items())},
    "teleportCost": {
        "status": "GAP: the client formula (GetTeleportCost 0xa1d390) is not traced and no sheet column holds a fee. The project rule teleport-fee-v1 (TerritoryTravel.cs) is the only implemented one.",
        "implementation_choice": "teleport-fee-v1: clamp(100 + round(0.25 * distance(TerritoryTypeTelepo X/Y of both territories)), 100, 999) gil, 0 when either telepo is unknown",
        "inputsPerTerritory": fee_inputs, "inputsPerAetheryte": "aetherstream [X, Y] in each row (Aetheryte.AetherstreamX/Y)"},
    "housingExcluded": housing,
    "aetherytes": aeth})

# ---------------------------------------------------------------- warps and chocobo taxi
warp_rows = []
holders = defaultdict(list)
for w in tele_ix["warps"]:
    holders[w["warpRow"]].append({"sourceKind": w["sourceKind"], "sourceId": w["sourceId"], "sourceName": w["sourceName"], "territory": w["territoryId"],
                                  "placements": w["placements"], "subtype": w["subtype"], "gil": w["gil"], "requiredQuests": w["requiredQuests"],
                                  "classLevel": w["classLevel"], "completeParam": w["completeParam"], "destPopRangeId": w["destPopRangeId"],
                                  "destPosition": w["destPosition"], "destYaw": w["destYaw"]})
for rid, r in sorted(WARP.items()):
    dest = r["TerritoryType"]
    warp_rows.append({"warpRow": rid, "name": r["Name"] or None, "question": r["Question"] or None, "popRange": r["PopRange"], "destTerritory": dest,
                      "destTerritoryName": pn(TT.get(dest, {}).get("Column9")), "arr": dest in ARR, "warpCondition": r["WarpCondition"], "warpLogic": r["WarpLogic"],
                      "holders": holders.get(rid, []), "label": "client-sheet (Warp) + data/territories/travel-index.json holders"})
taxi = []
for sid, s in sorted(CTS.items()):
    tg = [s["TargetLocations%d" % i] for i in range(8) if s["TargetLocations%d" % i]]
    taxi.append({"standRow": sid, "name": pn(s["PlaceName"]),
                 "targets": [{"taxiRow": t, "destinationStand": CT[t]["Location"], "destinationName": pn(CTS.get(CT[t]["Location"], {}).get("PlaceName")), "fare": CT[t]["Fare"], "minutes": CT[t]["TimeRequired"]} for t in tg if t in CT]})
porters = []
for f in sorted(glob.glob(ROOT + "/data/territories/transports/*.json")):
    d = json.load(open(f, encoding="utf-8"))
    for c in d.get("chocoboTaxi", []) if isinstance(d, dict) else []:
        porters.append({"territory": d.get("territory"), "bg": d.get("bg"), "stand": c.get("stand"), "enpcBaseId": c["source"]["baseId"], "name": c["source"]["displayName"],
                        "positions": [i["position"] for i in c["source"]["instances"]]})
dump("warps.json", {"schema": 1, "kind": "warps", "status": "DATA ONLY; engineering check",
                    "counts": {"warpRows": len(warp_rows), "arrDestination": sum(1 for w in warp_rows if w["arr"]), "withHolder": sum(1 for w in warp_rows if w["holders"]),
                               "chocoboStands": len(taxi), "chocoboPortersPlaced": len(porters)},
                    "gap": "Warp rows with no holder are quest-script or festival entries not resolved by tools/server/build_travel_index.py; they are listed with holders: [].",
                    "warps": warp_rows, "chocoboTaxi": taxi, "chocoboPorters": porters})

# ---------------------------------------------------------------- mounts
unl = json.load(open(ROOT + "/data/original-client/quests/unlocks.json", encoding="utf-8"))
mount_quests = [{"questId": q["questId"], "name": q["name"], "level": q["level"], "role": q["role"], "note": q["note"]} for q in unl["sets"]["mounts"]]
item_by_action = defaultdict(list)
for iid, it in ITEM.rows.items():
    if it["ItemAction"]:
        item_by_action[it["ItemAction"]].append(iid)
mount_item = defaultdict(list)
for aid, a in IA.items():
    if a["Type"] == 1322 and a["Data0"] in MT:
        for iid in item_by_action.get(aid, []):
            mount_item[a["Data0"]].append({"item": iid, "name": ITEM.rows[iid]["Name"] or ITEM.rows[iid]["Singular"], "itemActionRow": aid,
                                           "label": "client-sheet (Item.ItemAction -> ItemAction Type 1322 Data0 = Mount row; the type number is REFERENCE)"})
mounts = []
for rid, m in sorted(MT.items()):
    eligible = m["Order"] != -1 and m["ModelChara"] != 0
    fly = MFC.get(m["FlyingCondition"], {}).get("Quest")
    mounts.append({
        "mountId": rid, "name": m["Singular"] or None, "order": m["Order"], "eligible": eligible, "modelChara": m["ModelChara"], "icon": m["Icon"],
        "moveControl": m["MoveControl"], "mountAction": m["MountAction"], "rideBgm": m["RideBGM"],
        "seats": 1 + m["ExtraSeats"], "extraSeats": m["ExtraSeats"],
        "canFly": m["FlyingCondition"] != 0, "isAirborne": bool(m["IsAirborne"]), "flyingCondition": m["FlyingCondition"], "flyingConditionQuest": fly,
        "isImmobile": bool(m["IsImmobile"]), "isEmote": bool(m["IsEmote"]),
        "speedFields": {"baseMotionSpeedRun": m["BaseMotionSpeed_Run"], "baseMotionSpeedWalk": m["BaseMotionSpeed_Walk"], "baseMotionSpeedSwim": m["BaseMotionSpeed_Swim"],
                        "exitMoveDist": m["ExitMoveDist"], "exitMoveSpeed": m["ExitMoveSpeed"], "unit": "UNKNOWN (raw u8; compare live)"},
        "swimDive": {"baseMotionSpeedSwim": m["BaseMotionSpeed_Swim"], "ownerGroundFlySwimEnable": bool(m["OwnerGroundFlySwimEnable"]), "flightSwimTiltParam": m["FlightSwimTiltParam"],
                     "note": "no Mount column says 'can dive'; swim speed and tilt fields only. Diving permission is a zone/collision matter (see territories.json)"},
        "unlockItems": mount_item.get(rid, []),
        "label": "client-sheet (Mount). Column MEANINGS are EXDSchema names (REFERENCE); ModelChara/MountAction/Order/seat offsets match the measured TC EXH offsets (travel-re/m_cols.txt)"})
chocobo_quests = [q for q in mount_quests if "陸行鳥" in q["name"] or q["questId"] in (66572, 70057)]
dump("mounts.json", {
    "schema": 1, "kind": "mounts", "status": "DATA ONLY; engineering check",
    "counts": {"rows": len(mounts), "eligible": sum(m["eligible"] for m in mounts), "multiSeat": sum(1 for m in mounts if m["eligible"] and m["seats"] > 1),
               "canFly": sum(1 for m in mounts if m["eligible"] and m["canFly"]), "withUnlockItem": sum(1 for m in mounts if m["unlockItems"])},
    "eligibleRule": "Order != -1 and ModelChara != 0 (client IsMountUnlocked 0x9e3060, MEASURED); the PlayerSetup bit index is Order",
    "multiSeatMounts": [{"mountId": m["mountId"], "name": m["name"], "seats": m["seats"], "canFly": m["canFly"]} for m in mounts if m["eligible"] and m["seats"] > 1],
    "unlockQuests": {"quests": mount_quests,
                     "link": "Quest grants QuestRewardOther 17 (client-sheet; the row text is placeholder). The quest -> Mount row join is by quest name only (專屬陸行鳥 = Mount 1) and is NOT a verified join: recorded for the owner to confirm live.",
                     "candidateJoin": {"66236": 1, "66237": 1, "66238": 1}},
    "mounts": mounts})

# ---------------------------------------------------------------- territories (mount / flight / dive / pillion flags)
terr = []
for t in sorted(ARR):
    r = TT[t]
    iu = INTENDED.get(r.get("Column19", 0), {})
    cs = r.get("Column25", 0)  # TerritoryType Column25 = AetherCurrentCompFlgSet row (verified: ACS[Column25].Territory == territory for all 30 HW+ zones; all 17 ARR zones share set 19, whose Territory field names 156 and which lists 1 current)
    terr.append({
        "territory": t, "name": pn(r.get("Column9")), "bgCode": r.get("Column0"), "map": r.get("Column10"), "intendedUse": r.get("Column19", 0),
        "mountAllowed": bool(r.get("Column33", False)), "mountColumn": "TerritoryType +0x3b bit4 (name Mount is EXDSchema REFERENCE; pattern fits: set in fields 134-156, clear in city-states 128-133)",
        "mountSpeed": r.get("Column26", 0), "stealth": bool(r.get("Column32", False)), "enableRidePillion": bool(iu.get("EnableRidePillion")),
        "enableCompanion": bool(iu.get("EnableCompanion")), "enableReturn": bool(iu.get("EnableReturn")), "aetherCurrentCompFlgSet": cs,
        "flyingAllowed": None, "flyingNote": "no ARR TerritoryType column says 'flyable'; ARR zones all share AetherCurrentCompFlgSet row 19 (1 current); what the client checks to allow flight is UNKNOWN. See flight.json (mount flying conditions) - what the client checks is UNKNOWN",
        "divingAllowed": None, "divingNote": "GAP: no sheet column found; diving needs water volume with collision flag 0x800000/0x1000000 (docs/territory-pipeline.md) - not scanned here",
        "label": "client-sheet (TerritoryType unnamed columns, TerritoryIntendedUse)"})
dump("territories.json", {"schema": 1, "kind": "territory-travel-flags", "status": "DATA ONLY", "counts": {"territories": len(terr), "mountAllowed": sum(t["mountAllowed"] for t in terr)},
                          "territories": terr})

# ---------------------------------------------------------------- flight / aether currents (all expansions, data only)
cur_by_set = []
for sid, s in sorted(ACS.items()):
    cur = [{"aetherCurrentRow": s["AetherCurrents%d" % i], "quest": AC.get(s["AetherCurrents%d" % i], {}).get("Quest")} for i in range(15) if s["AetherCurrents%d" % i]]
    if s["Territory"]:
        cur_by_set.append({"compFlgSetRow": sid, "territory": s["Territory"], "territoryName": pn(TT.get(s["Territory"], {}).get("Column9")),
                           "exVersion": TT.get(s["Territory"], {}).get("Column22"), "currents": cur,
                           "positions": "GAP: AetherCurrent has only a Quest column in this TC sheet; positions are in quest/EObj layers (not resolved here)"})
dump("flight.json", {
    "schema": 1, "kind": "flight-unlock", "status": "DATA ONLY",
    "mountFlyingConditions": {str(k): v["Quest"] for k, v in sorted(MFC.items())},
    "mountFlyingConditionNote": "Mount.FlyingCondition indexes MountFlyingCondition; Quest is the quest the sheet names (65536 = sentinel, likely none). Whether the client checks quest completion or the InitZone/PlayerSetup flag is UNKNOWN.",
    "arrFlight": {"aetherCurrentZones": 17, "sharedCompFlgSet": 19, "rule": "all 17 ARR field zones share AetherCurrentCompFlgSet row 19 (1 current, client-sheet); whether the PlayerSetup aether-current bitmask index 19 matters for ARR flight is UNKNOWN (U-F1); unlock is the Mount.FlyingCondition quest (inferred) and docs/main-scenario.md 67133 UNLOCK_AETHER_CURRENTS (inferred)"},
    "compFlgSets": cur_by_set,
    "counts": {"compFlgSets": len(cur_by_set), "currents": sum(len(c["currents"]) for c in cur_by_set)}})
print("ARR territories", len(ARR), "zone lines", len(zone_lines), "aetheryte rows", len(aeth), "warps", len(warp_rows), "mounts", len(mounts))
