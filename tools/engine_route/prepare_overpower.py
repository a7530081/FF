"""Recover TC Action 41 release, hit, SCDs and weapon-motion libraries for every supported body."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

from prepare_mounts import ACTOR, BRIDGE, DOTNET, ENGINE, PROJECT, SQPACK, TABLES, Source, write_json
from prepare_player_motions import native_take

CACHE = PROJECT / "state/conversion-cache"
OUTPUT = CACHE / "vfx/overpower"


def main():
    subprocess.run([sys.executable, str(PROJECT / "tools/asset_formats/prepare_conjurer_vfx.py"),
                    "--job", "overpower", "--tables", TABLES, "--sqpack", SQPACK, "--dotnet", DOTNET,
                    "--bridge", BRIDGE, "--sound-tool", CACHE / "enemies/animated-effects/audio-tool/bin/Release/net10.0/EnemyAudio.dll",
                    "--output", OUTPUT], check=True)
    data = json.loads((OUTPUT / "presentation.json").read_text("utf-8"))
    action = data["actions"]["41"]
    take, = [e for e in data["timelines"][action["release"]] if e["tag"] == "C010" and e["actorIndex"] == 0]
    assert take["path"] == "cbbm_ws_s12" and action["targetTimelineOffset"] == 15
    key = action["release"].removeprefix("chara/action/").removesuffix(".tmb")
    native_template = "chara/human/{code}/animation/a0001/" + key.split("/")[1] + "/" + key + ".pap"
    shared = native_take(Source(SQPACK), 101, native_template.format(code="c0101"), take["path"])
    assert shared
    motions = OUTPUT / "motions"
    motions.mkdir(exist_ok=True)
    sequence = [{"clip": "overpower/" + take["path"], "frame": take["actorTime"] + take["trackTime"] + take["time"],
                 "duration": take["duration"], "sourceFrames": take["animationFrameRange"], "timeControl": take["timeControl"]}]
    write_json(motions / "sequence.json", sequence)
    bodies = {}
    for row in json.loads((PROJECT / "config/characters/appearance.json").read_text("utf-8"))["identities"]:
        bodies.setdefault(row["modelRaceCode"], row["sourceMenuId"])

    def build_body(item):
        code, menu = item
        override = native_take(Source(SQPACK), int(code[1:]), native_template.format(code=code), take["path"])
        path = Path(override or shared)
        folder = motions / code
        folder.mkdir(exist_ok=True)
        recipe = folder / "poses.json"
        write_json(recipe, {take["path"]: {"path": str(path), "retarget": override is None}})
        body = CACHE / ("c0101/player-marauder.scn" if code == "c0101" else "creation/races/%d/MRD.scn" % menu)
        subprocess.run([next((ENGINE / "godot").glob("*console.exe")), "--headless", "--log-file", folder / "build.log",
                        "--path", ACTOR, "--script", "build_story_clips.gd", "--", recipe, folder / "swing.res", body],
                       stdout=subprocess.DEVNULL, check=True)
        return code, {"retarget": override is None, **json.loads((path.parent / "source.json").read_text("utf-8"))}

    with ThreadPoolExecutor(max_workers=3) as workers:
        rigs = dict(workers.map(build_body, bodies.items()))
    sources = {path: {**data["sources"][path], "events": calls} for path, calls in data["timelines"].items()}
    waves = json.loads((OUTPUT / "audio-bindings.json").read_text("utf-8"))
    sound = {name: [{"path": event["path"], "frame": event["actorTime"] + event["trackTime"] + event["time"],
                     "section": event["soundIndex"], "duration": event["decodedAudio"]["duration"],
                     "sourceSha256": event["decodedAudio"]["sourceSha256"]} for event in row["release"]["events"]]
             for name, row in waves["bindings"].items()}
    effects = {}
    for path, effect in data["effects"].items():
        particles = effect["particles"]
        effects[path] = {"sha256": data["sources"][path]["sha256"], "nativeModels": len(effect["models"]),
                         "boundParticles": [[b["particle"], b["anchor"], b["bindType"], b["bindId"], b["frame"]]
                                            for b in effect["births"]],
                         "particleTypes": [p["type"] for p in particles]}
    report = {"action": 41, "name": action["name"], "releaseRow": 11589, "hitRow": 1940,
              "official": "https://www.ffxiv.com.tw/web/intro/guide/battle/warrior/", "timelines": sources,
              "textures": data["textures"], "effects": effects, "sounds": sound, "sequence": sequence, "bodyRigs": rigs,
              "hitOffset": action["targetTimelineOffset"],
              "timing": "Presentation aligns the matching target SCD in the release and hit TMB at release frame 17, hit-local frame 2. "
                        "The shared sound is played once per actual damage recipient. PAP and timeline presentation clock is 30 fps."}
    out = PROJECT / "evidence/client/overpower"
    out.mkdir(exist_ok=True)
    write_json(out / "sources.json", report)


if __name__ == "__main__":
    main()
