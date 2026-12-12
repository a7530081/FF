"""blk-npcs-dt stage 2: project the territory NPC source files (stage 1) into data/original-client/npcs/<territory>.json (schema
original-client-npcs/1, the shape of the 2.0 files and of work/lane-world-data/out/npcs), plus the zone-line and aetherytes supplements.

Policy rules are the ones of work/lane-events/tools/build_enpc_data.py (producer of the 2.0 files) with the role test of
work/lane-world-data/tools/build_npcs_world.py ("issuer+target" counts), unchanged. Territory membership (implementation_choice,
recorded per entry in evidence.territory):
  single  : the bg holds one TerritoryType row                      -> every placement of the bg
  primary : the shared-bg row whose TerritoryType Name equals the bg  -> every placement except those whose Level row names a sibling
  level   : any other row of a shared bg (event/quest-duty copies)   -> only placements whose Level row (type 8) has Territory == T
Input : <scratch>/root/data/territories/npcs/<bg>.json (stage 1), <scratch>/root/state/.../markers.json, TC sheets (Level, ENpcResident,
        EObjName, Aetheryte, PlaceName, TerritoryType).
Output: <scratch>/out/data/original-client/npcs/<T>.json, <scratch>/out/data/original-client/travel/{zone-lines,aetherytes}-dt.json,
        <scratch>/out/data/territories/npcs/<bg>.json
Run   : python -I -B -X utf8 stage2_project.py <scratch-dir>
"""
import collections, hashlib, json, math, re, shutil, sys
from pathlib import Path

REPO = Path("D:/Download/remake")
LANE = Path(__file__).resolve().parent
sys.path.insert(0, str(LANE))
from territories import UNION, bg_table, rows as csv_rows  # noqa: E402

GEAR_SLOTS = ("Head", "Body", "Hands", "Legs", "Feet", "Ears", "Neck", "Wrists", "RightRing", "LeftRing")
CUSTOMIZE_FIELDS = ("Race", "Gender", "BodyType", "Height", "Tribe", "Face", "HairStyle", "HairHighlight", "SkinColor",
                    "EyeHeterochromia", "HairColor", "HairHighlightColor", "FacialFeature", "FacialFeatureColor", "Eyebrows",
                    "EyeColor", "EyeShape", "Nose", "Jaw", "Mouth", "LipColor", "BustOrTone1", "ExtraFeature1", "ExtraFeature2OrBust",
                    "FacePaint", "FacePaintColor")
ACTIONABLE = {"Quest", "GilShop", "SpecialShop", "Warp", "DefaultTalk", "CustomTalk", "SwitchTalk", "GuildleveAssignment",
              "ChocoboTaxiStand", "GCShop", "TripleTriad", "CraftLeve", "TopicSelect", "PreHandler", "Story"}
RESIDENT_LAYER = re.compile(r"^(QST_ENPC_?\d+|PUB_ENPC_\d+|QST_OP_AND_PUB_ENPC_\d+)")
QUEST_ROLES = ("issuer", "target", "involved")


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


def appearance(b):
    ap = b["appearance"]
    cust, eq, kind = ap.get("customize") or {}, ap.get("equipment") or {}, ap.get("modelKind")
    return dict(modelKind=kind, complete=ap.get("complete"), modelCharaId=ap.get("modelCharaId"),
                customize26=[int(cust.get(f, 0)) for f in CUSTOMIZE_FIELDS] if kind == "human" else None,
                gear10=[gear_u32(eq.get(s)) for s in GEAR_SLOTS], main=weapon_u64(eq.get("MainHand")), off=weapon_u64(eq.get("OffHand")),
                equipmentSource=ap.get("equipmentSource"), raceCode=ap.get("raceCode")), ap.get("scale", 1.0)


def r4(x):
    return round(x, 4)


def jd(obj, p, indent=None):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=indent, separators=(",", ":") if indent is None else None), "utf-8")


