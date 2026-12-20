"""Offline bridge regression for the active memo and coral prompts."""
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


def replay(colour, mode):
    out = []
    with patch.dict(os.environ, dict(OF_DUTY='1', OF_DUTY_INTRO='1', OF_DUTY_EOBJ_HANDLER=mode,
                                    OF_DUTY_SASTASHA_GATE='1', OF_DUTY_CORAL_COLOUR=colour), clear=True):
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

        b._duty_client_trigger(struct.pack('<H', e3.TRIGGER_FINISH_ZONING) + bytes(30))
        sas = b.duty_sas
        memo = sas.d['memo'][colour]
        coral = sas.d['coral'][colour]
        def click(base, wrong=False):
            aid, row = b._sas_entity(base)
            out.clear()
            assert b._duty_event(766, struct.pack('<IIII', aid, 0, row['handler'] + int(wrong), 0))
            return [name for name, _, _ in out]

        def answer(choice):
            handler = b.duty_gimmick_talk[1]
            out.clear()
            assert b._duty_event(ep.EVENT_RETURN[0][1], struct.pack('<IHBBII', handler, 1, 0, 1, choice, 0))
            return [name for name, _, _ in out]

        with patch.object(threading, 'Timer') as timer:
            # Live 1797766418: selection CT3 alone was observed, even out of combat.
            # A native layout Talk must resolve uniquely and keep the original target.
            b.zone_finished = True
            assert b._duty_event(506, struct.pack('<II', st.handler, 0))
            assert b._duty_event(ep.EVENT_RETURN[0][1], struct.pack('<IHBB', st.handler, 1, 0, 0) + bytes(8))
            assert st.commenced
            for base in (memo, coral):
                aid, row = b._sas_entity(base)
                b.pos = row['pos']
                if colour == 'blue':
                    b.pos = (74.362, 32.59, -33.388) if base == coral else (321.741, 47.884, -132.012)
                def select(obj):
                    b._e19_trigger(struct.pack('<HHI', b.CT_SET_TARGET, 0, obj) + bytes(24))
                out.clear()
                select(aid)
                assert not out and not getattr(b, 'duty_gimmick_talk', None)
                assert sas.var0 == 0
                target = ep.game_object_id(row['layout'], 1)
                payload = struct.pack('<QII', target, row['handler'], 0)
                b.duty_eobjs[0x4fffffff] = dict(row)
                assert not b._duty_event(766, payload)
                del b.duty_eobjs[0x4fffffff]
                assert not b._duty_event(766, struct.pack('<QII', target, row['handler'] + 1, 0))
                assert b._duty_event(766, payload)
                assert b.duty_gimmick_talk == (target, row['handler'], aid)
                assert struct.unpack_from('<Q', out[0][1])[0] == target
                assert answer(1) == ['EventFinish', 'Conditions']
                select(0)
                assert not b._inspect_duty_target()
                select(aid)
                if mode == 'coral':
                    for flag in ('zoning', 'player_native_dead', 'duty_in_combat', 'duty_intro', 'scene_hold'):
                        setattr(b, flag, True)
                        assert not b._inspect_duty_target()
                        setattr(b, flag, False)
                    saved = b.pos
                    b.pos = (0, 0, 0)
                    assert not b._inspect_duty_target()
                    b.pos = saved
                    row['shown'] = False
                    assert not b._inspect_duty_target()
                    row['shown'] = True
                    out.clear()
                    assert b._inspect_duty_target() and not b._inspect_duty_target()
                    assert [k for k, _, _ in out] == ['EventStart', 'EventPlay']
                    assert answer(1) == ['EventFinish', 'Conditions']
                else:
                    assert not b._inspect_duty_target()
                assert sas.var0 == 0
            for base in (memo, coral):
                row = b._sas_entity(base)[1]
                assert click(base, True) == ['EventFinish', 'Conditions']
                row['shown'] = False
                assert click(base) == ['EventFinish', 'Conditions']
                row['shown'] = True
                assert not getattr(b, 'duty_gimmick_talk', None)
                assert click(base) == ['EventStart', 'EventPlay']
                assert answer(1) == ['EventFinish', 'Conditions']
                assert sas.var0 == 0 and not b.duty_gimmick_talk
            assert click(coral) == ['EventStart', 'EventPlay']
            row['shown'] = False
            assert answer(0) == ['EventFinish', 'Conditions']
            assert not b.duty_gimmick_talk and sas.var0 == 0
            row['shown'] = True
            if mode == 'coral':
                assert b._inspect_duty_target()
            else:
                assert click(coral) == ['EventStart', 'EventPlay']
            assert 'ActorControlTarget' in answer(0)
            count = timer.call_count
            assert answer(0) == [] and count == timer.call_count
            delay, complete = timer.call_args.args
            assert delay == 2 and sas.var0 == 0
            complete()
            out.clear()
            complete()
            assert not out and not b._inspect_duty_target()
            assert sas.var0 == 1 and not b.duty_gimmick_talk
            assert click(coral) == ['EventFinish', 'Conditions']
            assert sas.var0 == 1


if __name__ == '__main__':
    for mode in ('0', 'coral'):
        for colour in ('blue', 'red', 'green'):
            replay(colour, mode)
    print('PASS 6 Sastasha memo and coral bridge cases including rejected and stale interactions')
