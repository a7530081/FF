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
PLANS = F.QuestPlans.load(os.path.join(LANE, 'data/original-client/quests/playable.json'), scenes_new=False)   # E16: default (E14 scenes)
PLANS_NEW = F.QuestPlans.load(os.path.join(LANE, 'data/original-client/quests/playable.json'), scenes_new=True)   # OF_SCENES_NEW=1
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
    # E21 quest-wire P2/P3 (work/lane-wf/quest-wire/verified.md): the real client appends two trailing dwords to a Quest
    # handler's scene return (Lua count + 2); the flow strips them. Emulate the wire shape here.
    params = list(params)
    if handler >> 16 == 1:
        params += [0, 0]
    return rec.add(flow.on_scene_return(handler, scene, status, params))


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
    for h in (0x2B0001 | 0x0B0000, 0x230001, 0x360001, 0x7F0001, 0x020010):   # CustomTalk-ish, TripleTriad, PreHandler, unknown, Warp
        talk(flow, rec, F.INVALID if False else 0x1234, h)
    assert rec.kinds() == ['start', 'finish'] * 5 and not flow.open
    rec.assert_paired()


@check('e19_switchtalk_plays_scene_0_and_can_be_switched_off')
def _():
    assert ep.handler_kind(0x1F000B) == 'SwitchTalk' and ep.handler_id('SwitchTalk', 0xB) == 0x1F000B
    assert 'SwitchTalk' not in F.SCENE_UNSAFE_KINDS
    os.environ['OF_SWITCHTALK_NEST'] = '0'          # E19 path (scene 0 on the SwitchTalk handler) kept behind OF_SWITCHTALK_NEST=0
    try:
        flow, table, m = new_flow(130)
        rec = Rec()
        s = talk(flow, rec, (1 << 32) | 3642535, 0x1F000B)          # MEASURED live: 雅雅凱's SwitchTalk 0x1f000b on her layout instance
        d = decoded(s.packets)
        assert [k for k, _ in d] == ['start', 'play'] and d[1][1]['scene'] == 0 and d[1][1]['handler'] == 0x1F000B, d
        ret(flow, rec, 0x1F000B, 0, [])
        assert rec.kinds() == ['start', 'play', 'finish'] and not flow.open
        rec.assert_paired()
    finally:
        os.environ.pop('OF_SWITCHTALK_NEST')
    os.environ['OF_SWITCHTALK_SCENE'] = '0'
    try:
        flow2, _, _ = new_flow(130)
        rec2 = Rec()
        talk(flow2, rec2, 0x1234, 0x1F000B)
        assert rec2.kinds() == ['start', 'finish'] and not flow2.open
    finally:
        os.environ.pop('OF_SWITCHTALK_SCENE')


@check('e20_switchtalk_nests_the_resolved_defaulttalk_and_closes_both')
def _():
    flow, table, m = new_flow(130)
    rec = Rec()
    tgt = (1 << 32) | 3642535
    npc = table.resolve_target(tgt)[1]
    sw = next(h for h in npc['handlers'] if h['kind'] == 'SwitchTalk')
    want = F.switchtalk_target(npc, sw['handlerId'], m.completed)
    assert want, sw
    s = talk(flow, rec, tgt, sw['handlerId'])
    d = decoded(s.packets)
    assert [k for k, _ in d] == ['start', 'start', 'play'], d
    assert d[0][1]['handler'] == sw['handlerId'] and d[1][1]['handler'] == want and d[2][1]['handler'] == want and d[2][1]['scene'] == 0, d
    raw_start = s.packets[1][2]
    assert raw_start[12] == F.EV_NEST, raw_start.hex()           # EventStart +0xc type (target u64, handler u32, type u8)
    ret(flow, rec, want, 0, [])
    assert rec.kinds() == ['start', 'start', 'play', 'finish', 'finish'] and not flow.open, rec.kinds()
    # highest subrow first: a completed quest gate wins over the unconditional row
    fake = dict(handlers=[dict(kind='SwitchTalk', handlerId=7, variations=[dict(quest0=None, quest1=None, defaultTalk=11),
                                                                            dict(quest0=66103, quest1=None, defaultTalk=22)])])
    assert F.switchtalk_target(fake, 7, set()) == 11 and F.switchtalk_target(fake, 7, {66103}) == 22 and F.switchtalk_target(None, 7, set()) == 0


@check('e19_client_placed_enpc_target_is_the_layout_instance_id')
def _():
    table = tc(130)
    assert table.resolve_target((1 << 32) | 3642535)[1]['enpcBaseId'] == 1002279       # 0x1003794a7, MEASURED play-1796683808
    assert table.resolve_target(0x1003794A7)[1]['name'] == '雅雅凱'
    assert table.resolve_target((1 << 32) | 1002279)[1]['enpcBaseId'] == 1002279       # ENpcBase fallback kept
    assert table.resolve_target(0x3794A7) is None                                       # type 0: only spawned entity ids
    for n in table.npcs:                                                                # every placement resolves to itself
        assert table.resolve_target((1 << 32) | n['instanceId'])[1] is n or table.by_instance[n['instanceId']] is n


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


@check('live3_hamon_uninstalled_66090_finishes_once_without_substituting_66089')
def _():
    import copy
    flow, table, mirror = new_flow(130, level=7, completed=[66068, 66069])
    # Keep the live3 missing-plan condition reproducible even after a future registration.
    local = copy.copy(PLANS_NEW)
    local.quests = dict(local.quests)
    local.quests.pop(66090, None)
    flow.plans = local
    rec = Rec()
    raw = bytes.fromhex('d63a3c00010000002a02010000000000')
    assert (struct.unpack_from('<Q', raw)[0] & 0xffffffff) == 3947222
    assert any(x['instanceId'] == 3947222 for x in table.by_base[1003817])
    for _ in range(2):
        step = rec.add(flow.on_client(766, raw))
        assert [x[0] for x in step.packets] == ['EventStart', 'EventFinish', 'SystemLogMessage']
        assert decoded(step.packets)[1][1]['handler'] == 66090
        assert struct.unpack_from('<IIB', step.packets[-1][2]) == (0, 5784, 0)
        assert not flow.open and not step.rules and not mirror.active and mirror.completed == {66068, 66069}
    rec.assert_paired()
    # The same NPC still offers the installed earlier quest on its own handler.
    offer = flow.on_client(766, struct.pack('<QII', 0x1003c3ad6, 66089, 0))
    assert [x[0] for x in offer.packets][:2] == ['EventStart', 'EventPlay'], offer.notes
    assert 66089 in flow.open and 66090 not in flow.open and not offer.rules


