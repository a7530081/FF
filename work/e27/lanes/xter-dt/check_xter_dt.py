"""Checker of lane xter-dt (Dawntrail 7.0-7.3 territory data).

  python -I -B -X utf8 check_xter_dt.py [--tree DIR] [--repo ROOT] [--markers DIR] [--selftest]

--tree     directory holding the lane files at their repo paths (default: --repo, i.e. after the patch is applied)
--repo     the real repository (read-only: TC sheets tools, world evidence pack, existing data used as exemplars)
--markers  optional bg marker cache (<bg>/scene/markers.json); when given, the dt-markers files are compared with it
--selftest plants mistakes into a temp copy of the lane files and requires each to be reported

Checks (each failure is one line starting FAIL):
  territory set = the 43 ids of lanes blk-npcs-dt / x-dt-1..3 (the three x-dt lane tables are re-read when present);
  per territory: bg/place/map/aetheryte/intended use/ExVersion/BGM/weather/fixed time re-read from the TC sheets; weather equals weather-rates.json and the WeatherRate sheet;
  flight block equals flight.json; mount/flight flags equal TerritoryType; served-index-dt follows the build_served_index.py rule and has the key set of a 2.0 entry;
  zone lines: every ExitRange of dt-markers has a destination; paired destination PopRange exists in the markers of the destination bg, matrix translation = position; cross-check with
  lane blk-npcs-dt zone-lines-dt.json / aetherytes-dt.json when available; aetherytes: every Aetheryte sheet row of these territories is present (Level0-3 ids resolved);
  travel-index-dt has the key set TravelBook.Load reads, ids disjoint from travel-index.json, warp destination PopRange resolves and its Warp row names the same territory;
  spawns: BNpcName text = installed sheet Column0, BNpcBase row exists, unique instance/cluster ids, tiers, no 'official', ambient empty, anchors carry every key ReadDatasetSpawns reads,
  every cluster observation id exists in the pack with the same territory/name/base, Level type 9 rows equal the sheet, key parity with data/original-client/spawns/134.json.
"""
from __future__ import annotations

import argparse, collections, copy, gzip, json, math, shutil, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
UNION = [962, 987, 1167, 1170, 1171, 1185, 1186, 1187, 1188, 1189, 1190, 1191, 1192, 1193, 1194, 1195, 1198, 1199, 1200, 1202, 1206,
         1207, 1208, 1210, 1211, 1212, 1213, 1219, 1220, 1221, 1222, 1242, 1244, 1254, 1266, 1268, 1270, 1274, 1275, 1292, 1295, 1299, 1312]
FIELDS = [1187, 1188, 1189, 1190, 1191, 1192]
TIERS = {"client_layout", "legacy_layout_candidate", "observation_cluster", "implementation_choice", "client_sheet"}
FILES = ["data/original-client/territories-supplement-dt.json", "data/original-client/travel/territories-dt.json", "data/territories/served-index-dt.json",
         "data/territories/travel-index-dt.json"] + [f"data/original-client/spawns/{t}.json" for t in FIELDS]
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
PACK_REL = "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence"
SERVED_KEYS_2_0 = {"territoryId", "canonicalSource", "intendedUse", "bgPath", "placeName", "city", "served", "notServedReason", "siblings", "siblingUses", "collision", "markers",
                   "spawns", "music", "transports", "npcs", "npcAppearance", "unbuiltSheetRow"}
WARP_KEYS = {"warpRow", "name", "question", "subtype", "sourceKind", "sourceId", "sourceName", "territoryId", "placements", "festivalOnly", "destTerritoryId", "destPopRangeId",
             "destPosition", "destYaw", "gil", "requiredQuests", "completeParam", "classLevel", "source"}
POINT_KEYS = {"instanceId", "position", "rotationRad", "level", "aggroRaw", "popIntervalRaw", "wanderingRangeRaw", "serverPathId"}
AGGRO_KEYS = {"activeType", "sense", "senseRange", "senseTerritoryRange"}


def load(p): return json.loads(Path(p).read_text("utf-8"))


