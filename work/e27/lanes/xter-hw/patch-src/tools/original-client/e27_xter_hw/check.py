"""E27 lane xter-hw checker (read-only). Usage: python -I -B -X utf8 check.py [repo root [folder holding register.json [blk-npcs-hw folder]]]   exit 0 = no problem.

Re-derives from the installed TC sheets and the baked scene markers: every territory entry field, the weather rows, the aetheryte rows and groups,
the zone lines, the served expectation, and checks the six spawn files (names verbatim from BNpcName, bases in BNpcBase, inside the collision bounds,
unique ids, tiers, no hunt marks, source hash of the Mappy table). Cross-checks the blk-npcs-hw lane files when they are present in the tree.
It does not run a client and proves nothing about client behaviour.
"""
from __future__ import annotations
import collections, gzip, hashlib, json, math, os, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[3]
BASE = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else ROOT / "data/original-client/e27-xter-hw"   # 2nd arg: pre-merge stage folder
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
CACHE = ROOT / "state/conversion-cache/territories"
SERVED = Path(os.environ["XTERHW_SERVED"]) if os.environ.get("XTERHW_SERVED") else ROOT / "data/territories/served-index.json"   # env: point at a refreshed (or scratch) served index
PACK = ROOT / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence"
FIELDS = [397, 398, 399, 400, 401, 402]
TIERS = {"client_layout", "legacy_layout_candidate", "observation_cluster", "implementation_choice", "client_sheet"}
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "tools/original-client/travel"))
sys.path.insert(0, str(ROOT / "tools/job_audit"))
import _sheets as S  # noqa: E402

S.EXPANDED = Path(tempfile.mkdtemp(prefix="xterhw-schemas-"))   # the shared helper would otherwise write into work/lane-travel
problems: list[str] = []
checks = 0


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        problems.append(msg)


def jl(p):
    return json.loads(Path(p).read_text("utf-8"))


def walk(node):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v)