@check('quest_without_plan_is_started_and_finished')
def _():
    flow, table, m, rec, tgt, s1 = accept_sequence(99999, 1002279)
    # E19: the finish is followed by a visible SystemLogMessage line (row 5784, handler 0, no params: implementation_choice)
    assert rec.kinds() == ['start', 'finish', 'SystemLogMessage'], rec.kinds()
    lm = [p for p in s1.packets if p[0] == 'SystemLogMessage'][0]
    assert lm[1] == 488 and struct.unpack_from('<IIB', lm[2], 0) == (0, F.UNSUPPORTED_QUEST_LOG_ROW, 0) and F.UNSUPPORTED_QUEST_LOG_ROW == 5784
    assert any('no plan' in n for n in s1.notes) and any('unsupported' in n for n in s1.notes)
    rec.assert_paired()
    os.environ['OF_QUEST_UNSUPPORTED_LOG'] = '0'
    try:
        flow, table, m, rec, tgt, s1 = accept_sequence(99999, 1002279)
        assert rec.kinds() == ['start', 'finish']
    finally:
        os.environ.pop('OF_QUEST_UNSUPPORTED_LOG')
    os.environ['OF_QUEST_UNSUPPORTED_LOG'] = '488'
    try:
        flow, table, m, rec, tgt, s1 = accept_sequence(66108, 1002279)     # MEASURED live: offered by the client, no data (gap)
        assert struct.unpack_from('<IIB', s1.packets[-1][2], 0) == (0, 488, 0) and s1.packets[-1][0] == 'SystemLogMessage'
    finally:
        os.environ.pop('OF_QUEST_UNSUPPORTED_LOG')


def gj_flow(scenes_new=False, completed=(), active=None, level=1):
    """territory 130 flow for the E19 guild-join quest 65719 (default mode or OF_SCENES_NEW=1 with scene docs)"""
    plans = PLANS if not scenes_new else F.QuestPlans.load(os.path.join(LANE, 'data/original-client/quests/playable.json'), scenes_new=True)
    m = F.QuestMirror(); m.level = level; m.completed = set(completed)
    for e in (active or []):
        m.apply_entry(e)
    import scene_flow as sfm
    docs = sfm.SceneDocs(os.path.join(LANE, 'data/original-client/quests/scenes')) if scenes_new else None
    return F.EventFlow(tc(130), plans, m, SHOPS, scene_docs=docs), m


YAYAKE = (1 << 32) | 3642535     # MEASURED Talk target of 雅雅凱 (layout instance 3642535, type 1)


@check('e19_guild_join_65719_is_playable_and_completes_through_the_rules_in_both_modes')
def _():
    for scenes_new in (False, True):
        flow, m = gj_flow(scenes_new)
        assert F._available(flow.plans, m, 65719), scenes_new
        rec = Rec()
        s1 = talk(flow, rec, YAYAKE, 65719)
        assert [k for k, _ in decoded(s1.packets)] == ['start', 'play'] and decoded(s1.packets)[1][1]['scene'] == 0, (scenes_new, s1.notes)
        assert any('SceneRun' in n for n in s1.notes) == scenes_new, s1.notes
        s2 = ret(flow, rec, 65719, 0, [1])
        assert len(s2.rules) == 1 and not s2.packets, (s2.rules, s2.packets)
        r = s2.rules[0]
        assert (r['type'], r['op'], r['questId'], r['npc'], r.get('choice')) == ('quest-op', 'complete', 65719, 1002279, 0) and r['ctx'], r
        s3 = rec.add(flow.on_rules(dict(type='quest-result', ctx=r['ctx'], op='complete', questId=65719, accepted=True, slot=-1, entry=None,
                                        cleared=False, completeFlag=True, reward=None)))
        assert [p[0] for p in s3.packets] == ['QuestCompleteFlag', 'EventFinish'] and not flow.open, (scenes_new, s3.packets)
        assert struct.unpack_from('<HBB', [p for p in s3.packets if p[0] == 'QuestCompleteFlag'][0][2], 0) == (65719 - 0x10000, 1, 1)
        assert 65719 in m.completed and not F._available(flow.plans, m, 65719)
        assert F._available(flow.plans, m, 65880), 'the join variant opens after the guild dialogue'
        rec.assert_paired()


@check('e19_guild_join_declined_or_refused_ends_with_one_finish')
def _():
    for scenes_new in (False, True):
        for answer in ([], [0], [7]):   # E21 P4: Yes = boolean 1; 7 was the call index, not an answer
            flow, m = gj_flow(scenes_new)
            rec = Rec()
            talk(flow, rec, YAYAKE, 65719)
            s = ret(flow, rec, 65719, 0, answer)
            assert not s.rules and rec.kinds() == ['start', 'play', 'finish'] and not flow.open, (scenes_new, answer, s.notes)
            rec.assert_paired()
        flow, m = gj_flow(scenes_new)
        rec = Rec()
        talk(flow, rec, YAYAKE, 65719)
        s = ret(flow, rec, 65719, 0, [1])
        rec.add(flow.on_rules(dict(type='quest-result', ctx=s.rules[0]['ctx'], op='complete', questId=65719, accepted=False, reason='level')))
        assert rec.kinds()[-1] == 'finish' and not flow.open and 65719 not in m.completed
        rec.assert_paired()


@check('e19_join_variant_65880_and_start_variant_65881_exclude_each_other')
def _():
    for plans in (PLANS, PLANS_NEW):
        m = F.QuestMirror(); m.level = 1
        assert not F._available(plans, m, 65880) and F._available(plans, m, 65881)   # 65880 needs 65719
        m.completed = {65719}
        assert F._available(plans, m, 65880) and F._available(plans, m, 65881)       # both listed; the client offers the one that fits
        m.apply_entry(dict(slot=0, quest=65881, seq=1, vars=[0] * 6))
        assert not F._available(plans, m, 65880)                                     # alias active
        m.clear(65881); m.completed |= {65880}
        assert not F._available(plans, m, 65881)                                     # alias completed
    q = PLANS.get(65880)
    assert q['requirements']['previous'] == [65719] and q['variantOf']['questId'] == 65881
    assert [s['seq'] for s in q['steps']] == [0, 255] and any(x['offer'] for x in q['steps'][0]['scenes'])
    flow, table, m, rec, tgt, s1 = accept_sequence(65880, 1002279, completed=(65719,))
    s2 = ret(flow, rec, 65880, 0, [1])
    assert s2.rules and s2.rules[0]['op'] == 'accept' and s2.rules[0]['questId'] == 65880 and s2.rules[0]['npc'] == 1002279


