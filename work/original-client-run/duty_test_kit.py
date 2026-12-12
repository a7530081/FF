"""E26-duty: the shared fake bridge of test_duty_wire.py and test_duty_finder.py (not a test itself; no sockets, no client)."""
import argparse, os, struct, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import inventory_flow as flow  # noqa: E402
import bridge_front as bf  # noqa: E402
import zone_c as zc  # noqa: E402
import e3_exp as e3  # noqa: E402
import weather_front as wf  # noqa: E402

wf.clock = lambda: 1.7e9          # a fixed draw: two runs of one replay must log the same weather
ENV = ('OF_DUTY', 'OF_DUTY_WIRE', 'OF_DUTY_FINDER_STATES', 'OF_DUTY_FINDER_TIMEOUT_S', 'OF_DUTY_INTRO', 'OF_DUTY_TERMINATE', 'OF_DUTY_TERMINATE_AFTER_S',
       'OF_DUTY_BOUND', 'OF_DUTY_INITZONE_EXTRA', 'OF_DUTY_DIRECTOR', 'OF_FLIGHT', 'OF_DIVE', 'OF_PILLION', 'OF_WEATHER', 'OF_EVENTS', 'OF_NPC_SPAWN')
FINDER_CTX = 0x4446


def env(**kw):
    """Clear every switch these tests depend on, then set the given ones (OF_DUTY_INTRO=0: commence at FinishZoning, no 8 s timers; OF_DUTY_DIRECTOR=0: the Sastasha sequence draws a random colour)."""
    for k in ENV:
        os.environ.pop(k, None)
    os.environ['OF_DUTY_INTRO'] = '0'; os.environ['OF_DUTY_TERMINATE'] = 'none'; os.environ['OF_DUTY_DIRECTOR'] = '0'   # no random coral colour (duty_sastasha)
    for k, v in kw.items():
        if v is not None:
            os.environ[k] = v


class Conn:
    actor = 0x10000005

    def __init__(self):
        self.sent = []; self.stage = 'spawned'
        self.zs = argparse.Namespace(chara=dict(content_id=0x1122334455, world_id=21, hp=344, mp=10000, rot=0.0, level=24, class_id=7, pos=(0.0, 0.0, 0.0),
                                                name='Duty Wire', customize=bytes(26), voice=1))

    def ipc(self, name, payload, opcode=None, src=None):
        self.sent.append((name, opcode, bytes(payload)))


class Link:
    def __init__(self): self.msgs = []; self.conn = None
    def send(self, **m): self.msgs.append(m)


def bridge(territory=141):
    b = object.__new__(bf.BridgeConn)
    b.c = Conn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
    b.link = Link(); b.link.conn = b
    b.a = argparse.Namespace(char_class=7, territory=territory, weather=1, e3_party='none', e3_load=set(), e3_move=False)
    b.inv_pending = {}; b.inv_alloc = flow.CtxAllocator(); b.evflow = None; b.evmirror = None
    b.in_world = True; b.zoning = False; b.actors = {}; b.party_ids = []; b.player = 0x10000005
    b.pending = []; b.status_lists = {}; b.status_sent = {}; b.player_mp = 10000
    b.pos = (-113.49, 17.629, 329.058); b.rot = 0.0
    b.free = list(range(1, 200)); b.next_id = 0x40000100
    b.clear_party_rows = lambda: None
    b.send = lambda name, payload, src=None: b.c.sent.append((name, None, bytes(payload)))
    b.stop_ev = threading.Event(); b.threads = []
    return b


def ct(cmd, p1=0, p2=0, p3=0, p4=0):
    return struct.pack('<HxxIIII', cmd, p1, p2, p3, p4) + bytes(12)


def spawn(b):
    """What zone_c.burst_b does on the client's 866 (the bridge lock is NOT held there): PlayerSpawn from the server's spawn data, then the
    bridge's after_spawn. Only the lines of bridge_front.after_spawn that matter here are replayed: in_world / zoning and the E26-duty hook
    (the hook line itself is checked against the source in test_duty_wire.py)."""
    b.c.stage = 'spawned'
    b.c.ipc('PlayerSpawn', zc.p_player_spawn(b.c.zs.chara))
    b.in_world = True; b.zoning = False
    if bf.dwr is not None and b.__dict__.get('duty_init_pending') is not None:
        bf.dwr.after_spawn(b)


def director_of(pkt):
    """CommonSpawn +0x40 of a 664 B PlayerSpawn (packet offset 0x60)."""
    return struct.unpack_from('<I', pkt, 0x60)[0]


def spawns(b):
    return [p for n, o, p in b.c.sent if n == 'PlayerSpawn']


def acs(sent):
    return [struct.unpack_from('<HxxIIII', p, 0) for n, o, p in sent if n == 'ActorControlSelf']


def names(b, frm=0):
    return [x[0] for x in b.c.sent[frm:]]


def enter_msg(cfc=4, ctx=0, territory=1036):
    return {'type': 'duty-result', 'ctx': ctx, 'op': 'commence', 'accepted': True, 'reason': None, 'action': 'enter', 'cfc': cfc, 'instance': 1,
            'territory': territory, 'state': 'entered', 'x': 373.248, 'y': 46.7292, 'z': -225.0198, 'rot': 0, 'timeLimitMin': 90, 'party': []}


LEAVE = {'type': 'duty-result', 'ctx': 0, 'op': 'leave', 'accepted': True, 'action': 'return', 'cfc': 4, 'returnTerritory': 141,
         'x': -113.49, 'y': 17.629, 'z': 329.058, 'rot': 0, 'mode': 'alone'}
RETURN_ZONE = {'type': 'zone', 'territory': 141, 'x': -113.49, 'y': 17.629, 'z': 329.058, 'rot': 0.0}


def enter(b, msg=None, wait=3.0):
    """r_duty_result(enter) -> timer thread -> _duty_zone_in (real zone_change). Returns when that thread has finished its locked block."""
    done = threading.Event(); real = bf.BridgeConn._duty_zone_in
    def wrapped(z):
        try:
            real(b, z)
        finally:
            done.set()
    b._duty_zone_in = wrapped
    try:
        with b.lock:
            b.r_duty_result(dict(msg or enter_msg()))
        ok = done.wait(wait)
    finally:
        del b.__dict__['_duty_zone_in']
    return ok


def settle(b, seconds=0.05):
    time.sleep(seconds)
    with b.lock:
        pass
