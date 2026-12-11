"""Verify the installed ground-jump PAP entries against the FBX clips in the playable scenes."""
import hashlib
import json
from pathlib import Path

from prepare_mounts import CACHE, PROJECT, SQPACK, Source, animation, write_json


def recorded_export(fbx, pap, entry):
    report = json.loads(fbx.with_suffix(".export.json").read_text("utf-8-sig"))
    digest = hashlib.sha256(fbx.read_bytes()).hexdigest()
    if (report["animation_index"] != entry["havok_index"] or report["source_sha256"] != pap["havok_sha256"]
            or digest != report["output_sha256"]):
        raise ValueError(f"Export does not match the original PAP take: {fbx}")
    return {"entry": entry["name"], "havokIndex": entry["havok_index"], "fbxSha256": digest}


def main():
    source = Source(SQPACK)
    result = {"players":{}, "mounts":{}}
    def load_pap(native):
        raw = source.read(native)
        return animation(raw), {"nativePap":native, "papSha256":hashlib.sha256(raw).hexdigest()}

    def named(parsed, name):
        return next(e for e in parsed["animations"] if e["name"] == name)

    player_cache = PROJECT / "state/conversion-cache/c0101"
    for kind, config_id, file, folder, stem in [
            ("THM", "starter-materials", "player-starter.scn", "bt_common", "cbnm"),
            ("CNJ", "conjurer", "player-conjurer.scn", "bt_common", "cbnm"),
            ("MRD", "marauder", "player-marauder.scn", "bt_2ax_emp", "cbbm")]:
        pap, record = load_pap(f"chara/human/c0101/animation/a0001/{folder}/resident/move_a.pap")
        config = json.loads((player_cache / f"source-config-{config_id}.json").read_text("utf-8-sig"))
        record["scene"] = file
        record["takes"] = {key: recorded_export(Path(config["animations"][key]), pap, named(pap, f"{stem}_jump_{index}"))
                           for index, key in enumerate(("jump_start","jump_air","jump_land"), 1)}
        result["players"][kind] = record

    actors = json.loads((CACHE / "actors.json").read_text("utf-8"))
    riders = json.loads((CACHE / "riders.json").read_text("utf-8"))
    for key, actor in actors.items():
        pap, record = load_pap(actor["pap"])
        record["takes"] = [recorded_export(CACHE / key / f"{name}.fbx", pap, named(pap, name))
                           for name in ("cbnm_jump_1","cbnm_jump_2","cbnm_jump_3")]
        record["seats"] = []
        for seat in riders[key]:
            parsed, seat_record = load_pap(seat["playerPap"])
            seat_record["index"] = seat["index"]
            seat_record["originalEntryNames"] = [e["name"] for e in parsed["animations"]]
            seat_record["seatBone"] = seat["bind"]["bone"]
            seat_record["jumpTakes"] = [
                recorded_export(CACHE / key / "riders" / str(seat["index"]) / (entry["name"] + ".fbx"), parsed, entry)
                for entry in parsed["animations"] if "jump" in entry["name"]]
            record["seats"].append(seat_record)
        result["mounts"][key] = record
    write_json(PROJECT / "evidence/travel/ground-jump-sources.json",result)


if __name__ == "__main__": main()
