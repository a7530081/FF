# E25-C copy of work/lane-world-data/tools/npcs/build_npcs.py: output work/e25c/out/npc-src, + bgs l1e1 (351) and r1e2 (395). Run: --bgs l1e1,r1e2
"""WP04 data half: original NPC (EventNPC) placement and appearance source rows for Ul'dah and Thanalan.

Read-only inputs
  * state/conversion-cache/territories/<bg>/scene/markers.json and scene/layers/{planevent,planmap}.json
  * TC sheets under D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd, read single sheets through
    tools/territory/transport/_sheets.py (EXDSchema field names, schemas kept in tools/territory/npcs/schemas_src)
    and tools/story/_msq_schema.py (named Quest columns, pinned Quest schema)
  * data/story/msq/chain.json, data/jobs/job-quests.json, data/territories/transports/*.json
  * state/conversion-cache/territories/<bg>/collision/gate-report.json (per-marker reachability, not re-flooded)
  * D:/Download/nj4h96/index/assets.sqlite and the installation's 040000.win32.index2 (path existence only)
Writes data/territories/npcs/<bg>.json and data/territories/npcs/index.json. Nothing is converted.
Run: python -I -X utf8 tools/territory/npcs/build_npcs.py
"""
from __future__ import annotations
import collections, json, math, re, sqlite3, struct, sys, zlib
from pathlib import Path

HERE = Path("D:/Download/remake/work/lane-world-data/tools/npcs")   # E25-C copy: schemas and _sheets of the lane copy
ROOT = Path("D:/Download/remake")
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools/story"))
import _sheets as S            # noqa: E402
import _msq_schema as QS       # noqa: E402

S.SRC = HERE / "schemas_src"
S.EXPANDED = HERE / "schemas_expanded"
EXD = S.EXD
CACHE = ROOT / "state/conversion-cache/territories"
OUT = ROOT / "work/e25c/out/npc-src"   # E25-C: own output dir
OUT.mkdir(parents=True, exist_ok=True)
TOOL_VERSION = "territory-npcs/2026-12-05.1"
BGS = {"w1t1": 130, "w1t2": 131, "w1f1": 140, "w1f2": 141}
# phase 2 (2026-12-05): further territories in main-story order; `--bgs a,b,c` builds only those placement files, merges their entries
# into index.json and leaves the union model-path files of the first four untouched (id = first TerritoryType of the scene).
EXTRA_BGS = {"l1e1": 351, "r1e2": 395, "s1f6": 180, "r2t1": 418, "r2t2": 419, "s1e4": 198, "f1e4": 204, "f1e5": 205, "s1d1": 1016, "f1d1": 1036, "f1r1": 1039, "f1d2": 1040, "s1d2": 1041, "r1d1": 1042, "w1d4": 1043, "w1d5": 1044, "s1fa": 1046, "r1fa": 1047, "w1e4": 210, "s1t1": 128, "s1t2": 129, "f1t1": 132, "f1t2": 133, "s1f4": 138, "f1f1": 148, "w1e6": 212, "w1f3": 145, "w1f4": 146,
             "f1f2": 152, "f1f3": 153, "s1f5": 139, "f1f4": 154, "s1f2": 135, "s1f3": 137, "r1f1": 155, "l1f1": 156, "w1f5": 147, "s1f1": 134}
SUBSET = False
if "--bgs" in sys.argv:
    _i = sys.argv.index("--bgs")
    _want = sys.argv[_i + 1].split(",")
    BGS = {b: {**BGS, **EXTRA_BGS}[b] for b in _want}
    SUBSET = True
SQLITE = "file:D:/Download/nj4h96/index/assets.sqlite?mode=ro"
INDEX2 = Path("D:/Download/FINAL FANTASY XIV TC/game/sqpack/ffxiv/040000.win32.index2")
QUEST_SCHEMA = ROOT / "state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml"


# ----------------------------------------------------------------------------------------- sheet helpers
def sub_rows(sheet: str, row_ids=None):
    """Subrow sheets (GilShopItem, SwitchTalkVariation, Behavior). Non-string columns only, physical-order names."""
    hdr = (EXD / f"{sheet}.exh").read_bytes()
    fixed = struct.unpack_from(">H", hdr, 6)[0]
    ncol, npage, nlang = struct.unpack_from(">HHH", hdr, 8)
    cols = list(struct.iter_unpack(">HH", hdr[32:32 + 4 * ncol]))
    phys = sorted(enumerate(cols), key=lambda it: (it[1][1], it[1][0]))
    pages = [struct.unpack_from(">I", hdr, 32 + ncol * 4 + i * 8)[0] for i in range(npage)]
    out: dict[int, list[dict]] = {}
    for pi, page in enumerate(pages):
        p = EXD / f"{sheet}_{page}.exd"
        if not p.exists():
            p = EXD / f"{sheet}_{page}_tc.exd"
        data = p.read_bytes()
        isz = struct.unpack_from(">I", data, 8)[0]
        for rid, off in struct.iter_unpack(">II", data[32:32 + isz]):
            if row_ids is not None and rid not in row_ids:
                continue
            size, cnt = struct.unpack_from(">IH", data, off)
            body = data[off + 6: off + 6 + size]
            subs = []
            for i in range(cnt):
                base = i * (2 + fixed)
                v = {"SubRow": struct.unpack_from(">H", body, base)[0]}
                for n, (_, (kind, o)) in enumerate(phys):
                    if kind == 0:
                        continue
                    if 25 <= kind <= 32:
                        v[f"Column{n}"] = bool(body[base + 2 + o] & (1 << (kind - 25)))
                    else:
                        v[f"Column{n}"] = struct.unpack_from(QS.FORMATS[kind], body, base + 2 + o)[0]
                subs.append(v)
            out[rid] = subs
    return out


def index2_hashes() -> set[int]:
    raw = INDEX2.read_bytes()
    if raw[:6] != b"SqPack":
        raise ValueError("index2")
    start, size = struct.unpack_from("<II", raw, struct.unpack_from("<I", raw, 12)[0] + 8)
    return {h for h, _ in struct.iter_unpack("<II", raw[start:start + size])}


# ----------------------------------------------------------------------------------------- path rules
EQUIP_SLOTS = (("Head", "met"), ("Body", "top"), ("Hands", "glv"), ("Legs", "dwn"), ("Feet", "sho"))
ACC_SLOTS = (("Ears", "ear"), ("Neck", "nek"), ("Wrists", "wrs"), ("LeftRing", "ril"), ("RightRing", "rir"))
MONSTER_SLOT = {"met", "top", "glv", "dwn", "sho"}


