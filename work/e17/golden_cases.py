# E17: the default-path cases whose bytes must not change (shared by make_golden.py and test_e17_flight.py).
import argparse, struct, threading


class _Conn:
    actor = 0x10000005
    def __init__(self): self.sent = []
    def ipc(self, name, payload, opcode=None, src=None): self.sent.append([name, opcode, None if src is None else src, payload.hex()])


class _Link:
    def __init__(self): self.msgs = []; self.conn = None
    def send(self, **m): self.msgs.append(m)


def bridge(bf, flow):
    b = object.__new__(bf.BridgeConn)
    b.c = _Conn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
    b.link = _Link(); b.link.conn = b; b.a = argparse.Namespace(char_class=7, territory=140, weather=2)
    b.inv_pending = {}; b.inv_alloc = flow.CtxAllocator(); b.evflow = None
    b.in_world = True; b.zoning = False; b.actors = {}; b.party_ids = []; b.player = 0x10000005
    return b


def chara():
    return dict(name='Test Name', content_id=0x0040000000000001, actor_id=0x10000005, world_id=99, class_id=7, exp_index=11, level=15,
                race=1, tribe=1, gender=0, customize=bytes(26), hp=500, mp=10000, pos=(1.0, 2.0, 3.0), rot=0.5, gear=True,
                tutorial_seen=1, howto_seen=0, unlock_links=(1, 4))


def collect(zc, bf, tfl, ep, flow):
    out = {}
    out['player_setup'] = zc.p_player_setup(chara()).hex()
    out['initzone_login_140'] = zc.p_init_zone(140, 2, (1.0, 2.0, 3.0), 0, flags=zc.INITZONE_FLAG_LOGIN).hex()
    out['initzone_zone_141'] = zc.p_init_zone(141, 2, (4.0, 5.0, 6.0), 0).hex()
    out['quest_complete_list'] = ep.quest_complete_list([65564, 65621, 66060 - 1])[1].hex()
    for b0 in (None, 0, 0x80, 0x06):
        b = bridge(bf, flow)
        b._conditions_release('golden', byte0=b0)
        out['cond792_%s' % b0] = b.c.sent
    # E14 seat / alight / dismount through r_travel_result (the default boarding)
    b = bridge(bf, flow); b.actors = {'ally-1': {'id': 0x40000001}, 'ally-2': {'id': 0x40000002}}; b.party_ids = ['ally-1', 'ally-2']
    b.command('travel seat', 'control'); m = b.link.msgs[-1]
    b.r_travel_result({'type': 'travel-result', 'ctx': m['ctx'], 'op': 'seat', 'accepted': True, 'passengers': {'ally-1': 1}, 'companionMounts': {'ally-2': 151}, 'mounted': 151})
    out['seat_steps'] = b.c.sent; b.c.sent = []
    b.command('travel dismount', 'control'); m = b.link.msgs[-1]
    b.r_travel_result({'type': 'travel-result', 'ctx': m['ctx'], 'op': 'dismount', 'accepted': True, 'released': ['ally-1', 'ally-2']})
    out['dismount_steps'] = b.c.sent; b.c.sent = []
    b.command('travel mount 151', 'control'); m = b.link.msgs[-1]
    b.r_travel_result({'type': 'travel-result', 'ctx': m['ctx'], 'op': 'mount', 'accepted': True, 'mounted': 151})
    out['mount_steps'] = b.c.sent; out['mount_msgs'] = len(b.link.msgs)
    # client 599 / 220 / CT 616 on the default path: no packet to the client
    b = bridge(bf, flow); b.on_client_ipc_e17 = None
    for op, p in ((599, struct.pack('<f3f3f4x', 1.0, 1, 2, 3, 4, 5, 6)), (220, struct.pack('<5I3f', 0x25f, 0x8000, 1, 0, 0, 1.0, 2.0, 3.0))):
        try:
            bf.BridgeConn._e17_client(b, op, p) if hasattr(bf.BridgeConn, '_e17_client') else None
        except Exception as e:      # pragma: no cover
            b.logs.append('error %r' % e)
    out['dive_ops_default_sent'] = b.c.sent
    return out
