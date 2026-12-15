"""E26-opening engineering checks for the front side of the opening territories 181 / 182 / 183 (switch OF_OPENING=1, default off).
No sockets, no client, no rules host. Run: python -B test_opening.py (the suite runner does). Nothing here proves the client accepts
an InitZone for these territories; see work/e26/opening-live-steps.md for what the owner has to look at.

Covered: the data file is what its generator writes; switch off = zone_chara and the select message are exactly what they were; switch on
= only a record without a career names its opening territory; the files the front needs for 181 / 182 / 183 exist (NPC placements with
the quest NPCs, TerritoryType rows, map ids, weather); which first / second quests the front offers there today."""
import importlib.util
import json
import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
DATA = os.path.join(ROOT, 'data', 'original-client')
os.environ.pop('OF_OPENING', None)
os.environ.pop('OF_STARTER_APPEARANCE', None)

import chara_lobby as cl          # noqa: E402
import event_flow as F            # noqa: E402
import scene_flow as SF           # noqa: E402
import weather_front as wf        # noqa: E402
import zone_c                     # noqa: E402
import bridge_front as bf         # noqa: E402

R = []


def check(name, ok, info=''):
    R.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(info)) if info and not ok else ''))


def switch(on):
    if on:
        os.environ['OF_OPENING'] = '1'
    else:
        os.environ.pop('OF_OPENING', None)


OPENING = json.load(open(cl.OPENING_DATA, encoding='utf-8'))
TOWNS = {t['city']: t for t in OPENING['towns']}
PLAYABLE = {q['questId']: q for q in json.load(open(os.path.join(DATA, 'quests', 'playable.json'), encoding='utf-8'))['quests']}
DEFS = {q['questId']: q for q in json.load(open(os.path.join(DATA, 'quests', 'definitions-e25d.json'), encoding='utf-8'))['quests']}
CITY_OF = {t['openingTerritory']: t['cityTerritory'] for t in OPENING['towns']}

# ---------------------------------------------------------------------------------------------- data file
spec = importlib.util.spec_from_file_location('build_opening_territories', os.path.join(ROOT, 'tools', 'original-client', 'opening', 'build_opening_territories.py'))
gen = importlib.util.module_from_spec(spec); spec.loader.exec_module(gen)
check('opening/territories.json is exactly what tools/original-client/opening/build_opening_territories.py writes', gen.build() == OPENING)
check('three towns: uldah 182->130 (w1t1), gridania 183->132 (f1t1), limsa 181->128 (s1t1)',
      {c: (t['openingTerritory'], t['cityTerritory'], t['bg']) for c, t in TOWNS.items()} ==
      {'uldah': (182, 130, 'w1t1'), 'gridania': (183, 132, 'f1t1'), 'limsa': (181, 128, 's1t1')}, TOWNS.keys())
check('every start point names its Level row, define and label (INFERRED), and stands within 15 m of the first-quest NPC',
      all(t['start']['define'] == 'POS_SEQ_1_CLOSED_RETURN_1' and t['start']['levelRow'] > 0 and 'INFERRED' in t['start']['label']
          and ((t['start']['position'][0] - t['start']['offerNpc']['position'][0]) ** 2 + (t['start']['position'][2] - t['start']['offerNpc']['position'][2]) ** 2) ** 0.5 < 15
          for t in TOWNS.values()))
check('first-quest NPC names verbatim (維蒙德 / 貝爾特南 / 利斯弗洛) and first quests 66130 / 65575 / 65643',
      [(TOWNS[c]['start']['offerNpc']['name'], TOWNS[c]['firstQuest']) for c in ('uldah', 'gridania', 'limsa')] ==
      [('維蒙德', 66130), ('貝爾特南', 65575), ('利斯弗洛', 65643)], [(t['start']['offerNpc'], t['firstQuest']) for t in TOWNS.values()])

# ---------------------------------------------------------------------------------------------- lobby: zone_chara / select message
tc = cl.load_tc()


