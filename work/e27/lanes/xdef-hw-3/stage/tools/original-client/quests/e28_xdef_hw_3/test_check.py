"""Plain-assert tests for check.py: the baseline passes and each mutation of a temporary copy is reported.
Usage: python -I -B -X utf8 test_check.py [repo root]"""
import copy
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check  # noqa: E402

ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
SRC = os.path.join(ROOT, 'data', 'original-client', 'quests', check.LANE)
n_ok = 0


def rd(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def wr(p, o):
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)


def with_copy(mut, needle):
    global n_ok
    tmp = tempfile.mkdtemp()
    try:
        dst = os.path.join(tmp, check.LANE)
        shutil.copytree(SRC, dst)
        mut(dst)
        # root = the temp dir itself: no sheets, no story data, no npc tables, so only the internal invariants run
        probs, _ = check.run(tmp, dst)
        assert any(needle in p for p in probs), (needle, probs[:5])
        n_ok += 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def edit(q, fn):
    def m(dst):
        p = os.path.join(dst, '%d.json' % q)
        d = rd(p)
        fn(d)
        wr(p, d)
    return m


def edit_reg(fn):
    def m(dst):
        p = os.path.join(dst, 'register.json')
        d = rd(p)
        fn(d)
        wr(p, d)
    return m


# baseline
tmp = tempfile.mkdtemp()
try:
    shutil.copytree(SRC, os.path.join(tmp, check.LANE))
    probs, _ = check.run(tmp, os.path.join(tmp, check.LANE))
    assert probs == [], probs[:5]
    n_ok += 1
finally:
    shutil.rmtree(tmp, ignore_errors=True)


def drop_unassigned(d):
    d['unassignedScenes'].pop()


def dup_scene(d):
    d['steps'][0]['scenes'].append(dict(d['steps'][0]['scenes'][0]))


def no_basis(d):
    d['steps'][0]['scenes'][0].pop('basis')


def bad_cap(d):
    d['capabilities'].append('teleport')


def bad_closed(d):
    d['closedCapabilities'] = ['cutscene']


def bound_without_id(d):
    k = next(k for s in d['steps'] for k in s['kills'] if k['binding']['status'] == 'bound-script')
    k['binding']['bnpcNameId'] = None


def nameid_on_unbound(d):
    k = next(k for s in d['steps'] for k in s['kills'] if k['binding']['status'] != 'bound-script')
    k['binding']['bnpcNameId'] = 5


def complete_flag(d):
    d['definitionComplete'] = not d['definitionComplete']


def complete_inferred(d):
    d['open'] = []
    d['definitionComplete'] = True


def det_with_inferred(d):
    d['sceneDispatch']['status'] = 'determined'
    d['sceneDispatch']['openSteps'] = [1]


def unassigned_no_datum(d):
    d['unassignedScenes'][0]['datum'] = ''


def step_type(d):
    d['steps'][1]['type'] = 'teleport'


def qb_cap(d):
    d['capabilities'] = [c for c in d['capabilities'] if c != 'quest-battle']


def unknown_scene(d):
    d['scenes']['999'] = d['scenes'][next(iter(d['scenes']))]


with_copy(edit(67182, drop_unassigned), 'not accounted for')
with_copy(edit(67182, dup_scene), 'placed more than once')
with_copy(edit(67195, no_basis), 'without basis')
with_copy(edit(67195, bad_cap), 'unknown capability')
with_copy(edit(67195, bad_closed), 'closedCapabilities')
with_copy(edit(67696, bound_without_id), 'bound without NameId')
with_copy(edit(67205, nameid_on_unbound), 'NameId present on a non-bound')
with_copy(edit(67182, complete_flag), 'definitionComplete')
with_copy(edit(67182, det_with_inferred), 'determined dispatch')
with_copy(edit(67184, complete_inferred), 'only determined may be complete')
with_copy(edit(67182, unassigned_no_datum), 'without datum')
with_copy(edit(67182, step_type), 'unknown type')
with_copy(edit(67203, qb_cap), 'quest-battle missing')
with_copy(edit(67182, unknown_scene), 'unknown scenes')
with_copy(lambda dst: os.remove(os.path.join(dst, '67768.json')), 'missing 67768.json')
with_copy(edit_reg(lambda r: r.update(registered=True)), 'inert')
with_copy(edit_reg(lambda r: r['complete'].append(67182)), 'register.complete')
with_copy(edit_reg(lambda r: r['slice'].update(ids=r['slice']['ids'][:-1])), 'slice ids')
print('%d checks passed' % n_ok)
