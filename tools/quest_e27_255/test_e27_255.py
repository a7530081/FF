"""E27 lane msq2x-255 tests (engineering checks only; nothing here is client behaviour).

Run: python -I -B -X utf8 tools/quest_e27_255/test_e27_255.py
Env (optional): E27_255_REPO_ROOT (default: two levels above this file), E27_255_DEFS (default: <repo>/data/original-client/quests/e27-msq2x-255),
E27_255_MERGED=1 after the merge into playable.json (skips the "not yet listed" assertions only).
Reads the TC sheets read-only through tools/story/_msq_schema.py; writes only to a temporary directory.
"""
import copy
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get('E27_255_REPO_ROOT') or HERE.parents[1])
DEFS = Path(os.environ.get('E27_255_DEFS') or REPO / 'data' / 'original-client' / 'quests' / 'e27-msq2x-255')
MERGED = os.environ.get('E27_255_MERGED') == '1'
sys.path.insert(0, str(HERE))
import check_e27_255 as C   # noqa: E402
import build_e27_255 as B   # noqa: E402

QID = 65963
SHEETS = C.Sheets(REPO)


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def jsave(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
        f.write('\n')


class Tmp(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='e27-255-'))
        self.defs = self.tmp / 'e27-msq2x-255'
        shutil.copytree(DEFS, self.defs)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def errors(self):
        return C.check(self.defs, REPO, SHEETS, merged=MERGED)[0]

    def edit(self, fn):
        q = jload(self.defs / ('%d.json' % QID))
        fn(q)
        jsave(self.defs / ('%d.json' % QID), q)


