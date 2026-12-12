"""xter-dt: server data for the Dawntrail (7.0-7.3) territories, built only from local sheets, the completed index and the world evidence pack.

Writes (relative to --out, which must be OUTSIDE the repo or a scratch repo; nothing is written into the repo tree by this script):
  data/original-client/territories-supplement-dt.json   per-territory entries (shape of territories-supplement.json) + travel/served/flight/weather/aethernet
  data/original-client/travel/territories-dt.json        travel flags (shape of travel/territories.json rows), flight and weather join
  data/territories/served-index-dt.json                  served-index.json entries (keyed by bg) projected by the build_served_index.py rule
  data/territories/travel-index-dt.json                  travel-index.json supplement (aetherytes, warps, telepo, grants) in the TravelBook.Load shape
  data/territories/dt-markers/<bg>.json                  scene/markers.json subset (exits, popRanges, aetherytes) in the shape TerritoryCatalog.ReadMap reads
  data/original-client/spawns/<1187..1192>.json         field spawn datasets (2.0 shape); ambient [] and observedAnchors[] (see HOOKS.md)

Inputs (read-only): TC sheets (tools/original-client/travel/_sheets.py logic with the schema expansion folder in a temp dir), the
Mappy/HP/hunt/Level tables of the world evidence pack, the bg layout markers made by SceneBridge (cached under --markers, or fetched with --fetch),
and the NPC placement files of lane blk-npcs-dt (--npcs-tree, a tree holding data/original-client/npcs/*.json) for Warp handlers.

Run: python -I -B -X utf8 build_xter_dt.py --repo D:/Download/remake --markers <dir/<bg>/scene/markers.json> --npcs-tree <tree> --out <outdir> [--fetch]
"""
from __future__ import annotations

import argparse, collections, gzip, hashlib, json, math, os, subprocess, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
UNION = [962, 987, 1167, 1170, 1171, 1185, 1186, 1187, 1188, 1189, 1190, 1191, 1192, 1193, 1194, 1195, 1198, 1199, 1200, 1202, 1206,
         1207, 1208, 1210, 1211, 1212, 1213, 1219, 1220, 1221, 1222, 1242, 1244, 1254, 1266, 1268, 1270, 1274, 1275, 1292, 1295, 1299, 1312]
FIELDS = [1187, 1188, 1189, 1190, 1191, 1192]
GENERATED = "2026-12-13"
TOOL = "xter-dt/2026-12-13.1"
MARKER_CATEGORIES = {"ExitRange": "exits", "PopRange": "popRanges", "EventNPC": "eventNpcs", "BattleNPC": "battleNpcs", "EventObject": "eventObjects",
                     "Aetheryte": "aetherytes", "FateRange": "fateRanges"}
INTENDED_LABEL = {0: "town", 1: "overworld field", 3: "dungeon", 6: "opening", 9: "trial", 10: "solo-duty field", 15: "event area", 29: "quest-battle copy"}
CITY_PREFIX = {"w1": "uldah", "s1": "limsa", "f1": "gridania"}
CLUSTER_RADIUS_M = 15.0
MAPPY_DROP_FLAGS = {"level_nonpositive", "bnpc_name_zero", "bnpc_name_not_in_tw_named_catalog", "bnpc_base_zero",
                    "bnpc_base_not_in_tw_catalog", "hp_nonpositive", "exact_duplicate_observation"}
MIN_CLUSTER_MEMBERS = 3          # implementation_choice: smaller clusters stay candidates only
MIN_LEVEL_ROWS = 2              # implementation_choice: a level seen in fewer rows of the pair is treated as noise
DEFAULT_RESPAWN_S, MIN_WANDER_M, MAX_WANDER_M = 30, 6, 15   # implementation_choice (ARR files: respawn 30 s, wander 6 m are the common raw values)
SYNTH_ID_BASE = 2_000_000_000   # synthetic anchor instance ids: 32-bit safe (< 2^31), far above real layout ids (<= ~12M)
SHARED_MIN_TERRITORIES, SHARED_MIN_LEVELS = 3, 5   # a (BNpcName, BNpcBase) pair seen in >= 3 territories or at >= 5 levels (>= 2 rows each) is a shared actor, not a field monster


def r4(v): return round(float(v), 4)
def r3(v): return round(float(v), 3)
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def dump(path: Path, obj, indent=1):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=indent) + "\n", "utf-8", newline="\n")


def facing(m): return round(math.atan2(m[8], m[10]), 4)


def open_sheets(repo: Path, tmp: Path):
    src = (repo / "tools/original-client/travel/_sheets.py").read_text("utf-8")
    a1 = 'EXPANDED = ROOT / "work" / "lane-travel" / "build" / "schemas_expanded"'
    assert a1 in src
    src = src.replace(a1, f"EXPANDED = Path({str(tmp / 'schemas_expanded')!r})").replace('ROOT = Path("D:/Download/remake")', f"ROOT = Path({str(repo)!r})")
    (tmp / "_sheets_x.py").write_text(src, "utf-8")
    sys.path.insert(0, str(tmp))
    import _sheets_x as S  # noqa
    return S


def rows_gz(pack: Path, table: str):
    with gzip.open(pack / "tables" / f"{table}.jsonl.gz", "rt", encoding="utf-8") as h:
        return [json.loads(l) for l in h]


