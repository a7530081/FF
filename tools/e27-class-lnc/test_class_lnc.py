"""Tests for class_lnc.py. Offline: synthetic repo tree, no TC sheets, no network, nothing outside a temp dir is written.

Run: python -I -B -X utf8 tools/e27-class-lnc/test_class_lnc.py
A final test runs the checker against the real committed definition files (snapshot-only, --no-sheets) when run inside the repo.
"""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import class_lnc as C  # noqa: E402


def w(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False), "utf-8")


def quest(qid, level=5, caps=(), gates=(), kills=(), events=(), eobjs=()):
    ev = [{"levelRow": r, "bnpcBaseId": b, "bnpcNameId": n, "name": nm, "levelSheet": {"levelRow": r, "type": 9, "object": b, "territoryId": 148,
           "position": [0, 0, 0], "radius": 6.0, "label": "x"}} for r, b, n, nm in events]
    return {"schema": "e27-class-lnc-definition/1", "enabled": False, "registered": False, "live": False, "questId": qid, "name": "Q%d" % qid,
            "level": level, "requirements": {"previous": [1], "previousJoin": "all"},
            "issuer": {"name": "I"}, "receiver": {"name": "I"},
            "steps": [{"seq": 1, "type": "kill", "journalText": "t", "enpc": [], "scenes": [], "eventEnemies": ev,
                       "eobjs": [{"eobjId": e, "levelRows": [{"levelRow": 5, "type": 45, "object": e, "territoryId": 148}]} for e in eobjs],
                       "kills": [{"bnpcNameId": n, "name": nm, "qty": 3, "ambientSpawns": [{"territoryId": 148}]} for n, nm in kills]}],
            "capabilitiesNeeded": sorted(caps), "missingCapabilities": sorted(c for c in caps if c not in ("hand-over",)),
            "gates": list(gates), "blockers": [{"id": "x"}] if caps or gates else [],
            "eligible": not [c for c in caps if c not in ("hand-over",)] and not gates}


def make_repo(root, defs_for):
    q = root / C.Q
    p = root / "work/original-client-run/event_flow.py"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("X = 1\nSUPPORTED_CAPABILITIES = {'hand-over', 'cutscene'}   # c\n", "utf-8")
    cl = []
    for qid in C.CLASS_ID_ORDER:
        cl.append({"questId": qid, "name": "Q%d" % qid, "level": 5 if qid == C.CLASS_ID_ORDER[0] else 10,
                   "requirements": {"previousQuests": [{"id": 1}]}, "issuer": {"name": "I"}, "receiver": {"name": "I"}})
    w(q / "class-LNC-DRG.json", {"quests": cl})
    w(q / "spawn-groups-e25d.json", {"groups": [{"questId": C.CLASS_ID_ORDER[0], "placements": [{"levelRow": 7}]}]})
    out = root / "defs"
    reg = {"servedCapabilities": ["cutscene", "hand-over"], "registered": [], "blocked": []}
    for qid in C.CLASS_ID_ORDER:
        d = defs_for(qid)
        d["level"] = cl[C.CLASS_ID_ORDER.index(qid)]["level"]
        w(out / ("%d.json" % qid), d)
        (reg["registered"] if d["eligible"] else reg["blocked"]).append({"questId": qid})
    w(out / "register.json", reg)
    return out