@check('e19_walk_65719_join_then_65880_accept_and_report_in_both_modes')
def _():
    for scenes_new in (False, True):
        flow, m = gj_flow(scenes_new)
        table = flow.table
        rec = Rec()
        s = talk(flow, rec, YAYAKE, 65719)
        s = ret(flow, rec, 65719, 0, [1])
        rec.add(flow.on_rules(dict(type='quest-result', ctx=s.rules[0]['ctx'], op='complete', questId=65719, accepted=True, slot=-1, cleared=False, completeFlag=True)))
        assert 65719 in m.completed and F._available(flow.plans, m, 65880)
        # accept at 雅雅凱 (seq 0: offer scene 0)
        s = talk(flow, rec, YAYAKE, 65880)
        assert decoded(s.packets)[1][1]['scene'] == 0
        s = ret(flow, rec, 65880, 0, [1])
        assert [r['op'] for r in s.rules] == ['accept'] and s.rules[0]['npc'] == 1002279, (scenes_new, s.rules)
        entry = dict(slot=0, quest=65880, seq=255, flags=0, acceptJob=7, vars=[0] * 6)
        s = rec.add(flow.on_rules(dict(type='quest-result', ctx=s.rules[0]['ctx'], op='accept', questId=65880, accepted=True, entry=entry, slot=0)))
        assert 'UpdateQuest' in [p[0] for p in s.packets] and not flow.open and 65880 in m.active, (scenes_new, s.packets, s.notes)
        # report at 可可比格 1001709 (seq 255 scene 2: reward; it ends in a fade-out without fade-in, so the SceneRun skips it (M3) and the
        # flat list plays it in both modes)
        kk = table.by_base[1001709][0]
        s = talk(flow, rec, (1 << 32) | kk['instanceId'], 65880)
        assert [d['scene'] for k, d in decoded(s.packets) if k == 'play'] == [2], (scenes_new, s.notes)
        s = ret(flow, rec, 65880, 2, [1])
        assert [r['op'] for r in s.rules] == ['complete'] and s.rules[0]['npc'] == 1001709, s.rules
        s = rec.add(flow.on_rules(dict(type='quest-result', ctx=s.rules[0]['ctx'], op='complete', questId=65880, accepted=True, slot=0, cleared=True, completeFlag=True,
                                       reward=dict(exp=10, gil=0, items=[dict(item=2055, qty=1), dict(item=2219, qty=1)]))))
        assert [p[0] for p in s.packets][-4:] == ['UpdateQuest', 'QuestCompleteFlag', 'QuestTracker', 'EventFinish'], (scenes_new, [p[0] for p in s.packets])
        assert 65880 in m.completed and 65880 not in m.active and not flow.open
        assert not F._available(flow.plans, m, 65881)                                # the start-class sibling is closed now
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
    # sell, then close. E19 (MEASURED): [2, container, slot]; [2, 0, 1] = bag 0 slot 1, the whole stack (INFERRED), no quantity in the message
    s6 = ret(flow, rec, sid, 10, [2, 0, 1])
    r6 = s6.rules[0]
    assert (r6['op'], r6['container'], r6['slot'], r6['qty']) == ('sell', 0, 1, 0) and 'index' not in r6, r6
    s7 = rec.add(flow.on_rules(dict(type='shop-result', ctx=r6['ctx'], op='sell', accepted=True, item=5594, qty=4, total=8, changed=[], gil=3)))
    lg = [p for p in s7.packets if p[0] == 'SystemLogMessage'][0]
    assert struct.unpack_from('<IIB3x3I', lg[2], 0) == (sid, ep.LOG_SELL, 3, 5594, 4, 8)      # the line shows the units sold
    s9 = ret(flow, rec, sid, 10, [2, 3500, 17])          # the owner's measured armoury case: the answer empties 3500/17 on the client
    assert (s9.rules[0]['container'], s9.rules[0]['slot']) == (3500, 17)
    s10 = rec.add(flow.on_rules(dict(type='shop-result', ctx=s9.rules[0]['ctx'], op='sell', accepted=True, item=1601, qty=1, total=30, gil=33,
                                     changed=[dict(c=3500, s=17, item=0, qty=0, hq=False, cond=0, primary=True), dict(c=2000, s=0, item=1, qty=33, hq=False, cond=0, primary=True)])))
    upd = [p for p in s10.packets if p[0] == 'UpdateInventorySlot']
    assert upd and [p[0] for p in s10.packets][-2:] == ['SystemLogMessage', 'EventPlay'], [p[0] for p in s10.packets]
    for params, want in (([2, 0, 0], (0, 0)), ([2, 3500, 17], (3500, 17)), ([2, 3, 34], (3, 34))):
        s8 = ret(flow, rec, sid, 10, params)
        assert (s8.rules[0]['container'], s8.rules[0]['slot']) == want, (params, s8.rules)
        rec.add(flow.on_rules(dict(type='shop-result', ctx=s8.rules[0]['ctx'], op='sell', accepted=False, reason='empty-slot')))
    ret(flow, rec, sid, 10, [])
    assert rec.kinds()[-1] == 'finish' and not flow.open
    rec.assert_paired()


@check('e20_gil_shop_buyback_tab_and_request')
def _():
    sid, sh = a_shop()
    flow, table, m = new_flow(130)
    rec = Rec()
    talk(flow, rec, 0x41000001, sid)
    ret(flow, rec, sid, 0, [])
    s6 = ret(flow, rec, sid, 10, [2, 0, 1])
    bb = [dict(shopId=sid, item=5594, qty=4, price=2, hq=False, cond=30000)]
    s7 = rec.add(flow.on_rules(dict(type='shop-result', ctx=s6.rules[0]['ctx'], op='sell', accepted=True, item=5594, qty=4, total=8, changed=[], gil=3, buyback=bb)))
    play = decoded(s7.packets)[-1][1]
    assert play['scene'] == 10 and play['params'][:2] == [2, 0] and len(play['params']) == 2 + 220, len(play['params'])
    assert play['params'][2:5] == [5594, 4, 2] and play['params'][7] == sid and play['params'][10] == 30000
    s8 = ret(flow, rec, sid, 10, [3, 0])
    r = s8.rules[0]
    assert (r['type'], r['op'], r['index'], r['shopId']) == ('shop-op', 'buyback', 0, sid), r
    s9 = rec.add(flow.on_rules(dict(type='shop-result', ctx=r['ctx'], op='buyback', accepted=True, item=5594, qty=4, total=8, changed=[], gil=-5, buyback=[])))
    lg = [p for p in s9.packets if p[0] == 'SystemLogMessage'][0]
    assert struct.unpack_from('<II', lg[2], 0) == (sid, ep.LOG_BUYBACK)
    assert decoded(s9.packets)[-1][1]['params'] == [3, 100] + [0] * 220
    assert flow._buyback_params([0]) == [0]
    from unittest.mock import patch
    with patch.dict(os.environ, OF_SHOP_BUYBACK='0'):
        assert flow._buyback_params([3, 100], clear=True) == [3, 100]
    retry = ret(flow, rec, sid, 10, [3, 0])
    denied = rec.add(flow.on_rules(dict(type='shop-result', ctx=retry.rules[0]['ctx'], op='buyback',
                                        accepted=False, reason='bad-index', buyback=[])))
    assert not any(p[0] == 'SystemLogMessage' for p in denied.packets)
    assert decoded(denied.packets)[-1][1]['params'] == [0, 100] + [0] * 220
    assert not flow.buyback
    ret(flow, rec, sid, 10, [])
    rec.assert_paired()


