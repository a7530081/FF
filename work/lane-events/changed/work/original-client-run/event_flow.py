"""Event flow for the TC 7.3 client: NPC/EObj spawn batches and Talk -> EventStart/EventPlay/EventFinish state machines.

Pure functions and small state objects only: no sockets, no files except the explicit loaders. Packet builders are the ones of
event_packets.py, inventory_packets.py and e3_exp.py (not duplicated). Every function returns `Step` objects whose packets are
(name, opcode, payload) tuples ready for `zone_c.ZoneConn.ipc(name, payload, opcode=opcode)`, and rules-host messages (JSON dicts) for the
Link. Layouts and evidence labels: docs/original-client-event-packets.md. ENGINEERING CHECK ONLY: nothing here was accepted by the client.

Invariant (tested): every EventStart (721) the flow sends is closed by exactly one EventFinish (177) that echoes handler, type and arg,
whatever happens in between (decline, unknown handler, rules refusal, unexpected scene return, release_all()).

Tiers: MEASURED = TC exe/sheet; REFERENCE = Kawari/Sapphire emulators (never "official"); INFERRED = deduced; implementation_choice = no source.
"""
import json
import os
import sys
import itertools
from dataclasses import dataclass, field

HERE = os.path.dirname(os.path.abspath(__file__))


def _bootstrap():
    """Find the directory with event_packets.py (same directory in the live tree; the live tree when this file sits in a lane copy)."""
    cands = [HERE]
    d = HERE
    for _ in range(7):
        cands.append(os.path.join(d, 'work', 'original-client-run'))
        cands.append(os.path.join(d, 'work', 'lane-items', 'changed', 'work', 'original-client-run'))   # inventory_flow.py before the items lane lands
        d = os.path.dirname(d)
    for c in cands:
        if os.path.isdir(c) and c not in sys.path and any(os.path.exists(os.path.join(c, f)) for f in ('event_packets.py', 'inventory_flow.py')):
            sys.path.append(c)


_bootstrap()
import event_packets as ep   # noqa: E402
import inventory_packets as ip   # noqa: E402
import e3_exp as e3   # noqa: E402  (stdlib only, no import side effects)
try:
    import inventory_flow as inv_flow   # noqa: E402  (work/lane-items; optional until that lane is applied)
except ImportError:   # pragma: no cover
    inv_flow = None

# ---------------------------------------------------------------- constants
INVALID = ep.INVALID_ACTOR
EV_TALK = ep.EVENT_TYPE['Talk']
SCENE_FLAG_SHOP = ep.shop_scene_flags()            # 0x2001 (REFERENCE Kawari)
SCENE_FLAG_MENU = ep.SCENE_FLAGS['HIDE_HOTBAR']    # 0x2000, aetheryte menu (REFERENCE)
FINISH_RESULT = 1                                  # EventFinish result byte: doc 6a uses 1; its meaning is open (U4)
NPC_KIND = ep.OBJECT_KIND['EventNpc']              # 3
UI8_VARS = ['UI8AL', 'UI8AH', 'UI8BL', 'UI8BH', 'UI8CL', 'UI8CH', 'UI8DL', 'UI8DH', 'UI8EL', 'UI8EH', 'UI8FL', 'UI8FH']
SHOP_SCENES = (0, 10)          # REFERENCE Kawari: greeting scene 0 then the shop window scene 10 (owner check 3 settles it)
SCENE_UNSAFE_KINDS = {'CustomTalk', 'SwitchTalk', 'Story', 'TripleTriad', 'TopicSelect', 'PreHandler', 'GuildleveAssignment',
                      'CraftLeve', 'GCShop', 'SpecialShop', 'ChocoboTaxiStand', 'Warp'}


def pk(name, op_payload):
    op, payload = op_payload
    return (name, op, payload)


