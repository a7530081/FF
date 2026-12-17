"""E27 lane wire-shops offline replay (no sockets, no client, no rules host). Run: python -I -B -X utf8 e27_shops_replay_test.py
(from any directory; the repository root is found by walking up to docs/MASTER-SPEC-V3.1.md). Named e27_shops_* so the suite runner's test_*.py
glob does not pick it up until the integrator registers it. Reads event_flow.py and the repo's data read-only.

Drives event_flow.EventFlow.on_client with client packets encoded as docs/original-client-event-packets.md describes them (766 Talk
{u64 target, u32 handler, u32 0}; return family 710/486, yield family 335: {u32 handler, u16 scene, u8 status|yield id, u8 count, u32 params[]})
and answers with the host's shop-result shapes (QuestHost.cs and E27/E27ShopsWire.cs). When event_flow.py does not carry the HOOKS.md lines
yet, they are applied to an in-memory copy (e27_shops_wire.apply_hooks), which also checks that every anchor is unique.
Engineering check only: nothing here proves the client sends or accepts any of these packets.
"""
import os
import struct
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import event_packets as ep   # noqa: E402
import event_flow as F0      # noqa: E402  (the module as it is on disk)
import e27_shops_wire as W   # noqa: E402
os.environ.pop(W.LOG_SWITCH, None)  # never append to a pre-existing probe log


def find_up(rel):
    d = HERE
    while True:
        if os.path.exists(os.path.join(d, rel)):
            return d
        n = os.path.dirname(d)
        if n == d:
            raise SystemExit('not found: ' + rel)
        d = n


REPO = os.environ.get('REIMAGINED_PROJECT') or find_up('docs/MASTER-SPEC-V3.1.md')   # scratch runs point it at the repo
DATA = os.path.join(REPO, 'data/original-client')


def hooked_event_flow():
    """event_flow with the HOOKS.md lines: the disk module if they are already integrated, else an in-memory copy."""
    path = F0.__file__
    with open(path, encoding='utf-8') as f:
        src = f.read()
    if 'e27_shops_wire' in src:
        return F0, 'integrated'
    mod = types.ModuleType('event_flow_e27sh')
    mod.__file__ = path
    exec(compile(W.apply_hooks(src), path + ' (+e27 hooks)', 'exec'), mod.__dict__)
    return mod, 'in-memory'


def baseline():
    """Remove exactly the three documented probe lines only in memory on an integrated tree."""
    if HOOKS_MODE != 'integrated':
        return F0
    with open(F0.__file__, encoding='utf-8') as src:
        lines = src.read().splitlines(keepends=True)
    for _, hook, _ in W.FRONT_HOOKS:
        hits = [i for i, line in enumerate(lines) if line.rstrip() == hook.rstrip()]
        if len(hits) != 1:
            raise AssertionError('probe hook missing or duplicated: ' + hook)
        del lines[hits[0]]
    module = types.ModuleType('event_flow_before_shops')
    module.__file__ = F0.__file__
    exec(compile(''.join(lines), F0.__file__ + ' (before shop probe)', 'exec'), module.__dict__)
    return module


F, HOOKS_MODE = hooked_event_flow()
if '--applied' in sys.argv and HOOKS_MODE != 'integrated':
    raise SystemExit('Shop probes missing from event_flow.py')
BEFORE = baseline()
SHOPS = F.load_shops(os.path.join(DATA, 'items/shops.json'))
PLANS = F.QuestPlans.load(os.path.join(DATA, 'quests/playable.json'), scenes_new=False)
SHOP = 262151        # 0x40007 購買道具 (shops.json: first shop with items and a seller, 麥森塔); same id as E27ShopsChecks.Shop
EMPTY_SHOP = 263244  # shops.json row with no items: load_shops drops it; same id as E27ShopsChecks.EmptyShop
TARGET = 0x41000001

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


class Env:
    def __init__(self, **kv):
        self.kv = kv

    def __enter__(self):
        self.old = {k: os.environ.get(k) for k in self.kv}
        for k, v in self.kv.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def __exit__(self, *a):
        for k, v in self.old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def talk_bytes(target, handler):
    return struct.pack('<QII', target, handler, 0)          # 766, 16 B (event-packets.md section 4, MEASURED layout)