class CheckerTests(Tmp):
    def test_delivered_definitions_pass(self):
        errors, notes = C.check(DEFS, REPO, SHEETS, merged=MERGED)
        self.assertEqual(errors, [])
        self.assertEqual(len(notes), 1)

    def test_pippin_bartholomew_swap_is_rejected(self):
        # 巴薩羅繆 -> 7, 8 and 皮平 -> 6: keys without a data join (BARTHOLOMEW, PIPPIN) pass the speaker rule; the event order must catch it
        sm = jload(self.defs / 'scenes' / ('%d.json' % QID))
        a = next(m for m in sm['interactions'] if m['sequence'] == 1 and m['actor']['id'] == 1001821)
        b = next(m for m in sm['interactions'] if m['sequence'] == 2 and m['actor']['id'] == 1010998)
        for k in ('scenes', 'playPlan', 'headScene'):
            a[k], b[k] = b[k], a[k]
        jsave(self.defs / 'scenes' / ('%d.json' % QID), sm)
        e = self.errors()
        self.assertTrue(any('event order' in x for x in e), e)

    @unittest.skipIf(MERGED, 'after the merge scenes/65963.json is the lane map, not the generator output')
    def test_generated_mapping_is_rejected(self):
        # the generator's own record and scene map (order-dp 4/7/8; scenes 2, 3, 6 unused): why the quest was not installed
        gen = {q['questId']: q for q in jload(REPO / 'data/original-client/quests/definitions-e25d.json')['quests']}[QID]
        jsave(self.defs / ('%d.json' % QID), dict(gen, needsTestGrant=[65962], prerequisitesInList=False))
        shutil.copy(REPO / 'data/original-client/quests/scenes' / ('%d.json' % QID), self.defs / 'scenes' / ('%d.json' % QID))
        e = self.errors()
        self.assertTrue(any('order-dp' in x for x in e), e)
        self.assertTrue(any('gates remain' in x for x in e), e)
        self.assertTrue(any('scene 3 is used by no interaction' in x for x in e), e)
        self.assertTrue(any('seq 1 actor 1010997: no talk scene' in x for x in e), e)   # 娜娜莫的侍女 -> cutscene 4 only
        self.assertTrue(any('seq 2 actor 1010998: no talk scene' in x for x in e), e)   # 皮平 -> cutscene 8 only

    def test_bartholomew_on_pippin_scene_is_rejected(self):
        # swap 巴薩羅繆 (6) and 莫莫蒂 repeat (5): a named key (MOMODI) heading another NPC must fail
        sm = jload(self.defs / 'scenes' / ('%d.json' % QID))
        a = next(m for m in sm['interactions'] if m['sequence'] == 1 and m['actor']['id'] == 1001821)
        b = next(m for m in sm['interactions'] if m['sequence'] == 1 and m['actor']['id'] == 1001353)
        a['scenes'], b['scenes'] = b['scenes'], a['scenes']
        a['playPlan'], b['playPlan'] = b['playPlan'], a['playPlan']
        a['headScene'], b['headScene'] = b['headScene'], a['headScene']
        jsave(self.defs / 'scenes' / ('%d.json' % QID), sm)
        e = self.errors()
        self.assertTrue(any('spoken by MOMODI' in x for x in e), e)

    def test_wrong_npc_name_is_rejected(self):
        self.edit(lambda q: q['steps'][1]['targetEnpc'][0].update(name='侍女'))
        self.assertTrue(any('ENpcResident' in x for x in self.errors()))

    def test_wrong_level_row_is_rejected(self):
        self.edit(lambda q: q['steps'][2]['targetEnpc'][0].update(levelRow=5608520))
        self.assertTrue(any('Level 5608520' in x for x in self.errors()))

    def test_unknown_scene_is_rejected(self):
        self.edit(lambda q: q['steps'][1]['interactions'][0].update(headScene=99))
        e = self.errors()
        self.assertTrue(any('scene 99' in x for x in e), e)
        self.assertTrue(any('disagree' in x for x in e), e)

    def test_chain_without_grant_is_rejected(self):
        self.edit(lambda q: q.update(needsTestGrant=[], prerequisitesInList=True))
        e = self.errors()
        self.assertTrue(any('previous 65962' in x for x in e), e)

    def test_open_quest_with_definition_is_rejected(self):
        jsave(self.defs / '65962.json', {'questId': 65962})
        self.assertTrue(any('OPEN quest 65962 has a definition' in x for x in self.errors()))

    def test_installed_quest_with_definition_is_rejected(self):
        jsave(self.defs / 'scenes' / '65964.json', {'questId': 65964})
        self.assertTrue(any('installed quest 65964 has a definition' in x for x in self.errors()))

    def test_unserved_capability_is_rejected(self):
        self.edit(lambda q: q.update(capabilities=['cutscene', 'eobj-interact']))
        self.assertTrue(any('not served' in x for x in self.errors()))

    def test_wrong_relocation_is_rejected(self):
        self.edit(lambda q: q['e27_255']['relocations'][0].update(territoryId=131))
        self.assertTrue(any('relocation POPRANGE0' in x for x in self.errors()))

    def test_block_partition_is_checked(self):
        reg = jload(self.defs / 'register.json')
        reg['open'] = [o for o in reg['open'] if o['questId'] != 65959]
        jsave(self.defs / 'register.json', reg)
        self.assertTrue(any('block partition' in x for x in self.errors()))

    def test_wrong_open_name_is_rejected(self):
        reg = jload(self.defs / 'register.json')
        reg['open'][0]['name'] = '交錯的想法'
        jsave(self.defs / 'register.json', reg)
        self.assertTrue(any('65954: name' in x for x in self.errors()))

    def test_proposal_must_cover_staff_roll(self):
        p = jload(self.defs / 'proposals' / 'scenes' / '65964.json')
        it = next(m for m in p['interactions'] if m['sequence'] == 255 and m['actor']['id'] == 1007603)
        it['scenes'] = it['scenes'][:1]
        it['playPlan'] = it['playPlan'][:1]
        jsave(self.defs / 'proposals' / 'scenes' / '65964.json', p)
        self.assertTrue(any('proposal 65964: scene 5 is used by no interaction' in x for x in self.errors()))

    @unittest.skipIf(MERGED, 'the optional 65964 proposal may have been applied')
    def test_installed_65964_map_misses_scene_5(self):
        # the reason for the proposal: the shared map, checked by the same coverage rule
        story = jload(REPO / 'data/story/scenes/65964.json')
        cur = jload(REPO / 'data/original-client/quests/scenes/65964.json')
        self.assertIn('scene 5 is used by no interaction', C.coverage(cur, story))

    def test_scene_3_carries_the_yes_no_marker(self):
        sm = jload(self.defs / 'scenes' / ('%d.json' % QID))
        rec = next(s for m in sm['interactions'] for s in m['scenes'] if s['scene'] == 3)
        self.assertTrue(rec.get('yesNo') and rec.get('cancelOnNo'))

    @unittest.skipIf(MERGED, 'after the merge the builder refuses (its generator input was replaced)')
    def test_builder_reproduces_the_delivered_files(self):
        out = self.tmp / 'rebuilt'
        q, smap = B.build(str(REPO), QID)
        jsave(out / ('%d.json' % QID), q)
        jsave(out / 'scenes' / ('%d.json' % QID), smap)
        jsave(out / 'proposals' / 'scenes' / '65964.json', B.build_proposal(str(REPO), 65964))
        norm = lambda b: b.replace(b'\r\n', b'\n')   # noqa: E731  (git apply may write CRLF with core.autocrlf)
        for rel in ('%d.json' % QID, 'scenes/%d.json' % QID, 'proposals/scenes/65964.json'):
            self.assertEqual(norm((out / rel).read_bytes()), norm((DEFS / rel).read_bytes()), rel)


