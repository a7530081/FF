"""E26-hittiming test kit (no sockets, no client): a fake clock, a fake Timer and a recording bridge for bridge_front's HP / hit /
cast paths, plus the scripted OFF sequence whose packets, order, times and log lines are the off-state golden
(hit_timing_golden.py, recorded on the tree BEFORE any hit_timing hook was added to bridge_front.py).
Used by test_hit_timing.py. Engineering checks only: nothing here says anything about what the client shows."""
import os, sys, time, threading, argparse, heapq, itertools

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)

SWITCHES = ('OF_HIT_TMB', 'OF_HIT_TMB_CAP_S', 'OF_HIT_TMB_MIN_S', 'OF_HIT_RESULT', 'OF_MOB_CASTBAR', 'OF_MOB_CASTBAR_CUT_S')

PLAYER = 0x10000005
MOB = 0x40000010
MOB2 = 0x40000012
ALLY = 0x40000011


class Clock:
    now = 1000.0
    heap = []
    n = itertools.count()
    real_time = time.time
    real_timer = threading.Timer


def fake_time():
    return Clock.now


class FakeTimer:
    def __init__(self, interval, function, args=(), kwargs=None):
        self.due = Clock.now + max(0.0, float(interval)); self.fn = function; self.args = tuple(args or ()); self.kwargs = dict(kwargs or {})
        self.dead = False; self.daemon = True

    def start(self):
        heapq.heappush(Clock.heap, (self.due, next(Clock.n), self))

    def cancel(self):
        self.dead = True


def install():
    """Patch time.time and threading.Timer process-wide (bridge_front and hit_timing call both by module attribute)."""
    Clock.now = 1000.0; Clock.heap = []
    time.time = fake_time; threading.Timer = FakeTimer


def uninstall():
    time.time = Clock.real_time; threading.Timer = Clock.real_timer


def advance(dt):
    """Run every timer due within dt (in due order, at its own due time), then stand at now + dt."""
    target = Clock.now + dt
    while Clock.heap and Clock.heap[0][0] <= target + 1e-9:
        due, _, t = heapq.heappop(Clock.heap)
        if t.dead:
            continue
        Clock.now = max(Clock.now, due)
        t.fn(*t.args, **t.kwargs)
    Clock.now = target


class FakeC:
    """zone connection stand-in: records ipc(name, payload, opcode, src)."""
    def __init__(self, b):
        self.b = b
        self.zs = type('Z', (), {'chara': {'level': 30, 'class_id': 7, 'hp': 3000}, 'overrides': {}})()

    def ipc(self, name, payload, opcode=None, src=None):
        self.b.rec.append(('ipc', round(Clock.now - self.b.t0, 3), name, bytes(payload).hex(), src, opcode))


def bridge(bf):
    b = object.__new__(bf.BridgeConn)
    b.lock = threading.RLock(); b.rec = []; b.t0 = Clock.now
    b.logs = []

    def L(s):
        b.logs.append(s); b.rec.append(('log', round(Clock.now - b.t0, 3), s))
    b.L = L
    b.a = argparse.Namespace(char_class=7, territory=140, e3_effect_flags=0, bridge_player_utility='queue', bridge_effect_hold=0,
                             bridge_shot_trigger='', bridge_native_raise='off', bridge_native_player_death=0)
    b.in_world = True; b.zoning = False; b.player = PLAYER; b.rules_player = 'p1'; b.rot = 0.0; b.pos = (10.0, 0.0, 20.0)
    b.actors = {'m1': {'id': MOB, 'kind': 'enemy', 'hp': 1000, 'hp_max': 1000, 'name': 'mob', 'rid': 'm1', 'rot': 0.0, 'pos': (1.0, 0.0, 2.0), 'index': 3},
                'm2': {'id': MOB2, 'kind': 'enemy', 'hp': 1000, 'hp_max': 1000, 'name': 'mob2', 'rid': 'm2', 'rot': 0.0, 'pos': (4.0, 0.0, 2.0), 'index': 5},
                'a1': {'id': ALLY, 'kind': 'ally', 'hp': 900, 'hp_max': 900, 'mp': 5000, 'mp_max': 10000, 'name': 'ally', 'rid': 'a1', 'rot': 0.0,
                       'pos': (3.0, 0.0, 2.0), 'index': 4, 'job': 'GLA', 'level': 30}}
    b.hate = set(); b.party_ids = []; b.status_lists = {}; b.status_sent = {}; b.pending = []; b.global_seq = 100
    b.player_hp = 3000; b.player_hp_max = 3000; b.player_mp = 5000; b.player_mp_max = 10000
    b.qslot = None; b.client_cast_end = 0.0; b.seq0_sent = 0; b.seq_by_instance = {}; b.held = []
    b.player_cast = 'queue'; b.shot_last = 0.0; b.shot_count = 0; b.free = []; b.intent_targets = {}
    b.send = lambda name, payload, src=None: b.rec.append(('send', round(Clock.now - b.t0, 3), name, bytes(payload).hex(), src, None))
    b.c = FakeC(b)
    return b


