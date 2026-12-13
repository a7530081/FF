"""Negative-mutation tests for check_defs.py (python -I -B -X utf8 test_check_defs.py; set E27SN_REPO to read another repo root than the one this folder sits in)."""
import copy
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_defs  # noqa: E402

REPO = Path(os.environ.get("E27SN_REPO") or HERE.parents[3])


def jl(p):
    return json.loads(Path(p).read_text(encoding="utf8"))


def jd(p, o):
    Path(p).write_text(json.dumps(o, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="e27sn-"))
        self.d = self.tmp / "defs"
        shutil.copytree(HERE, self.d, ignore=shutil.ignore_patterns("pipeline", "__pycache__", "*.py"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def issues(self):
        return check_defs.check(self.d, REPO)

    def expect(self, text):
        got = self.issues()
        self.assertTrue(any(text in m for m in got), (text, got[:6]))

    def edit(self, name, fn):
        o = jl(self.d / name)
        fn(o)
        jd(self.d / name, o)


class Checks(Base):
    def test_no_live_registry(self):
        self.edit("register.json", lambda r: r["register"].append(r["proposedRegister"][0]))
        self.expect("must stay empty")

    def test_no_live_scenes(self):
        self.edit("register.json", lambda r: r["registerSceneFiles"].append("scenes/66431.json"))
        self.expect("must stay empty")

    def test_overlap_cannot_leave_lanes(self):
        self.edit("register.json", lambda r: r["overlaps"][0].update(ownerLane="../other"))
        self.expect("disallowed")

    def test_baseline(self):
        self.assertEqual(self.issues(), [])

    def test_wrong_level(self):
        self.edit("66435.json", lambda o: o.update(level=38))
        self.expect("66435: level")

    def test_wrong_gil(self):
        self.edit("66435.json", lambda o: o["rewards"].update(gil=1))
        self.expect("66435: gil")

    def test_wrong_exp(self):
        self.edit("66435.json", lambda o: o["rewards"].update(originalExp=1))
        self.expect("originalExp")

    def test_wrong_name(self):
        self.edit("66435.json", lambda o: o.update(name="美麗的金色皮毛"))
        self.expect("66435: name")

    def test_wrong_kill_name(self):
        def f(o):
            for s in o["steps"]:
                for k in s["kills"]:
                    k["name"] = "雪地黑狼幼獸"
        self.edit("66435.json", f)
        self.expect("kill name")

    def test_kill_without_bnpcname_on_registrable(self):
        def f(o):
            for s in o["steps"]:
                for k in s["kills"]:
                    k["bnpcNameId"] = None
        self.edit("66435.json", f)
        self.expect("kill-unbound")

    def test_unserved_capability_registered(self):
        self.edit("66435.json", lambda o: o.update(capabilities=["eobj-interact"]))
        self.expect("not served")

    def test_blocker_on_registrable(self):
        self.edit("66435.json", lambda o: o["e27"]["blockers"].append({"code": "scene-unmapped", "detail": "x"}))
        self.expect("registrable with blockers")

    def test_held_without_blocker(self):
        self.edit("66427.json", lambda o: o["e27"].update(blockers=[]))
        self.expect("66427: held without blockers")

    def test_held_in_register(self):
        r = jl(self.d / "register.json")
        r["proposedRegister"].append({k: v for k, v in jl(self.d / "66427.json").items() if k != "e27"})
        jd(self.d / "register.json", r)
        self.expect("partition")

    def test_overlap_defined_here(self):
        shutil.copyfile(self.d / "66427.json", self.d / "65630.json")
        self.expect("65630")

    def test_overlap_lane_missing(self):
        r = jl(self.d / "register.json")
        r["overlaps"][0]["ownerLane"] = "no-such-lane"
        jd(self.d / "register.json", r)
        self.expect("lane folder no-such-lane missing")

    def test_inventory_missing_a_quest(self):
        i = jl(self.d / "inventory.json")
        i["quests"] = [q for q in i["quests"] if q["questId"] != 66427]
        i["total"] -= 1
        jd(self.d / "inventory.json", i)
        self.expect("inventory ids differ")

    def test_wrong_hub(self):
        self.edit("66435.json", lambda o: o["e27"]["hub"].update(name="阿德內爾占星台", placeNameId=385))
        self.expect("not the nearest marker")

    def test_scene_removed(self):
        (self.d / "scenes" / "66435.json").unlink()
        self.expect("scene file")

    def test_counts(self):
        r = jl(self.d / "register.json")
        r["counts"]["registrable"] += 1
        jd(self.d / "register.json", r)
        self.expect("register counts")

    def test_served_literal_drift(self):
        r = jl(self.d / "register.json")
        r["servedCapabilities"].append("emote")
        jd(self.d / "register.json", r)
        self.expect("event_flow.SUPPORTED_CAPABILITIES")

    def test_register_entry_drift(self):
        r = jl(self.d / "register.json")
        r["proposedRegister"][0]["name"] = "x"
        jd(self.d / "register.json", r)
        self.expect("register entry differs")

    def test_snapshot_item_drift(self):
        s = jl(self.d / "sheet-snapshot.json")
        s["quests"]["66957"]["items"][0][1] = "錯誤"
        jd(self.d / "sheet-snapshot.json", s)
        self.expect("snapshot")

    def test_two_event_items_in_a_registered_delivery(self):
        def f(o):
            for s in o["steps"]:
                if s["type"] == "deliver-item":
                    s["interactions"][0]["tradeItems"].append({"define": "ITEM1", "eventItemId": 2000001, "name": "另一件"})
        self.edit("66470.json", f)
        self.expect("66470")

    def test_inert_flag(self):
        r = jl(self.d / "register.json")
        r["enabled"] = True
        jd(self.d / "register.json", r)
        self.expect("inert")


if __name__ == "__main__":
    unittest.main()
