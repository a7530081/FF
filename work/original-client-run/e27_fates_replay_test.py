"""Offline replay/checks for the E27 c5-sys-fates lane. Run from repo root:
  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/original-client-run/e27_fates_replay_test.py
Uses only ObjectSpawn 786 (docs/original-client-event-packets.md:110-129). Sheet cross-check is skipped if the audit export is absent.
"""
import gzip
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e27_fates_wire as w  # noqa: E402
import event_packets as ep  # noqa: E402

SHEET = os.path.join(w.ROOT, 'work/world-evidence-pack/v2/FFXIV_TW_7_3_Official_Client_Audit/client_tables/sheets/fate_tc.jsonl.gz')


class Env:
    def __init__(self, value):
        self.value, self.old = value, None

    def __enter__(self):
        self.old = os.environ.pop(w.SWITCH, None)
        if self.value is not None:
            os.environ[w.SWITCH] = self.value

    def __exit__(self, *a):
        os.environ.pop(w.SWITCH, None)
        if self.old is not None:
            os.environ[w.SWITCH] = self.old


class FateLane(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cat = w.load_catalog()
        with open(w.REGISTER, encoding='utf-8') as f:
            cls.reg = json.load(f)

    def test_register_default_off(self):
        self.assertFalse(self.reg['enabled'])
        self.assertEqual(self.reg['openFates'], [])
        self.assertEqual(w.open_fates(), set())
        self.assertTrue(all(not e['open'] for e in self.cat.values()))

    def test_no_steps_off_or_closed(self):
        some = sorted(self.cat)[:5]
        for value in (None, '0', '1'):
            with Env(value):
                for fid in some:
                    self.assertEqual(w.steps_for(fid, self.cat, w.open_fates()), [])
                    self.assertEqual(w.steps_for(fid, self.cat, {fid}), [])   # even if registered, catalogue row is closed

    def test_object_spawn_fate_field_replay(self):
        fid = sorted(self.cat)[0]
        op, payload = ep.object_spawn(1, 7, 2000000, 0x40000001, (1.0, 2.0, 3.0), fate=fid, event_state=4)
        self.assertIn(op, w.DOCUMENTED_OPCODES)
        self.assertEqual(len(payload), 64)
        self.assertEqual(w.fate_field_of_object_spawn(payload), fid)
        self.assertEqual(payload[0x26], 4)   # neighbour field untouched

    def test_catalog_names_match_sheet(self):
        if not os.path.exists(SHEET):
            self.skipTest('audit sheet export absent')
        rows = {}
        with gzip.open(SHEET, 'rt', encoding='utf-8') as f:
            for line in f:
                r = json.loads(line)
                rows[r['row_id']] = r['values']
        for fid, e in self.cat.items():
            v = rows[fid]
            self.assertEqual(e['name'], v[0], fid)
            self.assertTrue(e['name'], fid)
            c = e['columns']
            self.assertEqual((c['rule'], c['classJobLevel'], c['classJobLevelMax'], c['locationInstance']), (v[7], v[10], v[11], v[9]), fid)
            for m in e['observedMonsters']:
                self.assertTrue(m['tcName'] or m.get('excluded'), (fid, m))


if __name__ == '__main__':
    unittest.main(verbosity=2)