class FrontConsumerTests(unittest.TestCase):
    """The merged quest as the front would load it (QuestPlans with OF_SCENES_NEW semantics, SceneDocs on the lane scene map)."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(REPO / 'work' / 'original-client-run'))
        import event_flow as ef   # noqa: E402
        import scene_flow as sf   # noqa: E402
        cls.ef, cls.sf = ef, sf
        doc = copy.deepcopy(jload(REPO / 'data/original-client/quests/playable.json'))
        doc['quests'] = [q for q in doc['quests'] if q['questId'] != QID] + [jload(DEFS / ('%d.json' % QID))]
        cls.plans = ef.QuestPlans(doc, scenes_new=True, legacy=None)
        cls.docs = sf.SceneDocs(str(DEFS / 'scenes'))
        cls.plans.scene_docs = cls.docs

    def it(self, seq, base):
        return self.ef.scene_interaction(self.docs, QID, self.plans.step(QID, seq), base)

    def test_heads_per_actor(self):
        self.assertEqual(self.it(0, 1001353)['headScene'], 0)
        self.assertEqual(self.it(1, 1010997)['headScene'], 3)
        self.assertEqual(self.it(2, 1010998)['headScene'], 7)
        self.assertEqual(self.it(255, 1006384)['headScene'], 10)
        self.assertIsNone(self.it(1, 1001821))      # non-completing talk: not a step interaction

    def test_blocked_steps_have_a_scene_run(self):
        # seq 1 / 2 chains (3 -> 4, 7 -> 8) carry a 'when' gate, so the flat path marks them scenesBlocked; the SceneRun path
        # (OF_SCENES_NEW=1) must still find a completing interaction, as _available requires
        steps = self.plans.get(QID)['steps']
        self.assertEqual([st['seq'] for st in steps if st.get('scenesBlocked')], [1, 2])
        for st in steps:
            if st.get('scenesBlocked'):
                self.assertIsNotNone(self.ef.scene_interaction(self.docs, QID, st))

    def run_plan(self, seq, base, returns):
        it = self.docs.interaction(QID, seq, actor_id=base)
        run = self.sf.SceneRun(QID, it, 0x10000 + QID, 1)
        played, rules = [], []
        st = run.start()
        played += [it['playPlan'][0]['scene']]
        for ret in returns:
            st = run.on_return(run.cur, ret)
            rules += st.rules
            if run.cur is not None:
                played.append(run.cur)
        return played, rules, run.done

    def test_accept_plays_0_1_2(self):
        played, rules, done = self.run_plan(0, 1001353, [[1], [], []])
        self.assertEqual(played, [0, 1, 2])
        self.assertTrue(done)
        self.assertEqual([r['op'] for r in rules], ['accept'])

    def test_lady_plays_3_4_then_advances(self):
        played, rules, done = self.run_plan(1, 1010997, [[], []])
        self.assertEqual(played, [3, 4])
        self.assertTrue(done)
        self.assertEqual([(r['op'], r.get('seq')) for r in rules], [('talk', 1)])

    def test_zero_status_no_on_scene_3_still_plays_4(self):
        # pins today's behaviour (hazard, open item 4): a non-Yes return of scene 3 that reaches the SceneRun (zero status byte)
        # still plays scene 4 and advances; only a non-zero return status (event_flow finishes the session first) stops it
        played, rules, done = self.run_plan(1, 1010997, [[0], []])
        self.assertEqual(played, [3, 4])
        self.assertEqual([(r['op'], r.get('seq')) for r in rules], [('talk', 1)])

    def test_pippin_plays_7_8_then_advances(self):
        played, rules, done = self.run_plan(2, 1010998, [[], []])
        self.assertEqual(played, [7, 8])
        self.assertEqual([(r['op'], r.get('seq')) for r in rules], [('talk', 2)])

    def test_offered_only_after_65962(self):
        m = self.ef.QuestMirror()
        m.level = 50
        self.assertFalse(self.ef._available(self.plans, m, QID))
        m.completed = {65962}
        self.assertTrue(self.ef._available(self.plans, m, QID))


class InertTests(unittest.TestCase):
    def test_nothing_reads_the_folder(self):
        hits = []
        skip = {'game', 'bin', 'obj', '__pycache__', 'logs', 'state'}
        for root in (REPO / 'src', REPO / 'work' / 'original-client-run'):
            for d, dirs, files in os.walk(root):
                dirs[:] = [x for x in dirs if x not in skip and not os.path.islink(os.path.join(d, x))]
                for f in files:
                    p = Path(d) / f
                    if p.suffix in ('.py', '.cs') and 'e27-msq2x-255' in p.read_text(encoding='utf-8', errors='replace'):
                        hits.append(str(p))
        self.assertEqual(hits, [])

    @unittest.skipIf(MERGED, 'E27_255_MERGED=1: the quest is listed by design')
    def test_not_in_playable(self):
        ids = {q['questId'] for q in jload(REPO / 'data/original-client/quests/playable.json')['quests']}
        self.assertNotIn(QID, ids)


if __name__ == '__main__':
    unittest.main(verbosity=2)
