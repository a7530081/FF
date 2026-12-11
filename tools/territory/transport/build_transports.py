"""Collect non-walking transports for the built territories from TC sheets + cached scene markers.

Read-only: sheets from named_tables/exd (local_excel + EXDSchema), markers from
state/conversion-cache/territories/<bg>/scene/markers.json. Writes data/territories/transports/<bg>.json and index.json.
Run: python -I -X utf8 build_transports.py
"""
import json, math, sys, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _sheets as S

ROOT = Path(__file__).resolve().parents[3]
CACHE = ROOT / "state/conversion-cache/territories"
OUT = ROOT / "data/territories/transports"
BUILT = {"w1t1": 130, "w1t2": 131, "w1f1": 140, "w1f2": 141, "f1r1": 1039, "f1t1": 132, "f1t2": 133,
         "f1f1": 148, "s1t1": 128, "s1t2": 129, "s1f1": 134}
OUT.mkdir(parents=True, exist_ok=True)

def clean(r): return {k: v for k, v in r.items() if not k.endswith("RawHex")}

warp = S.read("Warp").rows; wcond = S.read("WarpCondition").rows; wlogic = S.read("WarpLogic").rows
aeth = S.read("Aetheryte").rows; level = S.read("Level").rows
tt = S.read("TerritoryType").rows; place = S.read("PlaceName").rows
npcb = S.read("ENpcBase").rows; npcn = S.read("ENpcResident").rows
eobj = S.read("EObj").rows; eobjn = S.read("EObjName").rows
taxi_stand = S.read("ChocoboTaxiStand").rows; taxi = S.read("ChocoboTaxi").rows
ctalk = S.read("CustomTalk").rows; dtalk = S.read("DefaultTalk").rows
telepo = S.read("TerritoryTypeTelepo").rows
quest = S.read("Quest", {q for c in S.read("WarpCondition").rows.values() for q in
                         (c["RequiredQuest1"], c["RequiredQuest2"], c["RequiredQuest3"], c["RequiredQuest4"]) if q} |
               {a["RequiredQuest"] for a in aeth.values() if a["RequiredQuest"]}).rows

def qname(i): return quest[i]["Column0"] if i in quest else None
def pname(i): return place[i]["Name"] if i in place else None
def tname(t):
    r = tt.get(t); 
    return None if r is None else {"name": r["Column0"], "bg": r["Column1"], "placeName": pname(r["Column9"]), "placeNameId": r["Column9"]}
def enpc_name(b): return npcn[b]["Singular"] if b in npcn else None
def eobj_name(b): return eobjn[b]["Singular"] if b in eobjn else None

# handler classification by sheet membership (id spaces are disjoint: Warp 0x2xxxx, DefaultTalk 0x9xxxx, CustomTalk 0xBxxxx, ChocoboTaxiStand 0x12xxxx)
def handler_kind(i):
    if i in warp: return "Warp"
    if i in taxi_stand: return "ChocoboTaxiStand"
    if i in ctalk: return "CustomTalk"
    if i in dtalk: return "DefaultTalk"
    return {1: "Quest", 3: "GatheringPoint", 4: "Shop", 5: "Aetheryte", 6: "GuildLeveAssignment", 8: "Craft"}.get(i >> 16, f"other(0x{i>>16:x})")

CT_KEYS = ("POP_RANGE", "POPRANGE", "INSTANCE_CONTENT", "WARP", "TELEPO", "AIRSHIP")
def ctalk_flags(i):
    r = ctalk[i]; hits = []
    for k in range(30):
        ins, arg = r[f"Script{k}_ScriptInstruction"], r[f"Script{k}_ScriptArg"]
        if ins and any(s in ins.upper() for s in CT_KEYS): hits.append([ins, arg])
    for h in hits:
        if "POP_RANGE" in h[0].upper() and h[1]:
            found = [{"bg": b, "territory": MK[b]["territoryTypes"][0], "position": [round(x, 2) for x in POP[b][h[1]]["position"]], "layer": POP[b][h[1]]["layer"]} for b in BUILT if h[1] in POP[b]]
            li = lv_info(h[1])
            h.append({"lgbPopRange": found, "levelRow": li})
    return {"name": r["Name"], "transportInstructions": hits} if hits else None

npc_handlers = collections.defaultdict(list); eobj_handlers = {}
for k, r in npcb.items():
    for i in range(32):
        v = r[f"ENpcData{i}"]
        if v: npc_handlers[k].append((i, v))