def walk(node, path=""):
    if isinstance(node, dict):
        yield path, node
        for k, v in node.items():
            yield from walk(v, f"{path}/{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk(v, f"{path}[{i}]")


def run(tree: Path, repo: Path, markers: Path | None, lane: Path | None, quiet=False):
    fails = []
    notes = []

    def fail(m): fails.append(m)
    sys.path.insert(0, str(repo / "tools/job_audit"))
    from local_excel import read_sheet
    import tempfile as _t
    tmp = Path(_t.mkdtemp(prefix="xterchk_"))
    src = (repo / "tools/original-client/travel/_sheets.py").read_text("utf-8")
    src = src.replace('EXPANDED = ROOT / "work" / "lane-travel" / "build" / "schemas_expanded"', f"EXPANDED = Path({str(tmp / 'se')!r})").replace('ROOT = Path("D:/Download/remake")', f"ROOT = Path({str(repo)!r})")
    (tmp / "_sheets_c.py").write_text(src, "utf-8")
    sys.path.insert(0, str(tmp))
    import _sheets_c as S
    TT = S.read("TerritoryType", named=False).rows
    PN = S.read("PlaceName").rows
    AE = S.read("Aetheryte").rows
    TELEPO = S.read("TerritoryTypeTelepo").rows
    LEVEL = S.read("Level").rows
    WR = S.read("WeatherRate").rows
    WARP = S.read("Warp").rows
    pn = lambda i: PN.get(i, {}).get("Name", "") if i else ""
    names = read_sheet(EXD, "BNpcName", source_columns={0})
    bases = read_sheet(EXD, "BNpcBase")

    for f in FILES:
        if not (tree / f).exists():
            fail(f"missing file {f}")
    if fails:
        return fails, notes
    supp = load(tree / FILES[0])
    flags = load(tree / FILES[1])
    served = load(tree / FILES[2])
    tix = load(tree / FILES[3])
    ents = {e["territory"]: e for e in supp["territories"]}

    # --- territory set
    if sorted(ents) != sorted(UNION):
        fail(f"territory set differs from the 43 ids: missing {sorted(set(UNION) - set(ents))} extra {sorted(set(ents) - set(UNION))}")
    if lane is not None:
        tpy = lane / "blk-npcs-dt/territories.py"
        if tpy.exists():
            ns = {}
            txt = tpy.read_text("utf-8")
            start = txt.index("UNION = [")
            exec(txt[start:txt.index("]", start) + 1], ns)
            if sorted(ns["UNION"]) != sorted(UNION):
                fail("UNION differs from lane blk-npcs-dt territories.py")
            else:
                notes.append("UNION equals lane blk-npcs-dt territories.py")
        import re
        for name, rel in (("x-dt-1", "x-dt-1/STATUS.md"), ("x-dt-2", "x-dt-2/territories.md"), ("x-dt-3", "x-dt-3/STATUS.md")):
            p = lane / rel
            if p.exists():
                txt = p.read_text("utf-8", errors="replace")
                ids = {int(m) for m in re.findall(r"(?<![\d])(1[0-3]\d\d|962|987)(?![\d])", txt)} & set(range(962, 1330))
                # ids named in the lane table that this lane does not carry (informational: they may be quest ids' neighbours)
                missing = sorted(i for i in ids if i in TT and TT[i].get("Column22", 0) == 5 and TT[i].get("Column1") and i not in ents and TT[i].get("Column19", 0) in (0, 1, 3, 10, 15, 29))
                notes.append(f"{name} {rel}: {len(ids)} numeric ids read; Dawntrail territory ids found there and not in this lane: {missing}")

    # --- per territory sheet re-read
    wfile = load(repo / "data/original-client/weather/weather-rates.json")["territories"]
    flight = load(repo / "data/original-client/travel/flight.json")
    comp = {c["compFlgSetRow"]: c for c in flight["compFlgSets"]}
    tf = {r["territory"]: r for r in flags["territories"]}
    for t in UNION:
        e, r = ents.get(t), TT.get(t)
        if e is None or r is None:
            continue
        pre = f"{t}"
        if e["territoryName"] != r.get("Column0") or e["bgPath"] != r.get("Column1"):
            fail(f"{pre}: name/bgPath differs from TerritoryType")
        if e["placeName"]["id"] != r.get("Column9", 0) or e["placeName"]["name"] != pn(r.get("Column9")) or not e["placeName"]["name"]:
            fail(f"{pre}: placeName differs from sheet")
        for key, col in (("map", "Column10"), ("aetheryteRow", "Column5")):
            if e[key]["id"] != r.get(col, 0):
                fail(f"{pre}: {key} differs")
        if e["intendedUse"]["id"] != r.get("Column19", 0) or e["exVersion"]["id"] != r.get("Column22", 0) or e["music"]["bgmId"] != r.get("Column12", 0):
            fail(f"{pre}: intendedUse/exVersion/bgm differs")
        if e["exVersion"]["id"] != 5 and t not in (962, 987):
            fail(f"{pre}: ExVersion {e['exVersion']['id']} is not Dawntrail")
        if e["fixedTime"]["value"] != r.get("Column6", -1):
            fail(f"{pre}: fixedTime differs")
        w = WR.get(r.get("Column20", 0), {})
        ent_w = [[w[f"Weather{i}"], w[f"Rate{i}"]] for i in range(8) if w.get(f"Rate{i}")]
        run_ = 0
        cum = []
        for wid, rate in ent_w:
            run_ += rate
            cum.append([wid, run_])
        if [[x[0], x[1]] for x in e["weather"]["cumulative"]] != cum or e["weather"]["weatherRateId"] != r.get("Column20", 0):
            fail(f"{pre}: weather differs from the WeatherRate sheet")
        ex = wfile.get(str(t))
        if ex is None or [[x[0], x[1]] for x in ex["entries"]] != cum or ex["weatherRate"] != r.get("Column20", 0):
            fail(f"{pre}: weather differs from data/original-client/weather/weather-rates.json")
        fl = e["flight"]
        c = comp.get(r.get("Column25", 0))
        if fl["aetherCurrentCompFlgSet"] != r.get("Column25", 0) or fl["currents"] != (len(c["currents"]) if c else 0) or fl["mountAllowed"] != bool(r.get("Column33", False)):
            fail(f"{pre}: flight block differs from TerritoryType/flight.json")
        want_fly = bool(r.get("Column25", 0) and r.get("Column33", False) and c and c["territory"] == t)
        if fl["flyingPossible"] != want_fly or tf[t]["flyingAllowed"] != want_fly or tf[t]["mountAllowed"] != bool(r.get("Column33", False)):
            fail(f"{pre}: flyingPossible/mountAllowed rule not respected")
        if e["intendedUse"]["id"] == 1 and not want_fly:
            fail(f"{pre}: overworld field without a flight set")
        if r.get("Column25", 0) and (not c or c["territory"] != t):
            fail(f"{pre}: AetherCurrentCompFlgSet {r.get('Column25')} does not name this territory in flight.json")
        if e["weather"]["entries"] and any(not x["name"] for x in e["weather"]["entries"]):
            fail(f"{pre}: weather entry without name")

    # --- served-index-dt
    exemplar = load(repo / "data/territories/served-index.json")["territories"]["f1f1"]
    if not SERVED_KEYS_2_0 <= set(exemplar):
        fail("internal: exemplar key set changed")
    bg_ids = collections.defaultdict(list)
    path_of = {v["bgPath"].split("/level/")[0]: v["bg"] for v in supp["territories"]}
    for k, v in TT.items():
        pth = v.get("Column1", "").split("/level/")[0]
        if pth in path_of:
            bg_ids[path_of[pth]].append(k)
    for bg, s in served["territories"].items():
        if not SERVED_KEYS_2_0 <= set(s):
            fail(f"served-index-dt {bg}: key set misses {sorted(SERVED_KEYS_2_0 - set(s))}")
        if s["served"] is not None or s["collision"] or s["markers"]:
            fail(f"served-index-dt {bg}: claims a baked pack (served/collision/markers must be false until baked)")
        if sorted(s["siblings"]) != sorted(bg_ids[bg]):
            fail(f"served-index-dt {bg}: siblings {s['siblings']} differ from the TerritoryType rows {sorted(bg_ids[bg])}")
        uses = {k: TT[k].get("Column19", 0) for k in s["siblings"]}
        want = next((k for u in (0, 1) for k in s["siblings"] if uses[k] == u), s["siblings"][0])
        if s["territoryId"] != want:
            fail(f"served-index-dt {bg}: canonical {s['territoryId']} != {want}")
        cu = uses[want]
        wk = None if bg.endswith("fa") else "town" if cu == 0 else "field" if cu == 1 else "indoor" if ("/evt/" in s["bgPath"] or "/twn/" in s["bgPath"]) else None
        if s["servedIfBaked"] != wk:
            fail(f"served-index-dt {bg}: servedIfBaked {s['servedIfBaked']} != rule {wk}")
        if s["placeName"] != pn(TT[want].get("Column9")):
            fail(f"served-index-dt {bg}: placeName")
    if {e["bg"] for e in supp["territories"]} != set(served["territories"]):
        fail("served-index-dt bg set differs from the territory entries")

    # --- markers-lite and zone lines
    mk = {}
    for bg in served["territories"]:
        p = tree / f"data/territories/dt-markers/{bg}.json"
        if not p.exists():
            fail(f"missing dt-markers/{bg}.json")
            continue
        mk[bg] = load(p)
    pops = {}
    for bg, d in mk.items():
        for q in d["markers"]["popRanges"]:
            if len(q["matrix"]) != 16 or q["position"] != [round(x, 3) for x in q["matrix"][12:15]]:
                fail(f"{bg}: popRange {q['InstanceId']} matrix/position mismatch")
            if q["InstanceId"] in pops:
                fail(f"popRange {q['InstanceId']} duplicated across bgs")
            pops[q["InstanceId"]] = (bg, q)
        for x in d["markers"]["exits"]:
            if len(x["matrix"]) != 16 or not isinstance(x["destination"]["territoryType"], int):
                fail(f"{bg}: exit {x['InstanceId']} not in ReadMap shape")
            dp = x["destination"]["popRange"]
            if x["destination"]["paired"] != (dp is not None):
                fail(f"{bg}: exit {x['InstanceId']} paired flag")
            if dp is not None:
                if dp["InstanceId"] not in pops and not any(dp["InstanceId"] == q["InstanceId"] for d2 in mk.values() for q in d2["markers"]["popRanges"]):
                    fail(f"{bg}: exit {x['InstanceId']} destination PopRange {dp['InstanceId']} not in any dt-markers file")
            elif x["destination"]["exitType"] == 1:
                fail(f"{bg}: zone exit {x['InstanceId']} has no paired destination PopRange")
            if x["destination"]["exitType"] == 1:
                dt_ = x["destination"]["territoryType"]
                if dt_ not in TT or not pn(TT[dt_].get("Column9")):
                    fail(f"{bg}: exit {x['InstanceId']} destination territory {dt_} has no place name")
        if markers is not None:
            full = load(markers / bg / "scene/markers.json")["markers"]
            if sorted(q["InstanceId"] for q in full["popRanges"]) != sorted(q["InstanceId"] for q in d["markers"]["popRanges"]) or \
                    sorted(q["InstanceId"] for q in full["exits"]) != sorted(q["InstanceId"] for q in d["markers"]["exits"]):
                fail(f"{bg}: dt-markers differs from the marker cache")
        if not d.get("lgbSources") or any(len(v.get("sha256", "")) != 64 for v in d["lgbSources"].values()):
            fail(f"{bg}: lgb source sha256 missing")
    n_exits = sum(len(d["markers"]["exits"]) for d in mk.values())
    n_ent_exits = sum(e["exits"]["count"] for e in supp["territories"])
    if n_exits != n_ent_exits:
        fail(f"exit count {n_exits} in dt-markers != {n_ent_exits} in the territory entries")
    notes.append(f"{n_exits} exits, {len(pops)} PopRanges in {len(mk)} bgs")
    mk_exit = {x["InstanceId"]: x for d in mk.values() for x in d["markers"]["exits"]}
    for e in supp["territories"]:
        for z in e["exits"]["items"]:
            mx = mk_exit.get(z["exitInstanceId"])
            if mx is None or mx["destination"]["destInstanceId"] != z["destInstanceId"] or mx["destination"]["territoryType"] != z["destTerritory"]:
                fail(f"{e['territory']}: exit {z['exitInstanceId']} differs from dt-markers")
            if z["exitType"] == 1 and not z["paired"]:
                fail(f"{e['territory']}: exit {z['exitInstanceId']} to {z['destTerritory']} unpaired")
            if z["destPosition"] and z["destInstanceId"] in pops and pops[z["destInstanceId"]][1]["position"] != z["destPosition"]:
                fail(f"{e['territory']}: exit {z['exitInstanceId']} destPosition differs from the PopRange")

    # cross-check with lane blk-npcs-dt supplements (applied tree or the lane patch's files)
    blk = None
    for cand in (tree, repo):
        p = cand / "data/original-client/travel/zone-lines-dt.json"
        if p.exists():
            blk = cand
            break
    if blk is not None:
        zl = load(blk / "data/original-client/travel/zone-lines-dt.json")["zoneLines"]
        mine = {z["exitInstanceId"]: z for e in supp["territories"] for z in e["exits"]["items"]}
        theirs = {z["exitInstanceId"]: z for z in zl}
        if set(mine) != set(theirs):
            fail(f"zone lines differ from blk-npcs-dt: only mine {sorted(set(mine) - set(theirs))} only theirs {sorted(set(theirs) - set(mine))}")
        for k in set(mine) & set(theirs):
            for f in ("destTerritory", "destInstanceId", "destPosition", "exitType", "position"):
                if mine[k][f] != theirs[k][f]:
                    fail(f"zone line {k}: {f} differs from blk-npcs-dt")
        ae = {a["aetheryteId"]: a for a in load(blk / "data/original-client/travel/aetherytes-dt.json")["aetherytes"]}
        mine_a = {m["aetheryteId"] for e in supp["territories"] for m in e["aetherytes"]["items"]}
        if set(ae) != mine_a:
            fail(f"aetheryte rows differ from blk-npcs-dt: only mine {sorted(mine_a - set(ae))} only theirs {sorted(set(ae) - mine_a)}")
        notes.append(f"cross-checked {len(theirs)} zone lines and {len(ae)} aetheryte rows with blk-npcs-dt files in {blk}")
    else:
        notes.append("blk-npcs-dt supplements not in tree/repo: cross-check skipped")

    # --- aetherytes / aethernet vs sheet
    sheet_rows = {rid: r for rid, r in AE.items() if r["Territory"] in UNION and pn(r["PlaceName"]) not in ("公會房屋", "個人房屋")}
    in_files = {m["aetheryteId"]: m for e in supp["territories"] for m in e["aetherytes"]["items"]}
    if set(sheet_rows) != set(in_files):
        fail(f"Aetheryte rows differ from the sheet: missing {sorted(set(sheet_rows) - set(in_files))} extra {sorted(set(in_files) - set(sheet_rows))}")
    for m in aeth_members(supp):
        r = AE.get(m["aetheryteId"])
        if r is None or r["Territory"] != m["territory"] or (m["name"] != (pn(r["PlaceName"]) or pn(r["AethernetName"]))):
            fail(f"aethernet member {m['aetheryteId']} differs from the sheet")
    ti_ids = {a["aetheryteId"] for a in tix["aetherytes"]}
    want_main = {rid for rid, r in sheet_rows.items() if r["IsAetheryte"]}
    if ti_ids != want_main:
        fail(f"travel-index-dt aetherytes {sorted(ti_ids ^ want_main)} differ from sheet IsAetheryte rows")
    ex_ti = load(repo / "data/territories/travel-index.json")
    main_by_id = {a["aetheryteId"]: a for a in ex_ti["aetherytes"]}
    mine_by_id = {a["aetheryteId"]: a for a in tix["aetherytes"]}
    for i_ in ti_ids & set(main_by_id):
        if main_by_id[i_] != mine_by_id[i_]:      # identical entries are what hook 1 leaves in the main file
            fail(f"travel-index-dt aetheryte {i_} overlaps travel-index.json with different content")
    ex_a = ex_ti["aetherytes"][0]
    for a in tix["aetherytes"]:
        if not set(ex_a) <= set(a):
            fail(f"aetheryte {a['aetheryteId']}: key set lacks {sorted(set(ex_a) - set(a))}")
        r = AE[a["aetheryteId"]]
        want_pops = [r[f"Level{k}"] for k in range(4) if r[f"Level{k}"]]
        if [p["popRangeId"] for p in a["pops"]] != want_pops:
            fail(f"aetheryte {a['aetheryteId']}: pops {[p['popRangeId'] for p in a['pops']]} != Level0-3 {want_pops}")
        for p in a["pops"]:
            if p["popRangeId"] not in pops or pops[p["popRangeId"]][1]["position"] != p["position"]:
                fail(f"aetheryte {a['aetheryteId']}: pop {p['popRangeId']} not in dt-markers or position differs")
        if a["territoryId"] != r["Territory"]:
            fail(f"aetheryte {a['aetheryteId']}: territory")
        if not a["marker"]:
            fail(f"aetheryte {a['aetheryteId']}: no crystal marker position")
    for t, v in tix["telepo"].items():
        if TELEPO[int(t)]["X"] != v["x"] or TELEPO[int(t)]["Y"] != v["y"]:
            fail(f"telepo {t} differs from TerritoryTypeTelepo")
    seen_src = collections.Counter()
    ext_pops = {}
    for w in tix["warps"]:
        seen_src[(w["warpRow"], w["sourceKind"], w["sourceId"])] += 1
        if not WARP_KEYS <= set(w):
            fail(f"warp {w['warpRow']}: key set lacks {sorted(WARP_KEYS - set(w))}")
        wr = WARP.get(w["warpRow"])
        if wr is None or wr["TerritoryType"] != w["destTerritoryId"] or wr["PopRange"] != w["destPopRangeId"]:
            fail(f"warp {w['warpRow']}: destination differs from the Warp sheet")
        if not w["placements"] or w["sourceId"] is None:
            fail(f"warp {w['warpRow']}: no placement or source id")
        dt_ = w["destTerritoryId"]
        if w["destPopRangeId"] in pops:
            if pops[w["destPopRangeId"]][1]["position"] != w["destPosition"]:
                fail(f"warp {w['warpRow']}: destPosition differs from the PopRange")
        elif dt_ in UNION:
            fail(f"warp {w['warpRow']}: destination {dt_} is in the lane set but PopRange {w['destPopRangeId']} is in no dt-markers file")
        else:
            bgn = TT.get(dt_, {}).get("Column1", "").split("/level/")[0].rsplit("/", 1)[-1]
            mp = repo / "state/conversion-cache/territories" / bgn / "scene/markers.json"
            if bgn not in ext_pops:
                ext_pops[bgn] = {q["InstanceId"]: [round(x, 3) for x in q["position"]] for q in load(mp)["markers"]["popRanges"]} if mp.exists() else {}
            want = ext_pops[bgn].get(w["destPopRangeId"])
            if want != w["destPosition"]:
                fail(f"warp {w['warpRow']}: destination {dt_} PopRange {w['destPopRangeId']}: file {w['destPosition']} != baked pack {want}")
    for k, n in seen_src.items():
        if n > 1:
            fail(f"warp {k}: more than one entry for the same source")
    resolved = sum(1 for w in tix["warps"] if w["destPosition"])
    notes.append(f"warps {len(tix['warps'])}: {resolved} with destination position, {len(tix['warps']) - resolved} unresolved (destination bg not in the lane set and not baked)")
    held = {w["warpRow"] for w in tix["warps"]} | {u["warpRow"] for u in tix["unheldWarps"]}
    sheet_w = {rid for rid, w in WARP.items() if w["TerritoryType"] in UNION}
    if not sheet_w <= held:
        fail(f"Warp sheet rows of these territories neither held nor listed as unheld: {sorted(sheet_w - held)}")
    for w in tix["warps"]:
        if w["territoryId"] not in UNION:
            fail(f"warp {w['warpRow']}: source territory {w['territoryId']} is not in the lane set")

    # --- entry audit: how each served-capable territory is reached
    audit = []
    for t in UNION:
        e = ents[t]
        use = e["intendedUse"]["id"]
        if use not in (0, 1):
            continue
        entries_in = [z for e2 in supp["territories"] for z in e2["exits"]["items"] if z["destTerritory"] == t and z["exitType"] == 1]
        warp_in = [w for w in tix["warps"] if w["destTerritoryId"] == t]
        unheld_in = [u for u in tix["unheldWarps"] if u["destTerritory"] == t]
        aeth = e["aetherytes"]["items"]
        if not (entries_in or warp_in or unheld_in or aeth):
            fail(f"{t}: no way in (no zone line, warp or aetheryte) recorded")
        if use == 1 and not any(a["kind"] == "aetheryte" for a in aeth):
            fail(f"{t}: field without an aetheryte row")
        audit.append(f"{t} {e['placeName']['name']}: zoneLinesOut={e['exits']['count']} zoneLinesIn={len(entries_in)} aetherytes={sum(1 for a in aeth if a['kind'] == 'aetheryte')} shards={sum(1 for a in aeth if a['kind'] != 'aetheryte')} warpsIn={len(warp_in)}+{len(unheld_in)}unheld")
    notes.extend(audit)

    # --- spawns
    pack = repo / PACK_REL
    mappy = {}
    pair_terr, pair_lv = collections.defaultdict(set), collections.defaultdict(collections.Counter)
    with gzip.open(pack / "tables/mappy_actor_observations.jsonl.gz", "rt", encoding="utf-8") as h:
        for l in h:
            r = json.loads(l)
            pair_terr[(r["bnpc_name_id"], r["bnpc_base_id"])].add(r["territory_id"])
            pair_lv[(r["bnpc_name_id"], r["bnpc_base_id"])][r["actor_level_raw"]] += 1
            if r["territory_id"] in FIELDS:
                mappy[r["observation_id"]] = r
    ref = load(repo / "data/original-client/spawns/134.json")
    for t in FIELDS:
        d = load(tree / f"data/original-client/spawns/{t}.json")
        if not set(ref) <= set(d):
            fail(f"spawns {t}: top-level keys lack {sorted(set(ref) - set(d))}")
        if set(ref["separate"]) - set(d["separate"]):
            fail(f"spawns {t}: separate keys lack {sorted(set(ref['separate']) - set(d['separate']))}")
        if d["territory"]["territoryType"] != t or d["territory"]["placeName"] != pn(TT[t].get("Column9")):
            fail(f"spawns {t}: territory block")
        if d["ambient"]:
            fail(f"spawns {t}: ambient is not empty in the shipped file")
        if d["clientLayoutFinding"]["battleNpcObjectsInLevelLgb"] != 0:
            fail(f"spawns {t}: layout finding")
        if t in ents and ents[t]["bg"] != d["territory"]["bg"]:
            fail(f"spawns {t}: bg")
        ids = collections.Counter()
        cids = collections.Counter()
        for g in d["candidateClusters"] + d["separate"]["observedHuntMarks"] + d["observedAnchors"]:
            nid = g["bnpcName"]["id"]["value"]
            tc = names.rows.get(nid, {}).get("Column0")
            if not tc or tc != g["bnpcName"]["tcName"]["value"]:
                fail(f"spawns {t} {g.get('groupKey')}: name {g['bnpcName']['tcName']['value']!r} != sheet {tc!r}")
            if g["bnpcBase"]["value"] not in bases.rows:
                fail(f"spawns {t} {g.get('groupKey')}: BNpcBase {g['bnpcBase']['value']} missing")
        for g in d["candidateClusters"]:
            for c in g["clusters"]:
                cids[c["clusterId"]] += 1
                if not c["clusterId"].startswith("obs:"):
                    fail(f"spawns {t}: cluster id {c['clusterId']} not namespaced")
                for oid in c["observationIds"]:
                    o = mappy.get(oid)
                    if o is None or o["territory_id"] != t or o["bnpc_name_id"] != g["bnpcName"]["id"]["value"] or o["bnpc_base_id"] != g["bnpcBase"]["value"] or o["fate_id"]:
                        fail(f"spawns {t}: observation {oid} does not match its cluster group")
                        break
            if g["wanderRadiusM"]["value"] is not None or g["respawnSeconds"]["value"] is not None:
                fail(f"spawns {t} {g['groupKey']}: cluster carries wander/respawn")
        anchors_by_cluster = {c["clusterId"]: c for g in d["candidateClusters"] for c in g["clusters"]}
        for g in d["observedAnchors"]:
            pk = (g["bnpcName"]["id"]["value"], g["bnpcBase"]["value"])
            if len(pair_terr[pk]) >= 3 or sum(1 for c_ in pair_lv[pk].values() if c_ >= 2) >= 5:
                fail(f"spawns {t} {g['groupKey']}: shared actor (seen in {len(pair_terr[pk])} territories) must not be an anchor")
            if g["count"] != len(g["points"]):
                fail(f"spawns {t} {g['groupKey']}: count")
            for p in g["points"]:
                ids[p["instanceId"]] += 1
                if not POINT_KEYS <= set(p) or not AGGRO_KEYS <= set(p["aggroRaw"]) or len(p["position"]) != 3:
                    fail(f"spawns {t} {g['groupKey']}: point lacks reader keys")
                if p["level"] < 1:
                    fail(f"spawns {t}: non-positive level")
                if not 2_000_000_000 <= p["instanceId"] < 2**31:
                    fail(f"spawns {t}: instance id {p['instanceId']} is outside the 32-bit-safe synthetic range [2e9, 2^31)")
                c = anchors_by_cluster.get(p["clusterId"])
                if c is None or c["centroid"] != p["position"] or c["members"] != p["clusterMembers"] or c["members"] < 3:
                    fail(f"spawns {t}: anchor {p['instanceId']} does not equal its cluster centroid/member count")
                if p["layer"].startswith(("FATE", "QST", "QB")) or p["layer"] != "OBS_ANCHOR":
                    fail(f"spawns {t}: anchor layer {p['layer']}")
        for k, n in list(ids.items()) + list(cids.items()):
            if n > 1:
                fail(f"spawns {t}: duplicate id {k}")
        for g in d["candidateClusters"]:
            pk = (g["bnpcName"]["id"]["value"], g["bnpcBase"]["value"])
            shared = len(pair_terr[pk]) >= 3 or sum(1 for c_ in pair_lv[pk].values() if c_ >= 2) >= 5
            if shared != ("anchorWithheld" in g):
                fail(f"spawns {t} {g['groupKey']}: anchorWithheld marker does not match the shared-actor rule")
        if len(d["separate"]["sharedActorPairs"]) != sum(1 for g in d["candidateClusters"] if "anchorWithheld" in g):
            fail(f"spawns {t}: sharedActorPairs count")
        hunt_names = {h["bnpcName"]["id"]["value"] for h in d["separate"]["observedHuntMarks"]}
        if hunt_names & {g["bnpcName"]["id"]["value"] for g in d["observedAnchors"]}:
            fail(f"spawns {t}: a hunt mark is also an anchor")
        sheet9 = sorted(k for k, v in LEVEL.items() if v["Territory"] == t and v["Type"] == 9)
        if sorted(x["levelRowId"] for x in d["separate"]["levelSheet"]) != sheet9:
            fail(f"spawns {t}: levelSheet differs from Level type 9 rows")
        for x in d["separate"]["levelSheet"]:
            if x["bnpcBase"]["value"] not in bases.rows:
                fail(f"spawns {t}: level row {x['levelRowId']} BNpcBase missing")
        for path, node in walk(d):
            if "tier" in node and node["tier"] not in TIERS:
                fail(f"spawns {t} {path}: tier {node['tier']!r}")
            for k, v in node.items():
                if isinstance(v, str) and "official" in v.lower() and not any(w in v.lower() for w in ("not", "nothing", "never")):
                    fail(f"spawns {t} {path}/{k}: mentions official without negation")
        c = d["counts"]
        if c["observedAnchorPoints"] != sum(g["count"] for g in d["observedAnchors"]) or c["candidateClusters"] != len(anchors_by_cluster):
            fail(f"spawns {t}: counts")
    return fails, notes


def aeth_members(supp):
    return supp["aethernet"]["members"]


def selftest(tree: Path, repo: Path, markers, lane):
    base, _ = run(tree, repo, markers, lane)
    if base:
        print("selftest needs a clean baseline; failures:", *base[:5], sep="\n  ")
        return 1
    muts = []

    def edit(rel, fn):
        def go(root):
            p = root / rel
            d = json.loads(p.read_text("utf-8"))
            fn(d)
            p.write_text(json.dumps(d, ensure_ascii=False), "utf-8")
        return go
    muts.append(("territory place name changed", edit(FILES[0], lambda d: d["territories"][7]["placeName"].__setitem__("name", "X"))))
    muts.append(("weather rate edited", edit(FILES[0], lambda d: d["territories"][7]["weather"]["cumulative"][0].__setitem__(1, 99))))
    muts.append(("zone line destination moved", edit(FILES[0], lambda d: next(e for e in d["territories"] if e["territory"] == 1187)["exits"]["items"][0].__setitem__("destInstanceId", 1))))
    muts.append(("aetheryte pop id changed", edit(FILES[3], lambda d: d["aetherytes"][0]["pops"][0].__setitem__("popRangeId", 5))))
    muts.append(("monster name changed", edit(FILES[4 + 3], lambda d: d["candidateClusters"][0]["bnpcName"]["tcName"].__setitem__("value", "不存在的怪物"))))
    def add_shared(d):
        g = copy.deepcopy(d["observedAnchors"][0])
        g["bnpcName"]["id"]["value"], g["bnpcBase"]["value"], g["bnpcName"]["tcName"]["value"], g["groupKey"] = 8229, 10489, "英雄的掠影", "x"
        d["observedAnchors"].append(g)
    muts.append(("shared actor promoted to anchor", edit(FILES[4 + 3], add_shared)))
    muts.append(("in-lane warp destination nulled", edit(FILES[3], lambda d: next(w for w in d["warps"] if w["destTerritoryId"] == 1188).__setitem__("destPosition", None))))
    muts.append(("anchor level zeroed", edit(FILES[4 + 3], lambda d: d["observedAnchors"][0]["points"][0].__setitem__("level", 0))))
    muts.append(("ambient filled in shipped file", edit(FILES[4], lambda d: d.__setitem__("ambient", [d["observedAnchors"][0]]))))
    muts.append(("served claims baked pack", edit(FILES[2], lambda d: next(iter(d["territories"].values())).__setitem__("served", "field"))))
    ok = 0
    for name, fn in muts:
        tmp = Path(tempfile.mkdtemp(prefix="xterself_"))
        for f in FILES:
            (tmp / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(tree / f, tmp / f)
        for extra in ("zone-lines-dt.json", "aetherytes-dt.json"):
            if (tree / "data/original-client/travel" / extra).exists():
                shutil.copy2(tree / "data/original-client/travel" / extra, tmp / "data/original-client/travel" / extra)
        if (tree / "data/territories/dt-markers").exists():
            shutil.copytree(tree / "data/territories/dt-markers", tmp / "data/territories/dt-markers")
        fn(tmp)
        f2, _ = run(tmp, repo, markers, lane)
        print(f"  selftest {'caught ' if f2 else 'MISSED '} {name}: {f2[0] if f2 else ''}")
        ok += bool(f2)
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"selftest {ok}/{len(muts)}")
    return 0 if ok == len(muts) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="D:/Download/remake")
    ap.add_argument("--tree")
    ap.add_argument("--markers")
    ap.add_argument("--lane", help="work/e27/lanes (to cross-read the x-dt / blk-npcs-dt lane files)")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    repo = Path(a.repo)
    tree = Path(a.tree) if a.tree else repo
    markers = Path(a.markers) if a.markers else None
    lane = Path(a.lane) if a.lane else (repo / "work/e27/lanes" if (repo / "work/e27/lanes").exists() else None)
    fails, notes = run(tree, repo, markers, lane)
    for n in notes:
        print("note", n)
    for f in fails:
        print("FAIL", f)
    print(f"{len(fails)} failure(s)")
    if a.selftest:
        return selftest(tree, repo, markers, lane) or (1 if fails else 0)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
