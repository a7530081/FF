"""Build the TC starter bow, quiver, attachment offsets and four ranged actions."""
import hashlib
import json
import struct
from pathlib import Path

from prepare_marauder_motion import prepare
from native_vfx import tmb
from prepare_mounts import ACTOR, ENGINE, PROJECT, SQPACK, TABLES, XAT, Source, read_sheet, run, write_json
from prepare_quest_gear import bow_arrow, socket, weapon
from prepare_starter_weapon import value_from_column
from prepare_town_npcs import WORK


def main():
    source = Source(SQPACK)
    jobs = read_sheet(TABLES,"ClassJob",row_ids={5})
    item_id = value_from_column(jobs,5,31)
    items = read_sheet(TABLES,"Item",row_ids={item_id})
    item_name = items.rows[item_id]["Column0"]
    atch = source.read("chara/xls/attachoffset/c0101.atch")
    actor = PROJECT/"state/conversion-cache/c0101"
    config = json.loads((actor/"source-config-starter-materials.json").read_text("utf-8"))
    parts = []
    for column,kind in [(47,"2bw"),(48,"qvr")]:
        value = value_from_column(items,item_id,column)
        model = weapon(source,value)
        native = model.pop("native")
        parts.append({**model,**socket(atch,kind),"native_path":native,"item_id":item_id,
            "item_name":item_name,"sourceColumn":column,"packedModel":hex(value),
            "nativeModelSha256":hashlib.sha256(source.read(native)).hexdigest()})
    bow_arrow(parts[0])
    windows={}
    for action,timeline in [(97,"wsh001"),(98,"wsh002"),(100,"wsh003")]:
        raw=source.read(f"chara/action/ws/bt_2bw_emp/{timeline}.tmb")
        times=[]
        for e in tmb(raw)["entries"]:
            if e["tag"]!="C043" or e["actorIndex"]!=0:continue
            duration,unknown,kind,weapon_id,body_id,variant=struct.unpack_from("<IIIHHI",raw,e["offset"]+12)
            if (unknown,kind,weapon_id,body_id,variant)!=(0,1,0,0,0):
                raise ValueError("Unexpected C043 weapon change")
            times.append([e["actorTime"]+e["trackTime"]+e["time"],duration])
        windows[str(action)]=times
    config["npc_manifest"]={"nocked_arrow_windows":windows}
    config["attachments"] = parts
    config["appearance_items"].update(main_hand=item_id,main_hand_provenance=f"ClassJob5 -> Item{item_id} ModelMain and ModelSub")
    recipe = actor/"source-config-archer.json"
    write_json(recipe,config)
    prepare("ARC",TABLES,XAT,WORK/"asset_formats/havok/skl_c0101b0001.sklb.hkt")
    run([ENGINE/"godot/Godot_v4.7.2-stable_win64_console.exe","--headless","--log-file",actor/"archer-build.log",
         "--path",ACTOR,"--script","build_actor.gd","--",recipe,actor/"player-archer.scn",actor/"archer-build.json"])
    write_json(PROJECT/"evidence/client/starter-arc-source.json",{
        "classJob":5,"starterItem":item_id,"itemName":item_name,"parts":parts,"tables":jobs.sources+items.sources,
        "attachmentTableSha256":hashlib.sha256(atch).hexdigest(),"officialGuide":"https://www.ffxiv.com.tw/web/intro/guide/battle/bard/",
        "scene":"state/conversion-cache/c0101/player-archer.scn","nockedArrowWindows":windows,
        "visibilitySource":"https://github.com/0ceal0t/Dalamud-VFXEditor/blob/49012104303caae373ac4b37b385a3affedca472/VFXEditor/Formats/TmbFormat/Entries/C043.cs",
        "arrowScope":"The bow MDL labels one primitive atr_arrow. Its tip points along negative X. Source TMB C043 type 1 removes an attribute for these intervals. Pairing this command with the arrow is inferred from the named mesh and shot timing."})


if __name__ == "__main__":
    main()
