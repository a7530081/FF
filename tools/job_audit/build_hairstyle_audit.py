"""Compare the installed TC creation menu and aesthetician menu, preserving their unlock conditions."""
from collections import Counter
import json

from build_creation_identities import options
from build_job_trials import PROJECT, TABLES, save
from local_excel import read_sheet


def main():
    creator = read_sheet(TABLES, "CharaMakeType")
    salon = read_sheet(TABLES, "HairMakeType")
    styles = read_sheet(TABLES, "CharaMakeCustomize")
    lobby = read_sheet(TABLES, "Lobby", row_ids={234,235,236,237,639,640,641})
    referenced_items={r["Column2"] for r in styles.rows.values() if r["Column1"] in (639,640) and r["Column2"]}
    items=read_sheet(TABLES,"Item",row_ids=referenced_items)
    actions=read_sheet(TABLES,"ItemAction",row_ids={r["Column70"] for r in items.rows.values()})
    configs=json.loads((PROJECT/"config/characters/appearance.json").read_text("utf-8"))["identities"]
    menus=[]
    unlocks={}
    counts=Counter()
    for number, row in sorted(salon.rows.items()):
        assert row["Column0"] == 234
        config=configs[number]
        assert [row[f"Column{i}"] for i in (1109,1110,1111)] == [config[k] for k in ("raceId","tribeId","gender")]
        indices=[row[f"Column{i}"] for i in range(3,103) if row[f"Column{i}"]]
        assert len(indices)==row["Column105"] and len(indices)==len(set(indices))
        initial={i for _, i in options(creator.rows[number],234)}
        assert initial <= set(indices)
        choices=[]
        for index in indices:
            s=styles.rows[index]
            start=index in initial
            assert start == (not s["Column6"]) and start == (s["Column3"]==0)
            feature=s["Column4"]
            assert start or feature not in config["hairIds"]
            item_id, hint, unlock = s["Column2"],s["Column1"],s["Column3"]
            mode={0:"creation",639:"item",640:"event-or-item",641:"ceremony"}[hint]
            counts[mode]+=1
            choices.append({"id":feature,"customizeRowId":index,"iconId":s["Column0"],"requiredFaceId":s["Column5"],
                            "availableAtCreation":start,"unlockLink":unlock})
            if unlock and unlock not in unlocks:
                entry={"unlockLink":unlock,"type":mode,"hintLobbyId":hint,"hintItemId":item_id}
                if item_id:
                    item=items.rows[item_id]
                    action_id=item["Column70"]
                    entry.update(itemName=item["Column0"],itemActionId=action_id,itemActionVerified=False)
                    if action_id:
                        action=actions.rows[action_id]
                        assert (action["Column0"],action["Column1"])==(2633,unlock)
                        entry.update(itemActionType=action["Column0"],itemActionUnlockLink=action["Column1"],itemActionVerified=True)
                    else:
                        assert not item["Column0"]
                        entry["installedCondition"]="台服此 Item 列沒有名稱或可使用效果，僅保留美容師原始提示與解鎖編號。"
                elif mode!="ceremony":
                    raise ValueError(("Unexpected hair unlock without an item",number,index,unlock))
                unlocks[unlock]=entry
            elif unlock:
                assert (unlocks[unlock]["type"],unlocks[unlock]["hintItemId"])==(mode,item_id)
        menus.append({"sourceMenuId":number,"raceId":config["raceId"],"tribeId":config["tribeId"],"gender":config["gender"],
                      "newCharacterCount":len(initial),"aestheticianCount":len(choices),"styles":choices})
    report={"menus":menus,"unlockConditions":[unlocks[k] for k in sorted(unlocks)],"countsByCondition":counts,
            "lobby":{k:r["Column0"] for k,r in lobby.rows.items()},
            "sourceSheets":{s.name:s.sources for s in (creator,salon,styles,lobby,items,actions)},
            "refs":["https://raw.githubusercontent.com/xivdev/EXDSchema/latest/CharaMakeCustomize.yml",
                    "https://raw.githubusercontent.com/xivdev/EXDSchema/latest/HairMakeType.yml",
                    "https://store.finalfantasyxiv.com/ffxivstore/en-us/product/1176",
                    "https://na.finalfantasyxiv.com/uiguide/equipment/equipment-my/hairstyle_clip.html"]}
    save(PROJECT/"evidence/client/creation/tc-hairstyle-acquisition.json",report)
    print(dict(counts),len(unlocks),"distinct original unlocks")


if __name__=="__main__":
    main()
