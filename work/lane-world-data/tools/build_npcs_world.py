"""lane-world-data: NPC datasets (schema original-client-npcs/1, same as data/original-client/npcs/<territory>.json) for the territories that
have none or are only served through a sibling id.

Inputs (read-only): data/territories/npcs/<bg>.json (placements, bases, appearance; tools/territory/npcs) and build/npc-src/<bg>.json (same tool, run on
the bgs the repository had not built: indoor s1e4/f1e4/f1e5 and the instance bgs), state/conversion-cache/territories/<bg>/scene/markers.json
(aetherytes, event objects), TC Level sheet (build/level.json, type 8/45 rows by territory), data/original-client/quests/index-by-territory.json.
Output: out/npcs/<territory>.json.
Evidence tags per entry: name=client-sheet, position=client-layout (marker) + sheet(Level) when levelRow.territory is this territory, territory
membership: sheet (Level row Territory) | layout (single-territory bg) | rule (opening layer name) | inferred.
"""
import sys, re, collections, hashlib, glob, os
sys.path.insert(0, "D:/Download/remake/work/lane-world-data/tools")
from common import *

GEAR_SLOTS = ("Head", "Body", "Hands", "Legs", "Feet", "Ears", "Neck", "Wrists", "RightRing", "LeftRing")
CUSTOMIZE_FIELDS = ("Race", "Gender", "BodyType", "Height", "Tribe", "Face", "HairStyle", "HairHighlight", "SkinColor",
                    "EyeHeterochromia", "HairColor", "HairHighlightColor", "FacialFeature", "FacialFeatureColor", "Eyebrows",
                    "EyeColor", "EyeShape", "Nose", "Jaw", "Mouth", "LipColor", "BustOrTone1", "ExtraFeature1", "ExtraFeature2OrBust",
                    "FacePaint", "FacePaintColor")
ACTIONABLE = {"Quest", "GilShop", "SpecialShop", "Warp", "DefaultTalk", "CustomTalk", "SwitchTalk", "GuildleveAssignment",
              "ChocoboTaxiStand", "GCShop", "TripleTriad", "CraftLeve", "TopicSelect", "PreHandler", "Story"}
RESIDENT_LAYER = re.compile(r"^(QST_ENPC_?\d+|PUB_ENPC_\d+|QST_OP_AND_PUB_ENPC_\d+)")
OPENING_LAYER = re.compile(r"(^|_)OP_|OP_ONLY|^QST_OP_")

# territory -> (bg, mode)
CFG = {
    181: ("s1t1", "opening"), 182: ("w1t1", "opening"), 183: ("f1t1", "opening"),
    198: ("s1e4", "single"), 204: ("f1e4", "single"), 205: ("f1e5", "single"), 210: ("w1e4", "single"), 212: ("w1e6", "single"),
}
LEVEL_MODE = {225: "f1f1", 226: "f1f1", 227: "f1f1", 232: "f1f3", 233: "f1f1", 248: "w1f2", 249: "s1f2", 252: "s1f1", 270: "w1f2", 271: "w1f2",
              272: "s1f1", 273: "w1f1", 274: "w1t1", 275: "w1f3", 277: "f1f2", 278: "w1f1", 279: "s1f2", 280: "s1f4", 301: "r1f1", 302: "r1f1",
              303: "f1f2", 304: "r1f1", 305: "l1f1", 306: "w1f4", 307: "s1f2", 308: "l1f1", 309: "l1f1", 330: "s1f4", 331: "r1fa", 335: "l1f1",
              1036: "s1d1", 1037: "f1d1", 1039: "f1r1", 1040: "f1d2", 1041: "s1d2", 1042: "r1d1", 1043: "w1d4", 1044: "w1d5", 1046: "s1fa",
              1047: "r1fa", 1053: "w1d5"}
LEVEL_MODE.update({180: "s1f6", 418: "r2t1", 419: "r2t2", 236: "f1f3", 328: "s1f5"})
for t, bg in LEVEL_MODE.items():
    CFG[t] = (bg, "level")

TERR_INFO = {}
INSTANCE_BGS = {"s1d1", "f1d1", "f1r1", "f1d2", "s1d2", "r1d1", "w1d4", "w1d5", "s1fa", "r1fa"}
_bases = None


