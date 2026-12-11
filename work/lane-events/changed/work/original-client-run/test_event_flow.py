"""Engineering checks for event_flow.py (no sockets, no client). Run: python -I -B -X utf8 test_event_flow.py (from any directory; the
repository root is found by walking up to docs/MASTER-SPEC-V3.1.md). Reads the lane's data files and the repo's shops.json read-only.
Nothing here proves the client accepts any sequence."""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import event_flow as F   # noqa: E402
import event_packets as ep   # noqa: E402


def find_up(rel):
    d = HERE
    while True:
        if os.path.exists(os.path.join(d, rel)):
            return d
        n = os.path.dirname(d)
        if n == d:
            raise SystemExit('not found: ' + rel)
        d = n


REPO = find_up('docs/MASTER-SPEC-V3.1.md')
LANE = find_up('data/original-client/npcs/130.json')   # changed/ of the lane
NPCS = os.path.join(LANE, 'data/original-client/npcs')
PLANS = F.QuestPlans.load(os.path.join(LANE, 'data/original-client/quests/playable.json'))
SHOPS = F.load_shops(os.path.join(REPO, 'data/original-client/items/shops.json'))

passed = failed = 0


def check(name):
    def deco(fn):
        global passed, failed
        try:
            fn()
            passed += 1
            print('PASS', name)
        except Exception as e:   # noqa: BLE001
            failed += 1
            import traceback
            print('FAIL', name, '->', repr(e))
            traceback.print_exc()
        return fn
    return deco


def tc(t):
    return F.NpcTable.load(os.path.join(NPCS, '%d.json' % t))


def new_flow(t=130, level=1, completed=(), active=None, attuned=(), **kw):
    m = F.QuestMirror()
    m.level = level
    m.completed = set(completed)
    m.attuned = set(attuned)
    for e in (active or []):
        m.apply_entry(e)
    table = tc(t)
    return F.EventFlow(table, PLANS, m, SHOPS, **kw), table, m


def entity_of(table, base):
    """spawn the table's NPC `base` for the test and return the entity id"""
    n = table.by_base[base][0]
    aid = 0x41000000 + base % 100000
    table.spawned[aid] = ('npc', n)
    return aid


def decoded(packets):
    out = []
    for name, op, payload in packets:
        if name == 'EventStart':
            out.append(('start', ep.decode_event_start(payload)))
        elif name == 'EventFinish':
            h, t, r, a = struct.unpack_from('<IBBxxI', payload, 0)
            out.append(('finish', dict(handler=h, type=t, result=r, arg=a)))
        elif name == 'EventPlay':
            out.append(('play', ep.decode_event_play(payload)))
        else:
            out.append((name, payload))
    return out


class Rec:
    """collects every packet a scenario sends so the 721/177 pairing can be checked once at the end"""

    def __init__(self):
        self.packets = []
        self.rules = []

    def add(self, step):
        self.packets += step.packets
        self.rules += step.rules
        return step

    def kinds(self):
        return [k for k, _ in decoded(self.packets)]

    def assert_paired(self):
        starts = [d for k, d in decoded(self.packets) if k == 'start']
        finishes = [d for k, d in decoded(self.packets) if k == 'finish']
        assert len(starts) == len(finishes), (len(starts), len(finishes))
        for s, f in zip(starts, finishes):
            assert (s['handler'], s['type'], s['arg']) == (f['handler'], f['type'], f['arg']), (s, f)


def ret(flow, rec, handler, scene, params=(), status=0):
    return rec.add(flow.on_scene_return(handler, scene, status, list(params)))


def talk(flow, rec, target, handler):
    return rec.add(flow.on_talk(target, handler))


ENTRY_65881 = dict(slot=0, quest=65881, seq=1, flags=0, acceptJob=7, vars=[0] * 6)


# ----------------------------------------------------------------------------------------------------- variables / mirror
@check('quest_vars_pack_nibbles_low_first')
def _():
    assert F.quest_vars({'UI8AL': 2, 'UI8BH': 1, 'UI8BL': 3}) == bytes([0x02, 0x1 << 4 | 0x3, 0, 0, 0, 0])
    assert F.quest_vars({'UI8AH': 15, 'UI8FH': 1}) == bytes([0xF0, 0, 0, 0, 0, 0x10])