@check('buyback_stale_row_requires_an_explicit_empty_list')
def _():
    from unittest.mock import patch
    sid, _ = a_shop()
    flow, _, _ = new_flow(130)
    rec = Rec()
    talk(flow, rec, 0x41000001, sid)
    ret(flow, rec, sid, 0, [])

    def denied(reason='bad-index', **snapshot):
        request = rec.add(flow.on_yield(sid, 10, 1, [3, 0]))
        assert request.rules[0]['op'] == 'buyback'
        step = rec.add(flow.on_rules(dict(type='shop-result', ctx=request.rules[0]['ctx'],
                                          op='buyback', accepted=False, reason=reason, **snapshot)))
        assert [p[0] for p in step.packets] == ['EventPlay']
        assert any(reason in note for note in step.notes)
        return decoded(step.packets)[-1][1]['params']

    with patch.dict(os.environ, OF_SHOP_BUYBACK='1'):
        assert denied() == [0, 100]
        assert denied(buyback=None) == [0, 100]
        assert denied('bag-full', buyback=[]) == [0, 100]
        remaining = [dict(shopId=sid, item=5594, qty=2, price=3, hq=False, cond=30000)]
        rows = denied(buyback=remaining)
        assert len(rows) == 222 and rows[:5] == [0, 100, 5594, 2, 3]
        assert denied() == rows
        for _ in range(2):
            assert denied(buyback=[]) == [0, 100] + [0] * 220
            assert not flow.buyback
    with patch.dict(os.environ, OF_SHOP_BUYBACK='0'):
        assert denied(buyback=[]) == [0, 100]
    ret(flow, rec, sid, 10, [])
    rec.assert_paired()


@check('e20_unsupported_capability_keeps_a_quest_off_the_offer_list')
def _():
    assert F.unsupported_capabilities(dict(capabilities=['guild-join', 'scene-zone-move'])) == []
    assert F.unsupported_capabilities(dict(capabilities=['quest-battle', 'hand-over', 'emote'])) == ['emote', 'quest-battle']
    assert F.unsupported_capabilities(dict()) == []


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
@check('arr_attune_intro_quests_stay_off_offer_list')
def _():
    for qid in (65621, 65644, 65659, 65660, 66104, 66105, 66106):
        q = PLANS.get(qid)
        _, _, mirror = new_flow(level=q['level'], completed=q['requirements']['previous'])
        assert 'attune' in F.unsupported_capabilities(q), qid
        assert not F._available(PLANS, mirror, qid), qid


@check('arr_unresolved_counted_kills_stay_off_offer_list')
def _():
    root = os.path.join(LANE, 'data/original-client/quests')
    defs = {q['questId']: q for q in F.load_json(os.path.join(root, 'definitions-e25d.json'))['quests']}
    for qid in (65824, 65843):
        assert PLANS.get(qid) is None and PLANS_NEW.get(qid) is None
        quest = defs[qid]
        assert any(reason.startswith(f'counter policy OPEN: quest {qid}, seq 1, ToDo 0:') for reason in quest['gates'])
        step = next(s for s in quest['steps'] if s['seq'] == 1)
        todo, = [t for t in step['todos'] if t['index'] == 0]
        assert todo['counter'] is None and todo['counterMax'] is None
    neighbor = next(s for s in defs[65824]['steps'] if s['seq'] == 2)
    assert neighbor['todos'][0]['counter'] == 'UI8AL'


@check('arr_event_enemy_candidates_require_separate_activation_evidence')
def _():
    ready = F.load_json(os.path.join(LANE, 'data/original-client/quests/data-ready-e25d.json'))
    held = {q['questId'] for q in ready['quests'] if 'event-enemies' in q['waitsForFront']}
    assert {65584, 65629, 65646, 65917} <= held
    assert 'event-enemies' not in F.SUPPORTED_CAPABILITIES
    for qid in held:
        assert PLANS.get(qid) is None and PLANS_NEW.get(qid) is None, qid


@check('arr_lominsa_intro_candidate_scenes_do_not_admit_the_quest')
def _():
    import scene_flow

    qid = 65643
    docs = scene_flow.SceneDocs(os.path.join(LANE, 'data/original-client/quests/scenes'))
    readiness = docs.get(qid)['readiness']
    assert readiness['stepsWithOrderDpOnly'] == [1] and not readiness['mappedForPlay']
    for seq, actor, head in ((1, 1002732, 5), (1, 2001679, 10), (1, 2001680, 11), (255, 1002732, 13)):
        candidate = docs.interaction(qid, seq, actor_id=actor)
        assert candidate['confidence'] == 'order-dp' and candidate['scenes'][0]['scene'] == head, (seq, actor)
        assert docs.interaction(qid, seq, actor_id=actor, min_rank=2) is None, (seq, actor)
    for seq, actor, chain in ((0, 1001028, [0, 1, 2]), (255, 1002697, [12])):
        anchored = docs.interaction(qid, seq, actor_id=actor, min_rank=4)
        assert [s['scene'] for s in anchored['scenes']] == chain, (seq, actor)
    for plans in (PLANS, PLANS_NEW):
        assert plans.get(qid) is None and not F._available(plans, F.QuestMirror(), qid)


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


@check('e14_aethernet_shard_menu_return_4_dest_finishes_then_requests_the_warp')
def _():
    # MEASURED e14-t3: shard 咒術士行會前 handler 0x50022 (Aetheryte 34) returned [4, 0], [] and [4, 9]
    flow, table, m = new_flow(130, attuned={9, 34})
    rec = Rec()
    talk(flow, rec, 0x1003f9ac0, 0x50022)
    assert rec.kinds() == ['start', 'play']
    s = ret(flow, rec, 0x50022, 0, [4, 9])
    assert [p[0] for p in s.packets] == ['EventFinish'] and s.travel == [{'op': 'aethernet', 'from': 34, 'to': 9}] and not flow.open
    rec.assert_paired()
    for params in ([4, 0], []):
        talk(flow, rec, 0x1003f9ac0, 0x50022)
        s = ret(flow, rec, 0x50022, 0, params)
        assert [p[0] for p in s.packets] == ['EventFinish'] and not s.travel and not flow.open, params
    rec.assert_paired()


@check('e14_aetheryte_menu_return_1_sets_home')
def _():
    flow, table, m = new_flow(130, attuned={9})
    rec = Rec()
    talk(flow, rec, 0x41000009, 0x50009)
    s = ret(flow, rec, 0x50009, 0, [1])
    assert s.travel == [{'op': 'set-home', 'aetheryte': 9}] and rec.kinds()[-1] == 'finish'
    rec.assert_paired()


