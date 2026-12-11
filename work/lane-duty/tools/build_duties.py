"""Offline duty-data builder (lane-duty). Engineering only; nothing here was run in the client.

Reads (all read-only): installed TC EXD sheets (via tools/story/_msq_schema.py), data/original-client/catalogue + spawns/encounters,
state/conversion-cache/territories/<bg>/scene/markers.json (client LGB markers), nj4h96 scenes JSON (only for f1fa, one file, read-only),
work/lane-duty/build/aku_duty_rows.json and bossmod_rows.json (extracts of the untrusted world evidence pack, made by extract_aku.py and the
inline extractor documented in PATCH.md).
Writes only under work/lane-duty/changed/data/original-client/duties/.

Run: C:/Users/a7530081/AppData/Local/Programs/Python/Python312/python.exe -B work/lane-duty/tools/build_duties.py
"""
from __future__ import annotations
import argparse, json, math, sqlite3, struct, sys, collections
from pathlib import Path

sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding='utf-8')
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source', type=Path, default=Path(__file__).resolve().parents[3])
parser.add_argument('--output', type=Path, default=Path(__file__).resolve().parents[1] / 'changed/data/original-client/duties')
parser.add_argument('--asset-pack', type=Path, default=Path('D:/Download/nj4h96'))
parser.add_argument('--observations', type=Path, help='optional expanded local AkuTrack observation subset')
parser.add_argument('--arr-coverage', action='store_true', help='build all 23 route duties as offline draft data')
args = parser.parse_args()
ROOT = args.source.resolve()
sys.path.insert(0, str(ROOT / "tools" / "story"))
import _msq_schema as S  # noqa: E402

EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
SD = ROOT / "state/test-work/story-schemas"
OUT = args.output.resolve()
BUILD = ROOT / "work/lane-duty/build"
OUT.mkdir(parents=True, exist_ok=True)

DUTIES = [4, 2, 3, 56, 66]          # CFC ids: Sastasha, Tam-Tara, Copperbell, Ifrit (first 4-player trial), Thornmarch Hard (first 8-player MSQ trial)
BG = {1036: "s1d1", 1037: "f1d1", 1038: "w1d1", 1045: "w1fa", 1067: "f1fa"}
GEN = "lane-duty/2026-12-07.1"


def tier(source, level, note=None):
    d = {"source": source, "tier": level}
    if note:
        d["note"] = note
    return d


T_SHEET = "client_sheet"            # installed TC sheet value, verbatim
T_LAYOUT = "client_layout"          # client LGB marker (local level data)
T_LEGACY = "legacy_layout_candidate"  # Sapphire 3.3 export (old build)
T_OBS = "observation_cluster"       # AkuTrack public API observations (Global-collected, untrusted, not TW verified)
T_COMM = "community_observation_not_official"   # BossMod source (Global), never an official server script
T_INF = "INFERRED"
T_IMPL = "implementation_choice"


# ------------------------------------------------------------------ sheet helpers
def read_sub(name, rows=None, want_cols=None):
    """Sheet reader that also handles subrow sheets: returns {row: [ {col: value}, ... ]} for subrow sheets, {row: {..}} otherwise."""
    fixed, cols, pages, langs = S.named_columns(EXD, name, None)
    out = {}
    for pi, page in enumerate(pages):
        p = EXD / f"{name}_{page}_tc.exd"
        if not p.exists():
            p = EXD / f"{name}_{page}.exd"
        if not p.exists():
            continue
        data = p.read_bytes()
        isz = struct.unpack_from(">I", data, 8)[0]
        for rid, off in struct.iter_unpack(">II", data[32:32 + isz]):
            if rows is not None and rid not in rows:
                continue
            size, sub = struct.unpack_from(">IH", data, off)
            body = data[off + 6: off + 6 + size]
            subs = []
            if sub == 1 and size >= fixed and len(body) == size:
                bases = [(0, None)]
            else:
                stride = fixed + 2
                n = size // stride if stride else 0
                bases = [(i * stride + 2, struct.unpack_from(">H", body, i * stride)[0]) for i in range(n)]
            for base, sid in bases:
                v = {}
                for n_, kind, o, _ in cols:
                    if want_cols and n_ not in want_cols:
                        continue
                    if kind == 0:
                        st = fixed + (len(bases) * 0) + struct.unpack_from(">I", body, base + o)[0]
                        if sid is not None:
                            continue   # string columns in subrow sheets are not used here
                        v[n_] = S.decode_sestring(body[st:].split(b"\0", 1)[0])
                    elif 25 <= kind <= 32:
                        v[n_] = bool(body[base + o] & (1 << (kind - 25)))
                    else:
                        v[n_] = struct.unpack_from(S.FORMATS[kind], body, base + o)[0]
                if sid is not None:
                    v["_subrow"] = sid
                subs.append(v)
            out[rid] = subs if sid is not None or len(bases) > 1 else subs[0]
    return out


def rnd(v, n=3):
    return round(float(v), n)


