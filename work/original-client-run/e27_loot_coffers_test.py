"""E27 lane c5-sys-loot-coffers: offline replay test (no game, no server, no listener, no file writes).

Inputs are the four inv-loot / duty-result messages the unchanged rules host produced in the scratch repro of STATUS.md (copied verbatim).
Packets checked are only the ones docs/original-client-inventory-packets.md section 4.5 describes: 835 UpdateInventorySlot and
488 SystemLogMessage with LogMessage row 750 / 751. 240 CreateTreasure, 940 OpenTreasure, 926 TreasureFadeOut and client op 383 are
not in the packet docs: they are not built or decoded here (OPEN, see STATUS.md).

usage (repo root): work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/original-client-run/e27_loot_coffers_test.py
"""
import os
import struct
import sys
from pathlib import Path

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
check('on_unique_falls_through_to_fade', lcf.hold_chest(Bridge(), st, DUTY_REFUSED_UNIQUE, env=ON) is False and gate(st.treasures[0x40F00001]))
check('on_accepted_falls_through', lcf.hold_chest(Bridge(), st, DUTY_ACCEPTED, env=ON) is False and gate(st.treasures[0x40F00001]))
check('on_other_op_falls_through', lcf.hold_chest(Bridge(), st, dict(DUTY_REFUSED_FULL, op='wipe'), env=ON) is False)
st = Director(opened=False, faded=True)
check('on_no_standing_chest_still_skips_spawn_and_fade', lcf.hold_chest(Bridge(), st, DUTY_REFUSED_FULL, env=ON) is True and st.treasures[0x40F00001]['faded'] is True)
check('no_director_falls_through', lcf.hold_chest(Bridge(), None, DUTY_REFUSED_FULL, env=ON) is False)
check('default_env_off', os.environ.get(lcf.SWITCH) == '1' or lcf.enabled() is False)

# ---- 4. pool evidence file matches a rebuild from the sources (skipped only when the checker is not beside this test)
try:
    import e27_loot_coffers_check as chk
except ImportError:   # pragma: no cover
    chk = None
if chk is not None and os.environ.get('E27_LOOT_SKIP_DATA') != '1':
    doc, problems = chk.build()
    check('pool_evidence_sources_agree', not problems, problems)
    row93 = next(c for c in doc['duties'][0]['coffers'] if c['treasureRow'] == 93)
    check('row93_first_item_is_unique_31423', row93['pool'][0] == {'item': 31423, 'name': '掠奪戰戈', 'stack': 1, 'unique': True}, row93['pool'][0])

print('%s %d failed' % ('PASS' if not fails else 'FAIL', len(fails)))
sys.exit(1 if fails else 0)
