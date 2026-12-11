"""Write data/territories/npcs/<bg>.appearance.json: placement instance id -> converted appearance asset (client needs no sheet access).

Reads the output of tools/engine_route/prepare_territory_npcs.py (state/conversion-cache/town-npcs/<hash>/npc.scn + npc.json,
status*.json) and data/territories/npcs/<bg>.json.  Scope = the same tiers as the converter.
Run: python -I -X utf8 tools/territory/npcs/build_appearance_manifest.py
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/engine_route"))
ARGV = sys.argv[:]
sys.argv = sys.argv[:1]
import prepare_territory_npcs as T  # noqa: E402

OUT = ROOT / "data/territories/npcs"
CACHE = ROOT / "state/conversion-cache"
STORE = T.OUT


NONHUMAN = STORE / "_nonhuman"


def weapon_info(rec, recipe):
    """weaponAttach / weaponGap for the manifest from npc.json (npc_manifest + recipe attachments)."""
    gap = rec.get("weapon_gap")
    attach = (recipe.get("attachments") or [])
    out = {"attach": None, "gap": None}
    if attach:
        a = attach[0]
        out["attach"] = {"entry": a["entry"], "bone": a["bone"], "family": rec.get("weapon_family"), "nativePath": a["native_path"],
                         "evidence": T.P.Source.WEAPON_EVIDENCE.get(rec.get("weapon_family"), "inferred")}
    if gap:
        reason = "hidden-by-design" if "hidden in" in gap else "unresolved"
        out["gap"] = {"kind": reason, "detail": gap}
    return out


def main():
    bgs = None
    if "--bgs" in ARGV:
        bgs = ARGV[ARGV.index("--bgs") + 1].split(",")
    if bgs:
        d = T.docs(bgs)
        tr = T.tiers_new(d)
    else:
        d = T.docs()
        tr = T.tiers(d)
    poses = T.pose_timelines(d)
    nonhuman = json.loads((NONHUMAN / "index.json").read_text("utf-8")) if (NONHUMAN / "index.json").exists() else {}
    tier_of = {(bg, n["instanceId"]): t for t, v in tr.items() for bg, n in v}
    base_sheet = T.S.read("ENpcBase", {n["baseId"] for _, n in sum(tr.values(), [])}).rows
    eq_sheet = T.S.read("NpcEquip", {r["NpcEquip"] for r in base_sheet.values() if r["NpcEquip"]}).rows
    status = {}
    for f in STORE.glob("status*.json"):
        status.update(json.loads(f.read_text("utf-8")))
    summary = {}
    for bg in (bgs or T.BGS):
        apps, placements = {}, []
        for (b, iid), tier in sorted(tier_of.items()):
            if b != bg:
                continue
            n = next(x for x in d[bg]["npcs"] if x["instanceId"] == iid)
            bi = d[bg]["bases"][str(n["baseId"])]
            a = bi["appearance"]
            row = base_sheet[n["baseId"]]
            via = row["NpcEquip"] != 0 and row["ModelBody"] == 0 and row["ModelLegs"] == 0
            er = eq_sheet.get(row["NpcEquip"], {}) if via else row
            idle_tl = poses.get(n["baseId"])
            key = T.appearance_key(row, {k: v for k, v in er.items() if k.startswith(("Model", "Dye"))}, idle_tl)
            chair = n["behaviorHints"].get("chairMarkerWithin0_8m")
            if idle_tl:
                pose, note = idle_tl, f"clip resolved from the ENpcBase Behavior rows (ActionTimeline {idle_tl}); played under the clip name idle"
            elif chair:
                pose, note = "standing", f"chair marker {chair['layer']} within {chair['distance']} m, but no Behavior/ActionTimeline row of this ENpcBase names a sit clip: standing, unresolved"
            else:
                pose, note = "standing", "standing idle (bt_common resident idle); no Behavior row names a sit/lean/ground/lie/doze timeline"
            entry = {"instanceId": iid, "baseId": n["baseId"], "name": n["name"], "title": n["title"], "tier": tier, "layerClass": n["layerClass"],
                     "layer": n["layer"], "layerSets": n["layerSets"], "position": n["position"], "yaw": n["yaw"], "scale": n["scale"],
                     "functions": n["functions"], "role": n["role"], "levelRow": n["levelRow"]["row"] if n["levelRow"] else None,
                     "behaviorHints": n["behaviorHints"], "popConditions": n["popConditions"],
                     "pose": pose, "poseNote": note, "modelKind": a["modelKind"], "appearance": None, "skipReason": None}
            scene = STORE / key / "npc.scn"
            if a["modelKind"] in ("monster", "demihuman"):
                nh = nonhuman.get(str(n["baseId"]))
                if nh and nh.get("scene") and Path(nh["scene"]).exists():
                    nkey = nh["label"]
                    entry["appearance"] = nkey
                    entry["pose"] = "standing"
                    entry["poseNote"] = f"standing idle clip {nh['idleClip']} (route: territory-monsters {nh['kind']} converter)"
                    if nkey not in apps:
                        apps[nkey] = {"scene": f"town-npcs/_nonhuman/{nh['label']}/enemy.scn", "root": "state/conversion-cache", "route": f"territory-monsters/{nh['kind']}",
                                      "modelChara": nh["modelChara"], "heightScale": 1.0, "clip": nh["idleClip"],
                                      "idle": f"clip '{nh['idleClip']}' (native take name; the scene has no clip named idle)", "slots": nh.get("slots"),
                                      "weaponGap": None, "skeletonGaps": None, "externalTextures": 0}
                else:
                    entry["skipReason"] = f"modelKind {a['modelKind']}: not converted (see _nonhuman/index.json)"
            elif a["modelKind"] != "human" or not a["complete"]:
                entry["skipReason"] = f"modelKind {a['modelKind']}, complete={a['complete']}, missing={a['missing']}"
            elif scene.exists():
                entry["appearance"] = key
                if key not in apps:
                    recipe = json.loads((STORE / key / "npc.json").read_text("utf-8"))
                    rec = recipe["npc_manifest"]
                    ev = json.loads((STORE / key / "npc-build.json").read_text("utf-8"))
                    wi = weapon_info(rec, recipe)
                    gaps = rec.get("skeleton_gaps") or []
                    apps[key] = {"scene": f"town-npcs/{key}/npc.scn", "recipe": f"town-npcs/{key}/npc.json", "root": "state/conversion-cache",
                                 "heightScale": status.get(key, {}).get("heightScale"), "raceModel": rec["race_model"], "clip": "idle",
                                 "idle": "clip 'idle' (" + (f"pose {idle_tl}" if idle_tl else "standing") + ")", "pose": pose,
                                 "bones": ev["manifest"].get("bone_count") if isinstance(ev.get("manifest"), dict) else None,
                                 "weaponAttach": wi["attach"], "weaponGap": wi["gap"],
                                 "skeletonGaps": gaps or None, "partCount": len(rec["native_model_paths"]),
                                 "externalTextures": ev.get("external_textures", 0), "sceneBytes": scene.stat().st_size}
            else:
                entry["skipReason"] = "not converted (see state/conversion-cache/town-npcs/status*.json)"
            placements.append(entry)
        doc = {"tool": "territory-npc-appearance/2026-12-05.2", "bg": bg, "territoryId": d[bg]["territoryId"],
               "assetRoot": "state/conversion-cache",
               "format": "appearances[key] -> {scene (path under assetRoot; instantiate; metas animation_player_path and skeleton_path; play clip named appearances[key].clip), heightScale: uniform scale of the actor; weaponAttach/weaponGap; externalTextures: textures referenced from state/conversion-cache/towns/npc-assets/textures by absolute path}; placements[]: instanceId -> appearance key, position (world metres, feet), yaw (radians about Y, same as Level.Yaw), scale; final scale = heightScale * placement.scale; appearance null = do not draw (skipReason)",
               "appearances": apps, "placements": placements}
        (OUT / f"{bg}.appearance.json").write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        summary[bg] = {"placements": len(placements), "withAppearance": sum(1 for p in placements if p["appearance"]), "distinctAppearances": len(apps),
                       "skipped": sum(1 for p in placements if p["skipReason"]),
                       "nonHuman": sum(1 for p in placements if p["modelKind"] in ("monster", "demihuman") and p["appearance"]),
                       "posed": sum(1 for p in placements if p["pose"] != "standing")}
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
