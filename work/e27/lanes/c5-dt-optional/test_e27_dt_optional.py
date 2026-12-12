"""Offline tests: the checker passes on the shipped data and rejects planted mistakes.
Usage: python -I -B -X utf8 test_e27_dt_optional.py [repo root] [lane data dir]"""
import json, os, shutil, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_e27_dt_optional as C

REPO = sys.argv[1] if len(sys.argv) > 1 else str(C._repo_root())
LANE = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(REPO) / 'data' / 'original-client' / 'quests' / 'e27-dt-optional'
passed = failed = 0


def expect(label, cond):
    global passed, failed
    if cond:
        passed += 1
    else:
        failed += 1
        print('FAIL', label)


def mutated(fn):
    tmp = Path(tempfile.mkdtemp(prefix='dtopt-'))
    try:
        dst = tmp / 'lane'
        shutil.copytree(LANE, dst, ignore=shutil.ignore_patterns('*.py', '__pycache__'))
        fn(dst)
        return C.check(REPO, dst)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def edit(name, f):
    def go(d):
        p = d / name
        o = json.loads(p.read_text(encoding='utf-8'))
        f(o)
        p.write_text(json.dumps(o, ensure_ascii=False), encoding='utf-8')
    return go


expect('shipped data passes', C.check(REPO, LANE) == [])
expect('renamed quest is caught', any('differs from the Quest sheet' in m for m in mutated(edit('inventory.json', lambda o: o['quests'][0].__setitem__('name', 'x')))))
expect('wrong level is caught', any('level differs' in m for m in mutated(edit('inventory.json', lambda o: o['quests'][0].__setitem__('level', 99)))))
expect('dropped quest is caught', any('optional set' in m for m in mutated(edit('inventory.json', lambda o: o['quests'].pop()))))
expect('registered flag is caught', any('registered must be false' in m for m in mutated(edit('register.json', lambda o: o.__setitem__('registered', True)))))
expect('unblocked registration is caught', any('registrable' in m for m in mutated(edit('inventory.json', lambda o: o['quests'][0].__setitem__('registrable', True)))))
expect('wrong place name is caught', any('place name' in m for m in mutated(edit('register.json', lambda o: o['territories'][0].__setitem__('placeName', 'zz')))))
expect('wrong npcData flag is caught', any('npcData' in m for m in mutated(edit('register.json', lambda o: o['territories'][0].__setitem__('npcData', not o['territories'][0]['npcData'])))))
expect('active definition is caught', any('not inert' in m for m in mutated(edit('definitions/70384.json', lambda o: o.__setitem__('enabled', True)))))
expect('definition name is caught', any('definition name' in m for m in mutated(edit('definitions/70384.json', lambda o: o.__setitem__('name', 'x')))))
expect('definition capFree flag is caught', any('capFree' in m for m in mutated(edit('definitions/70384.json', lambda o: o['e27'].__setitem__('capFree', False)))))
expect('missing definition file is caught', any('definitions/ ids' in m for m in mutated(lambda d: (d / 'definitions' / '70358.json').unlink())))
print('passed %d failed %d' % (passed, failed))
sys.exit(1 if failed else 0)