def fetch_markers(repo: Path, scratch: Path, bgs: dict):
    dotnet = repo / "work/engine_route/dotnet10/dotnet.exe"
    bridge = repo / "tools/scene_bridge/bin/Release/net10.0/SceneBridge.dll"
    sqpack = "D:/Download/FINAL FANTASY XIV TC/game/sqpack"
    e = dict(os.environ, DOTNET_CLI_HOME=str(scratch / "dotnet-home"), DOTNET_NOLOGO="1", DOTNET_CLI_TELEMETRY_OPTOUT="1")
    for bg, b in sorted(bgs.items()):
        layers = {}
        for layer in ("planevent", "planmap"):
            out = scratch / bg / "scene/layers" / f"{layer}.json"
            if not out.exists():
                out.parent.mkdir(parents=True, exist_ok=True)
                r = subprocess.run([str(dotnet), str(bridge), sqpack, f"{b['bgDir']}/level/{layer}.lgb", str(out), "--full-markers"],
                                   capture_output=True, text=True, encoding="utf-8", errors="replace", env=e)
                if r.returncode not in (0, 3, 4) or not out.exists():
                    raise SystemExit(f"{bg} {layer}: SceneBridge exit {r.returncode}: {(r.stderr or r.stdout)[-300:]}")
            layers[layer] = json.loads(out.read_text("utf-8"))
        markers = {}
        for layer in ("planevent", "planmap"):
            for m in layers[layer]["markers"]:
                cat = MARKER_CATEGORIES.get(m["type"])
                if cat is None:
                    continue
                item = {k: m.get(k) for k in ("id", "InstanceId", "Name", "type", "layer", "layerId", "layerSets", "position", "matrix", "transform", "trigger")}
                item["layerFile"] = layer
                item["nativeData"] = m.get("nativeData") or {}
                markers.setdefault(cat, []).append(item)
        for cat in ("exits", "popRanges", "aetherytes", "eventNpcs", "eventObjects"):
            markers.setdefault(cat, [])
        dump(scratch / bg / "scene/markers.json", {"bg": b["bgDir"], "territoryTypes": b["ids"], "counts": {k: len(v) for k, v in markers.items()}, "markers": markers}, indent=None)


