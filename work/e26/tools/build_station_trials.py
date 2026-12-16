"""E26-stations: build the trial data for the capabilities that block main-quest stations 5-16 (all switches default off).

  data/original-client/quests/trial/<id>.json    one quest object per NOT-listed pilot, in the playable.json per-quest shape + a `trial` block.
                                                 Loaded by the EXISTING E26-testplay path (OF_QUEST_TRIAL=<ids>: quest_trial.py / QuestTrial.cs).
                                                 `capabilities` are copied UNCHANGED from the definition, so neither side treats the quest as
                                                 served: the host's Reachable / interim skill lock stays as it is, and the front offers the
                                                 quest only while the switch of every closed capability is on (station_flow.apply).
  data/original-client/quests/station-trial.json the allow-list read by work/original-client-run/station_flow.py: which quests may have which
                                                 closed capability waived, their event-object placements, EventAction defines, and the station
                                                 quests that are NOT in the list with the reason (rules / data gaps handed to Codex).

Reads only project files (no game install, no network); writes only the files above. It never writes playable.json, definitions-e25d.json,
scenes/*.json or anything under work/codex.
  data/original-client/quests/definitions-e25d.json   typed quest objects (looked up by questId)
  data/original-client/quests/playable.json           listed quests + the key set / key order of a listed quest (66130)
  data/original-client/quests/msq-arr.json            Lua defines (EVENT_ACTION_*: EventAction rows, client-lua-static)
  data/original-client/npcs/*.json                    client-layout event-object placements (instance id = Level row)

Labels (nothing here was run in the client):
  MEASURED-static  quest objects, names, EObj placements, EventAction row numbers (all copied from the files above, never typed here)
  INFERRED         every scene order of confidence order-dp / order-exact, the spawn moment of event enemies, the EObj click carrier
  OPEN             work/e26/live/stations.md

Usage: python -B work/e26/tools/build_station_trials.py [--check]   (--check: exit 1 when a file on disk differs)
"""
import copy
import glob
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
D = os.path.join(ROOT, 'data', 'original-client')
Q = os.path.join(D, 'quests')
OUT_LIST = os.path.join(Q, 'station-trial.json')

# capability -> the default-off switch that waives it on the front (station_flow.CAP_SWITCH must agree; test_station_flow.py checks it)
CAP_SWITCH = {'eobj-interact': 'OF_QUEST_EOBJ', 'quest-battle': 'OF_QUEST_BATTLE', 'event-enemies': 'OF_QUEST_EVENT_ENEMIES', 'emote': 'OF_QUEST_EMOTE'}
# capabilities both sides already serve (event_flow.SUPPORTED_CAPABILITIES / ClientQuests FrontServedCapabilities); test_station_flow.py checks it
SERVED = ('cutscene', 'guild-join', 'hand-over', 'quest-var-sync', 'scene-zone-move')   # = event_flow.SUPPORTED_CAPABILITIES (E28 + quest-var-sync)

# The allow-list. Only quests whose rules AND data are complete enough for an engineering trial; every other station quest is in NOT_LISTED.
# why = which capability the quest pilots (free text for the owner, no player-visible string).
PILOTS = [
    (66079, 'Limsa station 5: EObj click -> quest-battle prompt (QB35); the only station quest with these capabilities already in playable.json'),
    (65913, 'Gridania station 12: four event objects, one counter (first EObj measurement quest)'),
    (65915, 'Gridania station 13: one completing event object (placed, questUses empty in the npcs table)'),
    (66003, 'Limsa station 8: three event objects, counter UI8AH'),
    (69389, 'Ul\'dah station 15: K1 event enemy, flat scene (K1 pilot)'),
    (65938, 'Limsa station 12: K1 event enemy; the step also has five non-completing event objects'),
    (65951, 'Limsa station 16: K1 event enemy, then a hand-over step (needs OF_QUEST_ALLOW_HANDOVER=1 as well)'),
    (69393, 'emote pilot (not a station quest): the only quest in playable.json with capability emote; three NPCs, counter UI8AL'),
]

