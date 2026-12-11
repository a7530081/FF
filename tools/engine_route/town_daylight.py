"""Recover three exterior daylight records from the installed TC LVB references."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "asset_formats"))
from inspect_environment import inspect


def recover(kind, native, cache, args):
    folder = cache / kind
    file = folder / "native-lumina.mdl"
    if not file.is_file() or args.sqpack:
        if not args.sqpack:
            raise ValueError(f"Rebuild missing {native} using --sqpack")
        subprocess.run([args.dotnet, args.bridge, args.sqpack, native, folder, "--raw"], check=True)
    return file


def noon_record(timelines, kind):
    frames = timelines[kind]
    if len(frames) == 1 or any(f["time_seconds"] == 43200 for f in frames):
        exact = next((f for f in frames if f["time_seconds"] == 43200), frames[0])
        return {"keyframe_times": [exact["time_seconds"]], **values(exact)}
    previous = max((f for f in frames if f["time_seconds"] < 43200), key=lambda f: f["time_seconds"])
    following = min((f for f in frames if f["time_seconds"] > 43200), key=lambda f: f["time_seconds"])
    if values(previous) != values(following):
        raise ValueError("The native keys surrounding noon differ; their interpolation is unverified")
    return {"keyframe_times": [previous["time_seconds"], following["time_seconds"]], **values(previous)}


def values(frame):
    return {key: value for key, value in frame.items() if key not in ("time_seconds", "offset")}


def build(city, args, owner_id=1):
    directory = args.cache / city
    scene = json.loads((directory / "bg-native.json").read_text(encoding="utf-8-sig"))
    native = PurePosixPath(scene["sourcePath"]).parent
    level_path = (native / (native.parent.name + ".lvb")).as_posix()
    level = recover("level", level_path, directory / "environment", args).read_bytes()
    references = re.findall(rb'bgcommon/env/global/[a-z0-9_/]+\.envb\x00', level)
    if len(references) != 1:
        raise ValueError(f"Expected one native exterior environment in {level_path}")
    environment_path = references[0][:-1].decode("ascii")
    data = inspect(recover("global", environment_path, directory / "environment", args))
    section = next(s for s in data["sections"] if s["owner_id"] == owner_id)
    timelines = {t["kind"]: t["frames"] for t in section["timelines"]}
    return {"level": level_path, "level_sha256": hashlib.sha256(level).hexdigest(),
            "environment": environment_path, "environment_sha256": data["sha256"],
            "owner": section["owner_id"], "time_seconds": 43200,
            "fog": noon_record(timelines, 13), "sun": noon_record(timelines, 0),
            "wind": noon_record(timelines, 6)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path("state/conversion-cache/towns"))
    parser.add_argument("--output", type=Path, default=Path("config/towns/daylight.json"))
    parser.add_argument("--zones", nargs="+", default=["uldah","gridania","limsa"])
    parser.add_argument("--sqpack", type=Path, help="Re-extract the six referenced original files")
    parser.add_argument("--dotnet", type=Path, default=Path("work/engine_route/dotnet10/dotnet.exe"))
    parser.add_argument("--bridge", type=Path, default=Path("tools/engine_route/AssetBridge/bin/Release/net10.0/AssetBridge.dll"))
    args = parser.parse_args()
    records = {city: build(city, args) for city in args.zones}
    args.output.write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
