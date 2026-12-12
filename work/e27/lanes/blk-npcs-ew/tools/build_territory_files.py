"""blk-npcs-ew step 3: per-TerritoryType data/original-client/npcs/<T>.json (schema original-client-npcs/1) for the territories of <work>/terr.json.

This is work/lane-world-data/tools/build_npcs_world.py (modes single/level) merged with work/lane-events/tools/build_enpc_data.py (canonical
field/town rule that produced 156.json), with two changes: inputs are the work-dir copies of data/territories/npcs/<bg>.json and
scene/markers.json (make_markers.py + run_build_npcs.py), and sheets are read through the project's tools/territory/npcs/_sheets.
Modes: single = the bg has exactly one TerritoryType (all markers); canonical = the primary TerritoryType of a multi-territory bg (all
markers, like 156); level = every other TerritoryType of a shared bg (only placements whose Level row Territory == T; the rest stays
under `unattributed`).  Nothing is invented: names are ENpcResident/EObjName rows, positions are LGB instances, handlers are links of ENpcBase.
Usage: python -I -B -X utf8 build_territory_files.py <work_dir>
"""
import sys, json, re, math, hashlib, collections, glob, os
from pathlib import Path

ROOT = Path("D:/Download/remake")
work = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ROOT / "tools/territory/transport"))
import _sheets as S  # noqa: E402
S.SRC = ROOT / "tools/territory/npcs/schemas_src"
S.EXPANDED = work / "schemas_expanded"

GEAR_SLOTS = ("Head", "Body", "Hands", "Legs", "Feet", "Ears", "Neck", "Wrists", "RightRing", "LeftRing")
CUSTOMIZE_FIELDS = ("Race", "Gender", "BodyType", "Height", "Tribe", "Face", "HairStyle", "HairHighlight", "SkinColor",
                    "EyeHeterochromia", "HairColor", "HairHighlightColor", "FacialFeature", "FacialFeatureColor", "Eyebrows",
                    "EyeColor", "EyeShape", "Nose", "Jaw", "Mouth", "LipColor", "BustOrTone1", "ExtraFeature1", "ExtraFeature2OrBust",
                    "FacePaint", "FacePaintColor")
ACTIONABLE = {"Quest", "GilShop", "SpecialShop", "Warp", "DefaultTalk", "CustomTalk", "SwitchTalk", "GuildleveAssignment",
              "ChocoboTaxiStand", "GCShop", "TripleTriad", "CraftLeve", "TopicSelect", "PreHandler", "Story"}
RESIDENT_LAYER = re.compile(r"^(QST_ENPC_?\d+|PUB_ENPC_\d+|QST_OP_AND_PUB_ENPC_\d+)")
QUEST_ROLES = ("issuer", "target", "involved")


def r4(x):
    return round(x, 4)


def gear_u32(e):
    return 0 if not e else (e["raw"] & 0xFFFFFF) | (((e.get("dye") or 0) & 0xFF) << 24)


def weapon_u64(e):
    return 0 if not e else (e["raw"] & 0xFFFFFFFFFFFF) | (((e.get("dye") or 0) & 0xFF) << 48)


def handler(link):
    s = link["sheet"]
    if s == "Quest":
        return dict(kind="Quest", handlerId=link["id"], questId=link["id"], name=link.get("name"), role=link.get("role"),
                    level=link.get("level"), evidence="client-sheet")
    h = dict(kind=s, handlerId=link["row"], evidence="client-sheet")
    for k in ("label", "question", "subtype", "questGate", "itemCount", "grandCompany", "talkPoseActionTimelines", "variations"):
        if k in link and link[k] is not None:
            h[k] = link[k]
    if s == "Warp":
        h["destTerritory"] = (link.get("destTerritory") or {}).get("id")
        h["destPopRange"] = link.get("destPopRange")
        h["condition"] = link.get("condition")
    if s == "GilShop":
        h["shopId"] = link["row"]
    return h


def appearance(ap):
    cust = ap.get("customize") or {}
    eq = ap.get("equipment") or {}
    kind = ap.get("modelKind")
    return dict(modelKind=kind, complete=ap.get("complete"), modelCharaId=ap.get("modelCharaId"),
                customize26=[int(cust.get(f, 0)) for f in CUSTOMIZE_FIELDS] if kind == "human" else None,
                gear10=[gear_u32(eq.get(s)) for s in GEAR_SLOTS], main=weapon_u64(eq.get("MainHand")), off=weapon_u64(eq.get("OffHand")),
                equipmentSource=ap.get("equipmentSource"), raceCode=ap.get("raceCode"))


