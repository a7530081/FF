"""Read the TC character creator's eight job outfits and resolve their native gear/weapon models."""
from collections import defaultdict
import hashlib
import json
import re
import struct
import sys

from build_job_trials import PROJECT, TABLES, fields, save
from local_excel import read_sheet

sys.path.insert(0,str(PROJECT/"tools/engine_route"))
from prepare_town_npcs import Source

ARMOR=[("head","met",2),("body","top",3),("hands","glv",4),("legs","dwn",6),("boots","sho",7)]
ADVANCED={1:"PLD",2:"MNK",3:"WAR",4:"DRG",5:"BRD",6:"WHM",7:"BLM",26:"SMN"}


def armor(source, packed, slot_index, suffix, codes):
    equipment,variant=packed&65535,(packed>>16)&65535
    material,mask=source.material(equipment,slot_index,variant)
    folder=f"chara/equipment/e{equipment:04}"
    paths={}
    for code in codes:
        selected=int(code[1:])
        lineage=[selected]
        while True:
            model=f"{folder}/model/c{lineage[-1]:04}e{equipment:04}_{suffix}.mdl"
            if source.packed(model) is not None:
                break
            parent=source.deformers().get(lineage[-1],(0,))[0]
            assert parent and parent not in lineage,(code,model)
            lineage.append(parent)
        paths[code]={"nativeModel":model,"nativeRaceCode":f"c{lineage[-1]:04}","deformerRequired":len(lineage)>1}
    return {"equipmentId":equipment,"variant":variant,"materialVariant":material,"attributeMask":mask,
            "imcPath":f"{folder}/e{equipment:04}.imc","bodies":paths}


def weapon(source, packed):
    equip,body,variant=((packed>>shift)&65535 for shift in (0,16,32))
    folder=f"chara/weapon/w{equip:04}/obj/body/b{body:04}"
    path=f"{folder}/model/w{equip:04}b{body:04}.mdl"
    imc=f"{folder}/b{body:04}.imc"
    model=source.read(path)
    if source.packed(imc) is None:
        # The paired left monk weapon has its own model/material and no variant table.
        names=re.findall(rb"/(mt_[a-z0-9_]+\.mtrl)\x00",model)
        assert names and all(source.packed(f"{folder}/material/v{variant:04}/"+n.decode("ascii")) is not None for n in names)
        material,attrs,imc=variant,None,None
    else:
        raw=source.read(imc)
        count,mask=struct.unpack_from("<HH",raw)
        assert mask==1 and variant<=count
        material,_,attributes,_,_=struct.unpack_from("<BBHBB",raw,4+variant*6)
        attrs=attributes&1023
    return {"modelId":equip,"bodyId":body,"variant":variant,"materialVariant":max(material,1),"attributeMask":attrs,
            "imcPath":imc,"nativeModel":path,"nativeModelSha256":hashlib.sha256(model).hexdigest()}


def main():
    source=Source(TABLES.parents[2]/"game/sqpack")
    table=read_sheet(TABLES,"CharaMakeClassEquip")
    jobs=read_sheet(TABLES,"ClassJob")
    items=read_sheet(TABLES,"Item",source_columns={9,10,11,17,40,43,47,48})
    slots=read_sheet(TABLES,"EquipSlotCategory")
    lobby=read_sheet(TABLES,"Lobby",row_ids={2064,2065,2066,2067,2077})
    codes=sorted({r["modelRaceCode"] for r in json.loads((PROJECT/"config/characters/appearance.json").read_text("utf-8"))["identities"]})
    backrefs=defaultdict(list)
    for key in items.rows:
        item=fields(items,key)
        slot=next((i for i,val in fields(slots,item[17]).items() if val==1),None)
        for column in (47,48):
            if item[column] and item[9]:
                backrefs[(item[column],slot,column)].append({"itemId":key,"name":item[9],"iconId":item[10],
                    "equipLevel":item[40],"itemLevel":item[11],"itemModelColumn":column})
    outfits=[]
    for row_id in sorted(table.rows):
        row=fields(table,row_id)
        class_id=row[7]
        job=fields(jobs,class_id)[1]
        parts={}
        for col,(name,suffix,slot) in enumerate(ARMOR):
            packed=row[col]
            matches=backrefs.get((packed,slot,47),[])
            assert matches
            parts[name]={"sourceColumn":col,"packedModel":hex(packed),"matchingItems":matches,**armor(source,packed,col,suffix,codes)}
        for col,name in ((5,"mainHand"),(6,"offHand")):
            packed=row[col]
            if not packed:
                continue
            matches=backrefs.get((packed,0 if col==5 else 1,47),[]) if col==5 or class_id==1 else backrefs.get((packed,0,48),[])
            assert matches, (job,col,packed)
            parts[name]={"sourceColumn":col,"packedModel":hex(packed),"matchingItems":matches,**weapon(source,packed)}
        outfits.append({"sourceRowId":row_id,"classJobId":class_id,"job":job,"previewJob":ADVANCED[class_id],"parts":parts})
    assert len(outfits)==8
    save(PROJECT/"config/characters/job-preview-outfits.json",{"outfits":outfits})
    save(PROJECT/"evidence/client/creation/tc-job-preview-outfits.json",{
        "tables":{s.name:s.sources for s in (table,jobs,items,slots,lobby)},
        "sourceColumns":{"head":0,"body":1,"hands":2,"legs":3,"feet":4,"mainHand":5,"offHand":6,"classJob":7},
        "labels":{i:r["Column0"] for i,r in lobby.rows.items()},"nativeBodyCount":len(codes),
        "reference":"https://www.ffxiv.com.tw/web/intro/beginner/page01.html",
        "officialExampleImage":"https://www.ffxiv.com.tw/web/intro/beginner/images/page01/10.png",
        "note":"CharaMakeClassEquip contains packed models. Named Item rows sharing each slot/model are supplied for comparison; the native table does not grant items or identify a single retail item. Arcanist's set is Summoner."})
    for o in outfits:
        print(o["job"],o["parts"]["body"]["matchingItems"][0]["name"],o["parts"]["mainHand"]["matchingItems"][0]["name"])


if __name__=="__main__":
    main()