def main():
    scratch = Path(sys.argv[1]).resolve()
    root, out = scratch / "root", scratch / "out"
    sys.path.insert(0, str(root / "tools/territory/transport"))
    import _sheets as S  # noqa: E402
    level = S.read("Level").rows
    resident = S.read("ENpcResident").rows
    eobjn = S.read("EObjName").rows
    lv8, lv45 = collections.defaultdict(dict), collections.defaultdict(dict)
    for k, r in level.items():
        if r["Type"] == 8:
            lv8[r["Territory"]][k] = r
        elif r["Type"] == 45:
            lv45[r["Territory"]][k] = r
    csv = csv_rows()
    bgs = bg_table()
    rep = json.loads((scratch / "stage1-report.json").read_text("utf-8"))
    src = {}
    for bg in bgs:
        p = root / "data/territories/npcs" / f"{bg}.json"
        if p.exists():
            src[bg] = (json.loads(p.read_text("utf-8")), p)
    # appearance index over every source of this lane (Level-row-only NPCs whose base sits in another DT/EW scene)
    base_index = {}
    for bg, (d, _) in sorted(src.items()):
        for k, v in d["bases"].items():
            base_index.setdefault(int(k), (bg, v))

    summary = {}
    for T in UNION:
        bg = csv[T]["bg_path"].split("/level/")[0].split("/")[-1]
        info = bgs[bg]
        if bg not in src:
            summary[T] = {"missing": "no source file (layout not readable)"}
            continue
        d, srcpath = src[bg]
        ids = info["ids"]
        mode = "single" if len(ids) == 1 else ("primary" if T == info["primary"] else "level")
        markers = json.loads((root / f"state/conversion-cache/territories/{bg}/scene/markers.json").read_text("utf-8"))["markers"]
        npcs, stats, skipped = [], collections.Counter(), collections.Counter()
        for n in d["npcs"]:
            b = d["bases"][str(n["baseId"])]
            lr = n.get("levelRow")
            if mode == "single":
                member, tag = True, f"layout: bg {bg} holds only TerritoryType {ids}"
            elif mode == "primary":
                member = not (lr and lr.get("territory") in ids and lr["territory"] != T)
                tag = f"layout: primary row of shared bg {bg} {ids}; Level row names no sibling"
            else:
                member = bool(lr and lr.get("territory") == T)
                tag = f"sheet: Level row {lr and lr['row']} Territory={T}"
            if lr and lr.get("territory") == T:
                tag = f"sheet: Level row {lr['row']} Territory={T}"
            if not member:
                continue
            name = resident.get(n["baseId"], {}).get("Singular") or None
            if name != (n.get("name") or None):
                raise SystemExit(f"name mismatch {bg} {n['baseId']} {name!r} {n.get('name')!r}")
            hs = [handler(l) for l in b["links"] if l["sheet"] in ACTIONABLE]
            ql = [h for h in hs if h["kind"] == "Quest" and any(w in (h["role"] or "") for w in QUEST_ROLES)]
            lvh = [h for h in hs if h["kind"] in ("GuildleveAssignment", "CraftLeve")]
            klass, ksrc, rescued = n["layerClass"], "upstream", None
            if klass == "test" and lr and lr.get("territory") == T and lr.get("match") == "instanceId" and (ql or lvh) and name:
                klass, ksrc, rescued = "generic", "rescued", (f"layer {n['layer']} was class test; kept because Level row {lr['row']} (Territory {T}) "
                                                              f"matches the placement and the base has a {'leve' if lvh else 'quest'} handler")
            if klass == "quest" and RESIDENT_LAYER.match(n["layer"]):
                klass, ksrc = "generic", "derived: resident layer name"
            if klass in ("festival", "test", "temporary"):
                policy, why = "skip", f"layer class {klass}"
            elif klass == "opening-only":
                policy, why = "skip", "layer class opening-only"
            elif not name:
                policy, why = "skip", "no ENpcResident name (unnamed actor)"
            elif klass == "generic":
                policy, why = ("standing", "generic layer, named, has a handler link") if hs else ("decor", "generic layer, named, no handler link")
            else:   # quest and other layer names: only with a quest link
                policy, why = (("quest-gated", "quest layer; spawn only while one of questIds is available/active/ready") if ql
                               else ("skip", "quest layer without a quest link" if klass == "quest" else "layer of unclassified name without a quest link"))
            stats[policy] += 1
            if policy == "skip":
                skipped[why] += 1
                continue
            ap, scale = appearance(b)
            e = dict(enpcBaseId=n["baseId"], name=name, title=n.get("title"), instanceId=n["instanceId"], levelRow=lr, layer=n["layer"],
                     layerClass=klass, layerClassSource=ksrc, layerSets=n.get("layerSets"), position=[r4(x) for x in n["position"]], yaw=n["yaw"],
                     scale=scale, spawn=dict(policy=policy, reason=why, questIds=sorted({h["questId"] for h in ql}) if policy == "quest-gated" else []),
                     handlers=hs, evidence=dict(name="client-sheet", position="client-layout", handlers="client-sheet", layerSets="raw, not interpreted", territory=tag),
                     appearance=ap)
            if rescued:
                e["evidence"]["rescue"] = rescued
            npcs.append(e)
        # Level type 8 rows of T that no placement covers
        covered = {x["instanceId"] for x in npcs} | {x["levelRow"]["row"] for x in npcs if x.get("levelRow")}
        level_only, promoted = [], 0
        for k, r in sorted(lv8[T].items()):
            if k in covered or any(x["enpcBaseId"] == r["Object"] and abs(x["position"][0] - r["X"]) < 0.5 and abs(x["position"][2] - r["Z"]) < 0.5 for x in npcs):
                continue
            nm = resident.get(r["Object"], {}).get("Singular") or None
            rec = dict(levelRow=k, enpcBaseId=r["Object"], name=nm, position=[r4(r["X"]), r4(r["Y"]), r4(r["Z"])], yaw=r4(r["Yaw"]), radius=r4(r["Radius"]),
                       evidence=f"sheet(Level Type 8, Territory {T})")
            bi = base_index.get(r["Object"])
            if bi and nm:
                bsrc, b = bi
                hs = [handler(l) for l in b["links"] if l["sheet"] in ACTIONABLE]
                ql = [h for h in hs if h["kind"] == "Quest" and any(w in (h["role"] or "") for w in QUEST_ROLES)]
                ap, scale = appearance(b)
                npcs.append(dict(enpcBaseId=r["Object"], name=nm, title=b.get("title"), instanceId=k,
                                 levelRow=dict(row=k, territory=T, match="levelRowOnly", distance=0.0, yaw=r["Yaw"], eventId=r["EventId"], radius=r["Radius"]),
                                 layer=None, layerClass="level-only", layerClassSource="derived", layerSets=None, position=rec["position"], yaw=r["Yaw"], scale=scale,
                                 spawn=dict(policy="quest-gated" if ql else "standing",
                                            reason=f"no layout marker; placement from sheet Level row {k}; appearance from the same ENpcBase in scene {bsrc}",
                                            questIds=sorted({h["questId"] for h in ql})), handlers=hs,
                                 evidence=dict(name="client-sheet", position="sheet(Level)", handlers="client-sheet", territory=f"sheet: Level row Territory={T}",
                                               appearance=f"client-sheet via ENpcBase in scene {bsrc}"), appearance=ap))
                rec["promotedToNpcs"] = True
                promoted += 1
            level_only.append(rec)
        # aetherytes, event objects
        aeth = []
        if mode in ("single", "primary"):
            for a in markers.get("aetherytes", []):
                aid = a["nativeData"]["ParentData"]["BaseId"]
                aeth.append(dict(aetheryteId=aid, handlerId=0x50000 | aid, handlerLabel="Aetheryte type 5 prefix is REFERENCE (Kawari/ClientStructs)",
                                 instanceId=a["InstanceId"], layer=a["layer"], layerSets=a.get("layerSets"), position=[r4(x) for x in a["position"]],
                                 yaw=a["transform"]["rotation"][1], evidence="client-layout"))
        eo = [o for o in markers.get("eventObjects", []) if mode in ("single", "primary") or o["InstanceId"] in lv45[T]]
        if mode == "primary":      # drop objects whose Level row names a sibling
            sib = {k for t in ids if t != T for k in lv45[t]}
            eo = [o for o in eo if o["InstanceId"] not in sib]
        eobjs = [dict(eobjBaseId=int(o["nativeData"]["ParentData"]["BaseId"]), name=(eobjn.get(int(o["nativeData"]["ParentData"]["BaseId"]), {}).get("Singular") or None),
                      instanceId=o["InstanceId"], layer=o["layer"], layerClass="festival" if o.get("effectiveFestivalId") else "base", layerSets=o.get("layerSets"),
                      position=[r4(x) for x in o["position"]], yaw=o["transform"]["rotation"][1], questUses=[],
                      evidence=dict(name="client-sheet", position="client-layout", questUses="not derived (data/original-client/quests/index-by-territory.json has no Dawntrail territory)",
                                    territory="sheet: Level Type 45 row" if o["InstanceId"] in lv45[T] else f"layout: {mode} bg"))
                 for o in eo]
        ecov = {o["InstanceId"] for o in eo}
        eobj_level_only = [dict(levelRow=k, eobjBaseId=r["Object"], position=[r4(r["X"]), r4(r["Y"]), r4(r["Z"])], radius=r4(r["Radius"]),
                                evidence=f"sheet(Level Type 45, Territory {T})") for k, r in sorted(lv45[T].items()) if k not in ecov]
        lay = {p: i["sha256"] for p, i in rep[bg]["sources"].items()}
        doc = dict(schema="original-client-npcs/1", territory=T, bg=bg, territoryTypes=ids, mode=mode,
                   generatedFrom=dict(npcs=f"data/territories/npcs/{bg}.json", npcsSha256=hashlib.sha256(srcpath.read_bytes()).hexdigest(),
                                      layout=lay, layoutFiles="planevent.lgb + planmap.lgb read through SceneBridge single-file lookups (read-only installation); no state/conversion-cache copy",
                                      sheets=["ENpcResident", "EObjName", "Level"], builder="work/e27/lanes/blk-npcs-dt/stage1_source.py + stage2_project.py"),
                   status="engineering data; nothing spawned or seen in the client",
                   spawnPolicies={"standing": "generic layer, named, with a handler link: spawn by default",
                                  "decor": "generic layer, named, without handler: spawn only with OF_EVENT_DECOR=1",
                                  "quest-gated": "quest layer: spawn only while one of spawn.questIds is available/active/ready (implementation_choice; layerSets are raw and not interpreted)",
                                  "skip": "not written to the file (counts.skippedByReason): festival, test, opening-only, unnamed, or quest layer without quest link"},
                   counts=dict(npcs=len(npcs), sourceMarkers=len(d["npcs"]), byPolicy=dict(stats), skippedByReason=dict(skipped), aetherytes=len(aeth), eobjs=len(eobjs),
                               eobjsNamed=sum(1 for x in eobjs if x["name"]), levelOnlyNpcs=len(level_only), levelOnlyPromoted=promoted, levelOnlyEobjs=len(eobj_level_only)),
                   npcs=npcs, aetherytes=aeth, eobjs=eobjs, levelOnlyNpcs=level_only, levelOnlyEobjs=eobj_level_only)
        if mode == "level":
            doc["note"] = (f"Territory {T} shares bg {bg} with {[i for i in ids if i != T]}; only placements whose Level row names {T} are listed (the layout does not "
                           f"say which copy a placement belongs to). The primary file of the bg is {info['primary']}.")
        if mode == "level" and not npcs:
            # shared-bg copy without a single Level-row attributed NPC: a file would only make the territory look "served" with no NPCs
            summary[T] = dict(bg=bg, mode=mode, withheld="no placement of the shared bg is attributable to this TerritoryType (no Level type 8 row)",
                              eobjsInScene=len(eobjs))
            continue
        jd(doc, out / f"data/original-client/npcs/{T}.json")
        summary[T] = dict(bg=bg, mode=mode, **doc["counts"])
    # source files for the patch
    for bg, (d, p) in src.items():
        (out / "data/territories/npcs").mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, out / "data/territories/npcs" / f"{bg}.json")
    stale = [p for p in (out / "data/original-client/npcs").glob("*.json") if int(p.stem) in {t for t, v in summary.items() if "withheld" in v}]
    for p in stale:
        p.unlink()
    jd(summary, scratch / "stage2-summary.json", 1)
    for T, s in summary.items():
        print(T, json.dumps(s, ensure_ascii=False))


if __name__ == "__main__":
    main()
