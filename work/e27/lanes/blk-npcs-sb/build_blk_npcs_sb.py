"""blk-npcs-sb builder.  usage: build_blk_npcs_sb.py <repo> <out_root> <scratch> [--territories 612,613,...] [--arr-test]

Reads (read-only): nj4h96 completed index (assets.sqlite + raw/lgb), TC sheets, data/ and tools/ of the repo.
Writes only under <out_root> (the stage tree of the patch) and <scratch>.
Chain: raw LGB -> synthetic scene cache (<scratch>/cache, markers.json shape of tools/territory/build_scene.py) ->
tools/territory/npcs/build_npcs.py run through exec with CACHE/OUT/EXPANDED redirected (data/territories/npcs/<bg>.json shape) ->
original-client-npcs/1 files (rules of work/lane-world-data/tools/build_npcs_world.py, re-implemented, see STATUS) ->
travel/zone-lines-sb.json and travel/aetherytes-sb.json (rules of tools/original-client/travel/build_travel_data.py without the ARR filter).
"""
import sys, os, re, json, math, hashlib, sqlite3, collections, importlib.util, shutil
from pathlib import Path

REPO = Path(sys.argv[1]); OUT = Path(sys.argv[2]); SCR = Path(sys.argv[3])
HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import sblayout as L

UNION = [144, 292, 399, 403, 612, 613, 614, 620, 621, 622, 628, 634, 635, 639, 659, 665, 670, 671, 674, 679, 680, 681, 682, 683, 684, 685, 686, 687, 688,
         719, 727, 737, 738, 744, 757, 759, 769, 778, 786, 797, 829, 830, 1142, 1143, 1144, 1145, 1146, 1172, 1173, 1174]
ARR_TEST = [129]
want = ARR_TEST if "--arr-test" in sys.argv else UNION
if "--territories" in sys.argv:
    want = [int(x) for x in sys.argv[sys.argv.index("--territories") + 1].split(",")]

def load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path)); m = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(Path(path).parent)); spec.loader.exec_module(m); sys.path.pop(0); return m

TS = load_mod("ts_sheets", REPO / "tools/territory/transport/_sheets.py")          # named sheets (EXDSchema)
TS.EXPANDED = SCR / "schemas_expanded"
TS.SRC = REPO / "tools/territory/npcs/schemas_src"
TS.EXPANDED.mkdir(parents=True, exist_ok=True)
_prep = TS.prepare
TS.prepare = lambda s: _prep(s)
TV = load_mod("tv_sheets", REPO / "tools/original-client/travel/_sheets.py")        # unnamed TerritoryType columns, as build_travel_data.py
db = sqlite3.connect(L.SQLITE, uri=True)

TT = TV.read("TerritoryType", named=False).rows
PN = TV.read("PlaceName").rows
AE = TV.read("Aetheryte").rows
def pn(i): return PN.get(i, {}).get("Name", "") if i else ""
def bgdir(t): return "bg/" + TT[t]["Column1"].rsplit("/", 1)[0]
def short(t): return TT[t]["Column1"].rsplit("/level/", 1)[0].rsplit("/", 1)[1]

# ---------------------------------------------------------------------------------------------------- layout cache
_parsed = {}
def layout(bgd):
    """bg directory (bg/.../level) -> dict(file -> (layers|None, reason))."""
    if bgd not in _parsed:
        r = {}
        for f in ("planevent", "planmap", "planlive"):
            b, why = L.read_raw(db, "%s/%s.lgb" % (bgd, f))
            if b is None:
                r[f] = (None, why); continue
            try:
                r[f] = (L.parse(b), None)
            except Exception as e:                                   # noqa: BLE001
                r[f] = (None, "parse error: %s" % e)
        _parsed[bgd] = r
    return _parsed[bgd]

def inst_iter(bgd, files=("planevent", "planmap", "planlive")):
    for f in files:
        layers, _ = layout(bgd)[f]
        for l in layers or []:
            for i in l["instances"]:
                yield f, l, i

