"""E27 lane msq-a engineering checks for data/original-client/quests/e27-a/ and check_e27a_register.py.
No sockets, no client, no rules host. Run: python -I -B -X utf8 tools/original-client/quests/test_check_e27a_register.py [e27-a folder [repo root]]
Nothing here proves client behaviour."""
import copy
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
import check_e27a_register as C   # noqa: E402

FOLDER = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ROOT, 'data', 'original-client', 'quests', 'e27-a')
QDIR = os.path.join(ROOT, 'data', 'original-client', 'quests')


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


REG = load(os.path.join(FOLDER, 'register.json'))
Q = {r['questId']: load(os.path.join(FOLDER, r['file'])) for r in REG['quests']}
RESULTS = []


def case(name):
    def wrap(fn):
        try:
            fn()
            RESULTS.append((name, None))
        except AssertionError as e:
            RESULTS.append((name, str(e) or 'assert'))
        return fn
    return wrap


def problems(reg=None, quests=None):
    return C.run(ROOT, register=reg if reg is not None else REG, quests=quests if quests is not None else Q, folder=FOLDER)


def expect(mut_reg=None, mut_q=None, needle=''):
    reg, qs = copy.deepcopy(REG), copy.deepcopy(Q)
    if mut_reg:
        mut_reg(reg)
    if mut_q:
        mut_q(qs)
    out = problems(reg, qs)
    assert any(needle in p for p in out), 'expected %r in %s' % (needle, out)


def step(q, seq):
    return next(s for s in q['steps'] if s['seq'] == seq)


@case('baseline: the shipped files pass')
def _():
    out = problems()
    assert out == [], out


@case('shipped register: 1 quest (65949), 27 OPEN, no overlap, files exist')
def _():
    assert [r['questId'] for r in REG['quests']] == [65949]
    assert len(REG['notRegistered']) == 27
    assert not {r['questId'] for r in REG['quests']} & {e['questId'] for e in REG['notRegistered']}


@case('both capability lists parsed and equal')
def _():
    assert C.served_capabilities(ROOT) == {'guild-join', 'scene-zone-move', 'hand-over', 'cutscene', 'quest-var-sync', 'quest-battle', 'event-abort-cleanup'}


@case('negative: quest name not verbatim')
def _():
    expect(mut_q=lambda qs: qs[65949].__setitem__('name', '警惕海盗的目光'), needle='name')


@case('negative: register name not verbatim')
def _():
    expect(mut_reg=lambda r: r['quests'][0].__setitem__('name', '警惕海盜'), needle='register name')


@case('negative: ENpc name not the script define name')
def _():
    expect(mut_q=lambda qs: step(qs[65949], 2)['targetEnpc'][0].__setitem__('name', '卡南戈'), needle='not the script define name')


@case('negative: bad Level row for a target')
def _():
    expect(mut_q=lambda qs: step(qs[65949], 3)['targetEnpc'][0].__setitem__('levelRow', 3818490), needle='has no placement')


@case('negative: receiver in a territory without npcs table')
def _():
    expect(mut_q=lambda qs: qs[65949]['receiver'].__setitem__('territoryId', 999), needle='no npcs table')


@case('negative: step scene id missing from the decoded script')
def _():
    expect(mut_q=lambda qs: step(qs[65949], 3)['scenes'][0].__setitem__('scene', 99), needle='not in the decoded script')


@case('negative: empty scenes[] on a step')
def _():
    expect(mut_q=lambda qs: step(qs[65949], 3).__setitem__('scenes', []), needle='scenes[] empty')


@case('negative: order-dp interaction without e27Basis')
def _():
    def m(qs):
        for it in step(qs[65949], 3)['interactions']:
            it.pop('e27Basis', None)
    expect(mut_q=m, needle='without e27Basis')


@case('negative: completing scene moved to a scene sharing speaker keys / not in the scene map')
def _():
    def m(qs):
        it = next(i for i in step(qs[65949], 3)['interactions'] if i['actorId'] == 1002463)
        it['headScene'] = 4
        it['playPlan'] = [{'scene': 4, 'playAfter': None, 'when': None}]
        step(qs[65949], 3)['scenes'][0]['scene'] = 4
    expect(mut_q=m, needle='disagrees')
    expect(mut_q=m, needle='order-dp scene 4 has no speaker key of its own')


@case('negative: an equip-gated quest in the register (65985 from definitions-e25d)')
def _():
    d = {x['questId']: x for x in load(os.path.join(QDIR, 'definitions-e25d.json'))['quests']}[65985]
    d = copy.deepcopy(d)
    d.update(order=-1, needsTestGrant=[], prerequisitesInList=True)
    reg = copy.deepcopy(REG)
    reg['quests'].append({'questId': 65985, 'name': '大御靈祭典', 'file': 'x', 'route': 'gridania', 'previous': [65984], 'previousJoin': 'all',
                          'next': 66043, 'needsTestGrant': []})
    reg['notRegistered'] = [e for e in reg['notRegistered'] if e['questId'] != 65985]
    qs = copy.deepcopy(Q)
    qs[65985] = d
    out = problems(reg, qs)
    assert any(p.startswith('65985: script hooks check worn/carried items') for p in out), out
    assert any(p.startswith('65985 seq 1: scenes[] empty') for p in out), out


