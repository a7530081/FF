"""Offline route selection and server-message contract. No game, live bridge, or character state."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(root / 'work/original-client-run'))
import e27_housing_front as gate


def read(name):
    return json.loads((root / 'data/original-client' / name).read_bytes())


def single(rows, key, value):
    result, = (row for row in rows if row[key] == value)
    return result


def main():
    assert __debug__
    row = 131160
    source = read('npcs/129.json')
    assert source['territory'] == 129 and source['bg'] == 's1t2'
    npc = single(source['npcs'], 'instanceId', 2470161)
    assert npc['enpcBaseId'] == 1000868 and npc['spawn']['policy'] == 'standing'
    handler = single(npc['handlers'], 'handlerId', row)
    route = single(read('travel/warps.json')['warps'], 'warpRow', row)
    owner, = route['holders']
    placement, = owner['placements']
    assert gate.WARD_WARPS[row] == (npc['enpcBaseId'], npc['name'], source['territory'], 339)
    assert owner['sourceKind'] == 'ENpc' and owner['sourceId'] == npc['enpcBaseId']
    assert owner['territory'] == 129 and owner['completeParam'] == 1
    assert placement['instanceId'] == npc['instanceId'] and not placement['festival']
    assert len(npc['position']) == len(placement['position']) == 3
    assert all(abs(a-b) < .001 for a, b in zip(npc['position'], placement['position']))
    assert handler['kind'] == 'Warp' and handler['subtype'] == owner['subtype'] == 'warp'
    assert handler['destTerritory'] == route['destTerritory'] == 339
    assert handler['destPopRange'] == route['popRange'] == owner['destPopRangeId'] == 4664433
    cond = handler['condition']
    assert cond['row'] == route['warpCondition'] == 25 and route['warpLogic'] == 1
    for k, want in [('gil', 0), ('classLevel', 0), ('requiredQuests', [66750])]:
        assert cond[k] == owner[k] == want
    assert not gate.on({}) and gate.on({'OF_HOUSING': '1'})
    assert gate.classify(129, row)[0] == row and gate.classify(128, row)[0] is None
    for paid in (131109, 131111):
        assert gate.classify(129, paid)[0] is None
    target = (1 << 32) | placement['instanceId']
    assert gate.matches_holder(row, target)
    for wrong in (target + 1, npc['instanceId'], (1 << 32) | npc['enpcBaseId'], target | (1 << 48)):
        assert not gate.matches_holder(row, wrong)
    for other in (131148, 131149, 131150, 131162, 131395):
        assert gate.matches_holder(other, 1)
    request = gate.message(target, row, row)
    assert request == dict(type='housing-warp', warpRow=row, handler=row, target=4297437457, targetType=1)
    print(json.dumps(request, separators=(',', ':')))


if __name__ == '__main__':
    main()