def mk(f, l, i, bgd, norm=False):
    m = L.rot_matrix(i["rot"], i["scale"], i["pos"])
    e = {"id": "%s/%s.lgb/%d/%d" % (bgd, f, l["id"], i["id"]), "InstanceId": i["id"], "Name": "", "type": i["type"], "layer": l["name"], "layerId": l["id"],
         "rootLayerId": l["id"], "festivalId": l["festival"], "effectiveFestivalId": l["festival"], "effectiveTemporary": l["temporary"],
         "layerSets": l["layerSets"], "position": i["pos"], "matrix": m, "transform": {"translation": i["pos"], "rotation": i["rot"], "scale": i["scale"]},
         "trigger": None, "layerFile": f, "nativeData": {}}
    if i["type"] == "EventNPC":
        e["nativeData"] = {"ParentData": {"ParentData": {"BaseId": i["baseId"]}, "PopWeather": None, "PopTimeStart": None, "PopTimeEnd": None,
                                          "MoveAi": None, "WanderingRange": None, "Route": None, "EventGroup": None}, "Behavior": None}
    elif i["type"] == "EventObject":
        e["nativeData"] = {"ParentData": {"BaseId": i["baseId"]}}
    elif i["type"] == "Aetheryte":
        e["nativeData"] = {"ParentData": {"BaseId": i["baseId"]}, "BoundInstanceID": i["bound"]}
    elif i["type"] == "ExitRange":
        x = i["exit"]
        e["trigger"] = {"shape": "TriggerBoxShapeBox" if x["shape"] == 1 else x["shape"], "priority": x["priority"], "enabled": bool(x["enabled"])}
        e["nativeData"] = {"ParentData": {"TriggerBoxShape": x["shape"], "Priority": x["priority"], "Enabled": x["enabled"]}, "ExitType": x["exitType"],
                           "ZoneId": x["zoneId"], "TerritoryType": x["territory"], "Index": -1 if x["index"] == 4294967295 else x["index"],
                           "DestInstanceId": x["dest"], "ReturnInstanceId": x["ret"], "PlayerRunningDirection": x["direction"]}
    return e

CAT = {"EventNPC": "eventNpcs", "EventObject": "eventObjects", "Aetheryte": "aetherytes", "ExitRange": "exits", "PopRange": "popRanges"}
def markers_of(bgd):
    out = {k: [] for k in ("eventNpcs", "chairMarkers", "aetherytes", "exits", "popRanges", "eventObjects")}
    for f, l, i in inst_iter(bgd):
        c = CAT.get(i["type"])
        if c:
            out[c].append(mk(f, l, i, bgd))
    return out

def write_cache(sh, bgd, tts):
    mk_ = markers_of(bgd)
    d = SCR / "cache" / sh
    (d / "scene/layers").mkdir(parents=True, exist_ok=True); (d / "collision").mkdir(parents=True, exist_ok=True)
    (d / "scene/markers.json").write_text(json.dumps({"bg": bgd, "territoryTypes": tts, "counts": {k: len(v) for k, v in mk_.items()}, "markers": mk_}, ensure_ascii=False), "utf-8")
    for f in ("planevent", "planmap"):
        layers, _ = layout(bgd)[f]
        ls = [{"LayerId": l["id"], "Name": l["name"], "festivalId": l["festival"], "festivalPhaseId": l["phase"], "temporary": l["temporary"], "housing": l["housing"],
               "layerSets": l["layerSets"], "layerSetReferenceType": l["refType"], "versionMask": None, "obSetReferenced": [], "obSetEnable": []} for l in layers or []]
        (d / "scene/layers" / (f + ".json")).write_text(json.dumps({"layers": ls}), "utf-8")
    (d / "collision/gate-report.json").write_text(json.dumps({"variants": [{"levelPoints": []}], "note": "stub: reachability is not evaluated for these territories"}), "utf-8")
    return mk_

# ---------------------------------------------------------------------------------------------------- territories and bgs
def tts_of_bg(path1):
    return sorted(t for t, r in TT.items() if r["Column1"] == path1)
bgs = collections.OrderedDict()           # short -> dict(path1, bgd, tts)
for t in want:
    sh = short(t)
    bgs.setdefault(sh, dict(path1=TT[t]["Column1"], bgd=bgdir(t), tts=tts_of_bg(TT[t]["Column1"])))
