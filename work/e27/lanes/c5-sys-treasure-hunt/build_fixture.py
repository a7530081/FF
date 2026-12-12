"""c5-sys-treasure-hunt: writes the replay fixture (explicit expected values; packets built with the front module's encoders).
Usage: python -I -B -X utf8 build_fixture.py STAGE_DIR  (writes STAGE_DIR/work/original-client-run/e27_treasure_hunt_replay.json)."""
import json, os, struct, sys
STAGE = sys.argv[1]
sys.path.insert(0, os.path.join(STAGE, 'work', 'original-client-run'))
import e27_treasure_hunt_front as thf  # noqa: E402

def ar(typ, aid, seq=1, target=0xE0000000):
    b = bytearray(32); struct.pack_into('<BBxxIH', b, 0, 1, typ, aid, seq); struct.pack_into('<Q', b, 0x10, target); return b.hex()

S0 = (364.934, 6.7462, 60.0566)          # TreasureSpot (1,0) -> Level 4512071, territory 148
spot0 = {'sub': 0, 'level': 4512071, 'territory': 148}
spot44 = {'sub': 44, 'level': 4520586, 'territory': 155}
def res(ctx, op, acc, reason, log, params, phase, spot, **extra):
    r = {'type': 'th-result', 'ctx': ctx, 'op': op, 'accepted': acc, 'reason': reason, 'log': log, 'logParams': params}
    r.update(extra); r.update({'phase': phase, 'spot': spot, 'persisted': False}); return r
def dig(ctx, terr, pos, duty=False):
    return {'type': 'th-op', 'op': 'dig', 'ctx': ctx, 'territory': terr, 'x': pos[0], 'y': pos[1], 'z': pos[2], 'inDuty': duty}
def out(r):
    return None if r is None or r.get('log') is None else thf.system_log(r['log'], r['logParams'])[1].hex()
ON = {'OF_TREASURE_HUNT': '1'}
cases = []
def case(name, toHost, fromHost, client=None, bridge=None, env=ON, **kw):
    c = {'name': name, 'env': env}
    c.update(kw)
    c.update({'client': client, 'bridge': bridge, 'toHost': toHost, 'fromHost': fromHost, 'clientOut': out(fromHost)})
    cases.append(c)
B = lambda terr, pos: {'territory': terr, 'pos': list(pos), 'inDuty': False}
case('dig before quest 66747 浪漫的寶藏獵人 is complete', dig(1, 148, S0), res(1, 'dig', False, 'not-unlocked', None, [], 'none', None),
     client={'opcode': 473, 'payloadHex': ar(1, 1695)}, bridge=B(148, S0), setQuests=[])
case('dig with no 寶物地圖 (LogMessage 3760)', dig(2, 148, S0), res(2, 'dig', False, 'no-map', 3760, [], 'none', None),
     client={'opcode': 473, 'payloadHex': ar(1, 1695, 2)}, bridge=B(148, S0), setQuests=[66747])
case('rules decipher inside a duty (3788)', {'op': 'decipher', 'ctx': 3, 'item': 6688, 'inDuty': True}, res(3, 'decipher', False, 'in-duty', 3788, [], 'none', None))
case('rules decipher 陳舊的地圖G1 -> 寶物地圖G1, spot draw 0 (3750)', {'op': 'decipher', 'ctx': 4, 'item': 6688, 'inDuty': False},
     res(4, 'decipher', True, 'deciphered', 3750, [6688, 2001087], 'map', spot0, keyItem=2001087))
case('second decipher while holding one (3767, HowToPage 1421)', {'op': 'decipher', 'ctx': 5, 'item': 6688},
     res(5, 'decipher', False, 'already-held', 3767, [2001087], 'map', spot0))
case('dig in territory 152 via GeneralAction 20 (3751)', dig(6, 152, S0), res(6, 'dig', False, 'not-here', 3751, [0], 'map', spot0),
     client={'opcode': 473, 'payloadHex': ar(5, 20, 3)}, bridge=B(152, S0))
case('dig 40 m away in 148 (3751)', dig(7, 148, (404.934, 6.7462, 60.0566)), res(7, 'dig', False, 'not-here', 3751, [0], 'map', spot0, distance=40),
     client={'opcode': 473, 'payloadHex': ar(1, 1695, 4)}, bridge=B(148, (404.934, 6.7462, 60.0566)))
