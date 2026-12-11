"""Trace the local mount action to its three call PAPs and each seat's entry take."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path

from prepare_mounts import ACTOR, CACHE, ENGINE, PROJECT, SQPACK, TABLES, Source, animation, read_sheet, run, write_json
from prepare_player_motions import native_take
from native_vfx import tmb


def main():
    source = Source(SQPACK)
    schema = PROJECT/"tools/job_audit/schemas"
    action = read_sheet(TABLES, "Action", schema, row_ids={4}).rows[4]
    assert (action["Name"],action["AnimationStart"],action["AnimationEnd"],action["Cast100ms"])==("坐騎",150,13302,10)
    cast = read_sheet(TABLES, "ActionCastTimeline", schema, row_ids={action["AnimationStart"]}).rows[action["AnimationStart"]]
    assert cast["Name"] == 13300
    timelines = read_sheet(TABLES, "ActionTimeline", row_ids={13300,13301,13302,13303})
    entries = {}
    recipes = {}
    for tid, row in timelines.rows.items():
        path = "chara/action/"+row["Column0"]+".tmb"
        raw = source.read(path)
        cue, = (v for v in tmb(raw)["entries"] if v["tag"] == "C010")
        entries[tid] = {"timeline": path, "sha256": hashlib.sha256(raw).hexdigest(), "cue": cue}
        if tid != 13303:
            recipes[cue["path"]] = ("chara/human/c0101/animation/a0001/bt_common/"+row["Column0"]+".pap", cue["path"])
    seats = {}
    for mount, rows in json.loads((CACHE/"riders.json").read_text("utf-8-sig")).items():
        for seat in rows:
            path = seat["playerPap"]
            takes = [e["name"] for e in animation(source.read(path))["animations"]]
            entry = entries[13303]["cue"]["path"]
            seats[f'{mount}/{seat["index"]}'] = {"path": path, "takes": takes, "hasBoardingTake": entry in takes}
            if entry in takes:
                recipes[f'board_{mount}_{seat["index"]}'] = (path, entry)
    root = CACHE/"transitions"
    shared = {key:native_take(source,101,*args) for key,args in recipes.items()}
    if not all(shared.values()): raise ValueError("Missing native mount take on common skeleton")
    identities = json.loads((PROJECT/"config/characters/appearance.json").read_text("utf-8"))["identities"]
    bodies = {}
    for identity in identities: bodies.setdefault(identity["modelRaceCode"], identity)

    def convert(item):
        body, identity = item
        body_source = Source(SQPACK)
        bindings = {}
        source_info = {}
        for key,(path,take) in recipes.items():
            native = native_take(body_source,int(body[1:]),path.replace("c0101",body),take)
            output = native or shared[key]
            source_info[key] = dict(json.loads((Path(output).parent/"source.json").read_text("utf-8")),retargeted=native is None)
            bindings[key] = {"path":output,"retarget":native is None}
        destination = root/body
        script = destination/"clips.json"
        library = destination/"motions.res"
        if not library.exists() or not script.exists() or json.loads(script.read_text("utf-8")) != bindings:
            write_json(script,bindings)
            scene = PROJECT/"state/conversion-cache/creation/races"/str(identity["sourceMenuId"])/"THM.scn"
            if body=="c0101": scene=PROJECT/"state/conversion-cache/c0101/player-starter.scn"
            run([next((ENGINE/"godot").glob("*console.exe")),"--headless","--log-file",destination/"build.log",
                 "--path", ACTOR, "--script","build_story_clips.gd","--",script,library,scene])
        return body,source_info

    with ThreadPoolExecutor(max_workers=3) as pool:
        results = dict(pool.map(convert,bodies.items()))
    evidence = {"action":4,"name":action["Name"],"cast100ms":action["Cast100ms"],
                "actionCastTimeline":action["AnimationStart"],"castStart":cast["Name"],"castEnd":action["AnimationEnd"],
                "timelineFrameRate":30,"timelines":entries,"seatPaps":seats,"bodies":results,
                "patch":"https://na.finalfantasyxiv.com/lodestone/topics/detail/d59ffe73a7f15c0991239761c7c0b715a17e785c/"}
    write_json(PROJECT/"evidence/travel/mount-transitions.json",evidence)
    write_json(root/"timings.json",{str(k):v["cue"]["duration"]/30 for k,v in entries.items()})


if __name__ == "__main__": main()
