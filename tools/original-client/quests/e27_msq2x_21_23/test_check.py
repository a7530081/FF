"""Tests for check.py (E27 lane msq2x-21-23). Plain asserts, no pytest.
Run: python -I -B -X utf8 tools/original-client/quests/e27_msq2x_21_23/test_check.py [repo root [lane folder]]
Engineering checks only: nothing here starts the game, a server or a listener."""
import copy
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check  # noqa: E402

ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
FOLDER = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.join(ROOT, 'data', 'original-client', 'quests', check.LANE)
REG = check._load(os.path.join(FOLDER, 'register.json'))
QS = {r['questId']: check._load(os.path.join(FOLDER, r['file'])) for r in REG['quests']}
DEFS = {q['questId']: q for q in check._load(os.path.join(ROOT, 'data', 'original-client', 'quests', 'definitions-e25d.json'))['quests']}
RESULTS = []


def case(fn):
    try:
        fn()
        RESULTS.append((fn.__name__, None))
    except AssertionError as e:
        RESULTS.append((fn.__name__, str(e) or 'assert'))


def run(register=None, quests=None):
    return check.run(ROOT, FOLDER, register=register or REG, quests=quests or QS)


def expect(problems, *needles):
    for n in needles:
        assert any(n in p for p in problems), 'expected %r in %s' % (n, problems)


def as_registered(qid, station, next_qid=None, replace=None):
    """A definitions-e25d quest posing as a registered entry (negative tests)."""
    q = copy.deepcopy(DEFS[qid])
    q.pop('gates', None)
    reg = copy.deepcopy(REG)
    reg['notRegistered'] = [e for e in reg['notRegistered'] if e['questId'] != qid]
    route = check._load(os.path.join(ROOT, 'data', 'original-client', 'quests', 'msq-arr.json'))['routes']['uldah']
    prev = q['requirements']['previous']
    pl = {x['questId'] for x in check._load(os.path.join(ROOT, 'data', 'original-client', 'quests', 'playable.json'))['quests']}
    q['needsTestGrant'] = [p for p in prev if p not in pl]
    q['prerequisitesInList'] = not q['needsTestGrant']
    reg['quests'].append({'questId': qid, 'name': q['name'], 'file': '%d.json' % qid, 'station': station, 'patch': check.patch_of(station),
                          'route': 'uldah', 'previous': prev, 'previousJoin': q['requirements']['previousJoin'],
                          'next': route[route.index(qid) + 1], 'needsTestGrant': q['needsTestGrant'], 'capabilities': q['capabilities'],
                          'sceneMapReplace': replace})
    qs = dict(QS)
    qs[qid] = q
    return reg, qs


@case
def test_lane_folder_is_clean():
    p = run()
    assert p == [], p


@case
def test_counts():
    assert len(REG['quests']) == 2 and len(REG['installed']) == 21 and len(REG['notRegistered']) == 15
    assert sorted(r['questId'] for r in REG['quests']) == [66993, 69415]


@case
def test_66979_emote_and_shifted_map_rejected():
    reg, qs = as_registered(66979, 167)
    expect(run(reg, qs), '66979 seq 255: emote ToDo', '66979 seq 1: 勞班 head scene 3 speaker key SWIFT')


@case
def test_unremapped_66993_rejected():
    q = copy.deepcopy(DEFS[66993])
    q.pop('gates')
    q['needsTestGrant'], q['prerequisitesInList'] = [66992], False
    reg = copy.deepcopy(REG)
    for r in reg['quests']:
        if r['questId'] == 66993:
            r['sceneMapReplace'] = None
    qs = dict(QS)
    qs[66993] = q
    expect(run(reg, qs), '66993 seq 2: 卡爾瓦蘭 head scene 8 speaker key RHOSWEN', 'has no speaker key of its own')


@case
def test_66996_deliver_multi_rejected():
    reg, qs = as_registered(66996, 179)
    expect(run(reg, qs), '66996 seq 2: deliver-item ToDo qty 8')