def hp(rid, value, reason=None, inst=None, mp=0, hp_max=1000, mp_max=0):
    m = {'id': rid, 'hp': value, 'hpMax': hp_max, 'mp': mp, 'mpMax': mp_max}
    if reason:
        m['reason'] = reason; m['inst'] = inst
    return m


def off_script(bf, keep=None):
    """The scripted sequence of the off golden. Returns {scenario: [records]}; a record is
    (kind, t since scenario start, name-or-log, payload hex, src, opcode). NEVER edit a scenario after the golden is recorded:
    add a new one and re-record only on a tree without hooks (git stash is not available to agents; the recorded file is the proof)."""
    out = {}

    def run(name, fn):
        install(); b = bridge(bf); fn(b); advance(6.0); out[name] = [list(r) for r in b.rec]
        if keep is not None:
            keep.append(b)       # the bridges themselves (off-state proof: no hit_timing attribute appears on them)

    def s_player_hit(b):           # monster hit by the player's cast-time spell (client request seq 5): hp first, then effect
        b.r_hp(hp('m1', 700, 'effect', 'i1')); b.seq_by_instance['i1'] = 5
        b.r_effect({'source': 'p1', 'actionId': 141, 'target': 'm1', 'amount': 300, 'instance': 'i1'})
    run('player-hit-seq', s_player_hit)

    def s_player_instant(b):       # the player's instant weaponskill answering request seq 6
        b.r_hp(hp('m1', 880, 'effect', 'i1b')); b.seq_by_instance['i1b'] = 6
        b.r_effect({'source': 'p1', 'actionId': 9, 'target': 'm1', 'amount': 120, 'instance': 'i1b'})
    run('player-instant-seq', s_player_instant)

    def s_ally_hit(b):
        b.r_hp(hp('m1', 950, 'effect', 'i2'))
        b.r_effect({'source': 'a1', 'actionId': 9, 'target': 'm1', 'amount': 50, 'instance': 'i2'})
    run('ally-hit', s_ally_hit)

    def s_ally_long(b):            # an action with a long timeline (Rage of Halone 21) and one unknown to every table (60001)
        b.r_hp(hp('m1', 900, 'effect', 'i2b'))
        b.r_effect({'source': 'a1', 'actionId': 21, 'target': 'm1', 'amount': 100, 'instance': 'i2b'})
        advance(3.0)
        b.r_hp(hp('m1', 850, 'effect', 'i2c'))
        b.r_effect({'source': 'a1', 'actionId': 60001, 'target': 'm1', 'amount': 50, 'instance': 'i2c'})
    run('ally-long-and-unknown', s_ally_long)

    def s_enemy_hits_player(b):    # player as target: effect first, then hp
        b.r_effect({'source': 'm1', 'actionId': 0, 'target': 'p1', 'amount': 200, 'instance': 'i3'})
        b.r_hp(hp('p1', 2800, 'effect', 'i3', mp=4800, hp_max=3000, mp_max=10000))
    run('enemy-hits-player', s_enemy_hits_player)

    def s_enemy_hits_ally(b):
        b.r_hp(hp('a1', 800, 'effect', 'i3b', mp=4900, hp_max=900, mp_max=10000))
        b.r_effect({'source': 'm1', 'actionId': 872, 'target': 'a1', 'amount': 100, 'instance': 'i3b'})
    run('enemy-hits-ally', s_enemy_hits_ally)

    def s_lethal(b):               # a monster killed this diff has no hp message: effect, then death
        b.r_effect({'source': 'a1', 'actionId': 9, 'target': 'm1', 'amount': 999, 'instance': 'i4'})
        b.r_death({'id': 'm1', 'killer': 'a1'})
    run('lethal-no-hp', s_lethal)

    def s_lethal_hp(b):            # the same with an hp 0 message and a following plain hp
        b.r_hp(hp('m1', 0, 'effect', 'i5')); b.seq_by_instance['i5'] = 7
        b.r_effect({'source': 'p1', 'actionId': 144, 'target': 'm1', 'amount': 999, 'instance': 'i5'})
        b.r_death({'id': 'm1', 'killer': 'p1'})
    run('lethal-with-hp', s_lethal_hp)

    def s_auto_idle(b):
        b.r_hp(hp('m1', 900, 'effect', None))
        b.r_effect({'source': 'p1', 'actionId': 7, 'target': 'm1', 'amount': 100, 'auto': True, 'instance': None})
    run('auto-idle', s_auto_idle)

    def s_auto_busy(b):            # client casting: retried, then floating text only
        b.client_cast_end = Clock.now + 5
        b.r_hp(hp('m1', 900, 'effect', None))
        b.r_effect({'source': 'p1', 'actionId': 7, 'target': 'm1', 'amount': 100, 'auto': True, 'instance': None})
    run('auto-busy-text-only', s_auto_busy)

    def s_seq0_text(b):            # a rules action with no client request while a queued request is outstanding: text only
        b.qslot = {'sent': True, 'instance': 'q9'}
        b.r_hp(hp('m1', 600, 'effect', 'i6'))
        b.r_effect({'source': 'p1', 'actionId': 21, 'target': 'm1', 'amount': 400, 'instance': 'i6'})
    run('seq0-text-only', s_seq0_text)

    def s_dot(b):
        b.r_hp(hp('m1', 970, 'effect', 'x:dot:1'))
        b.r_effect({'source': 'p1', 'actionId': 144, 'target': 'm1', 'amount': 30, 'instance': 'x:dot:1'})
    run('dot-tick', s_dot)

    def s_plain(b):                # regen / reset hp without a hit: at once, for monster, ally and player
        b.r_hp(hp('m1', 1000))
        b.r_hp(hp('a1', 900, mp=5200, hp_max=900, mp_max=10000))
        b.r_hp(hp('p1', 3000, mp=5100, hp_max=3000, mp_max=10000))
    run('plain-hp', s_plain)

    def s_follow(b):               # a second hit and a plain hp behind a held one, two diffs, two attackers
        b.r_hp(hp('m1', 900, 'effect', 'i7'))
        b.r_effect({'source': 'a1', 'actionId': 21, 'target': 'm1', 'amount': 100, 'instance': 'i7'})
        advance(0.3)
        b.r_hp(hp('m1', 800, 'effect', 'i8')); b.seq_by_instance['i8'] = 9
        b.r_effect({'source': 'p1', 'actionId': 9, 'target': 'm1', 'amount': 100, 'instance': 'i8'})
        advance(0.1)
        b.r_hp(hp('m1', 810))
    run('two-diffs-and-follow', s_follow)

    def s_same_diff(b):            # two Effects on one target in one diff: the hp carries only the last instance
        b.r_hp(hp('m1', 600, 'effect', 'i10')); b.seq_by_instance['i9'] = 11
        b.r_effect({'source': 'p1', 'actionId': 141, 'target': 'm1', 'amount': 300, 'instance': 'i9'})
        b.r_effect({'source': 'a1', 'actionId': 9, 'target': 'm1', 'amount': 100, 'instance': 'i10'})
    run('same-diff-two-effects', s_same_diff)

    def s_heal(b):
        b.r_hp(hp('a1', 900, 'effect', 'i11', mp=5000, hp_max=900, mp_max=10000))
        b.r_effect({'source': 'a1', 'actionId': 120, 'target': 'a1', 'amount': 150, 'heal': True, 'instance': 'i11'})
    run('ally-heal', s_heal)

    def s_dead_player(b):          # hp for a natively dead player: no HP packet (pending raise / dead)
        b.player_native_dead = True; b.pending_raise = {'hp': 1}
        b.r_effect({'source': 'm1', 'actionId': 0, 'target': 'p1', 'amount': 100, 'instance': 'i12'})
        b.r_hp(hp('p1', 0, 'effect', 'i12', mp=5000, hp_max=3000, mp_max=10000))
    run('player-pending-raise', s_dead_player)

    def s_dead_player2(b):
        b.player_native_dead = True
        b.r_effect({'source': 'm1', 'actionId': 0, 'target': 'p1', 'amount': 100, 'instance': 'i13'})
        b.r_hp(hp('p1', 0, 'effect', 'i13', mp=5000, hp_max=3000, mp_max=10000))
    run('player-native-dead', s_dead_player2)

    def s_despawn(b):
        b.r_hp(hp('m1', 700, 'effect', 'i14'))
        b.r_effect({'source': 'a1', 'actionId': 9, 'target': 'm1', 'amount': 300, 'instance': 'i14'})
        advance(0.2)
        b.r_despawn({'id': 'm1'})
    run('despawn-while-held', s_despawn)

    def s_casts(b):                # enemy cast with and without a footprint, short enemy cast, ally cast, player ActorCast
        b.r_cast({'source': 'm1', 'actionId': 351, 'castSeconds': 3.0, 'target': 'p1', 'instance': 'c1', 'castPos': [1.0, 0.0, 2.0], 'rot': 1.25, 'shape': 'cone'})
        b.r_cast({'source': 'm1', 'actionId': 971, 'castSeconds': 1.0, 'target': 'p1', 'instance': 'c2'})
        b.r_cast({'source': 'm2', 'actionId': 351, 'castSeconds': 0.4, 'target': 'p1', 'instance': 'c3', 'castPos': [4.0, 0.0, 2.0], 'rot': 0.5, 'shape': 'circle'})
        b.r_cast({'source': 'm2', 'actionId': 60001, 'castSeconds': 2.5, 'target': 'p1', 'instance': 'c3b', 'castPos': [4.0, 0.0, 2.0], 'rot': 0.5, 'shape': 'circle'})
        b.r_cast({'source': 'a1', 'actionId': 141, 'castSeconds': 2.5, 'target': 'm1', 'instance': 'c4'})
        b.player_cast = 'actorcast'
        b.r_cast({'source': 'p1', 'actionId': 141, 'castSeconds': 2.5, 'target': 'm1', 'instance': 'c5'})
    run('casts', s_casts)

    uninstall()
    return out
