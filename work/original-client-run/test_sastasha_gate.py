"""Offline regression: the Sastasha intro and FinishZoning may arrive in either order."""
import os
import struct
import sys
import threading
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bridge_front as bf
import duty_director as dd
import e3_exp as e3
import event_packets as ep


def replay(early, enabled, colour):
    out = []
    with patch.dict(os.environ, dict(OF_DUTY='1', OF_DUTY_INTRO='1', OF_DUTY_EOBJ_HANDLER='coral',
                                    OF_DUTY_SASTASHA_GATE=str(int(enabled)), OF_DUTY_CORAL_COLOUR=colour), clear=True):
        b = object.__new__(bf.BridgeConn)
        b.lock = threading.RLock()
        b.player = 0x10000005
        b.c = SimpleNamespace(actor=b.player, ipc=lambda name, payload, opcode=None, src=None:
                              out.append((name, bytes(payload), src)))
        b.link = None
        b.a = SimpleNamespace(territory=1036, char_class=7)
        b.L = lambda message: None
        b.in_world, b.zoning = True, False
        b.free, b.next_id = list(range(1, 200)), 0x40000100
        b.actors, b.party_ids = {}, []
        b.evflow = None
        b._director_later = lambda *args: None  # no timers
        st = b.duty_director = dd.DirectorState(4, territory=1036)
        b._dsend(st.init(), 'initialization')
        finish = struct.pack('<H', e3.TRIGGER_FINISH_ZONING) + bytes(30)
        if not early:
            b._duty_client_trigger(finish)
            if enabled:
                assert b._sas_entity(2000182)[1]['shown'], 'entrance released before commence'
        assert b._duty_event(506, struct.pack('<II', st.handler, 0))
        assert b._duty_event(ep.EVENT_RETURN[0][1], struct.pack('<IHBB', st.handler, 1, 0, 0) + bytes(8))
        assert st.commenced
        b._duty_client_trigger(finish)
        b._duty_client_trigger(finish)
        sas = b.duty_sas
        assert sas.var0 == 0 and not sas.flags
        visible = {e['base'] for e in b.duty_eobjs.values() if e['shown']}
        assert visible.intersection(sas.d['memo'].values()) == {sas.d['memo'][colour]}
        assert visible.issuperset(sas.d['coral'].values())
        starts = [i for i, (n, p, _) in enumerate(out) if n == 'ActorControlSelf'
                  and struct.unpack_from('<HxxII', p) == (109, st.handler, 0x40000001)]
        spawns = [i for i, (n, p, _) in enumerate(out) if n == 'ObjectSpawn' and struct.unpack_from('<I', p, 4)[0] == 2000182]
        assert len(starts) == 1 and len(spawns) == int(enabled)
        if enabled:
            aid, gate = b._sas_entity(2000182)
            hides = [i for i, (n, p, src) in enumerate(out) if n == 'ActorControl' and src == aid
                     and struct.unpack_from('<HxxI', p) == (106, 7)]
            assert not gate['shown'] and len(hides) == 1, (early, colour, starts, spawns, hides)
            assert hides[0] > max(starts[0], spawns[0])
            assert (starts[0] < spawns[0]) == early


if __name__ == '__main__':
    for early in (False, True):
        for enabled in (False, True):
            for colour in ('blue', 'red', 'green'):
                replay(early, enabled, colour)
    print('PASS Sastasha entrance: 12 intro/zone order, gate and memo combinations')