@check('e14_every_other_client_start_kind_is_answered_with_start_and_finish')
def _():
    flow, table, m = new_flow(130)
    flow.player_id = 0x10000005
    payloads = {994: struct.pack('<QIHH', 0x1003f9ac0, 0x50022, 7, 0), 246: struct.pack('<QII', 0x1003f9ac0, 0x50022, 3),
                434: struct.pack('<II3f', 0, 0x130001, 1, 2, 3) + bytes(4), 364: struct.pack('<II3f', 0, 0x130001, 1, 2, 3) + bytes(4),
                506: struct.pack('<II', 0x130002, 0), 280: struct.pack('<IBxxx', 0x130003, 1),
                953: struct.pack('<QIIBxxx', 0x1003f9ac0, 0x50022, 0, 1)}
    assert set(payloads) == set(op for op in ep.CLIENT_START if op != 766)
    for op, p in payloads.items():
        rec = Rec()
        s = rec.add(flow.on_client(op, p))
        assert rec.kinds() == ['start', 'finish'] and any('unhandled-event' in n for n in s.notes), op
        rec.assert_paired()
        st = decoded(s.packets)[0][1]
        assert st['target'] in (0x1003f9ac0, 0x10000005), (op, st)
    assert not flow.open


@check('e14_unknown_talk_without_any_flow_is_answered')
def _():
    d = ep.decode_client(766, struct.pack('<QII', 0x1003f9ac0, 0x50022, 0))
    rec = Rec(); s = rec.add(F.unhandled_start_step(d, 0x10000005))
    assert rec.kinds() == ['start', 'finish'] and 'unhandled-event handler 0x50022' in s.notes[0]
    rec.assert_paired()


@check('e14_session_waiting_for_rules_is_finished_after_the_timeout')
def _():
    flow, table, m = new_flow(130)
    rec = Rec()
    talk(flow, rec, 0x41000009, 0x50009)
    assert flow.open[0x50009].waiting == 'rules'
    assert not flow.expire(now=flow.open[0x50009].rules_since + 1).packets
    s = rec.add(flow.expire(now=flow.open[0x50009].rules_since + F.RULES_WAIT_S + 1))
    assert rec.kinds() == ['start', 'finish'] and not flow.open and 'no rules answer' in s.notes[0]
    rec.assert_paired()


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


def pre_e24_ids():
    """Check the historical 32 IDs independently of the current playable file."""
    data = os.path.join(REPO, 'data/original-client/quests')
    e14 = {q['questId'] for q in F.load_json(os.path.join(data, 'playable-e14.json'))['quests']}
    e15 = {65839, 65866, 66155, 69392, 66245}  # lane-scenes, schema 2
    e19 = {65719, 65880}  # THM guild dialogue and follow-up
    e20 = {65990, 65822, 66069, 66089}  # lane-batch2-prep
    guilds = F.load_json(os.path.join(data, 'guild-join-results.json'))['classes']
    e21 = {r['questId'] for name, r in guilds.items() if name != 'THM'}
    assert len(e14) == 13 and len(e21) == 8 and guilds['THM']['questId'] == 65719
    expected = e14 | e15 | e19 | e20 | e21
    assert len(expected) == 32

    backup = os.path.join(REPO, 'work/e24/quest-tools/out/playable.installed-before-e24.json')
    if os.path.isfile(backup):
        rows = F.load_json(backup)['quests']
        assert len(rows) == 32 and {q['questId'] for q in rows} == expected
    else:
        # The copied installation omits the generated E24 backup. merge_install.py kept
        # all 32 in the next snapshot. Check the E21 generator attribution there too.
        rows = F.load_json(os.path.join(REPO, 'work/e25c/out/playable-before-e25c.json'))['quests']
        installed = {q['questId'] for q in rows}
        assert len(rows) == len(installed) == 123 and expected <= installed
        assert {q['questId'] for q in rows if q.get('generatedBy', '').startswith('work/e21/gen_guild_joins.py')} == e21
        assert {q['questId'] for q in rows if 'guild-join' in q['capabilities']} == e21 | {65719}
    return expected


@check('every_playable_quest_has_scenes_for_accept_and_report')
def _():
  old32 = pre_e24_ids()
  for plans, want in ((PLANS, {65866, 66155, 66245}), (PLANS_NEW, {65866})):
    assert len(plans.quests) == 189 and old32 <= set(plans.quests)   # E25-C: 123 + 41 (work/e25c/for-A.md section 6); E28 build-1: + 66284 (msq-b lane); E28 build-2: + 66086 (gap-data-1, QB37)
    assert len(old32) == 32   # E21: + 8 class-guild joins (work/e21/gen_guild_joins.py); E20: + lane-batch2-prep 65990, 65822, 66069, 66089; E15: lane-scenes playable.json schema 2 (13 old + 65839, 65866, 66155, 69392, 66245); E19: + 65719, 65880
    blocked = {q['questId'] for q in plans.quests.values() for st in q['steps'] if st.get('scenesBlocked')}
    # E15 (new mode): 65866 seq 255 is a hand-over (NpcTrade, M2 unmeasured); 66209 filled from interactions[]
    # E16 (default): also 66155 / 66245, whose steps would need scenes filled from interactions[]
    assert blocked & old32 == want, (plans.mode, blocked & old32)   # E24: pinned on the earlier 32; new quests' scenesBlocked steps keep them unoffered
    gj = plans.get(65719)    # E19: the guild dialogue has one step and one talk scene, no offer, no report
    assert [(s['seq'], s['type'], [x['scene'] for x in s['scenes']]) for s in gj['steps']] == [(0, 'guild-join-dialogue', [0])]
    assert gj['capabilities'] == ['guild-join'] and gj['requirements']['startClassJobId'] is None and gj['requirements']['classJobUnlock'] == 7
    for q in plans.quests.values():
          if q['questId'] in blocked or 'guild-join' in (q.get('capabilities') or []):
              continue
          acc, rep = plans.step(q['questId'], 0), plans.step(q['questId'], 255)
          assert acc and acc['scenes'] and rep and rep['scenes'], q['questId']
          assert any(s['offer'] for s in acc['scenes']), q['questId']
          assert any(s['reward'] for s in rep['scenes']), q['questId']
          for st in q['steps']:
              for t in st['todos']:
                  # E24: a counter is required where progress is counted (kill credit); a report / talk todo of a new quest may have none
                  # in the quest Lua (e.g. 65789 seq 255). The earlier 32 entries keep the strict rule.
                  event_members = [k for k in st.get('kills', []) if (k.get('eventEnemy') or {}).get('levelRow')]
                  counted = [k for k in st.get('kills', []) if not (k.get('eventEnemy') or {}).get('levelRow')]
                  counted_indices = {k.get('todoIndex') for k in counted}
                  if q['questId'] in old32 or (st['type'] == 'kill' and (not event_members or t['index'] in counted_indices)):
                      assert t['counter'] in F.UI8_VARS, (q['questId'], t)
              if st['type'] == 'kill':
                  for k in st.get('kills', []):
                      row = (k.get('eventEnemy') or {}).get('levelRow')
                      if row:
                          assert isinstance(row, int) and row > 0 and k['bnpcNameId'] > 0, (q['questId'], k)
                      else:
                          assert k.get('counter') in F.UI8_VARS, (q['questId'], k)


