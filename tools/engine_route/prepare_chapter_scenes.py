"""Bake verified same-actor text and motion cues from the later TC campaign chapters."""
from pathlib import Path
import json
import os
import re
import struct
import subprocess
import sys
import zlib
from prepare_town_npcs import PROJECT,WORK,ENGINE,XAT,Source,entries,extract,write_json
from export_native_clip import export
from inspect_native import animation
from native_vfx import tmb
sys.path.insert(0,str(PROJECT/"tools/job_audit"))
from local_excel import read_sheet
sys.path.insert(0,str(PROJECT/"tools/story"))
from build_campaign import Tables

# Quest, cut, individual timeline offset, original C048 speaker text, quest ENpcBase and race, C010 start/name pairs.
FRAGMENTS = [
 (65905,701,190832,"02500_500310_MOENBRYDA",1010879,1001,147,[(240,"cbfm_talk_big")]),
 (67116,785,148592,"03001_000040_HAURCHEFANT",1012308,501,155,[(267,"cbfm_move_walk_end"),(352,"cbfm_move_walk_start")]),
 (67699,1054,126880,"03100_001440_AYMERIC",1016034,501,418,[(307,"cbfm_talk02")]),
 (67982,1379,448384,"04000_000250_LYSE",1020286,201,351,[(80,"cbfm_talk02")]),
 (68565,1690,362464,"04200_002610_HIEN",1025008,101,614,[(802,"cbfm_talk_onehand")]),
 (68815,1943,235584,"05000_000020_TATARU",1029792,1201,842,[(100,"cbfm_talk_forefinger")]),
 (69318,2337,942768,"05300_005600_GRAHATIA",1033896,701,156,[(0,"cbfm_move_walk_end")]),
 (69893,2593,507392,"06000_000030_THANCRED",1038573,101,129,[(150,"cbfm_look_back_l_turn")]),
 (70279,3072,369536,"06400_004850_YSHTOLA",1045758,801,988,[(74,"cbfm_talk06")]),
 (70396,3265,633728,"07000_000010_WUKLAMAT",1046501,1601,962,[(288,"cbfm_talk02_nolip")]),
 (70909,3690,511248,"07300_004450_KRILE",1054617,1201,1186,[(395,"cbfm_talk_onehand")]),
]


