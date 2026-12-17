"""Checker of the xter-sb data (Stormblood territories serving data).

usage: check_sb.py [--root <tree>] [--selftest]
  --root      tree holding the files (default: this file's repo root = four levels above the audit folder)
  --selftest  plant mistakes into in-memory copies and require that each one is reported

Engineering checks only (internal consistency, cross-files, TC sheet names when the install is readable); nothing here was run in a client.
"""
import sys, json, copy, re, gzip
from pathlib import Path
AUDIT_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from xter_inputs import tc_tables

TC_TABLES = tc_tables(AUDIT_ROOT)

ROOT = Path(sys.argv[sys.argv.index("--root") + 1]).resolve() if "--root" in sys.argv else AUDIT_ROOT
SB_SET = [403, 612, 613, 614, 620, 621, 622, 628, 634, 635, 639, 659, 665, 670, 671, 674, 679, 680, 681, 682, 683, 684, 685, 686, 687, 688,
          719, 727, 737, 738, 744, 757, 759, 769, 778, 786, 797, 829, 830, 1142, 1143, 1144, 1145, 1146, 1172, 1173, 1174]
FIELDS = [612, 613, 614, 620, 621, 622]
TOWNS = {628, 635, 759}
TIERS = {"client_layout", "legacy_layout_candidate", "observation_cluster", "implementation_choice", "client_sheet"}   # tools/original-client/check_spawns.py:25
FILES = {
    "rows": "data/original-client/travel/territories-sb.json",
    "supp": "data/original-client/territories-supplement-sb.json",
    "served": "data/territories/served-expected-sb.json",
    "ti": "data/territories/travel-index-sb.json",
    "inb": "data/original-client/travel/inbound-sb.json",
    "flight": "data/original-client/travel/flight-sb.json",
    "summary": "data/original-client/xter-sb-summary.json",
}
SPAWN_KEYS = ["territory", "ambient", "candidateClusters", "separate", "counts", "clientLayoutFinding"]
LEGACY_KEYS = ["legacyFate", "legacyQuest", "legacyGuard", "legacyTrainingDummy", "legacyOther", "ambientWithoutBnpcNameBinding", "levelSheet", "observedHuntMarks"]   # keys check_spawns.py reads under separate
POINT_KEYS = ["instanceId", "position", "level", "aggroRaw", "popIntervalRaw", "wanderingRangeRaw", "rotationRad"]  # ReadDatasetSpawns GetProperty list
ABS = re.compile(r"(?<![A-Za-z])[A-Za-z]:[\\/](?!/)|\\\\Download|/Users/")


def load(root):
    docs = {}
    for k, p in FILES.items():
        docs[k] = json.loads((root / p).read_text("utf-8"))
    for t in FIELDS:
        docs["spawn%d" % t] = json.loads((root / ("data/original-client/spawns-sb/%d.json" % t)).read_text("utf-8"))
        docs["amb%d" % t] = json.loads((root / ("data/original-client/spawns-sb/%d.ambient.json" % t)).read_text("utf-8"))
    return docs


def tiers(node, path, out):
    if isinstance(node, dict):
        if "tier" in node and node["tier"] not in TIERS:
            out.append("%s: tier %r not allowed" % (path, node["tier"]))
        for k, v in node.items():
            tiers(v, path + "/" + k, out)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            tiers(v, "%s[%d]" % (path, i), out)


def official(node, path, out):
    s = json.dumps(node, ensure_ascii=False).lower()
    if '"official' in s or "tier\": \"official" in s:
        out.append(path + ": something is labelled official")


def sheet_names(root):
    ja = None
    for c in (root / "tools/job_audit", (AUDIT_ROOT / "tools/job_audit")):
        if (c / "local_excel.py").exists():
            ja = c; break
    exd = TC_TABLES
    if ja is None or not exd.exists():
        return None
    sys.path.insert(0, str(ja))
    from local_excel import read_sheet
    return read_sheet(exd, "BNpcName", source_columns={0}).rows