INSTANCE_USE = {9, 29, 10}
def owner_of(sh):
    tts = bgs[sh]["tts"]
    pri = [t for t in tts if TT[t]["Column19"] in (0, 1)] or [t for t in tts if TT[t]["Column19"] in (15, 7, 23, 3)] or tts
    return min(pri)

unavailable = {}
for sh, b in bgs.items():
    lay = layout(b["bgd"])
    why = {f: lay[f][1] for f in lay if lay[f][0] is None}
    if why:
        unavailable[sh] = why
for sh, b in bgs.items():
    lay = layout(b["bgd"])
    b["markers"] = write_cache(sh, b["bgd"], b["tts"]) if lay["planevent"][0] is not None else None
    b["npcCount"] = len(b["markers"]["eventNpcs"]) if b["markers"] else 0

# ---------------------------------------------------------------------------------------------------- stage 3: build_npcs.py through exec
SRCOUT = SCR / "npcsrc"; SRCOUT.mkdir(parents=True, exist_ok=True)
(SRCOUT / "index.json").write_text(json.dumps({"territories": {}}), "utf-8")
src = (REPO / "tools/territory/npcs/build_npcs.py").read_text("utf-8")
reps = [('CACHE = ROOT / "state/conversion-cache/territories"', 'CACHE = Path(r"%s")' % (SCR / "cache")),
        ('OUT = ROOT / "data/territories/npcs"', 'OUT = Path(r"%s")' % SRCOUT),
        ('S.EXPANDED = HERE / "schemas_expanded"', 'S.EXPANDED = Path(r"%s")' % TS.EXPANDED),
        ('EXTRA_BGS = {', 'EXTRA_BGS = {**MY_BGS, ')]
for a, b in reps:
    assert src.count(a) == 1, a
    src = src.replace(a, b)
active = [sh for sh in bgs if bgs[sh]["markers"] is not None and bgs[sh]["npcCount"] > 0]
if active:
    sys.argv = ["build_npcs.py", "--bgs", ",".join(active)]
    g = {"__name__": "__main__", "__file__": str(REPO / "tools/territory/npcs/build_npcs.py"), "MY_BGS": {sh: owner_of(sh) for sh in active}}
    exec(compile(src, str(REPO / "tools/territory/npcs/build_npcs.py"), "exec"), g)
sys.argv = [sys.argv[0]] + [a for a in sys.argv[1:]] if False else sys.argv

# ---------------------------------------------------------------------------------------------------- stage 4: original-client-npcs/1
GEAR_SLOTS = ("Head", "Body", "Hands", "Legs", "Feet", "Ears", "Neck", "Wrists", "RightRing", "LeftRing")
CUSTOMIZE_FIELDS = ("Race", "Gender", "BodyType", "Height", "Tribe", "Face", "HairStyle", "HairHighlight", "SkinColor",
                    "EyeHeterochromia", "HairColor", "HairHighlightColor", "FacialFeature", "FacialFeatureColor", "Eyebrows",
                    "EyeColor", "EyeShape", "Nose", "Jaw", "Mouth", "LipColor", "BustOrTone1", "ExtraFeature1", "ExtraFeature2OrBust",
                    "FacePaint", "FacePaintColor")
ACTIONABLE = {"Quest", "GilShop", "SpecialShop", "Warp", "DefaultTalk", "CustomTalk", "SwitchTalk", "GuildleveAssignment",
              "ChocoboTaxiStand", "GCShop", "TripleTriad", "CraftLeve", "TopicSelect", "PreHandler", "Story"}
