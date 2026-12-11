"""Rebuild Taiwanese territory flight requirements and verified ground-current placements."""
from collections import defaultdict

from build_job_trials import PROJECT, TABLES, save
from local_excel import read_sheet


def main():
    def rows(name, ids=None):
        return read_sheet(TABLES, name, row_ids=ids).rows

    groups = rows("AetherCurrentCompFlgSet")
    currents = rows("AetherCurrent")
    territories = rows("TerritoryType")
    names = rows("PlaceName")
    quests = rows("Quest", {r["Column0"] for r in currents.values() if r["Column0"]})
    objects = defaultdict(list)
    for obj_id, row in rows("EObj").items():
        if row["Column0"] in currents:
            objects[row["Column0"]].append(obj_id)
    wanted = {obj for candidates in objects.values() for obj in candidates}
    levels = defaultdict(list)
    for level_id, row in rows("Level").items():
        if row["Column5"] in wanted:
            levels[row["Column8"], row["Column5"]].append((level_id, row))

    sets = []
    for group, row in groups.items():
        owner = row["Column0"]
        if not owner:
            continue
        assert territories[owner]["Column25"] == group
        zones = [{"id": i, "name": names[t["Column9"]]["Column0"], "exVersion": t["Column22"]}
                 for i, t in territories.items() if t["Column25"] == group]
        entries = []
        for slot in range(1, 16):
            current = row[f"Column{slot}"]
            if not current:
                continue
            quest_id = currents[current]["Column0"]
            entry = {"id": current}
            if quest_id:
                entry.update(questId=quest_id, questName=quests[quest_id]["Column0"])
            else:
                [(obj, level_id, placement)] = [(obj, level_id, v) for obj in objects[current]
                    for level_id, v in levels[owner, obj]]
                entry.update(eObjId=obj, levelId=level_id, position=[placement[f"Column{k}"] for k in range(3)])
            entries.append(entry)
        assert entries and zones
        sets.append({"id": group, "territories": zones, "currents": entries})
    save(PROJECT / "config/travel/flight.json", {"groups": sets,
        "source": "本機台服 TerritoryType → AetherCurrentCompFlgSet → AetherCurrent.Quest；野外調和點依 EObj.Data → Level.Object 及相同 TerritoryType 定位。",
        "arrPatchNotes": "https://na.finalfantasyxiv.com/lodestone/topics/detail/c2f8c5ba14d9cfaa09d5aab63c5c2da260eae21a",
        "expansionPatchNotes": "https://na.finalfantasyxiv.com/lodestone/topics/detail/464263b3ce6026cdf98a49bf8f98c204c6199e5a"})
    print(f"{len(sets)} flight groups, {sum(len(s['territories']) for s in sets)} territories")


if __name__ == "__main__":
    main()
