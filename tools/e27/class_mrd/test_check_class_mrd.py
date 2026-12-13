"""Tests for the E27 class-MRD lane. Run: python -I -B -X utf8 -m unittest (from this folder) or run this file directly.
Reads repo data and the TC sheets (read-only); the mutation tests write only into a temporary directory.
Env: E27_MRD_ROOT (repo root, default = this repo), E27_MRD_DEFS (definition folder, default = data/original-client/quests/e27-class-MRD).
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mrd_common as C            # noqa: E402
import check_class_mrd as K       # noqa: E402
import build_class_mrd as B       # noqa: E402

ROOT = Path(os.environ.get('E27_MRD_ROOT', C.DEFAULT_ROOT))
DEFS = Path(os.environ.get('E27_MRD_DEFS', C.DEFAULT_DEFS))
SHEET = C.SHEET_ROOT.exists()


class Lane(unittest.TestCase):
    def test_served_capabilities_literal(self):
        self.assertEqual(C.served_capabilities(ROOT), ['cutscene', 'event-abort-cleanup', 'guild-join', 'hand-over', 'quest-battle', 'quest-var-sync', 'scene-zone-move'])

    def test_checker_passes_on_shipped_files(self):
        r = K.run(ROOT, DEFS, SHEET)
        self.assertEqual(r.errors, [])
        self.assertGreater(r.ok, 300)

    def test_no_quest_is_served_only_and_register_is_empty(self):
        reg = C.jload(DEFS / 'register.json')
        self.assertEqual(reg['register'], [])
        self.assertFalse(reg['enabled'])
        self.assertEqual([b['questId'] for b in reg['blocked']], list(C.QUESTS))
        for b in reg['blocked']:
            self.assertFalse(b['servedOnly'], b)
            self.assertTrue(b['closedCapabilities'] or 'scene order' in b['blockerKinds'], b)
        d = {b['questId']: b['closedCapabilities'] for b in reg['blocked']}
        self.assertEqual(d[65854], [])
        blockers = C.jload(DEFS / '65854.json')['e27']['blockers']
        self.assertEqual([b['questBattleId'] for b in blockers if b['kind'] == 'quest battle'], [27])
        self.assertEqual([b['stepsWithoutMapping'] for b in blockers if b['kind'] == 'scene order'], [[2]])
        self.assertEqual(d[65850], ['event-enemies'])

    def test_files_are_inert(self):
        for q in C.QUESTS:
            e = C.jload(DEFS / f'{q}.json')['e27']
            self.assertEqual((e['enabled'], e['registered'], e['live']), (False, False, False))

    @unittest.skipUnless(SHEET, 'TC sheets not available')
    def test_builder_reproduces_shipped_files(self):
        with tempfile.TemporaryDirectory() as t:
            B.build(ROOT, t)
            for f in [f'{q}.json' for q in C.QUESTS] + ['register.json']:
                self.assertEqual((Path(t) / f).read_text('utf-8'), (DEFS / f).read_text('utf-8'), f)

    def test_codex_corrections_still_hold(self):
        res = K.audit_codex(C.Data(ROOT), ROOT)
        self.assertEqual(sorted(res), sorted(c['id'] for v in B.CORRECTIONS.values() for c in v))
        for k, (ok, why) in res.items():
            self.assertTrue(ok, (k, why))

    @unittest.skipUnless(SHEET, 'TC sheets not available')
    def test_event_enemy_rows_and_names(self):
        sh = K.Sheets(ROOT)
        lv = sh.level([3633023, 4087070, 4087071, 4087072, 3633691])
        for r in (3633023, 4087070, 4087071, 4087072):
            self.assertEqual((lv[r]['terr'], lv[r]['type'], lv[r]['object']), (134, 9, 2))
        self.assertEqual((lv[3633691]['terr'], lv[3633691]['object']), (138, 28))
        self.assertEqual(sh.bnpcname([965, 966, 408, 13]), {965: '平原闊步龍', 966: '帕崔帕坦豹', 408: '嬰猴', 13: '禿鷲'})

    def test_ambient_kill_target_has_spawns_in_area(self):
        data = C.Data(ROOT)
        g = [a for a in data.spawns(135)['ambient'] if a['bnpcName']['id']['value'] == 408]
        self.assertEqual(len(g), 1)
        self.assertEqual(g[0]['bnpcBase']['value'], 5)
        self.assertEqual(len(g[0]['points']), 13)

    def test_eobj_placements_for_rocks_and_whistle(self):
        data = C.Data(ROOT)
        for i in (2001480, 2001481, 2001482, 2001483, 2001484, 2001485, 2001486, 2000288, 2000286, 2000287):
            self.assertTrue(C.eobj_placements(data, i), i)
        self.assertEqual(len(C.eobj_placements(data, 2001493)), 3)   # same positions as 2001483-85

    # ---- negative tests: the checker must notice damage
    def _mutated(self, fn):
        t = tempfile.mkdtemp()
        try:
            for f in DEFS.iterdir():
                shutil.copy(f, t)
            fn(Path(t))
            return K.run(ROOT, t, False)
        finally:
            shutil.rmtree(t, ignore_errors=True)

    def _edit(self, name, mut):
        def go(d):
            p = d / name
            j = json.loads(p.read_text('utf-8'))
            mut(j)
            p.write_text(json.dumps(j, ensure_ascii=False, indent=1) + '\n', 'utf-8')
        return go

    def test_wrong_quest_name_is_an_error(self):
        r = self._mutated(self._edit('65852.json', lambda j: j.update(name='斧刃之聲X')))
        self.assertTrue(any('name' in e for e in r.errors), r.errors)

    def test_misplaced_npc_is_an_error(self):
        def m(j):
            j['issuer']['position'] = [0.0, 0.0, 0.0]
        r = self._mutated(self._edit('65850.json', m))
        self.assertTrue(any('not placed' in e for e in r.errors), r.errors)

    def test_wrong_kill_name_is_an_error(self):
        def m(j):
            j['steps'][1]['kills'][0]['name'] = '嬰猴X'
        r = self._mutated(self._edit('65850.json', m))
        self.assertTrue(r.errors)

    def test_enabling_or_registering_is_an_error(self):
        r = self._mutated(self._edit('65854.json', lambda j: j['e27'].update(enabled=True)))
        self.assertTrue(any('switches' in e for e in r.errors), r.errors)
        r = self._mutated(self._edit('register.json', lambda j: j.update(register=[65854])))
        self.assertTrue(any('register' in e for e in r.errors), r.errors)

    def test_dropped_blocker_is_an_error(self):
        r = self._mutated(self._edit('65854.json', lambda j: j['e27'].update(closedCapabilities=[], servedOnly=True)))
        self.assertTrue(r.errors)


if __name__ == '__main__':
    unittest.main(verbosity=1)