# Station quests 5-16 that stay out, with the gap that keeps them out (rules / data: Codex; see work/e26/live/stations-codex-requests.md).
NOT_LISTED = [
    (65981, 'EObj 2000953 / 2001194 are in no npcs table (Level rows only in the definition); quest-battle QB11 has no served entry'),
    (65711, 'four EObjs without territory / Level row / position; three counters unbound'),
    (69391, 'not a capability gap: order-dp scenes only; EObj 2000010 missing and ToDo 0 not enforced (install after Codex review)'),
    (65665, 'no interaction for NPC 1000512; QB15 start null; EObj 2001232 missing; quest-battle prompt on an NPC'),
    (65917, 'quest-placed kill rows 3838969 / 3838970 have no spawner in the rules (not event enemies)'),
    (66002, 'K2 step (event enemy + talk targets) never completes by kills; OutsideRange listener; emote + eobj + hand-over'),
    (66005, 'QB29 prompt is a non-completing order-dp interaction of NPC 1002648 inside a talk step; NPCs 1002649 / 1002650 unplaced; QB29 start null'),
    (65939, 'quest-placed kill row 3929855 has no spawner; seq 2 lists EObj 2001260 twice with two completing interactions'),
    (66086, 'not a station route: E28 build-2 registered it in playable.json with the QB37 prompt on NPC 1003996 (gap-data-1 HOOKS 2); its battle is the instance path (instance-bindings.json), not this allow-list'),
    (65843, 'kill rows with neither counter nor event enemy: QuestCatalog.Load throws (counter policy OPEN)'),
    (65856, 'seq 3 has no scene; QB18 prompt on NPC 1002952 inside a step whose talk target is 1002955'),
    (66039, 'event enemy BNpcBase 187 has no BNpcName: QuestCatalog.Load throws; blocked by the monster-name rule'),
]


# E27-eobj (WP-B B-0 / B-5.2): named install sets of trial quests that are loaded together. The exact OF_QUEST_TRIAL string and the
# switches are derived from the pilot entries below (test_eobj_install.py checks it); S3 is a list of NOT-listed quests that wait for data.
INSTALL_SETS = [
    ('S1', [65913, 66003], 'now: both eobj-interact only, trial files exist (spec "65913, 66003 now")'),
    ('S2', [65913, 66003, 65938], 'live-batch "3 quests to install": S1 + 65938 (also needs OF_QUEST_EVENT_ENEMIES=1 on both sides)'),
]
DEFERRED_SETS = [
    ('S3', [65711, 69391, 65981], 'later, when data arrives (spec B-7); not pilots: installing them is refused by check_trial_install.py'),
]


def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def eobj_index():
    """eobjBaseId -> [{territoryId, instanceId, layer, layerClass, questUses}] over every npcs table (client-layout)."""
    out = {}
    for p in sorted(glob.glob(os.path.join(D, 'npcs', '*.json'))):
        d = load(p)
        for o in d.get('eobjs', []):
            out.setdefault(o['eobjBaseId'], []).append(dict(territoryId=d['territory'], instanceId=o['instanceId'], layer=o['layer'], layerClass=o['layerClass'],
                                                            name=o.get('name'), questUses=[(u['questId'], u['seq']) for u in o['questUses']]))
    return out


LEVEL_ROW_EVIDENCE = 'client-sheet Level row of the definition targetEobj (not in any npcs table; yaw unknown)'


def level_rows(quest, seq, base):
    """E27-eobj: placements of event object `base` at step `seq` taken from the definition's targetEobj Level rows (territory, Level row =
    layout instance id, position), for an object that is in no npcs table. Each row carries position + evidence; the yaw is not in the row."""
    out = []
    for st in quest.get('steps', []):
        if st.get('seq') != seq:
            continue
        for e in st.get('targetEobj', []):
            if e.get('eobjId') == base and e.get('levelRow') and e.get('territoryId') and e.get('position'):
                out.append(dict(territoryId=e['territoryId'], instanceId=e['levelRow'], layer=None, position=list(e['position']),
                                evidence='definitions-e25d.json targetEobj levelRow (%s)' % e.get('evidence')))
    return out


def install_sets(entries):
    """installSets block: per set the exact OF_QUEST_TRIAL string and the front / host switches, derived from the pilot entries."""
    by = {e['questId']: e for e in entries}
    host_read = ('OF_QUEST_EVENT_ENEMIES', 'OF_QUEST_BATTLE', 'OF_QUEST_ALLOW_HANDOVER')   # read by the rules host too (StationTrial.cs / QuestHost.cs)
    out = {}
    for name, ids, why in INSTALL_SETS:
        assert all(i in by and not by[i]['listed'] for i in ids), (name, ids)
        sw = sorted({x for i in ids for x in by[i]['switches']})
        trial = ','.join(map(str, ids))
        out[name] = dict(quests=ids, questTrial=trial, why=why, status='installable',
                         front=['OF_SCENES_NEW=1', 'OF_QUEST_TRIAL=' + trial] + ['%s=1' % x for x in sw],
                         host=['OF_QUEST_TRIAL=' + trial] + ['%s=1' % x for x in sw if x in host_read],
                         previous={str(i): by[i]['previous'] for i in ids}, levels={str(i): by[i]['level'] for i in ids})
    for name, ids, why in DEFERRED_SETS:
        assert all(i not in by for i in ids) and all(i in dict(NOT_LISTED) for i in ids), (name, ids)
        out[name] = dict(quests=ids, questTrial=','.join(map(str, ids)), why=why, status='deferred: no trial file, not a pilot (notListed)')
    return out


