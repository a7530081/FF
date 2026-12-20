"""E27 lane c5-sys-loot-coffers: offline replay test (no game, no server, no listener, no file writes).

The inventory assertions use section 4.5 of docs/original-client-inventory-packets.md.
The bridge replay checks existing chest events by name and captures the scheduled fade in memory.
Only the optional pool evidence check reads the installed sheets.

Offline from repo root in PowerShell
$env:E27_LOOT_SKIP_DATA='1'
& work/original-client-study/venv/Scripts/python.exe -I -S -B -X utf8 work/original-client-run/e27_loot_coffers_test.py
"""
import os
import struct
import sys
import threading
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
if os.environ.get('E27_LOOT_RUN'):   # only for a staged copy outside work/original-client-run: where inventory_flow.py lives
    sys.path.append(os.environ['E27_LOOT_RUN'])
os.environ.pop('OF_COFFER_LOOT_LINE', None)   # its candidate line (row 1254) is not documented in 4.5; keep the documented output only

import inventory_flow as flow          # noqa: E402
import inventory_packets as ip         # noqa: E402
import e27_loot_coffers_front as lcf   # noqa: E402

# ---- fixtures: host output of the scratch repro (STATUS.md "what I ran"), unchanged
ACCEPTED_ARMOURY = {"type": "inv-loot", "source": "coffer", "bnpcName": 0, "accepted": True, "reason": None,
                    "drops": [{"item": 31423, "qty": 1}],
                    "changed": [{"c": 3500, "s": 0, "item": 31423, "qty": 1, "hq": False, "cond": 30000, "primary": True}], "itemLevel": 1, "gil": 400}
ACCEPTED_ARMOURY_HEAD = {"type": "inv-loot", "source": "coffer", "bnpcName": 0, "accepted": True, "reason": None,
                     "drops": [{"item": 2683, "qty": 1}],
                     "changed": [{"c": 3201, "s": 0, "item": 2683, "qty": 1, "hq": False, "cond": 30000, "primary": True}], "itemLevel": 1, "gil": 400}
REFUSED_FULL = {"type": "inv-loot", "source": "coffer", "bnpcName": 0, "accepted": False, "reason": "bag-full",
                "drops": [{"item": 31423, "qty": 1}], "changed": [], "itemLevel": 1, "gil": 400}
REFUSED_UNIQUE = {"type": "inv-loot", "source": "coffer", "bnpcName": 0, "accepted": False, "reason": "unique-already-owned",
                  "drops": [{"item": 31423, "qty": 1}], "changed": [], "itemLevel": 1, "gil": 400}
DUTY_REFUSED_FULL = {"type": "duty-result", "ctx": 4, "op": "coffer", "accepted": False, "reason": "bag-full", "action": "award",
                     "cfc": 4, "instance": 1, "territory": 1036, "state": "cleared", "items": [{"item": 31423, "qty": 1}]}
DUTY_REFUSED_UNIQUE = dict(DUTY_REFUSED_FULL, reason="unique-already-owned", instance=2)
DUTY_ACCEPTED = dict(DUTY_REFUSED_FULL, accepted=True, reason=None, ctx=5, items=[{"item": 2683, "qty": 1}])

fails = []


def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else ': ' + str(detail)))
    if not cond:
        fails.append(name)


def log_row(payload):
    handler, row, n = struct.unpack_from('<IIB', payload, 0)
    return handler, row, [struct.unpack_from('<I', payload, 0xc + 4 * i)[0] for i in range(n)]


# ---- 1. documented packets for an accepted coffer grant (835 then 488 row 750 [item])
for name, msg in (('armoury_main', ACCEPTED_ARMOURY), ('armoury_head', ACCEPTED_ARMOURY_HEAD)):
    out = flow.loot_packets_from(msg)
    ops = [o[1] for o in out]
    check('accepted_%s_is_835_then_488' % name, ops == [ip.OP['UpdateInventorySlot'], ip.OP['SystemLogMessage']], ops)
    c = msg['changed'][0]
    check('accepted_%s_835_payload_matches_host_slot' % name,
          out[0][2] == ip.update_inventory_slot(0, c['c'], c['s'], c['item'], c['qty'], condition=c['cond']), out[0][2].hex())
    check('accepted_%s_488_row_750_item_param' % name, log_row(out[1][2]) == (0, ip.LOG_OBTAINED_ITEM, [c['item']]), log_row(out[1][2]))
    check('accepted_%s_container_known' % name, c['c'] in ip.KNOWN_CONTAINERS, c['c'])

# ---- 2. a refused grant sends nothing (no 835, no obtain line)
for name, msg in (('bag_full', REFUSED_FULL), ('unique', REFUSED_UNIQUE)):
    check('refused_%s_sends_no_packet' % name, flow.loot_packets_from(msg) == [], flow.loot_packets_from(msg))


# ---- 3. the F1 hook decision (front only; inert unless the switch is on)
class Bridge:
    def __init__(self):
        self.lines = []

    def L(self, s):
        self.lines.append(s)


class Director:   # the only DutyDirector state the hook reads: treasures {entity: {opened, faded, ...}}
    def __init__(self, **t):
        self.treasures = {0x40F00001: dict(base=101, layout=0, pos=(0.0, 0.0, 0.0), index=0, **t)}


ON, OFF = {lcf.SWITCH: '1'}, {}
gate = lambda t: bool(t.get('faded') or t.get('opened'))   # the existing re-click gate of bridge_front._duty_treasure_click

