"""Lane-events: project the existing ENpc/EObj/aetheryte placement data into the per-territory files the event flow reads.

Reads (all read-only, nothing is rerun):
  data/territories/npcs/<bg>.json           placements + per-base links/appearance (tools/territory/npcs, WP04; TC sheets + cached scene layers)
  state/conversion-cache/territories/<bg>/scene/markers.json   aetherytes + event objects (Level/LGB instances)
  data/original-client/quests/index-by-territory.json          EObj names/uses of quest actors (client-sheet)
  TC sheets ENpcResident / EObjName / Aetheryte under D:/Download/FINAL FANTASY XIV TC/.../named_tables/exd (re-read here for names)
Writes (only under work/lane-events/changed/data/original-client/npcs/): <territoryId>.json for each territory below.
Run: C:/.../python.exe -B -X utf8 work/lane-events/tools/build_enpc_data.py
Evidence tiers: client-sheet = TC sheet value; client-layout = TC level/LGB instance; derived = rule on this page; implementation_choice = no source.
"""
import json, os, re, sys, hashlib, collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "work/lane-events/changed/data/original-client/npcs"
sys.path.insert(0, str(ROOT / "tools/job_audit"))
import local_excel as LE   # noqa: E402  (read-only sheet reader)

EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
BGS = {"w1t1": 130, "w1t2": 131, "s1t1": 128, "s1t2": 129, "f1t1": 132, "f1t2": 133, "w1f1": 140, "s1f1": 134, "f1f1": 148,
       "w1f2": 141, "s1f4": 138, "w1f3": 145, "w1f4": 146, "f1f2": 152, "f1f3": 153, "s1f5": 139, "f1f4": 154, "s1f2": 135,
       "s1f3": 137, "r1f1": 155, "l1f1": 156, "w1f5": 147}
GEAR_SLOTS = ("Head", "Body", "Hands", "Legs", "Feet", "Ears", "Neck", "Wrists", "RightRing", "LeftRing")
# ENpcBase customize columns in sheet order; the 26-byte wire order of CommonSpawn customize is the same positional order
# (appearance-tc.json customizeOrder; verified on shared bases by check_events_data.py).
CUSTOMIZE_FIELDS = ("Race", "Gender", "BodyType", "Height", "Tribe", "Face", "HairStyle", "HairHighlight", "SkinColor",
                    "EyeHeterochromia", "HairColor", "HairHighlightColor", "FacialFeature", "FacialFeatureColor", "Eyebrows",
                    "EyeColor", "EyeShape", "Nose", "Jaw", "Mouth", "LipColor", "BustOrTone1", "ExtraFeature1", "ExtraFeature2OrBust")
# The sheet has 26 customize columns in total: the last two (FacePaint, FacePaintColor) follow.
CUSTOMIZE_FIELDS = CUSTOMIZE_FIELDS + ("FacePaint", "FacePaintColor")
# derived rule: the resident layers of the Limsa/Gridania towns are named QST_ENPC01.. (no underscore) and sit in planner.lgb; the upstream
# class rule only matches QST_ENPC_nnn, so they were labelled "quest" (docs/territory-npcs.md says residents sit in quest-named layers there)
RESIDENT_LAYER = re.compile(r"^(QST_ENPC_?\d+|PUB_ENPC_\d+|QST_OP_AND_PUB_ENPC_\d+)")
ACTIONABLE = {"Quest", "GilShop", "SpecialShop", "Warp", "DefaultTalk", "CustomTalk", "SwitchTalk", "GuildleveAssignment",
              "ChocoboTaxiStand", "GCShop", "TripleTriad", "CraftLeve", "TopicSelect", "PreHandler", "Story"}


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


