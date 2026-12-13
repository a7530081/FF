"""blk-npcs-hw builder. Generates NPC placement tables (schema original-client-npcs/1) plus zone-line and aetheryte supplements for the
Heavensward territories that the x-hw-1..4 lanes list as unserved. NEW files only, written under a stage dir (never the main tree).

Usage: build_blk_npcs_hw.py <stage dir> <work dir>
  stage dir : receives data/original-client/... new files and tools/original-client/e27_blk_npcs_hw/*
  work dir  : scratch for intermediate sources (data/territories/npcs-style bg sources, redirected schema expansion)

Generator chain (reused, not rewritten; the two generators are run through text-patched copies so nothing is written into the repo):
  1. tools/territory/npcs/build_npcs.py            (territory-npcs/2026-12-05.1)   bg source files   (patch: output dir, schema dir, extra bgs,
                                                    chairMarkers .get)
  2. work/lane-world-data/tools/build_npcs_world.py                                  original-client-npcs/1 (patch: output dirs, mode "canonical",
                                                    dropped-marker counter)
  3. tools/original-client/travel/build_travel_data.py logic for zone lines / aetherytes, restricted to non-ARR bgs (the original is ARR only).
Inputs are read-only: state/conversion-cache/territories/<bg>/scene/markers.json, TC sheets, data/original-client/quests/index-by-territory.json,
the nj4h96 index (path existence only). No archive is opened and no scene is converted.
"""
import sys, os, json, glob, math, re, shutil, collections, hashlib, importlib
from pathlib import Path

ROOT = Path(os.environ.get("E27_ROOT") or Path(__file__).resolve().parents[3]).resolve()
NJ = Path(os.environ.get("E27_NJ") or ROOT.parent / "nj4h96").resolve()
TOOL_DIR = Path(__file__).resolve().parent
WORLD_TOOLS = ROOT / "work/lane-world-data/tools"
CACHE = ROOT / "state/conversion-cache/territories"
sys.dont_write_bytecode = True

# canonical territory of a cached bg (first TerritoryType of the scene that the x-hw lanes use); mode single = the bg holds one TerritoryType
CANON = {397: "r2f1", 398: "d2f1", 399: "d2f2", 400: "d2f3", 401: "a2f1", 402: "a2f2", 419: "r2t2", 478: "d2t1",
         428: "r2e3", 433: "r2e4", 463: "d2e3", 636: "l1e3"}
# TerritoryType ids that share the bg of another territory (quest battle / duty copies, Level rows decide membership)
SIBLING = {455: "a2f1", 461: "a2f1", 459: "a2f2", 479: "r2f1", 485: "d2f2", 458: "r2t1", 533: "r1f1"}
# listed by the x-hw lanes, bg has no marker cache in this repository
NO_CACHE = [432, 436, 437, 456, 457, 460, 462, 507, 513, 559, 569, 592, 633, 1064, 1065, 1066, 1109, 1110, 1111, 1112, 1113, 1114]
SERVED_BEFORE = {418}      # data/original-client/npcs/418.json exists at HEAD (zone lines / aetherytes of 418 are still added to the supplement)
UNION_LISTED = sorted(set(CANON) | set(SIBLING) | set(NO_CACHE) | {293, 398, 400})


def log(*a):
    print(*a, flush=True)