st, b = Director(opened=True, faded=False), Bridge()
check('off_is_inert', lcf.hold_chest(b, st, DUTY_REFUSED_FULL, env=OFF) is False and st.treasures[0x40F00001]['opened'] is True and not b.lines)
check('on_bag_full_holds_chest', lcf.hold_chest(b, st, DUTY_REFUSED_FULL, env=ON) is True and len(b.lines) == 1)
check('on_bag_full_rearms_click_gate', gate(st.treasures[0x40F00001]) is False and st.treasures[0x40F00001]['faded'] is False)
st = Director(opened=True, faded=False)
check('on_unique_does_not_rearm', lcf.hold_chest(Bridge(), st, DUTY_REFUSED_UNIQUE, env=ON) is False and gate(st.treasures[0x40F00001]))
check('on_accepted_falls_through', lcf.hold_chest(Bridge(), st, DUTY_ACCEPTED, env=ON) is False and gate(st.treasures[0x40F00001]))
check('on_other_op_falls_through', lcf.hold_chest(Bridge(), st, dict(DUTY_REFUSED_FULL, op='wipe'), env=ON) is False)
st = Director(opened=False, faded=True)
check('on_no_standing_chest_still_skips_spawn_and_fade', lcf.hold_chest(Bridge(), st, DUTY_REFUSED_FULL, env=ON) is True and st.treasures[0x40F00001]['faded'] is True)
check('no_director_falls_through', lcf.hold_chest(Bridge(), None, DUTY_REFUSED_FULL, env=ON) is False)
check('default_env_off', os.environ.get(lcf.SWITCH) == '1' or lcf.enabled() is False)

# ---- 4. Real bridge entry points. No connected client, clock, threads or host.
def replay_chest(case, switch, refusal=None, retry=False, op='coffer'):
    import bridge_front as bf
    import duty_director as dd

    env = {'OF_DUTY': '1', **switch}
    with patch.dict(os.environ, env, clear=True), patch.object(threading, 'Timer') as timer:
        packets, requests = [], []
        bridge = object.__new__(bf.BridgeConn)
        bridge.lock = threading.RLock()
        bridge.L = lambda message: None
        bridge.c = SimpleNamespace(ipc=lambda name, payload, opcode=None: packets.append(name))
        bridge.link = SimpleNamespace(send=lambda **msg: requests.append(msg))
        bridge.inv_mirror = flow.InventoryMirror({})
        bridge.zoning = False
        bridge.pos = (-324.514, 5.57, 348.989)
        state = bridge.duty_director = dd.DirectorState(4, territory=1036)
        ent = bridge._director_chest('offline coffer regression')
        chest = state.treasures[ent]

        def click_twice():
            for _ in range(2):
                bridge._duty_treasure_click(struct.pack('<I', ent))

        click_twice()
        check(case + '_one_open_request', packets == ['CreateTreasure', 'OpenTreasure']
              and len(requests) == 1 and requests[0]['op'] == 'coffer')
        if len(requests) != 1:
            return
        if refusal:
            if op == 'coffer':
                bridge.r_inv_loot(dict(REFUSED_FULL, reason=refusal))
            bridge.r_duty_result(dict(DUTY_REFUSED_FULL, ctx=requests[0]['ctx'], op=op, reason=refusal))
            check(case + '_refusal_did_not_award_or_fade', not bridge.inv_mirror.slots and not timer.called
                  and packets == ['CreateTreasure', 'OpenTreasure'] and not chest['faded'])
            check(case + '_rearmed_only_when_retryable', chest['opened'] is (not retry))
            click_twice()
            check(case + '_second_click_gated', len(requests) == 1 + int(retry)
                  and packets.count('OpenTreasure') == len(requests))
            if not retry or len(requests) != 2:
                return

        # Send one host grant for the last accepted click, followed by its duty result.
        bridge.r_inv_loot(ACCEPTED_ARMOURY)
        bridge.r_duty_result(dict(DUTY_ACCEPTED, ctx=requests[-1]['ctx'], items=ACCEPTED_ARMOURY['drops']))
        click_twice()
        check(case + '_one_grant', bridge.inv_mirror.slots == {(3500, 0): ACCEPTED_ARMOURY['changed'][0]}
              and packets == ['CreateTreasure'] + ['OpenTreasure'] * (1 + int(retry))
              + ['UpdateInventorySlot', 'SystemLogMessage'], packets)
        check(case + '_one_pending_fade', chest['faded'] and timer.call_count == 1)
        if timer.call_count == 1:
            timer.call_args.args[1]()
        click_twice()
        check(case + '_closed_once', packets.count('TreasureFadeOut') == 1
              and len(requests) == 1 + int(retry) and state.live_treasure() is None)


replay_chest('default_success', OFF)
replay_chest('retry_on_success', ON)
replay_chest('retry_bag', ON, 'bag-full', retry=True)
replay_chest('retry_stack', ON, 'stack-full', retry=True)
replay_chest('retry_off', OFF, 'bag-full')
replay_chest('non_retryable', ON, 'unique-already-owned')
replay_chest('not_a_chest', ON, 'bag-full', op='event')

# ---- 5. Optional check against installed game sheets
if os.environ.get('E27_LOOT_SKIP_DATA') != '1' and (HERE / 'e27_loot_coffers_check.py').is_file():
    import e27_loot_coffers_check as chk
    doc, problems = chk.build()
    check('pool_evidence_sources_agree', not problems, problems)
    row93 = next(c for c in doc['duties'][0]['coffers'] if c['treasureRow'] == 93)
    check('row93_first_item_is_unique_31423', row93['pool'][0] == {'item': 31423, 'name': '掠奪戰戈', 'stack': 1, 'unique': True}, row93['pool'][0])

print('%s %d failed' % ('PASS' if not fails else 'FAIL', len(fails)))
sys.exit(1 if fails else 0)
