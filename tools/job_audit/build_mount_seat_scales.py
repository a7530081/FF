"""Recover playable mounts' TC race dimensions and skeleton seat bindings."""
import hashlib
import json
import struct
import sys
from build_job_trials import PROJECT, TABLES, read_sheet, save

sys.path.insert(0, str(PROJECT / "tools/engine_route"))
from prepare_town_npcs import Source

# SaintCoinach identifies the original eighteen positions by race and sex.
# EXDSchema's later three anonymous positions are preserved as raw source values.
RACES = [1, 2, 3, 4, 5, 6, 11, 12, 7, 8, 9, 10, 13, 14, 15, 16, 17, 18]


def main():
    cache = PROJECT / "state/conversion-cache/mounts"
    actors = json.loads((cache / "actors.json").read_text("utf-8"))
    moves = read_sheet(TABLES, "Mount", PROJECT / "tools/engine_route/travel_schemas", row_ids=set(map(int, actors)))
    profiles = read_sheet(TABLES, "MountCustomize", row_ids={m["MountCustomize"] for m in moves.rows.values()})
    sqpack = Source(TABLES.parents[2] / "game/sqpack")
    config, sources = {}, {}
    for key, actor in actors.items():
        mount = moves.rows[int(key)]
        profile_id = mount["MountCustomize"]
        profile = profiles.rows[profile_id]
        scale = [profile[f"Column{i}"] for i in range(21)]
        camera = [profile[f"Column{i}"] for i in range(21, 42)]
        keys = [f"c{race:02}01" for race in RACES]
        assert all(0 < i <= 300 for i in scale + camera)
        config[key] = {"mountCustomizeId": profile_id, "scaleByModel": {k: v / 100 for k, v in zip(keys, scale)},
                       "cameraHeightByModel": {k: v / 100 for k, v in zip(keys, camera)}}
        family = actor["nativeModel"].split("/")[2]
        path = f"chara/monster/{family}/skeleton/base/b0001/eid_{family}b0001.eid"
        raw = sqpack.read(path)
        count = struct.unpack_from("<I", raw, 8)[0]
        assert raw[:8] == b"die\x002101" and len(raw) == 16 + count * 64
        elements = {}
        for offset in range(16, len(raw), 64):
            bone, element, *values = struct.unpack_from("<32si6f", raw, offset)
            elements[element] = {"elementId": element, "bone": bone.split(b"\0")[0].decode("ascii"),
                                 "position": values[:3], "rotation": values[3:]}
        seat_ids = [79] + [89 + index for index in range(mount["ExtraSeats"])]
        sources[key] = {"mountCustomizeId": profile_id, "rawModelPercent": scale, "rawCameraPercent": camera,
                        "eid": path, "sha256": hashlib.sha256(raw).hexdigest(), "seats": [elements[i] for i in seat_ids]}
    save(PROJECT / "config/travel/mount-body-scales.json", {"mounts": config})
    save(PROJECT / "evidence/travel/mount-body-scales.json", {
        "columnModelOrder": keys, "mounts": sources,
        "references": ["https://raw.githubusercontent.com/xivapi/SaintCoinach/master/SaintCoinach/Definitions/MountCustomize.json",
                       "https://raw.githubusercontent.com/xivdev/EXDSchema/latest/MountCustomize.yml"],
        "tables": {s.name: s.sources for s in (moves, profiles)}})


if __name__ == "__main__":
    main()
