"""E27 lane msq2x-24-25 tests (unittest, read-only on the repo; temporary copies only). Engineering checks, never client behaviour.

Env: E27M2425_REPO_ROOT (default: three levels up), E27M2425_DEFS (default <repo>/data/original-client/quests/e27-msq2x-24-25),
E27M2425_MERGED=1 after the integrator merged the quests (skips the pre-merge-only assertions).
Run: python -I -B -X utf8 test_msq2x_24_25.py
"""
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_msq2x_24_25 as C   # noqa: E402

REPO = Path(os.environ.get('E27M2425_REPO_ROOT') or HERE.parents[1])
DEFS = Path(os.environ.get('E27M2425_DEFS') or REPO / 'data' / 'original-client' / 'quests' / 'e27-msq2x-24-25')
MERGED = os.environ.get('E27M2425_MERGED') == '1'
SHEETS = C.Sheets(REPO)


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def jdump(o, p):
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='e27m2425-'))
        self.d = self.tmp / 'defs'
        shutil.copytree(DEFS, self.d)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_check(self):
        errs, _ = C.check(self.d, REPO, sheets=SHEETS, merged=MERGED)
        return errs

    def mutate(self, name, fn):
        p = self.d / name
        o = jload(p)
        fn(o)
        jdump(o, p)

    def assertFails(self, needle):
        errs = self.run_check()
        self.assertTrue(any(needle in e for e in errs), 'expected %r in %r' % (needle, errs))


def step(q, seq):
    return next(s for s in q['steps'] if s['seq'] == seq)


def inter(q, seq, actor):
    return next(i for i in step(q, seq)['interactions'] if i['actorId'] == actor)


class Positive(Base):
    def test_clean(self):
        self.assertEqual(self.run_check(), [])

    def test_counts(self):
        reg = jload(self.d / 'register.json')
        self.assertEqual([q['questId'] for q in reg['quests']], [65588])
        self.assertEqual(len(reg['inventory']), 42)
        self.assertEqual(reg['range']['stations'], [180, 221])
        self.assertEqual(len(reg['open']) + len(reg['installed']) + len(reg['quests']) + len(reg['supersededBy']), 42)

    def test_65963_owned_by_msq2x_255(self):
        reg = jload(self.d / 'register.json')
        self.assertNotIn(65963, [o['questId'] for o in reg['open']])
        self.assertEqual([(s['questId'], s['lane']) for s in reg['supersededBy']], [(65963, 'msq2x-255')])

    def test_event_order_65588(self):
        eo = C.event_order(jload(REPO / 'data/story/scenes/65588.json'), {0: [0, 1]})
        self.assertTrue(eo['exact'])
        self.assertEqual(eo['map'][(2, 1009959)], 6)
        self.assertEqual(eo['map'][(1, 1010078)], 2)
        self.assertEqual(eo['map'][(255, 1008700)], 9)

    def test_open_scene_dispatch_not_exact(self):
        for qid in (65614, 65963):
            self.assertFalse(C.event_order(jload(REPO / ('data/story/scenes/%d.json' % qid)), {0: [0, 1]})['exact'], qid)


class Negative(Base):
    def test_quest_name(self):
        self.mutate('65588.json', lambda q: q.__setitem__('name', q['name'] + 'x'))
        self.assertFails('name')

    def test_npc_name(self):
        self.mutate('65588.json', lambda q: step(q, 2)['targetEnpc'][0].__setitem__('name', '伊爾伯'))
        self.assertFails('ENpcResident')

    def test_level_row(self):
        self.mutate('65588.json', lambda q: step(q, 2)['targetEnpc'][0].__setitem__('levelRow', 4725177))
        self.assertFails('Level')

    def test_head_scene_back_to_generator(self):
        def f(q):
            i = inter(q, 2, 1009959)
            i['headScene'] = 8
            i['playPlan'] = [dict(scene=8, playAfter=None, when=None)]
        self.mutate('65588.json', f)
        self.assertFails('event-order scene')

    def test_order_dp(self):
        self.mutate('65588.json', lambda q: inter(q, 2, 1009959).__setitem__('confidence', 'order-dp'))
        self.assertFails('order-dp')

    def test_gate(self):
        self.mutate('65588.json', lambda q: q.__setitem__('gates', ['steps [2] have no scene mapping']))
        self.assertFails('gates remain')

    def test_closed_capability(self):
        self.mutate('65588.json', lambda q: q.__setitem__('capabilities', ['cutscene', 'eobj-interact']))
        self.assertFails('not served')

    def test_missing_completing(self):
        self.mutate('65588.json', lambda q: inter(q, 2, 1009959).__setitem__('completesStep', False))
        self.assertFails('no completing interaction')

    def test_scene_map_disagrees(self):
        self.mutate('scenes/65588.json', lambda m: next(x for x in m['interactions'] if x['sequence'] == 2 and x['actor']['id'] == 1009959).__setitem__('headScene', 7))
        self.assertFails('disagree')

    def test_prefilled_wrong_scene(self):
        self.mutate('65588.json', lambda q: step(q, 2).__setitem__('scenes', [dict(scene=8, offer=False, accepted=False, reward=False, completed=True)]))
        self.assertFails('prefilled')

    def test_previous(self):
        self.mutate('register.json', lambda r: r['quests'][0].__setitem__('previous', [66995]))
        self.assertFails('previous')

    def test_grant(self):
        def f(q):
            q['needsTestGrant'] = []
            q['prerequisitesInList'] = True
        self.mutate('65588.json', f)
        self.assertFails('needsTestGrant')

    def test_unnamed_actor_served(self):
        def f(q):
            step(q, 1)['interactions'].append(dict(actorId=1009960, actorName=None, trigger='talk', headScene=5, confidence='order-exact',
                                                   playPlan=[dict(scene=5, playAfter=None, when=None)], completesStep=False))
        self.mutate('65588.json', f)
        self.assertFails('actor 1009960')

    def test_open_with_definition(self):
        shutil.copy(self.d / '65588.json', self.d / '65614.json')
        self.assertFails('has a definition file')

    def test_open_name(self):
        self.mutate('register.json', lambda r: r['open'][0].__setitem__('name', 'x'))
        self.assertFails('OPEN quest')

    def test_open_kind_capability_false(self):
        self.mutate('register.json', lambda r: next(o for o in r['open'] if o['questId'] == 65614).__setitem__('kind', 'capability'))
        self.assertFails('no closed capability')

    def test_register_65614_fails(self):
        """Registering the scene-dispatch quest with the generator record must fail (order-dp / not exact)."""
        gen = {q['questId']: q for q in jload(REPO / 'data/original-client/quests/definitions-e25d.json')['quests']}[65614]
        q = copy.deepcopy(gen)
        q['needsTestGrant'], q['prerequisitesInList'] = [65613], False
        jdump(q, self.d / 'x65614.json')
        shutil.copy(REPO / 'data/original-client/quests/scenes/65614.json', self.d / 'scenes' / 'x65614.json')
        def f(r):
            r['open'] = [o for o in r['open'] if o['questId'] != 65614]
            r['quests'].append(dict(questId=65614, name=q['name'], definition='x65614.json', sceneMap='scenes/x65614.json',
                                    previous=[65613], needsTestGrant=[65613]))
        self.mutate('register.json', f)
        errs = self.run_check()
        self.assertTrue(any('not an exact count match' in e for e in errs), errs)
        self.assertTrue(any('gates remain' in e for e in errs), errs)