def sheet_names(sheet, ids, col=0):
    s = LE.read_sheet(EXD, sheet, row_ids=set(ids), source_columns={col})
    key = "Column%d" % col
    return {r: v[key] for r, v in s.rows.items()}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    qix = json.load(open(ROOT / "data/original-client/quests/index-by-territory.json", encoding="utf8"))["territories"]
    summary = {}
    for bg, tid in BGS.items():
        src = ROOT / ("data/territories/npcs/%s.json" % bg)
        if not src.exists():
            summary[tid] = "missing source %s" % src
            continue
        d = json.load(open(src, encoding="utf8"))
        markers = json.load(open(ROOT / ("state/conversion-cache/territories/%s/scene/markers.json" % bg), encoding="utf8"))["markers"]
        base_ids = {int(n["baseId"]) for n in d["npcs"]}
        resident = sheet_names("ENpcResident", base_ids, 0)
        npcs, stats, skipped = [], collections.Counter(), collections.Counter()
        for n in d["npcs"]:
            b = d["bases"][str(n["baseId"])]
            ap = b["appearance"]
            name = resident.get(n["baseId"]) or None
            if name is not None and name != n["name"]:
                raise SystemExit("name mismatch %s %s %r %r" % (bg, n["baseId"], name, n["name"]))
            hs = [handler(l) for l in b["links"] if l["sheet"] in ACTIONABLE]
            quest_links = [h for h in hs if h["kind"] == "Quest" and h["role"] in ("issuer", "target", "involved")]
            klass = n["layerClass"]
            klass_src = "upstream"
            if klass == "quest" and RESIDENT_LAYER.match(n["layer"]):
                klass, klass_src = "generic", "derived: resident layer name"
            if klass != "generic" and klass != "quest":
                policy, why = "skip", "layer class %s" % klass
            elif not name:
                policy, why = "skip", "no ENpcResident name (unnamed actor)"
            elif klass == "generic":
                policy, why = ("standing", "generic layer, named, has a handler link") if hs else ("decor", "generic layer, named, no handler link")
            else:
                policy, why = ("quest-gated", "quest layer; spawn only while one of questIds is available/active/ready") if quest_links else ("skip", "quest layer without a quest link")
            stats[policy] += 1
            if policy == "skip":
                skipped[why] += 1
                continue
            cust = ap.get("customize") or {}
            eq = ap.get("equipment") or {}
            e = dict(enpcBaseId=n["baseId"], name=name, title=n.get("title"), instanceId=n["instanceId"], levelRow=n.get("levelRow"),
                     layer=n["layer"], layerClass=klass, layerClassSource=klass_src, layerSets=n.get("layerSets"), position=[round(x, 4) for x in n["position"]],
                     yaw=n["yaw"], scale=ap.get("scale", 1.0),
                     spawn=dict(policy=policy, reason=why, questIds=sorted({h["questId"] for h in quest_links}) if policy == "quest-gated" else []),
                     handlers=hs, evidence=dict(name="client-sheet", position="client-layout", handlers="client-sheet", layerSets="raw, not interpreted"))
            if policy != "skip":
                kind = ap.get("modelKind")
                e["appearance"] = dict(modelKind=kind, complete=ap.get("complete"), modelCharaId=ap.get("modelCharaId"),
                                       customize26=[int(cust.get(f, 0)) for f in CUSTOMIZE_FIELDS] if kind == "human" else None,
                                       gear10=[gear_u32(eq.get(s)) for s in GEAR_SLOTS], main=weapon_u64(eq.get("MainHand")),
                                       off=weapon_u64(eq.get("OffHand")), equipmentSource=ap.get("equipmentSource"), raceCode=ap.get("raceCode"))
            npcs.append(e)
        # aetherytes (Level/LGB instances of the town scene)
        aeth = []
        for a in markers.get("aetherytes", []):
            aid = a["nativeData"]["ParentData"]["BaseId"]
            aeth.append(dict(aetheryteId=aid, handlerId=0x50000 | aid, handlerLabel="Aetheryte type 5 prefix is REFERENCE (Kawari/ClientStructs)",
                             instanceId=a["InstanceId"], layer=a["layer"], layerSets=a.get("layerSets"), position=[round(x, 4) for x in a["position"]],
                             yaw=a["transform"]["rotation"][1], evidence="client-layout"))
        # event objects
        eo_ids = {int(o["nativeData"]["ParentData"]["BaseId"]) for o in markers.get("eventObjects", [])}
        eo_names = sheet_names("EObjName", eo_ids, 0) if eo_ids else {}
        quest_eobj = {e["id"]: e for e in (qix.get(str(tid), {}).get("eobjs") or [])}
        eobjs = []
        for o in markers.get("eventObjects", []):
            bid = int(o["nativeData"]["ParentData"]["BaseId"])
            uses = [u for u in (quest_eobj.get(bid, {}).get("uses") or [])]
            eobjs.append(dict(eobjBaseId=bid, name=eo_names.get(bid) or None, instanceId=o["InstanceId"], layer=o["layer"],
                              layerClass="festival" if o.get("effectiveFestivalId") else "base", layerSets=o.get("layerSets"),
                              position=[round(x, 4) for x in o["position"]], yaw=o["transform"]["rotation"][1],
                              questUses=[{"questId": u["questId"], "seq": u["seq"], "role": u["role"]} for u in uses],
                              evidence=dict(name="client-sheet", position="client-layout", questUses="client-sheet (index-by-territory)")))
        doc = dict(schema="original-client-npcs/1", territory=tid, bg=bg, territoryTypes=d["territoryTypes"],
                   generatedFrom=dict(npcs=str(src.relative_to(ROOT)).replace("\\", "/"), npcsSha256=hashlib.sha256(src.read_bytes()).hexdigest(),
                                      markers="state/conversion-cache/territories/%s/scene/markers.json" % bg,
                                      sheets=["ENpcResident", "EObjName"]),
                   status="engineering data; nothing spawned or seen in the client",
                   spawnPolicies={"standing": "generic layer, named, with a handler link: spawn by default",
                                  "decor": "generic layer, named, without handler: spawn only with OF_EVENT_DECOR=1",
                                  "quest-gated": "quest layer: spawn only while one of spawn.questIds is available/active/ready (implementation_choice; layerSets are raw and not interpreted)",
                                  "skip": "not written to the file (counts.skippedByReason): festival, test, opening-only, unnamed, or quest layer without quest link"},
                   counts=dict(npcs=len(npcs), sourceMarkers=len(d["npcs"]), byPolicy=dict(stats), skippedByReason=dict(skipped), aetherytes=len(aeth), eobjs=len(eobjs), eobjsNamed=sum(1 for x in eobjs if x["name"])),
                   npcs=npcs, aetherytes=aeth, eobjs=eobjs)
        json.dump(doc, open(OUT / ("%d.json" % tid), "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
        summary[tid] = doc["counts"]
        print(tid, bg, json.dumps(doc["counts"], ensure_ascii=False))


if __name__ == "__main__":
    main()
