"""Offline opening director re-entry. Use --snapshot for the local E28 handoff."""
import argparse
import os
import struct
import sys

from check_login_isolation import FRONT, ROOT, Snapshot


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--snapshot', action='store_true')
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError('checks require assertions')
    if args.snapshot:
        sys.meta_path.insert(0, Snapshot())
    elif not (FRONT / 'test_opening_director.py').exists():
        raise SystemExit('OPEN: opening director not integrated. Use --snapshot on the takeover machine.')
    sys.path.insert(0, str(FRONT))
    for key in list(os.environ):
        if key.startswith('OF_'):
            del os.environ[key]
    import event_flow as flow
    import event_packets as packets
    data = ROOT / 'data/original-client'
    plans = flow.QuestPlans.load(str(data / 'quests/playable.json'))

    def scenes(step):
        return [packets.decode_event_play(payload)['scene'] for n, _, payload in step.packets if n == 'EventPlay']

    def ended(step, city):
        assert [n for n, _, _ in step.packets] == ['EventFinish']
        assert step.packets[0][2][8:12] == struct.pack('<I', city)
        assert not step.rules

    for handler, city in [(0x130001, 181), (0x130002, 183), (0x130003, 182)]:
        table = flow.NpcTable.load(str(data / 'npcs' / f'{city}.json'))
        request = struct.pack('<II', handler, 0)

        def connect(seen):
            mirror = flow.QuestMirror()
            mirror.apply_sync(dict(active=[], completed=[], openingSeen=seen))
            engine = flow.EventFlow(table, plans, mirror, {})
            engine.player_id = 0x10000002
            return engine

        os.environ['OF_OPENING_ENTER'] = 'auto'
        engine = connect([])
        for _ in range(2):
            assert scenes(engine.on_client(506, request)) == [0]
            assert engine.using_cutscene_hold()
            ended(engine.on_scene_return(handler, 0, 0x39, []), city)
            assert not engine.open and not engine.opening_played and not engine.using_cutscene_hold()
        assert scenes(engine.on_client(506, request)) == [0]
        transition = engine.on_scene_return(handler, 0, 0, [])
        assert scenes(transition) == [1]
        mark, = transition.rules
        assert (mark['op'], mark['opening']) == ('seen', handler)
        ended(engine.on_scene_return(handler, 1, 0, []), city)
        assert not engine.open and not engine.using_cutscene_hold()
        for repeat in (engine, connect([handler])):
            again = repeat.on_client(506, request)
            assert scenes(again) == [40] and not again.rules
            play, = [p for n, _, p in again.packets if n == 'EventPlay']
            assert packets.decode_event_play(play)['params'] == [1]
            ended(repeat.on_scene_return(handler, 40, 0, []), city)
            assert not repeat.open
        assert scenes(connect([]).on_client(506, request)) == [0]
        print('PASS', city, 'two cancellations, retry, same connection, simulated seen, fresh character')


if __name__ == '__main__':
    main()
