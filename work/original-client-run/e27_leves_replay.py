"""Offline replay for e27_leves_talk.py (E27 c5-sys-leves). Run: python -I -B -X utf8 e27_leves_replay.py
Uses only the client Talk request 766 as docs/original-client-event-packets.md section 3 describes it ({u64 target, u32 handler, u32 0}) and the
handler range of section 4. No socket, no client. The EventFlow replay runs only once the two event_flow.py hooks of
work/e27/lanes/c5-sys-leves/HOOKS.md are in place (otherwise it is reported as SKIP, not as a pass). Engineering checks only."""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e27_leves_talk as lv   # noqa: E402
import event_packets as ep   # noqa: E402

REPO = lv._repo()
passed = failed = skipped = 0


def check(name, cond):
    global passed, failed
    if cond:
        passed += 1
        print('PASS', name)
    else:
        failed += 1
        print('FAIL', name)


os.environ.pop(lv.SWITCH, None)
check('default off', not lv.on())
os.environ[lv.SWITCH] = '0'
check('only literal 1 enables', not lv.on())
os.environ.pop(lv.SWITCH, None)

with open(os.path.join(REPO, 'docs', 'original-client-event-packets.md'), encoding='utf-8') as f:
    doc_text = f.read()
check('packet doc describes 766 layout', '| 766 | Talk / start request | 16 | u64 target, u32 handler, u32 0 |' in doc_text)
check('packet doc lists the GuildleveAssignment range', '| 0x06 | GuildleveAssignment | 393216..393252 |' in doc_text)

# 蒂爾尼 (ENpcBase 1000105, client-placed in 148) talked to: ENpc target = base id with object type 1 (doc section 4, fallback form)
TARGET = 1000105 | (1 << 32)
HANDLER = 393217
payload = struct.pack('<QII', TARGET, HANDLER, 0)
d = ep.decode_client(766, payload)
check('766 decodes target/handler', d and d['handler'] == HANDLER and d['object_id'] == 1000105 and d['object_type'] == 1)
check('handler kind GuildleveAssignment', ep.handler_kind(HANDLER) == 'GuildleveAssignment')

doc = lv.load()
desc = lv.describe(HANDLER, 1000105, doc)
check('levemete name verbatim from sheet', desc and desc['levemete'] == '蒂爾尼')
check('gate quest 65756 (GuildleveAssignment 393217 Quest[0])', desc and desc['gateQuests'] == [65756])
check('base carries the handler', desc and desc['baseMatchesHandler'])
check('battle leves listed for the handler', desc and desc['battleLeves'] > 0)
check('546 is a 蒂爾尼 leve', any(x['id'] == 546 and x['handler'] == HANDLER for x in doc['leves']))
check('non-leve handler ignored', lv.describe(0x10000 | 1, None, doc) is None)
check('mismatched base flagged', 'does not carry' in lv.talk_note(393223, 1000105, doc))
check('note never claims a window', 'OPEN' in lv.talk_note(HANDLER, 1000105, doc))

# ---- EventFlow replay (needs the HOOKS.md lines in event_flow.py)
with open(os.path.join(HERE, 'event_flow.py'), encoding='utf-8') as f:
    hooked = 'e27_leves_talk' in f.read()
if not hooked:
    skipped += 1
    print('SKIP EventFlow replay: event_flow.py hooks not applied')
else:
    import event_flow as F   # noqa: E402
    plans = F.QuestPlans.load(os.path.join(REPO, 'data/original-client/quests/playable.json'))

    table_path = os.path.join(REPO, 'data/original-client/npcs/148.json')

    def run(switch, target=TARGET):
        if switch:
            os.environ[lv.SWITCH] = '1'
        else:
            os.environ.pop(lv.SWITCH, None)
        flow = F.EventFlow(F.NpcTable.load(table_path), plans, F.QuestMirror())
        return flow.on_talk(target, HANDLER)

    off, on_ = run(False), run(True)
    check('replay: packets identical on/off', off.packets == on_.packets)
    check('replay: start + finish only', len(off.packets) == 2)
    check('replay: no rules op, no travel', off.rules == on_.rules == [] and off.travel == on_.travel == [])
    check('replay: note only when on', not any('E27 leves' in n for n in off.notes) and sum('E27 leves' in n for n in on_.notes) == 1)
    # live-measured ENpc target form: layout instance id | 1 << 32 (event_flow.NpcTable.resolve_target, E19)
    inst = next((n.get('instanceId') for n in F.NpcTable.load(table_path).npcs if n['enpcBaseId'] == 1000105 and n.get('instanceId')), None)
    if inst is None:
        skipped += 1
        print('SKIP instance-id target: 蒂爾尼 has no instanceId in 148.json')
    else:
        a, b = run(False, int(inst) | (1 << 32)), run(True, int(inst) | (1 << 32))
        check('replay (instance target): packets identical on/off', a.packets == b.packets and len(a.packets) == 2)
        check('replay (instance target): note names 蒂爾尼', any('E27 leves' in n and '蒂爾尼' in n for n in b.notes))
    # a broken data file must not keep the player locked: the finish is still sent
    saved = lv._DOC
    lv._DOC = {'assignments': None, 'levemetes': None, 'leves': None}
    try:
        broken = run(True)
    finally:
        lv._DOC = saved
    check('replay (broken data): start + finish still sent', broken.packets == off.packets)
    check('replay (broken data): error note only', any('note unavailable' in n for n in broken.notes))
    os.environ.pop(lv.SWITCH, None)

print('%d passed, %d failed, %d skipped' % (passed, failed, skipped))
sys.exit(1 if failed else 0)
