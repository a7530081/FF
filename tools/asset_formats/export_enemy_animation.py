"""Export verified monster PAP clips with the existing XAT one-animation evaluator.

Reads only selected archive entries. Resolves action clips through native TMB
C010 names and validates those names against the exact native PAP container.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sqlite3
import subprocess
import sys
import zipfile
import zlib

from inspect_native import animation, skeleton
from native_vfx import tmb
from export_native_clip import export

PROJECT = Path(__file__).resolve().parents[2]
WORKSPACE = PROJECT.parents[1]

BUILDER = r'''extends SceneTree
const Native = preload("res://NativeActorBuilder.gd")
func _initialize() -> void:
    call_deferred("build_enemy")
func build_enemy() -> void:
    var args := OS.get_cmdline_user_args()
    var config: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
    var idle := str(config.get("idle","cbbm_id0"))
    var rig := Native.import_fbx(config["clips"][idle])
    if rig == null:
        quit(2)
        return
    var enemy := Node3D.new()
    enemy.name = "NativeEnemy"
    root.add_child(enemy)
    rig.name = "Rig"
    enemy.add_child(rig)
    var skeleton: Skeleton3D = rig.find_children("*", "Skeleton3D")[0]
    var player: AnimationPlayer = rig.find_children("*", "AnimationPlayer")[0]
    var attached := Native.attach_part(config["part"], skeleton, enemy)
    if attached.has("error"):
        push_error(str(attached))
        quit(3)
        return
    for library in player.get_animation_library_list():
        player.remove_animation_library(library)
    var library := AnimationLibrary.new()
    var reports := {}
    for name in config["clips"]:
        var source := Native.import_fbx(config["clips"][name])
        var source_player: AnimationPlayer = source.find_children("*", "AnimationPlayer")[0]
        var clip: Animation = source_player.get_animation(source_player.get_animation_list()[0]).duplicate(true)
        var final_key := 0.0
        for track in clip.get_track_count():
            for key in clip.track_get_key_count(track):
                final_key = maxf(final_key, clip.track_get_key_time(track, key))
        clip.length = maxf(clip.length, final_key)
        clip.loop_mode = Animation.LOOP_LINEAR if name in config.get("loops",[idle]) else Animation.LOOP_NONE
        library.add_animation(name, clip)
        reports[name] = {"duration": clip.length, "tracks": clip.get_track_count(), "final_key": final_key, "source_fbx": config["clips"][name]}
        source.free()
    player.add_animation_library("", library)
    player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    for name in reports:
        player.play(name)
        player.seek(0.0, true)
        player.advance(0.0)
        skeleton.force_update_all_bone_transforms()
        var before := []
        for bone in skeleton.get_bone_count():
            before.append(skeleton.get_bone_pose(bone))
        player.seek(float(reports[name]["duration"]) * 0.45, true)
        player.advance(0.0)
        skeleton.force_update_all_bone_transforms()
        var changed := 0
        for bone in skeleton.get_bone_count():
            var now := skeleton.get_bone_pose(bone)
            if not now.is_equal_approx(before[bone]):
                changed += 1
        reports[name]["changed_bones_at_45pct"] = changed
    player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_IDLE
    player.play(idle)
    player.seek(0.0, true)
    enemy.set_meta("animation_player_path", enemy.get_path_to(player))
    enemy.set_meta("skeleton_path", enemy.get_path_to(skeleton))
    enemy.set_meta("native_asset_manifest", {"source_config": args[0], "parts": [attached], "clips": reports,
        "bone_count": skeleton.get_bone_count(), "native_shader_complete": false})
    for child in enemy.find_children("*", "Node", true, false):
        child.owner = enemy
    var packed := PackedScene.new()
    var status := packed.pack(enemy)
    if status == OK:
        status = ResourceSaver.save(packed, config["output"], ResourceSaver.FLAG_COMPRESS)
    var report := {"status": status, "scene": config["output"], "native_model": config["nativeModel"],
        "bone_count": skeleton.get_bone_count(), "mesh_binding": attached, "clips": reports,
        "scope": "Actual original native skeleton, PAP evaluated by XAT, mapped weighted mesh. Bone motion verified; final visual parity and gameplay hit timing not established."}
    var sockets := []
    for index in skeleton.get_bone_count():
        var bone_name := str(skeleton.get_bone_name(index))
        if bone_name.contains("nori") or bone_name.contains("ride") or bone_name.contains("mount"):
            sockets.append(bone_name)
    report["ridingSockets"] = sockets
    FileAccess.open(config["evidence"], FileAccess.WRITE).store_string(JSON.stringify(report, "  "))
    print(JSON.stringify(report))
    quit(0 if status == OK else 4)
'''


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-export", action="store_true")
    args = parser.parse_args()
    cache = PROJECT / "state/conversion-cache/enemies"
    raw = cache / "animated-source"
    evidence = PROJECT / "evidence/enemy-motion"
    raw.mkdir(parents=True, exist_ok=True)
    evidence.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect("file:" + (PROJECT / "state/assets.sqlite").resolve().as_posix() + "?mode=ro", uri=True)
    archives = {}
    sources = {}

    def extract(native):
        if native in sources:
            return Path(sources[native]["path"])
        key = f"{zlib.crc32(native.lower().encode()) ^ 0xffffffff:08x}"
        rows = db.execute("SELECT assets.id,archives.path,assets.member FROM assets JOIN archives ON assets.archive_id=archives.id WHERE path_hash=?", (key,)).fetchall()
        if len(rows) != 1:
            raise ValueError(f"Expected one native asset: {native}: {len(rows)}")
        identifier, archive, member = rows[0]
        if archive not in archives:
            archives[archive] = zipfile.ZipFile(archive)
        data = archives[archive].read(member)
        out = raw / (hashlib.sha256(native.encode()).hexdigest()[:10] + "-" + Path(native).name)
        if not out.exists() or out.read_bytes() != data:
            out.write_bytes(data)
        sources[native] = {"catalogAssetId": identifier, "path": str(out), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(), "archive": archive, "member": member}
        return out

    xat = WORKSPACE / "work/asset_formats/XAT/XATHavokInterop.exe"
    families = {"m0005": {"actions": {"acid-mist": "mon_sp/m0005/mon_sp001"}},
                "m0001": {"actions": {"silkscreen": "mon_sp/m0001/mon_sp007",
                    "realm-shaker": "mon_sp/m0001/mon_sp005", "sticky-web-pod": "mon_sp/m0001/mon_sp006",
                    "tail-poison-circle": "mon_sp/m0001/mon_sp008"}}}
    for model, family in families.items():
        skeleton_native = f"chara/monster/{model}/skeleton/base/b0001/skl_{model}b0001.sklb"
        skeleton_source = extract(skeleton_native)
        metadata = skeleton(skeleton_source.read_bytes())
        skeleton_hkt = raw / (model + "-skeleton.hkt")
        skeleton_hkt.write_bytes(skeleton_source.read_bytes()[metadata["havok_offset"]:])
        family["skeleton"] = {"nativePath": skeleton_native, **metadata}
        resident_native = f"chara/monster/{model}/animation/a0001/bt_common/resident/monster.pap"
        resident = extract(resident_native)
        resident_metadata = animation(resident.read_bytes())
        selected = [("cbbm_id0", resident_native, None), ("cbbm_atk1", resident_native, None),
            ("cbbm_ded", resident_native, None), ("cbbm_dedpose", resident_native, None)]
        family["animations"] = {"idle": "cbbm_id0", "death": "cbbm_ded", "attacks": {}}
        for attack, key in family["actions"].items():
            timeline_native = "chara/action/" + key + ".tmb"
            timeline = tmb(extract(timeline_native).read_bytes())
            names = [entry["path"] for entry in timeline["entries"] if entry["tag"] == "C010"]
            if len(names) != 1:
                raise ValueError("Expected one exact C010 animation name: " + timeline_native)
            pap_native = f"chara/monster/{model}/animation/a0001/bt_common/{key}.pap"
            selected.append((names[0], pap_native, {"nativeTimeline": timeline_native, "decodedTimeline": timeline}))
            family["animations"]["attacks"][attack] = {"release": names[0]}
        family["clips"] = {}
        family["bindings"] = []
        for name, pap_native, binding in selected:
            source = extract(pap_native)
            data = source.read_bytes()
            pap_metadata = animation(data)
            matches = [row for row in pap_metadata["animations"] if row["name"] == name]
            if len(matches) != 1:
                raise ValueError("Exact native clip missing or ambiguous: " + name)
            hkt = raw / (model + "-" + source.stem + ".hkt")
            hkt.write_bytes(data[pap_metadata["havok_offset"]:pap_metadata["tmb_offset"]])
            fbx = raw / (model + "-" + name + ".fbx")
            previous = json.loads(fbx.with_suffix('.export.json').read_text('utf-8')) if fbx.with_suffix('.export.json').exists() else {}
            if not args.skip_export or not fbx.exists() or previous.get('source_sha256') != hashlib.sha256(hkt.read_bytes()).hexdigest() or previous.get('output_sha256') != hashlib.sha256(fbx.read_bytes()).hexdigest():
                export(xat, hkt, skeleton_hkt, matches[0]["havok_index"], fbx)
            family["clips"][name] = str(fbx)
            family["bindings"].append({"clip": name, "nativePap": pap_native, "papMetadata": pap_metadata,
                "havokIndex": matches[0]["havok_index"], "timelineBinding": binding,
                "meaning": "Exact native resident entry" if binding is None else "Exact native TMB C010→PAP name match"})
            print(model, name, "exported", flush=True)
    (evidence / "source-bindings.json").write_text(json.dumps({"families": families, "sources": sources,
        "pathRuleReference": "Pinned VFXEditor ActionRowPap.ToPap: IDMode1 uses bt_common/{ActionTimeline.Key}.pap; native C010 name independently matched."}, indent=2), "utf-8")
    script = raw / "build_enemy.gd"
    script.write_text(BUILDER, "utf-8")
    lookup_path = cache / "model-lookup.json"
    lookup = json.loads(lookup_path.read_text("utf-8"))
    godot = WORKSPACE / "work/engine_route/godot/Godot_v4.7.2-stable_win64_console.exe"
    project = PROJECT / "tools/engine_route/NativeActor"
    for key, entry in lookup.items():
        model = "m0005" if "/m0005/" in key else "m0001"
        family = families[model]
        target = cache / ("animated-" + Path(entry["model"]).parent.name)
        target.mkdir(parents=True, exist_ok=True)
        config = {"clips": family["clips"], "part": {"model": entry["model"],
            "skin": str(Path(entry["model"]).parent / "skin-data.json")},
            "output": str(target / "enemy.scn"), "nativeModel": entry["nativePath"],
            "evidence": str(evidence / (target.name + ".json"))}
        config_path = target / "config.json"
        config_path.write_text(json.dumps(config, indent=2), "utf-8")
        result = subprocess.run([str(godot), "--headless", "--path", str(project), "--script", str(script), "--", str(config_path)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=subprocess.CREATE_NO_WINDOW, timeout=120)
        (target / "build.log").write_text(result.stdout + result.stderr, "utf-8")
        if result.returncode:
            raise RuntimeError("Enemy scene failed: " + result.stdout + result.stderr)
        report = json.loads(Path(config["evidence"]).read_text("utf-8"))
        if report["status"] != 0 or any(row["changed_bones_at_45pct"] == 0 for name, row in report["clips"].items() if name != "cbbm_dedpose"):
            raise ValueError("No verified bone motion in enemy scene: " + str(report))
        report['sceneSha256'] = hashlib.sha256(Path(config['output']).read_bytes()).hexdigest()
        report['sourceInputs'] = {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in
            [Path(entry['model']), Path(entry['model']).with_suffix('.bin'), Path(config['part']['skin'])]}
        report['staticNativePose'] = 'cbbm_dedpose is a terminal native pose; zero motion is expected and is not presented as an animated clip.'
        Path(config['evidence']).write_text(json.dumps(report, indent=2), 'utf-8')
        entry["animatedScene"] = config["output"]
        entry["animations"] = family["animations"]
        entry["animationEvidence"] = config["evidence"]
        entry["animatedSceneSha256"] = report['sceneSha256']
        entry["status"] = "converted-native-animation"
        print("scene", config["output"], report["bone_count"], flush=True)
    lookup_path.write_text(json.dumps(lookup, indent=2), "utf-8")
    for archive in archives.values():
        archive.close()
    db.close()
    print(json.dumps({"scenes": len(lookup), "families": len(families), "nativeSources": len(sources),
        "scope": "Headless skeleton palette and native bone motion checks only; rendered/client validation pending."}))


if __name__ == "__main__":
    main()