def view(class_job, exists):
    rec = dict(name='Opening Tester', worldId=4033, race=1, tribe=2, gender=1, customize=[1] * 26, voice=1, guardian=1, birthMonth=1, birthDay=1,
               careerCharacterId='oc-opening-test')
    cls = tc['startingClasses'][str(class_job)]
    return dict(rec=rec, content_id=0x40000000000009, actor_id=0x10000009, class_job=class_job, exp_index=cls['expArrayIndex'], level=1, territory=130,
                start=cl.start_point(tc, class_job), look=cl.starter_look(tc, class_job, 1, 1), career_exists=exists, job_abbr=cls['abbreviation'],
                weapon_item=cls['weapon']['itemRow'])


switch(False)
base = {k: cl.zone_chara(view(k, False)) for k in (1, 2, 3, 4, 5, 6, 7, 26)}
check('switch off: zone_chara has no opening key for any starting class and keeps the city start (130 / 132 / 129)',
      all('opening_territory' not in z for z in base.values()) and [base[k]['start_territory'] for k in (1, 2, 7, 4, 5, 6, 3, 26)] == [130] * 3 + [132] * 3 + [129] * 2,
      {k: z.get('opening_territory') for k, z in base.items()})
check('switch off: opening_territory() is None even for a start point that has one', cl.opening_territory(cl.start_point(tc, 7)) is None and not cl.opening_on())
switch(True)
on_new = {k: cl.zone_chara(view(k, False)) for k in (1, 2, 3, 4, 5, 6, 7, 26)}
on_old = {k: cl.zone_chara(view(k, True)) for k in (1, 2, 3, 4, 5, 6, 7, 26)}
check('switch on: a record WITHOUT a career names its opening territory (GLA/PGL/THM 182, LNC/ARC/CNJ 183, MRD/ACN 181)',
      [on_new[k].get('opening_territory') for k in (1, 2, 7, 4, 5, 6, 3, 26)] == [182] * 3 + [183] * 3 + [181] * 2, {k: z.get('opening_territory') for k, z in on_new.items()})
check('switch on: every other field of zone_chara is unchanged (start_territory / start_pos still the city)',
      all({k2: v2 for k2, v2 in on_new[k].items() if k2 != 'opening_territory'} == base[k] for k in base))
check('switch on: a record WITH a career is exactly as with the switch off', on_old == base)
check('switch on: a missing data file means no opening start', cl.opening_territory(cl.start_point(tc, 7), path=os.path.join(HERE, 'no-such-file.json')) is None)


class FakeLink:
    def __init__(self):
        self.sent = []

    def select(self, timeout=90, **m):
        self.sent.append(m)
        return dict(territory=m.get('openingTerritory') or m['startTerritory'], x=1.0, y=2.0, z=3.0, rot=0.0, hp=0, mp=0, level=1, startingJobId='THM')

    def request_inventory(self):
        pass


def select_message(z):
    old = bf.LINK
    bf.LINK = link = FakeLink()
    try:
        za = types.SimpleNamespace()
        logs = []
        bf.select_character(za, z, log=logs.append)
        return link.sent[0], za, logs
    finally:
        bf.LINK = old


EXPECT = lambda z: dict(careerId=z['career_id'], name=z['name'], job=z['job'], classJob=z['class_id'], startTerritory=z['start_territory'],   # noqa: E731
                        startPos=list(z['start_pos']), weaponItem=z['weapon_item'])
m_off, za_off, logs_off = select_message(base[7])
check('switch off: the select message is byte-for-byte the old one (same keys, same order, no openingTerritory)',
      json.dumps(m_off, ensure_ascii=False) == json.dumps(EXPECT(base[7]), ensure_ascii=False) and not any('OPENING' in x for x in logs_off), m_off)
from unittest.mock import patch
with patch.dict(os.environ, OF_STARTER_APPEARANCE='1'):
    gear, _, _ = select_message(dict(base[7], race=8, tribe=16, gender=1))
    check('starter appearance forwards just three extra fields', gear == dict(m_off, race=8, tribe=16, gender=1))
