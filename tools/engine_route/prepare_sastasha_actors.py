"""Restore source battle actors from the installed Sastasha models and take names."""
import argparse
import json
import sqlite3
from prepare_mounts import ACTOR, ENGINE, TABLES, Source, SQPACK, PROJECT, read_sheet, write_json, run
from prepare_story_battles import build_actor
from prepare_town_npcs import build
from prepare_player_motions import native_take
from prepare_quest_gear import weapon, socket

ROOT=PROJECT/"state/conversion-cache/sastasha"
SOURCE={
    411:("chara/monster/m0017/obj/body/b0001/model/m0017b0001.mdl",1,351,1204),
    417:("chara/demihuman/d1007/obj/equipment/e0001/model/d1007e0001_top.mdl",2,556,1206),
    418:("chara/demihuman/d1007/obj/equipment/e0002/model/d1007e0002_top.mdl",1,555,1207),
}

def madison():
    ref=sqlite3.connect((PROJECT/"state/reference-pack/ffxiv_codex_reference/ffxiv_tw_reference.sqlite3").as_uri()+"?mode=ro",uri=True)
    base=json.loads(ref.execute("select customization_bytes from bnpc_customize_reference_tw where bnpc_customize_id=282").fetchone()[0])
    original=read_sheet(TABLES,"BNpcCustomize",row_ids={282}).rows[282]
    assert list(base.values())==[original[f"Column{i}"] for i in range(len(base))]
    base["Scale"]=1.3
    slots=json.loads(ref.execute("select equipment_slots from npc_equip_reference_tw where npc_equip_id=458").fetchone()[0])
    names={"main_hand":"MainHand","off_hand":"OffHand","head":"Head","body":"Body","hands":"Hands","legs":"Legs","feet":"Feet","neck":"Neck"}
    equip={}
    raw=read_sheet(TABLES,"NpcEquip",row_ids={458}).rows[458]
    for col,(key,name) in enumerate(names.items()):
        value=slots[key]["model_encoding_raw"]
        value=sum(n<<(16*i) for i,n in enumerate(value)) if isinstance(value,list) else value
        assert raw[f"Column{8 if key=='neck' else col}"]==value
        equip["Model"+name]=value
        equip["Dye"+name]=slots[key]["dye1_stain_id"]
        equip["Dye2"+name]=slots[key]["dye2_stain_id"]
    src=Source(SQPACK)
    armor="chara/equipment/e0010/model/c0101e0010_top.mdl"
    assert src.packed(armor)
    options={"animations":{},"attachments":[]}
    prefix="chara/human/c0101/animation/a0001/bt_swd_sld/"
    for tag,pap,take in [("idle","resident/idle","cbbm_id0"),("fast_blade","ws/bt_swd_sld/wsh001","cbbm_ws01")]:
        if tag!="idle":
            from native_vfx import tmb
            entries=tmb(src.read("chara/action/ws/bt_swd_sld/wsh001.tmb"))["entries"]
            take=next(e["path"] for e in entries if e["tag"]=="C010" and e.get("actorIndex",0)==0)
        options["animations"][tag]=native_take(src,101,prefix+pap+".pap",take)
        assert options["animations"][tag]
    options["one_shots"]=["fast_blade"]
    atch=src.read("chara/xls/attachoffset/c0101.atch")
    for slot,mount in [("MainHand","swd"),("OffHand","sld")]:
        part=weapon(src,equip["Model"+slot]); native=part.pop("native")
        options["attachments"].append({**part,**socket(atch,mount),"native_path":native})
    out=ROOT/"actors/413"
    npc_name=read_sheet(TABLES,"BNpcName",row_ids={1382}).rows[1382]["Column0"]
    build(src,"sastasha","captain",{"base":base,"equipment":equip,"baseId":413,"residentName":npc_name,"title":"",
          "equipmentSource":"TC BNpcBase/413,416 → BNpcCustomize/282 & NpcEquip/458"},False,out,options)
    write_json(out/"binding.json",{"nativePath":armor,"variant":24,"nameId":1382,"baseIds":[413,416],
        "customize":282,"npcEquip":458,"nativeScale":1.3,"animatedScene":str(out/"captain.scn"),
        "animations":{"idle":"idle","attacks":{"sastasha-action.9":{"release":"fast_blade"}}}})