RESIDENT_LAYER = re.compile(r"^(QST_ENPC_?\d+|PUB_ENPC_\d+|QST_OP_AND_PUB_ENPC_\d+)")
def r4(x): return round(x, 4)
def gear_u32(e): return 0 if not e else (e["raw"] & 0xFFFFFF) | (((e.get("dye") or 0) & 0xFF) << 24)
def weapon_u64(e): return 0 if not e else (e["raw"] & 0xFFFFFFFFFFFF) | (((e.get("dye") or 0) & 0xFF) << 48)
def handler(link):
    s_ = link["sheet"]
    if s_ == "Quest":
        return dict(kind="Quest", handlerId=link["id"], questId=link["id"], name=link.get("name"), role=link.get("role"), level=link.get("level"), evidence="client-sheet")
    h = dict(kind=s_, handlerId=link["row"], evidence="client-sheet")
    for k in ("label", "question", "subtype", "questGate", "itemCount", "grandCompany", "talkPoseActionTimelines", "variations"):
        if k in link and link[k] is not None:
            h[k] = link[k]
    if s_ == "Warp":
        h["destTerritory"] = (link.get("destTerritory") or {}).get("id"); h["destPopRange"] = link.get("destPopRange"); h["condition"] = link.get("condition")
    if s_ == "GilShop":
        h["shopId"] = link["row"]
    return h
def appearance_of(ap):
    cust = ap.get("customize") or {}; eq = ap.get("equipment") or {}; kind = ap.get("modelKind")
    return dict(modelKind=kind, complete=ap.get("complete"), modelCharaId=ap.get("modelCharaId"),
                customize26=[int(cust.get(f, 0)) for f in CUSTOMIZE_FIELDS] if kind == "human" else None,
                gear10=[gear_u32(eq.get(s_)) for s_ in GEAR_SLOTS], main=weapon_u64(eq.get("MainHand")), off=weapon_u64(eq.get("OffHand")),
                equipmentSource=ap.get("equipmentSource"), raceCode=ap.get("raceCode"))

LEVEL = TS.read("Level").rows
qix = json.load(open(REPO / "data/original-client/quests/index-by-territory.json", encoding="utf8"))["territories"]
base_pool = {}
def src_doc(sh):
    p = SRCOUT / (sh + ".json")
    return json.load(open(p, encoding="utf8")) if p.exists() else None
for sh in active:
    for k, v in src_doc(sh)["bases"].items():
        base_pool.setdefault(int(k), (sh, v))

def eobj_names(ids):
    if not ids:
        return {}
    r = TS.read("EObjName", set(ids)).rows
    return {k: (v.get("Singular") or None) for k, v in r.items()}

