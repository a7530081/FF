"""BLU spell reference from the local TC sheets (AozAction, AozActionTransient, Action, PlaceName, Quest).

No EXDSchema copy of AozAction/AozActionTransient exists in the repo, so the column meanings are INFERRED from the values
(each inference carries the check that supports it). Output: data/jobs/reference/blu-spells.json
"""
import collections
import json
from pathlib import Path

from build_job_trials import PROJECT, TABLES
from local_excel import read_sheet

OUT = PROJECT / "data/jobs/reference/blu-spells.json"


def main():
    az = read_sheet(TABLES, "AozAction")
    at = read_sheet(TABLES, "AozActionTransient")
    ids = {r["Column0"] for r in az.rows.values() if r["Column0"]}
    act = read_sheet(TABLES, "Action", row_ids=ids)
    pn = read_sheet(TABLES, "PlaceName", source_columns={0}).rows
    rows = [(k, az.rows[k], at.rows[k]) for k in sorted(az.rows) if az.rows[k]["Column0"]]
    qids = {t[c] for _, _, t in rows for c in ("Column3", "Column4") if t[c]}
    quests = read_sheet(TABLES, "Quest", row_ids=qids, source_columns={0}).rows
    gen = {a["id"]: a for a in json.loads((PROJECT / "data/jobs/generated/blu/actions.json").read_text("utf-8"))["actions"]}
    spells = []
    for k, a, t in rows:
        aid = a["Column0"]
        ar = act.rows[aid]
        g = gen.get(aid)
        loc = t["Column5"]
        spell = {
            "actionId": aid,
            "tcName": ar["Column0"],
            "aozRow": k,
            "spellNumber": t["Column6"],
            "stars": a["Column1"],
            "starsText": t["Column0"],
            "descriptionText": t["Column1"],
            "locationPlaceNameId": loc or None,
            "locationPlaceName": (pn.get(loc, {}).get("Column0") or None) if loc else None,
            "requiredForQuests": [{"id": q, "name": quests.get(q, {}).get("Column0")} for q in (t["Column3"], t["Column4"]) if q],
            "imageId": t["Column2"],
            "unknownEnumColumn7": t["Column7"],
            "unknownFlagColumns": [c for c in range(8, 20) if t[f"Column{c}"]],
            "actionUnlockLink": g["sheet"]["unlockLink"] if g else None,
            "actionUnlockLevel": g["sheet"]["unlockLevel"] if g else None,
        }
        spells.append(spell)
    nums = [s["spellNumber"] for s in spells]
    link_rule = all(s["actionUnlockLink"] == s["aozRow"] + 101 for s in spells)
    c7 = collections.Counter(s["unknownEnumColumn7"] for s in spells)
    c7_loc = {v: sum(1 for s in spells if s["unknownEnumColumn7"] == v and s["locationPlaceNameId"]) for v in c7}
    out = {
        "schemaVersion": 1,
        "generatedBy": "tools/job_audit/build_blu_spells.py",
        "sources": {"sheets": ["AozAction", "AozActionTransient", "Action", "PlaceName", "Quest"], "root": str(TABLES),
                    "schema": "none in the repo for AozAction/AozActionTransient; columns inferred (see columnInferences)"},
        "columnInferences": {
            "AozAction.Column0": "Action row id (all 124 resolve in Action and have ClassJob BLU in generated/blu)",
            "AozAction.Column1": "star rating 1-5; equals the stars in AozActionTransient.Column0 text for every row",
            "AozActionTransient.Column0": "attack type / element / rating text (verbatim)",
            "AozActionTransient.Column1": "flavour description; usually names the monster that uses the spell (verbatim)",
            "AozActionTransient.Column2": "image id 72201.. (one per spell, sequential with the AozAction row)",
            "AozActionTransient.Column3/4": "Quest ids (68729-68734, 69268-69272, 69525-69529, 70309-70312): BLU job quests. Inferred as 'quest that requires this spell' from upstream EXDSchema memory; meaning not proven locally",
            "AozActionTransient.Column5": "Inferred PlaceName id of a learning area (0 = none). 110 rows are non-zero; 100 resolve to a named PlaceName row whose name fits the monster in the description for the samples read (臭氣 -> 黑衣森林中央林區, 橡果炸彈 -> 黑衣森林北部林區, 高山氣流 -> 布雷福洛克斯野營地, 終有一死 -> 霧鬚王基地). 10 rows hold small ids (2, 5, 6, 10, 12, 14, 17) whose PlaceName text is empty, so the link target is NOT confirmed for them; they may point at another sheet",
            "AozActionTransient.Column6": f"spell number (No.) 1..{max(nums)}, {len(set(nums))} distinct of {len(nums)} rows",
            "AozActionTransient.Column7": "unknown enum 1-4; observed: value 1 (33 rows) and 4 (77) always go with a non-zero Column5, values 2 (13) and 3 (1) never do. Possibly a learn-type code; not proven",
            "AozActionTransient.Column8..19": "twelve booleans, unknown; column 8 true for 100 rows",
        },
        "checks": {
            "rowsWithAction": len(spells), "distinctSpellNumbers": len(set(nums)), "numberRange": [min(nums), max(nums)],
            "actionUnlockLinkEqualsAozRowPlus101": link_rule,
            "actionUnlockLinkEqualsAozRowPlus101Count": sum(1 for s in spells if s["actionUnlockLink"] == s["aozRow"] + 101),
            "actionUnlockLinkNote": "Action.UnlockLink is 101 + AozAction row for rows 1-123 and 461 for row 124; its target sheet is not identified here",
            "column7Distribution": dict(c7), "column7RowsWithLocation": c7_loc,
            "withLocation": sum(1 for s in spells if s["locationPlaceNameId"]),
            "withLocationNameResolved": sum(1 for s in spells if s["locationPlaceName"]),
            "withRequiredQuest": sum(1 for s in spells if s["requiredForQuests"]),
            "starsMatchText": all(("★" * s["stars"]) in s["starsText"] for s in spells),
        },
        "notInSheets": [
            "which monster teaches the spell: only prose in the description text (not a link column)",
            "how it is learned (being hit by the spell while a Blue Mage with the Mimic/learning rules, a Masked Carnivale clear, a trial or a dungeon): no field encodes the method",
            "level, area or fight of the monster per spell; drop or encounter tables",
            "the meaning of AozActionTransient columns 7-19 (the official guide gives no per-spell source either)",
        ],
        "spells": spells,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")
    print(json.dumps(out["checks"], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