def base_index():
    """baseId -> (name, title, base record) over every source bg file (first hit wins); used for Level-row-only placements."""
    global _bases
    if _bases is None:
        _bases = {}
        files = sorted(glob.glob(str(ROOT / "data/territories/npcs/*.json"))) + sorted(glob.glob(str(BUILD / "npc-src/*.json")))
        for f in files:
            b = os.path.basename(f)[:-5]
            if b in ("index", "model-paths", "model-paths-base-layers", "station-proposals") or b.endswith(".appearance"):
                continue
            d = source(b)[0]
            for k, v in d["bases"].items():
                _bases.setdefault(int(k), (b, v))
    return _bases


def gear_u32(e):
    if not e:
        return 0
    return (e["raw"] & 0xFFFFFF) | (((e.get("dye") or 0) & 0xFF) << 24)


def weapon_u64(e):
    if not e:
        return 0
    return (e["raw"] & 0xFFFFFFFFFFFF) | (((e.get("dye") or 0) & 0xFF) << 48)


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


_src = {}


def source(bg):
    if bg not in _src:
        p = ROOT / ("data/territories/npcs/%s.json" % bg)
        if not p.exists():
            p = BUILD / ("npc-src/%s.json" % bg)
        _src[bg] = (jl(p), p)
    return _src[bg]


_eobj_names = None


def eobj_names(ids):
    global _eobj_names
    import sh
    r = sh.read("EObjName", set(ids)).rows
    return {k: (v.get("Singular") if "Singular" in v else v.get("Column0")) for k, v in r.items()}


