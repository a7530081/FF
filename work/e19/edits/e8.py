import sys; sys.path.insert(0, 'D:/Download/remake/work/e19/edits')
from ed import rep
T = 'D:/Download/remake/work/original-client-run/test_e17_flight.py'
rep(T, """    b.r_travel_update({'type': 'travel-update', 'reason': 'combat', 'mounted': 0, 'released': ['ally-1']})
    b.command('travel dismount', 'control')""", """    # (E19 adds AC 930 from the rider when 'mounted' is 0; the side-by-side identity scenario leaves 'mounted' out, checked separately below)
    b.r_travel_update({'type': 'travel-update', 'reason': 'combat', 'released': ['ally-1']})
    b.command('travel dismount', 'control')""")
rep(T, """      [(op, src, payload.hex()) for op, payload, src in fp.alight_steps(b.player, 0x40000001, 0)] and 'a' not in b.pillion_seats)""",
"""      [(op, src, payload.hex()) for op, payload, src in fp.alight_steps(b.player, 0x40000001, 0)] + [(tp.S_ACTOR_CONTROL, b.player, tp.ac_dismount_anim().hex())]
      and 'a' not in b.pillion_seats)""")
T2 = 'D:/Download/remake/work/original-client-run/test_e19_front.py'
rep(T2, """b._e19_trigger(ct(104, 50))
check('CT 104 on the front-held sprint clears it without the rules', b.sprint is None and len(b.link.msgs) == n)""",
"""b._e19_trigger(ct(104, 50))
check('CT 104 on the front-held sprint clears it and still tells the rules (owner session: food came back)', b.sprint is None and b.link.msgs[-1] == {'type': 'status-off', 'statusId': 50})
b.status_lists['p1'] = [{'statusId': 48, 'seconds': 100}, {'statusId': 7, 'seconds': 5}]; b._e19_trigger(ct(104, 48))
check('CT 104 drops the local rules copy at once', [s['statusId'] for s in b.status_lists['p1']] == [7])""")
print('ok')