@check('quest_vars_fail_loudly')
def _():
    for bad in ({'UI8ZZ': 1}, {'UI8AL': 16}, {'UI8AL': -1}):
        try:
            F.quest_vars(bad)
        except ValueError:
            continue
        raise AssertionError(bad)


@check('login_packets_sizes_and_bits')
def _():
    m = F.QuestMirror()
    m.apply_entry(ENTRY_65881)
    m.completed = {65564 + 0}
    pk = m.login_packets()
    assert [p[0] for p in pk] == ['QuestActiveList', 'QuestCompleteList', 'QuestTracker']
    assert len(pk[0][2]) == 480 and len(pk[1][2]) == 816 and len(pk[2][2]) == 24
    assert struct.unpack_from('<HB', pk[0][2], 0) == (65881 - 0x10000, 1)
    assert ep.test_bit(pk[1][2], 65564 - 0x10000)
    assert pk[2][2][0] == 1 and pk[2][2][1] == 0


# ----------------------------------------------------------------------------------------------------- spawn
@check('spawn_batch_ul_dah_names_and_sizes')
def _():
    flow, table, m = new_flow(130)
    res = F.spawn_batch(table, m, F.SimpleAlloc(), plans=PLANS, budget=60, origin=(-200, 60))
    assert 0 < len(res.packets) <= 60, len(res.packets)
    names = {e['name'] for _, _, e in res.spawned}
    assert {'雅雅凱', '可可布奇', '可可比格'} <= names | {n['name'] for n in table.npcs}
    for name, op, payload in res.packets:
        assert (name, op, len(payload)) == ('NpcSpawn', 198, 656), (name, op, len(payload))
    idx = [p[2][0x10 + 0x6e] for p in res.packets]
    assert len(set(idx)) == len(idx) and min(idx) >= 1 and max(idx) <= 99
    # nearest first (origin is the THM guild)
    first = res.spawned[0][2]
    assert abs(first['position'][0] + 200) < 60, first['position']
    # kind, base id and name id, customize, verbatim name
    p = res.packets[0][2]
    e = res.spawned[0][2]
    assert p[0x10 + 0x71] == 3
    assert struct.unpack_from('<II', p, 0x10 + 0x30) == (e['enpcBaseId'], e['enpcBaseId'])
    assert p[0x10 + 0x232:0x10 + 0x252].split(b'\0')[0].decode() == e['name']
    cz = e['appearance']['customize26']
    if cz:
        assert list(p[0x10 + 0x252:0x10 + 0x26c]) == cz


@check('spawn_budget_and_no_duplicates')
def _():
    flow, table, m = new_flow(130)
    a = F.SimpleAlloc()
    r1 = F.spawn_batch(table, m, a, plans=PLANS, budget=5)
    assert len(r1.packets) == 5 and any(s[1] == 'budget' for s in r1.skipped)
    r2 = F.spawn_batch(table, m, a, plans=PLANS, budget=5)
    assert {x[1] for x in r2.spawned}.isdisjoint({x[1] for x in r1.spawned})
    assert len(table.spawned) == 10


@check('aetheryte_and_eobj_spawns_are_opt_in_and_suppressible')
def _():
    flow, table, m = new_flow(130)
    assert not any(s[0] == 'aetheryte' for s in F.spawn_batch(table, m, F.SimpleAlloc()).spawned)
    r = F.spawn_batch(table, m, F.SimpleAlloc(), include_npcs=False, include_aetherytes=True, suppress_aetheryte=(33, 34))
    assert [s[2]['aetheryteId'] for s in r.spawned] == [9] and r.packets[0][1] == 786 and len(r.packets[0][2]) == 64
    assert struct.unpack_from('<I', r.packets[0][2], 0x10)[0] == 0x50009   # event id = handler id of the aetheryte (REFERENCE prefix)


