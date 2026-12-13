import json, shutil, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_doh_gsm as c

ROOT = HERE.parents[1]
FOLDER = c.DEFAULT_FOLDER


def clone(case):
    """Copy only the lane folder + the files the checker reads into a temp root (never writes into the repo)."""
    temp = tempfile.TemporaryDirectory(prefix="gsmchk_")
    case.addCleanup(temp.cleanup)
    t = Path(temp.name)
    shutil.copytree(ROOT / FOLDER, t / FOLDER)
    for rel in ("src/Reimagined.Runs/ClientQuests.cs", "work/original-client-run/event_flow.py", "data/original-client/quests/definitions-e25d.json"):
        (t / rel).parent.mkdir(parents=True, exist_ok=True); shutil.copy(ROOT / rel, t / rel)
    story = ROOT / "data/story"
    if (story / "jobquests/GSM.json").exists():   # data/story is git-ignored; present on the owner's machine only
        (t / "data/story/jobquests").mkdir(parents=True); shutil.copy(story / "jobquests/GSM.json", t / "data/story/jobquests/GSM.json")
        (t / "data/story/quests/quests").mkdir(parents=True)
        for f in (ROOT / FOLDER).glob("[0-9]*.json"):
            if not f.name.endswith(".playable.json") and (story / "quests/quests" / f.name).exists():
                shutil.copy(story / "quests/quests" / f.name, t / "data/story/quests/quests" / f.name)
    return t


class T(unittest.TestCase):
    def test_rules_drift_is_rejected(self):
        t = clone(self)
        f = t / "src/Reimagined.Runs/ClientQuests.cs"
        src = f.read_text("utf8")
        f.write_text(src.replace("FrontServedCapabilities", "MissingDeclaration"), encoding="utf8")
        self.assertIn("FAIL served: front and rules disagree", c.check(t))

    def test_real_item_hand_over_is_separate(self):
        t = clone(self)
        p = t / FOLDER / "66146.json"
        d = c.jload(p)
        d["capabilities"]["unserved"].remove("real-item-hand-over")
        p.write_text(json.dumps(d), encoding="utf8")
        self.assertIn("FAIL capability gap: 66146", c.check(t))

    def test_repo_passes(self):
        self.assertEqual(c.check(ROOT), [])

    def test_register_is_empty_and_no_servable(self):
        reg = c.jload(ROOT / FOLDER / "register.json")
        self.assertEqual(reg["register"], [])
        self.assertTrue(all(q["status"] == "closed" for q in reg["quests"]))

    def test_registering_a_blocked_quest_fails(self):
        t = clone(self); p = t / FOLDER / "register.json"; d = c.jload(p); d["register"] = [66146]; p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf8")
        self.assertTrue(any("registered but blocked" in e for e in c.check(t)))

    def test_stale_served_set_fails(self):
        t = clone(self); p = t / FOLDER / "register.json"; d = c.jload(p); d["servedCapabilities"].append("eobj-interact"); p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf8")
        self.assertTrue(any(e.startswith("FAIL served") for e in c.check(t)))

    def test_dropped_blocker_fails(self):
        t = clone(self); p = t / FOLDER / "66146.json"; d = c.jload(p); d["blockers"] = [b for b in d["blockers"] if b["kind"] != "craft-item"]; p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf8")
        self.assertTrue(any("craft-item" in e for e in c.check(t)))

    def test_wrong_item_fails(self):
        t = clone(self); p = t / FOLDER / "66152.json"; d = c.jload(p); d["requiredItems"][0]["itemId"] = 5063; p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf8")
        errs = c.check(t)
        if (ROOT / "data/story/quests/quests/66152.json").exists(): self.assertTrue(any("RITEM" in e for e in errs))

    def test_missing_recipe_row_fails(self):
        t = clone(self); p = t / FOLDER / "recipes-gsm.json"; d = c.jload(p); d["rows"] = [r for r in d["rows"] if r["id"] != 725]; p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf8")
        self.assertTrue(any("recipe 725" in e for e in c.check(t)))

    def test_candidate_key_loss_fails(self):
        t = clone(self); p = t / FOLDER / "66144.playable.json"; d = c.jload(p); d.pop("sceneDispatch"); p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf8")
        self.assertTrue(any("FAIL cand" in e for e in c.check(t)))


if __name__ == "__main__":
    unittest.main()
