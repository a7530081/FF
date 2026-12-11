# E17: derive data/original-client/travel/flight-e17.json from the lane-flight sheet extracts (work/lane-flight/mounts.json,
# territories-flight.json; both built by work/lane-flight/build_data.py from the local TC 7.3 sheets, hashes kept there).
# Used ONLY when OF_FLIGHT / OF_PILLION / OF_DIVE are set (front flight_front.py and the .NET TravelCatalog flight overrides).
# Run: work/original-client-study/venv/Scripts/python.exe -I -B work/e17/build_flight_data.py
import hashlib, json, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
LF = os.path.join(ROOT, 'work', 'lane-flight')
OUT = os.path.join(ROOT, 'data', 'original-client', 'travel', 'flight-e17.json')


def load(name):
    p = os.path.join(LF, name)
    raw = open(p, 'rb').read()
    return json.loads(raw.decode('utf-8')), {'file': 'work/lane-flight/' + name, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


m, ms = load('mounts.json')
t, ts = load('territories-flight.json')
mounts = {}
quest_names = {}
for r in m['mounts']:
    if not r['usable'] or not (r['canFly'] or r['extraSeats']):
        continue
    q = r['flyingConditionQuest']
    mounts[str(r['id'])] = {'canFly': bool(r['canFly']), 'extraSeats': int(r['extraSeats']), 'flyQuest': q, 'flyingCondition': r['flyingCondition'],
                            'flyIgnoresZoneFlag': bool(r['flyIgnoresZoneFlag'])}
    if q:
        quest_names[str(q)] = r['flyingConditionQuestName']
sets = {}
for k, v in t['compFlgSets'].items():
    sets[k] = {'owner': v['territory'], 'currents': v['currents'],
               'territories': sorted(x['territory'] for x in t['territories'] if x['aetherCurrentCompFlgSet'] == int(k) and x['flightAllowedOriginal'])}
doc = {
    'schema': 'e17 flight v1',
    'status': 'DATA ONLY; engineering check; nothing here was run in the client',
    'sources': [ms, ts],
    'notes': [
        'mounts: usable Mount rows that fly (canFly, exe-read Mount+0x44 FlyingCondition != 0, MEASURED-STATIC) or have extra seats (Mount+0x51 ExtraSeats).',
        'sets: AetherCurrentCompFlgSet rows; territories = TerritoryType rows naming that set (flightAllowedOriginal is INFERRED).',
        'milestones: implementation_choice (E17 adaptation): flight opens for a whole set when the quest is complete instead of per aether current. '
        'Only set 19 (all ARR fields, one current) has a sheet-linked quest: MountFlyingCondition row 2 = quest 66060. Other sets: no verified '
        'milestone yet (gap); they open only through ClientTravelState.FlightZones (unlock-flight).',
    ],
    'mounts': mounts,
    'flyQuestNames': quest_names,
    'sets': sets,
    'milestones': {'19': {'quest': 66060, 'questName': quest_names.get('66060'), 'source': 'MountFlyingCondition row 2 (work/lane-flight/mounts.json)'}},
}
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(doc, f, ensure_ascii=False, indent=1)
print('mounts', len(mounts), 'sets', len(sets), 'fly quests', quest_names)
