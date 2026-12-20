"""Offline checks for resident QuestBattle location, prompt and result evidence."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
from msq_battle_resident import locations


def context(quest=69174):
    return batch.context(batch.ROOT, quest)


def resident_quests():
    inventory = batch.inventory(batch.ROOT)
    survey = batch.read(batch.ROOT, "data/story/msq/quest-battle-survey.json")
    return {r["questId"] for r in survey["battles"]
            if r["questId"] in inventory and 1 <= r["questBattleId"] < 5000}


class ResidentLocations(unittest.TestCase):
    def test_sources_and_director_sequence(self):
        self.assertEqual(locations(context()), [
            dict(battle=192, cfc=665, territory=864, bgKey="n4f2",
                 bg="ex3/01_nvt_n4/fld/n4f2/level/n4f2", scene=3, seq=1)])
        # The preliminary interaction assignment for 67142 is at sequence zero.
        self.assertEqual(locations(context(67142)), [
            dict(battle=108, cfc=397, territory=457, bgKey="r1fc",
                 bg="ffxiv/roc_r1/fld/r1fc/level/r1fc", scene=5, seq=1)])
        self.assertEqual(locations(context(69218)), [])  # Separate 5xxx content.
        self.assertEqual(locations(context(69175)), [])
        quests = resident_quests()
        self.assertEqual(len(quests), 24)
        for quest in quests:
            with self.subTest(quest=quest):
                row, = locations(context(quest))
                self.assertIsInstance(row["scene"], int)
                self.assertIsInstance(row["seq"], int)

    def test_reject_foreign_identity_territory_and_definition(self):
        for field in ("quest", "reverse", "territory", "background", "binding", "param", "duplicate"):
            with self.subTest(field=field):
                ctx = context()
                content = ctx["story"]["content"]
                link, = content["questBattles"]
                if field == "quest":
                    ctx["raw"] = context(67142)["raw"]
                elif field == "reverse":
                    link["linkedQuest"] = 69167
                elif field == "territory":
                    link["territoryIds"] = [814]
                elif field == "background":
                    content["territoryParams"][0]["bg"] = "ex3/other/level/n4f2"
                elif field == "binding":
                    ctx["raw"]["defines"]["QUESTBATTLE0"]["value"] = 191
                elif field == "param":
                    next(p for p in ctx["story"]["questParams"]
                         if p["instruction"] == "TERRITORYTYPE0")["value"] = 814
                else:
                    content["questBattles"].append(deepcopy(link))
                self.assertEqual(locations(ctx), [])

    def test_missing_or_ambiguous_evidence_never_borrows_a_result(self):
        ctx = context()
        scenes = ctx["raw"]["scenes"]
        prompt = next(s for s in scenes if s["scene"] == 3)
        scenes.append(deepcopy(prompt))
        self.assertIsNone(locations(ctx)[0]["scene"])
        scenes.pop()
        op = next(v for v in prompt["steps"] if v["method"] == "YesNoQuestBattle")
        op["args"] = [{"define": "QUESTBATTLE1"}]
        self.assertIsNone(locations(ctx)[0]["scene"])
        guard = ctx["raw"]["hooks"]["IsAcceptDirectorResult"]["steps"]
        old = guard[0]["condition"]
        for other in (old.replace("BATTLE_1", "BATTLE_2"), old.replace("SEQ_1", "SEQ_4"), ""):
            guard[0]["condition"] = other
            self.assertIsNone(locations(ctx)[0]["seq"])
        guard[0]["condition"] = old
        guard.append(deepcopy(guard[0]))
        self.assertIsNone(locations(ctx)[0]["seq"])
        del ctx["raw"]["hooks"]["IsAcceptDirectorResult"]
        self.assertIsNone(locations(ctx)[0]["seq"])

    def test_local_tc_sheet_round_trip(self):
        exd = batch.ROOT.parent / "素材提取/named_tables/exd"
        if not (exd / "QuestBattleResident.exh").is_file():
            self.skipTest("local TC sheets unavailable")
        sys.path.insert(0, str(batch.ROOT / "tools/job_audit"))
        try:
            from local_excel import read_sheet
        finally:
            sys.path.pop(0)

        rows = {q: locations(context(q))[0] for q in resident_quests()}
        ids = {r["battle"] for r in rows.values()}
        quests = read_sheet(exd, "Quest", row_ids=set(rows), source_columns=set(range(50, 150)))
        cols = {c["sourceColumn"]: c["name"] for c in quests.columns}
        battle = read_sheet(exd, "QuestBattle", row_ids=ids, source_columns={0})
        owner = battle.columns[0]["name"]
        resident = read_sheet(exd, "QuestBattleResident", row_ids=ids).rows
        finder = read_sheet(exd, "ContentFinderCondition", row_ids={r["cfc"] for r in rows.values()}).rows
        zones = read_sheet(exd, "TerritoryType", row_ids={r["territory"] for r in rows.values()}).rows
        for quest, row in rows.items():
            with self.subTest(quest=quest):
                raw = quests.rows[quest]
                params = {raw[cols[i]]: raw[cols[i + 50]] for i in range(50, 100)}
                qb, cfc, zone = row["battle"], row["cfc"], row["territory"]
                self.assertEqual((params["QUESTBATTLE0"], params["TERRITORYTYPE0"]), (qb, zone))
                self.assertEqual(battle.rows[qb][owner], quest)
                self.assertEqual(resident[qb]["Column0"], cfc)
                self.assertEqual((finder[cfc]["Column53"], finder[cfc]["Column54"]), (zone, qb))
                place = zones[zone]
                self.assertEqual((place["Column11"], place["Column13"], place["Column19"]), (cfc, qb, 9))
                self.assertEqual(place["Column0"], finder[cfc]["Column43"])
                self.assertEqual(place["Column1"], row["bg"])
                self.assertEqual(place["Column1"].rsplit("/", 1)[-1], row["bgKey"])


if __name__ == "__main__":
    unittest.main()
