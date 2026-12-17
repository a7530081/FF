"""Offline identity audit. No saves. Without --emit this only verifies committed data."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
MSQ = ROOT / 'data/story/msq'
SOURCE = ROOT / 'data/original-client/travel/flight.json'
LEGACY = ROOT / 'config/travel/flight.json'
INDEX = HERE / 'main.json'


def require(ok, name):
    if not ok:
        raise ValueError(name)


def distinct_keys(entries):
    result = {}
    for key, value in entries:
        require(key not in result, 'duplicate key')
        result[key] = value
    return result


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=distinct_keys)


def integer(value, minimum=1):
    require(type(value) is int and minimum <= value <= 2**31 - 1, 'invalid integer')
    return value


def add(seen, key, name):
    require(key not in seen, 'duplicate ' + name)
    seen.add(key)


def quest_index(entries, get_quest):
    main, rewards = {}, {}
    for entry in entries:
        q = integer(entry['id'])
        require(q not in main, 'duplicate MSQ id')
        row = get_quest(q)
        ex = integer(row['expansion']['id'], 0)
        require(integer(row['id']) == q and row['expansion']['name'] == entry['expansion'], 'MSQ identity')
        main[q] = ex
        reward = row['rewards'].get('otherReward')
        if reward is not None and integer(reward['id'], 0) == 2:
            require(ex in range(1, 6) and reward['name'] == '風脈泉', 'otherReward identity')
            rewards[q] = ex
    return main, rewards


def expansion_sets(sheet, legacy, main, rewards):
    require(integer(sheet['schema']) == 1 and sheet['kind'] == 'flight-unlock', 'sheet version')
    arr = integer(sheet['arrFlight']['sharedCompFlgSet'])
    require(arr == 19, 'ARR set')
    groups = {}
    for group in legacy['groups']:
        gid = integer(group['id'])
        require(gid not in groups, 'duplicate field group')
        groups[gid] = group
    sets, territories, rows, quests = set(), set(), set(), set()
    routes, field_count = [], 0
    for group in sheet['compFlgSets']:
        gid = integer(group['compFlgSetRow'])
        ex = integer(group['exVersion'], 0)
        territory = integer(group['territory'])
        add(sets, gid, 'group')
        add(territories, territory, 'territory')
        require((gid == arr) == (ex == 0) and ex <= 5, 'group expansion')
        source = groups[gid]
        locations = [(integer(t['id']), integer(t['exVersion'], 0)) for t in source['territories']]
        require((territory, ex) in locations and (ex == 0 or len(locations) == 1), 'territory mismatch')
        currents = {}
        for item in source['currents']:
            key = integer(item['id'])
            require(key not in currents, 'duplicate field id')
            currents[key] = item
        for current in group['currents']:
            key = integer(current['aetherCurrentRow'])
            q = integer(current['quest'], 0)
            add(rows, key, 'current')
            item = currents.pop(key)
            require(integer(item.get('questId', 0), 0) == q, 'current reward mismatch')
            if q == 0:
                integer(item['eObjId'])
                integer(item['levelId'])
                position = item['position']
                require(ex > 0 and isinstance(position, list) and len(position) == 3 and
                        all(type(v) in (int, float) and math.isfinite(v) for v in position), 'field placement')
                field_count += 1
            else:
                add(quests, q, 'quest')
                if q in main and ex != 0:
                    require(rewards.get(q) == ex, 'non-current MSQ in expansion')
                    routes.append(dict(quest=q, territory=territory, exVersion=ex,
                                       compFlgSetRow=gid, aetherCurrentRow=key))
        require(not currents, 'missing current')
    require(sets == set(groups) and len(sets) == integer(sheet['counts']['compFlgSets']) == 31, 'sets')
    require(len(rows) == integer(sheet['counts']['currents']) == 303 and field_count == 152, 'rows')
    require({r['quest'] for r in routes} == set(rewards), 'orphan MSQ current')
    require(len({r['territory'] for r in routes}) == 30, 'expansion coverage')
    return sorted(routes, key=lambda r: r['quest'])


def build():
    main, rewards = quest_index(read(MSQ / 'chain.json')['quests'], lambda q: read(MSQ / 'quests' / f'{q}.json'))
    require(Counter(main.values()) == {0: 298, 1: 138, 2: 162, 3: 157, 4: 155, 5: 125}, 'MSQ coverage')
    require(Counter(rewards.values()) == {1: 10, 2: 6, 3: 6, 4: 6, 5: 6}, 'reward coverage')
    source_bytes = SOURCE.read_bytes().replace(b'\r\n', b'\n')
    routes = expansion_sets(json.loads(source_bytes, object_pairs_hook=distinct_keys), read(LEGACY), main, rewards)
    index = dict(schema='flight-progress/1', sourceSha256=hashlib.sha256(source_bytes).hexdigest(), routes=routes)
    return (json.dumps(index, sort_keys=True, indent=1) + '\n').encode()


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--emit', action='store_true', help='Create main.json once, never overwrite it')
    args = parser.parse_args()
    result = build()
    if args.emit:
        with INDEX.open('xb') as stream:
            stream.write(result)
    require(INDEX.read_bytes().replace(b'\r\n', b'\n') == result, 'main.json stale')
    print('OK 737 expansion MSQs, 34 rewards, 116 other quests, 152 field identities, 30 territories')
    print('Manifest SHA256', hashlib.sha256(result).hexdigest())


if __name__ == '__main__':
    run()