def main():
    install=Path("D:/Download/FINAL FANTASY XIV TC")
    tables=install/"素材提取/named_tables/exd"
    sq=install/"game/sqpack"
    src=Source(sq)
    output=PROJECT/"state/conversion-cache/story/cutscenes"
    campaign=json.loads((PROJECT/"config/story/campaign.json").read_text("utf8"))
    quests={item["id"]:item for ch in campaign["chapters"] for item in ch["quests"]}
    native_tables=Tables(tables)
    zones={fragment[6] for fragment in FRAGMENTS}
    territory=native_tables.sheet("TerritoryType",zones)
    # The version-checked local header identifies LoadingImage as a byte at 47.
    images={zone:row[47] for zone,row,_ in native_tables.bodies("TerritoryType",zones)}
    loading=read_sheet(tables,"LoadingImage")
    roster=json.loads((PROJECT/"state/conversion-cache/towns/meetings/npcs/roster.json").read_text("utf8"))
    result={}
    proof={}
    for quest_id,cut_id,offset,subtitle,npc,race,zone,selection in FRAGMENTS:
        folder=output/str(cut_id)
        folder.mkdir(parents=True,exist_ok=True)
        q=quests[quest_id]
        cut=next(c for c in q["cutscenes"] if c["id"]==cut_id)
        actor_ref=next(a for a in q["scriptActors"] if a["baseId"]==npc)
        if actor_ref["name"]!=roster[str(npc)]["name"]: raise ValueError("Quest contact mismatch "+str(npc))
        native=cut["path"]
        repo=native.split("/")[1]
        bank=sq/repo/f"03{0 if repo=='ffxiv' else int(repo[2:]):02x}00.win32"
        packed=dict(entries(Path(str(bank)+".index2")))[zlib.crc32(native.encode())^0xffffffff]
        with Path(str(bank)+f".dat{(packed&14)>>1}").open('rb') as f:raw,_=extract(f,(packed&~15)*8)
        if raw[offset:offset+4]!=b"TMLB":raise ValueError(f"{cut_id}: timeline offset changed")
        buf=raw[offset:offset+struct.unpack_from("<I",raw,offset+4)[0]]
        records=tmb(buf)["entries"]
        text_key="TEXT_VOICEMAN_"+subtitle
        line_events=[]
        for entry in records:
            if entry["tag"]!="C048":continue
            start=entry["offset"]
            for pos in range(12,entry["size"]-3,4):
                index=start+8+struct.unpack_from("<i",buf,start+pos)[0]
                if buf[index:index+len(text_key)+1] == (text_key+"\0").encode(): line_events.append(entry)
        if len(line_events)!=1:raise ValueError(f"Unexpected C048 {text_key}")
        line_event=line_events[0]
        poses=[next(e for e in records if e["tag"]=="C010" and e.get("actorIndex")==line_event["actorIndex"] and
                    e["time"]==frame and e["path"]==name) for frame,name in selection]
        native_refs=sorted(set(x.decode("ascii") for x in re.findall(rb"chara/[a-z0-9_/-]+\.pap",raw)))
        chosen={}
        for family in ([race,1101] if race==1201 else [race]):
            for ref in native_refs:
                if f"/c{family:04}/" not in ref:continue
                data=src.read(ref)
                parsed=animation(data)
                for take in parsed["animations"]:
                    name=take["name"]
                    if name not in {e["path"] for e in poses} or name in chosen:continue
                    hkt=folder/(name+".hkt")
                    hkt.write_bytes(data[parsed["havok_offset"]:parsed["tmb_offset"]])
                    fbx=folder/(name+".fbx")
                    rig=PROJECT/f"state/conversion-cache/towns/npc-assets/rigs/c{race:04}/b0001.hkt"
                    report=export(XAT,hkt,rig,take["havok_index"],fbx)
                    chosen[name]={"fbx":str(fbx),"source":ref,"index":take["havok_index"],"fbxSha256":report["output_sha256"]}
        if len(chosen)!=len({e["path"] for e in poses}):raise ValueError(f"Missing source PAP in {cut_id}: {chosen}")
        lib_spec=folder/"clips.json"
        write_json(lib_spec,{k:v["fbx"] for k,v in chosen.items()})
        subprocess.run([str(next((ENGINE/"godot").glob("*console.exe"))),"--headless","--log-file",str(folder/"build.log"),
                        "--path",str(PROJECT/"tools/engine_route/NativeActor"),"--script","build_story_clips.gd","--",
                        str(lib_spec),str(folder/"gestures.res")],check=True,env={**os.environ,"APPDATA":str(WORK/"client-user")})
        voice_index=subtitle.split("_")[0]
        voice_sheet=read_sheet(tables,f"cut_scene/{voice_index[:3]}/VoiceMan_{voice_index}")
        line=next(row["Column1"] for row in voice_sheet.rows.values() if row["Column0"]==text_key)
        lvb="bg/"+territory[zone]["Bg"]+".lvb"
        if lvb.encode() not in raw:raise ValueError(f"Territory {zone} absent from {cut_id}")
        image_row=images[zone]
        tex="ui/loadingimage/"+loading.rows[image_row]["Column0"]+".tex"
        request=folder/"texture.json"
        write_json(request,[{"nativePath":tex,"filename":"location.png"}])
        bridge=ENGINE/"cane-bridge/AssetBridge.dll"
        subprocess.run([str(ENGINE/"dotnet10/dotnet.exe"),str(bridge),str(sq),str(request),str(folder),"--texture-batch"],
                       check=True,stdout=subprocess.DEVNULL)
        start=min(line_event["time"],poses[0]["time"])
        timing=[{"clip":e["path"],"frame":e["time"]-start,"duration":e["duration"],"range":e["animationFrameRange"]}for e in poses]
        end=max(c["frame"]+c["duration"] for c in timing)
        result[str(cut_id)]={"id":cut_id,"questId":quest_id,"title":q["title"],"speaker":roster[str(npc)]["name"],
                             "speakerId":npc,"actorScene":f"towns/meetings/npcs/{npc}.scn","backdrop":f"{cut_id}/location.png",
                             "library":f"{cut_id}/gestures.res","cues":timing,"dialogue":[line],
                             "subtitleFrame":line_event["time"]-start,"duration":max(4.0,end/30.0,(line_event["time"]-start)/30+len(line)/10)}
        proof[str(cut_id)]={"quest":quest_id,"cutscene":cut,"timelineOffset":offset,"C048":text_key,"actorIndex":line_event["actorIndex"],
                            "actorENpcBase":npc,"questActor":actor_ref,"nativeMotions":chosen,"originalCueFrames":selection,
                            "territory":zone,"sceneLvb":lvb,"loadingImageId":image_row,"loadingTexture":tex,
                            "localText":line,"scope":"Same CUTB timeline actor's body cue(s) and localized subtitle, staged against this territory's native loading illustration. Camera and dialogue hold are restaged."}
        print(cut_id,roster[str(npc)]["name"],flush=True)
    write_json(output/"chapter-scenes.json",result)
    write_json(PROJECT/"evidence/client/story/chapter-cinematics.json",proof)


if __name__=="__main__":
    main()
