"""Prepare the level-one sword strike and the level-two arcanist summon for the shared presentation pipeline."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys

from prepare_mounts import ACTOR, BRIDGE, BUILDER, DOTNET, ENGINE, PROJECT, SQPACK, TABLES, XAT, Source, animation, export, read_sheet, run, skeleton, write_json
from prepare_player_motions import native_take
from prepare_quest_gear import socket, weapon
from prepare_starter_weapon import value_from_column
from native_vfx import tmb


CACHE = PROJECT/"state/conversion-cache"
OUTPUT = CACHE/"vfx/class-adapters"
PROOF = PROJECT/"evidence/client/class-playback"
SCHEMA = PROJECT/"tools/job_audit/schemas"
GODOT = next((ENGINE/"godot").glob("*console.exe"))
PLAYER_ACTIONS = {
    "GLA": (1,9,"bt_swd_sld","swd","ws/bt_swd_sld/wsh001.pap"),
    "ACN": (26,25798,"bt_2bk_emp","2bk","resident/action.pap"),
}


def hash_of(data):
    return hashlib.sha256(data).hexdigest()


def player(source, actions, timelines, jobs, items, job):
    class_row,action,family,mount,clip_file = PLAYER_ACTIONS[job]
    skill=actions.rows[action]
    release_row=skill["AnimationEnd"]
    key=timelines.rows[release_row]["Key"]
    timeline="chara/action/"+key+".tmb"
    raw=source.read(timeline)
    base="chara/human/c0101/animation/a0001/"
    pap=base+("bt_common" if job=="ACN" else family)+"/"+clip_file
    config=json.loads((CACHE/"c0101/source-config-starter-materials.json").read_text("utf-8"))
    config["animations"]={"idle":native_take(source,101,base+family+"/resident/idle.pap","cbbm_id0")}
    config["rig_clip"]="idle"
    draws=[]
    take_evidence={}
    for cue in tmb(raw)["entries"]:
        if cue["tag"]!="C010" or cue["actorIndex"]!=0: continue
        clip=cue["path"]
        filename=native_take(source,101,pap,clip)
        assert filename, (pap,clip)
        config["animations"][clip]=filename
        take_evidence[clip]=json.loads(Path(filename).with_name("source.json").read_text("utf8"))
        draws.append(dict(clip=clip,frame=cue["actorTime"]+cue["trackTime"]+cue["time"],
            duration=cue["duration"],sourceFrames=cue["animationFrameRange"],timeControl=cue["timeControl"]))
    assert draws and config["animations"]["idle"]
    config["one_shots"]=[d["clip"] for d in draws]
    config["action_sequences"]={str(action):sorted(draws,key=lambda c:c["frame"])}
    cast_clips={}
    if job=="ACN":
        for slot,row in (("cast_start",187),("cast_loop",188)):
            path="chara/action/"+timelines.rows[row]["Key"]+".tmb"
            cue,=[e for e in tmb(source.read(path))["entries"] if e["tag"]=="C010" and e["actorIndex"]==0]
            actual=native_take(source,101,pap,cue["path"])
            assert actual
            config["animations"][slot]=actual
            cast_clips[slot]={"timeline":path,"timelineId":row,"entry":cue["path"],
                "take":json.loads(Path(actual).with_name("source.json").read_text("utf8"))}
    config["npc_manifest"]={"race_model":"c0101","sourceClassJob":class_row}
    original_item=value_from_column(jobs,class_row,31)
    weapon_slots=[(original_item,mount)]
    if job=="GLA": weapon_slots.append((2219,"sld"))
    atch=source.read("chara/xls/attachoffset/c0101.atch")
    config["attachments"]=[]
    for row,kind in weapon_slots:
        model=value_from_column(items,row,47)
        part=weapon(source,model)
        native=part.pop("native")
        config["attachments"].append({**part,**socket(atch,kind),"native_path":native,"item_id":row,"item_name":items.rows[row]["Column0"],
            "nativeModelSha256":hash_of(source.read(native))})
    config["appearance_items"]["main_hand"]=original_item
    config["appearance_items"]["main_hand_provenance"]=f"TC ClassJob/{class_row} starting weapon"
    if job=="GLA": config["appearance_items"]["off_hand"]=2219
    folder=OUTPUT/job
    folder.mkdir(parents=True,exist_ok=True)
    write_json(folder/"recipe.json",config)
    run([GODOT,"--headless","--log-file",folder/"build.log","--path",ACTOR,"--script","build_actor.gd","--",
        folder/"recipe.json",folder/"actor.scn",folder/"build.json"])
    return {"classJob":class_row,"action":action,"name":skill["Name"],"releaseTimelineId":release_row,
        "releaseTimeline":timeline,"releaseSha256":hash_of(raw),"sequence":config["action_sequences"][str(action)],
        "castTimelineId":skill["AnimationStart"],"castMotion":cast_clips,"hitTimelineId":skill["ActionTimelineHit"],"pap":pap,"takes":take_evidence,
        "scene":(folder/"actor.scn").relative_to(PROJECT).as_posix(),"starterItem":original_item,
        "attachments":[{k:a[k] for k in ("native_path","item_id","item_name","bone","entry","offset","nativeModelSha256")} for a in config["attachments"]]}


def pet(source):
    mirages=read_sheet(TABLES,"PetMirage",row_ids={4})
    pets=read_sheet(TABLES,"Pet",row_ids={23})
    model_id=value_from_column(mirages,4,1)
    models=read_sheet(TABLES,"ModelChara",row_ids={model_id})
    family=f"m{value_from_column(models,model_id,1):04d}"
    body=f"b{value_from_column(models,model_id,2):04d}"
    variant=value_from_column(models,model_id,3)
    base=f"chara/monster/{family}"
    native=f"{base}/obj/body/{body}/model/{family}{body}.mdl"
    imc=f"{base}/obj/body/{body}/{body}.imc"
    imc_data=source.read(imc)
    count,mask=struct.unpack_from("<HH",imc_data)
    assert mask==1 and variant<=count
    material=imc_data[4+6*variant]
    name=mirages.rows[4]["Column0"]
    assert model_id==411 and name==pets.rows[23]["Column0"]=="卡邦庫爾" and pets.rows[23]["Column1"]==25841
    folder=OUTPUT/"pet";folder.mkdir(exist_ok=True)
    if not (folder/"model.gltf").exists():
        run([DOTNET,BRIDGE,SQPACK,native,folder,"--material-variant",material])
    pap=f"{base}/animation/a0001/bt_common/resident/monster.pap"
    skl=f"{base}/skeleton/base/b0001/skl_{family}b0001.sklb"
    motion,rig=source.read(pap),source.read(skl)
    layout=animation(motion)
    (folder/"skeleton.hkt").write_bytes(rig[skeleton(rig)["havok_offset"]:])
    (folder/"resident.hkt").write_bytes(motion[layout["havok_offset"]:layout["tmb_offset"]])
    clips,indices={},{}
    for label in ("cbbm_id0","cbnm_01f_lp0"):
        entry,=[c for c in layout["animations"] if c["name"]==label]
        out=folder/(label+".fbx")
        if not out.exists(): export(XAT,folder/"resident.hkt",folder/"skeleton.hkt",entry["havok_index"],out)
        clips[label]=str(out);indices[label]=entry["havok_index"]
    recipe={"idle":"cbbm_id0","loops":list(clips),"clips":clips,"part":{"model":str(folder/"model.gltf"),
        "skin":str(folder/"skin-data.json")},"output":str(folder/"actor.scn"),"nativeModel":native,"evidence":str(folder/"scene.json")}
    write_json(folder/"recipe.json",recipe)
    script=folder/"build.gd"
    script.write_text(BUILDER,"utf-8")
    run([GODOT,"--headless","--log-file",folder/"build.log","--path",ACTOR,"--script",script,"--",folder/"recipe.json"])
    return dict(name=name,petRow=23,petMirageRow=4,modelChara=model_id,nativeModel=native,modelSha256=hash_of(source.read(native)),
        imc=imc,imcVariant=variant,materialVariant=material,imcVfxId=imc_data[4+6*variant+4],
        imcAttachedVfxPlayback="unverified",scale=value_from_column(mirages,4,0),pap=pap,papSha256=hash_of(motion),
        skl=skl,skeletonSha256=hash_of(rig),takes=indices,scene=(folder/"actor.scn").relative_to(PROJECT).as_posix(),
        sources=pets.sources+mirages.sources+models.sources,petMirageSchema="https://raw.githubusercontent.com/xivdev/EXDSchema/latest/PetMirage.yml")


def main(reuse_vfx):
    PROOF.mkdir(parents=True,exist_ok=True)
    if not reuse_vfx:
        subprocess.run([sys.executable,PROJECT/"tools/asset_formats/prepare_conjurer_vfx.py","--job","class-adapters",
            "--tables",TABLES,"--sqpack",SQPACK,"--dotnet",DOTNET,"--bridge",BRIDGE,"--output",OUTPUT,
            "--sound-tool",CACHE/"enemies/animated-effects/audio-tool/bin/Release/net10.0/EnemyAudio.dll"],check=True)
    source=Source(SQPACK)
    actions=read_sheet(TABLES,"Action",SCHEMA,row_ids={9,25798})
    timelines=read_sheet(TABLES,"ActionTimeline",SCHEMA,row_ids={187,188}|{r["AnimationEnd"] for r in actions.rows.values()})
    jobs=read_sheet(TABLES,"ClassJob",row_ids={1,26})
    items=read_sheet(TABLES,"Item",row_ids={1601,2219,2142})
    proof={job:player(source,actions,timelines,jobs,items,job) for job in PLAYER_ACTIONS}
    proof["summonAppearance"]=pet(source)
    geometry=json.loads((OUTPUT/"pet/evidence.json").read_text("utf8"))
    proof["summonAppearance"]["mesh"]={k:geometry[k] for k in ("vertices","triangles","dependencies")}
    presentation=json.loads((OUTPUT/"presentation.json").read_text("utf8"))
    proof["assetTimelines"]={p:[{k:e[k] for k in ("tag","path","actorIndex","time","actorTime","trackTime") if k in e}
        for e in entries] for p,entries in presentation["timelines"].items()}
    proof["assetHashes"]={k:v["sha256"] for k,v in presentation["sources"].items()}
    audio=json.loads((OUTPUT/"audio-bindings.json").read_text("utf8"))
    proof["audio"]={p:{k:v[k] for k in ("index","duration","sourceSha256","decodedSha256")} for p,v in audio["decodedAudio"].items()}
    proof["tables"]=actions.sources+timelines.sources+jobs.sources+items.sources
    proof["officialGuides"]=["https://www.ffxiv.com.tw/web/intro/guide/battle/paladin/","https://www.ffxiv.com.tw/web/intro/guide/battle/summoner/"]
    proof["scope"]="c0101 presentation fixtures. The GLA bears its source starting sword and an eligible Maple Square Shield chosen for this test. The ACN book is its actual starting weapon; Pet/23 is the helper with actions 25841/25842 and PetMirage/4 provides Carbuncle's named appearance. Pet owner, world-spawn and despawn are not implemented as server events."
    write_json(PROOF/"source.json",proof)
    print({k:proof[k]["scene"] for k in ("GLA","ACN","summonAppearance")},flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reuse-vfx",action="store_true")
    main(parser.parse_args().reuse_vfx)
