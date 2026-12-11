"""Convert the appearance of standing NPCs of Ul'dah/Thanalan through prepare_town_npcs.build() (WP04 conversion half).

Selection comes from data/territories/npcs/<bg>.json (tools/territory/npcs/build_npcs.py).  One actor scene is built per
distinct appearance (sha256 of the customize + equipment rows, names/ids excluded) under
state/conversion-cache/town-npcs/<hash>/ ; model parts live in the existing content-addressed store of prepare_town_npcs
(state/conversion-cache/towns/npc-assets/parts|rigs|weapons), never rewritten when present.
Writes data/territories/npcs/<bg>.appearance.json (placement instance id -> asset) and state/.../town-npcs/status.json.
Run: python -I -X utf8 tools/engine_route/prepare_territory_npcs.py --tier 1 [--limit N] [--only BASEID]
"""
import argparse, hashlib, json, os, re, sys, traceback
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(PROJECT / "tools/territory/transport"))
import _sheets as S                       # noqa: E402
import prepare_town_npcs as P             # noqa: E402

S.SRC = PROJECT / "tools/territory/npcs/schemas_src"
S.EXPANDED = PROJECT / "tools/territory/npcs/schemas_expanded"
_prepare = S.prepare
def _prepare_once(sheet):          # parallel shards must not rewrite the expanded yml while another shard reads it
    if not (S.EXPANDED / f"{sheet}.yml").exists():
        return _prepare(sheet)
    return S.EXPANDED
S.prepare = _prepare_once
NPCS = PROJECT / "data/territories/npcs"
OUT = PROJECT / "state/conversion-cache/town-npcs"
BGS = ("w1t1", "w1t2", "w1f1", "w1f2")
SKIP_CLASSES = {"festival", "test", "opening-only", "temporary"}
# phase 2 (2026-12-05): further packs, main-story order; selected with --bgs (tiers_new below)
EXTRA_BGS = ("w1e4", "s1t1", "s1t2", "f1t1", "f1t2", "s1f4", "f1f1", "w1e6", "w1f3", "w1f4", "f1f2", "f1f3", "s1f5", "f1f4", "s1f2", "s1f3", "r1f1", "l1f1", "w1f5", "s1f1")
TOWN_PACKS = {"s1t1", "s1t2", "f1t1", "f1t2"}   # small packs whose quest-layer named NPCs are converted too (tier 3)


def docs(bgs=None):
    return {bg: json.loads((NPCS / f"{bg}.json").read_text("utf-8")) for bg in (bgs or BGS)}


def chain_npcs():
    """ENpc base ids that issue or receive any main-scenario quest of any of the three routes (data/story/msq/chain.json)."""
    c = json.loads((PROJECT / "data/story/msq/chain.json").read_text("utf-8"))
    return {q[k]["id"] for q in c["quests"] for k in ("issuer", "target") if q[k]}


def tiers_new(d):
    """Phase 2 scope, per pack (placements of base layers only: festival, test, opening-only and temporary are never converted).
    tier 1: any main-scenario issuer/target NPC of any route, every service-role NPC, every named generic-layer NPC;
    tier 2: the remaining generic-layer placements (crowd and unnamed actors);
    tier 3: in the small town/interior packs (TOWN_PACKS) the remaining named quest-layer NPCs; fields leave them out (they only stand there during their quest)."""
    chain = chain_npcs()
    t = {1: [], 2: [], 3: []}
    for bg, doc in d.items():
        for n in doc["npcs"]:
            if n["layerClass"] in SKIP_CLASSES:
                continue
            gen = n["layerClass"] == "generic"
            if n["baseId"] in chain or n["role"] == "service" or (gen and n["name"]):
                t[1].append((bg, n))
            elif gen:
                t[2].append((bg, n))
            elif bg in TOWN_PACKS and n["name"]:
                t[3].append((bg, n))
    return t