def flow_of(mod, logs=None):
    m = mod.QuestMirror()
    table = mod.NpcTable.load(os.path.join(DATA, 'npcs/130.json'))
    return mod.EventFlow(table, PLANS, m, SHOPS, log=(logs.append if logs is not None else None))


def strip(msg):
    return {k: v for k, v in msg.items() if k != 'ctx'}


# The literal front -> host messages of the replay; E27ShopsChecks.cs feeds the same shapes to the host (container/slot there come from the
# granted stack, the shop id and ops are these).
REPLAY = [
    ('talk', 766, (TARGET, SHOP), None),
    ('scene 0 done', 710, (SHOP, 0, 0, []), None),
    ('sell bag 0 slot 1', 486, (SHOP, 10, 0, [2, 0, 1]),
     dict(type='shop-op', op='sell', shopId=SHOP, container=0, slot=1, qty=0, via='return')),
    ('buy index 0 x1 via yield', 335, (SHOP, 10, 1, [1, 0, 1]),
     dict(type='shop-op', op='buy', shopId=SHOP, index=0, item=SHOPS[SHOP]['items'][0]['item'], qty=1, via='yield')),
    ('buy-back index 0', 710, (SHOP, 10, 0, [3, 0]),
     dict(type='shop-op', op='buyback', shopId=SHOP, index=0, via='return')),
]
BB = [dict(shopId=SHOP, item=5594, qty=4, price=2, hq=False, cond=30000)]


def answer(req):
    """The host answer for each replayed request: sell accepted (one buy-back line), buy refused, buy-back refused by the E27 wire."""
    if req['op'] == 'sell':
        return dict(type='shop-result', ctx=req['ctx'], op='sell', accepted=True, reason=None, shopId=SHOP, item=5594, qty=4, total=8, changed=[],
                    gil=3, buyback=BB)
    if req['op'] == 'buy':
        return dict(type='shop-result', ctx=req['ctx'], op='buy', accepted=False, reason='not-enough-gil', shopId=SHOP, item=req['item'], qty=1,
                    total=0, changed=[], gil=3, buyback=BB)
    # E27ShopsWire refusal shape (keys equal QuestHost's, checked on the host side)
    return dict(type='shop-result', ctx=req['ctx'], op='buyback', accepted=False, reason='unknown-shop', shopId=SHOP, item=0, qty=0, total=0,
                changed=[], gil=3, buyback=BB)


def replay(mod, logs=None):
    flow = flow_of(mod, logs)
    out = []          # (label, step from the client packet, rules message, step from the host answer)
    for label, opcode, fields, want in REPLAY:
        if opcode == 766:
            st = flow.on_client(766, talk_bytes(*fields))
        else:
            st = flow.on_client(opcode, ep.encode_client(opcode, fields))
        assert st is not None, label
        req = st.rules[0] if st.rules else None
        ans = flow.on_rules(answer(req)) if req else None
        out.append((label, st, req, ans))
    close = flow.on_client(710, ep.encode_client(710, (SHOP, 10, 0, [])))
    return flow, out, close


def packets(out, close):
    seq = []
    for _, st, _, ans in out:
        seq += st.packets + (ans.packets if ans else [])
    return seq + close.packets


@check('hook anchors are unique in event_flow.py and the hooked copy compiles')
def _():
    with open(F0.__file__, encoding='utf-8') as f:
        src = f.read()
    if 'e27_shops_wire' not in src:
        hooked = W.apply_hooks(src)
        assert hooked.count('e27sh.on_request(') == 1 and hooked.count('e27sh.on_reply(') == 1 and hooked.count("__import__('e27_shops_wire')") == 1
        assert W.apply_hooks(hooked) == hooked
    assert getattr(F, 'e27sh', None) is W or getattr(F, 'e27sh', None).__name__ == 'e27_shops_wire', HOOKS_MODE