@case
def test_capability_quest_rejected():
    reg, qs = as_registered(66897, 163)
    expect(run(reg, qs), 'capabilities not served', 'quest battle / instance listed')


@case
def test_name_mutation():
    qs = copy.deepcopy(QS)
    qs[69415]['name'] = '拂曉的使命X'
    expect(run(quests=qs), '69415: definition name')
    reg = copy.deepcopy(REG)
    reg['notRegistered'][0]['name'] += 'X'
    expect(run(register=reg), 'OPEN entry name')


@case
def test_npc_level_row_mutation():
    qs = copy.deepcopy(QS)
    qs[69415]['steps'][2]['targetEnpc'][0]['levelRow'] = 1
    expect(run(quests=qs), 'has no placement with Level row 1')


@case
def test_definition_vs_scene_map():
    qs = copy.deepcopy(QS)
    for st in qs[66993]['steps']:
        for it in st['interactions']:
            if st['seq'] == 2 and it['actorId'] == 1003282:
                it['headScene'], it['playPlan'] = 5, [{'scene': 5, 'playAfter': None, 'when': None}]
    expect(run(quests=qs), '66993 seq 2: scene map disagrees for actor 1003282')


@case
def test_repeat_scene_rule():
    qs = copy.deepcopy(QS)
    for st in qs[66993]['steps']:
        for it in st['interactions']:
            if st['seq'] == 8 and it['actorId'] == 1009136:
                it['repeatScene'] = 30
    expect(run(quests=qs), 'repeat scene 30 is not a later-row scene')


@case
def test_define_order_rule():
    qs = copy.deepcopy(QS)
    reg = copy.deepcopy(REG)
    # swap two seq-8 heads in both the definition and a temporary scene map
    tmp = tempfile.mkdtemp(prefix='e27msq2x-')
    try:
        smap = check._load(os.path.join(FOLDER, 'scenes', '66993.json'))
        swap = {1001679: 31, 1001657: 29}
        for x in smap['interactions']:
            if x['sequence'] == 8 and x['actor']['id'] in swap:
                x['headScene'] = swap[x['actor']['id']]
                x['playPlan'] = [{'scene': x['headScene'], 'playAfter': None, 'when': None}]
        for st in qs[66993]['steps']:
            for it in st['interactions']:
                if st['seq'] == 8 and it['actorId'] in swap:
                    it['headScene'] = swap[it['actorId']]
                    it['playPlan'] = [{'scene': it['headScene'], 'playAfter': None, 'when': None}]
                    it['repeatScene'] = None
        with open(os.path.join(tmp, '66993.json'), 'w', encoding='utf-8') as f:
            json.dump(smap, f, ensure_ascii=False)
        for r in reg['quests']:
            if r['questId'] == 66993:
                r['sceneMapReplace'] = os.path.join(tmp, '66993.json')
        expect(run(reg, qs), 'do not follow the actor define order')
    finally:
        shutil.rmtree(tmp)


@case
def test_chain_mutations():
    reg = copy.deepcopy(REG)
    reg['quests'][0]['next'] = 66711
    expect(run(register=reg), 'is not the following entry')
    reg = copy.deepcopy(REG)
    reg['quests'][1]['needsTestGrant'] = []
    expect(run(register=reg), '66993: needsTestGrant')
    reg = copy.deepcopy(REG)
    reg['quests'][0]['station'] = 153
    expect(run(register=reg), 'station 153 is not its convergenceSuffix position')


@case
def test_false_open_blocker():
    reg = copy.deepcopy(REG)
    e = next(x for x in reg['notRegistered'] if x['questId'] == 66897)
    e['blockerKinds'] = ['emote-todo']
    expect(run(register=reg), '66897: claimed blocker kinds not visible')