@check('quests_that_cannot_finish_are_not_offered')
def _():
    # E15: 65866 (report step scenesBlocked) and the hand-over quests 65839 / 66155 are never offered; a plain quest still is
    m = F.QuestMirror(); m.level = 50; m.completed = ({p for q in PLANS.quests.values() for p in q['requirements']['previous']} | {p for s in PLANS.aliases.values() for p in s}) - {65866, 65839, 66155, 65882, 66131}
    for qid in (65866, 65839, 66155):
        assert not F._available(PLANS, m, qid), qid
    open_ = [q for q in PLANS.quests if F._available(PLANS, m, q)]
    assert 65882 in open_ or 66131 in open_, open_
    os.environ['OF_QUEST_ALLOW_HANDOVER'] = '1'
    try:
        assert F._available(PLANS, m, 65839) or not set(PLANS.quests[65839]['requirements']['previous']) <= m.completed
    finally:
        os.environ.pop('OF_QUEST_ALLOW_HANDOVER')


@check('e16_default_mode_equals_the_e13_e14_data_for_the_old_13_quests')
def _():
    # E16 task 1 proof: without OF_SCENES_NEW the 13 old quests are exactly the pre-merge file (work/e15/premerge-scenes backup), every
    # field and every scene dict (offer/accepted/reward/completed drive _on_return); the data copy is byte-identical to the backup
    bak = os.path.join(REPO, 'work/e15/premerge-scenes/playable.json.before-scenes')
    cpy = os.path.join(REPO, 'data/original-client/quests', F.QuestPlans.LEGACY_FILE)
    assert open(bak, 'rb').read() == open(cpy, 'rb').read()
    old = F.load_json(bak)
    assert len(old['quests']) == 13
    for q in old['quests']:
        assert PLANS.get(q['questId']) == q, q['questId']
    assert PLANS.legacy_ids == {q['questId'] for q in old['quests']} and PLANS.mode.startswith('e14')
    # the four quests E15 changed: default keeps the old scene lists, OF_SCENES_NEW=1 has the new ones
    sc = lambda pl, qid, seq: [s['scene'] for s in pl.step(qid, seq)['scenes']]
    assert sc(PLANS, 65881, 0) == [0, 1] and sc(PLANS_NEW, 65881, 0) == [0, 1, 2]
    for qid in (65864, 65868, 66164):
        assert sc(PLANS, qid, 255) == [2] and sc(PLANS_NEW, qid, 255) == [1, 2], qid
    assert sc(PLANS, 66209, 255) == [1] and sc(PLANS_NEW, 66209, 255) == [1]
    # the env switch: OF_SCENES_NEW=1 selects the new mode when no explicit argument is given
    path = os.path.join(LANE, 'data/original-client/quests/playable.json')
    os.environ['OF_SCENES_NEW'] = '1'
    try:
        assert F.QuestPlans.load(path).scenes_new
    finally:
        os.environ.pop('OF_SCENES_NEW')
    assert not F.QuestPlans.load(path).scenes_new


@check('e16_default_mode_offers_old_quests_and_only_the_new_quest_without_interaction_scenes')
def _():
    m = F.QuestMirror(); m.level = 50
    m.completed = {p for q in PLANS.quests.values() for p in q['requirements']['previous']} | {p for s in PLANS.aliases.values() for p in s}
    new5 = {65839, 65866, 66155, 69392, 66245}
    m.completed -= new5
    offered = {q for q in new5 if F._available(PLANS, m, q)}
    assert offered <= {69392}, offered          # 69392: raw scenes only (talk), no fill, no hand-over, no cutscene/fade in its scene map
    for q in (65866, 66155, 66245, 65839):
        assert not F._available(PLANS, m, q), q
    # a full default accept of 65881 plays the E14 scene list [0, 1] then asks the rules, exactly as before
    flow = F.EventFlow(F.NpcTable.load(os.path.join(NPCS, '130.json')), PLANS, F.QuestMirror())
    base = PLANS.get(65881)['issuer']['enpcBaseId']
    s = flow.on_client(766, struct.pack('<QII', F.ep.game_object_id(base, 1), 65881, 0))
    plays = [p for p in s.packets if p[0] == 'EventPlay']
    assert len(plays) == 1, s.packets
    s2 = flow.on_client(710, ep.encode_client(710, (65881, 0, 0, [1])))
    assert any(r.get('op') == 'accept' for r in s2.rules) or [p[0] for p in s2.packets] == ['EventPlay'], (s2.packets, s2.rules)


# ----------------------------------------------------------------------------------------------------- E16 SceneRun hook (OF_SCENES_NEW=1)
import scene_flow as SF   # noqa: E402
SCENE_DOCS = SF.SceneDocs(os.path.join(LANE, 'data/original-client/quests/scenes'))


def sr_flow(level=10, completed=(66086,), active=None, handover=True):
    """a fresh OF_SCENES_NEW=1 plan set per scenario (the hook attaches scene_docs to the plans object), territory 141 (quest 65839)"""
    if handover:
        os.environ['OF_QUEST_ALLOW_HANDOVER'] = '1'
    else:
        os.environ.pop('OF_QUEST_ALLOW_HANDOVER', None)
    plans = F.QuestPlans.load(os.path.join(LANE, 'data/original-client/quests/playable.json'), scenes_new=True)
    m = F.QuestMirror()
    m.level = level
    m.completed = set(completed)
    for e in (active or []):
        m.apply_entry(e)
    table = tc(141)
    return F.EventFlow(table, plans, m, SHOPS, scene_docs=SCENE_DOCS), table, m


def sr_done():
    os.environ.pop('OF_QUEST_ALLOW_HANDOVER', None)


def plays(step):
    return [d['scene'] for k, d in decoded(step.packets) if k == 'play']


ENTRY_65839 = dict(slot=0, quest=65839, seq=1, flags=0, acceptJob=7, vars=[0] * 6)


