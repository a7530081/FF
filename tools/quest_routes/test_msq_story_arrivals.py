"""Offline evidence tests. No client, inventory, socket, or saved character."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_arrival_followups as proof
import msq_batch as batch
import msq_sites as sites
import msq_steps as steps


def fixture(q):
    x = batch.context(batch.ROOT, q)
    return x, [sites.make_offer(x), *steps.make_steps(x), sites.make_report(x)]


class StoryArrival(unittest.TestCase):
    def test_complete_pairs(self):
        for q, talk, scene, arrival, zone, level, clips in (
            (67879, 2, 7, 3, 212, 6433933, []), (69315, 3, 12, 5, 820, 8371164, [17])
        ):
            ctx, original = fixture(q)
            self.assertEqual([s["seq"] for s in original if s["block"]], [talk, arrival])
            row = batch.compile_row(ctx, batch.providers())
            route = row["steps"]
            self.assertFalse(any(s["block"] for s in route))
            self.assertEqual(proof.bind(ctx, original), route)
            self.assertEqual(route[talk]["sites"][0]["scenes"], [scene])
            self.assertNotIn("move", route[talk]["sites"][0])
            entered, = route[arrival]["sites"]
            self.assertEqual((entered["kind"], entered["territory"], entered["instance"], entered["clips"]),
                             ("arrival",zone,level,clips))
            self.assertNotIn("move", entered)
            self.assertEqual(route[0]["sites"][0]["clips"], [2] if q == 69315 else [])
            self.assertEqual({k: row[k] for k in batch.criteria(ctx)}, batch.criteria(ctx))
            self.assertEqual(row["rewards"], batch.providers()[2].make_rewards(ctx))

    def test_changed_actor_marker_branch_and_script_refused(self):
        for q in (67879,69315):
            ctx, original = fixture(q)
            ctx.pop("items", None)
            _, _, _, n, _, film = proof._STORY[q]
            for change in ("npc","area","listener","dialogue"):
                x = deepcopy(ctx)
                if change == "npc":
                    x["definition"]["steps"][proof._STORY[q][0]]["targetEnpc"][0]["levelRow"] += 1
                elif change == "area":
                    x["definition"]["steps"][n]["areaRows"][0]["levelRow"] += 1
                elif change == "listener":
                    next(row for row in x["dispatch"]["interactions"]
                         if row["headScene"] == film)["actor"]["id"] += 1
                else:
                    next(row for row in x["raw"]["scenes"] if row["scene"] == film)["steps"][-1]["args"] = [1]
                self.assertIs(proof.bind(x, original), original)
            broken = deepcopy(original)
            broken[0]["sites"][0]["actor"] += 1
            self.assertIs(proof.bind(ctx, broken), broken)

    def test_reused_actor_keeps_its_own_scene(self):
        other = batch.compile_row(batch.context(batch.ROOT, 70283), batch.providers())["steps"][1]
        self.assertNotIn("departure", other)
        self.assertEqual((other["sites"][0]["instance"], other["sites"][0]["scenes"]), (8370933, [2]))
        for q, seq in ((69183,4),(69318,1)):
            ctx = batch.context(batch.ROOT, q)
            stage = batch.compile_row(ctx,batch.providers())["steps"][seq]
            for repl in (None, [25], [26]) if q == 69183 else (None,[4]):
                changed = deepcopy(stage)
                if repl is None:
                    del changed["departure"]
                else:
                    changed["departure"]["scenes"] = repl
                with self.assertRaises(ValueError):
                    batch.validate_stage(ctx["definition"]["steps"][seq],changed,
                        batch.Counter(s["scene"] for s in ctx["raw"]["scenes"]),
                        verified_contact=changed, quest_id=q)

    def test_menu_is_local_and_has_no_progress_payload(self):
        x, _ = fixture(67879)
        steps._script(x,[7],local=True)
        calls = sites._script(x)[7]
        for method in ("return","QuestReward"):
            altered = deepcopy(calls)
            target = next(v for v in altered if "ret#182" in (v.get("condition") or ""))
            target.update(kind="action",method=method)
            with self.assertRaises(ValueError):
                steps._cosmetic_menu(x,altered)


if __name__ == "__main__":
    unittest.main()