# ------------------------------------------------------------------ load sources
cat = json.load(open(ROOT / "data/original-client/catalogue/duties.json", encoding="utf8"))["duties"]
CFC = {d["id"]: d for d in cat}
msq = {q["id"]: q for q in json.load(open(ROOT / "data/original-client/catalogue/msq.json", encoding="utf8"))["quests"]}
ic = S.read(EXD, "InstanceContent", SD / "InstanceContent.yml")
ictext = S.read(EXD, "InstanceContentTextData")
icreward = S.read(EXD, "InstanceContentRewardItem")
bnn = S.read(EXD, "BNpcName", SD / "BNpcName.yml", want={"Singular"}) if (SD / "BNpcName.yml").exists() else {}
eobjn = S.read(EXD, "EObjName")
place = S.read(EXD, "PlaceName", SD / "PlaceName.yml", want={"Name"})
action = S.read(EXD, "Action", SD / "Action.yml", want={"Name", "Cast100ms", "Recast100ms", "EffectRange", "CastType", "Omen", "ActionCategory"})
aku = json.load(open(args.observations or BUILD / "aku_duty_rows.json", encoding="utf8"))
bm = json.load(open(BUILD / "bossmod_rows.json", encoding="utf8"))
bm_mods = json.load(open(BUILD / "bossmod_modules.json", encoding="utf8"))
try:
    todo = read_sub("ContentTodo")
    btalk = read_sub("ContentDirectorBattleTalk")
    msg = read_sub("ContentDirectorManagedSG")
except Exception as e:  # recorded as a gap, never fatal
    todo = btalk = msg = {}
    print("subrow sheets failed:", repr(e))


def bnpc_name(i):
    r = bnn.get(i)
    if not r:
        return None
    v = r.get("Singular") if "Singular" in r else r.get("Column0")
    return v or None


# BNpcName without a pinned schema: read column 0 directly if the schema file is missing
if not bnn:
    bnn = S.read(EXD, "BNpcName")
    bnpc_name = lambda i: (bnn.get(i) or {}).get("Column0") or None  # noqa: E731


def load_markers(territory):
    bg = BG[territory]
    p = ROOT / f"state/conversion-cache/territories/{bg}/scene/markers.json"
    if p.exists():
        return json.load(open(p, encoding="utf8"))["markers"], str(p.relative_to(ROOT)).replace("\\", "/")
    if territory in raw_plans:
        plan = raw_plans[territory]
        return load_plan(plan), str(plan)
    return None, None


def load_nj_f1fa():
    """f1fa has no baked marker cache. nj4h96 scenes JSON (read-only, one file) gives the planmap placements."""
    p = Path("D:/Download/nj4h96/scenes/lgb/ffxiv/020000/917e1f1b_1_00001dc7bd00.json")
    return load_plan(p)


def load_plan(p):
    if not p.exists():
        return None
    d = json.load(open(p, encoding="utf8"))
    out = {"eventObjects": [], "treasures": [], "mapRanges": [], "popRanges": [], "eventNpcs": [], "eventRanges": []}
    for g in d["groups"]:
        for l in g["layers"]:
            for i in l.get("instances", []):
                t = i.get("type")
                e = {"InstanceId": i["id"], "layer": l["name"], "position": i["pos"], "rotation": i["rot"], "scale": i["scale"]}
                if t == "EventObject":
                    e["native"] = {"BaseId": i.get("baseId")}
                    out["eventObjects"].append(e)
                elif t == "Treasure":
                    e["native"] = {"BaseId": i.get("baseId")}
                    out["treasures"].append(e)
                elif t == "MapRange":
                    out["mapRanges"].append(e)
    return out


def inside_box(p, m):
    """Local-box test of a point against a marker (position, rotation Y, scale = full size). INFERRED box semantics."""
    pos = m["position"]
    rot = (m.get("transform") or {}).get("rotation") or m.get("rotation") or [0, 0, 0]
    sc = (m.get("transform") or {}).get("scale") or m.get("scale") or [1, 1, 1]
    dx, dy, dz = p[0] - pos[0], p[1] - pos[1], p[2] - pos[2]
    a = -rot[1]
    lx = dx * math.cos(a) + dz * math.sin(a)
    lz = -dx * math.sin(a) + dz * math.cos(a)
    return abs(lx) <= sc[0] / 2 and abs(dy) <= sc[1] / 2 + 2 and abs(lz) <= sc[2] / 2


def centroid(pts):
    n = len(pts)
    return [rnd(sum(p[i] for p in pts) / n) for i in range(3)] if n else None


# ------------------------------------------------------------------ AkuTrack observation index
aku_by_zone = collections.defaultdict(list)
for r in aku:
    aku_by_zone[r["zone_id"]].append(r)


