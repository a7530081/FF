"""E27 c5-sys-emotes offline checks. No sockets, no client, no host. Run: python -I -B -X utf8 e27_emotes_test.py"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
os.environ.pop('OF_E27_EMOTES', None)
import e27_emotes_gate as g   # noqa: E402
import e27_emotes_build as b  # noqa: E402

fails = []


def check(name, ok, extra=''):
    print(('OK   ' if ok else 'FAIL ') + name + ((' ' + str(extra)) if not ok else ''))
    if not ok:
        fails.append(name)


# switch off: nothing usable
try:
    g.describe(11, 0)
    check('off: describe refuses', False)
except PermissionError:
    check('off: describe refuses', True)
with open(os.path.join(os.path.dirname(g.DATA), 'register.json'), encoding='utf8') as file:
    reg = json.load(file)
check('diagnostic only, default off', reg['default'] == 'off' and reg['switch'] == 'OF_E27_EMOTES')
for value in ('0', 'true', ' 1', '2'):
    os.environ['OF_E27_EMOTES'] = value
    check('only exact 1 opts in: ' + value, not g.on())
os.environ['OF_E27_EMOTES'] = '1'
cat = g.catalogue()
check('catalogue has 278 named emotes', len(cat) == 278, len(cat))

# the documented CT500 layout (docs/original-client-event-packets.md / test_station_flow.emote_ct): +4 emote, +0x18 u64 target
def ct(emote, target):
    return struct.pack('<H2xIIII4xQ', 500, emote, 0, 0, 0, target)
p = ct(12, 0xE0000000)
emote, tgt = struct.unpack_from('<I', p, 4)[0] & 0xFFFF, struct.unpack_from('<Q', p, 24)[0]
d = g.describe(emote, tgt)
check('CT500 emote 12 no-target sentinel', d['name'] == '質疑' and d['noTarget'] and not d['needsUnlock'], d)
check('targeted emote is not noTarget', not g.describe(12, 0x1002640)['noTarget'])
check('unknown id is flagged, not invented', g.describe(9999, 0)['known'] is False and g.describe(9999, 0)['name'] is None)
check('emote 59 needs unlock', g.describe(59, 0)['needsUnlock'] and cat['59']['name'] == '帝國式軍禮')

# every use-emote step of the 2.0 quest definitions names a catalogue emote; report locked ones
QD = os.path.join(ROOT, 'data', 'original-client', 'quests', 'definitions-e25d.json')
if os.path.exists(QD):
    qs = json.load(open(QD, encoding='utf-8'))['quests']
    steps = [(q['questId'], s['seq'], e) for q in qs for s in q['steps'] if s['type'] == 'use-emote' for e in s.get('emoteIds', [])]
    check('14 use-emote steps', len(steps) == 14, len(steps))
    check('all step emote ids are in the catalogue', all(str(e) in cat for _, _, e in steps))
    locked = sorted({e for _, _, e in steps if cat[str(e)]['unlockLink']})
    check('only emote 59 is locked among quest emotes', locked == [59], locked)

else:
    check('quest definitions available', False)

# re-derive from the sheet (skipped when tools/store or the read-only sheet export is absent)
try:
    derived = b.derive()
except (ImportError, OSError) as e:
    if '--rebuild' in sys.argv:
        raise SystemExit('OPEN: cannot rebuild Emote: %s' % e)
    derived = None
    print('SKIP re-derive (%s: %s)' % (type(e).__name__, e))
if derived is not None:
    check('stored catalogue equals re-derived sheet', derived == json.load(open(g.DATA, encoding='utf-8')))
print('E27 EMOTES CHECKS %s' % ('FAILED ' + str(fails) if fails else 'PASSED'))
sys.exit(1 if fails else 0)