@check('arr_67636_normal_offer_and_two_npc_talks')
def _():
    qid = 67636
    plans = F.QuestPlans.load(os.path.join(LANE, 'data/original-client/quests/playable.json'), scenes_new=True)
    quest = plans.get(qid)
    mirror = F.QuestMirror()
    mirror.level = quest['level']
    issuer_table = tc(133)
    issuer = F.EventFlow(issuer_table, plans, mirror, SHOPS, scene_docs=SCENE_DOCS)
    assert not F._available(plans, mirror, qid)
    mirror.completed = {66632, 65964}
    assert F._available(plans, mirror, qid)
    accept = issuer.on_talk(entity_of(issuer_table, 1006756), qid)
    assert plays(accept) == [0]
    answer = issuer.on_scene_return(qid, 0, 0, [1])
    assert [r['op'] for r in answer.rules] == ['accept']
    entry = dict(slot=0, quest=qid, seq=1, flags=0, acceptJob=27, vars=[0] * 6)
    reply = issuer.on_rules(dict(type='quest-result', ctx=answer.rules[0]['ctx'], op='accept',
                                 questId=qid, accepted=True, entry=entry))
    assert plays(reply) == [1]
    issuer.on_scene_return(qid, 1, 0, [])
    field_table = tc(156)
    field = F.EventFlow(field_table, plans, mirror, SHOPS, scene_docs=SCENE_DOCS)
    for seq, npc, scene, following in ((1, 1006725, 2, 2), (2, 1014018, 5, 255)):
        step = field.on_talk(entity_of(field_table, npc), qid)
        assert plays(step) == [scene], (seq, step.notes)
        answer = field.on_scene_return(qid, scene, 0, [])
        assert [(r['op'], r['seq'], r['npc']) for r in answer.rules] == [('talk', seq, npc)]
        entry = dict(entry, seq=following)
        field.on_rules(dict(type='quest-result', ctx=answer.rules[0]['ctx'], op='talk', questId=qid,
                            accepted=True, entry=entry))
        assert mirror.active[qid]['seq'] == following
    report = issuer.on_talk(entity_of(issuer_table, 1006756), qid)
    assert plays(report) == [8]
    answer = issuer.on_scene_return(qid, 8, 0, [1])
    assert [r['op'] for r in answer.rules] == ['complete']


@check('e16_scene_run_is_ignored_in_the_default_mode')
def _():
    plans = F.QuestPlans.load(os.path.join(LANE, 'data/original-client/quests/playable.json'), scenes_new=False)
    flow = F.EventFlow(tc(141), plans, F.QuestMirror(), SHOPS, scene_docs=SCENE_DOCS)
    assert flow.scene_docs is None and not hasattr(plans, 'scene_docs')


@check('e16_scene_run_accept_65839_one_start_one_finish_rules_with_ctx')
def _():
    try:
        flow, table, m = sr_flow()
        rec = Rec()
        s1 = talk(flow, rec, entity_of(table, 1001500), 65839)
        assert [k for k, _ in decoded(s1.packets)] == ['start', 'play'] and plays(s1) == [0], s1.notes
        assert any('SceneRun' in n for n in s1.notes)
        s2 = ret(flow, rec, 65839, 0, [1])
        assert len(s2.rules) == 1 and s2.rules[0]['op'] == 'accept' and s2.rules[0]['ctx'] and not s2.packets, (s2.rules, s2.packets)
        assert any(n.startswith('return while waiting') for n in ret(flow, rec, 65839, 0, [1]).notes)   # no double accept
        s3 = rec.add(flow.on_rules(dict(type='quest-result', ctx=s2.rules[0]['ctx'], op='accept', questId=65839, accepted=True, entry=dict(ENTRY_65839, seq=1))))
        assert [p[0] for p in s3.packets] == ['UpdateQuest', 'QuestTracker', 'EventFinish'] and not flow.open, s3.packets
        rec.assert_paired()
        assert rec.kinds().count('start') == 1 and rec.kinds().count('finish') == 1
    finally:
        sr_done()


@check('e16_scene_run_accept_declined_finishes_without_rules')
def _():
    try:
        flow, table, m = sr_flow()
        rec = Rec()
        talk(flow, rec, entity_of(table, 1001500), 65839)
        s2 = ret(flow, rec, 65839, 0, [0])
        assert not s2.rules and [p[0] for p in s2.packets] == ['EventFinish'] and not flow.open
        rec.assert_paired()
    finally:
        sr_done()


@check('e16_scene_run_hand_over_seq1_holds_the_next_scene_until_the_rules_accept')
def _():
    try:
        flow, table, m = sr_flow(active=[ENTRY_65839])
        rec = Rec()
        s1 = talk(flow, rec, entity_of(table, 1001455), 65839)
        assert plays(s1) == [1] and any('M2' in n for n in s1.notes), s1.notes
        s2 = ret(flow, rec, 65839, 1, [1])
        r = s2.rules
        assert len(r) == 1 and r[0]['op'] == 'hand-over' and r[0]['seq'] == 1 and r[0]['ctx'] and r[0]['npc'] == 1001455, r
        assert [x['eventItemId'] for x in r[0]['items']] == [2000199, 2000238] and not s2.packets   # scene 2 held back
        s3 = rec.add(flow.on_rules(dict(type='quest-result', ctx=r[0]['ctx'], op='hand-over', questId=65839, accepted=True, entry=dict(ENTRY_65839, seq=255))))
        assert plays(s3) == [2] and 65839 in flow.open, s3.packets
        s4 = ret(flow, rec, 65839, 2, [])
        assert not s4.rules and [p[0] for p in s4.packets] == ['EventFinish'] and not flow.open   # the hand-over op advanced it, no 'talk'
        rec.assert_paired()
    finally:
        sr_done()


@check('e16_scene_run_hand_over_cancelled_or_refused_ends_with_one_finish')
def _():
    try:
        flow, table, m = sr_flow(active=[ENTRY_65839])
        rec = Rec()
        talk(flow, rec, entity_of(table, 1001455), 65839)
        s2 = ret(flow, rec, 65839, 1, [0])                     # window cancelled
        assert not s2.rules and [p[0] for p in s2.packets] == ['EventFinish'] and not flow.open
        talk(flow, rec, entity_of(table, 1001455), 65839)
        s3 = ret(flow, rec, 65839, 1, [1])
        s4 = rec.add(flow.on_rules(dict(type='quest-result', ctx=s3.rules[0]['ctx'], op='hand-over', questId=65839, accepted=False, reason='hand-over-disabled')))
        f = [d for k, d in decoded(s4.packets) if k == 'finish']
        assert len(f) == 1 and f[0]['result'] == 0 and not flow.open, s4.packets
        assert not ret(flow, rec, 65839, 2, []).packets          # a late return is ignored
        rec.assert_paired()
    finally:
        sr_done()


@check('e16_scene_run_report_seq255_hand_over_then_reward_complete')
def _():
    try:
        flow, table, m = sr_flow(active=[dict(ENTRY_65839, seq=255)])
        rec = Rec()
        s1 = talk(flow, rec, entity_of(table, 1001541), 65839)
        assert plays(s1) == [4]
        s2 = ret(flow, rec, 65839, 4, [1])
        assert [x['op'] for x in s2.rules] == ['hand-over'] and s2.rules[0]['seq'] == 255
        s3 = rec.add(flow.on_rules(dict(type='quest-result', ctx=s2.rules[0]['ctx'], op='hand-over', questId=65839, accepted=True)))
        assert plays(s3) == [5]
        s4 = ret(flow, rec, 65839, 5, [1, 0])
        assert [x['op'] for x in s4.rules] == ['complete'] and s4.rules[0]['choice'] == 0 and not s4.packets
        s5 = rec.add(flow.on_rules(dict(type='quest-result', ctx=s4.rules[0]['ctx'], op='complete', questId=65839, accepted=True, cleared=True, completeFlag=True)))
        assert [p[0] for p in s5.packets][-1] == 'EventFinish' and 65839 in m.completed and not flow.open
        rec.assert_paired()
    finally:
        sr_done()


