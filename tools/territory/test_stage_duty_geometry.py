"""Offline checks. Never build readers, write files, or start a host."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage_duty_geometry as duty


class Duty(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = duty.metadata()

    def test_private_metadata(self):
        p = self.plan
        self.assertEqual((p["quest"], p["cfc"], p["content"], p["territoryId"]), (70427, 824, 92, 1193))
        self.assertNotIn(p["territoryId"], duty.stage.MAPS | duty.stage.MSQ)

    def test_old_cache_not_replaced(self):
        with (patch.object(duty, "check_cache", return_value=duty.ROOT),
              patch.object(duty, "verify", return_value={"checked": True}) as verify,
              patch.object(duty, "bake", side_effect=AssertionError),
              patch.object(duty.tempfile, "TemporaryDirectory", side_effect=AssertionError),
              patch.object(sys, "argv", ["check", "--stage"]),
              redirect_stdout(io.StringIO())):
            duty.main()
        verify.assert_called_once_with(duty.ROOT, self.plan)

    def test_reject_truncated_collision(self):
        with self.assertRaisesRegex(ValueError, "short header"):
            duty.surfaces(b"RCOL", {})

    def test_native_bindings(self):
        from build_job_trials import TABLES
        if not TABLES.exists():
            self.skipTest("local sheets unavailable")
        self.assertEqual(duty.check_native(self.plan), self.plan["bgPath"][3:] + "/level/y6d2")


@unittest.skipUnless((duty.CACHE / duty.BG).is_dir(), "requires the local 1193 pack")
class LocalPack(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = duty.check_cache()
        cls.plan = duty.metadata()
        cls.raw = (cls.folder / duty.FILES[0]).read_bytes()

    def test_pinned_points(self):
        report = duty.verify(self.folder, self.plan)
        self.assertEqual((report["triangles"], report["pops"], report["exits"]), (761380, 13, 0))
        sites = report["surfaces"]
        self.assertAlmostEqual(sites["object"]["offset"], -.65833, places=4)
        self.assertEqual({sites[k]["floor"] for k in ("exit", "finalRoom", "clearArea")}, {378.})
        self.assertFalse(any(report[k] for k in ("arrivalConfirmed", "questAdvanced", "liveClient")))

    def test_different_layer_or_binding(self):
        for key, value in (("layerSets", [20]), ("position", [0, 0, 0]), ("effectiveTemporary", True),
                           ("nativeData", {"ParentData": {"BaseId": 2000182}, "BoundInstanceId": 0})):
            with self.subTest(key=key), self.assertRaises(ValueError):
                data = json.loads(self.raw)
                next(v for v in data["markers"]["eventObjects"] if v["InstanceId"] == 10148599)[key] = value
                duty.match_scene(self.plan, data)

    def test_inactive_trigger_is_not_entry(self):
        data = json.loads(self.raw)
        event = next(v for v in data["markers"]["eventRanges"] if v["InstanceId"] == 10148590)
        event["trigger"]["enabled"] = True
        with self.assertRaisesRegex(ValueError, "active travel trigger"):
            duty.match_scene(self.plan, data)


if __name__ == "__main__":
    unittest.main()
