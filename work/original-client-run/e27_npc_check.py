# Offline check for e27_npc_service. Nothing is started; reads one data file. Run: python -I -B -X utf8 <this file>
import json, os, sys
from pathlib import Path
if not __debug__:
    raise SystemExit('Python assertions required')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e27_npc_service as m
import chara_lobby as cl

def reject(f):
    try: f()
    except ValueError: return
    raise AssertionError('expected ValueError')

ev = json.load(open(os.path.join(HERE, '..', '..', 'data', 'original-client', 'e27-sys-npc', 'evidence.json'), encoding='utf-8'))
assert [r['row'] for r in ev['addon']] == [2888, 2980, 3480, 8451] and ev['hairMakeType']['rows'] == 32
assert ev['switch'] == {'default': 'off'} and ev['open']
# documented lobby fallback stays the authority until the owner measures a rename packet (charamake doc row 12)
assert cl.NACK_NAME_TAKEN == (0x0BDB, 13004)

if '--rebuild' in sys.argv:
    root = Path(HERE).parents[1]
    tc = Path(os.environ.get('E27_TC') or root.parent / 'FINAL FANTASY XIV TC')
    exd = Path(os.environ.get('E27_TC_EXD') or os.environ.get('TC_EXD') or tc / '\u7d20\u6750\u63d0\u53d6/named_tables/exd')
    sys.path.insert(0, str(root / 'tools/job_audit'))
    from local_excel import read_sheet
    for table, key in [('Addon', 'addon'), ('Lobby', 'lobbyRows')]:
        rows = read_sheet(exd, table, row_ids={r['row'] for r in ev[key]}).rows
        assert all(rows[r['row']]['Column0'] == r['text'] for r in ev[key]), table
    hair = read_sheet(exd, 'HairMakeType')
    assert (len(hair.rows), len(hair.columns)) == (ev['hairMakeType']['rows'], ev['hairMakeType']['columns'])
    print('NPC: Addon, Lobby and HairMakeType match')

taken = {'tester glad'}
x = m.Service(name_problem=cl.name_problem, name_taken=lambda n: n.casefold() in taken)
chars = {'a': {'hair': 7, 'rename': 'Aera Glad'}}; gil = {'a': 10}
ok = lambda b, a: a in (7, 8)
reject(lambda: x.preview('a', 'off', 'hair', 7, 8, ok, 10))            # switch off
for flag in ('false', 1, '1'):
    x.enabled = flag
    reject(lambda: x.preview('a', 'off', 'hair', 7, 8, ok, 10))
x.enabled = True
reject(lambda: x.preview('a', 'bad', 'hair', 7, 8, lambda *_: 'false', 10))
reject(lambda: x.preview('a', 't', 'hair', 7, 8, ok, None))            # fee unknown -> refused
reject(lambda: x.preview('a', 't', 'hair', 7, 9, ok, 10))              # value not allowed
reject(lambda: x.preview('a', 't', 'hair', 7, 7, ok, 10))              # no change
reject(lambda: x.preview('a', 't', 'hair', 7, 8, None, 10))            # no verified allowed-test
x.preview('a', 'cancel', 'hair', 7, 8, ok, 10)
reject(lambda: x.preview('a', 'other', 'hair', 7, 8, ok, 10))          # one pending per actor
assert x.finish('a', 'cancel', False, chars, gil) and chars['a']['hair'] == 7 and gil['a'] == 10
x.preview('a', 'c1', 'hair', 7, 8, ok, 10)
assert not x.finish('a', 'c1', 'false', chars, gil) and chars['a']['hair'] == 7 and gil['a'] == 10
assert not x.finish('a', 'wrong', True, chars, gil) and 'a' in x.pending
assert x.finish('a', 'c1', True, chars, gil) and chars['a']['hair'] == 8 and gil['a'] == 0
assert not x.finish('a', 'c1', True, chars, gil)                        # replay
reject(lambda: x.preview('a', 'c1', 'hair', 8, 7, ok, 0))              # used token
x.preview('a', 'poor', 'hair', 8, 7, ok, 5)
assert not x.finish('a', 'poor', True, chars, gil) and chars['a']['hair'] == 8 and x.abort('a') and not x.abort('a')
reject(lambda: x.preview('a', 'n1', 'rename', 'Aera Glad', 'Tester Glad', None, 0))   # taken (case-insensitive)
reject(lambda: x.preview('a', 'n3', 'rename', 'Aera Glad', 'A' * 14 + ' ' + 'B' * 15 + 'C', None, 0))  # too long
x.preview('a', 'n4', 'rename', 'Aera Glad', 'Mira Glad', None, 0)
assert x.finish('a', 'n4', True, chars, gil) and chars['a']['rename'] == 'Mira Glad'
print('e27_npc_check: PASS')