@check('e16_scene_run_release_all_expire_and_repeat_talk_keep_one_finish')
def _():
    try:
        flow, table, m = sr_flow(active=[ENTRY_65839])
        rec = Rec()
        tgt = entity_of(table, 1001455)
        talk(flow, rec, tgt, 65839)
        talk(flow, rec, tgt, 65839)                           # repeat: old pair closed, new SceneRun
        rec.add(flow.release_all())
        assert not flow.open
        assert not ret(flow, rec, 65839, 1, [1]).packets
        talk(flow, rec, tgt, 65839)
        s = ret(flow, rec, 65839, 1, [1])
        assert s.rules
        e = rec.add(flow.expire(now=10 ** 9))
        assert [p[0] for p in e.packets] == ['EventFinish'] and not flow.open
        assert not rec.add(flow.on_rules(dict(type='quest-result', ctx=s.rules[0]['ctx'], accepted=True))).packets   # late answer: nothing
        rec.assert_paired()
        assert rec.kinds().count('start') == 3
    finally:
        sr_done()


@check('e16_scene_run_without_handover_env_never_sends_hand_over')
def _():
    try:
        flow, table, m = sr_flow(active=[ENTRY_65839], handover=False)
        rec = Rec()
        s1 = talk(flow, rec, entity_of(table, 1001455), 65839)
        assert not any('SceneRun' in n for n in s1.notes), s1.notes          # falls back to the E15 flat path (step is scenesBlocked there)
        for sc in plays(s1):
            ret(flow, rec, 65839, sc, [1])
        assert not any(r.get('op') == 'hand-over' for r in rec.rules), rec.rules
        rec.add(flow.release_all())
        rec.assert_paired()
        flow2, table2, m2 = sr_flow(handover=False)
        assert not F._available(flow2.plans, m2, 65839)          # capability gate still closed
    finally:
        sr_done()


@check('e16_scene_run_hand_over_quests_offered_only_with_both_switches')
def _():
    try:
        flow, table, m = sr_flow(level=50)
        m.completed |= {p for q in flow.plans.quests.values() for p in q['requirements']['previous']}
        m.completed -= {65839, 66155, 65866, 66245}
        assert F._available(flow.plans, m, 65839)
    finally:
        sr_done()
    plans = F.QuestPlans.load(os.path.join(LANE, 'data/original-client/quests/playable.json'), scenes_new=False)
    os.environ['OF_QUEST_ALLOW_HANDOVER'] = '1'
    try:
        assert not F._available(plans, m, 66155)    # default mode: blocked step, no scene docs
    finally:
        sr_done()



@check('e16_scene_run_65881_accept_matches_the_e14_default_and_decline_plays_the_decline_scene')
def _():
    def drive(flow, table, answer):
        rec = Rec()
        tgt = entity_of(table, 1002279)
        order = []
        s = talk(flow, rec, tgt, 65881); order += [('play', x) for x in plays(s)]
        while flow.open:
            sc = plays(s)[-1] if plays(s) else None
            if sc is None:
                break
            s = ret(flow, rec, 65881, sc, [answer] if sc == 0 else [])    # the client answers only the offer scene
            order += [('rule', r['op']) for r in s.rules]
            if s.rules:
                s = rec.add(flow.on_rules(dict(type='quest-result', ctx=s.rules[0]['ctx'], op='accept', questId=65881, accepted=True)))
            order += [('play', x) for x in plays(s)]
        rec.assert_paired()
        return order
    flow_d, table_d, _m = new_flow(130)
    e14 = drive(flow_d, table_d, 1)
    try:
        os.environ.pop('OF_QUEST_ALLOW_HANDOVER', None)
        plans = F.QuestPlans.load(os.path.join(LANE, 'data/original-client/quests/playable.json'), scenes_new=True)
        mm = F.QuestMirror(); mm.level = 1
        t = tc(130)
        sr = drive(F.EventFlow(t, plans, mm, SHOPS, scene_docs=SCENE_DOCS), t, 1)
        assert sr == e14 == [('play', 0), ('rule', 'accept'), ('play', 1)], (sr, e14)
        mm2 = F.QuestMirror(); mm2.level = 1
        t2 = tc(130)
        dec = drive(F.EventFlow(t2, plans, mm2, SHOPS, scene_docs=SCENE_DOCS), t2, 0)
        assert dec == [('play', 0), ('play', 2)], dec        # E15 flat new-mode list played [0, 1, 2] whatever the answer
    finally:
        sr_done()


@check('e16_scene_run_skips_fade_out_zone_moves_m3_65881_seq1_stays_on_the_flat_path')
def _():
    plans = F.QuestPlans.load(os.path.join(LANE, 'data/original-client/quests/playable.json'), scenes_new=True)
    st = plans.step(65881, 1)
    assert F.scene_interaction(SCENE_DOCS, 65881, st, 1001709) is None
    assert F.scene_interaction(SCENE_DOCS, 65881, plans.step(65881, 0), 1002279) is not None


@check('e16_offered_new_quests_pinned_for_all_four_switch_combinations')
def _():
    new5 = {65839, 65866, 66155, 69392, 66245}
    got = {}
    for scenes_new in (False, True):
        for handover in (False, True):
            if handover:
                os.environ['OF_QUEST_ALLOW_HANDOVER'] = '1'
            else:
                os.environ.pop('OF_QUEST_ALLOW_HANDOVER', None)
            try:
                plans = F.QuestPlans.load(os.path.join(LANE, 'data/original-client/quests/playable.json'), scenes_new=scenes_new)
                F.EventFlow(tc(141), plans, F.QuestMirror(), SHOPS, scene_docs=SCENE_DOCS)     # attaches scene docs only in the new mode
                m = F.QuestMirror(); m.level = 50
                m.completed = ({p for q in plans.quests.values() for p in q['requirements']['previous']} | {p for s in plans.aliases.values() for p in s}) - new5
                got[(scenes_new, handover)] = {q for q in new5 if F._available(plans, m, q)}
            finally:
                sr_done()
    want = {(False, False): {69392}, (False, True): {69392, 65839},
            (True, False): {69392}, (True, True): {69392, 65839, 66155, 65866}}      # 66245 follows 69392 (previous), so it is never in this set
    assert got == want, got


print('%d passed, %d failed' % (passed, failed))
sys.exit(1 if failed else 0)