with open(os.path.join(ROOT, 'Play-Trial.cmd'), encoding='utf-8') as launcher:
    config = [line.strip() for line in launcher if 'OF_STARTER_APPEARANCE' in line]
check('trial default respects an explicit 0 for starter appearance',
      config == ['if not defined OF_STARTER_APPEARANCE set "OF_STARTER_APPEARANCE=1"'], config)
viera = view(2, False)
viera['rec'].update(race=8, tribe=16, gender=1)
viera['look'] = cl.starter_look(tc, 2, 8, 1)
z_pgl = cl.zone_chara(viera)
with patch.dict(os.environ, OF_STARTER_APPEARANCE='1'):
    msg_pgl, _, _ = select_message(z_pgl)
    check('new Viera PGL select keeps opening and forwards the identity used for all four starter pieces',
          msg_pgl == dict(EXPECT(z_pgl), openingTerritory=182, race=8, tribe=16, gender=1)
          and [int(piece.split()[0]) for piece in viera['look'][3][1:]] == [25208, 25209, 25210, 25211])
with patch.dict(os.environ, OF_STARTER_APPEARANCE='0'):
    msg_legacy, _, _ = select_message(z_pgl)
    check('explicit 0 keeps the original select payload for Viera PGL',
          msg_legacy == dict(EXPECT(z_pgl), openingTerritory=182))
m_on, za_on, logs_on = select_message(on_new[7])
check('switch on, new record: the select message is the old one plus openingTerritory 182 at the end; the front takes the territory the rules answer',
      json.dumps(m_on, ensure_ascii=False) == json.dumps(dict(EXPECT(on_new[7]), openingTerritory=182), ensure_ascii=False) and za_on.territory == 182
      and any('OPENING select' in x for x in logs_on), m_on)
m_old, _, _ = select_message(on_old[7])
check('switch on, record with a career: the select message is the old one', json.dumps(m_old, ensure_ascii=False) == json.dumps(EXPECT(on_old[7]), ensure_ascii=False), m_old)
switch(False)

# ---------------------------------------------------------------------------------------------- data the front needs in 181 / 182 / 183
terr_rows = {r['territory']: r for r in json.load(open(os.path.join(DATA, 'travel', 'territories.json'), encoding='utf-8'))['territories']}
check('travel/territories.json has TerritoryType rows 181 / 182 / 183 (intended use 6) with the map id of their city',
      all(t in terr_rows and terr_rows[t]['intendedUse'] == 6 and terr_rows[t]['map'] == terr_rows[c]['map'] for t, c in CITY_OF.items()),
      {t: terr_rows.get(t, {}).get('map') for t in CITY_OF})
check('zone_c.TERRITORY_MAP (LocationDiscovered) has 181 / 182 / 183 with the same map id as the sheet row',
      all(zone_c.TERRITORY_MAP.get(t) == terr_rows[t]['map'] for t in CITY_OF), {t: zone_c.TERRITORY_MAP.get(t) for t in CITY_OF})
NOW = 1765500000
weather = {t: wf.weather_for(t, NOW) for t in list(CITY_OF) + list(CITY_OF.values())}
check('weather table has a WeatherRate for 181 / 182 / 183 (InitZone weather is not the fixed fallback)', all(weather[t] is not None for t in CITY_OF), weather)
print('  weather at a fixed time: ' + ', '.join('%d %s' % (t, weather[t]) for t in sorted(weather)))
npc_tables = {}
for t in CITY_OF:
    path = os.path.join(DATA, 'npcs', '%d.json' % t)
    doc = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    npc_tables[t] = {n['enpcBaseId']: n['name'] for n in doc.get('npcs', [])}
    check('npcs/%d.json exists, is for territory %d (mode opening) and places NPCs' % (t, t),
          doc.get('territory') == t and doc.get('mode') == 'opening' and len(npc_tables[t]) > 0, (doc.get('territory'), doc.get('mode'), len(npc_tables[t])))
