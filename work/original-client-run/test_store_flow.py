"""Checks for store_flow.py (pure; no sockets, no client). Run: python -B test_store_flow.py
In the lane drop it imports the real packet modules from work/original-client-run (read-only); in the final place they are siblings."""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
for up in (HERE, os.path.join(HERE, '..', '..', '..', '..', 'original-client-run')):   # final place / lane drop
    if os.path.exists(os.path.join(up, 'travel_packets.py')):
        sys.path.append(os.path.abspath(up)); break

import store_flow as sf          # noqa: E402
import event_packets as ep       # noqa: E402
import travel_packets as tp      # noqa: E402

FAILS = []


def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else ' ' + str(info)))
    if not cond:
        FAILS.append(name)


def ct(cmd, p1=0, p2=0, p3=0, p4=0, target=0):
    return struct.pack('<HxxIIIIxxxxQ', cmd, p1, p2, p3, p4, target)


def catalogue():
    for p in (os.path.join(HERE, '..', '..', 'data', 'original-client', 'store', 'catalogue.json'),):
        if os.path.exists(p):
            return json.load(open(p, encoding='utf-8'))
    return None


# switches
check('switches_default_off', all(not sf.enabled(n, {}) for n in sf.SWITCHES))
check('switch_on', sf.enabled('OF_STORE', {'OF_STORE': '1'}))

# 0xF100 decoding
t = sf.decode_trigger(ct(0xF100, 1000123, 0xFF, 7, 0))
check('decode_trigger', t['cmd'] == 0xF100 and t['p1'] == 1000123 and t['p3'] == 7)
check('set_whole', sf.store_entry_of(t) == (1000123, 0))
check('set_piece', sf.store_entry_of(sf.decode_trigger(ct(0xF100, 1000123, 2, 7, 12345))) == (1000123, 12345))
check('single_item', sf.store_entry_of(sf.decode_trigger(ct(0xF100, 12345, 0, 7, 0))) == (12345, 0))
check('nothing_selected', sf.store_entry_of(sf.decode_trigger(ct(0xF100, 0, 0, 7, 0))) == (0, 0))

# session guard and confirm
s = sf.FittingSession()
check('closed_window_ignores_cmd', s.on_buy_press(sf.decode_trigger(ct(0xF100, 5, 0, 1, 0)), 1) == (None, []))
s.opened()
msg, _ = s.on_buy_press(sf.decode_trigger(ct(0xF100, 5, 0, 1, 0)), 1)
check('open_window_buys_one_press', msg['op'] == 'buy' and msg['entry'] == 5 and msg['via'] == 'fitting' and msg['mail'] is False)
now = [100.0]
s2 = sf.FittingSession(confirm=True, mail=True, clock=lambda: now[0]); s2.opened()
m1, _ = s2.on_buy_press(sf.decode_trigger(ct(0xF100, 5, 0, 1, 0)), 1)
now[0] += 3
m2, _ = s2.on_buy_press(sf.decode_trigger(ct(0xF100, 5, 0, 1, 0)), 2)
check('confirm_first_quotes_second_buys', m1['op'] == 'quote' and m2['op'] == 'buy' and m2['mail'] is True)
m3, _ = s2.on_buy_press(sf.decode_trigger(ct(0xF100, 5, 0, 1, 0)), 3); now[0] += 11
m4, _ = s2.on_buy_press(sf.decode_trigger(ct(0xF100, 5, 0, 1, 0)), 4)
check('confirm_expires', m3['op'] == 'quote' and m4['op'] == 'quote')
s2.closed()
check('closed_after', s2.on_buy_press(sf.decode_trigger(ct(0xF100, 5, 0, 1, 0)), 5) == (None, []))

# inn bed flow
sess = sf.FittingSession(); bed = sf.InnBedFlow(0x10001234, sess)
st = bed.start()
d = ep.decode_event_play(st[0].payload)
check('bed_menu_scene0', d['handler'] == 0xB0014 and d['scene'] == 0)
st = bed.on_return(0, [2]); d = ep.decode_event_play(st[0].payload)
check('bed_sleep_scene1', d['scene'] == 1 and d['params'] == [2] and d['flags'] & 0x800)
st = bed.on_return(1, [])
check('bed_fitting_281_then_scene3', [x.name for x in st] == ['FittingDisplayIds', 'EventPlay'] and st[0].opcode == 281 and len(st[0].payload) == 10
      and ep.decode_event_play(st[1].payload)['scene'] == 3 and sess.open)
