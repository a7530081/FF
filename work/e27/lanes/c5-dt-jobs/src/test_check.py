"""Offline replay + negative mutation tests for check.py. Usage: python -I -B -X utf8 test_check.py [repo root [data root]]
Copies the two data folders to a temp dir, mutates the copy, expects the checker to fail. Writes nothing in the repo."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.getcwd()
DATA = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else REPO
CHECK = os.path.join(HERE, 'check.py')
rel = [os.path.join('data', 'original-client', 'quests', 'e27-dt-jobs'), os.path.join('data', 'original-client', 'e27-dt-abilities')]


def run(data):
    r = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', CHECK, REPO, data], capture_output=True, encoding='utf-8')
    return r.returncode, r.stdout


def rw(path, fn):
    d = json.load(open(path, encoding='utf-8'))
    fn(d)
    json.dump(d, open(path, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)


rc, out = run(DATA)
assert rc == 0, out
n = 1


def mutate(name, fn, expect):
    global n
    with tempfile.TemporaryDirectory() as t:
        for r in rel:
            shutil.copytree(os.path.join(DATA, r), os.path.join(t, r))
        fn(t)
        rc, out = run(t)
        assert rc == 1 and expect in out, (name, rc, out)
    n += 1


Q = lambda t, f: os.path.join(t, rel[0], f)
A = lambda t, f: os.path.join(t, rel[1], f)
mutate('registered', lambda t: rw(Q(t, 'register.json'), lambda d: d.update(registered=True)), 'register.registered')
mutate('quests-nonempty', lambda t: rw(Q(t, 'register.json'), lambda d: d.update(quests=[70384])), 'register.quests')
mutate('draft-enabled', lambda t: rw(Q(t, '70384.json'), lambda d: d.update(enabled=True)), '70384: draft must be')
mutate('previous', lambda t: rw(Q(t, '70385.json'), lambda d: d.update(previous=[1])), '70385: previous differs')
mutate('name', lambda t: rw(Q(t, '70354.json'), lambda d: d.update(name='x')), '70354: id/name mismatch')
mutate('decision', lambda t: rw(Q(t, '70353.json'), lambda d: d['e27'].update(decision='要改')), '70353: 要改 requires')
mutate('accept', lambda t: rw(Q(t, '70384.json'), lambda d: d['e27'].update(decision='接')), '70384: decision must be')
mutate('blocker-dropped', lambda t: rw(Q(t, '70384.json'), lambda d: d['e27'].update(blockers=[b for b in d['e27']['blockers'] if b['code'] != 'no-e25d-definition'])), 'blockerCodes not derived')
mutate('served-only-flag', lambda t: rw(Q(t, '70353.json'), lambda d: d['e27'].update(servedCapabilitiesOnly=True)), '70353: servedCapabilitiesOnly inconsistent')
mutate('ability-level', lambda t: rw(A(t, 'VPR.json'), lambda d: d['rows'][0].update(level=101)), 'VPR')
mutate('ability-name', lambda t: rw(A(t, 'PLD.json'), lambda d: d['rows'][0].update(name='x')), 'differs from data/jobs/generated')
mutate('ability-impl', lambda t: rw(A(t, 'PCT.json'), lambda d: d['rows'][0]['combat'].update(implemented=True)), 'combat.implemented')
mutate('ability-dup', lambda t: rw(A(t, 'WAR.json'), lambda d: d['rows'].append(dict(d['rows'][0]))), 'duplicate action ids')
mutate('index-totals', lambda t: rw(A(t, 'index.json'), lambda d: d['totals'].update(rows=1)), 'index totals')
mutate('sheet-mismatch', lambda t: rw(A(t, 'index.json'), lambda d: d.update(generatedVsSheetMismatches={'Name': 1})), 'mismatches')
mutate('served-stale', lambda t: rw(Q(t, 'register.json'), lambda d: d.update(servedCapabilities=['x'])), 'STALE')
print('test_check: %d checks passed (1 clean + %d mutations rejected)' % (n, n - 1))