@check('CRLF hook insertion matches LF and is idempotent')
def _():
    with open(F0.__file__, encoding='utf-8') as src:
        lines = [line for line in src.read().splitlines() if line.rstrip() not in {x.rstrip() for _, x, _ in W.FRONT_HOOKS}]
    before = '\n'.join(lines)
    crlf = W.apply_hooks(before.replace('\n', '\r\n'))
    assert crlf.count("e27sh.on_request(") == 1 and crlf.count("e27sh.on_reply(") == 1
    assert crlf == W.apply_hooks(before).replace('\n', '\r\n') == W.apply_hooks(crlf)


@check('switch reads only the exact value 1')
def _():
    for v, want in ((None, False), ('', False), ('0', False), ('true', False), (' 1', False), ('1', True)):
        with Env(OF_SHOP_BUYBACK=None, OF_E27_SHOPS_PROBE=v):
            assert W.enabled() is want, v


@check('replayed client packets give the documented shop-op messages')
def _():
    with Env(OF_SHOP_BUYBACK=None, OF_E27_SHOPS_PROBE=None):
        flow, out, close = replay(F)
    for (label, _, req, _), (_, _, _, want) in zip(out, REPLAY):
        assert (strip(req) if req else None) == want, (label, req, want)
    names = [p[0] for p in packets(out, close)]
    assert names[:2] == ['EventStart', 'EventPlay'] and names[-1] == 'EventFinish' and not flow.open, names


@check('the E27 unknown-shop refusal keeps the window open with the buy-back tab (lead [0, 100] + 10 x 22)')
def _():
    with Env(OF_SHOP_BUYBACK=None, OF_E27_SHOPS_PROBE=None):
        flow, out, close = replay(F)
    label, st, req, ans = out[4]
    play = [p for p in ans.packets if p[0] == 'EventPlay']
    assert len(play) == 1 and not [p for p in ans.packets if p[0] in ('SystemLogMessage', 'UpdateInventorySlot', 'EventFinish')], ans.packets
    d = ep.decode_event_play(play[0][2])
    assert d['scene'] == 10 and d['flags'] == 0x2001 and d['params'][:2] == [0, 100] and len(d['params']) == 2 + 220, (d['scene'], d['params'][:4])
    assert d['params'][2:5] == [5594, 4, 2] and play[0][1] == ep.EVENT_PLAY[-1][1], play[0][1]       # 222 params -> the 946 EventPlay
    assert any('refused: unknown-shop' in n for n in ans.notes), ans.notes


@check('probe off: hooked flow is byte-identical to the unhooked baseline and adds no note')
def _():
    with Env(OF_SHOP_BUYBACK=None, OF_E27_SHOPS_PROBE=None):
        _, a_out, a_close = replay(F)
        assert BEFORE is not F and not hasattr(BEFORE, 'e27sh')
        _, b_out, b_close = replay(BEFORE)
    assert len(a_out) == len(b_out)
    assert packets(a_out, a_close) == packets(b_out, b_close)
    for (_, s1, _, r1), (_, s2, _, r2) in zip(a_out, b_out):
        assert s1.notes == s2.notes and (r1.notes if r1 else None) == (r2.notes if r2 else None)
        assert not any(n.startswith('E27SHOPS') for n in s1.notes + (r1.notes if r1 else []))


@check('probe on: one record per request (carrier family) and per reply (opcode, size); packets unchanged')
def _():
    logs = []
    with Env(OF_SHOP_BUYBACK=None, OF_E27_SHOPS_PROBE='1', OF_E27_SHOPS_PROBE_LOG=None):
        _, a_out, a_close = replay(F, logs)
    with Env(OF_SHOP_BUYBACK=None, OF_E27_SHOPS_PROBE=None):
        assert BEFORE is not F and not hasattr(BEFORE, 'e27sh')
        _, b_out, b_close = replay(BEFORE)
    assert len(a_out) == len(b_out)
    assert packets(a_out, a_close) == packets(b_out, b_close)
    import json
    recs = [json.loads(n[len('E27SHOPS '):]) for _, st, _, ans in a_out for n in st.notes + (ans.notes if ans else []) if n.startswith('E27SHOPS ')]
    reqs = [r for r in recs if r['dir'] == 'C->S']
    reps = [r for r in recs if r['dir'] == 'S->C']
    assert [(r['via'], r['request']['op']) for r in reqs] == [('return', 'sell'), ('yield', 'buy'), ('return', 'buyback')], reqs
    assert reqs[0]['request'] == dict(op='sell', container=0, slot=1, label='MEASURED E19 on EventReturn 486')
    assert reqs[1]['family'] == 'EventYield 147 family' and reqs[2]['request']['index'] == 0
    assert len(reps) == 3 and all(r['packet'] == 'EventPlay' and r['opcode'] == 946 and r['size'] == 1048 and 'size_note' in r for r in reps), reps
    assert [r['lead'] for r in reps] == [[2, 0], [0, 100], [0, 100]], reps
    assert sum(1 for line in logs if line.startswith('E27SHOPS ')) == 6