def actor(base_id):
    native,variant,aid,name_id=SOURCE[base_id]
    schema=PROJECT/"tools/job_audit/schemas"
    selected={aid,835} if base_id==418 else {aid}
    actions=read_sheet(TABLES,"Action",schema,row_ids=selected).rows
    casts=read_sheet(TABLES,"ActionCastTimeline",schema,row_ids={a["AnimationStart"] for a in actions.values()}).rows
    refs={a["AnimationEnd"] for a in actions.values()}|{r["Name"] for r in casts.values()}
    tls=read_sheet(TABLES,"ActionTimeline",schema,row_ids=refs).rows
    spec={"questId":f"BNpcBase/{base_id}","bnpcBaseId":base_id,"nativeModelPath":native,"nativeMaterialVariant":variant,
          "actions":[{"bossVisualActionId":i,"id":i,"bindingId":"sastasha-action."+str(i)} for i in sorted(selected)]}
    if base_id!=411:
        spec["motionSources"]={"resident":"demihuman.pap","idlePap":"chara/demihuman/d1007/animation/a0001/bt_common/resident/idle.pap",
                               "idleTake":"cbnm_id0","deathTake":None}
    src=Source(SQPACK)
    _,result=build_actor(src,spec,actions,casts,tls,ROOT)
    result["nameId"]=name_id
    result["baseId"]=base_id
    result["nativeScale"]=read_sheet(TABLES,"BNpcBase",row_ids={base_id}).rows[base_id]["Column0"]
    if base_id in (417,418):
        holder=ROOT/"actors"/str(base_id)
        parsed=json.loads((holder/"build.json").read_text("utf-8"))
        ref=read_sheet(TABLES,"NpcEquip",row_ids={338 if base_id==417 else 339}).rows
        equip=next(iter(ref.values()))
        atch=src.read("chara/xls/attachoffset/d1007.atch")
        parts=[]
        for col,mount in [("Column0","2sp"),("Column1","sld")]:
            if not equip[col]:continue
            part=weapon(src,equip[col]); native_weapon=part.pop("native")
            parts.append({**part,**socket(atch,mount),"native_path":native_weapon,"sourceNpcEquip":338 if base_id==417 else 339})
        clips=dict(parsed["clips"])
        clips["idle"]=clips.pop(parsed["idle"])
        settings={"rig_clip":"idle","animations":clips,"parts":[parsed["part"]],"attachments":parts,"partial_skeletons":[],
                  "one_shots":[v["release"] for v in result["animations"]["attacks"].values()],
                  "npc_manifest":{"model":"d1007","race_model":"d1007","nativeModelPath":native}}
        write_json(holder/"equipped.json",settings)
        run([ENGINE/"godot/Godot_v4.7.2-stable_win64_console.exe","--headless","--log-file",holder/"equipped.log","--path",ACTOR,
             "--script","build_actor.gd","--",holder/"equipped.json",holder/"equipped.scn",holder/"equipped-evidence.json"])
        result["animatedScene"]=str(holder/"equipped.scn")
        result["animations"]["idle"]="idle"
        result["attachments"]=parts
    write_json(ROOT/"actors"/str(base_id)/"binding.json",result)
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base",choices=[str(i) for i in SOURCE]+["413","index"])
    args=parser.parse_args()
    if args.base=="index":
        lookup={}
        for file in sorted((ROOT/"actors").glob("*/binding.json")):
            row=json.loads(file.read_text("utf-8"))
            key=row["nativePath"]+(f"@v{row['variant']:04d}" if row["variant"]!=1 else "")
            lookup[key]=row
        write_json(ROOT/"enemies.json",lookup)
    elif args.base=="413": madison()
    else:
        actor(int(args.base))