# ------------------------------------------------------------------------------------------------ stage 1: bg sources
def stage1_sources(work: Path):
    src = work / "src"
    src.mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "data/territories/npcs/index.json", src / "index.json")
    exp = work / "schemas_expanded_npcs"
    exp.mkdir(exist_ok=True)
    text = (ROOT / "tools/territory/npcs/build_npcs.py").read_text("utf-8")
    reps = [
        ('HERE = Path(__file__).resolve().parent', 'HERE = Path(%r)' % (ROOT / "tools/territory/npcs").as_posix()),
        ('OUT = ROOT / "data/territories/npcs"', 'OUT = Path(%r)' % src.as_posix()),
        ('S.EXPANDED = HERE / "schemas_expanded"', 'S.EXPANDED = Path(%r)' % exp.as_posix()),
        ('SUBSET = False', 'EXTRA_BGS.update(%r)\nSUBSET = False' % {bg: t for t, bg in {**CANON, 458: "r2t1"}.items()}),
        ('m["markers"]["chairMarkers"]', 'm["markers"].get("chairMarkers", [])'),
    ]
    for a, b in reps:
        assert text.count(a) == 1, a
        text = text.replace(a, b)
    bgs = sorted({*CANON.values(), "r2t1"})
    argv = sys.argv
    sys.argv = ["build_npcs.py", "--bgs", ",".join(bgs)]
    try:
        g = {"__name__": "__main__", "__file__": str(ROOT / "tools/territory/npcs/build_npcs.py")}
        exec(compile(text, "build_npcs_patched", "exec"), g)
    finally:
        sys.argv = argv
    return src


# ------------------------------------------------------------------------------------------------ stage 2: world files
def load_world(work: Path, src: Path):
    """Import build_npcs_world with its output/build/schema locations redirected to scratch and mode 'canonical' added."""
    build = work / "build"
    (build / "npc-src").mkdir(parents=True, exist_ok=True)
    for f in src.glob("*.json"):
        if f.name != "index.json":
            shutil.copy(f, build / "npc-src" / f.name)
    shutil.copy(ROOT / "work/lane-world-data/build/level.json", build / "level.json")
    # sheet helper with schema expansion redirected
    sys.path.insert(0, str(WORLD_TOOLS))
    sys.path.insert(0, str(WORLD_TOOLS / "npcs"))
    import sh
    exp = work / "schemas_expanded_sh"
    exp.mkdir(exist_ok=True)
    sh.S.EXPANDED = exp
    text = (WORLD_TOOLS / "build_npcs_world.py").read_text("utf-8")
    reps = [
        ('single = len(d["territoryTypes"]) == 1', 'single = len(d["territoryTypes"]) == 1 or mode == "canonical"'),
        ('elif mode == "single":\n            member, mtag = True, "layout: bg %s holds only TerritoryType %s" % (bg, d["territoryTypes"])',
         'elif mode in ("single", "canonical"):\n            member, mtag = True, ("layout: bg %s holds only TerritoryType %s" % (bg, d["territoryTypes"]) if mode == "single" else '
         '"layout: canonical territory %d of bg %s (bg also serves %s); every marker of the bg, as the lane-events 2.0 files" % (T, bg, d["territoryTypes"]))'),
        ('        if not member:\n', '        if not member:\n            DROPPED[T] += 1\n'),
        ('        if mode != "single":\n            break', '        if mode not in ("single", "canonical"):\n            break'),
        ('if mode == "single" and T != 212:', 'if mode in ("single", "canonical") and T != 212:'),
        ('_src = {}\n', '_src = {}\nDROPPED = collections.Counter()\n\n\ndef _rel(p):\n    try:\n        return str(p.relative_to(ROOT)).replace("\\\\", "/")\n    except ValueError:\n        return "data/territories/npcs/%s (regenerated by e27-blk-npcs-hw stage 1; not in the repository)" % p.name\n'),
        ('str(srcpath.relative_to(ROOT)).replace("\\\\", "/")', '_rel(srcpath)'),
    ]
    for a, b in reps:
        assert text.count(a) == 1, a
        text = text.replace(a, b)
    # redirect the module globals that `from common import *` copied
    text = re.sub(r'(?m)^sys\.path\.insert\(0, "[^"]*/work/lane-world-data/tools"\)$',
                  lambda _: "sys.path.insert(0, %r)" % WORLD_TOOLS.as_posix(), text)
    mod = type(sys)("bnw_patched")
    mod.__file__ = str(WORLD_TOOLS / "build_npcs_world.py")
    mod.__dict__["__name__"] = "bnw_patched"
    exec(compile(text, "build_npcs_world_patched", "exec"), mod.__dict__)
    common = sys.modules["common"]
    mod.OUT = work / "out"
    mod.BUILD = build
    common.OUT, common.BUILD = mod.OUT, build          # level_rows() reads common.BUILD
    common._level = None
    (mod.OUT / "npcs").mkdir(parents=True, exist_ok=True)
    return mod, sh


