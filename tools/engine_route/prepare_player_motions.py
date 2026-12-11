"""Bind character-body PAP overrides and retarget shared class actions to the original race rig."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import tempfile

from prepare_mounts import PROJECT, SQPACK, XAT, Source, animation, export, skeleton, write_json

BASE = PROJECT / "state/conversion-cache"
JOBS = {"THM": "starter-materials", "CNJ": "conjurer", "MRD": "marauder", "ARC": "archer"}
MOVEMENT = {"idle": ("idle", "id0"), "move_forward": ("move_a", "01f_lp0"),
            "move_backward": ("move_a", "01b_lp0"), "run_forward": ("move_a", "02f_lp0"),
            "sprint": ("move_a", "sprint_lp0"), "jump_start": ("move_a", "jump_1"),
            "jump_air": ("move_a", "jump_2"), "jump_land": ("move_a", "jump_3")}


def digest(data):
    return hashlib.sha256(data).hexdigest()


@lru_cache(maxsize=180)
def native_take(source, race, pap_path, entry):
    if source.packed(pap_path) is None:
        return None
    motion = source.read(pap_path)
    parsed = animation(motion)
    take = next((a for a in parsed["animations"] if a["name"] == entry), None)
    if take is None:
        return None
    rig_path = f"chara/human/c{race:04}/skeleton/base/b0001/skl_c{race:04}b0001.sklb"
    rig = source.read(rig_path)
    signature = digest((digest(rig) + digest(motion) + entry).encode())
    directory = BASE / "creation/race-motions" / f"c{race:04}" / signature[:16]
    output = directory / "take.fbx"
    if not output.exists():
        directory.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=directory.parent) as temp:
            staging = Path(temp)
            ready = staging / "ready"
            ready.mkdir()
            payload = staging / "pap.hkt"
            base = staging / "base.hkt"
            start = parsed["havok_offset"]
            payload.write_bytes(motion[start:start + parsed["havok_bytes"]])
            base.write_bytes(rig[skeleton(rig)["havok_offset"]:])
            fbx = staging / "take.fbx"
            result = export(XAT, payload, base, take["havok_index"], fbx)
            fbx.replace(ready / output.name)
            write_json(ready / "source.json", {"rig": rig_path, "skeletonSha256": digest(rig),
                       "pap": pap_path, "papSha256": digest(motion), "entry": entry,
                       "havokIndex": take["havok_index"], "fbxSha256": result["output_sha256"]})
            try:
                ready.rename(directory)
            except FileExistsError:
                if not output.is_file(): raise
    return str(output)


def player_motions(source, race, job):
    config = json.loads((BASE / "c0101" / f"source-config-{JOBS[job]}.json").read_text("utf-8"))
    common = config["animations"]
    native, retarget = {}, []
    prefix = f"chara/human/c{race:04}/animation/a0001/"
    # The base rig must always come from the selected body. Some bodies share
    # idle while still overriding walking, and female Lalafell share both PAPs.
    for file, take in [("idle", "cbnm_id0"), ("move_a", "cbnm_01f_lp0")]:
        rig = native_take(source, race, prefix + "bt_common/resident/" + file + ".pap", take)
        if rig: break
    if not rig and race == 1201:
        rig = native_take(source, race, "chara/human/c1101/animation/a0001/bt_common/resident/idle.pap", "cbnm_id0")
    if not rig: raise ValueError(f"No source rig reference for c{race:04}")
    weapon = {"ARC":"bt_2bw_emp", "MRD":"bt_2ax_emp"}.get(job, "bt_common")
    stem = "cbnm" if weapon == "bt_common" else "cbbm"
    overrides = {}
    if job in ("MRD", "ARC"):
        report = PROJECT / f"evidence/client/starter-{job.lower()}-motion-source.json"
        overrides = json.loads(report.read_text("utf-8"))["clips"]
    for clip, shared in common.items():
        file, entry = (None, None)
        if clip in MOVEMENT:
            file, suffix = MOVEMENT[clip]
            file = prefix + weapon + "/resident/" + file + ".pap"
            entry = f"{stem}_{suffix}"
        elif clip in overrides:
            file = overrides[clip]["pap"].replace("chara/human/c0101/", f"chara/human/c{race:04}/")
            entry = overrides[clip]["entry"]
        take = native_take(source, race, file, entry) if file else None
        if not take and race == 1201 and clip in MOVEMENT:
            take = native_take(source, race, file.replace("c1201/", "c1101/"), entry)
        if not take: retarget.append(clip)
        native[clip] = take or shared
    native["race_reference"] = rig
    return {"rig_clip": "race_reference", "animations": native, "retarget_clips": retarget,
            "one_shots": config.get("one_shots", []), "action_sequences": config.get("action_sequences", {})}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("race", type=int, nargs="+")
    args = parser.parse_args()
    source = Source(SQPACK)
    for race in args.race:
        for job in JOBS:
            result = player_motions(source, race, job)
            print(race, job, len(result["animations"]), len(result["retarget_clips"]), flush=True)