def garden_placements(src):
    # The historical definition repeated ENEMY0 for both listeners.
    story = load(os.path.join(ROOT, 'data', 'story', 'msq', 'quests', '65938.json'))
    rows = [e['layoutInstanceId'] for e in story['enemies']]
    points = load(os.path.join(Q, '..', 'spawns', '134.json'))['separate']['levelSheet']
    members = [k for st in src['steps'] if st['seq'] == 1 for k in st['kills']]
    if rows != [3927183, 3927184] or len(members) != 2:
        raise ValueError('65938: review changed quest listeners')
    for k, row in zip(members, rows):
        point, = [p for p in points if p['levelRowId'] == row]
        twin = point['legacyTwin']
        if (point['bnpcBase']['value'], twin['instanceId'], twin['bnpcNameId'], k['bnpcNameId']) != (39, row, 962, 962):
            raise ValueError('65938: inconsistent placement ' + str(row))
        ee = k['eventEnemy']
        ee['levelRow'] = row
        ee['placement'].update(levelId=row, position=point['position'], yaw=point['yaw'])
        ee['evidence'] = 'story/msq/quests/65938 enemies + spawns/134 levelSheet and legacyTwin'


def build():
    defs = {q['questId']: q for q in load(os.path.join(Q, 'definitions-e25d.json'))['quests']}
    listed = {q['questId']: q for q in load(os.path.join(Q, 'playable.json'))['quests']}
    defines = {q['questId']: q.get('defines') or {} for q in load(os.path.join(Q, 'msq-arr.json'))['quests']}
    for p in sorted(glob.glob(os.path.join(Q, 'class-*.json'))):
        for q in load(p)['quests']:
            defines.setdefault(q['questId'], q.get('defines') or {})
    shape = listed[66130]
    eobjs = eobj_index()
    files, entries = {}, []
    for qid, why in PILOTS:
        src = listed.get(qid) or defs[qid]
        if qid == 65938:
            garden_placements(src)
        caps = list(src.get('capabilities') or [])
        closed = [c for c in caps if c not in SERVED]
        assert closed and all(c in CAP_SWITCH for c in closed), (qid, caps)
        assert os.path.isfile(os.path.join(Q, 'scenes', '%d.json' % qid)), 'no scene map for %d' % qid
        for st in src['steps']:
            for k in st.get('kills', []):
                # the monster-name rule: every kill names a TC BNpcName row; a nameless or counterless kill is never listed
                assert k.get('bnpcNameId') and k.get('name') and (k.get('counter') or k.get('eventEnemy')), (qid, st['seq'], k)
        objs = []
        for st in src['steps']:
            for it in st.get('interactions', []):
                if it.get('trigger') != 'interact-eobj':
                    continue
                places = [p for p in eobjs.get(it['actorId'], []) if p['layerClass'] == 'base']
                rows = [] if places else level_rows(defs.get(qid) or src, st['seq'], it['actorId'])
                objs.append(dict(seq=st['seq'], eobjBaseId=it['actorId'], name=it.get('actorName'), scenes=[p['scene'] for p in it['playPlan']],
                                 confidence=it.get('confidence'), completesStep=bool(it.get('completesStep')), handsOverItems=bool(it.get('handsOverItems')),
                                 startsQuestBattle=(it.get('startsQuestBattle') or {}).get('questBattleId'),
                                 placements=[dict(territoryId=p['territoryId'], instanceId=p['instanceId'], layer=p['layer']) for p in places] + rows,
                                 placementEvidence='client-layout (npcs table)' if places else (LEVEL_ROW_EVIDENCE if rows else 'none: not in any npcs table')))
        kills = []
        for st in src['steps']:
            for k in st.get('kills', []):
                ee = k.get('eventEnemy')
                if ee and not any(x['seq'] == st['seq'] and x['levelRow'] == ee['levelRow'] for x in kills):   # one member per distinct Level row
                    pl = ee.get('placement') or {}
                    kills.append(dict(seq=st['seq'], bnpcNameId=k['bnpcNameId'], name=k['name'], levelRow=ee['levelRow'], territoryId=pl.get('territoryId'),
                                      position=pl.get('position'), bnpcBaseId=pl.get('object'), evidence=ee['evidence'] if qid == 65938 else 'client-sheet Level placement (definition eventEnemy)'))
        emotes = [dict(seq=st['seq'], npcs=[n['enpcBaseId'] for n in st['targetEnpc']], emoteIds=st.get('emoteIds') or [], qty=(st['todos'] or [{}])[0].get('qty'))
                  for st in src['steps'] if st['type'] == 'use-emote']
        acts = {k: v for k, v in sorted((defines.get(qid) or {}).items()) if k.startswith('EVENT_ACTION')}
        entries.append(dict(questId=qid, name=src['name'], level=src['level'], listed=qid in listed, capabilities=caps, closed=closed,
                            switches=[CAP_SWITCH[c] for c in closed] + (['OF_QUEST_ALLOW_HANDOVER'] if 'hand-over' in caps else []),
                            previous=src['requirements']['previous'], pilot=why,
                            issuer=dict(enpcBaseId=src['issuer']['enpcBaseId'], name=src['issuer']['name'], territoryId=src['issuer']['territoryId']),
                            questBattles=[b['questBattleId'] for b in src.get('questBattles') or []],
                            eventActions=acts, eventObjects=objs, eventEnemies=kills, emoteSteps=emotes))
        if qid in listed:
            continue
        q = copy.deepcopy(defs[qid])
        q.pop('gates', None)
        q.update(needsTestGrant=[p for p in q['requirements']['previous'] if p not in listed], order=-1,
                 prerequisitesInList=all(p in listed for p in q['requirements']['previous']))
        assert set(q) == set(shape), (qid, sorted(set(q) - set(shape)), sorted(set(shape) - set(q)))
        q = {k: q[k] for k in shape}                   # key order of a listed quest
        q['trial'] = {
            'switch': 'OF_QUEST_TRIAL',
            'status': 'TRIAL (E26-stations), not part of playable.json; engineering data, nothing was played in the client',
            'order': 'generated (definitions-e25d.json as is; order-dp / order-exact bindings are INFERRED)',
            'source': 'definitions-e25d.json quest object, unchanged except the playable.json list keys',
            'capabilities': closed,
            'capabilitySwitches': {c: CAP_SWITCH[c] for c in closed},
            'unverified': ['the quest is offered only while the switch of every closed capability is on (%s)' % ', '.join(CAP_SWITCH[c] for c in closed),
                           'event-object click carrier (766 target / handler), scene numbers bound to each object, the event-action cast bar',
                           'spawn moment of event enemies (served: when the step becomes current)'],
            'pilot': why,
        }
        if qid == 65938:
            q['trial']['source'] = 'definitions-e25d.json with two enemy placements from quest and spawn data'
            q['trial']['order'] = 'generated; both kills required by K1 rules, client timing and credit OPEN'
        files[os.path.join(Q, 'trial', '%d.json' % qid)] = q
    doc = {
        'schema': 1,
        'status': 'E26-stations TRIAL allow-list. Engineering data: no entry was played in the original client. Every capability below is still '
                  'closed in both capability lists; a quest is offered only with the switch of each of its closed capabilities set.',
        'generatedBy': 'work/e26/tools/build_station_trials.py',
        'capabilitySwitch': CAP_SWITCH,
        'servedCapabilities': list(SERVED),
        'install': 'quests with listed=false are installed by the E26-testplay path: OF_QUEST_TRIAL=<ids> on both sides (trial/<id>.json), with OF_SCENES_NEW=1',
        'quests': entries,
        'installSets': install_sets(entries),
        'notListed': [dict(questId=qid, name=(listed.get(qid) or defs[qid])['name'], inPlayable=qid in listed, why=why) for qid, why in NOT_LISTED],
    }
    files[OUT_LIST] = doc
    return files


def text(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=1) + '\n').replace('\n', '\r\n')


if __name__ == '__main__':
    outs = {p: text(o) for p, o in build().items()}
    if '--check' in sys.argv:
        bad = 0
        for p, t in sorted(outs.items()):
            try:
                with open(p, encoding='utf-8', newline='') as f:
                    same = f.read() == t
            except OSError:
                same = False
            print('%s %s' % ('up to date' if same else 'DIFFERS', os.path.relpath(p, ROOT).replace('\\', '/')))
            bad += not same
        sys.exit(1 if bad else 0)
    for p, t in sorted(outs.items()):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8', newline='') as f:
            f.write(t)
        print('wrote %s' % os.path.relpath(p, ROOT).replace('\\', '/'))