def stage2_world(work, src, stage):
    mod, sh = load_world(work, src)
    # the generator's own Level cache, re-read for checks below
    cfg = {}
    for t, bg in CANON.items():
        tts = json.loads((build_src(work, bg)).read_text("utf-8"))["territoryTypes"]
        cfg[t] = (bg, "single" if len(tts) == 1 else "canonical")
    cfg[455] = ("a2f1", "level")
    cfg[458] = ("r2t1", "level")
    mod.CFG.update(cfg)
    counts = {}
    for t in sorted(cfg):
        if t in (455, 458):
            # only when the Level sheet has type 8 or 45 rows for this id (otherwise the file would be empty)
            n = sum(1 for _, r in mod.level_by(t) if r["type"] in (8, 45))
            if not n:
                counts[t] = None
                continue
        counts[t] = mod.build(t)
        f = mod.OUT / "npcs" / ("%d.json" % t)
        if counts[t]["npcs"] == 0 and counts[t]["eobjsNamed"] == 0:
            f.unlink()          # nothing nameable to place: no file (reported in the register)
            log(t, "no named NPC or EObj, no file", json.dumps(counts[t], ensure_ascii=False))
            counts[t] = dict(counts[t], noFile=True)
            continue
        doc = json.loads(f.read_text("utf-8"))
        doc["counts"]["droppedNotMember"] = mod.DROPPED[t]
        doc["builder"] = "work/e27/lanes/blk-npcs-hw/build_blk_npcs_hw.py (patched copies of tools/territory/npcs/build_npcs.py and work/lane-world-data/tools/build_npcs_world.py)"
        f.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        log(t, cfg[t], json.dumps(doc["counts"], ensure_ascii=False))
    return mod, sh, counts


def build_src(work, bg):
    return work / "build" / "npc-src" / ("%s.json" % bg)


