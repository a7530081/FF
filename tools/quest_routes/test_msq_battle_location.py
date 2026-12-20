"""Local TC checks for MSQ 5xxx content locations. No client or host needed."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "story"))
import _msq_schema as tc
import msq_batch as batch
import msq_battle_location as loc


EXD = batch.ROOT.parent / "素材提取/named_tables/exd"


def source(q):
    # 70057 and 70058 are outside the baseline delta. Use exactly the
    # same two source documents as batch.context for those quests.
    if q in batch.inventory(batch.ROOT):
        return batch.context(batch.ROOT, q)
    return dict(id=q, raw=batch.read(batch.ROOT, f"data/story/scenes/{q}.json"),
                story=batch.read(batch.ROOT, f"data/story/msq/quests/{q}.json"))


class BattleLocations(unittest.TestCase):
    def test_all_surveyed_instance_content_rows(self):
        rows = batch.read(batch.ROOT, "data/story/msq/quest-battle-survey.json")["battles"]
        expected = {row["questBattleId"]: row["questId"] for row in rows if 5000 <= row["questBattleId"] < 6000}
        self.assertEqual(set(expected), set(loc._INDEX))
        self.assertEqual(len(expected), 33)
        for battle, q in expected.items():
            with self.subTest(quest=q):
                result, = loc.locations(source(q))
                self.assertEqual(result["battle"], battle)
                self.assertEqual(result["bgKey"], result["bg"].split("/")[-1])
                self.assertIs(type(result["scene"]), int)
                self.assertIs(type(result["seq"]), int)

    @unittest.skipUnless(EXD.is_dir(), "TC EXD tables not present on this machine")
    def test_native_double_links(self):
        duties = tc.read(EXD, "InstanceContent", rows=set(loc._INDEX))
        matches = tc.read(EXD, "ContentFinderCondition", rows={r[0] for r in loc._INDEX.values()})
        territories = tc.read(EXD, "TerritoryType", rows={r[1] for r in loc._INDEX.values()})
        for battle, (cfc, area, code, bg) in loc._INDEX.items():
            with self.subTest(battle=battle):
                d, c, t = duties[battle], matches[cfc], territories[area]
                self.assertEqual((d["Column0"], d["Column8"]), (7, cfc))
                self.assertEqual((c["Column2"], c["Column3"], c["Column45"]), (1, battle, 7))
                self.assertEqual((c["Column1"], c["Column0"]), (area, code))
                self.assertEqual((t["Column10"], t["Column0"], t["Column1"]), (cfc, code, bg))

    def test_director_anchors_override_dispatch_guesses(self):
        for q, expected in ((67775, (5001, 167, 533, "r1f1", 13, 2)),
                            (70209, (5065, 910, 1120, "m5f2", 11, 1)),
                            (70478, (5075, 998, 1213, "x6t1", 6, 2))):
            row, = loc.locations(source(q))
            self.assertEqual(tuple(row[k] for k in ("battle", "cfc", "territory", "bgKey", "scene", "seq")), expected)
        for q, seq in ((70000, 5), (70058, 6)):
            self.assertEqual(loc.locations(source(q))[0]["seq"], seq)

    def test_native_transition_audit(self):
        plans = batch.read(batch.ROOT, "work/codex/expansion-handoff/battle-transitions/verified.json")["plans"]
        confirmed = [plan for plan in plans if plan["Content"] in loc._INDEX]
        self.assertEqual(len(confirmed), 29)
        for plan in confirmed:
            row, = loc.locations(source(plan["Quest"]))
            self.assertEqual((row["battle"], row["seq"], row["scene"], row["cfc"], row["territory"]),
                             (plan["Content"], plan["Stage"], plan["Scene"], plan["Cfc"], plan["Area"]))

    def test_unbound_or_ambiguous_script_does_not_erase_location(self):
        ctx = source(67775)
        expected, = loc.locations(ctx)
        raw = deepcopy(ctx["raw"])
        raw["scenes"].append(deepcopy(raw["scenes"][13]))
        self.assertEqual(loc.locations(dict(ctx, raw=raw)), [dict(expected, scene=None)])
        raw = deepcopy(ctx["raw"])
        hook = raw["hooks"]["IsAcceptDirectorResult"]["steps"]
        hook.append(deepcopy(hook[0]))
        self.assertEqual(loc.locations(dict(ctx, raw=raw)), [dict(expected, seq=None)])
        raw.pop("scenes")
        raw.pop("hooks")
        self.assertEqual(loc.locations(dict(ctx, raw=raw)), [dict(expected, scene=None, seq=None)])

    def test_wrong_arena_and_other_battle_families_are_not_admitted(self):
        ctx = source(70478)
        raw = deepcopy(ctx["raw"])
        raw["defines"]["TERRITORYTYPE0"]["value"] = 1186
        self.assertEqual(loc.locations(dict(ctx, raw=raw)), [])
        story = deepcopy(ctx["story"])
        story["content"]["questBattles"][0]["questBattleId"] = 75
        self.assertEqual(loc.locations(dict(ctx, story=story)), [])


if __name__ == "__main__":
    unittest.main()
