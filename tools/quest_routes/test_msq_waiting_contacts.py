"""Focused TC route checks. No client process, save, or catalog writes."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_sites as sites
import msq_steps as steps
import msq_waiting_contacts as contacts


def fixture(qid):
    ctx = batch.context(batch.ROOT, qid)
    return ctx, [sites.make_offer(ctx), *steps.make_steps(ctx), sites.make_report(ctx)]


class WaitingContacts(unittest.TestCase):
    def test_compiler_preserves_gates_and_rewards(self):
        adapters = batch.providers()
        other = tuple(v for v in steps.REVIEWED_BINDERS if v is not contacts.bind)
        with patch.object(steps, "REVIEWED_BINDERS", (*other, contacts.bind)):
            for qid, pop, movies in ((69960, 9055194, [40]), (70434, 10307193, [3]), (70836, 11546335, [5, 20])):
                with self.subTest(qid=qid):
                    ctx, original = fixture(qid)
                    before = deepcopy((ctx, original))
                    route = contacts.bind(ctx, original)
                    self.assertEqual((ctx, original), before)
                    self.assertIsNotNone(route)
                    self.assertFalse(batch.unbound_content(ctx, route))
                    self.assertFalse(any(s["block"] for s in route))
                    self.assertEqual([n for v in route for s in v["sites"] for n in s["clips"]], movies)
                    self.assertEqual([s["move"]["pop"] for v in route for s in v["sites"] if "move" in s], [pop])
                    row = batch.compile_row(ctx, adapters)
                    self.assertEqual(row["steps"], route)
                    self.assertEqual(row["rewards"], adapters[2].make_rewards(ctx))
                    self.assertEqual({key: row[key] for key in batch.criteria(ctx)}, batch.criteria(ctx))

    def test_lightning_requires_both_actual_placements(self):
        result = contacts.bind(*fixture(69960))
        interactions = result[3]
        self.assertEqual((interactions["op"], interactions["counter"]), ("interact", "UI8AL"))
        self.assertEqual([(v["actor"], v["instance"], v["scenes"]) for v in interactions["sites"]],
                         [(2012131, 8960470, [18, 19]), (2012132, 8960471, [20, 21])])
        self.assertTrue(all((v["selectItem"], v["selectCounter"], v["selectFrom"], v["selectScene"]) ==
                            (2003234, "UI8BH", 2, v["scenes"][0]) for v in interactions["sites"]))
        self.assertEqual(result[4]["sites"][0]["scenes"], [29])
        self.assertNotIn("move", result[-1]["sites"][0])

    def test_survey_keeps_film_actions_flags_and_wait(self):
        ctx, original = fixture(70434)
        result = contacts.bind(ctx, original)
        offer = result[0]["sites"][0]
        self.assertEqual((offer["scenes"], offer["clips"]), ([0, 1, 2, 3], [3]))
        self.assertTrue(contacts.matches(ctx, result[0]))
        self.assertTrue(contacts.matches(ctx, result[2]))
        self.assertEqual((result[2]["op"], result[2]["counter"]), ("mixed", "UI8AH"))
        self.assertEqual([(v["actor"], v["flag"], v["scenes"], v.get("eventAction")) for v in result[2]["sites"]],
                         [(1047533, "UI8AL", [16], None), (2013645, "UI8BL", [18, 19], 2),
                          (2013646, "UI8CH", [20, 21], 31), (1051340, "UI8BH", [34], None)])
        wait = result[3]["sites"][0]
        self.assertEqual((wait["actor"], wait["scenes"], wait["eventAction"]), (2013647, [36, 37], 12))
        result[2]["sites"][1]["flag"] = "UI8CH"
        self.assertFalse(contacts.matches(ctx, result[2]))
        offer["scenes"].remove(2)
        self.assertFalse(contacts.matches(ctx, result[0]))

    def test_four_choices_are_native_and_no_unverified_shortcuts(self):
        route = contacts.bind(*fixture(70836))
        wait, prompt, report = [route[i]["sites"][0] for i in (1, 2, -1)]
        self.assertEqual((wait["scenes"], wait["eventAction"], wait["territory"]), ([4, 5], 12, 1207))
        self.assertEqual((prompt["scenes"], prompt["prompt"], prompt["fade"]), ([10, 11], "normal", True))
        self.assertEqual((report["scenes"], report["rewardScene"]), ([19, 20], 20))
        self.assertTrue(all("move" not in v["sites"][0] for v in route[:-1]))

    def test_all_partial_journal_subsets_reject_duplicates_and_count_drift(self):
        # Use the real front-end journal verifier with synthetic entries only.
        from itertools import combinations
        from importlib.util import module_from_spec, spec_from_file_location
        path = batch.ROOT / "work/original-client-run/msq_runtime.py"
        spec = spec_from_file_location("waiting_runtime", path)
        runtime = module_from_spec(spec)
        spec.loader.exec_module(runtime)
        for qid, seq in ((69960, 3), (70434, 2)):
            ctx, original = fixture(qid)
            route = contacts.bind(ctx, original)
            runtime._validate_stage(qid, route[seq])
            stage = runtime.MsqRuntime({qid: dict(id=qid, steps=route)}).stages[qid, seq]
            pool = stage["sites"]
            # A completed set advances immediately and is no longer a partial entry.
            for count in range(len(pool)):
                for chosen in combinations(pool, count):
                    seen = sorted(v["instance"] for v in chosen)
                    if qid == 69960:
                        values = [count, (2-count) << 4, 0, 0, 0, 0]
                    else:
                        a, b, c, d = [int(v in chosen) for v in pool]
                        values = [a | count << 4, b | d << 4, c << 4, 0, 0, 0]
                    entry = dict(vars=values, batchHeld=values[1] >> 4)
                    if seen:
                        entry["batchSeen"] = seen
                    self.assertEqual(runtime._progress(stage, entry), tuple(seen))
                    duplicate = dict(entry, batchSeen=[pool[0]["instance"]]*2)
                    wrong = dict(entry, vars=[values[0] ^ 16, *values[1:]])
                    self.assertIsNone(runtime._progress(stage, duplicate))
                    self.assertIsNone(runtime._progress(stage, wrong))

    def test_reject_changed_source_partial_routes_or_missing_markers(self):
        for qid in (69960, 70434, 70836):
            with self.subTest(qid=qid):
                ctx, route = fixture(qid)
                self.assertIsNone(contacts.bind(ctx, route[:-1]))
                with patch.object(contacts, "review_pops", return_value={}):
                    self.assertIsNone(contacts.bind(ctx, route))
                altered = deepcopy(ctx)
                altered["raw"]["hooks"]["IsAcceptEvent"]["steps"].pop(0)
                self.assertIsNone(contacts.bind(altered, route))
                changed = deepcopy(route)
                changed[-1]["sites"][0]["scenes"] = []
                self.assertIsNone(contacts.bind(ctx, changed))


if __name__ == "__main__":
    unittest.main()