def race_code(race: int, gender: int, tribe: int) -> int:
    """prepare_town_npcs.race_id: family (1 Midlander, 3 Highlander, 5 Elezen, 7 Miqo'te, 9 Roegadyn, 11 Lalafell,
    13 Au Ra, 15 Hrothgar, 17 Viera) + gender (0 male, 1 female), times 100, plus 1."""
    family = (1 if tribe == 1 else 3) if race == 1 else {2: 5, 3: 11, 4: 7, 5: 9, 6: 13, 7: 15, 8: 17}[race]
    return (family + gender) * 100 + 1


def main():
    import time
    t0 = time.time()
    db = sqlite3.connect(SQLITE, uri=True)
    idx2 = index2_hashes()
    path_cache: dict[str, dict] = {}

    def exists(path: str) -> dict:
        r = path_cache.get(path)
        if r is None:
            r = {"sqlite": db.execute("select 1 from assets where game_path=? limit 1", (path,)).fetchone() is not None,
                 "index2": (zlib.crc32(path.encode("ascii")) ^ 0xFFFFFFFF) in idx2}
            path_cache[path] = r
        return r

    def first_existing(paths):
        for p in paths:
            if exists(p)["index2"] or exists(p)["sqlite"]:
                return p
        return None

    # ---------------------------------------------------------------------------- scene markers
    markers: dict[str, list[dict]] = {}
    layer_tables: dict[str, dict[tuple, dict]] = {}
    scene_meta = {}
    for bg in BGS:
        m = json.loads((CACHE / bg / "scene/markers.json").read_text("utf-8"))
        markers[bg] = m["markers"].get("eventNpcs", [])
        chairs = m["markers"].get("chairMarkers", [])
        planner = CACHE / bg / "scene/layers/planner.json"      # phase 2: planner.lgb (export_planner_layer.py); not in markers.json
        if planner.exists():
            keys = ("id", "InstanceId", "Name", "type", "layer", "layerId", "rootLayerId", "festivalId", "effectiveFestivalId",
                    "effectiveTemporary", "layerSets", "position", "matrix", "transform", "trigger")
            for pm in json.loads(planner.read_text("utf-8"))["markers"]:
                if pm["type"] in ("EventNPC", "ChairMarker"):
                    item = {k: pm.get(k) for k in keys}
                    item["layerFile"] = "planner"; item["nativeData"] = pm.get("nativeData") or {}
                    (markers[bg] if pm["type"] == "EventNPC" else chairs).append(item)
        scene_meta[bg] = {"territoryTypes": m["territoryTypes"], "chairs": chairs, "aetherytes": m["markers"].get("aetherytes", []),
                          "exits": m["markers"].get("exits", []), "popRanges": m["markers"].get("popRanges", []),
                          "eventObjects": m["markers"].get("eventObjects", [])}
        tab = {}
        for lf in ("planevent", "planmap", "planner"):
            if lf == "planner" and not planner.exists():
                continue
            d = json.loads((CACHE / bg / f"scene/layers/{lf}.json").read_text("utf-8"))
            for l in d["layers"]:
                tab[(lf, l["LayerId"])] = l
        layer_tables[bg] = tab
    base_ids = {e["nativeData"]["ParentData"]["ParentData"]["BaseId"] for bg in BGS for e in markers[bg]}
    print(f"markers {sum(len(v) for v in markers.values())}, unique ENpcBase {len(base_ids)}", flush=True)

    # ---------------------------------------------------------------------------- sheets
    enpcbase = S.read("ENpcBase", base_ids).rows
    enpcres = S.read("ENpcResident", base_ids).rows
    equip_ids = {b["NpcEquip"] for b in enpcbase.values() if b["NpcEquip"]}
    npcequip = S.read("NpcEquip", equip_ids).rows
    mc_ids = {b["ModelChara"] for b in enpcbase.values() if b["ModelChara"]}
    modelchara = S.read("ModelChara", mc_ids).rows
    level = S.read("Level").rows
    tt = S.read("TerritoryType").rows
    place = S.read("PlaceName").rows
    lev8: dict[tuple, list] = collections.defaultdict(list)
    terr_all = {t for bg in BGS for t in scene_meta[bg]["territoryTypes"]}
    for k, r in level.items():
        if r["Type"] == 8 and r["Territory"] in terr_all:
            lev8[(r["Territory"], r["Object"])].append((k, r))
    # links
    links: dict[int, list[tuple[int, int]]] = {}
    for b, r in enpcbase.items():
        links[b] = [(i, r[f"ENpcData{i}"]) for i in range(32) if r[f"ENpcData{i}"]]
    all_ids = {v for ls in links.values() for _, v in ls}
    HW = lambda v: v >> 16  # noqa: E731
    by_hw = collections.defaultdict(set)
    for v in all_ids:
        by_hw[HW(v)].add(v)

    quest_ids = by_hw[1]
    qs = QS.read(EXD, "Quest", QUEST_SCHEMA, want={"Name", "IssuerStart", "TargetEnd", "ClassJobLevel[0]", "Festival"})
    quest_issuer = {k: r["IssuerStart"] for k, r in qs.items()}
    quest_target = {k: r["TargetEnd"] for k, r in qs.items()}
    # quest ids a base id issues / receives, whether or not ENpcData links them (cross-check of the link semantics)
    sheets = {}
    def rd(name, ids):
        sheets[name] = S.read(name, ids).rows if ids else {}
        return sheets[name]
    topic = rd("TopicSelect", by_hw[0x32]); pre = rd("PreHandler", by_hw[0x36])
    for r in topic.values():          # shops reached through a TopicSelect or a PreHandler target
        for i in range(10):
            if r[f"Shop{i}"]:
                by_hw[HW(r[f"Shop{i}"])].add(r[f"Shop{i}"])
    for r in pre.values():
        if r["Target"]:
            by_hw[HW(r["Target"])].add(r["Target"])
    gil = rd("GilShop", by_hw[4]); spec = rd("SpecialShop", by_hw[0x1B])
    incl = rd("InclusionShop", by_hw[0x3A]); disp = rd("DisposalShop", by_hw[0x35]); fcc = rd("FccShop", by_hw[0x2A])
    gcs = rd("GCShop", by_hw[0x16]); coll = rd("CollectablesShop", by_hw[0x3B]); lot = rd("LotteryExchangeShop", by_hw[0x34])
    sw = rd("SwitchTalk", by_hw[0x1F]); story = rd("Story", by_hw[0x1A])
    ctalk = rd("CustomTalk", by_hw[0xB]); dtalk = rd("DefaultTalk", by_hw[9]); warp = rd("Warp", by_hw[2])
    taxi = rd("ChocoboTaxiStand", by_hw[0x12]); gla = rd("GuildleveAssignment", by_hw[6]); clv = rd("CraftLeve", by_hw[0xE])
    ttt = rd("TripleTriad", by_hw[0x23]); cnpc = rd("ContentNpc", by_hw[0x19] | by_hw[0x30]); dps = rd("DpsChallengeOfficer", by_hw[0x2F])
    gog = rd("GuildOrderGuide", by_hw[0x17]); goo = rd("GuildOrderOfficer", by_hw[0x18]); epm = rd("EventPathMove", by_hw[0x3D])
    wlogic = S.read("WarpLogic").rows; wcond = S.read("WarpCondition").rows
    gc_names = S.read("GrandCompany").rows
    gilitems = sub_rows("GilShopItem", set(gil))
    swvar = sub_rows("SwitchTalkVariation", set(sw))
    item_ids = {s["Column0"] for subs in gilitems.values() for s in subs}
    items = S.read("Item", item_ids).rows
    # shop item column identification: GilShopItem.Item is the u32 whose values are Item row ids
    behavior_ids = {b["Behavior"] for b in enpcbase.values() if b["Behavior"]}
    behavior = sub_rows("Behavior", behavior_ids)
    balloon_ids = {b["Balloon"] for b in enpcbase.values() if b["Balloon"]} | {b["DefaultBalloon"] for b in enpcbase.values() if b["DefaultBalloon"]}
    balloons = S.read("Balloon", balloon_ids).rows
    stain = S.read("Stain").rows
    race_sheet = S.read("Race").rows; tribe_sheet = S.read("Tribe").rows
    print("sheets read", round(time.time() - t0, 1), "s", flush=True)

    # transport subtypes by warp row
    warp_subtype = {}
    for bg in ("w1t1", "w1t2", "w1f1", "w1f2", "f1t1", "f1t2", "s1t1", "s1t2", "f1f1", "s1f1", "f1r1", *EXTRA_BGS):
        p = ROOT / f"data/territories/transports/{bg}.json"
        if p.exists():
            d = json.loads(p.read_text("utf-8"))
            for dep in d.get("departures", []) + d.get("arrivals", []):
                wr = dep.get("warp", {}).get("warpRow") if "warp" in dep else dep.get("warpRow")
                if wr:
                    warp_subtype[wr] = dep.get("subtype")

    # story joins
    chain = json.loads((ROOT / "data/story/msq/chain.json").read_text("utf-8"))
    msq = {q["id"]: q for q in chain["quests"]}
    jq = json.loads((ROOT / "data/jobs/job-quests.json").read_text("utf-8"))
    jobq = {q["questId"]: q for q in jq["jobQuests"]}
    for q in jq["jobQuestIndex"]:
        jobq.setdefault(q["questId"], q)

    # ---------------------------------------------------------------------------- handler resolution
    def tname(t):
        r = tt.get(t)
        return None if r is None else {"id": t, "name": r["Column0"], "placeNameId": r["Column9"], "placeName": place.get(r["Column9"], {}).get("Name")}

    def quest_ref(qid, base):
        r = qs.get(qid)
        role = "involved"
        if r is not None:
            if r["IssuerStart"] == base:
                role = "issuer"
            if r["TargetEnd"] == base:
                role = "issuer+target" if role == "issuer" else "target"
        d = {"id": qid, "name": r["Name"] if r else None, "role": role}
        if r:
            d["level"] = r["ClassJobLevel[0]"]
            if r["Festival"]:
                d["festival"] = r["Festival"]
        if qid in msq:
            d["msq"] = {"branch": msq[qid]["branch"], "order": msq[qid]["order"], "genre": msq[qid]["genre"]}
        if qid in jobq:
            j = jobq[qid]
            d["jobQuest"] = {"kind": j.get("kind"), "base": j.get("baseJobId"), "target": j.get("targetJobId") or j.get("jobId")}
        return d

    def qlabel(qid):
        r = qs.get(qid)
        return None if r is None or not r["Name"] else r["Name"]

    def resolve(v, base, depth=0):
        hw = HW(v)
        if hw == 1:
            return {"sheet": "Quest", **quest_ref(v, base)}
        if hw == 4 and v in gil:
            r = gil[v]
            shop_items = [{"item": s["Column0"], "name": items.get(s["Column0"], {}).get("Name"),
                           "levelEquip": items.get(s["Column0"], {}).get("LevelEquip")} for s in gilitems.get(v, [])]
            return {"sheet": "GilShop", "row": v, "label": r["Name"] or None, "questGate": r["Quest"] or None,
                    "festivalId": r["FestivalId"] or None, "itemCount": len(shop_items), "items": shop_items}
        if hw == 0x1B and v in spec:
            return {"sheet": "SpecialShop", "row": v, "label": spec[v]["Column0"] or None}
        if hw == 0x32 and v in topic:
            r = topic[v]
            return {"sheet": "TopicSelect", "row": v, "label": r["Name"] or None,
                    "shops": [resolve(r[f"Shop{i}"], base, depth + 1) for i in range(10) if r[f"Shop{i}"] and depth < 2]}
        if hw == 0x3A and v in incl:
            return {"sheet": "InclusionShop", "row": v, "label": incl[v]["ShopName"] or None}
        if hw == 0x35 and v in disp:
            return {"sheet": "DisposalShop", "row": v, "label": disp[v]["Column0"] or None}
        if hw == 0x2A and v in fcc:
            return {"sheet": "FccShop", "row": v, "label": fcc[v]["Name"] or None}
        if hw == 0x16 and v in gcs:
            return {"sheet": "GCShop", "row": v, "grandCompany": gcs[v]["GrandCompany"],
                    "label": gc_names.get(gcs[v]["GrandCompany"], {}).get("Singular")}
        if hw == 0x3B and v in coll:
            return {"sheet": "CollectablesShop", "row": v, "label": coll[v]["Name"] or None}
        if hw == 0x34 and v in lot:
            return {"sheet": "LotteryExchangeShop", "row": v, "label": lot[v]["Name"] or None}
        if hw == 0x36 and v in pre:
            r = pre[v]
            d = {"sheet": "PreHandler", "row": v, "label": r["Unknown0"] or None, "unlockQuest": r["UnlockQuest"] or None,
                 "unlockQuestName": qlabel(r["UnlockQuest"]) if r["UnlockQuest"] else None}
            if r["Target"] and depth < 2:
                d["target"] = resolve(r["Target"], base, depth + 1)
            return d
        if hw == 0x1F and v in sw:
            return {"sheet": "SwitchTalk", "row": v,
                    "variations": [{"quest0": s["Column0"] or None, "quest0Name": qlabel(s["Column0"]) if s["Column0"] else None,
                                    "quest1": s["Column1"] or None, "defaultTalk": s["Column2"] or None} for s in swvar.get(v, [])]}
        if hw == 0x1A and v in story:
            return {"sheet": "Story", "row": v, "label": story[v]["Column0"] or None}
        if hw == 0xB and v in ctalk:
            r = ctalk[v]
            ins = [(r[f"Script{k}_ScriptInstruction"], r[f"Script{k}_ScriptArg"]) for k in range(30) if r[f"Script{k}_ScriptInstruction"]]
            keep = [[a, b] for a, b in ins if not a.startswith("LOC_CANCEL_ACT")][:10]
            return {"sheet": "CustomTalk", "row": v, "label": r["Name"] or None, "scriptCount": len(ins), "scripts": keep}
        if hw == 9 and v in dtalk:
            r = dtalk[v]
            first = next((r[k] for k in r if k.startswith("Text") and not k.endswith("RawHex") and isinstance(r[k], str) and r[k]), "")
            poses = [r[f"DefaultTalkParams{i}_ActionTimelinePose"] for i in range(3) if r[f"DefaultTalkParams{i}_ActionTimelinePose"]]
            return {"sheet": "DefaultTalk", "row": v, "label": first[:30] or None, "talkPoseActionTimelines": poses or None}
        if hw == 2 and v in warp:
            r = warp[v]
            lg = wlogic.get(r["WarpLogic"], {})
            wc = wcond.get(r["WarpCondition"], {})
            return {"sheet": "Warp", "row": v, "label": r["Name"] or None, "question": r["Question"] or None,
                    "subtype": warp_subtype.get(v), "destTerritory": tname(r["TerritoryType"]) if r["TerritoryType"] else None,
                    "destPopRange": r["PopRange"] or None, "warpLogic": lg.get("WarpName") or None,
                    "condition": {"row": r["WarpCondition"], "gil": wc.get("Gil"),
                                  "requiredQuests": [q for q in (wc.get(f"RequiredQuest{i}") for i in range(1, 5)) if q] ,
                                  "classLevel": wc.get("ClassLevel")} if r["WarpCondition"] else None}
        if hw == 0x12 and v in taxi:
            return {"sheet": "ChocoboTaxiStand", "row": v, "label": taxi[v]["PlaceName"] or None}
        if hw == 6 and v in gla:
            return {"sheet": "GuildleveAssignment", "row": v, "label": gla[v]["Type"] or None}
        if hw == 0xE and v in clv:
            return {"sheet": "CraftLeve", "row": v, "leve": clv[v]["Leve"]}
        if hw == 0x23 and v in ttt:
            return {"sheet": "TripleTriad", "row": v}
        if hw in (0x19, 0x30) and v in cnpc:
            return {"sheet": "ContentNpc", "row": v}
        if hw == 0x2F and v in dps:
            return {"sheet": "DpsChallengeOfficer", "row": v}
        if hw == 0x17 and v in gog:
            return {"sheet": "GuildOrderGuide", "row": v}
        if hw == 0x18 and v in goo:
            return {"sheet": "GuildOrderOfficer", "row": v}
        if hw == 0x3D and v in epm:
            return {"sheet": "EventPathMove", "row": v}
        if hw == 0x37:
            return {"sheet": "Description?", "row": v, "note": "id space 0x37xxxx matches the exported page Description_3604480; sheet not read here (raw)"}
        return {"sheet": f"unresolved(0x{hw:x})", "row": v}

    KW = [("guild", ("Guild",)), ("adventurers-guild", ("AdvGuild",)), ("retainer", ("Retainer",)), ("grand-company", ("GrandCompany", "GCSupply", "Sanction", "ComDefMobOfficer")),
          ("free-company", ("FreeCompany",)), ("repair", ("Repair",)), ("materia", ("Materia",)), ("linkshell", ("LinkShell",)),
          ("chocobo", ("Chocobo",)), ("mog-letter", ("MogLetter",)), ("aetheryte-guide", ("AetheGuid", "Aethe")), ("weather", ("WeatherFore",)),
          ("glasses", ("Glasses",)), ("beginner-guide", ("BeginnerGuide",)), ("relic", ("Relic",)), ("collectables-shop", ("CollectablesShop",)),
          ("notorious-monster-hint", ("NotoriousMonster",)), ("frontline", ("FrontLine",)), ("festival", ("Fes",)), ("aoz", ("Aoz",))]

    TAG = {"TripleTriad": "triple-triad", "GuildOrderGuide": "guild-order-guide", "GuildOrderOfficer": "guild-order-officer",
           "DpsChallengeOfficer": "dps-challenge-officer", "ContentNpc": "content-npc", "EventPathMove": "event-path-move",
           "InclusionShop": "inclusion-shop", "DisposalShop": "disposal-shop", "FccShop": "fc-shop", "CollectablesShop": "collectables-shop",
           "LotteryExchangeShop": "lottery-shop", "TopicSelect": "topic-select", "Description?": "description-handler"}

    def functions(res):
        f = set()
        for x in res:
            s = x["sheet"]
            if s == "Quest":
                f.add({"issuer": "quest-issuer", "target": "quest-target", "issuer+target": "quest-issuer"}.get(x["role"], "quest-involved"))
                if x["role"] in ("target", "issuer+target"):
                    f.add("quest-target")
                if "msq" in x:
                    f.add("msq")
                if "jobQuest" in x:
                    f.add("job-quest")
            elif s in ("GilShop", "SpecialShop", "TopicSelect", "InclusionShop", "DisposalShop", "FccShop", "GCShop", "CollectablesShop", "LotteryExchangeShop"):
                f.add("shop")
                f.add({"GilShop": "gil-shop", "SpecialShop": "special-shop", "GCShop": "gc-shop"}.get(s, TAG.get(s, s.lower())))
                if s == "TopicSelect":
                    for sh in x["shops"]:
                        f.add({"GilShop": "gil-shop", "SpecialShop": "special-shop"}.get(sh["sheet"], TAG.get(sh["sheet"], sh["sheet"].lower())))
            elif s == "Warp":
                f.add("warp")
                if x.get("subtype"):
                    f.add("warp:" + x["subtype"])
            elif s == "ChocoboTaxiStand":
                f.add("chocobo-porter")
            elif s == "CustomTalk":
                f.add("custom-talk")
                for tag, keys in KW:
                    if any(k in (x["label"] or "") for k in keys):
                        f.add(tag)
            elif s == "DefaultTalk":
                f.add("default-talk")
            elif s == "SwitchTalk":
                f.add("switch-talk")
            elif s == "PreHandler":
                f.add("pre-handler")
                if "target" in x:
                    f |= {g for g in functions([x["target"]]) if not g.startswith("default")}
            elif s == "GuildleveAssignment":
                f.add("guildleve")
            elif s == "CraftLeve":
                f.add("craft-leve")
            elif s == "Story":
                f.add("story")
            else:
                f.add(TAG.get(s, s.lower()))
        return sorted(f)

    # ---------------------------------------------------------------------------- appearance
    def slot_value(b, eq, field):
        return eq.get("Model" + field, 0)

    def appearance(bid, b):
        mc_row = modelchara.get(b["ModelChara"]) if b["ModelChara"] else None
        via_equip = b["NpcEquip"] != 0 and b["ModelBody"] == 0 and b["ModelLegs"] == 0
        eq = npcequip.get(b["NpcEquip"], {}) if via_equip else b
        eq_src = f"NpcEquip/{b['NpcEquip']}" if via_equip else f"ENpcBase/{bid}"
        out = {"modelKind": None, "equipmentSource": eq_src, "viaNpcEquip": via_equip, "paths": {}, "missing": []}
        paths = out["paths"]
        cust_keys = ("Race", "Gender", "BodyType", "Height", "Tribe", "Face", "HairStyle", "HairHighlight", "SkinColor", "EyeHeterochromia",
                     "HairColor", "HairHighlightColor", "FacialFeature", "FacialFeatureColor", "Eyebrows", "EyeColor", "EyeShape", "Nose", "Jaw", "Mouth",
                     "LipColor", "BustOrTone1", "ExtraFeature1", "ExtraFeature2OrBust", "FacePaint", "FacePaintColor")
        out["customize"] = {k: b[k] for k in cust_keys}
        rr, tr = race_sheet.get(b["Race"]), tribe_sheet.get(b["Tribe"])
        out["customize"]["raceName"] = (rr["Feminine" if b["Gender"] else "Masculine"] or None) if rr else None   # TC Race sheet
        out["customize"]["tribeName"] = (tr["Feminine" if b["Gender"] else "Masculine"] or None) if tr else None  # TC Tribe sheet
        out["scale"] = b["Scale"]
        out["modelCharaId"] = b["ModelChara"] or None
        if mc_row:
            out["modelChara"] = {k: mc_row[k] for k in ("Type", "Model", "Base", "Variant", "AnimationVariant", "SEPack", "Radius")}
        # equipment rows (data only)
        equip = {}
        for fld in [x[0] for x in EQUIP_SLOTS] + [x[0] for x in ACC_SLOTS] + ["MainHand", "OffHand"]:
            v = eq.get("Model" + fld, 0)
            if v:
                equip[fld] = {"raw": v, "dye": eq.get("Dye" + fld) or None, "dye2": eq.get("Dye2" + fld) or None}
        out["equipment"] = equip
        out["glasses"] = [g for g in (eq.get("Glasses0"), eq.get("Glasses1")) if g] or None
        if mc_row and mc_row["Type"] in (2, 3):
            kind = "demihuman" if mc_row["Type"] == 2 else "monster"
            out["modelKind"] = kind
            mdl, base_ = mc_row["Model"], mc_row["Base"]
            if kind == "monster":
                p = f"chara/monster/m{mdl:04}/obj/body/b{base_:04}/model/m{mdl:04}b{base_:04}.mdl"
                paths["body"] = {"path": p, **exists(p)}
            else:
                for fld, slot in EQUIP_SLOTS:
                    v = eq.get("Model" + fld, 0)
                    # demihuman equipment is per ModelChara (Base = equipment id) and uses ENpcBase slot variants only for the set
                    p = f"chara/demihuman/d{mdl:04}/obj/equipment/e{base_:04}/model/d{mdl:04}e{base_:04}_{slot}.mdl"
                    e = exists(p)
                    if e["index2"] or e["sqlite"]:
                        paths[fld] = {"path": p, **e}
                if not paths:
                    out["missing"].append("demihuman-equipment-models")
        elif b["Race"] and (not mc_row or mc_row["Type"] == 1):
            out["modelKind"] = "human"
            code = race_code(b["Race"], b["Gender"], b["Tribe"])
            if b["BodyType"] == 4:
                code = code // 100 * 100 + 4
                hair = b["HairStyle"]
                if not exists(f"chara/human/c{code:04}/obj/hair/h{hair:04}/model/c{code:04}h{hair:04}_hir.mdl")["index2"]:
                    code = 9104 + 100 * b["Gender"]
            cc = f"c{code:04}"
            out["raceCode"] = cc
            if code % 100 == 4:   # child codes: the child file first (only c0104 carries child sets), then the adult files (INFERRED chain; the pipeline reads the parent chain from the pbd deformers)
                races = list(dict.fromkeys([code, 104, 204] + ([201] if b["Gender"] else []) + [101]))
            else:
                races = list(dict.fromkeys([code] + ([1101] if code == 1201 else []) + ([201] if b["Gender"] else []) + [101]))
            body_races = races
            for slot in ("top", "glv", "dwn", "sho"):
                cands = ([f"chara/equipment/e0000/model/c{r:04}e0000_{slot}.mdl" for r in body_races] +
                         [f"chara/human/c{r:04}/obj/body/b0001/model/c{r:04}b0001_{slot}.mdl" for r in body_races])
                hit = first_existing(cands)
                paths["body_" + slot] = {"path": hit or cands[0], "exists": hit is not None, **(exists(hit) if hit else {"sqlite": False, "index2": False})}
            fi = b["Face"] + (100 if b["Tribe"] % 2 == 0 and b["Face"] < 100 else 0)
            if b["Race"] == 8:   # Viera face files are f0001-f0004 while the sheet stores 101-104 (INFERRED from the index, existence-verified)
                fi = b["Face"] % 100
            fp = f"chara/human/{cc}/obj/face/f{fi:04}/model/{cc}f{fi:04}_fac.mdl"
            paths["face"] = {"path": fp, **exists(fp)}
            hp = f"chara/human/{cc}/obj/hair/h{b['HairStyle']:04}/model/{cc}h{b['HairStyle']:04}_hir.mdl"
            paths["hair"] = {"path": hp, **exists(hp)}
            if b["Race"] in (4, 6, 7):
                tp = f"chara/human/{cc}/obj/tail/t{b['ExtraFeature1']:04}/model/{cc}t{b['ExtraFeature1']:04}_til.mdl"
                paths["tail"] = {"path": tp, **exists(tp)}
            for fld, slot in EQUIP_SLOTS:
                v = eq.get("Model" + fld, 0)
                if not v:
                    continue
                item, var = v & 0xFFFF, (v >> 16) & 0xFF
                if item == 0xFFFF:
                    paths[fld] = {"hidden": True, "raw": v, "note": "set 0xFFFF = slot explicitly empty (no model)"}
                    continue
                cands = [f"chara/equipment/e{item:04}/model/c{r:04}e{item:04}_{slot}.mdl" for r in races]
                hit = first_existing(cands)
                paths[fld] = {"set": item, "variant": var, "path": hit or cands[0], "exists": hit is not None, **(exists(hit) if hit else {"sqlite": False, "index2": False})}
                if not hit:
                    out["missing"].append(fld)
            for fld, slot in ACC_SLOTS:
                v = eq.get("Model" + fld, 0)
                if not v:
                    continue
                item, var = v & 0xFFFF, (v >> 16) & 0xFF
                if item == 0xFFFF:
                    paths[fld] = {"hidden": True, "raw": v, "note": "set 0xFFFF = slot explicitly empty (no model)"}
                    continue
                cands = [f"chara/accessory/a{item:04}/model/c{r:04}a{item:04}_{slot}.mdl" for r in races]
                hit = first_existing(cands)
                paths[fld] = {"set": item, "variant": var, "path": hit or cands[0], "exists": hit is not None, **(exists(hit) if hit else {"sqlite": False, "index2": False})}
                if not hit:
                    out["missing"].append(fld)
            for fld in ("MainHand", "OffHand"):
                v = eq.get("Model" + fld, 0)
                if not v:
                    continue
                w, bd, var = v & 0xFFFF, (v >> 16) & 0xFFFF, (v >> 32) & 0xFFFF
                if w == 0xFFFF:
                    paths[fld] = {"hidden": True, "raw": v, "note": "weapon id 0xFFFF = hand explicitly empty"}
                    continue
                p = f"chara/weapon/w{w:04}/obj/body/b{bd:04}/model/w{w:04}b{bd:04}.mdl"
                paths[fld] = {"weapon": w, "body": bd, "variant": var, "path": p, **exists(p)}
                if not (paths[fld]["index2"] or paths[fld]["sqlite"]):
                    out["missing"].append(fld)
            for k in ("body_top", "body_glv", "body_dwn", "body_sho", "face", "hair", "tail"):
                if k in paths and not (paths[k]["index2"] or paths[k]["sqlite"]):
                    out["missing"].append(k)
        elif mc_row:
            out["modelKind"] = f"modelchara-type-{mc_row['Type']}"
            out["missing"].append(f"modelchara-type-{mc_row['Type']}-not-handled")
        else:
            out["modelKind"] = "none"
            out["missing"].append("no-race-and-no-modelchara")
        # weapons for demihuman/monster rows are not placed by this rule
        out["complete"] = out["modelKind"] in ("human", "demihuman", "monster") and not out["missing"]
        return out

    # ---------------------------------------------------------------------------- classification
    def layer_class(m):
        if m["effectiveFestivalId"]:
            return "festival"
        if m["effectiveTemporary"]:
            return "temporary"
        n = m["layer"]
        u = n.upper()
        if "TEST" in u or "BENCHMARK" in u:
            return "test"
        if u.startswith(("EVT_OP_ONLY", "QST_OP_ONLY")):
            return "opening-only"
        if re.fullmatch(r"QST_ENPC_\d+|QST_OP_AND_PUB_ENPC_\d+|PUB_ENPC_\d+_HANDLER|GUILD_ORDER|POSTMOGRY|QST_SPECIALSHOP_WIL\d*|QST_STMBDR_PUB|"
                        # phase 2 additions (Limsa/Gridania/field naming; same meaning: permanent service and handler NPC layers)
                        r"PUB_ENPC(_\w+)?|CHOCOBO?_\d+|GRAND_COMPANY_LEVE|GUILDORDER|QST_SPECIALSHOP_[A-Z]{3}\d*|QST_WARP_\d+", u):
            return "generic"
        if u.startswith(("QST_", "QB_", "QBCLS", "LVD_E")) or re.match(r"BEHEST|ADD\d+|GO\d+|SUB[A-Z]{3}\d+", u):
            return "quest"
        return "other"

    SERVICE = {"shop", "warp", "chocobo-porter", "guildleve", "craft-leve", "guild", "retainer", "grand-company", "free-company", "repair",
               "materia", "linkshell", "mog-letter", "gc-shop", "triple-triad", "aetheryte-guide", "glasses", "weather", "beginner-guide",
               "guild-order-guide", "guild-order-officer", "content-npc", "dps-challenge-officer", "frontline", "collectables-shop"}

    def role(fn):
        s = set(fn)
        if s & SERVICE:
            return "service"
        if s & {"quest-issuer", "quest-target", "quest-involved", "msq", "job-quest", "story"}:
            return "quest-or-story"
        if s & {"default-talk", "custom-talk", "switch-talk", "pre-handler"}:
            return "talk-only"
        return "no-handler"

    # ---------------------------------------------------------------------------- bases
    # quest join in the other direction: issuer/target base ids of the Quest sheet, chain.json and job-quests.json
    qjoin: dict[int, dict[int, dict]] = collections.defaultdict(dict)
    def add_join(base, qid, source, rl):
        d = qjoin[base].setdefault(qid, {"sources": set(), "roles": set()})
        d["sources"].add(source); d["roles"].add(rl)
    for qid, r in qs.items():
        if r["IssuerStart"] in base_ids:
            add_join(r["IssuerStart"], qid, "Quest.IssuerStart", "issuer")
        if r["TargetEnd"] in base_ids:
            add_join(r["TargetEnd"], qid, "Quest.TargetEnd", "target")
    for qid, q in msq.items():
        for key, rl in (("issuer", "issuer"), ("target", "target")):
            if q[key] and q[key]["id"] in base_ids:
                add_join(q[key]["id"], qid, "msq-chain", rl)
    for qid, q in jobq.items():
        for key, rl in (("issuer", "issuer"), ("receiver", "target")):
            if q.get(key) and q[key].get("id") in base_ids:
                add_join(q[key]["id"], qid, "job-quests", rl)
    join_stats = collections.Counter()
    base_info = {}
    for bid in sorted(base_ids):
        b = enpcbase[bid]
        r = enpcres.get(bid, {})
        res = [resolve(v, bid) for _, v in links[bid]]
        linked_q = {x["id"] for x in res if x["sheet"] == "Quest"}
        extra = []
        for qid, jd in sorted(qjoin.get(bid, {}).items()):
            for src in jd["sources"]:
                join_stats[(src, "hit" if qid in linked_q else "miss")] += 1
            if qid not in linked_q:
                x = {"sheet": "Quest", **quest_ref(qid, bid), "viaJoin": sorted(jd["sources"])}
                x["role"] = "issuer+target" if jd["roles"] == {"issuer", "target"} else sorted(jd["roles"])[0]
                extra.append(x)
        res = res + extra
        base_info[bid] = {
            "name": r.get("Singular") or None, "title": r.get("Title") or None, "residentMap": r.get("Map"),
            "links": [{"slot": s, **x} for (s, _), x in zip(links[bid], res)] + [{"slot": None, **x} for x in res[len(links[bid]):]],
            "functions": functions(res),
            "appearance": appearance(bid, b),
            "behavior": {"enpcBaseBehavior": b["Behavior"] or None,
                         "behaviorRows": behavior.get(b["Behavior"]) if b["Behavior"] else None,
                         "balloon": b["Balloon"] or None, "balloonText": balloons.get(b["Balloon"], {}).get("Dialogue") if b["Balloon"] else None,
                         "defaultBalloon": b["DefaultBalloon"] or None,
                         "defaultBalloonText": balloons.get(b["DefaultBalloon"], {}).get("Dialogue") if b["DefaultBalloon"] else None,
                         "invisibility": b["Invisibility"], "important": b["Important"], "visor": b["Visor"],
                         "notRewriteHeight": b["NotRewriteHeight"], "unknown0": b["Unknown0"], "unknown1": b["Unknown1"]},
        }
    index_join = {f"{s}:{k}": v for (s, k), v in sorted(join_stats.items())}
    print("quest join", index_join, flush=True)
    print("bases resolved", round(time.time() - t0, 1), "s", flush=True)

    # ---------------------------------------------------------------------------- per territory
    index = {"tool": TOOL_VERSION, "territories": {}, "questJoin": {"note": "(base, quest) pairs over the 2,722 bases of the four scenes: 'hit' = the quest id is in the NPC's ENpcData, 'miss' = joined from the issuer/target side only (added to links with viaJoin)", "counts": index_join}}
    all_paths: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for bg, terr in BGS.items():
        ttypes = scene_meta[bg]["territoryTypes"]
        gate = json.loads((CACHE / bg / "collision/gate-report.json").read_text("utf-8"))["variants"][0]
        reach = {p["row"]: p for p in gate["levelPoints"] if p["type"] == 1008}
        chairs = scene_meta[bg]["chairs"]
        npcs = []
        for e in markers[bg]:
            nd = e["nativeData"]
            bid = nd["ParentData"]["ParentData"]["BaseId"]
            pos = e["position"]
            # Level row: same ENpcBase in a territory sharing this scene, nearest position, accept <= 0.5 m
            best = None
            lr = level.get(e["InstanceId"])
            if lr is not None and lr["Type"] == 8 and lr["Object"] == bid:
                best = (math.dist(pos, (lr["X"], lr["Y"], lr["Z"])), e["InstanceId"], lr, lr["Territory"], "instanceId")
            for t in ([] if best else ttypes):
                for k, r in lev8.get((t, bid), []):
                    d = math.dist(pos, (r["X"], r["Y"], r["Z"]))
                    if best is None or d < best[0]:
                        best = (d, k, r, t, "position")
            lev = None
            if best and (best[0] <= 0.5 or best[4] == "instanceId"):
                lev = {"row": best[1], "territory": best[3], "match": best[4], "distance": round(best[0], 4), "yaw": best[2]["Yaw"], "eventId": best[2]["EventId"], "radius": best[2]["Radius"]}
            lay = layer_tables[bg].get((e["layerFile"], e["layerId"]), {})
            root = layer_tables[bg].get((e["layerFile"], e["rootLayerId"]), {})
            cls = layer_class(e)
            rc = reach.get(e["id"])
            near_chair = None
            for c in chairs:
                d = math.dist(pos, c["position"])
                if d <= 0.8 and (near_chair is None or d < near_chair["distance"]):
                    near_chair = {"id": c["InstanceId"], "distance": round(d, 3), "layer": c["layer"], "data": c["nativeData"]}
            bi = base_info[bid]
            npcs.append({
                "instanceId": e["InstanceId"], "id": e["id"], "layerFile": e["layerFile"], "layer": e["layer"], "layerId": e["layerId"],
                "rootLayerId": e["rootLayerId"], "layerSets": e["layerSets"], "layerClass": cls,
                "festivalId": e["festivalId"], "effectiveFestivalId": e["effectiveFestivalId"], "temporary": e["effectiveTemporary"],
                "position": [round(x, 4) for x in pos], "yaw": round(math.atan2(-e["matrix"][2], e["matrix"][0]), 5), "rotation": e["transform"]["rotation"],
                "scale": e["transform"]["scale"], "baseId": bid, "name": bi["name"], "title": bi["title"],
                "levelRow": lev, "functions": bi["functions"], "role": role(bi["functions"]),
                "popConditions": {
                    "layerSetReferenceType": lay.get("layerSetReferenceType"), "layerSets": lay.get("layerSets"), "versionMask": lay.get("versionMask"),
                    "festivalId": lay.get("festivalId"), "festivalPhaseId": lay.get("festivalPhaseId"), "layerTemporary": lay.get("temporary"),
                    "rootLayerName": root.get("Name") if root else None, "rootFestivalId": root.get("festivalId") if root else None,
                    "rootFestivalPhaseId": root.get("festivalPhaseId") if root else None,
                    "popWeather": nd["ParentData"]["PopWeather"], "popTimeStart": nd["ParentData"]["PopTimeStart"], "popTimeEnd": nd["ParentData"]["PopTimeEnd"],
                    "obSetReferenced": lay.get("obSetReferenced"), "obSetEnable": lay.get("obSetEnable"),
                    "note": "raw rows; layer-set ids are enabled by server/quest state and are not interpreted here"},
                "behaviorHints": {"moveAi": nd["ParentData"]["MoveAi"], "wanderingRange": nd["ParentData"]["WanderingRange"], "route": nd["ParentData"]["Route"],
                                  "eventGroup": nd["ParentData"]["EventGroup"], "markerBehavior": nd["Behavior"], "chairMarkerWithin0_8m": near_chair},
                "reachable": ({"evaluated": True, "reachable": rc["reachable"], "standableFloorWithin0_1": rc["standableFloorWithin0_1"],
                               "floorSource": rc["floorSource"]} if rc else {"evaluated": False, "reason": "festival/temporary layers are excluded from the collision pack and gate"}),
            })
        npcs.sort(key=lambda n: (n["layerClass"], n["layer"], n["instanceId"]))
        used = sorted({n["baseId"] for n in npcs})
        doc = {"tool": TOOL_VERSION, "bg": bg, "territoryId": terr, "territoryTypes": ttypes, "count": len(npcs), "uniqueBaseIds": len(used),
               "bases": {str(b): base_info[b] for b in used}, "npcs": npcs}
        (OUT / f"{bg}.json").write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        cnt_class = collections.Counter(n["layerClass"] for n in npcs)
        cnt_fn = collections.Counter(f for n in npcs for f in n["functions"])
        app = [base_info[b]["appearance"] for b in used]
        # base-level "all rows needed" at placement level
        nonfest = [n for n in npcs if n["layerClass"] not in ("festival",)]
        index["territories"][bg] = {
            "territoryId": terr, "file": f"{bg}.json", "markers": len(npcs), "byLayerFile": dict(collections.Counter(n["layerFile"] for n in npcs)),
            "byLayerClass": dict(cnt_class), "uniqueBaseIds": len(used),
            "withName": sum(1 for n in npcs if n["name"]), "withoutName": sum(1 for n in npcs if not n["name"]),
            "withLevelRow": sum(1 for n in npcs if n["levelRow"]),
            "reachableEvaluated": sum(1 for n in npcs if n["reachable"]["evaluated"]),
            "reachableTrue": sum(1 for n in npcs if n["reachable"]["evaluated"] and n["reachable"]["reachable"]),
            "byFunction": dict(cnt_fn.most_common()),
            "enpcBaseInvisibilityRaw": dict(collections.Counter(base_info[b]["behavior"]["invisibility"] for b in used)),
            "chairMarkerWithin0_8m": sum(1 for n in npcs if n["behaviorHints"]["chairMarkerWithin0_8m"]),
            "withBehaviorRow": sum(1 for b in used if base_info[b]["behavior"]["enpcBaseBehavior"]),
            "withBalloon": sum(1 for b in used if base_info[b]["behavior"]["balloon"] or base_info[b]["behavior"]["defaultBalloon"]),
            "levelRowMatch": dict(collections.Counter((n["levelRow"] or {"match": "none"})["match"] for n in npcs)),
            "byRole": dict(collections.Counter(n["role"] for n in npcs)),
            "byClassAndRole": {c: dict(collections.Counter(n["role"] for n in npcs if n["layerClass"] == c)) for c in cnt_class},
            "appearanceComplete": sum(1 for a in app if a["complete"]), "appearanceBases": len(app),
            "appearanceByKind": dict(collections.Counter(a["modelKind"] for a in app)),
            "placementsWithCompleteAppearance": sum(1 for n in npcs if base_info[n["baseId"]]["appearance"]["complete"]),
            "nonFestivalPlacements": len(nonfest),
        }
        print(bg, index["territories"][bg]["byLayerClass"], flush=True)

    db.close()          # access rule: never hold the nj4h96 index open longer than needed
    if SUBSET:
        def per_bg(bg, classes=None):
            d = json.loads((OUT / f"{bg}.json").read_text("utf-8"))
            res = collections.defaultdict(set)
            keep = {str(n["baseId"]) for n in d["npcs"] if classes is None or n["layerClass"] in classes}
            for bid, bi in d["bases"].items():
                if bid in keep:
                    for k, v in bi["appearance"]["paths"].items():
                        if not (v.get("hidden") or not (v.get("exists") if "exists" in v else (v.get("index2") or v.get("sqlite")))):
                            res[bi["appearance"]["modelKind"]].add(v["path"])
            return {k: len(v) for k, v in res.items()}
        ip = OUT / "index.json"
        old = json.loads(ip.read_text("utf-8")) if ip.exists() else {"territories": {}}
        for bg in BGS:
            index["territories"][bg]["distinctModelPathsByKind"] = per_bg(bg)
            old["territories"][bg] = index["territories"][bg]
        ip.write_text(json.dumps(old, ensure_ascii=False, indent=1), encoding="utf-8")
        print("subset done", list(BGS), round(time.time() - t0, 1), "s", flush=True)
        return

    # distinct models by territory and union
    def collect(bgs, classes=None):
        res = collections.defaultdict(set)
        for bg in bgs:
            d = json.loads((OUT / f"{bg}.json").read_text("utf-8"))
            keep = {str(n["baseId"]) for n in d["npcs"] if classes is None or n["layerClass"] in classes}
            for bid, bi in d["bases"].items():
                if bid not in keep:
                    continue
                for k, v in bi["appearance"]["paths"].items():
                    if v.get("hidden") or not (v.get("exists") if "exists" in v else (v.get("index2") or v.get("sqlite"))):
                        continue
                    cat = {"body_top": "body", "body_glv": "body", "body_dwn": "body", "body_sho": "body", "body": "body", "face": "face", "hair": "hair", "tail": "tail", "MainHand": "weapon", "OffHand": "weapon"}.get(k)
                    if cat is None:
                        cat = "accessory" if k in dict(ACC_SLOTS) else "equipment"
                    if bi["appearance"]["modelKind"] == "monster":
                        cat = "monster"
                    if bi["appearance"]["modelKind"] == "demihuman":
                        cat = "demihuman"
                    res[cat].add(v["path"])
        return res
    for bg in BGS:
        index["territories"][bg]["distinctModelPaths"] = {k: len(v) for k, v in collect([bg]).items()}
    BASE_CLASSES = ("generic", "quest")
    for bg in BGS:
        d = json.loads((OUT / f"{bg}.json").read_text("utf-8"))
        index["territories"][bg]["baseLayerPlacements"] = sum(1 for n in d["npcs"] if n["layerClass"] in BASE_CLASSES)
        index["territories"][bg]["baseLayerDistinctBases"] = len({n["baseId"] for n in d["npcs"] if n["layerClass"] in BASE_CLASSES})
        index["territories"][bg]["distinctModelPathsBaseLayers"] = {k: len(v) for k, v in collect([bg], BASE_CLASSES).items()}
        index["territories"][bg]["distinctModelPathsBaseLayers"]["total"] = sum(len(v) for v in collect([bg], BASE_CLASSES).values())
    ub = collect(list(BGS), BASE_CLASSES)
    index["distinctModelPathsUnionBaseLayers"] = {k: len(v) for k, v in sorted(ub.items())}
    index["distinctModelPathsUnionBaseLayers"]["total"] = sum(len(v) for v in ub.values())
    index["distinctModelPathsUnionBaseLayers"]["note"] = "placements of layer class generic or quest only (no festival, test or opening-only)"
    (OUT / "model-paths-base-layers.json").write_text(json.dumps({k: sorted(v) for k, v in sorted(ub.items())}, ensure_ascii=False, indent=0), encoding="utf-8")
    union = collect(list(BGS))
    index["distinctModelPathsUnion"] = {k: len(v) for k, v in sorted(union.items())}
    index["distinctModelPathsUnion"]["total"] = sum(len(v) for v in union.values())
    index["pathExistence"] = {"checked": len(path_cache), "sqliteHit": sum(1 for v in path_cache.values() if v["sqlite"]),
                              "index2Hit": sum(1 for v in path_cache.values() if v["index2"]),
                              "index2HitSqliteMiss": sum(1 for v in path_cache.values() if v["index2"] and not v["sqlite"])}
    (OUT / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "model-paths.json").write_text(json.dumps({k: sorted(v) for k, v in sorted(union.items())}, ensure_ascii=False, indent=0), encoding="utf-8")
    print("done", round(time.time() - t0, 1), "s", json.dumps(index["distinctModelPathsUnion"]), index["pathExistence"], flush=True)


if __name__ == "__main__":
    main()
