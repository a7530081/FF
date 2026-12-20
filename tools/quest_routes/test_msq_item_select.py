"""Offline positive and negative cases for TC event-item selection routes."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msq_batch import ROOT, context, unbound_content
from msq_item_select import _selection, bind, matches
from msq_sites import _script, make_offer, make_report
from msq_steps import make_steps


def source(q):
    ctx = context(ROOT, q)
    return ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)]


class ItemSelect(unittest.TestCase):
    def test_exact_picker_and_followups(self):
        for q, changed, seq, op, item, first, var, expected in (
            (68874, [2, 3, 4], 2, "talk", 2002553, 1, "UI8BH", [(7927606, [8, 9])]),
            (70439, [5], 5, "interact", 2003487, 4, "UI8BH", [(10310711, [19, 20, 21])]),
            (68843, [1], 1, "interact", 2002534, 1, "UI8CH",
             [(7947330, [2, 3]), (7947344, [4, 5]), (7947356, [6, 7])]),
            (69211, [1, 4], 4, "talk", 2002904, 3, "UI8BH",
             [(7891343, [14, 15]), (7810870, [17, 18]), (7810869, [20, 21])])):
            with self.subTest(q=q):
                ctx, base = source(q)
                before = deepcopy(base)
                route = bind(ctx, base)
                self.assertEqual(base, before)
                self.assertFalse(any(row["block"] for row in route) or unbound_content(ctx, route))
                self.assertEqual([s["seq"] for s in route if matches(ctx, s)], changed)
                self.assertEqual([a["seq"] for a, b in zip(route, base, strict=True) if a != b], changed)
                self.assertEqual(route[seq]["op"], op)
                sites = route[seq]["sites"]
                self.assertEqual([(v["instance"], v["scenes"]) for v in sites], expected)
                for site in sites:
                    self.assertEqual((site["selectItem"], site["selectScene"], site["selectFrom"],
                                      site["selectCounter"]), (item, site["scenes"][0], first, var))
                    self.assertIs(site["fade"], q == 70439)
                    self.assertFalse(set(site).intersection(("eventItem", "tradeItems", "move", "prompt")))
                    self.assertEqual(site["clips"], [])

    def test_care_is_two_separate_timed_visits(self):
        ctx, base = source(68874)
        route = bind(ctx, base)
        for i, scenes in ((3, [11, 12]), (4, [14, 15])):
            step = route[i]
            site, = step["sites"]
            self.assertEqual((step["op"], site["actor"], site["scenes"], site["eventAction"]),
                             ("wait", 1029250, scenes, 72))
            self.assertNotIn("selectItem", site)
            self.assertFalse(matches(ctx, base[i]))
            self.assertFalse(matches(ctx, dict(step, sites=[dict(site, eventAction=35)])))

    def test_counts_flags_and_arrival(self):
        ctx, base = source(68843)
        seed = bind(ctx, base)[1]
        self.assertEqual(seed["counter"], "UI8AH")
        self.assertEqual([v["flag"] for v in seed["sites"]], ["UI8BL", "UI8AL", "UI8BH"])
        ctx, base = source(69211)
        route = bind(ctx, base)
        arrival, = route[1]["sites"]
        self.assertEqual((route[1]["op"], arrival["territory"], arrival["instance"],
                          arrival["scenes"], arrival["clips"]), ("arrival", 844, 8132182, [2], [2]))
        self.assertEqual(route[4]["counter"], "UI8AL")
        self.assertFalse(any("flag" in v for v in route[4]["sites"]))
        self.assertFalse(matches(ctx, seed))

    def test_substitution_and_truncation(self):
        for q, seq, patches in (
            (68874, 2, (dict(selectItem=1), dict(selectScene=9), dict(selectFrom=True), dict(scenes=[8]))),
            (70439, 5, (dict(scenes=[19, 21]), dict(scenes=[19, 20]), dict(fade=False), dict(selectFrom=1))),
            (68843, 1, (dict(flag="UI8AL"), dict(selectCounter="UI8BH"), dict(instance=7947344))),
            (69211, 4, (dict(flag="UI8BL"), dict(scenes=[14, 16]), dict(selectItem=2002904.0)))):
            ctx, base = source(q)
            step = bind(ctx, base)[seq]
            for patch in patches:
                with self.subTest(q=q, patch=patch):
                    changed = deepcopy(step)
                    changed["sites"][0].update(patch)
                    self.assertFalse(matches(ctx, changed))
            self.assertFalse(matches(ctx, dict(step, sites=step["sites"][:-1])))
            self.assertFalse(matches(ctx, dict(step, counter="UI8BH")))

    def test_validate_native_hooks_independently_of_source_lock(self):
        for edit in ("item", "target", "quantity", "picker", "empty", "guard"):
            with self.subTest(edit=edit):
                ctx, base = source(68843)
                calls = _script(ctx)
                hooks = ctx["raw"]["hooks"]
                if edit == "item":
                    ctx["raw"]["defines"]["ITEM0"]["value"] += 1
                elif edit == "target":
                    hooks["IsEventItemUsable"]["steps"][0]["condition"] = "p3 == ITEM0"
                elif edit == "quantity":
                    hooks["GetEventItems"]["steps"][1]["args"][1]["expr"] = "p1:GetQuestUI8BH(p0:GetQuestId())"
                elif edit == "picker":
                    calls[2][0]["args"] = [1]
                elif edit == "empty":
                    calls[5].clear()
                else:
                    hooks["IsAnnounce"]["steps"].clear()
                with self.assertRaises(ValueError):
                    _selection(ctx, calls)
                self.assertIsNone(bind(ctx, base))

    def test_linked_changes_are_atomic(self):
        for q, n in ((68874, 11), (68874, 15), (70439, 20), (70439, 21), (69211, 2), (69211, 15)):
            with self.subTest(q=q, n=n):
                ctx, base = source(q)
                before = deepcopy(base)
                _script(ctx)[n].clear()
                self.assertIsNone(bind(ctx, base))
                self.assertEqual(base, before)
        ctx, base = source(69211)
        base[1] = base[2]
        self.assertIsNone(bind(ctx, base))
        self.assertIsNone(bind(*source(68821)))


if __name__ == "__main__":
    unittest.main()
