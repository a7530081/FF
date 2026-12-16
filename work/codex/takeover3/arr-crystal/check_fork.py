"""Read-only source checks for the two routes after 65956. No runtime dispatch."""
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[4] / 'data'


def read(path):
    return json.loads((DATA / path).read_bytes())


def require(condition, label):
    if not condition:
        raise ValueError(label)


def check():
    previous = {65957: [65956], 65958: [65957], 65959: [65956], 65960: [65959], 65961: [65958, 65960]}
    quests = {qid: read(f'story/msq/quests/{qid}.json') for qid in previous}
    for qid, expected in previous.items():
        require([r['id'] for r in quests[qid]['requirements']['previousQuests']] == expected, qid)
    require(quests[65961]['requirements']['previousQuestJoin'] == 1, 'both reports required')
    catalog = read('original-client/quests/playable.json')['quests']
    join, = [q for q in catalog if q['questId'] == 65961]
    require(join['requirements']['previous'] == previous[65961] and
            join['requirements']['previousJoin'] == 'all', 'catalog join')
    slots = [
        (65957, 3, 134, 2005073, 5583562, []),
        (65958, 3, 137, 2005064, 5584487, [5584488]),
        (65959, 4, 153, 2005065, 5607524, [5607525, 5607526, 5607527]),
        (65959, 7, 153, 2005066, 5607529, [5607530, 5607531, 5607534]),
        (65959, 10, 153, 2005067, 5607536, [5607537, 5607538, 5607540, 5607541, 5607542]),
        (65960, 2, 153, 2005068, 5607547, []),
    ]
    objects = {z: read(f'original-client/npcs/{z}.json')['eobjs'] for z in (134, 137, 153)}
    spawns = {z: read(f'original-client/spawns/{z}.json')['separate']['levelSheet'] for z in (137, 153)}
    found = set()
    for qid, seq, zone, obj, instance, rows in slots:
        todo, = [t for t in quests[qid]['objectives']['todos'] if t['completesSeq'] == seq]
        require([t['id'] for t in todo['targets'] if t['kind'] == 'EObj' and t['role'] == 'target'] == [obj], seq)
        marker, = [m for m in objects[zone] if m['instanceId'] == instance]
        require(marker['eobjBaseId'] == obj, instance)
        enemies = [t for t in todo['targets'] if t['kind'] == 'BNpcBase' and t['role'] == 'enemy']
        require([t['layoutInstanceId'] for t in enemies] == rows and todo['qty'] == max(1, len(rows)), seq)
        for target in enemies:
            key = target['layoutInstanceId']
            level, = [s for s in spawns[zone] if s['levelRowId'] == key]
            require(level['bnpcBase']['value'] == target['id'] and key not in found, key)
            found.add(key)
    require(len(found) == 12, 'enemy placements')
    for qid, heads, warnings in [(65957, [5], []), (65958, [], [6, 8]),
                                  (65959, [], [7, 18, 29]), (65960, [3], [])]:
        scenes = {s['scene']: [t['method'] for t in s['steps']]
                  for s in read(f'story/scenes/{qid}.json')['scenes']}
        for head in heads:
            require(scenes[head] == ['return'] and scenes[head+1][0] == 'PlayQuestGimmickReaction', qid)
        for warning in warnings:
            require(scenes[warning] == ['LogMessage', 'return'], warning)
    print('PASS 65957-60: six target objects, 12 distinct enemies. 65961 requires both branches.')
    print('OPEN scene routing, action bindings, spawn triggers and live play.')


if __name__ == '__main__':
    check()
