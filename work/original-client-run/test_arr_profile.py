"""Offline checks for the ARR selector. No client, character, listener or save data."""
import os
import unittest
from contextlib import contextmanager
from pathlib import Path

import arr_profile as arr

DATA = Path(__file__).resolve().parents[2] / "data" / "original-client"
ORIGINS = {
    "uldah-envoy": "66207,65843,65856,66039,69389,65872,66087,66088,66064",
    "gridania-forest": "65981,65711,69391,65665,65913,65915,65917,65923,65697,65983,65985,66043",
    "limsa-envoy": "65643,65645,66002,66003,66005,65938,65939,65951,65949,65950,66080,66081,66082",
}


@contextmanager
def scoped_settings(values):
    """Only isolate the test process's OF_ flags used by the existing front loaders."""
    def flags():
        return [k for k in os.environ if k.startswith("OF_")]

    saved = {key: os.environ[key] for key in flags()}
    try:
        for key in saved:
            del os.environ[key]
        os.environ.update(values)
        yield
    finally:
        for key in flags():
            del os.environ[key]
        os.environ.update(saved)


class ArrProfiles(unittest.TestCase):
    def test_off_is_inert(self):
        for env in ({}, {arr.SELECTOR: ""}, {"OF_ARR_LIVE_ULDAH": "1"}, {"OF_QUEST_TRIAL": "67116"}):
            self.assertEqual(arr.resolve(env), {})
            self.assertIsNone(arr.validate(env, exists=lambda path: self.fail(path)))

    def test_exact_menu_and_boundaries(self):
        expected = {}
        for origin, quests in ORIGINS.items():
            city = origin.split("-")[0]
            expected[origin] = quests
            for suffix, qid in (("sastasha", 65781), ("tamtara", 66213), ("copperbell", 66196)):
                quests += "," + str(qid)
                expected[city + "-" + suffix] = quests
        self.assertCountEqual(arr.PROFILES, expected.keys())
        for name, quest_list in expected.items():
            with self.subTest(name=name):
                env = {arr.SELECTOR: name, "OTHER": "unchanged"}
                patch = arr.resolve(env)
                self.assertEqual(env, {arr.SELECTOR: name, "OTHER": "unchanged"})
                self.assertNotIn("OTHER", patch)
                self.assertEqual(patch["OF_QUEST_TRIAL"], quest_list)
                self.assertEqual("OF_QB44" in patch, name.endswith("-copperbell"))
                self.assertEqual("OF_DUTY_COMBAT" in patch, "65781" in quest_list)
                self.assertEqual(patch["OF_QUEST_BATTLE"], "instance")
                self.assertEqual(patch["OF_QB_PROMPT"], "1")
                arr.validate({**env, **patch}, expected_profile=name,
                             exists=lambda p: (DATA / p).is_file())
                patch["OF_QB44"] = "0"
                self.assertNotEqual(arr.resolve(env), patch)

    def test_excludes_private_probes_and_candidates(self):
        for name in (" ", "uldah", "limsa-acn", "gridania-recovery", "limsa-claxio",
                     "uldah-join", "all", "ARR", "limsa-envoy,uldah-envoy", "67116", None):
            with self.subTest(name=name), self.assertRaises(ValueError):
                arr.resolve({arr.SELECTOR: name})

    def test_mixed_sources_and_aids_rejected(self):
        env = {arr.SELECTOR: "gridania-copperbell"}
        for k, v in (("OF_ARR_LIVE_ULDAH", "1"), ("OF_QUEST_TRIAL", "65981"),
                     ("OF_QUEST_TRIAL", arr.resolve(env)["OF_QUEST_TRIAL"]), ("OF_DUTY", "0"),
                     ("OF_DUTY_COMBAT", "0"), ("OF_DUTY_TOTO_TRIAL", "1"),
                     ("OF_NO_QUESTS", "1"), ("OF_QB44", "0"), ("OF_QB57_NAMES", "candidate"),
                     ("OF_QB_WIRE", "noenemies"), ("OF_QB_BIND", "strict"), ("OF_QB_PROMPT", "0"),
                     ("OF_QUEST_BATTLE", "aid-win"), ("OF_QUEST_VARS_SEED", "off"),
                     ("OF_QUEST_VARS_COMPLETE", "first"), ("OF_QUEST_TEST_AID", "1"),
                     ("OF_PREGRANT", "1"), ("OF_INV_TEST_KIT", "1"), ("OF_TEST_TERRITORY", "128"),
                     ("of_quest_trial", "67116"), ("OF_SCENES_NEW", "0")):
            with self.subTest(key=k), self.assertRaises(ValueError):
                arr.resolve({**env, k: v})

    def test_every_required_switch_is_checked_after_merge(self):
        for name in arr.PROFILES:
            patch = arr.resolve({arr.SELECTOR: name})
            for key in patch:
                with self.subTest(name=name, key=key):
                    missing = dict(patch)
                    del missing[key]
                    with self.assertRaises(ValueError):
                        arr.validate(missing, expected_profile=name)
                    with self.assertRaises(ValueError):
                        arr.validate({**patch, key: "changed"}, expected_profile=name)
            with self.assertRaises(ValueError):
                arr.validate({**patch, "OF_QUEST_TEST_AID": "1"})

    def test_no_phantom_duties_or_duplicate_encounter_sources(self):
        active = arr.resolve({arr.SELECTOR: "gridania-copperbell"})
        for cfc, territory, qid in ((4, 1036, 65781), (2, 1037, 66213), (3, 1038, 66196)):
            for missing in (f"duties/cfc-{cfc}.json", f"spawns/encounters/{territory}.json",
                            f"quests/trial/{qid}.json", f"quests/trial/scenes/{qid}.json"):
                with self.subTest(path=missing), self.assertRaisesRegex(ValueError, "Missing"):
                    arr.validate(active, exists=lambda p: p != missing and (DATA / p).is_file())
            duplicate = f"spawns/{territory}.json"
            with self.subTest(path=duplicate), self.assertRaisesRegex(ValueError, "Ambiguous"):
                arr.validate(active, exists=lambda p: p == duplicate or (DATA / p).is_file())
        outside = arr.resolve({arr.SELECTOR: "limsa-sastasha"})
        arr.validate(outside, exists=lambda p: "1038" not in p and (DATA / p).is_file())

    def test_front_loads_exact_quests_and_scenes(self):
        with scoped_settings({}):
            import event_flow as events
            import quest_trial
            import station_flow

        for name in arr.PROFILES:
            patch = arr.resolve({arr.SELECTOR: name})
            with self.subTest(name=name), scoped_settings(patch):
                plans = events.QuestPlans.load(str(DATA / "quests" / "playable.json"))
                base = set(plans.quests)
                wanted = set(map(int, patch["OF_QUEST_TRIAL"].split(",")))
                self.assertTrue(wanted.isdisjoint(base))
                self.assertCountEqual(quest_trial.apply(plans), wanted)
                self.assertEqual(set(plans.quests), base | wanted)
                station_flow.apply(plans, events.served_capabilities(), lambda _: None)
                docs = quest_trial.scene_docs(events.sf.SceneDocs(str(DATA / "quests" / "scenes")))
                # EventFlow installs the intro tour and multi-hand-over overlays after station setup.
                flow = events.EventFlow(None, plans, events.QuestMirror(), scene_docs=docs)
                for qid in wanted:
                    self.assertFalse(events.unsupported_capabilities(plans.get(qid)), qid)
                    self.assertTrue(flow.scene_docs.get(qid), qid)


if __name__ == "__main__":
    unittest.main()