_level = None


def level_rows():
    global _level
    if _level is None:
        _level = {k: dict(x=r["X"], y=r["Y"], z=r["Z"], yaw=r["Yaw"], radius=r["Radius"], type=r["Type"], object=r["Object"],
                          territory=r["Territory"], eventId=r["EventId"]) for k, r in S.read("Level").rows.items()
                  if r["Type"] in (8, 45)}
    return _level


_bases = None


def base_index():
    """baseId -> (bg, base record) over the work files, then the repository's data/territories/npcs files (first hit wins)."""
    global _bases
    if _bases is None:
        _bases = {}
        files = sorted(glob.glob(str(work / "territories-npcs/*.json"))) + sorted(glob.glob(str(ROOT / "data/territories/npcs/*.json")))
        for f in files:
            b = os.path.basename(f)[:-5]
            if b in ("index", "model-paths", "model-paths-base-layers", "station-proposals") or b.endswith(".appearance"):
                continue
            d = json.load(open(f, encoding="utf8"))
            for k, v in d["bases"].items():
                _bases.setdefault(int(k), (b, v))
    return _bases


def build(T, bg, mode, d, srcpath, markers, qix, out):
    lv = level_rows()
    lv8 = {k: r for k, r in lv.items() if r["type"] == 8 and r["territory"] == T}
    lv45 = {k: r for k, r in lv.items() if r["type"] == 45 and r["territory"] == T}
    npcs, unattributed, stats, skipped = [], [], collections.Counter(), collections.Counter()
    for n in d["npcs"]:
        b = d["bases"][str(n["baseId"])]
        ap = b["appearance"]
        name = n.get("name") or None
        lr = n.get("levelRow")
        klass = n["layerClass"]
        if mode in ("single", "canonical"):
            member = True
            mtag = ("layout: bg %s holds only TerritoryType %s" % (bg, d["territoryTypes"])) if mode == "single" else \
                   ("layout: primary TerritoryType %d of bg %s (shared with %s)" % (T, bg, d["territoryTypes"]))
            if lr and lr.get("territory") == T:
                mtag = "sheet: Level row %s Territory=%d" % (lr["row"], T)
        else:
            member = bool(lr and lr.get("territory") == T)
            mtag = "sheet: Level row %s Territory=%d" % (lr["row"], T) if member else None
        if not member:
            if mode == "level" and klass in ("quest", "generic") and name and not (lr and lr.get("territory") != T):
                unattributed.append(dict(enpcBaseId=n["baseId"], name=name, layer=n["layer"], layerSets=n.get("layerSets"),
                                         position=[r4(x) for x in n["position"]],
                                         reason="no Level row: territory among %s not attributable" % d["territoryTypes"]))
            continue
        hs = [handler(l) for l in b["links"] if l["sheet"] in ACTIONABLE]
        quest_links = [h for h in hs if h["kind"] == "Quest" and any(w in (h["role"] or "") for w in QUEST_ROLES)]
        leve_links = [h for h in hs if h["kind"] in ("GuildleveAssignment", "CraftLeve")]
        klass_src = "upstream"
        if klass == "other":
            U = n["layer"].upper()
            if U.startswith("PUB_") or U.endswith("_HANDLER") or re.search(r"_ENPC(_|$)", U):
                klass, klass_src = "generic", "derived: PUB_/_HANDLER/_ENPC layer-name pattern, same meaning as upstream PUB_ENPC_nnn_HANDLER (INFERRED)"
            elif name and quest_links:
                klass, klass_src = "quest", "derived: layer name not in the ARR rule; named base with a quest link (INFERRED)"
        rescued = None
        if klass == "test" and lr and lr.get("territory") == T and lr.get("match") == "instanceId" and (quest_links or leve_links) and name:
            klass, rescued = "generic", "layer %s was class test; kept because Level row %s (Territory %d) matches the placement and the base has a %s handler" % (
                n["layer"], lr["row"], T, "leve" if leve_links else "quest")
        if klass in ("festival", "test", "other", "temporary"):
            policy, why = "skip", "layer class %s" % (klass if klass != "other" else "other (layer name not classified)")
        elif not name:
            policy, why = "skip", "no ENpcResident name (unnamed actor)"
        elif klass == "opening-only":
            policy, why = "skip", "layer class opening-only (not this territory)"
        else:
            if klass == "quest" and RESIDENT_LAYER.match(n["layer"]):
                klass = "generic"
            if mode == "level" and lr and lr.get("territory") == T:
                if quest_links:
                    policy, why = "quest-gated", "event/instance territory %d: placement by Level row; gated by the quest links of the base" % T
                else:
                    policy, why = "standing", "event/instance territory %d is entered only through its quest; named actor placed by Level row %s, no quest link on the base" % (T, lr["row"])
            elif klass == "generic":
                policy, why = ("standing", "generic layer, named, has a handler link") if hs else ("decor", "generic layer, named, no handler link")
            else:
                policy, why = ("quest-gated", "quest layer; spawn only while one of questIds is available/active/ready") if quest_links else ("skip", "quest layer without a quest link")
        stats[policy] += 1
        if policy == "skip":
            skipped[why] += 1
            continue
        qids = sorted({h["questId"] for h in quest_links}) if policy == "quest-gated" else []
        e = dict(enpcBaseId=n["baseId"], name=name, title=n.get("title"), instanceId=n["instanceId"], levelRow=lr, layer=n["layer"],
                 layerClass=klass, layerClassSource=klass_src if rescued is None else "rescued", layerSets=n.get("layerSets"),
                 position=[r4(x) for x in n["position"]], yaw=n["yaw"], scale=ap.get("scale", 1.0),
                 spawn=dict(policy=policy, reason=why, questIds=qids), handlers=hs,
                 evidence=dict(name="client-sheet", position="client-layout", handlers="client-sheet", layerSets="raw, not interpreted", territory=mtag))
        if rescued:
            e["evidence"]["rescue"] = rescued
        e["appearance"] = appearance(ap)
        npcs.append(e)
    covered = {x["instanceId"] for x in npcs} | {x["levelRow"]["row"] for x in npcs if x.get("levelRow")}
    level_only = []
    for k, r in sorted(lv8.items()):
        if k in covered or any(x["enpcBaseId"] == r["object"] and abs(x["position"][0] - r["x"]) < 0.5 and abs(x["position"][2] - r["z"]) < 0.5 for x in npcs):
            continue
        rec = dict(levelRow=k, enpcBaseId=r["object"], position=[r4(r["x"]), r4(r["y"]), r4(r["z"])], yaw=r4(r["yaw"]), radius=r4(r["radius"]),
                   evidence="sheet(Level Type 8, Territory %d)" % T)
        bi = base_index().get(r["object"])
        if bi and bi[1].get("name"):
            bsrc, b = bi
            hs = [handler(l) for l in b["links"] if l["sheet"] in ACTIONABLE]
            ql = [h for h in hs if h["kind"] == "Quest" and any(w in (h["role"] or "") for w in QUEST_ROLES)]
            npcs.append(dict(enpcBaseId=r["object"], name=b["name"], title=b.get("title"), instanceId=k,
                             levelRow=dict(row=k, territory=T, match="levelRowOnly", distance=0.0, yaw=r["yaw"], eventId=r["eventId"], radius=r["radius"]),
                             layer=None, layerClass="level-only", layerClassSource="derived", layerSets=None,
                             position=[r4(r["x"]), r4(r["y"]), r4(r["z"])], yaw=r["yaw"], scale=b["appearance"].get("scale", 1.0),
                             spawn=dict(policy="quest-gated" if ql else "standing",
                                        reason="no layout marker; placement from sheet Level row %d; appearance from the same ENpcBase in %s" % (k, bsrc),
                                        questIds=sorted({h["questId"] for h in ql})), handlers=hs,
                             evidence=dict(name="client-sheet", position="sheet(Level)", handlers="client-sheet",
                                           territory="sheet: Level row Territory=%d" % T, appearance="client-sheet via ENpcBase in %s" % bsrc),
                             appearance=appearance(b["appearance"])))
            rec["promotedToNpcs"] = True
        level_only.append(rec)
    aeth = []
    if mode in ("single", "canonical"):
        for a in markers.get("aetherytes", []):
            aid = a["nativeData"]["ParentData"]["BaseId"]
            aeth.append(dict(aetheryteId=aid, handlerId=0x50000 | aid, handlerLabel="Aetheryte type 5 prefix is REFERENCE (Kawari/ClientStructs)",
                             instanceId=a["InstanceId"], layer=a["layer"], layerSets=a.get("layerSets"),
                             position=[r4(x) for x in a["position"]], yaw=a["transform"]["rotation"][1], evidence="client-layout"))
    eobj_markers = [o for o in markers.get("eventObjects", []) if mode in ("single", "canonical") or o["InstanceId"] in lv45]
    ids = {int(o["nativeData"]["ParentData"]["BaseId"]) for o in eobj_markers}
    names = {}
    if ids:
        for k, v in S.read("EObjName", ids).rows.items():
            names[k] = v.get("Singular") if "Singular" in v else v.get("Column0")
    quest_eobj = {e["id"]: e for e in (qix.get(str(T), {}).get("eobjs") or [])}
    eobjs = []
    for o in eobj_markers:
        bid = int(o["nativeData"]["ParentData"]["BaseId"])
        uses = quest_eobj.get(bid, {}).get("uses") or []
        eobjs.append(dict(eobjBaseId=bid, name=names.get(bid) or None, instanceId=o["InstanceId"], layer=o["layer"],
                          layerClass="festival" if o.get("effectiveFestivalId") else "base", layerSets=o.get("layerSets"),
                          position=[r4(x) for x in o["position"]], yaw=o["transform"]["rotation"][1],
                          questUses=[{"questId": u["questId"], "seq": u["seq"], "role": u["role"]} for u in uses],
                          evidence=dict(name="client-sheet", position="client-layout", questUses="client-sheet (index-by-territory)",
                                        territory="sheet: Level Type 45 row" if o["InstanceId"] in lv45 else "layout: %s territory of bg" % mode)))
    ecov = {o["InstanceId"] for o in eobj_markers}
    eobj_level_only = [dict(levelRow=k, eobjBaseId=r["object"], position=[r4(r["x"]), r4(r["y"]), r4(r["z"])], radius=r4(r["radius"]),
                            evidence="sheet(Level Type 45, Territory %d)" % T) for k, r in sorted(lv45.items()) if k not in ecov]
    doc = dict(schema="original-client-npcs/1", territory=T, bg=bg, territoryTypes=d["territoryTypes"], mode=mode,
               generatedFrom=dict(npcs="work/e27/lanes/blk-npcs-ew (build_npcs.py output for bg %s)" % bg, npcsSha256=hashlib.sha256(srcpath.read_bytes()).hexdigest(),
                                  markers="SceneBridge layers bg/planevent/planmap/planlive of the bg (make_markers.py)",
                                  sheets=["ENpcBase", "ENpcResident", "EObjName", "Level"], builder="work/e27/lanes/blk-npcs-ew/tools/build_territory_files.py"),
               status="engineering data; nothing spawned or seen in the client",
               spawnPolicies={"standing": "spawn by default", "decor": "spawn only with OF_EVENT_DECOR=1",
                              "quest-gated": "spawn only while one of spawn.questIds is available/active/ready (implementation_choice; layerSets are raw and not interpreted)",
                              "skip": "not written to the file (counts.skippedByReason)"},
               counts=dict(npcs=len(npcs), sourceMarkers=len(d["npcs"]), byPolicy=dict(stats), skippedByReason=dict(skipped), aetherytes=len(aeth),
                           eobjs=len(eobjs), eobjsNamed=sum(1 for x in eobjs if x["name"]), levelOnlyNpcs=len(level_only), levelOnlyEobjs=len(eobj_level_only),
                           unattributed=len(unattributed)),
               npcs=npcs, aetherytes=aeth, eobjs=eobjs, levelOnlyNpcs=level_only, levelOnlyEobjs=eobj_level_only, unattributed=unattributed)
    p = out / ("%d.json" % T)
    p.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return doc["counts"]


