"""Resolve the TC Quest reward arrays and their native Item/slot/class/appearance data."""
import json
from collections import Counter
from build_job_trials import PROJECT, TABLES, fields, save
from local_excel import read_sheet


SLOTS = ["weapon","offhand","head","body","hands","waist","legs","boots","ears","neck","wrists","ring","ring","soul"]


def key(item_id, hq=False, stain=0, crystals=()):
    return (("soul." if item_id in crystals else "item.") + str(item_id)
            + (".hq" if hq else "") + (f".d{stain}" if stain else ""))


def main():
    jobs = json.loads((PROJECT/"data/jobs/job-quests.json").read_text("utf-8"))
    story = json.loads((PROJECT/"config/story/campaign.json").read_text("utf-8"))
    ids = {q["questId"] for q in jobs["jobQuests"]} | {q["id"] for ch in story["chapters"] for q in ch["quests"]}
    crystals = {j["soulCrystalItemId"] for j in jobs["jobQuestIndex"]}
    quests = read_sheet(TABLES,"Quest",row_ids=ids)
    variants = {(i,False,0) for i in crystals}
    variants.update((i,False,0) for i in (4758,5291))
    for path in (PROJECT/"config/dungeons").glob("*.json"):
        duty=json.loads(path.read_text("utf-8"))
        variants.update((i,False,0) for i in duty.get("adventure",{}).get("nativeEquipment",[]))
    rewards = []
    for id in sorted(ids):
        row = fields(quests,id)
        if row[1451] != 1:
            raise ValueError(f"Unknown source reward table for {id}, type {row[1451]}")
        def grants(first, length, count, hq, stain):
            group = []
            for j in range(length):
                if not row[first+j]: continue
                variant = (row[first+j],bool(row[hq+j]),row[stain+j])
                variants.add(variant)
                assert row[count+j] > 0
                group.append({"itemKey":key(*variant,crystals),"quantity":row[count+j]})
            return group
        rewards.append({"questId":id,"gil":row[1442],"fixed":grants(1452,7,1459,1466,1473),
                        "options":grants(1480,5,1485,1490,1495)})
    items = read_sheet(TABLES,"Item",row_ids={i for i,_,_ in variants})
    slots = read_sheet(TABLES,"EquipSlotCategory")
    cats = read_sheet(TABLES,"ClassJobCategory")
    classes = read_sheet(TABLES,"ClassJob")
    definitions = []
    for id,hq,stain in sorted(variants):
        item = fields(items,id)
        layout = fields(slots,item[17])
        allowed_slots = [s for i,s in enumerate(SLOTS) if layout[i] == 1]
        job_ids = fields(cats,item[43])
        allowed_jobs = [fields(classes,c)[1] for c in classes.rows if job_ids.get(c+1) and fields(classes,c)[1]]
        slot = allowed_slots[0] if allowed_slots else None
        vitality = sum(item[i+1] for i in range(59,71,2) if item[i]==3)
        definitions.append({"id":key(id,hq,stain,crystals),"sourceItemId":id,"name":item[9]+(" HQ" if hq else ""),
            "slot":slot,"requiredLevel":max(1,item[40]),"itemLevel":item[11],"iconId":item[10],"allowedJobs":allowed_jobs,
            "bonusHealth":min(600,vitality*3),"weaponPower":max(item[51],item[52]) if slot=="weapon" else 0,
            "defense":(item[57]+item[58])//2,"physicalDefense":item[57],"magicalDefense":item[58],
            "collectible":bool(item[90] and item[47] and slot and slot!="soul"),"modelMain":str(item[47]),"modelSub":str(item[48]),
            "stain":stain,"hq":hq,"occupiedSlots":[s for i,s in enumerate(SLOTS) if layout[i]==-1]})
    save(PROJECT/"data/jobs/quest-rewards.json",{"schemaVersion":1,"questRewards":rewards,"nativeItems":definitions})
    save(PROJECT/"evidence/jobs/quest-reward-sources.json",{"quests":len(rewards),"nativeItemVariants":len(definitions),
        "slots":dict(Counter(d["slot"] or "inventory" for d in definitions)),
        "questSourceColumns":{"gil":1442,"rewardType":1451,"fixed":[1452,1458],"count":[1459,1465],"hq":[1466,1472],
                              "stain":[1473,1479],"optional":[1480,1484],"optionalCount":[1485,1489],"optionalHq":[1490,1494],"optionalStain":[1495,1499]},
        "itemSourceColumns":{"displayName":9,"icon":10,"itemLevel":11,"equipSlotCategory":17,"level":40,"classJobCategory":43,
            "modelMain":47,"modelSub":48,"physicalPower":51,"magicalPower":52,"baseParamPairs":[59,70],"glamour":90},
        "balance":"Three local HP per point of source VIT (max 600 per item). Native weapon power above 8 adds 1% damage/healing per point. Physical or magical defense follows the incoming attack kind: total/(total+1000), capped at 40%. Untyped field/status damage uses the mean multiplier.",
        "references":["https://github.com/xivdev/EXDSchema/blob/latest/Quest.yml"],
        "tables":{s.name:s.sources for s in (quests,items,slots,cats,classes)}})


if __name__ == "__main__":
    main()
