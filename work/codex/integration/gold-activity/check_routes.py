"""Exercise production NPC placement, talk and return handling without client, packets on the wire or sockets."""
from pathlib import Path
import json
import os
import sys

ROOT = Path(__file__).resolve().parents[4]
DATA = ROOT / 'data/original-client'
FRONT = ROOT / 'work/original-client-run'
for key in list(os.environ):
    if key.startswith('OF_'):
        del os.environ[key]
sys.path.insert(0, str(FRONT))
import event_flow as flow
import local_services

flags = ('OF_CITY_FLIGHT', 'OF_SAUCER', 'OF_SAUCER_TRAVEL', 'OF_EXPANSION_TERRAIN')
confirm = 'OF_CITY_FLIGHT_CONFIRM'
enabled = {key: '1' for key in (*flags, confirm)}
manifest = json.loads((Path(__file__).parent / 'routes.json').read_text(encoding='utf-8'))
routes = {r['row']: r for r in manifest['routes']}
checks = 0


def check(condition, description):
    global checks
    if not condition:
        raise RuntimeError(description)
    checks += 1


def transport(area, completed=True):
    path = flow.NpcTable.runtime_path(DATA, area)
    table = flow.NpcTable.load(path)
    check(table.territory == area, 'exact runtime map')
    mirror = flow.QuestMirror()
    if completed:
        mirror.completed = {65970}
    return flow.EventFlow(table, flow.QuestPlans({'quests': []}), mirror)


def dialogue(engine, desk, *, target=None, scene=0, answer=None, status=0, expect='commit', before=None):
    row, site = desk['row'], desk['instance']
    if target is None:
        target = site | 1 << 32
    first = engine.on_talk(target, row)
    check(not first.rules, f'{row} no travel before answer')
    check((row in engine.open) == (expect != 'closed'), f'{row} prompt {expect}: {first.notes}')
    if before:
        before()
    last = engine.on_scene_return(row, scene, status, [1] if answer is None else answer)
    replay = engine.on_scene_return(row, 0, 0, [1])
    expected = [] if expect in ('cancel', 'closed') else [
        dict(type='city-flight', row=row, instance=site, commit=expect == 'commit')]
    check(last.rules == expected and not replay.rules, f'{row} confirmation: {last.notes} {last.rules}')
    names = [p[0] for step in (first, last, replay) for p in step.packets]
    check(names.count('EventStart') == names.count('EventFinish') == 1 and not engine.open, 'one finish')


def verify():
    for area in (144, 388, 250, 339, 340, 341):
        check(flow.NpcTable.runtime_path(DATA, area) is None, 'default off')
        check(bool(flow.NpcTable.runtime_path(DATA, area, env=enabled)) == (area in (144, 388)), 'restricted activation')
    for key in flags:
        check(not flow._saucer_desks(dict(enabled, **{key: '0'})), f'{key} required')
    for key, value in (('OF_NO_TRAVEL', '1'), ('OF_TRAVEL', '0'), ('OF_EVENTS', '0')):
        check(not flow._saucer_desks(dict(enabled, **{key: value})), f'{key} veto')
    table388 = flow.NpcTable.load(DATA / 'npcs/388.json')
    check(5584191 not in table388.by_instance, 'keeper disabled by default')
    os.environ['OF_LOCAL_SERVICES'] = 'systems'
    local_services.apply(os.environ)
    check(not flow._saucer_desks(os.environ), 'systems alone should not open travel')
    os.environ.update(enabled)
    local_services.apply(os.environ)
    hub = transport(388)
    keeper = hub.table.by_instance[5584191]
    check(keeper in hub.table.visible(hub.mirror) and keeper == manifest['keeper'], 'reviewed return keeper')
    check(len(hub.table.npcs) == len(table388.npcs)+1, 'only one keeper')
    for desk in routes.values():
        row, area = desk['row'], desk['territory']
        engine = transport(area)
        dialogue(engine, desk)
        dialogue(engine, desk, target=desk['base'] | 1 << 32, expect='closed')
        dialogue(engine, desk, target=desk['instance']+41 | 1 << 32, expect='closed')
        for answer in ([], [0], [1, 0], [True], [2]):
            dialogue(engine, desk, answer=answer, expect='cancel')
        dialogue(engine, desk, scene=2, expect='cancel')
        dialogue(engine, desk, status=53, expect='cancel')
        os.environ[confirm] = '0'
        dialogue(engine, desk, before=lambda: os.environ.update(enabled), expect='probe')
        dialogue(engine, desk, before=lambda: os.environ.update({confirm: '0'}), expect='probe')
        os.environ.update(enabled)
        dialogue(engine, desk, before=lambda: os.environ.update({'OF_SAUCER_TRAVEL': '0'}), expect='cancel')
        dialogue(engine, desk, expect='closed')
        os.environ.update(enabled)
        locked = transport(area, False)
        gate = desk['required'] or desk['dest'] == 388
        dialogue(locked, desk, expect='closed' if gate else 'commit')
        if gate:
            dialogue(engine, desk, before=engine.mirror.completed.clear, expect='cancel')
        engine = transport(area)
        engine.table.spawned[0x41000001] = ('npc', engine.table.by_instance[desk['instance']])
        dialogue(engine, desk, target=0x41000001)
        engine.table.by_instance[desk['instance']]['enpcBaseId'] = 0
        dialogue(engine, desk, expect='closed')
    for zone, site, row in ((130,4077455,131101),(132,1141020,131103),(128,4081477,131105)):
        for number in (row,row+1):
            engine = transport(zone)
            desk = dict(row=number, instance=site)
            dialogue(engine, desk, expect='closed')
            engine.mirror.completed = {66043}
            dialogue(engine, desk)
            os.environ['OF_SAUCER_TRAVEL'] = '0'
            dialogue(engine, desk)
            os.environ.update(enabled)
    print(f'{checks} checks: 8 saucer desks, 6 original city desks, no real client')


if __name__ == '__main__':
    verify()