def first_chain(n=60):
    c = json.loads((PROJECT / "data/story/msq/chain.json").read_text("utf-8"))
    ids = c["routes"]["uldah"][:n]
    q = {x["id"]: x for x in c["quests"]}
    out = set()
    for i in ids:
        for k in ("issuer", "target"):
            if q[i][k]:
                out.add(q[i][k]["id"])
    return out


def tiers(d):
    """tier 1: w1t1 generic named-or-service + stations + first-60 chain NPCs (130/131/140/141, base layers);
    tier 2: remaining w1t1 generic; tier 3: w1t2 generic.  Returns {tier: [(bg, placement)]}."""
    chain = first_chain()
    stations = {1001353, 1001310, 1004417, 1001978, 1001637}
    t = {1: [], 2: [], 3: []}
    for bg, doc in d.items():
        for n in doc["npcs"]:
            if n["layerClass"] in SKIP_CLASSES:
                continue
            gen = n["layerClass"] == "generic"
            wanted_1 = (n["baseId"] in stations or n["baseId"] in chain) or (bg == "w1t1" and gen and (n["name"] or n["role"] == "service"))
            if wanted_1:
                t[1].append((bg, n))
            elif bg == "w1t1" and gen:
                t[2].append((bg, n))
            elif bg == "w1t2" and gen:
                t[3].append((bg, n))
    return t


POSE_WORDS = re.compile(r"(^|[/_])(sit|chair|ground|lean|doze|lie|rest|kneel|sleep)", re.I)


def pose_timelines(d):
    """ENpcBase id -> ActionTimeline key, only where the Behavior rows of that ENpcBase name a sit/lean/ground/lie/doze timeline.
    Behavior columns 2 and 5 carry ActionTimeline row ids (checked: the ids resolve to emote/ and event_base/ keys)."""
    sys.path.insert(0, str(PROJECT / "tools/job_audit"))
    from local_excel import read_sheet
    at = read_sheet(S.EXD, "ActionTimeline", None).rows
    out = {}
    for doc in d.values():
        for bid, b in doc["bases"].items():
            for row in (b["behavior"]["behaviorRows"] or []):
                for col in ("Column2", "Column5"):
                    key = (at.get(row[col]) or {}).get("Column0") if row[col] else None
                    if key and POSE_WORDS.search(key):
                        out.setdefault(int(bid), key)
    return out


def resident_rows(base_ids):
    b = S.read("ENpcBase", base_ids).rows
    eq = S.read("NpcEquip", {r["NpcEquip"] for r in b.values() if r["NpcEquip"]}).rows
    res = S.read("ENpcResident", base_ids).rows
    return b, eq, res


