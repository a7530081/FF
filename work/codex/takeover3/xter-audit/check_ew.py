"""Checker for the xter-ew data (data/original-client/ew-territories/**).  Read-only.

Usage: python -I -B -X utf8 check_ew.py [--root <tree holding data/original-client/ew-territories>] [--selftest]
  --root  default: the lane stage dir next to this script (../stage) or, when run from the audit directory, the repository (XTER_REPO or <repo>)
Inputs re-read independently of the builder: installed TC sheets (TerritoryType, PlaceName, WeatherRate, BNpcName, Warp, Aetheryte), the world evidence pack
(Mappy rows by observation id, AkuTrack), data/original-client/weather/weather-rates.json, the loader contract of FieldWorld.OriginalSpawns.cs (key list below).
"""
import sys, os, json, gzip, math, copy, collections
from pathlib import Path
AUDIT_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from xter_inputs import tc_tables, weather_rows

TC_TABLES = tc_tables(AUDIT_ROOT)

REPO = Path(os.environ.get("XTER_REPO", str(AUDIT_ROOT)))
HERE = Path(__file__).resolve().parent
args = sys.argv[1:]
ROOT = Path(args[args.index("--root") + 1]).resolve() if "--root" in args else (HERE.parent / "stage" if (HERE.parent / "stage").exists() else REPO)
SELFTEST = "--selftest" in args
sys.path.insert(0, str(REPO / "tools/original-client/travel"))
sys.path.insert(0, str(REPO / "tools/job_audit"))
import _sheets as S
S.ROOT, S.EXD = AUDIT_ROOT, TC_TABLES
S.SRC_DIRS = [AUDIT_ROOT / path for path in ('tools/territory/transport/schemas_src','tools/territory/npcs/schemas_src',
        'tools/engine_route/travel_schemas','work/world-evidence-pack/v2/research_completion/combat_stats/repositories/xivdev__EXDSchema/source')]
import tempfile
S.EXPANDED = Path(tempfile.mkdtemp(prefix="xterew_schemas_"))
from local_excel import read_sheet  # noqa: E402

D = ROOT / "data/original-client/ew-territories"
PACK = REPO / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence"
AKU = REPO / "work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz"
TABLES = TC_TABLES
WANTED = [621, 635, 737, 813, 815, 817, 819, 820, 844, 952, 956, 957, 958, 959, 960, 961, 962, 963, 969, 970, 973, 974, 978, 987, 992, 995,
          997, 1010, 1011, 1012, 1013, 1014, 1024, 1026, 1027, 1028, 1029, 1030, 1031, 1050, 1056, 1057, 1070, 1071, 1077, 1078, 1089,
          1091, 1092, 1095, 1097, 1119, 1120, 1125, 1126, 1140, 1159, 1160, 1161, 1162, 1164, 1168, 1177, 1181, 1184]
POINT_KEYS = ["instanceId", "position", "rotationRad", "level", "layer", "layerGroupId", "wanderingRangeRaw", "popIntervalRaw", "nonpopRaw",
              "invalidRepopRaw", "horizontalPopRangeRaw", "aggroRaw", "moveAiRaw", "normalAiRaw", "behaviorTerritoryRangeRaw", "serverPathId"]

TT = S.read("TerritoryType", named=False).rows
PN = S.read("PlaceName").rows
WR = weather_rows(S)
NAMES = read_sheet(TABLES, "BNpcName", source_columns={0})
WARP = S.read("Warp").rows
AE = S.read("Aetheryte").rows
SPAWN_T = [10 ** 9]  # filled below


def load(p):
    return json.loads(Path(p).read_text("utf-8"))


def jrows(path):
    with gzip.open(path, "rt", encoding="utf-8") as h:
        for line in h:
            yield json.loads(line)


_mappy = None
_aku = None


def mappy_by_id():
    global _mappy
    if _mappy is None:
        _mappy = {r["observation_id"]: r for r in jrows(PACK / "tables/mappy_actor_observations.jsonl.gz") if r["territory_id"] in {621, 813, 815, 817, 956, 957, 958, 959, 960, 961}}
    return _mappy


def bgname(path):
    return path.rsplit("/level/", 1)[0].rsplit("/", 1)[1]


