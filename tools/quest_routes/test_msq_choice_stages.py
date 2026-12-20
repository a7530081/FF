"""Verify the five task-specific adapters without launching a client or host."""
from copy import deepcopy
import json
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_choice_stages as choices
import msq_sites as sites
import msq_steps as steps


# seq, next, NPC, scenes, movie acknowledgements
CASES = {
    68079: (1, 255, 1020642, [8, 9], []),
    68559: (1, 255, 1024731, [3, 4], []),
    65963: (1, 2, 1010997, [3, 4], [4]),
    68817: (5, 255, 1030610, [16, 17], [17]),
    69911: (2, 3, 1038651, [6, 7], [7]),
}


def source(q):
    return {k: v for k, v in batch.context(batch.ROOT, q).items() if k != "items"}


def recovered(ctx):
    q = ctx["id"]
    n, following, *_ = CASES[q]
    step = ctx["definition"]["steps"][n]
    reason = "special-objective" if q in (68079, 68559) else "scene-choice"
    return choices.resolve(ctx, step, following, reason)


def candidate(ctx):
    stages = [sites.make_offer(ctx), *steps.make_steps(ctx), sites.make_report(ctx)]
    stages[CASES[ctx["id"]][0]] = recovered(ctx)
    return stages


def scene(ctx, number):
    row, = (s for s in ctx["raw"]["scenes"] if s["scene"] == number)
    return row["steps"]


class ChoiceStages(unittest.TestCase):
    def test_only_normal_returns_and_complete_coverage(self):
        for q, (n, following, actor, order, movies) in CASES.items():
            with self.subTest(q=q):
                ctx = source(q)
                original = deepcopy(ctx)
                stages = candidate(ctx)
                before = deepcopy(stages)
                result = choices.finish(ctx, stages) if q in (65963, 68817, 69911) else stages
                self.assertEqual(stages, before)
                self.assertEqual(ctx, original)
                self.assertTrue(result and all(not s["block"] for s in result))
                self.assertEqual(batch.unbound_content(ctx, result), "")
                site, = result[n]["sites"]
                self.assertEqual((site["actor"], site["scenes"], site["clips"]), (actor, order, movies))
                self.assertEqual(site.get("prompt"), None if q == 68559 else "normal")
                self.assertEqual(site["fade"], q in (68079, 68559))
                self.assertEqual(result[-1]["op"], "complete")
                self.assertEqual(result[n+1]["seq"], following)
                if q == 65963:
                    self.assertEqual([s["sites"][0]["move"]["pop"] for s in result[1:3]], [5608625, 5608535])
                if q == 68817:
                    door = result[-1]["departure"]
                    self.assertEqual((door["actor"], door["scenes"], door["move"]["pop"]), (1030533, [21], 8011414))
                    self.assertEqual(result[1]["sites"][0]["scenes"], [3, 4])
                    self.assertEqual(site["move"]["territory"], 819)
                if q == 69911:
                    handover, = result[1]["sites"]
                    self.assertEqual((handover["eventItem"], handover["scenes"], handover["clips"]),
                                     (2003182, [2, 3, 4], [4]))

    def test_fail_closed_on_changed_actor_guards_or_handlers(self):
        for q, (n, following, _, order, _) in CASES.items():
            ctx = source(q)
            step = ctx["definition"]["steps"][n]
            reason = "special-objective" if q in (68079, 68559) else "scene-choice"
            self.assertIsNone(choices.resolve(ctx, step, following+1, reason))
            self.assertIsNone(choices.resolve(ctx, step, following, "scene-gap"))
            for case in ("listener", "hook", "reply", "cancel", "extra"):
                with self.subTest(q=q, change=case):
                    c = deepcopy(ctx)
                    if case == "listener":
                        c["definition"]["steps"][n]["interactions"][0]["actorId"] += 1
                    elif case == "hook":
                        c["raw"]["hooks"]["IsAcceptEvent"]["steps"].pop()
                    elif case == "reply":
                        scene(c, order[1])[-1]["args"] = [True]
                    elif case == "cancel":
                        calls = scene(c, 8 if q == 68559 else order[0])
                        next(a for a in calls if a["method"] == "CancelEventScene")["condition"] = "ret#5 == 2"
                    else:
                        scene(c, order[1]).insert(-1, dict(method="QuestCompleted"))
                    self.assertIsNone(recovered(c))

    def test_wrong_merchants_are_not_progress(self):
        for actor, number in ((1024732, 8), (1024733, 9)):
            ctx = source(68559)
            cancel, = (a for a in scene(ctx, number) if a["method"] == "CancelEventScene")
            self.assertIsNone(cancel.get("condition"))
            self.assertNotIn(actor, [a["actor"] for a in recovered(ctx)["sites"]])
            scene(ctx, number).remove(cancel)
            self.assertIsNone(recovered(ctx))

    def test_no_partial_confirmation_or_landing(self):
        for q, extra in ((65963, 8), (68817, 3), (68817, 21), (69911, 4)):
            with self.subTest(q=q, scene=extra):
                ctx = source(q)
                stages = candidate(ctx)
                c = deepcopy(ctx)
                scene(c, extra).pop()
                self.assertIsNone(choices.finish(c, stages))
                if q == 65963:
                    ctx["dispatch"]["e27_255Relocations"][1]["afterScene"] = 7
                elif q == 68817:
                    ctx["definition"]["zone"]["popRanges"][5]["position"][0] += 1
                else:
                    stages[1]["sites"][0]["eventItem"] += 1
                self.assertIsNone(choices.finish(ctx, stages))

    def test_local_marker_matrices_when_available(self):
        verified = 0
        for (q, _), (pop, zone, pos, yaw) in choices._POPS.items():
            bg = {141: "w1f2", 155: "r1f1", 819: "n4t1", 844: "n4e1"}[zone]
            folders = ("state/conversion-cache/territories", "work/codex/cache/territories")
            path = next((p for d in folders if (p := batch.ROOT / d / bg / "scene/markers.json").is_file()), None)
            if not path:
                continue
            self.assertEqual(path.resolve(), path)
            self.assertLess(path.stat().st_size, 32 << 20)
            doc = json.loads(path.read_bytes())
            self.assertIn(zone, doc["territoryTypes"])
            row, = (r for r in doc["markers"]["popRanges"] if r["InstanceId"] == pop)
            self.assertEqual(row["layer"], "QST_GaiUse615" if q == 65963 else "QST_LucKma103")
            self.assertEqual(row["layerFile"], "planevent")
            self.assertLess(math.dist(row["position"], pos), .001)
            matrix = row["matrix"]
            self.assertAlmostEqual(math.atan2(matrix[8], matrix[10]), yaw, places=7)
            verified += 1
        if not verified:
            self.skipTest("No local conversion markers")


if __name__ == "__main__":
    unittest.main()