for k, r in eobj.items():
    if r["Column0"]: eobj_handlers[k] = r["Column0"]   # column 0 = Data (u32 link Quest/CustomTalk/Warp), identified by its Warp-id matches

lv_by_territory = collections.defaultdict(list)
for k, r in level.items(): lv_by_territory[r["Territory"]].append(k)

def lv_info(k):
    r = level.get(k)
    if not r: return None
    return {"levelRow": k, "territory": r["Territory"], "position": [round(r[a], 3) for a in "XYZ"], "yaw": round(r["Yaw"], 3),
            "radius": round(r["Radius"], 3), "type": r["Type"], "object": r["Object"], "eventId": r["EventId"], "map": r["Map"]}

def cond_info(cid):
    c = wcond.get(cid)
    if not c: return None
    quests = [{"id": q, "name": qname(q)} for q in (c["RequiredQuest1"], c["RequiredQuest2"], c["RequiredQuest3"], c["RequiredQuest4"]) if q]
    return {"warpCondition": cid, "gil": c["Gil"], "requiredQuests": quests, "questReward": c["QuestReward"],
            "classLevel": c["ClassLevel"], "completeParam": c["CompleteParam"]}

def logic_info(lid):
    l = wlogic.get(lid)
    if not l: return None
    return {"warpLogic": lid, "warpName": l["WarpName"]}

def warp_info(wid):
    w = warp[wid]
    return {"warpRow": wid, "name": w["Name"] or None, "question": w["Question"] or None, "destTerritoryType": w["TerritoryType"],
            "destTerritory": tname(w["TerritoryType"]), "destPopRange": dest_info(w["PopRange"], w["TerritoryType"]), "condition": cond_info(w["WarpCondition"]),
            "logic": logic_info(w["WarpLogic"]), "confirmEvent": w["ConfirmEvent"], "conditionFailEvent": w["ConditionFailEvent"],
            "conditionSuccessEvent": w["ConditionSuccessEvent"], "startCutscene": w["StartCutscene"], "endCutscene": w["EndCutscene"]}

def subtype(wi):
    text = (wi["question"] or "") + (wi["name"] or "")
    lg = (wi["logic"] or {}).get("warpName", "")
    if lg.startswith("WarpInn"): return "inn-room-entry"
    if lg.startswith("WarpHousing"): return "housing"
    if "層" in (wi["name"] or "") : return "lift-floor"
    if "乘船" in text: return "ship"
    if wi["condition"] and wi["condition"]["gil"]: return "fare-transport"
    if "離開" in text or "退出" in text: return "leave-area"
    if "進入" in text or "登上" in text: return "enter-area"
    return "warp"

def dist(a, b): return math.dist(a, b)

# Preload marker caches of all built bgs: destination PopRange ids are LGB PopRange InstanceIds (see docs), not Level rows.
MK = {b: json.load(open(CACHE / b / "scene/markers.json", encoding="utf-8")) for b in BUILT}
POP = {b: {m["InstanceId"]: m for m in MK[b]["markers"].get("popRanges", [])} for b in BUILT}
TERR_BG = {t: b for b in BUILT for t in MK[b]["territoryTypes"]}

def mrec(m):
    return {"markerId": m["id"], "instanceId": m["InstanceId"], "position": [round(x, 3) for x in m["position"]], "layer": m["layer"],
            "layerFile": m["layerFile"], "layerSets": m["layerSets"], "festivalId": m["festivalId"], "effectiveFestivalId": m["effectiveFestivalId"]}

def dest_info(pop, dest_territory):
    """PopRange id -> LGB PopRange of the destination territory when that territory is built."""
    b = TERR_BG.get(dest_territory)
    m = POP[b].get(pop) if b else None
    li = lv_info(pop)
    same = bool(li) and (li["territory"] == dest_territory or (b is not None and TERR_BG.get(li["territory"]) == b))
    pos = m["position"] if m else (li["position"] if same else None)
    return {"popRangeInstanceId": pop, "destBgBuilt": b, "lgbPopRange": mrec(m) if m else None,
            "levelRow": li, "resolvedPosition": [round(x, 3) for x in pos] if pos else None,
            "positionSource": "LGB PopRange marker" if m else ("Level sheet row (type %s)" % li["type"] if pos else None), "note": None if m else ("destination territory not built" if not b else ("position from the Level sheet row only" if pos else "instance id in neither cached LGB layers nor the Level sheet"))}