summary = {}
docs = {}
for T in want:
    sh = short(T); b = bgs[sh]; tts = b["tts"]
    mode = "single" if len(tts) == 1 else ("owner" if T == owner_of(sh) else "level")
    d = src_doc(sh) if sh in active else None
    lv8 = {k: r for k, r in LEVEL.items() if r["Territory"] == T and r["Type"] == 8}
    lv45 = {k: r for k, r in LEVEL.items() if r["Territory"] == T and r["Type"] == 45}
    npcs, stats, skipped = [], collections.Counter(), collections.Counter()
    for n in (d["npcs"] if d else []):
        bi = d["bases"][str(n["baseId"])]; ap = bi["appearance"]; name = n.get("name") or None; lr = n.get("levelRow"); klass = n["layerClass"]
        if mode == "level":
            member, mtag = bool(lr and lr.get("territory") == T), "sheet: Level row %s Territory=%d" % (lr and lr.get("row"), T)
        elif mode == "owner":
            member = not (lr and lr.get("territory") != T)
            mtag = ("sheet: Level row %s Territory=%d" % (lr["row"], T)) if lr else "rule: bg owner %d takes every layout placement without a Level row naming another territory of the bg %s (INFERRED)" % (T, tts)
        else:
            member = True; mtag = "layout: bg %s holds only TerritoryType %s" % (sh, tts)
            if lr and lr.get("territory") == T:
                mtag = "sheet: Level row %s Territory=%d" % (lr["row"], T)
        if not member:
            continue
        hs = [handler(l) for l in bi["links"] if l["sheet"] in ACTIONABLE]
        ql = [h for h in hs if h["kind"] == "Quest" and any(w in (h["role"] or "") for w in ("issuer", "target", "involved"))]
        if klass in ("festival", "test", "temporary"):
            policy, why = "skip", "layer class %s" % klass
        elif not name:
            policy, why = "skip", "no ENpcResident name (unnamed actor)"
        elif klass == "opening-only":
            policy, why = "skip", "layer class opening-only"
        else:
            if klass in ("quest", "other") and RESIDENT_LAYER.match(n["layer"]):
                klass = "generic"
            if mode == "level" and lr and lr.get("territory") == T:
                policy, why = (("quest-gated", "event/instance territory %d: placement by Level row; gated by the quest links of the base" % T) if ql else
                               ("standing", "event/instance territory %d is entered only through its quest; named actor placed by Level row %s, no quest link on the base" % (T, lr["row"])))
            elif klass == "generic":
                policy, why = ("standing", "generic layer, named, has a handler link") if hs else ("decor", "generic layer, named, no handler link")
            else:
                policy, why = ("quest-gated", "quest layer; spawn only while one of questIds is available/active/ready") if ql else ("skip", "quest layer without a quest link")
        stats[policy] += 1
        if policy == "skip":
            skipped[why] += 1; continue
        e = dict(enpcBaseId=n["baseId"], name=name, title=n.get("title"), instanceId=n["instanceId"], levelRow=lr, layer=n["layer"], layerClass=klass,
                 layerClassSource="upstream", layerSets=n.get("layerSets"), position=[r4(x) for x in n["position"]], yaw=n["yaw"], scale=ap.get("scale", 1.0),
                 spawn=dict(policy=policy, reason=why, questIds=sorted({h["questId"] for h in ql}) if policy == "quest-gated" else []), handlers=hs,
                 evidence=dict(name="client-sheet", position="client-layout", handlers="client-sheet", layerSets="LGB LayerSetReferencedList (true ids; see STATUS)", territory=mtag),
                 appearance=appearance_of(ap))
        npcs.append(e)
    covered = {x["instanceId"] for x in npcs} | {x["levelRow"]["row"] for x in npcs if x.get("levelRow")}
    level_only = []
    if mode != "owner" or True:
        for k, r in sorted(lv8.items()):
            if k in covered or any(x["enpcBaseId"] == r["Object"] and abs(x["position"][0] - r["X"]) < 0.5 and abs(x["position"][2] - r["Z"]) < 0.5 for x in npcs):
                continue
            ent = dict(levelRow=k, enpcBaseId=r["Object"], position=[r4(r["X"]), r4(r["Y"]), r4(r["Z"])], yaw=r4(r["Yaw"]), radius=r4(r["Radius"]),
                       evidence="sheet(Level Type 8, Territory %d)" % T)
            bp = base_pool.get(r["Object"])
            if bp and bp[1].get("name"):
                bsrc, bi = bp
                hs = [handler(l) for l in bi["links"] if l["sheet"] in ACTIONABLE]
                ql = [h for h in hs if h["kind"] == "Quest" and any(w in (h["role"] or "") for w in ("issuer", "target", "involved"))]
                npcs.append(dict(enpcBaseId=r["Object"], name=bi["name"], title=bi.get("title"), instanceId=k,
                                 levelRow=dict(row=k, territory=T, match="levelRowOnly", distance=0.0, yaw=r["Yaw"], eventId=r["EventId"], radius=r["Radius"]),
                                 layer=None, layerClass="level-only", layerClassSource="derived", layerSets=None, position=ent["position"], yaw=r["Yaw"],
                                 scale=bi["appearance"].get("scale", 1.0),
                                 spawn=dict(policy="quest-gated" if ql else "standing", reason="no layout marker in the bg; placement from sheet Level row %d; appearance from the same ENpcBase in %s" % (k, bsrc),
                                            questIds=sorted({h["questId"] for h in ql})), handlers=hs,
                                 evidence=dict(name="client-sheet", position="sheet(Level)", handlers="client-sheet", territory="sheet: Level row Territory=%d" % T, appearance="client-sheet via ENpcBase in %s" % bsrc),
                                 appearance=appearance_of(bi["appearance"])))
                ent["promotedToNpcs"] = True
            level_only.append(ent)
    # aetherytes and event objects (placements of the bg belong to the single territory or the bg owner)
    mk_ = b["markers"] or {"aetherytes": [], "eventObjects": []}
    aeth = []
    if mode in ("single", "owner"):
        for a in mk_["aetherytes"]:
            aid = a["nativeData"]["ParentData"]["BaseId"]
            aeth.append(dict(aetheryteId=aid, handlerId=0x50000 | aid, handlerLabel="Aetheryte type 5 prefix is REFERENCE (Kawari/ClientStructs)", instanceId=a["InstanceId"], layer=a["layer"],
                             layerSets=a.get("layerSets"), position=[r4(x) for x in a["position"]], yaw=a["transform"]["rotation"][1], evidence="client-layout"))
    eobj_markers = [o for o in mk_["eventObjects"] if (o["InstanceId"] in lv45) or (mode in ("single", "owner") and not (LEVEL.get(o["InstanceId"]) and LEVEL[o["InstanceId"]]["Territory"] not in (0, T)))]
    names = eobj_names({int(o["nativeData"]["ParentData"]["BaseId"]) for o in eobj_markers})
    quest_eobj = {e["id"]: e for e in (qix.get(str(T), {}).get("eobjs") or [])}
    eobjs = []
    for o in eobj_markers:
        bid = int(o["nativeData"]["ParentData"]["BaseId"]); uses = quest_eobj.get(bid, {}).get("uses") or []
        eobjs.append(dict(eobjBaseId=bid, name=names.get(bid) or None, instanceId=o["InstanceId"], layer=o["layer"], layerClass="festival" if o.get("effectiveFestivalId") else "base",
                          layerSets=o.get("layerSets"), position=[r4(x) for x in o["position"]], yaw=o["transform"]["rotation"][1],
                          questUses=[{"questId": u["questId"], "seq": u["seq"], "role": u["role"]} for u in uses],
                          evidence=dict(name="client-sheet", position="client-layout", questUses="client-sheet (index-by-territory)",
                                        territory="sheet: Level Type 45 row" if o["InstanceId"] in lv45 else "layout: bg owner/single territory (INFERRED for owner)")))
    ecov = {o["InstanceId"] for o in eobj_markers}
    eobj_level_only = [dict(levelRow=k, eobjBaseId=r["Object"], position=[r4(r["X"]), r4(r["Y"]), r4(r["Z"])], radius=r4(r["Radius"]),
                            evidence="sheet(Level Type 45, Territory %d)" % T) for k, r in sorted(lv45.items()) if k not in ecov]
    layout_state = {f: (v[1] or "ok") for f, v in layout(b["bgd"]).items()}
    doc = dict(schema="original-client-npcs/1", territory=T, bg=sh, territoryTypes=tts, mode=mode,
               generatedFrom=dict(npcs=("intermediate in data/territories/npcs/%s.json shape (tools/territory/npcs/build_npcs.py output; not committed, regenerated by the builder)" % sh) if sh in active else None,
                                  npcsSha256=hashlib.sha256((SRCOUT / (sh + ".json")).read_bytes()).hexdigest() if sh in active else None,
                                  markers="nj4h96 raw LGB %s/{planevent,planmap,planlive}.lgb (synthetic scene cache, no SceneBridge run)" % b["bgd"],
                                  layoutFiles=layout_state, sheets=["ENpcResident", "EObjName", "Level"], builder="work/e27/lanes/blk-npcs-sb/build_blk_npcs_sb.py"),
               status="engineering data; nothing spawned or seen in the client",
               spawnPolicies={"standing": "spawn by default", "decor": "spawn only with OF_EVENT_DECOR=1",
                              "quest-gated": "spawn only while one of spawn.questIds is available/active/ready (implementation_choice)",
                              "skip": "not written to the file (counts.skippedByReason)"},
               counts=dict(npcs=len(npcs), sourceMarkers=len(d["npcs"]) if d else 0, byPolicy=dict(stats), skippedByReason=dict(skipped), aetherytes=len(aeth), eobjs=len(eobjs),
                           eobjsNamed=sum(1 for x in eobjs if x["name"]), levelOnlyNpcs=len(level_only), levelOnlyEobjs=len(eobj_level_only)),
               npcs=npcs, aetherytes=aeth, eobjs=eobjs, levelOnlyNpcs=level_only, levelOnlyEobjs=eobj_level_only)
    docs[T] = doc
    p = OUT / "data/original-client/npcs" / ("%d.json" % T); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), "utf-8")
    summary[T] = dict(bg=sh, mode=mode, layout=layout_state, **doc["counts"])
    print(T, sh, mode, json.dumps(doc["counts"], ensure_ascii=False), flush=True)