def main():
    terr = json.load(open(work / "terr.json", encoding="utf8"))
    qix = json.load(open(ROOT / "data/original-client/quests/index-by-territory.json", encoding="utf8"))["territories"]
    out = work / "out-npcs"
    out.mkdir(exist_ok=True)
    summary = {}
    only = {int(x) for x in sys.argv[2].split(",")} if len(sys.argv) > 2 else None
    for t, v in sorted(terr.items(), key=lambda kv: int(kv[0])):
        T = int(t)
        if only and T not in only:
            continue
        bg = v["bgPath"].rsplit("/level/", 1)[0].rsplit("/", 1)[1]
        srcpath = work / "territories-npcs" / ("%s.json" % bg)
        d = json.load(open(srcpath, encoding="utf8"))
        markers = json.load(open(work / "cache" / bg / "scene/markers.json", encoding="utf8"))["markers"]
        mode = "single" if len(d["territoryTypes"]) == 1 else ("canonical" if T == d["territoryId"] else "level")
        summary[T] = dict(bg=bg, mode=mode, **build(T, bg, mode, d, srcpath, markers, qix, out))
        print(T, bg, mode, json.dumps(summary[T]["byPolicy"]), summary[T]["npcs"], "aeth", summary[T]["aetherytes"], "eobj", summary[T]["eobjs"], flush=True)
    (work / "out-npcs-summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