for qid in (66130, 65575, 65643):
    q = DEFS[qid]
    t = q['issuer']['territoryId']
    check('quest %d %s: issuer %s and receiver %s are both placed in npcs/%d.json with the same TC names' % (qid, q['name'], q['issuer']['name'], q['receiver']['name'], t),
          t in CITY_OF and q['receiver']['territoryId'] == t and npc_tables[t].get(q['issuer']['enpcBaseId']) == q['issuer']['name']
          and npc_tables[t].get(q['receiver']['enpcBaseId']) == q['receiver']['name'], (t, q['issuer'], q['receiver']))
check('the opening-only quest NPCs are NOT in the city files (so the first quests cannot be taken in 130 / 132 / 128)',
      all(DEFS[qid]['issuer']['enpcBaseId'] not in {n['enpcBaseId'] for n in json.load(open(os.path.join(DATA, 'npcs', '%d.json' % CITY_OF[DEFS[qid]['issuer']['territoryId']]),
                                                                                      encoding='utf-8'))['npcs']} for qid in (66130, 65575, 65643)))

# ---------------------------------------------------------------------------------------------- the move rule, statically, over every definition
fires = sorted(q['questId'] for q in DEFS.values()
               if q.get('issuer') and q.get('receiver') and CITY_OF.get(q['issuer'].get('territoryId')) is not None
               and q['receiver'].get('territoryId') == CITY_OF[q['issuer']['territoryId']])
check('move rule (issuer in an opening territory, receiver in its city) over all %d definitions fires for exactly the 8 冒險者入門 variants' % len(DEFS),
      fires == [65621, 65644, 65645, 65659, 65660, 66104, 66105, 66106] and all(DEFS[q]['name'] == '冒險者入門' for q in fires), fires)
check('7 of them are in playable.json (65645, the Limsa ACN variant, is not listed)', sorted(q for q in fires if q in PLAYABLE) == [65621, 65644, 65659, 65660, 66104, 66105, 66106])
check('first quests in playable.json: 66130 and 65575 listed, 65643 (Limsa) not listed', 66130 in PLAYABLE and 65575 in PLAYABLE and 65643 not in PLAYABLE)

# ---------------------------------------------------------------------------------------------- what the front offers in the opening today
plans = F.QuestPlans.load(os.path.join(DATA, 'quests', 'playable.json'), scenes_new=True)        # OF_SCENES_NEW=1
docs = SF.SceneDocs(os.path.join(DATA, 'quests', 'scenes'))
shops = F.load_shops(os.path.join(DATA, 'items', 'shops.json'))


def flow_for(t, completed=()):
    m = F.QuestMirror(); m.level = 1; m.completed = set(completed)
    return F.EventFlow(F.NpcTable.load(os.path.join(DATA, 'npcs', '%d.json' % t)), plans, m, shops, scene_docs=docs), m


f182, m182 = flow_for(182)
f183, m183 = flow_for(183)
check('OF_SCENES_NEW=1 flow in 182 / 183: the first quests 66130 / 65575 are offered to a level-1 character',
      F._available(f182.plans, m182, 66130) and F._available(f183.plans, m183, 65575), (F.unsupported_capabilities(plans.get(66130)), F.unsupported_capabilities(plans.get(65575))))
plans_default = F.QuestPlans.load(os.path.join(DATA, 'quests', 'playable.json'), scenes_new=False)
check('default scene mode (no OF_SCENES_NEW=1): 66130 / 65575 are NOT offered (capability cutscene needs the SceneRun path)',
      not F._available(plans_default, m182, 66130) and not F._available(plans_default, m183, 65575))
f182b, m182b = flow_for(182, completed=(66130,))
second = [66104, 66105, 66106, 65621, 65659, 65660, 65644]
check('KNOWN GAP this round: the second quests need capability attune, which the front does not serve, so they are not offered and the opening -> city move cannot be reached from the client',
      all(F.unsupported_capabilities(plans.get(q)) == ['attune'] for q in second) and not any(F._available(f182b.plans, m182b, q) for q in (66104, 66105, 66106))
      and 'attune' not in F.SUPPORTED_CAPABILITIES, {q: F.unsupported_capabilities(plans.get(q)) for q in second})