def appearance_key(base, equip, idle_timeline=None):
    keys = ("Race", "Gender", "BodyType", "Height", "Tribe", "Face", "HairStyle", "HairHighlight", "SkinColor", "EyeHeterochromia", "HairColor",
            "HairHighlightColor", "FacialFeature", "FacialFeatureColor", "Eyebrows", "EyeColor", "EyeShape", "Nose", "Jaw", "Mouth", "LipColor",
            "BustOrTone1", "ExtraFeature1", "ExtraFeature2OrBust", "FacePaint", "FacePaintColor", "Scale")
    blob = json.dumps([[base[k] for k in keys], sorted(equip.items())] + ([idle_timeline] if idle_timeline else []), sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bgs", help="comma list of phase-2 packs (EXTRA_BGS); uses tiers_new")
    ap.add_argument("--tier", type=int, action="append")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--only", type=int, action="append")
    ap.add_argument("--force", action="store_true", help="rebuild appearances whose scene already exists (new converter output)")
    ap.add_argument("--shared-textures", action="store_true", help="reference textures from the shared store instead of embedding them")
    ap.add_argument("--only-weapon-gap", action="store_true", help="with --force: only rebuild appearances whose npc.json recorded a weapon gap or failed earlier")
    ap.add_argument("--only-empty-slots", action="store_true", help="with --force: only rebuild appearances with an unset Body/Hands/Legs/Feet slot (phase 2 bare-body fix)")
    ap.add_argument("--shard", default="0/1", help="i/n: process every n-th distinct appearance (own status file)")
    ap.add_argument("--sqpack", default="D:/Download/FINAL FANTASY XIV TC/game/sqpack", type=Path)
    a = ap.parse_args()
    if a.bgs:
        d = docs(a.bgs.split(","))
        tr = tiers_new(d)
    else:
        d = docs()
        tr = tiers(d)
    todo = [x for t in (a.tier or [1, 2, 3]) for x in tr[t]]
    if a.only:
        todo = [x for x in todo if x[1]["baseId"] in a.only]
    ids = {n["baseId"] for _, n in todo}
    base, equip_rows, res = resident_rows(ids)
    poses = pose_timelines(d)
    src = P.Source(a.sqpack)
    cmp_data = src.read("chara/xls/charamake/human.cmp")
    if not P.PALETTE.exists() or P.PALETTE.read_bytes() != cmp_data:
        P.PALETTE.parent.mkdir(parents=True, exist_ok=True)
        tmp = P.PALETTE.with_suffix(f".{os.getpid()}.tmp"); tmp.write_bytes(cmp_data); tmp.replace(P.PALETTE)
    si, sn = map(int, a.shard.split("/"))
    status_path = OUT / ("status.json" if sn == 1 else f"status-{si}of{sn}.json")
    status = json.loads(status_path.read_text("utf-8")) if status_path.exists() else {}
    seen = {}
    forced = set()
    built = 0
    for bg, n in todo:
        bid = n["baseId"]
        b = base[bid]
        app = d[bg]["bases"][str(bid)]["appearance"]
        if app["modelKind"] != "human" or not app["complete"]:
            status[f"base:{bid}"] = {"status": "skipped", "reason": f"modelKind {app['modelKind']} complete={app['complete']} {app['missing']}"}
            continue
        via = b["NpcEquip"] != 0 and b["ModelBody"] == 0 and b["ModelLegs"] == 0
        eqrow = equip_rows.get(b["NpcEquip"], {}) if via else b
        equip = {k: v for k, v in eqrow.items() if k.startswith(("Model", "Dye"))}
        idle_tl = poses.get(bid)
        key = appearance_key(b, equip, idle_tl)
        seen[bid] = key
        if int(key, 16) % sn != si:
            continue
        directory = OUT / key
        if (directory / "npc.scn").exists() and not a.force:
            status[key] = status.get(key, {"status": "reused"}); continue
        if a.force and a.only_weapon_gap and (directory / "npc.json").exists():
            old = json.loads((directory / "npc.json").read_text("utf-8")).get("npc_manifest", {})
            if not old.get("weapon_gap"):
                continue
        if a.force and a.only_empty_slots and not any(equip.get("Model" + f) == 0 for f in ("Body", "Hands", "Legs", "Feet")):
            continue
        if a.force and key in forced:
            continue
        forced.add(key)
        if a.limit is not None and built >= a.limit:
            continue
        resident = {"baseId": bid, "residentName": res[bid]["Singular"], "title": res[bid]["Title"],
                    "base": {k: v for k, v in b.items() if not k.startswith("ENpcData")},
                    "equipment": equip, "equipmentSource": f"NpcEquip/{b['NpcEquip']}" if via else f"ENpcBase/{bid}"}
        if idle_tl:
            resident["idleTimeline"] = idle_tl
        print(f"build {key} ENpcBase/{bid} {res[bid]['Singular']}", flush=True)
        try:
            r = P.build(src, "town-npcs", "npc", resident, actor_directory=directory,
                        actor_options={"shared_textures": str(P.CACHE / "textures")} if a.shared_textures else None)
            status[key] = {"status": "built", "firstBase": bid, "scene": str(directory / "npc.scn"), "heightScale": r["heightScale"], "bytes": r["sceneBytes"]}
        except Exception as e:  # noqa: BLE001
            status[key] = {"status": "failed", "firstBase": bid, "reason": f"{type(e).__name__}: {str(e)[:300]}"}
            traceback.print_exc()
        built += 1
        P.write_json(status_path, status)
    P.write_json(status_path, status)
    print("built", built)


if __name__ == "__main__":
    main()