index = {}
for bgname, tid in BUILT.items():
    mk = json.load(open(CACHE / bgname / "scene/markers.json", encoding="utf-8"))
    sib = mk["territoryTypes"]; sibset = set(sib)
    M = mk["markers"]
    popm = {m["InstanceId"]: m for m in M.get("popRanges", [])}
    out = {"territory": tid, "bg": bgname, "territoryName": tname(tid), "siblingTerritories": sib,
           "sources": {"sheets": "named_tables/exd (TC) via tools/job_audit/local_excel + EXDSchema latest, arrays expanded",
                       "markers": f"state/conversion-cache/territories/{bgname}/scene/markers.json"},
           "aetherytes": [], "exitRanges": [], "departures": [], "arrivals": [], "chocoboTaxi": [], "customTalkWithTransportScript": [], "stats": {}}
    # --- aetherytes / aethernet shards
    lgb_aeth = {m["nativeData"]["ParentData"]["BaseId"]: m for m in M.get("aetherytes", [])}
    for k, a in aeth.items():
        if a["Territory"] in sibset and (a["IsAetheryte"] or a["AethernetName"] or k in lgb_aeth):
            grp = a["AethernetGroup"]
            members = [{"aetheryteRow": j, "territory": b["Territory"], "isAetheryte": b["IsAetheryte"], "invisible": b["Invisible"],
                        "name": pname(b["PlaceName"] if b["IsAetheryte"] else b["AethernetName"])}
                       for j, b in aeth.items() if grp and b["AethernetGroup"] == grp and j != k]
            out["aetherytes"].append({
                "kind": "aetheryte" if a["IsAetheryte"] else "aethernet-shard", "aetheryteRow": k,
                "displayName": pname(a["PlaceName"]) if a["IsAetheryte"] else pname(a["AethernetName"]),
                "aethernetName": pname(a["AethernetName"]), "territory": a["Territory"], "aethernetGroup": grp, "order": a["Order"], "aetherstreamXY": [a["AetherstreamX"], a["AetherstreamY"]], "territoryTelepo": ({k2: telepo[a["Territory"]][k2] for k2 in ("X", "Y", "Expansion")} if a["Territory"] in telepo else None),
                "invisible": a["Invisible"], "popRanges": [dest_info(a[f"Level{i}"], a["Territory"]) for i in range(4) if a[f"Level{i}"]],
                "lgbMarker": mrec(lgb_aeth[k]) if k in lgb_aeth else None,
                "requirements": {"requiredQuest": ({"id": a["RequiredQuest"], "name": qname(a["RequiredQuest"])} if a["RequiredQuest"] else None),
                                 "attunement": "interact with the crystal/shard once (game rule, not a sheet column)", "teleportGil": "no Gil column in Aetheryte, TerritoryTypeTelepo or AetheryteSystemDefine; inputs emitted here are aetherstreamXY and territoryTelepo; the cost formula is not verified"},
                "aethernetDestinations": members if grp else [],
                "sheetRows": {"Aetheryte": k}})
    # --- exit ranges
    for m in M.get("exits", []):
        d = m.get("destination") or {}
        out["exitRanges"].append({"kind": "exit-range", **mrec(m), "exitType": m["nativeData"]["ExitType"], "destTerritoryType": m["nativeData"]["TerritoryType"],
                                  "destInstanceId": m["nativeData"]["DestInstanceId"], "returnInstanceId": m["nativeData"]["ReturnInstanceId"],
                                  "destination": tname(m["nativeData"]["TerritoryType"]), "paired": d.get("paired"),
                                  "destPopRange": (d.get("popRange") or {}).get("position") if d.get("popRange") else None,
                                  "note": "ExitRange trigger in LGB; destination PopRange is paired by DestInstanceId in the destination layers"})
    # --- sources placed here: ENpc and EObj
    npc_here = collections.defaultdict(list); eo_here = collections.defaultdict(list)
    for m in M.get("eventNpcs", []):
        npc_here[m["nativeData"]["ParentData"]["ParentData"]["BaseId"]].append(m)
    for m in M.get("eventObjects", []):
        eo_here[m["nativeData"]["ParentData"]["BaseId"]].append(m)
    # Level rows of this territory siblings, by object
    lev_npc = collections.defaultdict(list); lev_eo = collections.defaultdict(list)
    for t in sibset:
        for k in lv_by_territory[t]:
            r = level[k]
            if r["Type"] == 8: lev_npc[r["Object"]].append(k)
            elif r["Type"] == 45: lev_eo[r["Object"]].append(k)
    def add_dep(kind_src, base, ms, levs, handlers):
        name = enpc_name(base) if kind_src == "ENpc" else eobj_name(base)
        for slot, hid in handlers:
            hk = handler_kind(hid)
            if hk == "Warp":
                wi = warp_info(hid)
                out["departures"].append({
                    "kind": "warp", "subtype": subtype(wi),
                    "source": {"type": kind_src, "baseId": base, "displayName": name, "enpcDataSlot": slot,
                               "instances": [mrec(m) for m in ms], "levelRows": [lv_info(k) for k in levs],
                               "festivalLayersOnly": bool(ms) and all(m["festivalId"] for m in ms)},
                    "warp": wi, "sheetRows": {"Warp": hid, "WarpCondition": warp[hid]["WarpCondition"], "WarpLogic": warp[hid]["WarpLogic"],
                                              "ENpcBase" if kind_src == "ENpc" else "EObj": base}})
            elif hk == "ChocoboTaxiStand":
                st = taxi_stand[hid]
                tg = [{"chocoboTaxiRow": x, "fare": taxi[x]["Fare"], "minutes": taxi[x]["TimeRequired"],
                       "destinationStand": taxi[x]["Location"], "destinationName": taxi_stand.get(taxi[x]["Location"], {}).get("PlaceName")}
                      for x in (st[f"TargetLocations{i}"] for i in range(8)) if x and x in taxi]
                out["chocoboTaxi"].append({"kind": "chocobo-porter", "source": {"type": kind_src, "baseId": base, "displayName": name,
                                           "instances": [mrec(m) for m in ms]}, "stand": hid, "standName": st["PlaceName"], "targets": tg,
                                           "sheetRows": {"ChocoboTaxiStand": hid, "ENpcBase": base}})
            elif hk == "CustomTalk":
                f = ctalk_flags(hid)
                if f: out["customTalkWithTransportScript"].append({"source": {"type": kind_src, "baseId": base, "displayName": name,
                                                  "instances": [mrec(m) for m in ms]}, "customTalk": hid, **f})
    for base, ms in npc_here.items():
        if base in npc_handlers: add_dep("ENpc", base, ms, lev_npc.get(base, []), npc_handlers[base])
    for base, ms in eo_here.items():
        if base in eobj_handlers:
            hid = eobj_handlers[base]
            if hid in warp or hid in ctalk: add_dep("EObj", base, ms, lev_eo.get(base, []), [(0, hid)])
    # ENpc/EObj with transport handlers but only Level rows (no LGB marker in the cache)
    seen = {d["source"]["baseId"] for d in out["departures"]}
    for base in lev_npc:
        if base in npc_handlers and base not in npc_here and any(handler_kind(h) == "Warp" for _, h in npc_handlers[base]):
            add_dep("ENpc", base, [], lev_npc[base], npc_handlers[base])
    # --- arrivals: Warp rows whose destination is one of the sibling territories
    for wid, w in warp.items():
        if w["TerritoryType"] in sibset and w["PopRange"]:
            src = [("ENpc", b) for b, hs in npc_handlers.items() if any(h == wid for _, h in hs)] + [("EObj", b) for b, h in eobj_handlers.items() if h == wid]
            wi = warp_info(wid)
            di = dest_info(w["PopRange"], w["TerritoryType"])
            out["arrivals"].append({"warpRow": wid, "subtype": subtype(wi), "destTerritoryType": w["TerritoryType"], "destPopRange": di, "question": wi["question"], "name": wi["name"],
                                    "sources": [{"type": t, "baseId": b, "displayName": enpc_name(b) if t == "ENpc" else eobj_name(b)} for t, b in src][:6],
                                    "sourceCount": len(src)})
    out["stats"] = {"aetherytes": sum(a["kind"] == "aetheryte" for a in out["aetherytes"]), "aethernetShards": sum(a["kind"] == "aethernet-shard" for a in out["aetherytes"]),
                    "exitRanges": len(out["exitRanges"]), "warpDepartures": len(out["departures"]), "warpArrivals": len(out["arrivals"]),
                    "chocoboPorters": len(out["chocoboTaxi"]), "customTalkWithTransportScript": len(out["customTalkWithTransportScript"])}
    (OUT / f"{bgname}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")
    index[bgname] = {"territory": tid, "name": (out["territoryName"] or {}).get("placeName"), "siblings": sib, **out["stats"]}
    print(bgname, tid, index[bgname])
(OUT / "index.json").write_text(json.dumps({"generatedBy": "tools/territory/transport/build_transports.py", "sheetStatus": S.SHEET_STATUS,
                                           "territories": index}, ensure_ascii=False, indent=1), "utf-8")
