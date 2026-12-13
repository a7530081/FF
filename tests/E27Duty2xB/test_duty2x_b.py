import copy, json, os, shutil, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(os.environ.get("REMAKE_ROOT") or Path(__file__).resolve().parents[2])
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/e27/duty2x_b"))
import check_duty2x_b as chk  # noqa: E402

DATA = Path(__file__).resolve().parents[2] / "data/original-client/duties/e27-2x-b"


class Duty2xB(unittest.TestCase):
    def mutate(self, name, fn, sheets=True):
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(DATA, tmp / "d")
            p = tmp / "d" / name
            d = json.loads(p.read_text("utf-8"))
            fn(d)
            p.write_text(json.dumps(d, ensure_ascii=False), "utf-8")
            return chk.check(tmp / "d", sheets)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_current_data_clean_structure(self):
        self.assertEqual(chk.check(DATA, False), [])

    def test_current_data_clean_sheets(self):
        if not chk.TABLES.exists():
            self.skipTest("TC sheets absent")
        self.assertEqual(chk.check(DATA, True), [])

    def test_register_entry_cannot_enable(self):
        self.assertTrue(self.mutate("register.json", lambda d: d["duties"][0].update(registered=True), False))

    def test_register_path_cannot_redirect(self):
        self.assertIn("unexpected CFC or path", self.mutate("register.json", lambda d: d["duties"][0].update(file="../other.json"), False))

    def test_registered_true_rejected(self):
        self.assertTrue(self.mutate("26.json", lambda d: d.update(registered=True), False))

    def test_final_death_binding_rejected(self):
        self.assertTrue(self.mutate("28.json", lambda d: d["completion"].update(finalDeathBinding={"x": 1}), False))

    def test_bound_name_without_candidate_rejected(self):
        self.assertTrue(self.mutate("30.json", lambda d: d["bosses"][0].update(bnpcName=999999), False))

    def test_solo_must_not_bind_bosses(self):
        self.assertTrue(self.mutate("885.json", lambda d: d.update(bosses=[copy.deepcopy({"order": 1})]), False))

    def test_wrong_display_name_rejected_with_sheets(self):
        if not chk.TABLES.exists():
            self.skipTest("TC sheets absent")
        def f(d):
            d["bosses"][0]["displayName"] = "不存在的名字"
        self.assertTrue(self.mutate("26.json", f, True))

    def test_base_candidate_must_be_reference(self):
        def f(d):
            d["bosses"][0]["bnpcBaseCandidate"]["tier"] = "MEASURED"
        self.assertTrue(self.mutate("28.json", f, False))


if __name__ == "__main__":
    unittest.main()
