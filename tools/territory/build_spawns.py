"""Build the ambient monster spawn table for one territory, with separate placement and identity evidence.

    python tools/territory/build_spawns.py 140 [--no-download]

Outputs
    state/conversion-cache/territories/<bg>/spawns/spawns.json   full table (groups, points, models, sounds)
    evidence/territories/<bg>/spawns.json                         cross-checks, disagreements, hashes
    evidence/territories/<bg>/spawns-models.json                  model conversion worklist
    evidence/territories/<bg>/spawns-sounds.json                  per-monster sound resolution

Rules (AGENTS.md monster rule, docs/territory-spawns.md):
- Placement (where, how many, level, aggro, respawn) comes from a pinned external reference and is
  labelled reference-derived. The TC client has no BattleNPC entries in its LGBs for open fields.
- Identity (BNpcName text, BNpcBase -> ModelChara -> model/material) comes only from the installed
  TC sheets and is labelled local-sheet. Names are copied verbatim from BNpcName column 0.
- Nothing is converted or rendered. Native files are read one at a time for header/event inspection.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools/job_audit"))
from _pcb import EVIDENCE, TERRITORIES, read_pack, resolve_territory, sha256_file, write_json, level_rows  # noqa: E402
from _spawn_native import VFXEDITOR_COMMIT, avfx_sounds, lookup, pap_sound_events, public, read, scd_header, tmb_events  # noqa: E402
from _spawn_sources import SENSE, sapphire  # noqa: E402
from build_job_trials import TABLES  # noqa: E402
from local_excel import read_sheet  # noqa: E402

TOOL_VERSION = "territory-spawns/2026-12-04.1"
ACTION_SCHEMAS = ROOT / "tools/job_audit/schemas"
CACHE = ROOT / "state/conversion-cache"
MODEL_TYPES = {1: "human", 2: "demihuman", 3: "monster", 4: "weapon"}
AUTO_ATTACK_KEYS = ["battle/auto_attack1_mon_a", "battle/auto_attack2_mon_a", "battle/auto_attack3_mon_a",
                    "battle/auto_attack1_mon_b", "battle/auto_attack2_mon_b", "battle/auto_attack3_mon_b",
                    "battle/auto_attack_shot1_mon", "battle/auto_attack_shot2_mon", "battle/auto_attack_shot3_mon",
                    "battle/auto_attack1", "normal_hit/normal_hit"]
# Standability policy shared with the collision section of docs/territory-pipeline.md.
SLOPE_LIMIT_DEG = 50.0
FLOOR_TOLERANCE = 0.5
NO_STAND_BIT = 0x2000000


def rel(path: Path) -> str:
    return str(Path(path).resolve().relative_to(ROOT)).replace("\\", "/")


def categorize(layer: str, name_id: int) -> str:
    if layer.startswith("LVD_BNPC"):
        return "ambient"
    if layer.startswith("FATE"):
        return "fate"
    if layer.startswith(("QST", "QB")):
        return "quest"
    if layer.startswith("LVD_guard"):
        return "guard"
    if layer.startswith("LVD_kakashi"):
        return "training-dummy"
    return "other"


# ---------------------------------------------------------------- local sub-area (MapRange)
def map_ranges(layers_dir: Path) -> list[dict]:
    out = []
    data = json.loads((layers_dir / "planmap.json").read_text("utf-8-sig"))
    for m in data["markers"]:
        if m["type"] != "MapRange":
            continue
        nd = m.get("nativeData", {})
        if not nd.get("PlaceNameBlock") and not nd.get("PlaceNameSpot"):
            continue
        mat = np.array(m["matrix"], dtype=float).reshape(4, 4)
        out.append({"instanceId": m["InstanceId"], "layer": m["layer"], "shape": m["shape"],
                    "priority": nd.get("ParentData", {}).get("Priority", m.get("Priority", 0)),
                    "block": nd.get("PlaceNameBlock", 0), "spot": nd.get("PlaceNameSpot", 0),
                    "inverse": np.linalg.inv(mat)})
    return out


def sub_area(ranges, pos, place_names):
    p = np.array([pos[0], pos[1], pos[2], 1.0])
    hits, flat = [], []
    for r in ranges:
        x, y, z, _ = p @ r["inverse"]
        inside2d = (x * x + z * z <= 1.0) if r["shape"].endswith("Cylinder") else (abs(x) <= 1 and abs(z) <= 1)
        if inside2d:
            flat.append(r)
            if abs(y) <= 1.0:
                hits.append(r)
    chosen, mode = (hits, "3d") if hits else (flat, "xz-only")
    if not chosen:
        return None
    best = max(chosen, key=lambda r: (r["priority"], r["spot"] != 0))
    spots = [r for r in chosen if r["spot"]]
    spot = max(spots, key=lambda r: r["priority"])["spot"] if spots else 0
    block = best["block"] or next((r["block"] for r in sorted(chosen, key=lambda r: -r["priority"]) if r["block"]), 0)
    return {"placeNameId": block, "placeName": place_names.get(block, {}).get("Column0", ""),
            "spotPlaceNameId": spot, "spotName": place_names.get(spot, {}).get("Column0", "") if spot else "",
            "mapRangeInstanceId": best["instanceId"], "priority": best["priority"],
            "containment": mode, "provenance": "local-derived (planmap MapRange PlaceNameBlock/Spot; unit shape x matrix)"}


# ---------------------------------------------------------------- collision floor check
class FloorIndex:
    def __init__(self, pack: Path, cell=8.0):
        tris, mats, _src, _sources = read_pack(pack)
        e1, e2 = tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
        n = np.cross(e1, e2)
        ln = np.linalg.norm(n, axis=1)
        ok = ln > 1e-9
        ny = np.where(ok, np.abs(n[:, 1]) / np.where(ok, ln, 1), 0)
        stand = (ny >= math.cos(math.radians(SLOPE_LIMIT_DEG))) & ((mats & NO_STAND_BIT) == 0) & ((mats & 0x1F) != 0x11)
        self.tris, self.stand, self.cell = tris, stand, cell
        lo = tris[:, :, [0, 2]].min(axis=1) // cell
        hi = tris[:, :, [0, 2]].max(axis=1) // cell
        self.grid = defaultdict(list)
        for i in np.nonzero(stand)[0]:
            for gx in range(int(lo[i, 0]), int(hi[i, 0]) + 1):
                for gz in range(int(lo[i, 1]), int(hi[i, 1]) + 1):
                    self.grid[(gx, gz)].append(i)
        self.sha256 = sha256_file(pack)

    def floor(self, pos):
        x, y, z = pos
        cand = self.grid.get((int(x // self.cell), int(z // self.cell)), [])
        best = None
        for i in cand:
            a, b, c = self.tris[i]
            d = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
            if abs(d) < 1e-12:
                continue
            w1 = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / d
            w2 = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / d
            w3 = 1 - w1 - w2
            if min(w1, w2, w3) < -1e-6:
                continue
            fy = w1 * a[1] + w2 * b[1] + w3 * c[1]
            if fy <= y + FLOOR_TOLERANCE and (best is None or fy > best):
                best = fy
        return None if best is None else float(best)


# ---------------------------------------------------------------- model cache index
def animated_scene_index() -> dict:
    index = {}
    sources = [CACHE / "enemies/model-lookup.json", *CACHE.glob("*/enemies.json"), *CACHE.glob("*/actors/*/binding.json")]
    for src in sources:
        try:
            data = json.loads(src.read_text("utf-8-sig"))
        except (OSError, ValueError):
            continue
        entries = [data] if "nativePath" in data else list(data.values())
        for entry in entries:
            if not isinstance(entry, dict) or "nativePath" not in entry or not entry.get("animatedScene"):
                continue
            scene = str(entry["animatedScene"])
            local = ROOT / scene.split("\\remake\\", 1)[-1] if "\\remake\\" in scene else Path(scene)
            key = (entry["nativePath"], int(entry.get("variant") or entry.get("materialVariant") or 1))
            index.setdefault(key, []).append({"index": rel(src), "animatedScene": rel(local) if local.exists() else scene,
                                              "exists": local.exists()})
    return index


def model_paths(mc: dict, variant: int) -> dict:
    kind = MODEL_TYPES.get(mc["Column5"], f"type-{mc['Column5']}")
    model, base = mc["Column3"], mc["Column6"]
    if kind == "monster":
        m, b = f"m{model:04}", f"b{base:04}"
        return {"type": kind, "mdl": f"chara/monster/{m}/obj/body/{b}/model/{m}{b}.mdl",
                "imc": f"chara/monster/{m}/obj/body/{b}/{b}.imc",
                "sklb": f"chara/monster/{m}/skeleton/base/{b}/skl_{m}{b}.sklb",
                "pap": f"chara/monster/{m}/animation/a0001/bt_common/resident/monster.pap",
                "skillTimelinePrefix": f"mon_sp/{m}/", "variant": variant,
                "variantNote": "ModelChara variant = IMC variant; the IMC was only located, not read, so the material set is not confirmed here"}
    if kind == "demihuman":
        d, e = f"d{model:04}", f"e{base:04}"
        return {"type": kind, "mdl": f"chara/demihuman/{d}/obj/equipment/{e}/model/{d}{e}_top.mdl",
                "mdlNote": "demihuman equipment is split per slot (met/top/glv/dwn/sho); _top probed only",
                "imc": f"chara/demihuman/{d}/obj/equipment/{e}/{e}.imc",
                "sklb": f"chara/demihuman/{d}/skeleton/base/b0001/skl_{d}b0001.sklb",
                "pap": f"chara/demihuman/{d}/animation/a0001/bt_common/resident/demihuman.pap",
                "skillTimelinePrefix": f"mon_sp/{d}/", "variant": variant}
    return {"type": kind, "note": "human/other ModelChara: appearance comes from BNpcBase customize/NpcEquip, needs the player-character pipeline"}


# ---------------------------------------------------------------- sounds
def timeline_sounds(key: str, depth=0, seen=None) -> dict:
    seen = set() if seen is None else seen
    path = "chara/action/" + key + ".tmb"
    if path in seen or depth > 3:
        return {"timeline": path, "status": "cycle-or-depth"}
    seen.add(path)
    data, info = read(path)
    if data is None:
        return {"timeline": path, "status": "not-in-index"}
    events = tmb_events(data)
    out = {"timeline": path, "sha256": info["sha256"], "c063": [], "c053": [], "c012": [], "nested": []}
    for e in events:
        if e["tag"] == "C063":
            d, i = read(e["path"])
            out["c063"].append({"time": e["time"], "path": e["path"], "soundIndex": e["soundIndex"],
                                "inIndex": i.get("matches") == 1, "scd": scd_header(d) if d else None})
        elif e["tag"] == "C053":
            out["c053"].append({"time": e["time"], "bindId": e["bindId"], "soundId": e["soundId"]})
        elif e["tag"] == "C012":
            d, i = read(e["path"])
            sounds = avfx_sounds(d) if d else []
            out["c012"].append({"time": e["time"], "path": e["path"], "inIndex": i.get("matches") == 1,
                                "avfxSoundStrings": [{"path": s, "inIndex": lookup(s).get("matches") == 1} for s in sounds]})
        elif e["tag"] == "C002" and e.get("path"):
            nested = e["path"].removeprefix("chara/action/").removesuffix(".tmb")
            out["nested"].append(timeline_sounds(nested, depth + 1, seen))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("territory")
    ap.add_argument("--no-download", action="store_true")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")

    bg_dir, bg_name, territory_ids = resolve_territory(args.territory)
    tid = int(args.territory) if args.territory.isdigit() else territory_ids[0]
    layers_dir = TERRITORIES / bg_name / "scene/layers"
    out_dir = TERRITORIES / bg_name / "spawns"
    ev_dir = EVIDENCE / bg_name

    # ---- local sheets (identity)
    names = read_sheet(TABLES, "BNpcName", source_columns={0})
    bases = read_sheet(TABLES, "BNpcBase")
    charas = read_sheet(TABLES, "ModelChara")
    places = read_sheet(TABLES, "PlaceName", source_columns={0})
    notes = read_sheet(TABLES, "MonsterNoteTarget")
    territory_row = read_sheet(TABLES, "TerritoryType", row_ids={tid}).rows[tid]
    zone_place = territory_row["Column9"]
    sheet_sources = {s["path"].replace("\\", "/").rsplit("/", 1)[-1]: s["sha256"] for sheet in (names, bases, charas, places, notes)
                     for s in sheet.sources}

    # ---- placement reference
    ref, ref_prov = sapphire(bg_name, not args.no_download)
    if ref is None:
        raise SystemExit(f"No placement reference for {bg_name}: {ref_prov['status']}")

    # ---- local layers for layer-join and coverage
    local_layers = {}
    for f in ("planmap", "planevent", "planlive", "bg"):
        p = layers_dir / f"{f}.json"
        if p.exists():
            for layer in json.loads(p.read_text("utf-8-sig"))["layers"]:
                local_layers[layer["LayerId"]] = (f, layer["Name"])
    layer_join = []
    for name, group in ref.items():
        local = local_layers.get(group["groupId"])
        layer_join.append({"layer": name, "groupId": group["groupId"], "localFile": local[0] if local else None,
                           "localName": local[1] if local else None, "match": bool(local and local[1] == name)})
    ref_names = set(ref)
    local_without_ref = sorted({n for f, n in local_layers.values()
                                if n.startswith(("LVD_BNPC", "LVD_NM", "FATE", "RARE_POP")) or "boss" in n.lower()} - ref_names)

    # ---- Level rows: join check (reference instanceId == Level row id)
    levels = level_rows(territory_ids)
    instances = {int(i): (layer, b) for layer, g in ref.items() for i, b in g["bnpcs"].items()}
    level_join = {}
    for row in levels:
        if row["Type"] != 9:
            continue
        lj = level_join.setdefault(str(row["Territory"]), {"bnpcLevelRows": 0, "joined": 0, "sameBase": 0, "maxDistance": 0.0,
                                                           "over0_1m": [], "missingFromReference": []})
        lj["bnpcLevelRows"] += 1
        hit = instances.get(row["row"])
        if not hit:
            lj["missingFromReference"].append({"levelRow": row["row"], "bnpcBase": row["Object"]})
            continue
        bi = hit[1]["baseInfo"]
        dist = math.dist(bi["position"], [row["X"], row["Y"], row["Z"]])
        lj["joined"] += 1
        lj["sameBase"] += int(bi["baseId"] == row["Object"])
        lj["maxDistance"] = max(lj["maxDistance"], round(dist, 4))
        if dist > 0.1:
            lj["over0_1m"].append({"levelRow": row["row"], "layer": hit[0], "distance": round(dist, 3)})

    # ---- collision
    pack = TERRITORIES / bg_name / "collision/collision.rcol"
    floors = FloorIndex(pack) if pack.exists() else None
    ranges = map_ranges(layers_dir) if (layers_dir / "planmap.json").exists() else []

    # ---- groups
    groups = {}
    for layer, g in ref.items():
        for iid, b in g["bnpcs"].items():
            bi = b["baseInfo"]
            cat = categorize(layer, bi["nameId"])
            key = (cat, bi["nameId"], bi["baseId"]) if cat == "ambient" else (cat, layer, bi["nameId"], bi["baseId"])
            groups.setdefault(key, []).append((layer, int(iid), b))

    scene_index = animated_scene_index()
    model_cache, sound_cache = {}, {}
    action_sheets = None

    def model_entry(base_id, group_id):
        base = bases.rows.get(base_id)
        if base is None:
            return {"status": "missing-BNpcBase-row"}
        mc_id = base["Column3"]
        mc = charas.rows.get(mc_id)
        if mc is None:
            return {"bnpcBase": base_id, "modelChara": mc_id, "status": "missing-ModelChara-row"}
        variant = mc["Column7"] or 1
        paths = model_paths(mc, variant)
        key = (mc_id, variant)
        if key not in model_cache:
            if paths["type"] == "monster" and lookup(paths["sklb"]).get("matches") != 1:
                # Bodies b0002+ commonly share the b0001 skeleton (e.g. existing m0002b0002 build uses skl_m0002b0001).
                m = paths["mdl"].split("/")[2]
                fallback = f"chara/monster/{m}/skeleton/base/b0001/skl_{m}b0001.sklb"
                if lookup(fallback).get("matches") == 1:
                    paths["sklbBodyPath"] = paths["sklb"]
                    paths["sklb"] = fallback
                    paths["sklbNote"] = "body-specific skeleton absent from the index; b0001 skeleton present (shared-skeleton convention, not verified per model)"
            checks = {k: public(lookup(v)) for k, v in paths.items() if k in ("mdl", "imc", "sklb", "pap")}
            scenes = scene_index.get((paths.get("mdl"), variant), [])
            if paths["type"] not in ("monster", "demihuman"):
                status = "different-pipeline (human/customize)"
            elif any(s["exists"] for s in scenes):
                status = "animated-scene-exists"
            elif all(c.get("matches") == 1 for c in checks.values()):
                status = "needs-conversion"
            else:
                status = "source-path-unresolved"
            other = sorted({v for (path, v) in scene_index if path == paths.get("mdl") and v != variant})
            model_cache[key] = {"modelChara": mc_id, "modelType": paths["type"], "nativePaths": paths,
                                "indexChecks": checks, "existingScenes": scenes, "status": status,
                                "otherVariantsAlreadyConverted": other, "sePack": mc["Column4"], "usedBy": []}
        model_cache[key]["usedBy"].append(group_id)
        return {"bnpcBase": base_id, "scale": round(base["Column0"], 4), **model_cache[key]}

    def sound_entry(mc_id):
        nonlocal action_sheets
        if mc_id in sound_cache:
            return sound_cache[mc_id]
        mc = charas.rows[mc_id]
        kind = MODEL_TYPES.get(mc["Column5"])
        se_path = f"sound/battle/mon/{mc['Column4']}.scd"
        se_data, se_info = read(se_path)
        se = {"sePack": mc["Column4"], "path": se_path, "inIndex": se_info.get("matches") == 1,
              "sha256": se_info.get("sha256"), "scd": scd_header(se_data) if se_data else None,
              "provenance": "ModelChara column 4 (EXDSchema 'SEPack', 23/23 columns) -> sound/battle/mon/<SEPack>.scd; path existence checked in the local index. The rule itself is inferred."}
        count = (se["scd"] or {}).get("soundEntryCount")
        se["genericAutoAttackIdsWithinSoundEntryCount"] = {i: (count is not None and 0 <= i < count) for i in (17, 28)}
        result = {"modelChara": mc_id, "modelType": kind, "sePackBank": se}
        paths = model_paths(mc, mc["Column7"] or 1)
        if kind in ("monster", "demihuman"):
            pap_data, pap_info = read(paths["pap"])
            resident = []
            if pap_data:
                for anim in pap_sound_events(pap_data)["animations"]:
                    ev = [e for e in anim["events"] if e["tag"] in ("C053", "C063")]
                    if ev:
                        resident.append({"animation": anim["name"], "events": ev})
                    footsteps = sorted({(e["bindId"], e["soundId"]) for e in anim["events"] if e["tag"] == "C042"})
                    if footsteps:
                        resident.append({"animation": anim["name"], "footstepBindSound": footsteps})
            result["residentPap"] = {"path": paths["pap"], "inIndex": pap_info.get("matches") == 1,
                                     "sha256": pap_info.get("sha256"), "soundEvents": resident}
            death = [(r["animation"], e) for r in resident if "_ded" in r.get("animation", "") and "dedpose" not in r["animation"]
                     for e in r.get("events", []) if e["tag"] == "C053"]
            result["deathVoice"] = [{"clip": clip, "soundId": e["soundId"], "bindId": e["bindId"], "scd": se_path,
                                     "withinSoundEntryCount": bool(se["scd"]) and 0 <= e["soundId"] < se["scd"]["soundEntryCount"]}
                                    for clip, e in death]
            result["otherResidentVoices"] = sorted({(r["animation"], e["soundId"]) for r in resident if "_ded" not in r.get("animation", "")
                                                    for e in r.get("events", []) if e["tag"] == "C053"})
            # skill candidates from the model's own mon_sp timelines (family, not BNpc ownership)
            if action_sheets is None:
                action_sheets = (read_sheet(TABLES, "Action", ACTION_SCHEMAS).rows,
                                 read_sheet(TABLES, "ActionTimeline", ACTION_SCHEMAS).rows)
            actions, timelines = action_sheets
            prefix = paths["skillTimelinePrefix"]
            by_key = defaultdict(list)
            for aid, a in actions.items():
                end = timelines.get(a["AnimationEnd"], {}).get("Key") or ""
                if end.startswith(prefix) and a["Name"]:
                    hit = timelines.get(a["ActionTimelineHit"], {}).get("Key") or ""
                    by_key[(end, hit)].append((aid, a["Name"]))
            skills = []
            for (end, hit), rows in sorted(by_key.items()):
                body_root = paths["pap"].split("/bt_common/")[0] + "/bt_common/"
                skill_pap = body_root + end + ".pap"
                item = {"endTimeline": end, "hitTimeline": hit, "actions": [{"id": i, "nameTc": n} for i, n in sorted(rows)][:12],
                        "skillPap": {"path": skill_pap, "inIndex": lookup(skill_pap).get("matches") == 1},
                        "actionRowCount": len(rows), "end": timeline_sounds(end)}
                if hit and hit != "normal_hit/normal_hit" and "[" not in hit:
                    item["hit"] = timeline_sounds(hit)
                skills.append(item)
            result["skillCandidates"] = {"timelinePrefix": prefix, "families": skills,
                                         "ownership": "Model-family candidates only: the TC client does not say which of these a given BNpc uses (server data)."}
        sound_cache[mc_id] = result
        return result

    group_rows = []
    for key, members in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][-2], kv[0][-1])):
        cat = key[0]
        name_id, base_id = key[-2], key[-1]
        tc_name = names.rows.get(name_id, {}).get("Column0")
        points = []
        for layer, iid, b in sorted(members, key=lambda m: m[1]):
            bi, si, pi, bh, ld = b["baseInfo"], b["SenseInfo"], b["popInfo"], b["Behaviour"], b["linkData"]
            pos = [round(v, 4) for v in bi["position"]]
            point = {"instanceId": iid, "layer": layer, "position": pos, "rotation": round(bi["rotation"], 5), "level": bi["level"],
                     "reference": {"baseInfo": {k: v for k, v in bi.items() if k not in ("position", "rotation", "level", "nameId", "baseId", "instanceId")},
                                   "SenseInfo": si, "popInfo": pi, "Behaviour": bh, "linkData": ld}}
            sa = sub_area(ranges, pos, places.rows) if ranges else None
            if sa:
                point["subArea"] = {k: sa[k] for k in ("placeNameId", "placeName", "spotPlaceNameId", "spotName", "containment")}
            if floors:
                fy = floors.floor(pos)
                point["floor"] = {"floorY": None if fy is None else round(fy, 3),
                                  "gap": None if fy is None else round(pos[1] - fy, 3),
                                  "pass": fy is not None and abs(pos[1] - fy) <= FLOOR_TOLERANCE}
            point["_raw"] = (bi, si, pi, bh, ld)
            points.append(point)
        raws = [p.pop("_raw") for p in points]
        levels_seen = sorted({p["level"] for p in points})
        sense = Counter((tuple(r[1]["Sense"]), tuple(r[1]["SenseRange"])) for r in raws)
        active = Counter(r[0]["activeType"] for r in raws)
        interval = Counter(r[2]["popInterval"] for r in raws)
        wander = Counter(r[3]["wanderingRange"] for r in raws)
        links = Counter((r[4]["linkFamily"], r[4]["linkGroup"], r[4]["linkRange"]) for r in raws)
        nonpop = Counter(r[2]["nonpop"] for r in raws)
        main_sense = sense.most_common(1)[0][0]
        mixed = {k: dict(v) if k != "sense" else [[list(a), list(b), n] for (a, b), n in v.items()]
                 for k, v in (("activeType", active), ("sense", sense)) if len(v) > 1}
        passive = active.most_common(1)[0][0] == 1
        if passive:
            derived = "passive"
        else:
            kinds = [SENSE.get(s, f"sense-{s}") for s in main_sense[0] if s]
            derived = "+".join(kinds) if kinds else "none"
        group_id = f"{bg_name}.{cat}.{name_id}.{base_id}" + ("" if cat == "ambient" else "." + key[1])
        model = model_entry(base_id, group_id)
        sub_counts = Counter(p.get("subArea", {}).get("placeName", "") for p in points)
        spot_counts = Counter(p["subArea"]["spotName"] for p in points if p.get("subArea", {}).get("spotName"))
        row = {
            "groupId": group_id, "category": cat,
            "bnpcName": {"id": name_id, "tcName": tc_name, "provenance": "local-sheet (BNpcName column 0, verbatim)"},
            "bnpcBase": {"id": base_id, "provenance": "reference-derived id; row read from local BNpcBase"},
            "count": len(points), "levelRange": [levels_seen[0], levels_seen[-1]], "layers": sorted({p["layer"] for p in points}),
            "aggro": {"derived": derived, "activeType": dict(active), "sense": [{"sense": list(s[0]), "senseRange": list(s[1]), "points": n} for s, n in sense.items()],
                      "senseNames": [SENSE.get(s) for s in main_sense[0]],
                      "provenance": "reference-derived: raw Sapphire SenseInfo/activeType; meaning per Sapphire BNpc.cpp/Common.h at the pinned commit, not a TC file"},
            "respawn": {"popIntervalRaw": dict(interval), "unit": "assumed seconds (unit not stated by the reference)",
                        "nonpop": dict(nonpop), "provenance": "reference-derived"},
            "roam": {"wanderingRange": dict(wander), "provenance": "reference-derived (Sapphire treats 0 as immobile)"},
            "link": {"familyGroupRange": [list(k) + [n] for k, n in links.items()], "provenance": "reference-derived; all zero means no reference link data"},
            "subAreas": dict(sub_counts), "spots": dict(spot_counts),
            "nonUniform": mixed,
            "points": points,
            "placementSource": {"reference": "sapphire", "url": ref_prov["url"], "commit": ref_prov["commit"],
                                "sha256": ref_prov["sha256"], "retrieved": ref_prov["retrieved"], "licence": ref_prov["licence"],
                                "declaredClientVersion": "3.3 (reference README); TC 7.3 drift not proven absent",
                                "fieldProvenance": {"position": "reference-derived", "level": "reference-derived", "count": "reference-derived",
                                                    "aggro": "reference-derived", "respawn": "reference-derived (unit assumed)",
                                                    "subArea": "local-derived", "floor": "local-derived" if floors else "pending (no collision pack)"}},
            "identitySource": {"bnpcName": {"sheet": "BNpcName", "row": name_id, "column": 0},
                               "bnpcBase": {"sheet": "BNpcBase", "row": base_id, "modelCharaColumn": 3, "scaleColumn": 0},
                               "modelChara": {"sheet": "ModelChara", "row": model.get("modelChara"),
                                              "columns": {"model": 3, "sePack": 4, "type": 5, "base": 6, "variant": 7}},
                               "nativePaths": model.get("nativePaths"), "provenance": "local-sheet"},
            "model": {k: model.get(k) for k in ("modelType", "status", "scale")},
        }
        if model.get("modelChara") and cat in ("ambient", "fate", "quest"):
            s = sound_entry(model["modelChara"])
            row["soundStatus"] = sound_status(s)
        if not tc_name:
            row["issues"] = ["BNpcName row has no TC text"]
        group_rows.append(row)

    # ---- hunting log cross-check
    log_rows = []
    for rid, r in sorted(notes.rows.items()):
        zones = [r[f"Column{c}"] for c in (2, 3, 4)]
        locs = [r[f"Column{c}"] for c in (5, 6, 7)]
        for z, loc in zip(zones, locs):
            if z == zone_place and r["Column1"]:
                log_rows.append({"monsterNoteTarget": rid, "bnpcName": r["Column1"],
                                 "tcName": names.rows.get(r["Column1"], {}).get("Column0"),
                                 "location": loc, "locationName": places.rows.get(loc, {}).get("Column0", "")})
    ambient = [g for g in group_rows if g["category"] == "ambient"]
    ambient_names = {g["bnpcName"]["id"] for g in ambient}
    disagreements = []
    territory_places = {r["block"] for r in ranges} | {r["spot"] for r in ranges} | {zone_place}
    spot_block = {r["spot"]: r["block"] for r in ranges if r["spot"]}
    for row in log_rows:
        groups_for = [g for g in ambient if g["bnpcName"]["id"] == row["bnpcName"]]
        row["foundInReference"] = bool(groups_for)
        row["locationIsMapRangeOfThisTerritory"] = row["location"] in territory_places
        row["referenceSubAreas"], row["referenceSpots"] = Counter(), Counter()
        for g in groups_for:
            row["referenceSubAreas"].update(g["subAreas"])
            row["referenceSpots"].update(g["spots"])
        block = places.rows.get(spot_block.get(row["location"], 0), {}).get("Column0", "")
        if row["locationName"] in row["referenceSpots"]:
            row["agreement"] = "exact-spot"
        elif row["locationName"] in row["referenceSubAreas"] or (row["location"] == zone_place and row["foundInReference"]):
            row["agreement"] = "same-area"
        elif block and block in row["referenceSubAreas"]:
            row["agreement"] = f"same-area-as-spot ({row['locationName']} lies in {block}; no reference point inside the spot range)"
        else:
            row["agreement"] = "none"
        row["locationAgrees"] = row["agreement"] != "none"
        if not row["foundInReference"]:
            kind = ("hunting-log-monster-without-reference-spawn" if row["locationIsMapRangeOfThisTerritory"]
                    else "hunting-log-location-outside-this-territory (instance or other map)")
            disagreements.append({"kind": kind, **row})
        elif not row["locationAgrees"]:
            disagreements.append({"kind": "hunting-log-location-not-among-reference-sub-areas", **row})
        elif row["agreement"].startswith("same-area-as-spot"):
            spot_ranges = [r for r in ranges if r["spot"] == row["location"]]
            best = None
            for g in groups_for:
                for pt in g["points"]:
                    q = np.array(pt["position"] + [1.0])
                    for r in spot_ranges:
                        x, y, z, _ = q @ r["inverse"]
                        norm = math.hypot(x, z) if r["shape"].endswith("Cylinder") else max(abs(x), abs(z))
                        if best is None or norm < best[0]:
                            centre = np.linalg.inv(r["inverse"])[3, :3]
                            best = (norm, pt["instanceId"], round(float(math.dist(pt["position"], centre)), 1))
            row["nearestPointToSpot"] = None if best is None else {"boxNormalisedDistance": round(float(best[0]), 3),
                                                                    "instanceId": best[1], "metresToRangeCentre": best[2],
                                                                    "note": "1.0 = on the range boundary in its local unit shape (all points checked)"}
            disagreements.append({"kind": "hunting-log-spot-has-no-reference-point-inside (area agrees)", **row})
    extras = sorted({(g["bnpcName"]["id"], g["bnpcName"]["tcName"]) for g in ambient} - {(r["bnpcName"], r["tcName"]) for r in log_rows})
    for g in group_rows:
        if g.get("nonUniform"):
            disagreements.append({"kind": "group-not-uniform (derived aggro uses the majority; per-point raw values kept)",
                                  "groupId": g["groupId"], "tcName": g["bnpcName"]["tcName"], "values": g["nonUniform"]})
    for terr, lj in level_join.items():
        if lj["over0_1m"]:
            disagreements.append({"kind": "level-row-position-differs-from-reference", "territoryType": terr, "rows": lj["over0_1m"]})

    floor_summary = None
    if floors:
        pts = [p for g in group_rows for p in g["points"]]
        fails = [{"groupId": g["groupId"], "instanceId": p["instanceId"], "position": p["position"], **p["floor"]}
                 for g in group_rows for p in g["points"] if not p["floor"]["pass"]]
        floor_summary = {"pack": rel(pack), "packSha256": floors.sha256, "points": len(pts), "pass": len(pts) - len(fails),
                         "fail": fails, "rule": f"highest standable triangle (slope <= {SLOPE_LIMIT_DEG} deg, no 0x2000000, low5 != 0x11) at or below y+{FLOOR_TOLERANCE}, |gap| <= {FLOOR_TOLERANCE} m",
                         "notChecked": "reachability over the derived walk graph (needs Reimagined.Geometry PcbDerivedWalkGraph run)"}

    models = sorted(model_cache.values(), key=lambda m: m["modelChara"])
    sounds = {str(k): v for k, v in sorted(sound_cache.items())}
    generic = {k: timeline_sounds(k) for k in AUTO_ATTACK_KEYS}
    meta = {"schemaVersion": 1, "tool": TOOL_VERSION, "generated": date.today().isoformat(),
            "territory": {"territoryType": tid, "sharedTerritoryTypes": territory_ids, "bg": bg_dir, "bgName": bg_name,
                          "placeNameId": zone_place, "placeName": places.rows.get(zone_place, {}).get("Column0")},
            "placementReference": ref_prov, "localSheets": sheet_sources,
            "vfxeditorCommitForC042C053": VFXEDITOR_COMMIT}
    summary = {
        "ambientGroups": len(ambient), "ambientPoints": sum(g["count"] for g in ambient),
        "groupsByCategory": dict(Counter(g["category"] for g in group_rows)),
        "pointsByCategory": {c: sum(g["count"] for g in group_rows if g["category"] == c) for c in {g["category"] for g in group_rows}},
        "modelStatus": dict(Counter(m["status"] for m in models)),
        "huntingLog": {"rows": len(log_rows), "distinctMonsters": len({r["bnpcName"] for r in log_rows}),
                       "distinctFoundInReference": len({r["bnpcName"] for r in log_rows if r["foundInReference"]}),
                       "foundInReference": sum(r["foundInReference"] for r in log_rows),
                       "locationAgrees": sum(r["locationAgrees"] for r in log_rows),
                       "agreement": dict(Counter(r["agreement"].split(" (")[0] for r in log_rows))},
        "ambientNotInHuntingLog": [{"bnpcName": i, "tcName": n} for i, n in extras],
        "floor": "pending: no collision pack at " + rel(pack) if not floors else {k: floor_summary[k] for k in ("points", "pass", "packSha256")},
        "pointsWithSpot": sum(1 for g in group_rows for p in g["points"] if p.get("subArea", {}).get("spotName")),
        "pointsWithArea": sum(1 for g in group_rows for p in g["points"] if p.get("subArea")),
    }
    spawn_doc = {**meta, "summary": summary, "groups": group_rows, "models": models,
                 "notes": ["Ambient = LVD_BNPC_* layers. FATE, quest, guard and training-dummy groups are kept for completeness and must not be spawned as ambient.",
                           "Positions are FFXIV world coordinates (Y up), the same frame as the TC LGB and collision pack."]}
    evidence = {**meta, "summary": summary,
                "checks": {"layerJoin": {"layers": len(layer_join), "match": sum(l["match"] for l in layer_join), "rows": layer_join},
                           "localLayersWithoutReference": local_without_ref,
                           "levelType9Join": level_join, "huntingLog": log_rows, "floor": floor_summary or summary["floor"],
                           "subAreaSource": f"{len(ranges)} planmap MapRanges with PlaceName"},
                "disagreements": disagreements}
    sound_doc = {**meta, "method": SOUND_METHOD, "genericMonsterTimelines": generic, "perModel": sounds,
                 "perGroup": [{"groupId": g["groupId"], "tcName": g["bnpcName"]["tcName"], "modelChara": g["identitySource"]["modelChara"]["row"],
                               **g.get("soundStatus", {})} for g in group_rows if g["category"] == "ambient"]}
    write_json(out_dir / "spawns.json", spawn_doc)
    write_json(ev_dir / "spawns.json", evidence)
    write_json(ev_dir / "spawns-models.json", {**meta, "worklist": models})
    write_json(ev_dir / "spawns-sounds.json", sound_doc)
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    print("disagreements:", len(disagreements))
    return 0


SOUND_METHOD = {
    "monsterAttackAndSkill": [
        "Auto-attack: Action 7 has AnimationEnd -1; the monster variants are chara/action/battle/auto_attack{1,2,3}_mon_{a,b}.tmb and auto_attack_shot{1,2,3}_mon.tmb (ActionTimeline rows 121-129). They play the attacker's own cbbm_atk*/cbbm_sht* clip and C053 sound ids (bind 31): _mon_a sound 28 at frame 5 and 17 at frame 8; _mon_b 28 at 5 and 17 at 16; shot_mon only 17 at 12 (see genericMonsterTimelines for every variant). Which variant a BNpc uses is not in the client sheets.",
        "C053 sound ids are resolved against the attacker's SE bank sound/battle/mon/<ModelChara.SEPack>.scd. Proven locally: the bank file exists and the ids fall inside its sound-entry table. Not proven: that the client resolves C053 against this bank (the VFXEditor name is 'Voiceline').",
        "Skills: Action rows whose AnimationEnd key starts with mon_sp/m<model>/ are the model's skill family. Each end TMB (and nested C002 timelines) is decoded; C063 events give an SCD path + sound index, C012 AVFX may carry emitter sound strings, C053 ids use the SE bank. Which skills a field BNpc actually uses is server data and is not in the client.",
        "Death: the resident monster.pap embeds one TMB per clip; cbbm_ded carries a C053 sound id into the SE bank.",
    ],
    "monsterHitByPlayer": [
        "normal_hit/normal_hit.tmb (the hit timeline of most actions, including auto-attack Action 7) contains only C006 (fly text). It plays no sound.",
        "Impact sound is owned by the attacker's action: C063 events in the action end TMB timed at impact (e.g. Fire 141: SE_VFX_Magic_Fire_Lv1t.scd at frame 26; Fast Blade 9: SE_VFX_Wep_FastBlade_t.scd at frame 9) or in a dedicated hit TMB (Fire 141 fire_hit.tmb: SE_VFX_Magic_Fire_Lv1c2.scd at frame 0).",
        "The monster's own reaction clip (resident PAP cbba_add_dmg_f) carries no sound event. No local file links a damage cry of the struck monster to its SE bank; if the original plays one it is client code, unresolved.",
        "Player auto-attack (battle/auto_attack1.tmb) carries C053 bind 31 / sound 17 for the attacker; the bank a player character resolves it against is not established.",
        "Also checked, no hit or monster sound found: SE sheet (409 rows: event 351, voice 38, zingle 11, battle/etc 7, vfx 1; no sound/battle/mon bank, no hit SE), SEBattle (1 row: SE_Bt_Etc_underwater_launch), and all 399 WeaponTimeline TMBs (only C010 and C107 events, no C042/C053/C063).",
    ],
}


def sound_status(s: dict) -> dict:
    se = s["sePackBank"]
    families = s.get("skillCandidates", {}).get("families", [])
    c063 = []

    def walk(t):
        for e in t.get("c063", []):
            c063.append(e)
        for n in t.get("nested", []):
            walk(n)
    for f in families:
        walk(f["end"])
        if "hit" in f:
            walk(f["hit"])
    resolved = [e for e in c063 if e["inIndex"]]
    return {"seBank": se["path"], "seBankInIndex": se["inIndex"],
            "seBankSoundEntries": (se["scd"] or {}).get("soundEntryCount"),
            "deathVoice": sorted({f'{d["clip"]}:{d["soundId"]}' for d in s.get("deathVoice", [])}),
            "autoAttackC053": "generic ids 28/17 into seBank (variant selection unknown)" if se["inIndex"] else "seBank missing",
            "skillFamilies": len(families), "skillC063": len(c063), "skillC063InIndex": len(resolved),
            "skillScds": sorted({e["path"] for e in resolved}),
            "unresolvedSkillScds": sorted({e["path"] for e in c063 if not e["inIndex"]})}


if __name__ == "__main__":
    raise SystemExit(main())