@check('probe log file gets the same JSON lines')
def _():
    import json
    import tempfile
    d = tempfile.mkdtemp(prefix='e27-shops-probe-')
    path = os.path.join(d, 'probe.jsonl')
    try:
        with Env(OF_SHOP_BUYBACK=None, OF_E27_SHOPS_PROBE='1', OF_E27_SHOPS_PROBE_LOG=path):
            replay(F)
        with open(path, encoding='utf-8') as f:
            rows = [json.loads(x) for x in f if x.strip()]
        assert len(rows) == 6 and rows[0]['dir'] == 'C->S' and rows[1]['dir'] == 'S->C', rows
    finally:
        if os.path.exists(path):
            os.remove(path)
        os.rmdir(d)


@check('last buyback clears all ten rows even when the front lacks a cached sale')
def _():
    for enabled, snapshot, expected in [('1', {}, []), ('1', dict(buyback=None), []),
                                         ('0', dict(buyback=[]), []), ('1', dict(buyback=[]), [0] * 220)]:
        with Env(OF_SHOP_BUYBACK=enabled, OF_E27_SHOPS_PROBE=None):
            flow = flow_of(F)
            flow.on_client(766, talk_bytes(TARGET, SHOP))
            flow.on_client(710, ep.encode_client(710, (SHOP, 0, 0, [])))
            req = flow.on_client(710, ep.encode_client(710, (SHOP, 10, 0, [3, 0]))).rules[0]
            assert req['op'] == 'buyback' and not getattr(flow, 'buyback', None)
            ans = flow.on_rules(dict(type='shop-result', ctx=req['ctx'], op='buyback', accepted=True,
                                     item=5594, qty=4, total=8, changed=[], gil=2, **snapshot))
            plays = [ep.decode_event_play(p[2]) for p in ans.packets if p[0] == 'EventPlay']
            assert len(plays) == 1 and plays[0]['params'] == [3, 100] + expected, snapshot


@check('classify: documented forms, short or unknown lists stay unknown')
def _():
    assert W.classify([1, 4, 2])['op'] == 'buy' and W.classify([1, 4, 2])['qty'] == 2
    assert W.classify([2, 3500, 17]) == dict(op='sell', container=3500, slot=17, label='MEASURED E19 on EventReturn 486')
    assert W.classify([3, 9])['index'] == 9
    for p in ([], [1, 2], [2, 0], [3], [4, 0, 0], [0, 100]):
        assert W.classify(p)['op'] == 'unknown', p


@check('a shop without items never opens a window, so its id cannot reach a buy-back (front side of the stale-id finding)')
def _():
    assert EMPTY_SHOP not in SHOPS and SHOP in SHOPS
    flow = flow_of(F)
    st = flow.on_client(766, talk_bytes(TARGET, EMPTY_SHOP))
    assert [p[0] for p in st.packets] == ['EventStart', 'EventFinish'] and not flow.open, st.packets
    st2 = flow.on_client(710, ep.encode_client(710, (EMPTY_SHOP, 10, 0, [3, 0])))
    assert not st2.rules, st2.rules


print('%d passed, %d failed (hooks %s)' % (passed, failed, HOOKS_MODE))
sys.exit(1 if failed else 0)
