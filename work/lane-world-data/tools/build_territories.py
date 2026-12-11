"""lane-world-data: out/territories.json — territory entries (supplement keyed by TerritoryType id) for the territories the world data batches need:
the three opening instances, indoor/event territories, sibling instances, the 12 not-served instance territories, Outer La Noscea 180, Ishgard 418/419.
Every field tagged. Sources: TC TerritoryType/PlaceName/WeatherRate/ContentFinderCondition/Level sheets, data/territories/served-index.json,
state/conversion-cache/territories/<bg>/(scene/markers.json, collision/manifest.json), data/original-client/{travel/zone-lines.json,quest-battles,duties},
data/story/opening/*.json."""
import sys, os, glob, collections
sys.path.insert(0, "D:/Download/remake/work/lane-world-data/tools")
from common import *
import sh

TT_COLS = {"aetheryte": "Column5", "fixedTime": "Column6", "placeNameRegion": "Column7", "placeName": "Column9", "map": "Column10", "cfc": "Column11",
           "bgm": "Column12", "questBattleCol": "Column13", "exclusiveType": "Column18", "intendedUse": "Column19", "weatherRate": "Column20",
           "exVersion": "Column22"}
INTENDED = {0: "town", 1: "overworld", 2: "inn", 3: "dungeon", 4: "variant-dungeon", 5: "gold-saucer", 6: "opening", 7: "bountiful-fields", 8: "raid", 9: "trial", 10: "wedding",
            13: "housing-outdoor", 14: "housing-indoor", 15: "raid-2", 16: "alliance-raid", 17: "event?", 18: "pvp?", 20: "island?", 21: "?", 22: "?", 23: "?", 28: "?", 29: "quest-battle?"}

tt = sh.read("TerritoryType").rows
pn = sh.read("PlaceName").rows
wr = sh.raw("WeatherRate").rows
wth = sh.raw("Weather").rows
cfc_rows = sh.raw("ContentFinderCondition").rows
served = jl(ROOT / "data/territories/served-index.json")["territories"]
terr_info = jl(ROOT / "work/lane-msq/out/territory-info.json")
zl = jl(ROOT / "data/original-client/travel/zone-lines.json")["zoneLines"]
zl_by_bg = collections.defaultdict(list)
for z in zl:
    zl_by_bg[z["bg"]].append(z)
qb = collections.defaultdict(list)
for f in glob.glob(str(ROOT / "data/original-client/quest-battles/*.json")):
    d = jl(f)
    if "questBattleId" not in d:
        continue
    for t in d["territory"]["territoryTypeIds"]:
        qb[t].append(dict(questBattleId=d["questBattleId"], questId=d["quest"]["id"], quest=d["quest"]["name"], timeLimit=d["sheet"]["timeLimit"], levelSync=d["sheet"]["levelSync"]))
opening = {c: jl(ROOT / ("data/story/opening/%s.json" % c)) for c in ("uldah", "gridania", "limsa")}
OPEN = {182: "uldah", 183: "gridania", 181: "limsa"}


def coll_bounds(bg):
    p = ROOT / ("state/conversion-cache/territories/%s/collision/manifest.json" % bg)
    if p.exists():
        return jl(p).get("bounds")
    return None


def markers(bg):
    p = ROOT / ("state/conversion-cache/territories/%s/scene/markers.json" % bg)
    return jl(p)["markers"] if p.exists() else None


def pops(T, bg):
    lv = [dict(levelRow=k, position=[r4(r["x"]), r4(r["y"]), r4(r["z"])], yaw=r4(r["yaw"]), radius=r4(r["radius"]), evidence="sheet(Level Type 5, Territory %d)" % T)
          for k, r in sorted(level_by(T, 5))]
    mk = []
    m = markers(bg) if bg else None
    if m:
        for p in m.get("popRanges", []):
            mk.append(dict(instanceId=p["InstanceId"], layer=p["layer"], layerSets=p.get("layerSets"), popType=p["nativeData"].get("PopType"),
                           position=[r4(x) for x in p["position"]], evidence="client-layout (PopRange; bg shared by %s)" % (m and "all its territory types")))
    return lv, mk


