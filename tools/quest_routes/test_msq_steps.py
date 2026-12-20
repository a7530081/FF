"""Focused checks for the intermediate MSQ compiler using supplied source rows."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if HERE.name == "msq27-steps":
    # Candidate runs next to frozen data. Formal placement uses the normal path.
    sys.path.insert(0, str(HERE.parents[3] / "tools" / "quest_routes"))
sys.path.insert(0, str(HERE))
from msq_batch import context, ROOT
from msq_steps import make_steps


def _source(quest):
    data = context(ROOT, quest)
    # Keep mutations isolated from the compiler's caches. No item table is
    # needed for this compiler pass.
    return deepcopy({k: v for k, v in data.items() if k != "items"})


def _step(data, seq=1):
    return next(s for s in make_steps(data) if s["seq"] == seq)


def _event(data, seq=1):
    return next(s for s in data["dispatch"]["interactions"]
                if s["sequence"] == seq and s["completesStep"])


class IntermediateObjectives(unittest.TestCase):
    def assertClosed(self, step, reason=None):
        self.assertEqual((step["op"], step["sites"]), ("blocked", []))
        self.assertTrue(step["block"])
        if reason is not None:
            self.assertEqual(step["block"], reason)

    def test_exact_single_talk(self):
        result = make_steps(_source(70480))
        self.assertEqual(len(result), 1)
        step = result[0]
        self.assertEqual((step["seq"], step["op"], step["block"]), (1, "talk", ""))
        self.assertEqual(step["sites"], [
            dict(kind="npc", actor=1048134, instance=10415976, territory=1207,
                 position=[-2.936, -0.45, 2.186], scenes=[3], clips=[], fade=False)])

    def test_interaction_keeps_clip_and_exact_instance(self):
        ctx = _source(68028)
        step = _step(ctx)
        self.assertEqual(step["op"], "interact")
        self.assertEqual(step["sites"], [
            dict(kind="eobj", actor=2007834, instance=6790655, territory=614,
                 position=[487.074, 50.471, -115.011], scenes=[5], clips=[5], fade=False)])
        placement = ctx["definition"]["steps"][1]["targetEobj"][0]["levelRows"][0]
        placement["levelRow"] += 1
        self.assertClosed(_step(ctx), "placement-id")

    def test_no_implicit_skip_even_if_later_segment_is_supported(self):
        ctx = _source(65901)
        stages = make_steps(ctx)
        seqs = [s["seq"] for s in ctx["definition"]["steps"] if 0 < s["seq"] < 255]
        self.assertEqual([s["seq"] for s in stages], seqs)
        self.assertClosed(stages[0], "special-objective")
        self.assertClosed(stages[1], "deliver-item")
        self.assertEqual(stages[2]["op"], "talk")
        self.assertTrue(all(s["block"] for s in make_steps(_source(66726))))

    def test_search_hints_bind_actual_sites_not_area_centers(self):
        row = _source(67880)
        stages = [s for s in make_steps(row) if 2 <= s["seq"] <= 5]
        self.assertEqual([(s["op"], s["sites"][0]["instance"], s["sites"][0]["scenes"])
                          for s in stages], [("talk", 6433065 + i, [7 + 4*i]) for i in range(4)])
        site = _step(_source(68215))["sites"][0]
        self.assertEqual((site["kind"], site["actor"], site["instance"], site["scenes"]),
                         ("eobj", 2008475, 6908645, [3]))
        self.assertNotEqual(site["instance"], 6908651)

    def test_search_hints_reject_ambiguous_or_stale_evidence(self):
        for bad in ("duplicate", "center", "name", "guard", "not-sole", "late", "kill", "scene"):
            ctx = _source(67880)
            step = ctx["definition"]["steps"][2]
            objective = next(t for t in ctx["story"]["objectives"]["todos"] if t["completesSeq"] == 2)
            candidate = next(t for t in ctx["story"]["scriptActors"] if t["id"] == 1017732)
            event = next(t for t in ctx["dispatch"]["interactions"]
                         if t["sequence"] == 2 and t["actor"]["id"] == 1017732)
            if bad == "duplicate":
                candidate["placementCandidates"] *= 2
            elif bad == "center":
                candidate["placementCandidates"][0]["levelId"] = step["areaRows"][0]["levelRow"]
            elif bad == "name":
                ctx["raw"]["defines"]["ACTOR3"]["value"] += 1
            elif bad == "guard":
                ctx["raw"]["hooks"]["IsAcceptEvent"]["steps"] = []
            elif bad == "not-sole":
                objective["targets"] *= 2
            elif bad == "late":
                event["nextSequenceOnComplete"] = 255
            elif bad == "kill":
                step["kills"] = [1]
            else:
                event["scenes"][0]["reward"] = True
            with self.subTest(bad=bad):
                self.assertClosed(_step(ctx, 2), "special-objective")
        other = _source(68215)
        other["definition"]["steps"][1]["targetEobj"][0]["levelRows"][0]["levelRow"] = 6908645
        self.assertClosed(_step(other), "special-objective")

    def test_original_guards_remain(self):
        for quest, seq, reason in [
            (67116, 1, "journey-required"), (67116, 3, "journey-required"),
            (67119, 2, "journey-required"), (65965, 1, "oath-object"),
            (68054, 2, "scene-movement"), (70454, 2, "scene-movement"),
            (70413, 1, "scene-branch"), (66897, 1, "instance-entry"),
            (67131, 3, "quest-battle"), (67123, 4, "kill"),
            (66992, 2, "mixed-targets"), (70909, 1, "scene-choice"),
            (67884, 3, "qualification-equip"), (68032, 5, "qualification-equip"),
            (68840, 2, "qualification-mount"), (68840, 3, "qualification-mount"),
            (69910, 6, "qualification-mount"), (70837, 4, "qualification-status"),
        ]:
            with self.subTest(quest=quest, seq=seq):
                self.assertClosed(_step(_source(quest), seq), reason)

    def test_order_alignment_alone_is_insufficient(self):
        ctx = _source(67133)
        self.assertEqual(_event(ctx)["confidence"], "order-dp")
        self.assertEqual(_step(ctx)["op"], "talk")
        for mode in ("conflict", "missing", "wrong-branch", "multiple"):
            with self.subTest(mode=mode):
                data = deepcopy(ctx)
                if mode == "conflict":
                    data["dispatch"]["e28"]["crossCheck"]["orderConsistent"] = False
                elif mode == "missing":
                    data["raw"]["hooks"].pop("IsAcceptEvent")
                elif mode == "wrong-branch":
                    data["raw"]["hooks"]["IsAcceptEvent"]["steps"][1]["condition"] += " and extra"
                else:
                    data["dispatch"]["interactions"].append(deepcopy(_event(data)))
                self.assertClosed(_step(data))

    def test_cross_table_mismatches_and_extra_actions_close_the_step(self):
        ctx = _source(70480)
        for mode in ("position", "actor", "ambiguous", "trigger", "next", "trade", "battle",
                     "extra", "script", "reused", "reply", "quantity", "scene"):
            with self.subTest(mode=mode):
                data = deepcopy(ctx)
                definition = data["definition"]["steps"][1]
                event = _event(data)
                target = definition["targetEnpc"][0]
                if mode == "position":
                    target["position"][1] += 1
                elif mode == "actor":
                    data["raw"]["defines"][event["actor"]["define"]]["value"] += 1
                elif mode == "ambiguous":
                    definition["targetEnpc"].append(deepcopy(target))
                elif mode == "trigger":
                    event["trigger"] = "kill"
                elif mode == "next":
                    event["nextSequenceOnComplete"] = 2
                elif mode == "trade":
                    event["handsOverItems"] = True
                elif mode == "battle":
                    event["startsQuestBattle"] = 53
                elif mode == "extra":
                    definition["eventActionId"] = 5
                elif mode == "script":
                    s = next(v for v in data["raw"]["scenes"] if v["scene"] == 3)
                    s["steps"][-1]["args"] = [1]
                elif mode == "reused":
                    data["dispatch"]["interactions"].append(dict(
                        sequence=255, scenes=deepcopy(event["scenes"])))
                elif mode == "reply":
                    event["scenes"][0]["returns"][0]["cond"] = "choice"
                elif mode == "quantity":
                    definition["todos"][0]["qty"] = 2
                elif mode == "scene":
                    event["playPlan"][0]["scene"] += 1
                self.assertClosed(_step(data))

    def test_invalid_identity_and_duplicate_sequence_are_rejected(self):
        data = _source(70480)
        data["raw"]["questId"] += 1
        with self.assertRaisesRegex(ValueError, "source-id"):
            make_steps(data)
        data = _source(70480)
        rows = data["definition"]["steps"]
        rows.insert(1, deepcopy(rows[1]))
        with self.assertRaisesRegex(ValueError, "invalid-steps"):
            make_steps(data)


class LocalSceneProof(unittest.TestCase):
    def test_bounded_run_and_local_dialog_choice(self):
        for quest, seq, actor, scene, op in (
            (67134, 1, 1013033, 2, "talk"),   # Unrelated gap after ambient speakers
            (67881, 1, 1017865, 4, "talk"),   # Missing present-only listeners
            (67886, 1, 1017768, 5, "talk"),   # Later unrelated order inversion
            (68029, 1, 1020012, 4, "talk"),   # Beyond the next grounded neighbor
            (68080, 5, 2008212, 48, "interact"),
            (67774, 2, 1016583, 9, "talk"),   # Local choices, one empty return
            (67780, 1, 1016811, 3, "talk"),
        ):
            with self.subTest(quest=quest, seq=seq):
                step = _step(_source(quest), seq)
                self.assertEqual((step["op"], step["block"]), (op, ""))
                site, = step["sites"]
                self.assertEqual((site["actor"], site["scenes"]), (actor, [scene]))

    def test_unsafe_neighbors_and_extra_objectives_stay_closed(self):
        for quest, seq, reason in (
            (67139, 1, "scene-gap"),       # adjacent script is not empty
            (69900, 4, "scene-gap"),       # costly unpinned object pairing
            (69170, 2, "scene-unbound"),   # conflicting target speaker
            (70418, 4, "scene-unbound"),   # possible travel
            (68068, 4, "scene-choice"),    # another indexed listener
            (68681, 3, "scene-choice"),
            (70909, 1, "scene-choice"),    # cancel branch
            (67133, 3, "scene-reply"),     # non-empty return
        ):
            with self.subTest(quest=quest, seq=seq):
                self.assertEqual(_step(_source(quest), seq),
                                 dict(seq=seq, op="blocked", block=reason, sites=[]))

    def test_local_pin_requires_all_three_tables_and_the_replay_guard(self):
        original = _source(67134)
        for mode in ("counter", "raw-guard", "listener", "move", "order", "unassigned",
                     "missing-boundary", "multiple", "duty", "branch", "wrong-role"):
            with self.subTest(mode=mode):
                data = deepcopy(original)
                dispatch = data["dispatch"]
                step = data["definition"]["steps"][1]
                event = _event(data)
                hook = data["raw"]["hooks"]["IsAcceptEvent"]["steps"]
                sheet = data["story"]["objectives"]["sequences"][0]["listeners"]
                if mode == "counter":
                    step["counters"][0]["var"] = "UI8AH"
                elif mode == "raw-guard":
                    guard = next(op for op in hook if op.get("args") == [False]
                                 and "UI8AL" in (op.get("condition") or ""))
                    guard["condition"] += " and extra"
                elif mode == "listener":
                    event["actor"]["listenerRow"] += 1
                elif mode == "move":
                    event["needsFadeOrZoneMove"] = True
                elif mode == "order":
                    cross = dispatch["e28"]["crossCheck"]
                    cross["orderConsistent"] = False
                    cross["violations"].append(dict(sequence=1, scene=2))
                elif mode == "unassigned":
                    dispatch["noScene"].append(dict(sequence=1, actor=event["actor"]))
                elif mode == "missing-boundary":
                    data["raw"]["scenes"] = [s for s in data["raw"]["scenes"] if s["scene"] != 1]
                elif mode == "multiple":
                    sheet[1].update(role="target", todoIndex=0)
                elif mode == "duty":
                    step["dutyClearCfcId"] = 1
                elif mode == "branch":
                    event["playPlan"][0]["when"] = dict(op="eq", value=1)
                elif mode == "wrong-role":
                    event["scenes"][0]["reward"] = True
                self.assertEqual(_step(data)["op"], "blocked")

    def test_menu_must_not_control_server_state(self):
        original = _source(67774)
        for mode in ("cancel", "return", "unknown-result", "second-menu", "conditional-menu",
                     "use-result", "bad-label", "effect", "cutscene-choice"):
            with self.subTest(mode=mode):
                data = deepcopy(original)
                calls = next(s for s in data["raw"]["scenes"] if s["scene"] == 9)["steps"]
                menu = next(v for v in calls if v["kind"] == "menu")
                choice = next(v for v in calls if "ret#" in (v.get("condition") or ""))
                if mode == "cancel":
                    calls.insert(-1, dict(kind="scene_end", method="CancelEventScene", args=[]))
                elif mode == "return":
                    calls[-1]["args"] = [{"result": menu["id"]}]
                elif mode == "unknown-result":
                    choice["condition"] = "ret#999 == 1"
                elif mode == "second-menu":
                    calls.insert(-1, deepcopy(menu))
                elif mode == "conditional-menu":
                    menu["condition"] = "custom"
                elif mode == "use-result":
                    choice["args"] = [{"nested": [{"result": menu["id"]}]}]
                elif mode == "bad-label":
                    menu["textKeys"][1] = menu["textKeys"][0]
                elif mode == "effect":
                    calls.insert(-1, dict(kind="work", method="SetWork", args=[]))
                elif mode == "cutscene-choice":
                    choice.update(kind="cutscene", method="PlayCutScene")
                self.assertEqual(_step(data, 2)["op"], "blocked")


class EarlyIndexProof(unittest.TestCase):
    def test_named_sheet_bindings_before_dispatch_was_available(self):
        for quest, seq, actor, scene in (
            (67184, 1, 1013100, 6), (67190, 1, 1012401, 4),
            (67195, 1, 1012423, 3), (67197, 1, 1012422, 5),
            (67198, 1, 1013166, 9), (67201, 1, 1014677, 8),
            (67692, 3, 1012326, 13), (67693, 1, 1015980, 3),
            (67694, 1, 1015987, 4), (67697, 2, 1012401, 7),
            (67698, 1, 1012384, 6), (67699, 3, 1016049, 24),
        ):
            with self.subTest(quest=quest, seq=seq):
                data = _source(quest)
                self.assertFalse(data["dispatch"])
                result = _step(data, seq)
                self.assertEqual((result["op"], result["block"]), ("talk", ""))
                site, = result["sites"]
                self.assertEqual((site["actor"], site["scenes"]), (actor, [scene]))
                assignment, = [v for v in data["definition"]["steps"][seq]["scenes"]
                               if v["scene"] == scene]
                self.assertEqual(assignment["confidence"], "speaker-join")

    def test_early_joins_are_not_enough_without_independent_evidence(self):
        original = _source(67184)
        for mode in ("role", "next-speaker", "same-name", "wrong-sequence", "guard",
                     "unassigned", "reward", "conflict", "double", "menu", "warp"):
            with self.subTest(mode=mode):
                data = deepcopy(original)
                sheet = data["story"]["objectives"]["sequences"]
                stage = next(v for v in sheet if v["seq"] == 1)
                definition, raw = data["definition"], data["raw"]
                step = definition["steps"][1]
                handler = next(v for v in raw["scenes"] if v["scene"] == 6)
                if mode == "role":
                    stage["listeners"][1]["role"] = "enemy"
                elif mode == "next-speaker":
                    neighbor = next(v for v in raw["scenes"] if v["scene"] == 7)
                    next(v for v in neighbor["steps"] if v["kind"] == "talk")["speaker"] = None
                elif mode == "same-name":
                    raw["defines"]["ACTOR5"]["name"] = raw["defines"]["ACTOR4"]["name"]
                elif mode == "wrong-sequence":
                    data["lane"] = "hw-4"
                elif mode == "guard":
                    terms = raw["hooks"]["IsAcceptEvent"]["steps"]
                    guard = next(v for v in terms if "UI8AL" in (v.get("condition") or "")
                                 and "== SEQ_1 and p3 == ACTOR4" in v["condition"])
                    guard["condition"] += " and extra"
                elif mode == "unassigned":
                    link = next(v for v in step["interactions"] if v["role"] == "target")
                    next(v for v in link["candidateScenes"] if v["scene"] == 6)["assignedHere"] = False
                elif mode == "reward":
                    definition["turnIn"]["rewardScene"] += 1
                elif mode == "conflict":
                    definition["sceneDispatch"]["textOrderViolations"].append(dict(
                        laterTextInEarlierSeq={"scene": 6}, earlierTextInLaterSeq={"scene": 7}))
                elif mode == "double":
                    step["scenes"].append(deepcopy(next(v for v in step["scenes"] if v["scene"] == 6)))
                elif mode == "menu":
                    handler["steps"][-1]["args"] = [1]
                elif mode == "warp":
                    definition["sceneDispatch"]["warpScenes"].append(6)
                self.assertEqual(_step(data), dict(seq=1, op="blocked", sites=[], block="scene-index"))

    def test_unassigned_ambiguous_or_interrupted_sequences_remain_blocked(self):
        for quest, seq in ((67182, 1), (67187, 2), (67188, 2), (67192, 1),
                           (67197, 2), (67203, 1), (67699, 1)):
            with self.subTest(quest=quest, seq=seq):
                self.assertEqual(_step(_source(quest), seq),
                                 dict(seq=seq, op="blocked", sites=[], block="scene-index"))

    def test_arr_enemy_stations_cannot_be_completed_by_dialogue(self):
        for quest, sequences in ((65900, (2,)), (65904, (3, 4)), (65954, (4, 5)),
                                 (65958, (3,)), (65959, (4, 7, 10))):
            data = _source(quest)
            for seq in sequences:
                with self.subTest(quest=quest, seq=seq):
                    group = next(v for v in data["story"]["objectives"]["sequences"] if v["seq"] == seq)
                    self.assertTrue(any(v["role"] == "enemy" for v in group["listeners"]))
                    self.assertEqual(_step(data, seq),
                                     dict(seq=seq, op="blocked", sites=[], block="station-proof"))


if __name__ == "__main__":
    unittest.main()