def checks(served, terr, spawns):
    """Return a list of (name, [problems])."""
    out = []

    def add(name, probs):
        out.append((name, probs))

    # 1 scope
    p = []
    ids = [x["territory"] for x in terr["territories"]]
    if ids != WANTED:
        p.append(f"territory list differs from the 65 wanted ids: missing {sorted(set(WANTED) - set(ids))} extra {sorted(set(ids) - set(WANTED))}")
    add("scope: 65 territories of blk-npcs-ew / x-ew-1..4", p)
    # 2 sheet identity
    p = []
    for x in terr["territories"]:
        r = TT[x["territory"]]
        if x["name"] != PN.get(r["Column9"], {}).get("Name", "") or x["bgCode"] != r["Column0"] or x["map"] != r["Column10"] or x["intendedUse"] != r.get("Column19", 0):
            p.append(f"{x['territory']}: name/bg/map/use differs from the TerritoryType row")
        if x["aetherCurrentCompFlgSet"] != r.get("Column25", 0) or x["mountAllowed"] != bool(r.get("Column33", False)):
            p.append(f"{x['territory']}: flight set or mount flag differs")
    add("territory records equal the TerritoryType/PlaceName rows", p)
    # 3 served index
    p = []
    bgs = {bgname(TT[t]["Column1"]) for t in WANTED}
    if set(served["territories"]) != bgs:
        p.append(f"bg set differs ({len(served['territories'])} vs {len(bgs)})")
    for bg, e in served["territories"].items():
        rows = sorted(t for t, r in TT.items() if r.get("Column1") and bgname(r["Column1"]) == bg)
        if e["siblings"] != rows:
            p.append(f"{bg}: siblings differ from the sheet")
        if e["territoryId"] not in rows:
            p.append(f"{bg}: canonical {e['territoryId']} is not a sibling")
        use = TT[e["territoryId"]].get("Column19", 0)
        path = e["bgPath"]
        indoor = "/evt/" in path or "/twn/" in path
        want = None if bg.endswith("fa") else "town" if use == 0 else "field" if use == 1 else "indoor" if indoor else None
        if e["wouldServe"] != want:
            p.append(f"{bg}: wouldServe {e['wouldServe']} but the rule gives {want}")
        if e["served"] is not None and not (e["collision"] and e["markers"]):
            p.append(f"{bg}: served without a baked pack")
        if (e["collision"] and e["markers"]) != (e["served"] is not None and want is not None) and e["served"] is not None:
            p.append(f"{bg}: served flag inconsistent with pack")
    add("served-index-ew: classification rule of tools/server/build_served_index.py, siblings, no served-without-pack", p)
    # 4 weather
    p = []
    wfile = load(REPO / "data/original-client/weather/weather-rates.json")["territories"]
    for x in terr["territories"]:
        t = x["territory"]
        rid = TT[t].get("Column20", 0)
        cum, acc = [], 0
        for i in range(8):
            if WR.get(rid, {}).get(f"Rate{i}"):
                acc += WR[rid][f"Rate{i}"]
                cum.append([WR[rid][f"Weather{i}"], acc])
        got = [[e[0], e[1]] for e in x["weather"]["cumulativeEntries"]]
        ref = [[e[0], e[1]] for e in wfile[str(t)]["entries"]]
        if x["weather"]["weatherRateId"] != rid or got != cum or ref != cum:
            p.append(f"{t}: weather rate {rid} differs (record {got}, sheet {cum}, weather-rates.json {ref})")
        if not cum or cum[-1][1] != 100:
            p.append(f"{t}: cumulative weather does not end at 100: {cum}")
    add("weather: every territory equals the WeatherRate sheet and weather-rates.json, totals 100", p)
    # 5 aetherytes / warps
    p = []
    for x in terr["territories"]:
        t = x["territory"]
        sheet = sorted(a for a, r in AE.items() if r.get("Territory") == t)
        if sorted(a["aetheryteId"] for a in x["aetherytes"]) != sheet:
            p.append(f"{t}: aetheryte rows differ from the Aetheryte sheet")
        wsheet = sorted(w for w, r in WARP.items() if r.get("TerritoryType") == t)
        if sorted(w["warpRow"] for w in x["warps"]) != wsheet:
            p.append(f"{t}: Warp rows differ from the Warp sheet")
        for a in x["aetherytes"]:
            if a["isAetheryte"] and a["arrival"] is None:
                p.append(f"{t}: aetheryte {a['aetheryteId']} has no arrival (zone line/aetheryte supplement of blk-npcs-ew missing?)")
    add("aetherytes/warps equal the Aetheryte and Warp sheets; aetherytes have arrival positions", p)
    # 6 zone lines
    p = []
    zf = REPO / "work/e27/lanes/blk-npcs-ew/stage/data/original-client/travel/zone-lines-ew.json"
    if zf.exists():
        zl = load(zf)["zoneLines"]
        for x in terr["territories"]:
            want = sorted((z["exitInstanceId"], z["destTerritory"], z["destInstanceId"]) for z in zl if z["territory"] == x["territory"])
            got = sorted((z["exitInstanceId"], z["destTerritory"], z["destInstanceId"]) for z in x["zoneLinesOut"])
            if want != got:
                p.append(f"{x['territory']}: zone lines differ from lane blk-npcs-ew")
            for z in x["zoneLinesOut"]:
                if not z["paired"] or not z["destPosition"]:
                    p.append(f"{x['territory']}: zone line {z['exitInstanceId']} has no paired destination")
    else:
        p.append("note: lane blk-npcs-ew stage file not found; zone lines not cross-checked")
    add("zone lines equal lane blk-npcs-ew zone-lines-ew.json, all paired", p)
    # 7 flight
    p = []
    for x in terr["territories"]:
        f = x["flight"]
        r = TT[x["territory"]]
        if r.get("Column25", 0) and f is None:
            p.append(f"{x['territory']}: has a comp flag set but no flight block")
        if f and not f["setNamesThisTerritory"] and x["intendedUse"] == 1:
            p.append(f"{x['territory']}: field whose comp flag set names territory {f['setTerritory']}")
    add("flight: comp flag set rows present for fields; set names the field", p)
    # 8 spawns
    p, q = [], []
    mp = mappy_by_id()
    seen = set()
    for t, doc in sorted(spawns.items()):
        if doc["territory"]["territoryType"] != t:
            p.append(f"{t}: territory id in file differs")
        ids = set()
        for g in doc["ambient"]:
            name_id = g["bnpcName"]["id"]["value"]
            if g["bnpcName"]["tcName"]["value"] != NAMES.rows.get(name_id, {}).get("Column0"):
                p.append(f"{t} {g['groupKey']}: tcName is not the BNpcName {name_id} text")
            if not g["points"]:
                p.append(f"{t} {g['groupKey']}: empty group")
            for pt in g["points"]:
                miss = [k for k in POINT_KEYS if k not in pt]
                if miss or not {"activeType", "sense", "senseRange"} <= set(pt["aggroRaw"]):
                    p.append(f"{t} {g['groupKey']}: point lacks loader keys {miss}")
                    continue
                if pt["instanceId"] in ids:
                    p.append(f"{t}: duplicate instanceId {pt['instanceId']}")
                ids.add(pt["instanceId"])
                if not isinstance(pt["level"], int) or pt["level"] <= 0 or len(pt["position"]) != 3:
                    p.append(f"{t} {pt['instanceId']}: bad level/position")
                cl = next((c for cg in doc["candidateClusters"] if cg["bnpcName"]["id"]["value"] == name_id and cg["bnpcBase"]["value"] == g["bnpcBase"]["value"]
                           for c in cg["clusters"] if c["clusterId"] == pt["clusterId"]), None)
                if cl is None:
                    p.append(f"{t} {pt['instanceId']}: cluster {pt.get('clusterId')} missing")
                    continue
                obs = [mp.get(o) for o in cl["observationIds"]]
                if cl["members"] <= 50 and any(o is None for o in obs):
                    p.append(f"{t} {pt['instanceId']}: observation id not in the Mappy table")
                    continue
                for o in obs:
                    if o and (o["territory_id"] != t or o["bnpc_name_id"] != name_id or o["bnpc_base_id"] != g["bnpcBase"]["value"]):
                        p.append(f"{t} {pt['instanceId']}: observation {o['observation_id']} is another territory/name/base")
                if obs and cl["members"] <= 50:
                    cen = [sum(o["world_" + a] for o in obs) / len(obs) for a in "xyz"]
                    if math.dist(cen, pt["position"]) > 0.05:
                        p.append(f"{t} {pt['instanceId']}: position is not the centroid of its observations ({math.dist(cen, pt['position']):.2f} m)")
                    if pt["level"] not in {o["actor_level_raw"] for o in obs}:
                        p.append(f"{t} {pt['instanceId']}: level {pt['level']} not among observed levels")
            hp = g["hp"]["value"]
            for row in hp or []:
                if row["minMaxHp"] > row["maxMaxHp"] or not row["distinctMaxHp"]:
                    p.append(f"{t} {g['groupKey']}: hp row malformed")
        for cg in doc["candidateClusters"]:
            if cg["bnpcName"]["tcName"]["value"] != NAMES.rows.get(cg["bnpcName"]["id"]["value"], {}).get("Column0"):
                p.append(f"{t} {cg['groupKey']}: candidate name differs from BNpcName")
        seen.add(t)
    for t in (956, 957, 958, 959, 960, 961):
        if t not in spawns:
            p.append(f"{t}: field with Mappy observations has no spawn file")
    if set(spawns) != set(range(956, 962)):
        p.append("EW spawn territory ownership differs; 621 and 813/815/817 have other owners")
    add("spawns: names verbatim, loader keys, ids unique, points = centroid of their Mappy observations, level observed", p)
    # 9 no town/instance spawn
    p = [f"{t}: spawn file for a non-field territory" for t in spawns if TT[t].get("Column19") != 1]
    add("spawns only for intended-use-1 fields", p)
    return out


