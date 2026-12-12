"""E27 lane xter-hw builder: Heavensward (3.0-3.56, TerritoryType ExVersion 1) territories as NEW data files.

Usage: python -I -B -X utf8 build_xter_hw.py <out dir> <scratch dir> [--blk <dir holding data/original-client/e27-blk-npcs-hw>]
Reads only (repo = D:/Download/remake, never written; schema expansion goes to <scratch dir>):
  TC sheets (TerritoryType, PlaceName, Aetheryte, Warp, TerritoryTypeTelepo, TerritoryIntendedUse, WeatherRate, Weather,
  BNpcName, BNpcBase) via tools/original-client/travel/_sheets.py + tools/job_audit/local_excel.py;
  data/territories/served-index.json, state/conversion-cache/territories/<bg>/(scene/markers.json, collision/manifest.json),
  data/original-client/{weather/weather-rates.json, travel/flight.json}, work/lane-world-data/build/level.json (cached Level sheet),
  work/world-evidence-pack tables (mappy_actor_observations, stats_monster_hp_context_groups_community, hunt_mark_catalog,
  tw_client_placement_references), a scratch run of tools/server/build_served_index.py (--served <file>).
Tiers: client_sheet / client_layout / observation_cluster / implementation_choice (as tools/original-client/build_spawns.py).
"""
from __future__ import annotations
import collections, gzip, hashlib, json, math, statistics, sys
from pathlib import Path

ROOT = Path("D:/Download/remake")
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "tools/original-client/travel"))
sys.path.insert(0, str(ROOT / "tools/job_audit"))
import _sheets as S  # noqa: E402

PACK = ROOT / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence"
CACHE = ROOT / "state/conversion-cache/territories"
TOOL = "e27-xter-hw/2026-12-13.1"
FIELDS = [397, 398, 399, 400, 401, 402]
CLUSTER_RADIUS_M = 15.0
SYNTH_ID_BASE = 2_000_000_000
MIN_OBSERVATIONS = 3   # implementation_choice: a (name, base) pair seen fewer times is an escort/event/dummy/guard actor, not ambient (examples: 木人, 護領*, 首領*, 騎兵); listed in separate.lowEvidence
LEVEL_CAP_3X = 60   # INFERRED: Heavensward 3.0-3.56 level cap; Mappy shows one level-100 placeholder actor (英雄的掠影) in 400, every other level is 50-60
MAPPY_DROP_FLAGS = {"level_nonpositive", "bnpc_name_zero", "bnpc_name_not_in_tw_named_catalog", "bnpc_base_zero",
                    "bnpc_base_not_in_tw_catalog", "hp_nonpositive", "exact_duplicate_observation"}
# implementation_choice defaults, MEASURED medians of data/original-client/spawns/13x-15x ambient points (60 s respawn, 6 m wander, 40 m leash, passive)
DEFAULT_RESPAWN, DEFAULT_WANDER, DEFAULT_LEASH = 60, 6, 40
INTENDED = {0: "town", 1: "overworld", 2: "inn", 3: "dungeon", 4: "variant-dungeon", 5: "gold-saucer", 6: "opening", 7: "bountiful-fields", 8: "raid", 9: "trial-or-quest-battle",
            10: "solo-duty-field", 12: "event-area", 15: "event-or-indoor", 16: "alliance-raid", 17: "alliance-raid-boss", 26: "?", 29: "?", 31: "deep-dungeon", 38: "?"}


def jd(obj, path, compact=False):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(obj, ensure_ascii=False, separators=(",", ":")) if compact else json.dumps(obj, ensure_ascii=False, indent=1)
    path.write_text(text + "\n", encoding="utf-8", newline="\n")


def jl(p):
    return json.loads(Path(p).read_text("utf-8-sig"))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def r4(x):
    return round(float(x), 4)


def facing(m):
    return round(math.atan2(m[8], m[10]), 4)