st = bed.on_return(3, [])
check('bed_awake_scene100_closes_window', ep.decode_event_play(st[0].payload)['scene'] == 100 and not sess.open)
st = bed.on_return(100, [])
check('bed_finish', st[0].name == 'EventFinish' and struct.unpack_from('<I', st[0].payload, 0)[0] == 0xB0014)
bed2 = sf.InnBedFlow(1, sf.FittingSession()); bed2.start()
check('bed_cancel_finishes', bed2.on_return(0, [0])[0].name == 'EventFinish')
o = sf.fitting_open_steps(0x10001234)
check('server_open_has_eventstart', [x.name for x in o] == ['EventStart', 'FittingDisplayIds', 'EventPlay']
      and ep.decode_event_start(o[0].payload)['handler'] == 0xB0014)
sv = sf.FittingSession(); sv.opened(); bed3 = sf.InnBedFlow(1, sv, opened_by_server=True)
check('server_open_scene3_return_finishes', bed3.on_return(3, [])[0].name == 'EventFinish' and not sv.open)
check('display_ids_bytes', sf.display_ids_payload() == bytes([4, 5, 6, 7, 8, 9, 0, 0, 0, 0]))

# store-result -> packets
res = dict(type='store-result', op='buy', accepted=True, bought=[dict(item=6003, qty=1, price=200)],
           changed=[dict(c=0, s=3, item=6003, qty=1, hq=False, cond=30000, primary=True), dict(c=0, s=0, item=36656, qty=800, hq=False, cond=30000, primary=True)])
st = sf.store_result_steps(res)
names = [x.name for x in st]
check('buy_sends_835_per_slot_and_receipt', names.count('UpdateInventorySlot') == 2 and names[-1] == 'SystemLogMessage')
op, pl = st[-1].opcode, st[-1].payload
row, cnt = struct.unpack_from('<IB', pl, 4)
check('receipt_1946_params', row == 1946 and cnt == 4 and list(struct.unpack_from('<4I', pl, 0xc)) == [36656, 200, 6003, 1])
st = sf.store_result_steps(dict(op='buy', accepted=False, reason='not-enough-currency', log=5282))
check('refusal_log_only', len(st) == 1 and struct.unpack_from('<I', st[0].payload, 4)[0] == 5282)
st = sf.store_result_steps(dict(op='quote', accepted=True, bought=[dict(item=1, price=1000)], total=1000))
check('quote_1440', len(st) == 1 and struct.unpack_from('<I', st[0].payload, 4)[0] == 1440)
st = sf.store_result_steps(dict(op='claim', accepted=True, bought=[dict(item=6003, qty=1, price=0)], changed=[dict(c=0, s=3, item=6003, qty=1)]))
check('claim_slot_and_obtained', [x.name for x in st] == ['UpdateInventorySlot', 'SystemLogMessage'])

# unlock packets
def acs_of(step):
    cat, = struct.unpack_from('<H', step.payload, 0)
    return cat, list(struct.unpack_from('<6I', step.payload, 4))


st = sf.unlock_steps(dict(kind='minion', row=12, args=[12, 1], newly=True))
check('minion_acs_271', st[0].opcode == 522 and acs_of(st[0])[0] == 271 and acs_of(st[0])[1][:2] == [12, 1])
st = sf.unlock_steps(dict(kind='mount', row=55, order=40, args=[40, 1, 55], newly=True))
check('mount_acs_903', acs_of(st[0])[0] == 903 and acs_of(st[0])[1][:3] == [40, 1, 55])
st = sf.unlock_steps(dict(kind='orchestrion', row=242, args=[242, 1, 23333], newly=True))
check('orchestrion_acs_919', acs_of(st[0])[0] == 919 and acs_of(st[0])[1][:3] == [242, 1, 23333])
st = sf.unlock_steps(dict(kind='facewear', row=25, args=[2, 1], newly=True))
check('facewear_acs_945', acs_of(st[0])[0] == 945 and acs_of(st[0])[1][:2] == [2, 1])
st = sf.unlock_steps(dict(kind='unlock-link', row=300, args=[300, 1], log=5211, emoteRow=55, newly=True))
check('emote_acs_41_and_log', acs_of(st[0])[0] == 41 and st[1].name == 'SystemLogMessage' and struct.unpack_from('<I', st[1].payload, 4)[0] == 5211)
st = sf.unlock_steps(dict(kind='unlock-link', row=406, args=[406, 1], log=11130, logParams=[191, 295], emoteRow=0, newly=True))
check('two_emote_log_params', struct.unpack_from('<IB', st[1].payload, 4) == (11130, 2) and list(struct.unpack_from('<2I', st[1].payload, 0xc)) == [191, 295])
check('not_newly_nothing', sf.unlock_steps(dict(kind='minion', row=1, args=[1, 1], newly=False)) == [])
check('refusal_1269', struct.unpack_from('<I', sf.item_refusal_steps(dict(accepted=False, log=1269))[0].payload, 4)[0] == 1269)