def check(docs, root, names=None, weather=None, flight_ref=None, committed_row_keys=None, hunt_names=None):
    E = []
    def err(m): E.append(m)
    rows = docs["rows"]["territories"]
    ids = [r["territory"] for r in rows]
    if ids != sorted(set(ids)): err("travel rows: ids not unique/ascending")
    for t in SB_SET:
        if t not in ids: err("travel rows: no row for %d" % t)
    for r in rows:
        if committed_row_keys and set(r) != committed_row_keys: err("travel row %d: key set differs from travel/territories.json" % r["territory"])
        if r["territory"] in FIELDS and not (r["mountAllowed"] and 7 <= r["aetherCurrentCompFlgSet"] <= 12): err("travel row %d: field without mount or comp-flag set 7..12" % r["territory"])
        if r["flyingAllowed"] is not None: err("travel row %d: flyingAllowed asserted (no sheet column says it)" % r["territory"])
    if docs["rows"]["counts"]["territories"] != len(rows): err("travel rows: count mismatch")

    supp = docs["supp"]["territories"]
    if [e["territory"] for e in supp] != SB_SET: err("supplement: territory list differs from the 47 SB territories")
    for e in supp:
        t = e["territory"]
        for k in ("placeName", "map", "aetheryteRow", "intendedUse", "exVersion", "music", "weather", "served", "popPoints", "exits", "entry"):
            if k not in e: err("supplement %d: key %s missing" % (t, k))
        if e["exVersion"]["id"] != 2: err("supplement %d: not ExVersion 2" % t)
        w = e["weather"]
        if w["entries"] and sum(x["rate"] for x in w["entries"]) != 100: err("supplement %d: weather rates do not sum to 100" % t)
        if weather is not None:
            ref = weather.get(str(t))
            if ref is None: err("supplement %d: no entry in weather-rates.json" % t)
            elif w["entries"] and [[x["weatherId"], x["name"]] for x in w["entries"]] != [[a, c] for a, b, c in ref["entries"]] or \
                    w["entries"] and [sum(x["rate"] for x in w["entries"][:i + 1]) for i in range(len(w["entries"]))] != [b for a, b, c in ref["entries"]]:  # weather-rates.json stores cumulative rates (client 0xc85b50)
                err("supplement %d: weather differs from weather-rates.json" % t)
        for z in e["exits"]["items"]:
            if z["destPosition"] is None or z["destTerritory"] is None: err("supplement %d: exit %s without destination" % (t, z["exitInstanceId"]))
        if e["served"]["servedKind"] is not None: err("supplement %d: claims served though no pack exists" % t)
        if e["served"]["expectedKindWhenBaked"]["kind"] is None and not e["served"]["expectedKindWhenBaked"]["reason"]: err("supplement %d: expected kind without reason" % t)
        if t in FIELDS and e["served"]["expectedKindWhenBaked"]["kind"] != "field": err("supplement %d: field expected" % t)
        if t in TOWNS and e["served"]["expectedKindWhenBaked"]["kind"] != "town": err("supplement %d: town expected" % t)

    sv = docs["served"]["territories"]
    for bg, s in sv.items():
        if s["territoryId"] not in s["siblings"]: err("served-expected %s: canonical not in siblings" % bg)
        if s["served"] is not None: err("served-expected %s: served must stay null until baked" % bg)
    fields_owned = sorted(s["territoryId"] for s in sv.values() if s["expectedServedWhenBaked"] == "field")
    if fields_owned != sorted(FIELDS): err("served-expected: field set %s" % fields_owned)
    towns_owned = sorted(s["territoryId"] for s in sv.values() if s["expectedServedWhenBaked"] == "town")
    if towns_owned != sorted(TOWNS): err("served-expected: town set %s" % towns_owned)

    ti = docs["ti"]
    aid = [a["aetheryteId"] for a in ti["aetherytes"]]
    if len(aid) != len(set(aid)): err("travel-index-sb: duplicate aetheryte")
    for a in ti["aetherytes"]:
        if not a["pops"] or any(p["position"] is None for p in a["pops"]): err("travel-index-sb: aetheryte %s without arrival pops" % a["aetheryteId"])
        if a["territoryId"] not in SB_SET: err("travel-index-sb: aetheryte %s outside SB" % a["aetheryteId"])
    main_of = {}
    for g, members in ti["aethernet"]["groups"].items():
        mains = [m for m in members if m in aid]
        if len(mains) != 1: err("aethernet group %s: %d teleport-list members (want 1)" % (g, len(mains)))
        known = {s["aetheryteId"] for s in ti["aethernet"]["shards"]} | set(aid)
        if any(m not in known for m in members): err("aethernet group %s: member without a record" % g)
        main_of[g] = mains
    if set(ti["aethernet"]["groups"]) != {"7", "8", "9"}: err("aethernet groups differ from 7 8 9 (Kugane, Rhalgr's Reach, Doma Enclave)")
    if ti["warps"] or ti["grants"]: err("travel-index-sb: warps/grants must stay empty (departures are OPEN)")

    inb = docs["inb"]
    wr = [w["warpRow"] for w in inb["warps"]]
    if len(wr) != len(set(wr)): err("inbound: duplicate Warp row")
    for w in inb["warps"]:
        if w["destTerritory"] not in SB_SET: err("inbound %s: destination outside SB" % w["warpRow"])
        if w["arrival"] is None and not w["gap"]: err("inbound %s: no arrival and no gap reason" % w["warpRow"])
        if w["arrival"] is not None and w["arrival"]["position"] is None: err("inbound %s: arrival without position" % w["warpRow"])
    if inb["counts"]["rows"] != len(inb["warps"]): err("inbound: count mismatch")

    fl = docs["flight"]
    for r in fl["territories"]:
        if r["milestone"] is not None or r["flightAllowedOriginal"] is not None: err("flight %d: a milestone/allowance asserted without a local sheet link" % r["territory"])
        if r["territory"] in FIELDS:
            cs = r["compFlgSet"]
            if not cs or len(cs["currents"]) != 9 or len(set(cs["currents"])) != 9: err("flight %d: expected 9 distinct currents" % r["territory"])
            elif flight_ref is not None:
                ref = [s for s in flight_ref if s["territory"] == r["territory"]]
                if not ref or [c["aetherCurrentRow"] for c in ref[0]["currents"]] != cs["currents"]: err("flight %d: currents differ from flight.json" % r["territory"])
    if set(fl["setsInFlightE17"]) != {"7", "8", "9", "10", "11", "12"}: err("flight: SB sets in flight-e17 differ from 7..12")

    for t in FIELDS:
        sp, am = docs["spawn%d" % t], docs["amb%d" % t]
        for k in SPAWN_KEYS:
            if k not in sp: err("spawns %d: key %s missing" % (t, k))
        if sp["territory"]["territoryType"] != t or am["territory"]["territoryType"] != t: err("spawns %d: territory id" % t)
        for k in LEGACY_KEYS:
            if k not in sp["separate"]: err("spawns %d: separate.%s missing (check_spawns.py reads it)" % (t, k))
        if sp["ambient"]: err("spawns %d: ambient must be empty (loader stamps legacy_layout_candidate)" % t)
        if sp["clientLayoutFinding"]["battleNpcObjectsInLevelLgb"] != 0: err("spawns %d: layout finding is not the measured zero" % t)
        for o, nm in ((sp, "spawns"), (am, "ambient")):
            tt = []; tiers(o, "%s%d" % (nm, t), tt); E.extend(tt); official(o, "%s%d" % (nm, t), E)
        cids = [c["clusterId"] for g in sp["candidateClusters"] for c in g["clusters"]]
        if len(cids) != len(set(cids)): err("spawns %d: duplicate cluster ids" % t)
        n_ptr = 0
        for g in sp["candidateClusters"]:
            nid = g["bnpcName"]["id"]["value"]; nm = g["bnpcName"]["tcName"]["value"]
            if not nm: err("spawns %d: group %s has no TC name" % (t, g["groupKey"]))
            if names is not None and (nid not in names or names[nid]["Column0"] != nm): err("spawns %d: BNpcName %s %r is not the TC sheet text" % (t, nid, nm))
            if hunt_names is not None and nid in hunt_names: err("spawns %d: hunt mark %s inside candidate groups" % (t, nid))
            for c in g["clusters"]:
                n_ptr += 1
                if not all(l > 0 for l in c["levels"]): err("spawns %d: non-positive level in %s" % (t, c["clusterId"]))
                if c["levelMode"] not in c["levels"]: err("spawns %d: levelMode outside levels in %s" % (t, c["clusterId"]))
        iid = []
        pts = 0
        for g in am["ambient"]:
            nid = g["bnpcName"]["id"]["value"]
            if names is not None and (nid not in names or names[nid]["Column0"] != g["bnpcName"]["tcName"]["value"]): err("ambient %d: BNpcName %s differs from the sheet" % (t, nid))
            if hunt_names is not None and nid in hunt_names: err("ambient %d: hunt mark %s" % (t, nid))
            for p in g["points"]:
                pts += 1; iid.append(p["instanceId"])
                for k in POINT_KEYS:
                    if k not in p: err("ambient %d: point %s lacks %s (loader GetProperty)" % (t, p.get("instanceId"), k))
                for k in ("activeType", "sense", "senseRange", "senseTerritoryRange"):
                    if k not in p.get("aggroRaw", {}): err("ambient %d: aggroRaw lacks %s" % (t, k))
                if not (2000000000 + t * 10000 < p["instanceId"] < 2000000000 + (t + 1) * 10000 and p["instanceId"] < 2 ** 31): err("ambient %d: synthetic instance id outside its range" % t)
        if len(iid) != len(set(iid)): err("ambient %d: duplicate instance ids" % t)
        if pts != n_ptr: err("ambient %d: %d points but %d clusters" % (t, pts, n_ptr))
        for g in am["ambient"]:
            for k in ("respawnSeconds", "wanderRadiusM", "aggro"):
                if g["interpreted"][k]["tier"] != "implementation_choice": err("ambient %d: %s not labelled implementation_choice" % (t, k))
    return E