def pack_rows(table):
    with gzip.open(PACK / "tables" / f"{table}.jsonl.gz", "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def main(argv):
    out = Path(argv[1]); scratch = Path(argv[2])
    blk = Path(argv[argv.index("--blk") + 1]) if "--blk" in argv else None
    served_file = Path(argv[argv.index("--served") + 1])
    lists_file = Path(argv[argv.index("--lists") + 1])
    S.EXPANDED = scratch / "schemas_expanded"
    tt = S.read("TerritoryType", named=False).rows
    pn = S.read("PlaceName").rows
    ae = S.read("Aetheryte").rows
    warp = S.read("Warp").rows
    telepo = S.read("TerritoryTypeTelepo").rows
    intended_use = S.read("TerritoryIntendedUse").rows
    names = S.read("BNpcName", named=False).rows
    wrate = S.read("WeatherRate", named=False).rows
    wname = S.read("Weather", named=False).rows
    bases = S.read("BNpcBase", named=False).rows
    served_old = jl(ROOT / "data/territories/served-index.json")["territories"]
    served_new = jl(served_file)["territories"]
    flight = jl(ROOT / "data/original-client/travel/flight.json")
    weather_doc = jl(ROOT / "data/original-client/weather/weather-rates.json")
    level_rows = {r[0]: r for r in jl(ROOT / "work/lane-world-data/build/level.json")}  # [id,x,y,z,yaw,radius,type,object,territory,map,eventId]
    lists = {int(k): v for k, v in jl(lists_file).items()}

    def weather_rows(rid):
        w = wrate[rid]; out_, acc = [], 0
        for i in range(8):
            rt = w["Column%d" % (i + 8)]
            if rt:
                acc += rt; out_.append((w["Column%d" % i], rt, acc))
        return out_

    def pname(i):
        return pn.get(i, {}).get("Name") or pn.get(i, {}).get("Column0") or ""

    # ------------------------------------------------------------------ markers of every baked bg
    markers, pop, bg_of_t = {}, {}, collections.defaultdict(list)
    for f in sorted(CACHE.glob("*/scene/markers.json")):
        bg = f.parent.parent.name
        d = jl(f); markers[bg] = d
        for p in d["markers"].get("popRanges", []):
            pop[p["InstanceId"]] = {"bg": bg, "position": [round(x, 3) for x in p["position"]], "facing": facing(p["matrix"]), "layer": p.get("layer")}
    for t, r in tt.items():
        bg_of_t[r["Column1"].split("/")[-1] if "/" in r["Column1"] else r["Column1"]].append(t)

    def bg_code(t):
        return tt[t]["Column1"].split("/")[-1]

    def pop_pos(i):
        if i in pop:
            return pop[i]["position"], pop[i]["facing"], "client-layout (PopRange marker with this InstanceId, bg %s)" % pop[i]["bg"]
        lr = level_rows.get(i)
        if lr and lr[6] == 5:
            return [r4(lr[1]), r4(lr[2]), r4(lr[3])], r4(lr[4]), "client-sheet (Level Type 5 row %d, territory %d)" % (i, lr[8])
        return None, None, "gap: PopRange %s is in no baked marker file and no Level type 5 row" % i

    # ------------------------------------------------------------------ territory classification
    lists = {k: v for k, v in lists.items() if tt[k]["Column22"] == 1}   # ExVersion 1 = 3.0-3.56 (the lanes also list ARR ids their quests pass through)
    ids = sorted(lists)
    # open-map candidates also include the sheet's HW town/field rows and evt/twn indoor rows (not only the ids the quest lanes list)
    extra = [t for t, r in tt.items() if r["Column22"] == 1 and r["Column19"] in (0, 1, 2, 12) and t not in lists]
    for t in extra:
        lists[t] = ["sheet"]
    ids = sorted(lists)
    reg = []
    open_ids = []
    for t in ids:
        r = tt[t]; use = r["Column19"]; bg = bg_code(t)
        sv_old = served_old.get(bg); sv_new = served_new.get(bg)
        canonical = sv_new["territoryId"] if sv_new else None
        kind_new = sv_new["served"] if sv_new else None
        is_open = use in (0, 1) or (kind_new in ("indoor", "town", "field") and canonical == t)
        row = {"territory": t, "territoryName": r["Column0"], "bg": bg, "placeName": pname(r["Column9"]), "intendedUse": use, "intendedUseLabel": INTENDED.get(use),
               "exVersion": r["Column22"], "listedBy": lists[t], "cfc": r["Column11"] or None,
               "packBaked": bool((CACHE / bg / "collision/collision.rcol").exists() and (CACHE / bg / "scene/markers.json").exists()),
               "servedAtHead": (sv_old or {}).get("served") if sv_old and sv_old.get("territoryId") == t else None,
               "servedAfterIndexRerun": kind_new if canonical == t else None,
               "canonicalForBg": canonical, "siblingOfServed": bool(kind_new and canonical not in (None, t))}
        if is_open:
            row["class"] = "open-map"; open_ids.append(t)
            row["owner"] = "this lane (territories.json entry)"
        elif use in (3, 4, 8, 16, 17, 9, 10, 29, 31):
            row["class"] = "instance"; row["owner"] = "duty / quest-battle / trial lanes (c5-hw-duties, blk-duty-bosses, x-hw-*); never an open map"
        else:
            row["class"] = "other"; row["owner"] = "no open-map data: bg %s %s" % (bg, "baked but not served" if row["packBaked"] else "not baked")
        reg.append(row)

    # ------------------------------------------------------------------ aetherytes / aethernet from the sheet (rows whose Territory is an open map of this lane)
    aeth_rows = []
    for i, r in sorted(ae.items()):
        if r["Territory"] in open_ids and (r["IsAetheryte"] or r["AethernetName"] or r["PlaceName"] or r["AethernetGroup"]):
            lv = []
            for slot in range(4):
                lid = r["Level%d" % slot]
                if lid:
                    p, f, src = pop_pos(lid)
                    lv.append({"slot": slot, "levelId": lid, "position": p, "facing": f, "source": src})
            crystal = []
            bgc = bg_code(r["Territory"])
            for a in (markers.get(bgc, {}).get("markers", {}).get("aetherytes") or []):
                if a["nativeData"]["ParentData"]["BaseId"] == i:
                    crystal.append({"bg": bgc, "instanceId": a["InstanceId"], "position": [round(x, 3) for x in a["position"]]})
            pl = pname(r["PlaceName"]) if r["PlaceName"] else ""; an = pname(r["AethernetName"]) if r["AethernetName"] else ""
            tp_ = telepo.get(r["Territory"])
            aeth_rows.append({"aetheryteId": i, "kind": "aetheryte" if r["IsAetheryte"] else "aethernet-shard", "name": pl if r["IsAetheryte"] else an, "placeName": pl,
                              "aethernetName": an, "territory": r["Territory"], "territoryName": pname(tt[r["Territory"]]["Column9"]), "map": r["Map"],
                              "aethernetGroup": r["AethernetGroup"], "order": r["Order"], "invisible": bool(r["Invisible"]), "requiredQuest": r["RequiredQuest"] or None,
                              "teleportListed": bool(r["IsAetheryte"] and r["Order"] != 0), "aetherstream": [r["AetherstreamX"], r["AetherstreamY"]],
                              "territoryTelepo": {"x": tp_["X"], "y": tp_["Y"], "expansion": tp_["Expansion"], "relay": tp_["Relay"]} if tp_ else None,
                              "levels": lv, "arrival": lv[0] if lv else None, "crystal": crystal, "label": "client-sheet (Aetheryte, PlaceName TC); positions client-layout / Level sheet"})
    groups = collections.defaultdict(list)
    for a in aeth_rows:
        if a["aethernetGroup"]:
            groups[str(a["aethernetGroup"])].append(a["aetheryteId"])
    aethernet = {"schema": "e27-xter-hw-aethernet/1", "status": "DATA ONLY; nothing run in a client",
                 "note": "Same record shape as the rows of data/original-client/travel/aetherytes.json (the fields TravelCatalog.Load reads: aetheryteId, name, kind, territory, teleportListed, aethernetGroup, invisible, requiredQuest, arrival.position/facing). "
                         "Group ids are the Aetheryte.AethernetGroup column; group 4 = Ishgard (418/419), group 6 = Idyllshire (478) plus the 399 gate shards. "
                         "Teleport fee: travel/aetherytes.json teleportCost (teleport-fee-v1, TerritoryTypeTelepo) applies unchanged; telepo rows for these territories are in travel-index-supplement.json.",
                 "counts": {"rows": len(aeth_rows), "teleportListed": sum(a["teleportListed"] for a in aeth_rows), "aethernetShards": sum(a["kind"] == "aethernet-shard" for a in aeth_rows),
                            "withArrival": sum(bool(a["arrival"] and a["arrival"]["position"]) for a in aeth_rows)},
                 "aethernetGroups": dict(groups), "aetherytes": aeth_rows}

    # ------------------------------------------------------------------ zone lines (ExitRange + paired PopRange) of the baked bgs of this lane
    def exits_of(bg):
        res = []
        for e in markers.get(bg, {}).get("markers", {}).get("exits", []):
            n = e["nativeData"]; dest = e.get("destination") or {}
            pr = dest.get("popRange") or {}
            dpos = pr.get("position"); dface = facing(pr["matrix"]) if pr.get("matrix") else None
            if dpos is None and n.get("DestInstanceId") in pop:
                dpos = pop[n["DestInstanceId"]]["position"]; dface = pop[n["DestInstanceId"]]["facing"]
            res.append({"exitInstanceId": e["InstanceId"], "layer": e.get("layer"), "layerSets": e.get("layerSets"), "position": [round(x, 3) for x in e["position"]],
                        "scale": [round(x, 3) for x in e["transform"]["scale"]], "shape": (e.get("trigger") or {}).get("shape"), "exitType": n.get("ExitType"),
                        "destTerritory": n.get("TerritoryType"), "destTerritoryName": pname(tt.get(n.get("TerritoryType"), {}).get("Column9")),
                        "destInstanceId": n.get("DestInstanceId"), "returnInstanceId": n.get("ReturnInstanceId"), "runningDirection": n.get("PlayerRunningDirection"),
                        "destPosition": dpos, "destFacing": dface, "paired": dpos is not None,
                        "label": "client-layout (LGB ExitRange + paired PopRange)"})
        return res

    zl_rows = []
    for bgz in sorted({bg_code(t) for t in open_ids}):
        mk_ = markers.get(bgz)
        if not mk_:
            continue
        cand = [t for t in tt if tt[t]["Column0"] == bgz and tt[t]["Column22"] == 1]
        owner = min(cand) if cand else None
        for x in exits_of(bgz):
            zl_rows.append({"bg": bgz, "territory": owner, "territoryCandidates": mk_.get("territoryTypes") or cand, "territoryName": pname(tt[owner]["Column9"]) if owner else "",
                            "exitInstanceId": x["exitInstanceId"], "layer": x["layer"], "layerSets": x["layerSets"], "position": x["position"], "scale": x["scale"],
                            "rotation": [round(v, 4) for v in next(q for q in mk_["markers"]["exits"] if q["InstanceId"] == x["exitInstanceId"])["transform"]["rotation"]],
                            "shape": x["shape"], "exitType": x["exitType"], "destTerritory": x["destTerritory"], "destTerritoryName": x["destTerritoryName"],
                            "destInstanceId": x["destInstanceId"], "returnInstanceId": x["returnInstanceId"], "runningDirection": x["runningDirection"],
                            "destPosition": x["destPosition"], "destFacing": x["destFacing"], "paired": x["paired"], "label": x["label"]})

    # ------------------------------------------------------------------ warps into these territories
    warp_arr = []
    for i, w in sorted(warp.items()):
        d = w["TerritoryType"]
        if d in open_ids:
            p, f, src = pop_pos(w["PopRange"])
            warp_arr.append({"warpRow": i, "name": w["Name"] or None, "question": w["Question"] or None, "destTerritory": d, "destTerritoryName": pname(tt[d]["Column9"]),
                             "popRange": w["PopRange"], "position": p, "facing": f, "positionSource": src, "warpCondition": w["WarpCondition"], "warpLogic": w["WarpLogic"],
                             "label": "client-sheet (Warp); arrival position client-layout / Level sheet"})
    tele = {str(t): {"x": telepo[t]["X"], "y": telepo[t]["Y"], "expansion": telepo[t]["Expansion"], "relay": telepo[t]["Relay"]} for t in open_ids if t in telepo}

    # ------------------------------------------------------------------ territory entries (original-client-territories-supplement/1) + travel flags rows
    comp = {c["territory"]: c for c in flight["compFlgSets"]}
    entries, flag_rows = [], []
    for t in open_ids:
        r = tt[t]; bg = bg_code(t); use = r["Column19"]
        wr = weather_doc["territories"].get(str(r["Column20"]) if False else str(t))
        iu = intended_use.get(use, {})
        mk = markers.get(bg)
        pops = [{"instanceId": p["InstanceId"], "layer": p.get("layer"), "layerSets": p.get("layerSets"), "position": [r4(x) for x in p["position"]],
                 "evidence": "client-layout (PopRange; bg shared by all its territory types)"} for p in (mk["markers"].get("popRanges", []) if mk else [])]
        lv = [{"levelRow": k, "position": [r4(v[1]), r4(v[2]), r4(v[3])], "yaw": r4(v[4]), "radius": r4(v[5]), "evidence": "sheet(Level Type 5, Territory %d)" % t}
              for k, v in sorted(level_rows.items()) if v[8] == t and v[6] == 5]
        coll = None
        mp = CACHE / bg / "collision/manifest.json"
        if mp.exists():
            coll = jl(mp).get("bounds")
        sv_old = served_old.get(bg); sv_new = served_new.get(bg)
        aet = [a for a in aeth_rows if a["territory"] == t]
        arrival = None
        home = next((a for a in aet if a["aetheryteId"] == r["Column5"]), None) or next((a for a in aet if a["kind"] == "aetheryte"), None)
        if home and home["arrival"] and home["arrival"]["position"]:
            arrival = {"position": home["arrival"]["position"], "facing": home["arrival"]["facing"], "levelId": home["arrival"]["levelId"],
                       "tag": "inferred: arrival PopRange of the territory's own aetheryte %d (%s); the real first-entry spawn is not in the data" % (home["aetheryteId"], home["placeName"])}
        else:
            w0 = next((w for w in warp_arr if w["destTerritory"] == t and w["position"]), None)
            if w0:
                arrival = {"position": w0["position"], "facing": w0["facing"], "levelId": w0["popRange"], "tag": "inferred: PopRange of Warp row %d (client-sheet)" % w0["warpRow"]}
            elif mk and 0 < len(mk["markers"].get("popRanges", [])) <= 3:
                p0 = min(mk["markers"]["popRanges"], key=lambda q: q["InstanceId"])
                arrival = {"position": [round(x, 3) for x in p0["position"]], "facing": facing(p0["matrix"]), "levelId": p0["InstanceId"],
                           "tag": "inferred: lowest-id PopRange of the bg (indoor map with %d PopRanges, no aetheryte, no Warp row into it)" % len(mk["markers"]["popRanges"])}
        ex = exits_of(bg)
        e = {"territory": t, "territoryName": r["Column0"], "bg": bg, "bgPath": r["Column1"], "tag": "sheet(TerritoryType Column0/Column1)",
             "placeName": {"id": r["Column9"], "name": pname(r["Column9"]), "tag": "sheet(TerritoryType Column9 -> PlaceName)"},
             "placeNameRegion": {"id": r["Column7"], "name": pname(r["Column7"]), "tag": "sheet(TerritoryType Column7)"},
             "map": {"id": r["Column10"], "tag": "sheet(TerritoryType Column10)"},
             "aetheryteRow": {"id": r["Column5"], "tag": "sheet(TerritoryType Column5; 0/-1 = none)"},
             "intendedUse": {"id": use, "label": INTENDED.get(use), "tag": "sheet(TerritoryType Column19); label inferred"},
             "exVersion": {"id": r["Column22"], "tag": "sheet(TerritoryType Column22)"},
             "music": {"bgmId": r["Column12"], "tag": "sheet(TerritoryType Column12 = BGM row id)"},
             "weather": {"weatherRateId": r["Column20"], "entries": [{"weatherId": w, "name": (wname.get(w) or {}).get("Column0"), "rate": rt, "cumulative": cu} for w, rt, cu in weather_rows(r["Column20"])],
                         "tag": "sheet(TerritoryType Column20 -> WeatherRate: Column0-7 weather ids, Column8-15 per-weather rates; cumulative = running sum, the table the client rolls against, equal to data/original-client/weather/weather-rates.json)"},
             "contentFinderCondition": {"id": r["Column11"], "tag": "sheet(TerritoryType Column11)"},
             "fixedTime": {"value": r["Column6"], "tag": "sheet(TerritoryType Column6; -1 = none, else HHMM)"},
             "served": {"servedAtHead": sv_old.get("served") if sv_old else None, "servedAfterIndexRerun": sv_new.get("served") if sv_new else None,
                        "canonicalTerritory": sv_new.get("territoryId") if sv_new else None, "siblings": sv_new.get("siblings") if sv_new else None,
                        "collision": (CACHE / bg / "collision/collision.rcol").exists(), "markers": (CACHE / bg / "scene/markers.json").exists(),
                        "tag": "data/territories/served-index.json (HEAD) vs tools/server/build_served_index.py run in scratch (served-expected.json)"},
             "bounds": {"collision": coll, "tag": "layout (collision manifest bounds of the whole bg)" if coll else "missing (no collision pack for this bg)"},
             "popPoints": {"levelRows": lv, "markerPopRanges": pops[:80], "markerPopRangeCount": len(pops)},
             "exits": {"items": ex, "tag": "client-layout (ExitRange + paired PopRange) read from this bg's scene/markers.json" if ex else
                       ("GAP (MEASURED): scene/markers.json of bg %s holds 0 ExitRange; the way in/out is by Warp row / aetheryte / flight, see warpArrivals" % bg if mk else
                        "GAP: bg %s has no baked marker file" % bg)},
             "aetherytes": [a["aetheryteId"] for a in aet],
             "warpArrivals": [w["warpRow"] for w in warp_arr if w["destTerritory"] == t],
             "entry": arrival or {"position": None, "tag": "missing: no aetheryte arrival and no Warp arrival"},
             "npcFile": (ROOT / ("data/original-client/npcs/%d.json" % t)).exists() or bool(blk and (blk / ("data/original-client/npcs/%d.json" % t)).exists()),
             "spawnFile": ("data/original-client/e27-xter-hw/spawns/%d.json" % t) if t in FIELDS else None}
        entries.append(e)
        cs = r["Column25"]
        c = comp.get(t)
        flag_rows.append({"territory": t, "name": pname(r["Column9"]), "bgCode": r["Column0"], "map": r["Column10"], "intendedUse": use,
                          "mountAllowed": bool(r["Column33"]), "mountColumn": "TerritoryType +0x3b bit4 (Column33; EXDSchema name Mount is a REFERENCE)",
                          "mountSpeed": r["Column26"], "stealth": bool(r["Column32"]), "enableRidePillion": bool(iu.get("EnableRidePillion")),
                          "enableCompanion": bool(iu.get("EnableCompanion")), "enableReturn": bool(iu.get("EnableReturn")), "aetherCurrentCompFlgSet": cs,
                          "flyingAllowed": None,
                          "flyingNote": ("sheet: AetherCurrentCompFlgSet %d lists %d aether currents (%d with a quest, %d field); what the client checks to allow flight is UNKNOWN (U-F1); "
                                         "the per-zone unlock rule is owned by c5-hw-currents (H2). Mount.FlyingCondition quest 66060 is the ARR gate and is not a Heavensward rule."
                                         % (cs, len(c["currents"]), sum(1 for x in c["currents"] if x["quest"]), sum(1 for x in c["currents"] if not x["quest"]))) if c else
                         "no AetherCurrentCompFlgSet for this territory (set %s)" % cs,
                          "aetherCurrents": [x["aetherCurrentRow"] for x in c["currents"]] if c else [],
                          "divingAllowed": None, "divingNote": "GAP: no sheet column; diving needs water volume collision flag (docs/territory-pipeline.md), not scanned",
                          "label": "client-sheet (TerritoryType unnamed columns, TerritoryIntendedUse, AetherCurrentCompFlgSet via travel/flight.json)"})

    # ------------------------------------------------------------------ spawn datasets for the six field territories (Mappy observation clusters)
    hunt = {r["bnpc_name_id"]: r for r in pack_rows("hunt_mark_catalog") if r["bnpc_name_id"]}
    mappy_all = pack_rows("mappy_actor_observations")
    hp_all = pack_rows("stats_monster_hp_context_groups_community")
    lvl_all = pack_rows("tw_client_placement_references")
    spawn_counts = {}
    for t in FIELDS:
        bg = bg_code(t)
        bounds = jl(CACHE / bg / "collision/manifest.json")["bounds"]

        def inside(p, m=2.0):
            return all(bounds["min"][i] - m <= p[i] <= bounds["max"][i] + m for i in range(3))
        mappy = [x for x in mappy_all if x["territory_id"] == t]
        drop = collections.Counter(); kept = []
        for x in mappy:
            flags = set(x["quality_flags"])
            if x["fate_id"]:
                drop["fate"] += 1; continue
            if flags & MAPPY_DROP_FLAGS or x["duplicate_of"]:
                for f in (flags & MAPPY_DROP_FLAGS) or {"duplicate_of"}:
                    drop[f] += 1
                continue
            if not x["bnpc_name_id"] or not names.get(x["bnpc_name_id"], {}).get("Column0"):
                drop["name_not_in_installed_tc_sheet"] += 1; continue
            if x["bnpc_name_id"] in hunt:
                drop["hunt_mark"] += 1; continue
            pos = [x["world_x"], x["world_y"], x["world_z"]]
            if not inside(pos):
                drop["outside_collision_bounds"] += 1; continue
            if int(x["actor_level_raw"] or 0) <= 0:
                drop["level_nonpositive"] += 1; continue
            if int(x["actor_level_raw"]) > LEVEL_CAP_3X:
                drop["level_above_3x_cap"] += 1; continue
            kept.append(x)
        by_pair = collections.defaultdict(list)
        for x in kept:
            by_pair[(x["bnpc_name_id"], x["bnpc_base_id"])].append(x)
        hp_index = collections.defaultdict(list)
        for h in hp_all:
            if int(h["territory_id"]) == t and int(h["fate_id"]) == 0:
                hp_index[(int(h["bnpc_base_id"]), int(h["bnpc_name_id"]), int(h["level"]))].append(h)
        ambient = []; nxt = 0; low = []
        lvl9_bases = {q["bnpc_base_id"] for q in lvl_all if q["territory_type_id"] == t and q["object_type"] == 9}
        for (nid, bid), rs in sorted(by_pair.items(), key=lambda kv: (names[kv[0][0]]["Column0"], kv[0][1])):
            if len(rs) < MIN_OBSERVATIONS:
                low.append({"bnpcName": {"id": nid, "tcName": names[nid]["Column0"]}, "bnpcBase": bid, "observations": len(rs), "levels": sorted({x["actor_level_raw"] for x in rs}),
                            "baseInLevelSheetType9": bid in lvl9_bases, "reason": "fewer than %d Mappy observations (implementation_choice)" % MIN_OBSERVATIONS})
                continue
            clusters = []
            for x in sorted(rs, key=lambda q: (round(q["world_x"], 1), round(q["world_z"], 1), q["world_y"])):
                p = [x["world_x"], x["world_y"], x["world_z"]]
                best, bd = None, CLUSTER_RADIUS_M
                for c in clusters:
                    d = math.dist(c["centroid"], p)
                    if d <= bd:
                        best, bd = c, d
                if best is None:
                    clusters.append({"members": [x], "centroid": list(p)})
                else:
                    best["members"].append(x); n = len(best["members"])
                    best["centroid"] = [sum(m[k] for m in best["members"]) / n for k in ("world_x", "world_y", "world_z")]
            points = []
            for ci, c in enumerate(sorted(clusters, key=lambda q: (-len(q["members"]), q["centroid"][0], q["centroid"][2]))):
                med = min(c["members"], key=lambda m: math.dist(c["centroid"], [m["world_x"], m["world_y"], m["world_z"]]))
                lvls = collections.Counter(m["actor_level_raw"] for m in c["members"])
                level = max(lvls.items(), key=lambda kv: (kv[1], -kv[0]))[0]
                nxt += 1
                points.append({"instanceId": SYNTH_ID_BASE + t * 100000 + nxt, "instanceIdTier": "implementation_choice (synthetic id below 2^31 so a u32/int layout id never overflows; no layout instance exists; real marker and Level ids stop at about 1.2e7)",
                               "position": [r4(med["world_x"]), r4(med["world_y"]), r4(med["world_z"])], "positionTier": "observation_cluster (medoid of %d Mappy observations within %.0f m)" % (len(c["members"]), CLUSTER_RADIUS_M),
                               "rotationRad": 0.0, "level": level, "levelTier": "observation_cluster (most frequent actor level in the cluster; levels seen %s)" % sorted(lvls),
                               "layer": "mappy-cluster", "layerGroupId": 0,
                               "wanderingRangeRaw": DEFAULT_WANDER, "popIntervalRaw": DEFAULT_RESPAWN, "nonpopRaw": 0, "invalidRepopRaw": 0, "horizontalPopRangeRaw": 0.0,
                               "aggroRaw": {"activeType": 1, "sense": [0, 0], "senseRange": [0, 0], "senseRangeRate": 0.0, "senseTerritoryRange": DEFAULT_LEASH},
                               "moveAiRaw": 0, "normalAiRaw": 0, "behaviorTerritoryRangeRaw": 0, "serverPathId": 0, "dropItemRaw": 0, "qualityFlags": ["no-layout-source"],
                               "valuesTier": "implementation_choice (respawn/wander/leash = measured medians of the ARR spawn datasets, passive aggro; no source holds HW values)",
                               "clusterId": "obs:%d:%d:%d:%d" % (t, bid, nid, ci), "clusterMembers": len(c["members"]),
                               "memberRadiusM": round(max(math.dist(c["centroid"], [m["world_x"], m["world_y"], m["world_z"]]) for m in c["members"]), 2),
                               "observationIds": [m["observation_id"] for m in c["members"]][:20]})
            levels = sorted({p["level"] for p in points})
            hpv = []
            for lv in levels:
                gr = hp_index.get((bid, nid, lv), [])
                if gr:
                    dist = sorted({int(v) for g in gr for v in json.loads(g["distinct_observed_max_hp"])})
                    hpv.append({"level": lv, "distinctMaxHp": dist, "minMaxHp": min(dist), "maxMaxHp": max(dist), "records": sum(int(g["observation_record_count"]) for g in gr)})
            ambient.append({"groupKey": "%d.ambient.%d.%d" % (t, nid, bid),
                            "bnpcBase": {"value": bid, "source": "teamcraft_mappy_live", "tier": "observation_cluster", "rowInTcSheet": bid in bases},
                            "bnpcName": {"id": {"value": nid, "source": "teamcraft_mappy_live", "tier": "observation_cluster"},
                                         "tcName": {"value": names[nid]["Column0"], "source": "tc_sheet:BNpcName", "tier": "client_sheet"}},
                            "levelRange": {"value": [levels[0], levels[-1]], "source": "teamcraft_mappy_live", "tier": "observation_cluster"},
                            "count": len(points), "layers": ["mappy-cluster"],
                            "interpreted": {"respawnSeconds": {"byRawValue": {str(DEFAULT_RESPAWN): len(points)}, "tier": "implementation_choice"},
                                            "wanderRadiusM": {"byRawValue": {str(DEFAULT_WANDER): len(points)}, "tier": "implementation_choice"},
                                            "aggro": {"byAssumedValue": {"passive": len(points)}, "tier": "implementation_choice"}},
                            "points": points,
                            "hp": {"value": hpv or None, "source": "stats_monster_hp_context_groups_community", "tier": "observation_cluster"},
                            "observedInMappy": {"rows": len(rs), "levels": sorted({x["actor_level_raw"] for x in rs}), "source": "teamcraft_mappy_live", "tier": "observation_cluster"}})
        lvl_sep = [{"levelRowId": x["level_row_id"], "bnpcBase": {"value": x["bnpc_base_id"], "tier": "client_layout"},
                    "position": [r4(x["world_x"]), r4(x["world_y"]), r4(x["world_z"])], "radius": x["placement_radius_raw"], "yaw": x["yaw_raw"], "eventIdRaw": x["event_id_raw"]}
                   for x in sorted((q for q in lvl_all if q["territory_type_id"] == t and q["object_type"] == 9), key=lambda q: q["level_row_id"])]
        doc = {"schemaVersion": 1, "tool": TOOL, "generated": "2026-12-13",
               "territory": {"territoryType": t, "bg": bg, "placeNameId": tt[t]["Column9"], "placeName": pname(tt[t]["Column9"]), "collisionBounds": bounds,
                             "collisionBoundsSource": "state/conversion-cache/territories/%s/collision/manifest.json" % bg},
               "status": "candidate-data; observation_cluster tier; nothing is official; runtime_ready=false",
               "note": "No placement export exists for Heavensward (sapphire_legacy_layouts has 0 rows for 397-402 and the installed level files hold no BattleNPC instance for ambient monsters). "
                       "ambient[] is built from Mappy observation clusters so the server can spawn; each point is a cluster medoid, not a layout anchor. Names are BNpcName column 0 of the installed TC sheet.",
               "sources": {"mappy_actor_observations": {"file": "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/mappy_actor_observations.jsonl.gz",
                                                        "sha256": sha(PACK / "tables/mappy_actor_observations.jsonl.gz"), "rowsInTerritory": len(mappy), "rowsDropped": dict(drop), "rowsKept": len(kept)},
                           "hp": {"file": "tables/stats_monster_hp_context_groups_community.jsonl.gz", "sha256": sha(PACK / "tables/stats_monster_hp_context_groups_community.jsonl.gz")},
                           "levelSheet": {"file": "tables/tw_client_placement_references.jsonl.gz", "sha256": sha(PACK / "tables/tw_client_placement_references.jsonl.gz")}},
               "ambient": ambient,
               "separate": {"levelSheet": lvl_sep, "lowEvidence": low, "note": "levelSheet = client Level sheet type 9 rows (client_layout), never raised to ambient; lowEvidence = (name, base) pairs with too few Mappy observations to call ambient"},
               "counts": {"ambientGroups": len(ambient), "ambientPoints": sum(len(g["points"]) for g in ambient), "levelSheet": len(lvl_sep),
                          "mappyRows": len(mappy), "mappyKept": len(kept), "mappyDropped": dict(drop), "lowEvidenceGroups": len(low), "lowEvidenceRows": sum(x["observations"] for x in low)}}
        spawn_counts[t] = doc["counts"]
        jd(doc, out / ("data/original-client/e27-xter-hw/spawns/%d.json" % t), compact=True)

    # ------------------------------------------------------------------ write
    base = out / "data/original-client/e27-xter-hw"
    jd({"schema": "original-client-territories-supplement/1", "status": "engineering data; nothing run in a client", "tool": TOOL,
        "counts": {"territories": len(entries)}, "note": "same schema as data/original-client/territories-supplement.json (keyed by TerritoryType id); the 2.0 file has 6 entries, this lane adds Heavensward open maps", "territories": entries},
       base / "territories.json")
    jd({"schema": 1, "kind": "territory-travel-flags", "status": "DATA ONLY", "tool": TOOL, "counts": {"territories": len(flag_rows), "mountAllowed": sum(x["mountAllowed"] for x in flag_rows)},
        "note": "rows of the shape of data/original-client/travel/territories.json for the Heavensward open maps (that file holds ARR ids only); append or load as a second source", "territories": flag_rows},
       base / "travel-territories.json")
    jd(aethernet, base / "aethernet.json")
    jd({"schema": 1, "kind": "zone-lines-e27-xter-hw", "status": "DATA ONLY; engineering check, nothing run in the client",
        "note": "Same record shape as data/original-client/travel/zone-lines.json (TravelCatalog.Load reads exitInstanceId, territory, territoryCandidates, destTerritory, destPosition, destFacing, destInstanceId, exitType). Lines of the baked Heavensward bgs of open maps; the same lines as e27-blk-npcs-hw/zone-lines.json (check.py compares). Bgs without ExitRange in their marker file (d2f3 400, a2f2 402, r2e3, r2e4, d2e3, l1e3) have no line (MEASURED, see territories.json exits.tag).",
        "counts": {"zoneLines": len(zl_rows), "withDestination": sum(1 for z in zl_rows if z["destPosition"]), "backgrounds": len({z["bg"] for z in zl_rows})}, "zoneLines": zl_rows}, base / "zone-lines.json")
    book_aeth = [{"aetheryteId": x["aetheryteId"], "name": x["placeName"], "territoryId": x["territory"],
                  "pops": [{"popRangeId": l["levelId"], "position": l["position"]} for l in x["levels"] if l["position"]]}
                 for x in aeth_rows if x["kind"] == "aetheryte"]
    book_telepo = {k: {"x": v["x"], "y": v["y"]} for k, v in tele.items()}
    jd({"schema": "e27-xter-hw-travel-supplement/1", "status": "DATA ONLY", "tool": TOOL, "telepo": tele, "travelBook": {"aetherytes": book_aeth, "telepo": book_telepo, "shape": "records of data/territories/travel-index.json aetherytes[] and telepo{} as read by TravelBook.Load (TerritoryTravel.cs:61-86); merge_travel_index.py adds the missing ones"}, "warpArrivals": warp_arr,
        "note": "telepo = TerritoryTypeTelepo rows (shape of travel-index.json telepo, plus expansion/relay); warpArrivals = Warp rows whose destination is one of these territories with the arrival position resolved from a PopRange marker or Level type 5 row"},
       base / "travel-index-supplement.json")
    keep = {bg: v for bg, v in served_new.items() if any(tt[t]["Column1"].endswith("/" + bg) or tt[t]["Column1"].split("/")[-1] == bg for t in open_ids)}
    jd({"schema": "e27-xter-hw-served-expected/1", "status": "what tools/server/build_served_index.py yields at HEAD for the bgs of this lane (run in scratch; the file in data/territories is NOT replaced)",
        "territories": keep, "headEntries": {bg: {"territoryId": served_old[bg]["territoryId"], "served": served_old[bg]["served"], "notServedReason": served_old[bg]["notServedReason"]} for bg in keep if bg in served_old},
        "missingAtHead": sorted(bg for bg in keep if bg not in served_old)}, base / "served-expected.json")
    jd({"schema": "e27-xter-hw-register/1", "tool": TOOL, "status": "inert data; nothing run in a client",
        "counts": dict(collections.Counter(r["class"] for r in reg)), "territories": reg,
        "spawnCounts": spawn_counts, "weatherRule": "no new weather file: data/original-client/weather/weather-rates.json holds every id; territories.json embeds the entries and the checker re-reads WeatherRate/Weather"},
       base / "register.json")
    print("territories", len(entries), "registered", len(reg), "aetherytes", len(aeth_rows), "warps", len(warp_arr), "spawns", spawn_counts)


if __name__ == "__main__":
    main(sys.argv)