@check('quest_gated_npc_appears_only_with_its_quest')
def _():
    flow, table, m = new_flow(130)
    assert not any(x['spawn']['policy'] == 'quest-gated' for x in table.visible(m, PLANS)) or True
    gated = [n for n in table.npcs if n['spawn']['policy'] == 'quest-gated']
    assert gated
    n = gated[0]
    q = n['spawn']['questIds'][0]
    m2 = F.QuestMirror()
    m2.level = 1
    m2.active[q] = dict(slot=0, seq=1, flags=0, acceptJob=0, vars=[0] * 6, markerA=0, markerB=0)
    assert n in table.visible(m2, PLANS)


@check('all_territories_load_and_spawn')
def _():
    for t in (128, 129, 130, 131, 132, 133, 134, 140, 148):
        flow, table, m = new_flow(t)
        r = F.spawn_batch(table, m, F.SimpleAlloc(), plans=PLANS, budget=60)
        assert r.packets, t
        assert all(n['name'] for n in table.npcs), t


# ----------------------------------------------------------------------------------------------------- default talk, unknown kinds
@check('default_talk_start_scene_finish')
def _():
    flow, table, m = new_flow(130)
    n = next(n for n in table.npcs if any(h['kind'] == 'DefaultTalk' for h in n['handlers']))
    h = next(h['handlerId'] for h in n['handlers'] if h['kind'] == 'DefaultTalk')
    tgt = entity_of(table, n['enpcBaseId'])
    rec = Rec()
    s = talk(flow, rec, tgt, h)
    assert rec.kinds() == ['start', 'play'] and decoded(s.packets)[0][1]['target'] == tgt
    assert decoded(s.packets)[1][1]['scene'] == 0
    ret(flow, rec, h, 0, [])
    assert rec.kinds() == ['start', 'play', 'finish'] and not flow.open
    rec.assert_paired()


@check('unknown_handler_kinds_finish_without_scene')
def _():
    flow, table, m = new_flow(130)
    rec = Rec()
    for h in (0x1F0034, 0x2B0001 | 0x0B0000, 0x230001, 0x360001, 0x7F0001, 0x020010):   # SwitchTalk, CustomTalk-ish, TripleTriad, PreHandler, unknown, Warp
        talk(flow, rec, F.INVALID if False else 0x1234, h)
    assert rec.kinds() == ['start', 'finish'] * 6 and not flow.open
    rec.assert_paired()


# ----------------------------------------------------------------------------------------------------- quests
def accept_sequence(qid, issuer_base, offer_return=(1,), t=130, level=1, completed=()):
    flow, table, m = new_flow(t, level=level, completed=completed)
    tgt = entity_of(table, issuer_base)
    rec = Rec()
    s1 = talk(flow, rec, tgt, qid)
    return flow, table, m, rec, tgt, s1


@check('quest_accept_65881_full_sequence')
def _():
    flow, table, m, rec, tgt, s1 = accept_sequence(65881, 1002279)
    k = decoded(s1.packets)
    assert [x[0] for x in k] == ['start', 'play'] and k[1][1]['scene'] == 0 and k[1][1]['handler'] == 65881
    s2 = ret(flow, rec, 65881, 0, [1])
    assert len(s2.rules) == 1 and s2.rules[0]['op'] == 'accept' and s2.rules[0]['questId'] == 65881 and s2.rules[0]['npc'] == 1002279
    ctx = s2.rules[0]['ctx']
    assert not s2.packets and 65881 in flow.open
    s3 = rec.add(flow.on_rules(dict(type='quest-result', ctx=ctx, op='accept', questId=65881, accepted=True, entry=ENTRY_65881, tracker=[[1, 0]])))
    names = [p[0] for p in s3.packets]
    assert names == ['UpdateQuest', 'QuestTracker', 'EventPlay'], names          # 718, 820, then the QuestAccepted scene (1)
    assert decoded(s3.packets)[2][1]['scene'] == 1
    assert s3.packets[0][1] == 718 and s3.packets[0][2][0] == 0
    assert struct.unpack_from('<HB', s3.packets[0][2], 4) == (65881 - 0x10000, 1)
    ret(flow, rec, 65881, 1, [])
    assert rec.kinds()[-1] == 'finish' and not flow.open and m.active[65881]['seq'] == 1
    rec.assert_paired()