def build(T):
    r = tt[T]
    bgpath = r["Column1"]
    parts = bgpath.split("/")
    bgcode = parts[-1] if parts else None
    e = dict(territory=T, territoryName=r["Column0"], bg=bgcode, bgPath=bgpath, tag="sheet(TerritoryType Column0/Column1)")
    pid = r[TT_COLS["placeName"]]
    e["placeName"] = dict(id=pid, name=pn.get(pid, {}).get("Name"), tag="sheet(TerritoryType Column9 -> PlaceName)")
    rid = r[TT_COLS["placeNameRegion"]]
    e["placeNameRegion"] = dict(id=rid, name=pn.get(rid, {}).get("Name"), tag="sheet(TerritoryType Column7)")
    e["map"] = dict(id=r[TT_COLS["map"]], tag="sheet(TerritoryType Column10)")
    e["aetheryteRow"] = dict(id=r[TT_COLS["aetheryte"]], tag="sheet(TerritoryType Column5; 0/-1 = none)")
    e["intendedUse"] = dict(id=r[TT_COLS["intendedUse"]], label=INTENDED.get(r[TT_COLS["intendedUse"]]), tag="sheet(TerritoryType Column19); label inferred (EXDSchema TerritoryIntendedUse, unverified for 6/17/29)")
    e["exVersion"] = dict(id=r[TT_COLS["exVersion"]], tag="sheet(TerritoryType Column22)")
    e["music"] = dict(bgmId=r[TT_COLS["bgm"]], tag="sheet(TerritoryType Column12 = BGM row id)", note="BGM file path not read (TC BGM sheet returns no columns); client conversion cache music/music.json holds the zone music layers")
    wrid = r[TT_COLS["weatherRate"]]
    wrow = wr.get(wrid)
    if wrow:
        ids = [wrow["Column%d" % i] for i in range(8)]
        rates = [wrow["Column%d" % i] for i in range(8, 16)]
        e["weather"] = dict(weatherRateId=wrid, entries=[dict(weatherId=w, name=(wth.get(w) or {}).get("Column0"), rate=x) for w, x in zip(ids, rates) if x],
                            tag="sheet(TerritoryType Column20 -> WeatherRate: Column0-7 weather ids, Column8-15 rates; reading of the columns by position, inferred)")
    else:
        e["weather"] = dict(weatherRateId=wrid, entries=[], tag="missing (no WeatherRate row)")
    cid = r[TT_COLS["cfc"]]
    e["contentFinderCondition"] = dict(id=cid, name=(cfc_rows.get(cid) or {}).get("Column0") if cid else None, tag="sheet(TerritoryType Column11 -> ContentFinderCondition Column0)")
    e["exclusiveType"] = dict(id=r[TT_COLS["exclusiveType"]], tag="sheet(TerritoryType Column18)")
    e["fixedTime"] = dict(value=r[TT_COLS["fixedTime"]], tag="sheet(TerritoryType Column6; -1 = none, else HHMM)")
    e["questBattles"] = dict(items=qb.get(T, []), tag="client-sheet (data/original-client/quest-battles territory.territoryTypeIds)")
    s = served.get(bgcode)
    ti = terr_info.get(str(T))
    e["served"] = dict(bgServedIndex=bool(s and s.get("served")), servedKind=s.get("served") if s else None, canonicalTerritory=s.get("territoryId") if s else None,
                       notServedReason=s.get("notServedReason") if s else "bg not in served-index (no baked pack)", siblings=s.get("siblings") if s else None,
                       collision=s.get("collision") if s else False, markers=s.get("markers") if s else False,
                       viaSibling=bool(ti and ti.get("servedViaSibling")), tag="data/territories/served-index.json + work/lane-msq/out/territory-info.json")
    e["bounds"] = dict(collision=coll_bounds(bgcode), tag="layout (collision manifest bounds of the whole bg, shared by its territory types)" if coll_bounds(bgcode) else "missing (no collision pack for this bg)")
    lv, mk = pops(T, bgcode)
    e["popPoints"] = dict(levelRows=lv, markerPopRanges=mk if len(mk) <= 80 else mk[:80], markerPopRangeCount=len(mk))
    # exits
    z = [dict(exitInstanceId=x["exitInstanceId"], layerSets=x["layerSets"], position=x["position"], scale=x["scale"], destTerritory=x["destTerritory"], destTerritoryName=x["destTerritoryName"],
              destInstanceId=x["destInstanceId"], destPosition=x["destPosition"], destFacing=x["destFacing"], runningDirection=x.get("runningDirection"))
         for x in zl_by_bg.get(bgcode, [])]
    e["exits"] = dict(items=z, tag="client-layout (travel/zone-lines.json ExitRange + paired PopRange) for the bg; sibling territories share the bg's ExitRanges (layerSets raw)" if z else "none: bg has no ExitRange in zone-lines.json (instance/indoor: leave by director or Warp)")
    # entry
    entry = dict(position=None, tag="missing")
    if T in OPEN:
        o = opening[OPEN[T]]
        df = {k: dict(levelId=v["levelId"], position=v.get("position"), radius=v.get("radius"), levelType=v.get("levelType"), npc=v.get("npc"), unresolved=v.get("unresolved") or v.get("note")) for k, v in o["defines"].items() if isinstance(v, dict) and "levelId" in v}
        e["openingDefines"] = dict(items=df, bgm=[v for k, v in o["defines"].items() if "BGM" in k], tag="sheet(Opening/Level) via data/story/opening/%s.json" % OPEN[T])
        ret = [v for k, v in df.items() if "SEQ_1_CLOSED_RETURN" in k]
        if ret:
            entry = dict(position=ret[0]["position"], yaw=None, tag="inferred: POS_SEQ_1_CLOSED_RETURN_1 (the Level row the opening script moves the character back to, beside the first-quest NPC); the real first-login spawn is NOT in the data (docs/opening-flow.md 'unknown')")
        e["openingNote"] = "territory type %d = opening instance of %s; ordinary %s layers/zone lines apply or not: unknown" % (T, OPEN[T], bgcode)
    else:
        cand = [p for p in mk if any(w in (p["layer"] or "").lower() for w in ("zone", "start", "entry", "in_", "pop_in"))]
        if cand:
            entry = dict(position=cand[0]["position"], layer=cand[0]["layer"], tag="inferred: PopRange of layer name containing zone/start/entry (layout)")
        elif lv:
            entry = dict(position=lv[0]["position"], tag="inferred: first Level Type 5 row of the territory")
        elif mk and len(mk) <= 3:
            entry = dict(position=mk[0]["position"], layer=mk[0]["layer"], tag="inferred: only PopRange of the bg")
    e["entry"] = entry
    e["npcFile"] = os.path.exists(OUT / "npcs" / ("%d.json" % T)) or os.path.exists(ROOT / ("data/original-client/npcs/%d.json" % T))
    return e


if __name__ == "__main__":
    ts = sorted({int(os.path.basename(f)[:-5]) for f in glob.glob(str(OUT / "npcs/*.json")) + glob.glob(str(OUT / "spawns/*.json"))} | {1036, 1037, 1039, 1040, 1041, 1042, 1043, 1044, 1046, 1047, 1053, 331, 335})
    res = []
    for T in ts:
        if T in tt:
            res.append(build(T))
    jd(dict(schema="original-client-territories-supplement/1", status="engineering data; nothing run in a client", counts=dict(territories=len(res)),
            note="keyed by TerritoryType id; merge by id into data/original-client/travel/territories.json (which has the travel flags) or load beside it", territories=res), OUT / "territories.json")
    print(len(res))
