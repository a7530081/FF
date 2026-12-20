"""Chapter travel frontend contracts. Offline, no player state, no listeners."""
import os
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e27_teleport_wire as travel
from test_attune_cast import START, reply, codes
from test_sastasha_quest import flow, scenes


def check():
    with patch.dict(os.environ, {}, clear=True):
        base = travel.load_aetherytes()
        assert len(base) == 68
    with patch.dict(os.environ, dict(OF_ATTUNE_CAST='ac', OF_EXPANSION_TERRAIN='1',
                                     OF_MSQ_BATCH='1', OF_SCENES_NEW='1'), clear=True):
        all_rows = travel.load_aetherytes()
        rows = travel.chapter_rows()
        assert set(rows).isdisjoint(base) and len(rows) == 141
        assert {70, 80, 81, 82, 140, 141, 161} <= rows.keys()
        assert not {88, 91, 92}.intersection(rows)
        assert travel.aethernet_precheck(all_rows, {70, 83}, 418, 70, 83) == (True, None)
        assert travel.aethernet_precheck(all_rows, {83, 70}, 419, 83, 70) == (True, None)
        assert travel.aethernet_precheck(all_rows, {70, 90}, 418, 70, 90) == (False, 'not-same-network')
        assert rows[204]['arrival']['levelId'] == 10566195
        assert all(all_rows[k] == v for k, v in base.items())
        assert sum(bool(r['teleportListed']) for r in rows.values()) == 80
        for zone in sorted({r['territory'] for r in rows.values()}):
            f = flow(zone, done=(), level=100)
            for aid, row in rows.items():
                if row['territory'] != zone:
                    continue
                crystal, = row['crystal']
                target, handler = (1 << 32) | crystal['instanceId'], 0x50000 | aid
                assert travel.chapter_instance(f.table, target + 1, aid) is None
                f.attune_position = tuple(crystal['position'])
                with patch('time.monotonic', return_value=START):
                    step = f.on_talk(target, handler)
                assert codes(step) == [721, 921] and not step.rules, (aid, step.notes)
                assert not f.attune_tick(START + 4.99, f.attune_position).rules
                request, = f.attune_tick(START + 5.1, f.attune_position).rules
                assert request['id'] == aid and request['instance'] == crystal['instanceId']
                assert request['op'] == 'attune' and request['type'] == 'aetheryte-op'
                applied = reply(f, request)
                assert aid in f.mirror.attuned and codes(applied)[0] == 522
                assert (484 in codes(applied)) == row['teleportListed']
                assert scenes(applied) == [0] and not applied.rules
                f.on_scene_return(handler, 0, 0, [0, 0])
                assert not f.open
                # Repeat visits use the menu directly.
                again = f.on_talk(target, handler)
                assert scenes(again) == [0] and not again.rules
                f.on_scene_return(handler, 0, 0, [0, 0])
                assert not f.open
        print("Chapter placements, cast, persistence in mirror and repeat menu:", len(rows))


if __name__ == '__main__':
    check()
