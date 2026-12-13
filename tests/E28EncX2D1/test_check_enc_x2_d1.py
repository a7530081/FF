import copy, json, sys, unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools/e27"))
import check_enc_x2_d1 as C  # noqa: E402

D = REPO / "data/original-client/encounters/e28-x2-d1"


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = {int(p.stem): json.loads(Path(p).read_text(encoding='utf8')) for p in D.glob("*.json")}
        cls.n, cls.b, cls.a = C.load_sheets(list(cls.docs.values()))

    def errs(self, doc):
        return C.check_file(doc, self.n, self.b, self.a)

    def test_nine_files_clean(self):
        self.assertEqual(sorted(self.docs), list(range(17, 26)))
        for c, d in self.docs.items():
            self.assertEqual(self.errs(d), [], c)

    def test_default_off(self):
        d = copy.deepcopy(self.docs[17]); d["enabled"] = True
        self.assertIn("not default-off", self.errs(d))

    def test_helper_in_trash(self):
        d = copy.deepcopy(self.docs[17]); d["trashPacks"][0]["members"][0]["bnpcBase"] = 434
        self.assertTrue(any("helper base 434" in e for e in self.errs(d)))

    def test_name_mutation(self):
        d = copy.deepcopy(self.docs[22]); d["bosses"][2]["tcName"] = "迪亞布羅"
        self.assertTrue(any("boss name" in e for e in self.errs(d)))

    def test_held_final(self):
        d = copy.deepcopy(self.docs[23]); d["bosses"][2]["role"] = "final"
        self.assertTrue(any("final without" in e for e in self.errs(d)))

    def test_fallback_foreign_id(self):
        d = copy.deepcopy(self.docs[17]); d["bosses"][0]["fallback"]["abilityActionIds"].append(9999)
        self.assertTrue(any("fallback ids" in e for e in self.errs(d)))

    def test_hp_not_invented(self):
        d = copy.deepcopy(self.docs[18]); d["bosses"][0]["hp"]["value"] = 12345
        self.assertTrue(any("hp must stay OPEN" in e for e in self.errs(d)))

    def test_365_trash_empty(self):
        d = copy.deepcopy(self.docs[25]); d["trashPacks"] = copy.deepcopy(self.docs[17]["trashPacks"][:1])
        self.assertTrue(any("365" in e for e in self.errs(d)))

    def test_action_name_drift(self):
        d = copy.deepcopy(self.docs[17]); d["bosses"][3]["abilities"][1]["actions"][0]["tcName"] = "x"
        self.assertTrue(any("name drift" in e for e in self.errs(d)))


if __name__ == "__main__":
    unittest.main()