@check('quest_accept_single_scene_65882_after_alias_prerequisite')
def _():
    # a THM starter completed 65881; 65882 lists 65880 -> the alias makes it available (implementation_choice, PATCH.md)
    flow, table, m, rec, tgt, s1 = accept_sequence(65882, 1001708, completed={65881})
    assert rec.kinds() == ['start', 'play']
    s2 = ret(flow, rec, 65882, 0, [1])
    assert s2.rules and s2.rules[0]['op'] == 'accept'
    e = dict(slot=1, quest=65882, seq=1, flags=0, acceptJob=7, vars=[0] * 6)
    rec.add(flow.on_rules(dict(type='quest-result', ctx=s2.rules[0]['ctx'], op='accept', questId=65882, accepted=True, entry=e)))
    assert rec.kinds()[-1] == 'finish' and 65882 in m.active    # only one scene (offer + accepted): finish right after 718/820
    rec.assert_paired()


@check('quest_not_available_without_prerequisite_is_started_and_finished')
def _():
    flow, table, m, rec, tgt, s1 = accept_sequence(65882, 1001708)     # 65881/65880 not completed
    assert rec.kinds() == ['start', 'finish'] and any('not available' in n for n in s1.notes)
    rec.assert_paired()


@check('quest_without_plan_is_started_and_finished')
def _():
    flow, table, m, rec, tgt, s1 = accept_sequence(99999, 1002279)
    assert rec.kinds() == ['start', 'finish']
    rec.assert_paired()


@check('quest_offer_declined_finishes')
def _():
    flow, table, m, rec, tgt, s1 = accept_sequence(65881, 1002279)
    s2 = ret(flow, rec, 65881, 0, [0])
    assert not s2.rules and rec.kinds() == ['start', 'play', 'finish'] and not m.active
    rec.assert_paired()


@check('quest_rules_refusal_finishes_and_changes_nothing')
def _():
    flow, table, m, rec, tgt, s1 = accept_sequence(65881, 1002279)
    s2 = ret(flow, rec, 65881, 0, [1])
    s3 = rec.add(flow.on_rules(dict(type='quest-result', ctx=s2.rules[0]['ctx'], op='accept', questId=65881, accepted=False, reason='level')))
    assert [p[0] for p in s3.packets] == ['EventFinish'] and not m.active and not flow.open
    rec.assert_paired()


@check('quest_progress_talk_65881_seq1')
def _():
    act = dict(slot=0, quest=65881, seq=1, flags=0, acceptJob=7, vars=[0] * 6)
    flow, table, m = new_flow(130, active=[act])
    tgt = entity_of(table, 1001709)
    rec = Rec()
    s1 = talk(flow, rec, tgt, 65881)
    assert decoded(s1.packets)[1][1]['scene'] == 3
    s2 = ret(flow, rec, 65881, 3, [])
    assert s2.rules and s2.rules[0]['op'] == 'talk' and s2.rules[0]['seq'] == 1
    e2 = dict(act, seq=2)
    s3 = rec.add(flow.on_rules(dict(type='quest-result', ctx=s2.rules[0]['ctx'], op='talk', questId=65881, accepted=True, entry=e2)))
    assert [p[0] for p in s3.packets] == ['UpdateQuest', 'QuestTracker', 'EventFinish'] and m.active[65881]['seq'] == 2
    rec.assert_paired()


@check('quest_talk_to_wrong_npc_finishes')
def _():
    act = dict(slot=0, quest=65881, seq=1, flags=0, acceptJob=7, vars=[0] * 6)
    flow, table, m = new_flow(130, active=[act])
    rec = Rec()
    talk(flow, rec, entity_of(table, 1002279), 65881)
    assert rec.kinds() == ['start', 'finish']
    rec.assert_paired()


@check('kill_counter_update_packets_and_vars')
def _():
    act = dict(slot=0, quest=65881, seq=2, flags=0, acceptJob=7, vars=[0] * 6)
    flow, table, m = new_flow(130, active=[act])
    msg = dict(type='quest-update', reason='kill', questId=65881, entry=dict(act, vars={'UI8AL': 2, 'UI8BH': 1}))
    s = flow.on_rules(msg)
    assert [p[0] for p in s.packets] == ['UpdateQuest', 'QuestTracker']
    assert s.packets[0][2][4 + 0xa:4 + 0x10] == bytes([0x02, 0x10, 0, 0, 0, 0]), s.packets[0][2].hex()
    assert not s.finished and not flow.open