def main():
    files = ["register.json", "territories.json", "travel-territories.json", "aethernet.json", "zone-lines.json", "travel-index-supplement.json", "served-expected.json"] + ["spawns/%d.json" % t for t in FIELDS]
    for f in files:
        check((BASE / f).exists(), "missing %s" % f)
    if problems:
        return
    for f in BASE.rglob("*.json"):
        raw = f.read_bytes()
        check(not raw.startswith(b"\xef\xbb\xbf"), "%s: BOM" % f.name)   # CR is not checked: git autocrlf may rewrite the working copy; the patch itself is LF
    reg = jl(BASE / "register.json"); ter = jl(BASE / "territories.json"); flags = jl(BASE / "travel-territories.json")
    aet = jl(BASE / "aethernet.json"); sup = jl(BASE / "travel-index-supplement.json"); sv = jl(BASE / "served-expected.json")

    tt = S.read("TerritoryType", named=False).rows
    pn = S.read("PlaceName").rows
    ae = S.read("Aetheryte").rows
    warp = S.read("Warp").rows
    telepo = S.read("TerritoryTypeTelepo").rows
    wr = S.read("WeatherRate", named=False).rows
    wth = S.read("Weather", named=False).rows
    names = S.read("BNpcName", named=False).rows
    bases = S.read("BNpcBase", named=False).rows
    flight = jl(ROOT / "data/original-client/travel/flight.json")
    weather_doc = jl(ROOT / "data/original-client/weather/weather-rates.json")["territories"]
    served_head = jl(SERVED)["territories"]   # the index as it is now: before H0 the HEAD one, after H0 the refreshed one (both accepted below)

    def pname(i):
        return pn.get(i, {}).get("Name") or pn.get(i, {}).get("Column0") or ""

    # ---------------------------------------------------------------- register
    rows = {r["territory"]: r for r in reg["territories"]}
    check(len(rows) == len(reg["territories"]), "register: duplicate territory")
    open_ids = sorted(t for t, r in rows.items() if r["class"] == "open-map")
    check(sorted(e["territory"] for e in ter["territories"]) == open_ids, "territories.json ids != register open-map ids")
    check(sorted(e["territory"] for e in flags["territories"]) == open_ids, "travel-territories.json ids != register open-map ids")
    check(all(tt[t]["Column22"] == 1 for t in rows), "register: a territory is not ExVersion 1 (3.0-3.56)")
    check(set(FIELDS) <= set(open_ids) and {418, 419, 478} <= set(open_ids), "register: fields 397-402 and towns 418/419/478 must be open maps")
    for t, r in rows.items():
        check(r["territoryName"] == tt[t]["Column0"] and r["intendedUse"] == tt[t]["Column19"] and r["placeName"] == pname(tt[t]["Column9"]), "register %d: sheet fields differ" % t)
        check(r["class"] in ("open-map", "instance", "other"), "register %d: class" % t)
        check(r["class"] != "instance" or r["intendedUse"] in (3, 4, 8, 9, 10, 16, 17, 29, 31), "register %d: instance class with use %s" % (t, r["intendedUse"]))
        check(r["class"] != "open-map" or r["intendedUse"] in (0, 1) or r["servedAfterIndexRerun"] == "indoor", "register %d: open-map without town/field use or indoor serve" % t)

    # ---------------------------------------------------------------- served expectation
    cur = CACHE
    for bg, e in sv["territories"].items():
        has = (cur / bg / "collision/collision.rcol").exists() and (cur / bg / "scene/markers.json").exists()
        check(bool(e["collision"]) == (cur / bg / "collision/collision.rcol").exists() and bool(e["markers"]) == (cur / bg / "scene/markers.json").exists(), "served-expected %s: pack flags differ from the cache" % bg)
        if e["served"] == "field":
            check(has and e["intendedUse"] == 1, "served-expected %s: field without pack or use 1" % bg)
        if e["served"] == "town":
            check(has and e["intendedUse"] == 0, "served-expected %s: town without pack or use 0" % bg)
    for t in open_ids:
        bg = tt[t]["Column1"].split("/")[-1]
        e = sv["territories"].get(bg)
        check(e is not None and e["served"] in ("field", "town", "indoor"), "served-expected: bg %s of open map %d not served" % (bg, t))
        if e and e["territoryId"] == t:
            check(e["served"] == {0: "town", 1: "field"}.get(tt[t]["Column19"], "indoor"), "served-expected %s kind vs use" % bg)
    for bg in sv["missingAtHead"]:   # absent (HEAD index) or equal to the expectation (refreshed index)
        check(bg not in served_head or (served_head[bg]["served"], served_head[bg]["territoryId"]) == (sv["territories"][bg]["served"], sv["territories"][bg]["territoryId"]), "served-expected %s: current index entry differs from both states" % bg)
    # tools/server/build_served_index.py rule re-derived for the six fields: baked pack + use 1 -> field
    for t in FIELDS:
        bg = tt[t]["Column1"].split("/")[-1]
        check((cur / bg / "collision/collision.rcol").exists() and (cur / bg / "scene/markers.json").exists() and tt[t]["Column19"] == 1, "field %d: pack or use" % t)

    # ---------------------------------------------------------------- territory entries
    markers_cache = {}

    def markers(bg):
        if bg not in markers_cache:
            p = cur / bg / "scene/markers.json"
            markers_cache[bg] = jl(p) if p.exists() else None
        return markers_cache[bg]
    comp = {c["territory"]: c for c in flight["compFlgSets"]}
    for e in ter["territories"]:
        t = e["territory"]; r = tt[t]; bg = r["Column1"].split("/")[-1]
        check(e["territoryName"] == r["Column0"] and e["bg"] == bg and e["bgPath"] == r["Column1"], "%d: name/bg" % t)
        check(e["placeName"]["name"] == pname(r["Column9"]) and e["placeName"]["id"] == r["Column9"], "%d: placeName" % t)
        check(e["map"]["id"] == r["Column10"] and e["aetheryteRow"]["id"] == r["Column5"] and e["music"]["bgmId"] == r["Column12"] and e["fixedTime"]["value"] == r["Column6"], "%d: map/aetheryte/bgm/fixedTime" % t)
        check(e["exVersion"]["id"] == 1 and e["intendedUse"]["id"] == r["Column19"], "%d: exVersion/use" % t)
        # weather: sheet WeatherRate row -> (weather, rate); the embedded entries, weather-rates.json and the sheet agree
        w = wr[r["Column20"]]
        sheet_w = [(w["Column%d" % i], w["Column%d" % (i + 8)]) for i in range(8) if w["Column%d" % (i + 8)]]
        mine = [(x["weatherId"], x["rate"]) for x in e["weather"]["entries"]]
        check(mine == sheet_w and e["weather"]["weatherRateId"] == r["Column20"], "%d: weather entries differ from the WeatherRate sheet" % t)
        check(sum(rate for _, rate in sheet_w) == 100 and e["weather"]["entries"][-1]["cumulative"] == 100, "%d: rates do not sum to 100" % t)
        for x in e["weather"]["entries"]:
            check(x["name"] == (wth.get(x["weatherId"]) or {}).get("Column0"), "%d: weather name %s" % (t, x["weatherId"]))
        ref = weather_doc.get(str(t))
        check(ref is not None and [(a, b) for a, b, _ in ref["entries"]] == [(x["weatherId"], x["cumulative"]) for x in e["weather"]["entries"]], "%d: weather-rates.json (cumulative) differs from the sheet" % t)
        # served block
        sb = e["served"]; s_new = sv["territories"].get(bg)
        check(sb["servedAfterIndexRerun"] == (s_new or {}).get("served") and sb["canonicalTerritory"] == (s_new or {}).get("territoryId"), "%d: served block vs served-expected" % t)
        now = (served_head.get(bg) or {}).get("served") if (served_head.get(bg) or {}).get("territoryId") == t else None
        check(now in (sb["servedAtHead"], sb["servedAfterIndexRerun"]), "%d: current served index says %s, neither the recorded HEAD state nor the expectation (index moved? rerun the builder)" % (t, now))
        # bounds
        mp = cur / bg / "collision/manifest.json"
        check((e["bounds"]["collision"] == jl(mp).get("bounds")) if mp.exists() else e["bounds"]["collision"] is None, "%d: collision bounds" % t)
        # exits equal the marker file
        mk = markers(bg)
        exits = (mk or {}).get("markers", {}).get("exits", []) if mk else []
        check(sorted(x["exitInstanceId"] for x in e["exits"]["items"]) == sorted(x["InstanceId"] for x in exits), "%d: exits differ from scene/markers.json" % t)
        for x in e["exits"]["items"]:
            src = next(q for q in exits if q["InstanceId"] == x["exitInstanceId"])
            check(x["destTerritory"] == src["nativeData"]["TerritoryType"] and x["destInstanceId"] == src["nativeData"]["DestInstanceId"], "%d exit %d: destination" % (t, x["exitInstanceId"]))
            check(x["destPosition"] is not None and x["paired"], "%d exit %d: no destination position" % (t, x["exitInstanceId"]))
        if not exits and mk:
            check("GAP" in e["exits"]["tag"] and "0 ExitRange" in e["exits"]["tag"], "%d: an exit-less bg must say so" % t)
        # aetherytes of the territory
        sheet_aet = sorted(i for i, a in ae.items() if a["Territory"] == t and (a["IsAetheryte"] or a["AethernetName"] or a["PlaceName"] or a["AethernetGroup"]))
        check(sorted(e["aetherytes"]) == sheet_aet, "%d: aetheryte ids differ from the sheet" % t)
        check(sorted(e["warpArrivals"]) == sorted(i for i, wp in warp.items() if wp["TerritoryType"] == t), "%d: warp arrivals" % t)
        check(e["entry"].get("position") is not None and "inferred" in e["entry"]["tag"], "%d: entry missing or not labelled inferred" % t)
        # flags row
        fr = next(x for x in flags["territories"] if x["territory"] == t)
        check(fr["map"] == r["Column10"] and fr["mountAllowed"] == bool(r["Column33"]) and fr["mountSpeed"] == r["Column26"] and fr["stealth"] == bool(r["Column32"]) and fr["aetherCurrentCompFlgSet"] == r["Column25"], "%d: flags row vs sheet" % t)
        c = comp.get(t)
        check((c is None and fr["aetherCurrents"] == []) or (c is not None and fr["aetherCurrents"] == [x["aetherCurrentRow"] for x in c["currents"]]), "%d: aether currents vs flight.json" % t)
        check(fr["flyingAllowed"] is None, "%d: flyingAllowed must stay null (client rule UNKNOWN)" % t)
        if t in FIELDS:
            check(c is not None and r["Column25"] == c["compFlgSetRow"] and r["Column25"] in range(1, 7), "%d: field without a CompFlgSet 1-6" % t)
            check(fr["mountAllowed"], "%d: HW field with mount flag clear" % t)
            check(e["spawnFile"] == "data/original-client/e27-xter-hw/spawns/%d.json" % t, "%d: spawnFile" % t)
        else:
            check(e["spawnFile"] is None, "%d: spawnFile on a non-field" % t)

    # ---------------------------------------------------------------- aetherytes / aethernet
    sheet_rows = sorted(i for i, a in ae.items() if a["Territory"] in open_ids and (a["IsAetheryte"] or a["AethernetName"] or a["PlaceName"] or a["AethernetGroup"]))
    check(sorted(a["aetheryteId"] for a in aet["aetherytes"]) == sheet_rows, "aethernet.json rows differ from the Aetheryte sheet")
    groups = collections.defaultdict(list)
    for a in aet["aetherytes"]:
        s = ae[a["aetheryteId"]]
        check(a["territory"] == s["Territory"] and a["aethernetGroup"] == s["AethernetGroup"] and a["order"] == s["Order"] and a["teleportListed"] == bool(s["IsAetheryte"] and s["Order"] != 0), "aetheryte %d: sheet fields" % a["aetheryteId"])
        check(a["arrival"] is not None and a["arrival"]["position"] is not None, "aetheryte %d: no arrival position" % a["aetheryteId"])
        for lv in a["levels"]:
            check(lv["position"] is not None, "aetheryte %d level %d: unresolved" % (a["aetheryteId"], lv["levelId"]))
        if s["AethernetGroup"]:
            groups[str(s["AethernetGroup"])].append(a["aetheryteId"])
    check({k: sorted(v) for k, v in aet["aethernetGroups"].items()} == {k: sorted(v) for k, v in groups.items()}, "aethernet groups differ from the sheet")
    check(set(sup["telepo"]) == {str(t) for t in open_ids if t in telepo}, "telepo keys")
    for k, v in sup["telepo"].items():
        check(v == {"x": telepo[int(k)]["X"], "y": telepo[int(k)]["Y"], "expansion": telepo[int(k)]["Expansion"], "relay": telepo[int(k)]["Relay"]}, "telepo %s" % k)
    for wa in sup["warpArrivals"]:
        check(warp[wa["warpRow"]]["TerritoryType"] == wa["destTerritory"] and warp[wa["warpRow"]]["PopRange"] == wa["popRange"], "warp %d" % wa["warpRow"])
    book = {a["aetheryteId"] for a in sup["travelBook"]["aetherytes"]}
    check(book == {a["aetheryteId"] for a in aet["aetherytes"] if a["kind"] == "aetheryte"}, "travelBook aetherytes != aetheryte-kind rows")

    # ---------------------------------------------------------------- cross-check with the blk-npcs-hw lane (when its files are in the tree)
    blk = Path(sys.argv[3]).resolve() if len(sys.argv) > 3 else ROOT / "data/original-client/e27-blk-npcs-hw"   # 3rd arg: pre-merge blk-npcs-hw folder
    if (blk / "zone-lines.json").exists():
        bz = jl(blk / "zone-lines.json")["zoneLines"]
        mine = {x["exitInstanceId"]: (e["bg"], x["destTerritory"], x["destPosition"]) for e in ter["territories"] for x in e["exits"]["items"]}
        theirs = {x["exitInstanceId"]: (x["bg"], x["destTerritory"], x["destPosition"]) for x in bz}
        for k, v in theirs.items():
            if k in mine:
                check(mine[k] == v, "blk zone line %d differs" % k)
        check(set(theirs) <= set(mine) | {x["exitInstanceId"] for x in bz if x["bg"] not in {e["bg"] for e in ter["territories"]}}, "blk zone line missing in territories.json")
        ba = {a["aetheryteId"] for a in jl(blk / "aetherytes.json")["aetherytes"]}
        check(ba <= {a["aetheryteId"] for a in aet["aetherytes"]}, "blk aetheryte rows not all present: %s" % sorted(ba - {a["aetheryteId"] for a in aet["aetherytes"]}))
    # path collisions with HEAD (new files only)
    try:
        if (ROOT / "data/original-client/e27-xter-hw").resolve() == BASE:
            raise OSError("merged tree: the new-file rule applied at merge time")
        tracked = subprocess.run(["git", "-C", str(ROOT), "ls-tree", "-r", "--name-only", "HEAD", "data/original-client/e27-xter-hw"], capture_output=True, text=True, timeout=60).stdout.split()
        check(not tracked, "paths already tracked at HEAD: %s" % tracked[:3])
    except (OSError, subprocess.SubprocessError):
        pass

    # ---------------------------------------------------------------- zone-lines.json (shape of travel/zone-lines.json, read by TravelCatalog.Load)
    zl = jl(BASE / "zone-lines.json")["zoneLines"]
    want = {}
    for t in open_ids:
        bg = tt[t]["Column1"].split("/")[-1]
        for x in (markers(bg) or {}).get("markers", {}).get("exits", []):
            want[x["InstanceId"]] = (bg, x["nativeData"]["TerritoryType"], x["nativeData"]["DestInstanceId"])
    check({z["exitInstanceId"]: (z["bg"], z["destTerritory"], z["destInstanceId"]) for z in zl} == want and len(zl) == len(want), "zone-lines.json differs from the marker ExitRanges of the open maps")
    for z in zl:
        check(z["destPosition"] is not None and len(z["destPosition"]) == 3 and z["territory"] in open_ids and z["territory"] in z["territoryCandidates"] and tt[z["territory"]]["Column0"] == z["bg"], "zone line %s: shape" % z["exitInstanceId"])
    for a in aet["aetherytes"]:
        s_ = ae[a["aetheryteId"]]
        check(a["name"] == (pname(s_["PlaceName"]) if s_["IsAetheryte"] else pname(s_["AethernetName"])) and a["name"], "aetheryte %d: name" % a["aetheryteId"])
        check(a["territoryName"] == pname(tt[a["territory"]]["Column9"]) and a["territoryTelepo"] is not None and "crystal" in a, "aetheryte %d: ARR-shape fields" % a["aetheryteId"])

    # ---------------------------------------------------------------- spawn files
    hunt = set()
    with gzip.open(PACK / "tables/hunt_mark_catalog.jsonl.gz", "rt", encoding="utf-8") as f:
        for line in f:
            x = json.loads(line)
            if x["bnpc_name_id"]:
                hunt.add(x["bnpc_name_id"])
    mappy_sha = hashlib.sha256((PACK / "tables/mappy_actor_observations.jsonl.gz").read_bytes()).hexdigest()
    seen_ids = set()
    for t in FIELDS:
        d = jl(BASE / ("spawns/%d.json" % t))
        bg = tt[t]["Column1"].split("/")[-1]
        check(d["territory"]["territoryType"] == t and d["territory"]["bg"] == bg, "spawns %d: header" % t)
        bounds = jl(cur / bg / "collision/manifest.json")["bounds"]
        check(d["territory"]["collisionBounds"] == bounds, "spawns %d: bounds" % t)
        check("official" not in json.dumps(d["status"]).lower().replace("nothing is official", "") , "spawns %d: status claims official" % t)
        check(d["sources"]["mappy_actor_observations"]["sha256"] == mappy_sha, "spawns %d: Mappy table hash changed" % t)
        for n in walk(d):
            if "tier" in n and isinstance(n["tier"], str):
                check(n["tier"] in TIERS, "spawns %d: tier %s" % (t, n["tier"]))
        pts = 0; pairs = set()
        real_ids = {x["InstanceId"] for v in (markers(bg) or {}).get("markers", {}).values() if isinstance(v, list) for x in v if isinstance(x, dict) and isinstance(x.get("InstanceId"), int)}
        for lo in d["separate"]["lowEvidence"]:
            check(lo["observations"] < 3 and lo["bnpcName"]["tcName"] == names[lo["bnpcName"]["id"]]["Column0"], "spawns %d: lowEvidence row" % t)
        for g in d["ambient"]:
            nid = g["bnpcName"]["id"]["value"]; bid = g["bnpcBase"]["value"]
            check(g["bnpcName"]["tcName"]["value"] == names[nid]["Column0"] and names[nid]["Column0"], "spawns %d: name %d not verbatim from BNpcName column 0" % (t, nid))
            check(bid in bases, "spawns %d: BNpcBase %d not in the sheet" % (t, bid))
            check(nid not in hunt, "spawns %d: hunt-mark name %d in ambient" % (t, nid))
            check((nid, bid) not in pairs and g["groupKey"] == "%d.ambient.%d.%d" % (t, nid, bid), "spawns %d: group key / duplicate pair" % t)
            pairs.add((nid, bid))
            check(g["observedInMappy"]["rows"] >= 3, "spawns %d %s: ambient group with %d observations" % (t, g["groupKey"], g["observedInMappy"]["rows"]))
            check(g["count"] == len(g["points"]) and g["points"], "spawns %d %s: count" % (t, g["groupKey"]))
            check(g["levelRange"]["value"] == [min(p["level"] for p in g["points"]), max(p["level"] for p in g["points"])], "spawns %d %s: levelRange" % (t, g["groupKey"]))
            for p in g["points"]:
                pts += 1
                check(2_000_000_000 <= p["instanceId"] < 2**31 - 1 and p["instanceId"] not in seen_ids and p["instanceId"] not in real_ids, "spawns %d: instance id %s (int32-safe, unique, not a layout id)" % (t, p["instanceId"]))
                seen_ids.add(p["instanceId"])
                check(all(bounds["min"][i] - 2 <= p["position"][i] <= bounds["max"][i] + 2 for i in range(3)), "spawns %d %d: outside the collision bounds" % (t, p["instanceId"]))
                check(1 <= p["level"] <= 60, "spawns %d %d: level %s" % (t, p["instanceId"], p["level"]))
                ar = p["aggroRaw"]
                check(ar["activeType"] == 1 and len(ar["sense"]) == len(ar["senseRange"]) and p["popIntervalRaw"] >= 5 and p["wanderingRangeRaw"] >= 0, "spawns %d %d: aggro/respawn fields" % (t, p["instanceId"]))
                check(p["clusterMembers"] >= 1 and len(p["observationIds"]) <= 20 and p["memberRadiusM"] <= 15.0 + 1e-6, "spawns %d %d: cluster" % (t, p["instanceId"]))
        check(d["counts"]["ambientPoints"] == pts and d["counts"]["ambientGroups"] == len(d["ambient"]), "spawns %d: counts" % t)
        check(d["counts"]["mappyKept"] == sum(g["observedInMappy"]["rows"] for g in d["ambient"]) + sum(x["observations"] for x in d["separate"]["lowEvidence"]), "spawns %d: kept rows != ambient + lowEvidence rows" % t)
        check(len(d["separate"]["levelSheet"]) == d["counts"]["levelSheet"], "spawns %d: levelSheet count" % t)
        check(pts >= 50, "spawns %d: too few placements (%d)" % (t, pts))


main()
print("e27 xter-hw check: %d checks, %d problems" % (checks, len(problems)))
for p in problems[:60]:
    print("  PROBLEM:", p)
sys.exit(1 if problems else 0)