def observed_bnpc(zone):
    """(nameId, base) -> {rows, centroid, bbox, samples}; observation tier, wandering samples, not spawn anchors."""
    g = collections.defaultdict(list)
    for r in aku_by_zone[zone]:
        if r["objecttype"] == "BattleNpc":
            g[(r["nid"], int(r["base_id"]))].append([r["x"], r["y"], r["z"]])
    out = {}
    for (nid, base), pts in g.items():
        xs, ys, zs = zip(*pts)
        out[(nid, base)] = {"rows": len(pts), "centroid": centroid(pts),
                            "bbox": [[rnd(min(xs)), rnd(min(ys)), rnd(min(zs))], [rnd(max(xs)), rnd(max(ys)), rnd(max(zs))]],
                            "samples": [[rnd(c, 2) for c in p] for p in pts[:: max(1, len(pts) // 6)][:6]]}
    return out


# ------------------------------------------------------------------ BossMod rows per module
def bm_for(module_classes):
    ns = {m["namespace"] for m in bm_mods if m["module_class"] in module_classes}
    rows = {k: [r for r in v if r["namespace"] in ns] for k, v in bm.items()}
    return ns, rows


def action_row(aid):
    r = action.get(aid)
    if not r:
        return {"actionId": aid, "tcRow": False}
    cast = r["Cast100ms"] / 10
    return {"actionId": aid, "tcRow": True, "tcName": r["Name"] or None, "castSec": cast, "recastSec": r["Recast100ms"] / 10,
            "effectRange": r["EffectRange"], "castType": r["CastType"], "omen": r["Omen"], "actionCategory": r["ActionCategory"],
            "source": tier("tc_sheet:Action (pinned schema story-schemas/Action.yml; EffectRange/CastType/Omen meanings INFERRED)", T_SHEET)}


def boss_table(module_classes, name_ids):
    ns, rows = bm_for(module_classes)
    links = rows["bossmod_all_actor_action_links"]
    enums = rows["bossmod_all_enum_ids"]
    comments = {(e["namespace"], e["symbol"]): e.get("source_comment") for e in enums if e["enum_name"] == "AID"}
    oidc = {(e["namespace"], e["symbol"]): (e["numeric_value"], e.get("source_comment")) for e in enums if e["enum_name"] == "OID"}
    mech = rows["bossmod_all_mechanic_evidence"]
    state = rows["bossmod_all_state_evidence"]
    seen = set()
    table = []
    for l in links:
        key = (l["action_id"], l["caster_symbol"], l["namespace"])
        if key in seen:
            continue
        seen.add(key)
        a = action_row(l["action_id"])
        table.append({
            "mechanic": l["source_action_symbol"], "caster": l["caster_symbol"], "casterBaseCandidate": l["caster_oid_candidate"],
            "casterBaseNote": "BossMod OID value; equals BNpcBase for ARR modules, identity not verified for TW (caster_bnpc_base_identity_verified=false)",
            "observedTarget": l["observed_target_category"],
            "bossModComment": comments.get((l["namespace"], l["source_action_symbol"])),
            "tcAction": a,
            "mechanicSource": {
                "existence_name_cast_range": "local data (TC Action sheet)" if a["tcRow"] else "none",
                "who_uses_it_and_shape_note": "evidence pack observation: BossMod source (Global, commit %s), community, not an official script" % l["source_commit"][:10],
                "timing_phase_ai_targeting": "none (BossMod carries no timeline; no TC source)"},
            "evidenceUrl": l["source_url"], "tier": T_COMM})
    comps = [{"component": m.get("component_class"), "base": m.get("component_base_expression"), "shape": m.get("shape_expression") or m.get("shape_or_arena_type"),
              "line": m["source_line"], "url": m["source_url"], "tier": T_COMM} for m in mech if m.get("component_class") or m.get("shape_expression")]
    return {"bossModNamespaces": sorted(ns), "actors": {k[1]: {"base": v[0], "comment": v[1]} for k, v in oidc.items()},
            "mechanics": table, "components": comps, "stateBuilderCalls": sorted({s["state_builder_call"] for s in state}),
            "nameIds": name_ids}


# ------------------------------------------------------------------ boss config (names from TC BNpcName)
BOSSCFG = {
    4: [dict(role="mid", nameId=1204, modules=["D011Chopper"]),
        dict(role="mid", nameId=1382, modules=["D012CaptainMadison", "D012CaptainMadisonSecond"]),
        dict(role="final", nameId=1206, modules=["D013DennTheOrcatoothed"])],
    2: [dict(role="mid", nameId=455, modules=["D021VoidSoulcounter"]),
        dict(role="final", nameId=73, modules=["D022GalvanthTheDominator"]),
        dict(role="candidate", nameId=119, modules=[]), dict(role="candidate", nameId=79, modules=[])],
    3: [dict(role="mid", nameId=548, modules=["D031Kottos"]), dict(role="mid", nameId=554, modules=["D032IchorousIre"]),
        dict(role="final", nameId=101, modules=["D033Gyges"])],
    56: [dict(role="final", nameId=1185, modules=["T01IfritN"])],
    66: [dict(role="final", nameId=None, modules=["T14ThornmarchH"])],
}


def build_duty(cfc_id):
    d = CFC[cfc_id]
    terr = d["territoryType"]
    icid = d["contentLink"]["content"]
    r = ic[icid]
    # --- InstanceContent: fields cross-checked against the catalogue are 'read'; the rest INFERRED (dungeon-audio.md warns about column shift)
    checked = {"TimeLimitmin": r["TimeLimitmin"], "WinBGM": r["WinBGM"], "BGM": r["BGM"], "ContentFinderCondition": r["ContentFinderCondition"],
               "InstanceContentType": r["InstanceContentType"]}
    assert checked["ContentFinderCondition"] == cfc_id and checked["TimeLimitmin"] == d["timeLimitMin"], (cfc_id, checked)
    inferred = {k: r[k] for k in ("NewPlayerBonusGil", "NewPlayerBonusExp", "FinalBossExp", "BossExp[0]", "BossExp[1]", "BossExp[2]", "BossExp[3]", "BossExp[4]",
                                  "InstanceClearExp", "InstanceClearGil", "InstanceContentRewardItem", "Cutscene", "LGBEventRange", "BNpcBaseBoss",
                                  "ContentDirectorManagedSG", "ContentTodo", "ContentDirectorBattleTalk", "Unknown6", "FinalBossCurrencyA", "NewPlayerBonusA")
                if k in r and r[k] not in (0, False)}
    tids = [r[k] for k in ("InstanceContentTextDataBossStart", "InstanceContentTextDataBossEnd", "InstanceContentTextDataObjectiveStart", "InstanceContentTextDataObjectiveEnd") if r[k]]
    texts = []
    if tids:
        for t in range(min(tids), max(tids) + 1):
            if t in ictext and ictext[t]["Column0"]:
                texts.append({"id": t, "text": ictext[t]["Column0"],
                              "linkedAs": [k.replace("InstanceContentTextData", "") for k in ("InstanceContentTextDataBossStart", "InstanceContentTextDataBossEnd", "InstanceContentTextDataObjectiveStart", "InstanceContentTextDataObjectiveEnd") if r[k] == t]})
    exit_text = [{"id": t, "text": ictext[t]["Column0"]} for t in (1, 2, 3, 4, 5) if t in ictext]   # first rows are the leave/confirm prompts (row 1 read: 要離開〔…〕嗎？)
    # --- markers (client layout)
    mk, mk_src = load_markers(terr) if terr != 1067 else (None, None)
    layout_src = mk_src
    if terr == 1067:
        mk = load_nj_f1fa()
        layout_src = "D:/Download/nj4h96/scenes/lgb/ffxiv/020000/917e1f1b_1_00001dc7bd00.json (planmap.lgb of f1fa, read-only; planevent/planlive hold no instances; BattleNPC layer LVD_bnpc_01 is empty)"

    def pos(m):
        return [rnd(c, 4) for c in m["position"]]

    def nat_of(m):
        return m.get("nativeData") or m.get("native") or {}

    def ename(b):
        n = eobjn.get(b)
        return (n or {}).get("Column0") or None

    ev_objs = []
    if mk:
        for m in mk["eventObjects"]:
            nt = nat_of(m)
            b = (nt.get("ParentData") or {}).get("BaseId") if "ParentData" in nt else nt.get("BaseId")
            ev_objs.append({"instanceId": m["InstanceId"], "eobjBase": b, "tcName": ename(b), "layer": m["layer"], "position": pos(m) if "position" in m else [rnd(c, 4) for c in m["pos"]] if "pos" in m else None,
                            "layerSets": m.get("layerSets"), "boundInstanceId": nt.get("BoundInstanceId"), "tier": T_LAYOUT})
    ev_npcs = []
    if mk:
        for m in mk.get("eventNpcs", []):
            nt = nat_of(m)
            b = ((nt.get("ParentData") or {}).get("ParentData") or {}).get("BaseId")
            ev_npcs.append({"instanceId": m["InstanceId"], "enpcBase": b, "layer": m["layer"], "position": pos(m), "rotationRad": m["transform"]["rotation"][1],
                            "moveAi": (nt.get("ParentData") or {}).get("MoveAi"), "tier": T_LAYOUT})
    pops = [{"instanceId": m["InstanceId"], "layer": m["layer"], "position": pos(m), "rotationRad": m["transform"]["rotation"][1], "layerSets": m.get("layerSets"), "tier": T_LAYOUT}
            for m in (mk or {}).get("popRanges", [])]
    event_ranges = [{"instanceId": m["InstanceId"], "layer": m["layer"], "position": pos(m), "scale": m["transform"]["scale"], "enabledInLayout": (m.get("trigger") or {}).get("enabled"), "tier": T_LAYOUT}
                    for m in (mk or {}).get("eventRanges", [])]
    lgb_match = [e for e in event_ranges if e["instanceId"] == inferred.get("LGBEventRange")]
    treas = []
    for m in (mk or {}).get("treasures", []):
        nat = nat_of(m)
        treas.append({"instanceId": m["InstanceId"], "layer": m["layer"], "position": pos(m) if "position" in m else [rnd(c, 4) for c in m["pos"]],
                      "treasureRow": nat.get("NonpopInitZone") if "NonpopInitZone" in nat else nat.get("BaseId"),
                      "baseIdField": (nat.get("ParentData") or {}).get("BaseId") if "ParentData" in nat else nat.get("BaseId"), "tier": T_LAYOUT,
                      "note": "treasure row = NonpopInitZone (INFERRED: marker 94 equals AkuTrack Treasure base 94 at the same position)" if "NonpopInitZone" in nat else "treasure row = BaseId"})
    # AkuTrack Treasure rows: observed coffer positions and loot table item ids (community observation); cross-check the treasure row
    aku_t = [r for r in aku_by_zone[terr] if r["objecttype"] == "Treasure"]
    aku_tab = {}
    for r in aku_t:
        ids = [r["extra"].get(f"ItemID_{i}") for i in range(1, 10) if r["extra"].get(f"ItemID_{i}")]
        aku_tab.setdefault(int(r["base_id"]), {"treasureRow": int(r["base_id"]), "itemIds": ids, "positions": [], "tier": T_OBS,
                                                 "note": "item ids only; names not joined (no verified TC Item join done here); 9-slot table = candidate pool, not drop rates"})
        aku_tab[int(r["base_id"])]["positions"].append([rnd(r["x"], 3), rnd(r["y"], 3), rnd(r["z"], 3)])
    aku_cross = []
    for t in treas:
        a = aku_tab.get(t["treasureRow"])
        if a:
            near = any(math.dist(t["position"], p) < 1.5 for p in a["positions"])
            aku_cross.append({"instanceId": t["instanceId"], "treasureRow": t["treasureRow"], "positionMatch": near})
            t["observed"] = "matched" if near else "row-seen-position-differs"
        else:
            t["observed"] = "layout-only"
            t["layoutOnlyNote"] = "layout-only, may belong to the sibling territory (the bg is shared with other territory ids) or to an inactive layer set; no AkuTrack Treasure observation with this row in this territory"
    # map ranges -> place names
    mrs = [m for m in (mk or {}).get("mapRanges", [])]

    def place_of(p):
        hits = []
        for m in mrs:
            if "transform" in m and inside_box(p, m):
                nb = m.get("placeNameBlock")
                hits.append((m.get("priority", 0), nb))
        hits.sort(reverse=True)
        for _, nb in hits:
            if nb and place.get(nb, {}).get("Name"):
                return {"placeNameId": nb, "tcName": place[nb]["Name"], "tier": T_LAYOUT + "+INFERRED box join"}
        return None

    # --- monsters
    enc_path = ROOT / f"data/original-client/spawns/encounters/{terr}.json"
    enc = json.load(open(enc_path, encoding="utf8")) if enc_path.exists() else None
    obs = observed_bnpc(terr)
    obs_by_name = collections.defaultdict(dict)
    for (nid, base), v in obs.items():
        obs_by_name[nid][base] = v
    groups = []
    rooms = collections.OrderedDict()
    if enc:
        for a in enc["ambient"]:
            nid = a["bnpcName"]["id"]["value"]
            base = a["bnpcBase"]["value"]
            tcn = a["bnpcName"]["tcName"]["value"]
            assert tcn == bnpc_name(nid), (nid, tcn, bnpc_name(nid))
            ob = obs_by_name.get(nid, {})
            if base in ob:
                status = "placement legacy+observed (base agrees)"
            elif ob:
                status = "placement legacy; base DIFFERS from observed bases %s (stale legacy base: bind by name)" % sorted(ob)
            else:
                status = "legacy-only, unverified for 7.3 (name never observed in this territory): not placed by the runtime builder"
            pts = [{"instanceId": p["instanceId"], "position": [rnd(c, 3) for c in p["position"]], "rotationRad": p["rotationRad"], "layer": p["layer"],
                    "wanderRadiusRaw": p.get("wanderingRangeRaw"), "respawnRaw": p.get("popIntervalRaw")} for p in a["points"]]
            g = {"groupKey": a["groupKey"],
                 "placement": {"bnpcNameId": nid, "tcName": tcn, "level": a["levelRange"]["value"], "count": a["count"], "layers": a["layers"], "points": pts,
                               "evidence": tier("encounters/%d.json ambient[] (Sapphire 3.3 legacy export; name text from TC BNpcName)" % terr, T_LEGACY), "status": status},
                 "model": {"bnpcBase": base, "baseTier": T_LEGACY, "observedBasesForThisName": sorted(ob), "modelChara": None,
                           "note": "ModelChara and material variant are not joined here; bind through data/original-client/bnpc-models.json at build time"}}
            groups.append(g)
            for ly in a["layers"]:
                rooms.setdefault(ly, []).append(g)
    # observation-only names (no legacy group): list them
    legacy_names = {g["placement"]["bnpcNameId"] for g in groups}
    obs_only = []
    for (nid, base), v in sorted(obs.items()):
        if nid not in legacy_names and nid:
            obs_only.append({"bnpcNameId": nid, "tcName": bnpc_name(nid), "bnpcBase": base, **v, "tier": T_OBS,
                             "note": "observed in this territory, no legacy placement; samples are wander positions, not spawn anchors"})
    room_list = []
    for ly, gs in rooms.items():
        pts = [p["position"] for g in gs for p in g["placement"]["points"] if g["placement"]["layers"]]
        pts = [p["position"] for g in gs for p in g["placement"]["points"] if p["layer"] == ly] or pts
        c = centroid(pts)
        xs, ys, zs = zip(*pts)
        room_list.append({"roomId": ly, "idRule": "encounter layer name (client layer name from the legacy export)", "centroid": c,
                          "bbox": [[rnd(min(xs)), rnd(min(ys)), rnd(min(zs))], [rnd(max(xs)), rnd(max(ys)), rnd(max(zs))]],
                          "placeName": place_of(c), "monsterGroups": [g["groupKey"] for g in gs]})
    # --- bosses
    bosses = []
    for bc in BOSSCFG[cfc_id]:
        nid = bc["nameId"]
        table = boss_table(bc["modules"], nid) if bc["modules"] else None
        if cfc_id == 66:
            # names of the 1067 adds come from the AkuTrack BattleNpc rows (no encounter file for this territory)
            adds = []
            for (n, base), v in sorted(obs.items()):
                adds.append({"bnpcNameId": n, "tcName": bnpc_name(n), "bnpcBase": base, **v, "tier": T_OBS})
            bosses.append({"role": "final+adds", "note": "observed BattleNpc name ids of territory 1067; the king (base 14627) and the seven courtiers (14620-14626) are the BossMod OIDs",
                           "observedNames": adds, "bossMod": table})
            break
        row = {"role": bc["role"], "bnpcNameId": nid, "tcName": bnpc_name(nid)}
        grp = [g for g in groups if g["placement"]["bnpcNameId"] == nid]
        row["placementGroups"] = [g["groupKey"] for g in grp]
        row["placementBaseCandidates"] = sorted({g["model"]["bnpcBase"] for g in grp})
        row["observedBases"] = {str(b): v["rows"] for b, v in obs_by_name.get(nid, {}).items()}
        row["bossMod"] = table
        if not table:
            row["mechanics"] = "none: no BossMod module and no local AI source; boss-pack candidate from layer name / pack hint only (INFERRED)"
        bosses.append(row)
    # 改編 minimal scripts
    for b in bosses:
        t = b.get("bossMod")
        if not t:
            continue
        script = []
        for m in t["mechanics"]:
            a = m["tcAction"]
            if not a["tcRow"] or m["mechanic"].startswith("AutoAttack"):
                continue
            script.append({"action": a["actionId"], "tcName": a["tcName"], "caster": m["caster"], "castSec": a["castSec"],
                           "intervalSecInput": (a["recastSec"] or None), "intervalBasis": "TC Action.Recast100ms, INFERRED as the cooldown of the action; null = no recast value (use a phase or add trigger chosen by the script author)",
                           "firstUse": "implementation_choice: after the first %.0f s of combat" % 8.0, "omen": a["omen"], "effectRange": a["effectRange"], "castType": a["castType"],
                           "target": m["observedTarget"] or "unknown"})
        b["adaptedScript"] = {"label": "改編 (adapted)", "status": "proposal only, not a recreation of the original encounter script",
                              "inputs": ["TC Action rows (name, cast, recast, range, omen)", "BossMod action-to-caster links and component names (community, Global)",
                                         "no source for: phase thresholds, order, timers, enrage, target selection weights (implementation_choice)"],
                              "entries": script,
                              "rules": ["entries fire in listed order when off cooldown; ties broken by listed order (implementation_choice)",
                                        "auto-attack from the TC Action row 870/872/6499 of the BossMod links at the boss weapon delay (delay not in any source: implementation_choice 3.0 s)",
                                        "adds spawn at the BossMod add base ids at the boss position at 70 percent and 40 percent HP (implementation_choice, no source)"]}
    # --- unlock / entry
    mq = d["msqRequiredBy"][0] if d["msqRequiredBy"] else None
    quest = msq.get(mq["quest"]) if mq else None
    dawn = d["dawn"][0] if d.get("dawn") else None
    doc = {
        "schemaVersion": 1, "tool": GEN, "status": "candidate-data; engineering only; nothing verified in the client; names verbatim from the installed TC sheets",
        "duty": {"cfc": cfc_id, "tcName": d["name"], "nameSource": T_SHEET, "dutyClass": d["dutyClass"], "territoryType": terr, "territoryName": d["territoryName"],
                 "bg": BG[terr], "placeName": d["placeName"], "instanceContentRow": icid, "contentMemberTypeId": d["members"]["contentMemberTypeId"],
                 "totalPlayers": d["members"]["totalPlayers"], "parties": d["members"]["parties"], "rolesPerPartySheet": d["members"]["rolesPerParty"],
                 "rolesNote": "sheet value; order tank/healer/melee/ranged INFERRED",
                 "levelRequired": d["classJobLevelRequired"], "levelSync": d["levelSync"], "timeLimitMin": d["timeLimitMin"], "allowUndersized": d["allowUndersized"],
                 "unlock": {"msqQuest": ({"id": mq["quest"], "tcName": mq["name"], "param": mq["param"], "order": quest["order"] if quest else None} if mq else None),
                            "cfcUnlockQuest": d["unlockQuest"],
                            "note": "the MSQ quest has an INSTANCEDUNGEON# parameter naming this duty (parameter meaning INFERRED); CFC.UnlockQuest is empty for this row"},
                 "dawnContentRow": dawn["dawnContentRow"] if dawn else None,
                 "dawnNote": ("Duty Support row exists (kind INFERRED from row range); the client Duty Support window can list it" if dawn else
                              "NO DawnContent row: the client Duty Support window cannot list this duty; entry path must be the Duty Finder (or an NPC event) with server-side recruited members")},
        "instanceContent": {"readAndCrossChecked": checked, "inferredColumns": inferred,
                            "inferenceNote": "pinned schema state/test-work/story-schemas/InstanceContent.yml; docs/dungeon-audio.md warns that equal column counts do not prove alignment. Only TimeLimit/WinBGM/BGM/CFC/type were cross-checked (catalogue and audio docs). 'BNpcBaseBoss' holds a BNpcName id (it equals the encounter key of the final boss: INFERRED); BossExp/Cutscene/LGBEventRange/Unknown6 are INFERRED labels.",
                            "bossNameLink": {"bnpcNameId": inferred.get("BNpcBaseBoss"), "tcName": bnpc_name(inferred.get("BNpcBaseBoss") or 0), "tier": T_INF},
                            "lgbEventRangeMatch": lgb_match},
        "text": {"instanceContentTextData": texts, "ranges": "full id range from the lowest to the highest of the four linked ids, non-empty rows only; for trials the linked 'objective' ids are boss speech lines, not objectives",
                 "leavePromptRows": exit_text, "tier": T_SHEET},
        "rewards": {"instanceContentRewardItemRow": icreward.get(inferred.get("InstanceContentRewardItem")), "columns": "raw (item ids / counts not decoded: meaning unknown-to-measure)",
                    "exp_gil": {k: inferred[k] for k in inferred if "Exp" in k or "Gil" in k}, "tier": T_SHEET + " values, INFERRED column meaning"},
        "audio": {"bgmOverride": checked["BGM"], "winBgm": checked["WinBGM"], "territoryBgm": "see docs/dungeon-audio.md (TerritoryType BGM -> BGMSituation); not re-read here", "tier": T_SHEET},
        "cutscene": {"cutsceneRow": inferred.get("Cutscene"), "tier": T_INF, "note": "InstanceContent column labelled Cutscene by the pinned schema; whether it is the entry or the clear cutscene is unknown-to-measure"},
        "directorSheets": {"ContentTodo": todo.get(inferred.get("ContentTodo")), "ContentDirectorBattleTalk": btalk.get(inferred.get("ContentDirectorBattleTalk")),
                           "ContentDirectorManagedSG": msg.get(inferred.get("ContentDirectorManagedSG")), "note": "read with a local subrow reader (work/lane-duty/tools/build_duties.py read_sub); raw values", "tier": T_SHEET},
        "layout": {"source": layout_src, "tier": T_LAYOUT if mk else "gap",
                   "gap": None if mk else "no baked marker cache and no scene JSON for this territory",
                   "popRanges": pops, "popRangeNote": "which PopRange is the arrival point is unknown-to-measure (InitZone PopRange field @0xc); candidates only",
                   "eventRanges": event_ranges, "mapRangeCount": len(mrs)},
        "eventObjects": ev_objs, "eventNpcs": ev_npcs, "coffers": {"markers": treas, "observedLootTables": sorted(aku_tab.values(), key=lambda x: x["treasureRow"]), "crossCheck": aku_cross},
        "exit": {"observedExitObjects": [{"eobjBase": 2000139, "tcName": ename(2000139), "position": list(p), "tier": T_OBS}
                                          for p in sorted({(rnd(r["x"], 3), rnd(r["y"], 3), rnd(r["z"], 3)) for r in aku_by_zone[terr] if r["objecttype"] == "EventObj" and int(r["base_id"]) == 2000139})],
                 "layoutExitMarkers": mk.get("exits") if mk else None,
                 "note": "EObj base 2000139 is the exit object (TC name 退出點, read from EObjName). Not present in the baked markers of s1d1/f1d1/w1d1; instanced exit position: see observed rows (empty = unknown-to-measure)"},
        "rooms": room_list, "monsterGroups": groups, "observedOnlyNames": obs_only,
        "excludedByBuilder": (enc or {}).get("x_arr", {}).get("excluded"),
        "bosses": bosses,
        "gaps": [], "counts": {}}
    # AkuTrack EventObj summary (cross-check only; not placements)
    c = collections.Counter(int(r["base_id"]) for r in aku_by_zone[terr] if r["objecttype"] == "EventObj")
    doc["akuEventObjectBaseCounts"] = {str(b): {"n": n, "tcName": ename(b)} for b, n in c.most_common(30)}
    doc["akuEventObjectNote"] = "AkuTrack EventObj rows are repeated observations (keys, firesand are item-like objects at varying positions): cross-check only, never placements"
    # entrance side (INFERRED): the IC LGBEventRange EventRange sits beside the shortcut object and ~900 m from the exit object in all three dungeons
    cand = None
    if lgb_match:
        cand = {"kind": "IC.LGBEventRange EventRange marker", **lgb_match[0]}
    else:
        e2 = [e for e in ev_objs if e["eobjBase"] == 2000182 and e["position"]]
        if e2:
            cand = {"kind": "EObj 2000182 (%s)" % e2[0]["tcName"], "instanceId": e2[0]["instanceId"], "position": e2[0]["position"]}
    ent = {"tier": T_INF, "marker": cand, "nearbyShortcuts": [], "nearestPopRange": None,
           "note": "INFERRED entrance side: not measured. Use as the arrival candidate only; the client's PopRange pick (InitZone @0xc) is unknown-to-measure (M4)."}
    if cand and cand.get("position"):
        cp = cand["position"]
        ent["nearbyShortcuts"] = [{"instanceId": e["instanceId"], "tcName": e["tcName"], "distance": rnd(math.dist(cp, e["position"]), 2)}
                                  for e in ev_objs if e["tcName"] == "捷徑" and e["position"] and math.dist(cp, e["position"]) < 40]
        if pops:
            q = min(pops, key=lambda x: math.dist(cp, x["position"]))
            ent["nearestPopRange"] = {"instanceId": q["instanceId"], "position": q["position"], "distance": rnd(math.dist(cp, q["position"]), 2)}
        ex = doc["exit"]["observedExitObjects"]
        if ex:
            ent["distanceToExitObject"] = rnd(math.dist(cp, ex[0]["position"]), 1)
    doc["entrance"] = ent
    gaps = doc["gaps"]
    if not enc:
        gaps.append("no encounter file for territory %d: placement tier is observation only (AkuTrack BattleNpc rows)" % terr)
    if not mk:
        gaps.append("no local level marker data")
    if terr == 1067:
        gaps.append("no baked scene cache (state/conversion-cache/territories/f1fa absent) and BattleNPC layer LVD_bnpc_01 of planmap.lgb is empty: monster placement is unknown")
    if not any(e["tcName"] == "退出點" for e in ev_objs) and not doc["exit"]["observedExitObjects"]:
        gaps.append("exit object position not found in layout or observations")
    gaps.append("arrival PopRange, start/commence positions and wall/door EObj states are unknown-to-measure")
    doc["counts"] = {"monsterGroups": len(groups), "monsterPoints": sum(len(g["placement"]["points"]) for g in groups), "rooms": len(room_list), "eventObjects": len(ev_objs),
                     "eventNpcs": len(ev_npcs), "popRanges": len(pops), "coffersInLayout": len(treas), "coffersMatchedToObservation": sum(1 for t in treas if t["observed"] == "matched"),
                     "coffersLayoutOnly": sum(1 for t in treas if t["observed"] == "layout-only"), "observedLootTables": len(aku_tab), "bosses": len(bosses),
                     "bossMechanics": sum(len((b.get("bossMod") or {}).get("mechanics", [])) for b in bosses), "observedOnlyNames": len(obs_only),
                     "legacyOnlyUnverifiedGroups": sum(1 for g in groups if g["placement"]["status"].startswith("legacy-only"))}
    return doc


raw_plans = {}
if args.arr_coverage:
    if args.observations is None:
        parser.error('--arr-coverage requires expanded observations; the five-duty fixture cannot confirm the new final boss')
    route = json.loads((ROOT / "work/codex/arr-base/roadmap.json").read_bytes())
    DUTIES = [r["cfc"] for r in route["duties"]]
    sys.path.insert(0, str(ROOT / 'tools/job_audit'))
    from local_excel import read_sheet
    terr_sheet = read_sheet(EXD, 'TerritoryType', row_ids={CFC[c]['territoryType'] for c in DUTIES}, source_columns={1})
    with sqlite3.connect((args.asset_pack/'index/assets.sqlite').resolve().as_uri() + '?mode=ro&immutable=1', uri=True) as assets:
        for cfc in DUTIES:
            territory = CFC[cfc]['territoryType']
            bg_path = Path(terr_sheet.rows[territory]['Column1'])
            if territory in BG:
                continue
            BG[territory] = bg_path.name
            plan_game_path = 'bg/' + (bg_path.parent/'planmap.lgb').as_posix()
            paths = assets.execute('select json from scenes where game_path=?',(plan_game_path,)).fetchall()
            if len(paths)==1:
                raw_plans[territory]=args.asset_pack/paths[0][0]
    for cfc in DUTIES:
        if cfc in BOSSCFG:
            continue
        duty = CFC[cfc]
        territory = duty["territoryType"]
        enc_file = ROOT / f"data/original-client/spawns/encounters/{territory}.json"
        enc = json.loads(enc_file.read_bytes()) if enc_file.is_file() else {}
        if enc and enc["territory"]["bg"] != BG[territory]:
            raise ValueError(f'Native background and encounter mismatch for {cfc}')
        candidate = ic[duty["contentLink"]["content"]].get("BNpcBaseBoss")
        matches = [g for g in enc.get("ambient", []) if g["bnpcName"]["id"]["value"] == candidate and g["points"]]
        BOSSCFG[cfc] = [dict(role="final", nameId=candidate, modules=[])] if candidate and matches and bnpc_name(candidate) else []

index = {"schemaVersion": 1, "tool": GEN, "duties": []}
for i in DUTIES:
    doc = build_duty(i)
    if args.arr_coverage and i == 1:
        final, = [b for b in doc["bosses"] if b["role"] == "final"]
        groups = [g for g in doc["monsterGroups"] if g["placement"]["bnpcNameId"] == 444]
        identity = [(g["model"]["bnpcBase"], p["instanceId"]) for g in groups for p in g["placement"]["points"]]
        if (final["bnpcNameId"] != 444 or identity != [(259, 3446839)] or set(final["observedBases"]) != {"259"}
                or not doc["entrance"]["marker"] or doc["duty"]["unlock"]["msqQuest"]["id"] != 66050):
            raise ValueError("CFC1 identity, entrance candidate or quest changed")
        final["mechanics"] = "Final identity inferred from matching native InstanceContent link, territory encounter and observed base; boss timeline and special mechanics unverified."
    fn = f"cfc-{i}.json"
    (OUT / fn).write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf8")
    index["duties"].append({"cfc": i, "tcName": doc["duty"]["tcName"], "territoryType": doc["duty"]["territoryType"], "totalPlayers": doc["duty"]["totalPlayers"],
                            "file": fn, "counts": doc["counts"], "gaps": doc["gaps"]})
    print(i, doc["duty"]["tcName"], doc["counts"])
if args.arr_coverage:
    (OUT / "candidate-index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf8")
    indexed = {d["cfc"]: d for d in index["duties"]}
    index["duties"] = [indexed[c] for c in (4, 2, 3, 56, 66, 1)]
    exp = json.loads((ROOT / 'data/original-client/duties/clear-exp.json').read_bytes())
    row = ic[CFC[1]['contentLink']['content']]
    exp['duties']['1'] = dict(instanceContent=CFC[1]['contentLink']['content'],
        bossExp=[row[f'BossExp[{j}]'] for j in range(5) if row.get(f'BossExp[{j}]')],
        finalBossExp=row['FinalBossExp'], clearExp=row['InstanceClearExp'], clearGil=row['InstanceClearGil'])
    (OUT / "clear-exp.json").write_text(json.dumps(exp, ensure_ascii=False, indent=1), encoding="utf8")
(OUT / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf8")