@case('negative: chain next / previous / grant mismatches')
def _():
    expect(mut_reg=lambda r: r['quests'][0].__setitem__('next', 66225), needle='next 66225')
    expect(mut_reg=lambda r: r['quests'][0].__setitem__('previous', [65948]), needle='register previous')
    expect(mut_q=lambda qs: qs[65949].__setitem__('needsTestGrant', []), needle='needsTestGrant')
    expect(mut_reg=lambda r: r['quests'][0].__setitem__('route', 'gridania'), needle='not in route')


@case('negative: OPEN entry with a blocker the data does not show')
def _():
    expect(mut_reg=lambda r: r['notRegistered'].append({'questId': 66213, 'name': '在塔姆塔拉的深處', 'blockerKind': 'equip-check', 'blocker': 'x'}),
           needle='66213: equip-check claimed')
    expect(mut_reg=lambda r: r['notRegistered'].append({'questId': 66245, 'name': '另類的招呼', 'blockerKind': 'capability', 'blocker': 'x'}),
           needle='66245: OPEN entry is in playable.json')


@case('negative: a closed capability on the registered quest')
def _():
    expect(mut_q=lambda qs: qs[65949].__setitem__('capabilities', ['eobj-interact']), needle='capabilities not served')


@case('negative: a kill target on a step')
def _():
    expect(mut_q=lambda qs: step(qs[65949], 3).__setitem__('kills', [{'bnpcNameId': 1}]), needle='kill targets')


@case('negative: EObj on the talk step not proven untargetable')
def _():
    expect(mut_q=lambda qs: step(qs[65949], 2).__setitem__('targetEobj', [{'eobjId': 2000766}]), needle='untargetable at SEQ_2')


@case('front plan loader: default path needs no scene fill, SceneRun path fills nothing new, capabilities served')
def _():
    sys.path.insert(0, os.path.join(ROOT, 'work', 'original-client-run'))
    for k in ('OF_SCENES_NEW', 'OF_QUEST_TRIAL', 'OF_QUEST_ALLOW_HANDOVER'):
        os.environ.pop(k, None)
    import event_flow as F
    q = Q[65949]
    for new in (False, True):
        plans = F.QuestPlans({'quests': [copy.deepcopy(q)]}, scenes_new=new, legacy=None)
        for st in plans.get(65949)['steps']:
            assert 'scenesBlocked' not in st, (new, st['seq'], st.get('scenesBlocked'))
            assert st['scenes'], (new, st['seq'])
    assert F.unsupported_capabilities(q) == []
    import scene_flow as SF
    docs = SF.SceneDocs(os.path.join(QDIR, 'scenes'))
    st = step(q, 3)
    it = F.scene_interaction(docs, 65949, st)
    assert it is not None and it['headScene'] == 3 and it['actor']['id'] == 1002463, it
    assert F.scene_interaction(docs, 65949, step(q, 2))['headScene'] == 2


@case('post-merge: an identical playable.json entry passes, a different one is reported')
def _():
    src = C.Sources(ROOT)
    q = copy.deepcopy(Q[65949])
    for entry, ok in ((copy.deepcopy(q), True), (dict(copy.deepcopy(q), level=11), False)):
        src.playable_q = {**src.playable_q, 65949: entry}
        src.playable = set(src.playable_q)
        out = []
        C.check_quest(src, q, REG['quests'][0], out)
        bad = [p for p in out if 'already in playable.json' in p]
        assert (bad == []) == ok, (ok, out)


@case('inert: no code names the e27-a folder')
def _():
    hits = []
    for base in (os.path.join(ROOT, 'src'), os.path.join(ROOT, 'work', 'original-client-run')):
        for dp, dn, fn in os.walk(base):
            dn[:] = [d for d in dn if d not in ('bin', 'obj', 'game', '__pycache__')]
            for f in fn:
                if f.endswith(('.cs', '.py')):
                    if 'e27-a' in open(os.path.join(dp, f), encoding='utf-8', errors='replace').read():
                        hits.append(os.path.join(dp, f))
    assert hits == [], hits


@case('definition differs from definitions-e25d only where documented')
def _():
    d = {x['questId']: x for x in load(os.path.join(QDIR, 'definitions-e25d.json'))['quests']}[65949]
    q = copy.deepcopy(Q[65949])
    for k in ('order', 'needsTestGrant', 'prerequisitesInList', 'e27'):
        q.pop(k)
    for st in q['steps']:
        st.pop('scenesFrom', None)
        for it in st['interactions']:
            it.pop('e27Basis', None)
    step(q, 3)['scenes'] = []
    assert q == d


if __name__ == '__main__':
    bad = [r for r in RESULTS if r[1]]
    for n, e in RESULTS:
        print('%s %s%s' % ('FAIL' if e else 'ok  ', n, (': ' + e[:400]) if e else ''))
    print('%d checks, %d failed' % (len(RESULTS), len(bad)))
    sys.exit(1 if bad else 0)
