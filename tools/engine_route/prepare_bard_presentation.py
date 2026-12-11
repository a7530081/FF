"""Build TC bow and song actions on all playable bow bodies."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
from zipfile import ZipFile

from prepare_mounts import ACTOR, BRIDGE, DOTNET, ENGINE, PROJECT, TABLES, SQPACK, Source, XAT, animation, export, read_sheet, skeleton, write_json
from prepare_player_motions import native_take
from native_vfx import tmb

CACHE = PROJECT / "state/conversion-cache"
DEST = CACHE / "vfx/ballad"


def build():
    subprocess.run([sys.executable, PROJECT / "tools/asset_formats/prepare_conjurer_vfx.py", "--job", "ballad",
                    "--tables", TABLES, "--sqpack", SQPACK, "--dotnet", DOTNET, "--bridge", BRIDGE,
                    "--sound-tool", CACHE / "enemies/animated-effects/audio-tool/bin/Release/net10.0/EnemyAudio.dll",
                    "--output", DEST], check=True)
    motion_dir = DEST / "motions"
    motion_dir.mkdir(exist_ok=True)
    data = json.loads((DEST / "presentation.json").read_text("utf-8"))
    source = Source(SQPACK)
    profiles = {}
    sequences = {}
    for action, definition in data["actions"].items():
        take, = [e for e in data["timelines"][definition["release"]] if e["tag"] == "C010" and e["actorIndex"]==0]
        profiles[action] = take["path"]
        sequences[action] = [{"clip": "ballad/" + take["path"], "duration": take["duration"],
                              "frame": take["actorTime"] + take["trackTime"] + take["time"],
                              "sourceFrames": take["animationFrameRange"], "timeControl": take["timeControl"]}]
    assert profiles == {"110": "cbbp_u_ws_s01", "114": "cbbm_mgc_sng_3", "3561": "cbbm_mgc_sng_3b"}
    named = json.loads((ACTOR.parent / "evidence/actor-c0101/caster/pap-name-matches.json").read_text("utf-8"))
    song_ids = ("114", "3561")
    resident, = [row for row in named if all(profiles[id] in row["names"] for id in song_ids)]
    with ZipFile(resident["archive"]) as archive:
        raw = archive.read(resident["member"])
    native = animation(raw)
    bone_path = "chara/human/c0101/skeleton/base/b0001/skl_c0101b0001.sklb"
    rig = source.read(bone_path)
    bones = motion_dir / "skeleton.hkt"
    bones.write_bytes(rig[skeleton(rig)["havok_offset"]:])
    havok = motion_dir / "resident.hkt"
    havok.write_bytes(raw[native["havok_offset"]:native["havok_offset"] + native["havok_bytes"]])
    song_takes = {}
    song_files = {}
    for id in song_ids:
        take, = [c for c in native["animations"] if c["name"] == profiles[id]]
        song_file = motion_dir / (profiles[id] + ".fbx")
        export(XAT, havok, bones, take["havok_index"], song_file)
        song_files[take["name"]] = str(song_file)
        song_takes[id] = {"archiveMember":resident["member"],"catalogId":resident["id"],
                          "sha256":hashlib.sha256(raw).hexdigest(),"take":take["name"],"havokIndex":take["havok_index"]}
    shot_pap = "chara/human/{code}/animation/a0001/bt_2bw_emp/ws/bt_2bw_emp/ws_s01.pap"
    shared = native_take(source, 101, shot_pap.format(code="c0101"), profiles["110"])
    assert shared
    bodies = {}
    for row in json.loads((PROJECT / "config/characters/appearance.json").read_text("utf-8"))["identities"]:
        bodies.setdefault(row["modelRaceCode"], row["sourceMenuId"])

    def build_body(item):
        code, menu = item
        shot = native_take(Source(SQPACK), int(code[1:]), shot_pap.format(code=code), profiles["110"])
        folder = motion_dir / code
        folder.mkdir(exist_ok=True)
        recipe = folder / "poses.json"
        poses = {name: {"path": path, "retarget": code!="c0101"} for name, path in song_files.items()}
        poses[profiles["110"]] = {"path": shot or shared, "retarget": shot is None}
        write_json(recipe, poses)
        body = CACHE / ("c0101/player-archer.scn" if code=="c0101" else f"creation/races/{menu}/ARC.scn")
        subprocess.run([next((ENGINE / "godot").glob("*console.exe")), "--headless", "--log-file", folder/"build.log",
                        "--path", ACTOR, "--script", "build_story_clips.gd", "--", recipe, folder/"bow.res", body],
                       stdout=subprocess.DEVNULL, check=True)
        return code, {"sharedSongRetargeted": code!="c0101", "shotRetargeted": shot is None,
                      "shot": json.loads((Path(shot or shared).parent/"source.json").read_text("utf-8"))}
    with ThreadPoolExecutor(max_workers=3) as workers:
        rigs = dict(workers.map(build_body, bodies.items()))
    shot_source = source.read(data["actions"]["110"]["release"])
    windows = []
    for record in tmb(shot_source)["entries"]:
        if record["tag"] == "C043" and record["actorIndex"] == 0:
            duration, unknown, kind, weapon, body, variant = struct.unpack_from("<IIIHHI",shot_source,record["offset"]+12)
            assert (unknown,kind,weapon,body,variant)==(0,1,0,0,0)
            windows.append([record["actorTime"]+record["trackTime"]+record["time"],duration])
    assert windows
    write_json(motion_dir/"actions.json",{"sequences":sequences,"nockedArrowWindows":{"110":windows}})
    data["nockedArrowWindows"]={"110":windows}
    hit_frames = [call["time"] + birth["frame"] for call in data["actions"]["110"]["visualCalls"]["release"]
                  for birth in data["effects"][call["path"]]["births"] if birth["anchor"]==1]
    hit_frame=min(hit_frames)
    assert windows[0][0] < hit_frame < windows[0][0]+windows[0][1]
    data["arrowImpactFrame"]={"110":hit_frame}
    (DEST/"presentation.json").write_text(json.dumps(data,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    tables=read_sheet(TABLES,"Action",PROJECT/"tools/job_audit/schemas",row_ids={int(id) for id in profiles})
    requests=[]
    for row in tables.rows.values():
        icon=row["Icon"]
        requests.append({"nativePath":f"ui/icon/{icon//1000*1000:06d}/{icon:06d}.tex","filename":f"{icon:06d}.png"})
    batch=DEST/"icons.json"
    write_json(batch,requests)
    icons=DEST/"icons"
    subprocess.run([DOTNET,BRIDGE,SQPACK,batch,icons,"--texture-batch"],check=True)
    import shutil
    for request in requests:
        shutil.copyfile(icons/request["filename"], CACHE/"ui/icons"/request["filename"])
    subprocess.run([sys.executable,PROJECT/"tools/engine_route/prepare_ability_icons.py","--project",PROJECT,"--tables",TABLES],check=True)
    sound=json.loads((DEST/"audio-bindings.json").read_text("utf-8"))
    proof={"official":"https://www.ffxiv.com.tw/web/intro/guide/battle/bard/","sourceTables":tables.sources,
           "actions":{key:{**entry,"animationStart":tables.rows[int(key)]["AnimationStart"],"releaseRow":tables.rows[int(key)]["AnimationEnd"],
                           "hitRow":tables.rows[int(key)]["ActionTimelineHit"],"sourceIcon":tables.rows[int(key)]["Icon"]} for key,entry in data["actions"].items()},
           "sourceTimelines":{path:{"sha256":data["sources"][path]["sha256"],"cues":events} for path,events in data["timelines"].items()},
           "effects":{path:{"sha256":data["sources"][path]["sha256"],"models":len(effect["models"]),"births":len(effect["births"])} for path,effect in data["effects"].items()},
           "sequences":sequences,"bodyRigs":rigs,"songTake":song_takes["114"],"songTakes":song_takes,
           "nockedArrowWindows":windows,"firstTargetEmissionFrame":hit_frame,"icons":json.loads((icons/"texture-export.json").read_text("utf-8-sig")),
           "emptySounds":sound["emptySounds"],
           "sounds":{key:[{"path":e["path"],"sourceSha256":e["decodedAudio"]["sourceSha256"],"section":e["soundIndex"],
                    "frame":e["actorTime"]+e["trackTime"]+e["time"]} for e in entry["release"]["events"]] for key,entry in sound["bindings"].items()}}
    folder=PROJECT/"evidence/client/bard"
    folder.mkdir(exist_ok=True)
    paean=tables.rows[3561]
    quest=read_sheet(TABLES,"Quest",row_ids={paean["UnlockLink"]})
    recipient=next(e["decodedAudio"] for e in sound["bindings"]["3561.impact"]["release"]["events"])
    proof["wardensPaean"]={"level":paean["ClassJobLevel"],"questId":paean["UnlockLink"],
        "questName":quest.rows[paean["UnlockLink"]]["Column0"],"questFiles":quest.sources,
        "recipientSound":recipient["soundDescriptor"],
        "visualBindings":{p:{str(b["anchor"]):{"type":b["bindType"],"eid":b["bindId"]} for b in fx["births"]}
                          for p,fx in data["effects"].items() if "/mgc_2bw_002/" in p},
        "scope":"Source caster and recipient effects, sampled particle births. The caster's Polyline primitive and repeated/random emission are not simulated."}
    write_json(folder/"source.json",proof)


if __name__=="__main__":
    build()
