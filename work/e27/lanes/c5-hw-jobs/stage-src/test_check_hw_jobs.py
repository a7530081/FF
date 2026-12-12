"""Mutation tests for check_hw_jobs.py: python -I -B -X utf8 test_check_hw_jobs.py [repo root]   exit 0 = all pass.
Each case copies the lane folder to a temp dir, applies one mutation and requires the checker to FAIL (exit 1); the unmutated copy must pass."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parents[3]
CHECK = HERE / 'check_hw_jobs.py'


def run(folder):
    return subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(CHECK), str(ROOT), str(folder)], capture_output=True, encoding='utf-8')


def jl(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def wr(p, o):
    Path(p).write_text(json.dumps(o, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')


reg0 = jl(HERE / 'register.json')
unserved_q = next(h['questId'] for h in reg0['held'] if h['capabilitiesUnserved'])
served_q = next(h['questId'] for h in reg0['held'] if h['decision'] == '要改')


def m_name(t):
    d = jl(t / ('%d.json' % served_q)); d['sheet']['Name'] += 'x'; wr(t / ('%d.json' % served_q), d)


def m_stray(t):
    (t / 'extra.txt').write_text('x', encoding='utf-8')


def m_registered(t):
    d = jl(t / ('%d.json' % served_q)); d['registered'] = True; wr(t / ('%d.json' % served_q), d)


def m_register_unserved(t):
    r = jl(t / 'register.json'); r['register'] = [{'questId': unserved_q}]; wr(t / 'register.json', r)


def m_drop_row(t):
    r = jl(t / 'register.json'); r['held'] = [h for h in r['held'] if h['questId'] != unserved_q]; wr(t / 'register.json', r)


def m_decision(t):
    d = jl(t / ('%d.json' % served_q)); d['e27']['decision'] = '先留'; wr(t / ('%d.json' % served_q), d)


def m_label(t):
    d = jl(t / ('%d.json' % unserved_q)); d['e27']['blockers'][0]['label'] = 'guess'; wr(t / ('%d.json' % unserved_q), d)


def m_caps(t):
    d = jl(t / ('%d.json' % unserved_q)); d['e27']['capabilitiesUnserved'] = []; wr(t / ('%d.json' % unserved_q), d)


def m_prev(t):
    d = jl(t / ('%d.json' % served_q)); d['sheet']['PreviousQuest'] = [1]; wr(t / ('%d.json' % served_q), d)


def m_level(t):
    d = jl(t / ('%d.json' % served_q)); d['level'] = 99; wr(t / ('%d.json' % served_q), d)


CASES = [('stray file', m_stray), ('draft name differs from the sheet', m_name), ('registered=true', m_registered),
         ('register entry with unserved capability', m_register_unserved), ('held row dropped', m_drop_row), ('decision flipped', m_decision),
         ('blocker label without evidence', m_label), ('unserved capabilities cleared', m_caps), ('previous quest changed', m_prev), ('level changed', m_level)]
bad = 0
with tempfile.TemporaryDirectory() as td:
    base = Path(td) / 'base'
    shutil.copytree(HERE, base, ignore=shutil.ignore_patterns('__pycache__'))
    r = run(base)
    print('baseline:', 'PASS' if r.returncode == 0 else 'FAIL ' + r.stdout[-300:])
    bad += r.returncode != 0
    for name, fn in CASES:
        t = Path(td) / 'case'
        shutil.rmtree(t, ignore_errors=True)
        shutil.copytree(base, t)
        fn(t)
        r = run(t)
        ok = r.returncode == 1
        print('mutation %-45s %s' % (name, 'caught' if ok else 'NOT CAUGHT'))
        bad += not ok
sys.exit(1 if bad else 0)