# ---------------------------------------------------------------- quest variable bytes
def quest_vars(counters):
    """{'UI8AL': 2, 'UI8BH': 1} -> 6 bytes. Twelve 4-bit counters packed low nibble first (REFERENCE Sapphire Common.h QuestData.b; TC entry bytes
    +0xa..+0xf; consistent with the TC Lua counters whose maximum is 3). An unknown name or a value above 15 raises (never silently dropped)."""
    out = bytearray(6)
    for name, value in counters.items():
        if name not in UI8_VARS:
            raise ValueError('unmapped quest variable %r' % name)
        if not 0 <= int(value) <= 15:
            raise ValueError('quest counter %s=%r does not fit a nibble' % (name, value))
        i = UI8_VARS.index(name)
        out[i // 2] |= (int(value) & 0xF) << (4 * (i % 2))
    return bytes(out)


def entry_from_msg(e):
    """Rules `entry` {slot, quest, seq, flags, acceptJob, vars: [6 ints] or {name: n}, markers} -> (slot, 16-byte QuestWork entry)."""
    v = e.get('vars') or []
    vb = quest_vars(v) if isinstance(v, dict) else bytes(int(x) & 0xFF for x in v)[:6]
    return int(e['slot']), ep.quest_entry(int(e['quest']), int(e['seq']), int(e.get('flags', 0)), int(e.get('acceptJob', 0)),
                                          int(e.get('markerA', 0)), int(e.get('markerB', 0)), vb)


# ---------------------------------------------------------------- data
def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


class QuestPlans:
    """data/original-client/quests/playable.json (work/lane-events/tools/build_playable.py)."""

    def __init__(self, doc):
        self.doc = doc
        self.quests = {q['questId']: q for q in doc['quests']}
        self.aliases = {int(k): set(v) for k, v in doc.get('aliases', {}).items()}

    @classmethod
    def load(cls, path):
        return cls(load_json(path))

    def get(self, qid):
        return self.quests.get(qid)

    def step(self, qid, seq):
        for s in self.quests[qid]['steps']:
            if s['seq'] == seq:
                return s
        return None

    def next_seq(self, qid, seq):
        seqs = [s['seq'] for s in self.quests[qid]['steps']]
        i = seqs.index(seq)
        return seqs[i + 1] if i + 1 < len(seqs) else None


class QuestMirror:
    """The front's copy of the rules host's quest log (the rules host is the authority; this is only what is needed to choose a flow and
    to build login packets)."""

    def __init__(self):
        self.active = {}      # quest id -> dict(slot, seq, flags, acceptJob, vars(list of 6), markerA, markerB)
        self.completed = set()
        self.attuned = set()
        self.level = 1
        self.job_id = 0

    def apply_sync(self, m):
        self.active.clear()
        for e in m.get('active', []):
            self.apply_entry(e)
        self.completed = {int(x) for x in m.get('completed', [])}
        self.attuned = {int(x) for x in m.get('attuned', [])}
        self.level = int(m.get('level', self.level))
        self.job_id = int(m.get('jobId', self.job_id))

    def apply_entry(self, e):
        q = int(e['quest'])
        if q == 0:
            return
        self.active[q] = dict(slot=int(e['slot']), seq=int(e['seq']), flags=int(e.get('flags', 0)), acceptJob=int(e.get('acceptJob', 0)),
                              vars=list(e.get('vars') if not isinstance(e.get('vars'), dict) else quest_vars(e['vars'])) or [0] * 6,
                              markerA=int(e.get('markerA', 0)), markerB=int(e.get('markerB', 0)))

    def clear(self, qid):
        self.active.pop(qid, None)

    def tracker(self):
        return [(1, e['slot']) for e in sorted(self.active.values(), key=lambda x: x['slot'])[:10]]

    def login_packets(self):
        """398 active list, 503 complete bitmask, 820 tracker (doc 0.6). Entries come from the stored mirror, not from a fresh rules answer."""
        entries = [None] * ep.QUEST_SLOTS
        for qid, e in self.active.items():
            entries[e['slot']] = ep.quest_entry(qid, e['seq'], e['flags'], e['acceptJob'], e['markerA'], e['markerB'], bytes(e['vars']))
        body = bytearray(16 * ep.QUEST_SLOTS)
        for i, x in enumerate(entries):
            if x is not None:
                body[16 * i:16 * i + 16] = x
        out = [('QuestActiveList', ep.QUEST_ACTIVE_LIST, bytes(body)),
               pk('QuestCompleteList', ep.quest_complete_list(sorted(self.completed))),
               pk('QuestTracker', ep.quest_tracker(self.tracker()))]
        return out


class NpcTable:
    """Per-territory placement data (data/original-client/npcs/<territory>.json) plus the actors this connection has spawned."""

    def __init__(self, doc):
        self.doc = doc
        self.territory = doc['territory']
        self.npcs = doc['npcs']
        self.by_base = {}
        for n in self.npcs:
            self.by_base.setdefault(n['enpcBaseId'], []).append(n)
        self.spawned = {}        # entity id -> ('npc'|'aetheryte'|'eobj', entry)
        self.entity_of = {}      # (kind, instanceId) -> entity id

    @classmethod
    def load(cls, path):
        return cls(load_json(path))

    def visible(self, mirror, plans=None, decor=False):
        """Entries to spawn now. standing: always; decor: only when asked; quest-gated: while one of the entry's quests is available, active
        or ready to be reported (implementation_choice; the raw layer-set ids are not interpreted)."""
        out = []
        for n in self.npcs:
            p = n['spawn']['policy']
            if p == 'standing' or (p == 'decor' and decor):
                out.append(n)
            elif p == 'quest-gated':
                qs = n['spawn']['questIds']
                if any(q in mirror.active or (q not in mirror.completed and plans is not None and plans.get(q) is not None and _available(plans, mirror, q))
                       for q in qs):
                    out.append(n)
        return out

    def resolve_target(self, target):
        """766 target u64 -> (kind, entry) for an actor this connection spawned (entity id, type 0) or a client-placed ENpc (base id, type 1)."""
        oid, typ = target & 0xFFFFFFFF, (target >> 32) & 0xFF
        if oid in self.spawned:
            return self.spawned[oid]
        if typ == 1 and oid in self.by_base:
            return ('npc', self.by_base[oid][0])
        return None


def _available(plans, mirror, qid):
    q = plans.get(qid)
    if q is None or qid in mirror.completed or qid in mirror.active:
        return False
    if mirror.level < q['level']:
        return False
    prev = q['requirements']['previous']
    if not prev:
        return True
    ok = [bool(({p} | plans.aliases.get(p, set())) & mirror.completed) for p in prev]
    return any(ok) if q['requirements']['previousJoin'] == 'any' else all(ok)


class SimpleAlloc:
    """Spawn index + entity id source for tests. The live front passes an object with the same `take()` backed by BridgeConn.free / next_id."""

    def __init__(self, first_index=1, first_id=0x41000001, max_index=99):
        self.index = first_index
        self.next_id = first_id
        self.max_index = max_index

    def take(self):
        if self.index > self.max_index:
            return None
        i, a = self.index, self.next_id
        self.index += 1
        self.next_id += 1
        return i, a


# ---------------------------------------------------------------- (a) spawn batch
def npc_spawn_payload(entry, index, actor_id, kind=NPC_KIND, event_id=0):
    """NpcSpawn 656 B through e3_exp.p_npc_spawn (not duplicated) + the ENpc fields the BNpc path does not set. Kind 3 acceptance is unmeasured (U2)."""
    ap = entry.get('appearance') or {}
    human = ap.get('modelKind') == 'human'
    pos = tuple(entry['position'])
    payload = bytearray(e3.p_npc_spawn(actor_id, index, kind, 0, pos, entry['yaw'], entry['name'], 0, 1, class_job=0,
                                       model_chara=0 if human else int(ap.get('modelCharaId') or 0), bnpc_base=entry['enpcBaseId'],
                                       bnpc_name=entry['enpcBaseId'], battalion=0, aggression=0, customize=ap.get('customize26') if human else None))
    common = memoryview(payload)[0x10:0x10 + 626]
    # main/off hand u64 at common +0x10/+0x18 and 10 gear u32 at +0x1fc: same offsets as bridge_front.dress (MEASURED there)
    import struct
    struct.pack_into('<QQ', common, 0x10, int(ap.get('main') or 0), int(ap.get('off') or 0))
    for i, g in enumerate((ap.get('gear10') or [0] * 10)[:10]):
        struct.pack_into('<I', common, 0x1fc + 4 * i, int(g))
    if event_id:
        struct.pack_into('<I', common, 0x40, event_id)    # ClientStructs names common +0x40 EventId (REFERENCE); written only when asked
    return bytes(payload)


def primary_handler(entry):
    """The handler the NPC's spawn would carry as event id when OF_ENPC_EVENTID is on: first non-quest service handler, else first handler."""
    hs = entry['handlers']
    for h in hs:
        if h['kind'] in ('GilShop', 'SpecialShop', 'Warp', 'DefaultTalk', 'CustomTalk', 'SwitchTalk'):
            return h['handlerId']
    return hs[0]['handlerId'] if hs else 0


@dataclass
class SpawnResult:
    packets: list = field(default_factory=list)
    spawned: list = field(default_factory=list)      # (kind, entity id, entry)
    skipped: list = field(default_factory=list)      # (kind, reason, entry)


def spawn_batch(table, mirror, alloc, *, plans=None, budget=60, origin=None, include_npcs=True, include_aetherytes=False, include_eobjs=False,
                suppress_base=(), suppress_aetheryte=(), suppress_eobj=(), decor=False, enpc_event_id=False, radius=None):
    """NPC / aetheryte / EObj spawn packets for one territory. `budget` caps the NpcSpawn count (the front's spawn indices are shared with
    monsters and allies; indices >= 100 may not render). `origin` (x, z) sorts nearest first and `radius` (metres, optional) drops far ones.
    Aetherytes and EObjs are OFF by default: the live round showed the client already shows the aetheryte (client-placed, U1);
    `suppress_*` lists ids the client is known to place itself. Entries the same instance already spawned are skipped (no duplicates)."""
    res = SpawnResult()
    if include_npcs:
        cand = [n for n in table.visible(mirror, plans, decor) if n['enpcBaseId'] not in suppress_base
                and ('npc', n['instanceId']) not in table.entity_of]
        if origin is not None:
            cand.sort(key=lambda n: (n['position'][0] - origin[0]) ** 2 + (n['position'][2] - origin[1]) ** 2)
            if radius:
                cand = [n for n in cand if ((n['position'][0] - origin[0]) ** 2 + (n['position'][2] - origin[1]) ** 2) <= radius * radius]
        for n in cand:
            if budget <= 0:
                res.skipped.append(('npc', 'budget', n))
                continue
            got = alloc.take()
            if got is None:
                res.skipped.append(('npc', 'no spawn index', n))
                continue
            idx, aid = got
            budget -= 1
            res.packets.append(('NpcSpawn', e3.E3_OPS['NpcSpawn'][0],
                                npc_spawn_payload(n, idx, aid, event_id=primary_handler(n) if enpc_event_id else 0)))
            table.spawned[aid] = ('npc', n)
            table.entity_of[('npc', n['instanceId'])] = aid
            res.spawned.append(('npc', aid, n))
    if include_aetherytes:
        for a in table.doc['aetherytes']:
            if a['aetheryteId'] in suppress_aetheryte or ('aetheryte', a['instanceId']) in table.entity_of:
                continue
            got = alloc.take()
            if got is None:
                res.skipped.append(('aetheryte', 'no spawn index', a))
                continue
            idx, aid = got
            res.packets.append(pk('ObjectSpawn', ep.object_spawn(idx, ep.OBJECT_KIND['Aetheryte'], a['aetheryteId'], aid, a['position'],
                                                                 rotation=_rot16(a['yaw']), layout_id=a['instanceId'], event_id=a['handlerId'])))
            table.spawned[aid] = ('aetheryte', a)
            table.entity_of[('aetheryte', a['instanceId'])] = aid
            res.spawned.append(('aetheryte', aid, a))
    if include_eobjs:
        for o in table.doc['eobjs']:
            if o['layerClass'] != 'base' or o['eobjBaseId'] in suppress_eobj or ('eobj', o['instanceId']) in table.entity_of or not o['questUses']:
                continue
            if not any(u['questId'] in mirror.active for u in o['questUses']):
                continue
            got = alloc.take()
            if got is None:
                res.skipped.append(('eobj', 'no spawn index', o))
                continue
            idx, aid = got
            q = next(u['questId'] for u in o['questUses'] if u['questId'] in mirror.active)
            res.packets.append(pk('ObjectSpawn', ep.object_spawn(idx, ep.OBJECT_KIND['EventObj'], o['eobjBaseId'], aid, o['position'],
                                                                 rotation=_rot16(o['yaw']), layout_id=o['instanceId'], event_id=q)))
            table.spawned[aid] = ('eobj', o)
            table.entity_of[('eobj', o['instanceId'])] = aid
            res.spawned.append(('eobj', aid, o))
    return res


def _rot16(yaw):
    return e3.quant_rot(yaw)


# ---------------------------------------------------------------- (b) event state machine
@dataclass
class Step:
    packets: list = field(default_factory=list)
    rules: list = field(default_factory=list)
    finished: list = field(default_factory=list)
    notes: list = field(default_factory=list)

    def extend(self, o):
        self.packets += o.packets
        self.rules += o.rules
        self.finished += o.finished
        self.notes += o.notes
        return self


class Session:
    def __init__(self, kind, handler, target, ev_type=EV_TALK, arg=0, **ctx):
        self.kind, self.handler, self.target, self.ev_type, self.arg = kind, handler, target, ev_type, arg
        self.scenes = []          # plan: dicts {scene, flags, params, offer, accepted, reward, completed, role}
        self.cur = None           # scene awaiting its return
        self.waiting = None       # 'return' | 'rules'
        self.ctx = ctx
        self.pending_ctx = None


class EventFlow:
    """One per zone connection. Feed it client events; it returns Steps."""

    def __init__(self, table, plans, mirror, shops=None, *, shop_scenes=SHOP_SCENES, shop_reply='play', talk_scene=0,
                 default_scene_kinds=('DefaultTalk',), attune_scene=None, aetheryte_dest=None, log=None):
        self.table, self.plans, self.mirror, self.shops = table, plans, mirror, shops or {}
        self.shop_scenes, self.shop_reply, self.talk_scene = shop_scenes, shop_reply, talk_scene
        self.default_scene_kinds = default_scene_kinds
        self.attune_scene = attune_scene
        self.aetheryte_dest = aetheryte_dest or {}
        self.open = {}            # handler id -> Session
        self._ctx = itertools.count(1)
        self.log = log or (lambda s: None)

    # ---- plumbing
    def _start(self, s, step):
        step.packets.append(pk('EventStart', ep.event_start(s.target, s.handler, s.ev_type, 0, s.arg)))
        self.open[s.handler] = s

    def _finish(self, s, step, result=FINISH_RESULT):
        step.packets.append(pk('EventFinish', ep.event_finish(s.handler, s.ev_type, result, s.arg)))
        step.finished.append(s.handler)
        self.open.pop(s.handler, None)

    def _play_next(self, s, step):
        """Play the next planned scene (waiting for its return) or finish."""
        if not s.scenes:
            self._finish(s, step)
            return
        sc = s.scenes.pop(0)
        s.cur = sc
        s.waiting = 'return'
        step.packets.append(pk('EventPlay', ep.event_play(s.target, s.handler, sc['scene'], sc.get('params', ()), sc.get('flags', 0))))

    def _rules(self, s, step, msg):
        msg = dict(msg, ctx=next(self._ctx))
        s.waiting = 'rules'
        s.pending_ctx = msg['ctx']
        step.rules.append(msg)

    # ---- client events
    def on_talk(self, target, handler):
        """C->S 766 {target u64, handler u32}. Always answers with exactly one 721 and, eventually, one 177."""
        step = Step()
        if handler in self.open:   # a repeated start of an open event: close the old one first so the pair stays matched
            step.notes.append('talk on open handler %#x: previous session closed' % handler)
            self._finish(self.open[handler], step)
        kind = ep.handler_kind(handler)
        resolved = self.table.resolve_target(target)
        base = resolved[1].get('enpcBaseId') if resolved and resolved[0] == 'npc' else None
        s = Session(kind, handler, target)
        s.ctx['base'] = base
        self._start(s, step)
        route = {'Quest': self._route_Quest, 'GilShop': self._route_GilShop, 'Aetheryte': self._route_Aetheryte}.get(kind)
        if route is None and kind in self.default_scene_kinds:
            route = self._route_DefaultTalk
        if route is None:
            step.notes.append('%s handler %#x: scene numbers are not traced, started and finished without a scene' % (kind, handler))
            self._finish(s, step)
            return step
        try:
            route(s, step)
        except Exception as e:   # never leave the player locked
            step.notes.append('flow error %r: finished' % (e,))
            if handler in self.open:
                self._finish(s, step, result=0)
        return step

    def on_scene_return(self, handler, scene, status, params):
        """C->S EventReturn (710 family): the client finished `scene`. Shop requests may also arrive here (U3)."""
        step = Step()
        s = self.open.get(handler)
        if s is None:
            step.notes.append('return for handler %#x with no open session ignored' % handler)
            return step
        try:
            if s.waiting == 'rules':
                step.notes.append('return while waiting for the rules host ignored')
                return step
            if s.cur is None or scene != s.cur['scene']:
                step.notes.append('unexpected scene %s (expected %s): session aborted' % (scene, s.cur and s.cur['scene']))
                self._finish(s, step, result=0)
                return step
            cur, s.cur = s.cur, None
            self._on_return(s, step, cur, list(params))
        except Exception as e:
            step.notes.append('flow error %r: finished' % (e,))
            if handler in self.open:
                self._finish(s, step, result=0)
        return step

    def on_yield(self, handler, scene, yield_id, params):
        """C->S EventYield (147 family): a mid-scene request. Only the shop uses it here (REFERENCE Kawari)."""
        step = Step()
        s = self.open.get(handler)
        if s is None or s.kind != 'GilShop':
            step.notes.append('yield for handler %#x ignored' % handler)
            return step
        self._shop_request(s, step, params, via='yield')
        return step

    def on_rules(self, msg):
        """Rules host answers: quest-result, shop-result, aetheryte-result, quest-update (unsolicited)."""
        step = Step()
        t = msg.get('type')
        if t == 'quest-update':
            self._apply_quest_msg(msg, step)
            return step
        s = next((x for x in self.open.values() if x.pending_ctx == msg.get('ctx')), None)
        if t == 'quest-result':
            self._apply_quest_msg(msg, step)
        if s is None:
            step.notes.append('%s ctx %s matches no open session' % (t, msg.get('ctx')))
            return step
        s.pending_ctx = None
        try:
            if t == 'quest-result':
                if not msg.get('accepted'):
                    step.notes.append('quest %s refused: %s' % (msg.get('questId'), msg.get('reason')))
                    s.scenes = []
                self._play_next(s, step)
            elif t == 'shop-result':
                self._shop_result(s, step, msg)
            elif t == 'aetheryte-result':
                self._aetheryte_result(s, step, msg)
            else:
                step.notes.append('unknown rules message %s' % t)
                self._finish(s, step, result=0)
        except Exception as e:
            step.notes.append('flow error %r: finished' % (e,))
            if s.handler in self.open:
                self._finish(s, step, result=0)
        return step

    def release_all(self):
        """Zone change / disconnect: close every open event with its echo."""
        step = Step()
        for s in list(self.open.values()):
            self._finish(s, step, result=0)
        return step

    # ---- quest packets (718 / 419 / 820 / rewards)
    def _apply_quest_msg(self, msg, step):
        e = msg.get('entry')
        if msg.get('accepted', True) is False:
            return
        if e:
            slot, entry = entry_from_msg(e)
            step.packets.append(pk('UpdateQuest', ep.update_quest(slot, entry)))
            self.mirror.apply_entry(e)
        if msg.get('cleared'):
            q = int(msg['questId'])
            slot = self.mirror.active.get(q, {}).get('slot', msg.get('slot', 0))
            step.packets.append(pk('UpdateQuest', ep.update_quest(slot, bytes(16))))
            self.mirror.clear(q)
        if msg.get('completeFlag'):
            q = int(msg['questId'])
            step.packets.append(pk('QuestCompleteFlag', ep.quest_complete_flag(q, True, 1)))
            self.mirror.completed.add(q)
        rw = msg.get('reward') or {}
        if rw.get('loot'):
            if inv_flow is None:
                step.notes.append('reward loot not sent: inventory_flow (lane-items) is not applied')
            else:
                step.packets.extend(inv_flow.loot_packets_from(rw['loot']))
        if e or msg.get('cleared'):   # doc 6d order (REFERENCE Sapphire): 718 clear, 419, rewards, 820
            step.packets.append(pk('QuestTracker', ep.quest_tracker(msg.get('tracker') or self.mirror.tracker())))

    # ---- routes (one per handler kind)
    def _route_DefaultTalk(self, s, step):
        s.scenes = [dict(scene=self.talk_scene, flags=0, params=[])]
        self._play_next(s, step)

    def _route_Quest(self, s, step):
        qid, base = s.handler, s.ctx.get('base')
        plan = self.plans.get(qid)
        if plan is None:
            step.notes.append('quest %d has no plan (not in playable.json): started and finished' % qid)
            self._finish(s, step)
            return
        if qid in self.mirror.completed:
            step.notes.append('quest %d already completed' % qid)
            self._finish(s, step)
            return
        act = self.mirror.active.get(qid)
        if act is None:
            if not _available(self.plans, self.mirror, qid):
                step.notes.append('quest %d not available (level/prerequisites)' % qid)
                self._finish(s, step)
                return
            st = self.plans.step(qid, 0)
            s.ctx.update(mode='accept', quest=qid)
            s.scenes = [dict(scene=x['scene'], flags=0, params=[], offer=x['offer'], accepted=x['accepted']) for x in st['scenes']]
            if not s.scenes:
                step.notes.append('quest %d accept step has no scene' % qid)
                self._finish(s, step)
                return
            self._play_next(s, step)
            return
        st = self.plans.step(qid, act['seq'])
        who = {n['enpcBaseId'] for n in (st or {}).get('targetEnpc', [])}
        if st is None or base not in who or st['type'] not in ('talk', 'report'):
            step.notes.append('quest %d seq %d: nothing to do with NPC %s' % (qid, act['seq'], base))
            self._finish(s, step)
            return
        s.ctx.update(mode='report' if st['type'] == 'report' else 'talk', quest=qid, seq=act['seq'])
        s.scenes = [dict(scene=x['scene'], flags=0, params=[], reward=x['reward'], completed=x['completed']) for x in st['scenes']]
        if not s.scenes:
            step.notes.append('quest %d seq %d has no mapped scene' % (qid, act['seq']))
            self._finish(s, step)
            return
        self._play_next(s, step)

    def _on_return(self, s, step, cur, params):
        k = s.kind
        if k == 'Quest':
            mode = s.ctx['mode']
            if mode == 'accept':
                if cur.get('offer') or (not any(x.get('offer') for x in s.scenes) and cur.get('accepted')):
                    if params and params[0] == 1:
                        self._rules(s, step, dict(type='quest-op', op='accept', questId=s.ctx['quest'], npc=s.ctx['base']))
                        return
                    step.notes.append('offer declined (return %s)' % (params,))
                    s.scenes = []
                self._play_next(s, step)
            elif mode == 'talk':
                if s.scenes:
                    self._play_next(s, step)
                else:
                    self._rules(s, step, dict(type='quest-op', op='talk', questId=s.ctx['quest'], seq=s.ctx['seq'], npc=s.ctx['base']))
            elif mode == 'report':
                if cur.get('reward') or cur.get('completed'):
                    if params and params[0] == 1:
                        self._rules(s, step, dict(type='quest-op', op='complete', questId=s.ctx['quest'], npc=s.ctx['base'],
                                                  choice=params[1] if len(params) > 1 else 0))
                        return
                    step.notes.append('turn-in declined (return %s)' % (params,))
                    s.scenes = []
                self._play_next(s, step)
        elif k == 'GilShop':
            if cur['scene'] == self.shop_scenes[-1] and len(params) >= 3:
                self._shop_request(s, step, params, via='return')
            else:
                self._play_next(s, step)
        elif k == 'Aetheryte':
            self._play_next(s, step)
        else:
            self._play_next(s, step)

    # ---- shop (GilShop)
    def _route_GilShop(self, s, step):
        shop = self.shops.get(s.handler)
        if shop is None:
            step.notes.append('GilShop %d is not in shops.json: started and finished' % s.handler)
            self._finish(s, step)
            return
        s.ctx['shop'] = shop
        s.scenes = [dict(scene=sc, flags=SCENE_FLAG_SHOP if sc == self.shop_scenes[-1] else 0, params=[0] if sc == self.shop_scenes[-1] else [])
                    for sc in self.shop_scenes]
        self._play_next(s, step)

    def _shop_request(self, s, step, params, via):
        """[mode, index, qty]: mode 1 buy, 2 sell (REFERENCE Kawari; the client's ExecuteBuy builds [1, index, count], MEASURED). Index: buy = position
        in the shop's item list (GilShopItem subrow, INFERRED); sell = flattened bag slot (INFERRED). Carrier family is U3."""
        mode, index, qty = (list(params) + [0, 0, 0])[:3]
        shop = s.ctx.get('shop')
        if mode == ep.SHOP_MODE_BUY and shop and 0 <= index < len(shop['items']) and qty >= 1:
            it = shop['items'][index]
            self._rules(s, step, dict(type='shop-op', op='buy', shopId=s.handler, index=index, item=it['item'], qty=qty, via=via))
        elif mode == ep.SHOP_MODE_SELL and qty >= 1:
            self._rules(s, step, dict(type='shop-op', op='sell', shopId=s.handler, index=index, qty=qty, via=via))
        else:
            step.notes.append('shop request %s not understood: window stays open' % (list(params),))
            self._shop_reply(s, step, [0, 100])

    def _shop_reply(self, s, step, params):
        """The reply that returns the shop window to the client. REFERENCE Kawari: a new EventPlay of scene 10 (flags 0x2001). `shop_reply='resume'`
        sends the resume family instead (U3: the carrier is untraced)."""
        sc = self.shop_scenes[-1]
        s.cur = dict(scene=sc)
        s.waiting = 'return'
        if self.shop_reply == 'resume':
            step.packets.append(pk('EventResume', ep.event_resume(s.handler, sc, 0, params)))
        else:
            step.packets.append(pk('EventPlay', ep.event_play(s.target, s.handler, sc, params, SCENE_FLAG_SHOP)))

    def _shop_result(self, s, step, msg):
        if msg.get('accepted'):
            loot = dict(msg, type='inv-loot', source='gil', drops=[])
            if inv_flow is not None:
                step.packets.extend(inv_flow.loot_packets_from(loot))   # 835 per changed slot; source gil adds no 750/751 line
            row = ep.LOG_BUY if msg['op'] == 'buy' else ep.LOG_SELL
            params = [int(msg['item']), int(msg['qty']), int(msg['total'])]   # item, quantity, quantity x price (REFERENCE Kawari order)
            step.packets.append(pk('SystemLogMessage', ip.system_log_message(row, params, handler_id=s.handler)))
            self._shop_reply(s, step, [1 if msg['op'] == 'buy' else 2, 100])
        else:
            step.notes.append('shop %s refused: %s' % (msg.get('op'), msg.get('reason')))
            self._shop_reply(s, step, [0, 100])

    # ---- aetheryte
    def _route_Aetheryte(self, s, step):
        aid = s.handler & 0xFFFF
        s.ctx['aetheryte'] = aid
        if aid not in self.mirror.attuned:
            self._rules(s, step, dict(type='aetheryte-op', op='attune', id=aid))
            return
        self._aetheryte_menu(s, step)

    def _aetheryte_menu(self, s, step):
        s.scenes = [dict(scene=0, flags=SCENE_FLAG_MENU, params=[0])]
        self._play_next(s, step)

    def _aetheryte_result(self, s, step, msg):
        aid = s.ctx['aetheryte']
        scenes = [dict(scene=0, flags=SCENE_FLAG_MENU, params=[0])]
        if msg.get('accepted', True):
            self.mirror.attuned.add(aid)
            if msg.get('newlyAttuned'):
                step.packets.append(('ActorControlSelf', ip.OP['ActorControlSelf'], ip.actor_control_self(ep.ACS_LEARN_TELEPORT, aid, 1)))
                if self.attune_scene is not None:
                    scenes.insert(0, dict(scene=self.attune_scene, flags=0, params=[]))
        else:
            step.notes.append('attune refused: %s' % msg.get('reason'))
        s.scenes = scenes
        self._play_next(s, step)

    def on_teleport(self, aetheryte, use_ticket=False, sub_index=0):
        """ClientTrigger 119 cmd 202. Replies ActorControlSelf 203 (REFERENCE TeleportStart) and asks the rules host to travel
        (the front's existing zone change path performs the move). Refused (no packet, only a note) when the aetheryte is not attuned."""
        step = Step()
        if aetheryte not in self.mirror.attuned:
            step.notes.append('teleport to %d refused: not attuned' % aetheryte)
            return step
        step.packets.append(('ActorControlSelf', ip.OP['ActorControlSelf'], ip.actor_control_self(ep.ACS_TELEPORT_START, 0, aetheryte)))
        step.rules.append(dict(type='teleport', aetheryte=aetheryte, ticket=bool(use_ticket), territory=self.aetheryte_dest.get(aetheryte)))
        return step

    # ---- dispatch of decoded client packets
    def on_client(self, opcode, payload):
        """Decode with event_packets.decode_client and route. Returns a Step, or None when the packet is not an event packet."""
        d = ep.decode_client(opcode, payload)
        if d is None:
            return None
        k = d['kind']
        if k == 'Talk':
            return self.on_talk(d['target'], d['handler'])
        if k == 'return' or k == 'return_ext':
            return self.on_scene_return(d['handler'], d['scene'], d.get('status', 0), d['params'])
        if k == 'yield':
            return self.on_yield(d['handler'], d['scene'], d['yield_id'], d['params'])
        if k == 'teleport':
            return self.on_teleport(d['aetheryte'], d['use_ticket'], d['sub_index'])
        return None


def load_shops(path):
    """shops.json -> {shop id: shop dict} (only shops with items)."""
    return {s['shop']: s for s in load_json(path)['shops'] if s['items']}


def aetheryte_destinations(npc_docs):
    """{aetheryte id: territory id} from the placement files (an aetheryte instance sits in exactly one town/field scene; the same id may appear
    in several territory variants and the first loaded wins)."""
    out = {}
    for d in npc_docs:
        for a in d['aetherytes']:
            out.setdefault(a['aetheryteId'], d['territory'])
    return out