def build(T):
    bg, mode = CFG[T]
    d, srcpath = source(bg)
    lv8 = {k: r for k, r in level_by(T, 8)}
    lv45 = {k: r for k, r in level_by(T, 45)}
    qix = jl(ROOT / "data/original-client/quests/index-by-territory.json")["territories"]
    markers = jl(ROOT / ("state/conversion-cache/territories/%s/scene/markers.json" % bg))["markers"]
    single = len(d["territoryTypes"]) == 1
    npcs, unattributed, stats, skipped = [], [], collections.Counter(), collections.Counter()
    # 212: layer -> quest ids (phase gating, inferred)
    layer_q = collections.defaultdict(set)
    if T == 212:
        for n in d["npcs"]:
            for l in d["bases"][str(n["baseId"])]["links"]:
                if l["sheet"] == "Quest" and l["role"] in ("issuer", "target", "involved"):
                    layer_q[n["layer"]].add(l["id"])
    for n in d["npcs"]:
        b = d["bases"][str(n["baseId"])]
        ap = b["appearance"]
        name = n.get("name") or None
        lr = n.get("levelRow")
        klass = n["layerClass"]
        # --- territory membership
        member, mtag = False, None
        if mode == "opening":
            if OPENING_LAYER.search(n["layer"]) and (klass in ("opening-only",) or "OP_AND_PUB" in n["layer"] or n["layer"].startswith("QST_OP")):
                member, mtag = True, "rule: opening layer name (%s), layerSets raw" % n["layer"]
            if lr and lr.get("territory") == T:
                member, mtag = True, "sheet: Level row %s Territory=%d" % (lr["row"], T)
        elif mode == "single":
            member, mtag = True, "layout: bg %s holds only TerritoryType %s" % (bg, d["territoryTypes"])
            if lr and lr.get("territory") == T:
                mtag = "sheet: Level row %s Territory=%d" % (lr["row"], T)
        else:
            if lr and lr.get("territory") == T:
                member, mtag = True, "sheet: Level row %s Territory=%d" % (lr["row"], T)
        if not member:
            if mode == "level" and bg[2:3] in ("d", "r", "f") and bg[1:2].isdigit() and bg in INSTANCE_BGS and klass in ("quest", "generic") and name and not (lr and lr.get("territory") != T):
                unattributed.append(dict(enpcBaseId=n["baseId"], name=name, layer=n["layer"], layerSets=n.get("layerSets"),
                                         position=[r4(x) for x in n["position"]], reason="no Level row: territory among %s not attributable" % d["territoryTypes"]))
            continue
        hs = [handler(l) for l in b["links"] if l["sheet"] in ACTIONABLE]
        quest_links = [h for h in hs if h["kind"] == "Quest" and any(w in (h["role"] or "") for w in ("issuer", "target", "involved"))]
        leve_links = [h for h in hs if h["kind"] in ("GuildleveAssignment", "CraftLeve")]
        rescued = None
        if klass == "test" and lr and lr.get("territory") == T and lr.get("match") == "instanceId" and (quest_links or leve_links) and name:
            klass, rescued = "generic", "layer %s was class test; kept because Level row %s (Territory %d) matches the placement and the base has a %s handler" % (
                n["layer"], lr["row"], T, "leve" if leve_links else "quest")
        if klass in ("festival", "test"):
            policy, why = "skip", "layer class %s" % klass
        elif not name:
            policy, why = "skip", "no ENpcResident name (unnamed actor)"
        elif mode == "opening":
            policy, why = "standing", "opening layer %s: present while the character is in the opening territory (layerSets raw)" % n["layer"]
        elif klass == "opening-only":
            policy, why = "skip", "layer class opening-only (not this territory)"
        else:
            if klass == "quest" and RESIDENT_LAYER.match(n["layer"]):
                klass = "generic"
            if T == 212 and n["layer"].startswith("QST_ENPC"):
                own = sorted({h["questId"] for h in quest_links})
                qids = own or sorted(layer_q.get(n["layer"], []))
                if qids:
                    policy, why = "quest-gated", "212 phase layer %s: QST_ENPC_nnn layers are story phases (layer sets 1..17, one NPC appears in several); gated by %s (inferred rule, layer-set meaning unknown)" % (
                        n["layer"], "own quest links" if own else "the quest links of the layer")
                else:
                    policy, why = "decor", "212 phase layer %s without any quest link" % n["layer"]
                hs_q = qids
            elif mode == "level" and name and lr and lr.get("territory") == T:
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
        if policy == "quest-gated":
            qids = hs_q if (T == 212 and n["layer"].startswith("QST_ENPC")) else sorted({h["questId"] for h in quest_links})
        else:
            qids = []
        cust = ap.get("customize") or {}
        eq = ap.get("equipment") or {}
        kind = ap.get("modelKind")
        e = dict(enpcBaseId=n["baseId"], name=name, title=n.get("title"), instanceId=n["instanceId"], levelRow=lr, layer=n["layer"],
                 layerClass=klass, layerClassSource="upstream" if rescued is None else "rescued", layerSets=n.get("layerSets"),
                 position=[r4(x) for x in n["position"]], yaw=n["yaw"], scale=ap.get("scale", 1.0),
                 spawn=dict(policy=policy, reason=why, questIds=qids), handlers=hs,
                 evidence=dict(name="client-sheet", position="client-layout", handlers="client-sheet", layerSets="raw, not interpreted", territory=mtag))
        if rescued:
            e["evidence"]["rescue"] = rescued
        e["appearance"] = dict(modelKind=kind, complete=ap.get("complete"), modelCharaId=ap.get("modelCharaId"),
                               customize26=[int(cust.get(f, 0)) for f in CUSTOMIZE_FIELDS] if kind == "human" else None,
                               gear10=[gear_u32(eq.get(s)) for s in GEAR_SLOTS], main=weapon_u64(eq.get("MainHand")),
                               off=weapon_u64(eq.get("OffHand")), equipmentSource=ap.get("equipmentSource"), raceCode=ap.get("raceCode"))
        npcs.append(e)
    # Level type 8 rows of this territory that no marker covers (placement known from the sheet only)
    covered = {x["instanceId"] for x in npcs} | {x["levelRow"]["row"] for x in npcs if x.get("levelRow")}
    level_only = []
    for k, r in sorted(lv8.items()):
        if k not in covered and not any(x["enpcBaseId"] == r["object"] and abs(x["position"][0] - r["x"]) < 0.5 and abs(x["position"][2] - r["z"]) < 0.5 for x in npcs):
            level_only.append(dict(levelRow=k, enpcBaseId=r["object"], position=[r4(r["x"]), r4(r["y"]), r4(r["z"])], yaw=r4(r["yaw"]), radius=r4(r["radius"]),
                                   evidence="sheet(Level Type 8, Territory %d)" % T))
            bi = base_index().get(r["object"])
            if bi and bi[1].get("name"):
                bsrc, b = bi
                ap = b["appearance"]; cust = ap.get("customize") or {}; eq = ap.get("equipment") or {}; kind = ap.get("modelKind")
                hs = [handler(l) for l in b["links"] if l["sheet"] in ACTIONABLE]
                ql = [h for h in hs if h["kind"] == "Quest" and any(w in (h["role"] or "") for w in ("issuer", "target", "involved"))]
                if mode == "single" and T != 212:
                    pol = ("quest-gated" if ql else "standing")
                else:
                    pol = "quest-gated" if ql else "standing"
                npcs.append(dict(enpcBaseId=r["object"], name=b["name"], title=b.get("title"), instanceId=k, levelRow=dict(row=k, territory=T, match="levelRowOnly", distance=0.0, yaw=r["yaw"], eventId=r["eventId"], radius=r["radius"]),
                                 layer=None, layerClass="level-only", layerClassSource="derived", layerSets=None, position=[r4(r["x"]), r4(r["y"]), r4(r["z"])], yaw=r["yaw"], scale=ap.get("scale", 1.0),
                                 spawn=dict(policy=pol, reason="no layout marker; placement from sheet Level row %d; appearance from the same ENpcBase in %s" % (k, bsrc),
                                            questIds=sorted({h["questId"] for h in ql})), handlers=hs,
                                 evidence=dict(name="client-sheet", position="sheet(Level)", handlers="client-sheet", territory="sheet: Level row Territory=%d" % T, appearance="client-sheet via ENpcBase in %s" % bsrc),
                                 appearance=dict(modelKind=kind, complete=ap.get("complete"), modelCharaId=ap.get("modelCharaId"),
                                                 customize26=[int(cust.get(f, 0)) for f in CUSTOMIZE_FIELDS] if kind == "human" else None,
                                                 gear10=[gear_u32(eq.get(s2)) for s2 in GEAR_SLOTS], main=weapon_u64(eq.get("MainHand")), off=weapon_u64(eq.get("OffHand")),
                                                 equipmentSource=ap.get("equipmentSource"), raceCode=ap.get("raceCode"))))
                level_only[-1]["promotedToNpcs"] = True
    # aetherytes and event objects
    aeth = []
    for a in markers.get("aetherytes", []):
        if mode != "single":
            break
        aid = a["nativeData"]["ParentData"]["BaseId"]
        aeth.append(dict(aetheryteId=aid, handlerId=0x50000 | aid, handlerLabel="Aetheryte type 5 prefix is REFERENCE (Kawari/ClientStructs)", instanceId=a["InstanceId"],
                         layer=a["layer"], layerSets=a.get("layerSets"), position=[r4(x) for x in a["position"]], yaw=a["transform"]["rotation"][1],
                         evidence="client-layout"))
    eobj_markers = []
    for o in markers.get("eventObjects", []):
        iid = o["InstanceId"]
        if (iid in lv45) or (single and mode != "opening"):
            eobj_markers.append(o)
    names = eobj_names({int(o["nativeData"]["ParentData"]["BaseId"]) for o in eobj_markers}) if eobj_markers else {}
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
                                        territory="sheet: Level Type 45 row" if iid in lv45 else "layout: single-territory bg")))
    # Level type 45 rows (EObj) of this territory not covered by a marker
    ecov = {o["InstanceId"] for o in eobj_markers}
    eobj_level_only = [dict(levelRow=k, eobjBaseId=r["object"], position=[r4(r["x"]), r4(r["y"]), r4(r["z"])], radius=r4(r["radius"]),
                            evidence="sheet(Level Type 45, Territory %d)" % T) for k, r in sorted(lv45.items()) if k not in ecov]
    doc = dict(schema="original-client-npcs/1", territory=T, bg=bg, territoryTypes=d["territoryTypes"], mode=mode,
               generatedFrom=dict(npcs=str(srcpath.relative_to(ROOT)).replace("\\", "/"), npcsSha256=hashlib.sha256(srcpath.read_bytes()).hexdigest(),
                                  markers="state/conversion-cache/territories/%s/scene/markers.json" % bg,
                                  sheets=["ENpcResident", "EObjName", "Level"], builder="work/lane-world-data/tools/build_npcs_world.py"),
               status="engineering data; nothing spawned or seen in the client",
               spawnPolicies={"standing": "spawn by default", "decor": "spawn only with OF_EVENT_DECOR=1",
                              "quest-gated": "spawn only while one of spawn.questIds is available/active/ready (implementation_choice; layerSets are raw and not interpreted)",
                              "skip": "not written to the file (counts.skippedByReason)"},
               counts=dict(npcs=len(npcs), sourceMarkers=len(d["npcs"]), byPolicy=dict(stats), skippedByReason=dict(skipped), aetherytes=len(aeth),
                           eobjs=len(eobjs), eobjsNamed=sum(1 for x in eobjs if x["name"]), levelOnlyNpcs=len(level_only), levelOnlyEobjs=len(eobj_level_only),
                           unattributed=len(unattributed)),
               npcs=npcs, aetherytes=aeth, eobjs=eobjs, levelOnlyNpcs=level_only, levelOnlyEobjs=eobj_level_only, unattributed=unattributed)
    if mode == "opening":
        doc["note"] = ("Opening instance: placements are the opening layers (names EVT_OP_ONLY*/QST_OP_ONLY*/QST_OP_AND_PUB*), layerSets raw. Whether the ordinary "
                       "town layers of %s are also present in the opening is not in the data (unknown); the server file of the sibling town can be loaded "
                       "in addition at the implementer's choice." % bg)
    jd(doc, OUT / "npcs" / ("%d.json" % T))
    return doc["counts"]


