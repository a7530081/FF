"""Build single-seat animation libraries from TC riding PAPs for each player body."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

from prepare_mounts import ACTOR, CACHE, ENGINE, PROJECT, SQPACK, Source, run, write_json
from prepare_player_motions import native_take


def build_body(identity, mounts):
    code = identity["modelRaceCode"]
    source = Source(SQPACK)
    body = PROJECT / "state/conversion-cache/creation/races" / str(identity["sourceMenuId"]) / "THM.scn"
    for mount, seats in mounts.items():
        for row in seats:
            dest = CACHE / mount / "riders" / str(row["index"]) / code
            directory = dest.parent
            shared = json.loads((directory / "clips.json").read_text("utf-8-sig"))
            native = row["playerPap"].replace("c0101",code)
            recipes = {}
            for clip, reference in shared.items():
                converted = native_take(source, int(code[1:]), native, clip)
                recipes[clip] = {"path": converted or reference, "retarget": converted is None}
            spec = dest / "clips.json"
            library = dest / "motions.res"
            if not (library.exists() and spec.exists() and json.loads(spec.read_text("utf-8-sig"))==recipes):
                write_json(spec, recipes)
                run([next((ENGINE/"godot").glob("*console.exe")), "--headless", "--log-file", dest/"build.log",
                     "--path", ACTOR, "--script", "build_story_clips.gd", "--", spec, library, body])
            write_json(dest/"source.json", {"body":code,"mount":int(mount),"seat":row["index"],
                       "nativePap":native if any(not info["retarget"] for info in recipes.values()) else None,
                       "sharedPap":row["playerPap"],"retargetedClips":[k for k,v in recipes.items() if v["retarget"]]})
    print(f"Rider libraries ready for {code}",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--body",type=str)
    args=parser.parse_args()
    ids=json.loads((PROJECT/"config/characters/appearance.json").read_text("utf-8-sig"))["identities"]
    bodies={}
    for identity in ids:
        code=identity["modelRaceCode"]
        if code!="c0101" and (not args.body or code==args.body): bodies.setdefault(code,identity)
    mounts=json.loads((CACHE/"riders.json").read_text("utf-8-sig"))
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda identity:build_body(identity,mounts),bodies.values()))
