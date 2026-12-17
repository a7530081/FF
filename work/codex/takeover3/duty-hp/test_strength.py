import unittest
from unittest.mock import patch
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "tools/suite"))
import check_duty_strength as duty


class TestStrength(unittest.TestCase):
    def test_precedence_and_identity(self):
        row = dict(maxHp=501, baseObserved=100)
        candidate = ((11, 22, 24), 16000, "reference")
        def case(lv=24, base=11, name=22, observed=None, placed=0):
            return duty.resolve(lv, row, observed, placed, candidate, base, name)
        self.assertEqual(case(observed=200, placed=216)["hp"], 216)
        self.assertEqual(case(observed=200)["source"], "observed-rank")
        self.assertEqual(case(observed=200)["hp"], 1000)
        self.assertEqual(case()["hp"], 16000)
        for mismatch in [case(lv=25), case(base=12), case(name=23)]:
            self.assertEqual(mismatch["source"], "field")
            self.assertEqual(mismatch["hp"], 500)

    def test_only_reviewed_model(self):
        profile = duty.read(duty.ENCOUNTERS / "duty-hp-reference.json")
        self.assertNotIn(3446839, duty.candidates(profile, 1039, False))
        self.assertNotIn(3446839, duty.candidates(profile, 1040, True))
        self.assertNotIn(3446839, duty.candidates(profile, 1039, True))
        for change in ({"status": "approved"}, {"hp": 16338}, {"historicalHp": 16339}, {"sync": 28}):
            bad = dict(profile["modelRows"][0], **change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                duty.candidates(dict(profile, modelRows=[bad]), 1039, True)
        with self.assertRaises(ValueError):
            duty.candidates(dict(profile, modelRows=profile["modelRows"] * 2), 1039, True)
        bad = dict(profile["modelRows"][0], base=999)
        with self.assertRaises(ValueError):
            duty.candidates(dict(profile, modelRows=[bad]), 1039, True)
        ref = dict(profile["modelRows"][0], source="dragons", hp=12345)
        self.assertEqual(duty.candidates(dict(profile, rows=[ref]), 1039, True)[3446839][1:], (12345,"reference"))
        with self.assertRaises(ValueError):
            duty.candidates(dict(profile, rows=[ref,ref]), 1039, False)

        profile["sources"]["dragons"]["url"] = profile["sources"]["dragons"]["url"].replace("https://", "http://")
        with self.assertRaisesRegex(ValueError, "calibration drift"):
            duty.candidates(profile, 1039, True)

    def test_arr_only(self):
        baseline = duty.compare(duties=True)
        self.assertEqual(baseline, duty.compare(estimates=True, duties=True))
        for sim in (baseline, duty.compare(True, False, True), duty.compare(True, True, True)):
            self.assertEqual(sim["files"] + len(sim["missing"]), 23)
            self.assertEqual(sim["files"], 13)
            self.assertFalse(sim["options"]["issues"])
            s = sim["summary"]
            self.assertEqual(s["unmatched"], 0)
            self.assertEqual(s["placements"], s["fallback"] + s["covered"])
            self.assertEqual(sum(s["sources"].values()), s["placements"])
            self.assertEqual(s["sources"]["layout"], 92)
            self.assertEqual(s["sources"]["reference"], 233 if sim["options"]["reference"] else 0)
            self.assertEqual(s["sources"]["estimate"], int(sim["options"]["estimates"]))  # 1036 only
            self.assertEqual(s["placements"], 830)
            for row in sim["zones"].values():
                self.assertEqual(row["fallback"], row["sources"]["field"])
                self.assertEqual(row["placements"], sum(row["hp"].values()))

    def test_history_is_separate(self):
        from copy import deepcopy
        profile = duty.read(duty.ENCOUNTERS / "duty-hp-reference.json")
        actual = {(r["territory"],r["instance"]): r["hp"] for r in profile["historicalRows"]}
        self.assertEqual(actual,{(1039,3446839):10948,(1040,3633770):17904,(1040,3633633):8116,
                                 (1040,3633631):7385,(1040,3632938):13204})
        self.assertEqual([x["instance"] for x in profile["heldRows"]], [2790250])
        self.assertNotIn(2790250,duty.candidates(profile,1038,True))
        off = duty.compare(duties=True)
        self.assertEqual(off,duty.compare(historical=True,duties=True))
        hist = duty.compare(True, True, True, True)
        self.assertEqual(hist["summary"]["sources"]["historical"], 5)
        self.assertEqual(hist["summary"]["covered"], 491)
        self.assertEqual(hist["summary"]["unmatched"],0)
        self.assertFalse(hist["options"]["issues"])
        known = {3446839: ((259,444,24),22123,"reference")}
        self.assertEqual(duty.historic_candidates(profile,1039,known),known)
        for key,value in [("base",14504),("name",273),("instance",3446839),("level",50),("hp",-1)]:
            bad = deepcopy(profile)
            bad["historicalRows"][-1][key] = value
            with self.subTest(field=key), self.assertRaises(ValueError):
                duty.historic_candidates(bad,1040,{})
        bad = deepcopy(profile)
        bad["historicalRows"].append(bad["historicalRows"][0])
        with self.assertRaises(ValueError):
            duty.historic_candidates(bad,1039,{})

    def test_three_pack_eligibility(self):
        from copy import deepcopy
        profile = duty.read(duty.ENCOUNTERS/"duty-hp-reference.json")
        row,=profile["variantRows"]
        self.assertNotIn(4064937,duty.candidates(profile,1036,False))
        self.assertEqual(duty.candidates(profile,1036,True)[4064937], ((418,1207,15),315,"estimate"))
        doc=duty.read(duty.ENCOUNTERS/"1036.json")
        layout=duty.read(duty.ENCOUNTERS/"1036.hp.json")
        for change in (dict(hp=316),dict(donorInstances=row["donorInstances"][:2]),
                       dict(donorInstances=row["donorInstances"]*2)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                duty.variant_inputs(dict(row,**change),doc,layout)
        for change in (dict(territory=1047),dict(mismatchedLayouts=[1]),dict(rule="unreviewed")):
            with self.subTest(change=change),self.assertRaises(ValueError):
                duty.variant_inputs(row,doc,dict(layout,**change))
        different=deepcopy(doc)
        point=next(p for g in different["ambient"] for p in g["points"] if p["instanceId"]==row["instance"])
        point["aggroRaw"]["sense"]=[12,1]
        with self.assertRaises(ValueError):
            duty.variant_inputs(row,different,layout)

    @staticmethod
    def simulate(profile):
        original = duty.read

        def read(path):
            if path == duty.ENCOUNTERS / "duty-hp-reference.json":
                return profile
            return original(path)

        with patch.object(duty, "read", read):
            return duty.compare(True, True, True, True)

    def test_optional_failures_do_not_discard_history_or_variant(self):
        profile = duty.read(duty.ENCOUNTERS / "duty-hp-reference.json")
        baseline = self.simulate(profile)
        profile["modelRows"][0]["hp"] += 1
        changed = self.simulate(profile)
        self.assertEqual(changed["zones"], baseline["zones"])
        self.assertEqual(changed["summary"]["sources"]["historical"], 5)
        self.assertIn("modelRows", changed["options"]["issues"]["encounters/1039.json"])
        # Malformed model for the same placement must not block a valid variant.
        profile["modelRows"].append(dict(profile["variantRows"][0], model="unknown"))
        # Two independent failures in 1039 must still leave historical HP intact.
        profile["variantRows"].append(dict(profile["modelRows"][0], donorInstances=[]))
        changed = self.simulate(profile)
        self.assertEqual(changed["zones"], baseline["zones"])
        self.assertEqual(changed["summary"]["sources"]["estimate"], 1)
        self.assertIn("modelRows", changed["options"]["issues"]["encounters/1036.json"])
        for key in ("modelRows", "variantRows"):
            self.assertIn(key, changed["options"]["issues"]["encounters/1039.json"])

    def test_held_placement_blocks_all_candidate_types(self):
        from check_references import verify
        profile = duty.read(duty.ENCOUNTERS / "duty-hp-reference.json")
        held, = profile["heldRows"]
        baseline = self.simulate(profile)
        for key in ("rows", "modelRows", "variantRows", "historicalRows"):
            with self.subTest(key=key):
                bad = dict(profile, **{key: [*profile[key], held]})
                with self.assertRaisesRegex(ValueError, "held placement 1038/2790250"):
                    verify(bad)
                with self.assertRaisesRegex(ValueError, "held placement 1038/2790250"):
                    duty.candidates(bad, 1038, True, historical=True)
                changed = self.simulate(bad)
                self.assertEqual(list(changed["options"]["issues"]), ["encounters/1038.json"])
                self.assertIn("held placement", changed["options"]["issues"]["encounters/1038.json"])
                if key == "rows":
                    zone = changed["zones"]["encounters/1038.json"]
                    self.assertEqual(zone["sources"]["reference"], 0)
                    self.assertEqual(zone["covered"], 0)
                    self.assertEqual(changed["summary"]["sources"]["historical"], 5)
                else:
                    self.assertEqual(changed["zones"], baseline["zones"])

    def test_hold_is_scoped_to_site_and_zone_and_category_is_atomic(self):
        profile = duty.read(duty.ENCOUNTERS / "duty-hp-reference.json")
        baseline = self.simulate(profile)
        row = profile["historicalRows"][-1]
        # A hold keys only on territory and placement, not name, type or HP.
        hold = dict(instance=row["instance"], territory=1038)
        profile["heldRows"].append(hold)
        self.assertEqual(self.simulate(profile), baseline)
        hold["territory"] = 1040
        changed = self.simulate(profile)
        self.assertEqual(changed["summary"]["sources"]["historical"], 1)
        self.assertEqual(changed["summary"]["sources"]["reference"], 233)
        self.assertEqual(changed["zones"]["encounters/1040.json"]["sources"]["historical"], 0)
        self.assertEqual(list(changed["options"]["issues"]), ["encounters/1040.json"])
        # A bad hold list is a base profile failure, not an empty list.
        for invalid in (hold, dict(hold, instance=True), dict(hold, instance=0)):
            bad = dict(profile, heldRows=[*profile["heldRows"], invalid])
            with self.assertRaisesRegex(ValueError, "invalid or duplicate held"):
                duty.candidates(bad, 1040, False)
            self.assertEqual(duty.candidates(bad, 1039, False), duty.candidates(profile, 1039, False))

    def test_broken_base_references_disable_only_local_optional_data(self):
        profile = duty.read(duty.ENCOUNTERS / "duty-hp-reference.json")
        profile["rows"].append(next(row for row in profile["rows"] if row["territory"] == 1039))
        changed = self.simulate(profile)
        self.assertEqual(list(changed["options"]["issues"]), ["encounters/1039.json"])
        self.assertEqual(changed["zones"]["encounters/1039.json"]["covered"], 0)
        self.assertEqual(changed["summary"]["sources"]["historical"], 4)
        self.assertEqual(changed["summary"]["sources"]["estimate"], 1)
        self.assertEqual(changed["summary"]["sources"]["layout"], 92)
        # Without the required sources object, even 1036 (no reference entries)
        # must reject its optional variant. Its direct layout stays untouched.
        del profile["sources"]
        changed = self.simulate(profile)
        self.assertEqual(changed["summary"]["sources"]["estimate"], 0)
        self.assertEqual(changed["summary"]["covered"], 92)

    def test_default_format(self):
        result = duty.compare()
        self.assertEqual(set(result), {"summary","zones"})
        self.assertEqual(result["summary"]["encounters"]["files"], 30)
        self.assertLessEqual(set(result["summary"]["encounters"]["sources"]), {"rank1","rank2","rank5","rank9","layout"})
        enriched = duty.compare(True,True)
        self.assertEqual(enriched["summary"]["field"]["hp"],result["summary"]["field"]["hp"])


if __name__ == "__main__":
    unittest.main()