# ---------------------------------------------------------------------------------------------- static walk of the front's event flow (no client)
import struct                     # noqa: E402
import event_packets as ep        # noqa: E402


def names(step):
    return [p[0] for p in step.packets]


def plays(step):
    return [ep.decode_event_play(p[2])['scene'] for p in step.packets if p[0] == 'EventPlay']


def walk(flow, table, mirror, qid, base, answer):
    """Talk to NPC `base` about quest `qid` and answer every scene with params [1] (+ the two trailing dwords the client adds) until the flow
    asks the rules or finishes; `answer(rule)` is the rules host's reply. Returns (scenes played in order, rules ops asked, packet names)."""
    n = table.by_base[base][0]
    aid = 0x41000000 + base % 100000
    table.spawned[aid] = ('npc', n)
    step = flow.on_talk(aid, qid)
    played, ops, sent = [], [], []
    for _ in range(40):
        sent += names(step)
        if step.rules:
            r = step.rules[0]
            ops.append(r['op'])
            step = flow.on_rules(answer(r))
            continue
        p = plays(step)
        if p:
            played += p
            step = flow.on_scene_return(qid, p[-1], 0, [1, 0, 0])
            continue
        break
    return played, ops, sent


def entry(qid, seq):
    return dict(slot=0, quest=qid, seq=seq, flags=0, acceptJob=7, vars=[0] * 6)


for qid, t in ((66130, 182), (65575, 183)):
    q = PLAYABLE[qid]
    issuer, receiver = q['issuer']['enpcBaseId'], q['receiver']['enpcBaseId']
    seqs = [s['seq'] for s in q['steps']]
    try:
        fl, mi = flow_for(t)
        tb = fl.table if hasattr(fl, 'table') else fl.npcs
        def accept_answer(r, mi=mi, qid=qid, seqs=seqs):
            # like the rules host: an accept of a quest that is already active is refused
            if qid in mi.active:
                return dict(type='quest-result', ctx=r['ctx'], op=r['op'], questId=qid, accepted=False, reason='already-active (simulated)')
            return dict(type='quest-result', ctx=r['ctx'], op=r['op'], questId=qid, accepted=True, slot=0, entry=entry(qid, seqs[1]))
        played, ops, sent = walk(fl, tb, mi, qid, issuer, accept_answer)
        # 66130 runs through SceneRun (one accept). 65575 has a fade-out scene, so it stays on the older scene-list path, where the client's [1]
        # return of the 'accepted' scene 2 asks the rules a second time (existing rule in EventFlow._on_return, not changed here); the rules
        # refuse it and the event ends with its one EventFinish. Recorded, not hidden: the owner may see one refused accept in the rules log.
        want_ops = ['accept'] if qid == 66130 else ['accept', 'accept']
        ok_a = ops == want_ops and played == [0, 1, 2] and sent.count('EventStart') == 1 and sent.count('EventFinish') == 1 and qid in mi.active and not fl.open
        check('static walk %d in %d: talk to the issuer -> scenes %s -> rules ops %s -> quest active, one EventStart and one EventFinish' % (qid, t, played, ops),
              ok_a, (played, ops, sent))
        played2, ops2, sent2 = walk(fl, tb, mi, qid, receiver,
                                    lambda r: dict(type='quest-result', ctx=r['ctx'], op=r['op'], questId=qid, accepted=True, slot=0, cleared=True, completeFlag=True))
        ok_c = ops2 == ['complete'] and sent2.count('EventStart') == 1 and sent2.count('EventFinish') == 1 and qid in mi.completed and qid not in mi.active and not fl.open
        check('static walk %d in %d: talk to the receiver (seq 255) -> scenes %s -> one complete to the rules -> one EventFinish, quest completed' % (qid, t, played2),
              ok_c, (played2, ops2, sent2))
        print('  %d packets: accept %s | complete %s' % (qid, sent, sent2))
    except Exception as e:      # a walk that cannot run is a failed check, not a crash of the file
        check('static walk %d in %d ran' % (qid, t), False, '%s: %s' % (type(e).__name__, e))

print('OPENING FRONT CHECKS %d/%d' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