(OUT / "data/original-client/npcs-sb-summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), "utf-8")

# ---------------------------------------------------------------------------------------------------- stage 5: zone lines and aetherytes
def facing(m): return round(math.atan2(m[8], m[10]), 4)
POP = {}
def pops_of(bgd):
    if bgd in POP:
        return POP[bgd]
    r = {}
    for f, l, i in inst_iter(bgd):
        if i["type"] == "PopRange":
            m = L.rot_matrix(i["rot"], i["scale"], i["pos"])
            r[i["id"]] = dict(bg=bgd.rsplit("/", 2)[-2], position=[round(x, 3) for x in i["pos"]], facing=facing(m), layer=l["name"])
    POP[bgd] = r
    return r
def find_pop(dest_t, iid):
    if dest_t in TT and TT[dest_t]["Column1"]:
        p = pops_of(bgdir(dest_t)).get(iid)
        if p:
            return p, "destination territory bg"
    for sh_, b_ in bgs.items():
        p = pops_of(b_["bgd"]).get(iid)
        if p:
            return p, "another bg of this lane"
    return None, None

zone_lines, zl_gaps = [], []
for sh, b in bgs.items():
    if b["markers"] is None:
        continue
    owner = owner_of(sh)
    for e in b["markers"]["exits"]:
        n = e["nativeData"]
        dt = n["TerritoryType"]
        pop, how = find_pop(dt if dt else owner, n["DestInstanceId"])
        rec = {"bg": sh, "territory": owner, "territoryCandidates": b["tts"], "territoryName": pn(TT[owner]["Column9"]), "exitInstanceId": e["InstanceId"], "layer": e["layer"],
               "layerSets": e["layerSets"], "position": [round(x, 3) for x in e["position"]], "scale": [round(x, 3) for x in e["transform"]["scale"]],
               "rotation": [round(x, 4) for x in e["transform"]["rotation"]], "shape": (e.get("trigger") or {}).get("shape"), "exitType": n["ExitType"],
               "destTerritory": dt, "destTerritoryName": pn(TT.get(dt, {}).get("Column9")), "destInstanceId": n["DestInstanceId"], "returnInstanceId": n["ReturnInstanceId"],
               "runningDirection": n["PlayerRunningDirection"], "destPosition": pop["position"] if pop else None, "destFacing": pop["facing"] if pop else None,
               "paired": pop is not None, "destKind": "same-territory (TerritoryType 0 in the layout, ExitType %d; the destination PopRange sits in the exit's own bg; meaning of ExitType 2 INFERRED from the LVD_WaterRange_01 layer name)" % n["ExitType"] if dt == 0 else "other-territory", "label": "client-layout (LGB ExitRange + paired PopRange; both from nj4h96 raw LGB)"}
        if pop is None:
            rec["gap"] = "destination PopRange %s not found in the raw plan layouts of territory %s bg or of this lane's bgs" % (n["DestInstanceId"], dt)
            zl_gaps.append({"exitInstanceId": e["InstanceId"], "bg": sh, "destTerritory": dt, "reason": rec["gap"]})
        zone_lines.append(rec)
zl = {"schema": 1, "kind": "zone-lines", "status": "DATA ONLY; engineering check, nothing run in the client",
      "note": "Same record schema as data/original-client/travel/zone-lines.json (new file; integrator merges or loads both). territory = the bg owner (see territoryCandidates).",
      "counts": {"zoneLines": len(zone_lines), "withDestination": sum(1 for r in zone_lines if r["destPosition"]), "backgrounds": len([1 for b in bgs.values() if b["markers"]])},
      "gaps": zl_gaps, "zoneLines": zone_lines}
p = OUT / "data/original-client/travel/zone-lines-sb.json"; p.parent.mkdir(parents=True, exist_ok=True)
p.write_text(json.dumps(zl, ensure_ascii=False, indent=1), "utf-8")

TELEPO = TV.read("TerritoryTypeTelepo").rows
def telepo(t):
    r = TELEPO.get(t)
    return {"x": r["X"], "y": r["Y"], "expansion": r["Expansion"], "relay": r["Relay"]} if r else None
terr_set = set()
for b in bgs.values():
    terr_set |= set(b["tts"])
terr_set |= set(want)
crystal = collections.defaultdict(list)
for sh, b in bgs.items():
    for a in (b["markers"] or {"aetherytes": []})["aetherytes"]:
        crystal[a["nativeData"]["ParentData"]["BaseId"]].append({"bg": sh, "instanceId": a["InstanceId"], "position": [round(x, 3) for x in a["position"]]})
aeth, housing = [], []
for rid, r in sorted(AE.items()):
    t = r["Territory"]
    if t not in terr_set:
        continue
    name = pn(r["PlaceName"]); an = pn(r["AethernetName"])
    levels = []
    for k in range(4):
        lid = r["Level%d" % k]
        if not lid:
            continue
        pop, how = find_pop(t, lid)
        levels.append({"slot": k, "levelId": lid, "position": pop["position"] if pop else None, "facing": pop["facing"] if pop else None, "bg": pop["bg"] if pop else None,
                       "source": "client-layout (PopRange of the raw plan layout with this InstanceId)" if pop else None,
                       "gap": None if pop else "PopRange %d not found in the raw plan layouts of territory %d" % (lid, t)})
    aeth.append({"aetheryteId": rid, "kind": "aetheryte" if r["IsAetheryte"] else "aethernet-shard", "name": name or an, "placeName": name, "aethernetName": an, "territory": t,
                 "territoryName": pn(TT[t]["Column9"]), "map": r["Map"], "aethernetGroup": r["AethernetGroup"], "order": r["Order"], "invisible": bool(r["Invisible"]),
                 "requiredQuest": r["RequiredQuest"] or None, "teleportListed": bool(r["IsAetheryte"]) and r["Order"] != 0,
                 "aetherstream": [r["AetherstreamX"], r["AetherstreamY"]], "territoryTelepo": telepo(t), "arrival": next((l for l in levels if l["position"]), None),
                 "levels": levels, "crystal": crystal.get(rid, []), "label": "client-sheet (Aetheryte, PlaceName TC); positions client-layout"})
ae = {"schema": 1, "kind": "aetherytes", "status": "DATA ONLY; engineering check, nothing run in the client",
      "note": "Same record schema as data/original-client/travel/aetherytes.json (new file). Rows are the Aetheryte sheet rows whose Territory is one of the territories of this lane (or shares their bg).",
      "counts": {"rows": len(aeth), "teleportListed": sum(a["teleportListed"] for a in aeth), "aethernetShards": sum(1 for a in aeth if a["kind"] == "aethernet-shard"),
                 "withArrival": sum(1 for a in aeth if a["arrival"]), "withoutArrival": sum(1 for a in aeth if not a["arrival"])},
      "aetherytes": aeth}
(OUT / "data/original-client/travel/aetherytes-sb.json").write_text(json.dumps(ae, ensure_ascii=False, indent=1), "utf-8")

# ---------------------------------------------------------------------------------------------------- stage 6: layout report
rep = {"schema": 1, "kind": "blk-npcs-sb-layout-report", "territories": {}, "bgs": {}}
for T in want:
    rep["territories"][str(T)] = dict(bg=short(T), name=pn(TT[T]["Column9"]), intendedUse=TT[T]["Column19"], mode=summary[T]["mode"], file="data/original-client/npcs/%d.json" % T)
for sh, b in bgs.items():
    rep["bgs"][sh] = dict(path=b["bgd"], territoryTypes=b["tts"], owner=owner_of(sh), layout=unavailable.get(sh, "all three plan files parsed") if sh in unavailable else "all three plan files parsed",
                          eventNpcMarkers=b["npcCount"],
                          layoutFiles={f: (v[1] or "ok") for f, v in layout(b["bgd"]).items()})
(OUT / "data/original-client/npcs-sb-report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), "utf-8")
rep["intermediateSha256"] = {sh: hashlib.sha256((SRCOUT / (sh + ".json")).read_bytes()).hexdigest() for sh in active}
(OUT / "data/original-client/npcs-sb-report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), "utf-8")
print("done", len(want), "territories", len(zone_lines), "zone lines", len(aeth), "aetheryte rows")