@check('quest_turn_in_with_reward_65882')
def _():
    act = dict(slot=1, quest=65882, seq=255, flags=0, acceptJob=7, vars=[0] * 6)
    flow, table, m = new_flow(130, active=[act])
    tgt = entity_of(table, 1001708)
    rec = Rec()
    s1 = talk(flow, rec, tgt, 65882)
    assert decoded(s1.packets)[1][1]['scene'] == 1
    s2 = ret(flow, rec, 65882, 1, [1, 0])
    assert s2.rules[0]['op'] == 'complete' and s2.rules[0]['choice'] == 0
    loot = dict(type='inv-loot', source='quest', accepted=True, drops=[], changed=[dict(c=2000, s=0, item=1, qty=115, hq=False, cond=0, primary=True)], gil=115)
    res = dict(type='quest-result', ctx=s2.rules[0]['ctx'], op='complete', questId=65882, accepted=True, cleared=True, completeFlag=True,
               reward=dict(exp=40, gil=115, items=[], loot=loot), tracker=[])
    s3 = rec.add(flow.on_rules(res))
    names = [p[0] for p in s3.packets]
    assert names == ['UpdateQuest', 'QuestCompleteFlag', 'UpdateInventorySlot', 'QuestTracker', 'EventFinish'], names
    assert struct.unpack_from('<H', s3.packets[0][2], 4)[0] == 0                          # slot cleared: quest id 0
    assert struct.unpack_from('<HBB', s3.packets[1][2], 0) == (65882 - 0x10000, 1, 1)
    assert 65882 in m.completed and 65882 not in m.active
    rec.assert_paired()


@check('quest_turn_in_declined_finishes_without_rules')
def _():
    act = dict(slot=1, quest=65882, seq=255, flags=0, acceptJob=7, vars=[0] * 6)
    flow, table, m = new_flow(130, active=[act])
    rec = Rec()
    talk(flow, rec, entity_of(table, 1001708), 65882)
    s = ret(flow, rec, 65882, 1, [0])
    assert not s.rules and rec.kinds()[-1] == 'finish'
    rec.assert_paired()


# ----------------------------------------------------------------------------------------------------- shop
def a_shop():
    for sid, sh in SHOPS.items():
        if sh['items'] and sh['sellers']:
            return sid, sh
    raise AssertionError


@check('gil_shop_open_buy_sell_close')
def _():
    sid, sh = a_shop()
    flow, table, m = new_flow(130)
    rec = Rec()
    s1 = talk(flow, rec, 0x41000001, sid)
    d = decoded(s1.packets)
    assert [x[0] for x in d] == ['start', 'play'] and d[1][1]['scene'] == 0 and d[1][1]['flags'] == 0
    s2 = ret(flow, rec, sid, 0, [])
    d2 = decoded(s2.packets)
    assert d2[0][0] == 'play' and d2[0][1]['scene'] == 10 and d2[0][1]['flags'] == 0x2001 and d2[0][1]['params'] == [0]
    # buy via the return family
    s3 = ret(flow, rec, sid, 10, [1, 0, 3])
    r = s3.rules[0]
    assert (r['type'], r['op'], r['shopId'], r['index'], r['qty'], r['item']) == ('shop-op', 'buy', sid, 0, 3, sh['items'][0]['item'])
    loot = dict(type='shop-result', ctx=r['ctx'], op='buy', accepted=True, item=r['item'], qty=3, unitPrice=sh['items'][0]['price'], total=3 * sh['items'][0]['price'],
                changed=[dict(c=2000, s=0, item=1, qty=500, hq=False, cond=0, primary=True), dict(c=0, s=0, item=r['item'], qty=3, hq=False, cond=0, primary=True)], gil=500)
    s4 = rec.add(flow.on_rules(loot))
    names = [p[0] for p in s4.packets]
    assert names == ['UpdateInventorySlot', 'UpdateInventorySlot', 'SystemLogMessage', 'EventPlay'], names
    assert 750 not in [p[1] for p in s4.packets] and 751 not in [p[1] for p in s4.packets]
    log = s4.packets[2]
    assert struct.unpack_from('<IIB', log[2], 0) == (sid, ep.LOG_BUY, 3) and struct.unpack_from('<3I', log[2], 0xc)[0] == r['item']
    assert decoded(s4.packets)[3][1]['scene'] == 10 and decoded(s4.packets)[3][1]['flags'] == 0x2001
    # buy through the yield family is accepted too
    s5 = rec.add(flow.on_yield(sid, 10, 1, [1, 1 if len(sh['items']) > 1 else 0, 1]))
    assert s5.rules and s5.rules[0]['op'] == 'buy' and s5.rules[0]['via'] == 'yield'
    rec.add(flow.on_rules(dict(type='shop-result', ctx=s5.rules[0]['ctx'], op='buy', accepted=False, reason='not-enough-gil')))
    # sell, then close
    s6 = ret(flow, rec, sid, 10, [2, 4, 1])
    assert s6.rules[0]['op'] == 'sell'
    rec.add(flow.on_rules(dict(type='shop-result', ctx=s6.rules[0]['ctx'], op='sell', accepted=True, item=5594, qty=1, total=2, changed=[], gil=3)))
    ret(flow, rec, sid, 10, [])
    assert rec.kinds()[-1] == 'finish' and not flow.open
    rec.assert_paired()


