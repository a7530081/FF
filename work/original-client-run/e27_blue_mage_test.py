"""E27 c5-sys-blue-mage offline checks (no server, no client, no listener). python -I -B -X utf8 work/original-client-run/e27_blue_mage_test.py

1. spells.json equals a fresh re-derivation from the installed TC sheets (skipped with a note when the sheets are absent).
2. Catalogue invariants: 124 spells, ClassJob 36 limited, numbers 1..124 unique, UnlockLinks unique and inside PlayerSetup 0x363 (92 B).
3. Local facts the rules rest on: HowToPage 2502/2504 text, BNpcName 3047, and the four same-name 4星噸 Action rows (why a name match is refused).
4. pairs.json ships empty.
5. Offline replay of the only packet bytes touched: the existing zone_c.p_player_setup writer with merge_unlock_links (switch off = unchanged
   bytes; on = exactly the learned links' bits at 0x363, LSB first). Uses only the PlayerSetup layout in docs/original-client-travel-packets.md:140.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e27_blue_mage_front as fr  # noqa: E402

ok = fail = 0


def check(cond, what):
    global ok, fail
    if cond:
        ok += 1
    else:
        fail += 1
        print('FAIL', what)


with open(os.path.join(fr.DATA, 'spells.json'), encoding='utf-8') as f:
    data = json.load(f)
spells = data['spells']

# 1 re-derive
try:
    import e27_blue_mage_build as bd
    fresh = bd.build()
    check(fresh == data, 'spells.json equals the TC sheet re-derivation')
    import exdio  # noqa: F401  (path set by the builder)
    bn = bd.rows('BNpcName', {3047})[3047]['Singular']
    check(bn == '奧爾特羅斯', 'BNpcName 3047 Singular = 奧爾特羅斯 (got %r)' % bn)
    act = bd.rows('Action', {3130, 3131, 11384, 35121, 35122})
    check(all(v['Name'] == '4星噸' for v in act.values()) and len(act) == 5, 'Action 3130 3131 11384 35121 35122 all named 4星噸')
    check(act[11384]['ClassJob'] == 36 and all(act[k]['ClassJob'] != 36 for k in (3130, 3131, 35121, 35122)), 'only 11384 is the BLU row')
except FileNotFoundError as e:
    if '--rebuild' in sys.argv or bd.EXD.exists():
        raise
    print('NOTE sheets not readable, re-derivation skipped:', e)

# 2 invariants
check(len(spells) == 124, '124 spells')
check(data['classJob'] == {'row': 36, 'name': '青魔道士', 'abbreviation': 'BLU', 'isLimitedJob': True}, 'ClassJob 36 青魔道士 BLU limited')
check(sorted(s['number'] for s in spells) == list(range(1, 125)), 'numbers 1..124')
links = [s['unlockLink'] for s in spells]
check(len(set(links)) == 124 and all(0 < x < fr.UNLOCK_BYTES * 8 for x in links), 'links unique and < 736')
check(len({s['action'] for s in spells}) == 124, 'actions unique')
s26 = [s for s in spells if s['number'] == 26][0]
check((s26['action'], s26['name'], s26['unlockLink'], s26['sourceLine']) == (11384, '4星噸', 103, '奧爾特羅斯的絕招。'), 'spell 26 row')
check(sum(1 for s in spells if s['sameNameOtherActions']) == 114, '114 spells share a name with another Action row')

# 3 guide text
check('擊敗魔物' in data['guide']['2502'] and '一定機率' in data['guide']['2502'], 'HowToPage 2502 witness + defeat + chance')
check('24種' in data['guide']['2504'] and data['activeLimit'] == 24, 'HowToPage 2504 24 active')

# 4 pairs
with open(os.path.join(fr.DATA, 'pairs.json'), encoding='utf-8') as f:
    check(json.load(f)['pairs'] == [], 'pairs.json empty')

# 5 front helper + PlayerSetup replay
old = os.environ.pop(fr.SWITCH, None)
try:
    try:
        fr.links_for([3130])
        check(False, 'enemy Action 3130 refused')
    except ValueError:
        check(True, 'enemy Action 3130 refused')
    check(fr.links_for([11384, 11383]) == [102, 103], 'links of 11383 11384')
    base = {'unlock_links': (1, 4)}
    check(fr.merge_unlock_links(base, [11384]) == base, 'switch off: config unchanged')
    os.environ[fr.SWITCH] = '1'
    merged = fr.merge_unlock_links(base, [11384, 34582])
    check(merged['unlock_links'] == (1, 4, 103, 461) and base == {'unlock_links': (1, 4)}, 'switch on: links merged, input untouched')
    check(fr.merge_unlock_links({}, [11384])['unlock_links'] == (1, 4, 103), 'zone_c default (1, 4) kept')
    try:
        import zone_c
        c = {'content_id': 1, 'actor_id': 2, 'race': 1, 'tribe': 1, 'gender': 0, 'class_id': 7, 'level': 1, 'name': 'Test', 'unlock_links': (1, 4)}
        try:
            before = zone_c.p_player_setup(c)
            after = zone_c.p_player_setup(fr.merge_unlock_links(c, [11384, 34582]))
            diff = [i for i in range(len(before)) if before[i] != after[i]]
            want = {fr.UNLOCK_OFFSET + (103 >> 3): 1 << (103 & 7), fr.UNLOCK_OFFSET + (461 >> 3): 1 << (461 & 7)}
            check(diff == sorted(want) and all(after[i] ^ before[i] == m for i, m in want.items()),
                  'PlayerSetup: only the 0x363 bits of links 103 and 461 change (diff %s)' % [hex(i) for i in diff])
        except KeyError as e:
            raise AssertionError('Missing fixture key') from e
    except ImportError as e:
        raise AssertionError('PlayerSetup import failed') from e
finally:
    os.environ.pop(fr.SWITCH, None)
    if old is not None:
        os.environ[fr.SWITCH] = old

print('e27_blue_mage_test: %d ok, %d failed' % (ok, fail))
sys.exit(1 if fail else 0)