EXISTING = {"w1t1": 130, "w1t2": 131, "s1t1": 128, "s1t2": 129, "f1t1": 132, "f1t2": 133, "w1f1": 140, "s1f1": 134, "f1f1": 148,
            "w1f2": 141, "s1f4": 138, "w1f3": 145, "w1f4": 146, "f1f2": 152, "f1f3": 153, "s1f5": 139, "f1f4": 154, "s1f2": 135,
            "s1f3": 137, "r1f1": 155, "l1f1": 156, "w1f5": 147}


def build_additions():
    """Entries missing from the 22 existing data/original-client/npcs files: (a) quest-layer NPCs whose only quest link has role 'issuer+target'
    (the lane-events builder tested role in (issuer, target, involved) and dropped them as 'quest layer without a quest link'); (b) NPCs of a
    class-test layer (QST_ENPC_TEST/TEST2) whose placement matches a Level row of the territory and whose base has a quest or leve handler."""
    res = {}
    for bg, T in EXISTING.items():
        d = source(bg)[0]
        o = jl(ROOT / ("data/original-client/npcs/%d.json" % T))
        have = {n["instanceId"] for n in o["npcs"]}
        adds = []
        for n in d["npcs"]:
            if n["instanceId"] in have or not n.get("name"):
                continue
            b = d["bases"][str(n["baseId"])]
            hs = [handler(l) for l in b["links"] if l["sheet"] in ACTIONABLE]
            ql = [h for h in hs if h["kind"] == "Quest" and any(w in (h["role"] or "") for w in ("issuer", "target", "involved"))]
            lvh = [h for h in hs if h["kind"] in ("GuildleveAssignment", "CraftLeve")]
            lr = n.get("levelRow")
            why = None
            if n["layerClass"] == "quest" and ql and not any(h["role"] in ("issuer", "target", "involved") for h in ql):
                why = "issuer+target role missed by the lane-events role test"
            elif n["layerClass"] == "test" and lr and lr.get("territory") == T and lr.get("match") == "instanceId" and (ql or lvh):
                why = "test-class layer %s rescued: Level row %s (Territory %d) matches and the base has a %s handler" % (n["layer"], lr["row"], T, "leve" if lvh else "quest")
            if not why:
                continue
            ap = b["appearance"]; cust = ap.get("customize") or {}; eq = ap.get("equipment") or {}; kind = ap.get("modelKind")
            qids = sorted({h["questId"] for h in ql})
            adds.append(dict(enpcBaseId=n["baseId"], name=n["name"], title=n.get("title"), instanceId=n["instanceId"], levelRow=lr, layer=n["layer"],
                             layerClass="quest" if n["layerClass"] == "quest" else "generic", layerClassSource="rescued", layerSets=n.get("layerSets"),
                             position=[r4(x) for x in n["position"]], yaw=n["yaw"], scale=ap.get("scale", 1.0),
                             spawn=dict(policy="quest-gated" if qids else "standing", reason=why, questIds=qids), handlers=hs,
                             evidence=dict(name="client-sheet", position="client-layout", handlers="client-sheet", layerSets="raw, not interpreted", rescue=why),
                             appearance=dict(modelKind=kind, complete=ap.get("complete"), modelCharaId=ap.get("modelCharaId"),
                                             customize26=[int(cust.get(f, 0)) for f in CUSTOMIZE_FIELDS] if kind == "human" else None,
                                             gear10=[gear_u32(eq.get(s2)) for s2 in GEAR_SLOTS], main=weapon_u64(eq.get("MainHand")), off=weapon_u64(eq.get("OffHand")),
                                             equipmentSource=ap.get("equipmentSource"), raceCode=ap.get("raceCode"))))
        if adds:
            jd(dict(schema="original-client-npcs-additions/1", territory=T, bg=bg, appendTo="data/original-client/npcs/%d.json -> npcs[]" % T, npcs=adds),
               OUT / "npcs-additions" / ("%d.json" % T))
        res[T] = len(adds)
    return res


if __name__ == "__main__":
    sys.path.insert(0, str(LANE / "tools"))
    only = [int(a) for a in sys.argv[1:]]
    res = {}
    for T in sorted(CFG):
        if only and T not in only:
            continue
        res[T] = build(T)
        print(T, CFG[T], json.dumps(res[T], ensure_ascii=False))
    jd(res, BUILD / "npc-counts.json", 1)
    if not only:
        print("additions", build_additions())