def lgb_sources(markers_dir: Path, bg: str):
    out = {}
    for layer in ("planevent", "planmap"):
        p = markers_dir / bg / "scene/layers" / f"{layer}.json"
        if p.exists():
            for path, info in json.loads(p.read_text("utf-8")).get("sources", {}).items():
                if path.endswith(f"/level/{layer}.lgb"):
                    out[path] = info
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="D:/Download/remake")
    ap.add_argument("--markers", required=True)
    ap.add_argument("--npcs-tree", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--fetch", action="store_true", help="run SceneBridge into --markers for the bgs that lack a layer file")
    a = ap.parse_args()
    repo, markers_dir, out = Path(a.repo), Path(a.markers), Path(a.out)
    npcs_tree = Path(a.npcs_tree)
    tmp = Path(tempfile.mkdtemp(prefix="xterdt_"))
    S = open_sheets(repo, tmp)
    sys.path.insert(0, str(repo / "tools/job_audit"))
    from local_excel import read_sheet
    EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
    pack = repo / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence"

    TT = S.read("TerritoryType", named=False).rows
    PN = S.read("PlaceName").rows
    AE = S.read("Aetheryte").rows
    TELEPO = S.read("TerritoryTypeTelepo").rows
    LEVEL = S.read("Level").rows
    WR = S.read("WeatherRate").rows
    WEATHER = S.read("Weather").rows
    CFC = S.read("ContentFinderCondition").rows
    WARP = S.read("Warp").rows
    WCOND = S.read("WarpCondition").rows
    pn = lambda i: PN.get(i, {}).get("Name", "") if i else ""

    bgs = {}
    for t in UNION:
        path = TT[t]["Column1"].split("/level/")[0]
        bg = path.rsplit("/", 1)[-1]
        d = bgs.setdefault(bg, {"bgDir": "bg/" + path, "path": path, "ids": sorted(k for k, v in TT.items() if v.get("Column1", "").split("/level/")[0] == path), "wanted": []})
        d["wanted"].append(t)
    if a.fetch:
        fetch_markers(repo, markers_dir, bgs)
    MARK, POP, CRYSTAL = {}, {}, collections.defaultdict(list)
    for bg in sorted(bgs):
        p = markers_dir / bg / "scene/markers.json"
        if not p.exists():
            raise SystemExit(f"missing markers for {bg}: {p} (use --fetch)")
        d = json.loads(p.read_text("utf-8"))
        MARK[bg] = d
        for q in d["markers"]["popRanges"]:
            POP[q["InstanceId"]] = {"bg": bg, "position": [r3(x) for x in q["position"]], "facing": facing(q["matrix"]), "matrix": q["matrix"], "layer": q.get("layer")}
        for q in d["markers"]["aetherytes"]:
            CRYSTAL[q["nativeData"]["ParentData"]["BaseId"]].append({"bg": bg, "instanceId": q["InstanceId"], "position": [r3(x) for x in q["position"]]})
    bg_of = {t: bg for bg, b in bgs.items() for t in b["wanted"]}
    primary = {}
    for bg, b in bgs.items():
        prim = [k for k in b["ids"] if TT[k].get("Column0") == bg]
        primary[bg] = prim[0] if prim else b["ids"][0]

    zl_by_t = collections.defaultdict(list)
    for bg, d in sorted(MARK.items()):
        for e in d["markers"]["exits"]:
            n = e["nativeData"]
            dp = POP.get(n.get("DestInstanceId"))
            rec = {"exitInstanceId": e["InstanceId"], "layer": e.get("layer"), "layerSets": e.get("layerSets"), "position": [r3(x) for x in e["position"]],
                   "scale": [r3(x) for x in e["transform"]["scale"]], "rotation": [r4(x) for x in e["transform"]["rotation"]], "shape": (e.get("trigger") or {}).get("shape"),
                   "exitType": n.get("ExitType"), "destTerritory": n.get("TerritoryType"), "destTerritoryName": pn(TT.get(n.get("TerritoryType"), {}).get("Column9")),
                   "destInstanceId": n.get("DestInstanceId"), "returnInstanceId": n.get("ReturnInstanceId"), "runningDirection": n.get("PlayerRunningDirection"),
                   "destPosition": dp["position"] if dp else None, "destFacing": dp["facing"] if dp else None, "paired": dp is not None,
                   "evidence": "client-layout (LGB ExitRange + paired PopRange)"}
            if not dp:
                rec["gap"] = f"destination PopRange {n.get('DestInstanceId')} is in no PopRange marker of the bgs of this lane"
            zl_by_t[primary[bg]].append(rec)

    aeth_rows = []
    for rid, r in sorted(AE.items()):
        t = r["Territory"]
        if t not in bg_of:
            continue
        name, an = pn(r["PlaceName"]), pn(r["AethernetName"])
        if name in ("公會房屋", "個人房屋"):
            continue
        pops = []
        for k in range(4):
            lid = r["Level%d" % k]
            if lid:
                p = POP.get(lid)
                pops.append({"slot": k, "popRangeId": lid, "position": p["position"] if p else None, "facing": p["facing"] if p else None,
                             "evidence": "client-layout (PopRange marker with this InstanceId)" if p else "GAP: PopRange not in the markers of this lane"})
        aeth_rows.append({"aetheryteId": rid, "kind": "aetheryte" if r["IsAetheryte"] else "aethernet-shard", "name": name or an, "placeName": name, "aethernetName": an,
                          "territory": t, "aethernetGroup": r["AethernetGroup"], "order": r["Order"], "invisible": bool(r["Invisible"]), "requiredQuest": r["RequiredQuest"] or None,
                          "teleportListed": bool(r["IsAetheryte"]) and r["Order"] != 0, "map": r["Map"], "aetherstream": [r["AetherstreamX"], r["AetherstreamY"]],
                          "pops": pops, "crystal": CRYSTAL.get(rid, []), "evidence": "client-sheet (Aetheryte, PlaceName TC); positions client-layout"})
    aeth_by_t = collections.defaultdict(list)
    for r in aeth_rows:
        aeth_by_t[r["territory"]].append(r)
    groups = collections.defaultdict(list)
    for r in aeth_rows:
        if r["aethernetGroup"] and (r["aethernetName"] or r["kind"] == "aetheryte"):
            groups[r["aethernetGroup"]].append(r["aetheryteId"])

    weather_file = json.loads((repo / "data/original-client/weather/weather-rates.json").read_text("utf-8"))["territories"]
    flight = json.loads((repo / "data/original-client/travel/flight.json").read_text("utf-8"))
    comp_by_row = {c["compFlgSetRow"]: c for c in flight["compFlgSets"]}

    def weather_block(t):
        rate = TT[t].get("Column20", 0)
        w = WR.get(rate, {})
        entries = [{"weatherId": w[f"Weather{i}"], "name": WEATHER.get(w[f"Weather{i}"], {}).get("Name", ""), "rate": w[f"Rate{i}"]} for i in range(8) if w.get(f"Rate{i}")]
        cum, run = [], 0
        for e in entries:
            run += e["rate"]
            cum.append([e["weatherId"], run, e["name"]])
        ex = weather_file.get(str(t))
        return {"weatherRateId": rate, "entries": entries, "cumulative": cum,
                "sameAsWeatherRatesJson": bool(ex) and ex["weatherRate"] == rate and ex["entries"] == cum,
                "tag": "sheet(TerritoryType Column20 -> WeatherRate Weather0-7 / Rate0-7); cumulative form compared with data/original-client/weather/weather-rates.json"}

    def flight_block(t):
        row = TT[t].get("Column25", 0)
        mount = bool(TT[t].get("Column33", False))
        c = comp_by_row.get(row)
        cur = c["currents"] if c else []
        return {"aetherCurrentCompFlgSet": row, "territoryOfSet": c["territory"] if c else None, "currents": len(cur), "currentsWithQuest": sum(1 for x in cur if x["quest"]),
                "currentsWithoutQuest": sum(1 for x in cur if not x["quest"]), "mountAllowed": mount,
                "flyingPossible": bool(row and mount and c and c["territory"] == t),
                "flyingPossibleRule": "INFERRED: TerritoryType has an AetherCurrentCompFlgSet whose Territory is this id AND the mount bit (Column33) is set; what the client checks for flight "
                                      "is UNKNOWN (flight.json U-F1). The unlock itself (per-zone aether currents / Mount.FlyingCondition quest) is not modelled here.",
                "source": "data/original-client/travel/flight.json compFlgSets (client-sheet AetherCurrentCompFlgSet) + TerritoryType Column25/Column33"}

    names = read_sheet(EXD, "BNpcName", source_columns={0})
    bases = read_sheet(EXD, "BNpcBase")
    npc_files = {}
    for t in UNION:
        p = npcs_tree / f"data/original-client/npcs/{t}.json"
        if p.exists():
            npc_files[t] = json.loads(p.read_text("utf-8"))
    supp, tflags, served = [], [], {}
    for t in UNION:
        r, bg = TT[t], bg_of[t]
        use = r.get("Column19", 0)
        sib = bgs[bg]["ids"]
        sib_use = {str(k): TT[k].get("Column19", 0) for k in sib}
        canonical = None
        for want in (0, 1):
            pick = [k for k in sib if TT[k].get("Column19", 0) == want]
            if pick:
                canonical = pick[0]
                break
        indoor = "/evt/" in bgs[bg]["path"] or "/twn/" in bgs[bg]["path"]
        if canonical is None:
            canonical = sib[0]
        cu = TT[canonical].get("Column19", 0)
        if bg.endswith("fa"):
            kind, why = None, "solo-duty field variant (*fa): an instance"
        elif cu == 0:
            kind, why = "town", None
        elif cu == 1:
            kind, why = "field", None
        elif indoor:
            kind, why = "indoor", None
        else:
            kind, why = None, f"intended use {cu}: instance (dungeon/raid/trial/quest battle)"
        if bg not in served:
            served[bg] = {"territoryId": canonical, "canonicalSource": "build_served_index.py rule applied to the TerritoryType rows of this bg", "intendedUse": cu,
                          "bgPath": bgs[bg]["path"], "placeName": pn(TT[canonical].get("Column9")), "city": CITY_PREFIX.get(bg[:2]), "served": None,
                          "notServedReason": "collision or scene markers not baked", "servedIfBaked": kind, "notServedReasonIfBaked": why, "siblings": sib, "siblingUses": sib_use,
                          "collision": False, "markers": False, "markersLite": True, "spawns": False, "music": False, "transports": False,
                          "npcs": any(x in npc_files for x in bgs[bg]["wanted"]), "npcAppearance": False, "unbuiltSheetRow": False,
                          "evidence": "INFERRED projection; served is null until the pack is baked into state/conversion-cache (see HOOKS.md)"}
        nb = npc_files.get(t)
        cf = r.get("Column11", 0)
        mk = MARK[bg]["markers"]
        pops = [{"instanceId": q["InstanceId"], "layer": q.get("layer"), "layerSets": q.get("layerSets"), "popType": (q.get("nativeData") or {}).get("PopType"),
                 "position": [r3(x) for x in q["position"]], "evidence": "client-layout (PopRange; bg shared by all its territory types)"} for q in mk["popRanges"]]
        al = aeth_by_t.get(t, [])
        entry_pop = next((x for x in pops if x["layer"] and any(w in x["layer"].lower() for w in ("zone", "start", "entry"))), None)
        lvl_pop = sorted((k, v) for k, v in LEVEL.items() if v["Territory"] == t and v["Type"] == 5)
        ex_items = zl_by_t.get(t, []) if t == primary[bg] else []
        ent = {
            "territory": t, "territoryName": r.get("Column0"), "bg": bg, "bgPath": r.get("Column1"), "tag": "sheet(TerritoryType Column0/Column1)",
            "placeName": {"id": r.get("Column9", 0), "name": pn(r.get("Column9")), "tag": "sheet(TerritoryType Column9 -> PlaceName)"},
            "placeNameRegion": {"id": r.get("Column7", 0), "name": pn(r.get("Column7")), "tag": "sheet(TerritoryType Column7)"},
            "map": {"id": r.get("Column10", 0), "tag": "sheet(TerritoryType Column10)"},
            "aetheryteRow": {"id": r.get("Column5", 0), "tag": "sheet(TerritoryType Column5; 0/-1 = none)"},
            "intendedUse": {"id": use, "label": INTENDED_LABEL.get(use), "tag": "sheet(TerritoryType Column19); label inferred (EXDSchema TerritoryIntendedUse)"},
            "exVersion": {"id": r.get("Column22", 0), "tag": "sheet(TerritoryType Column22)"},
            "music": {"bgmId": r.get("Column12", 0), "tag": "sheet(TerritoryType Column12 = BGM row id)"},
            "weather": weather_block(t),
            "contentFinderCondition": {"id": cf, "name": CFC.get(cf, {}).get("Name") if cf else None, "tag": "sheet(TerritoryType Column11 -> ContentFinderCondition Name)"},
            "exclusiveType": {"id": r.get("Column18", 0), "tag": "sheet(TerritoryType Column18)"},
            "fixedTime": {"value": r.get("Column6", -1), "tag": "sheet(TerritoryType Column6; -1 = none, else HHMM)"},
            "questBattles": {"items": [], "tag": "OPEN: Dawntrail quest-battle rows are owned by the duty/qb lanes; not joined here"},
            "served": {"bgServedIndex": False, "servedKind": None, "canonicalTerritory": served[bg]["territoryId"], "notServedReason": "collision or scene markers not baked",
                       "servedKindIfBaked": kind, "notServedReasonIfBaked": why, "siblings": sib, "collision": False, "markers": False, "markersLite": True,
                       "viaSibling": t != served[bg]["territoryId"],
                       "tag": "INFERRED projection (tools/server/build_served_index.py rule); data/territories/served-index-dt.json"},
            "bounds": {"collision": None, "tag": "GAP: no collision pack is baked for this bg (state/conversion-cache has none for y6*/x6*/k5*), so bounds are unknown"},
            "popPoints": {"levelRows": [{"levelRow": k, "position": [r4(v["X"]), r4(v["Y"]), r4(v["Z"])], "yaw": r4(v["Yaw"]), "radius": r4(v["Radius"]),
                                         "evidence": f"sheet(Level Type 5, Territory {t})"} for k, v in lvl_pop],
                          "markerPopRanges": pops, "markerPopRangeCount": len(pops)},
            "exits": {"items": ex_items, "count": len(ex_items),
                      "tag": "client-layout (ExitRange of this bg's planmap/planevent)" if t == primary[bg] else f"shared bg: exits are listed under the primary territory {primary[bg]}"},
            "entry": ({"position": entry_pop["position"], "layer": entry_pop["layer"], "tag": "inferred: PopRange of layer name containing zone/start/entry (layout)"} if entry_pop else
                      {"position": None, "tag": "GAP: no zone/start/entry PopRange layer in this bg; arrival comes from aetheryte/warp PopRange ids (travel-index-dt.json)"}),
            "aetherytes": {"items": [{k: x[k] for k in ("aetheryteId", "kind", "name", "aethernetGroup", "order", "invisible", "requiredQuest", "teleportListed")} for x in al],
                           "tag": "client-sheet (Aetheryte.Territory = this id); positions in travel-index-dt.json"},
            "flight": flight_block(t),
            "npcFile": nb is not None, "npcFileTag": "data/original-client/npcs/<id>.json of lane blk-npcs-dt (checked in --npcs-tree)",
        }
        supp.append(ent)
        fb = flight_block(t)
        tflags.append({
            "territory": t, "name": pn(r.get("Column9")), "bgCode": r.get("Column0"), "map": r.get("Column10", 0), "intendedUse": use,
            "mountAllowed": bool(r.get("Column33", False)), "mountColumn": "TerritoryType Column33 (pattern verified for ARR in travel/territories.json: set in fields, clear in cities)",
            "mountSpeed": r.get("Column26", 0), "stealth": bool(r.get("Column32", False)),
            "aetherCurrentCompFlgSet": r.get("Column25", 0), "flyingAllowed": fb["flyingPossible"], "flyingNote": fb["flyingPossibleRule"], "divingAllowed": None,
            "divingNote": "GAP: no sheet column found; diving needs water volume with collision flag (docs/territory-pipeline.md); no collision pack for these bgs",
            "exVersion": r.get("Column22", 0), "weatherRateId": r.get("Column20", 0), "label": "client-sheet (TerritoryType unnamed columns, same reading as travel/territories.json)"})

    telepo = {str(t): {"x": TELEPO[t]["X"], "y": TELEPO[t]["Y"]} for t in sorted({x["territory"] for x in aeth_rows} | set(UNION)) if t in TELEPO and (TELEPO[t]["X"] or TELEPO[t]["Y"])}
    ti_aeth = []
    for r in aeth_rows:
        if r["kind"] != "aetheryte":
            continue
        ti_aeth.append({"aetheryteId": r["aetheryteId"], "name": r["name"], "territoryId": r["territory"],
                        "pops": [{"popRangeId": p["popRangeId"], "position": p["position"]} for p in r["pops"] if p["position"]],
                        "marker": r["crystal"][0]["position"] if r["crystal"] else None, "source": "data/original-client/territories-supplement-dt.json (Aetheryte sheet + LGB PopRange/Aetheryte markers)"})
    ti_warps, warp_holders = [], collections.defaultdict(list)
    for t, nb in sorted(npc_files.items()):
        for key, kind in (("npcs", "ENpc"), ("eobjs", "EObj")):
            for x in nb.get(key, []):
                for h in x.get("handlers", []) or []:
                    if h.get("kind") == "Warp":
                        sid = x.get("enpcBaseId") or x.get("eobjBaseId") or x.get("baseId")
                        warp_holders[(h["handlerId"], kind, sid, t)].append((t, kind, x, h))
    # destination PopRanges outside this lane's bgs: read-only from an already baked pack of the repo (state/conversion-cache), else unresolved
    POP_EXT = {}

    def dest_pop(territory, pop_id):
        if pop_id in POP:
            return POP[pop_id], "client-layout (PopRange in this lane's markers)"
        bgn = TT.get(territory, {}).get("Column1", "").split("/level/")[0].rsplit("/", 1)[-1]
        if bgn and bgn not in POP_EXT:
            mp = repo / "state/conversion-cache/territories" / bgn / "scene/markers.json"
            POP_EXT[bgn] = {q["InstanceId"]: {"position": [r3(x) for x in q["position"]], "facing": facing(q["matrix"])}
                            for q in json.loads(mp.read_text("utf-8"))["markers"]["popRanges"]} if mp.exists() else {}
        q = POP_EXT.get(bgn, {}).get(pop_id)
        return (q, f"client-layout (PopRange in the baked pack state/conversion-cache/territories/{bgn})") if q else (None, None)

    for (wrow, kind, sid, _t), hs in sorted(warp_holders.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2] or 0, kv[0][3])):
        w = WARP.get(wrow, {})
        t0, _k, x0, h0 = hs[0]
        dp, dsrc = dest_pop(h0.get("destTerritory"), h0.get("destPopRange"))
        wc = WCOND.get(w.get("WarpCondition", 0), {})
        placements = [{"instanceId": x["instanceId"], "position": x["position"], "festival": False} for (_, _, x, _) in hs if x.get("instanceId") and x.get("position")]
        ti_warps.append({"warpRow": wrow, "name": w.get("Name") or None, "question": h0.get("question") or w.get("Question") or None, "subtype": h0.get("subtype") or "",
                         "sourceKind": kind, "sourceId": sid, "sourceName": x0.get("name"), "territoryId": t0, "placements": placements,
                         "festivalOnly": False, "destTerritoryId": h0.get("destTerritory"), "destPopRangeId": h0.get("destPopRange"),
                         "destPosition": dp["position"] if dp else None, "destYaw": dp["facing"] if dp else None, "destPositionSource": dsrc,
                         "gil": h0["condition"]["gil"], "requiredQuests": h0["condition"]["requiredQuests"], "completeParam": wc.get("CompleteParam", 1) if wc else 1,
                         "questReward": 0, "classLevel": h0["condition"]["classLevel"], "warpCondition": w.get("WarpCondition"), "logic": w.get("WarpLogic"),
                         "source": "data/original-client/npcs/%d.json handler (lane blk-npcs-dt)" % t0})
    held = {k[0] for k in warp_holders}
    unheld = [{"warpRow": rid, "destTerritory": w["TerritoryType"], "popRange": w["PopRange"], "question": w.get("Question") or None, "warpCondition": w["WarpCondition"],
               "conditionSuccessEvent": w.get("ConditionSuccessEvent") or None,
               "reason": "no ENpc/EObj handler of the blk-npcs-dt files names this Warp row (quest-script, event or festival entry): OPEN"}
              for rid, w in sorted(WARP.items()) if w["TerritoryType"] in bg_of and rid not in held]
    dump(out / "data/territories/travel-index-dt.json", {
        "schema": 1, "generated": GENERATED, "generatedBy": "tools/e27/xter_dt/build_xter_dt.py",
        "supplementTo": "data/territories/travel-index.json (TravelBook.Load shape: aetherytes[], warps[], telepo{}, grants[]; entries disjoint: Dawntrail/Endwalker territories)",
        "notes": ["aetherytes: kind aetheryte rows only (shards are in territories-supplement-dt.json aethernet); pops = Level0-3 PopRange ids resolved in the LGB markers.",
                  "warps: only Warp rows held by an ENpc/EObj of lane blk-npcs-dt; the rest are in unheldWarps (OPEN).",
                  "teleport fee: TravelBook.FeeRule (project rule) applies; telepo = TerritoryTypeTelepo X/Y of the sheet."],
        "aetherytes": ti_aeth, "warps": ti_warps, "telepo": telepo, "grants": [], "unheldWarps": unheld, "questScriptEntries": 0, "levelRowHolderEntries": 0})

    aethernet = {"aethernetGroups": {str(g): sorted(v) for g, v in sorted(groups.items())},
                 "members": [{k: x[k] for k in ("aetheryteId", "kind", "name", "territory", "aethernetGroup", "order", "invisible", "requiredQuest", "teleportListed")} for x in aeth_rows],
                 "tag": "client-sheet (Aetheryte); the group of a shard with an AethernetName plus its main aetheryte is one network (same reading as travel/aetherytes.json)"}
    lgb_all = {bg: lgb_sources(markers_dir, bg) for bg in sorted(bgs)}
    dump(out / "data/original-client/territories-supplement-dt.json", {
        "schema": "original-client-territories-supplement/1", "status": "engineering data; nothing run in a client; no pack is baked so nothing is served",
        "counts": {"territories": len(supp), "withExits": sum(1 for e in supp if e["exits"]["count"]), "fields": sum(1 for e in supp if e["intendedUse"]["id"] == 1),
                   "flyingPossible": sum(1 for e in supp if e["flight"]["flyingPossible"]), "aetheryteRows": len(aeth_rows)},
        "note": "keyed by TerritoryType id; same entry keys as data/original-client/territories-supplement.json plus aetherytes/flight. Territories 7.0-7.3 of lanes blk-npcs-dt / x-dt-1..3.",
        "lgbSources": lgb_all, "aethernet": aethernet, "territories": supp})
    dump(out / "data/original-client/travel/territories-dt.json", {"schema": 1, "kind": "territory-travel-flags", "status": "DATA ONLY",
         "supplementTo": "data/original-client/travel/territories.json (same row shape; Dawntrail ids are not in it)",
         "counts": {"territories": len(tflags), "mountAllowed": sum(t["mountAllowed"] for t in tflags)}, "territories": tflags})
    dump(out / "data/territories/served-index-dt.json", {
        "schema": 1, "generated": GENERATED, "generatedBy": "tools/e27/xter_dt/build_xter_dt.py",
        "description": "served-index.json entries (keyed by bg) for the bgs of the 7.0-7.3 territories, as tools/server/build_served_index.py would write them once the packs are baked. "
                       "served is null (no pack); servedIfBaked is the projected kind.",
        "sources": {"TerritoryType": "local TC sheet", "PlaceName": "local TC sheet"}, "territories": dict(sorted(served.items()))})

    for bg, d in sorted(MARK.items()):
        exits = []
        for e in d["markers"]["exits"]:
            n = e["nativeData"]
            dp = POP.get(n.get("DestInstanceId"))
            exits.append({"InstanceId": e["InstanceId"], "matrix": e["matrix"], "layer": e.get("layer"), "layerSets": e.get("layerSets"), "trigger": e.get("trigger"),
                          "destination": {"territoryType": n.get("TerritoryType"), "destInstanceId": n.get("DestInstanceId"), "returnInstanceId": n.get("ReturnInstanceId"),
                                          "exitType": n.get("ExitType"), "placeName": pn(TT.get(n.get("TerritoryType"), {}).get("Column9")) or None, "paired": dp is not None,
                                          "popRange": {"InstanceId": n.get("DestInstanceId"), "position": dp["position"], "matrix": dp["matrix"]} if dp else None}})
        dump(out / f"data/territories/dt-markers/{bg}.json", {
            "bg": bgs[bg]["bgDir"], "territoryTypes": bgs[bg]["ids"], "subset": ["exits", "popRanges", "aetherytes"],
            "note": "subset of state/conversion-cache/territories/<bg>/scene/markers.json (same keys); not a replacement of a full bake",
            "markers": {"exits": exits, "popRanges": [{"InstanceId": q["InstanceId"], "matrix": q["matrix"], "layer": q.get("layer"), "layerSets": q.get("layerSets"),
                                                        "position": [r3(x) for x in q["position"]]} for q in d["markers"]["popRanges"]],
                        "aetherytes": [{"InstanceId": q["InstanceId"], "BaseId": q["nativeData"]["ParentData"]["BaseId"], "position": [r3(x) for x in q["position"]]}
                                       for q in d["markers"]["aetherytes"]]},
            "lgbSources": lgb_all[bg]}, indent=None)

    mappy_all = rows_gz(pack, "mappy_actor_observations")
    hp_all = rows_gz(pack, "stats_monster_hp_context_groups_community")
    hunt = {r["bnpc_name_id"]: r for r in rows_gz(pack, "hunt_mark_catalog") if r["bnpc_name_id"]}
    spawn_counts = {}
    pair_terr, pair_lv = collections.defaultdict(set), collections.defaultdict(collections.Counter)
    for r in mappy_all:
        pair_terr[(r["bnpc_name_id"], r["bnpc_base_id"])].add(r["territory_id"])
        pair_lv[(r["bnpc_name_id"], r["bnpc_base_id"])][r["actor_level_raw"]] += 1

    def wrap(v, src, tier, **kw): return {"value": v, "source": src, "tier": tier, **kw}

    for t in FIELDS:
        bg = bg_of[t]
        mappy = [r for r in mappy_all if r["territory_id"] == t]
        drop = collections.Counter()
        kept, fate_rows = [], []
        for r in mappy:
            if r["fate_id"]:
                fate_rows.append(r)
                continue
            bad = set(r["quality_flags"]) & MAPPY_DROP_FLAGS
            if bad or r["duplicate_of"]:
                for f in (bad or {"duplicate_of"}):
                    drop[f] += 1
                continue
            kept.append(r)
        pairs = collections.defaultdict(list)
        for r in kept:
            pairs[(r["bnpc_name_id"], r["bnpc_base_id"])].append(r)
        hp_index = collections.defaultdict(list)
        for h in hp_all:
            if int(h["territory_id"]) == t and int(h["fate_id"]) == 0:
                hp_index[(int(h["bnpc_base_id"]), int(h["bnpc_name_id"]), int(h["level"]))].append(h)

        def hp_for(base, name, lvls):
            res, missing = [], []
            for lv in sorted(set(lvls)):
                g = hp_index.get((base, name, lv), [])
                if not g:
                    missing.append(lv)
                    continue
                dist = sorted({int(v) for x in g for v in json.loads(x["distinct_observed_max_hp"])})
                res.append({"level": lv, "distinctMaxHp": dist, "minMaxHp": min(dist), "maxMaxHp": max(dist), "records": sum(int(x["observation_record_count"]) for x in g),
                            "sourceFlags": sorted({f for x in g for f in json.loads(x["quality_flags"])})})
            return {"value": res or None, "levelsWithoutObservation": missing, "source": "stats_monster_hp_context_groups_community", "tier": "observation_cluster"}

        cluster_groups, anchor_groups, hunt_out, rejected, shared_out = [], [], [], [], []
        seq = 0
        for (nid, bid), rs in sorted(pairs.items(), key=lambda kv: (names.rows.get(kv[0][0], {}).get("Column0") or "", kv[0][1])):
            tc = names.rows.get(nid, {}).get("Column0")
            if not tc:
                rejected.append({"bnpcName": nid, "bnpcBase": bid, "rows": len(rs), "reason": "BNpcName row has no TC text in the installed sheet"})
                continue
            if bid not in bases.rows:
                rejected.append({"bnpcName": nid, "bnpcBase": bid, "tcName": tc, "rows": len(rs), "reason": "BNpcBase row missing in the installed sheet"})
                continue
            lv_count = collections.Counter(r["actor_level_raw"] for r in rs)
            total = len(rs)
            keep_lv = {lv for lv, c in lv_count.items() if c >= MIN_LEVEL_ROWS and c >= 0.05 * total} or {lv_count.most_common(1)[0][0]}
            noise = sorted(lv for lv in lv_count if lv not in keep_lv)
            use = [r for r in rs if r["actor_level_raw"] in keep_lv]
            common = {"bnpcBase": wrap(bid, "teamcraft_mappy_live", "observation_cluster", rowInTcSheet=True),
                      "bnpcName": {"id": wrap(nid, "teamcraft_mappy_live", "observation_cluster"), "tcName": wrap(tc, "tc_sheet:BNpcName", "client_sheet")},
                      "levelsObserved": sorted(lv_count), "levelsKept": sorted(keep_lv), "levelsDroppedAsNoise": noise, "rows": total}
            if nid in hunt:
                hunt_out.append({**common, "reason": f"in hunt_mark_catalog (rank {hunt[nid]['rank']}, {hunt[nid]['source_expansion']}); elite-hunt marks are not ambient",
                                 "huntSource": hunt[nid]["source_id"], "hp": hp_for(bid, nid, sorted(keep_lv))})
                continue
            shared = None
            k_ = (nid, bid)
            n_lv = sum(1 for c in pair_lv[k_].values() if c >= 2)
            if len(pair_terr[k_]) >= SHARED_MIN_TERRITORIES or n_lv >= SHARED_MIN_LEVELS:
                shared = {"reason": f"shared actor, not a field monster: the pair is observed in {len(pair_terr[k_])} territories and at {n_lv} levels (>= 2 rows each); "
                                    f"rule: >= {SHARED_MIN_TERRITORIES} territories or >= {SHARED_MIN_LEVELS} levels (implementation_choice)",
                          "territories": sorted(pair_terr[k_]), "levelsWithTwoRows": n_lv}
                shared_out.append({**common, **shared})
            clusters = []
            for p in sorted(use, key=lambda q: (round(q["world_x"], 1), round(q["world_z"], 1), q["world_y"])):
                pos = [p["world_x"], p["world_y"], p["world_z"]]
                best, bd = None, CLUSTER_RADIUS_M
                for c in clusters:
                    dd = math.dist(c["centroid"], pos)
                    if dd <= bd:
                        best, bd = c, dd
                if best is None:
                    clusters.append({"members": [p], "centroid": list(pos)})
                else:
                    best["members"].append(p)
                    n = len(best["members"])
                    best["centroid"] = [sum(m_[k] for m_ in best["members"]) / n for k in ("world_x", "world_y", "world_z")]
            clusters.sort(key=lambda c: (-len(c["members"]), round(c["centroid"][0], 3), round(c["centroid"][2], 3)))
            cl_out, pts = [], []
            for i, c in enumerate(clusters):
                mem = c["members"]
                cen = c["centroid"]
                rad = max(math.dist(cen, [m_["world_x"], m_["world_y"], m_["world_z"]]) for m_ in mem)
                lvl_mode = collections.Counter(m_["actor_level_raw"] for m_ in mem).most_common(1)[0][0]
                cid = f"obs:{t}:{bid}:{nid}:{i}"
                cl_out.append({"clusterId": cid, "centroid": [r4(v) for v in cen], "members": len(mem), "memberRadiusM": round(rad, 2),
                               "levels": sorted({m_["actor_level_raw"] for m_ in mem}), "observationIds": [m_["observation_id"] for m_ in mem][:50]})
                if len(mem) >= MIN_CLUSTER_MEMBERS and shared is None:
                    seq += 1
                    wander = int(round(min(max(rad, MIN_WANDER_M), MAX_WANDER_M)))
                    pts.append({"instanceId": SYNTH_ID_BASE + (t - 1000) * 10000 + seq, "position": [r4(v) for v in cen], "rotationRad": 0.0, "level": lvl_mode,
                                "layer": "OBS_ANCHOR", "layerGroupId": None, "wanderingRangeRaw": wander, "popIntervalRaw": DEFAULT_RESPAWN_S, "nonpopRaw": 0,
                                "invalidRepopRaw": None, "horizontalPopRangeRaw": None,
                                "aggroRaw": {"activeType": 1, "sense": [], "senseRange": [], "senseRangeRate": [], "senseTerritoryRange": 0},
                                "moveAiRaw": None, "normalAiRaw": None, "behaviorTerritoryRangeRaw": None, "serverPathId": 0, "linkRaw": None, "dropItemRaw": None,
                                "qualityFlags": ["observation_anchor", "synthetic_instance_id", "aggro_unknown_passive_assumed"], "sourceRow": cid, "clusterId": cid,
                                "clusterMembers": len(mem)})
            cluster_groups.append({"groupKey": f"obs:{t}:{nid}:{bid}", **common, "clusters": cl_out,
                                   "wanderRadiusM": wrap(None, "teamcraft_mappy_live", "observation_cluster", note="no source"),
                                   "respawnSeconds": wrap(None, "teamcraft_mappy_live", "observation_cluster", note="no source"),
                                   "aggro": wrap(None, "teamcraft_mappy_live", "observation_cluster", note="no source"),
                                   "hp": hp_for(bid, nid, sorted(keep_lv)), "note": "Observed positions only; not spawn anchors (Mappy records actors seen in view).",
                                   **({"anchorWithheld": shared} if shared else {})})
            if pts:
                lvls = sorted({p_["level"] for p_ in pts})
                anchor_groups.append({
                    "groupKey": f"{t}.observed.{nid}.{bid}", "bnpcBase": wrap(bid, "teamcraft_mappy_live", "observation_cluster", rowInTcSheet=True),
                    "bnpcName": {"id": wrap(nid, "teamcraft_mappy_live", "observation_cluster"), "tcName": wrap(tc, "tc_sheet:BNpcName", "client_sheet")},
                    "levelRange": wrap([lvls[0], lvls[-1]], "teamcraft_mappy_live", "observation_cluster"), "count": len(pts), "layers": ["OBS_ANCHOR"],
                    "interpreted": {"respawnSeconds": {"byRawValue": {str(DEFAULT_RESPAWN_S): len(pts)}, "tier": "implementation_choice", "rule": "no source: project default 30 s (the common ARR raw value)"},
                                    "wanderRadiusM": {"byRawValue": dict(collections.Counter(str(p_["wanderingRangeRaw"]) for p_ in pts)), "tier": "implementation_choice",
                                                      "rule": f"cluster member radius clamped to [{MIN_WANDER_M},{MAX_WANDER_M}] m"},
                                    "aggro": {"byAssumedValue": {"passive": len(pts)}, "tier": "implementation_choice",
                                              "rule": "aggro of Dawntrail field monsters is not in any local source: passive assumed (OPEN)"}},
                    "points": pts, "hp": hp_for(bid, nid, sorted(keep_lv)),
                    "observedInMappy": {"rows": total, "levels": sorted(lv_count), "source": "teamcraft_mappy_live", "tier": "observation_cluster"}})
        lv9 = [{"levelRowId": k, "bnpcBase": wrap(v["Object"], "tc_sheet:Level", "client_layout"), "position": [r4(v["X"]), r4(v["Y"]), r4(v["Z"])], "radius": v["Radius"],
                "yaw": v["Yaw"], "mapId": v["Map"], "eventIdRaw": v["EventId"], "bnpcName": {"id": None, "note": "Level rows carry no BNpcName"}}
               for k, v in sorted(LEVEL.items()) if v["Territory"] == t and v["Type"] == 9]
        fate_pairs = collections.Counter((r["fate_id"], r["bnpc_name_id"], r["name_tw"]) for r in fate_rows)
        doc = {
            "schemaVersion": 1, "tool": TOOL, "generated": GENERATED,
            "territory": {"territoryType": t, "bg": bg, "placeNameId": TT[t].get("Column9"), "placeName": pn(TT[t].get("Column9")),
                          "collisionBounds": None, "collisionBoundsSource": "GAP: no collision pack baked for this bg"},
            "status": "candidate-data; observation-only; nothing is official; runtime_ready=false",
            "clientLayoutFinding": {"battleNpcObjectsInLevelLgb": 0,
                                    "summary": "SceneBridge --full-markers of planevent.lgb and planmap.lgb lists no BattleNPC marker for this bg (MEASURED, builder markers); ambient placement "
                                               "therefore has no client-layout source. The pack holds no Sapphire legacy rows for Dawntrail ids. Positions come from Mappy observations only.",
                                    "audit": "tools/e27/xter_dt/check_xter_dt.py"},
            "sources": {"teamcraft_mappy_live": {"url": "https://us-central1-ffxivteamcraft.cloudfunctions.net/getMappyData",
                                                "sha256": "ffb89268c7ef502668086c2d1f01db53cd55669da87a215cdda1178cbfda04e5",
                                                "scope": "community observations; no version or time; positions are where actors were seen"},
                        "tc_sheet:Level": {"sheet": "Level (TC installed exd), Type 9 rows"}, "tc_sheet": {"BNpcName": "installed TC exd Column0", "BNpcBase": "installed TC exd"},
                        "pack": {"summarySha256": sha(pack / "summary.json")}},
            "fieldProvenance": {
                "candidateClusters[]": {"source": "teamcraft_mappy_live", "tier": "observation_cluster",
                                        "note": f"Greedy leader clusters (radius {CLUSTER_RADIUS_M} m, implementation_choice) of observed actor positions. Not spawn anchors."},
                "observedAnchors[]": {"source": "teamcraft_mappy_live", "tier": "observation_cluster",
                                      "note": f"One point per cluster with >= {MIN_CLUSTER_MEMBERS} members at its centroid; synthetic instance ids {SYNTH_ID_BASE}+; respawn/wander/aggro are "
                                              "implementation_choice. Moved into ambient[] only by tools/e27/xter_dt/promote_observed.py (HOOKS.md)."},
                "separate.levelSheet[]": {"source": "tc_sheet:Level", "tier": "client_layout",
                                          "note": "Level rows of Type 9 (quest/event placements, Object = BNpcBase); never used to raise an ambient entry."}},
            "ambient": [], "observedAnchors": anchor_groups, "candidateClusters": cluster_groups,
            "separate": {"legacyFate": [], "legacyQuest": [], "legacyGuard": [], "legacyTrainingDummy": [], "legacyOther": [], "ambientWithoutBnpcNameBinding": [], "observedPairsOnlyInSapphireNonAmbient": [], "sharedActorPairs": shared_out,
                         "levelSheet": lv9, "observedHuntMarks": hunt_out,
                         "observedFateRows": [{"fateId": f, "bnpcName": n, "nameTw": nm, "rows": c} for (f, n, nm), c in sorted(fate_pairs.items(), key=lambda kv: (kv[0][0], kv[0][1] or 0))],
                         "rejectedPairs": rejected, "droppedRows": dict(drop)},
            "counts": {"ambientGroups": 0, "ambientPoints": 0, "observedAnchorGroups": len(anchor_groups), "observedAnchorPoints": sum(g["count"] for g in anchor_groups),
                       "candidateClusterGroups": len(cluster_groups), "candidateClusters": sum(len(g["clusters"]) for g in cluster_groups),
                       "tiers": {"legacy_layout_candidate": 0, "observation_cluster": len(cluster_groups), "client_layout": len(lv9),
                                 "implementation_choice": "interpreted values inside observedAnchors[].interpreted only"},
                       "separate": {"legacyFate": 0, "legacyQuest": 0, "legacyGuard": 0, "legacyTrainingDummy": 0, "legacyOther": 0, "levelSheet": len(lv9),
                                    "observedHuntMarks": len(hunt_out), "sharedActorPairs": len(shared_out), "observedFateRows": len(fate_rows), "rejectedPairs": len(rejected)}}}
        dump(out / f"data/original-client/spawns/{t}.json", doc)
        spawn_counts[t] = doc["counts"]
    summary = {"tool": TOOL, "territories": len(supp), "bgs": len(bgs), "zoneLines": sum(len(v) for v in zl_by_t.values()), "aetheryteRows": len(aeth_rows),
               "warps": len(ti_warps), "unheldWarps": len(unheld), "spawns": spawn_counts}
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