@case
def test_coverage():
    reg = copy.deepcopy(REG)
    reg['installed'] = reg['installed'][1:]
    expect(run(register=reg), 'not covered exactly')
    reg = copy.deepcopy(REG)
    reg['installed'].append({'questId': 69410, 'name': '追星', 'station': 143, 'patch': '2.1'})
    expect(run(register=reg), '69410: listed twice', 'listed as installed but not in playable.json')


@case
def test_merged_playable_entry():
    """Post-merge: an identical entry plus `order` passes; a changed field is reported; --merged requires presence."""
    src = check.Sources(ROOT, FOLDER)
    reg = REG['quests'][0]
    q = QS[reg['questId']]
    src.playable_q[q['questId']] = dict(copy.deepcopy(q), order=153)
    out = []
    check.check_quest(src, q, reg, out, merged=True)
    assert out == [], out
    bad = copy.deepcopy(q)
    bad['level'] = 49
    src.playable_q[q['questId']] = bad
    out = []
    check.check_quest(src, q, reg, out, merged=True)
    expect(out, 'in playable.json with a different definition')
    del src.playable_q[q['questId']]
    out = []
    check.check_quest(src, q, reg, out, merged=True)
    expect(out, '--merged but not in playable.json')


@case
def test_nothing_reads_the_folder():
    hits = []
    for top in ('src', os.path.join('work', 'original-client-run')):
        for dp, dn, fn in os.walk(os.path.join(ROOT, top)):
            dn[:] = [d for d in dn if d not in ('bin', 'obj', 'game', 'logs', '__pycache__')]
            for f in fn:
                if f.endswith(('.cs', '.py')):
                    with open(os.path.join(dp, f), encoding='utf-8', errors='replace') as h:
                        if check.LANE in h.read():
                            hits.append(os.path.join(dp, f))
    assert hits == [], hits


@case
def test_front_plan_loader():
    """Front consumer, read-only import: QuestPlans(scenes_new=True) over playable.json + the two quests, SceneDocs over their scene maps."""
    sys.path.insert(0, os.path.join(ROOT, 'work', 'original-client-run'))
    import event_flow
    import scene_flow
    doc = copy.deepcopy(check._load(os.path.join(ROOT, 'data', 'original-client', 'quests', 'playable.json')))
    doc['quests'] += [copy.deepcopy(QS[k]) for k in sorted(QS)]
    plans = event_flow.QuestPlans(doc, scenes_new=True)
    tmp = tempfile.mkdtemp(prefix='e27msq2x-')
    try:
        shutil.copy(os.path.join(ROOT, 'data', 'original-client', 'quests', 'scenes', '69415.json'), tmp)
        shutil.copy(os.path.join(FOLDER, 'scenes', '66993.json'), tmp)
        docs = scene_flow.SceneDocs(tmp)
        plans.scene_docs = docs
        want = {(69415, 2, 1002058): 4, (66993, 2, 1003282): 4, (66993, 2, 1000915): 6, (66993, 5, 1009138): 14,
                (66993, 8, 1009135): 26, (66993, 8, 1001691): 33}
        for (qid, seq, actor), head in want.items():
            st = next(s for s in plans.get(qid)['steps'] if s['seq'] == seq)
            it = event_flow.scene_interaction(docs, qid, st, actor)
            assert it is not None and it['headScene'] == head, (qid, seq, actor, it and it['headScene'])
        for qid in QS:
            assert event_flow.unsupported_capabilities(plans.get(qid)) == [], qid
            blocked = [s['seq'] for s in plans.get(qid)['steps'] if s.get('scenesBlocked') and event_flow.scene_interaction(docs, qid, s) is None]
            assert blocked == [], (qid, blocked)
    finally:
        shutil.rmtree(tmp)


if __name__ == '__main__':
    bad = [r for r in RESULTS if r[1]]
    for name, err in RESULTS:
        print('%s %s%s' % ('FAIL' if err else 'ok  ', name, (': ' + err) if err else ''))
    print('%d checks, %d failed' % (len(RESULTS), len(bad)))
    sys.exit(1 if bad else 0)
