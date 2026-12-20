"""Focused offline checks for the two Nidhana contacts and the later lookout."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_contact_hunt as contact
from msq_sites import make_offer, make_report
from msq_steps import make_steps


def source():
    ctx = batch.context(batch.ROOT, 69909)
    return ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)]


class ContactHunt(unittest.TestCase):
    def test_talk_then_three_distinct_enemies_then_talk_again(self):
        ctx, route = source()
        before = deepcopy(route)
        result = contact.bind(ctx, route)
        self.assertIsNotNone(result)
        self.assertEqual(route, before)
        self.assertFalse(batch.unbound_content(ctx, result))
        self.assertFalse(any(s["block"] for s in result))
        self.assertIsNone(contact.bind(ctx, result))
        for i, step in enumerate(result):
            self.assertEqual(contact.matches(ctx, step), i in (1, 4))
            if i not in (1, 4):
                self.assertEqual(step, before[i])
        hunt = result[1]
        self.assertEqual(hunt["op"], "kill")
        trigger, = hunt["triggers"]
        self.assertEqual((trigger["kind"], trigger["actor"], trigger["instance"], trigger["scenes"]),
                         ("npc", 1038638, 8931810, [2]))
        self.assertEqual(result[2]["sites"], [dict(trigger, scenes=[6])])
        self.assertEqual([(s["actor"], s["instance"]) for s in hunt["sites"]],
                         [(14004, 8946094), (14005, 8946095), (14003, 8946103)])
        for s in hunt["sites"]:
            e = s["enemy"]
            self.assertEqual((e["scene"], e["range"], e["center"]), (2, 8931810, trigger["position"]))
            self.assertEqual((e["model"], e["human"], e["wave"], e["counter"]), (0, True, 1, ""))
            self.assertEqual((e["nameId"], e["name"]), (11041, "被控制的帝國兵"))

    def test_wait_before_movie_and_no_invented_move(self):
        ctx, route = source()
        wait = contact.bind(ctx, route)[4]
        obj, = wait["sites"]
        self.assertEqual((wait["op"], obj["actor"], obj["instance"]), ("wait", 2011954, 8951236))
        self.assertEqual((obj["eventAction"], obj["scenes"], obj["clips"]), (50, [8, 9], [9]))
        self.assertNotIn("move", obj)
        self.assertFalse(contact.matches(ctx, route[4]))
        obj["clips"].clear()
        self.assertFalse(contact.matches(ctx, wait))

    def test_reject_peer_quest_same_name_and_replayed_contact(self):
        ctx, route = source()
        hunt = contact.bind(ctx, route)[1]
        peer = contact._bindings(batch.ROOT)["69907"]["enemies"]["ENEMY1"]
        for source_key in ("actor", "instance", "position"):
            forged = deepcopy(hunt)
            forged["sites"][1][source_key] = peer[{"actor": "bNpcBaseId", "instance": "layoutInstanceId",
                                                   "position": "position"}[source_key]]
            self.assertFalse(contact.matches(ctx, forged))
        for key, bad in (("counter", "UI8AL"), ("wave", 2), ("nameId", 11042), ("scene", 6)):
            forged = deepcopy(hunt)
            forged["sites"][0]["enemy"][key] = bad
            self.assertFalse(contact.matches(ctx, forged))
        hunt["triggers"][0]["scenes"] = [6]
        self.assertFalse(contact.matches(ctx, hunt))

    def test_changed_listener_owner_scene_or_followup_closes_route(self):
        ctx, route = source()
        with patch.object(contact, "_bindings", return_value={}):
            self.assertIsNone(contact.bind(ctx, route))
        for key, change in (("raw", lambda v: v["scenes"][2]["steps"].pop(-2)),
                            ("raw", lambda v: v["scenes"][4]["steps"].pop(0)),
                            ("story", lambda v: v["objectives"]["sequences"][0]["listeners"].pop())):
            changed = deepcopy(ctx[key])
            change(changed)
            self.assertIsNone(contact.bind(dict(ctx, **{key: changed}), route))
        route[2]["sites"][0]["scenes"] = [2]
        self.assertIsNone(contact.bind(ctx, route))

    @unittest.skipUnless((batch.ROOT.parent / "素材提取/named_tables/exd/Level.exh").is_file(),
                         "Optional local TC sheet export unavailable")
    def test_tc_layout_and_peer_appearance(self):
        import ambient_expansion as a

        a.check_headers()
        rows = a.tc.read(a.EXD, "Level", rows={8931810, 8946094, 8946095, 8946103, 8951236})
        names = a.tc.read(a.EXD, "BNpcName", rows={11041, 11042}, want={"Column0"})
        self.assertEqual(names[11041]["Column0"], names[11042]["Column0"])
        appearances = a.appearances(a.tc.read(a.EXD, "BNpcBase", rows=set(range(14003, 14009))))
        self.assertEqual(appearances[14005], appearances[14007])
        self.assertEqual(appearances[14003], appearances[14006])
        path = contact.bind(*source())
        for s in path[1]["sites"] + path[1]["triggers"] + path[4]["sites"]:
            row = rows[s["instance"]]
            self.assertEqual((row["Column6"], row["Column9"]), (s["actor"], 957))
            self.assertEqual(row["Column5"], {"npc": 8, "enemy": 9, "eobj": 45}[s["kind"]])
            for i in range(3):
                self.assertAlmostEqual(s["position"][i], row[f"Column{i}"], delta=0.001)
            if s["kind"] == "enemy":
                self.assertEqual(appearances[s["actor"]]["modelType"], 1)
                self.assertAlmostEqual(s["enemy"]["yaw"], row["Column3"], delta=0.0001)


if __name__ == "__main__":
    unittest.main()
