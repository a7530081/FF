"""Event flow for the TC 7.3 client: NPC/EObj spawn batches and Talk -> EventStart/EventPlay/EventFinish state machines.

Pure functions and small state objects only: no sockets, no files except the explicit loaders. Packet builders are the ones of
event_packets.py, inventory_packets.py and e3_exp.py (not duplicated). Every function returns `Step` objects whose packets are
(name, opcode, payload) tuples ready for `zone_c.ZoneConn.ipc(name, payload, opcode=opcode)`, and rules-host messages (JSON dicts) for the
Link. Layouts and evidence labels: docs/original-client-event-packets.md. ENGINEERING CHECK ONLY: nothing here was accepted by the client.

Invariant (tested): every EventStart (721) the flow sends is closed by exactly one EventFinish (177) that echoes handler, type and arg,
whatever happens in between (decline, unknown handler, rules refusal, unexpected scene return, release_all()).

Tiers: MEASURED = TC exe/sheet; REFERENCE = Kawari/Sapphire emulators (never "official"); INFERRED = deduced; implementation_choice = no source.
"""
import copy
import json
import os
import sys
import itertools
import struct
import math
import time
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
import arr_events   # noqa: E402
import inventory_packets as ip   # noqa: E402
import e3_exp as e3   # noqa: E402  (stdlib only, no import side effects)
try:
    import inventory_flow as inv_flow   # noqa: E402  (work/lane-items; optional until that lane is applied)
except ImportError:   # pragma: no cover
    inv_flow = None
try:
    import scene_flow as sf   # noqa: E402  (E16: SceneRun hook, used only with OF_SCENES_NEW=1)
except ImportError:   # pragma: no cover
    sf = None
try:
    import intro_tour as intro   # noqa: E402  (E26-intro: 冒險者入門 quests, every hook below is a no-op unless OF_QUEST_INTRO=1)
except ImportError:   # pragma: no cover
    intro = None
try:
    import scene_flag_table as sft   # noqa: E402  (E26-cutflags: per-scene EventPlay flags, None unless OF_QUEST_SCENE_FLAGS=1/2)
except ImportError:   # pragma: no cover
    sft = None
try:
    import station_flow as stn   # noqa: E402  (E26-stations: quest event objects / battle prompt, every hook below tests stn.on(...) first)
except ImportError:   # pragma: no cover
    stn = None
e27sh = __import__('e27_shops_wire') if __import__('importlib.util').util.find_spec('e27_shops_wire') else None   # E27 wire-shops probe (every call is a no-op unless OF_E27_SHOPS_PROBE=1)
try:
    import trade_multi as tm   # noqa: E402  (E27-handover: multi-NPC hand-over, every hook below is a no-op unless OF_QUEST_TRADE_MULTI=1)
except ImportError:   # pragma: no cover
    tm = None
try:
    import quest_vars as qv   # noqa: E402  (E28 quest-var-sync: per-target nibbles, every hook below is a no-op unless OF_QUEST_VARS=1)
except ImportError:   # pragma: no cover
    qv = None
try:
    import qb_prompt as qbp   # noqa: E402  (E28 qb-entry-ct9003: the quest-battle capability token, served only with OF_QB_PROMPT=1 + instance mode)
except ImportError:   # pragma: no cover
    qbp = None
try:
    import event_abort as eab   # noqa: E402  (E28 event-abort-cleanup: the capability token, served only while OF_EVENT_ABORT is on)
except ImportError:   # pragma: no cover
    eab = None

import e27_leves_talk as e27lv  # opt-in journal diagnostics only

try:
    import e27_teleport_wire as e27tp
except ImportError:
    e27tp = None
import e27_grand_company_wire as e27gc   # noqa: E402  (E27 c5-sys-grand-company: every hook tests e27gc.on() = OF_E27_GC=1 first)

# ---------------------------------------------------------------- constants
INVALID = ep.INVALID_ACTOR
EV_TALK = ep.EVENT_TYPE['Talk']
SCENE_FLAG_SHOP = ep.shop_scene_flags()            # 0x2001 (REFERENCE Kawari)
SCENE_FLAG_MENU = ep.SCENE_FLAGS['HIDE_HOTBAR']    # 0x2000, aetheryte menu (REFERENCE)
FINISH_RESULT = 1                                  # EventFinish result byte: doc 6a uses 1; its meaning is open (U4)
NPC_KIND = ep.OBJECT_KIND['EventNpc']              # 3
UI8_VARS = ['UI8AL', 'UI8AH', 'UI8BL', 'UI8BH', 'UI8CL', 'UI8CH', 'UI8DL', 'UI8DH', 'UI8EL', 'UI8EH', 'UI8FL', 'UI8FH']
SHOP_SCENES = (0, 10)          # REFERENCE Kawari: greeting scene 0 then the shop window scene 10 (owner check 3 settles it)
# handler kinds whose scene numbers are not traced (started and finished without a scene). E19: SwitchTalk left this set; it plays scene 0
# like DefaultTalk (INFERRED, see default_talk_kinds) unless OF_SWITCHTALK_SCENE=0.
SCENE_UNSAFE_KINDS = {'CustomTalk', 'Story', 'TripleTriad', 'TopicSelect', 'PreHandler', 'GuildleveAssignment',
                      'CraftLeve', 'GCShop', 'SpecialShop', 'ChocoboTaxiStand', 'Warp'}
GUILD_JOIN_STEP = 'guild-join-dialogue'
# E19: the guild dialogue's YesNo answer. client-lua-static (scenes/65719.json scene 0 returns): the Yes branch returns {result: 7}, the No
# branch returns false. How that table reaches the EventReturn params is INFERRED: params[0] == 7 is a join, anything else (also []) a decline.
GUILD_JOIN_RESULT = 1   # E21 quest-wire P1 (MS): the scene map's {"result": 7} is "result of Lua call #7" (the YesNo), not a literal 7;
                        # three real owner clicks on 65719 arrived as [1, 0, 0] (= Yes + the 2-value quest tail) and were logged as declined


def _load_guild_join_results():
    """E21: per-class join answer, client-lua-static (data/original-client/quests/guild-join-results.json: each guild quest's scene 0
    Yes branch returns {result: N}; THM 7, ACN 8, CNJ 6, GLA 6, ...). Keyed by questId. Missing file -> only the constant above."""
    import json as _json, re as _re
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'original-client', 'quests', 'guild-join-results.json')
    out = {}
    try:
        with open(path, encoding='utf-8') as source:
            d = _json.load(source)
        for cls, row in d.get('classes', {}).items():
            for r in row.get('sceneReturns', []):
                m = _re.search(r'"result":\s*(\d+)', r.get('args') or '')
                if m:
                    out[int(row['questId'])] = int(m.group(1)); break
    except Exception:
        pass
    return out


GUILD_JOIN_RESULTS = _load_guild_join_results()


def guild_join_result(quest_id):
    # E21 quest-wire P1: every guild quest's join answer is the YesNo boolean (1). GUILD_JOIN_RESULTS keeps the call index N of the
    # scene map for reference only (guild-join-results.json `resultMeaning`).
    return GUILD_JOIN_RESULT
# E19: LogMessage row printed (SystemLogMessage 488 family, handler 0) when a client-offered quest has no plan. Row 5784 「無法顯示，尚未開放。」
# is a parameter-free TC row (text verbatim from the TC sheet, work/e19/quest-tools/lm_search.py); using it for "quest not supported" is an
# implementation_choice (its own use in the client is unverified). OF_QUEST_UNSUPPORTED_LOG=<row> overrides it, 0 turns the line off.
UNSUPPORTED_QUEST_LOG_ROW = 5784


def default_talk_kinds():
    """Handler kinds routed as a plain talk (scene 0 then finish). E19: SwitchTalk (0x1F) is included: scene 0 is INFERRED (the SwitchTalk
    sheet only names DefaultTalk variations; the scene the client expects is not traced). OF_SWITCHTALK_SCENE=0 restores start+finish."""
    return ('DefaultTalk',) if os.environ.get('OF_SWITCHTALK_SCENE', '1') == '0' else ('DefaultTalk', 'SwitchTalk')


EV_NEST = 7                      # EventStart type Nest (REF Kawari ipc event_start.rs EventType::Nest)
SWITCHTALK_NEST_ARG = 5          # REF Kawari SwitchTalk.lua start_event(target, EVENT_TYPE_NEST, 5)


def switchtalk_nest_on():
    return os.environ.get('OF_SWITCHTALK_NEST', '1') != '0'


def switchtalk_target(npc, handler, completed):
    """SwitchTalkVariation resolution (REF Kawari get_switch_talk_target): scan subrows from the highest down, return the DefaultTalk of the
    first whose Quest0 and Quest1 (when set) are both completed. `npc` is the resolved npcs/<T>.json record (handlers[].variations)."""
    if not npc:
        return 0
    for h in npc.get('handlers') or ():
        if h.get('kind') == 'SwitchTalk' and int(h.get('handlerId') or 0) == int(handler):
            for v in reversed(h.get('variations') or []):
                q0, q1 = v.get('quest0'), v.get('quest1')
                if (not q0 or int(q0) in completed) and (not q1 or int(q1) in completed) and v.get('defaultTalk'):
                    return int(v['defaultTalk'])
    return 0


def unsupported_quest_log_row():
    v = os.environ.get('OF_QUEST_UNSUPPORTED_LOG')
    return int(v) if v is not None and v.strip().isdigit() else UNSUPPORTED_QUEST_LOG_ROW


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

    LEGACY_FILE = 'playable-e14.json'    # E16: byte copy of work/e15/premerge-scenes/playable.json.before-scenes (the E13/E14 13-quest data)

    def __init__(self, doc, scenes_new=None, legacy=None):
        """E16 (protect the default play path): `scenes_new` (default: env OF_SCENES_NEW == '1') selects the scene source.
        Default (False): every quest of the E13/E14 file `legacy` is taken from it unchanged (all fields, all steps, the scene lists the
        owner's earlier sessions used); quests that exist only in the lane-scenes schema 2 file stay listed but are not offered when any step
        would need scenes filled from interactions[] (scenesBlocked) or when they are hand-over quests (gate in _available).
        OF_SCENES_NEW=1: the E15 behaviour (raw schema 2 + _scenes_from_interactions + the E15 gates)."""
        self.doc = doc
        self.scenes_new = (os.environ.get('OF_SCENES_NEW') == '1') if scenes_new is None else bool(scenes_new)
        self.quests = {q['questId']: q for q in doc['quests']}
        self.aliases = {int(k): set(v) for k, v in doc.get('aliases', {}).items()}
        self.legacy_ids = set()
        if not self.scenes_new and legacy is not None:
            for q in legacy['quests']:
                self.quests[q['questId']] = copy.deepcopy(q)
                self.legacy_ids.add(q['questId'])
        for qid, q in self.quests.items():
            if qid in self.legacy_ids:
                continue
            for st in q['steps']:
                if self.scenes_new:
                    self._scenes_from_interactions(st)
                elif not st.get('scenes') and st.get('interactions') and any(i.get('completesStep') for i in st['interactions']):
                    st['scenesBlocked'] = 'scenes only from interactions[] (lane-scenes schema 2): needs OF_SCENES_NEW=1'
        self.mode = 'new (OF_SCENES_NEW=1, lane-scenes schema 2)' if self.scenes_new else 'e14 (%d quests from %s)' % (len(self.legacy_ids), self.LEGACY_FILE)

    @staticmethod
    def _scenes_from_interactions(st):
        """E15 (lane-scenes schema 2): a step with several interactions carries an empty scenes[] and the per-actor interactions[].
        Fill scenes[] from the interaction of the step's target NPC that completes the step, only when it plays unconditionally
        (no hand-over, every playPlan scene without a 'when' gate: the NpcTrade answer carrier is still unmeasured, M2)."""
        if st.get('scenes') or not st.get('interactions'):
            return
        who = {n['enpcBaseId'] for n in st.get('targetEnpc', [])}
        it = next((i for i in st['interactions'] if i.get('actorId') in who and i.get('completesStep')), None)
        if it is None or it.get('handsOverItems') or any(p.get('when') for p in it.get('playPlan', [])):
            st['scenesBlocked'] = 'no unconditional completing interaction for the target NPC (hand-over or gated scene)'
            return
        plan = [p['scene'] for p in it['playPlan']]
        st['scenes'] = [dict(scene=sc, offer=False, accepted=False, reward=(i == len(plan) - 1 and st['seq'] == 255),
                             completed=(i == len(plan) - 1)) for i, sc in enumerate(plan)]
        st['scenesFrom'] = 'interactions[] actor %d (%s)' % (it['actorId'], it.get('confidence'))

    @classmethod
    def load(cls, path, scenes_new=None):
        lp = os.path.join(os.path.dirname(path), cls.LEGACY_FILE)
        return cls(load_json(path), scenes_new, load_json(lp) if os.path.isfile(lp) else None)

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
        self.artisan_eligible = set()
        # Legacy hosts do not project job-specific offer restrictions.
        self.class_blocked = frozenset()
        self.offers_job = None
        self.class_filter_expected = False

    def apply_sync(self, m):
        self.active.clear()
        for e in m.get('active', []):
            self.apply_entry(e)
        self.completed = {int(x) for x in m.get('completed', [])}
        self.attuned = {int(x) for x in m.get('attuned', [])}
        clears = m.get('dutyClears')
        self.duty_clears = (frozenset(clears) if isinstance(clears, list)
                            and all(type(x) is int and x > 0 for x in clears) else frozenset())
        self.level = int(m.get('level', self.level))
        self.class_filter_expected |= 'classBlocked' in m
        raw_job = m.get('jobId', self.job_id)
        self.job_id = 0 if self.class_filter_expected and type(raw_job) is not int else int(raw_job)
        blocked = m.get('classBlocked')
        self.class_blocked = frozenset()
        self.offers_job = None
        if self.class_filter_expected or m.get('error'):
            self.offers_job = -1
            if (not m.get('error') and type(m.get('jobId')) is int and self.job_id > 0
                    and isinstance(blocked, list) and all(type(i) is int and i > 0 for i in blocked)):
                self.offers_job = self.job_id
                self.class_blocked = frozenset(blocked)
        eligible = m.get('artisanEligible')
        self.artisan_eligible = (set(eligible) if isinstance(eligible, list)
                                 and all(type(q) is int for q in eligible) else set())

    def apply_entry(self, e):
        q = int(e['quest'])
        if q == 0:
            return
        self.active[q] = dict(slot=int(e['slot']), seq=int(e['seq']),
                              reportEmoteConfirmed=e.get('reportEmoteConfirmed') is True, flags=int(e.get('flags', 0)), acceptJob=int(e.get('acceptJob', 0)),
                              vars=list(e.get('vars') if not isinstance(e.get('vars'), dict) else quest_vars(e['vars'])) or [0] * 6,
                              markerA=int(e.get('markerA', 0)), markerB=int(e.get('markerB', 0)))
        if 'batchSeen' in e and os.environ.get('OF_MSQ_BATCH') == '1':
            # Keep this private to the mirror. Only the six packed vars are sent to the client.
            seen = e['batchSeen']
            self.active[q]['batchSeen'] = list(seen) if isinstance(seen, list) and isinstance(e.get('vars'), list) else None
        if os.environ.get('OF_MSQ_BATCH') == '1' and isinstance(e.get('counters'), dict) and 'UI8BH' in e['counters']:
            # A delivery needs both the host's count and its exact packed representation.
            self.active[q]['batchHeld'] = e['counters']['UI8BH'] if isinstance(e.get('vars'), list) else None
        arr_events.snapshot(q, e, self.active[q])
        if q in (67232, 67548) and os.environ.get('OF_HW_QUESTS') == '1':
            counters = e.get('counters') or {}
            self.active[q]['hwSeen'] = counters.get('hwSeen', 0) if isinstance(counters, dict) else None
        if q == 67128:
            self.active[q]['patrolMask'] = e.get('patrolMask', 0 if e.get('seq') == 1 else None)

        if q == 69412 and e.get('seq') == 255 and os.environ.get('OF_DAWN') == '1':
            self.active[q]['reportTradeConfirmed'] = e.get('reportTradeConfirmed', 0)
        if e.get('seq') == 255 and (q, e.get('reportTradeConfirmed')) in ((66003, 1002631), (65938, 1003244), (66225, 1000972), (66226, 1000972)):
            self.active[q]['reportTradeConfirmed'] = e['reportTradeConfirmed']
        if ((q==65808 and os.environ.get('OF_QUEST_EXCHANGE')=='1') or
                (q in _REPORT_ITEMS and os.environ.get(_report_switch(q))=='1') or
                (q==66280 and os.environ.get('OF_SYLPH_LETTER')=='1') or
                (q==69396 and os.environ.get('OF_KEEPSAKE')=='1') or
                (q==66255 and os.environ.get('OF_SUPPLY')=='1') or
                (q==69394 and os.environ.get('OF_MUSHROOMS')=='1') or
                (q==66251 and os.environ.get('OF_CONTACT')=='1') or
                (q==66335 and os.environ.get('OF_FLOATING')=='1') or
                (q==66336 and os.environ.get('OF_DUTY_MANOR_TRIAL')=='1') or
                (q==66323 and os.environ.get('OF_FLOATING')=='1') or
                (q in (66292,66310) and os.environ.get('OF_BEACON')=='1') or
                (q==66246 and os.environ.get('OF_MILKROOT')=='1')):
            self.active[q]['reportTradeConfirmed']=e.get('reportTradeConfirmed',0)
        if q==66255 and os.environ.get('OF_SUPPLY')=='1':
            self.active[q]['supplyMask']=(e.get('counters') or {}).get('supplyMask')
            self.active[q]['supplyStarted']=(e.get('counters') or {}).get('supplyStarted',0)
        if (q,self.active[q]['seq']) in ((66311,3),(66314,1)) and os.environ.get('OF_AMBUSH')=='1':
            for key in ('ambushStarted','ambushMask'):
                self.active[q][key]=(e.get('counters') or {}).get(key)
        if q==69398 and self.active[q]['seq']==2 and os.environ.get('OF_QB13')=='1':
            self.active[q]['pursuitStarted']=(e.get('counters') or {}).get('pursuitStarted')
        if q==66996 and os.environ.get('OF_UNIFORMS')=='1':
            self.active[q]['uniformMask']=(e.get('counters') or {}).get('uniformMask')
        if q==65589 and os.environ.get('OF_FOURTH')=='1':
            for key in ('fourthRange','fourthKills','fourthMask'):
                self.active[q][key]=(e.get('counters') or {}).get(key)
        if q==65613 and os.environ.get('OF_HARRIERS')=='1':
            for key in ('harriersStarted','harriersKills'):
                self.active[q][key]=(e.get('counters') or {}).get(key)
        if q==65610 and os.environ.get('OF_STRIKE')=='1':
            for key in ('strikeStarted','strikeKills','strikeWave'):
                self.active[q][key]=(e.get('counters') or {}).get(key)
            self.active[q]['reportTradeConfirmed']=e.get('reportTradeConfirmed',0)
        if q==66995 and os.environ.get('OF_FROST')=='1':
            for key in ('frostStarted','frostKills'):
                self.active[q][key]=(e.get('counters') or {}).get(key)
        if q==66993 and os.environ.get('OF_RECRUITMENT')=='1':
            self.active[q]['recruitmentMask']=(e.get('counters') or {}).get('recruitmentMask')
        if q==69419 and os.environ.get('OF_UPRISING')=='1':
            for key in ('uprisingStarted','uprisingKills'):
                self.active[q][key]=(e.get('counters') or {}).get(key)
        if q==66979 and os.environ.get('OF_UNREST')=='1':
            for key in ('guardMask','soothed'):
                self.active[q][key]=(e.get('counters') or {}).get(key)
        if q==66895 and os.environ.get('OF_GATES')=='1':
            for key in ('gateRange','gateKills'):
                self.active[q][key]=(e.get('counters') or {}).get(key)
        if q==66894 and os.environ.get('OF_SCOUTS')=='1':
            self.active[q]['reportTradeConfirmed']=e.get('reportTradeConfirmed',0)
            for key in ('scoutsStarted','scoutsKills','scoutsMask'):
                self.active[q][key]=(e.get('counters') or {}).get(key)
        if q==66888 and self.active[q]['seq']==2 and os.environ.get('OF_CARAVAN')=='1':
            self.active[q]['caravanStarted']=(e.get('counters') or {}).get('caravanStarted')
        if q==66882 and self.active[q]['seq']==2 and os.environ.get('OF_CRYSTAL_THEFT')=='1':
            for key in ('theftStarted','theftKills'):
                self.active[q][key]=(e.get('counters') or {}).get(key)
        if q==66728 and 3<=self.active[q]['seq']<=6 and os.environ.get('OF_WHITE_TRAIL')=='1':
            for key in ('trailStarted','trailKills'):
                self.active[q][key]=(e.get('counters') or {}).get(key)
        if q==69410 and self.active[q]['seq'] in (3,5) and os.environ.get('OF_CHASE')=='1':
            key='chaseMask' if self.active[q]['seq']==3 else 'chaseStarted'
            self.active[q][key]=(e.get('counters') or {}).get(key)
        if q==66335 and self.active[q]['seq']==1 and os.environ.get('OF_FLOATING')=='1':
            self.active[q]['joinStarted']=(e.get('counters') or {}).get('joinStarted')
        if (q,self.active[q]['seq']) in ((66322,1),(66323,2)) and os.environ.get('OF_FLOATING')=='1':
            key='floatingStarted' if q==66322 else 'crystalMask'
            self.active[q][key]=(e.get('counters') or {}).get(key)
        if q==66318 and self.active[q]['seq']==1 and os.environ.get('OF_QB58')=='1':
            self.active[q]['wilredMask']=(e.get('counters') or {}).get('wilredMask')
        if q==66274 and self.active[q]['seq']==1 and os.environ.get('OF_SURVEY')=='1':
            for key in ('surveyMask','surveyKills'):
                self.active[q][key]=(e.get('counters') or {}).get(key)
        if q==69394 and self.active[q]['seq']==2 and os.environ.get('OF_MUSHROOMS')=='1':
            self.active[q]['mushroomMask']=(e.get('counters') or {}).get('mushroomMask')
        if q==66110 and self.active[q]['seq']==1:
            # Host-only deduplication mask, never packed into the client's six variable bytes.
            self.active[q]['campTalkMask']=(e.get('counters') or {}).get('campTalkMask',0)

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


# Manifest 139-143. Files exist for inspection before territories are served.
EXPANSION_PLACEMENTS = frozenset({
    292, 397, 398, 399, 400, 401, 402, 403, 419, 428, 433, 455, 456, 460, 462,
    463, 478, 507, 513, 569, 612, 613, 614, 620, 621, 622, 628, 634, 635, 636,
    639, 659, 665, 670, 671, 674, 679, 680, 681, 682, 683, 684, 685, 686, 687,
    688, 719, 727, 737, 738, 744, 757, 759, 769, 778, 786, 797, 813, 814, 815,
    816, 817, 818, 819, 820, 821, 822, 823, 829, 830, 836, 837, 838, 842, 844,
    846, 847, 859, 863, 877, 880, 881, 884, 893, 898, 914, 916, 918, 922, 931,
    933, 938, 952, 956, 957, 958, 959, 960, 961, 962, 963, 969, 970, 973, 974,
    978, 987, 992, 995, 997, 1010, 1011, 1012, 1013, 1014, 1024, 1026, 1027, 1028, 1029,
    1030, 1031, 1050, 1056, 1057, 1070, 1071, 1077, 1078, 1089, 1091, 1092, 1095, 1097, 1119,
    1120, 1125, 1126, 1140, 1142, 1143, 1144, 1145, 1146, 1159, 1160, 1161, 1162, 1164, 1167,
    1168, 1170, 1171, 1172, 1173, 1174, 1177, 1181, 1184, 1185, 1186, 1187, 1188, 1189, 1190,
    1191, 1192, 1193, 1194, 1195, 1198, 1199, 1200, 1202, 1206, 1207, 1208, 1219, 1220, 1222,
    1242, 1254, 1266, 1268, 1270, 1274, 1275, 1292, 1295, 1299,
})


def _saucer_desks(env):
    """Match the host's reviewed pair list, including the single missing 388 return keeper."""
    if (any(env.get(k) != '1' for k in ('OF_SAUCER', 'OF_SAUCER_TRAVEL', 'OF_EXPANSION_TERRAIN', 'OF_CITY_FLIGHT'))
            or env.get('OF_NO_TRAVEL') == '1' or env.get('OF_TRAVEL') == '0' or env.get('OF_EVENTS') == '0'):
        return None
    import hashlib
    try:
        path = os.path.join(HERE, '..', 'codex', 'integration', 'gold-activity', 'routes.json')
        with open(path, encoding='utf-8') as data:
            raw = data.read(16385)
        if hashlib.sha256(raw.encode()).hexdigest() == '597cc57b3222f6124f57757885f91a5cfc825c3cbda81cdf4190d07dc9496f09':
            return json.loads(raw)
    except (OSError, ValueError):
        pass
    return None


def _saucer_site(flow, session):
    links = _saucer_desks(os.environ)
    route = next((r for r in links['routes'] if r['row'] == session.handler), None) if links else None
    if not route or flow.table.territory != route['territory']:
        return None
    site = route['instance']
    npc = session.ctx.get('npc')
    if (not npc or flow.table.by_instance.get(site) is not npc or npc.get('enpcBaseId') != route['base']
            or npc.get('position') != route['position'] or npc.get('spawn', {}).get('policy') != 'standing'
            or not any(h.get('kind') == 'Warp' and h.get('handlerId') == session.handler
                       and h.get('destTerritory') == route['dest'] and h.get('destPopRange') == route['pop']
                       for h in npc.get('handlers', ()))
            or (session.target != (site | (1 << 32)) and flow.table.spawned.get(session.target) != ('npc', npc))
            or ((route['required'] or route['dest'] == 388) and 65970 not in flow.mirror.completed)):
        return None
    return site


class NpcTable:
    """Per-territory placement data (data/original-client/npcs/<territory>.json) plus the actors this connection has spawned."""

    def __init__(self, doc):
        self.doc = doc
        self.territory = doc['territory']
        self.npcs = doc['npcs']
        self.by_base = {}
        self.by_instance = {}    # E19: layout instance id -> entry (the client's own ENpc talk target is instanceId | 1 << 32, MEASURED live)
        for n in self.npcs:
            self.by_base.setdefault(n['enpcBaseId'], []).append(n)
            if n.get('instanceId') is not None:
                self.by_instance.setdefault(int(n['instanceId']), n)
        self.spawned = {}        # entity id -> ('npc'|'aetheryte'|'eobj', entry)
        self.entity_of = {}      # (kind, instanceId) -> entity id

    @classmethod
    def load(cls, path):
        doc = load_json(path)
        if doc['territory'] == 388:
            manifest = _saucer_desks(os.environ)
            if manifest and not any(n.get('instanceId') == 5584191 for n in doc['npcs']):
                doc['npcs'].append(manifest['keeper'])
        return cls(doc)

    @staticmethod
    def runtime_path(data, territory, *, env=None):
        env = os.environ if env is None else env
        if territory in EXPANSION_PLACEMENTS and env.get('OF_E27_EXPANSION_NPCS') != '1':
            return None
        # These placements have no confirmed standalone served map. Keep the pre-import missing-file behaviour.
        if territory in (144, 250, 339, 340, 341, 388) and env.get('OF_BLK_TERRITORIES_ARR') != '1':
            if territory == 144 and env.get('OF_MSQ_BATCH') == '1':
                # The host already serves this map via expansion terrain. Leave the
                # other closed zones and the independent Saucer routes untouched.
                import msq_runtime
                if msq_runtime.enabled(env):
                    return os.path.join(data, 'npcs', '144.json')
            if territory not in (144, 388) or not _saucer_desks(env):
                return None
        return os.path.join(data, 'npcs', '%d.json' % territory)

    @classmethod
    def load_runtime(cls, data, territory):
        path = cls.runtime_path(data, territory)
        if path is None:
            raise FileNotFoundError('trial placement disabled for territory %d' % territory)
        return cls.load(path)

    def visible(self, mirror, plans=None, decor=False):
        """Entries to spawn now. standing: always; decor: only when asked; quest-gated: while one of the entry's quests is available, active
        or ready to be reported (implementation_choice; the raw layer-set ids are not interpreted)."""
        out = []
        # Two Minfilia placements share coordinates. Only switch the trial's own phase.
        speeches=self.territory==212 and plans is not None and (plans.get(66047) or {}).get('trial')
        for n in self.npcs:
            if speeches:
                report=(mirror.active.get(66047) or {}).get('seq')==255
                if n['instanceId']==(4170055 if report else 4170056):
                    continue
            p = n['spawn']['policy']
            if p == 'standing' or (p == 'decor' and decor):
                out.append(n)
            elif p == 'quest-gated':
                qs = n['spawn']['questIds']
                # The original placement lists the older quests only. Keep it available for this issuer and report.
                if (self.territory == 152 and n.get('instanceId') == 4841613 and n.get('enpcBaseId') == 1009097
                        and 69421 not in qs and getattr(plans, 'thunder_enabled', None) and plans.thunder_enabled()
                        and (mirror.active.get(69421) or {}).get('seq', 0) in (0, 255)):
                    qs = [*qs, 69421]
                if (self.territory == 139 and n.get('instanceId') == 4250526 and 69397 not in qs
                        and _wine_actor(self, n, mirror, plans)):
                    qs = [*qs, 69397]
                for prop in ('unlock_routes', 'artisan_routes', 'msq_runtime'):
                    routes = getattr(plans, prop, None)
                    if routes is not None:
                        qs = routes.visible_ids(self, n, qs, mirror)
                if any(q in mirror.active or (q not in mirror.completed and plans is not None and plans.get(q) is not None and _available(plans, mirror, q))
                       for q in qs):
                    out.append(n)
        return out

    def resolve_target(self, target):
        """766 target u64 -> (kind, entry) for an actor this connection spawned (entity id, type 0) or a client-placed ENpc (type 1).
        E19 (MEASURED play-1796683808: Talk to 雅雅凱 sent 0x1003794a7 = layout instance 3642535 | 1 << 32): a type-1 id is the layout instance
        id of the placement, so by_instance is checked first; the ENpcBase id match is kept as a fallback (older assumption, never seen live)."""
        oid, typ = target & 0xFFFFFFFF, (target >> 32) & 0xFF
        if oid in self.spawned:
            return self.spawned[oid]
        if typ == 1 and oid in self.by_instance:
            return ('npc', self.by_instance[oid])
        if typ == 1 and oid in self.by_base:
            return ('npc', self.by_base[oid][0])
        return None


def handover_allowed():
    return os.environ.get('OF_QUEST_ALLOW_HANDOVER') == '1'


def copper_prompt(docs):
    """QB44 trial only. Separate the guard's pre-clear reminder from the post-clear prompt."""
    if docs is None or os.environ.get('OF_QB44') != '1':
        return None
    trial = docs.interaction(66196, 4, actor_id=1004621)
    if trial and [s['scene'] for s in trial['scenes']]==[10] and not trial.get('completesStep') and (
            trial['scenes'][0].get('startsQuestBattle') or {}).get('questBattleId')==44:
        return trial
    source = docs.interaction(66196, 3, actor_id=1002285)
    if source is None or [s['scene'] for s in source['scenes']] != [9, 10]:
        return None
    prompt = source['scenes'][1]
    if (prompt.get('startsQuestBattle') or {}).get('questBattleId') != 44:
        return None
    return dict(source, sequence=4, stepType='talk', headScene=10, scenes=[prompt],
                actor=dict(id=1004621, define='ACTOR1', listenerKind='npc'),
                playPlan=[dict(scene=10, playAfter=None, when=None)], confidence='order-dp',
                basis=['INFERRED: post-duty objective and IsAnnounce ACTOR1'], completesStep=False,
                nextSequenceOnComplete=None, startsQuestBattle=prompt['startsQuestBattle'])


def scene_interaction(docs, qid, st, base=None):
    """E16: the scene-map interaction (scene_flow.SceneDocs) a SceneRun would play for step `st` with NPC `base` (default: any target NPC of
    the step), or None. Hand-over interactions count only with OF_QUEST_ALLOW_HANDOVER=1 (the NpcTrade answer carrier is unmeasured, M2);
    fade-out zone moves (M3) and quest-battle prompts never do."""
    if docs is None or st is None:
        return None
    bases = [base] if base is not None else [n['enpcBaseId'] for n in st.get('targetEnpc', [])]
    for b in bases:
        if qid == 66196 and st['seq'] == 4 and b == 1004621:
            it = copper_prompt(docs)
        else:
            it = docs.interaction(qid, st['seq'], actor_id=b)
        if it is None or (it.get('handsOverItems') or any(sc.get('handsOverItems') for sc in it.get('scenes', []))) and not handover_allowed():
            continue
        if stn is not None and stn.instance_prompt(qid, st, it):   # E27 quest-battle (OF_QUEST_BATTLE=instance only): the battle prompt of an instance battle
            return it
        if (qid == 66055 and st['seq'] == 2 and b == 1007690 and it.get('headScene') == 6
                and not it.get('completesStep') and os.environ.get('OF_DUTY_GARUDA_TRIAL') == '1'):
            return it
        if (qid == 66488 and st['seq'] == 3 and b == 1006490 and it.get('headScene') == 6
                and not it.get('completesStep') and os.environ.get('OF_DUTY_VIGIL_TRIAL') == '1'):
            return it
        if (qid == 66368 and st['seq'] == 3 and b == 1006268 and it.get('headScene') == 4
                and not it.get('completesStep') and os.environ.get('OF_DUTY_BRAY_TRIAL') == '1'):
            return it  # Reminder only. The field clear advances the quest.
        if st['seq'] != 0 and not it.get('completesStep'):
            continue
        # 66056 scene 4 ends the quest inside the Sands. The script requests
        # SKIP_FINALIZE_AUTO_FADEIN. It does not move the player on acceptance.
        if (qid == 66056 and st['seq'] == 255 and b == 1007630 and os.environ.get('OF_SPARK_REPORT') == '1'
                and [sc['scene'] for sc in it['scenes']] == [3, 4]
                and [c['id'] for c in it['scenes'][1].get('cutscenes', [])] == [109,110,111,112]):
            return dict(it, scenes=[it['scenes'][0], dict(it['scenes'][1], fadeOutWithoutFadeIn=False)])
        # unmeasured scene kinds stay on the E15 path: a fade-out without fade-in needs a zone move whose target is not in the scene data
        # (M3; 65881 seq 1) and a quest-battle prompt has no host side yet. Cutscene flags (M1) are sent as 0, like every E14/E15 scene.
        if any(sc.get('fadeOutWithoutFadeIn') or sc.get('startsQuestBattle') for sc in it.get('scenes', [])):
            continue
        return it
    return None


SUPPORTED_CAPABILITIES = {'guild-join', 'scene-zone-move', 'hand-over', 'cutscene', 'quest-var-sync', 'quest-battle', 'event-abort-cleanup'}   # E20: hand-over still needs OF_QUEST_ALLOW_HANDOVER=1


def served_capabilities():
    """E28: the listed capabilities the front serves now; quest-var-sync only while OF_QUEST_VARS=1, quest-battle only while
    qb_prompt.capability_on() (OF_QB_PROMPT=1 + OF_QUEST_BATTLE=instance + OF_DUTY=1); the rules host QuestCatalog.Served applies the same
    rule. Every other listed capability is served as before."""
    out = set(SUPPORTED_CAPABILITIES - {'quest-var-sync'}) if qv is None else set(qv.served(SUPPORTED_CAPABILITIES))
    if qbp is None or not qbp.capability_on():
        out.discard('quest-battle')
    if eab is None or not eab.on():   # E28 build-3: event-abort-cleanup only while OF_EVENT_ABORT is on (no quest definition carries the token)
        out.discard('event-abort-cleanup')
    return out


def battle_prompt_unanswered(qid, st, base):
    """E28 build-2: True when the legacy talk path would play a quest-battle prompt scene of step `st` for NPC `base` while no CT 9003 answer is
    served for that quest (qb_prompt off, or its battle not served). The E26 station modes OF_QUEST_BATTLE=prompt / aid-win keep today's path."""
    if not any(i.get('startsQuestBattle') and i.get('actorId') in (base, None) for i in (st or {}).get('interactions', [])):
        return False
    if (os.environ.get('OF_QUEST_BATTLE') or '').strip().lower() in ('prompt', 'aid-win'):
        return False
    return not (qbp is not None and qbp.capability_on() and qbp.quest_served(qid))


def unsupported_capabilities(q):
    """The closed capabilities of plan `q`. E28 qb-entry-ct9003: `quest-battle` is served per quest only (qb_prompt.quest_served: its battle is
    an instance-bindings.json battle the instance host can serve), mirrored by QuestCatalog.Reachable on the rules host."""
    caps = set(q.get('capabilities') or [])
    out = caps - served_capabilities()
    if q.get('questId') == 67129 and isinstance(q.get('trial'), dict) and q['trial'].get('sentries') is True:
        import expansion_quests
        if 67129 in expansion_quests.ids():
            out.discard('emote')
    if q.get('questId') in (67121, 67128) and isinstance(q.get('trial'), dict) and q['trial'].get('field') is True:
        import expansion_quests
        if q['questId'] in expansion_quests.ids():
            out.difference_update(expansion_quests.fields.CLOSED[q['questId']])
    if 'quest-battle' in caps and 'quest-battle' not in out and not (qbp is not None and qbp.quest_served(q.get('questId'))):
        out.add('quest-battle')
    return sorted(out)


def _trial_route(plans, qid):
    for name in ('expansion_quests', 'unlock_routes', 'artisan_routes', 'msq_runtime', 'arr_events', 'hw_quests'):
        routes = getattr(plans, name, None)
        if routes is not None and qid in routes:
            return routes
    return None


def _available(plans, mirror, qid):
    q = plans.get(qid)
    if q is None or qid in mirror.completed or qid in mirror.active:
        return False
    offer_job = getattr(mirror, 'offers_job', None)
    if offer_job is not None and (offer_job <= 0 or offer_job != mirror.job_id or qid in mirror.class_blocked):
        return False
    # Guild dialogues complete immediately and never consume an active journal slot.
    if len(mirror.active) >= ep.QUEST_SLOTS and not (len(q['steps']) == 1 and q['steps'][0]['type'] == GUILD_JOIN_STEP):
        return False
    handoff = getattr(plans, 'arr_events', None)
    if handoff is not None and qid in handoff:
        return handoff.eligible(mirror, qid)
    hw = getattr(plans, 'hw_quests', None)
    if hw is not None and qid in hw:
        return hw.eligible(mirror, qid)
    batch = getattr(plans, 'msq_runtime', None)
    if batch is not None and qid in batch:
        return batch.eligible(mirror, qid)
    for prop in ('unlock_routes', 'artisan_routes'):
        routes = getattr(plans, prop, None)
        if routes is not None and qid in routes and not routes.eligible(mirror, qid):
            return False
    if qid==65808 and os.environ.get('OF_QUEST_EXCHANGE')=='1':
        docs=getattr(plans,'scene_docs',None)
        if not docs or not sf.exchange_enabled() or not docs.get(qid):
            return False
    if mirror.level < q['level']:
        return False
    # E19: sibling variants (65880 join variant / 65881 start-class variant) are both listed now; never offer one while the other is active or
    # done (the rules refuse it too: RunService.QuestAccept "alias-taken"), so the reward cannot be paid twice
    if qid in (65644, 65645) and 65645 in getattr(plans, 'intro_quests', ()):
        if mirror.job_id != q['requirements']['startClassJobId']:
            return False
    if _report_enabled(plans,qid):
        if (qid==69397 and 66270 in mirror.active) or not _trade_ready(plans,qid,_report_switch(qid)):
            return False
    if qid==69396 and os.environ.get('OF_KEEPSAKE')=='1':
        if 66269 in mirror.active or not _trade_ready(plans,qid,'OF_KEEPSAKE'):
            return False
    if qid==69395 and os.environ.get('OF_TAVERN')=='1':
        if 66262 in mirror.active or not _tavern_ready(plans):
            return False
    if qid == 66726 and not _moogle_enabled(plans):
        return False
    if qid == 70057 and (not q.get('trial') or qbp is None or not qbp.quest_served(qid)
                         or 66572 in mirror.active or 66058 not in mirror.completed
                         or not any(mount in mirror.completed for mount in (66236, 66237, 66238))):
        return False
    if qid == 66347 and not _contest_ready(plans):
        return False
    if qid == 66897 and (not getattr(plans, 'leviathan_enabled', None) or not plans.leviathan_enabled()
                         or not q.get('trial') or 66896 not in mirror.completed):
        return False
    if qid == 69421:
        if not getattr(plans, 'thunder_enabled', None) or not plans.thunder_enabled() or not q.get('trial') or 66985 in mirror.active:
            return False
    if qid==65899 and _PILLARS_OFFLINE_ONLY:
        return False
    if qid==65624 and _MARSHAL_OFFLINE_ONLY:
        return False
    if qid==66894 and q.get('trial') and 66893 in mirror.active:
        return False
    if qid==69419 and q.get('trial') and 66980 in mirror.active:
        return False
    if qid==66888 and q.get('trial') and 66887 in mirror.active:
        return False
    if qid==69415 and q.get('trial') and 66881 in mirror.active:
        return False
    if qid in _DAWN_QUESTS and (not _dawn_enabled(plans)
            or {69411:66714, 69412:66715, 69413:66717}.get(qid) in mirror.active):
        return False
    if qid == 69410 and os.environ.get('OF_DAWN') == '1' and not _dawn_enabled(plans):
        return False
    if qid==69410 and q.get('trial') and 66712 in mirror.active:
        return False
    if qid==66292 and q.get('trial') and 66288 in mirror.active:
        return False
    if qid==69398 and q.get('trial') and 66276 in mirror.active:
        return False
    if qid==69394 and q.get('trial') and 66254 in mirror.active:
        return False
    if qid==65697 and q.get('trial') and 65692 in mirror.active:
        return False
    if qid == 65939 and q.get('trial') and 65940 in mirror.active:
        return False
    if qid==65923 and q.get('trial') and 65695 in mirror.active:
        return False
    if qid == 69407 and q.get('trial') and 66539 in mirror.active:
        return False
    if qid in (66216, 66217, 66218) and {66216, 66217, 66218}.intersection(mirror.active.keys() | mirror.completed):
        return False
    if plans.aliases.get(qid, set()) & (set(mirror.active) | mirror.completed):
        return False
    # E15: never offer a quest that cannot be finished yet: a step without a playable scene (lane-scenes schema 2, e.g. 65866 report)
    # or a hand-over (NpcTrade answer carrier unmeasured, M2: 65839, 66155). OF_QUEST_ALLOW_HANDOVER=1 lifts the hand-over gate.
    # E16: with OF_SCENES_NEW=1 the EventFlow attaches SceneDocs to the plans (plans.scene_docs); a blocked step a SceneRun can play is then
    # playable. Default mode never has scene_docs, so the E14 behaviour is unchanged.
    docs = getattr(plans, 'scene_docs', None)
    if any(st.get('scenesBlocked') and scene_interaction(docs, qid, st) is None for st in q['steps']):
        return False
    if 'hand-over' in (q.get('capabilities') or []) and os.environ.get('OF_QUEST_ALLOW_HANDOVER') != '1':
        return False
    # E20 D: a capability the server does not implement yet (cutscene, quest-battle, emote, reward-choice, attune, eobj, ...) keeps the
    # quest off the offer list, so it can never be accepted and then stall; the reason is recorded by unsupported_capabilities().
    if unsupported_capabilities(q):
        return False
    # E26 review fix: the cutscene flags, world hold and watchdog exist only on the SceneRun path (OF_SCENES_NEW=1)
    if 'cutscene' in (q.get('capabilities') or []) and docs is None:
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
    # E13 TEST AID (labelled, U2 measurement only): OF_NPC_TEST_OFFSET=<metres> shifts every server-spawned NPC along +x, so a copy the
    # client accepted is visible next to the NPC the client placed itself (same position would hide it).
    off = float(os.environ.get('OF_NPC_TEST_OFFSET') or 0)
    if off:
        pos = (pos[0] + off, pos[1], pos[2])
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
    batch = getattr(plans, 'msq_runtime', None)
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
            handler = primary_handler(n) if enpc_event_id else 0
            if handler and batch is not None and batch.credited(mirror, handler, n['instanceId']):
                handler = 0
            res.packets.append(('NpcSpawn', e3.E3_OPS['NpcSpawn'][0],
                                npc_spawn_payload(n, idx, aid, event_id=handler)))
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
            # Multi-target objects belong to the stage spawner, which also retires credited instances.
            q = next((u['questId'] for u in o['questUses'] if u['questId'] in mirror.active
                      and (batch is None or (u['questId'], o['instanceId']) not in batch.multi_objects)), None)
            if q is None:
                continue
            got = alloc.take()
            if got is None:
                res.skipped.append(('eobj', 'no spawn index', o))
                continue
            idx, aid = got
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
    travel: list = field(default_factory=list)   # E14: travel-op requests ({'op', ...}) the front sends through its travel lane after the packets

    learned: list = field(default_factory=list)
    lift_reply: dict | None = None
    ignored_reply: bool = False

    def extend(self, o):
        self.learned += o.learned
        self.packets += o.packets
        self.rules += o.rules
        self.finished += o.finished
        self.notes += o.notes
        self.travel += o.travel
        return self


# Codex task19: flags and duration are experimental, not client-verified.
SCENE_RETURN_WAIT_S = 150.0     # E26: watchdog note only (a cutscene can be longer); the event stays open
# E26 review fix: EventFinish during a playing cutscene left the screen black (E24), so the hard limit is far above any 2.0 cutscene
# and applies to cutscene scenes only. OF_QUEST_CUTSCENE_TIMEOUT_S=0 disables the hard limit (watchdog note only). implementation_choice.
CUTSCENE_HARD_LIMIT_S = float(os.environ.get('OF_QUEST_CUTSCENE_TIMEOUT_S', '1800'))


def cutscene_flags():
    value = int(os.environ.get('OF_QUEST_CUTSCENE_FLAGS', '0'), 0)
    if value not in (0, 0xC01):
        raise ValueError('OF_QUEST_CUTSCENE_FLAGS must be 0 or 0xC01 (OPEN)')
    return value


RULES_WAIT_S = 5.0     # E14 Bug B safety net: a session still waiting for the rules host after this long is finished (result 0)


# E26-enter (work/e26/specs/opening-talk-diagnosis.md F1/F2): how the client's own EnterTerritory 506 is answered.
# E26-live2 (2026-12-12): the default (unset or empty) is now 'arg'. MEASURED-live: with arg = 182 the client sent its own Talk 766 in the
# Ul'dah opening territory and 66130 was accepted and handed in; with arg 0 no NPC in 182 produced a Talk (docs/original-client-play.md E26-live2).
#   off          the old answer: EventStart + EventFinish with arg 0 at once (byte-identical to the pre-E26-live2 default)
#   arg (unset)  the same pair, arg = the territory id (MEASURED-live 2026-12-12; first clue FFXIVClientStructs "EventParam: TerritoryType Id")
#   scene40      opening handler 0x13xxxx only: EventStart + EventPlay scene 40, EventFinish only after the client's return
#   scene0       opening handler 0x13xxxx only: scene 0 then scene 1, EventFinish after the last return
# Read at 506 time (the control-file TEST AID `travel openmode <v>` sets it in a running front). Scene numbers and flags are INFERRED
# (decoded Opening Lua scenes 0/40 hold onLogin; 0x4BAC05 is an R10 retail capture, a clue only); none of it is client-verified.
OPENING_ENTER_MODES = ('off', 'arg', 'scene40', 'scene0')


def opening_enter_mode():
    """OF_OPENING_ENTER: one of OPENING_ENTER_MODES. Unset or empty = 'arg' (E26-live2 default, MEASURED-live); an explicit 'off' keeps the old
    arg-0 bytes; any other value is 'off' (an unknown value never turns a scene mode on)."""
    v = os.environ.get('OF_OPENING_ENTER', '').strip().lower()
    if not v:
        return 'arg'
    return v if v in OPENING_ENTER_MODES else 'off'


def duty_enter_arg_on():
    """OF_DUTY_ENTER_ARG=1 (default off): a duty director's EnterTerritory (handler 0x8003xxxx) also carries arg = territory id. UNMEASURED:
    only the opening handler's arg was measured live; the still-open "duty exit circle sends no Talk" problem is a candidate for the same cause."""
    return os.environ.get('OF_DUTY_ENTER_ARG', '').strip() == '1'


def is_director_handler(handler):
    return (int(handler or 0) >> 16) == 0x8003


def unhandled_start_step(d, player_id=0, territory=0):
    """E14 Bug B safety net, usable with no EventFlow at all (territory without a placement file): answer a decoded client event start with
    EventStart + EventFinish so the client is released, and log `unhandled-event`. The target is the clicked object when the packet carries one,
    otherwise the player (the start must name an object the client has: §2 EventStart behaviour, MEASURED 0xb67ff0).
    E26-enter / E26-live2: unless OF_OPENING_ENTER=off an EnterTerritory start carries arg = `territory` (MEASURED-live for the opening handler);
    off = arg 0 as before. A duty director handler (0x8003xxxx) gets the territory only with OF_DUTY_ENTER_ARG=1 (unmeasured)."""
    step = Step()
    handler = d.get('handler', 0)
    ev_type = ep.EVENT_TYPE.get(d['kind'].rstrip('?'), EV_TALK)
    target = d.get('target') or player_id
    arg = d.get('arg', 0) if d['kind'] != 'Talk' else 0
    if territory and d['kind'].startswith('EnterTerritory'):
        mode = opening_enter_mode()
        if is_director_handler(handler):
            if duty_enter_arg_on():   # E26-live2: director arg is unmeasured, default-off switch
                arg = int(territory)
                step.notes.append('duty-enter arg: director handler %#x arg %d (OF_DUTY_ENTER_ARG=1, UNMEASURED)' % (handler, arg))
        elif mode != 'off':   # E26-enter F1 / E26-live2: arg = territory id (MEASURED-live 2026-12-12); shared by the EventStart and the EventFinish
            arg = int(territory)
            step.notes.append('opening-enter mode %s: arg %d (MEASURED-live territory id)' % (mode, arg))
    step.packets.append(pk('EventStart', ep.event_start(target, handler, ev_type, 0, arg)))
    step.packets.append(pk('EventFinish', ep.event_finish(handler, ev_type, FINISH_RESULT, arg)))
    step.finished.append(handler)
    step.notes.append('unhandled-event handler %#x kind %s type %d target %#x: started and finished at once' % (handler, d['kind'], ev_type, target))
    return step


class Session:
    def __init__(self, kind, handler, target, ev_type=EV_TALK, arg=0, **ctx):
        self.kind, self.handler, self.target, self.ev_type, self.arg = kind, handler, target, ev_type, arg
        self.scenes = []          # plan: dicts {scene, flags, params, offer, accepted, reward, completed, role}
        self.cur = None           # scene awaiting its return
        self.waiting = None       # 'return' | 'rules'
        self.ctx = ctx
        self.pending_ctx = None


# Trial camp interactions. The rescue speaker is inferred, pending a live return.
_CAMP_ROUTES={
    66157:{0:('accept',1003929,3967311,[0,1]),1:('talk',1003976,4102003,[2]),
           2:('talk',1003975,4102002,[9]),255:('complete',1003929,3967311,[17])},
    66158:{0:('accept',1003929,3967311,[0]),1:('talk',1003977,4102113,[1]),
           2:('interact',2001410,3975264,[2]),3:('hand-over',1003977,4102113,[6,7]),
           4:('hand-over',1004323,4102116,[8,9]),5:('talk',1003978,4102115,[13]),
           255:('complete',1003929,3967311,[17])}}
_CAMP_REMINDERS={(2,1003977):(4102113,[5]),(4,1003978):(4102115,[10]),
                 (5,1004323):(4102116,[14]),(255,1004323):(4102116,[18])}


def _camp_ready(flow,qid,seq,target,site):
    active=flow.mirror.active.get(qid) or {}
    kind='eobj' if qid==66158 and seq==2 else 'npc'
    if (flow.table.territory!=145 or active.get('seq',0)!=seq or not (flow.plans.get(qid) or {}).get('trial')
            or (target!=((1<<32)|site) and flow.table.entity_of.get((kind,site))!=target)):
        return False
    if not seq:
        return _available(flow.plans,flow.mirror,qid)
    if qid==66157:
        return seq!=2 or (active['vars'][1]&15)==2
    return active['vars'][1]>>4==int(seq in (3,4))


# (sequence, actor) -> placement, scene path when equipped, host-only credit bit.
_DISGUISE={
    (0,1003929):(3967311,[0,1],0),
    (1,1003947):(3994670,[2,3],1), (1,1004325):(4102245,[5,6],2),
    (1,1004327):(4102248,[8,9],4), (1,1004506):(4091628,[11,12],8),
    (1,1004556):(4092796,[14,15],16),
    (2,1004324):(4102241,[19],0), (3,1004330):(4102255,[20,21],0),
    (255,1005116):(4170055,[24],0)}


_CONTACT_ITEMS=[dict(eventItemId=i,count=1) for i in (2000573,2000574)]
_CONTACT={0:(1000540,2339530,[0,90]),1:(1006188,4249560,[2]),2:(1000580,1146516,[3]),
          3:(1000580,1146516,[4]),255:(1000580,1146516,[7,8,9])}


def _contact_route(flow,s,seq):
    active=flow.mirror.active.get(66251) or {}
    row=_CONTACT.get(seq)
    if (not row or flow.table.territory!=152 or os.environ.get('OF_CONTACT')!='1'
            or active.get('seq',0)!=seq or not (flow.plans.get(66251) or {}).get('trial')
            or s.ctx.get('base')!=row[0]
            or (s.target!=((1<<32)|row[1]) and flow.table.entity_of.get(('npc',row[1]))!=s.target)
            or (not seq and not _available(flow.plans,flow.mirror,66251))):
        return None
    if seq:
        state=active['vars'][1],active.get('reportTradeConfirmed',0)
        if state not in {1:[(16,0)],2:[(17,0)],3:[(17,0)],255:[(17,0),(0,1000580)]}[seq]:
            return None
    return row


def _contact_feedback(flow,step,scene,emote):
    # Never turn feedback into a second emote op. Only an authoritative 3->255
    # transition triggers the success line; a different gesture cannot advance.
    if flow.open or not flow.scene_docs:
        return False
    target=flow.table.entity_of.get(('npc',1146516),(1<<32)|1146516)
    s=Session('Quest',66251,target,ev_type=ep.EVENT_TYPE['Emote'],arg=emote,
              quest=66251,base=1000580,seq=3)
    if not _contact_route(flow,s,255 if scene==5 else 3):
        return False
    row=_contact_scene(flow,3,[scene])
    if not row or row['completesStep']:
        return False
    flow._start(s,step)
    flow._scene_begin(s,step,row,'contact-feedback')
    return True


def _contact_scene(flow,seq,path):
    doc=flow.scene_docs.get(66251) if flow.scene_docs else None
    rows=[r for r in (doc or {}).get('interactions',[]) if r['sequence']==seq
          and r['actor']['id']==_CONTACT[seq][0] and r['headScene']==path[0]
          and [p['scene'] for p in r['playPlan']]==path and [p['scene'] for p in r['scenes']]==path]
    return rows[0] if len(rows)==1 else None


_SUPPLY={(0,1000580):(1146516,[0,1],0),
         (1,1000585):(1146521,[2],1),(1,1000277):(2360718,[3],2),
         (1,1000553):(1146486,[4],4),(1,1000545):(2339532,[5],8),
         (2,1000580):(1146516,[6],0),(255,1000580):(1146516,[12,13],0)}


# getNpcTradeItemInfo selects ITEM1 at sequence 2, ITEM0 at report.
# The scene 3 metadata lists both references, not two simultaneous payments.
_KEEPSAKE={
    (0,1000590):(153,1146551,[0,1],0),
    (1,1003272):(129,4069594,[2],0),
    (2,1001208):(129,2073887,[3,4],2003007),
    (3,1007721):(129,4489524,[5],0),
    (4,1003393):(138,4147201,[6],0),
    (4,1007721):(129,4489524,[7],0),
    (255,1006193):(139,4250526,[8,9],2003008),
}


def _trade_ready(plans,qid,switch):
    docs=getattr(plans,'scene_docs',None)
    return (all(os.environ.get(k)=='1' for k in (switch,'OF_SCENES_NEW','OF_QUEST_VARS',
                'OF_QUEST_ALLOW_HANDOVER','OF_QUEST_REPORT_TRADE')) and os.environ.get('OF_QUEST_VARS_SEED')!='off'
            and docs is not None and docs.get(qid) is not None)


# Report territory, recipient, level, event item, required stack.
_REPORT_ITEMS={69397:(139,1006193,4250526,2003009,3),66273:(153,1000590,1146551,2000594,1),
               66279:(152,1000576,1146512,2000595,1),66312:(146,1006215,4251866,2000614,1),
               66898:(129,1008694,4629228,2001216,1)}
_REPORT_ISSUERS={69397:(139,1006193,4250526),66273:(139,1006193,4250526),
                 66279:(153,1000590,1146551),66312:(153,1000332,2366523),66898:(129,1001029,4054953)}


def _wine_actor(table, npc, mirror, plans):
    # The placement lists the older 66270, while its own quest handler also owns
    # both ends of 69397. Keep this exception local to the confirmed placement.
    q = plans.get(69397) if plans is not None else None
    site = _REPORT_ISSUERS[69397]
    if (not q or 69397 in mirror.completed or 66270 in mirror.active
            or (table.territory, npc.get('enpcBaseId'), npc.get('instanceId')) != site
            or _REPORT_ITEMS[69397][:3] != site
            or not any(h.get('kind') == 'Quest' and h.get('handlerId') == h.get('questId') == 69397
                       and h.get('role') == 'issuer+target' for h in npc.get('handlers', []))):
        return False
    active = mirror.active.get(69397)
    if active is not None and active.get('seq') != 255:
        return False
    for seq in (0, 255):
        actors = (plans.step(69397, seq) or {}).get('targetEnpc', [])
        if len(actors) != 1 or tuple(actors[0].get(k) for k in ('territoryId', 'enpcBaseId', 'levelRow')) != site:
            return False
    return True


def _report_switch(qid):
    return {66279:'OF_DUTY_TOTO_TRIAL',66312:'OF_AMBUSH',66898:'OF_UNDERGROUND'}.get(qid,'OF_WINE')


def _report_enabled(plans,qid):
    return (qid in _REPORT_ITEMS and os.environ.get(_report_switch(qid))=='1'
            and (qid!=66279 or bool((plans.get(66050) or {}).get('trial')))
            and (qid!=66312 or all((plans.get(i) or {}).get('trial') for i in (66311,66314))))


def _report_item_route(flow,s,seq):
    qid=s.handler
    active=flow.mirror.active.get(qid) or {}
    row=_REPORT_ITEMS[qid] if seq else _REPORT_ISSUERS[qid]
    if (seq not in (0,255) or active.get('seq',0)!=seq or qid in flow.mirror.completed
            or not _report_enabled(flow.plans,qid) or not _trade_ready(flow.plans,qid,_report_switch(qid))
            or flow.table.territory!=row[0] or s.ctx.get('base')!=row[1]
            or (s.target!=((1<<32)|row[2]) and flow.table.entity_of.get(('npc',row[2]))!=s.target)
            or (not seq and not _available(flow.plans,flow.mirror,qid))):
        return None
    if seq and (active['vars'][1],active.get('reportTradeConfirmed')) not in ((16*row[4],0),(0,row[1])):
        return None
    return row


def _keepsake_route(flow,s,seq):
    row=_KEEPSAKE.get((seq,s.ctx.get('base')))
    active=flow.mirror.active.get(69396) or {}
    if (not row or not _trade_ready(flow.plans,69396,'OF_KEEPSAKE') or flow.table.territory!=row[0]
            or 69396 in flow.mirror.completed or active.get('seq',0)!=seq
            or (s.target!=((1<<32)|row[1]) and flow.table.entity_of.get(('npc',row[1]))!=s.target)
            or (not seq and not _available(flow.plans,flow.mirror,69396))):
        return None
    if seq:
        state=active['vars'][1],active.get('reportTradeConfirmed',0)
        if state!=({1:1,2:17}.get(seq,16),0) and not (seq==255 and state==(0,1006193)):
            return None
    return row


def _tavern_ready(plans):
    docs=getattr(plans,'scene_docs',None)
    return (os.environ.get('OF_TAVERN')=='1' and os.environ.get('OF_SCENES_NEW')=='1'
            and os.environ.get('OF_QUEST_VARS')=='1' and os.environ.get('OF_QUEST_VARS_SEED')!='off'
            and docs is not None and docs.get(69395) is not None)


_SCOUT_SITES={1006614:4266613,1008683:4628572,1008684:4628578,1008685:4628579}


def _strike_site(flow,s,seq):
    active=flow.mirror.active.get(65610) or {}
    if (flow.table.territory!=155 or s.ctx.get('base')!=1006444 or not (flow.plans.get(65610) or {}).get('trial')
            or active.get('seq',0)!=seq or 65610 in flow.mirror.completed
            or s.target not in ((1<<32)|4261568,flow.table.entity_of.get(('npc',4261568)))):
        return False
    if not seq:
        return _available(flow.plans,flow.mirror,65610)
    return seq==255 and (active['vars'][1],active.get('reportTradeConfirmed')) in ((16,0),(0,1006444))


def _scout_site(flow,s,seq):
    base=s.ctx.get('base')
    site=_SCOUT_SITES.get(base)
    active=flow.mirror.active.get(66894) or {}
    if (not site or flow.table.territory!=138 or not (flow.plans.get(66894) or {}).get('trial')
            or active.get('seq',0)!=seq or 66894 in flow.mirror.completed
            or s.target not in ((1<<32)|site,flow.table.entity_of.get(('npc',site)))):
        return False
    if seq==0:
        return base==1006614 and _available(flow.plans,flow.mirror,66894)
    if seq==1:
        return base==1008683 and active['vars'][1]==16
    if seq==3:
        mask=active.get('scoutsMask')
        return (base in (1008684,1008685) and mask in (0,1,2) and not mask & (1<<(base-1008684))
                and active['vars'][:2]==([1,16] if mask else [0,0]))
    return seq==255 and base==1006614 and (active['vars'][1],active.get('reportTradeConfirmed')) in ((32,0),(0,1006614))


def _scout_item(flow,s,scene):
    if not _scout_site(flow,s,1) or not flow.scene_docs:
        return None
    # Opening Inventory, even with a successful return, cannot credit the treatment.
    for it in flow.scene_docs.get(66894)['interactions']:
        if (it['sequence']==1 and it['actor']['id']==1008683 and it['headScene']==scene
                and all([p['scene'] for p in it[k]]==[scene] for k in ('playPlan','scenes'))):
            return dict(it,completesStep=False)


def _tavern_interaction(flow,s,seq,use=False):
    base=s.ctx.get('base')
    route={(0,1000590):(1146551,[0,1]),(1,1002934):(3767183,[3 if use else 2]),
           (1,1002935):(3767199,[4]),(255,1002935):(3767199,[6]),(255,1000590):(1146551,[5])}.get((seq,base))
    active=flow.mirror.active.get(69395) or {}
    if (not route or not _tavern_ready(flow.plans) or flow.table.territory!=153
            or 69395 in flow.mirror.completed or active.get('seq',0)!=seq
            or (s.target!=((1<<32)|route[0]) and flow.table.entity_of.get(('npc',route[0]))!=s.target)
            or (not seq and not _available(flow.plans,flow.mirror,69395))
            or (seq and active['vars'][1]!=(16 if seq==1 else 0))):
        return None
    # Inventory and WalkOut share actor and sequence. Neither return proves use.
    for it in flow.scene_docs.get(69395)['interactions']:
        if (it['sequence']==seq and it['actor']['id']==base and it['headScene']==route[1][0]
                and all([p['scene'] for p in it[k]]==route[1] for k in ('playPlan','scenes'))):
            return dict(it,completesStep=route[1][0] in (0,5))


def _supply_route(flow,s,seq):
    active=flow.mirror.active.get(66255) or {}
    row=_SUPPLY.get((seq,s.ctx.get('base')))
    if (not row or flow.table.territory!=152 or os.environ.get('OF_SUPPLY')!='1'
            or active.get('seq',0)!=seq or not (flow.plans.get(66255) or {}).get('trial')
            or (s.target!=((1<<32)|row[0]) and flow.table.entity_of.get(('npc',row[0]))!=s.target)
            or (not seq and not _available(flow.plans,flow.mirror,66255))):
        return None
    if seq==1:
        mask=active.get('supplyMask')
        if type(mask) is not int or not 0<=mask<=15 or mask & row[2] or (active['vars'][0]&15)!=mask.bit_count():
            return None
    if seq==255 and (active['vars'][1],active.get('reportTradeConfirmed')) not in ((16,0),(0,1000580)):
        return None
    return row


def _survey_npc(flow,s,seq):
    active=flow.mirror.active.get(66274) or {}
    return (seq in (0,255) and flow.table.territory==153 and os.environ.get('OF_SURVEY')=='1'
            and (flow.plans.get(66274) or {}).get('trial') and active.get('seq',0)==seq
            and s.ctx.get('base')==1000590 and s.target in ((1<<32)|1146551,flow.table.entity_of.get(('npc',1146551)))
            and (active['vars'][:2]==[0,0] if seq else _available(flow.plans,flow.mirror,66274)))


def _mushroom_route(flow,s,seq):
    active=flow.mirror.active.get(69394) or {}
    row={0:(1006675,4250368,[0,1]),1:(1000584,1146520,[2]),255:(1000580,1146516,[9,10])}.get(seq)
    if (not row or flow.table.territory!=152 or os.environ.get('OF_MUSHROOMS')!='1'
            or active.get('seq',0)!=seq or not (flow.plans.get(69394) or {}).get('trial')
            or s.ctx.get('base')!=row[0]
            or (s.target!=((1<<32)|row[1]) and flow.table.entity_of.get(('npc',row[1]))!=s.target)
            or (not seq and not _available(flow.plans,flow.mirror,69394))):
        return None
    if seq==255 and (active['vars'][1],active.get('reportTradeConfirmed')) not in ((48,0),(0,1000580)):
        return None
    return row


_MISSION_NPCS={
    0:(351,1007724,4498513,[0,1]),
    1:(140,1008595,4620020,[2]),
    2:(140,1002058,3629823,[4]),
    255:(140,1008597,4620221,[7]),
}


_WHITE_TRAIL_NPCS={
    0:(212,1006693,4497337,[0,1]),
    1:(212,1007478,4330030,[2]),
    7:(140,1007751,4504923,[30]),
    255:(212,1006693,4497337,[34]),
}


_THEFT_NPCS={
    0:(140,1008597,4620221,[0,1]),
    1:(140,1002058,3629823,[3]),
    3:(140,1008598,4620226,[11]),
    255:(140,1002058,3629823,[14]),
}
# Scene metadata sees a preceding FadeIn but Lua ends in FadeOut at i=166/103/88.
# No runtime switch. Only the isolated replay may substitute an empty set.
_UNVERIFIED_TERMINAL_FADE=frozenset(((66882,3),(66882,11),(66882,14),(66895,1),(66895,44),(66898,3),(66979,2),(66993,1),(66993,35),(65588,1),(65589,2),(65589,12),(65589,40),(65605,3),(65605,22),(65610,22),(65613,2),(65613,36),(65614,1),(65618,15)))
_INQUIRY_NPCS={
    0:(140,1008597,4620221,[0,1]),
    1:(140,1008600,4620866,[2]),
    3:(130,1008604,4620867,[9]),
    4:(130,1008608,4620898,[13]),
    5:(130,1001353,3146810,[16]),
    7:(130,1001353,3146810,[27]),
    8:(130,1008608,4620898,[31]),
    255:(131,1008616,4620632,[37]),
}
# Receiver -> (site and scenes, single trade, remaining vars after this receipt).
_INQUIRY_DELIVERIES={
    1001966:((131,1001966,3642870,[20,21]),2001202,(0,16,16)),
    1001968:((131,1001968,3642872,[22,23]),2001203,(1,1,0)),
}
_INQUIRY_FULL=(0,1,16)


_CARAVAN_NPCS={
    0:(140,1008639,4622302,[0,1]),
    1:(140,1008632,4622201,[3]),
    3:(140,1008640,4622378,[17]),
    255:(130,1008623,4620907,[26]),
}
_GATE_NPCS={
    0:(138,1006614,4266613,[0,1]),
    4:(138,1008706,4628697,[43]),
    255:(138,1008803,4629167,[50]),
}
_UNREST_NPCS={
    0:(130,1008623,4620907,[0,1]),
    1:(130,1008700,4620906,[2]),
    2:(130,1004576,4101490,[3]),
    4:(141,1006359,4264496,[9]),
    5:(141,1009049,4841545,[13]),
    255:(141,1009049,4841545,[16]),
}
_UNREST_GUARDS={1001484:(1,2464927,4),1001605:(2,3955852,6)}


def _unrest_site(flow,s,seq):
    active=flow.mirror.active.get(66979) or {}
    row=_UNREST_NPCS.get(seq)
    if seq==3:
        guard=_UNREST_GUARDS.get(s.ctx.get('base'))
        mask=active.get('guardMask')
        if not guard or mask not in (0,1,2) or active['vars'][0]!=int(bool(mask)):
            return None
        bit,site,scene=guard
        row=(141,s.ctx['base'],site,[scene+int(bool(mask & bit))])
    elif seq==255:
        status=(active.get('soothed'),active.get('reportEmoteConfirmed'),active['vars'][0])
        if status==(0,False,0):
            return (*row[:3],[15])
        if status!=(1,True,1):
            return None
    return row


def _unrest_scene(flow,seq,row):
    doc=flow.scene_docs.get(66979) if flow.scene_docs else None
    matches=[i for i in (doc or {}).get('interactions',[]) if i['sequence']==seq
             and i['actor']['id']==row[1] and i['headScene']==row[3][0]
             and all([p['scene'] for p in i[k]]==row[3] for k in ('scenes','playPlan'))]
    if len(matches)==1 and matches[0].get('completesStep')==(row[3][0] not in (5,7,15,17)):
        return matches[0]


_UPRISING_NPCS={
    0:(141,1009049,4841545,[0,1]),
    1:(141,1009050,4841623,[2]),
    2:(141,1009050,4841623,[15]),
    255:(141,1009049,4841545,[21]),
}
_RECRUITMENT_NPCS={
    0:(351,1009021,4853161,[0,1]),
    1:(129,1009128,4867564,[2]),
    3:(128,1009129,4867563,[12]),
    4:(133,1009130,4867572,[13]),
    6:(132,1009131,4867571,[22]),
    7:(131,1009132,4867567,[25]),
    9:(131,1009132,4867567,[35]),
    255:(351,1009021,4853161,[38]),
}
# Trial scene order follows the named speakers in the e27 overlay.
_RECRUITMENT_GROUPS={
    2:(128,[(4867562,3),(4102426,4),(4055708,6),(1904987,8),(1673111,10)]),
    5:(133,[(4867579,14),(4867576,15),(1141267,17),(4258824,19)]),
    8:(131,[(4867584,26),(4867585,27),(3862196,29),(2654303,31),(2682191,33)]),
}


def _recruitment_site(flow,s,seq):
    active=flow.mirror.active.get(66993) or {}
    mask=active.get('recruitmentMask')
    zone,visits=_RECRUITMENT_GROUPS[seq]
    if (type(mask) is not int or not 0<=mask<(1<<len(visits))-1
            or active['vars'][0]!=mask.bit_count()):
        return None
    for i,npc in enumerate(flow.plans.step(66993,seq)['targetEnpc']):
        if npc['enpcBaseId']!=s.ctx.get('base') or mask & (1<<i):
            continue
        site,scene=visits[i]
        if (npc['territoryId'],npc['levelRow'])==(zone,site):
            return zone,npc['enpcBaseId'],site,[scene]


_FROST_NPCS={
    0:(155,1006384,4261335,[0,1]),
    1:(155,1006444,4261568,[2]),
    2:(155,1009081,4867875,[4]),
    4:(155,1009087,4867906,[18,19]),
    5:(155,1009087,4867906,[29]),
    6:(155,1006444,4261568,[39]),
    7:(155,1006384,4261335,[49]),
    255:(156,1006530,4264514,[51]),
}
_UNIFORM_NPCS={
    0:(156,1006530,4264514,[0,1]),
    1:(351,1008997,4725669,[2]),
    3:(351,1009021,4853161,[29]),
    255:(351,1008969,4725177,[40]),
}


def _uniform_vars(mask):
    paid=mask.bit_count()
    return [paid,(8-paid)*16]  # UI8AL delivered, UI8BH uniforms held


def _uniform_receipt(flow,s,msg):
    # Validate before applying the mirror update. A late receipt may not restore a previous stack.
    if (not s or s.handler!=66996 or s.waiting!='rules' or 'uniformBefore' not in s.ctx
            or (msg.get('questId'),msg.get('op'))!=(66996,'hand-over') or msg.get('accepted') is not True
            or msg.get('cleared') or msg.get('completeFlag')):
        return False
    old=s.ctx['uniformBefore']
    active=flow.mirror.active.get(66996) or {}
    if active.get('seq')!=2 or active.get('uniformMask')!=old or active['vars'][:2]!=_uniform_vars(old):
        return False
    new=old | (1<<(s.ctx['base']-1009141))
    e=msg.get('entry') or {}
    v=e.get('vars') or []
    if isinstance(v,dict):
        v=quest_vars(v)
    if e.get('quest')!=66996 or e.get('slot')!=active.get('slot'):
        return False
    if new==255:
        return e.get('seq')==3 and list(v[:2])==[0,0]
    return (e.get('seq')==2 and (e.get('counters') or {}).get('uniformMask')==new
            and list(v[:2])==_uniform_vars(new))


_SCRIBE_NPCS={
    0:(351,1008969,4725177,[0,1]),
    1:(351,1010078,5033980,[2]),
    2:(351,1009959,5041518,[6]),
    255:(130,1008700,4620906,[9]),
}
_FOURTH_NPCS={
    0:(130,1009961,5046210,[0,1]),
    1:(351,1010078,5033980,[2]),
    2:(156,1009962,5045511,[4]),
    3:(156,1009966,5045552,[12]),
    5:(156,1009112,5404448,[39]),
    255:(351,1010078,5033980,[40]),
}
_TRAITOR_NPCS={0:(155,1006444,4261568,[0,1]),255:(155,1006444,4261568,[25])}
_SNOW_NPCS={0:(155,1006444,4261568,[0,1]),1:(155,1010001,5036005,[2]),
            2:(155,1009996,5036018,[8]),3:(155,1010054,5041719,[14]),255:(155,1009996,5036018,[27])}


def _snow_clip(it,scene,clip):
    return (it and [x.get('scene') for x in it['playPlan']]==[scene]
            and [x.get('scene') for x in it['scenes']]==[scene]
            and not it['scenes'][0].get('fadeOutWithoutFadeIn')
            and [c.get('id') for c in it['scenes'][0].get('cutscenes',[])]==[clip])


def _snow_return(flow,qid=65611):
    scene,clip=(26,612) if qid==65611 else (12,623)
    active=flow.mirror.active.get(qid) or {}
    return (flow.table.territory==155 and active.get('seq')==5 and qid not in flow.mirror.completed
            and (flow.plans.get(qid) or {}).get('trial') and flow.scene_docs
            and _snow_clip(flow.scene_docs.interaction(qid,5,actor_id=5020000,trigger='duty-entry'),scene,clip))


_HARRIERS_NPCS={0:(155,1009996,5036018,[0,1,2]),1:(155,1009997,5036019,[5]),
                2:(155,1010148,5040252,[8]),4:(155,1010149,5040285,[19]),
                6:(155,1010150,5040289,[33]),7:(155,1010151,5040290,[36]),255:(155,1010191,5040743,[41])}
_COUNCIL_NPCS={0:(155,1010191,5040743,[0,1]),1:(155,1010191,5040743,[2]),
               2:(133,1009130,4867572,[4]),3:(133,1000460,3854439,[6,7]),
               4:(133,1009130,4867572,[10]),255:(132,1010010,5054069,[11])}
_SCHOLAR_NPCS={0:(351,1010147,5034809,[0,1]),2:(156,1010039,5035260,[9]),
               255:(351,1010147,5034809,[15,16])}
_ICE_NPCS={0:(351,1008969,4725177,[0,1]),1:(155,1009996,5036018,[2,3]),
           2:(155,1009996,5036018,[5]),3:(155,1010054,5041719,[7]),255:(155,1010042,5036060,[13])}
# No verified QB101 instance. Only the synthetic replay opts into the prompt.
# The client has not confirmed the three prerequisite clears or recovery from scene 3.
_PILLARS_OFFLINE_ONLY=True
_PILLARS_NPCS={0:(351,1008969,4725177,[0,1]),1:(351,1010844,5580789,[3]),255:(145,1010845,5572612,[6])}
_MARSHAL_OFFLINE_ONLY=True
_MARSHAL_NPCS={0:(351,1008969,4725177,[0,1]),1:(351,1010045,5041832,[2]),
               2:(147,1010533,5110417,[5]),3:(147,1010046,5041818,[6]),255:(147,1010063,5041822,[11,12])}
# 66726 stops at the ward by default. The EObjs nearly coincide, so neither
# nearest-target selection nor a raw client range event identifies the step.
# Each row is (actor, instance, op, final scene sent to the host, next seq).
_MOOGLE_SITES = {
    (0, 'npc'): (1000692, 1170796, 'accept', 0, 1),
    (1, 'npc'): (1008275, 4491746, 'talk', 2, 2),
    (2, 'range'): (5000000, 4500856, 'range', 3, 3),
    (3, 'npc'): (1008276, 4491855, 'talk', 8, 4),
    (4, 'npc'): (1008276, 4491855, 'escort-retry', 17, 4),
    (4, 'eobj'): (2003347, 4550125, 'interact', 0, 5),   # host selects scene 9 or 10
    (5, 'npc'): (1008277, 4491865, 'talk', 20, 6),
    (6, 'eobj'): (2003046, 4516242, 'interact', 25, 7),
    (8, 'arrival'): (5020000, 1067, 'scene-finished', 32, 255),
    (255, 'npc'): (1007862, 4307834, 'complete', 35, None),
}


def _moogle_enabled(plans):
    return (bool(getattr(plans, 'moogle_enabled', None)) and plans.moogle_enabled() and _dawn_enabled(plans)
            and bool((plans.get(66726) or {}).get('trial')))


def _moogle_trial_stage(flow, seq):
    front = getattr(flow, 'station_front', None)
    enabled = getattr(flow.plans, 'moogle_trial_enabled', None)
    zone = 153 if seq == 255 else 152
    active = flow.mirror.active.get(66726) or {}
    values = active.get('vars')
    return (seq in (7, 8, 255) and enabled is not None and enabled() and _moogle_enabled(flow.plans)
            and flow.table.territory == zone and getattr(front, 'evflow', None) is flow
            and getattr(getattr(front, 'a', None), 'territory', None) == zone
            and getattr(front, 'in_world', False) and not getattr(front, 'zoning', True)
            and not getattr(front, 'in_duty_zone', False) and getattr(front, 'duty_director', None) is None
            and 66725 in flow.mirror.completed and 66726 not in flow.mirror.completed
            and active.get('seq') == seq and isinstance(values, list) and len(values) == 6
            and all(type(v) is int and 0 <= v <= 255 for v in values) and not (values[0] & 15))


def _moogle_placed(flow, s, closing=False):
    seq, kind = s.ctx['seq'], s.ctx['moogleKind']
    row = _MOOGLE_SITES.get((seq, kind))
    if (not row or not _moogle_enabled(flow.plans) or 66726 in flow.mirror.completed or not flow.scene_docs):
        return False
    actor, site = row[:2]
    if seq == 8:
        return (_moogle_trial_stage(flow, seq) and s.target == flow.player_id and s.arg == 152
                and s.ev_type == ep.EVENT_TYPE['EnterTerritory'])
    if seq == 255:
        return _moogle_trial_stage(flow, seq) and _dawn_placed(flow, s, 153, actor, site)
    if kind == 'npc':
        return _dawn_placed(flow, s, 133 if seq < 2 else 152, actor, site)
    front = getattr(flow, 'station_front', None)
    if (flow.table.territory != 152 or getattr(front, 'evflow', None) is not flow
            or getattr(getattr(front, 'a', None), 'territory', None) != 152
            or not getattr(front, 'in_world', False) or getattr(front, 'zoning', True)):
        return False
    pos = getattr(front, 'pos', None)
    try:
        if len(pos) != 3 or not all(math.isfinite(x) for x in pos):
            return False
        if kind == 'range':
            import range_flow as rg
            point = s.ctx['mooglePoint']
            return (s.target == flow.player_id and s.arg == site and rg.on() and rg.fallback_on()
                    and rg.key_of(point) == (66726, 2, site) and point['territory'] == 152
                    and point['eventType'] == rg.TYPE_WITHIN and point['shape'] == 'box'
                    and point.get('_inv') and rg.contains(point, pos) and not rg._counter_done(flow.mirror, point))
        obj = s.ctx['moogleObj']
        fixed = next((o for o in flow.table.doc.get('eobjs', []) if o['instanceId'] == site), None)
        return (fixed is not None and obj.get('instanceId') == site and obj.get('eobjBaseId') == fixed['eobjBaseId'] == actor
                # The host retires the arrival marker before the scene-9 return.
                # Its bound session may finish but cannot issue another request.
                and ((closing and s.ctx.get('moogleFeedback') == 9) or s.target == (1 << 32) | site
                     or (s.target == flow.table.entity_of.get(('eobj', site))
                     and flow.table.spawned.get(s.target) == ('eobj', obj)))
                and math.dist(pos, fixed['position']) <= 6.0)
    except (KeyError, IndexError, TypeError, ValueError, OverflowError):
        return False


def _moogle_ready(flow, s):
    if not _moogle_placed(flow, s):
        return False
    seq = s.ctx['seq']
    if not seq:
        return _available(flow.plans, flow.mirror, 66726)
    active = flow.mirror.active.get(66726) or {}
    values = active.get('vars')
    return (66725 in flow.mirror.completed and active.get('seq') == seq
            and isinstance(values, list) and len(values) == 6
            and all(type(v) is int and 0 <= v <= 255 for v in values) and not (values[0] & 15))


def _moogle_interaction(flow, s, head):
    seq, kind = s.ctx['seq'], s.ctx['moogleKind']
    actor = _MOOGLE_SITES[seq, kind][0]
    doc = flow.scene_docs.get(66726) or {}
    chosen = [it for it in doc.get('interactions', ()) if it['sequence'] == seq
              and it['actor']['id'] == actor and it.get('headScene') == head]
    chain = {0: [0, 1], 24: [24, 25]}.get(head, [head])
    if len(chosen) != 1 or any([r['scene'] for r in chosen[0][k]] != chain for k in ('scenes', 'playPlan')):
        return None
    # Never let generic talk inference grant progress or duty credit.
    return dict(chosen[0], completesStep=False)


def _moogle_request(s):
    seq, kind = s.ctx['seq'], s.ctx['moogleKind']
    actor, site, action, scene, _ = _MOOGLE_SITES[seq, kind]
    message = dict(type='quest-op', op=action, questId=66726, seq=seq, scene=scene, result=1,
                   npc=actor if kind == 'npc' else 0, eobj=actor if kind == 'eobj' else 0, instance=site)
    if kind == 'range':
        message.update(levelRow=site, listener=actor, territory=152, source='server-pos')
    elif kind == 'arrival':
        message.update(listener=actor, territory=152)
    elif seq == 255:
        message.update(territory=153, choice=-1)
    return message


def _moogle_talk(flow, s, step):
    seq = (flow.mirror.active.get(66726) or {}).get('seq', 0)
    kind = 'eobj' if s.ctx.get('moogleObj') else 'npc'
    s.ctx.update(quest=66726, seq=seq, moogleKind=kind)
    if _moogle_ready(flow, s):
        if seq == 4:
            # Retry and arrival both require a field decision before any feedback.
            flow._rules(s, step, _moogle_request(s))
            return
        head = 24 if seq == 6 else _MOOGLE_SITES[seq, kind][3]
        it = _moogle_interaction(flow, s, head)
        if it:
            flow._scene_begin(s, step, it, 'moogle')
            return
    flow._finish(s, step, result=0)


def _moogle_return(flow, s, scene, params):
    if len(params) < 2 or any(type(x) is not int or not 0 <= x <= 0xffffffff for x in params):
        return False
    if scene == 35:
        return (s.ctx['seq'] == 255 and list(params[:-2]) in ([1], [1, 0], [1, 0xffffffff])
                and _moogle_ready(flow, s))
    if list(params[:-2]) != ([1] if scene == 0 else []):
        return False
    if scene == 1 or s.ctx['seq'] == 4:
        # The host already decided these. They can only close the current event.
        expected = {1: 1, 9: 5, 10: 4, 17: 4}.get(scene)
        return (expected is not None and (scene == 1 or s.ctx.get('moogleFeedback') == scene)
                and _moogle_placed(flow, s, closing=True)
                and (flow.mirror.active.get(66726) or {}).get('seq') == expected)
    return _moogle_ready(flow, s)


def _moogle_actions(flow, s, sst):
    run = s.ctx['run']
    if run.cur in (3, 25, 32):
        s.ctx['trialFadeZone'] = 152
    seq, kind = s.ctx['seq'], s.ctx['moogleKind']
    returned = s.ctx.pop('moogleReturned', None)
    if seq == 255:
        if not run.done:
            return not sst.rules
        if (returned != 35 or not sst.finished or not run.outcome.get('rewardTaken')
                or [r['op'] for r in sst.rules] != ['complete'] or not _moogle_ready(flow, s)):
            return False
        sst.rules[:] = [_moogle_request(s)]
    elif sst.rules:
        if (seq != 0 or run.cur != 1 or run.done or returned != 0 or not run.outcome.get('offerAccepted')
                or [op['op'] for op in sst.rules] != ['accept'] or not _moogle_ready(flow, s)):
            return False
        sst.rules[:] = [_moogle_request(s)]
    elif run.done and seq not in (0, 4):
        if not sst.finished or returned != _MOOGLE_SITES[seq, kind][3] or not _moogle_ready(flow, s):
            return False
        sst.rules.append(_moogle_request(s))
    return True


def _trial_field_update(flow, msg, entry, qid):
    # A journal update may reflect the clear only inside its own bound instance.
    if qid == 66726:
        cfc, zone, old, new = 66, 1067, 7, 8
        enabled = getattr(flow.plans, 'moogle_trial_enabled', None)
        if not _moogle_enabled(flow.plans):
            return False
    else:
        cfc, zone, old, new = 72, 281, 1, 255
        enabled = getattr(flow.plans, 'leviathan_enabled', None)
    front = getattr(flow, 'station_front', None)
    active = flow.mirror.active.get(qid) or {}
    values = entry.get('vars')
    return (enabled is not None and enabled() and msg.get('questId', qid) == qid
            and flow.table.territory == zone and getattr(getattr(front, 'a', None), 'territory', None) == zone
            and getattr(front, 'in_duty_zone', False) and getattr(getattr(front, 'duty_director', None), 'cfc', None) == cfc
            and active.get('seq') == old and entry.get('seq') == new and entry.get('quest') == qid
            and type(entry.get('slot')) is int and entry['slot'] == active['slot']
            and isinstance(values, list) and len(values) == 6 and all(type(x) is int and 0 <= x <= 255 for x in values)
            and not (values[0] & 15) and not msg.get('cleared') and not msg.get('completeFlag') and not msg.get('reward')
            and msg.get('accepted', True) is True and not msg.get('error'))


def _moogle_reply(flow, s, msg):
    if (not s or s.handler != 66726 or s.waiting != 'rules' or type(msg.get('ctx')) is not int
            or msg.get('type') != 'quest-result' or msg.get('questId') != 66726 or type(msg.get('accepted')) is not bool
            or msg.get('updated')):
        return False
    seq = s.ctx['seq']
    row = _MOOGLE_SITES[seq, s.ctx['moogleKind']]
    active = flow.mirror.active.get(66726) or {}
    if (msg.get('op') != row[2] or active.get('seq', 0) != seq or 66726 in flow.mirror.completed):
        return False
    entry = msg.get('entry')
    if seq in (8, 255) and (not _moogle_trial_stage(flow, seq) or msg.get('slot', -1) not in (-1, active['slot'])):
        return False
    if seq == 255 and msg['accepted']:
        return entry is None and msg.get('cleared') is True and msg.get('completeFlag') is True
    if msg.get('cleared') or msg.get('completeFlag') or msg.get('reward'):
        return False
    if not msg['accepted']:
        return entry is None
    values = entry.get('vars') if isinstance(entry, dict) else None
    return (isinstance(values, list) and len(values) == 6 and all(type(v) is int and 0 <= v <= 255 for v in values)
            and (seq != 8 or not (values[0] & 15))
            and entry.get('quest') == 66726 and type(entry.get('seq')) is int and entry['seq'] == row[4]
            and type(entry.get('slot')) is int and 0 <= entry['slot'] < ep.QUEST_SLOTS
            and msg.get('slot', -1) in (-1, entry['slot']) and (not seq or entry['slot'] == active['slot']))


def _moogle_feedback(flow, s, step, msg):
    head = None
    if msg['accepted']:
        head = 17 if msg['op'] == 'escort-retry' else 9
    elif msg['op'] == 'interact' and msg.get('reason') in ('escort-waiting', 'escort-lost'):
        head = 10
    it = _moogle_interaction(flow, s, head) if head and _moogle_placed(flow, s) else None
    if it:
        s.ctx['moogleFeedback'] = head
        flow._scene_begin(s, step, it, 'moogle-feedback')
    else:
        flow._finish(s, step, result=0)


def _trial_restore(flow, s, step):
    # These exits fade without an in-scene restore. Reuse the existing no-VFX
    # finish path after EventFinish; a real zone transition owns its own fade.
    zone = s.ctx.pop('trialFadeZone', None)
    if not zone:
        return
    front = getattr(flow, 'station_front', None)
    if (flow.table.territory == zone and getattr(getattr(front, 'a', None), 'territory', None) == zone
            and getattr(front, 'in_world', False) and not getattr(front, 'zoning', True)):
        from travel_flow import after_finish_steps
        fade, = after_finish_steps('scene', zone, discover=False)
        step.packets.append((fade.name, fade.opcode, fade.payload))


def _leviathan_ready(flow, seq):
    front = getattr(flow, 'station_front', None)
    active = flow.mirror.active.get(66897)
    zone = flow.table.territory
    return (bool(getattr(flow.plans, 'leviathan_enabled', None)) and flow.plans.leviathan_enabled()
            and bool((flow.plans.get(66897) or {}).get('trial'))
            and 66896 in flow.mirror.completed and 66897 not in flow.mirror.completed
            and (active is None if seq == 0 else active is not None and active.get('seq') == seq)
            and (zone in (129, 198) if seq == 255 else seq in (0, 1) and zone == 135 and flow.mirror.level >= 50)
            and getattr(front, 'evflow', None) is flow and getattr(getattr(front, 'a', None), 'territory', None) == zone
            and front.in_world and not front.zoning and not getattr(front, 'in_duty_zone', False)
            and getattr(front, 'duty_director', None) is None)


def _leviathan_reply(flow, s, msg):
    if (not s or s.handler != 66897 or s.waiting != 'rules' or type(msg.get('ctx')) is not int
            or msg.get('type') != 'quest-result' or msg.get('questId') != 66897
            or type(msg.get('accepted')) is not bool or msg.get('updated')):
        return False
    seq, entry = s.ctx['seq'], msg.get('entry')
    if (seq not in (0, 255) or not _leviathan_ready(flow, seq)
            or (msg.get('op'), flow.table.territory) != (('accept', 135) if seq == 0 else ('complete', 198))):
        return False
    if seq == 255 and msg['accepted']:
        return (entry is None and msg.get('cleared') is True and msg.get('completeFlag') is True
                and msg.get('slot', -1) in (-1, flow.mirror.active[66897]['slot']))
    if msg.get('cleared') or msg.get('completeFlag') or msg.get('reward'):
        return False
    if not msg['accepted']:
        return entry is None
    values = entry.get('vars') if isinstance(entry, dict) else None
    return (isinstance(values, list) and len(values) == 6 and all(type(v) is int and 0 <= v <= 255 for v in values)
            and entry.get('quest') == 66897 and type(entry.get('seq')) is int and entry['seq'] == 1
            and type(entry.get('slot')) is int and 0 <= entry['slot'] < 30
            and all(other.get('slot') != entry['slot'] for other in flow.mirror.active.values()))


def _thunder_ready(flow, seq):
    active = flow.mirror.active.get(69421) or {}
    if (not getattr(flow.plans, 'thunder_enabled', None) or not flow.plans.thunder_enabled()
            or flow.table.territory != 152 or 69421 in flow.mirror.completed
            or not (flow.plans.get(69421) or {}).get('trial') or active.get('seq', 0) != seq):
        return False
    if seq in (1, 2, 3, 4):
        values = active.get('vars')
        return bool(values and type(values[0]) is int and 0 <= values[0] <= 255 and not values[0] & 15)
    return seq in (0, 5, 6, 255)


def _thunder_reply(s, msg):
    # A duty result is a separate, host-owned update. Never turn a delayed
    # scene or a repeated finish into a second journal change.
    if (not s or s.handler != 69421 or s.waiting != 'rules' or type(msg.get('ctx')) is not int
            or msg.get('questId') != 69421 or type(msg.get('accepted')) is not bool):
        return False
    op, nxt = {0: ('accept', 1), 1: ('talk', 2), 2: ('talk', 3), 3: ('talk', 4),
               4: ('range', 5), 6: ('scene-finished', 255), 255: ('complete', None)}.get(s.ctx.get('seq'), (None, None))
    entry = msg.get('entry')
    if op is None or msg.get('op') != op:
        return False
    if not msg['accepted']:
        return entry is None and not msg.get('cleared') and not msg.get('completeFlag')
    if nxt is None:
        return entry is None and msg.get('cleared') is True and msg.get('completeFlag') is True
    return (isinstance(entry, dict) and entry.get('quest') == 69421 and type(entry.get('seq')) is int
            and entry['seq'] == nxt and not msg.get('cleared') and not msg.get('completeFlag'))


_TRIAL_DIALOGUES={66897:{},69421:{},69415:_MISSION_NPCS,66728:_WHITE_TRAIL_NPCS,66882:_THEFT_NPCS,66883:_INQUIRY_NPCS,66888:_CARAVAN_NPCS,66895:_GATE_NPCS,66979:_UNREST_NPCS,69419:_UPRISING_NPCS,66993:_RECRUITMENT_NPCS,66995:_FROST_NPCS,66996:_UNIFORM_NPCS,65588:_SCRIBE_NPCS,65589:_FOURTH_NPCS,65605:_TRAITOR_NPCS,65611:_SNOW_NPCS,65613:_HARRIERS_NPCS,65614:_COUNCIL_NPCS,65618:_SCHOLAR_NPCS,65620:_ICE_NPCS,65624:_MARSHAL_NPCS,65899:_PILLARS_NPCS}


def _trial_dialogue_site(flow,s,seq):
    qid=s.handler
    row=_TRIAL_DIALOGUES[qid].get(seq)
    if qid == 66897:
        if not _leviathan_ready(flow, seq):
            return None
        row = flow.plans.leviathan_sites.get((seq, flow.table.territory))
        if not row or not _trial_placed(flow, s, *row[:3]):
            return None
    if qid == 69421:
        if not _thunder_ready(flow, seq):
            return None
        row = flow.plans.thunder_sites.get(seq)
    if qid==65589 and seq==3:
        active=flow.mirror.active.get(qid) or {}
        if (active.get('fourthRange'),active.get('fourthKills'),active.get('fourthMask'))!=(5045803,3,0) or active['vars'][0]!=3:
            return None
    if qid==66996 and seq==2:
        active=flow.mirror.active.get(qid) or {}
        mask=active.get('uniformMask')
        i=(s.ctx.get('base') or 0)-1009141
        if (not 0<=i<8 or type(mask) is not int or not 0<=mask<255 or mask & (1<<i)
                or active['vars'][:2]!=_uniform_vars(mask)):
            return None
        row=(156,1009141+i,4867622+i,[4+3*i,5+3*i])
    if qid==66993 and seq in _RECRUITMENT_GROUPS:
        row=_recruitment_site(flow,s,seq)
    if qid==69419 and seq==1:
        active=flow.mirror.active.get(qid) or {}
        if (active.get('uprisingStarted'),active.get('uprisingKills'))!=(0,0):
            return None
    if qid==66979:
        row=_unrest_site(flow,s,seq)
    if qid==66883 and seq==6:
        recipient=_INQUIRY_DELIVERIES.get(s.ctx.get('base'))
        if not recipient:
            return None
        row,item,delivered=recipient
        cur=tuple((flow.mirror.active.get(qid) or {}).get('vars',[])[:3])
        if cur==delivered or (cur!=_INQUIRY_FULL and cur not in [x[2] for x in _INQUIRY_DELIVERIES.values()]):
            return None
    if (not row or (flow.mirror.active.get(qid) or {}).get('seq',0)!=seq
            or not (flow.plans.get(qid) or {}).get('trial')
            or (flow.table.territory,s.ctx.get('base'))!=row[:2]
            or s.target not in ((1<<32)|row[2],flow.table.entity_of.get(('npc',row[2])))
            or (not seq and not _available(flow.plans,flow.mirror,qid))):
        return None
    return row


# The pursuit (69410) has its own range and enemy handlers. These NPC steps follow it.
# Fields: territory, ENpcBase, placement, allowed scene order, host sequence after the action.
_DAWN_SITES = {
    (69411, 0):   (137, 1007739, 4497684, [0, 1], 255),
    (69411, 255): (212, 1006693, 4497337, [4], None),
    (69412, 0):   (212, 1006693, 4497337, [0, 1, 2], 1),
    (69412, 1):   (212, 1006693, 4497337, [3], 255),
    (69412, 255): (156, 1006530, 4264514, [4, 5], None),
    (69413, 0):   (156, 1006530, 4264514, [0, 1], 1),
    (69413, 1):   (140, 1003785, 3985698, [2], 2),
    (69413, 2):   (212, 1006693, 4497337, [4], 255),
    (69413, 255): (132, 1000168, 1141151, [6], None),
    (66725, 0):   (132, 1000168, 1141151, [0, 1], 1),
    (66725, 1):   (205, 1003027, 3877984, [2], 255),
    (66725, 255): (133, 1000692, 1170796, [8], None),
}
_DAWN_QUESTS = frozenset(qid for qid, _ in _DAWN_SITES)


def _dawn_enabled(plans):
    # The chase plan is installed only after its trial data and switches pass.
    return (all(os.environ.get(key) == '1' for key in ('OF_DAWN', 'OF_CHASE', 'OF_SCENES_NEW',
            'OF_QUEST_ALLOW_HANDOVER', 'OF_QUEST_VARS', 'OF_QUEST_RANGE', 'OF_QUEST_EVENT_ENEMIES'))
            and bool((plans.get(69410) or {}).get('trial')))


def _dawn_placed(flow, s, territory, base, site):
    return _dawn_enabled(flow.plans) and _trial_placed(flow, s, territory, base, site)


def _trial_placed(flow, s, territory, base, site):
    front = getattr(flow, 'station_front', None)
    npc = s.ctx.get('npc')
    if (not npc or s.ctx.get('base') != base
            or flow.table.by_instance.get(site) is not npc or (npc.get('enpcBaseId'), npc.get('instanceId')) != (base, site)
            or (s.target != ((1 << 32) | site) and (flow.table.entity_of.get(('npc', site)) != s.target
                or flow.table.spawned.get(s.target) != ('npc', npc)))
            or flow.table.territory != territory or getattr(front, 'evflow', None) is not flow
            or getattr(getattr(front, 'a', None), 'territory', None) != territory
            or not getattr(front, 'in_world', False) or getattr(front, 'zoning', True)):
        return False
    here, there = getattr(front, 'pos', None), npc.get('position')
    try:
        return len(here) == len(there) == 3 and math.dist(here, there) <= 6.0
    except (TypeError, ValueError, OverflowError):
        return False


def _dawn_site(flow, s, seq):
    qid = s.handler
    row = _DAWN_SITES.get((qid, seq))
    if (not row or qid in flow.mirror.completed or not _dawn_placed(flow, s, *row[:3])
            or (not seq and not _available(flow.plans, flow.mirror, qid))
            or (seq and (flow.mirror.active.get(qid) or {}).get('seq') != seq)):
        return None
    if (qid, seq) == (69412, 255):
        values = flow.mirror.active[qid].get('vars') or []
        if len(values) != 6 or values[1] >> 4 != 1:
            return None
    return row


def _dawn_interaction(flow, s, seq):
    qid = s.handler
    row = _dawn_site(flow, s, seq)
    it = flow.scene_docs.interaction(qid, seq, actor_id=row[1]) if row and flow.scene_docs else None
    if (not it or not it.get('completesStep') or it.get('headScene') != row[3][0]
            or any([p['scene'] for p in it[k]] != row[3] for k in ('scenes', 'playPlan'))):
        return None
    if (qid, seq) == (69412, 255):
        paid = flow.mirror.active[qid].get('reportTradeConfirmed', 0)
        if (paid not in (0, row[1]) or [sc['role'] for sc in it['scenes']] != ['item-hand-over', 'reward']
                or [item.get('eventItemId') for item in it.get('tradeItems', [])] != [2002997]):
            return None
        if paid:
            return dict(it, headScene=5, scenes=it['scenes'][1:], playPlan=[dict(scene=5, playAfter=None, when=None)])
        return dict(it, tradeItems=[dict(eventItemId=2002997, count=1)])
    return it


def _dawn_return(flow, s, scene, params):
    qid, seq = s.handler, s.ctx['seq']
    row = _DAWN_SITES[qid, seq]
    if (scene not in row[3] or len(params) < 2
            or any(type(x) is not int or not 0 <= x <= 0xffffffff for x in params)):
        return False
    values = list(params[:-2])
    if seq == 0 and scene != 0:
        # The host accepted the offer before these dialogue-only scenes.
        return (not values and _dawn_placed(flow, s, *row[:3])
                and (flow.mirror.active.get(qid) or {}).get('seq') == row[4])
    if not _dawn_site(flow, s, seq):
        return False
    if (qid, seq) == (69412, 255):
        paid = flow.mirror.active[qid].get('reportTradeConfirmed', 0)
        if scene == 4:
            return not paid and values == [1]
        if paid != row[1]:
            return False
    if seq == 255:
        choices = [o['itemId'] for o in flow.plans.get(qid)['rewards']['optionalItems']]
        return (len(values) == 2 and values[0] == 1 and len(choices) == 4
                and (values[1] in range(4) or values[1] in choices))
    return values == ([1] if not seq else [])


def _dawn_action(flow, s, rules):
    qid, seq = s.handler, s.ctx['seq']
    row = _dawn_site(flow, s, seq)
    if not row or len(rules) != 1:
        return False
    op = rules[0]
    action = {0:'accept', 255:'complete'}.get(seq, 'talk')
    scene = row[3][0]
    if (qid, seq) == (69412, 255):
        if flow.mirror.active[qid].get('reportTradeConfirmed') == row[1]:
            scene = 5
        else:
            action = 'hand-over'
            if op.get('raw') != [1] or op.get('items') != [dict(eventItemId=2002997, count=1)]:
                return False
            op['eventItem'] = 2002997
    if (op.get('op'), op.get('questId'), op.get('npc'), s.ctx.pop('dawnScene', None)) != (action, qid, row[1], scene):
        return False
    op.update(seq=seq, scene=scene, instance=row[2], result=1)
    s.ctx['dawnOp'] = action
    return True


def _dawn_reply(flow, s, msg):
    if (not s or s.handler not in _DAWN_QUESTS or s.waiting != 'rules'
            or msg.get('questId') != s.handler or type(msg.get('ctx')) is not int
            or type(msg.get('accepted')) is not bool or msg.get('op') != s.ctx.get('dawnOp')):
        return False
    qid, seq = s.handler, s.ctx['seq']
    entry = msg.get('entry')
    if not msg['accepted']:
        return entry is None and not msg.get('cleared') and not msg.get('completeFlag') and not msg.get('reward')
    if msg['op'] == 'complete':
        return entry is None and msg.get('cleared') is True and msg.get('completeFlag') is True
    active = flow.mirror.active.get(qid)
    if (not isinstance(entry, dict) or entry.get('quest') != qid or type(entry.get('seq')) is not int
            or type(entry.get('slot')) is not int or not 0 <= entry['slot'] < ep.QUEST_SLOTS
            or msg.get('slot', -1) not in (-1, entry['slot'])
            or (seq and (not active or active['slot'] != entry['slot'] or active['seq'] != seq))
            or msg.get('cleared') or msg.get('completeFlag') or msg.get('reward')):
        return False
    if msg['op'] == 'hand-over':
        values = entry.get('vars')
        return (entry['seq'] == 255 and entry.get('reportTradeConfirmed') == 1006530
                and isinstance(values, list) and len(values) == 6 and all(type(v) is int and 0 <= v <= 255 for v in values)
                and values[1] >> 4 == 1 and not msg.get('updated') and not active.get('reportTradeConfirmed'))
    return entry['seq'] == _DAWN_SITES[qid, seq][4] and not entry.get('reportTradeConfirmed')


_CHASE_NPCS={
    (0,1006693):(4497337,[0,1]),
    (1,1007722):(4497327,[2]),
    (2,1006273):(4258385,[3]),
    (2,1032973):(8308401,[4]),
    (3,1006309):(4258213,[5]),
    (3,1006306):(4258196,[6]),
    (4,1006305):(4258062,[7]),
    (5,1007738):(4500963,[8]),
    (5,1006305):(4258062,[12]),
    (6,1007738):(4500963,[13]),
    (255,1007752):(4497680,[14]),
    (255,1007739):(4497684,[15]),
}
_CHASE_OPTIONAL={4,8,12,15}


def _chase_npc(flow,s,seq):
    base=s.ctx.get('base')
    row=_CHASE_NPCS.get((seq,base))
    act=flow.mirror.active.get(69410) or {}
    if (not row or act.get('seq',0)!=seq or flow.table.territory!=(212 if seq<2 else 137)
            or not (flow.plans.get(69410) or {}).get('trial')
            or s.target not in ((1<<32)|row[0],flow.table.entity_of.get(('npc',row[0])))
            or (not seq and not _available(flow.plans,flow.mirror,69410))):
        return None
    if os.environ.get('OF_DAWN') == '1' and not _dawn_placed(flow, s, flow.table.territory, base, row[0]):
        return None
    if seq==3:
        mask=act.get('chaseMask')
        if mask not in (0,1,2) or mask & (1 if base==1006309 else 2):
            return None
    if seq==5 and base==1007738 and act.get('chaseStarted')!=1:
        return None
    return row


_JOIN_NPCS={
    (66335,0):(154,1006240,4256812,[0,1],0),
    (66335,1):(154,1007541,4300021,[3],0),
    (66335,255):(154,1002780,3656535,[7,8],2000861),
    (66336,0):(154,1002780,3656535,[0,1],0),
    (66336,1):(132,1000100,1140490,[2,3],2000630),
    (66336,2):(132,1000146,1141124,[4,5],2000630),
    (66336,3):(133,1000248,1141267,[6,7],2000630),
    (66336,255):(133,1006263,4258824,[8,9],2000630),
    (66337,0):(133,1006263,4258824,[0,1],0),
    (66337,4):(133,1006263,4258824,[5],0),
    (66337,255):(212,1006688,4259223,[6],0),
}


def _join_npc(flow,s,seq):
    qid=s.handler
    row=_JOIN_NPCS.get((qid,seq))
    act=flow.mirror.active.get(qid) or {}
    if (not row or act.get('seq',0)!=seq or flow.table.territory!=row[0]
            or not (flow.plans.get(qid) or {}).get('trial') or s.ctx.get('base')!=row[1]
            or s.target not in ((1<<32)|row[2],flow.table.entity_of.get(('npc',row[2])))
            or (not seq and not _available(flow.plans,flow.mirror,qid))):
        return None
    if qid==66335 and seq==1 and (act.get('joinStarted')!=1 or act['vars'][0] not in (0,1)):
        return None
    if row[4]:
        state=act['vars'][1],act.get('reportTradeConfirmed',0)
        if state!=(16,0) and not (seq==255 and state==(0,row[1])):
            return None
    return row


def _floating_npc(flow,s,seq):
    qid=s.handler
    npc,site,end=(1006242,4256814,[4]) if qid==66322 else (1006241,4256813,[14,15])
    act=flow.mirror.active.get(qid) or {}
    if (seq not in (0,255) or act.get('seq',0)!=seq or flow.table.territory!=154
            or os.environ.get('OF_FLOATING')!='1' or not (flow.plans.get(qid) or {}).get('trial')
            or s.ctx.get('base')!=npc or s.target not in ((1<<32)|site,flow.table.entity_of.get(('npc',site)))
            or (not seq and not _available(flow.plans,flow.mirror,qid))):
        return None
    if seq and qid==66323:
        if (act['vars'][1],act.get('reportTradeConfirmed')) not in ((5,0),(0,npc)):
            return None
        if act.get('reportTradeConfirmed')==npc:
            end=[15]
    return npc,site,end if seq else [0,1]


# Item counts are per recipient from getNpcTradeItemInfo. In 66310 the
# report scene mentions ITEM0 too, but accepts only the single ITEM1.
_BEACON_ROUTES={
    (66292,0):(145,1006196,4250571,[0,1],0,0,0),
    (66292,1):(145,2001965,4269998,[2],2000604,1,16),
    (66292,255):(145,1006196,4250571,[4,5],2000935,1,16),
    (66310,0):(153,1000332,2366523,[0,1],0,0,0),
    (66310,2):(153,1000332,2366523,[2,3],2000612,4,64),
    (66310,3):(153,1000590,1146551,[4,5],2000612,4,64),
    (66310,255):(153,1006680,4255738,[6,7],2000613,1,1),
}


def _beacon_route(flow,s,seq):
    qid=s.handler
    active=flow.mirror.active.get(qid) or {}
    row=_BEACON_ROUTES.get((qid,seq))
    kind='eobj' if seq==1 else 'npc'
    if (not row or flow.table.territory!=row[0] or os.environ.get('OF_BEACON')!='1'
            or active.get('seq',0)!=seq or not (flow.plans.get(66292) or {}).get('trial')
            or s.ctx.get('eobj' if seq==1 else 'base')!=row[1]
            or s.target not in ((1<<32)|row[2],flow.table.entity_of.get((kind,row[2])))
            or (not seq and not _available(flow.plans,flow.mirror,qid))):
        return None
    if seq:
        state=active['vars'][1],active.get('reportTradeConfirmed',0)
        if state!=(row[6],0) and not (seq==255 and state==(0,row[1])):
            return None
    return row


def _milkroot_route(flow,s,seq):
    active=flow.mirror.active.get(66246) or {}
    row={0:(1000540,2339530,[0,1]),1:(1000766,2332547,[2]),2:(2001902,4268415,[3]),
         255:(1000540,2339530,[5,6])}.get(seq)
    kind='eobj' if seq==2 else 'npc'
    if (not row or flow.table.territory!=152 or os.environ.get('OF_MILKROOT')!='1'
            or active.get('seq',0)!=seq or not (flow.plans.get(66246) or {}).get('trial')
            or (s.ctx.get('eobj') if seq==2 else s.ctx.get('base'))!=row[0]
            or (s.target!=((1<<32)|row[1]) and flow.table.entity_of.get((kind,row[1]))!=s.target)
            or (not seq and not _available(flow.plans,flow.mirror,66246))):
        return None
    if seq:
        state=active['vars'][1],active.get('reportTradeConfirmed',0)
        if state not in {1:[(0,0)],2:[(16,0)],255:[(1,0),(0,1000540)]}[seq]:
            return None
    return row


# 65808: item 0 exchanges for item 1. Only a host-confirmed report can reopen just the reward.
def _exchange_route(flow,s,seq):
    if not sf.exchange_enabled() or not flow.scene_docs:
        return None
    row={0:(212,1005116,4170055,[0],None),1:(141,1001425,2465082,[1,2],2000461),
         255:(212,1005116,4170055,[3,4],2000462)}.get(seq)
    active=flow.mirror.active.get(65808) or {}
    if (not row or active.get('seq',0)!=seq or flow.table.territory!=row[0] or s.ctx.get('base')!=row[1]
            or (s.target!=((1<<32)|row[2]) and flow.table.entity_of.get(('npc',row[2]))!=s.target)
            or (not seq and not _available(flow.plans,flow.mirror,65808))):
        return None
    if seq:
        pair=active['vars'][1],active.get('reportTradeConfirmed',0)
        if pair not in ([(16,0)] if seq==1 else [(1,0),(0,1005116)]):
            return None
    return row


# 66047: the gridanian wait site has a Level row but no territorial placement.
_SPEECHES={(0,1005116):(212,4170055,[0,1]), (1,1003785):(140,3985698,[2]),
           (2,2001690):(133,4106969,[7]), (2,2001691):(131,4106943,[9]),
           (2,1001029):(129,4054953,[10,11]), (255,1005122):(212,4170056,[33])}


def speech_ready(flow,s,seq,actor,site,head):
    route=_SPEECHES.get((seq,actor))
    active=flow.mirror.active.get(66047) or {}
    kind='eobj' if actor in (2001690,2001691) else 'npc'
    if (not route or not (flow.plans.get(66047) or {}).get('trial')
            or (flow.table.territory,site,head)!=(route[0],route[1],route[2][0])
            or (s.target!=((1<<32)|site) and flow.table.entity_of.get((kind,site))!=s.target)
            or active.get('seq',0)!=seq):
        return False
    if not seq:
        return _available(flow.plans,flow.mirror,66047)
    return seq!=2 or (qv is not None and qv.target_done(active,66047,actor) is False)


# Issuer in the Sands, recruiting officer in the city, then that officer's report.
_COMPANY_NPCS={
    66216:(1004884,4148860,132,1002394,3975025,19),
    66217:(1004885,4148862,128,1002388,4058244,20),
    66218:(1004883,4148861,130,1002391,3643460,18)}


def _letter_route(flow,s,seq):
    qid=s.handler
    row={(66280,0):(152,1000580,1146516,[0,1]),(66280,255):(132,1000168,1141151,[7,8]),
         (66282,0):(132,1000168,1141151,[0,1]),(66282,1):(140,1003785,3985698,[2]),
         (66282,2):(212,1006688,4259223,[3]),(66282,255):(212,1006688,4259223,[4])}.get((qid,seq))
    active=flow.mirror.active.get(qid) or {}
    if (not row or flow.table.territory!=row[0] or active.get('seq',0)!=seq or s.ctx.get('base')!=row[1]
            or not (flow.plans.get(qid) or {}).get('trial') or os.environ.get('OF_SYLPH_LETTER')!='1'
            or (not seq and not _available(flow.plans,flow.mirror,qid))
            or s.target not in ((1<<32)|row[2],flow.table.entity_of.get(('npc',row[2])))):
        return None
    if qid==66280 and seq==255 and (active['vars'][1],active.get('reportTradeConfirmed')) not in ((16,0),(0,1000168)):
        return None
    return row


def _lookout_feedback(flow,step):
    if (flow.open or not flow.scene_docs or flow.table.territory!=152 or os.environ.get('OF_SYLPH_LETTER')!='1'
            or not (flow.plans.get(66280) or {}).get('trial')
            or (flow.mirror.active.get(66280) or {}).get('seq')!=255):
        return
    it=flow.scene_docs.interaction(66280,1,actor_id=2001957)
    if not it or it['completesStep'] or [r['scene'] for r in it['playPlan']]!=[3]:
        return
    s=Session('Quest',66280,flow.player_id,ev_type=ep.EVENT_TYPE['Emote'],arg=22,quest=66280,seq=1)
    flow._start(s,step)
    flow._scene_begin(s,step,it,'lookout-feedback')


def _toto_ready(flow,seq):
    return (flow.table.territory==153 and (flow.mirror.active.get(66050) or {}).get('seq',0)==seq
            and 66050 not in flow.mirror.completed and bool((flow.plans.get(66050) or {}).get('trial'))
            and os.environ.get('OF_DUTY_TOTO_TRIAL')=='1' and os.environ.get('OF_DUTY')=='1'
            and os.environ.get('OF_DUTY_COMBAT')!='0' and os.environ.get('OF_SCENES_NEW')=='1')


def _toto_route(flow,s,seq):
    row={0:(1000590,1146551,[0,1]),1:(1000393,1506869,[2]),2:(1000393,1506869,[3]),
         3:(1000393,1506869,[4]),255:(1000590,1146551,[5])}.get(seq)
    if (not row or not _toto_ready(flow,seq) or s.ctx.get('base')!=row[0]
            or (not seq and not _available(flow.plans,flow.mirror,66050))
            or s.target not in ((1<<32)|row[1],flow.table.entity_of.get(('npc',row[1])))):
        return None
    return row


_AMBUSH_SITES={
    66311:{0:(1000332,2366523,[0]),1:(1006219,4255714,[1]),2:(1000332,2366523,[2]),
           3:(1006679,4255747,[3]),4:(1006679,4255747,[4]),255:(1000332,2366523,[5])},
    66314:{0:(1006226,4251868,[0,1]),1:(1006228,4253223,[2]),2:(1006228,4253223,[3]),255:(1006215,4251866,[4])}}
_AMBUSH_STAGE={66311:3,66314:1}


def _ambush_route(flow,s,seq):
    qid=s.handler
    row=_AMBUSH_SITES[qid].get(seq)
    active=flow.mirror.active.get(qid) or {}
    if (not row or flow.table.territory!=(153 if qid==66311 else 146) or active.get('seq',0)!=seq
            or s.ctx.get('base')!=row[0] or os.environ.get('OF_AMBUSH')!='1'
            or not all((flow.plans.get(i) or {}).get('trial') for i in _AMBUSH_SITES)
            or (not seq and not _available(flow.plans,flow.mirror,qid))
            or s.target not in ((1<<32)|row[1],flow.table.entity_of.get(('npc',row[1])))):
        return None
    if seq==_AMBUSH_STAGE[qid] and (active.get('ambushStarted'),active.get('ambushMask'))!=(0,0):
        return None
    return row


# A same-stage contest has no dialogue advance. Only the rules host can
# install the report stage after the player has returned from the instance.
_CONTEST_SITES = {
    # territory, NPC, instance, scene, scene role, operation
    0: (135, 1006264, 4259850, 0, 'offer', 'accept'),
    1: (135, 1006265, 4259892, 2, 'quest-battle-prompt', 'battle-enter'),
    255: (137, 1006266, 4258355, 5, 'reward', 'complete'),
}


# These are the advancing NPC interactions only. Reminders, separate duty guides,
# return scenes, and the three quest emotes do not provide NPC completion receipts.
_FINALE_NPCS = {
    (66573, 0, 1006578): (140, 4265821, 0),
    (66573, 255, 1006638): (147, 4268906, 2),
    (69408, 0, 1006638): (147, 4268906, 0),
    (69408, 1, 1006647): (147, 4269927, 2),
    (69408, 255, 1006646): (147, 4269938, 25),
    (69409, 0, 1006646): (147, 4269938, 0),
    (69409, 1, 1006657): (147, 4270118, 2),
    (69409, 255, 1006657): (147, 4270118, 13),
    (70058, 0, 1006657): (147, 4270118, 0),
    (70058, 1, 1006668): (147, 4270160, 2),
    (70058, 255, 1006692): (212, 4259227, 36),
    (66711, 0, 1006693): (212, 4497337, 0),
    (66711, 1, 1007533): (212, 4497361, 2),
    (66711, 1, 1007534): (212, 4497356, 3),
    (66711, 1, 1007531): (212, 4497357, 4),
    (66711, 1, 1007530): (212, 4309304, 5),
    (66711, 1, 1007478): (212, 4330030, 6),
    (66711, 255, 1007722): (212, 4497327, 8),
}
_FINALE_QUESTS = frozenset(row[0] for row in _FINALE_NPCS)


def _finale_npc_action(flow, s, msg):
    qid, npc, op = msg.get('questId'), msg.get('npc'), msg.get('op')
    seq = {'accept': 0, 'talk': 1, 'complete': 255}[op]
    row = _FINALE_NPCS.get((qid, seq, npc))
    scene, values = s.ctx.pop('finaleReturn', (None, []))
    if (not row or s.handler != qid or s.ctx.get('quest') != qid or s.ctx.get('base') != npc
            or (flow.table.territory, (s.ctx.get('npc') or {}).get('instanceId'), scene) != row
            or s.target not in ((1 << 32) | row[1], flow.table.entity_of.get(('npc', row[1])))
            or (not seq and (values != [1] or not _available(flow.plans, flow.mirror, qid)))
            or (seq and (flow.mirror.active.get(qid) or {}).get('seq') != seq)
            or (seq == 1 and (values or msg.get('seq') != seq))
            or qid in flow.mirror.completed):
        return False
    if op == 'complete':
        options = [v['itemId'] for v in flow.plans.get(qid)['rewards']['optionalItems']]
        if options:
            if (len(values) != 2 or values[0] != 1 or values[1] != msg.get('choice')
                    or not (0 <= values[1] < len(options) or values[1] in options)):
                return False
        elif values in ([1], [1, 0], [1, 0xffffffff]):
            msg['choice'] = -1
        else:
            return False
    msg.update(seq=seq, instance=row[1], scene=scene, result=1)
    return True


_ARCHON_SITES = {
    0: (212, 1006690, 4259225, [0, 1], 'accept'),
    1: (140, 1006578, 4265821, [2], 'talk'),
    2: (140, 1006633, 4265831, [3], 'talk'),
    255: (140, 1006578, 4265821, [12], 'complete'),
}


def _archon_site(flow, s, seq):
    row = _ARCHON_SITES.get(seq)
    if (not row or not flow.scene_docs or not (flow.plans.get(70057) or {}).get('trial')
            or qbp is None or not qbp.quest_served(70057) or 70057 in flow.mirror.completed
            or (not seq and not _available(flow.plans, flow.mirror, 70057))
            or (seq and (flow.mirror.active.get(70057) or {}).get('seq') != seq)
            or (flow.table.territory, s.ctx.get('base'), (s.ctx.get('npc') or {}).get('instanceId')) != row[:3]
            or s.target not in ((1 << 32) | row[2], flow.table.entity_of.get(('npc', row[2])))):
        return None
    return row


def _archon_confirmed(flow, s, scene, params):
    # The two trailing words belong to the quest handler, never a confirmation.
    if len(params) < 2 or any(type(x) is not int or not 0 <= x <= 0xffffffff for x in params):
        return False
    values = list(params[:-2])
    if scene == 7:
        # A positive client return is still to be measured. No empty/implicit Yes.
        reply = s.ctx.get('qbPrompt') or {}
        return (values == [1] and qbp is not None and qbp.archon_prompt_ready(flow, s, s.ctx['run'])
                and reply.get('phase') == 'replied' and reply.get('accepted') is True
                and type(reply.get('ctx')) is int and (reply.get('kind'), reply.get('qb'), reply.get('scene')) == (11, 5060, 7))
    if scene == 12:
        return len(values) == 2 and values[0] == 1 and values[1] in (0, 1, 2, 3, 3183, 3191, 27677, 5826)
    return (scene == 0 and values == [1]) or (scene in (1, 2, 3, 11) and not values)


def _archon_action(flow, s, sst):
    seq, run = s.ctx['seq'], s.ctx['run']
    if seq == 3:
        if len(sst.rules) != 1 or not run.done:
            return False
        op = sst.rules[0]
        if tuple(op.get(k) for k in ('op', 'questId', 'questBattleId', 'seq', 'eobj', 'instance')) != (
                'battle-enter', 70057, 5060, 3, 2002252, 4301817):
            return False
        op.update(npc=0, kind=11, scene=7, result=1)
        return True
    row = _archon_site(flow, s, seq)
    if not row:
        return False
    if seq == 0 and not run.done and run.cur == 1 and run.outcome.get('offerAccepted'):
        # Keep the offer pending until the actual QuestAccepted scene returns.
        if len(sst.rules) != 1 or sst.rules[0].get('op') != 'accept':
            return False
        s.ctx['archonOffer'] = sst.rules.pop()
        return True
    if seq == 0 and run.done and not sst.rules and 'archonOffer' in s.ctx:
        sst.rules.append(s.ctx.pop('archonOffer'))
    if not run.done or len(sst.rules) != 1:
        return False
    op = sst.rules[0]
    if (op.get('questId'), op.get('op'), op.get('npc')) != (70057, row[4], row[1]):
        return False
    op.update(seq=seq, scene=row[3][-1], instance=row[2], result=1)
    return True


def _contest_ready(plans):
    docs = getattr(plans, 'scene_docs', None)
    if not docs or qbp is None or not qbp.quest_served(66347):
        return False
    for seq, (zone, npc, site, scene, role, _) in _CONTEST_SITES.items():
        st = plans.step(66347, seq)
        it = docs.interaction(66347, seq, actor_id=npc, min_rank=2)
        if (not st or [(n.get('territoryId'), n.get('enpcBaseId'), n.get('levelRow'))
                      for n in st.get('targetEnpc', [])] != [(zone, npc, site)]
                or not it or it.get('headScene') != scene
                or it.get('playPlan') != [dict(scene=scene, playAfter=None, when=None)]
                or [(p.get('scene'), p.get('role'), (p.get('startsQuestBattle') or {}).get('questBattleId'))
                    for p in it.get('scenes', [])] != [(scene, role, 59 if seq == 1 else None)]):
            return False
    return True


def _contest_route(flow, s, seq):
    row = _CONTEST_SITES.get(seq)
    active = flow.mirror.active.get(66347)
    if seq == 0:
        if not _available(flow.plans, flow.mirror, 66347):
            return None
    elif not active or active['seq'] != seq or not _contest_ready(flow.plans):
        return None
    if (not row or 66347 in flow.mirror.completed or not flow.scene_docs
            or flow.table.territory != row[0] or s.ctx.get('base') != row[1]
            or (s.ctx.get('npc') or {}).get('instanceId') != row[2]
            or s.target not in ((1 << 32) | row[2], flow.table.entity_of.get(('npc', row[2])))):
        return None
    return row


def _pursuit_route(flow,s,seq):
    row={0:(1000590,1146551,[0,1]),1:(1006199,4250806,[2]),2:(1006201,4250811,[3]),
         3:(1006201,4250811,[6]),4:(1006203,4250774,[8]),255:(1000590,1146551,[11])}.get(seq)
    active=flow.mirror.active.get(69398) or {}
    if (not row or flow.table.territory!=153 or active.get('seq',0)!=seq or s.ctx.get('base')!=row[0]
            or not (flow.plans.get(69398) or {}).get('trial') or qbp is None or not qbp.quest_served(69398)
            or (not seq and not _available(flow.plans,flow.mirror,69398))
            or (seq==2 and active.get('pursuitStarted')!=0)
            or s.target not in ((1<<32)|row[1],flow.table.entity_of.get(('npc',row[1])))):
        return None
    return row


def _wilred_route(flow,s,seq):
    active=flow.mirror.active.get(66318) or {}
    obj=s.ctx.get('eobj')
    base=obj or s.ctx.get('base')
    if seq==1:
        if stn is None or not stn.wilred_ready(flow,base) or bool(obj)!=(base>=2000000):
            return None
        site,scene,_=stn.WILRED_CLUES[base]
        row=(base,site,[scene])
    else:
        row={0:(1006215,4251866,[0,90]),2:(1006215,4251866,[10,11]),
             3:(1006230,4253834,[13]),255:(1006215,4251866,[22])}.get(seq)
    if (not row or base!=row[0] or flow.table.territory!=146 or active.get('seq',0)!=seq
            or not (flow.plans.get(66318) or {}).get('trial') or qbp is None or not qbp.quest_served(66318)
            or (not seq and not _available(flow.plans,flow.mirror,66318))
            or (seq in (2,3) and active['vars'][1]!=(17 if seq==2 else 0))
            or s.target not in ((1<<32)|row[1],flow.table.entity_of.get(('eobj' if obj else 'npc',row[1])))):
        return None
    return row


def _wilred_trade():
    return [dict(eventItemId=i,count=1) for i in (2000974,2000973)]


def _claxio_route(flow,s,seq):
    row={0:(1000580,1146516,[0,90]),1:(1002937,3775547,[2]),2:(1000580,1146516,[3]),
         3:(1002998,3853930,[4]),255:(1000580,1146516,[11])}.get(seq)
    if (not row or flow.table.territory!=152 or (flow.mirror.active.get(66260) or {}).get('seq',0)!=seq
            or not (flow.plans.get(66260) or {}).get('trial') or qbp is None or not qbp.quest_served(66260)
            or (not seq and not _available(flow.plans,flow.mirror,66260)) or s.ctx.get('base')!=row[0]
            or (s.target!=((1<<32)|row[1]) and flow.table.entity_of.get(('npc',row[1]))!=s.target)):
        return None
    return row


def _company_route(flow,s,qid,seq):
    active=flow.mirror.active.get(qid) or {}
    if (active.get('seq',0)!=seq or not (flow.plans.get(qid) or {}).get('trial')
            or (not seq and not _available(flow.plans,flow.mirror,qid))):
        return None
    issuer,origin,city,officer,office,report=_COMPANY_NPCS[qid]
    if seq==2:
        if (active['vars'][1]>>4!=1 or qbp is None or not qbp.quest_served(qid)):
            return None
        battle,zone,npc,site,scene,_,_=qbp.COMPANY_BATTLES[qid]
    elif seq in (1,255):
        zone,npc,site,scene=city,officer,office,1 if seq==1 else report
    elif seq==0:
        zone,npc,site,scene=212,issuer,origin,0
    else:
        return None
    if (flow.table.territory!=zone or s.ctx.get('base')!=npc
            or (s.target!=((1<<32)|site) and flow.table.entity_of.get(('npc',site))!=s.target)):
        return None
    return site,scene


def _disguise_route(flow,session,seq):
    route=_DISGUISE.get((seq,session.ctx['base']))
    active=flow.mirror.active.get(66110) or {}
    if (not route or flow.table.territory!=(212 if seq==255 else 145)
            or active.get('seq',0)!=seq or not (flow.plans.get(66110) or {}).get('trial')
            or (not seq and not _available(flow.plans,flow.mirror,66110))):
        return None
    site,path,bit=route
    if session.target!=((1<<32)|site) and flow.table.entity_of.get(('npc',site))!=session.target:
        return None
    if bit:
        mask=active.get('campTalkMask',0)
        if (type(mask)!=int or not 0<=mask<32 or mask&bit
                or mask.bit_count()!=(active['vars'][0]&15)):
            return None
    equipped=getattr(flow,'equipped_item',lambda slot:0)
    wearing=seq not in (1,3) or (equipped(3),equipped(6))==(2995,3306)
    return site,path,wearing


class EventFlow:
    """One per zone connection. Feed it client events; it returns Steps."""

    def __init__(self, table, plans, mirror, shops=None, *, shop_scenes=SHOP_SCENES, shop_reply='play', talk_scene=0,
                 default_scene_kinds=None, attune_scene=None, aetheryte_dest=None, log=None, scene_docs=None):
        if default_scene_kinds is None:     # E19: DefaultTalk + SwitchTalk (OF_SWITCHTALK_SCENE=0: DefaultTalk only)
            default_scene_kinds = default_talk_kinds()
        self.table, self.plans, self.mirror, self.shops = table, plans, mirror, shops or {}
        # E16: SceneRun hook. Only in OF_SCENES_NEW=1 mode (plans.scenes_new); in the default mode scene_docs is ignored and the E13/E14
        # flat scene lists are played exactly as before.
        self.scene_docs = scene_docs if (scene_docs is not None and getattr(plans, 'scenes_new', False) and sf is not None) else None
        if self.scene_docs is not None:
            plans.scene_docs = self.scene_docs
        arr_events.attach(self)
        self.shop_scenes, self.shop_reply, self.talk_scene = shop_scenes, shop_reply, talk_scene
        self.default_scene_kinds = default_scene_kinds
        self.attune_scene = attune_scene
        self.aetheryte_dest = aetheryte_dest or {}
        self.open = {}            # handler id -> Session
        self.player_id = 0        # E14: the front sets the player actor id (target of starts that name no object)
        self._ctx = itertools.count(1)
        self.log = log or (lambda s: None)
        if intro is not None:
            intro.install(plans, self.log)   # E26-intro (OF_QUEST_INTRO=1 only)
        if tm is not None:
            tm.install(self, served_capabilities())   # E27-handover (OF_QUEST_TRADE_MULTI=1 only)

    # ---- plumbing
    def _start(self, s, step):
        step.packets.append(pk('EventStart', ep.event_start(s.target, s.handler, s.ev_type, 0, s.arg)))
        self.open[s.handler] = s

    def _finish(self, s, step, result=FINISH_RESULT):
        if (s.waiting == 'cast' and s.ctx.get('stationCast')
                and (s.handler in (65605,65610,65613,65618) or s.handler in getattr(self.plans, 'arr_events', ())
                     or s.ctx['stationCast'].get('mode') == 'msq-batch')):
            step.packets.append(stn.cast_packet(s.ctx.pop('stationCast')['row'],False))
            result=0
        if s.ctx.pop('attune_pending', None) is not None:
            step.packets.append(('ActorControl', 921, struct.pack('<HxxIIIII', 15, 0x219, 4, 19, 0, 0)))
            result = 0
        run = s.ctx.get('run')
        if run is not None:
            run.done = True       # the SceneRun must never send its own EventFinish after this one
        step.packets.append(pk('EventFinish', ep.event_finish(s.handler, s.ev_type, result, s.arg)))
        step.finished.append(s.handler)
        if s.handler in (66726, 66897):
            _trial_restore(self, s, step)
        self.open.pop(s.handler, None)
        parent = s.ctx.get('parent')      # E20: a nested event (SwitchTalk -> DefaultTalk) closes its outer event right after itself
        if parent is not None and self.open.get(parent.handler) is parent:
            self._finish(parent, step, result)

    # ---- E16 SceneRun hook (OF_SCENES_NEW=1)
    def _scene_begin(self, s, step, it, mode):
        """Play interaction `it` through scene_flow.SceneRun inside session `s`. EventFlow already sent the EventStart (_start), so the run's
        start() is not used: its first scene is played directly and the run is marked started. Exactly one EventFinish closes the session."""
        table_flags = sft.for_interaction(s.ctx['quest'], it, notes=step.notes) if sft is not None else None   # E26-cutflags: None = today's flags
        run = sf.SceneRun(s.ctx['quest'], it, s.handler, s.target, ev_type=s.ev_type, arg=s.arg, npc=s.ctx.get('base'), cutscene_flags=cutscene_flags(),
                          scene_flags=table_flags)
        run.started = True
        s.ctx.update(run=run, mode='scene', sceneMode=mode, ruleQueue=[], deferred=None)
        if table_flags:
            step.notes.append('sceneflags: quest %d table flags %s (OF_QUEST_SCENE_FLAGS, INFERRED 3.3 reference values)' % (
                s.ctx['quest'], {k: '%#x' % v for k, v in sorted(table_flags.items())}))
        step.notes.append('quest %d seq %d: SceneRun over interaction actor %s (%s), plan %s' % (
            s.ctx['quest'], it['sequence'], it['actor']['id'], it.get('confidence'), [p['scene'] for p in it['playPlan']]))
        if not it['playPlan']:
            step.notes.append('interaction has no scene: started and finished')
            self._finish(s, step)
            return
        sst = sf.SceneStep()
        run._play(sst, it['playPlan'][0]['scene'])
        s.waiting = 'return'
        s.return_since = time.monotonic()
        self._scene_apply(s, step, sst)

    def _scene_apply(self, s, step, sst):
        """Merge a SceneStep. Rules messages are sent one at a time (each with a ctx, like _rules); the packets the run produced after them
        (next EventPlay or its EventFinish) are held until the rules host accepts, so a refusal can still end the event with result 0."""
        run = s.ctx['run']
        if s.handler in (66897, 69421) and s.ctx.get('seq') == 0:
            # Scene 0 is the offer. Commit only after the accepted scene (1) returns.
            if sst.rules:
                if (run.cur != 1 or run.done or not run.outcome.get('offerAccepted')
                        or [op['op'] for op in sst.rules] != ['accept']):
                    self._finish(s, step, result=0)
                    return
                s.ctx['trialOffer'] = sst.rules.pop()
                if s.handler == 66897:
                    s.ctx['trialFadeZone'] = 135
            elif run.done:
                offer = s.ctx.pop('trialOffer', None)
                if not offer or not sst.finished:
                    self._finish(s, step, result=0)
                    return
                sst.rules.append(offer)
        if stn is not None and s.ctx.get('eobj') is not None:   # E26-stations (OF_QUEST_EOBJ=1 only: no other path sets ctx['eobj'])
            sst = stn.rewrite_rules(s, sst)
        if s.ctx.get('quest') == 66087 and not s.ctx.get('eobj') and (sst.rules or sst.outcome.get('guideConfirmed')):
            seq,base=s.ctx['seq'],s.ctx['base']
            active=self.mirror.active.get(66087) or {}
            valid=(active.get('seq',0)==seq and self.table.territory==s.ctx['shadowZone']
                   and s.target==((1<<32)|s.ctx['shadowSite']))
            if s.ctx['sceneMode']=='command-room-entry':
                valid=valid and not sst.rules and os.environ.get('OF_ROOM_WARP')=='1'
            else:
                expected={0:('accept',1001353),1:('hand-over',1004002),255:('complete',1004003)}.get(seq)
                valid=valid and expected and [(op.get('op'),op.get('npc')) for op in sst.rules]==[expected]
                if valid and seq==0:
                    valid=_available(self.plans,self.mirror,66087)
                if valid and seq==1:
                    op=sst.rules[0]
                    valid=active['vars'][1] >> 4 == 1 and op.get('raw')==[1] and op.get('seq')==1
                    op.update(instance=4094165,scene=4,result=1,items=[dict(eventItemId=2000398,count=1)])
            if not valid:
                self._finish(s,step,result=0)
                return
        if 'dungeonSite' in s.ctx and sst.rules:
            dungeon=s.ctx['quest']
            seq=s.ctx['seq']
            active=self.mirror.active.get(dungeon)
            op=sst.rules[0]
            expected={0:'accept',1:'talk',2:'talk',3:'talk',255:'complete'}.get(seq)
            if dungeon==65879 and seq==5:
                expected='talk'
            if not s.ctx['dungeonAdvances']:
                expected=None
            if (not expected or len(sst.rules)!=1 or op.get('op')!=expected or op.get('npc')!=s.ctx['base']
                    or s.target!=((1<<32)|s.ctx['dungeonSite']) or self.table.territory!=s.ctx['dungeonZone']
                    or (not seq and not _available(self.plans,self.mirror,dungeon))
                    or (seq and (not active or active.get('seq')!=seq))):
                self._finish(s,step,result=0)
                return
            op.update(instance=s.ctx['dungeonSite'],seq=seq,scene=s.ctx['dungeonHead'])
            if dungeon==65879 and seq==255:
                op.update(choice=-1)
        if s.ctx.get('quest')==66064 and sst.rules:
            seq=s.ctx['seq']
            active=self.mirror.active.get(66064)
            valid=(self.table.territory==s.ctx['envoyArea'] and s.target==((1<<32)|s.ctx['envoySite'])
                   and len(sst.rules)==1 and not sst.travel)
            op=sst.rules[0]
            valid=valid and op.get('npc')==s.ctx['base']
            if seq==0:
                valid=valid and not active and op.get('op')=='accept' and _available(self.plans,self.mirror,66064)
            else:
                valid=valid and active and active.get('seq')==seq
                if seq in (5,255):
                    letter=2000445 if seq==5 else 2000446
                    if op.get('op')=='hand-over':
                        valid=(valid and op.get('seq')==seq and op.get('raw')==[1]
                               and active['vars'][1]==(17 if seq==5 else 1)
                               and [(i.get('eventItemId'),i.get('count',1)) for i in op.get('items',[])]==[(letter,1)])
                        op.update(instance=s.ctx['envoySite'],scene=16 if seq==5 else 42,items=[dict(eventItemId=letter,count=1)])
                    else:
                        valid=valid and seq==255 and op.get('op')=='complete' and active['vars'][1]==0
                else:
                    valid=valid and op.get('op')=='talk'
            if not valid:
                self._finish(s,step,result=0)
                return
        if s.ctx.get('quest') == 66082:
            seq = s.ctx['seq']
            active = self.mirror.active.get(66082)
            if s.ctx.get('sceneMode')=='command-room-entry' and (active or self.table.territory!=129
                    or not _available(self.plans,self.mirror,66082)):
                sst.outcome.pop('guideConfirmed',None)
            if sst.rules and seq in (5,255):
                op=sst.rules[0]
                letter,zone,recipient = (2000458,133,1000460) if seq==5 else (2000459,131,1001821)
                trade=op.get('op')=='hand-over'
                if (not active or active.get('seq')!=seq or self.table.territory!=zone or op.get('npc')!=recipient
                        or len(sst.rules)!=1 or (not trade and (seq!=255 or op.get('op')!='complete'))
                        or (trade and (op.get('raw')!=[1] or active['vars'][1]!=(17 if seq==5 else 16) or
                            [(x.get('eventItemId'),x.get('count',1)) for x in op.get('items',[])]!=[(letter,1)]))):
                    self._finish(s,step,result=0)
                    return
        if s.ctx.get('quest') == 66081 and run.done:
            active = self.mirror.active.get(66081) or {}
            if s.ctx.get('seq') == 1 and sst.rules:
                if (active.get('seq') != 1 or self.table.territory != 129 or active['vars'][0] & 15
                        or getattr(self,'equipped_item',lambda slot:0)(7) != 3760
                        or [(op.get('op'),op.get('npc')) for op in sst.rules] != [('talk',1001029)]):
                    sst.rules.clear()
            if s.ctx.get('seq') == 255 and (active.get('seq') != 255
                    or self.table.territory != (129 if run.it['headScene']==8 else 198)):
                sst.rules.clear()
                sst.outcome.pop('guideConfirmed',None)
        if s.ctx.get('sceneMode') == 'limsa-letter' and sst.rules:
            active = self.mirror.active.get(66080) or {}
            op = sst.rules[0]
            if (self.table.territory != 128 or active.get('seq') != 1 or active['vars'][1] >> 4 != 1
                    or len(sst.rules) != 1 or op.get('op') != 'hand-over' or op.get('raw') != [1]
                    or (op.get('questId'),op.get('seq'),op.get('npc')) != (66080,1,1003282)):
                self._finish(s, step, result=0)
                return
            op.update(scene=2, instance=4102426, result=1, items=[dict(eventItemId=2000519,count=1)])
        if s.ctx.get('sceneMode') == 'ship-trade' and sst.rules:
            active = self.mirror.active.get(65951) or {}
            op = sst.rules[0]
            if (self.table.territory != 135 or active.get('seq') != 3 or active['vars'][1:3] != [17,16]
                    or len(sst.rules) != 1 or op.get('op') != 'hand-over' or op.get('raw') != [1]):
                self._finish(s, step, result=0)
                return
            op.update(scene=21, instance=3781814, result=1,
                      items=[dict(eventItemId=x['eventItemId'],count=1) for x in op['items']])
        if s.ctx.get('baronTrade') and sst.rules:
            zone,npc,site,scene=s.ctx['baronTrade']
            active=self.mirror.active.get(s.ctx['quest']) or {}
            op=sst.rules[0]
            trade=op.get('op')=='hand-over'
            if (len(sst.rules)!=1 or self.table.territory!=zone or active.get('seq')!=255
                    or op.get('questId')!=s.ctx['quest'] or op.get('npc')!=npc
                    or active['vars'][1]>>4!=int(trade) or op.get('op') not in ('hand-over','complete')
                    or (trade and (op.get('seq')!=255 or (op.get('raw') or [])[:1]!=[1]))):
                self._finish(s,step,result=0)
                return
            if trade:
                op.update(scene=scene,instance=site,result=1)
        if s.ctx.get('quest') in (66280,66282) and sst.rules:
            qid,seq=s.handler,s.ctx['seq']
            row=_letter_route(self,s,seq)
            op=sst.rules[0]
            trade=qid==66280 and seq==255 and (self.mirror.active.get(qid) or {}).get('reportTradeConfirmed')!=1000168
            action='hand-over' if trade else {0:'accept',1:'talk',255:'complete'}.get(seq)
            if (not row or len(sst.rules)!=1 or (op.get('questId'),op.get('op'),op.get('npc'))!=(qid,action,row[1])
                    or (trade and (op.get('raw')!=[1] or op.get('items')!=[dict(eventItemId=2000596,count=1)]))):
                self._finish(s,step,result=0)
                return
            op.update(seq=seq,instance=row[2],scene=8 if qid==66280 and action=='complete' else row[3][0])
            if trade:
                op.update(result=1,eventItem=2000596)
            elif action=='complete':
                op.update(choice=-1)
        if s.ctx.get('quest')==66050 and sst.rules:
            seq=s.ctx['seq']
            row=_toto_route(self,s,seq)
            op=sst.rules[0]
            action={0:'accept',1:'talk',255:'complete'}.get(seq)
            if (not row or not action or len(sst.rules)!=1
                    or (op.get('questId'),op.get('op'),op.get('npc'))!=(66050,action,row[0])):
                self._finish(s,step,result=0)
                return
            op.update(seq=seq,instance=row[1],scene=row[2][0])
        if s.ctx.get('sceneMode')=='ambush' and sst.rules:
            qid,seq=s.handler,s.ctx['seq']
            row=_ambush_route(self,s,seq)
            op=sst.rules[0]
            action={0:'accept',255:'complete'}.get(seq,'talk')
            if (not row or len(sst.rules)!=1 or (op.get('questId'),op.get('op'),op.get('npc'))!=(qid,action,row[0])):
                self._finish(s,step,result=0)
                return
            op.update(seq=seq,instance=row[1],scene=row[2][0])
            if seq==_AMBUSH_STAGE[qid]:
                op.update(result=1)
        if s.ctx.get('quest') == 70057 and (sst.rules or run.done) and not _archon_action(self, s, sst):
            self._finish(s, step, result=0)
            return
        if s.ctx.get('quest') == 66347 and sst.rules:
            seq = s.ctx['seq']
            row = _contest_route(self, s, seq)
            op = sst.rules[0]
            reply = s.ctx.get('qbPrompt') or {}
            if (not row or len(sst.rules) != 1 or (op.get('questId'), op.get('op'), op.get('npc')) != (66347, row[5], row[1])
                    or (seq == 1 and (reply.get('phase') != 'replied' or reply.get('accepted') is not True
                        or reply.get('ctx') is None or reply.get('kind') != 10 or reply.get('scene') != row[3]
                        or reply.get('qb') != 59 or op.get('questBattleId') != 59 or s.ctx.get('promptInstance') != row[2]))):
                self._finish(s, step, result=0)
                return
            op.update(seq=seq, instance=row[2], scene=row[3])
            if seq == 1:
                op.update(kind=10, eobj=0)
            elif seq == 255:
                op.update(choice=-1)
        if s.ctx.get('quest')==69398 and sst.rules:
            seq=s.ctx['seq']
            route=_pursuit_route(self,s,seq)
            op=sst.rules[0]
            reply=s.ctx.get('qbPrompt') or {}
            action={0:'accept',4:'battle-enter',255:'complete'}.get(seq,'talk')
            if (not route or len(sst.rules)!=1 or (op.get('questId'),op.get('op'),op.get('npc'))!=(69398,action,route[0])
                    or (seq==4 and (reply.get('phase')!='replied' or not reply.get('accepted')
                        or reply.get('ctx') is None or reply.get('kind')!=10 or reply.get('scene')!=8
                        or reply.get('qb')!=13 or op.get('questBattleId')!=13 or s.ctx.get('promptInstance')!=4250774))):
                self._finish(s,step,result=0)
                return
            op.update(seq=seq,instance=route[1],scene=route[2][0])
            if seq==2:
                op.update(result=1)
            elif seq==255:
                op.update(choice=-1)
        if s.ctx.get('quest')==66318 and sst.rules:
            seq=s.ctx['seq']
            route=_wilred_route(self,s,seq)
            op=sst.rules[0]
            reply=s.ctx.get('qbPrompt') or {}
            action={0:'accept',1:'interact' if s.ctx.get('eobj') else 'talk',2:'hand-over',3:'battle-enter',255:'complete'}.get(seq)
            if (not route or len(sst.rules)!=1 or (op.get('questId'),op.get('op'))!=(66318,action)
                    or (op.get('eobj') or op.get('npc'))!=route[0]
                    or (action=='interact' and op.get('instance')!=route[1])
                    or (seq==2 and (op.get('raw')!=[1] or op.get('items')!=_wilred_trade()))
                    or (seq==3 and (reply.get('phase')!='replied' or not reply.get('accepted')
                        or reply.get('ctx') is None or reply.get('kind')!=10 or reply.get('scene')!=13
                        or reply.get('qb')!=58 or op.get('questBattleId')!=58 or s.ctx.get('promptInstance')!=4253834))):
                self._finish(s,step,result=0)
                return
            op.update(seq=seq,instance=route[1],scene=route[2][0])
            if seq in (1,2):
                op.update(result=1)
        if s.ctx.get('quest')==66260 and sst.rules:
            seq=s.ctx['seq']
            route=_claxio_route(self,s,seq)
            op=sst.rules[0]
            reply=s.ctx.get('qbPrompt') or {}
            action={0:'accept',1:'talk',2:'talk',3:'battle-enter',255:'complete'}.get(seq)
            if (not route or len(sst.rules)!=1 or (op.get('questId'),op.get('op'),op.get('npc'))!=(66260,action,route[0])
                    or (seq==3 and (reply.get('phase')!='replied' or not reply.get('accepted')
                        or reply.get('ctx') is None or reply.get('kind')!=10 or reply.get('scene')!=4
                        or reply.get('qb')!=57 or op.get('questBattleId')!=57 or s.ctx.get('promptInstance')!=3853930))):
                self._finish(s,step,result=0)
                return
            op.update(seq=seq,instance=route[1],scene=route[2][0])
            if seq==255:
                op.update(choice=-1)
        if s.ctx.get('quest') in _COMPANY_NPCS and sst.rules:
            qid,seq=s.ctx['quest'],s.ctx['seq']
            route=_company_route(self,s,qid,seq)
            action={0:'accept',1:'talk',2:'battle-enter',255:'complete'}[seq]
            op=sst.rules[0]
            reply=s.ctx.get('qbPrompt') or {}
            if (not route or len(sst.rules)!=1 or route[1]!=run.it['headScene']
                    or (op.get('questId'),op.get('op'),op.get('npc'))!=(qid,action,s.ctx['base'])
                    or (seq==2 and (reply.get('phase')!='replied' or not reply.get('accepted')
                        or reply.get('ctx') is None or reply.get('kind')!=10 or reply.get('scene')!=route[1]
                        or reply.get('qb')!=qbp.COMPANY_BATTLES[qid][0] or reply.get('qb')!=op.get('questBattleId')
                        or s.ctx.get('promptInstance')!=route[0]))):
                self._finish(s,step,result=0)
                return
            op.update(seq=seq,instance=route[0],scene=route[1])
            if seq==255:
                op.update(choice=-1)
        if s.ctx.get('quest')==66047 and sst.rules:
            seq=s.ctx['seq']
            actor=s.ctx.get('eobj') or s.ctx['base']
            site=s.ctx.get('eobjInstance') or s.ctx.get('speechSite')
            op=sst.rules[0]
            action={0:'accept',255:'complete'}.get(seq,'interact' if s.ctx.get('eobj') else 'talk')
            if (len(sst.rules)!=1 or not speech_ready(self,s,seq,actor,site,run.it['headScene'])
                    or (op.get('questId'),op.get('op'),op.get('eobj') or op.get('npc'))!=(66047,action,actor)
                    or (actor==1001029 and (not s.ctx.get('speechYes') or not run.done))):
                self._finish(s,step,result=0)
                return
            op.update(seq=seq,instance=site,scene=run.it['headScene'])
            if seq==2:
                op.update(result=1)
            if seq==255:
                op.update(choice=-1)
        if s.ctx.get('sceneMode')=='report-item' and sst.rules:
            qid,seq=s.handler,s.ctx['seq']
            row=_report_item_route(self,s,seq)
            paid=(self.mirror.active.get(qid) or {}).get('reportTradeConfirmed')==_REPORT_ITEMS[qid][1]
            action='accept' if not seq else 'complete' if paid else 'hand-over'
            op=sst.rules[0]
            if (not row or len(sst.rules)!=1 or (op.get('questId'),op.get('npc'),op.get('op'))!=(qid,row[1],action)
                    or (action=='hand-over' and (op.get('raw')!=[1] or op.get('seq')!=255
                        or op.get('items')!=[dict(eventItemId=row[3],count=row[4])]))):
                self._finish(s,step,result=0)
                return
            op.update(seq=seq,instance=row[2],scene=0 if not seq else 3 if paid else 2)
            if qid==66898:
                op.update(result=1)
            if action=='hand-over':
                op.update(result=1,eventItem=row[3])
            elif paid and qid in (69397,66312,66898):
                op.update(choice=-1)
        if s.ctx.get('sceneMode')=='keepsake' and sst.rules:
            seq=s.ctx['seq']
            row=_keepsake_route(self,s,seq)
            op=sst.rules[0]
            paid=(self.mirror.active.get(69396) or {}).get('reportTradeConfirmed')==1006193
            action='complete' if paid else {0:'accept',2:'hand-over',255:'hand-over'}.get(seq,'talk')
            if (not row or len(sst.rules)!=1 or row[2]==[7]
                    or (op.get('questId'),op.get('npc'),op.get('op'))!=(69396,s.ctx['base'],action)
                    or (action=='hand-over' and (op.get('raw')!=[1] or op.get('seq')!=seq
                        or op.get('items')!=[dict(eventItemId=row[3],count=1)]))
                    or (paid and op.get('choice') not in (0,1,2,3))):
                self._finish(s,step,result=0)
                return
            op.update(seq=seq,instance=row[1],scene=9 if paid else row[2][0])
            if action=='hand-over':
                op.update(result=1,eventItem=row[3])
        if s.ctx.get('quest')==65610 and not s.ctx.get('eobj') and sst.rules:
            seq=s.ctx['seq']
            paid=(self.mirror.active.get(65610) or {}).get('reportTradeConfirmed')==1006444
            action='accept' if not seq else 'complete' if paid else 'hand-over'
            op=sst.rules[0]
            if (seq not in (0,255) or not _strike_site(self,s,seq) or len(sst.rules)!=1
                    or (op.get('questId'),op.get('op'),op.get('npc'))!=(65610,action,1006444)
                    or (action=='hand-over' and (op.get('raw')!=[1] or op.get('items')!=[dict(eventItemId=2001470,count=1)]))):
                self._finish(s,step,result=0)
                return
            op.update(seq=seq,instance=4261568,scene=0 if not seq else 22 if paid else 21,result=1)
            if action=='hand-over':
                op.update(eventItem=2001470)
            elif action=='complete':
                op.update(choice=-1)
        if s.ctx.get('quest')==66894 and sst.rules:
            seq=s.ctx['seq']
            paid=(self.mirror.active.get(66894) or {}).get('reportTradeConfirmed')==1006614
            action='accept' if not seq else 'complete' if paid else 'hand-over'
            op=sst.rules[0]
            if (seq not in (0,255) or not _scout_site(self,s,seq) or len(sst.rules)!=1
                    or (op.get('questId'),op.get('op'),op.get('npc'))!=(66894,action,1006614)
                    or (action=='hand-over' and (op.get('raw')!=[1] or op.get('items')!=[dict(eventItemId=2001215,count=2)]))):
                self._finish(s,step,result=0)
                return
            op.update(seq=seq,instance=4266613,scene=0 if not seq else 17 if paid else 16,result=1)
            if action=='hand-over':
                op.update(eventItem=2001215)
        if s.ctx.get('tavern') and sst.rules:
            seq=s.ctx['seq']
            op=sst.rules[0]
            if (len(sst.rules)!=1 or seq not in (0,255) or not _tavern_interaction(self,s,seq)
                    or (op.get('questId'),op.get('op'),op.get('npc'))!=(69395,'complete' if seq else 'accept',1000590)):
                self._finish(s,step,result=0)
                return
            op.update(seq=seq,scene=run.it['headScene'],instance=1146551)
            if seq:
                op.update(choice=-1)
        if s.ctx.get('quest')==66255 and sst.rules:
            seq=s.ctx['seq']
            op=sst.rules[0]
            active=self.mirror.active.get(66255) or {}
            if seq==3:
                if (self.table.territory!=152 or active.get('seq')!=3 or active.get('supplyStarted')!=1
                        or (active['vars'][0]&15)!=4 or len(sst.rules)!=1
                        or (op.get('questId'),op.get('op'),op.get('eobj'),op.get('instance'),op.get('seq'))
                        !=(66255,'interact',2001918,4268643,3)):
                    self._finish(s,step,result=0)
                    return
                op.update(scene=8,result=1)
            else:
                route=_supply_route(self,s,seq)
                paid=active.get('reportTradeConfirmed')==1000580
                action={0:'accept',1:'talk',2:'talk',255:'complete' if paid else 'hand-over'}.get(seq)
                if (not route or len(sst.rules)!=1 or (op.get('questId'),op.get('op'),op.get('npc'))!=(66255,action,s.ctx['base'])
                        or (action=='hand-over' and (op.get('raw')!=[1] or op.get('items')!=[dict(eventItemId=2000578,count=1)]))):
                    self._finish(s,step,result=0)
                    return
                op.update(seq=seq,instance=route[0],scene=13 if paid else route[1][0])
                if action=='hand-over':
                    op.update(eventItem=2000578,result=1)
        if s.ctx.get('quest') in (66882,66888) and s.ctx.get('seq')==2 and sst.rules:
            op=sst.rules[0]
            base,site,scene=stn.LOOKOUTS[s.handler]
            if (not stn.lookout_ready(self,s.handler) or len(sst.rules)!=1
                    or (op.get('questId'),op.get('op'),op.get('eobj'),op.get('instance'),op.get('seq'))
                    !=(s.handler,'interact',base,site,2) or op.get('eventItem')):
                self._finish(s,step,result=0)
                return
            op.update(npc=0,scene=scene,result=1)
        elif s.ctx.get('quest') in (65605,65610,65613,65618) and s.ctx.get('eobj') and sst.rules:
            seq=s.ctx.get('seq')
            base,site,chain,action,_=stn.FIELD_CASTS[s.handler][seq]
            op=sst.rules[0]
            if (not stn.field_cast_ready(self,s) or len(sst.rules)!=1 or s.ctx.get('castDone')!=action
                    or (op.get('questId'),op.get('op'),op.get('eobj'),op.get('instance'),op.get('seq'))
                       !=(s.handler,'interact',base,site,seq)):
                self._finish(s,step,result=0)
                return
            op.update(npc=0,scene=chain[-1],eventAction=action,result=1)
        elif s.ctx.get('quest') in _TRIAL_DIALOGUES and sst.rules:
            seq=s.ctx['seq']
            row=_trial_dialogue_site(self,s,seq)
            op=sst.rules[0]
            uniforms=s.handler==66996 and seq==2
            delivery=uniforms or (s.handler==66883 and seq==6)
            action='hand-over' if delivery else {0:'accept',255:'complete'}.get(seq,'talk')
            if s.handler==65624 and seq==3:
                action='battle-check'
            if (not row or len(sst.rules)!=1 or (op.get('questId'),op.get('op'),op.get('npc'))!=(s.handler,action,row[1])
                    or (s.handler==66979 and (row[3][0] in (5,7,15,17) or row[3][0]!=s.ctx['run'].it['headScene']))):
                self._finish(s,step,result=0)
                return
            op.update(seq=seq,scene=row[3][0],instance=row[2],result=1)
            if s.handler == 66897:
                op.update(scene=row[3][-1], territory=row[0], eobj=0, choice=-1)
            if s.handler in (65899, 69421) and seq == 0:
                op.update(previousScene=0,scene=1)
            if s.handler==65624 and seq==255:
                op.update(scene=12,previousScene=11)
            if s.handler==65620 and seq==1:
                if not s.ctx.pop('iceTalk',False):
                    self._finish(s,step,result=0)
                    return
                op.update(previousScene=2,scene=3)
            if s.handler==65618 and seq==255:
                if not s.ctx.pop('scholarFilm',False):
                    self._finish(s,step,result=0)
                    return
                op.update(previousScene=15,scene=16)
            if s.handler==65614 and seq==3:
                if not s.ctx.pop('councilConfirmed',False):
                    self._finish(s,step,result=0)
                    return
                op.update(previousScene=6,raw=[1],scene=7)
            if uniforms:
                if (op.get('raw')!=[1] or op.get('items')!=[dict(eventItemId=2001315,count=1)]
                        or self.mirror.active[66996].get('uniformMask')!=s.ctx.get('uniformBefore')):
                    self._finish(s,step,result=0)
                    return
                op.update(eventItem=2001315)
            elif delivery:
                item=_INQUIRY_DELIVERIES[row[1]][1]
                cur=tuple(self.mirror.active[66883]['vars'][:3])
                if (op.get('raw')!=[1] or op.get('items')!=[dict(eventItemId=item,count=1)]
                        or cur!=s.ctx.get('inquiryBefore')):
                    self._finish(s,step,result=0)
                    return
                op.update(eventItem=item)
            if seq==255 and not self.plans.get(s.handler)['rewards'].get('optionalItems'):
                op.update(choice=-1)
        if s.handler in _DAWN_QUESTS and sst.rules and not _dawn_action(self, s, sst.rules):
            self._finish(s, step, result=0)
            return
        if s.ctx.get('quest')==69410 and sst.rules:
            seq=s.ctx['seq']
            row=_chase_npc(self,s,seq)
            op=sst.rules[0]
            action={0:'accept',255:'complete'}.get(seq,'talk')
            if (not row or row[1][0] in _CHASE_OPTIONAL or len(sst.rules)!=1
                    or (op.get('questId'),op.get('op'),op.get('npc'))!=(69410,action,s.ctx['base'])):
                self._finish(s,step,result=0)
                return
            op.update(seq=seq,scene=row[1][0],instance=row[0],result=1)
        if s.ctx.get('quest')==66337 and s.ctx.get('seq')==1 and sst.rules:
            op=sst.rules[0]
            if (len(sst.rules)!=1 or self.table.territory!=148 or (self.mirror.active.get(66337) or {}).get('seq')!=1
                    or (op.get('questId'),op.get('op'),op.get('eobj'),op.get('instance'),op.get('seq'))
                    !=(66337,'interact',2001999,4273865,1)):
                self._finish(s,step,result=0)
                return
            op.update(npc=0,scene=3,result=1)
        if s.ctx.get('joinNpc') and sst.rules:
            qid,seq=s.handler,s.ctx['seq']
            row=_join_npc(self,s,seq)
            op=sst.rules[0]
            active=self.mirror.active.get(qid) or {}
            paid=seq==255 and bool(active.get('reportTradeConfirmed'))
            action='accept' if not seq else 'hand-over' if row and row[4] and not paid else 'complete' if seq==255 else 'talk'
            if (not row or len(sst.rules)!=1 or (op.get('questId'),op.get('op'),op.get('npc'))!=(qid,action,row[1])
                    or (qid==66335 and seq==1 and active['vars'][0]!=1)
                    or (action=='hand-over' and (op.get('raw')!=[1] or op.get('items')!=[dict(eventItemId=row[4],count=1)]))):
                self._finish(s,step,result=0)
                return
            op.update(seq=seq,scene=row[3][-1 if paid else 0],instance=row[2],result=1)
            if action=='hand-over':
                op.update(eventItem=row[4])
            elif action=='complete':
                op.update(choice=-1)
        if s.ctx.get('quest') in (66322,66323) and sst.rules:
            qid,seq=s.handler,s.ctx['seq']
            op=sst.rules[0]
            if seq in (1,2):
                base=s.ctx.get('eobj')
                if (not stn.floating_ready(self,qid,base) or len(sst.rules)!=1
                        or (op.get('questId'),op.get('op'),op.get('eobj'),op.get('instance'),op.get('seq'),op.get('eventItem'))
                        !=(qid,'interact',base,stn.FLOATING[base][2],seq,2000616 if base==2001983 else None)):
                    self._finish(s,step,result=0)
                    return
                op.update(scene=stn.FLOATING[base][3],npc=0,result=1)
            else:
                row=_floating_npc(self,s,seq)
                action='accept' if not seq else 'hand-over' if row and row[2]==[14,15] else 'complete'
                if (not row or len(sst.rules)!=1 or (op.get('questId'),op.get('op'),op.get('npc'))!=(qid,action,row[0])
                        or (action=='hand-over' and (op.get('raw')!=[1] or op.get('items')!=[dict(eventItemId=2000617,count=5)]))):
                    self._finish(s,step,result=0)
                    return
                op.update(seq=seq,scene=row[2][0],instance=row[1])
                if action=='hand-over':
                    op.update(eventItem=2000617,result=1)
                elif action=='complete':
                    op.update(choice=-1)
        if s.ctx.get('quest')==66274 and sst.rules:
            seq=s.ctx['seq']
            op=sst.rules[0]
            if seq==1:
                base=s.ctx.get('eobj')
                if (not stn.survey_ready(self,base) or len(sst.rules)!=1
                        or (op.get('questId'),op.get('op'),op.get('eobj'),op.get('instance'),op.get('seq'))
                        !=(66274,'interact',base,stn.SURVEY[base][0],1)):
                    self._finish(s,step,result=0)
                    return
                op.update(scene=stn.SURVEY[base][1],result=1)
            else:
                if (not _survey_npc(self,s,seq) or len(sst.rules)!=1
                        or (op.get('questId'),op.get('op'),op.get('npc'))!=(66274,'complete' if seq else 'accept',1000590)):
                    self._finish(s,step,result=0)
                    return
                op.update(seq=seq,scene=12 if seq else 0,instance=1146551)
        if s.ctx.get('quest')==69394 and sst.rules:
            seq=s.ctx['seq']
            op=sst.rules[0]
            if seq==2:
                base=s.ctx.get('eobj')
                if (not stn.mushroom_ready(self,base) or len(sst.rules)!=1
                        or (op.get('questId'),op.get('op'),op.get('eobj'),op.get('instance'),op.get('seq'))
                        !=(69394,'interact',base,stn.MUSHROOMS[base][0],2)):
                    self._finish(s,step,result=0)
                    return
                op.update(scene=stn.MUSHROOMS[base][1],result=1)
            else:
                route=_mushroom_route(self,s,seq)
                paid=(self.mirror.active.get(69394) or {}).get('reportTradeConfirmed')==1000580
                action={0:'accept',1:'talk',255:'complete' if paid else 'hand-over'}.get(seq)
                if (not route or len(sst.rules)!=1 or (op.get('questId'),op.get('op'),op.get('npc'))!=(69394,action,route[0])
                        or (action=='hand-over' and (op.get('raw')!=[1] or op.get('items')!=[dict(eventItemId=2003005,count=3)]))):
                    self._finish(s,step,result=0)
                    return
                op.update(seq=seq,instance=route[1],scene=10 if paid else route[2][0])
                if action=='hand-over':
                    op.update(eventItem=2003005,result=1)
                elif paid:
                    op.update(choice=-1)
        if s.ctx.get('quest')==66251 and sst.rules:
            seq=s.ctx['seq']
            route=_contact_route(self,s,seq)
            op=sst.rules[0]
            paid=(self.mirror.active.get(66251) or {}).get('reportTradeConfirmed')==1000580
            action={0:'accept',1:'talk',2:'talk',255:'complete' if paid else 'hand-over'}.get(seq)
            if (not route or not action or len(sst.rules)!=1
                    or (op.get('questId'),op.get('op'),op.get('npc'))!=(66251,action,route[0])
                    or (action=='hand-over' and (op.get('raw')!=[1] or op.get('items')!=_CONTACT_ITEMS))):
                self._finish(s,step,result=0)
                return
            op.update(seq=seq,instance=route[1],scene=9 if paid else route[2][0])
            if action=='hand-over':
                op.update(result=1)
        if s.ctx.get('beacon') or s.ctx.get('quest')==66292:
            if sst.rules:
                qid,seq=s.handler,s.ctx['seq']
                row=_beacon_route(self,s,seq)
                op=sst.rules[0]
                paid=seq==255 and bool((self.mirror.active.get(qid) or {}).get('reportTradeConfirmed'))
                action={0:'accept',1:'interact'}.get(seq,'complete' if paid else 'hand-over')
                if (not row or len(sst.rules)!=1 or (op.get('questId'),op.get('op'))!=(qid,action)
                        or (op.get('eobj') or op.get('npc'))!=row[1]
                        or (seq==1 and (op.get('instance'),op.get('eventItem'))!=(row[2],row[4]))
                        or (action=='hand-over' and (op.get('raw')!=[1]
                            or op.get('items')!=[dict(eventItemId=row[4],count=row[5])]))):
                    self._finish(s,step,result=0)
                    return
                op.update(seq=seq,instance=row[2],scene=row[3][-1 if paid else 0])
                if action in ('hand-over','interact'):
                    op.update(eventItem=row[4],result=1)
                    if seq==1:
                        op.update(npc=0)
                elif paid and qid==66292:
                    op.update(choice=-1)
        if s.ctx.get('quest')==66246 and sst.rules:
            seq=s.ctx['seq']
            route=_milkroot_route(self,s,seq)
            op=sst.rules[0]
            paid=(self.mirror.active.get(66246) or {}).get('reportTradeConfirmed')==1000540
            action={0:'accept',1:'talk',2:'interact',255:'complete' if paid else 'hand-over'}.get(seq)
            if (not route or len(sst.rules)!=1 or (op.get('questId'),op.get('op'))!=(66246,action)
                    or (op.get('eobj') or op.get('npc'))!=route[0]
                    or (seq==2 and (op.get('instance'),op.get('eventItem'))!=(4268415,2000571))
                    or (action=='hand-over' and (op.get('raw')!=[1]
                        or op.get('items')!=[dict(eventItemId=2000831,count=1)]))):
                self._finish(s,step,result=0)
                return
            op.update(seq=seq,instance=route[1],scene=6 if paid else route[2][0])
            if action=='hand-over':
                op.update(eventItem=2000831,result=1)
            elif action=='interact':
                op.update(npc=0,result=1)
            elif paid:
                op.update(choice=-1)
        if s.ctx.get('sceneMode')=='exchange' and sst.rules:
            seq=s.ctx['seq']
            route=_exchange_route(self,s,seq)
            op=sst.rules[0]
            paid=(self.mirror.active.get(65808) or {}).get('reportTradeConfirmed')==1005116
            action='accept' if not seq else 'complete' if paid else 'hand-over'
            if (not route or len(sst.rules)!=1
                    or (op.get('questId'),op.get('npc'),op.get('op'))!=(65808,route[1],action)
                    or (action=='hand-over' and (op.get('raw')!=[1] or op.get('seq')!=seq
                        or op.get('items')!=[dict(eventItemId=route[4],count=1)]))):
                self._finish(s,step,result=0)
                return
            op.update(seq=seq,instance=route[2],scene=4 if paid else route[3][0])
            if paid:
                op.update(choice=-1)
            elif seq:
                op.update(result=1)
        if s.ctx.get('quest')==66110 and sst.rules:
            seq=s.ctx['seq']
            route=_disguise_route(self,s,seq)
            op=sst.rules[0]
            action={0:'accept',255:'complete'}.get(seq,'talk')
            if (not route or not route[2] or not run.it['completesStep'] or run.it['headScene']!=route[1][0]
                    or len(sst.rules)!=1 or (op.get('questId'),op.get('npc'),op.get('op'))!=(66110,s.ctx['base'],action)):
                self._finish(s,step,result=0)
                return
            op.update(seq=seq,instance=route[0],scene=route[1][0])
            if seq==255:
                op.update(choice=-1)
        if s.ctx.get('quest') in _CAMP_ROUTES and sst.rules:
            qid,seq=s.ctx['quest'],s.ctx['seq']
            action,actor,site,plan=_CAMP_ROUTES[qid][seq]
            op=sst.rules[0]
            if (len(sst.rules)!=1 or not _camp_ready(self,qid,seq,s.target,site)
                    or run.it['headScene']!=plan[0]
                    or (op.get('questId'),op.get('op'),op.get('eobj') or op.get('npc'))!=(qid,action,actor)
                    or (action=='interact' and (op.get('instance')!=site or op.get('eventItem') is not None))
                    or (action=='hand-over' and (op.get('raw')!=[1] or op.get('items')!=[dict(eventItemId=2000390,count=1)]))):
                self._finish(s,step,result=0)
                return
            op.update(seq=seq,instance=site,scene=plan[0])
            if action in ('hand-over','interact'):
                op.update(result=1)
        if s.ctx.get('quest')==66156 and sst.rules:
            seq=s.ctx['seq']
            active=self.mirror.active.get(66156) or {}
            op=sst.rules[0]
            route={0:('accept',1003929,3967311,0),1:('talk',1005136,4175947,1),
                   2:('interact',2001657,4101645,2),3:('interact',2001658,4101646,5),
                   4:('talk',1005136,4175947,9),5:('talk',1003969,4101683,12),
                   255:('complete',1003929,3967311,16)}.get(seq)
            if (not route or len(sst.rules)!=1 or self.table.territory!=145 or active.get('seq',0)!=seq
                    or (not seq and not _available(self.plans,self.mirror,66156))
                    or (op.get('questId'),op.get('op'),op.get('eobj') or op.get('npc'))!=(66156,*route[:2])
                    or (seq in (2,3) and (op.get('instance')!=route[2] or active['vars'][1]>>4!=int(seq==2)
                        or op.get('eventItem')!=(2000517 if seq==2 else None)))
                    or (s.target!=((1<<32)|route[2]) and self.table.entity_of.get(
                        ('eobj' if seq in (2,3) else 'npc',route[2]))!=s.target)):
                self._finish(s,step,result=0)
                return
            op.update(seq=seq,instance=route[2],scene=route[3])
            if seq in (2,3):
                op.update(result=1)
        if s.ctx.get('quest')==66154 and sst.rules:
            seq=s.ctx['seq']
            active=self.mirror.active.get(66154) or {}
            op=sst.rules[0]
            trade=op.get('op')=='hand-over'
            expected='accept' if not seq else 'hand-over' if trade else 'complete'
            if (len(sst.rules)!=1 or op.get('op')!=expected or op.get('questId')!=66154
                    or op.get('npc')!=1003929 or self.table.territory!=145 or active.get('seq',0)!=seq
                    or (not seq and not _available(self.plans,self.mirror,66154))
                    or (seq and active['vars'][1]>>4!=(3 if trade else 0))
                    or (trade and (op.get('seq')!=255 or (op.get('raw') or [])[:1]!=[1]
                        or [(x.get('eventItemId'),x.get('count')) for x in op.get('items',[])]!=[(2000399,3)]))):
                self._finish(s,step,result=0)
                return
            op.update(seq=seq,instance=3967311,scene=0 if not seq else 19 if trade else 20)
            if trade:
                op.update(result=1)
        if s.ctx.get('quest')==66039 and sst.rules:
            seq=s.ctx['seq']
            active=self.mirror.active.get(66039) or {}
            op=sst.rules[0]
            valid=(len(sst.rules)==1 and op.get('questId')==66039 and self.table.territory==140
                   and active.get('seq',0)==seq)
            if seq==1:
                site=stn.STONE_SITES.get(op.get('eobj'))
                valid=(valid and op.get('op')=='interact' and op.get('seq')==1
                       and site==(op.get('instance'),run.it['headScene']))
                op.update(scene=run.it['headScene'])
            elif seq==255 and op.get('op')=='hand-over':
                valid=(valid and op.get('seq')==255 and op.get('npc')==1002061 and active['vars'][1]>>4==3
                       and (op.get('raw') or [])[:1]==[1]
                       and [(x.get('eventItemId'),x.get('count')) for x in op.get('items',[])]==[(2000369,3)])
                op.update(scene=10,instance=3629834,result=1)
            elif seq==255:
                valid=(valid and op.get('op')=='complete' and op.get('npc')==1002061 and active['vars'][1]>>4==0)
            else:
                valid=(valid and seq==0 and op.get('op')=='accept' and op.get('npc')==1002061)
            if not valid:
                self._finish(s,step,result=0)
                return
        if s.ctx.get('quest')==65843 and s.ctx.get('seq')==1 and sst.rules:
            active=self.mirror.active.get(65843) or {}
            op=sst.rules[0]
            if (self.table.territory!=141 or active.get('seq')!=1 or active['vars'][1]>>4!=1
                    or active['vars'][0]&15 or len(sst.rules)!=1 or op.get('op')!='interact'
                    or (op.get('questId'),op.get('seq'),op.get('eobj'),op.get('instance'),op.get('eventItem'))!=
                        (65843,1,2000268,3505674,2000212)):
                self._finish(s,step,result=0)
                return
            op.update(scene=1,result=1)
        if s.ctx.get('quest') == 65939 and s.ctx.get('seq') in (2,4) and sst.rules:
            seq = s.ctx['seq']
            active = self.mirror.active.get(65939) or {}
            op = sst.rules[0]
            valid = (self.table.territory == 138 and active.get('seq') == seq and len(sst.rules) == 1
                     and op.get('seq') == seq and op.get('questId') == 65939)
            if seq == 2:
                valid = (valid and op.get('op') == 'interact' and op.get('eventItem') == 2000343
                         and active['vars'][1] == 16)
                op.update(scene=2, result=1)
            else:
                valid = (valid and op.get('op') == 'hand-over' and op.get('raw') == [1]
                         and active['vars'][1] == 1)
                op.update(scene=11, instance=3921240, result=1)
            if not valid:
                self._finish(s, step, result=0)
                return
        if s.ctx.get('sceneMode') in ('limsa-qb24', 'limsa-qb29', 'limsa-qb36', 'uldah-qb18', 'uldah-qb38', 'uldah-qb39', 'uldah-qb44','ifrit-qb45') and sst.rules:
            reply = s.ctx.get('qbPrompt') or {}
            qid, seq, battle, scene, zone = {
                'uldah-qb18': (65856, 4, 18, 17, 141),
                'uldah-qb38': (66087, 2, 38, 8, 141),
                'uldah-qb39': (65872, 1, 39, 2, 140),
                'uldah-qb44': (66196, 4, 44, 10, 130),
                'ifrit-qb45': (65879, 2, 45, 8, 145),
                'limsa-qb24': (65950, 3, 24, 4, 135),
                'limsa-qb29': (66005, 4, 29, 19, 134),
                'limsa-qb36': (66080, 2, 36, 4, 138),
            }[s.ctx['sceneMode']]
            active = self.mirror.active.get(qid) or {}
            if (reply.get('phase') != 'replied' or not reply.get('accepted') or reply.get('ctx') is None
                    or reply.get('qb') != battle or reply.get('scene') != scene or self.table.territory != zone
                    or active.get('seq') != seq or (qid in (65856,65872,65950,66080,66087) and active['vars'][0] & 15)
                    or (qid==66196 and (reply.get('kind')!=10 or s.target!=((1<<32)|4088929)
                        or s.ctx.get('base')!=1004621 or s.ctx.get('promptInstance')!=4088929))
                    or (qid==65879 and (reply.get('kind')!=10 or active['vars'][0]&15 or s.ctx.get('eobj')!=2001592
                        or s.ctx.get('eobjInstance')!=4092602 or s.ctx.get('promptInstance')!=4092602))
                    or (qid==66087 and (reply.get('kind')!=10 or s.ctx.get('eobj')!=2001427
                        or s.ctx.get('eobjInstance')!=3978247 or s.ctx.get('promptInstance')!=3978247))
                    or [r.get('op') for r in sst.rules] != ['battle-enter']):
                sst.rules.clear()
            else:
                sst.rules[0]['instance'] = s.ctx['promptInstance']
                if qid==65879:
                    sst.rules[0].update(npc=0,scene=8)
                if qid==66087:
                    sst.rules[0]['npc']=0
        if s.ctx.get('sceneMode') == 'finale-prompt' and sst.rules:
            reply = s.ctx.get('qbPrompt') or {}
            if (reply.get('phase') != 'replied' or reply.get('accepted') is not True or reply.get('kind') != 11
                    or reply.get('qb') != 5061 or reply.get('scene') != 24 or type(reply.get('ctx')) is not int
                    or self.table.territory != 1053 or s.ctx.get('finaleInstance') != 9164247
                    or (self.mirror.active.get(70058) or {}).get('seq') != 6
                    or s.ctx.get('finaleReturn') != (24, [1]) or len(sst.rules) != 1
                    or tuple(sst.rules[0].get(k) for k in ('op', 'questId', 'questBattleId', 'npc', 'seq')) !=
                        ('battle-enter', 70058, 5061, 1039201, 6)):
                self._finish(s, step, result=0)
                return
            sst.rules[0].update(instance=s.ctx['finaleInstance'], eobj=0, kind=11, scene=24, result=1)
        if (s.ctx.get('sceneMode')=='envoy-flight' and s.ctx.get('quest') in (66043,66064,66082) and run.done and sst.finished
                and not sst.rules and sst.outcome.get('envoyArrival') and
                self.table.territory == run.it['pendingArrival']['origin'] and
                (self.mirror.active.get(s.ctx['quest']) or {}).get('seq')==s.ctx['seq']):
            step.rules.append(dict(type='envoy-flight',questId=s.ctx['quest'],instance=s.ctx['eobjInstance'],
                                   scene=sst.outcome['envoyArrival']))
        if (s.ctx.get('sceneMode') == 'garuda-flight' and run.done and sst.finished and not sst.rules
                and sst.outcome.get('flightConfirmed') and self.table.territory == 132
                and (self.mirror.active.get(66055) or {}).get('seq') == 1):
            step.rules.append(dict(type='command',name='trial move 66055'))
        if (s.ctx.get('sceneMode') == 'workshop-ride' and run.done and sst.outcome.get('rideConfirmed')
                and not sst.rules and sst.finished):
            step.rules.append(dict(type='workshop-ride', scene=run.it['headScene']))
        if run.done and sst.outcome.get('towerReady') and not sst.rules and sst.finished:
            step.rules.append(dict(type='escape-move'))
        if (s.ctx.get('sceneMode') == 'escape-entry' and run.done and sst.outcome.get('escapeConfirmed')
                and not sst.rules and sst.finished):
            step.rules.append(dict(type='escape-move'))
        if (s.ctx.get('sceneMode') in ('workshop-entry','command-room-entry') and run.done and sst.outcome.get('guideConfirmed')
                and not sst.rules and sst.finished):
            step.rules.append(dict(type=s.ctx['sceneMode'], questId=s.ctx['quest'], scene=run.it['headScene']))
            if s.ctx['quest']==66087:
                step.rules[-1].update(npc=s.ctx['base'],instance=s.ctx['shadowSite'])
        step.notes += sst.notes
        for t in sst.travel:   # M3: the zone-move target is not in the scene data, nothing is sent to the travel lane
            step.notes.append('scene travel request not sent (%s)' % (t,))
        if s.handler == 66726 and not _moogle_actions(self, s, sst):
            self._finish(s, step, result=0)
            return
        if s.handler == 69421 and s.ctx.get('seq') in (4, 6) and run.done:
            seq = s.ctx['seq']
            if sst.rules or not sst.finished or not _thunder_ready(self, seq):
                self._finish(s, step, result=0)
                return
            op = dict(type='quest-op', questId=69421, seq=seq, npc=0, result=1, territory=152)
            if seq == 4:
                op.update(op='range', scene=12, listener=5000000, levelRow=8361398, instance=8361398, source='server-pos')
            else:
                op.update(op='scene-finished', scene=18, listener=5020000, instance=374)
            sst.rules.append(op)
        rules = list(sst.rules)
        if rules:
            s.ctx['ruleQueue'] = rules[1:]
            s.ctx['deferred'] = (list(sst.packets), list(sst.finished))
            self._rules(s, step, rules[0])
            return
        self._scene_release(s, step, sst.packets, sst.finished)

    def _scene_release(self, s, step, packets, finished):
        run = s.ctx['run']
        step.packets += packets
        step.finished += finished
        if run.done:
            if s.handler in (66726, 66897):
                _trial_restore(self, s, step)
            self.open.pop(s.handler, None)
        else:
            s.waiting = 'return'
            s.return_since = time.monotonic()

    def _scene_rules_answer(self, s, step, msg):
        run = s.ctx['run']
        if not msg.get('accepted'):
            step.notes.append('quest %s %s refused: %s' % (msg.get('questId'), msg.get('op', ''), msg.get('reason')))
            s.ctx['deferred'] = None
            s.ctx['ruleQueue'] = []
            self._finish(s, step, result=0)
            return
        if s.handler == 66726 and not run.done and not _moogle_placed(self, s):
            self._finish(s, step, result=0)
            return
        if s.handler in _DAWN_QUESTS and not run.done:
            row = _DAWN_SITES[s.handler, s.ctx['seq']]
            if (not _dawn_placed(self, s, *row[:3]) or
                    (msg['op'] == 'hand-over' and self.mirror.active[69412].get('reportTradeConfirmed') != 1006530)):
                self._finish(s, step, result=0)
                return
        if s.ctx.get('quest')==65610 and s.ctx['seq']==255 and not run.done:
            active=self.mirror.active.get(65610) or {}
            e=msg.get('entry') or {}
            if ((65610,22) in _UNVERIFIED_TERMINAL_FADE or (msg.get('questId'),msg.get('op'),e.get('quest'),e.get('seq'))!=(65610,'hand-over',65610,255)
                    or (active['vars'][1],active.get('reportTradeConfirmed'))!=(0,1006444)):
                self._finish(s,step,result=0)
                return
        if s.ctx.get('quest')==66894 and s.ctx['seq']==255 and not run.done:
            active=self.mirror.active.get(66894) or {}
            e=msg.get('entry') or {}
            if ((msg.get('questId'),msg.get('op'),e.get('quest'),e.get('seq'))!=(66894,'hand-over',66894,255)
                    or (active['vars'][1],active.get('reportTradeConfirmed'))!=(0,1006614)):
                self._finish(s,step,result=0)
                return
        if s.ctx.get('quest')==66883 and s.ctx['seq']==6 and not run.done:
            e=msg.get('entry') or {}
            active=self.mirror.active.get(66883) or {}
            expected=(6,_INQUIRY_DELIVERIES[s.ctx['base']][2]) if s.ctx.get('inquiryBefore')==_INQUIRY_FULL else (7,(0,0,0))
            if ((msg.get('questId'),msg.get('op'),e.get('quest'))!=(66883,'hand-over',66883)
                    or (e.get('seq'),tuple(active.get('vars',[])[:3]))!=expected):
                self._finish(s,step,result=0)
                return
        if s.ctx.get('quest')==66251 and not run.done:
            seq=s.ctx['seq']
            expect={0:('accept',1,16,0),255:('hand-over',255,0,1000580)}.get(seq)
            active=self.mirror.active.get(66251) or {}
            e=msg.get('entry') or {}
            if (not expect or e.get('quest')!=66251 or msg.get('questId')!=66251 or
                    (msg.get('op'),e.get('seq'),active['vars'][1],active.get('reportTradeConfirmed'))!=expect):
                self._finish(s,step,result=0)
                return
        if s.ctx.get('quest')==66280 and s.ctx['seq']==255 and not run.done:
            active=self.mirror.active.get(66280) or {}
            e=msg.get('entry') or {}
            if ((msg.get('questId'),msg.get('op'),e.get('quest'),e.get('seq'))!=(66280,'hand-over',66280,255)
                    or not active or (active['vars'][1],active.get('reportTradeConfirmed'))!=(0,1000168)):
                self._finish(s,step,result=0)
                return
        if s.ctx.get('quest')==66318 and s.ctx['seq']==2 and not run.done:
            e=msg.get('entry') or {}
            active=self.mirror.active.get(66318) or {}
            if ((msg.get('questId'),msg.get('op'),e.get('quest'),e.get('seq'))!=(66318,'hand-over',66318,3)
                    or not active or active['vars'][1]!=0):
                self._finish(s,step,result=0)
                return
        if s.ctx.get('quest')==66255 and s.ctx['seq']==255 and not run.done:
            active=self.mirror.active.get(66255) or {}
            e=msg.get('entry') or {}
            if ((msg.get('questId'),msg.get('op'),e.get('quest'),e.get('seq'))!=(66255,'hand-over',66255,255)
                    or (active['vars'][1],active.get('reportTradeConfirmed'))!=(0,1000580)):
                self._finish(s,step,result=0)
                return
        if s.ctx.get('quest')==69394 and s.ctx['seq']==255 and not run.done:
            active=self.mirror.active.get(69394) or {}
            e=msg.get('entry') or {}
            if ((msg.get('questId'),msg.get('op'),e.get('quest'),e.get('seq'))!=(69394,'hand-over',69394,255)
                    or (active['vars'][1],active.get('reportTradeConfirmed'))!=(0,1000580)):
                self._finish(s,step,result=0)
                return
        if s.ctx.get('joinNpc') and s.ctx['seq'] and not run.done:
            qid,seq=s.handler,s.ctx['seq']
            active=self.mirror.active.get(qid) or {}
            e=msg.get('entry') or {}
            expected=(255,0,_JOIN_NPCS[qid,seq][1]) if seq==255 else ({1:2,2:3,3:255}.get(seq),16,0)
            if ((msg.get('questId'),msg.get('op'),e.get('quest'))!=(qid,'hand-over',qid)
                    or not active or (e.get('seq'),active['vars'][1],active.get('reportTradeConfirmed'))!=expected):
                self._finish(s,step,result=0)
                return
        if s.ctx.get('quest')==66323 and s.ctx['seq']==255 and not run.done:
            active=self.mirror.active.get(66323) or {}
            e=msg.get('entry') or {}
            if ((msg.get('questId'),msg.get('op'),e.get('quest'),e.get('seq'))!=(66323,'hand-over',66323,255)
                    or (active['vars'][1],active.get('reportTradeConfirmed'))!=(0,1006241)):
                self._finish(s,step,result=0)
                return
        if s.ctx.get('beacon') and s.ctx['seq'] and not run.done:
            qid,seq=s.handler,s.ctx['seq']
            active=self.mirror.active.get(qid) or {}
            e=msg.get('entry') or {}
            expected=(255,0,_BEACON_ROUTES[qid,seq][1]) if seq==255 else {2:(3,64,0),3:(255,1,0)}[seq]
            if ((msg.get('questId'),msg.get('op'),e.get('quest'))!=(qid,'hand-over',qid)
                    or not active or (e.get('seq'),active['vars'][1],active.get('reportTradeConfirmed'))!=expected):
                self._finish(s,step,result=0)
                return
        if s.ctx.get('quest')==66246 and s.ctx['seq']==255 and not run.done:
            active=self.mirror.active.get(66246) or {}
            e=msg.get('entry') or {}
            if ((msg.get('questId'),msg.get('op'),e.get('quest'),e.get('seq'))!=(66246,'hand-over',66246,255)
                    or (active['vars'][1],active.get('reportTradeConfirmed'))!=(0,1000540)):
                self._finish(s,step,result=0)
                return
        if s.ctx.get('sceneMode')=='report-item' and not run.done:
            qid=s.handler
            expected=('accept',1,0,0) if qid==69397 else ('accept',255,16,0)
            if s.ctx['seq']==255:
                expected=('hand-over',255,0,_REPORT_ITEMS[qid][1])
            active=self.mirror.active.get(qid) or {}
            e=msg.get('entry') or {}
            if (not active or e.get('quest')!=qid or msg.get('questId')!=qid or
                    (msg.get('op'),e.get('seq'),active['vars'][1],active.get('reportTradeConfirmed'))!=expected):
                self._finish(s,step,result=0)
                return
        if s.ctx.get('sceneMode')=='keepsake' and not run.done:
            expected={0:('accept',1,1,0),2:('hand-over',3,16,0),255:('hand-over',255,0,1006193)}.get(s.ctx['seq'])
            active=self.mirror.active.get(69396) or {}
            e=msg.get('entry') or {}
            if (not expected or e.get('quest')!=69396 or msg.get('questId')!=69396 or not active or
                    (msg.get('op'),e.get('seq'),active['vars'][1],active.get('reportTradeConfirmed'))!=expected):
                self._finish(s,step,result=0)
                return
        if s.ctx.get('sceneMode')=='exchange' and not run.done:
            active=self.mirror.active.get(65808) or {}
            e=msg.get('entry') or {}
            expected=(1,0) if s.ctx['seq']==1 else (0,1005116)
            if ((msg.get('questId'),msg.get('op'),e.get('quest'),e.get('seq'))!=(65808,'hand-over',65808,255)
                    or (active['vars'][1],active['reportTradeConfirmed'])!=expected):
                self._finish(s,step,result=0)
                return
        if s.ctx.get('quest')==66064 and s.ctx.get('seq') in (5,255) and not run.done:
            seq=s.ctx['seq']
            if ((msg.get('questId'),msg.get('op'),(msg.get('entry') or {}).get('seq')) !=
                    (66064,'hand-over',6 if seq==5 else 255) or
                    66064 not in self.mirror.active or
                    self.mirror.active[66064]['vars'][1]!=(1 if seq==5 else 0)):
                self._finish(s,step,result=0)
                return
        if ((s.ctx.get('baronTrade') or s.ctx.get('quest') in (66039,66154)) and s.ctx.get('seq')==255 and not run.done and
                (msg.get('questId')!=s.ctx['quest'] or msg.get('op')!='hand-over' or
                 (msg.get('entry') or {}).get('seq')!=255 or self.mirror.active[s.ctx['quest']]['vars'][1]>>4!=0)):
            self._finish(s,step,result=0)
            return
        if s.ctx.get('sceneMode') == 'garuda-flight' and (
                (msg.get('questId'),msg.get('op'),(msg.get('entry') or {}).get('seq')) != (66055,'accept',1)):
            self._finish(s,step,result=0)
            return
        if (msg.get('questId') == 66057 and run.done and
                (msg.get('op'),run.it['headScene']) == ('talk',8)):
            step.rules.append(dict(type='escape-move'))
        if s.ctx['ruleQueue']:
            nxt = s.ctx['ruleQueue'].pop(0)
            self._rules(s, step, nxt)
            return
        packets, finished = s.ctx['deferred'] or ([], [])
        s.ctx['deferred'] = None
        self._scene_release(s, step, packets, finished)

    def _play_next(self, s, step):
        """Play the next planned scene (waiting for its return) or finish."""
        if not s.scenes:
            self._finish(s, step)
            return
        sc = s.scenes.pop(0)
        s.cur = sc
        s.waiting = 'return'
        step.packets.append(pk('EventPlay', ep.event_play(s.target, s.handler, sc['scene'], sc.get('params', ()), sc.get('flags', 0))))

    # E21 probe confirmed the bar, but not which carrier renders it. Opt in per run.
    def attune_tick(self, now, pos):
        step = Step()
        for s in list(self.open.values()):
            pending = s.ctx.get('attune_pending')
            if not pending or self.open.get(s.handler) is not s:
                continue
            deadline, origin, request = pending
            if pos is not None and origin is not None and math.dist(origin, pos) >= 1.0:
                self._finish(s, step, result=0)
            elif now >= deadline:
                del s.ctx['attune_pending']
                s.ctx['attune_cast_id'] = request['id']
                self._send_rules(s, step, request)
        return step

    def _rules(self, s, step, msg):
        if (msg.get('type') == 'quest-op' and msg.get('questId') in _FINALE_QUESTS
                and msg.get('op') in ('accept', 'talk', 'complete') and not _finale_npc_action(self, s, msg)):
            step.notes.append('finale NPC, placement, stage or return mismatch')
            self._finish(s, step, result=0)
            return
        if msg.get('type') == 'aetheryte-op' and msg.get('op') == 'attune' and msg['id'] not in self.mirror.attuned:
            mode = os.environ.get('OF_ATTUNE_CAST', '').strip().lower()
            if mode in ('ac', 'acs'):
                if any(x.ctx.get('attune_pending') for x in self.open.values()):
                    self._finish(s, step, result=0)
                    return
                if mode == 'ac':
                    step.packets.append(('ActorControl', 921, struct.pack('<HxxIIIII', 3, 1, 19, 0, 0, 0)))
                else:
                    step.packets.append(('ActorControlSelf', 522, ip.actor_control_self(3, 1, 19)))
                s.waiting = 'attune'
                s.ctx['attune_pending'] = (time.monotonic()+5., getattr(self, 'attune_position', None), dict(msg))
                step.notes.append('attune cast: %s id=%d 5s' % (mode, msg['id']))
                return
        self._send_rules(s, step, msg)

    def _send_rules(self, s, step, msg):
        msg = dict(msg, ctx=next(self._ctx))
        s.waiting = 'rules'
        s.pending_ctx = msg['ctx']
        if msg.get('questId') == 65643 and (self.plans.get(65643) or {}).get('trial'):
            s.ctx['opening_request'] = (msg.get('op'), msg.get('npc'), msg.get('seq'))
        if msg.get('type') == 'aetheryte-op':
            s.ctx['pending_attune_id'] = msg['id']
        s.rules_since = time.monotonic()
        step.rules.append(msg)

    def using_cutscene_hold(self):
        for s in self.open.values():
            run = s.ctx.get('run')
            if run is not None and not run.done and run.cur is not None:
                if run.by_scene[run.cur].get('isCutscene'):
                    return True
        return False

    def waiting_scene_return(self):
        return any(s.waiting == 'return' and self._cur_is_cutscene(s) for s in self.open.values())

    @staticmethod
    def _cur_is_cutscene(s):
        run = s.ctx.get('run')
        return bool(run is not None and not run.done and run.cur is not None and run.by_scene[run.cur].get('isCutscene'))

    def expire(self, now=None, limit=RULES_WAIT_S):
        """E14 Bug B safety net: finish (result 0) every session that has waited for the rules host longer than `limit` seconds."""
        now = time.monotonic() if now is None else now
        step = Step()
        for s in list(self.open.values()):
            if s.ctx.get('hw_phase') == 'playing' and now - s.ctx['hw_started'] >= 1200:
                self._finish(s, step, result=0)
                continue
            if s.waiting == 'return' and self._cur_is_cutscene(s) and now - getattr(s, 'return_since', now) > SCENE_RETURN_WAIT_S:
                waited = now - getattr(s, 'return_since', now)
                if CUTSCENE_HARD_LIMIT_S > 0 and waited > CUTSCENE_HARD_LIMIT_S:
                    step.notes.append('scene-return-timeout handler %#x after %.1f s (hard limit, OPEN timeout policy)' % (s.handler, waited))
                    self._finish(s, step, result=0)
                elif not getattr(s, 'return_watchdog_noted', False):
                    s.return_watchdog_noted = True
                    step.notes.append('scene watchdog: cutscene handler %#x still open after %.1f s (no EventReturn yet); event kept open' % (s.handler, waited))
            elif s.waiting == 'rules' and now - getattr(s, 'rules_since', now) > limit:
                step.notes.append('unhandled-event handler %#x: no rules answer after %.1f s (ctx %s), finished' % (s.handler, limit, s.pending_ctx))
                self._finish(s, step, result=0)
        if intro is not None and intro.enabled():   # E26-fix (OF_QUEST_INTRO=1 only): release a trade session whose only answer was a yield
            intro.expire(self, step, now)
        return step

    # ---- client events
    def on_talk(self, target, handler):
        """C->S 766 {target u64, handler u32}. Always answers with exactly one 721 and, eventually, one 177."""
        step = Step()
        if handler in self.open and handler in getattr(self.plans, 'hw_quests', ()):
            return step
        if handler in self.open and (handler in getattr(self.plans, 'msq_runtime', ())
                                     or handler in getattr(self.plans, 'arr_events', ())):
            return step
        if (handler in self.open and _trial_route(self.plans, handler) is not None
                and self.open[handler].waiting == 'rules'):
            return step
        if handler in (65605,65610,65613,65618) and handler in self.open and self.open[handler].waiting in ('rules','cast'):
            return step
        if handler in _DAWN_QUESTS and handler in self.open:
            return step  # Keep a trade or offer pending through repeated clicks.
        if handler in _FINALE_QUESTS and handler in self.open and self.open[handler].waiting == 'rules':
            return step
        if handler in (66726, 66897, 69421) and handler in self.open:
            return step
        if handler == 70057 and handler in self.open:
            return step  # A second click cannot replace an in-flight prompt or arrival.
        if handler in (66347,66894,66996) and handler in self.open and self.open[handler].waiting=='rules':
            return step  # Keep the pending context until the host confirms or times out.
        if handler in self.open:   # a repeated start of an open event: close the old one first so the pair stays matched
            step.notes.append('talk on open handler %#x: previous session closed' % handler)
            self._finish(self.open[handler], step)
        # Only the matching InstanceContentGuide, never the shared CustomTalk
        # or its ArrayEventHandler. No quest credit or automatic commencement.
        # EObj 2002696 -> ArrayEventHandler 852725. The second guide 1900605 is for content 28.
        # 2002697 -> 852626 slot 0; slot 1 (1900592) opens content 24.
        # 2002698 -> 852467 slot 0. Slot 1 opens content 18.
        # 2002688 -> ArrayEventHandler 854624 slot 0 -> InstanceContentGuide 1900561 (content 20001).
        guide = {1900561:(65879,4,146,4374408,2002688,56),
                 1900547:(66196,3,140,4374438,2002698,3),
                 1900546:(66213,2,148,4374469,2002697,2),
                 1900548:(65781,4,138,4374460,2002696,4),
                 1900559:(69409,2,147,4374399,2002710,15),
                 1900806:(70058,2,147,4374400,2002711,16),
                 1900807:(70058,4,1053,9168841,2012614,830)}.get(handler)
        if guide and not self.open:
            qid, seq, zone, site, base_id, cfc = guide
            plan = self.plans.get(qid)
            active = self.mirror.active.get(qid)
            st = self.plans.step(qid,seq) if plan and plan.get('trial') and active and active.get('seq')==seq else None
            if (st and st['type']=='instance-entry' and st.get('dutyClearCfcId')==cfc
                    and self.table.territory==zone and target==(site | (1<<32))
                    and any(x.get('instanceId')==site and x.get('eobjBaseId')==base_id
                            for x in self.table.doc.get('eobjs',[]))):
                event = Session(ep.handler_kind(handler),handler,target)
                self._start(event,step)
                self._finish(event,step)
                step.rules.append(dict(type='trial-duty-guide',cfc=cfc))
                return step
        kind = ep.handler_kind(handler)
        resolved = self.table.resolve_target(target)
        if resolved is None and stn is not None and stn.on('eobj'):   # E26-stations: a client-placed quest event object (INFERRED carrier)
            resolved = stn.resolve_eobj(self, target)
        base = resolved[1].get('enpcBaseId') if resolved and resolved[0] == 'npc' else None
        s = Session(kind, handler, target)
        s.ctx['base'] = base
        s.ctx['npc'] = resolved[1] if resolved and resolved[0] == 'npc' else None
        self._start(s, step)
        route = {'Quest': self._route_Quest, 'GilShop': self._route_GilShop, 'Aetheryte': self._route_Aetheryte}.get(kind)
        if kind == 'Warp' and os.environ.get('OF_CITY_FLIGHT') == '1':
            if 131101 <= handler <= 131106 or (131177 <= handler <= 131184 and _saucer_desks(os.environ)):
                route = self._route_city_desk
        if kind == 'SwitchTalk' and switchtalk_nest_on() and 'SwitchTalk' in self.default_scene_kinds:
            route = self._route_SwitchTalk
        if route is None and kind in self.default_scene_kinds:
            route = self._route_DefaultTalk
        if handler == 66726:
            s.ctx['moogleObj'] = resolved[1] if resolved and resolved[0] == 'eobj' else None
        elif stn is not None and resolved is not None and resolved[0] == 'eobj' and stn.on('eobj'):   # E26-stations
            route = stn.eobj_route(self, kind, resolved[1], route)
        if route is None:
            if e27lv.on() and kind == 'GuildleveAssignment':
                step.notes.append(e27lv.talk_note(handler, base))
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
            # kept as before E14: every start this server answers is already paired with exactly one finish (start+finish safety net, rules
            # timeout), so a return with no open session belongs to an event that was already finished; a second finish is not sent
            step.notes.append('return for handler %#x with no open session ignored (already finished)' % handler)
            return step
        try:
            if handler == 66726:
                run = s.ctx.get('run')
                if s.waiting != 'return' or not run or run.cur != scene:
                    return step
                if status or not _moogle_return(self, s, scene, params):
                    self._finish(s, step, result=0)
                    return step
                s.ctx['moogleReturned'] = scene
            if handler == 66897 and getattr(self.plans, 'leviathan_enabled', None):
                run = s.ctx.get('run')
                if s.waiting != 'return' or not run or run.cur != scene:
                    return step
                row = _trial_dialogue_site(self, s, s.ctx.get('seq'))
                values = list(params[:-2])
                if scene == 15 and not status and values[:1] == [1]:
                    s.ctx['trialFadeZone'] = 198
                if (status or not row or scene not in row[3] or len(params) < 2
                        or any(type(v) is not int or not 0 <= v <= 0xffffffff for v in params)):
                    self._finish(s, step, result=0)
                    return step
                if scene == 17:
                    # This guide returns 4, not the ordinary yes/no value. It never completes a quest.
                    confirmed = values == [4]
                    self._finish(s, step, result=int(confirmed))
                    if confirmed:
                        step.rules.append(dict(type='command-room-entry', questId=66897, seq=255,
                            scene=17, territory=row[0], npc=row[1], instance=row[2], result=4))
                    return step
            if handler == 69421:
                run = s.ctx.get('run')
                if s.waiting != 'return' or not run or run.cur != scene:
                    step.notes.append('69421 ignored late scene %s' % scene)
                    return step
                seq = s.ctx.get('seq')
                count = (3,) if scene == 0 else (3, 4) if scene == 20 else (2,)
                if (not status and (len(params) not in count
                        or any(type(x) is not int or not 0 <= x <= 0xffffffff for x in params)
                        or not _thunder_ready(self, seq)
                        or (seq not in (4, 6) and not _trial_dialogue_site(self, s, seq)))):
                    self._finish(s, step, result=0)
                    return step
            trial_route = _trial_route(self.plans, handler)
            if trial_route is not None:
                return trial_route.scene_return(self, s, step, scene, status, params)
            if handler in _DAWN_QUESTS:
                run = s.ctx.get('run')
                if s.waiting != 'return' or not run or run.cur != scene:
                    return step
                if status or not _dawn_return(self, s, scene, params):
                    self._finish(s, step, result=0)
                    return step
                s.ctx['dawnScene'] = scene
            if handler in _FINALE_QUESTS and s.waiting == 'rules':
                return step
            if handler == 70057:
                run = s.ctx.get('run')
                if s.waiting != 'return' or scene != (run.cur if run else (s.cur or {}).get('scene')):
                    step.notes.append('late Archon scene %s ignored' % scene)
                    return step
            if handler == 70058 and s.ctx.get('mode') == 'trial-arrival':
                # A late abort belongs to its old scene too. Keep the new scene or pending host reply intact.
                if s.waiting == 'rules' or any(old_seq < s.ctx['seq'] and old_scene == scene
                                               for old_seq, (_, old_scene) in self._FINALE_ARRIVALS.items()):
                    step.notes.append('late arrival return for scene %s ignored' % scene)
                    return step
            # E21 quest-wire P2 (work/lane-wf/quest-wire/verified.md, MS): the status byte (+6 = handler+0x94) comes first. Non-zero =
            # the client aborted the scene (0x35 busy, 0x39 no target, 0x40 unknown handler, 0x4e range, 0x51 refused, 0x32/0x33 cancelled);
            # its params are not marshalled (may be garbage), so no rules op and no next scene. e21-eq3 advanced a quest on a 0x35 return.
            if status:
                step.notes.append('return status %#x for handler %#x scene %s: client aborted, session finished, params %s ignored'
                                  % (status, handler, scene, list(params)))
                self._finish(s, step, result=0)
                return step
            if handler in _FINALE_QUESTS and s.ctx.get('mode') != 'trial-arrival':
                run = s.ctx.get('run')
                if s.waiting != 'return' or scene != (run.cur if run else (s.cur or {}).get('scene')):
                    return step
                if (len(params) < 2 or any(type(v) is not int or not 0 <= v <= 0xffffffff for v in params)
                        or (s.ctx.get('sceneMode') == 'finale-prompt' and list(params[:-2]) != [1])):
                    self._finish(s, step, result=0)
                    return step
                s.ctx['finaleReturn'] = (scene, list(params[:-2]))
            if handler == 70057 and not _archon_confirmed(self, s, scene, params):
                step.notes.append('Archon scene %s cancelled or missing confirmation' % scene)
                self._finish(s, step, result=0)
                return step
            if handler == 66347 and s.waiting != 'rules':
                # Exactly one positive choice, or a no-option reward acknowledgement, then the quest tail.
                if (len(params) < 3 or any(type(x) is not int or not 0 <= x <= 0xffffffff for x in params)
                        or list(params[:-2]) not in (([1], [1, 0], [1, 0xffffffff]) if scene == 5 else ([1],))):
                    self._finish(s, step, result=0)
                    return step
            if handler==65899 and s.waiting!='rules':
                if (_PILLARS_OFFLINE_ONLY or len(params)!={0:3,1:2,3:2,6:4}.get(scene)
                        or any(type(x) is not int or not 0<=x<=0xffffffff for x in params)
                        or not _trial_dialogue_site(self,s,s.ctx.get('seq'))):
                    self._finish(s,step,result=0)
                    return step
            if handler==65624 and s.waiting!='rules':
                expected={0:3,1:2,2:2,5:2,6:3,11:4,12:2}
                if (_MARSHAL_OFFLINE_ONLY or len(params)!=expected.get(scene)
                        or any(type(x) is not int or not 0<=x<=0xffffffff for x in params)
                        or not _trial_dialogue_site(self,s,s.ctx.get('seq'))):
                    self._finish(s,step,result=0)
                    return step
            if handler==65620 and s.waiting!='rules' and s.ctx.get('seq') in (1,5):
                if (len(params)!=2 or any(type(x) is not int or not 0<=x<=0xffffffff for x in params)):
                    self._finish(s,step,result=0)
                    return step
                if s.ctx['seq']==1:
                    run=s.ctx.get('run')
                    if (not run or run.cur!=scene or scene not in (2,3)
                            or not _trial_dialogue_site(self,s,1) or (scene==3 and not s.ctx.get('iceTalk'))):
                        self._finish(s,step,result=0)
                        return step
                    if scene==2:
                        s.ctx['iceTalk']=True
            if handler==65618 and s.ctx.get('seq')==255 and s.waiting!='rules':
                run=s.ctx.get('run')
                if (not run or run.cur!=scene or scene not in (15,16)
                        or len(params) not in ((2,) if scene==15 else (3,4))
                        or any(type(x) is not int or not 0<=x<=0xffffffff for x in params)
                        or (scene==16 and not s.ctx.get('scholarFilm'))
                        or not _trial_dialogue_site(self,s,255)):
                    self._finish(s,step,result=0)
                    return step
                if scene==15:
                    s.ctx['scholarFilm']=True
            if handler==65614 and s.ctx.get('seq')==3 and s.waiting!='rules':
                # The local Lua cancels on No and returns []. An explicit yes on the
                # wire is unverified. Never treat status=0 or the quest tail as yes.
                run=s.ctx.get('run')
                if (not run or run.cur!=scene or scene not in (6,7)
                        or len(params)!=(3 if scene==6 else 2)
                        or any(type(x) is not int or not 0<=x<=0xffffffff for x in params)
                        or (scene==6 and params[0]!=1)
                        or (scene==7 and not s.ctx.get('councilConfirmed'))
                        or not _trial_dialogue_site(self,s,3)):
                    self._finish(s,step,result=0)
                    return step
                if scene==6:
                    s.ctx['councilConfirmed']=True
            # Quest handlers (vf 0x148 = 0xc663d0) append the qword at handler+0x5c8 as two dwords: Lua count + 2 on the wire (accept =
            # [1, f, f] on 486). Strip by position (the tail can be non-zero); other handler kinds are not affected.
            if (s.kind == 'Quest' or (handler >> 16) == 1) and len(params) >= 2:
                step.notes.append('quest return tail %s stripped' % (list(params[-2:]),))
                params = list(params)[:-2]
            if handler in (65605,65610,65613,65618) and s.waiting=='cast':
                return step  # A scene return cannot bypass the event-action timer.
            if s.waiting == 'attune':
                return step
            if s.waiting == 'rules':
                step.notes.append('return while waiting for the rules host ignored')
                return step
            if 'farmer_scene' in s.ctx and (scene != s.ctx['farmer_scene'] or params):
                self._finish(s,step,result=0)
                return step
            # Farm reports return a confirmation and a chosen item before the quest tail.
            # Neither renderer may substitute item zero for a missing selection.
            if ((handler, scene) in ((65998, 2), (65999, 1), (65933, 2), (65939, 18), (65949, 12), (66210, 1), (66045, 3), (66155, 8)) or
                    ((handler, scene) == (66004, 4) and os.environ.get('OF_LIMSA_TOOLS') == '1')):
                options = self.plans.get(handler)['rewards']['optionalItems']
                if (len(params) != 2 or any(type(x) is not int for x in params)
                        or params[0] != 1 or not (0 <= params[1] < len(options)
                            or any(x['itemId'] == params[1] for x in options))):
                    step.notes.append('quest %d cancelled or missing a valid reward choice' % handler)
                    self._finish(s, step, result=0)
                    return step
            if s.ctx.get('run') is not None:
                # Burial scene 5 is an empty return. Reward 16 must include an explicit option.
                if s.ctx.get('sceneMode')=='report-item' and (
                        (scene in (0,2) and list(params)!=[1]) or
                        (scene==3 and handler in (69397,66312,66898) and list(params) not in ([1],[1,0],[1,0xffffffff])) or
                        (scene==3 and handler in (66273,66279) and (len(params)!=2 or params[0]!=1 or params[1] not in (0,1,2,3)))):
                    self._finish(s,step,result=0)
                    return step
                if s.ctx.get('sceneMode')=='keepsake' and (
                        (scene in (0,3,8) and list(params)!=[1]) or
                        (scene==9 and (len(params)!=2 or params[0]!=1 or params[1] not in (0,1,2,3)))):
                    self._finish(s,step,result=0)
                    return step
                if handler==65610 and s.ctx.get('quest')==handler and (
                        (scene in (0,21) and list(params)!=[1]) or (scene in (1,19) and params)
                        or (scene==22 and list(params) not in ([1],[1,0],[1,0xffffffff]))):
                    self._finish(s,step,result=0)
                    return step
                if handler==66894 and s.ctx.get('quest')==handler and (
                        (scene in (0,16) and list(params)!=[1]) or (scene in (1,3) and params)
                        or (scene==17 and (len(params)!=2 or params[0]!=1 or params[1] not in (0,1,2,3)))):
                    self._finish(s,step,result=0)
                    return step
                if s.ctx.get('tavern'):
                    step.notes.append('TAVERN scene=%d return-count=%d' % (scene,len(params)))
                    if ((scene==0 and list(params)!=[1]) or
                            (scene==5 and list(params) not in ([1],[1,0],[1,0xffffffff]))):
                        self._finish(s,step,result=0)
                        return step
                if handler==66255 and s.ctx.get('quest')==66255 and (
                        (scene in (0,12) and list(params)!=[1]) or (scene==8 and params)
                        or (scene==13 and (len(params)!=2 or params[0]!=1 or params[1] not in (0,1)))):
                    self._finish(s,step,result=0)
                    return step
                if handler in _TRIAL_DIALOGUES and s.ctx.get('quest')==handler:
                    if handler==66979 and s.ctx['sceneMode']=='unrest-hint':
                        self._finish(s,step,result=0 if params else 1)
                        return step
                    if handler==65624 and scene in (6,11,12):
                        valid=list(params)=={6:[1],11:[1,0],12:[]}[scene]
                    elif scene==0 or (handler==65614 and scene==6) or (handler==66883 and scene in (20,22)) or (
                            handler==66996 and s.ctx['seq']==2 and scene==s.ctx['run'].it['headScene']):
                        valid=list(params)==[1]
                    elif handler==65618 and scene==15:
                        valid=not params
                    elif s.ctx['seq']==255:
                        options=self.plans.get(handler)['rewards'].get('optionalItems') or []
                        valid=(len(params)==2 and params[0]==1 and params[1] in range(len(options))) if options else (
                            list(params) in ([1],[1,0],[1,0xffffffff]))
                    else:
                        valid=not params
                    if not valid:
                        self._finish(s,step,result=0)
                        return step
                if handler==69410 and s.ctx.get('quest')==69410 and (
                        (scene==0 and list(params)!=[1])
                        or (scene==14 and (len(params)!=2 or params[0]!=1 or params[1] not in (0,1,2,3)))
                        or (scene not in (0,14) and params)):
                    self._finish(s,step,result=0)
                    return step
                if s.ctx.get('joinNpc') or (handler==66337 and s.ctx.get('seq')==1):
                    if (scene==0 or (handler==66335 and scene==7) or (handler==66336 and scene in (2,4,6,8))):
                        valid=list(params)==[1]
                    elif (handler,scene) in ((66335,8),(66336,9),(66337,6)):
                        valid=list(params) in ([1],[1,0],[1,0xffffffff])
                    else:
                        valid=not params
                    if not valid:
                        self._finish(s,step,result=0)
                        return step
                if handler in (66322,66323) and s.ctx.get('quest')==handler and (
                        (scene in (0,14) and list(params)!=[1])
                        or ((handler,scene) in ((66322,4),(66323,15)) and list(params) not in ([1],[1,0],[1,0xffffffff]))
                        or (scene==3 and params) or (handler==66323 and scene in (4,5,6,12,13) and params)):
                    self._finish(s,step,result=0)
                    return step
                if handler==66274 and s.ctx.get('quest')==66274 and (
                        (scene==0 and list(params)!=[1]) or (scene in (3,5,6,10,11) and params)
                        or (scene==12 and (len(params)!=2 or params[0]!=1 or params[1] not in (0,1,2,3)))):
                    self._finish(s,step,result=0)
                    return step
                if handler==69394 and s.ctx.get('quest')==69394 and (
                        (scene in (0,9) and list(params)!=[1]) or (scene in (3,4,8) and params)
                        or (scene==10 and list(params) not in ([1],[1,0],[1,0xffffffff]))):
                    self._finish(s,step,result=0)
                    return step
                if handler==66251 and s.ctx.get('quest')==66251 and (
                        (scene in (0,7) and list(params)!=[1]) or (scene==8 and params)
                        or (scene==9 and (len(params)!=2 or params[0]!=1 or params[1] not in (0,1,2)))):
                    self._finish(s,step,result=0)
                    return step
                if s.ctx.get('beacon') and (
                        (scene in (0,2,4,6) and list(params)!=[1])
                        or (handler==66292 and scene==5 and list(params) not in ([1],[1,0],[1,0xffffffff]))
                        or (handler==66310 and scene==7 and (len(params)!=2 or params[0]!=1 or params[1] not in (0,1,2,3)))):
                    self._finish(s,step,result=0)
                    return step
                if handler==66246 and s.ctx.get('quest')==66246 and (
                        (scene in (0,5) and list(params)!=[1])
                        or (scene==6 and list(params) not in ([1],[1,0],[1,0xffffffff]))):
                    self._finish(s,step,result=0)
                    return step
                if s.ctx.get('sceneMode')=='exchange' and scene==4 and list(params) not in ([1],[1,0],[1,0xffffffff]):
                    self._finish(s,step,result=0)
                    return step
                if handler in (66280,66282) and s.ctx.get('quest')==handler and (
                        (scene in (0,7) and list(params)!=[1]) or (scene==2 and params)
                        or (scene in (4,8) and list(params) not in ([1],[1,0],[1,0xffffffff]))):
                    self._finish(s,step,result=0)
                    return step
                if handler==66050 and s.ctx.get('quest')==66050 and (
                        (scene==0 and list(params)!=[1]) or (scene==2 and params)
                        or (scene==5 and (len(params)!=2 or params[0]!=1 or params[1] not in (0,1,2,3)))):
                    self._finish(s,step,result=0)
                    return step
                if s.ctx.get('sceneMode')=='ambush':
                    seq=s.ctx['seq']
                    if ((scene==0 and list(params)!=[1]) or (seq not in (0,255) and params)
                            or (seq==255 and (len(params)!=2 or params[0]!=1
                                or params[1] not in range(3 if handler==66311 else 4)))):
                        self._finish(s,step,result=0)
                        return step
                if handler==69398 and s.ctx.get('quest')==69398 and (
                        (scene in (0,8) and list(params)!=[1]) or (scene in (2,3,6) and params)
                        or (scene==11 and list(params) not in ([1],[1,0],[1,0xffffffff]))):
                    self._finish(s,step,result=0)
                    return step
                if handler==66318 and s.ctx.get('quest')==66318 and (
                        (scene in (0,10,13) and list(params)!=[1]) or (scene in (2,3,4,5,6) and params)
                        or (scene==22 and (len(params)!=2 or params[0]!=1 or params[1] not in (0,1,2,3)))):
                    self._finish(s,step,result=0)
                    return step
                if handler==66260 and s.ctx.get('quest')==66260 and (
                        (scene in (0,4) and list(params)!=[1]) or (scene==11 and list(params) not in ([1],[1,0],[1,0xffffffff]))):
                    self._finish(s,step,result=0)
                    return step
                if (handler in _COMPANY_NPCS and s.ctx.get('quest')==handler
                        and ((s.ctx['seq'] in (0,2) and list(params)!=[1])
                             or (s.ctx['seq']==255 and list(params) not in ([1],[1,0],[1,0xffffffff])))):
                    self._finish(s,step,result=0)
                    return step
                if handler==66047 and s.ctx.get('quest')==66047:
                    if ((scene==10 and list(params)!=[1]) or (scene in (7,9,11) and params)
                            or (scene==33 and list(params) not in ([1],[1,0],[1,0xffffffff]))):
                        self._finish(s,step,result=0)
                        return step
                    if scene==10:
                        s.ctx['speechYes']=True
                if handler==65879 and scene==51 and list(params) not in ([1],[1,0],[1,0xffffffff]):
                    self._finish(s,step,result=0)
                    return step
                if handler==66110 and scene==24 and list(params) not in ([1],[1,0],[1,0xffffffff]):
                    self._finish(s,step,result=0)
                    return step
                if (handler, scene) in ((66156, 16), (66157, 17), (66158, 17)):
                    # Keep the host contract index-only even when the UI echoes an item ID.
                    options = self.plans.get(handler)['rewards']['optionalItems']
                    ids = [item['itemId'] for item in options]
                    if (len(params) != 2 or any(type(v) is not int for v in params)
                            or params[0] != 1 or not (0 <= params[1] < len(ids) or ids.count(params[1]) == 1)):
                        self._finish(s, step, result=0)
                        return step
                    if not 0 <= params[1] < len(ids):
                        params = [1, ids.index(params[1])]
                if (handler, scene) in ((66158, 2), (66156, 5)) and params:
                    self._finish(s,step,result=0)
                    return step
                self._scene_apply(s, step, s.ctx['run'].on_return(scene, list(params)))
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
        if s is not None and s.ctx.get('run') is not None:
            step.notes += s.ctx['run'].on_yield(scene, yield_id, params).notes
            return step
        if intro is not None and s is not None and s.ctx.get('mode') == intro.MODE:   # E26-intro: logged, session keeps waiting (M2)
            return intro.on_yield(self, s, step, scene, yield_id, params)
        if s is None or s.kind != 'GilShop':
            step.notes.append('yield for handler %#x ignored' % handler)
            return step
        self._shop_request(s, step, params, via='yield')
        return step

    def _opening_reply(self, s, msg):
        """Validate the Limsa trial before updating the journal or consuming the pending scene."""
        request = s.ctx.get('opening_request') if s else None
        if (not request or s.handler != 65643 or s.waiting != 'rules' or self.table.territory != 181
                or type(msg.get('ctx')) is not int or type(msg.get('accepted')) is not bool
                or msg.get('questId') != 65643 or msg.get('op') != request[0]):
            return False
        if not msg['accepted']:
            return True
        op, npc, _ = request
        active = self.mirror.active.get(65643)
        slot = msg.get('slot')
        if type(slot) is not int or not 0 <= slot < 30 or 65643 in self.mirror.completed or msg.get('updated'):
            return False
        if op == 'complete':
            return (npc == 1002697 and active is not None and active['seq'] == 255 and active['slot'] == slot
                    and msg.get('cleared') is True and msg.get('completeFlag') is True and msg.get('entry') is None)
        e = msg.get('entry')
        if (msg.get('cleared') or msg.get('completeFlag') or msg.get('reward') or not isinstance(e, dict)
                or e.get('quest') != 65643 or type(e.get('slot')) is not int or e['slot'] != slot
                or type(e.get('seq')) is not int):
            return False
        if op == 'accept':
            return (npc == 1001028 and active is None and e['seq'] == 1
                    and all(other['slot'] != slot for other in self.mirror.active.values()))
        return (request == ('talk', 1002732, 1) and active is not None and active['seq'] == 1
                and active['slot'] == slot and e['seq'] == 255)

    def on_rules(self, msg):
        """Rules host answers: quest-result, shop-result, aetheryte-result, quest-update (unsolicited)."""
        step = Step()
        t = msg.get('type')
        hw = getattr(self.plans, 'hw_quests', None)
        if hw is None and (msg.get('op') == 'hw-begin' or msg.get('questId') in (67645, 67232, 67646, 67589, 67659, 67548)
                           or isinstance(msg.get('entry'), dict) and msg['entry'].get('quest') in (67645, 67232, 67646, 67589, 67659, 67548)):
            step.ignored_reply = True
            return step
        if hw is not None and hw.begin_reply(self, msg, step):
            return step
        if msg.get('op') == 'wait-begin':
            batch = getattr(self.plans, 'msq_runtime', None)
            if batch is None:
                step.ignored_reply = True
            else:
                batch.begin_reply(self, msg, step)
            return step
        for name in ('expansion_quests', 'unlock_routes', 'artisan_routes', 'msq_runtime', 'arr_events', 'hw_quests'):
            routes = getattr(self.plans, name, None)
            if routes is not None and not routes.matches_reply(self, msg):
                step.ignored_reply = True
                step.notes.append(name + ': stale or inconsistent reply ignored')
                return step
        if t == 'quest-update':
            e=msg.get('entry') or {}
            qid = e.get('quest') or msg.get('questId')
            if ((qid == 66726 or msg.get('questId') == 66726 or
                    (66897 in (qid, msg.get('questId')) and getattr(self.plans, 'leviathan_enabled', None)))
                    and (qid not in (66726, 66897) or not _trial_field_update(self, msg, e, qid))):
                step.ignored_reply = True
                step.notes.append('%s ignored unsolicited progress outside the registered trial' % qid)
                return step
            lookout=(e.get('quest')==66280 and e.get('seq')==255 and msg.get('accepted',True)
                     and (self.mirror.active.get(66280) or {}).get('seq')==1)
            danced=(e.get('quest')==66251 and e.get('seq')==255 and msg.get('accepted',True)
                    and (self.mirror.active.get(66251) or {}).get('seq')==3)
            self._apply_quest_msg(msg, step)
            if e.get('quest') == 67129 and hasattr(self, 'sentry_target'):
                del self.sentry_target
            if lookout:
                _lookout_feedback(self,step)
            if danced:
                _contact_feedback(self,step,5,11)
            return step
        s = next((x for x in self.open.values() if x.pending_ctx == msg.get('ctx')), None)
        entry = msg.get('entry')
        if (getattr(self.plans, 'leviathan_enabled', None) and
                (s and s.handler == 66897 and s.pending_ctx is not None or t == 'quest-result' and
                 (msg.get('questId') == 66897 or isinstance(entry, dict) and entry.get('quest') == 66897))
                and not _leviathan_reply(self, s, msg)):
            step.ignored_reply = True
            step.notes.append('66897 stale or inconsistent quest reply ignored')
            return step
        if ((s and s.handler == 66726 and s.pending_ctx is not None or t == 'quest-result' and
                (msg.get('questId') == 66726 or isinstance(entry, dict) and entry.get('quest') == 66726)
                and (entry is not None or msg.get('cleared') or msg.get('completeFlag') or msg.get('reward')
                     or msg.get('op') in ('accept', 'talk', 'interact', 'range', 'escort-retry', 'complete', 'scene-finished')))
                and not _moogle_reply(self, s, msg)):
            step.ignored_reply = True
            step.notes.append('66726 stale or inconsistent quest reply ignored')
            return step
        if (t == 'quest-result' and ((s and s.handler in _DAWN_QUESTS) or
                ((msg.get('questId') in _DAWN_QUESTS or isinstance(entry, dict) and entry.get('quest') in _DAWN_QUESTS)
                 and msg.get('op') in ('accept', 'talk', 'hand-over', 'complete')))
                and not _dawn_reply(self, s, msg)):
            step.ignored_reply = True
            step.notes.append('Dawn stale or inconsistent host response ignored')
            return step
        if (t == 'quest-result' and ((s and s.handler == 69421) or
                (msg.get('questId') == 69421 and msg.get('op') in ('accept', 'talk', 'range', 'scene-finished', 'complete')))
                and not _thunder_reply(s, msg)):
            step.ignored_reply = True
            step.notes.append('69421 stale or inconsistent quest reply ignored')
            return step
        # The prompt is only a request to enter. Never consume a journal change with it.
        if t == 'quest-result' and ((s and s.handler == 70057) or
                (msg.get('questId') == 70057 and msg.get('op') in ('accept','talk','complete','battle-enter','room-arrival'))):
            expected = {0:'accept', 1:'talk', 2:'talk', 3:'battle-enter', 4:'room-arrival', 255:'complete'}
            if (not s or s.handler != 70057 or msg.get('questId') != 70057 or s.waiting != 'rules'
                    or type(msg.get('ctx')) is not int or type(msg.get('accepted')) is not bool
                    or msg.get('op') != expected.get(s.ctx.get('seq'))
                    or (msg.get('op') == 'battle-enter' and (s.ctx.get('sceneMode') != 'archon-prompt'
                        or entry is not None or any(msg.get(k) for k in ('reward', 'cleared', 'completeFlag', 'updated'))))):
                step.ignored_reply = True
                return step
        if t == 'quest-result' and msg.get('questId') == 66347 and msg.get('op') == 'battle-enter':
            if (not s or s.handler != 66347 or s.waiting != 'rules' or s.ctx.get('sceneMode') != 'contest'
                    or type(msg.get('ctx')) is not int or type(msg.get('accepted')) is not bool or entry is not None
                    or msg.get('updated') or msg.get('cleared') or msg.get('completeFlag') or msg.get('reward')):
                step.ignored_reply = True
                return step
        # Check the delivery before updating the mirror or consuming the pending request.
        ship = s and s.ctx.get('sceneMode') == 'ship-trade'
        if t == 'quest-result' and (ship or (msg.get('op') == 'hand-over' and
                (msg.get('questId') == 65951 or (isinstance(entry, dict) and entry.get('quest') == 65951))
                and stn is not None and stn.ship_trial(self.plans.get(65951)))):
            active = self.mirror.active.get(65951)
            matched = (ship and s.waiting == 'rules' and type(msg.get('ctx')) is int and
                       msg.get('op') == 'hand-over' and msg.get('questId') == 65951 and
                       type(msg.get('accepted')) is bool and self.table.territory == 135 and
                       active and active['seq'] == 3 and active['vars'][1:3] == [17,16] and
                       not msg.get('cleared') and not msg.get('completeFlag') and not msg.get('updated'))
            if matched and msg['accepted']:
                values = entry.get('vars') if isinstance(entry, dict) else None
                matched = (isinstance(values, list) and len(values) == 6 and
                           all(type(v) is int and 0 <= v <= 255 for v in values) and
                           values[1:3] == [0,0] and entry.get('quest') == 65951 and entry.get('seq') == 255 and
                           type(msg.get('slot')) is int and type(entry.get('slot')) is int and
                           msg['slot'] == entry['slot'] == active['slot'])
            elif entry is not None:
                matched = False
            if not matched:
                step.notes.append('65951: ignored stale or inconsistent ship delivery')
                return step
        # These talks advance one journal stage. Duty awards arrive separately as quest-update.
        talks = {66081: {1:255}, 65781: {1:2,2:3,3:4}, 66213: {1:2}, 66196: {1:2,2:3}}
        pending = s.ctx.get('quest') if s else None
        before = s.ctx.get('seq') if s else None
        # A late receipt must not consume a newer request or restore a spent item.
        item_op = {66156: 'interact', 66158: 'hand-over'}
        item_step = (pending == 66156 and before in (2, 3)) or (pending == 66158 and before in (3, 4))
        if t == 'quest-result' and (item_step or any(
                msg.get('op') == op and (msg.get('questId') == q or
                (isinstance(entry, dict) and entry.get('quest') == q)) for q, op in item_op.items())):
            active = self.mirror.active.get(pending)
            matched = (item_step and s.waiting == 'rules' and type(msg.get('ctx')) is int
                       and msg.get('op') == item_op[pending] and msg.get('questId') == pending
                       and type(msg.get('accepted')) is bool and self.table.territory == 145
                       and active and active['seq'] == before
                       and len(active['vars']) == 6 and type(active['vars'][1]) is int
                       and active['vars'][1] >> 4 == int(pending == 66158 or before == 2)
                       and not msg.get('cleared') and not msg.get('completeFlag') and not msg.get('updated'))
            if matched and msg['accepted']:
                values = entry.get('vars') if isinstance(entry, dict) else None
                matched = (isinstance(values, list) and len(values) == 6
                           and all(type(v) is int and 0 <= v <= 255 for v in values)
                           and values[1] >> 4 == int(pending == 66158 and before == 3)
                           and entry.get('quest') == pending and type(entry.get('seq')) is int
                           and entry['seq'] == before + 1 and type(msg.get('slot')) is int
                           and type(entry.get('slot')) is int and msg['slot'] == entry['slot'] == active['slot'])
            elif entry is not None:
                matched = False
            if not matched:
                step.notes.append('ignored stale or inconsistent item receipt')
                return step
        after = talks.get(pending, {}).get(before)
        if t == 'quest-result' and (after is not None or (msg.get('op') == 'talk' and
                (msg.get('questId') in talks or (isinstance(entry, dict) and entry.get('quest') in talks)))):
            active = self.mirror.active.get(pending)
            matched = (after is not None and s.waiting == 'rules' and type(msg.get('ctx')) is int and
                       msg.get('op') == 'talk' and msg.get('questId') == pending and
                       type(msg.get('accepted')) is bool and self.table.territory ==
                       (129 if pending == 66081 else s.ctx.get('dungeonZone')) and
                       active and active['seq'] == before and not msg.get('cleared') and
                       not msg.get('completeFlag') and not msg.get('updated'))
            if matched and msg['accepted']:
                values = entry.get('vars') if isinstance(entry, dict) else None
                matched = (isinstance(values, list) and len(values) == 6 and
                           all(type(v) is int and 0 <= v <= 255 for v in values) and
                           entry.get('quest') == pending and entry.get('seq') == after and
                           type(msg.get('slot')) is int and type(entry.get('slot')) is int and
                           msg['slot'] == entry['slot'] == active['slot'])
            elif entry is not None:
                matched = False
            if not matched:
                step.notes.append('ignored stale or inconsistent briefing reply')
                return step
        farmer = s and 'farmer_scene' in s.ctx
        if t == 'quest-result' and (farmer or (msg.get('op') == 'talk' and
                (msg.get('questId') == 66001 or (isinstance(entry, dict) and entry.get('quest') == 66001)))):
            active = self.mirror.active.get(66001)
            matched = (farmer and s.waiting == 'rules' and type(msg.get('ctx')) is int and
                       msg.get('op') == 'talk' and msg.get('questId') == 66001 and type(msg.get('accepted')) is bool
                       and active and active['seq'] == 1 and not msg.get('cleared') and not msg.get('completeFlag')
                       and not msg.get('updated'))
            if matched and msg['accepted']:
                values = entry.get('vars') if isinstance(entry, dict) else None
                matched = (isinstance(values, list) and len(values) == 6
                           and all(type(v) is int and 0 <= v <= 255 for v in values)
                           and entry.get('quest') == 66001 and type(entry.get('seq')) is int
                           and type(msg.get('slot')) is int and type(entry.get('slot')) is int
                           and msg['slot'] == entry['slot'] == active['slot'] and active['vars']
                           and ((entry['seq'] == 255 and (active['vars'][0] & 15) == 4) or
                                (entry['seq'] == 1 and (active['vars'][0] & 15) <= (values[0] & 15) <= 4)))
            elif matched and entry is not None:
                matched = False
            if not matched:
                step.ignored_reply = True
                step.notes.append('66001: ignored stale or inconsistent farmer reply')
                return step
        mentions_opening = msg.get('questId') == 65643 or (isinstance(entry, dict) and entry.get('quest') == 65643)
        opening = t == 'quest-result' and (
            (s and 'opening_request' in s.ctx) or
            (mentions_opening and (self.plans.get(65643) or {}).get('trial')))
        if opening and not self._opening_reply(s, msg):
            step.ignored_reply = True
            step.notes.append('opening: stale or inconsistent reply ignored')
            return step
        expected = s.ctx.get('pending_attune_id') if s else None
        if t == 'aetheryte-result' or expected is not None:
            if (expected is None or t != 'aetheryte-result' or s.waiting != 'rules'
                    or type(msg.get('ctx')) is not int or type(msg.get('id')) is not int
                    or msg['id'] != expected or type(msg.get('accepted')) is not bool
                    or (msg['accepted'] and type(msg.get('newlyAttuned')) is not bool)):
                step.notes.append('attune: stale or inconsistent reply ignored')
                return step
            del s.ctx['pending_attune_id']
        if t == 'quest-result' and intro is not None and not intro.matches_reply(self, s, msg):
            step.ignored_reply = True
            step.notes.append('intro: stale or inconsistent quest reply ignored')
            return step
        if (t=='quest-result' and (self.plans.get(66996) or {}).get('trial') and
                ((msg.get('questId')==66996 and msg.get('op')=='hand-over') or (s and 'uniformBefore' in s.ctx))
                and not _uniform_receipt(self,s,msg)):
            if s and 'uniformBefore' in s.ctx and s.waiting=='rules':
                self._finish(s,step,result=0)
            step.notes.append('66996 uniform receipt refused, stale or inconsistent')
            return step
        if t == 'quest-result':
            self._apply_quest_msg(msg, step)
        if s is None:
            step.notes.append('%s ctx %s matches no open session' % (t, msg.get('ctx')))
            return step
        if s.waiting == 'attune':
            return step
        s.pending_ctx = None
        try:
            if s.handler == 66726 and s.ctx.get('seq') == 4:
                _moogle_feedback(self, s, step, msg)
                return step
            if intro is not None and s.ctx.get('mode') == intro.MODE:   # E26-intro: exclusive branch
                intro.on_rules(self, s, step, msg)
            elif 'shipNotice' in s.ctx:
                notice, row = s.ctx.pop('shipNotice')
                e = msg.get('entry') or {}
                if (t == 'quest-result' and msg.get('accepted') and msg.get('op') == 'interact'
                        and msg.get('questId') == e.get('quest') == 65951 and self.table.territory == 135
                        and e.get('seq') == 2 and not (self.mirror.active[65951]['vars'][row[4]] & (15 * row[5]))):
                    self._scene_begin(s, step, notice, 'ship-ambush')
                else:
                    self._finish(s, step, result=int(bool(msg.get('accepted'))))
            elif 'scoutTreatment' in s.ctx:
                it=s.ctx.pop('scoutTreatment')
                e=msg.get('entry') or {}
                if (t=='quest-result' and msg.get('accepted') and msg.get('op')=='interact'
                        and msg.get('questId')==e.get('quest')==66894 and self.table.territory==138
                        and e.get('seq')==2 and self.mirror.active[66894]['vars'][1]==0):
                    self._scene_begin(s,step,it,'scout-treatment')
                else:
                    self._finish(s,step,result=0)
            elif 'tavernNotice' in s.ctx:
                it=s.ctx.pop('tavernNotice')
                e=msg.get('entry') or {}
                if (t=='quest-result' and msg.get('accepted') and msg.get('op')=='interact'
                        and msg.get('questId')==e.get('quest')==69395 and self.table.territory==153
                        and e.get('seq')==255 and self.mirror.active[69395]['vars'][1]==0):
                    self._scene_begin(s,step,it,'tavern-walk')
                else:
                    self._finish(s,step,result=0)
            elif 'floatingNotice' in s.ctx:
                notice=s.ctx.pop('floatingNotice')
                e=msg.get('entry') or {}
                if (t=='quest-result' and msg.get('accepted') and msg.get('op')=='interact'
                        and msg.get('questId')==e.get('quest')==66323 and self.table.territory==154
                        and e.get('seq')==2 and stn.floating_ready(self,66323,2001984)
                        and self.mirror.active[66323]['crystalMask']==0):
                    self._scene_begin(s,step,notice,'floating-reaction')
                else:
                    self._finish(s,step,result=0)
            elif 'beaconNotice' in s.ctx:
                notice=s.ctx.pop('beaconNotice')
                e=msg.get('entry') or {}
                if (t=='quest-result' and msg.get('accepted') and msg.get('op')=='interact'
                        and msg.get('questId')==e.get('quest')==66292 and self.table.territory==145
                        and e.get('seq')==1 and self.mirror.active[66292]['vars'][1]==0):
                    self._scene_begin(s,step,notice,'beacon-notice')
                else:
                    self._finish(s,step,result=0)
            elif 'milkrootNotice' in s.ctx:
                notice=s.ctx.pop('milkrootNotice')
                e=msg.get('entry') or {}
                if (t=='quest-result' and msg.get('accepted') and msg.get('op')=='interact'
                        and msg.get('questId')==e.get('quest')==66246 and self.table.territory==152
                        and e.get('seq')==2 and self.mirror.active[66246]['vars'][1]==0):
                    self._scene_begin(s,step,notice,'milkroot-notice')
                else:
                    self._finish(s,step,result=0)
            elif 'oreNotice' in s.ctx:
                notice=s.ctx.pop('oreNotice')
                entry=msg.get('entry') or {}
                if (t=='quest-result' and msg.get('accepted') and msg.get('op')=='interact'
                        and msg.get('questId')==entry.get('quest')==65843 and self.table.territory==141
                        and entry.get('seq')==1 and self.mirror.active[65843]['vars'][1]>>4==0):
                    self._scene_begin(s,step,notice,'ore-notice')
                else:
                    self._finish(s,step,result=0)
            elif 'lighthouseNotice' in s.ctx:
                notice = s.ctx.pop('lighthouseNotice')
                if (t == 'quest-result' and msg.get('accepted') and msg.get('op') == 'interact'
                        and msg.get('questId') == 65939 and self.table.territory == 138
                        and (self.mirror.active.get(65939) or {}).get('seq') == 3):
                    self._scene_begin(s, step, notice, 'lighthouse-notice')
                else:
                    self._finish(s, step, result=0)
            elif t == 'quest-result' and s.handler in getattr(self.plans, 'arr_events', ()):
                self.plans.arr_events.after_rules(self, s, step, msg)
            elif t == 'quest-result' and s.ctx.get('run') is not None:
                self._scene_rules_answer(s, step, msg)
                if opening and msg.get('accepted') and msg['op']=='talk' and s.handler in step.finished:
                    step.lift_reply = msg
            elif t == 'quest-result':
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

    def abort_all(self, result=0):
        """E28 event-abort-cleanup (work/e28/specs/event-abort-cleanup.md 3.6): finish every open session with its echo (handler, type, arg),
        nested children (ctx['parent']) before their parents, every SceneRun marked done. Returns (step, sessions): `sessions` lists each session
        that was open, in the order its EventFinish went out (the parent cascade of _finish included), for the front's abort registry."""
        step = Step()
        snap = list(self.open.values())
        order = [s for s in snap if s.ctx.get('parent') is not None] + [s for s in snap if s.ctx.get('parent') is None]
        for s in order:
            if self.open.get(s.handler) is not s:   # already closed by a child's cascade: never a second EventFinish
                continue
            self._finish(s, step, result)
        done = []
        for h in step.finished:
            s = next((x for x in snap if x.handler == h and x not in done), None)
            if s is not None:
                done.append(s)
        return step, done

    # ---- quest packets (718 / 419 / 820 / rewards)
    def _apply_quest_msg(self, msg, step):
        if tm is not None:
            tm.note(self, msg)   # E27-handover (OF_QUEST_TRADE_MULTI=1 only)
        e = msg.get('entry')
        if msg.get('accepted', True) is False:
            return
        if e:
            slot, entry = entry_from_msg(e)
            step.packets.append(pk('UpdateQuest', ep.update_quest(slot, entry)))
            self.mirror.apply_entry(e)
            if qv is not None and qv.on():   # E28 (OF_QUEST_VARS=1 only): one QUESTVARS line per 718
                step.notes.append(qv.log_line(slot, e))
        if msg.get('cleared'):
            q = int(msg['questId'])
            slot = self.mirror.active.get(q, {}).get('slot', msg.get('slot', 0))
            step.packets.append(pk('UpdateQuest', ep.update_quest(slot, bytes(16))))
            self.mirror.clear(q)
        if msg.get('completeFlag'):
            q = int(msg['questId'])
            step.packets.append(pk('QuestCompleteFlag', ep.quest_complete_flag(q, True, 1)))
            self.mirror.completed.add(q)
            if e27gc.on(): step.notes.extend(e27gc.on_quest_complete(self, q, step.packets))   # E27 c5-sys-grand-company (enlist 66219-66221)
        rw = msg.get('reward') or {}
        if rw.get('loot'):
            if inv_flow is None:
                step.notes.append('reward loot not sent: inventory_flow (lane-items) is not applied')
            else:
                step.packets.extend(inv_flow.loot_packets_from(rw['loot']))
        if 'mount' in rw:
            batch = getattr(self.plans, 'msq_runtime', None)
            if batch is not None and msg.get('questId') in batch:
                step.packets.extend(batch.mount_packets(msg))
        if e or msg.get('cleared'):   # doc 6d order (REFERENCE Sapphire): 718 clear, 419, rewards, 820
            step.packets.append(pk('QuestTracker', ep.quest_tracker(msg.get('tracker') or self.mirror.tracker())))

    # ---- routes (one per handler kind)
    def _route_city_desk(self, s, step):
        # TC NPC table: one Warp handler per destination. Do not guess a destination from the NPC alone.
        if 131177 <= s.handler <= 131184:
            site = _saucer_site(self, s)
            if site is None or len(self.open) != 1:
                self._finish(s, step, result=0)
                return
        else:
            zone, site = ((130,4077455),(132,1141020),(128,4081477))[(s.handler-131101)//2]
            npc = s.ctx.get('npc') or {}
            if (self.table.territory != zone or npc.get('instanceId') != site or len(self.open) != 1
                    or not any(h['kind']=='Warp' and h['handlerId']==s.handler for h in npc.get('handlers', ()))
                    or not any(q in self.mirror.completed for q in (66043,66064,66082))
                    or os.environ.get('OF_NO_TRAVEL')=='1' or os.environ.get('OF_TRAVEL')=='0'):
                self._finish(s,step,result=0)
                return
        # INFERRED Warp question scene. Probe mode cannot commit even with an affirmative return.
        s.ctx['flightDesk'] = (site, os.environ.get('OF_CITY_FLIGHT_CONFIRM')=='1')
        step.notes.append('city desk %d row %d question candidate scene 0' % (site,s.handler))
        s.scenes = [dict(scene=0,flags=0,params=[])]
        self._play_next(s,step)

    def _route_DefaultTalk(self, s, step):
        s.scenes = [dict(scene=self.talk_scene, flags=0, params=[])]
        self._play_next(s, step)

    def _route_SwitchTalk(self, s, step):
        """E20 (owner 2026-12-08: 「交談」 moved the camera and closed; play-1796713761 line 2999: scene 0 of the SwitchTalk handler itself
        came back as an empty 710 after 0.33 s). REF Kawari events/generic/SwitchTalk.lua + lua/player.rs get_switch_talk_target: the
        server resolves SwitchTalkVariation (the highest subrow whose Quest0/Quest1 are complete, an empty quest passes) to a DefaultTalk
        row, starts it NESTED (EventStart type 7 Nest, arg 5) on the same target and plays its scene 0 with HIDE_HOTBAR|NO_DEFAULT_CAMERA
        (0x2001); the return finishes the DefaultTalk, then the SwitchTalk. Variations: data/original-client/npcs/<T>.json (client-sheet).
        No variation / no data: the E19 path (scene 0 on the SwitchTalk handler)."""
        dt = switchtalk_target(s.ctx.get('npc'), s.handler, self.mirror.completed)
        if not dt:
            step.notes.append('SwitchTalk %#x: no DefaultTalk variation resolved, E19 scene 0 on the handler' % s.handler)
            self._route_DefaultTalk(s, step)
            return
        if dt in self.open:
            self._finish(self.open[dt], step)
        child = Session('DefaultTalk', dt, s.target, ev_type=EV_NEST, arg=SWITCHTALK_NEST_ARG)
        child.ctx['parent'] = s
        s.waiting = 'child'
        self._start(child, step)
        child.scenes = [dict(scene=0, flags=SCENE_FLAG_SHOP, params=[])]
        self._play_next(child, step)
        step.notes.append('SwitchTalk %#x -> DefaultTalk %#x nested (type 7, arg %d, scene 0 flags 0x2001; REF Kawari)' % (s.handler, dt, SWITCHTALK_NEST_ARG))

    def _route_Quest(self, s, step):
        qid, base = s.handler, s.ctx.get('base')
        plan = self.plans.get(qid)
        if plan is None:
            step.notes.append('quest %d has no plan (not in playable.json): started and finished' % qid)
            self._finish(s, step)
            self._unsupported_line(step, qid)
            return
        if qid in self.mirror.completed:
            step.notes.append('quest %d already completed' % qid)
            self._finish(s, step)
            return
        if qid == 66726:
            return _moogle_talk(self, s, step)
        if qid in _DAWN_QUESTS:
            # These quests are in playable.json already. Never fall back to generic talk or rewards.
            seq = (self.mirror.active.get(qid) or {}).get('seq', 0)
            it = _dawn_interaction(self, s, seq)
            if not it:
                self._finish(s, step, result=0)
                return
            s.ctx.update(quest=qid, seq=seq)
            self._scene_begin(s, step, it, 'dawn')
            return
        act = self.mirror.active.get(qid)
        trial_route = _trial_route(self.plans, qid)
        if trial_route is not None:
            return trial_route.route(self, s, step)
        if intro is not None and intro.route(self, s, step, qid, base, act):   # E26-intro (OF_QUEST_INTRO=1 only)
            return
        if qid==65981 and plan.get('trial') and act and act['seq']==255:
            # The host keeps one recovered item through a cancelled reward. UI8BL is unrelated.
            values=act.get('vars') or ()
            if self.table.territory!=148 or base!=1000421 or len(values)<2 or values[1]>>4 != 1:
                self._finish(s,step)
                return
        if qid==65808 and os.environ.get('OF_QUEST_EXCHANGE')=='1':
            seq=act['seq'] if act else 0
            route=_exchange_route(self,s,seq)
            it=self.scene_docs.interaction(qid,seq,actor_id=base) if route else None
            if (not it or it.get('placement')!=dict(territoryId=route[0],levelRow=route[2])
                    or [x['scene'] for x in it['playPlan']]!=route[3] or [x['scene'] for x in it['scenes']]!=route[3]
                    or (seq and [(x.get('eventItemId'),x.get('count')) for x in it['tradeItems']]!=[(route[4],1)])):
                self._finish(s,step)
                return
            if seq:
                it=dict(it,tradeItems=[dict(eventItemId=route[4],count=1)])
                if seq==255 and act.get('reportTradeConfirmed')==1005116:
                    it.update(headScene=4,scenes=it['scenes'][1:],playPlan=[dict(scene=4,playAfter=None,when=None)])
            s.ctx.update(quest=qid,seq=seq)
            self._scene_begin(s,step,it,'exchange')
            return
        if _report_enabled(self.plans,qid):
            seq=act['seq'] if act else 0
            row=_report_item_route(self,s,seq)
            if row and seq and (qid,3) in _UNVERIFIED_TERMINAL_FADE:
                # The final FadeOut follows FadeIn. Stop before spending the letter, including on relog.
                step.notes.append('quest %d scene 3: terminal FadeOut recovery OPEN, offline only' % qid)
                self._finish(s,step,result=0)
                return
            it=self.scene_docs.interaction(qid,seq,actor_id=base) if row else None
            if (not it or any([p['scene'] for p in it[k]]!=([2,3] if seq else [0,1]) for k in ('scenes','playPlan'))
                    or (seq and {x.get('eventItemId') for x in it['tradeItems']}!={row[3]})):
                self._finish(s,step,result=0)
                return
            if seq:
                # Duplicate script references to ITEM0 do not multiply the trade quantity.
                it=dict(it,tradeItems=[dict(eventItemId=row[3],count=row[4])])
                if act.get('reportTradeConfirmed')==base:
                    it.update(headScene=3,scenes=it['scenes'][1:],playPlan=[dict(scene=3,playAfter=None,when=None)])
            s.ctx.update(quest=qid,seq=seq)
            self._scene_begin(s,step,it,'report-item')
            return
        if qid==69396 and os.environ.get('OF_KEEPSAKE')=='1':
            seq=act['seq'] if act else 0
            row=_keepsake_route(self,s,seq)
            it=self.scene_docs.interaction(qid,seq,actor_id=base) if row else None
            if (not it or any([p['scene'] for p in it[k]]!=row[2] for k in ('scenes','playPlan'))
                    or it['completesStep']!=(row[2]!=[7])
                    or (row[3] and row[3] not in [x.get('eventItemId') for x in it['tradeItems']])):
                self._finish(s,step,result=0)
                return
            if row[3]:
                it=dict(it,tradeItems=[dict(eventItemId=row[3],count=1)])
                if seq==255 and act.get('reportTradeConfirmed')==1006193:
                    it.update(headScene=9,scenes=it['scenes'][1:],playPlan=[dict(scene=9,playAfter=None,when=None)])
            s.ctx.update(quest=qid,seq=seq)
            self._scene_begin(s,step,it,'keepsake')
            return
        if qid==65610 and plan.get('trial'):
            seq=act['seq'] if act else 0
            it=self.scene_docs.interaction(qid,seq,actor_id=base) if self.scene_docs else None
            chain=[0,1] if not seq else [21,22]
            if (not _strike_site(self,s,seq) or not it
                    or any([p['scene'] for p in it[k]]!=chain for k in ('scenes','playPlan'))
                    or (seq and [(x.get('eventItemId'),x.get('count')) for x in it['tradeItems']]!=[(2001470,1)])):
                self._finish(s,step,result=0)
                return
            if seq:
                if (qid,22) in _UNVERIFIED_TERMINAL_FADE:
                    step.notes.append('STRIKE scene 22 terminal FadeOut recovery OPEN; no trade')
                    self._finish(s,step,result=0)
                    return
                it=dict(it,tradeItems=[dict(eventItemId=2001470,count=1)])
                if act.get('reportTradeConfirmed')==base:
                    it.update(headScene=22,scenes=it['scenes'][1:],playPlan=[dict(scene=22,playAfter=None,when=None)])
            s.ctx.update(quest=qid,seq=seq)
            self._scene_begin(s,step,it,'strike')
            return
        if qid==66894 and plan.get('trial'):
            seq=act['seq'] if act else 0
            if not _scout_site(self,s,seq):
                self._finish(s,step,result=0)
                return
            s.ctx.update(quest=qid,seq=seq)
            if seq==3:
                # Two area targets have no mapped scene. Do not turn the warnings 10/11 into proof.
                self._rules(s,step,dict(type='quest-op',op='talk',questId=qid,seq=3,npc=base,
                                        scene=-1,instance=_SCOUT_SITES[base],result=1))
                return
            if seq==1:
                it=_scout_item(self,s,2)
            else:
                it=self.scene_docs.interaction(qid,seq,actor_id=base) if self.scene_docs else None
                chain=[0,1] if not seq else [16,17]
                if (not it or any([p['scene'] for p in it[k]]!=chain for k in ('scenes','playPlan'))
                        or (seq and [(x.get('eventItemId'),x.get('count')) for x in it['tradeItems']]!=[(2001215,2)])):
                    self._finish(s,step,result=0)
                    return
                if seq:
                    it=dict(it,tradeItems=[dict(eventItemId=2001215,count=2)])
                    if act.get('reportTradeConfirmed')==base:
                        it.update(headScene=17,scenes=it['scenes'][1:],playPlan=[dict(scene=17,playAfter=None,when=None)])
            if not it:
                self._finish(s,step,result=0)
                return
            self._scene_begin(s,step,it,'scouts')
            return
        if qid==69395 and os.environ.get('OF_TAVERN')=='1':
            seq=act['seq'] if act else 0
            it=_tavern_interaction(self,s,seq)
            if not it:
                self._finish(s,step,result=0)
                return
            s.ctx.update(quest=qid,seq=seq,tavern=True)
            self._scene_begin(s,step,it,'tavern')
            return
        if qid==66255 and plan.get('trial'):
            seq=act['seq'] if act else 0
            route=_supply_route(self,s,seq)
            it=self.scene_docs.interaction(qid,seq,actor_id=base) if route and self.scene_docs else None
            if (not it or [x['scene'] for x in it['playPlan']]!=route[1]
                    or [x['scene'] for x in it['scenes']]!=route[1]
                    or (seq==255 and [(x.get('eventItemId'),x.get('count'))
                                      for x in it['tradeItems']]!=[(2000578,1)])):
                self._finish(s,step)
                return
            if seq==255:
                it=dict(it,tradeItems=[dict(eventItemId=2000578,count=1)])
                if act.get('reportTradeConfirmed')==1000580:
                    it.update(headScene=13,scenes=it['scenes'][1:],playPlan=[dict(scene=13,playAfter=None,when=None)])
            s.ctx.update(quest=qid,seq=seq)
            self._scene_begin(s,step,it,it['stepType'])
            return
        if qid==65899 and _PILLARS_OFFLINE_ONLY:
            step.notes.append('PILLARS offline only: prior clears and fade recovery unverified')
            self._finish(s,step,result=0)
            return
        if qid==65624 and _MARSHAL_OFFLINE_ONLY:
            step.notes.append('MARSHAL offline only: no verified QB101 transition')
            self._finish(s,step,result=0)
            return
        if qid in _TRIAL_DIALOGUES and plan.get('trial'):
            seq=act['seq'] if act else 0
            row=_trial_dialogue_site(self,s,seq)
            blocked=next((n for n in row[3] if (qid,n) in _UNVERIFIED_TERMINAL_FADE),None) if row else None
            if blocked is not None:
                step.notes.append('quest %d scene %d: terminal FadeOut recovery OPEN, offline only' % (qid,blocked))
                self._finish(s,step,result=0)
                return
            st=self.plans.step(qid,seq)
            it=scene_interaction(self.scene_docs,qid,st,base) if row else None
            if qid == 66897 and row and self.scene_docs:
                it = self.scene_docs.interaction(qid, seq, actor_id=base)
                if row[0] == 129:
                    if (not it or it.get('completesStep') or it['headScene'] != 17
                            or any([p['scene'] for p in it[k]] != [17] for k in ('scenes', 'playPlan'))):
                        self._finish(s, step, result=0)
                        return
                    s.ctx.update(quest=qid, seq=seq)
                    self._scene_begin(s, step, it, 'command-room-entry')
                    return
            if qid==65899 and seq==0 and it:
                tail=it['playPlan'][-1] if it['playPlan'] else {}
                gate=tail.get('when') or {}
                if (tail.get('playAfter')!=0 or (gate.get('returnIndex'),gate.get('op'),gate.get('value'))!=(0,'==',1)
                        or [(sc['scene'],c['id']) for sc in it['scenes'] for c in sc.get('cutscenes',[])]!=[(1,694)]):
                    self._finish(s,step,result=0)
                    return
            if qid==65624 and seq==3 and row and self.scene_docs:
                it=self.scene_docs.interaction(qid,seq,actor_id=base)
                if (not it or [(sc.get('role'),(sc.get('startsQuestBattle') or {}).get('questBattleId'))
                                for sc in it['scenes']]!=[('quest-battle-prompt',101)]):
                    self._finish(s,step,result=0)
                    return
            if qid==65624 and seq==255 and it:
                gate=(it['playPlan'][-1].get('when') or {}) if it['playPlan'] else {}
                if ([sc.get('role') for sc in it['scenes']]!=['reward','completed']
                        or [c['id'] for sc in it['scenes'] for c in sc.get('cutscenes',[])]!=[626]
                        or it['playPlan'][-1].get('playAfter')!=11
                        or (gate.get('returnIndex'),gate.get('op'),gate.get('value'))!=(0,'==',1)):
                    self._finish(s,step,result=0)
                    return
            if qid==65618 and seq==255 and it and (
                    [c['id'] for sc in it['scenes'] for c in sc.get('cutscenes',[])]!=[620]
                    or [sc['role'] for sc in it['scenes']]!=['cutscene','reward']
                    or it['playPlan'][-1].get('playAfter')!=15):
                self._finish(s,step,result=0)
                return
            if qid==65614 and seq==3 and it:
                plan=it['playPlan']
                gate=plan[1].get('when') or {} if len(plan)==2 else {}
                if (not it['scenes'] or it['scenes'][0].get('role')!='confirm' or len(plan)!=2
                        or plan[1].get('playAfter')!=6 or (gate.get('returnIndex'),gate.get('op'),gate.get('value'))!=(0,'==',1)
                        or [c['id'] for sc in it['scenes'] for c in sc.get('cutscenes',[])]!=[615,616,617]):
                    self._finish(s,step,result=0)
                    return
            if qid==65613 and not seq and it and [c['id'] for sc in it['scenes'] for c in sc.get('cutscenes',[])]!=[613]:
                self._finish(s,step,result=0)
                return
            if qid==65620 and it and (any(sc.get('fadeOutWithoutFadeIn') for sc in it['scenes'])
                    or (seq==1 and (not it['playPlan'] or it['playPlan'][-1].get('playAfter')!=2
                        or [c['id'] for sc in it['scenes'] if sc['scene']==3 for c in sc.get('cutscenes',[])]!=[621]))):
                self._finish(s,step,result=0)
                return
            if qid==65611 and it and (any(sc.get('fadeOutWithoutFadeIn') for sc in it['scenes'])
                    or (seq==2 and not _snow_clip(it,8,611))):
                self._finish(s,step,result=0)
                return
            if qid==65588 and seq in (2,255) and it:
                # The original scene map put cutscene 606 on a bystander. Only use the corrected binding.
                if [c.get('id') for sc in it['scenes'] for c in sc.get('cutscenes',[])]!=[606 if seq==2 else 607]:
                    self._finish(s,step,result=0)
                    return
            if qid==69419 and row and seq==1:
                # Scene 2 requests talk once. Only host-confirmed kills can advance the stage.
                opening=self.scene_docs.interaction(qid,seq,actor_id=base) if self.scene_docs else None
                if opening and opening['headScene']==2 and not opening.get('completesStep'):
                    it=dict(opening,completesStep=True)
            if qid==66979 and row:
                it=_unrest_scene(self,seq,row)
                if it and not it['completesStep']:
                    s.ctx.update(quest=qid,seq=seq)
                    self._scene_begin(s,step,it,'unrest-hint')
                    return
            # Exact chains only. In particular, 69415 has no verified transition to scenes 5 or 6.
            if (not it or not it.get('completesStep')
                    or any([p['scene'] for p in it[k]]!=row[3] for k in ('scenes','playPlan'))):
                self._finish(s,step,result=0)
                return
            if qid==66996 and seq==2:
                if (not it.get('handsOverItems') or it['headScene']!=row[3][0]
                        or [(x.get('eventItemId'),x.get('count')) for x in it['tradeItems']]!=[(2001315,1)]):
                    self._finish(s,step,result=0)
                    return
                it=dict(it,tradeItems=[dict(eventItemId=2001315,count=1)])
                s.ctx['uniformBefore']=act['uniformMask']
            if qid==66883 and seq==6:
                item=_INQUIRY_DELIVERIES[base][1]
                if not it.get('handsOverItems') or [(x.get('eventItemId'),x.get('count')) for x in it['tradeItems']]!=[(item,1)]:
                    self._finish(s,step,result=0)
                    return
                it=dict(it,tradeItems=[dict(eventItemId=item,count=1)])
                s.ctx['inquiryBefore']=tuple(act['vars'][:3])
            s.ctx.update(quest=qid,seq=seq)
            self._scene_begin(s,step,it,st['type'])
            return
        if qid==69410 and plan.get('trial'):
            seq=act['seq'] if act else 0
            row=_chase_npc(self,s,seq)
            it=self.scene_docs.interaction(qid,seq,actor_id=base) if row and self.scene_docs else None
            if (not it or any([p['scene'] for p in it[k]]!=row[1] for k in ('scenes','playPlan'))
                    or it.get('completesStep')!=(row[1][0] not in _CHASE_OPTIONAL)):
                self._finish(s,step,result=0)
                return
            s.ctx.update(quest=qid,seq=seq)
            self._scene_begin(s,step,it,it['stepType'])
            return
        if plan.get('trial') and (qid in (66335,66337) or (qid==66336 and (self.plans.get(66337) or {}).get('trial'))):
            seq=act['seq'] if act else 0
            row=_join_npc(self,s,seq)
            it=self.scene_docs.interaction(qid,seq,actor_id=base) if row and self.scene_docs else None
            if (not it or any([p['scene'] for p in it[k]]!=row[3] for k in ('scenes','playPlan'))
                    or (row[4] and [(x.get('eventItemId'),x.get('count',1)) for x in it['tradeItems']]!=[(row[4],1)])):
                self._finish(s,step,result=0)
                return
            if qid==66335 and seq==1:
                it=dict(it,completesStep=act['vars'][0]==1)  # Snapshot before the warning, never grant on a late kill.
            if row[4]:
                it=dict(it,tradeItems=[dict(eventItemId=row[4],count=1)])
                if seq==255 and act.get('reportTradeConfirmed')==base:
                    it.update(headScene=row[3][1],scenes=it['scenes'][1:],playPlan=[dict(scene=row[3][1],playAfter=None,when=None)])
            s.ctx.update(quest=qid,seq=seq,joinNpc=True)
            self._scene_begin(s,step,it,it['stepType'])
            return
        if qid in (66322,66323) and plan.get('trial'):
            seq=act['seq'] if act else 0
            row=_floating_npc(self,s,seq)
            it=self.scene_docs.interaction(qid,seq,actor_id=base) if row and self.scene_docs else None
            chain=[14,15] if seq and qid==66323 else (row and row[2])
            if (not it or any([p['scene'] for p in it[k]]!=chain for k in ('scenes','playPlan'))
                    or (chain==[14,15] and [(x.get('eventItemId'),x.get('count')) for x in it['tradeItems']]!=[(2000617,5)])):
                self._finish(s,step,result=0)
                return
            if chain==[14,15]:
                it=dict(it,tradeItems=[dict(eventItemId=2000617,count=5)])
            if row[2]==[15]:
                it=dict(it,headScene=15,scenes=it['scenes'][1:],playPlan=[dict(scene=15,playAfter=None,when=None)])
            s.ctx.update(quest=qid,seq=seq)
            self._scene_begin(s,step,it,it['stepType'])
            return
        if qid==66274 and plan.get('trial'):
            seq=act['seq'] if act else 0
            it=self.scene_docs.interaction(qid,seq,actor_id=base) if self.scene_docs and _survey_npc(self,s,seq) else None
            if not it or any([p['scene'] for p in it[k]]!=([12] if seq else [0,1]) for k in ('scenes','playPlan')):
                self._finish(s,step,result=0)
                return
            s.ctx.update(quest=qid,seq=seq)
            self._scene_begin(s,step,it,it['stepType'])
            return
        if qid==69394 and plan.get('trial'):
            seq=act['seq'] if act else 0
            route=_mushroom_route(self,s,seq)
            it=self.scene_docs.interaction(qid,seq,actor_id=base) if route and self.scene_docs else None
            if (not it or [x['scene'] for x in it['playPlan']]!=route[2]
                    or [x['scene'] for x in it['scenes']]!=route[2]
                    or (seq==255 and [(x.get('eventItemId'),x.get('count'))
                                      for x in it['tradeItems']]!=[(2003005,3)])):
                self._finish(s,step)
                return
            if seq==255:
                it=dict(it,tradeItems=[dict(eventItemId=2003005,count=3)])
                if act.get('reportTradeConfirmed')==1000580:
                    it.update(headScene=10,scenes=it['scenes'][1:],playPlan=[dict(scene=10,playAfter=None,when=None)])
            s.ctx.update(quest=qid,seq=seq)
            self._scene_begin(s,step,it,it['stepType'])
            return
        if qid==66251 and plan.get('trial'):
            seq=act['seq'] if act else 0
            route=_contact_route(self,s,seq)
            it=_contact_scene(self,seq,route[2]) if route else None
            if (not it or bool(it['completesStep'])!=(seq!=3) or
                    (seq==255 and [(x.get('eventItemId'),x.get('count')) for x in it['tradeItems']]
                     !=[(2000573,1),(2000574,1)])):
                self._finish(s,step)
                return
            if seq==255:
                it=dict(it,tradeItems=[dict(x) for x in _CONTACT_ITEMS])
                if act.get('reportTradeConfirmed')==1000580:
                    it.update(headScene=9,scenes=it['scenes'][2:],playPlan=[dict(scene=9,playAfter=None,when=None)])
            s.ctx.update(quest=qid,seq=seq)
            self._scene_begin(s,step,it,it['stepType'])
            return
        if qid in (66292,66310) and os.environ.get('OF_BEACON')=='1' and (self.plans.get(66292) or {}).get('trial'):
            seq=act['seq'] if act else 0
            row=_beacon_route(self,s,seq)
            it=self.scene_docs.interaction(qid,seq,actor_id=base) if row and self.scene_docs else None
            if (not it or seq==1 or any([x['scene'] for x in it[k]]!=row[3] for k in ('playPlan','scenes'))
                    or (seq and row[4] not in [x.get('eventItemId') for x in it['tradeItems']])):
                self._finish(s,step,result=0)
                return
            if seq:
                it=dict(it,tradeItems=[dict(eventItemId=row[4],count=row[5])])
                if seq==255 and act.get('reportTradeConfirmed')==base:
                    it.update(headScene=row[3][1],scenes=it['scenes'][1:],playPlan=[dict(scene=row[3][1],playAfter=None,when=None)])
            s.ctx.update(quest=qid,seq=seq,beacon=True)
            self._scene_begin(s,step,it,it['stepType'])
            return
        if qid==66246 and plan.get('trial'):
            seq=act['seq'] if act else 0
            route=_milkroot_route(self,s,seq)
            it=self.scene_docs.interaction(qid,seq,actor_id=base) if route and self.scene_docs else None
            if (not it or seq==2 or [x['scene'] for x in it['playPlan']]!=route[2]
                    or [x['scene'] for x in it['scenes']]!=route[2]
                    or (seq==255 and [(x.get('eventItemId'),x.get('count',1))
                                      for x in it['tradeItems']]!=[(2000831,1)])):
                self._finish(s,step)
                return
            if seq==255:
                it=dict(it,tradeItems=[dict(eventItemId=2000831,count=1)])
                if act.get('reportTradeConfirmed')==1000540:
                    it.update(headScene=6,scenes=it['scenes'][1:],playPlan=[dict(scene=6,playAfter=None,when=None)])
            s.ctx.update(quest=qid,seq=seq)
            self._scene_begin(s,step,it,it['stepType'])
            return
        if qid in (66280,66282) and plan.get('trial'):
            seq=act['seq'] if act else 0
            row=_letter_route(self,s,seq)
            if row and qid==66282 and seq==2:
                s.ctx.update(mode='trial-arrival',quest=qid,seq=seq)
                s.scenes=[dict(scene=3)]
                self._play_next(s,step)
                return
            it=self.scene_docs.interaction(qid,seq,actor_id=base) if self.scene_docs and row else None
            if (not it or any([p['scene'] for p in it[k]]!=row[3] for k in ('playPlan','scenes'))):
                self._finish(s,step,result=0)
                return
            if qid==66280 and seq==255:
                if [x.get('eventItemId') for x in it.get('tradeItems',[])]!=[2000596]:
                    self._finish(s,step,result=0)
                    return
                it=dict(it,tradeItems=[dict(eventItemId=2000596,count=1)])
                if act.get('reportTradeConfirmed')==1000168:
                    it.update(headScene=8,scenes=it['scenes'][1:],playPlan=[dict(scene=8,playAfter=None,when=None)])
            s.ctx.update(quest=qid,seq=seq)
            self._scene_begin(s,step,it,'letter')
            return
        if qid==66050 and plan.get('trial'):
            seq=act['seq'] if act else 0
            row=_toto_route(self,s,seq)
            if seq==3 and row:
                # Retry after an interrupted arrival. The entrance NPC never grants duty credit.
                s.ctx.update(mode='trial-arrival',quest=qid,seq=seq)
                s.scenes=[dict(scene=4)]
                self._play_next(s,step)
                return
            it=self.scene_docs.interaction(qid,seq,actor_id=base) if self.scene_docs and row else None
            if (not it or it.get('completesStep')!=(seq!=2)
                    or any([p['scene'] for p in it[k]]!=row[2] for k in ('playPlan','scenes'))):
                self._finish(s,step,result=0)
                return
            s.ctx.update(quest=qid,seq=seq)
            self._scene_begin(s,step,it,'toto')
            return
        if qid in _AMBUSH_SITES and plan.get('trial'):
            seq=act['seq'] if act else 0
            row=_ambush_route(self,s,seq)
            it=self.scene_docs.interaction(qid,seq,actor_id=base) if self.scene_docs and row else None
            if (not it or any([x['scene'] for x in it[k]]!=row[2] for k in ('playPlan','scenes'))):
                self._finish(s,step,result=0)
                return
            # Request a talk on the ambush scene. The host keeps the same sequence until every defeat.
            s.ctx.update(quest=qid,seq=seq)
            self._scene_begin(s,step,dict(it,completesStep=True),'ambush')
            return
        if qid == 70057:
            seq = act['seq'] if act else 0
            row = _archon_site(self, s, seq)
            it = self.scene_docs.interaction(qid, seq, actor_id=base) if row else None
            if not it or any([x['scene'] for x in it[k]] != row[3] for k in ('scenes', 'playPlan')):
                self._finish(s, step, result=0)
                return
            s.ctx.update(quest=qid, seq=seq)
            self._scene_begin(s, step, it, it['stepType'])
            return
        if qid == 66347:
            seq = act['seq'] if act else 0
            row = _contest_route(self, s, seq)
            if not row:
                self._finish(s, step, result=0)
                return
            it = self.scene_docs.interaction(qid, seq, actor_id=base, min_rank=2)
            s.ctx.update(quest=qid, seq=seq, promptInstance=row[2])
            self._scene_begin(s, step, dict(it, completesStep=False) if seq == 1 else it,
                              'contest' if seq == 1 else it['stepType'])
            return
        if qid==69398 and plan.get('trial'):
            seq=act['seq'] if act else 0
            route=_pursuit_route(self,s,seq)
            it=self.scene_docs.interaction(qid,seq,actor_id=base) if route and self.scene_docs else None
            if (not it or any([x['scene'] for x in it[k]]!=route[2] for k in ('scenes','playPlan'))
                    or (seq==4 and (stn is None or not stn.instance_prompt(qid,self.plans.step(qid,seq),it)))):
                self._finish(s,step,result=0)
                return
            s.ctx.update(quest=qid,seq=seq,promptInstance=route[1])
            # Scene 3 requests an ambush. Only the host can credit the defeat.
            self._scene_begin(s,step,dict(it,completesStep=seq!=4),'pursuit' if seq==4 else it['stepType'])
            return
        if qid==66318 and plan.get('trial'):
            seq=act['seq'] if act else 0
            route=_wilred_route(self,s,seq)
            it=self.scene_docs.interaction(qid,seq,actor_id=base) if route and self.scene_docs else None
            if (not it or any([x['scene'] for x in it[k]]!=route[2] for k in ('playPlan','scenes'))
                    or (seq==2 and [(x.get('eventItemId'),x.get('count')) for x in it.get('tradeItems',[])]
                        !=[(2000974,1),(2000973,1)])
                    or (seq==3 and (stn is None or not stn.instance_prompt(qid,self.plans.step(qid,seq),it)))):
                self._finish(s,step,result=0)
                return
            if seq==2:
                it=dict(it,tradeItems=_wilred_trade())
            if seq==1:
                it=dict(it,completesStep=True)  # Send one interview receipt. The host owns the total.
            s.ctx.update(quest=qid,seq=seq,promptInstance=route[1])
            self._scene_begin(s,step,it,'wilred' if seq==3 else it['stepType'])
            return
        if qid==66260 and plan.get('trial'):
            seq=act['seq'] if act else 0
            route=_claxio_route(self,s,seq)
            it=self.scene_docs.interaction(qid,seq,actor_id=base) if route and self.scene_docs else None
            if (not it or it.get('completesStep')!=(seq!=3)
                    or [x['scene'] for x in it['playPlan']]!=route[2] or [x['scene'] for x in it['scenes']]!=route[2]
                    or (seq==3 and (stn is None or not stn.instance_prompt(qid,self.plans.step(qid,seq),it)))):
                self._finish(s,step)
                return
            s.ctx.update(quest=qid,seq=seq,promptInstance=route[1])
            self._scene_begin(s,step,it,'claxio' if seq==3 else it['stepType'])
            return
        if qid in _COMPANY_NPCS and plan.get('trial'):
            seq=act['seq'] if act else 0
            route=_company_route(self,s,qid,seq)
            it=self.scene_docs.interaction(qid,seq,actor_id=base) if route and self.scene_docs else None
            if (not it or it.get('completesStep')!=(seq!=2)
                    or [x['scene'] for x in it['playPlan']]!=[route[1]]
                    or [x['scene'] for x in it['scenes']]!=[route[1]]
                    or (seq==2 and (stn is None or not stn.instance_prompt(qid,self.plans.step(qid,seq),it)))):
                self._finish(s,step)
                return
            s.ctx.update(quest=qid,seq=seq,promptInstance=route[0])
            self._scene_begin(s,step,it,'company-rescue' if seq==2 else it['stepType'])
            return
        if qid==66047 and plan.get('trial'):
            seq=act['seq'] if act else 0
            route=_SPEECHES.get((seq,base))
            it=self.scene_docs.interaction(qid,seq,actor_id=base) if route and self.scene_docs else None
            if (not it or not it.get('completesStep') or not speech_ready(self,s,seq,base,route[1],it['headScene'])
                    or [x['scene'] for x in it['playPlan']]!=route[2] or [x['scene'] for x in it['scenes']]!=route[2]):
                self._finish(s,step)
                return
            s.ctx.update(quest=qid,seq=seq,speechSite=route[1])
            self._scene_begin(s,step,it,it['stepType'])
            return
        if qid==66110 and plan.get('trial'):
            # Five listeners share one count, so consult the host mask before generic counter retalk.
            seq=act['seq'] if act else 0
            route=_disguise_route(self,s,seq)
            it=self.scene_docs.interaction(qid,seq,actor_id=base) if self.scene_docs and route else None
            if (not it or not it['completesStep'] or [x['scene'] for x in it['playPlan']]!=route[1]
                    or [x['scene'] for x in it['scenes']]!=route[1]):
                self._finish(s,step)
                return
            if not route[2]:
                path=it.get('undressedPlan') or []
                reminders=it.get('undressedScenes') or []
                expected=[route[1][0],route[1][1]+1]
                if ([x['scene'] for x in path]!=expected or [x['scene'] for x in reminders]!=expected
                        or any(x['role']!='talk' for x in reminders)):
                    self._finish(s,step)
                    return
                it=dict(it,playPlan=path,scenes=reminders,completesStep=False,
                        nextSequenceOnComplete=None,hasCutscene=False)
            s.ctx.update(quest=qid,seq=seq)
            self._scene_begin(s,step,it,self.plans.step(qid,seq)['type'])
            return
        if qv is not None and act is not None and qv.on() and qv.pre_route(self, s, step, qid, base, act):   # E28 (OF_QUEST_VARS=1 only)
            return
        if tm is not None and act is not None and tm.pre_route(self, s, step, qid, base, act):   # E27-handover (OF_QUEST_TRADE_MULTI=1 only)
            return
        if qid in (65781,66213,66196,65879) and plan.get('trial'):
            seq=act['seq'] if act else 0
            if qid==65879:
                route={(0,1005116):(212,4170055,[0,1]),(1,1004584):(145,4163974,[2]),
                       (3,1005017):(146,4154609,[14]),(5,1005156):(145,4184530,[40]),
                       (255,1005012):(212,4147225,[51,52])}.get((seq,base))
                advances=bool(route)
            elif qid==66196:
                route={(0,1001353):(130,3146810,[0,1]),(1,1004621):(130,4088929,[2]),
                       (2,1002285):(140,3921235,[3]),(255,1001353):(130,3146810,[13])}.get((seq,base))
                advances=bool(route)
                if not route:
                    route={(2,1004623):(140,4088938,[4]),(2,1004624):(140,4088939,[5]),
                           (2,1004621):(130,4088929,[6]),(3,1004623):(140,4088938,[7]),
                           (3,1004624):(140,4088939,[8]),(3,1002285):(140,3921235,[9]),
                           (4,1004621):(130,4088929,[10])}.get((seq,base))
            elif qid==66213:
                route={(0,1000100):(132,1140490,[0,1]),(1,1004612):(148,4084697,[2]),
                       (255,1000100):(132,1140490,[14])}.get((seq,base))
                advances=bool(route)
                if seq==2 and base==1004612:
                    route=(148,4084697,[13])
                reminder={1004619:(4089310,3),1004620:(4089311,4),1004613:(4084782,5),
                          1004614:(4084784,6),1004615:(4084785,7)}.get(base)
                if seq in (1,2) and reminder:
                    site,scene=reminder
                    route=(148,site,[scene+(5 if seq==2 else 0)])
            else:
                # Keep the guard's briefing distinct from scene 20, even on the same placement.
                route={(0,1000972):(128,1673081,[0,1]),(1,1003621):(129,4203677,[2]),
                       (2,1017075):(138,6238941,[3]),(3,1004472):(138,4082815,[5]),
                       (255,1000972):(128,1673081,[21])}.get((seq,base))
                advances=bool(route)
                if not route:
                    route={(2,1003621):(129,4203677,[4]),(3,1017075):(138,6238941,[6]),
                           (3,1003621):(129,4203677,[13]),(4,1004472):(138,4082815,[20])}.get((seq,base))
                    if seq in (3,4) and base in range(1004473,1004479):
                        n=base-1004473
                        route=(138,(4082876,4082878,4082920,4082923,4082962,4082963)[n],[(7 if seq==3 else 14)+n])
            it=self.scene_docs.interaction(qid,seq,actor_id=base) if self.scene_docs and route else None
            if (not it or self.table.territory!=route[0] or s.target!=((1<<32)|route[1])
                    or (not seq and not _available(self.plans,self.mirror,qid))
                    or it.get('completesStep') is not advances or [x['scene'] for x in it['playPlan']]!=route[2]
                    or [x['scene'] for x in it['scenes']]!=route[2]):
                self._finish(s,step)
                return
            if qid==66196 and seq==4:
                if stn is None or not stn.instance_prompt(qid,self.plans.step(qid,seq),it):
                    self._finish(s,step)
                    return
                s.ctx.update(quest=qid,seq=seq,promptInstance=route[1])
                self._scene_begin(s,step,it,'uldah-qb44')
                return
            s.ctx.update(quest=qid,seq=seq,dungeonZone=route[0],dungeonSite=route[1],
                         dungeonAdvances=advances,dungeonHead=route[2][0])
            self._scene_begin(s,step,it,it['stepType'])
            return
        if qid == 65951 and stn is not None and stn.ship_trial(plan):
            seq = act['seq'] if act else 0
            route = {0:(1002274,3767041,[0]), 1:(1002456,3781814,[1]), 2:(1002456,3781814,[20]),
                     3:(1002456,3781814,[21,22]), 255:(1002238,3766680,[24])}.get(seq)
            st = self.plans.step(qid,seq)
            if (not st or not self.scene_docs or not route or self.table.territory != 135
                    or base != route[0] or s.target != ((1 << 32) | route[1])
                    or (not seq and not _available(self.plans,self.mirror,qid))):
                self._finish(s,step)
                return
            it = self.scene_docs.interaction(qid,seq,actor_id=base) if seq==2 else scene_interaction(self.scene_docs,qid,st,base)
            if (not it or [p['scene'] for p in it['playPlan']] != route[2]
                    or [sc['scene'] for sc in it['scenes']] != route[2]
                    or (seq==2 and it.get('completesStep'))
                    or (seq==3 and (act['vars'][1:3] != [17,16] or it['scenes'][0]['role']!='item-hand-over'
                        or [(x.get('eventItemId'),x.get('count',1)) for x in it['tradeItems']] !=
                            [(2000222,1),(2000223,1),(2000224,1)]))):
                self._finish(s,step)
                return
            s.ctx.update(quest=qid,seq=seq)
            self._scene_begin(s,step,it,'ship-trade' if seq==3 else st['type'])
            return
        if (qid in (66225,66226) and act and act['seq']==255 and handover_allowed()
                and os.environ.get('OF_QUEST_REPORT_TRADE')=='1' and os.environ.get('OF_SCENES_NEW')=='1'
                and act.get('reportTradeConfirmed')==1000972):
            reward = 3 if qid==66225 else 5
            it = scene_interaction(self.scene_docs,qid,self.plans.step(qid,255),base)
            scenes = [r for r in (it or {}).get('scenes',[]) if r.get('scene')==reward and r.get('reward')]
            if self.table.territory!=128 or base!=1000972 or s.target!=((1<<32)|1673081) or len(scenes)!=1:
                self._finish(s,step,result=0)
                return
            s.ctx.update(quest=qid,seq=255)
            self._scene_begin(s,step,dict(it,headScene=reward,scenes=scenes,handsOverItems=False,
                tradeItems=[],playPlan=[dict(scene=reward,playAfter=None,when=None)]),'report')
            return
        if (qid in (65866,65868,66164) and act and act['seq']==255 and handover_allowed()
                and all(os.environ.get(k)=='1' for k in ('OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_REPORT_TRADE'))
                and os.environ.get('OF_QUEST_VARS_SEED')!='off'):
            zone,npc,site,scene,item = {65866:(141,1001605,3955852,3,2000377),
                                        65868:(140,1002058,3629823,1,2000381),
                                        66164:(130,1001353,3146810,1,2000396)}[qid]
            it=scene_interaction(self.scene_docs,qid,self.plans.step(qid,255),base)
            amount=act['vars'][1]>>4
            items=[(x.get('eventItemId'),x.get('count',1)) for x in (it or {}).get('tradeItems',[])]
            if (not it or amount not in (0,1) or self.table.territory!=zone or base!=npc or s.target!=((1<<32)|site)
                    or [p['scene'] for p in it['playPlan']]!=[scene,scene+1]
                    or [(x['scene'],x['role']) for x in it['scenes']]!=[(scene,'item-hand-over'),(scene+1,'reward')]
                    or not (items==[(item,1)] or (qid in (65868,66164) and items==[(item,1)]*2))):
                self._finish(s,step)
                return
            # 65868 and 66164 have two identical scene-map references, but NpcTrade requests ITEM0 x1.
            it=dict(it,tradeItems=[dict(eventItemId=item,count=1)])
            if not amount:
                it.update(headScene=scene+1,scenes=it['scenes'][1:],playPlan=[dict(scene=scene+1,playAfter=None,when=None)])
            s.ctx.update(quest=qid,seq=255,baronTrade=(zone,npc,site,scene))
            self._scene_begin(s,step,it,'report')
            return
        if qid in _CAMP_ROUTES and plan.get('trial'):
            seq=act['seq'] if act else 0
            route=_CAMP_ROUTES[qid].get(seq)
            st=self.plans.step(qid,seq)
            it=self.scene_docs.interaction(qid,seq,actor_id=base) if self.scene_docs and st else None
            reminder=_CAMP_REMINDERS.get((seq,base)) if qid==66158 else None
            if not route or not it or (not reminder and base!=route[1]):
                self._finish(s,step)
                return
            site,scenes=reminder or route[2:]
            if (not _camp_ready(self,qid,seq,s.target,site) or bool(it['completesStep'])==bool(reminder)
                    or [p['scene'] for p in it['playPlan']]!=scenes or [p['scene'] for p in it['scenes']]!=scenes):
                self._finish(s,step)
                return
            if not reminder and route[0]=='hand-over':
                if [x.get('eventItemId') for x in it['tradeItems']]!=[2000390]:
                    self._finish(s,step)
                    return
                it=dict(it,tradeItems=[dict(eventItemId=2000390,count=1)])
            s.ctx.update(quest=qid,seq=seq)
            self._scene_begin(s,step,it,st['type'])
            return
        if qid==66156 and plan.get('trial'):
            seq=act['seq'] if act else 0
            site={1003929:3967311,1005136:4175947,1003969:4101683}.get(base)
            scene={(0,1003929):0,(1,1005136):1,(2,1005136):4,(4,1005136):9,
                   (5,1003969):12,(5,1005136):13,(255,1003929):16,(255,1005136):17,
                   (255,1003969):18}.get((seq,base))
            st=self.plans.step(qid,seq)
            it=self.scene_docs.interaction(qid,seq,actor_id=base) if self.scene_docs and st else None
            if (not it or not site or scene is None or self.table.territory!=145
                    or (s.target!=((1<<32)|site) and self.table.entity_of.get(('npc',site))!=s.target)
                    or (not seq and not _available(self.plans,self.mirror,qid))
                    or [p['scene'] for p in it['playPlan']]!=[scene] or [p['scene'] for p in it['scenes']]!=[scene]
                    or bool(it['completesStep'])!=(scene in (0,1,9,12,16))):
                self._finish(s,step)
                return
            s.ctx.update(quest=qid,seq=seq)
            self._scene_begin(s,step,it,st['type'])
            return
        if qid==66154 and plan.get('trial'):
            seq=act['seq'] if act else 0
            st=self.plans.step(qid,seq)
            npc=s.ctx.get('npc') or {}
            site=npc.get('instanceId')
            if (not st or self.table.territory!=145 or not npc or
                    not (s.target==((1<<32)|site) or self.table.spawned.get(s.target)==('npc',npc))):
                self._finish(s,step)
                return
            if seq==1:
                # ACTOR1..3 have no aligned dialogue. The host checks proximity and owns the receipt.
                if (base in (1003942,1003943,1003944) and site==3975199+(base-1003942)
                        and st['type']=='station-proof' and any(n['enpcBaseId']==base and n['levelRow']==site
                            for n in st.get('targetEnpc',[]))):
                    i=base-1003942
                    if qv and not qv.nibble(act['vars'],('UI8BL','UI8AL','UI8BH')[i]):
                        s.ctx.update(quest=qid,seq=seq)
                        self._rules(s,step,dict(type='quest-op',op='talk',questId=qid,seq=seq,npc=base,instance=site))
                        return
                self._finish(s,step)
                return
            it=scene_interaction(self.scene_docs,qid,st,base)
            expected={0:[0,1],255:[19,20]}.get(seq)
            if (not expected or not it or base!=1003929 or site!=3967311
                    or (not seq and not _available(self.plans,self.mirror,qid))
                    or [x['scene'] for x in it['playPlan']]!=expected
                    or [x['scene'] for x in it['scenes']]!=expected):
                self._finish(s,step)
                return
            if seq==255:
                amount=act['vars'][1]>>4
                if (amount not in (0,3) or [x['role'] for x in it['scenes']]!=['item-hand-over','reward']
                        or [(x.get('eventItemId'),x.get('count')) for x in it.get('tradeItems',[])]!=[(2000399,3)]):
                    self._finish(s,step)
                    return
                if not amount:
                    it=dict(it,headScene=20,scenes=it['scenes'][1:],playPlan=[dict(scene=20,playAfter=None,when=None)])
            s.ctx.update(quest=qid,seq=seq)
            self._scene_begin(s,step,it,st['type'])
            return
        if qid==66039 and plan.get('trial'):
            seq=act['seq'] if act else 0
            st=self.plans.step(qid,seq)
            it=scene_interaction(self.scene_docs,qid,st,base)
            expected={0:[0],255:[10,11]}.get(seq)
            if (not expected or not it or self.table.territory!=140 or base!=1002061
                    or s.target!=((1<<32)|3629834) or (not seq and not _available(self.plans,self.mirror,qid))
                    or plan['trial'].get('stoneItem')!=2000369
                    or [x['scene'] for x in it['playPlan']]!=expected
                    or [x['scene'] for x in it['scenes']]!=expected):
                self._finish(s,step)
                return
            if seq==255:
                amount=act['vars'][1]>>4
                if (amount not in (0,3) or [x['role'] for x in it['scenes']]!=['item-hand-over','reward']
                        or [(x.get('eventItemId'),x.get('count')) for x in it.get('tradeItems',[])]!=[(2000369,3)]):
                    self._finish(s,step)
                    return
                if amount==0:  # Confirmed handover survived a reward cancellation.
                    it=dict(it,headScene=11,scenes=it['scenes'][1:],playPlan=[dict(scene=11,playAfter=None,when=None)])
            s.ctx.update(quest=qid,seq=seq)
            self._scene_begin(s,step,it,st['type'])
            return
        if qid==65843 and plan.get('trial'):
            seq=act['seq'] if act else 0
            scene={0:0,255:13}.get(seq)
            st=self.plans.step(qid,seq)
            it=scene_interaction(self.scene_docs,qid,st,base)
            if (scene is None or not it or self.table.territory!=141 or base!=1001447
                    or s.target!=((1<<32)|2464318) or (not seq and not _available(self.plans,self.mirror,qid))
                    or [x['scene'] for x in it['playPlan']]!=[scene]
                    or [x['scene'] for x in it['scenes']]!=[scene]):
                self._finish(s,step)
                return
            s.ctx.update(quest=qid,seq=seq)
            self._scene_begin(s,step,it,st['type'])
            return
        if qid == 65939 and plan.get('trial'):
            seq = act['seq'] if act else 0
            route = {0:(1003245,4137926,[0]), 1:(1003246,3921240,[1]), 4:(1003246,3921240,[11,12]),
                     5:(1003245,4137926,[17]), 255:(1001000,1673111,[18])}.get(seq)
            st = self.plans.step(qid, seq)
            if (not st or not self.scene_docs or not route or self.table.territory != (128 if seq == 255 else 138)
                    or base != route[0] or s.target != ((1 << 32) | route[1])
                    or (not seq and not _available(self.plans, self.mirror, qid))):
                self._finish(s, step)
                return
            it = scene_interaction(self.scene_docs, qid, st, base)
            if (not it or [p['scene'] for p in it.get('playPlan', [])] != route[2]
                    or [sc['scene'] for sc in it['scenes']] != route[2]
                    or (seq == 4 and (act['vars'][1] != 1 or it['scenes'][0]['role'] != 'item-hand-over'
                        or [(i.get('eventItemId'), i.get('count')) for i in it.get('tradeItems', [])] != [(2000344,1)]))):
                self._finish(s, step)
                return
            s.ctx.update(quest=qid, seq=seq)
            self._scene_begin(s, step, it, st['type'])
            return
        if qid == 66081 and plan.get('trial'):
            # ManSea009. Boots in a bag are insufficient. The guard asks again after the banquet.
            seq = act['seq'] if act else 0
            wearing = getattr(self,'equipped_item',lambda slot:0)(7) == 3760
            route = {(0,1000972):(128,1673081,[0],True),
                     (1,1001029):(129,4054953,[2,3,4] if wearing else [2,5],wearing),
                     (1,1003355):(129,4146187,[6],False),
                     (255,1001029):(129,4054953,[8],False),
                     (255,1002694):(198,4087076,[7],True)}.get((seq,base))
            if (not route or not self.scene_docs or self.table.territory!=route[0]
                    or s.target!=((1<<32)|route[1]) or plan['trial'].get('equipItem')!=3760
                    or (not seq and not _available(self.plans,self.mirror,qid))
                    or (seq==1 and base==1001029 and act['vars'][0] & 15)):
                self._finish(s,step)
                return
            doc = self.scene_docs.get(qid) or {}
            matches = [i for i in doc.get('interactions',[]) if i['sequence']==seq and i['actor']['id']==base
                       and i['headScene']==route[2][0] and i['completesStep'] is route[3]
                       and [v['scene'] for v in i['playPlan']]==route[2]
                       and [v['scene'] for v in i['scenes']]==route[2]
                       and (seq!=1 or base!=1001029 or i.get('trialEquipped') is wearing)]
            if len(matches)!=1:
                self._finish(s,step)
                return
            it = matches[0]
            mode = it['stepType']
            if seq==255 and base==1001029:
                mode='command-room-entry'
                it=dict(it,scenes=[dict(it['scenes'][0],role=mode)])
            s.ctx.update(quest=qid,seq=seq)
            self._scene_begin(s,step,it,mode)
            return
        if qid==66087:
            seq=act['seq'] if act else 0
            route={(0,1001353):(130,3146810,[0,1,2],True),
                   (1,1004005):(131,4094111,[3],False), (1,1004002):(210,4094165,[4,5],True),
                   (2,1004002):(210,4094165,[9],False),
                   (255,1004005):(131,4094111,[11],False), (255,1004003):(210,4094167,[12,13],True),
                   (255,1004002):(210,4094165,[14],False)}.get((seq,base))
            if (not route or not plan.get('trial') or not self.scene_docs or self.table.territory!=route[0]
                    or s.target!=((1<<32)|route[1]) or os.environ.get('OF_QB38')!='1'
                    or os.environ.get('OF_ROOM_WARP')!='1' or not handover_allowed()
                    or (seq==0 and not _available(self.plans,self.mirror,qid))
                    or (seq==1 and base==1004002 and act['vars'][1]>>4!=1)):
                self._finish(s,step)
                return
            matches=[i for i in (self.scene_docs.get(qid) or {}).get('interactions',[])
                     if i['sequence']==seq and i['actor']['id']==base and i.get('completesStep') is route[3]
                     and i['headScene']==route[2][0] and [x['scene'] for x in i['scenes']]==route[2]
                     and [x['scene'] for x in i['playPlan']]==route[2]
                     and not any(x.get('startsQuestBattle') for x in i['scenes'])]
            if len(matches)!=1:
                self._finish(s,step)
                return
            it=matches[0]
            mode=it['stepType']
            if base==1004005:
                mode='command-room-entry'
                it=dict(it,scenes=[dict(it['scenes'][0],role=mode)])
            elif seq==1 and (it['scenes'][0]['role']!='item-hand-over' or
                    [(i.get('eventItemId'),i.get('count',1)) for i in it.get('tradeItems',[])]!=[(2000398,1)]):
                self._finish(s,step)
                return
            s.ctx.update(quest=qid,seq=seq,shadowZone=route[0],shadowSite=route[1])
            self._scene_begin(s,step,it,mode)
            return
        if qid==65872 and plan.get('trial'):
            seq=act['seq'] if act else 0
            route={0:(1002071,3629901,[0,1]),1:(1003816,3931797,[2]),255:(1002058,3629823,[9])}.get(seq)
            st=self.plans.step(qid,seq)
            if (not route or not st or self.table.territory!=140 or base!=route[0] or s.target!=((1<<32)|route[1])
                    or (seq==0 and not _available(self.plans,self.mirror,qid))
                    or (seq==1 and act['vars'][0]&15)):
                self._finish(s,step)
                return
            it=scene_interaction(self.scene_docs,qid,st,base)
            if (not it or [x['scene'] for x in it['playPlan']]!=route[2]
                    or [x['scene'] for x in it['scenes']]!=route[2]
                    or (seq==1 and (it['scenes'][0]['role']!='quest-battle-prompt'
                        or (it['scenes'][0].get('startsQuestBattle') or {}).get('questBattleId')!=39))
                    or (seq!=1 and any(x.get('startsQuestBattle') for x in it['scenes']))):
                self._finish(s,step)
                return
            if seq==1:
                s.ctx['promptInstance']=route[1]
            s.ctx.update(quest=qid,seq=seq)
            self._scene_begin(s,step,it,'uldah-qb39' if seq==1 else st['type'])
            return
        if qid == 65856 and plan.get('trial') and act and act['seq'] == 4:
            # Only ACTOR6 at the ruins asks about QB18. AL is the battle flag in this phase.
            st = self.plans.step(qid, 4)
            it = scene_interaction(self.scene_docs, qid, st, base)
            if (base != 1002955 or self.table.territory != 141 or s.target != ((1 << 32) | 3817007)
                    or act['vars'][0] & 15 or not it or it['headScene'] != 17
                    or [sc['scene'] for sc in it['scenes']] != [17]
                    or (it['scenes'][0].get('startsQuestBattle') or {}).get('questBattleId') != 18):
                self._finish(s, step)
                return
            s.ctx.update(quest=qid, seq=4, promptInstance=3817007)
            self._scene_begin(s, step, it, 'uldah-qb18')
            return
        if qid == 66080 and plan.get('trial'):
            # ManSea007. Scene 4 is the western La Noscea prompt, never the city's trade follow-up.
            seq = act['seq'] if act else 0
            st = self.plans.step(qid, seq)
            route = {(0,1000972):(128,1673081,[0,1]), (1,1003282):(128,4102426,[2,3]),
                     (2,1003283):(138,4102420,[4]), (255,1003282):(128,4102426,[11,12])}.get((seq,base))
            if (not route or not st or not self.scene_docs or self.table.territory != route[0]
                    or s.target != ((1 << 32) | route[1])
                    or (seq == 0 and not _available(self.plans, self.mirror, qid))
                    or (seq == 1 and act['vars'][1] >> 4 != 1)
                    or (seq == 2 and act['vars'][0] & 15)):
                self._finish(s, step)
                return
            it = scene_interaction(self.scene_docs, qid, st, base)
            if (not it or [p['scene'] for p in it.get('playPlan', [])] != route[2]
                    or [sc['scene'] for sc in it.get('scenes', [])] != route[2]
                    or (seq == 1 and (it['scenes'][0]['role'] != 'item-hand-over'
                        or [(i.get('eventItemId'),i.get('count',1)) for i in it.get('tradeItems', [])] != [(2000519,1)]))
                    or (seq == 2 and (it['scenes'][0]['role'] != 'quest-battle-prompt'
                        or (it['scenes'][0].get('startsQuestBattle') or {}).get('questBattleId') != 36))
                    or (seq != 2 and any(sc.get('startsQuestBattle') for sc in it['scenes']))):
                self._finish(s, step)
                return
            if seq == 2:
                s.ctx['promptInstance'] = route[1]
            s.ctx.update(quest=qid, seq=seq)
            self._scene_begin(s, step, it, {1:'limsa-letter',2:'limsa-qb36'}.get(seq, st['type']))
            return
        if qid == 65950 and plan.get('trial'):
            # SubSea117. The pirate walks away in scene 3. Only the captain can prompt QB24.
            seq = act['seq'] if act else 0
            st = self.plans.step(qid, seq)
            route = {(0,1002237):(3766655,0), (1,1002229):(3765383,1), (1,1002240):(3766692,2),
                     (2,1002651):(3961746,3), (3,1002237):(3766655,4),
                     (4,1002238):(3766680,7), (255,1002237):(3766655,8)}.get((seq,base))
            if (not route or not st or not self.scene_docs or self.table.territory != 135
                    or s.target != ((1 << 32) | route[0])
                    or (seq == 0 and not _available(self.plans, self.mirror, qid))
                    or (seq == 1 and (act['vars'][0] & 15 if base == 1002229 else act['vars'][1] >> 4))
                    or (seq == 3 and act['vars'][0] & 15)):
                self._finish(s, step)
                return
            it = scene_interaction(self.scene_docs, qid, st, base)
            if (not it or [p['scene'] for p in it.get('playPlan', [])] != [route[1]]
                    or [sc['scene'] for sc in it.get('scenes', [])] != [route[1]]):
                self._finish(s, step)
                return
            sc = it['scenes'][0]
            mode = st['type']
            if seq == 3:
                if (sc.get('role') != 'quest-battle-prompt'
                        or (sc.get('startsQuestBattle') or {}).get('questBattleId') != 24):
                    self._finish(s, step)
                    return
                mode = 'limsa-qb24'
                s.ctx['promptInstance'] = route[0]
            elif sc.get('startsQuestBattle'):
                self._finish(s, step)
                return
            s.ctx.update(quest=qid, seq=seq)
            self._scene_begin(s, step, it, mode)
            return
        if qid == 66005 and plan.get('trial'):
            # SubSea057: reject stale targets and the displaced seq 3 prompt in the original map.
            # No flat fallback: a talk result can never stand in for QB29.
            seq = act['seq'] if act else 0
            st = self.plans.step(qid, seq)
            if (not st or not self.scene_docs or self.table.territory != (128 if seq == 255 else 134)
                    or base not in {n['enpcBaseId'] for n in st.get('targetEnpc', [])}
                    or seq == 5 or (seq == 0 and not _available(self.plans, self.mirror, qid))):
                self._finish(s, step)
                return
            it = scene_interaction(self.scene_docs, qid, st, base)
            if not it or it.get('actor', {}).get('id') != base:
                self._finish(s, step)
                return
            mode = st['type']
            if seq == 4:
                if (base != 1002647 or s.target != (3949674 | (1 << 32))
                        or [(x.get('scene'), x.get('role'), (x.get('startsQuestBattle') or {}).get('questBattleId'))
                            for x in it.get('scenes', [])] != [(19, 'quest-battle-prompt', 29)]
                        or [p['scene'] for p in it.get('playPlan', [])] != [19]):
                    self._finish(s, step)
                    return
                mode = 'limsa-qb29'
                s.ctx['promptInstance'] = 3949674
            elif any(sc.get('startsQuestBattle') for sc in it.get('scenes', [])):
                self._finish(s, step)
                return
            s.ctx.update(quest=qid, seq=seq)
            self._scene_begin(s, step, it, mode)
            return
        if qid == 66002 and plan.get('trial'):
            # SubSea054: never fall back to the flat first-rescue scene or skip a trade window.
            seq = act['seq'] if act else 0
            st = self.plans.step(qid, seq)
            if (self.table.territory != 134 or not st or not self.scene_docs
                    or base not in {n['enpcBaseId'] for n in st.get('targetEnpc', [])}
                    or (seq == 0 and not _available(self.plans, self.mirror, qid))):
                self._finish(s, step)
                return
            if seq == 1:
                # Talking to Sevrin may play the reminder. Only the targeted emote advances.
                it = self.scene_docs.interaction(qid, seq, actor_id=base)
                if not it or it['headScene'] != 1 or it.get('completesStep'):
                    self._finish(s, step)
                    return
            else:
                it = scene_interaction(self.scene_docs, qid, st, base)
                if not it:
                    self._finish(s, step)
                    return
            s.ctx.update(quest=qid, seq=seq)
            self._scene_begin(s, step, it, st['type'])
            return
        if qid == 66055 and plan.get('trial') and base == 1006492:
            seq = act['seq'] if act else 0
            if (seq in (0,1) and self.table.territory == 132 and s.target == (4265780 | (1<<32))
                    and self.scene_docs and (seq == 1 or _available(self.plans,self.mirror,qid))):
                it = self.scene_docs.interaction(qid,seq,actor_id=base)
                if it and [x['scene'] for x in it['playPlan']] == ([0,1] if seq==0 else [4]):
                    s.ctx.update(quest=qid,seq=seq)
                    self._scene_begin(s,step,it,'garuda-flight')
                    return
            self._finish(s,step)
            return
        if qid == 70058 and act and act['seq'] == 6 and base == 1039201:
            st = self.plans.step(qid,6)
            if (plan.get('trial') and self.table.territory == 1053 and s.target == (9164247 | (1<<32))
                    and st and st['type']=='quest-battle' and st.get('questBattleId')==5061
                    and qbp is not None and qbp.capability_on() and self.scene_docs):
                doc = self.scene_docs.get(qid) or {}
                prompts = [sc for it in doc.get('interactions',[]) for sc in it['scenes']
                           if sc['scene']==24 and sc.get('role')=='quest-battle-prompt'
                           and (sc.get('startsQuestBattle') or {}).get('questBattleId')==5061]
                if len(prompts)==1:
                    it = dict(sequence=6,stepType='quest-battle',actor=dict(id=base),headScene=24,
                              scenes=[dict(prompts[0],requestKind=11)],completesStep=False,
                              playPlan=[dict(scene=24,playAfter=None,when=None)])
                    s.ctx.update(quest=qid,seq=6,finaleInstance=9164247)
                    self._scene_begin(s,step,it,'finale-prompt')
                    return
            self._finish(s,step)
            return
        if qid==66064 and plan.get('trial'):
            seq=act['seq'] if act else 0
            route={(0,1004004):(130,4077648,[0,1]), (1,1001353):(130,3146810,[2]),
                   (2,1004433):(130,4077455,[4]), (4,1002693):(128,4081264,[11]),
                   (5,1001029):(129,4054953,[16,17,18]), (6,1002695):(128,4081477,[24]),
                   (8,1002830):(132,4081627,[35]), (255,1000460):(133,3854439,[42,43,44,45])}.get((seq,base))
            st=self.plans.step(qid,seq)
            it=scene_interaction(self.scene_docs,qid,st,base)
            if (not route or not it or self.table.territory!=route[0] or s.target!=((1<<32)|route[1])
                    or (not seq and not _available(self.plans,self.mirror,qid))
                    or [x['scene'] for x in it['playPlan']]!=route[2]
                    or [x['scene'] for x in it['scenes']]!=route[2]):
                self._finish(s,step)
                return
            if seq==255 and act['vars'][1]==0:
                # The host consumed BL at scene 42. Reopening a declined reward must not trade again.
                it=dict(it,headScene=45,scenes=it['scenes'][-1:],tradeItems=[],handsOverItems=False,
                        playPlan=[dict(scene=45,playAfter=None,when=None)])
            s.ctx.update(quest=qid,seq=seq,envoyArea=route[0],envoySite=route[1])
            self._scene_begin(s,step,it,st['type'])
            return
        if qid==66082 and plan.get('trial') and base!=1001029:
            seq=act['seq'] if act else 0
            route = {(0,1002694):(198,4087076,[0,1]), (1,1000972):(128,1673081,[3]),
                     (2,1002695):(128,4081477,[4]), (4,1002830):(132,4081627,[11]),
                     (5,1000460):(133,3854439,[16,17,18]), (6,1000106):(132,1141020,[24]),
                     (8,1004336):(130,4087565,[35]), (255,1001821):(131,2621121,[42,43,44,45])}.get((seq,base))
            st=self.plans.step(qid,seq)
            it=scene_interaction(self.scene_docs,qid,st,base)
            if (not route or not it or self.table.territory!=route[0] or s.target!=((1<<32)|route[1])
                    or (not seq and not _available(self.plans,self.mirror,qid))
                    or [x['scene'] for x in it['playPlan']]!=route[2]
                    or [x['scene'] for x in it['scenes']]!=route[2]):
                self._finish(s,step)
                return
            s.ctx.update(quest=qid,seq=seq)
            self._scene_begin(s,step,it,st['type'])
            return
        if (qid in (65985,66043) and base==1000460) or (qid==66082 and base==1001029):
            territory,site=(129,4054953) if qid==66082 else (133,3854439)
            seq,scene=(255,8) if qid==65985 else (0,2)
            it=self.scene_docs.interaction(qid,seq,actor_id=base) if self.scene_docs else None
            eligible=(act and act['seq']==255) if qid==65985 else (act is None and _available(self.plans,self.mirror,qid))
            if (eligible and plan.get('trial') and self.table.territory==territory and
                    (s.target & 0xffffffff)==site and os.environ.get('OF_ROOM_WARP')=='1' and
                    it and it['headScene']==scene and len(it['scenes'])==1 and not it.get('completesStep')):
                it=dict(it,scenes=[dict(it['scenes'][0],role='command-room-entry')])
                s.ctx.update(quest=qid,seq=seq)
                self._scene_begin(s,step,it,'command-room-entry')
            else:
                self._finish(s,step)
            return
        if qid in (65983,65984) and base == 1000423:
            seq = act['seq'] if act else 0
            scene = {(65983,1):5,(65983,255):22,(65984,0):2}.get((qid,seq))
            eligible = (plan.get('trial') if qid==65983 else
                        act is None and 65983 in self.mirror.completed and _available(self.plans,self.mirror,qid))
            if (eligible and scene and self.table.territory == 132 and
                    (s.target & 0xffffffff) == 3861082 and os.environ.get('OF_ROOM_WARP') == '1'):
                # The guard can also take the player back before accepting 65984.
                it = dict(sequence=seq,actor=dict(id=base),headScene=scene,completesStep=False,
                          scenes=[dict(scene=scene,role='command-room-entry',isCutscene=False,handsOverItems=False)],
                          playPlan=[dict(scene=scene,playAfter=None,when=None)])
                s.ctx.update(quest=qid,seq=seq)
                self._scene_begin(s,step,it,'command-room-entry')
            else:
                self._finish(s,step)
            return
        if qid in (66540, 66541, 66057) and base == 1006530:
            seq = act['seq'] if act is not None else 0
            scene = {(66540,255):21, (66541,0):2, (66541,1):4, (66541,3):8, (66541,255):51, (66057,0):3}.get((qid,seq))
            it = self.scene_docs.interaction(qid, seq, actor_id=base) if self.scene_docs else None
            if (plan.get('trial') and scene and self.table.territory == 156 and
                    (act is not None or _available(self.plans, self.mirror, qid)) and
                    (s.target & 0xffffffff) == 4264514 and os.environ.get('OF_ROOM_WARP') == '1' and
                    os.environ.get('OF_WORKSHOP_TRIAL') == '1' and it and it['headScene'] == scene
                    and len(it['scenes']) == 1 and not it.get('completesStep')):
                it = dict(it, scenes=[dict(it['scenes'][0], role='workshop-entry')])
                s.ctx.update(quest=qid, seq=seq)
                self._scene_begin(s, step, it, 'workshop-entry')
            else:
                self._finish(s, step)
            return
        if act is None:
            if not _available(self.plans, self.mirror, qid):
                step.notes.append('quest %d not available (level/prerequisites)' % qid)
                self._finish(s, step)
                return
            st = self.plans.step(qid, 0)
            guild = st.get('type') == GUILD_JOIN_STEP
            s.ctx.update(mode='guild-join' if guild else 'accept', quest=qid)
            it = scene_interaction(self.scene_docs, qid, st, base) if self.scene_docs is not None else None
            if it is not None:
                self._scene_begin(s, step, it, 'guild-join' if guild else 'accept')
                return
            s.scenes = [dict(scene=x['scene'], flags=0, params=[], offer=x['offer'], accepted=x['accepted']) for x in st['scenes']]
            if not s.scenes:
                step.notes.append('quest %d accept step has no scene' % qid)
                self._finish(s, step)
                return
            self._play_next(s, step)
            return
        st = self.plans.step(qid, act['seq'])
        if (qid == 66057 and plan.get('trial') and act['seq'] in (2,3)
                and base in (1006567,1006568,1006569,1007611)):
            # Success lines belong to targeted salutes. A click is never evidence of a salute.
            self._finish(s, step)
            return
        if qid == 66057 and base == 1007537 and act['seq'] in (2,3,4,5):
            seq = act['seq']
            it = self.scene_docs.interaction(qid, seq, actor_id=base) if self.scene_docs else None
            if (plan.get('trial') and self.table.territory == 156 and (s.target & 0xffffffff) == 4298768
                    and it and it['headScene'] == {2:14,3:26,4:31,5:36}[seq] and len(it['scenes']) == 1):
                s.ctx.update(quest=qid, seq=seq)
                self._scene_begin(s, step, dict(it, scenes=[dict(it['scenes'][0], role='escape-entry')]), 'escape-entry')
            else:
                self._finish(s, step)
            return
        if qid == 66541 and base == 1006559 and act['seq'] in (4,5,6,7):
            seq = act['seq']
            scene = {4:9,5:17,6:23,7:30}[seq]
            it = self.scene_docs.interaction(qid, seq, actor_id=base) if self.scene_docs else None
            if (plan.get('trial') and self.table.territory == 156 and (s.target & 0xffffffff) == 4265704
                    and os.environ.get('OF_QUEST_RANGE') == '1' and os.environ.get('OF_QUEST_RANGE_FALLBACK') != '0'
                    and it and it['headScene'] == scene and len(it['scenes']) == 1):
                s.ctx.update(quest=qid, seq=seq)
                self._scene_begin(s, step, dict(it, completesStep=False), 'workshop-ride')
            else:
                self._finish(s, step)
            return
        if qid == 66446 and self.plans.get(qid).get('trial') and (
                (act['seq'] == 1 and base in (1006407, 1006408, 1006409, 1006410)) or
                (act['seq'] == 2 and base == 1006407)):
            # The four warnings and Francel's reminder never grant a rescue.
            doc = self.scene_docs.get(qid) if self.scene_docs else None
            head = base - 1006407 + 2 if act['seq'] == 1 else 12
            it = next((x for x in (doc or {}).get('interactions', []) if x['sequence'] == act['seq']
                       and x['actor']['id'] == base and x['headScene'] == head and x.get('completesStep') is False), None)
            if it is None:
                self._finish(s, step)
                return
            s.ctx.update(quest=qid, seq=act['seq'])
            self._scene_begin(s, step, it, 'talk')
            return
        if qid == 66422 and act['seq'] == 1 and base == 1006731 and self.plans.get(qid).get('trial'):
            # ACCESS_MESSAGE in scene 3 uses UI8AL < 2. The host also checks both distinct placements.
            ready = (int(act['vars'][0]) & 15) == 2
            doc = self.scene_docs.get(qid) if self.scene_docs else None
            it = next((x for x in (doc or {}).get('interactions', []) if x['sequence'] == 1
                       and x['actor']['id'] == base and x['headScene'] == (4 if ready else 3)
                       and x.get('completesStep') == ready), None)
            if it is None:
                self._finish(s, step)
                return
            s.ctx.update(quest=qid, seq=1)
            self._scene_begin(s, step, it, 'talk')
            return
        if qid == 69399 and act['seq'] == 255 and base == 1006240:
            # Medrod's reminder must never dispatch the reward until rules confirm the targeted emote.
            ready = act.get('reportEmoteConfirmed') is True
            doc = self.scene_docs.get(qid) if self.scene_docs else None
            matches = [it for it in (doc or {}).get('interactions', []) if it['sequence'] == 255
                       and it['actor']['id'] == base and it['headScene'] == (5 if ready else 6)]
            if len(matches) != 1 or bool(matches[0].get('completesStep')) != ready:
                step.notes.append('69399: missing trial report scene')
                self._finish(s, step)
                return
            s.ctx.update(quest=qid, seq=255)
            self._scene_begin(s, step, matches[0], 'report' if ready else 'talk')
            return
        if qid==65985 and act['seq']==1 and base==1000286:
            src=self.scene_docs.interaction(qid,1,actor_id=base) if self.scene_docs else None
            if (not plan.get('trial') or self.table.territory!=133 or (s.target & 0xffffffff)!=1354953
                    or not src or src['headScene']!=5 or len(src['scenes'])!=1):
                self._finish(s,step)
                return
            # ManFst009: 5 asks for the mask. Never let that reminder grant admission.
            wearing=getattr(self,'equipped_item',lambda slot:0)(2)==2651
            line=src['scenes'][0]
            scenes=[dict(line,scene=2,talkLines=1),dict(line,scene=3 if wearing else 5)]
            if wearing:
                scenes.append(dict(scene=4,role='cutscene',isCutscene=True,handsOverItems=False,
                                   cutscenes=[dict(id=i) for i in (62,63,68)]))
            it=dict(src,headScene=2,scenes=scenes,hasCutscene=wearing,completesStep=wearing,
                    nextSequenceOnComplete=255 if wearing else None,
                    playPlan=[dict(scene=v['scene'],playAfter=scenes[i-1]['scene'] if i else None,when=None)
                              for i,v in enumerate(scenes)])
            s.ctx.update(quest=qid,seq=1)
            self._scene_begin(s,step,it,'talk')
            return
        if qid == 66088 and act['seq'] == 1 and base == 1001821:
            source = self.scene_docs.interaction(qid, 1, actor_id=base) if self.scene_docs else None
            if source is None or source['headScene'] != 5:
                step.notes.append('66088: guard needs the verified source scene')
                self._finish(s, step)
                return
            # Scene 5 is the missing-earring reminder. Only a positive equipment match
            # may play the invitation and banquet. The host rechecks on completion.
            it = dict(source, completesStep=False, nextSequenceOnComplete=None)
            if getattr(self, 'equipped_item', lambda slot: 0)(8) == 4196:
                invitation = dict(source['scenes'][0], scene=3, talkLines=1)
                banquet = dict(scene=4, role='cutscene', isCutscene=True, handsOverItems=False,
                               cutscenes=[dict(id=i) for i in (144, 63, 224)])
                it.update(headScene=3, scenes=[invitation, banquet], hasCutscene=True, completesStep=True,
                          nextSequenceOnComplete=255, playPlan=[dict(scene=3, playAfter=None, when=None),
                                                             dict(scene=4, playAfter=3, when=None)])
            s.ctx.update(quest=qid, seq=1)
            self._scene_begin(s, step, it, 'talk')
            return
        if (qid==65920 and act['seq']==255 and base==1002932 and self.scene_docs is not None
                and (self.plans.get(65917) or {}).get('trial')):
            # Leonnie is still a listener, but only the other actor may pay the reward.
            reminder=self.scene_docs.interaction(qid,255,actor_id=base,trigger='talk')
            if (reminder and reminder.get('completesStep') is False and reminder.get('headScene')==3
                    and [(sc['scene'],sc['role']) for sc in reminder['scenes']]==[(3,'talk')]):
                s.ctx.update(quest=qid,seq=255)
                self._scene_begin(s,step,reminder,'talk')
                return
        if qid==66046 and act['seq']==1 and base==1005119 and self.scene_docs is not None:
            reminder=self.scene_docs.interaction(qid,1,actor_id=base,trigger='talk')
            if (self.table.territory==212 and s.target==((1<<32)|4170096) and reminder
                    and reminder.get('completesStep') is False and reminder.get('headScene')==2
                    and [(sc['scene'],sc['role']) for sc in reminder['scenes']]==[(2,'talk')]):
                s.ctx.update(quest=qid,seq=1)
                self._scene_begin(s,step,reminder,'talk')
            else:
                self._finish(s,step)
            return
        who = {n['enpcBaseId'] for n in (st or {}).get('targetEnpc', [])}
        it = scene_interaction(self.scene_docs, qid, st, base) if self.scene_docs is not None and base in who else None
        if qid == 66001 and act['seq'] == 1:
            # Each farmer has one distinct talk. Never play the generic first-actor fallback.
            expected = base - 1002634 if base in who else 0
            if (self.table.territory != 134 or expected not in range(1,6) or not it
                    or it.get('actor', {}).get('id') != base or it.get('headScene') != expected
                    or [(x.get('scene'), x.get('role')) for x in it.get('scenes', [])] != [(expected, 'talk')]
                    or [x.get('scene') for x in it.get('playPlan', [])] != [expected]):
                self._finish(s,step,result=0)
                return
            s.ctx['farmer_scene'] = expected
        if it is not None:
            s.ctx.update(quest=qid, seq=act['seq'])
            self._scene_begin(s, step, it, st['type'])
            return
        if qid==65665 and plan.get('trial') and act['seq'] in (2,3):
            # A missing actor mapping must never play a sibling scene or advance the prompt by talk.
            self._finish(s,step)
            return
        if qid == 66196 and act['seq'] == 4 and base == 1004621:
            step.notes.append('QB44 prompt unavailable; keep the post-duty step')
            self._finish(s, step)
            return
        if st is None or base not in who or st['type'] not in ('talk', 'report'):
            step.notes.append('quest %d seq %d: nothing to do with NPC %s' % (qid, act['seq'], base))
            self._finish(s, step)
            return
        if battle_prompt_unanswered(qid, st, base):   # E28 build-2: an active quest whose battle prompt nobody answers would lock the player (live3 item 3)
            step.notes.append('quest %d seq %d: NPC %s plays a quest-battle prompt and the CT 9003 answer is off (OF_QB_PROMPT=1 + OF_QUEST_BATTLE=instance '
                              '+ OF_DUTY=1); finished without the scene' % (qid, act['seq'], base))
            self._finish(s, step)
            return
        s.ctx.update(mode='report' if st['type'] == 'report' else 'talk', quest=qid, seq=act['seq'])
        s.scenes = [dict(scene=x['scene'], flags=0, params=[], reward=x['reward'], completed=x['completed']) for x in st['scenes']]
        if not s.scenes:
            step.notes.append('quest %d seq %d has no mapped scene' % (qid, act['seq']))
            self._finish(s, step)
            return
        self._play_next(s, step)

    def _unsupported_line(self, step, qid):
        """E19: a visible line for a quest the client offered but this server has no plan for (after its EventFinish). SystemLogMessage with
        handler 0 (the generic path prints the LogMessage row; same carrier as the loot line) and a parameter-free TC row; the row choice is
        an implementation_choice (UNSUPPORTED_QUEST_LOG_ROW). No free-text chat builder is verified on this route, so the quest id is only in
        the front log."""
        row = unsupported_quest_log_row()
        if row <= 0:
            return
        step.packets.append(pk('SystemLogMessage', ip.system_log_message(row, [], handler_id=0)))
        step.notes.append('quest %d unsupported: SystemLogMessage row %d sent' % (qid, row))

    def _on_return(self, s, step, cur, params):
        k = s.kind
        if k == 'Warp' and 'flightDesk' in s.ctx:
            site, enabled = s.ctx['flightDesk']
            ok = (params == [1] and len(self.open)==1 and os.environ.get('OF_CITY_FLIGHT')=='1'
                  and os.environ.get('OF_TRAVEL')!='0' and os.environ.get('OF_NO_TRAVEL')!='1')
            if 131177 <= s.handler <= 131184:
                ok = ok and type(params[0]) is int and _saucer_site(self, s) == site
            commit = ok and enabled and os.environ.get('OF_CITY_FLIGHT_CONFIRM')=='1'
            step.notes.append('city desk %d row %d return count=%d first=%s commit=%s' %
                              (site,s.handler,len(params),params[:1],commit))
            self._finish(s,step,result=int(ok))
            if ok:
                step.rules.append(dict(type='city-flight',row=s.handler,instance=site,commit=commit))
            return
        if k == 'Quest':
            mode = s.ctx['mode']
            if intro is not None and mode == intro.MODE:   # E26-intro
                return intro.on_return(self, s, step, cur, params)
            if qv is not None and mode == qv.MODE:   # E28 quest-var-sync repeat scene (only pre_route sets this mode)
                return qv.on_return(self, s, step, cur, params)
            if mode == 'accept':
                if cur.get('offer') or (not any(x.get('offer') for x in s.scenes) and cur.get('accepted')):
                    if params and params[0] == 1:
                        self._rules(s, step, dict(type='quest-op', op='accept', questId=s.ctx['quest'], npc=s.ctx['base']))
                        return
                    step.notes.append('offer declined (return %s)' % (params,))
                    s.scenes = []
                self._play_next(s, step)
            elif mode=='inquiry-replay' and s.handler==66883:
                if (cur['scene']!=4 or params or self.table.territory!=131
                        or (self.mirror.active.get(66883) or {}).get('seq')!=2 or self.mirror.active[66883]['vars'][0]&15):
                    self._finish(s,step,result=0)
                    return
                self._rules(s,step,dict(type='quest-op',op='range',questId=66883,seq=2,scene=4,npc=0,
                                        listener=5000000,levelRow=4663959,instance=4663959,result=1,source='server-pos'))
            elif mode=='white-trail-replay' and s.handler==66728:
                if (cur['scene']!=4 or params or self.table.territory!=140
                        or (self.mirror.active.get(66728) or {}).get('seq')!=2):
                    self._finish(s,step,result=0)
                    return
                self._rules(s,step,dict(type='quest-op',op='range',questId=66728,seq=2,scene=4,npc=0,
                                        listener=5000000,levelRow=4502916,instance=4502916,result=1,source='server-pos'))
            elif mode=='trial-arrival' and s.handler==66282:
                if (cur['scene']!=3 or params or self.table.territory!=212 or os.environ.get('OF_SYLPH_LETTER')!='1'
                        or (self.mirror.active.get(66282) or {}).get('seq')!=2):
                    self._finish(s,step,result=0)
                    return
                self._rules(s,step,dict(type='quest-op',op='scene-finished',questId=66282,seq=2,
                                        scene=3,npc=0,listener=5020000,instance=96,result=1))
            elif mode=='trial-arrival' and s.handler==66337:
                if (cur['scene']!=4 or params or self.table.territory!=148
                        or (self.mirror.active.get(66337) or {}).get('seq')!=3):
                    self._finish(s,step,result=0)
                    return
                self._rules(s,step,dict(type='quest-op',op='scene-finished',questId=66337,seq=3,
                                        scene=4,npc=0,listener=5020000,instance=1040,result=1))
            elif mode=='trial-arrival' and s.handler==65620:
                if cur['scene']!=12 or params or not _snow_return(self,65620):
                    self._finish(s,step,result=0)
                    return
                self._rules(s,step,dict(type='quest-op',op='scene-finished',questId=65620,seq=5,
                                        scene=12,npc=0,listener=5020000,instance=377,result=1))
            elif mode=='trial-arrival' and s.handler==65611:
                if cur['scene']!=26 or params or not _snow_return(self):
                    self._finish(s,step,result=0)
                    return
                self._rules(s,step,dict(type='quest-op',op='scene-finished',questId=65611,seq=5,
                                        scene=26,npc=0,listener=5020000,instance=1062,result=1))
            elif mode=='trial-arrival' and s.handler==66050:
                if cur['scene']!=4 or params or not _toto_ready(self,3):
                    self._finish(s,step,result=0)
                    return
                self._rules(s,step,dict(type='quest-op',op='scene-finished',questId=66050,seq=3,
                                        scene=4,npc=0,listener=5020000,instance=1039,result=1))
            elif mode == 'trial-arrival' and s.handler in (70057, 70058):
                seq = s.ctx['seq']
                destinations = {4: (140, 11)} if s.handler == 70057 else self._FINALE_ARRIVALS
                if (s.ctx['quest'] != s.handler or (self.mirror.active.get(s.handler) or {}).get('seq') != seq
                        or self.table.territory != s.arg or destinations.get(seq) != (s.arg, cur['scene'])
                        or (s.handler == 70057 and (qbp is None or not qbp.quest_served(70057) or 70057 in self.mirror.completed))):
                    self._finish(s, step, result=0)
                    return
                self._rules(s, step, dict(type='quest-op', op='room-arrival', questId=s.handler,
                                          seq=seq, scene=cur['scene']))
            elif mode == 'trial-arrival':
                self._rules(s, step, dict(type='quest-op', op='room-arrival', questId=s.ctx['quest']))
            elif mode == 'guild-join':
                # E19: guild dialogue (65719). Join = params[0] == GUILD_JOIN_RESULT (INFERRED from the scene's Lua return); the rules complete
                # the quest without reward (RunService.QuestGuildJoin through quest-op complete) and the answer brings the 419 flag.
                step.notes.append('quest %d guild dialogue scene %s returned %s' % (s.ctx['quest'], cur['scene'], params))
                if params and params[0] == guild_join_result(s.ctx['quest']):
                    self._rules(s, step, dict(type='quest-op', op='complete', questId=s.ctx['quest'], npc=s.ctx['base'], choice=0))
                    return
                step.notes.append('guild dialogue ended without a join (return %s; client-lua-static ClsThm001 returns false on every branch)' % (params,))
                self._play_next(s, step)
            elif mode == 'talk':
                if params and params[0] != 1:
                    # E21 quest-wire P4: after the strip a non-empty return is a Yes/No (scene 3 Yes = [1]); only Yes advances
                    step.notes.append('talk return %s is not a Yes: quest not advanced' % (params,))
                    self._finish(s, step, result=1)
                    return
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
            if cur['scene'] == self.shop_scenes[-1] and len(params) >= 2 and params[0] == ep.SHOP_MODE_BUYBACK:
                self._shop_request(s, step, params, via='return')
            elif cur['scene'] == self.shop_scenes[-1] and len(params) >= 3:
                self._shop_request(s, step, params, via='return')
            else:
                self._play_next(s, step)
        elif k == 'Aetheryte':
            self._aetheryte_return(s, step, cur, params)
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
        s.scenes = [dict(scene=sc, flags=SCENE_FLAG_SHOP if sc == self.shop_scenes[-1] else 0,
                         params=self._buyback_params([0]) if sc == self.shop_scenes[-1] else [])
                    for sc in self.shop_scenes]
        self._play_next(s, step)

    def _shop_request(self, s, step, params, via):
        """Buy [1, index, qty]: index = position in the shop's item list (GilShopItem subrow, INFERRED), the client's ExecuteBuy builds
        [1, index, count] (MEASURED). Sell [2, container, slot] (E19, MEASURED play-1796683808 on EventReturn 486, handler 0x40047 scene 10:
        [2, 0, 1] is bag 0 slot 1, [2, 0, 0] bag 0 slot 0, [2, 3500, 17] armoury main-hand slot 17); the window sends no quantity, so the
        whole stack is sold (INFERRED). The rules check the container (bags 0-3 and armoury, never equipped 1000). Carrier family is U3."""
        if e27sh is not None: e27sh.on_request(self, s, step, params, via)   # E27 wire-shops probe (OF_E27_SHOPS_PROBE=1 only)
        mode, a, b = (list(params) + [0, 0, 0])[:3]
        shop = s.ctx.get('shop')
        if mode == ep.SHOP_MODE_BUYBACK:
            self._rules(s, step, dict(type='shop-op', op='buyback', shopId=s.handler, index=a, via=via))
            return
        if mode == ep.SHOP_MODE_BUY and shop and 0 <= a < len(shop['items']) and b >= 1:
            it = shop['items'][a]
            self._rules(s, step, dict(type='shop-op', op='buy', shopId=s.handler, index=a, item=it['item'], qty=b, via=via))
        elif mode == ep.SHOP_MODE_SELL and len(params) >= 3:
            self._rules(s, step, dict(type='shop-op', op='sell', shopId=s.handler, container=a, slot=b, qty=0, via=via))
        else:
            step.notes.append('shop request %s not understood: window stays open' % (list(params),))
            self._shop_reply(s, step, [0, 100])

    BUYBACK_PARAMS = 22     # REFERENCE Kawari buyback.rs: 10 lines x 22 u32 (item, qty, unit price, -, -, shop, -, -, condition, ...)

    def _buyback_params(self, lead, clear=False):
        """E20 owner item 4: the shop window's buy-back tab is filled from the scene params after the lead (intro [0], replies [mode, 100|0]);
        Send all ten zero rows when clearing the last item. Initial empty lists keep the E19 form. Layout REFERENCE Kawari (retail sends 221/222 u32)."""
        lines = getattr(self, 'buyback', None) or []
        # OF_SHOP_BUYBACK=0: the E19 reply form (lead only). The 222-param form selects the 255-capacity EventPlay, whose size is the one
        # family size not confirmed in the recorder (1048 vs 1052 REFERENCE): if the shop window misbehaves after a sale, turn this off.
        if (not lines and not clear) or os.environ.get('OF_SHOP_BUYBACK', '1') == '0':
            return list(lead)
        out = list(lead) + [0] * (10 * self.BUYBACK_PARAMS)
        for i, b in enumerate(lines[:10]):
            o = len(lead) + i * self.BUYBACK_PARAMS
            out[o] = int(b['item'])          # HQ flag position unknown (Kawari fills item id only): gap
            out[o + 1] = int(b['qty']); out[o + 2] = int(b['price']); out[o + 5] = int(b.get('shopId') or 0); out[o + 8] = int(b.get('cond') or 0)
        return out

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
        if e27sh is not None: e27sh.on_reply(self, s, step, params)   # E27 wire-shops probe (OF_E27_SHOPS_PROBE=1 only)

    def _shop_result(self, s, step, msg):
        clear = msg.get('buyback') == [] and msg.get('op') == 'buyback'
        if isinstance(msg.get('buyback'), list):
            self.buyback = msg['buyback']
        if msg.get('accepted'):
            loot = dict(msg, type='inv-loot', source='gil', drops=[])
            if inv_flow is not None:
                step.packets.extend(inv_flow.loot_packets_from(loot))   # 835 per changed slot; source gil adds no 750/751 line
            row = {'buy': ep.LOG_BUY, 'sell': ep.LOG_SELL, 'buyback': ep.LOG_BUYBACK}.get(msg['op'], ep.LOG_BUY)
            params = [int(msg['item']), int(msg['qty']), int(msg['total'])]   # item, quantity, quantity x price (REFERENCE Kawari order)
            step.packets.append(pk('SystemLogMessage', ip.system_log_message(row, params, handler_id=s.handler)))
            lead = {'buy': [1, 100], 'sell': [2, 0], 'buyback': [ep.SHOP_MODE_BUYBACK, 100]}.get(msg['op'], [1, 100])   # sell terminator 0 (REFERENCE)
            self._shop_reply(s, step, self._buyback_params(lead, clear=clear))
        else:
            step.notes.append('shop %s refused: %s' % (msg.get('op'), msg.get('reason')))
            # A repeated click can arrive after our last-row clear. Only the host's
            # explicit empty snapshot confirms that there is nothing left to display.
            stale_empty = (msg.get('op') == 'buyback' and msg.get('reason') == 'bad-index'
                           and msg.get('buyback') == [])
            self._shop_reply(s, step, self._buyback_params([0, 100], clear=stale_empty))

    # ---- aetheryte
    def _route_Aetheryte(self, s, step):
        aid = s.handler & 0xFFFF
        s.ctx['aetheryte'] = aid
        if intro is not None and intro.route_aetheryte(self, s, step, aid):   # E26-intro (OF_QUEST_INTRO=1 only)
            return
        request = dict(type='aetheryte-op', op='attune', id=aid)
        if e27tp is not None and e27tp.chapters_on() and (70 <= aid <= 87 or aid == 90 or aid >= 98 and aid != 125):
            instance = e27tp.chapter_instance(self.table, s.target, aid)
            if instance is None:
                step.notes.append('chapter crystal: missing or mismatched placement')
                self._finish(s, step, result=0)
                return
            request['instance'] = instance
        if aid not in self.mirror.attuned:
            self._rules(s, step, request)
            return
        self._aetheryte_menu(s, step)

    def _aetheryte_menu(self, s, step):
        s.scenes = [dict(scene=0, flags=SCENE_FLAG_MENU, params=[0])]
        self._play_next(s, step)

    def learn_teleport(self, s, step, aid):
        step.packets.append(('ActorControlSelf', ip.OP['ActorControlSelf'], ip.actor_control_self(ep.ACS_LEARN_TELEPORT, aid, 1)))
        step.learned.append(aid)
        self.attune_notice(s, step, aid)

    def attune_notice(self, s, step, aid):
        if s.ctx.pop('attune_cast_id', None) == aid:
            # Never show the teleport tutorial for a shard or repeat it for later destinations.
            # Scene 3 for shard completion is a separate, unverified visual.
            try:
                from e27_teleport_wire import load_aetherytes
                rows = load_aetherytes()
            except (ImportError, OSError, ValueError, KeyError, TypeError):
                step.notes.append('attune: missing travel rows, skipping tutorial')
                return
            if rows.get(aid, {}).get('teleportListed'):
                first = not any(rows.get(other, {}).get('teleportListed') for other in self.mirror.attuned if other != aid)
                step.packets.append(('EventNotice', 484, struct.pack('<IBBxxI', 0x50000 | aid, 0, 1, int(first))))

    def _aetheryte_result(self, s, step, msg):
        aid = s.ctx['aetheryte']
        scenes = [dict(scene=0, flags=SCENE_FLAG_MENU, params=[0])]
        if msg.get('accepted', True):
            self.mirror.attuned.add(aid)
            if msg.get('newlyAttuned'):
                self.learn_teleport(s, step, aid)
                if self.attune_scene is not None:
                    scenes.insert(0, dict(scene=self.attune_scene, flags=0, params=[]))
        else:
            step.notes.append('attune refused: %s' % msg.get('reason'))
        s.scenes = scenes
        self._play_next(s, step)

    def _aetheryte_return(self, s, step, cur, params):
        """Menu scene 0 answers. MEASURED e14-t3 (the owner clicked the shard 咒術士行會前, handler 0x50022, in 130): the aethernet window opened
        and its returns were [4, 0], [] (closed) and [4, 9] (乙太之光廣場 = Aetheryte 9). REFERENCE Sapphire Aetheryte.cpp: two results with cmd 4
        = aethernet to result[1]; one result 1 = set home point. Before E14 every answer only finished the event and the character stayed in
        place: after [4, x] the client waits for the warp (REFERENCE Kawari AethernetShard.lua: finish first, then warp, or it softlocks).
        The event is finished first, then the warp goes through the travel lane (rules RunService.Aethernet, zone message on acceptance)."""
        aid = s.ctx.get('aetheryte', s.handler & 0xFFFF)
        if len(params) >= 2 and params[0] == 4 and params[1]:
            self._finish(s, step)
            step.travel.append({'op': 'aethernet', 'from': aid, 'to': int(params[1])})
            if e27tp is not None and e27tp.on(): step.notes.append(e27tp.aethernet_note(self, aid, int(params[1])))
            step.notes.append('aethernet %d -> %d requested (menu return %s)' % (aid, params[1], params))
            return
        if len(params) == 1 and params[0] == 1:
            self._finish(s, step)
            step.travel.append({'op': 'set-home', 'aetheryte': aid})
            step.notes.append('set home point %d requested (menu return %s)' % (aid, params))
            return
        if params:
            step.notes.append('aetheryte %d menu return %s not handled: finished' % (aid, params))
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
        terr = int(getattr(self.table, 'territory', 0) or 0)
        if k == 'EnterTerritory?' and (d.get('handler', 0) >> 16) == 0x13 and opening_enter_mode() in ('scene40', 'scene0'):
            return self._opening_enter(d, opening_enter_mode(), terr)     # E26-enter F2 (TEST switch OF_OPENING_ENTER, default off)
        if k=='ActionResult?' and d.get('handler')==66894 and (self.plans.get(66894) or {}).get('trial'):
            # Same inferred carrier as the tavern trial. Neither a generic 473 nor Inventory proves use.
            step=Step()
            s=Session('Quest',66894,d['target'],ev_type=ep.EVENT_TYPE['ActionResult'],arg=d['arg'],
                      quest=66894,seq=1,base=1008683)
            it=_scout_item(self,s,3)
            valid=len(payload)==24 and d['arg']==2001214 and d['value']==1
            note='SCOUTS inferred 953 route=%s item=%s success=%s busy=%s' % (
                bool(it),d['arg']==2001214,d['value']==1,bool(self.open))
            if 66894 in self.open:
                step.notes.append(note)
                return step
            if not valid or not it or self.open:
                step=unhandled_start_step(d,self.player_id,terr)
                step.notes.append(note)
                return step
            step.notes.append(note)
            s.ctx['scoutTreatment']=it
            self._start(s,step)
            self._rules(s,step,dict(type='quest-op',op='interact',questId=66894,seq=1,scene=3,
                                    npc=1008683,instance=4628572,eventItem=2001214,result=1))
            return step
        if k=='ActionResult?' and d.get('handler')==69395 and os.environ.get('OF_TAVERN')=='1':
            # INFERRED 953 carrier. No item use on a Talk, Inventory return or generic item request.
            step=Step()
            s=Session('Quest',69395,d['target'],ev_type=ep.EVENT_TYPE['ActionResult'],arg=d['arg'],
                      quest=69395,seq=1,base=1002934,tavern=True)
            it=_tavern_interaction(self,s,1,use=True)
            valid=len(payload)==24 and d['arg']==2003006 and d['value']==1
            note='TAVERN inferred 953 route=%s item=%s success=%s busy=%s' % (
                bool(it),d['arg']==2003006,d['value']==1,bool(self.open))
            if 69395 in self.open:
                step.notes.append(note)
                return step
            if not valid or not it or self.open:
                step=unhandled_start_step(d,self.player_id,terr)
                step.notes.append(note)
                return step
            step.notes.append(note)
            s.ctx['tavernNotice']=it
            self._start(s,step)
            self._rules(s,step,dict(type='quest-op',op='interact',questId=69395,seq=1,scene=3,
                                    npc=1002934,instance=3767183,eventItem=2003006,result=1))
            return step
        if stn is not None and k in ('ActionResult?', 'Emote?') and stn.carriers():   # E27-eobj (OF_QUEST_EOBJ_CARRIER=953|994): C3 / C4 on a quest EObj
            r = stn.on_other(self, d)
            if r is not None:
                return r
        if k=='Emote?' and d.get('handler')==66280 and d.get('emote')==22:
            pending=self.open.get(66280)
            if pending and pending.ctx.get('sceneMode')=='lookout-feedback':
                return Step()
        if (k=='Emote?' and d.get('handler')==66979 and d.get('emote')
                and (self.plans.get(66979) or {}).get('trial')):
            if 66979 in self.open:
                return Step()  # A duplicate cannot interrupt a reward or emit another receipt.
            if d['emote']!=35 and not self.open and (self.mirror.active.get(66979) or {}).get('seq')==255:
                s=Session('Quest',66979,d['target'],ev_type=ep.EVENT_TYPE['Emote'],arg=d['emote'],
                          quest=66979,base=1009049,seq=255)
                row=_trial_dialogue_site(self,s,255)
                if row and row[3]==[15]:
                    it=_unrest_scene(self,255,(*row[:3],[17]))
                    if it:
                        step=Step()
                        self._start(s,step)
                        self._scene_begin(s,step,it,'unrest-hint')
                        return step
        if (k=='Emote?' and d.get('handler')==66251 and d.get('emote')
                and d.get('target') in ((1<<32)|1146516,self.table.entity_of.get(('npc',1146516)))):
            step=Step()
            # A delayed duplicate after CT500 and the host answer must not
            # abort the matching feedback scene through the generic fallback.
            pending=self.open.get(66251)
            if pending and pending.ctx.get('sceneMode')=='contact-feedback' and pending.arg==d['emote']:
                return step
            if d['emote']!=11 and _contact_feedback(self,step,6,d['emote']):
                return step
        # A second native range notification may follow the position update that
        # opened the same scene. Its completion belongs to the ongoing event.
        if (k in ('WithinRange?', 'OutsideRange?') and d.get('handler') in self.open and
                (self.open[d['handler']].ctx.get('msq_stage') or {}).get('op') == 'arrival'):
            return Step()
        if (d.get('handler') in (66726, 66897, 69421) and d['handler'] in self.open and
                k in ('WithinRange?', 'OutsideRange?', 'EnterTerritory?')):
            return Step()  # The matching server-initiated scene already owns this event and its finish.
        if k in ep.CLIENT_START_KINDS:
            # E14 Bug B safety net: every other client-initiated start (emote, range, territory, say...) has no route yet; never leave it unanswered
            if d.get('handler') in self.open:
                step = Step(); self._finish(self.open[d['handler']], step, result=0)
                return step.extend(unhandled_start_step(d, self.player_id, terr))
            return unhandled_start_step(d, self.player_id, terr)
        return None

    def inquiry_replay(self):
        # Offline only: the final visual transition in scene 4 is FadeOut (i=111).
        step=Step()
        s=Session('Quest',66883,self.player_id,ev_type=ep.EVENT_TYPE['WithinRange'],arg=4663959)
        s.ctx.update(mode='inquiry-replay',quest=66883,seq=2)
        self._start(s,step)
        s.scenes=[dict(scene=4)]
        self._play_next(s,step)
        return step

    def white_trail_replay(self):
        # Offline only. Lua ends in FadeOut even though the scene map also sees an earlier FadeIn.
        step=Step()
        s=Session('Quest',66728,self.player_id,ev_type=ep.EVENT_TYPE['WithinRange'],arg=4502916)
        s.ctx.update(mode='white-trail-replay',quest=66728,seq=2)
        self._start(s,step)
        s.scenes=[dict(scene=4)]
        self._play_next(s,step)
        return step

    def ambush_notice(self, qid, site, scene=None):
        step = Step()
        s = Session('RiderRange', qid, self.player_id, ev_type=ep.EVENT_TYPE['WithinRange'], arg=site)
        self._start(s, step)
        s.scenes = [dict(scene=scene if scene is not None else {66255:7,69410:8}.get(qid,2))]
        self._play_next(s, step)
        return step

    def leviathan_registration(self):
        return not self.open and _leviathan_ready(self, 1)

    def moogle_registration(self):
        return not self.open and self.mirror.level >= 50 and _moogle_trial_stage(self, 7)

    def moogle_arrival(self):
        # A fresh, synchronized journal at the launch territory is required.
        # No guide click, ready check, client duty result or ward scene can grant a clear.
        if self.open or not self.scene_docs or not _moogle_trial_stage(self, 8):
            return None
        s = Session('Quest', 66726, self.player_id, ev_type=ep.EVENT_TYPE['EnterTerritory'], arg=152)
        s.ctx.update(quest=66726, seq=8, base=0, moogleKind='arrival')
        it = _moogle_interaction(self, s, 32)
        if not it or it['trigger'] != 'duty-entry' or not _moogle_ready(self, s):
            return None
        step = Step()
        self._start(s, step)
        self._scene_begin(s, step, it, 'moogle-arrival')
        return step

    def moogle_range(self, point):
        if self.open:
            return None
        s = Session('Quest', 66726, self.player_id, ev_type=ep.EVENT_TYPE['WithinRange'], arg=4500856)
        s.ctx.update(quest=66726, seq=2, base=0, moogleKind='range', mooglePoint=point)
        if not _moogle_ready(self, s):
            return None
        it = _moogle_interaction(self, s, 3)
        if not it:
            return None
        step = Step()
        self._start(s, step)
        self._scene_begin(s, step, it, 'moogle-range')
        return step

    def thunder_range(self):
        return self._thunder_scene(4, 5000000, [11, 12], 'WithinRange', 8361398)

    def thunder_arrival(self):
        return self._thunder_scene(6, 5020000, [18], 'EnterTerritory', 152)

    def _thunder_scene(self, seq, actor, chain, event, arg):
        if self.open or not _thunder_ready(self, seq) or not self.scene_docs:
            return None
        st = self.plans.step(69421, seq)
        it = self.scene_docs.interaction(69421, seq, actor_id=actor)
        field = 'rangeLevelRow' if seq == 4 else 'arrivalTerritory'
        if (not st or st.get(field) != arg or not it or it.get('headScene') != chain[0]
                or [sc['scene'] for sc in st['scenes']] != chain
                or any([sc['scene'] for sc in it[k]] != chain for k in ('scenes', 'playPlan'))
                or [(x['playAfter'], x['when']) for x in it['playPlan']] != [(prev, None) for prev in [None] + chain[:-1]]):
            return None
        step = Step()
        s = Session('Quest', 69421, self.player_id, ev_type=ep.EVENT_TYPE[event], arg=arg)
        s.ctx.update(quest=69421, seq=seq, base=0)
        self._start(s, step)
        # Keep cutscene holds, timeout handling and the normal finish/abort path.
        # No NPC talk, automatic travel or duty credit is inferred from a fade.
        self._scene_begin(s, step, dict(it, completesStep=False), 'thunder-' + event)
        return step

    def letter_arrival(self):
        if os.environ.get('OF_SYLPH_LETTER')=='1':
            return self._trial_arrival(66282,212,2,3)

    def manor_arrival(self):
        if os.environ.get('OF_DUTY_MANOR_TRIAL')=='1':
            return self._trial_arrival(66337,148,3,4)

    def ice_arrival(self):
        if _snow_return(self,65620):
            return self._trial_arrival(65620,155,5,12)

    def snow_arrival(self):
        if _snow_return(self):
            return self._trial_arrival(65611,155,5,26)

    def toto_arrival(self):
        if _toto_ready(self,3):
            return self._trial_arrival(66050,153,3,4)

    def sands_arrival(self):
        # Trial 66053. Scene 3 is FadeIn only. Do not advance on zone sync alone.
        return self._trial_arrival(66053, 212, 2, 3)

    def garuda_arrival(self):
        return self._trial_arrival(66055, 130, 3, 7)

    def vigil_arrival(self):
        return self._trial_arrival(66488, 132, 4, 7)

    # TC territory hooks require 1053 twice, then 212. The order of the
    # content scenes is inferred. Scene 25 belongs to the solo encounter.
    _FINALE_ARRIVALS = {3: (1053, 10), 5: (1053, 19), 7: (212, 30)}

    def finale_arrival(self):
        seq = (self.mirror.active.get(70058) or {}).get('seq')
        if seq in self._FINALE_ARRIVALS:
            territory, scene = self._FINALE_ARRIVALS[seq]
            return self._trial_arrival(70058, territory, seq, scene)

    def escape_arrival(self):
        return self._trial_arrival(66057, 130, 6, 40)

    def archon_arrival(self):
        # Fresh host state after a verified victory (or reconnect). No NPC or
        # client scene may synthesize seq 4, and scene 8 is not a win signal.
        return self._trial_arrival(70057, 140, 4, 11)

    def _trial_arrival(self, qid, territory, seq, scene):
        active = self.mirror.active.get(qid)
        if self.table.territory != territory or self.open or not active or active.get('seq') != seq:
            return None
        q = self.plans.get(qid)
        st = self.plans.step(qid, seq) if q and q.get('trial') else None
        if not st or st.get('arrivalTerritory') != territory or [x['scene'] for x in st['scenes']] != [scene]:
            return None
        if qid == 70057 and ((territory, seq, scene) != (140, 4, 11) or qid in self.mirror.completed
                             or qbp is None or not qbp.quest_served(qid)):
            return None
        if qid in (70057, 70058) and st.get('type') != 'enter-area':
            return None
        step = Step()
        s = Session('Quest', qid, self.player_id, ev_type=ep.EVENT_TYPE['EnterTerritory'], arg=territory)
        s.ctx.update(mode='trial-arrival', quest=qid, seq=seq)
        self._start(s, step)
        s.scenes = [dict(scene=scene)]
        self._play_next(s, step)
        return step

    def _opening_enter(self, d, mode, territory):
        """E26-enter F2 (OF_OPENING_ENTER=scene40|scene0 only): the client's 506 on an Opening handler (0x13xxxx) is answered with
        EventStart(type 15, arg = territory id) + EventPlay of the opening scene(s); each return goes through the generic path
        (on_scene_return -> _on_return -> _play_next), and EventFinish (same arg) + the front's 792 release follow the last return only.
        INFERRED values: arg = territory id; scene 40 / scene 0 hold onLogin in the decoded Opening Lua (data/story/opening/uldah.json);
        scene 0 flags 0x4BAC05 = R10 retail capture (clue only); scene-1 flags OF_OPENING_SCENE1_FLAGS (default 0; Sapphire 0x2001 is a
        candidate, work/e26/ref/opening.md section 5); scene-40 param OF_OPENING_SEQ (default 0 = new; the OPENING_SEQ values are OPEN).
        No return timeout (not a SceneRun cutscene): `travel evfinish` is the escape."""
        step = Step()
        handler = d['handler']
        if handler in self.open:
            step.notes.append('opening-enter: handler %#x already open, previous session finished (result 0)' % handler)
            self._finish(self.open[handler], step, result=0)
        def num(name):
            try:
                return int(os.environ.get(name, '0'), 0)
            except ValueError:     # never raise here: the 506 would go unanswered
                step.notes.append('opening-enter: %s=%r is not a number, 0 used' % (name, os.environ.get(name)))
                return 0
        if mode == 'scene40':
            plan = [dict(scene=40, flags=0, params=[num('OF_OPENING_SEQ')])]
        else:
            plan = [dict(scene=0, flags=0x4BAC05, params=[0]),
                    dict(scene=1, flags=num('OF_OPENING_SCENE1_FLAGS'), params=[])]
        s = Session('Opening', handler, self.player_id, ev_type=ep.EVENT_TYPE['EnterTerritory'], arg=territory)
        self._start(s, step)
        s.scenes = plan
        self._play_next(s, step)
        step.notes.append('opening-enter mode %s: handler %#x EventStart type %d arg %d + EventPlay scene %d flags %#x params %s; plan %s; '
                          'EventFinish after the last return (TEST switch, INFERRED values)' % (
                              mode, handler, s.ev_type, territory, s.cur['scene'], s.cur['flags'], s.cur['params'],
                              [p['scene'] for p in plan]))
        return step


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