class Superseded(Base):
    def test_superseded_also_open_fails(self):
        def f(r):
            r['open'].append(dict(questId=65963, name='漫長的慶功會', station=220, kind='scene-dispatch', blocker='x'))
        self.mutate('register.json', f)
        self.assertFails('supersededBy and open overlap')

    def test_superseded_name(self):
        self.mutate('register.json', lambda r: r['supersededBy'][0].__setitem__('name', '漫長的慶功'))
        self.assertFails('superseded quest 65963 name')

    def test_superseded_lane_missing(self):
        self.mutate('register.json', lambda r: r['supersededBy'][0].__setitem__('lane', ''))
        self.assertFails('owning lane')

    def test_superseded_dropped_from_inventory_partition(self):
        self.mutate('register.json', lambda r: r.__setitem__('supersededBy', []))
        self.assertFails('inventory != quests + open + installed + supersededBy')


class Builder(Base):
    def test_reproduces(self):
        if MERGED:
            self.skipTest('after the merge the shared scenes/65588.json is the lane map, so the generator input is gone')
        out = self.tmp / 'build'
        r = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(HERE / 'build_msq2x_24_25.py'), '--repo-root', str(REPO), '--out', str(out)],
                           capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(r.returncode, 0, r.stderr)
        for rel in ('65588.json', 'scenes/65588.json', 'register.json'):
            a, b = jload(out / 'e27-msq2x-24-25' / rel), jload(DEFS / rel)
            self.assertEqual(a, b, rel)


class Front(Base):
    def test_front_consumer(self):
        sys.path.insert(0, str(REPO / 'work' / 'original-client-run'))
        import event_flow as ef   # noqa: E402
        import scene_flow as sf   # noqa: E402
        doc = copy.deepcopy(jload(REPO / 'data/original-client/quests/playable.json'))
        doc['quests'] = [q for q in doc['quests'] if q['questId'] != 65588] + [jload(self.d / '65588.json')]
        sc = self.tmp / 'scenes'
        sc.mkdir()
        shutil.copy(self.d / 'scenes' / '65588.json', sc / '65588.json')
        plans = ef.QuestPlans(doc, scenes_new=True)
        plans.scene_docs = sf.SceneDocs(str(sc))
        q = plans.get(65588)
        self.assertEqual(ef.unsupported_capabilities(q), [])
        st2 = plans.step(65588, 2)
        it = ef.scene_interaction(plans.scene_docs, 65588, st2)
        self.assertIsNotNone(it)
        self.assertEqual((it['actor']['id'], it['headScene']), (1009959, 6))
        self.assertEqual([s['scene'] for s in st2['scenes']], [6])
        self.assertFalse(any(s.get('scenesBlocked') for s in q['steps']))
        m = ef.QuestMirror()
        m.level = 50
        self.assertFalse(ef._available(plans, m, 65588))     # 66996 not completed
        m.completed.add(66996)
        self.assertTrue(ef._available(plans, m, 65588))
        m.level = 49
        self.assertFalse(ef._available(plans, m, 65588))


class Inert(unittest.TestCase):
    def test_nothing_reads_the_folder(self):
        hits = []
        for root in ('src', 'work/original-client-run'):
            for p in (REPO / root).rglob('*'):
                if p.suffix in ('.cs', '.py') and p.is_file():
                    try:
                        if 'e27-msq2x-24-25' in p.read_text(encoding='utf-8', errors='ignore'):
                            hits.append(str(p))
                    except OSError:
                        pass
        self.assertEqual(hits, [])


if __name__ == '__main__':
    unittest.main(verbosity=1)
