"""Negative tests for the read-only release audit. Uses no live directories or data."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_release as audit


class ReleaseChecks(unittest.TestCase):
    def setUp(self):
        self.mods = {"synthetic.dll": "f"*64}
        self.valid = {"modules": dict(self.mods),
                      "scenarios": [{"name": nm, "errors": [], "result": True}
                                    for nm in audit.host.NAMES]}

    def test_fresh_validation(self):
        with patch.object(audit.host, "validate", side_effect=lambda nm, r: [] if r["result"] else ["failed"]):
            self.assertEqual(len(audit.host.NAMES), len(audit.validate_scenarios(self.valid, self.mods)))
            for mutate in (
                lambda x: x.update(unknown=True),
                lambda x: x.pop("modules"),
                lambda x: x["modules"].clear(),
                lambda x: x["modules"].update(extra="a"*64),
                lambda x: x["modules"].update({"synthetic.dll": "a"*64}),
                lambda x: x["scenarios"].pop(),
                lambda x: x["scenarios"].append(x["scenarios"][0]),
                lambda x: x["scenarios"][0].update(name=x["scenarios"][1]["name"]),
                lambda x: x["scenarios"][0].update(name="../test"),
                lambda x: x["scenarios"][0].update(errors=["missing"]),
                lambda x: x["scenarios"][0].update(result=False),
                lambda x: x["scenarios"].__setitem__(0, "invalid"),
            ):
                bad = deepcopy(self.valid)
                mutate(bad)
                with self.assertRaises(audit.Invalid):
                    audit.validate_scenarios(bad, self.mods)

    def test_reject_unsafe_result_identifiers_before_access(self):
        for unsafe in ("../services-12345678", r"..\services-12345678", "services-12345678/path",
                       "services-12345678.", "services-12345678\n", "Services-12345678", None, ""):
            with patch.object(Path, "resolve", side_effect=AssertionError), self.assertRaises(audit.Invalid):
                audit.directory(Path(), unsafe, r"services-[a-z0-9_]{8}")

    def test_ambiguous_json(self):
        for data in (b'{"a":1,"a":2}', b'{"a":{"x":1,"x":2}}', b'{"a":NaN}', b'{"a":Infinity}'):
            with self.assertRaises((ValueError, SystemExit)):
                audit.document(data)

    def test_bad_fingerprint_or_label_stops_before_disk(self):
        for expected, label in (("0"*63, "a"*8), ("x"*64, "a"*8), ("0"*64, "HEAD")):
            with patch.object(audit.package, "release_path", side_effect=AssertionError), self.assertRaises(audit.Invalid):
                audit.inspect_release("candidate", "", "", expected, "profile", label)


if __name__ == "__main__":
    unittest.main()