# ------------------------------------------------------------------------------------------------ stage 2b: Level-only territories
def stage2b_level_only(mod, sh, work):
    """Territories without a marker cache: placement = Level sheet rows (type 8 NPC, type 45 EObj), name = ENpcResident / EObjName,
    appearance and handlers from the same ENpcBase when any bg source holds it (mod.base_index), else null (recorded)."""
    out = {}
    rows = mod.level_rows()
    tt = sh.raw("TerritoryType").rows
    for T in NO_CACHE:
        lv8 = {k: r for k, r in mod.level_by(T, 8)}
        lv45 = {k: r for k, r in mod.level_by(T, 45)}
        if not lv8 and not lv45:
            out[T] = None
            continue
        bgname = tt[T]["Column0"]
        res = sh.read("ENpcResident", {r["object"] for r in lv8.values()}).rows
        npcs, unnamed = [], []
        for k, r in sorted(lv8.items()):
            b = r["object"]
            nm = res.get(b, {}).get("Singular") or res.get(b, {}).get("Column0") or None
            if not nm:
                unnamed.append(dict(levelRow=k, enpcBaseId=b))
                continue
            bi = mod.base_index().get(b)
            hs, ap, bsrc = [], None, None
            if bi:
                bsrc, bb = bi
                hs = [mod.handler(l) for l in bb["links"] if l["sheet"] in mod.ACTIONABLE]
                a = bb["appearance"]; cust = a.get("customize") or {}; eq = a.get("equipment") or {}; kind = a.get("modelKind")
                ap = dict(modelKind=kind, complete=a.get("complete"), modelCharaId=a.get("modelCharaId"),
                          customize26=[int(cust.get(f, 0)) for f in mod.CUSTOMIZE_FIELDS] if kind == "human" else None,
                          gear10=[mod.gear_u32(eq.get(s)) for s in mod.GEAR_SLOTS], main=mod.weapon_u64(eq.get("MainHand")), off=mod.weapon_u64(eq.get("OffHand")),
                          equipmentSource=a.get("equipmentSource"), raceCode=a.get("raceCode"))
            ql = [h for h in hs if h["kind"] == "Quest" and any(w in (h["role"] or "") for w in ("issuer", "target", "involved"))]
            qids = sorted({h["questId"] for h in ql})
            pol = "quest-gated" if qids else "standing"
            npcs.append(dict(enpcBaseId=b, name=nm, title=None, instanceId=k,
                             levelRow=dict(row=k, territory=T, match="levelRowOnly", distance=0.0, yaw=r["yaw"], eventId=r["eventId"], radius=r["radius"]),
                             layer=None, layerClass="level-only", layerClassSource="derived", layerSets=None,
                             position=[mod.r4(r["x"]), mod.r4(r["y"]), mod.r4(r["z"])], yaw=r["yaw"], scale=1.0,
                             spawn=dict(policy=pol, reason="no marker cache for bg %s; placement from the TC Level sheet row %d; %s" % (
                                 bgname, k, "gated by the quest links of the base" if qids else "no quest link on the base (standing)"), questIds=qids),
                             handlers=hs,
                             evidence=dict(name="client-sheet", position="sheet(Level)", handlers="client-sheet" if bi else "missing",
                                           appearance=("client-sheet via ENpcBase in %s" % bsrc) if bi else "missing",
                                           territory="sheet: Level row Territory=%d" % T),
                             appearance=ap))
        names = mod.eobj_names({r["object"] for r in lv45.values()}) if lv45 else {}
        eob = [dict(levelRow=k, eobjBaseId=r["object"], name=names.get(r["object"]) or None,
                    position=[mod.r4(r["x"]), mod.r4(r["y"]), mod.r4(r["z"])], radius=mod.r4(r["radius"]),
                    evidence="sheet(Level Type 45, Territory %d)" % T) for k, r in sorted(lv45.items())]
        doc = dict(schema="original-client-npcs/1", territory=T, bg=bgname, territoryTypes=[T], mode="level-only",
                   generatedFrom=dict(sheets=["ENpcResident", "EObjName", "Level", "TerritoryType"],
                                      builder="work/e27/lanes/blk-npcs-hw/build_blk_npcs_hw.py stage 2b (same rule as the lane-world-data level-only/promoted branch)"),
                   status="engineering data; nothing spawned or seen in the client",
                   note="No marker cache (state/conversion-cache/territories/%s) for this territory: only Level-sheet placements; layerSets absent. "
                        "Layout lgb for the bg exists in the nj4h96 index (scenes table) but was not converted in this repository." % bgname,
                   counts=dict(npcs=len(npcs), sourceMarkers=0, byPolicy=dict(collections.Counter(n["spawn"]["policy"] for n in npcs)),
                               skippedByReason={"no ENpcResident name (unnamed actor)": len(unnamed)} if unnamed else {}, aetherytes=0, eobjs=len(eob),
                               eobjsNamed=sum(1 for e in eob if e["name"]), levelOnlyNpcs=len(npcs), levelOnlyEobjs=len(eob), unattributed=0,
                               appearanceMissing=sum(1 for n in npcs if n["appearance"] is None)),
                   npcs=npcs, aetherytes=[], eobjs=[], levelOnlyNpcs=[], levelOnlyEobjs=eob, unattributed=[], unnamedLevelRows=unnamed)
        mod.jd(doc, mod.OUT / "npcs" / ("%d.json" % T))
        out[T] = doc["counts"]
        log(T, "level-only", json.dumps(doc["counts"], ensure_ascii=False))
    return out


