"""E21 mount actions: data invariants of data/original-client/mounts/mount-actions.json and the bridge handler (_mount_action) on a stub.
Run: python -B test_mount_actions.py (engineering check only; the client request shape of a mount-hotbar press is INFERRED)."""
import json, os, sys, time, types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bridge_front as bf  # noqa: E402
import e3_exp as e3  # noqa: E402  (same module bridge_front imports as e3)

fails = 0


def check(name, ok, info=''):
    global fails
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else ' ' + str(info)))
    fails += 0 if ok else 1


d = json.load(open(os.path.join(HERE, '..', '..', 'data', 'original-client', 'mounts', 'mount-actions.json'), encoding='utf-8'))
m = {x['id']: x for x in d['mounts']}
check('324 named mounts', len(d['mounts']) == 324, len(d['mounts']))
withact = [x for x in d['mounts'] if x.get('actions')]
check('60 named mounts with actions', len(withact) == 60, len(withact))
# most are ActionCategory 12 坐騎; Mount 103/128 (魔導 armour variants) list category 4 rows and 147/149 category 8 (TC data as is)
check('every mount action has a TC name; categories 12/4/8 only', all(a['name'] and a['actionCategory'] in (12, 4, 8) for x in withact for a in x['actions']))
check('starter chocobo Mount 1 from quests 66236-66238 (item 6001)', 1 in m and sum(1 for s in m[1]['sources'] if s['source'] == 'quest') >= 3)
check('multi-seat 233 has 8 seats', m[233]['extraSeats'] == 7)
check('store mount 4 lists action 2437', [a['id'] for a in m[4]['actions']] == [2437])

# handler on a stub bridge
sent, logs, acs = [], [], []
stub = types.SimpleNamespace(__dict__={})
stub.L = logs.append
stub.lock = __import__('threading').Lock()
stub.global_seq = 0; stub.player = 0x10000001; stub.rot = 0.0; stub.pos = (0, 0, 0)
stub.send = lambda name, payload, src=None: sent.append(name)
stub.c = types.SimpleNamespace(ipc=lambda name, payload: acs.append(name))
for n in ('_mount_action_table', '_mount_action'):
    setattr(stub, n, types.MethodType(getattr(bf.BridgeConn, n), stub))
os.environ.pop('OF_MOUNT_ACTIONS', None)
dd = lambda a: dict(kind='target', type=1, action=a, seq=5, target=stub.player)
stub.ride_mount = 4
check('a mount action is taken out of the combat path', stub._mount_action(e3.C_ACTION, b'', dd(2437)) is True)
check('Effect sent for 2437 on mount 4', sent == ['Effect'], sent)
check('second press inside the 2.5 s recast refused with ACS 700', stub._mount_action(e3.C_ACTION, b'', dd(2437)) and acs == ['ActorControlSelf'], acs)
check('action of another mount refused on mount 4', stub._mount_action(e3.C_ACTION, b'', dd(2434)) and len(acs) == 2)
check('a non-mount action (Blizzard 142) is not taken', stub._mount_action(e3.C_ACTION, b'', dd(142)) is False)
os.environ['OF_MOUNT_ACTIONS'] = '0'
check('OF_MOUNT_ACTIONS=0 turns it off', stub._mount_action(e3.C_ACTION, b'', dd(2437)) is False)
os.environ.pop('OF_MOUNT_ACTIONS', None)
print('%d failed' % fails if fails else 'ALL PASS')
sys.exit(1 if fails else 0)
