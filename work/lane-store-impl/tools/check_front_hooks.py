"""Apply the front hooks (hooks_front.py) to a COPY of work/original-client-run (*.py + sheets/) and compare the front's own socket-free tests
between an unmodified copy (base) and the hooked copy, plus the store tests. Both copies sit at the same depth, so a test that needs
../../data fails the same way in both (the comparison is what counts). Never touches the real directory; opens no sockets.
Usage: python -B check_front_hooks.py"""
import glob
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SRC = os.path.join(ROOT, 'work', 'original-client-run')
B = os.path.join(ROOT, 'work', 'lane-store-impl', 'build')
DROP = os.path.join(ROOT, 'work', 'lane-store-impl', 'drop', 'work', 'original-client-run')
sys.path.insert(0, HERE)
import hooks          # noqa: E402
import hooks_front    # noqa: E402

TESTS = ['test_e19_front.py', 'test_e20_front.py', 'test_e13_aids.py', 'test_e15.py', 'test_inventory_hooks.py', 'test_travel_front.py',
         'test_world_e19.py', 'test_event_hooks.py', 'test_duty_front.py', 'test_travel_flow.py', 'test_inventory_flow.py', 'test_event_flow.py']


def copy(dst):
    if os.path.exists(dst):
        shutil.rmtree(dst)
    os.makedirs(dst)
    for f in glob.glob(os.path.join(SRC, '*.py')):
        shutil.copy2(f, dst)
    shutil.copytree(os.path.join(SRC, 'sheets'), os.path.join(dst, 'sheets'))


def run(d, t, env=None):
    e = dict(os.environ, PYTHONIOENCODING='utf-8', **(env or {}))
    r = subprocess.run([sys.executable, '-B', t], cwd=d, capture_output=True, text=True, encoding='utf-8', errors='replace', env=e, timeout=600)
    out = r.stdout + r.stderr
    return r.returncode, out.count('\nPASS') + out.startswith('PASS'), out.count('FAIL'), out


def main():
    base = os.path.join(B, 'base', 'work', 'original-client-run')
    hooked = os.path.join(B, 'hooked', 'work', 'original-client-run')
    copy(base); copy(hooked)
    hooks.apply_file(os.path.join(hooked, 'bridge_front.py'), hooks_front.BRIDGE_PY)
    hooks.apply_file(os.path.join(hooked, 'zone_c.py'), hooks_front.ZONE_C_PY)
    hooks.apply_file(os.path.join(hooked, 'launch_mem.py'), hooks_front.LAUNCH_MEM_PY)
    for f in ('store_flow.py', 'test_store_flow.py', 'test_store_hooks.py'):
        shutil.copy2(os.path.join(DROP, f), hooked)
    # the store data next to the hooked copy (../../data/original-client/store), as in the final tree
    sd = os.path.join(B, 'hooked', 'data', 'original-client', 'store')
    os.makedirs(sd, exist_ok=True)
    for f in glob.glob(os.path.join(ROOT, 'work', 'lane-store-impl', 'drop', 'data', 'original-client', 'store', '*.json')):
        shutil.copy2(f, sd)
    import json
    pj = json.load(open(os.path.join(ROOT, 'work', 'lane-store-re', 'patch.json'), encoding='utf-8'))
    lm = hooks_front.LAUNCH_MEM_PY[0][1]
    assert pj['option_B'][0]['new'] in lm and pj['option_B'][1]['new'] in lm and pj['option_B'][1]['orig'] in lm, 'launch_mem hook differs from patch.json option B'
    assert pj['option_B'][0]['rva'] == '0x1fcdd40' and pj['option_B'][1]['rva'] == '0xdd6cf0'
    print('launch_mem hook bytes == work/lane-store-re/patch.json option B')
    import py_compile
    for f in ('bridge_front.py', 'zone_c.py', 'launch_mem.py', 'store_flow.py'):
        py_compile.compile(os.path.join(hooked, f), doraise=True, cfile=os.path.join(B, 'pyc', f + 'c'))
    print('py_compile ok: bridge_front.py zone_c.py launch_mem.py store_flow.py (hooked copies)')
    bad = 0
    for t in TESTS:
        if not os.path.exists(os.path.join(base, t)):
            continue
        rb = run(base, t); rh = run(hooked, t)
        same = (rb[0], rb[1], rb[2]) == (rh[0], rh[1], rh[2])
        bad += not same
        print('%-26s base rc=%d pass=%d fail=%d | hooked rc=%d pass=%d fail=%d %s' % (t, rb[0], rb[1], rb[2], rh[0], rh[1], rh[2], 'same' if same else 'DIFFERENT'))
        if not same:
            print(rh[3][-1500:])
    for t, env in (('test_store_flow.py', {}), ('test_store_hooks.py', {})):
        r = run(hooked, t, env)
        print('%-26s hooked rc=%d pass=%d fail=%d' % (t, r[0], r[1], r[2]))
        if r[0] != 0:
            bad += 1; print(r[3][-2500:])
    print('front hook check: %s' % ('OK' if bad == 0 else '%d problem(s)' % bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
