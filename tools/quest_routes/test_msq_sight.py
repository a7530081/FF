"""Offline checks for the linked 68821 TC lookout and rescue contacts."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msq_batch import ROOT, context, unbound_content
from msq_sight import _aim, matches, resolve
from msq_sites import _script, make_offer, make_report
from msq_steps import make_steps


def source(q=68821):
    ctx = context(ROOT, q)
    return ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)]


class Sight(unittest.TestCase):
    def test_complete_route_preserves_all_required_contacts(self):
        ctx, original = source()
        before = deepcopy(original)
        route = resolve(ctx, original)
        self.assertEqual(before, original)
        self.assertEqual(route[:2] + route[-1:], original[:2] + original[-1:])
        self.assertFalse(unbound_content(ctx, route))
        self.assertFalse(any(row["block"] for row in route))
        self.assertEqual([row["seq"] for row in route if matches(ctx, row)], [2, 3, 4, 5])
        self.assertEqual([row["op"] for row in route[2:6]], ["interact", "talk", "wait", "talk"])
        lookout, film, aid, talk = [row["sites"][0] for row in route[2:6]]
        self.assertEqual([(v["actor"], v["instance"], v["scenes"], v["clips"], v["fade"])
                          for v in (lookout, film, aid, talk)],
                         [(2009963, 7929575, [4, 5, 6], [], True),
                          (1029818, 7929578, [8], [8], False),
                          (1029819, 7929581, [9, 10], [], True),
                          (1029844, 7929596, [12], [], False)])
        self.assertEqual((lookout["snipeScene"], aid["eventAction"]), (5, 35))
        self.assertTrue(all(v["territory"] == 814 and "move" not in v for s in route for v in s["sites"]))

    def test_success_and_cancel_are_disjoint(self):
        ctx, _ = source()
        for index, patch in ((2, dict(id=1)), (3, dict(condition="ret#2 == SNIPE_RESULT_SUCCESS")),
                             (4, dict(condition="not ret#1 == SNIPE_RESULT_SUCCESS")),
                             (4, dict(method="Skip")), (5, dict(condition="not ret#2 == SNIPE_RESULT_SUCCESS")),
                             (6, dict(args=[1]))):
            with self.subTest(index=index, patch=patch):
                calls = deepcopy(_script(ctx))
                calls[5][index].update(patch)
                with self.assertRaises(ValueError):
                    _aim(calls)

    def test_no_ambient_shortcuts_or_substituted_actions(self):
        ctx, original = source()
        route = resolve(ctx, original)
        for seq, patch in ((2, dict(instance=7929743)), (2, dict(scenes=[5, 6])),
                           (2, dict(scenes=[4, 5])), (2, dict(snipeScene=6)),
                           (2, dict(snipeScene=5.0)), (2, dict(fade=1)),
                           (3, dict(scenes=[7])), (3, dict(clips=[])),
                           (4, dict(scenes=[10])), (4, dict(scenes=[8], clips=[8])),
                           (4, dict(eventAction=53)), (4, dict(fade=False)),
                           (5, dict(scenes=[11])), (5, dict(actor=1029821)),
                           (5, dict(move={"pop": 7929579}))):
            with self.subTest(seq=seq, patch=patch):
                row = deepcopy(route[seq])
                row["sites"][0].update(patch)
                self.assertFalse(matches(ctx, row))
        self.assertFalse(matches(ctx, dict(route[4], op="talk")))
        self.assertTrue(all(not matches(ctx, row) for row in original))

    def test_atomic_refusal_on_changed_evidence(self):
        for edit in ("target", "cancel", "cue", "movie", "action", "position", "branch", "report"):
            with self.subTest(edit=edit):
                ctx, original = source()
                calls = _script(ctx)
                if edit == "target":
                    ctx["story"]["objectives"]["sequences"][1]["listeners"][0]["id"] += 1
                elif edit == "cancel":
                    calls[5][4].pop("condition")
                elif edit == "cue":
                    calls[4].clear()
                elif edit == "movie":
                    calls[8][1]["cutsceneIds"] = [1966]
                elif edit == "action":
                    ctx["raw"]["defines"]["EVENTACTION0"]["value"] = 53
                elif edit == "position":
                    calls[6].insert(1, dict(method="LoadMovePosition", args=[{"define": "POPRANGE1"}]))
                elif edit == "branch":
                    original[3]["sites"][0]["scenes"] = [8]
                elif edit == "report":
                    original[-1]["sites"][0]["instance"] += 1
                before = deepcopy(original)
                self.assertIsNone(resolve(ctx, original))
                self.assertEqual(original, before)

    def test_no_other_snipe_quest_inherits_the_binding(self):
        for q in (68859, 69216):
            with self.subTest(q=q):
                ctx, original = source(q)
                self.assertIsNone(resolve(ctx, original))
                self.assertFalse(matches(ctx, original[2]))


if __name__ == "__main__":
    unittest.main()