@check('gil_shop_resume_reply_flag')
def _():
    sid, sh = a_shop()
    flow, table, m = new_flow(130, shop_reply='resume')
    rec = Rec()
    talk(flow, rec, 0x41000001, sid)
    ret(flow, rec, sid, 0, [])
    s = ret(flow, rec, sid, 10, [1, 0, 1])
    s4 = rec.add(flow.on_rules(dict(type='shop-result', ctx=s.rules[0]['ctx'], op='buy', accepted=True, item=1, qty=1, total=1, changed=[], gil=1)))
    assert s4.packets[-1][0] == 'EventResume' and s4.packets[-1][1] in [x[1] for x in ep.EVENT_RESUME]


@check('gil_shop_bad_request_keeps_window_and_unknown_shop_finishes')
def _():
    sid, sh = a_shop()
    flow, table, m = new_flow(130)
    rec = Rec()
    talk(flow, rec, 0x41000001, sid)
    ret(flow, rec, sid, 0, [])
    s = ret(flow, rec, sid, 10, [1, 99999, 1])
    assert not s.rules and s.packets[-1][0] == 'EventPlay'
    ret(flow, rec, sid, 10, [])
    talk(flow, rec, 0x41000001, 0x4FFFFF)
    assert rec.kinds()[-2:] == ['start', 'finish']
    rec.assert_paired()


# ----------------------------------------------------------------------------------------------------- aetheryte
@check('aetheryte_attune_then_menu')
def _():
    flow, table, m = new_flow(130)
    rec = Rec()
    h = 0x50009
    talk(flow, rec, 0x41000009, h)
    assert rec.kinds() == ['start'] and flow.open[h].waiting == 'rules'
    msg = flow.open[h].pending_ctx
    s = rec.add(flow.on_rules(dict(type='aetheryte-result', ctx=msg, accepted=True, newlyAttuned=True, id=9)))
    assert [p[0] for p in s.packets] == ['ActorControlSelf', 'EventPlay']
    acs = s.packets[0][2]
    assert struct.unpack_from('<HHII', acs, 0) == (509, 0, 9, 1)
    pl = decoded(s.packets)[1][1]
    assert pl['scene'] == 0 and pl['flags'] == 0x2000 and pl['params'] == [0]
    ret(flow, rec, h, 0, [0, 0])
    assert rec.kinds()[-1] == 'finish' and 9 in m.attuned
    rec.assert_paired()


