"""Mutation tests for check_hw_abilities.py: python -I -B -X utf8 test_check_hw_abilities.py [repo root]   exit 0 = all pass."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parents[2]
CHECK = HERE / 'check_hw_abilities.py'


def run(folder):
    return subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(CHECK), str(ROOT), str(folder)], capture_output=True, encoding='utf-8')


def mut(t, job, fn):
    p = t / (job + '.json')
    d = json.loads(p.read_text(encoding='utf-8'))
    fn(d)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')


def set_(k, v):
    return lambda d: d['rows'][0].__setitem__(k, v)


def m_cost(d):
    d['rows'][0]['cost']['rawValue'] += 1


def m_drop(d):
    d['rows'].pop()


def m_impl(d):
    d['rows'][0]['combat']['implemented'] = not d['rows'][0]['combat']['implemented']


def m_quest(d):
    r = next(r for r in d['rows'] if r['unlockQuest']); r['unlockQuest']['name'] += 'x'


def m_idx(d):
    d['counts']['rows'] += 1


CASES = [('cast seconds', 'BLM', set_('castSeconds', 9.9)), ('recast seconds', 'WHM', set_('recastSeconds', 99.0)), ('level', 'PLD', set_('level', 55)),
         ('name', 'WAR', set_('name', 'x')), ('cost raw value', 'DRK', m_cost), ('row dropped', 'MCH', m_drop), ('implemented flag', 'BRD', m_impl),
         ('unlock quest name', 'DRG', m_quest), ('counts', 'AST', m_idx), ('range', 'NIN', lambda d: d['range'].__setitem__('fromLevel', 50))]
bad = 0
with tempfile.TemporaryDirectory() as td:
    base = Path(td) / 'base'
    shutil.copytree(HERE, base, ignore=shutil.ignore_patterns('__pycache__'))
    r = run(base)
    print('baseline:', 'PASS' if r.returncode == 0 else 'FAIL ' + r.stdout[-300:])
    bad += r.returncode != 0
    for name, job, fn in CASES:
        t = Path(td) / 'case'
        shutil.rmtree(t, ignore_errors=True)
        shutil.copytree(base, t)
        mut(t, job, fn)
        r = run(t)
        ok = r.returncode == 1
        print('mutation %-25s %s' % (name + ' (' + job + ')', 'caught' if ok else 'NOT CAUGHT'))
        bad += not ok
sys.exit(1 if bad else 0)
