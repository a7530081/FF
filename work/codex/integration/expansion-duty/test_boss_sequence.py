"""No hosts, test actors, save data or network. Optional native check uses TC sheets."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import boss_sequence as s


class Sequence(unittest.TestCase):
    def test_ordered_keys_and_objectives(self):
        expected = {
            896: [(11992, 15614, 35222), (10308, 14705, 35224), (11995, 15074, 35226)],
            824: [(12699, 16729, 38101), (12703, 16733, 38103), (12705, 16735, 38105)],
            844: [(11241, 14457, 32801), (11239, 14444, 32803), (11238, 14017, 32805)],
        }
        for cfc, rows in expected.items():
            with self.subTest(cfc=cfc):
                result = s.inspect(cfc)
                actual = [(b["nameId"], b["baseId"], b["objectiveRow"]) for b in result["bosses"]]
                self.assertEqual(rows, actual)
                self.assertEqual([o["id"] for o in result["objectives"]],
                                 [j for _, _, i in rows for j in (i-1, i)])
                self.assertFalse(result["victoryBound"] or result["nativeChecked"])
                self.assertEqual([b["evidence"] for b in result["bosses"]],
                                 ["area-order-inference", "area-order-inference", "literal-name"])

    def test_order_of_serialization_is_not_order_of_combat(self):
        duty, roles, identity = s.sources(896)
        first = s.reconcile(896, duty, roles, identity)
        duty["boss"]["midBosses"].reverse()
        self.assertEqual(first, s.reconcile(896, duty, roles, identity))
        refs = duty["boss"]["lodestoneBosses"]
        refs[0]["en"], refs[1]["en"] = refs[1]["en"], refs[0]["en"]
        with self.assertRaisesRegex(ValueError, "section and module"):
            s.reconcile(896, duty, roles, identity)

    def test_false_match_with_same_name(self):
        for key, value in (("bnpcBase", 9020), ("modelChara", 480), ("bnpcBase", 16729)):
            with self.subTest(key=key, value=value):
                duty, roles, identity = s.sources(824)
                duty["boss"]["finalBody"][key] = value
                with self.assertRaisesRegex(ValueError, "wrong body"):
                    s.reconcile(824, duty, roles, identity)

    def test_missing_or_duplicated_support(self):
        for mode in ("duplicate", "missing", "no-observation"):
            duty, roles, identity = s.sources(896)
            pair = next(x for x in identity["pairs"] if x["nameId"] == 11995)
            if mode == "duplicate":
                identity["pairs"].append(pair)
            elif mode == "missing":
                identity["pairs"].remove(pair)
            else:
                pair["matchingRows"] = 0
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                s.reconcile(896, duty, roles, identity)

    def test_changed_goal_or_result(self):
        for key in ("order", "name", "different-duty", "result"):
            duty, roles, identity = s.sources(824)
            if key == "order":
                roles["objectives"].reverse()
            elif key == "name":
                duty["objectiveText"]["rows"][-1]["text"] = "打倒卡德由夜鳥"
            elif key == "different-duty":
                identity["territory"] = 1097
            else:
                duty["completion"]["finalDeathBinding"] = 16735
            with self.subTest(key=key), self.assertRaises(ValueError):
                s.reconcile(824, duty, roles, identity)

    def test_ambiguous_first_boss(self):
        with self.assertRaisesRegex(ValueError, "OPEN"):
            s.inspect(714)

    def test_local_sheets(self):
        sys.path.insert(0, str(s.ROOT / "tools/job_audit"))
        from build_job_trials import TABLES
        if not TABLES.is_dir():
            self.skipTest("native sheets unavailable")
        reports = [s.inspect(key) for key in s.ROUTES]
        checked = s.native(reports)
        self.assertTrue(all(x["nativeChecked"] and not x["victoryBound"] for x in checked))
        header = (TABLES / "ContentTodo.exh").read_bytes()
        page = (TABLES / "ContentTodo_0.exd").read_bytes()
        with self.assertRaisesRegex(ValueError, "bad ContentTodo index"):
            s.todo_ids(header, page[:32], 58)


if __name__ == "__main__":
    unittest.main()