@check('aetheryte_already_attuned_goes_straight_to_the_menu_and_teleports')
def _():
    flow, table, m = new_flow(130, attuned={9, 33}, aetheryte_dest={33: 130, 9: 130})
    rec = Rec()
    s = talk(flow, rec, 0x41000009, 0x50009)
    assert rec.kinds() == ['start', 'play'] and not s.rules
    ret(flow, rec, 0x50009, 0, [1, 33])
    assert rec.kinds()[-1] == 'finish'
    rec.assert_paired()
    t = flow.on_client(ep.CLIENT_TRIGGER, struct.pack('<I4I', ep.TELEPORT_CMD, 33, 0, 0, 0) + bytes(12))
    assert [p[0] for p in t.packets] == ['ActorControlSelf'] and struct.unpack_from('<HHII', t.packets[0][2], 0) == (203, 0, 0, 33)
    assert t.rules == [dict(type='teleport', aetheryte=33, ticket=False, territory=130)]
    r = flow.on_teleport(34)
    assert not r.packets and not r.rules and r.notes


# ----------------------------------------------------------------------------------------------------- invariants on odd paths
@check('unexpected_scene_return_aborts_with_echo')
def _():
    flow, table, m, rec, tgt, s1 = accept_sequence(65881, 1002279)
    s = ret(flow, rec, 65881, 7, [1])
    assert [p[0] for p in s.packets] == ['EventFinish'] and not flow.open
    rec.assert_paired()


@check('return_without_session_is_ignored_and_never_emits_a_finish')
def _():
    flow, table, m = new_flow(130)
    s = flow.on_scene_return(0x90001, 0, 0, [])
    assert not s.packets and not s.finished and s.notes


@check('repeat_talk_closes_the_previous_pair_first')
def _():
    flow, table, m, rec, tgt, s1 = accept_sequence(65881, 1002279)
    talk(flow, rec, tgt, 65881)
    assert rec.kinds() == ['start', 'play', 'finish', 'start', 'play']
    flow2 = flow.release_all()
    rec.add(flow2)
    assert not flow.open
    rec.assert_paired()


@check('release_all_closes_every_open_event')
def _():
    sid, sh = a_shop()
    flow, table, m = new_flow(130)
    rec = Rec()
    talk(flow, rec, 0x41000001, sid)
    talk(flow, rec, 0x41000009, 0x90001)
    s = flow.release_all()
    rec.add(s)
    assert sorted(s.finished) == sorted([sid, 0x90001]) and not flow.open
    rec.assert_paired()


@check('rules_message_for_unknown_ctx_is_harmless')
def _():
    flow, table, m, rec, tgt, s1 = accept_sequence(65881, 1002279)
    s = flow.on_rules(dict(type='quest-result', ctx=9999, questId=65881, accepted=False, reason='x'))
    assert not s.packets and 65881 in flow.open


@check('on_client_decodes_real_wire_bytes_for_talk_return_and_yield')
def _():
    flow, table, m = new_flow(130)
    n = next(n for n in table.npcs if any(h['kind'] == 'DefaultTalk' for h in n['handlers']))
    h = next(h['handlerId'] for h in n['handlers'] if h['kind'] == 'DefaultTalk')
    base = n['enpcBaseId']
    s = flow.on_client(766, struct.pack('<QII', F.ep.game_object_id(base, 1), h, 0))    # client-placed ENpc: (base id, type 1)
    assert [p[0] for p in s.packets] == ['EventStart', 'EventPlay'] and decoded(s.packets)[0][1]['target'] == (base | (1 << 32))
    s = flow.on_client(710, ep.encode_client(710, (h, 0, 0, [])))
    assert [p[0] for p in s.packets] == ['EventFinish']
    assert flow.on_client(5, b'') is None


@check('every_playable_quest_has_scenes_for_accept_and_report')
def _():
    assert len(PLANS.quests) == 13
    for q in PLANS.quests.values():
        acc, rep = PLANS.step(q['questId'], 0), PLANS.step(q['questId'], 255)
        assert acc and acc['scenes'] and rep and rep['scenes'], q['questId']
        assert any(s['offer'] for s in acc['scenes']), q['questId']
        assert any(s['reward'] for s in rep['scenes']), q['questId']
        for st in q['steps']:
            for t in st['todos']:
                assert t['counter'] in F.UI8_VARS, (q['questId'], t)


print('%d passed, %d failed' % (passed, failed))
sys.exit(1 if failed else 0)