# ------------------------------------------------------------------------------------------------ stage 3: zone lines, aetherytes
def stage3_travel(work, territories):
    import importlib.util
    spec = importlib.util.spec_from_file_location("travel_sheets_e27", ROOT / "tools/original-client/travel/_sheets.py")
    TS = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(TS)          # own module name: the world tools already loaded another `_sheets`
    exp = work / "schemas_expanded_travel"
    exp.mkdir(exist_ok=True)
    TS.EXPANDED = exp
    TT = TS.read("TerritoryType", named=False).rows
    PN = TS.read("PlaceName").rows
    AE = TS.read("Aetheryte").rows
    TELEPO = TS.read("TerritoryTypeTelepo").rows

    def pn(i):
        return PN.get(i, {}).get("Name", "") if i else ""

    def facing(m):
        return round(math.atan2(m[8], m[10]), 4)

    MARK, POP = {}, {}
    for f in sorted(glob.glob(str(CACHE) + "/*/scene/markers.json")):
        d = json.load(open(f, encoding="utf-8"))
        short = f.replace("\\", "/").split("/")[-3]
        MARK[short] = d
        for p in d["markers"].get("popRanges", []):
            POP[p["InstanceId"]] = {"bg": short, "position": [round(x, 3) for x in p["position"]], "facing": facing(p["matrix"]), "layer": p.get("layer")}
    bgs = sorted({*CANON.values(), "r2t1"})
    owner = {bg: min(t for t, b in {**CANON, 418: "r2t1"}.items() if b == bg) for bg in bgs}
    zl, gaps = [], []
    for bg in bgs:
        d = MARK[bg]
        for e in d["markers"].get("exits", []):
            n = e["nativeData"]; dest = e.get("destination") or {}
            pop = dest.get("popRange") or {}
            dpos = pop.get("position"); dface = facing(pop["matrix"]) if pop.get("matrix") else None
            if dpos is None and n.get("DestInstanceId") in POP:
                dpos = POP[n["DestInstanceId"]]["position"]; dface = POP[n["DestInstanceId"]]["facing"]
            rec = {"bg": bg, "territory": owner[bg], "territoryCandidates": d["territoryTypes"], "territoryName": pn(TT.get(owner[bg], {}).get("Column9")),
                   "exitInstanceId": e["InstanceId"], "layer": e.get("layer"), "layerSets": e.get("layerSets"),
                   "position": [round(x, 3) for x in e["position"]], "scale": [round(x, 3) for x in e["transform"]["scale"]],
                   "rotation": [round(x, 4) for x in e["transform"]["rotation"]], "shape": (e.get("trigger") or {}).get("shape"),
                   "exitType": n.get("ExitType"), "destTerritory": n.get("TerritoryType"),
                   "destTerritoryName": pn(TT.get(n.get("TerritoryType"), {}).get("Column9")) or dest.get("placeName"),
                   "destInstanceId": n.get("DestInstanceId"), "returnInstanceId": n.get("ReturnInstanceId"), "runningDirection": n.get("PlayerRunningDirection"),
                   "destPosition": dpos, "destFacing": dface, "paired": bool(dest.get("paired")) or dpos is not None,
                   "label": "client-layout (LGB ExitRange + paired PopRange)"}
            if dpos is None:
                rec["gap"] = "destination PopRange %s is not in any indexed pack marker file (destination territory %s not cached)" % (n.get("DestInstanceId"), n.get("TerritoryType"))
                gaps.append({"exitInstanceId": e["InstanceId"], "bg": bg, "destTerritory": n.get("TerritoryType"), "reason": rec["gap"]})
            zl.append(rec)
    # ARR travel file: which of these bgs are already there (to state the relation)
    arr = json.load(open(ROOT / "data/original-client/travel/zone-lines.json", encoding="utf-8"))
    arr_bgs = {r["bg"] for r in arr["zoneLines"]}
    # aetherytes: sheet rows of the listed territories (+418) and rows whose crystal marker is in one of the bgs
    crystal = collections.defaultdict(list)
    for short, d in MARK.items():
        for a in d["markers"].get("aetherytes", []):
            crystal[a["nativeData"]["ParentData"]["BaseId"]].append({"bg": short, "instanceId": a["InstanceId"], "position": [round(x, 3) for x in a["position"]]})
    want_t = set(territories) | {418}
    in_bg = {aid for aid, l in crystal.items() if any(c["bg"] in bgs for c in l)}
    aeth = []
    for rid, r in sorted(AE.items()):
        t = r["Territory"]
        if not t or not (t in want_t or rid in in_bg):
            continue
        name = pn(r["PlaceName"]); an = pn(r["AethernetName"])
        if name in ("公會房屋", "個人房屋"):
            continue
        levels = []
        for k in range(4):
            lid = r["Level%d" % k]
            if not lid:
                continue
            p = POP.get(lid)
            levels.append({"slot": k, "levelId": lid, "position": p["position"] if p else None, "facing": p["facing"] if p else None,
                           "bg": p["bg"] if p else None, "source": "client-layout (PopRange marker with this InstanceId)" if p else None,
                           "gap": None if p else "PopRange %d is in no cached marker file" % lid})
        tp = TELEPO.get(t)
        aeth.append({"aetheryteId": rid, "kind": "aetheryte" if r["IsAetheryte"] else "aethernet-shard", "name": name or an, "placeName": name, "aethernetName": an,
                     "territory": t, "territoryName": pn(TT.get(t, {}).get("Column9")), "map": r["Map"], "aethernetGroup": r["AethernetGroup"], "order": r["Order"],
                     "invisible": bool(r["Invisible"]), "requiredQuest": r["RequiredQuest"] or None,
                     "teleportListed": bool(r["IsAetheryte"]) and r["Order"] != 0,
                     "aetherstream": [r["AetherstreamX"], r["AetherstreamY"]],
                     "territoryTelepo": {"x": tp["X"], "y": tp["Y"], "expansion": tp["Expansion"], "relay": tp["Relay"]} if tp else None,
                     "arrival": next((l for l in levels if l["position"]), None), "levels": levels, "crystal": crystal.get(rid, []),
                     "label": "client-sheet (Aetheryte, PlaceName TC); positions client-layout"})
    return (dict(schema=1, kind="zone-lines-e27-hw", status="DATA ONLY; engineering check, nothing run in the client",
                 note="Supplement to data/original-client/travel/zone-lines.json (ARR bgs only). Same record shape; bgs here are the Heavensward bgs with a marker cache. "
                      "territory = lowest TerritoryType of the CANON/sibling table of this lane; the other ids in territoryCandidates share the bg.",
                 counts={"zoneLines": len(zl), "withDestination": sum(1 for r in zl if r["destPosition"]), "backgrounds": len(bgs),
                         "bgsAlreadyInArrFile": sorted(arr_bgs & set(bgs))}, gaps=gaps, zoneLines=zl),
            dict(schema=1, kind="aetherytes-e27-hw", status="DATA ONLY; engineering check, nothing run in the client",
                 note="Supplement to data/original-client/travel/aetherytes.json (which keeps only ARR territories). Same record shape. Rows = Aetheryte sheet rows whose "
                      "Territory is one of this lane's territories (or 418) or whose crystal marker lies in one of this lane's bgs.",
                 counts={"rows": len(aeth), "withArrival": sum(1 for a in aeth if a["arrival"]), "withoutArrival": sum(1 for a in aeth if not a["arrival"]),
                         "teleportListed": sum(a["teleportListed"] for a in aeth)}, aetherytes=aeth))