# minion / glasses
st, row = sf.minion_steps(sf.CT_SUMMON_MINION, 12, [12])
check('summon_ac_270', row == 12 and st[0].opcode == 921 and st[0].src is None and struct.unpack_from('<HxxI', st[0].payload, 0) == (270, 12))
st, row = sf.minion_steps(sf.CT_SUMMON_MINION, 13, [12])
check('summon_not_owned_ignored', st == [] and row is None)
st, row = sf.minion_steps(sf.CT_DESPAWN_MINION, 0, [12])
check('despawn_ac_270_0', row == 0 and struct.unpack_from('<HxxI', st[0].payload, 0) == (270, 0))
st = sf.glasses_steps(0, 25, [2], {25: 2})
check('glasses_ac_944', struct.unpack_from('<HxxII', st[0].payload, 0) == (944, 0, 25))
check('glasses_not_owned', sf.glasses_steps(0, 37, [2], {37: 3}) == [])
check('glasses_off', struct.unpack_from('<HxxII', sf.glasses_steps(0, 0, [], {})[0].payload, 0) == (944, 0, 0))

# PlayerSetup bits
ps = bytes(tp.PLAYER_SETUP_SIZE)
out = sf.patch_player_setup(ps, dict(minions=[1, 9], glassesStyles=[2], unlockLinks=[300], orchestrion=[242], mountOrders=[40]))
check('ps_size_kept', len(out) == len(ps))
check('ps_minion_bits', out[0x60b] == 0b10 and out[0x60b + 1] == 0b10)
check('ps_glasses_bit', out[0x2fd] == 0b100)
check('ps_link_bit', out[0x363 + 300 // 8] == 1 << (300 % 8))
check('ps_orch_bit', out[0x9dd + 242 // 8] == 1 << (242 % 8))
check('ps_mount_bit', tp.ps_mount_unlocked(bytearray(out), 40))
pre = bytearray(ps); pre[0x363] = 0b10010
check('ps_never_clears', sf.patch_player_setup(bytes(pre), dict(unlockLinks=[]))[0x363] == 0b10010)
check('ps_out_of_range_ignored', sf.patch_player_setup(ps, dict(minions=[71 * 8 + 3])) == ps)
check('ps_no_state', sf.patch_player_setup(ps, None) == ps and sf.patch_player_setup(ps, dict(error='x')) == ps)

# chat
check('chat_buy_id', sf.parse_chat('store buy 6003', 9) == dict(type='store-op', ctx=9, op='buy', via='chat', mail=False, entry=6003))
check('chat_buy_name_mail', sf.parse_chat('store buy 寶石獸 mail')['name'] == '寶石獸' and sf.parse_chat('store buy 寶石獸 mail')['mail'])
check('chat_mail', sf.parse_chat('store mail')['op'] == 'claim')
check('chat_balance', sf.parse_chat('store')['type'] == 'store-sync')
check('chat_open', sf.parse_chat('store open') == ('open', None))
check('chat_other', sf.parse_chat('hello') is None and sf.parse_chat('store xyz') is None)

# salon (REF only)
b = sf.BeautySalonFlow(1)
steps, msg = b.on_yield(2, 27, list(range(26)), 4)
check('salon_yield27', msg['op'] == 'customize' and len(msg['customize']) == 26 and steps[0].name == 'EventResume')

gs = sf.load_glasses_styles(os.path.join(HERE, '..', '..', 'data', 'original-client', 'store', 'unlock-items.json'))
check('glasses_style_map', gs.get(25) == 2 and gs.get(1) == 0 and len(gs) >= 480, len(gs))

# catalogue sanity against the drop data (names verbatim are checked by the C# checks)
c = catalogue()
if c is not None:
    check('catalogue_counts', c['counts']['sold'] == 638 and c['counts']['sets'] == 214 and c['counts']['wholeCataloguePrice'] == 163710)   # E21 pricing pass (work/e21/pricing/REPORT.md)
    kinds = {e['unlock']['kind'] for e in c['items'] if e['unlock']}
    check('catalogue_unlock_kinds_have_acs', kinds <= set(sf.ACS_UNLOCK))
    ok = True
    for e in c['items']:
        if e['unlock']:
            u = dict(e['unlock'], newly=True, log=e['unlock'].get('logMessage') or 0)
            if not sf.unlock_steps(u):
                ok = False; print('  no steps for', e['item'], e['name'])
    check('every_sold_unlock_item_produces_packets', ok)

print('%d failed' % len(FAILS))
sys.exit(1 if FAILS else 0)