case('dig 20 m away in 148: found (3759, HowToPage 1431)', dig(8, 148, (376.934, 6.7462, 76.0566)),
     res(8, 'dig', True, 'found', 3759, [0], 'found', spot0, distance=20, chest='open'),
     client={'opcode': 473, 'payloadHex': ar(1, 1695, 5)}, bridge=B(148, (376.934, 6.7462, 76.0566)))
case('dig again after the find (3761)', dig(9, 148, S0), res(9, 'dig', False, 'already-found', 3761, [0], 'found', spot0),
     client={'opcode': 473, 'payloadHex': ar(1, 1695, 6)}, bridge=B(148, S0))
case('rules abandon the 寶物地圖 (HowToPage 1421)', {'op': 'abandon', 'ctx': 10}, res(10, 'abandon', True, 'abandoned', None, [], 'none', None))
case('dig after abandon (3760)', dig(11, 148, S0), res(11, 'dig', False, 'no-map', 3760, [], 'none', None),
     client={'opcode': 473, 'payloadHex': ar(1, 1695, 7)}, bridge=B(148, S0))
case('rules decipher the last map, spot draw 44 (territory 155)', {'op': 'decipher', 'ctx': 12, 'item': 6688},
     res(12, 'decipher', True, 'deciphered', 3750, [6688, 2001087], 'map', spot44, keyItem=2001087))
case('rules abandon again', {'op': 'abandon', 'ctx': 13}, res(13, 'abandon', True, 'abandoned', None, [], 'none', None))
case('rules decipher with an empty bag (3758)', {'op': 'decipher', 'ctx': 14, 'item': 6688}, res(14, 'decipher', False, 'no-map', 3758, [], 'none', None))
case('rules decipher of another item id (3758)', {'op': 'decipher', 'ctx': 15, 'item': 6689}, res(15, 'decipher', False, 'no-map', 3758, [], 'none', None))
case('state', {'op': 'state', 'ctx': 16}, res(16, 'state', True, None, None, [], 'none', None))
case('unknown op', {'op': 'portal', 'ctx': 17}, {'type': 'th-result', 'ctx': 17, 'op': 'portal', 'accepted': False, 'reason': 'unknown-op', 'log': None, 'logParams': []})
case('client 解讀 473 type 1 id 1694: logged, not sent', None, None, client={'opcode': 473, 'payloadHex': ar(1, 1694, 8)}, bridge=B(148, S0))
case('Sprint 473 type 1 id 3: not ours', None, None, client={'opcode': 473, 'payloadHex': ar(1, 3, 9)}, bridge=B(148, S0))
case('switch off: dig not sent', None, None, client={'opcode': 473, 'payloadHex': ar(1, 1695, 10)}, bridge=B(148, S0), env={})
doc = {
    'schema': 'e27-treasure-hunt-replay/1',
    'status': 'engineering fixture; nothing here was sent to or seen in the client',
    'sources': {
        'actionRequest473': 'docs/original-client-travel-packets.md table row 473 (MEASURED builder 0xa709c0); type 1 = Action, type 5 = GeneralAction (type 5 INFERRED, travel doc item 5)',
        'systemLog488': 'docs/original-client-inventory-packets.md 2.1 and summary 6 (MEASURED layout; on-screen text INFERRED)',
        'data': 'data/original-client/e27-sys-treasure-hunt/treasure-g1.json (TC sheets; see its sources block)',
        'logParams': 'LogMessage 3751/3759/3761 hold If(IntegerParameter(1) == 0) 寶箱 else 傳送魔紋 (bytes in treasure-g1.json textHex; macro reading INFERRED) -> param 0; 3750 = Item(IntegerParameter(1)), EventItem(IntegerParameter(2))',
        'positions': 'TEST values; spot (1,0) = Level 4512071 (364.934, 6.7462, 60.0566) territory 148',
        'targets': 'TEST value 0xE0000000 (no target)'
    },
    'hostSetup': {'completedQuests': [], 'bag': {'6688': 2}, 'spotDraws': [0, 44], 'bagAfter': {'6688': 0}},
    'cases': cases,
}
p = os.path.join(STAGE, 'work', 'original-client-run', 'e27_treasure_hunt_replay.json')
with open(p, 'w', encoding='utf-8', newline='\n') as f:
    f.write('{\n' + ',\n'.join('  %s: %s' % (json.dumps(k), json.dumps(v, ensure_ascii=False) if k != 'cases' else
        '[\n' + ',\n'.join('    ' + json.dumps(c, ensure_ascii=False) for c in v) + '\n  ]') for k, v in doc.items()) + '\n}\n')
print('wrote', p, len(cases), 'cases')
