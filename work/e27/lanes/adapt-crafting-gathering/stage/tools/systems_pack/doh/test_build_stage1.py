"""Offline tests of stage1.json (venv python -I -B -X utf8 -m unittest discover -s tools/systems_pack/doh -p test_build_stage1.py).
E27_REPO = repo root (default: three folders up); E27_TC = TC install root (only for the rebuild test, skipped without it);
E27_SRC = repo whose data/story etc. feed the rebuild (default E27_REPO)."""
import json, os, subprocess, sys, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get('E27_REPO') or HERE.parents[2])
DATA = REPO / 'data/original-client/systems/doh-stage1/stage1.json'


def load():
    return json.loads(DATA.read_text('utf-8'))


def sources(d):
    """Per stage-1 hand-over quest: every item in its craft tree with how it can be obtained (recipe class, gather type, gil shop)."""
    names = d['itemNames']
    by_result = {}
    for r in d['recipes']:
        by_result.setdefault(r['result'], []).append(r)
    gather = {g['item']: g['rows'] for g in d['gather']}
    craft_of = {c['craftType']: c['abbr'] for c in d['classes'] if c['craftType'] is not None}
    out = {}
    for q in d['quests']:
        if q['kind'] != 'item-hand-over':
            continue
        seen, todo, rows = set(), [r['item'] for r in q['requirements']], []
        while todo:
            it = todo.pop()
            if it in seen:
                continue
            seen.add(it)
            recs = by_result.get(it, [])
            rows.append({'item': it, 'name': names.get(str(it)),
                         'craft': sorted({(craft_of[r['craftType']], r['level']['classJobLevel']) for r in recs}),
                         'gather': sorted({(x['gatheringTypeName'], x['baseLevel']) for x in gather.get(it, []) if x['placedPoints']}),
                         'shop': bool(d['gilShops'].get(str(it)))})
            for r in recs:
                todo += [g['item'] for g in r['ingredients']]
        out[q['quest']] = rows
    return out


class Stage1Data(unittest.TestCase):
    def setUp(self):
        self.d = load()

    def test_shape(self):
        d = self.d
        self.assertEqual(d['schema'], 'e27-doh-stage1/1')
        self.assertEqual([c['abbr'] for c in d['classes']], ['CRP', 'BSM', 'ARM', 'GSM', 'LTW', 'WVR', 'ALC', 'CUL', 'MIN', 'BTN', 'FSH'])
        self.assertTrue(all(h['matchesSchemaHeader'] for h in d['sheetHeaders'].values()))
        kinds = {}
        for q in d['quests']:
            kinds.setdefault(q['class'], []).append(q['kind'])
        self.assertTrue(all(v == ['guild-join', 'talk', 'item-hand-over', 'item-hand-over', 'item-hand-over'] for v in kinds.values()), kinds)

    def test_six_wave2_quests_need_no_item_or_craft(self):
        q = {x['quest']: x for x in self.d['quests']}
        for qid in (65725, 66070, 65728, 66133, 66670, 66643):
            self.assertIn(q[qid]['kind'], ('guild-join', 'talk'))
            self.assertEqual(q[qid]['requirements'], [])
            self.assertEqual(q[qid]['classJobCategory']['name'], '所有職業')

    def test_item_quests_are_class_gated(self):
        cls = {c['abbr']: c for c in self.d['classes']}
        for q in self.d['quests']:
            if q['kind'] == 'item-hand-over':
                self.assertIn(q['classJobCategory']['name'], [x['name'] for x in cls[q['class']]['ownCategories']])

    def test_every_tree_item_has_a_source_except_fish(self):
        fish_only = {4874}   # 海港鯡: FishingSpot only (c5-sys-fishing), no recipe, gather point or gil shop row
        for qid, rows in sources(self.d).items():
            for r in rows:
                if r['item'] in fish_only:
                    continue
                self.assertTrue(r['craft'] or r['gather'] or r['shop'], (qid, r))

    def test_level_gaps_recorded(self):
        # recipe level above the quest level (cannot be crafted at accept level under IC-DOH-LEVEL-1)
        q = {x['quest']: x for x in self.d['quests']}
        gaps = []
        for qid, rows in sources(self.d).items():
            cls = q[qid]['class']
            for r in rows:
                own = [lv for c, lv in r['craft'] if c == cls]
                if own and min(own) > q[qid]['level'] and r['item'] in [x['item'] for x in q[qid]['requirements']]:
                    gaps.append((qid, r['item']))
        self.assertEqual(gaps, [(65793, 4640)])   # 渡渡鳥烤肉 recipe 926 Lv11 for the Lv10 quest 65793

    @unittest.skipUnless(os.environ.get('E27_TC'), 'E27_TC not set')
    def test_rebuild_matches(self):
        r = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(HERE / 'build_stage1.py'), 'check', '--repo', os.environ.get('E27_SRC') or str(REPO),
                            '--tc', os.environ['E27_TC'], '--out', str(DATA)], capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'report':
        for qid, rows in sources(load()).items():
            print(qid, rows)
    else:
        unittest.main()