class CheckerTests(unittest.TestCase):
    def run_check(self, mutate=None, defs_for=None):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            out = make_repo(root, defs_for or (lambda qid: quest(qid, caps=("event-enemies",), kills=((603, "N"),), events=((7, 42, 603, "N"),))))
            if mutate:
                mutate(out)
            return C.check(root, out, use_sheets=False)

    def test_clean_blocked_set_passes(self):
        errs, info = self.run_check()
        self.assertEqual(errs, [])
        self.assertTrue(any("SKIPPED sheet" in i for i in info))

    def test_served_literal_parsed(self):
        with tempfile.TemporaryDirectory() as t:
            make_repo(Path(t), lambda qid: quest(qid))
            self.assertEqual(C.served_capabilities(t), ["cutscene", "hand-over"])

    def test_enabled_definition_fails(self):
        def m(out):
            p = out / ("%d.json" % C.CLASS_ID_ORDER[0])
            d = json.loads(p.read_text("utf-8"))
            d["enabled"] = True
            w(p, d)
        errs, _ = self.run_check(m)
        self.assertTrue(any("enabled/registered/live" in e for e in errs))

    def test_wrong_name_and_level_fail(self):
        def m(out):
            p = out / ("%d.json" % C.CLASS_ID_ORDER[1])
            d = json.loads(p.read_text("utf-8"))
            d["name"] = "wrong"
            d["level"] = 99
            w(p, d)
        errs, _ = self.run_check(m)
        self.assertTrue(any("name/level differ" in e for e in errs))
        self.assertTrue(any("outside 5-30" in e for e in errs))

    def test_capability_flag_inconsistent_fails(self):
        def m(out):
            p = out / ("%d.json" % C.CLASS_ID_ORDER[2])
            d = json.loads(p.read_text("utf-8"))
            d["missingCapabilities"] = []
            w(p, d)
        errs, _ = self.run_check(m)
        self.assertTrue(any("missingCapabilities" in e for e in errs))

    def test_eligible_quest_must_be_registered(self):
        def m(out):
            reg = json.loads((out / "register.json").read_text("utf-8"))
            reg["blocked"].append(reg["registered"].pop()) if reg["registered"] else None
            w(out / "register.json", reg)
        errs, _ = self.run_check(m, defs_for=lambda qid: quest(qid))   # all eligible: all in registered; move one to blocked
        self.assertTrue(any("register placement" in e for e in errs))

    def test_blocked_without_blocker_fails(self):
        def f(qid):
            d = quest(qid, caps=("event-enemies",))
            d["blockers"] = []
            return d
        errs, _ = self.run_check(defs_for=f)
        self.assertTrue(any("without a listed blocker" in e for e in errs))

    def test_snapshot_missing_for_event_enemy_fails(self):
        def m(out):
            p = out / ("%d.json" % C.CLASS_ID_ORDER[0])
            d = json.loads(p.read_text("utf-8"))
            d["steps"][0]["eventEnemies"][0]["levelSheet"] = None
            w(p, d)
        errs, _ = self.run_check(m)
        self.assertTrue(any("no snapshot" in e for e in errs))

    def test_eobj_snapshot_wrong_type_fails(self):
        def m(out):
            p = out / ("%d.json" % C.CLASS_ID_ORDER[0])
            d = json.loads(p.read_text("utf-8"))
            d["steps"][0]["eobjs"] = [{"eobjId": 9, "levelRows": [{"levelRow": 5, "type": 9, "object": 9, "territoryId": 148}]}]
            w(p, d)
        errs, _ = self.run_check(m)
        self.assertTrue(any("not Type 45" in e for e in errs))

    def test_missing_file_and_register_mismatch(self):
        def m(out):
            (out / ("%d.json" % C.CLASS_ID_ORDER[3])).unlink()
        errs, _ = self.run_check(m)
        self.assertTrue(any("missing definition file" in e for e in errs))

    def test_served_set_drift_detected(self):
        def m(out):
            reg = json.loads((out / "register.json").read_text("utf-8"))
            reg["servedCapabilities"] = ["cutscene"]
            w(out / "register.json", reg)
        errs, _ = self.run_check(m)
        self.assertTrue(any("SUPPORTED_CAPABILITIES" in e for e in errs))

    def test_dataset_gap_is_info_not_failure(self):
        errs, info = self.run_check(defs_for=lambda qid: quest(qid, caps=("event-enemies",), events=((8, 42, 603, "N"),)))
        self.assertEqual(errs, [])
        self.assertTrue(any("dataset gap" in i for i in info))


class RealFilesTest(unittest.TestCase):
    def test_committed_definitions_snapshot_checks(self):
        root = HERE.parents[1]
        defs = root / C.OUT
        if not (defs / "register.json").exists() or not (root / C.Q / "class-LNC-DRG.json").exists():
            self.skipTest("not inside the repo")
        errs, _ = C.check(root, defs, use_sheets=False)
        self.assertEqual(errs, [])
        reg = json.loads((defs / "register.json").read_text("utf-8"))
        self.assertEqual(reg["registered"], [])
        self.assertEqual(len(reg["blocked"]), 7)


if __name__ == "__main__":
    unittest.main(verbosity=1)
