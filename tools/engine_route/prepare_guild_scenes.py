"""Export the guildmaster's self-introduction from each TC opening quest's own CUTB."""
from pathlib import Path
import hashlib
import json
import re
import struct
import subprocess
import sys
import os
import zlib

from prepare_town_npcs import PROJECT, WORK, ENGINE, XAT, Source, write_json
from export_sqpack import entries, extract
from inspect_native import animation
from export_native_clip import export
from native_vfx import tmb
sys.path.insert(0,str(PROJECT/"tools/job_audit"))
from local_excel import read_sheet

GUILDS = [
    ("uldah",66130,188,"ManWil001_00594",1001353,1201,"MOMODI",[64,65],92656),
    ("gridania",65575,29,"ManFst001_00039",1000100,601,"MIOUNNE",[58,59],115920),
    ("limsa",65643,202,"ManSea001_00107",1002697,101,"BADERON",[64,65],126832),
]


def main():
    sq = Path("D:/Download/FINAL FANTASY XIV TC/game/sqpack")
    tables = sq.parents[1]/"素材提取/named_tables/exd"
    src = Source(sq)
    cuts = dict(entries(src.bank/"030000.win32.index2"))
    output = PROJECT/"state/conversion-cache/story/cutscenes"
    clips = {}
    evidence = {}
    for city,quest_id,cut_id,sheet,npc,race,speaker,rows,timeline_offset in GUILDS:
        folder = output/str(cut_id)
        folder.mkdir(exist_ok=True,parents=True)
        cutscene = read_sheet(tables,"Cutscene",row_ids={cut_id})
        path = "cut/"+cutscene.rows[cut_id]["Column0"]+".cutb"
        packed = cuts[zlib.crc32(path.encode()) ^ 0xffffffff]
        with (src.bank/f"030000.win32.dat{(packed&14)>>1}").open("rb") as stream:
            source,_ = extract(stream,(packed & ~15)*8)
        if source[:4] != b"CUTB" or source[timeline_offset:timeline_offset+4] != b"TMLB":
            raise ValueError("Opening timeline changed "+path)
        size = struct.unpack_from("<I",source,timeline_offset+4)[0]
        timeline = tmb(source[timeline_offset:timeline_offset+size])["entries"]
        body_cues = sorted((c for c in timeline if c["tag"]=="C010" and c["actorIndex"]==2
                            and c["path"] in {"cbem_me","cbfm_talk02","cbfm_talk_forefinger","cbem_welcome","cbfm_talk_bothhand"}),key=lambda c:c["time"])
        if len(body_cues)<2: raise ValueError("Expected multiple guildmaster gestures")
        paths = sorted(set(p.decode("ascii") for p in re.findall(rb"chara/[A-Za-z0-9_/-]+\.pap",source)))
        preferred = [race,1101] if race==1201 else [race]
        exact = {c["path"] for c in body_cues}
        chosen = {}
        for model in preferred:
            for p in paths:
                if f"/c{model:04}/" not in p: continue
                raw = src.read(p)
                pap = animation(raw)
                for take in pap["animations"]:
                    name = take["name"]
                    if name not in exact or name in chosen: continue
                    hkt = folder/(name+".hkt")
                    hkt.write_bytes(raw[pap["havok_offset"]:pap["tmb_offset"]])
                    rig = PROJECT/f"state/conversion-cache/towns/npc-assets/rigs/c{race:04}/b0001.hkt"
                    fbx = folder/(name+".fbx")
                    dest = export(XAT,hkt,rig,take["havok_index"],fbx)
                    chosen[name] = {"fbx":str(fbx),"pap":p,"sha256":hashlib.sha256(raw).hexdigest(),"take":take["havok_index"],"fbxSha256":dest["output_sha256"]}
        if exact != chosen.keys(): raise ValueError(f"{city} lacks {exact-chosen.keys()}")
        args = folder/"clips.json"
        write_json(args,{key:value["fbx"] for key,value in chosen.items()})
        subprocess.run([str(next((ENGINE/"godot").glob("*console.exe"))),"--headless","--log-file",str(folder/"export.log"),
                        "--path",str(PROJECT/"tools/engine_route/NativeActor"),"--script","build_story_clips.gd","--",
                        str(args),str(folder/"gestures.res")],check=True,env={**os.environ,"APPDATA":str(WORK/"client-user")})
        text_sheet = next(tables.glob("quest/*/"+sheet+".exh"))
        dialogue = read_sheet(tables,str(text_sheet.relative_to(tables).with_suffix("")),row_ids=set(rows))
        lines = []
        for row_id in rows:
            line = dialogue.rows[row_id]
            if speaker not in line["Column0"]: raise ValueError(f"Unexpected dialogue speaker {line}")
            lines.append(line["Column1"])
        start = body_cues[0]["time"]
        timing = [{"clip":c["path"],"frame":c["time"]-start,"duration":c["duration"],"range":c["animationFrameRange"]}
                  for c in body_cues]
        clips[str(cut_id)] = {"id":cut_id,"questId":quest_id,"city":city,"speakerId":npc,"station":"quest",
                              "library":f"{cut_id}/gestures.res","cues":timing,"dialogue":lines,
                              "duration":max(c["frame"]+c["duration"] for c in timing)/30.0}
        evidence[str(cut_id)] = {"questId":quest_id,"localCutscenePath":path,"cutbSHA256":hashlib.sha256(source).hexdigest(),
                                 "timelineOffset":timeline_offset,"actorIndex":2,"cues":timing,"nativeAnimations":chosen,
                                 "dialogueRows":rows,"questTextSheet":sheet,"cutsceneSheet":cutscene.sources,
                                 "scope":"Selected guildmaster body gestures and TC dialogue in a restaged camera shot. Original camera, facial track, props, voices and complete event are outside this excerpt."}
    write_json(output/"scenes.json",clips)
    write_json(PROJECT/"evidence/client/story/guild-cinematics.json",evidence)


if __name__=="__main__":
    main()
