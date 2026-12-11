"""Verify every registered main hand against the installed TC Item and ClassJobCategory records."""
import json
from build_job_trials import PROJECT, TABLES, fields, read_sheet, save


def main():
    definitions = json.loads((PROJECT / "data/jobs/quest-rewards.json").read_text("utf-8"))["nativeItems"]
    weapons = [entry for entry in definitions if entry["slot"] == "weapon"]
    items = read_sheet(TABLES, "Item", row_ids={w["sourceItemId"] for w in weapons}, source_columns={9, 17, 40, 43})
    categories = read_sheet(TABLES, "ClassJobCategory")
    classes = read_sheet(TABLES, "ClassJob", source_columns={1, 31})
    slots = read_sheet(TABLES, "EquipSlotCategory", source_columns={0})
    names = {number: fields(classes, number)[1] for number in classes.rows}
    rows = []
    for weapon in weapons:
        item = fields(items, weapon["sourceItemId"])
        category = fields(categories, item[43])
        allowed = [job for number, job in names.items() if job and category.get(number + 1)]
        assert fields(slots, item[17])[0] == 1
        assert allowed and allowed == weapon["allowedJobs"] and item[40] == weapon["requiredLevel"], weapon["id"]
        rows.append({"id": weapon["id"], "itemId": weapon["sourceItemId"], "name": item[9],
                     "requiredLevel": item[40], "classJobCategoryId": item[43], "allowedJobs": allowed})
    by_id = {w["itemId"]: w for w in rows}
    starters = {}
    hub_keys = {"THM": "starter.thm.staff", "CNJ": "starter.cnj.cane", "MRD": "starter.mrd.axe", "ARC": "item.1889"}
    for number, job in names.items():
        if job in hub_keys:
            item_id = fields(classes, number)[31]
            assert job in by_id[item_id]["allowedJobs"]
            starters[hub_keys[job]] = {"classJobId": number, "itemId": item_id, "allowedJobs": by_id[item_id]["allowedJobs"]}
    assert len(starters) == len(hub_keys)
    save(PROJECT / "evidence/jobs/weapon-compatibility.json", {
        "verifiedMainHands": len(rows), "starters": starters, "weapons": rows,
        "links": {"starter": "ClassJob[31] -> Item", "equipSlot": "Item[17] -> EquipSlotCategory[0]",
                  "level": "Item[40]", "job": "Item[43] -> ClassJobCategory[ClassJob row + 1]"},
        "tables": {s.name: s.sources for s in (classes, items, slots, categories)}})


if __name__ == "__main__":
    main()