def nj_summary(bgfull):
    """What the completed nj4h96 index (read-only; scenes table + the parsed scene JSON it points to) holds for a bg's level lgb files.
    The parsed JSON has type/id/pos/rot/scale/baseId only (no layerSets, no exit destinations), so it is a count, not an input of the generator."""
    import sqlite3
    c = sqlite3.connect((NJ / "index/assets.sqlite").as_uri() + "?mode=ro", uri=True)
    try:
        rows = c.execute("select game_path, json from scenes where game_path like ?", ("bg/" + bgfull + "/%",)).fetchall()
        if not rows:
            rows = c.execute("select game_path, json from scenes where game_path like ?", ("bg/" + bgfull.rsplit("/level/", 1)[0] + "/level/%",)).fetchall()
    finally:
        c.close()
    out = {"lgbFiles": len(rows)}
    for gp, js in rows:
        n = gp.rsplit("/", 1)[-1][:-4]
        if n not in ("planevent", "planmap", "planlive"):
            continue
        scene = (NJ / js).resolve()
        if not scene.is_relative_to(NJ / "scenes") or scene.suffix != ".json":
            raise ValueError("unexpected scene index path")
        d = json.loads(scene.read_text("utf-8"))
        cnt = collections.Counter(i["type"] for g in d["groups"] for l in g["layers"] for i in l["instances"])
        out[n] = {k: v for k, v in cnt.items() if k in ("EventNPC", "EventObject", "ExitRange", "Aetheryte", "PopRange")}
    return out


