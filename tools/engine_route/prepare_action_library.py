"""Build the shared Action -> ActionTimeline/TMB -> AVFX/SCD presentation library.

Every Action row that the playable catalog or an encounter configuration names is resolved through the
installed TC sheets with targeted single-file reads. Nothing is scanned. Rows that do not resolve are
listed in presentation.json (unresolvedActions / failedDependencies) and stay without presentation.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from prepare_mounts import BRIDGE, DOTNET, PROJECT, SQPACK, TABLES

DEST = PROJECT/"state/conversion-cache/vfx/actions"
# Enemy presentation ids whose Action row was audited earlier (docs/totorak-enemy-presentation-audit.md,
# state/conversion-cache/enemies/animated-effects/enemy-effects.json, tools/engine_route/audit_sastasha.py).
ENEMY_ROWS = {"acid-mist": 364, "charged-whisker": 351, "water-cannon": 555, "hydroball": 556}


def catalog_actions():
    rows = {}
    for path in sorted((PROJECT/"data/jobs").glob("*.json")):
        data = json.loads(path.read_text("utf-8"))
        for ability in data.get("abilities", []) if isinstance(data.get("abilities"), list) else []:
            for row in ability.get("sourceActionIds", []):
                rows.setdefault(int(row), []).append({"ability": ability["id"], "jobs": ability.get("jobIds", []), "file": path.name})
    return rows


def encounter_actions():
    rows, rigs, attacks = {}, {}, {}

    def walk(node, origin):
        if isinstance(node, dict):
            model = node.get("nativeModelPath")
            if isinstance(model, str) and model.startswith(("chara/monster/", "chara/demihuman/")):
                rigs[model.split("/")[2]] = model.split("/")[1]
            for attack in node.get("attacks", []) if isinstance(node.get("attacks"), list) else []:
                if not isinstance(attack, dict): continue
                name = str(attack.get("id", ""))
                row = attack.get("sourceActionId")
                found = re.fullmatch(r".*-action\.(\d+)", name)
                if not row and found: row = int(found.group(1))
                if not row: row = ENEMY_ROWS.get(str(attack.get("presentationId") or name))
                attacks.setdefault(name, {"presentationId": attack.get("presentationId"), "sourceActionId": row,
                    "enemies": []})["enemies"].append({"enemy": node.get("id"), "config": origin})
                if row: rows.setdefault(int(row), []).append({"attack": name, "enemy": node.get("id"), "config": origin,
                    "rig": model.split("/")[2] if isinstance(model, str) and model.startswith(("chara/monster/", "chara/demihuman/")) else None})
            for value in node.values(): walk(value, origin)
        elif isinstance(node, list):
            for value in node: walk(value, origin)

    for path in sorted((PROJECT/"config").rglob("*.json")):
        walk(json.loads(path.read_text("utf-8")), path.relative_to(PROJECT).as_posix())
    return rows, rigs, attacks


def weapon_ends():
    """Effect points (MDL element ids on n_hara) of every weapon model the catalog can equip."""
    import hashlib
    from prepare_mounts import Source
    from prepare_fire_presentation import weapon_points
    cache = PROJECT/"state/conversion-cache"
    items = json.loads((PROJECT/"data/jobs/quest-rewards.json").read_text("utf-8"))
    usable = {row["id"] for row in items["nativeItems"] if row["slot"] in ("weapon", "offhand")}
    parts = json.loads((cache/"quest-gear/source-parts.json").read_text("utf-8"))
    names = {part["native"] for part in parts if part["id"] in usable and str(part["native"]).startswith("chara/weapon/")}
    # Weapons already resolved for earlier libraries (starter scepter, axe, bow).
    for earlier in (cache/"vfx").glob("*/presentation.json"):
        if earlier.parent.name != "actions":
            names.update(json.loads(earlier.read_text("utf-8")).get("weaponEnds", {}))
    native, weapons, missing = Source(SQPACK), {}, {}
    for name in sorted(names):
        try:
            raw = native.read(name)
            weapons[name] = {"sha256": hashlib.sha256(raw).hexdigest(), "points": weapon_points(raw)}
        except Exception as problem:  # recorded, never guessed
            missing[name] = "%s: %s" % (type(problem).__name__, problem)
    return weapons, missing


def emitter_sounds(output, data):
    """AVFX emitters name a sound themselves (SdNm bank path + SdNo entry). The cast sound of every spell lives
    there, not in a TMB. Adds <row>.charge / .release / .impact events to audio-bindings.json."""
    import hashlib
    sys.path.insert(0, str(PROJECT/"tools/asset_formats"))
    from native_vfx import avfx
    from build_vfx_contract import fields, records as nested_records
    from render_mount_sound import render
    install = Path(SQPACK).parent.parent
    book = json.loads((output/"audio-bindings.json").read_text("utf-8"))
    for binding in book["bindings"].values():
        binding["release"]["events"] = [e for e in binding["release"]["events"] if e.get("tag") != "AVFX.Sound"]
    book["bindings"] = {key: value for key, value in book["bindings"].items() if value["release"]["events"]}
    rejected, found, rendered = book.setdefault("unsupportedEmitterSounds", {}), {}, {}
    rejected.clear()

    def sounds_of(path):
        if path in found: return found[path]
        rows, source = [], data["sources"].get(path)
        if source:
            parsed = avfx((output/"raw"/source["file"]).read_bytes())
            group = lambda tag: [node for node in parsed["tree"] if node["tag"] == tag]
            emitters, tracks, starts = group("Emit"), group("TmLn"), {}
            for schedule in group("Schd"):
                for item in nested_records(schedule, "Item", "bEna"):
                    if not item["bEna"] or not 0 <= item["TlNo"] < len(tracks): continue
                    for layer in nested_records(tracks[item["TlNo"]], "Item", "bEna"):
                        if layer["bEna"]: starts.setdefault(layer["EmNo"], item["StTm"]+layer["StTm"])
            for index, emitter in enumerate(emitters):
                name = next((c.get("string") for c in emitter.get("children", []) if c["tag"] == "SdNm"), None)
                entry = fields(emitter).get("SdNo", -1)
                if name and entry >= 0 and index in starts: rows.append({"path": name, "soundIndex": entry, "emitter": index, "frame": starts[index]})
        found[path] = rows
        return rows

    def decoded(native, entry):
        key = "%s#%d" % (native, entry)
        if key in rendered: return rendered[key]
        known = book["decodedAudio"].get(native)
        if known and int(known.get("index", -1)) == entry:
            # Already decoded for a TMB call: one catalog entry per SCD entry.
            rendered[key] = known
            return known
        target = output/"audio"/("%s.%d.wav" % (Path(native).stem, entry))
        try:
            recipe = render(install, target, native, entry)
            rendered[key] = {"output": target.relative_to(output).as_posix(), "index": entry, "nativePath": native,
                "duration": recipe["playTimeMs"]/1000, "sourceSha256": recipe["sourceSha256"],
                "decodedSha256": recipe["render"]["sha256"], "soundDescriptor": recipe}
        except Exception as problem:  # recorded with its reason; the event is not bound
            rejected[key] = "%s: %s" % (type(problem).__name__, problem)
            rendered[key] = None
        return rendered[key]

    added = 0
    for row, action in data["actions"].items():
        calls = action.get("visualCalls", {})
        for phase_calls, base in ((calls.get("charge", []), "charge"), (calls.get("release", []), None)):
            for call in phase_calls:
                if call.get("duplicateOfRelease"): continue
                effect = data["effects"].get(call.get("path", ""), {})
                births = effect.get("births", [])
                at_target = int(call.get("actorIndex", 0)) == 1 or (births and all(int(b["anchor"]) == 1 for b in births))
                phase = base or ("impact" if at_target else "release")
                for sound in sounds_of(call.get("path", "")):
                    audio = decoded(sound["path"], sound["soundIndex"])
                    if audio is None: continue
                    onset = int(call.get("time", 0))+int(call.get("actorTime", 0))+int(call.get("trackTime", 0))+sound["frame"]
                    # The TMB already plays the same entry at the same frame for some effects.
                    already = [e for stage in ("charge", "release", "impact", "hit") for e in book["bindings"].get("%s.%s" % (row, stage), {}).get("release", {}).get("events", [])]
                    if any(e["path"] == sound["path"] and int(e["soundIndex"]) == sound["soundIndex"] and abs(int(e["time"])+int(e.get("actorTime", 0))+int(e.get("trackTime", 0))-onset) <= 1 for e in already): continue
                    events = book["bindings"].setdefault("%s.%s" % (row, phase), {"release": {"events": []}})["release"]["events"]
                    events.append({"tag": "AVFX.Sound", "path": sound["path"], "soundIndex": sound["soundIndex"], "time": onset,
                        "actorIndex": 1 if phase == "impact" else 0, "sourceTimeline": call["path"], "emitter": sound["emitter"], "decodedAudio": audio})
                    added += 1
    book["decodedAudio"] = {key: audio for key, audio in book["decodedAudio"].items() if "#" not in key}
    for key, audio in rendered.items():
        if audio and book["decodedAudio"].get(audio.get("nativePath", key.split("#")[0])) is not audio: book["decodedAudio"][key] = audio
    (output/"audio-bindings.json").write_text(json.dumps(book, indent=2), "utf-8")
    return {"emitterSoundEvents": added, "bankEntries": sum(1 for a in rendered.values() if a), "rejected": rejected}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weapons-only", action="store_true", help="Refresh weapon effect points in the existing manifest")
    parser.add_argument("--only", help="Comma-separated Action rows (default: every catalog and encounter row)")
    parser.add_argument("--output", type=Path, default=DEST)
    options = parser.parse_args()
    players = catalog_actions()
    enemies, rigs, attacks = encounter_actions()
    wanted = sorted(set(players) | set(enemies))
    if options.only: wanted = [int(x) for x in options.only.split(",")]
    cache = PROJECT/"state/conversion-cache"
    if not options.weapons_only: subprocess.run([sys.executable, PROJECT/"tools/asset_formats/prepare_conjurer_vfx.py", "--job", "actions",
        "--ids", ",".join(str(row) + ("@" + enemies[row][0]["rig"] if row in enemies and enemies[row][0].get("rig") else "") for row in wanted), "--rigs", ",".join(f"{code}:{kind}" for code, kind in sorted(rigs.items())),
        "--tables", TABLES, "--sqpack", SQPACK, "--dotnet", DOTNET, "--bridge", BRIDGE,
        "--sound-tool", cache/"enemies/animated-effects/audio-tool/bin/Release/net10.0/EnemyAudio.dll",
        "--output", options.output], check=True)
    manifest = options.output/"presentation.json"
    data = json.loads(manifest.read_text("utf-8"))
    data["owners"] = {str(row): {"abilities": players.get(row, []), "enemyAttacks": enemies.get(row, [])} for row in wanted}
    data["enemyAttacks"] = attacks
    data["weaponEnds"], data["weaponEndsUnavailable"] = weapon_ends()
    manifest.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(json.dumps(emitter_sounds(options.output, data), ensure_ascii=False))
    print(json.dumps({"weapons": len(data["weaponEnds"]), "weaponsUnavailable": data["weaponEndsUnavailable"], "requested": len(wanted), "resolved": len(data["actions"]), "unresolved": data.get("unresolvedActions", {}),
        "failedDependencies": len(data.get("failedDependencies", {})), "enemyAttacksWithoutActionRow":
        sorted(name for name, row in attacks.items() if not row["sourceActionId"])}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
