"""Offline checks for step_pairs.py. Only in-memory copies are mutated."""
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("step_pairs", Path(__file__).with_name("step_pairs.py"))
pairs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pairs)


class TestPairs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = pairs.load()
        cls.rows = pairs.generate(cls.data)
        cls.by_quest = {r["quest"]: r for r in cls.rows}

    def reject(self, q, path, value):
        """Try a real row with exactly one corrupted datum."""
        with self.subTest(quest=q, path=path, value=value):
            case = copy.deepcopy(self.data[q])
            target = case
            parts = [int(k) if k.lstrip("-").isdigit() else k for k in path.split(".")]
            for key in parts[:-1]:
                target = target[key]
            target[parts[-1]] = value
            with self.assertRaises(ValueError):
                pairs.generate({**self.data, q: case})

    def test_numeric_schema_and_reviewed_values(self):
        self.assertEqual(len(self.rows), 16)
        self.assertEqual(list(self.by_quest), sorted(pairs.SCOPE))
        for row in self.rows:
            self.assertEqual(list(row), pairs.FIELDS)
            self.assertTrue(all(type(v) is int for v in row.values()))
        # Intentional drift alarm for every emitted integer in the reviewed 16 rows.
        raw = json.dumps(self.rows, separators=(",", ":"), sort_keys=True).encode()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         "795608f8eb01d868e1a9d1a7c808626a1e69e1371e98a24c5e2b07b44a0a7bd7")
        self.assertEqual(list(self.by_quest[70210].values()),
                         [70210, 3, 896, 89, 1097, 4, 958, 9553503, 2013225, 854656, 0, 1900820, 1,
                          9564106, 15, 9564110, 1119, 23, 1, 1044270, 9563513, 27, 11995, 15074])
        self.assertEqual(list(self.by_quest[70427].values()),
                         [70427, 1, 824, 92, 1193, 4, 1187, 10284570, 2013642, 854744, 0, 1900849, 1,
                          10332460, 4, 10284580, 1187, 13, 1, 1046864, 10279547, 16, 12705, 16735])
        self.assertEqual(self.by_quest[69598]["cfc"], 777)

    def test_limits_and_no_automatic_grants(self):
        report = pairs.describe(self.rows, self.data)
        self.assertEqual(report["held"], [68680])
        self.assertEqual(report["missingFinishPredicate"], [69210, 69973])
        self.assertEqual(report["sharedMenu"], [68856])
        self.assertEqual(report["missingFinalPair"], [67780, 67878, 68680, 68856, 69210, 70430])
        self.assertEqual(report["reportSlots"][70427], 14)
        self.assertEqual(report["objectiveRows"][69598]["texts"], list(range(25100, 25106)))
        self.assertEqual(report["objectiveRows"][70427]["group"], 10)
        self.assertIn(70210, report["nameInferred"])
        for key in ("verifiedAdmissions", "verifiedVictories", "verifiedPayments"):
            self.assertEqual(report[key], 0)
        for q in report["missingFinalPair"]:
            self.assertEqual((self.by_quest[q]["finalName"], self.by_quest[q]["finalBase"]), (0, 0))

    def test_scope_and_duplicate_data(self):
        for q in (67781, 67890, 69314, 69945):
            with self.assertRaises(ValueError):
                pairs.validate(q, self.data[70427])
        with self.assertRaises(ValueError):
            pairs.generate({q: v for q, v in self.data.items() if q != 69973})
        with self.assertRaises(ValueError):
            pairs.distinct_keys([("seq", 1), ("seq", 1)])
        with self.assertRaises(ValueError):
            pairs.match([self.data[70210]["ready"]] * 2, "cfc", 896)
        self.reject(70427, "ready.seq", True)
        self.reject(70427, "ready.cfc", 824.0)
        self.reject(70210, "ready.needsSeqZero", 1)

    def test_batch_is_still_closed_and_never_a_prerequisite(self):
        for path, value in (
                ("batch.clears", [896]), ("batch.steps.3.op", "arrival"),
                ("batch.steps.4.block", "quest-battle"), ("batch.steps.2.block", "instance-entry"),
                ("batch.steps.3.sites", [{"actor": 5010000}]), ("batch.steps.4.seq", 3),
                ("batch.steps.2.sites.0.territory", 1097), ("batch.previous", [70208])):
            self.reject(70210, path, value)

    def test_native_result_order_and_distinct_markers(self):
        for path, value in (
                ("story.content.instanceContent.0.cfcId", 777),
                ("story.objectives.todos.0.targets.0.id", 5020000),
                ("story.objectives.todos.1.targets.0.id", 5010000),
                ("story.objectives.todos.1.levelDetails.0.levelType", 40),
                ("story.objectives.todos.1.levelDetails.0.territoryId", 1193),
                ("story.objectives.sequences.1.listeners.0.uint8A", 15),
                ("story.objectives.todos.0.qty", 2),
                ("ready.clearSlot", 13), ("ready.returnSlot", 4)):
            self.reject(70427, path, value)

    def test_xdef_only_allows_unresolved_pair(self):
        for path, value in (
                ("xdef.steps.1.type", "quest-battle"), ("xdef.steps.1.dutyClearCfcId", 824),
                ("xdef.steps.2.dutyClearCfcId", 824), ("xdef.steps.2.questBattleId", 123),
                ("xdef.steps.1.areaRows.0.levelRow", 10148599),
                ("xdef.steps.1.interactions.0.completesStep", True),
                ("xdef.instances.instanceContent.0.instanceContentId", 89),
                ("xdef.sceneDispatch.noScene", []), ("xdef.e28.registered", True)):
            self.reject(70427, path, value)
        self.reject(70210, "xdef.steps.4.targetEnpc.0.enpcBaseId", 1044270)
        self.reject(69305, "xdef.steps.3.targetEobj.0.eobjId", 2010952)

    def test_entrance_menu_and_layout(self):
        for path, value in (
                ("entry.guideOptions.0.content", 20063), ("entry.guideOptions.1.content", 20062),
                ("entry.arraySlot", 1), ("entry.located", False), ("entry.handler", 854744),
                ("layout.instanceId", 7935427), ("layout.eobjBaseId", 2000182),
                ("ready.routes.0.source", "level"), ("ready.routes.0.guideCount", 1)):
            self.reject(68856, path, value)

    def test_catalog_registration_and_result_schemas(self):
        for path, value in (
                ("catalog.members.totalPlayers", 8), ("catalog.territoryType", 1097),
                ("catalog.instanceContent.roundTripToCfc", False), ("register.enabled", True),
                ("candidate.registration.registered", True), ("candidate.cfc", 896),
                ("candidate.completion.enabled", True), ("candidate.completion.finalDeathBinding", {}),
                ("candidate.completion.requires.0.status", "complete"),
                ("candidate.entry.msqQuests.0.previousQuests.0.id", 70425),
                ("candidate.completion.clearSequence.0.advancesToSeq", 255),
                ("candidate.completion.postResult.0.listener", 5010000),
                ("candidate.completion.postResult.0.completesSeq", 1),
                ("candidate.boss.finalBody.bnpcBase", 9020)):
            self.reject(70427, path, value)
        self.reject(70210, "candidate.completion.clearSequence.0.atSeq", 4)
        self.reject(70210, "candidate.completion.postResult.0.atSeq", 3)
        self.reject(67780, "candidate.completion.clearSequence.0.completesSeq", 6)
        self.reject(68680, "candidate", {})
        self.reject(68680, "ready.e27DeathFilter", [7672, 9265])

    def test_objective_is_only_a_filter(self):
        for path, value in (
                ("ready.arrivalConfirmed", True), ("ready.victoryBound", True),
                ("ready.encounterGroups", 1), ("objective.group", 10),
                ("candidate.objectiveText.rows.0.id", 25105),
                ("objective.objectives.0.text", 25105), ("objective.objectives.1.sub", 0),
                ("objective.objectives.-1.pairs", [[10077, 9020]]),
                ("objective.candidate", [10077, 9020]), ("objective.binding.1", 4)):
            self.reject(69598, path, value)
        self.reject(68836, "objective.objectives.-1.nameId", 9999)
        self.reject(67780, "objective.candidate", [4954, 15639])

    def test_return_and_report_need_their_own_evidence(self):
        for path, value in (
                ("callback.area.territory", 958), ("callback.area.stage", 3),
                ("callback.area.needsSeqZero", False), ("callback.area.listener.slot", 15),
                ("callback.listener.accept", True), ("receiver.slot", 23),
                ("receiver.scene", 26), ("receiver.npc", 1044263), ("receiver.sourceSeq", 4),
                ("batch.steps.-1.sites.0.instance", 9564110), ("batch.rewards.gil", 0),
                ("xdef.receiver.territoryId", 958)):
            self.reject(70210, path, value)
        self.reject(69973, "receiver.reason", None)

    def test_cli_has_no_partial_output(self):
        def run(data, argv):
            out, err = io.StringIO(), io.StringIO()
            with patch.object(pairs, "load", return_value=data), contextlib.redirect_stdout(out), \
                    contextlib.redirect_stderr(err):
                rc = pairs.main(argv)
            return rc, out.getvalue(), err.getvalue()

        rc, text, err = run(self.data, ["--rows"])
        self.assertEqual((rc, err, json.loads(text)), (0, "", self.rows))
        rc, text, err = run(self.data, ["--cs"])
        self.assertEqual((rc, err), (0, ""))
        self.assertEqual(text.splitlines(), ["new(" + ", ".join(map(str, r.values())) + ")," for r in self.rows])
        bad = copy.deepcopy(self.data[70430])
        del bad["ready"]["returnLevel"]
        for args in ([], ["--rows"], ["--cs"]):
            rc, text, err = run({**self.data, 70430: bad}, args)
            self.assertEqual((rc, text), (1, ""))
            self.assertIn("70430", err)


if __name__ == "__main__":
    unittest.main()