# ------------------------------------------------------------------------------------------------ main
def main():
    stage = Path(sys.argv[1]).resolve()
    work = Path(sys.argv[2]).resolve()
    assert ROOT not in work.parents or "scratch" in str(work).lower() or "temp" in str(work).lower(), "work dir must be outside the repo"
    work.mkdir(parents=True, exist_ok=True)
    log("== stage 1: bg sources")
    src = stage1_sources(work)
    log("== stage 2: world files")
    mod, sh, counts = stage2_world(work, src, stage)
    log("== stage 2b: level-only")
    lo = stage2b_level_only(mod, sh, work)
    wrote = {}
    npc_dir = stage / "data/original-client/npcs"
    npc_dir.mkdir(parents=True, exist_ok=True)
    for f in sorted((mod.OUT / "npcs").glob("*.json"), key=lambda p: int(p.stem)):
        if (ROOT / "data/original-client/npcs" / f.name).exists():
            raise SystemExit("already at HEAD in the working tree: " + f.name)
        shutil.copy(f, npc_dir / f.name)
        wrote[int(f.stem)] = f.stat().st_size
    log("== stage 3: travel supplements")
    terr = sorted(wrote)
    zl, ae = stage3_travel(work, set(CANON) | set(SIBLING) | {418})
    ev = stage / "data/original-client/e27-blk-npcs-hw"
    ev.mkdir(parents=True, exist_ok=True)
    for name, obj in (("zone-lines.json", zl), ("aetherytes.json", ae)):
        (ev / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    # register: one row per territory the x-hw lanes list
    sys.path.insert(0, str(WORLD_TOOLS))
    tt = sh.raw("TerritoryType").rows
    pl = sh.read("PlaceName").rows
    reg = []
    for T in UNION_LISTED:
        r = tt[T]
        bgfull = r["Column1"]
        short = bgfull.split("/")[-1]
        cached = (CACHE / short / "scene/markers.json").exists()
        lv = collections.Counter(x["type"] for _, x in mod.level_by(T))
        bucket = "cached-canonical" if T in CANON else ("sibling-on-cached-bg" if T in SIBLING else ("no-marker-cache" if T in NO_CACHE else "other"))
        nj = nj_summary(bgfull)
        reg.append(dict(territory=T, name=r["Column0"], placeName=pl.get(r["Column9"], {}).get("Name"), bg=bgfull, markerCache=cached,
                        bucket=bucket, intendedUse=r["Column19"], levelRowsByType={str(k): v for k, v in sorted(lv.items())},
                        file="data/original-client/npcs/%d.json" % T if T in wrote else None,
                        counts=(counts.get(T) if T in counts and counts.get(T) else lo.get(T)),
                        nj4h96Scenes=nj))
    (ev / "register.json").write_text(json.dumps(dict(schema="e27-blk-npcs-hw/1", note="one row per territory the x-hw-1..4 lanes list as unserved; file null = nothing to place or not generated (see STATUS.md)",
                                                      territories=reg), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tools = stage / "tools/original-client/e27_blk_npcs_hw"
    tools.mkdir(parents=True, exist_ok=True)
    for n in ("build_blk_npcs_hw.py", "check.py", "test_check.py", "make_patch.py"):
        if (TOOL_DIR / n).exists():
            shutil.copy(TOOL_DIR / n, tools / n)
    log("wrote", len(wrote), "npc files:", sorted(wrote))


if __name__ == "__main__":
    main()