def read_all(d):
    served = load(d / "served-index-ew.json")
    terr = load(d / "territories-ew.json")
    spawns = {int(f.stem): load(f) for f in sorted((d / "spawns-ew").glob("[0-9]*.json"))}
    return served, terr, spawns


def run(label, served, terr, spawns):
    res = checks(served, terr, spawns)
    bad = 0
    for name, probs in res:
        real = [x for x in probs if not x.startswith("note:")]
        bad += len(real)
        print(("PASS " if not real else "FAIL ") + label + name + (("  [" + str(len(real)) + "]") if real else ""))
        for x in probs[:6]:
            print("     ", x)
    return bad, res


served, terr, spawns = read_all(D)
bad, _ = run("", served, terr, spawns)
if SELFTEST:
    def planted(fn):
        s, t, sp = copy.deepcopy(served), copy.deepcopy(terr), copy.deepcopy(spawns)
        fn(s, t, sp)
        return run("[mutant] ", s, t, sp)[0] > 0

    first = min(spawns)
    muts = {
        "wrong tcName": lambda s, t, sp: sp[first]["ambient"][0].update({"bnpcName": {**sp[first]["ambient"][0]["bnpcName"], "tcName": {"value": "XX"}}}),
        "level 0": lambda s, t, sp: sp[first]["ambient"][0]["points"][0].update({"level": 0}),
        "duplicate instance": lambda s, t, sp: sp[first]["ambient"][0]["points"].append(dict(sp[first]["ambient"][0]["points"][0])),
        "point moved 5 m": lambda s, t, sp: sp[first]["ambient"][0]["points"][0]["position"].__setitem__(0, sp[first]["ambient"][0]["points"][0]["position"][0] + 5),
        "missing loader key": lambda s, t, sp: sp[first]["ambient"][0]["points"][0].pop("popIntervalRaw"),
        "territory removed": lambda s, t, sp: t["territories"].pop(3),
        "weather changed": lambda s, t, sp: t["territories"][3]["weather"]["cumulativeEntries"].pop(),
        "served kind wrong": lambda s, t, sp: next(iter(s["territories"].values())).update({"wouldServe": "town" if next(iter(s["territories"].values()))["wouldServe"] != "town" else "field"}),
        "spawn file for a town": lambda s, t, sp: sp.__setitem__(819, {**copy.deepcopy(sp[first]), "territory": {"territoryType": 819}}),
        "aetheryte dropped": lambda s, t, sp: next(x for x in t["territories"] if x["aetherytes"])["aetherytes"].pop(),
    }
    caught = sum(planted(f) for f in muts.values())
    print(f"selftest: {caught}/{len(muts)} planted mistakes caught")
    if caught != len(muts):
        bad += 1
print("RESULT", "OK" if bad == 0 else f"{bad} problems")
sys.exit(1 if bad else 0)
