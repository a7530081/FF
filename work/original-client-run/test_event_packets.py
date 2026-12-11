"""Self-test for event_packets.py (engineering check only: proves layouts match what
docs/original-client-event-packets.md says the TC handlers read/send, and that Kawari's sample bytes decode with
TC offsets. It does not prove the client accepts any sequence; that needs the owner session in the doc).

Run: ..\\original-client-study\\venv\\Scripts\\python.exe -I -B test_event_packets.py
Optional exe cross-checks run when capstone/pefile and the exe copy are present (read-only).
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import event_packets as ep  # noqa: E402

KAWARI = os.path.join(HERE, '..', 'world-evidence-pack', 'v2', 'research_completion', 'combat_stats', 'repositories',
                      'redstrate__Kawari', 'source', 'resources', 'data', 'tests', 'zone', 'server')
results = []


def check(name, cond, detail=''):
    results.append((name, bool(cond), detail))


# ---- handler ids
check('GilShop 262144 = handler_id', ep.handler_id('GilShop', 0) == 262144)
check('DefaultTalk 589824', ep.handler_id('DefaultTalk', 0) == 589824)
check('Quest 65685 SubWil000', ep.handler_id('Quest', 65685 & 0xFFFF) == 65685 and ep.handler_kind(65685) == 'Quest')
check('Aetheryte 2 -> 0x50002', ep.handler_id('Aetheryte', 2) == 0x50002)
check('E19 SwitchTalk 0x1F: 0x1f000b (雅雅凱, MEASURED live 766)', ep.handler_id('SwitchTalk', 0xB) == 0x1F000B and ep.handler_kind(0x1F000B) == 'SwitchTalk')
check('GameObjectId local ENpc type 1', ep.game_object_id(1000236, 1) == (1 << 32) | 1000236)

# ---- EventPlay family sizes and offsets
for cap, op, size in ep.EVENT_PLAY:
    o, p = ep.event_play(0x10000001, 0x40000, 10, [7] * cap, 0x2001)
    check('EventPlay %d params -> op %d %d B' % (cap, op, size), o == op and len(p) == size)
    check('EventPlay %d fits 0x1c+4n' % cap, size >= 0x1c + 4 * cap)
o, p = ep.event_play(0x10000001, 0x40001, 10, [1, 100], ep.shop_scene_flags())
d = ep.decode_event_play(p)
check('EventPlay round trip', d == dict(target=0x10000001, handler=0x40001, scene=10, flags=8193, params=[1, 100]))
check('EventPlay count @0x18', p[0x18] == 2 and struct.unpack_from('<I', p, 0x20)[0] == 100)

# ---- EventStart / Finish / Resume
o, p = ep.event_start(0x10000001, 0x90001, 1, 0, 0)
check('EventStart 721 24 B', o == 721 and len(p) == 24)
check('EventStart type@c', p[0xc] == 1 and struct.unpack_from('<I', p, 8)[0] == 0x90001)
o, p = ep.event_finish(0x90001, 1, 1, 0)
check('EventFinish 177 16 B handler@0 type@4 result@5 arg@8', o == 177 and len(p) == 16 and p[4] == 1 and p[5] == 1)
for cap, op, size in ep.EVENT_RESUME:
    o, p = ep.event_resume(0x40001, 10, 1, [0] * cap)
    check('Resume %d -> op %d %d B' % (cap, op, size), o == op and len(p) == size and p[7] == cap)

# ---- ObjectSpawn
o, p = ep.object_spawn(3, ep.OBJECT_KIND['EventObj'], 2000401, 0x40000001, (1.0, 2.0, 3.0), rotation=0x4000, layout_id=77, event_id=0x50002)
check('ObjectSpawn 786 64 B', o == 786 and len(p) == 64)
check('ObjectSpawn base@4 entity@8 layout@c', struct.unpack_from('<III', p, 4) == (2000401, 0x40000001, 77))
check('ObjectSpawn event@10 owner@14', struct.unpack_from('<II', p, 0x10) == (0x50002, ep.INVALID_ACTOR))
check('ObjectSpawn radius@1c rot@22 pos@34', struct.unpack_from('<f', p, 0x1c)[0] == 1.0
      and struct.unpack_from('<H', p, 0x22)[0] == 0x4000 and struct.unpack_from('<3f', p, 0x34) == (1.0, 2.0, 3.0))

# ---- client decoders
talk = struct.pack('<QII', ep.game_object_id(1000236, 1), 0x90001, 0)
d = ep.decode_client(766, talk)
check('Talk 766 decode', d['handler'] == 0x90001 and d['object_id'] == 1000236 and d['object_type'] == 1)
for cap, op, size in ep.EVENT_RETURN:
    pl = ep.encode_client(op, (0x10095, 0, 1, [1] + [0] * (cap - 1)))
    d = ep.decode_client(op, pl)
    check('Return %d op %d %d B' % (cap, op, size), len(pl) == size and d['kind'] == 'return' and d['params'][0] == 1)
for cap, op, size in ep.EVENT_YIELD:
    pl = ep.encode_client(op, (0x40001, 10, 5, [1, 3, 2][:cap] + [0] * max(0, cap - 3)))
    d = ep.decode_client(op, pl)
    check('Yield %d op %d %d B' % (cap, op, size), len(pl) == size and d['kind'] == 'yield' and d['yield_id'] == 5)
pl = struct.pack('<IHB', 0x40001, 10, 2) + b'hello\0\0\0\0'
check('String yield 895', ep.decode_client(895, pl)['text'] == 'hello')
ct = struct.pack('<I4I', ep.TELEPORT_CMD, 8, 1, 0, 0) + bytes(12)
d = ep.decode_client(119, ct)
check('ClientTrigger 202 teleport decode', d == dict(kind='teleport', aetheryte=8, use_ticket=True, sub_index=0))

# ---- quests
e = ep.quest_entry(65685, 255, 0, 0, 0, 0, b'\x01')
check('quest entry id = row - 0x10000', struct.unpack_from('<H', e, 0)[0] == 149 and e[2] == 255 and e[0xa] == 1)
o, p = ep.quest_active_list([e])
check('QuestActiveList 398 480 B', o == 398 and len(p) == 480)
check('QuestActiveList decode', ep.decode_quest_active_list(p)[0]['quest'] == 65685)
o, p = ep.update_quest(4, e)
check('UpdateQuest 718 24 B slot@0 entry@4', o == 718 and len(p) == 24 and p[0] == 4 and p[4:20] == e)
o, p = ep.quest_complete_list([65685], [3])
check('QuestCompleteList 503 816 B', o == 503 and len(p) == 816)
check('complete bit MSB-first (149 -> byte 18 mask 0x04)', p[18] == 0x04 and ep.test_bit(p, 149))
check('marker bit at +751', p[751] == 0x10)
o, p = ep.quest_complete_flag(65685)
check('QuestCompleteFlag 419 8 B', o == 419 and len(p) == 8 and struct.unpack_from('<HBB', p, 0) == (149, 1, 1))
o, p = ep.quest_tracker([(1, 0)])
check('QuestTracker 820 24 B', o == 820 and len(p) == 24 and p[:2] == b'\x01\x00')

# ---- Kawari samples (REFERENCE bytes decoded with TC offsets)
for name, want in (('event_start.bin', dict(target=277124129, handler=0x130003, type=15, flags=0, arg=0xb6)),
                   ('event_start_invitational.bin', dict(target=276833873, handler=0x80036592, type=13, flags=1,
                                                         arg=8))):
    f = os.path.join(KAWARI, name)
    if os.path.exists(f):
        check('Kawari %s decodes' % name, ep.decode_event_start(open(f, 'rb').read()) == want)
f = os.path.join(KAWARI, 'event_play.bin')
if os.path.exists(f):
    b = open(f, 'rb').read()
    d = ep.decode_event_play(b)
    check('Kawari event_play.bin = 40 B, 1 param, target 277124129', len(b) == 40 and d['target'] == 277124129
          and d['handler'] == 0x130003 and d['params'] == [0])

# ---- optional exe cross-check (read-only)
EXE = os.path.join(HERE, 'game', 'ffxiv_dx11.exe')
try:
    import pefile  # noqa: F401
    import capstone  # noqa: F401
    have = os.path.exists(EXE)
except ImportError:
    have = False
if have:
    sys.path.insert(0, os.path.join(HERE, '..', 'original-client-study'))
    import e2_pe as pe
    txt = pe.fmt(pe.dis(0xb718ec, 0x30))
    check('exe Talk send 766 (0x2fe) at 0xb7190a, gated on type 1', 'mov dword ptr [rsp + 0x40], 0x2fe' in txt
          and 'cmp bpl, 1' in txt)
    txt = pe.fmt(pe.dis(0xa1c5a0, 0x16))
    check('exe Teleport ClientTrigger cmd 0xca at 0xa1c5ac', 'mov ecx, 0xca' in txt and 'call 0x140a6ed60' in txt)
    txt = pe.fmt(pe.dis(0xa6c6f0, 0x400))
    for v in [512] + [op for _, op, _ in ep.EVENT_RETURN]:
        check('exe return opcode %d in 0xa6c6f0' % v, ('mov dword ptr [rsp + 0x20], 0x%x' % v) in txt)
    txt = pe.fmt(pe.dis(0xa6cb30, 0x400))
    for v in [op for _, op, _ in ep.EVENT_YIELD]:
        check('exe yield opcode %d in 0xa6cb30' % v, ('mov dword ptr [rsp + 0x20], 0x%x' % v) in txt)
    txt = pe.fmt(pe.dis(0xb67ea0, 0x60))
    check('exe resume 0xb67ea0 tests/clears handler+0x90 mask 1', 'test al, 1' in txt and 'and al, 0xfe' in txt)
    txt = pe.fmt(pe.dis(0xb41e00, 0x40))
    check('exe yield wrapper 0xb41e00 sets mask 1', 'or byte ptr [rbx + 0x90], 1' in txt)
    txt = pe.fmt(pe.dis(0x808210, 0x200))
    check('exe EventPlay recorder sizes 0x120/0x220/0x418', all(s in txt for s in ('0x120', '0x220', '0x418')))
else:
    results.append(('exe cross-check skipped (pefile/capstone or exe missing)', True, ''))

ok = sum(1 for _, g, _ in results if g)
for n, g, dtl in results:
    print(('PASS ' if g else 'FAIL ') + n + (' ' + dtl if dtl else ''))
print('%d/%d' % (ok, len(results)))
sys.exit(0 if ok == len(results) else 1)