def main():
    docs = load(ROOT)
    blob = "".join((ROOT / p).read_bytes().decode("utf-8") for p in FILES.values())
    errs = []
    names = sheet_names(ROOT)
    weather = None
    wp = ROOT / "data/original-client/weather/weather-rates.json"
    if not wp.exists(): wp = (AUDIT_ROOT / "data/original-client/weather/weather-rates.json")
    if wp.exists(): weather = json.loads(wp.read_text("utf-8"))["territories"]
    fp = ROOT / "data/original-client/travel/flight.json"
    if not fp.exists(): fp = (AUDIT_ROOT / "data/original-client/travel/flight.json")
    flight_ref = json.loads(fp.read_text("utf-8"))["compFlgSets"] if fp.exists() else None
    tp = ROOT / "data/original-client/travel/territories.json"
    if not tp.exists(): tp = (AUDIT_ROOT / "data/original-client/travel/territories.json")
    ckeys = set(json.loads(tp.read_text("utf-8"))["territories"][0]) if tp.exists() else None
    hunt = None
    hp = (AUDIT_ROOT / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/hunt_mark_catalog.jsonl.gz")
    if hp.exists():
        hunt = {json.loads(l)["bnpc_name_id"] for l in gzip.open(hp, "rt", encoding="utf-8") if json.loads(l)["bnpc_name_id"]}
    for p in list(FILES.values()) + ["data/original-client/spawns-sb/%d.json" % t for t in FIELDS] + ["data/original-client/spawns-sb/%d.ambient.json" % t for t in FIELDS]:
        b = (ROOT / p).read_bytes()
        if b"\r" in b: print("WARN %s: CRLF (git autocrlf checkout of an LF patch; content checks read it as text)" % p)
        if b.startswith(b"\xef\xbb\xbf"): errs.append("%s: BOM" % p)
        if ABS.search(b.decode("utf-8")): errs.append("%s: absolute local path inside" % p)
    if any(v is None for v in (names, weather, flight_ref, ckeys, hunt)):
        errs.append("missing local sheet or reference data")
    errs += check(docs, ROOT, names, weather, flight_ref, ckeys, hunt)
    print("names checked against the TC sheet: %s; weather-rates: %s; flight.json: %s; committed row keys: %s; hunt catalog: %s" %
          (names is not None, weather is not None, flight_ref is not None, ckeys is not None, hunt is not None))
    if "--selftest" in sys.argv:
        planted = []
        def mut(label, fn):
            d = copy.deepcopy(docs); fn(d); e = check(d, ROOT, names, weather, flight_ref, ckeys, hunt)
            planted.append((label, bool(e)))
        mut("rename a candidate group to a wrong TC text", lambda d: d["spawn612"]["candidateClusters"][0]["bnpcName"]["tcName"].__setitem__("value", "不存在的名稱") if names else d["spawn612"]["candidateClusters"][0]["bnpcName"]["tcName"].__setitem__("value", ""))
        mut("fill ambient[] of a spawns file", lambda d: d["spawn613"]["ambient"].append({"x": 1}))
        mut("tier official", lambda d: d["spawn614"]["candidateClusters"][0]["bnpcBase"].__setitem__("tier", "official"))
        mut("weather not 100", lambda d: d["supp"]["territories"][1]["weather"]["entries"][0].__setitem__("rate", 99))
        mut("zone line without destination", lambda d: next(t for t in d["supp"]["territories"] if t["exits"]["items"])["exits"]["items"][0].__setitem__("destPosition", None))
        mut("628 expected as field", lambda d: d["served"]["territories"]["e3t1"].__setitem__("expectedServedWhenBaked", "field"))
        mut("claims served", lambda d: d["supp"]["territories"][1]["served"].__setitem__("servedKind", "field"))
        mut("aetheryte without pops", lambda d: d["ti"]["aetherytes"][0].__setitem__("pops", []))
        mut("aethernet group lost its main", lambda d: d["ti"]["aethernet"]["groups"].__setitem__("7", [112, 113]))
        mut("inbound row outside SB", lambda d: d["inb"]["warps"][0].__setitem__("destTerritory", 128))
        mut("inbound row without arrival or gap", lambda d: d["inb"]["warps"][0].update({"arrival": None, "gap": None}))
        mut("flight milestone asserted", lambda d: d["flight"]["territories"][0].__setitem__("milestone", {"quest": 1}))
        mut("flight currents dropped", lambda d: next(r for r in d["flight"]["territories"] if r["territory"] == 612)["compFlgSet"]["currents"].pop())
        mut("ambient point loses a loader key", lambda d: d["amb620"]["ambient"][0]["points"][0].pop("aggroRaw"))
        mut("duplicate synthetic instance id", lambda d: d["amb621"]["ambient"][0]["points"].append(copy.deepcopy(d["amb621"]["ambient"][0]["points"][0])))
        mut("travel flying asserted", lambda d: d["rows"]["territories"][5].__setitem__("flyingAllowed", True))
        mut("clientLayoutFinding not zero", lambda d: d["spawn622"]["clientLayoutFinding"].__setitem__("battleNpcObjectsInLevelLgb", 3))
        mut("separate section the existing checker reads is missing", lambda d: d["spawn612"]["separate"].pop("legacyFate"))
        mut("instance id above 2^31", lambda d: d["amb612"]["ambient"][0]["points"][0].__setitem__("instanceId", 90000006121))
        miss = [l for l, ok in planted if not ok]
        print("selftest: %d/%d planted mistakes caught%s" % (len(planted) - len(miss), len(planted), "; MISSED: " + "; ".join(miss) if miss else ""))
        if miss: errs.append("selftest missed %d" % len(miss))
    for e in errs: print("ERROR", e)
    print("%d errors" % len(errs))
    sys.exit(1 if errs else 0)


main()
