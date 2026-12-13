"""Tests for check_e27_2x_a.py: current data passes, mutations are each reported. Run: python -I -B -X utf8 tests/E27Duty2xA/test_check_e27_2x_a.py"""
import copy, json, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/e27"))
import check_e27_2x_a as ck  # noqa: E402

HERE = ck.HERE  # data/original-client/duties/e27-2x-a

CTX = ck.Ctx(ck.find_repo(HERE))
DOCS = ck.check_dir(HERE, CTX)[1]


def mutate(cfc, fn):
    d = copy.deepcopy(DOCS[cfc])
    fn(d)
    return [i["issue"] for i in ck.check_doc(d, CTX)]


class T(unittest.TestCase):
    def test_current_data_clean(self):
        self.assertEqual(ck.check_dir(HERE, CTX)[0], [])

    def test_states(self):
        st = {c: d["registration"]["state"] for c, d in DOCS.items()}
        self.assertEqual([c for c, s in st.items() if s == "held"], [21, 23, 25])
        for d in DOCS.values():
            self.assertIsNone(d["completion"]["finalDeathBinding"])
            self.assertFalse(d["registration"]["enabled"])

    def test_name_changed(self):
        self.assertIn("displayName differs from BNpcName Column0", mutate(17, lambda d: d["boss"].update(displayName="賽蓮 ")))

    def test_enabled(self):
        self.assertIn("must stay default-off", mutate(17, lambda d: d["registration"].update(enabled=True)))

    def test_binding_set(self):
        self.assertIn("death binding / clear sequence must stay OPEN", mutate(17, lambda d: d["completion"].update(finalDeathBinding={"x": 1})))

    def test_helper_as_final(self):
        def f(d):
            d["boss"]["finalBody"].update(bnpcBase=434, modelChara=480, rank=0)
        r = mutate(17, f)
        self.assertIn("helper ModelChara 480 used as a credited body", r)
        self.assertIn("final body is not rank 2", r)

    def test_rank_changed(self):
        self.assertIn("modelChara/rank differ from BNpcBase", mutate(18, lambda d: d["boss"]["finalBody"].update(rank=6)))

    def test_held_with_final(self):
        self.assertIn("held duty must have no final body", mutate(21, lambda d: d["boss"].update(finalBody=copy.deepcopy(d["boss"]["heldBodies"][0]))))

    def test_registered_without_final(self):
        self.assertIn("registered-inert needs a final body", mutate(22, lambda d: d["boss"].update(finalBody=None)))

    def test_conflict_registered(self):
        self.assertIn("conflicting / name-only verdict cannot be registered", mutate(22, lambda d: d["boss"].update(nameVerdict="candidate-conflicting")))

    def test_ic_link_changed(self):
        self.assertIn("icLinkColumn38 differs from sheet", mutate(19, lambda d: d["boss"]["icLinkColumn38"].update(value=2347)))

    def test_text_row_changed(self):
        self.assertIn("textRow differs from InstanceContentTextData", mutate(22, lambda d: d["objective"]["textRows"][0].update(text="x")))

    def test_party_changed(self):
        self.assertIn("party differs from catalogue", mutate(20, lambda d: d["party"].update(total=8)))

    def test_rejected_also_credited(self):
        def f(d):
            d["boss"]["rejectedBases"].append(copy.deepcopy(d["boss"]["finalBody"]) | {"reason": "x"})
        self.assertIn("a rejected base is also credited", mutate(17, f))

    @unittest.skipIf(CTX.quests is None, "pinned Quest schema not present")
    def test_quest_name_changed(self):
        self.assertIn("quest name differs from Quest sheet", mutate(17, lambda d: d["entry"]["unlockQuest"].update(tcName="x")))
        self.assertIn("quest name differs from Quest sheet", mutate(24, lambda d: d["entry"]["entryQuest"].update(tcName="x")))


if __name__ == "__main__":
    unittest.main()
