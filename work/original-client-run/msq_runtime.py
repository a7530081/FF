"""Opt-in, server-authorized main scenario stages from the local batch manifest.

The server owns the journal, position, completion, and rewards. A route can
have a verified offer and still stop at a stage that has no verified action.
"""
from copy import deepcopy
from functools import lru_cache
import hashlib
import json
import math
import os
from pathlib import Path
import re
import time

INDEX_SHA256 = '2aabeb589e5aedbc602e5f52187043b0346825a7a155611e6a5edf8235334af3'
DIRECTORY = Path(__file__).resolve().parents[2] / 'data/original-client/quests/msq-batch'
GATES = ('OF_MSQ_BATCH', 'OF_EXPANSION_TERRAIN', 'OF_SCENES_NEW', 'OF_E27_EXPANSION_NPCS')
COUNTS = {'2x': 22, '3x': 126, '4x': 148, '5x': 152, '6x': 152, '7x': 124}
ESCORT = 66726
ARRIVAL_LISTENER = 5020000
# The two on-foot NPC interactions only restore the loan. Neither is a
# substitute for reaching the corresponding marker on the host's mount.
_LOAN_QUEST = 68840
_RUBY_LESSON = 68020
_LAMP_QUEST = 68022
# Level 6830083 bounds the search hints only. Scene 7 checks the distance
# to LOC_MARKER_01 (6980248), which coincides with the actual pickup.
_LAMP_SEARCH = dict(position=[-210.528, -197.694, 203.233], radius=203)
_LAMP_POINT = [-220.657, -192.474, 221.541]
_RIDE_MARKERS = {
    2: dict(kind='arrival', actor=5000000, instance=7943934, territory=813,
            position=[-163.4014, 7.447375, -84.8719], radius=7.284936, halfHeight=2.206862,
            scenes=[4], clips=[], fade=False),
    3: dict(kind='arrival', actor=5000000, instance=7943955, territory=813,
            position=[-621.7007, 58.40327, -151.4481], radius=6.215533, halfHeight=2.449314,
            scenes=[11], clips=[], fade=False),
}
# TC EventAction.CastTime, work/codex/lookups/05-event-actions.json.
WAIT_SECONDS = {1: 2, 2: 2, 3: 5, 7: 5, 11: 2, 12: 5, 13: 10, 20: 1, 21: 2, 22: 5, 23: 1, 26: 2, 30: 2, 31: 2, 35: 5, 41: 10, 50: 5, 53: 2, 54: 5, 55: 10, 56: 5, 60: 5, 68: 2, 72: 5, 100: 5}
BATTLE_JOBS = frozenset((*range(1, 8), *range(19, 36), *range(37, 43)))


def enabled(env=None):
    env = os.environ if env is None else env
    return all(env.get(k) == '1' for k in GATES)


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _keys(v, keys):
    return isinstance(v, dict) and v.keys() == set(keys.split())


def _ident(v):
    return type(v) is int and 0 < v <= 0x7fffffff


def _ids(v):
    return isinstance(v, list) and all(_ident(x) for x in v) and len(v) == len(set(v))


def _point(p):
    return (isinstance(p, (list, tuple)) and len(p) == 3
            and all(type(x) in (float, int) and math.isfinite(x) for x in p))


def _loan_guides(row):
    if row['id'] == _RUBY_LESSON:
        # The dry-side lender shares sequence 255 with Lyse. Only Lyse can
        # display the reward. Neither contact may replace the teaching film.
        steps = row['steps']
        lesson = dict(kind='npc', actor=1019969, instance=6830037, territory=613,
                      position=[322.567, -120.42, -300.505], scenes=[4, 5], clips=[5], fade=True,
                      move=dict(territory=613, pop=6841288, position=[306.763, -115.517, -332.427], yaw=-2.34147166))
        report = dict(kind='npc', actor=1019970, instance=6830042, territory=613,
                      position=[19.436, -197.541, -143.932], scenes=[7], clips=[], fade=False)
        _require(len(steps) == 3 and steps[0]['op'] == 'accept'
                 and steps[0]['sites'][0]['actor'] == 1019958 and steps[0]['sites'][0]['instance'] == 6829505
                 and steps[0]['sites'][0]['territory'] == 613
                 and steps[1] == dict(seq=1, op='talk', sites=[lesson], block='')
                 and steps[2] == dict(seq=255, op='complete', sites=[report], block=''),
                 'invalid Ruby Sea lesson or report')
        return {255: dict(kind='npc', actor=1021614, instance=6873400, territory=613,
                          position=[321.492, -120.42, -299.764], scenes=[9], clips=[], fade=False)}
    if row['id'] != _LOAN_QUEST:
        return {}
    steps = row['steps']
    if not any(st['op'] == 'arrival' for st in steps):
        return {}
    _require([s['seq'] for s in steps] == [0, 1, 2, 3, 4, 255]
             and steps[1]['op'] == 'talk' and steps[1]['sites'] == [
                 dict(kind='npc', actor=1028945, instance=7921382, territory=813,
                      position=[588.581, 9.167, 342.758], scenes=[2], clips=[], fade=False)]
             and all(steps[i]['op'] == 'arrival' and steps[i]['sites'] == [marker]
                     for i, marker in _RIDE_MARKERS.items()), 'invalid MSQ ride sequence')
    return {2: dict(steps[1]['sites'][0], scenes=[5]),
            3: dict(kind='npc', actor=1028946, instance=7921384, territory=813,
                    position=[-165.09, 5.762, -80.53], scenes=[12], clips=[], fade=False)}


def _on_mount(flow, expected):
    current = getattr(flow, 'current_mount', None)
    value = current() if callable(current) else None
    return type(value) is int and value == expected


def _source(path, expected):
    if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= 2_000_000:
        raise ValueError('bad MSQ input path or length')
    raw = path.read_bytes().replace(b'\r\n', b'\n')
    _require(hashlib.sha256(raw).hexdigest() == expected, 'MSQ manifest mismatch')
    return json.loads(raw.decode('utf-8'))


# Existing appearances verified against the TC BNpcBase, equipment and
# customize rows. Only the rendering data is shared; layout identities stay distinct.
_HUMAN_ROWS = {(397, 4377, 3894): 4377, (397, 4378, 3894): 4378,
               (397, 4379, 3894): 4377, (612, 7553, 2234): 7221}


def _validate_appearance(e, human):
    look = e['appearance']
    custom = isinstance(look, dict) and look.get('modelType') == 1
    fields = 'modelChara scale modelType npcEquip main off gear' + (' bnpcCustomize customize26' if custom else '')
    _require(_keys(look, fields) and type(look['modelChara']) is int and look['modelChara'] == e['model']
             and type(look['scale']) in (int, float) and look['scale'] == e['scale']
             and type(look['modelType']) is int and (custom or not human and look['modelType'] == 2)
             and _ident(look['npcEquip']) and isinstance(look['gear'], list) and len(look['gear']) == 10
             and all(type(n) is int and 0 <= n < 2**64 for n in (look['main'], look['off'], *look['gear']))
             and (not custom or _ident(look['bnpcCustomize']) and isinstance(look['customize26'], list)
                  and len(look['customize26']) == 26 and all(type(n) is int and 0 <= n <= 255 for n in look['customize26'])),
             'invalid MSQ enemy appearance')


def _hunt_meter(e):
    return e.get('subdueCounter', e['counter'])


def _validate_hunt(sites, triggered=False):
    _require(1 <= len(sites) <= 8, 'invalid MSQ encounter size')
    groups = {}
    for s in sites:
        _require(_keys(s, 'kind actor instance territory position scenes clips fade enemy')
                 and s['kind'] == 'enemy' and s['scenes'] == s['clips'] == [] and s['fade'] is False
                 and all(_ident(s[k]) for k in ('actor', 'instance', 'territory')) and s['actor'] < 1000000
                 and _point(s['position']) and s['territory'] == sites[0]['territory'], 'invalid MSQ enemy')
        e = s['enemy']
        human = isinstance(e, dict) and e.get('human') is True
        look = isinstance(e, dict) and 'appearance' in e
        keys = 'nameId name model scale yaw range center radius counter scene wave'
        if isinstance(e, dict) and 'subdueItem' in e:
            keys += ' subdueItem subdueCounter'
            _require(triggered and human and e.get('counter') == '' and e.get('wave') == 1
                     and type(e['subdueItem']) is int and 2_000_000 <= e['subdueItem'] < 3_000_000
                     and e.get('subdueCounter') in ('UI8BL', 'UI8CH'), 'invalid subdue objective')
        _require(_keys(e, keys + (' human' if human else '') + (' appearance' if look else ''))
                 and all(_ident(e[k]) for k in ('nameId', 'range', 'wave'))
                 and (_ident(e['scene']) or triggered and type(e['scene']) is int and e['scene'] == -1)
                 and (type(e['model']) is int and e['model'] == 0 and e['scale'] == 1
                      and (look or (s['territory'], s['actor'], e['nameId']) in _HUMAN_ROWS) if human else _ident(e['model']))
                 and e['scene'] <= 65535 and e['wave'] <= 8 and _point(e['center'])
                 and isinstance(e['name'], str) and e['name'].strip() and len(e['name']) <= 128
                 and e['counter'] in (('', 'UI8AL', 'UI8BH', 'UI8BL') if triggered else ('', 'UI8AL', 'UI8BH'))
                 and all(abs(v) < 100000 for v in (*e['center'], *s['position']))
                 and all(type(e[k]) in (int, float) for k in ('scale', 'yaw', 'radius'))
                 and abs(e['yaw']) <= math.tau and 0 < e['radius'] <= 100 and 0 < e['scale'] <= 10,
                 'invalid MSQ enemy metadata')
        if look:
            _validate_appearance(e, human)
        groups.setdefault(e['range'], []).append(e)
    _require(_ids([s['instance'] for s in sites]), 'ambiguous MSQ enemy layout')
    for group in groups.values():
        _require(all(v[k] == group[0][k] for k in ('counter', 'scene', 'center', 'radius') for v in group)
                 and {v['wave'] for v in group} == set(range(1, max(v['wave'] for v in group)+1)),
                 'invalid MSQ enemy waves')
    return groups


def _validate_triggers(qid, stage, groups):
    sites, objects = stage['sites'], stage['triggers']
    _require(isinstance(objects, list) and 1 <= len(objects) <= 4
             and ('huntGroupCounter' not in stage if len(objects) == 1 else stage.get('huntGroupCounter') == 'UI8AH'),
             'invalid MSQ hunt groups')
    fields = [_hunt_meter(g[0]) for g in groups.values() if _hunt_meter(g[0])]
    items = {s['enemy']['subdueItem'] for s in sites if 'subdueItem' in s['enemy']}
    _require(len(items) <= 1, 'conflicting subdue items')
    for trigger in objects:
        _require(isinstance(trigger, dict), 'invalid hunt object')
        target = trigger.copy()
        timed = 'eventAction' in target
        if timed:
            action = target.pop('eventAction')
            _require(_ident(action) and action in (50, 56), 'invalid search action')
        search = 'searchOnly' in target
        if search:
            _require(timed and target.pop('searchOnly') is True and target.get('searchCounter') in ('UI8AL', 'UI8BH'),
                     'invalid search flag')
            fields.append(target.pop('searchCounter'))
        contact = target.get('kind') == 'npc'
        watch = timed and action == 56
        if watch:
            _require(not search and len(objects) == 1 and _keys(target, 'kind actor instance territory position scenes clips fade')
                     and target['kind'] == 'eobj' and _point(target['position'])
                     and all(_ident(target[k]) for k in ('actor', 'instance', 'territory'))
                     and target['actor'] // 1000000 == 2 and target['scenes'] == target['clips'] == []
                     and target['fade'] is False, 'invalid watch')
        else:
            _validate_site(qid, 'talk' if contact else 'interact', target)
        scenes = trigger['scenes']
        group = groups.get(trigger['instance'], [])
        if any('subdueItem' in e for e in group):
            _require(len(group) == 1 and timed and not contact, 'unbound subdue action')
        _require(bool(group) != search and trigger['territory'] == sites[0]['territory'] and 'move' not in trigger
                 and (len(objects) == 1 and len(scenes) == 1 and not timed if contact else
                      watch or scenes == [scenes[0], scenes[0]+1]) and not trigger['clips'] and not trigger['fade']
                 and all(e['radius'] == 6 and e['center'] == trigger['position'] and e['scene'] == (-1 if watch else scenes[-1])
                         and (not watch or e['wave'] == 1 and not e['counter'] and 'subdueItem' not in e)
                         and (timed or e['wave'] == 1 and (contact or e['counter'] or len(objects) == 1 and len(sites) == 2))
                         for e in group), 'unbound MSQ hunt trigger')
    _require(len(fields) == len(set(fields)) and set(groups) == {
        t['instance'] for t in objects if 'searchOnly' not in t}, 'ambiguous MSQ hunt counters')
    _require(_ids([t['actor'] for t in objects]) and _ids([s['instance'] for s in sites + objects])
             and _ids([n for t in objects for n in t['scenes']]), 'ambiguous MSQ hunt trigger')


def _wild_row(t):
    return (_keys(t, 'zone baseId nameId levels quantity counter item reportCounter')
            and all(_ident(t[k]) for k in ('zone', 'baseId', 'nameId', 'quantity'))
            and t['quantity'] <= 15 and _ids(t['levels']) and t['levels']
            and all(50 <= lv <= 100 for lv in t['levels'])
            and t['counter'] in ('UI8AL', 'UI8BL', 'UI8BH', 'UI8CH') and type(t['item']) is int
            and (t['item'] == 0 and t['reportCounter'] == '' or
                 2_000_000 <= t['item'] < 3_000_000 and t['reportCounter'] in ('UI8BH', 'UI8BL')))


def _wild_counts(stage, values, held, counters):
    report = stage['op'] == 'complete'
    expected, packed = {}, [0]*6
    for target in stage['objectives']:
        key = target['reportCounter' if report else 'counter']
        if not key:
            continue
        index, shift = ord(key[3])-65, 4 if key[4] == 'H' else 0
        n = values[index] >> shift & 15
        if n > target['quantity'] or report and n != target['quantity']:
            return None
        packed[index] |= n << shift
        if n:
            expected[key] = n
    if (packed != values or type(held) is not int or held != expected.get('UI8BH', 0)
            or counters is not None and (counters != expected or any(type(v) is not int for v in counters.values()))):
        return None
    return expected


def _wild_change(stage, active, entry, message, nxt, zone):
    key = message.get('wild')
    if not (isinstance(key, list) and len(key) == 3 and all(_ident(n) for n in key)):
        return False
    old = _wild_counts(stage, active['vars'], active.get('batchHeld', 0), None)
    if old is None:
        return False
    target = next((t for t in stage['objectives'] if zone == t['zone'] and key[:2] == [t['baseId'], t['nameId']]
                   and key[2] in t['levels']), None)
    if not target or old.get(target['counter'], 0) >= target['quantity']:
        return False
    old[target['counter']] = old.get(target['counter'], 0) + 1
    if all(old.get(t['counter']) == t['quantity'] for t in stage['objectives']):
        return nxt is not None and entry['seq'] == 255 and _progress(nxt, entry, reply=True) == ()
    return entry['seq'] == stage['seq'] and _progress(stage, entry, reply=True) == () and entry['counters'] == old


def _validate_stage(qid, stage):
    if _keys(stage, 'seq op sites block objectives'):
        group = stage['objectives']
        _require(stage['op'] == 'wild' and _ident(stage['seq']) and stage['seq'] < 255
                 and stage['sites'] == [] and stage['block'] == '' and isinstance(group, list)
                 and 1 <= len(group) <= 2 and all(_wild_row(t) for t in group)
                 and len({t['zone'] for t in group}) == 1
                 and all(len({t[k] for t in group}) == len(group)
                         for k in ('counter', 'reportCounter', 'item', 'nameId')), 'invalid MSQ field objective')
        return
    multi = _keys(stage, 'seq op sites block counter')
    passage = _keys(stage, 'seq op sites block departure')
    triggered = (_keys(stage, 'seq op sites block triggers')
                 or _keys(stage, 'seq op sites block triggers huntGroupCounter'))
    _require((multi or passage or triggered or _keys(stage, 'seq op sites block')) and type(stage['seq']) is int
             and 0 <= stage['seq'] <= 255 and isinstance(stage['sites'], list)
             and isinstance(stage['block'], str), 'invalid MSQ stage')
    op, seq, sites = stage['op'], stage['seq'], stage['sites']
    _require(not passage or op in ('arrival', 'talk', 'complete'), 'unexpected MSQ departure')
    if op != 'blocked' and (qid, seq) in ((69183, 4), (69318, 1)):
        _require(passage and op == ('arrival' if qid == 69183 else 'talk'), 'missing MSQ linked departure')
    _require(not triggered or op == 'kill', 'unexpected MSQ triggers')
    if op == 'kill':
        _require(not (multi or passage or stage['block']) and 0 < seq < 255, 'invalid MSQ encounter stage')
        groups = _validate_hunt(sites, triggered)
        if triggered:
            _validate_triggers(qid, stage, groups)
        return
    if op == 'blocked':
        _require(not multi and stage['block'] and not sites, 'open action on blocked stage')
        return
    _require(not stage['block'] and
             (op == 'accept' if seq == 0 else op == 'complete' if seq == 255
              else op in ('talk', 'interact', 'wait', 'arrival', 'deliver', 'mixed', 'say', 'probe')),
             'ambiguous MSQ stage')
    rescue = survey = False
    if op == 'mixed':
        _require(multi and 2 <= len(sites) <= 5 and all(isinstance(s, dict) and s.get('kind') in ('npc', 'eobj')
                                                        for s in sites), 'invalid mixed targets')
        rescue = stage['counter'] == '' and all(s['kind'] == 'npc' for s in sites)
        survey = (stage['counter'] == '' and len(sites) == 4 and
                  sum(s['kind'] == 'npc' and s.get('flag') == 'UI8AL' and 'eventAction' not in s for s in sites) == 2 and
                  sum(s['kind'] == 'eobj' and s.get('flag') == 'UI8BH' and s.get('eventAction') in (7, 54)
                      for s in sites) == 2)
        _require(stage['counter'] == 'UI8AH' and {s['kind'] for s in sites} == {'npc', 'eobj'}
                 and (len(sites) >= 3 or any(s['kind'] == 'npc' and s.get('flag') == 'UI8AL' for s in sites)
                      and any(s['kind'] == 'eobj' and s.get('flag') == 'UI8BH' and s.get('eventAction') == 54
                              for s in sites))
                 or rescue and len(sites) >= 3 and {s.get('eventAction') for s in sites} == {None, 26}
                 or survey, 'invalid mixed MSQ objective')
    elif multi:
        _require(op in ('talk', 'interact', 'deliver', 'wait', 'say') and stage['counter'] in ('', 'UI8AL', 'UI8AH')
                 and 2 <= len(sites) <= 5, 'invalid MSQ target count or counter')
    else:
        _require(len(sites) == 1, 'ambiguous MSQ stage')
    for site in sites:
        _validate_site(qid, _action(stage, site), site, stage.get('departure'))
        _require(not multi or 'move' not in site, 'counted MSQ movement')
        if op == 'mixed':
            scenes = site['scenes']
            _require(not site['clips'] and not site['fade'] and 'prompt' not in site
                     and (len(scenes) == 1 if 'eventAction' not in site else
                          site['eventAction'] in ((26,) if rescue else (7, 54) if survey else (2, 31, 41, 54)) and scenes == [scenes[0], scenes[0]+1]),
                     'invalid mixed MSQ scenes')
    if op == 'say':
        _require((not multi or stage['counter'] == 'UI8AL')
                 and sorted(t['sayBit'] for t in sites) == list(range(1, len(sites)+1))
                 and len({t['sayText'] for t in sites}) == 1
                 and len({t['sayHint'] for t in sites}) == len(sites), 'ambiguous speech contacts')
    if op == 'wait' and any(s['kind'] == 'npc' for s in sites):
        _require((stage['counter'] == 'UI8AL'
                  and all(s['kind'] == 'npc' and s['eventAction'] == sites[0]['eventAction']
                          and s['eventAction'] in (35, 72) and not s['fade'] for s in sites)
                  and _ids([n for s in sites for n in s['scenes']])) if multi
                 else sites[0]['eventAction'] != 35 or sites[0]['fade'], 'ambiguous rescue interaction')
    if op == 'mixed':
        _require(_ids([n for site in sites for n in site['scenes']]), 'overlapping mixed MSQ scenes')
    flags = [s['flag'] for s in sites if 'flag' in s]
    if flags or stage.get('counter') == '' or op == 'mixed':
        _require(multi and (op in ('talk', 'wait', 'mixed') or
                  op == 'deliver' and all('tradeCount' in s for s in sites) or op == 'interact' and all(
                     'selectItem' in s for s in sites)) and len(flags) == len(sites)
                 and (len(flags) == len(set(flags)) or survey or rescue and len(set(flags)) > 1
                      and all(flags.count(s['flag']) == 1 or s.get('eventAction') == 26 for s in sites))
                 and stage['counter'] not in flags, 'invalid MSQ target flags')
    if passage:
        departure, arrival = stage['departure'], sites[0]
        _validate_site(qid, 'depart', departure)
        _require(departure['move']['territory'] == arrival['territory']
                 and departure['territory'] != arrival['territory'], 'invalid MSQ destination')
        if op == 'arrival':
            # Other NPCs own scenes 25 through 29. Do not treat them as alternate travel replies.
            bystanders = (qid == 69183 and seq == 4 and arrival['actor'] == 5020000
                          and arrival['instance'] == 10810334 and arrival['territory'] == 818
                          and arrival['scenes'] == arrival['clips'] == [24] and not arrival['fade']
                          and 'move' not in arrival and departure['actor'] == 1030333
                          and departure['instance'] == 7937220 and departure['territory'] == 813
                          and departure['scenes'] == [30] and not departure['fade']
                          and departure['move']['pop'] == 7954162)
            _require((qid, seq) != (69183, 4) or bystanders, 'invalid MSQ linked voyage')
            _require((bystanders or departure['scenes'] == [arrival['scenes'][-1] + 1] or
                      departure['scenes'] == [arrival['scenes'][-1] + 2] and len(arrival['scenes']) == 1
                      and arrival['clips'] == arrival['scenes'] and not arrival['fade'] and 'move' not in arrival) and (
                     not arrival['fade'] or 'move' in arrival or len(arrival['scenes']) == 2)
                     and ('move' not in arrival or arrival['move']['territory'] == departure['territory']),
                     'invalid MSQ departure')
        else:
            gap = departure['scenes'][0] - arrival['scenes'][0]
            onward = (qid == 69318 and seq == 1 and op == 'talk' and arrival['actor'] == 1033888
                      and arrival['instance'] == 8370933 and arrival['territory'] == 844
                      and arrival['scenes'] == [3] and not arrival['clips'] and arrival['fade']
                      and arrival.get('prompt') == 'normal' and arrival.get('move', {}).get('pop') == 8401635
                      and arrival['move']['territory'] == 351 and departure['actor'] == 1030533
                      and departure['instance'] == 8049587 and departure['territory'] == 819
                      and departure['scenes'] == [10] and departure['fade']
                      and departure['move']['pop'] == 8011414)
            _require((qid, seq) != (69318, 1) or onward, 'invalid MSQ onward transfer')
            _require(onward or op == 'talk' and arrival['fade'] and gap == 2 and
                     arrival['scenes'] == [departure['scenes'][0]-2, departure['scenes'][0]-1] and
                     arrival['clips'] == arrival['scenes'][1:] and
                     arrival.get('move', {}).get('territory') == departure['territory'] or
                     op == 'complete' and not arrival['fade'] and 'move' not in arrival and
                     len(arrival['scenes']) == 2 and gap > 1 and arrival['clips'] == arrival['scenes'][-1:] or
                     op == 'complete' and len(arrival['scenes']) == 3 and
                     departure['scenes'][0] > arrival['scenes'][-1] and arrival['clips'] == arrival['scenes'][:1]
                     and arrival.get('move', {}).get('territory') == departure['territory'] or
                     len(arrival['scenes']) == 1 and gap > 0 and (
                     'move' not in arrival and (departure['fade'] or gap >= 2 and
                     (op == 'talk' or op == 'complete' and not arrival['fade'] and not arrival['clips']))
                     or gap == 1 and (arrival['clips'] == arrival['scenes'] or
                         qid == 67774 and op == 'talk' and arrival['fade'] and not arrival['clips']
                         and arrival['instance'] == 5861241 and arrival['scenes'] == [4]
                         and departure['instance'] == 5820725 and departure['move']['pop'] == 5821838
                         and arrival.get('move', {}).get('pop') == 5827491) and (
                         op == 'complete' and 'move' not in arrival or op == 'talk' and
                         arrival.get('move', {}).get('territory') == departure['territory'])),
                     'invalid MSQ return trip')
    elif op == 'arrival':
        site, = sites
        if qid == _LOAN_QUEST:
            _require(site == _RIDE_MARKERS.get(seq), 'wrong MSQ ride marker')
        _require('move' not in site or 'halfHeight' in site or
                 len(site['scenes']) == 1 and stage['seq'] == 1 and site['fade']
                 and site['move']['territory'] != site['territory'], 'missing MSQ departure')
    if multi:
        _require(len({s['actor'] for s in sites}) == len({s['instance'] for s in sites}) == len(sites)
                 and len({s['territory'] for s in sites}) == 1, 'duplicate or mixed MSQ targets')
        if op == 'deliver':
            _require(len({s['eventItem'] for s in sites}) == 1
                     and all((not s['fade'] or 'tradeCount' in s and s['fade'] == sites[0]['fade'])
                         and not s['clips'] and len(s['scenes']) == 2 for s in sites)
                     and len({n for s in sites for n in s['scenes']}) == 2*len(sites), 'ambiguous recipients')


_TARGET_FIELDS = ('UI8AL', 'UI8AH', 'UI8BL', 'UI8BH', 'UI8CL', 'UI8CH')


def _validate_site(qid, op, site, departure=None):
    if op in ('say', 'probe'):
        required = ('sayText sayMode sayHint sayRadius sayBit' if op == 'say' else 'probeItem radius')
        _require(_keys(site, 'kind actor instance territory position scenes clips fade ' + required)
                 and _point(site['position']) and all(_ident(site[k]) for k in ('actor','instance','territory'))
                 and _ids(site['scenes']) and len(site['scenes']) == 1 and site['scenes'][0] < 65536
                 and site['fade'] is False and site['clips'] in ([], site['scenes']), 'invalid signal site')
        if op == 'say':
            _require(site['kind'] in ('npc','eobj') and site['actor']//1000000 == (1 if site['kind']=='npc' else 2)
                     and type(site['sayRadius']) in (int,float) and site['sayRadius'] == 1
                     and site['sayMode'] == 'include' and _ident(site['sayBit']) and _ident(site['sayHint'])
                     and site['sayHint']+1 == site['scenes'][0] and type(site['sayText']) is str
                     and site['sayText'].strip() and site['sayText'].isprintable() and len(site['sayText']) <= 80,
                     'invalid speech site')
        else:
            _require(site['kind']=='probe' and site['actor']==5010000 and not site['clips']
                     and _ident(site['probeItem']) and 2000000 <= site['probeItem'] < 3000000
                     and _ident(site['radius']) and site['radius'] == (9 if qid == _LAMP_QUEST else 15),
                     'invalid probe site')
        return
    # A two-scene report may move after the final film. A prelude with the
    # reward in the film itself only authorizes a same-territory landing.
    report_film = (op == 'complete' and isinstance(site, dict) and site.get('kind') == 'npc'
                   and site.get('fade') is False and 'eventItem' not in site and 'prompt' not in site
                   and isinstance(site.get('scenes'), list) and len(site['scenes']) == 2
                   and _ident(site['scenes'][0]) and site['scenes'][1] == site['scenes'][0] + 1
                   and site.get('clips') == site['scenes'][1:])
    returning = (op == 'complete' and isinstance(departure, dict) and isinstance(site, dict)
                 and 'rewardScene' in site and 'prompt' not in site and 'eventItem' not in site
                 and isinstance(site.get('move'), dict) and site['move'].get('territory') == departure.get('territory')
                 and site.get('fade') is True and isinstance(site.get('scenes'), list) and len(site['scenes']) == 3
                 and site.get('clips') == site['scenes'][:1])
    keys = 'kind actor instance territory position scenes clips fade'
    if isinstance(site, dict) and 'selectItem' in site:
        keys += ' selectItem selectScene selectFrom selectCounter'
        _require(op in ('talk', 'interact') and _ident(site['selectItem'])
                 and 2_000_000 <= site['selectItem'] < 3_000_000 and _ident(site.get('selectScene'))
                 and _ident(site.get('selectFrom')) and site.get('selectCounter') in ('UI8BH', 'UI8CH')
                 and not {'move', 'snipeScene', 'prompt'}.intersection(site), 'invalid MSQ selection')
    if isinstance(site, dict) and 'snipeScene' in site:
        keys += ' snipeScene'
        if 'snipeAgain' in site:
            keys += ' snipeAgain'
        if 'consumeItem' in site:
            _require(op == 'talk' and site.get('kind') == 'npc' and _ident(site['consumeItem'])
                     and 2_000_000 <= site['consumeItem'] < 3_000_000, 'invalid MSQ consumable')
            keys += ' consumeItem'
    if isinstance(site, dict) and op == 'deliver' and 'tradeCount' in site:
        _require(op == 'deliver' and _ident(site['tradeCount']) and site['tradeCount'] <= 15
                 and site.get('tradeCounter') in ('UI8BH', 'UI8CH', 'UI8DH')
                 and _ident(site.get('heldFrom')) and len(site.get('scenes', [])) == 2
                 and not site.get('clips'), 'invalid MSQ trade quantity')
        keys += ' tradeCount tradeCounter heldFrom'
    if isinstance(site, dict) and 'flag' in site:
        _require((op in ('talk', 'wait') or op == 'deliver' and 'tradeCount' in site or op == 'interact' and 'selectItem' in site) and site['flag'] in _TARGET_FIELDS, 'invalid MSQ flag')
        keys += ' flag'
    if isinstance(site, dict) and 'prompt' in site:
        _require((op == 'talk' and site.get('kind') == 'npc' and site['prompt'] in ('flag', 'normal', 'direct'))
                 or (op in ('wait', 'complete') and site['prompt'] == 'normal'),
                 'invalid MSQ prompt')
        keys += ' prompt'
    timed_reward = op == 'complete' and isinstance(site, dict) and 'eventAction' in site
    if timed_reward:
        _require(_ident(site['eventAction']) and site.get('fade') is True and 'rewardScene' in site
                 and (site.get('kind') == 'eobj' and site['eventAction'] == 1 and 'move' in site
                      or site.get('kind') == 'npc' and site['eventAction'] == 26 and 'move' not in site)
                 and 'prompt' not in site and 'eventItem' not in site, 'invalid timed MSQ reward')
        keys += ' eventAction'
    if isinstance(site, dict) and 'rewardScene' in site:
        opening_film = (len(site.get('scenes', [])) == 2
                        and site.get('clips') == site['scenes'][:1] and 'eventItem' not in site
                        and 'prompt' not in site and site.get('move', {}).get('territory') == site['territory'])
        middle_film = (site.get('fade') is False and len(site.get('scenes', [])) == 3
                       and site.get('clips') == site['scenes'][1:2] and 'eventItem' not in site
                       and 'prompt' not in site and site.get('move', {}).get('territory') == site['territory'])
        _require(op == 'complete' and (timed_reward or site.get('kind') == 'npc' and ('move' not in site or 'prompt' in site or returning or report_film or opening_film or middle_film or
                 site.get('fade') is True and not site.get('clips') and 'eventItem' not in site))
                 and _ident(site['rewardScene']), 'invalid report prelude')
        keys += ' rewardScene'
        if 'tradeItems' in site:
            keys += ' tradeItems'
            _require(_ids(site['tradeItems']) and 1 <= len(site['tradeItems']) <= 2
                     and all(2_000_000 <= k < 3_000_000 for k in site['tradeItems'])
                     and not set(site).intersection(('eventItem', 'move', 'prompt')), 'invalid MSQ field trade')
        if 'eventItem' in site:
            keys += ' eventItem heldFrom'
            _require(_ident(site['eventItem']) and 2_000_000 <= site['eventItem'] < 3_000_000 and
                     _ident(site.get('heldFrom')) and site['heldFrom'] <= 255 and 'prompt' not in site,
                     'invalid MSQ report item')
            if 'collectSeq' in site:
                keys += ' collectSeq collectStart tradeCount'
                _require(_ident(site['collectSeq']) and site['collectSeq'] == site['heldFrom'] < 255
                         and _ident(site.get('tradeCount')) and type(site.get('collectStart')) is int
                         and 0 <= site['collectStart'] < site['tradeCount'] <= 15, 'invalid MSQ collection')
                if 'collectInstance' in site:
                    keys += ' collectInstance collectField'
                    _require(_ident(site['collectInstance']) and site.get('collectField') == 'UI8CL'
                             and site['collectStart'] == 0 and site['tradeCount'] == 1, 'invalid named pickup')
    if isinstance(site, dict) and 'move' in site:
        move = site['move']
        _require(_keys(move, 'territory pop position yaw')
                 and (op in ('talk', 'interact', 'wait', 'depart', 'arrival')
                      or op in ('accept', 'deliver') and site.get('kind') == 'npc'
                      or timed_reward and move['territory'] == site.get('territory')
                  or op == 'complete' and site.get('kind') == 'npc' and (returning or move['territory'] == site.get('territory')
                          or report_film and 'rewardScene' not in site
                          or site.get('prompt') == 'normal' and 'rewardScene' in site and site.get('fade') is True
                          and isinstance(site.get('scenes'), list) and len(site['scenes']) == 3
                          and site.get('clips') == site['scenes'][1:2]))
                 and _ident(move['territory']) and _ident(move['pop'])
                 and isinstance(move['position'], list) and len(move['position']) == 3
                 and all(type(x) in (int, float) and abs(x) < 100000 for x in move['position'])
                 and type(move['yaw']) in (float, int) and abs(move['yaw']) <= math.tau,
                 'invalid MSQ movement')
        keys += ' move'
    cylinder = op == 'arrival' and 'halfHeight' in site
    if cylinder:
        keys += ' radius halfHeight'
        if qid == _LOAN_QUEST:
            _require(departure is None and site in _RIDE_MARKERS.values(), 'invalid MSQ ride cylinder')
        else:
            _require(departure is None and _ident(site.get('radius')) and site['radius'] <= 145
                     and _ident(site.get('halfHeight')) and site['halfHeight'] <= 100
                     and site.get('move', {}).get('territory') == site['territory']
                     and len(site.get('scenes', [])) == 1
                     and site.get('clips') == ([] if site.get('fade') else site.get('scenes')), 'invalid MSQ cylinder')
    _require(_keys(site, keys + {'wait': ' eventAction', 'deliver': ' eventItem'}.get(op, ''))
             and (op != 'wait' or _ident(site['eventAction']) and site['eventAction'] in WAIT_SECONDS)
             and site['kind'] in ('npc', 'eobj', 'arrival') and _point(site['position'])
             and all(_ident(site[k]) for k in ('actor', 'territory', 'instance'))
             and (site['kind'] == 'arrival') == (op == 'arrival') == (site['actor'] == (5000000 if cylinder else ARRIVAL_LISTENER))
             and type(site['fade']) is bool and (site['kind'] == 'eobj') ==
             (op == 'interact' or op == 'wait' and site['eventAction'] not in (26, 35, 53, 72)
              or op == 'wait' and site['eventAction'] == 53 and isinstance(site.get('scenes'), list)
              and len(site['scenes']) == 3 and site['fade'] and not site['clips']
              or op == 'accept' and qid == 69312
              or op == 'complete' and qid in (67204, 68498, 68607, 69991, 70070)), 'invalid MSQ actor')
    if ('move' in site and op != 'arrival') or op == 'wait' or 'flag' in site:
        first_id = 1_000_000 if site['kind'] == 'npc' else 2_000_000
        _require(first_id <= site['actor'] < first_id + 1_000_000, 'invalid MSQ actor range')
    scenes, clips = site['scenes'], site['clips']
    _require(isinstance(scenes, list) and scenes
             and all(type(s) is int and 0 <= s < 65536 for s in scenes)
             and len(scenes) == len(set(scenes)) and isinstance(clips, list)
             and all(type(s) is int for s in clips)
             and [s for s in scenes if s in clips] == clips
             and ((scenes[0] == 0) if op == 'accept' else 0 not in scenes), 'invalid MSQ scenes')
    if op == 'wait' and site['eventAction'] in (20, 56):
        _require('move' not in site and 'prompt' not in site and
                 (len(scenes) == 1 and scenes == clips and not site['fade'] if site['eventAction'] == 20
                  else len(scenes) == 2 and scenes[1] == scenes[0]+1 and not clips and site['fade']),
                 'invalid concluding inspection')
    if op == 'arrival' and not cylinder:
        _require(len(scenes) == 1 and clips == ([] if site['fade'] else scenes)
                 and (site['fade'] or 'move' not in site)
                 or site['fade'] and 'move' not in site and scenes == [scenes[0], scenes[0]+1]
                 and clips == scenes[:1], 'invalid MSQ arrival')
    if 'move' in site and op in ('accept', 'deliver'):
        _require(clips == scenes[-1:] or ('tradeCount' in site or op == 'accept' and scenes == [0, 1]) and not clips
                 and site['fade'] and site['move']['territory'] != site['territory'],
                 'invalid MSQ offer or delivery movement')
    if 'selectItem' in site:
        first = site['selectScene']
        _require(not clips and scenes == list(range(first, first + (3 if site['fade'] else 2))),
                 'invalid picker continuation')
    if 'snipeScene' in site:
        aim = site['snipeScene']
        _require(_ident(aim) and aim > 1 and (op == 'interact' or
                 op == 'talk' and 'consumeItem' in site and not clips), 'invalid MSQ aim target')
        if 'snipeAgain' in site:
            _require(op == 'interact' and _ident(site['snipeAgain']) and site['snipeAgain'] == aim+2
                     and scenes == list(range(aim-1, aim+4)) and not clips and site['fade']
                     and 'move' not in site, 'invalid MSQ second aim')
        else:
            _require(scenes == [aim-1, aim, aim+1] and
                     (clips == [aim+1] and not site['fade'] and site.get('move', {}).get('territory') == site['territory']
                      or not clips and site['fade'] and 'move' not in site), 'invalid MSQ aim sequence')
    if op == 'wait' and site['kind'] == 'npc':
        _require(site['eventAction'] in (26, 35, 53, 72) and not clips
                 and (site['eventAction'] == 35 or site['fade'] == (site['eventAction'] == 53))
                 and not {'move', 'prompt'}.intersection(site) and ('flag' in site) == (site['eventAction'] == 26)
                 and scenes == [scenes[0], scenes[0]+1], 'invalid MSQ NPC wait')
    if op == 'depart':
        _require(site['kind'] == 'npc' and 'move' in site and len(scenes) == 1 and not clips, 'invalid MSQ guide')
    if op == 'deliver':
        first = scenes[0]
        _require(site['kind'] == 'npc' and _ident(site['eventItem']) and 2_000_000 <= site['eventItem'] < 3_000_000
                 and (scenes == [first, first+1] and (not clips or not site['fade'] and clips == [first+1])
                 or not site['fade'] and scenes == [first, first+1, first+2] and clips == [first+2]),
                 'invalid MSQ delivery')
    if 'prompt' in site:
        movie = scenes == [scenes[0], scenes[0]+1] and clips == scenes[1:]
        travel = ('move' in site and site['fade'] and site['prompt'] == 'normal'
                  and scenes == list(range(scenes[0], scenes[0]+3)))
        _require(op == 'talk' and (movie or travel and (clips == scenes[-1:]
                 or not clips and site['move']['territory'] == site['territory'])
                 or not clips and not site['fade'] and len(scenes) == 1
                 and site['prompt'] == ('direct' if 'move' in site else 'normal')
                 or site['prompt'] == 'normal' and not clips and site['fade']
                 and (len(scenes) == 1 and 'move' in site or
                      scenes == [scenes[0], scenes[0]+1] and 'move' not in site))
                 or op == 'wait' and (site['eventAction'] == 12 and site['fade']
                 or site['eventAction'] in (12, 13) and movie and 'move' in site)
                 and len(scenes) in (2, 3)
                 and scenes == sorted(scenes) and clips in ([], scenes[-1:])
                 or op == 'complete' and 'rewardScene' in site and (movie or site['fade'] and
                     scenes == list(range(scenes[0], scenes[0]+3)) and clips == scenes[1:2]),
                 'invalid MSQ prompt order')
    if 'rewardScene' in site:
        reward = site['rewardScene']
        _require(timed_reward and (site['eventAction'] == 1 and scenes == list(range(reward-3, reward+1)) and clips == [reward]
                                   or site['eventAction'] == 26 and scenes == [reward-1, reward] and not clips)
                 or not timed_reward and (scenes == [reward-1, reward] and (clips in ([], [reward]) or opening_film or
                 'eventItem' not in site and 'prompt' not in site and not site['fade'] and clips == [reward-1])
                 or 'eventItem' not in site and scenes == [reward-2, reward-1, reward]
                 and (returning or clips == [reward-1] or 'tradeItems' in site and (not clips or clips == [reward] and not site['fade']))
                 or 'eventItem' in site and scenes == [reward-2, reward-1, reward]
                 and clips == [reward] and not site['fade']), 'invalid MSQ report prelude')
    elif op == 'complete':
        _require(len(scenes) == 1 or (scenes == [scenes[0], scenes[0] + 1]
                 and scenes[-1] in clips), 'invalid MSQ report order')
    if op == 'accept':
        # This offer has exactly one acceptance (2), before a film (3) and a verified arrival.
        film_after = (qid == 70434 and scenes == [0, 1, 2, 3] and clips == [3] and site['fade']
                      and (site['actor'], site['instance'], site['territory']) == (1047521, 10306962, 1189)
                      and site.get('move', {}).get('pop') == 10307193 and site['move']['territory'] == 1189)
        _require(scenes == list(range(len(scenes))) and (len(scenes) <= 3 or film_after)
                 and (len(scenes) == 1) == (qid in (68064, 70905)), 'invalid MSQ offer order')


def _delivery_balances(steps):
    """Compute the quantity field from all still-required receivers, including later stages."""
    delivery = [st for st in steps if st['op'] == 'deliver']
    first = delivery[0]['sites'][0]
    start = first['heldFrom']
    left = sum(s.get('tradeCount', 0) for st in delivery for s in st['sites'])
    _require(0 < left <= 15 and start < delivery[0]['seq'] and all(
        st['op'] in ('accept', 'talk', 'complete', 'deliver') and 'departure' not in st and
        (st['op'] == 'deliver' or 'counter' not in st and all('eventItem' not in s for s in st['sites']))
        for st in steps), 'ambiguous split delivery')
    result = {}
    for st in steps:
        if not start <= st['seq'] <= delivery[-1]['seq']:
            continue
        field, units = 'UI8BH', 0
        if st['op'] == 'deliver':
            sites = st['sites']
            field = sites[0].get('tradeCounter')
            units = first['tradeCount']
            _require(all(s.get('tradeCount') == units and s.get('heldFrom') == start
                         and s['eventItem'] == first['eventItem'] and s.get('tradeCounter') == field
                         and field != s.get('flag') and ('flag' in s) == (len(sites) > 1)
                         for s in sites) and (len(sites) == 1 or st.get('counter') == ''),
                     'inconsistent split delivery')
        result[st['seq']] = (field, left, units)
        left -= units * len(st['sites'])
    _require(not left, 'missing delivery recipients')
    return result


def _validate_lamp(steps):
    # The probe and its timed pickup are separate journal operations. Only
    # ITEM1 goes to NpcTrade, even though GetEventItems still lists ITEM0.
    _require([(s['seq'], s['op']) for s in steps] == [
        (0, 'accept'), (1, 'talk'), (2, 'probe'), (3, 'wait'), (255, 'complete')]
        and all('counter' not in s and 'departure' not in s for s in steps), 'invalid lamp sequence')
    offer, guide, lamp, stone, report = (s['sites'][0] for s in steps)
    _require(offer == dict(kind='npc', actor=1019971, instance=6830040, territory=613,
                           position=[20.279, -197.563, -145.403], scenes=[0, 1], clips=[], fade=True)
             and guide == dict(kind='npc', actor=1019978, instance=6830086, territory=613,
                               position=[-227.861, -178.209, 185.763], scenes=[3], clips=[], fade=False)
             and lamp == dict(kind='probe', actor=5010000, instance=6980248, territory=613, position=_LAMP_POINT,
                              scenes=[7], clips=[], fade=False, probeItem=2002243, radius=9)
             and stone == dict(kind='eobj', actor=2007920, instance=6830082, territory=613, position=_LAMP_POINT,
                               scenes=[13, 14], clips=[], fade=False, eventAction=2)
             and report == dict(kind='npc', actor=1019978, instance=6830086, territory=613,
                                position=guide['position'], scenes=[19, 20], clips=[], fade=False,
                                rewardScene=20, eventItem=2002095, heldFrom=255), 'invalid lamp pickup or report')


def _validate_row(row):
    _require(_keys(row, 'id order name level category previous checks clears steps rewards')
             and _ident(row['id']) and _ident(row['order']) and _ident(row['level'])
             and row['level'] <= 100 and type(row['category']) is int and row['category'] == 142
             and isinstance(row['name'], str) and row['name'] and row['previous']
             and all(_ids(row[k]) for k in ('previous', 'checks', 'clears'))
             and row['id'] not in row['previous'], 'invalid MSQ identity or prerequisites')
    qid, steps, pay = row['id'], row['steps'], row['rewards']
    _require(row['checks'] == {66992: [66990, 66991], 70127: [65955]}.get(qid, [])
             and row['clears'] == ([59, 60, 61] if qid == 65899 else []), 'incorrect MSQ gates')
    _require(isinstance(steps, list) and len(steps) >= 2, 'missing MSQ steps')
    for stage in steps:
        _validate_stage(qid, stage)
    if qid in (_LOAN_QUEST, _RUBY_LESSON):
        _loan_guides(row)
    if qid == ESCORT:
        _require(all(s['op'] == 'blocked' for s in steps), 'escort must stay dedicated')
    seqs = [s['seq'] for s in steps]
    _require(seqs[0] == 0 and seqs[-1] == 255 and seqs == sorted(set(seqs)), 'MSQ stage order')
    if qid == _LAMP_QUEST and any(st['seq'] >= 2 and st['op'] != 'blocked' for st in steps):
        _validate_lamp(steps)
    elif any(st['op']=='probe' for st in steps):
        _require(sum(st['op']=='probe' for st in steps)==1 and all(
            st['op'] in ('accept','talk','probe','wait','complete') and 'counter' not in st
            and 'departure' not in st and not any(set(t).intersection(('eventItem','selectItem','consumeItem'))
                                                  for t in st['sites']) for st in steps), 'ambiguous probe inventory')
    for step in steps:
        if step['op'] == 'arrival' and 'departure' not in step and 'move' in step['sites'][0] and 'halfHeight' not in step['sites'][0]:
            _require(step['seq'] == 1 and steps[0]['sites'] and
                     step['sites'][0]['move']['territory'] == steps[0]['sites'][0]['territory'],
                     'entry must return to the origin')
    wild = [st for st in steps if st['op'] == 'wild']
    trades = [site['tradeItems'] for st in steps for site in st['sites'] if 'tradeItems' in site]
    if wild or trades:
        _require(len(wild) == 1 and steps[-2] is wild[0] and all(not st['block'] for st in steps)
                 and steps[-1]['op'] == 'complete' and len(steps[-1]['sites']) == 1
                 and all('eventItem' not in site for st in steps for site in st['sites'])
                 and (not trades or trades == [[t['item'] for t in wild[0]['objectives'] if t['item']]]),
                 'unpaired field turn-in')
    items = [site for st in steps for site in st['sites'] if 'eventItem' in site]
    consumes = [st for st in steps if any('consumeItem' in s for s in st['sites'])]
    selections = [st for st in steps if any('selectItem' in s for s in st['sites'])]
    if selections:
        selected = selections[0]
        use = selected['sites'][0]
        _require(len(selections) == 1 and not consumes and not items and not wild and 'selectItem' in use
                 and use['selectFrom'] in seqs and use['selectFrom'] <= selected['seq']
                 and use['selectCounter'] != selected.get('counter')
                 and all(s.get('flag') != use['selectCounter'] and all(s.get(k) == use[k] for k in
                         ('selectItem', 'selectCounter', 'selectFrom')) for s in selected['sites'])
                 and _ids([v for s in selected['sites'] for v in s['scenes']])
                 and all('departure' not in st and st['op'] in ('accept','talk','interact','arrival','wait','complete')
                         and (not use['selectFrom'] <= st['seq'] < selected['seq'] or 'counter' not in st)
                         for st in steps), 'ambiguous selected item')
    if consumes:
        _require(len(consumes) == 1 and not items and not wild and len(consumes[0]['sites']) == 1
                 and all(s['op'] in ('accept', 'talk', 'complete') and 'counter' not in s
                         and 'departure' not in s for s in steps), 'ambiguous MSQ consumable')
    if any('tradeCounter' in t for t in items):
        _delivery_balances(steps)
    else:
        _require(sum(any('eventItem' in site for site in st['sites']) for st in steps) <= 1,
                 'ambiguous MSQ item')
    if items and 'tradeCounter' not in items[0] and 'heldFrom' in items[0]:
        report = items[0]
        start = report['heldFrom']
        _require(start in seqs and all(st['op'] != 'blocked' and
                 (st['seq'] < start or 'departure' not in st and st['op'] != 'kill' and
                  ('counter' not in st or st['seq'] == start and
                   ('collectSeq' in report or st['op'] == 'talk' and st['counter'] == 'UI8AL'
                    and all('flag' not in a for a in st['sites']))))
                 for st in steps), 'ambiguous MSQ possession')
        if 'collectSeq' in report:
            source = next(st for st in steps if st['seq'] == start)
            field = report.get('collectField', 'UI8BH')
            _require('counter' in source and field != source['counter']
                     and all(t.get('flag') != field for t in source['sites']), 'conflicting collection field')
            if 'collectInstance' in report:
                _require(source['op'] == 'talk' and sum(t['instance'] == report['collectInstance']
                         for t in source['sites']) == 1, 'missing pickup contact')
            else:
                _require(source['op'] == 'wait' and source['counter'] == 'UI8AL'
                         and len(source['sites']) + report['collectStart'] == report['tradeCount'],
                         'invalid collection quantity')
    _require(_keys(pay, 'gil expFactor items optional block')
             and all(type(pay[k]) is int and pay[k] >= 0 for k in ('gil', 'expFactor'))
             and all(isinstance(pay[k], list) for k in ('items', 'optional'))
             and isinstance(pay['block'], str) and (not pay['block'] or steps[-1]['op'] == 'blocked'),
             'unsafe MSQ reward')
    for item in pay['items'] + pay['optional']:
        _require(_keys(item, 'id count hq') and _ident(item['id']) and _ident(item['count'])
                 and type(item['hq']) is bool, 'invalid MSQ item')


def load_manifest(directory):
    """Validate the entire pinned bundle, with no environment or journal changes."""
    directory = Path(directory)
    _require(not directory.is_symlink(), 'linked MSQ directory')
    index = _source(directory / 'index.json', INDEX_SHA256)
    _require(_keys(index, 'schema count versions') and type(index['schema']) is int and index['schema'] == 1
             and type(index['count']) is int and index['count'] == sum(COUNTS.values())
             and isinstance(index['versions'], list) and len(index['versions']) == len(COUNTS), 'invalid MSQ index')
    rows = {}
    orders = set()
    for name, ref in zip(COUNTS, index['versions']):
        _require(_keys(ref, 'version count sha256') and ref['version'] == name
                 and type(ref['count']) is int and ref['count'] == COUNTS[name], 'invalid MSQ version')
        doc = _source(directory / (name + '.json'), ref['sha256'])
        _require(_keys(doc, 'schema version quests') and type(doc['schema']) is int and doc['schema'] == 1
                 and doc['version'] == name and isinstance(doc['quests'], list)
                 and len(doc['quests']) == ref['count'], 'invalid MSQ segment')
        for row in doc['quests']:
            _validate_row(row)
            _require(row['id'] not in rows and row['order'] not in orders, 'duplicate MSQ entry')
            rows[row['id']] = row
            orders.add(row['order'])
    _require(ESCORT in rows and len(rows) == index['count'], 'incomplete MSQ coverage')
    return rows


@lru_cache(maxsize=1)
def _reserved(directory, digest):
    return frozenset(load_manifest(directory)) - {ESCORT}


def reserved_ids():
    return _reserved(DIRECTORY, INDEX_SHA256) if enabled() else frozenset()


@lru_cache(maxsize=1)
def _hunt_models(directory, digest):
    # Do not modify the global base table. The same base may have unrelated
    # ambient names. Only the full territory/base/name triple is projected.
    result = {}
    for row in load_manifest(directory).values():
        for stage in row['steps']:
            if stage['op'] != 'kill':
                continue
            for site in stage['sites']:
                e = site['enemy']
                key = site['territory'], site['actor'], e['nameId']
                model = e['model'], e['scale'], e.get('appearance')
                _require(result.setdefault(key, model) == model, 'ambiguous MSQ enemy model')
    return result


@lru_cache(maxsize=1)
def _human_appearances(directory):
    rows = _source(directory.parents[1] / 'bnpc-models.json',
                   'cc61ac4b6edafd17a863be9576b8bb4df2bdea77ce2540af166fc5573f6bd1a9')['bases']
    return {key: rows[str(base)] for key, base in _HUMAN_ROWS.items()}


def hunt_model(territory, base, name):
    item = _hunt_models(DIRECTORY, INDEX_SHA256).get((territory, base, name)) if enabled() else None
    if item and item[2] is not None:
        return deepcopy(item[2])
    if item and item[0] == 0:
        return deepcopy(_human_appearances(DIRECTORY)[territory, base, name])
    return dict(modelChara=item[0], modelType=3, scale=item[1]) if item else {}


def _plan(row):
    """Expose this same plan to journal, NPC visibility and the event-object resolver."""
    steps = []
    remount = _loan_guides(row)
    for st in row['steps']:
        typ = {'complete': 'report', 'interact': 'interact-eobj', 'wait': 'wait-at-location', 'mixed': 'batch-mixed',
               'deliver': 'deliver-item'}.get(st['op'], st['op'])
        s = dict(seq=st['seq'], type=typ, targetEnpc=[], targetEobj=[], scenes=[], block=st['block'])
        if st['op'] == 'kill':
            for enemy in st['sites']:
                if 'subdueItem' in enemy['enemy']:
                    s['eventItemId'] = enemy['enemy']['subdueItem']
                    break
        if 'counter' in st:
            s['counter'] = st['counter']
        per_site = st['op'] == 'mixed' or len({s.get('eventAction') for s in st['sites']}) > 1
        for site in st.get('triggers', st['sites']):
            target = dict(territoryId=site['territory'], levelRow=site['instance'], position=site['position'])
            if per_site and 'eventAction' in site:
                target['eventActionId'] = site['eventAction']
            elif 'eventAction' in site:
                s['eventActionId'] = site['eventAction']
            if site['kind'] == 'enemy':
                # Host-only. Never turn a monster into a clickable objective.
                continue
            if site['kind'] == 'npc':
                s['targetEnpc'].append(dict(target, enpcBaseId=site['actor']))
                if 'eventItem' in site:
                    s['eventItemId'] = site['eventItem']
            elif site['kind'] == 'arrival':
                s.update(listener=site['actor'], arrivalTerritory=site['territory'], **target)
            elif site['kind'] == 'probe':
                s.update(listener=site['actor'], eventItemId=site['probeItem'], **target)
            else:
                s['targetEobj'].append(dict(target, eobjId=site['actor']))
            s['scenes'].extend(site['scenes'])
        guide = st.get('departure') or remount.get(st['seq'])
        if guide:
            # The guide shares the current slot, never the completion scene.
            s['targetEnpc'].append(dict(territoryId=guide['territory'], levelRow=guide['instance'],
                                        position=guide['position'], enpcBaseId=guide['actor']))
        steps.append(s)
    pay = row['rewards']

    def items(key):
        return [dict(itemId=r['id'], count=r['count'], hq=r['hq']) for r in pay[key]]

    return dict(questId=row['id'], level=row['level'], name=row['name'], steps=steps,
                trial=dict(source='msq-batch', requires='OF_MSQ_BATCH'),
                requirements=dict(previous=row['previous'], previousJoin='all', startClassJobId=0),
                rewards=dict(gil=pay['gil'], expFactor=pay['expFactor'],
                             items=items('items'), optionalItems=items('optional')))


def apply(plans, log=None):
    if not enabled() or not getattr(plans, 'scenes_new', False) or hasattr(plans, 'msq_runtime'):
        return []
    rows = load_manifest(DIRECTORY)
    del rows[ESCORT]
    _require(not rows.keys() & plans.quests.keys(), 'MSQ batch overlaps existing plans')
    compiled = {q: _plan(row) for q, row in rows.items()}
    plans.msq_runtime = MsqRuntime(rows)
    plans.quests.update(compiled)
    if log:
        log('MSQ batch installed: %d registered, dedicated escort excluded' % len(rows))
    return list(rows)


def _at(point, site, limit):
    return _point(point) and math.dist(point, site['position']) <= limit


# The TC layout pins these two NPCs without a corresponding Level row.
# A search circle's centre must never replace the actual interaction point.
_LAYOUT_CONTACTS = {
    (614, 1019297, 6844068): (68607, 'QST_ENPC_004_HANDLER', 'generic', 'standing'),
    (1191, 1054612, 11860973): (70908, 'QST_KinGmi109_001', 'quest', 'quest-gated'),
}


def _layout_contact(n, site):
    pin = _LAYOUT_CONTACTS.get((site['territory'], site['actor'], site['instance']))
    if not pin:
        return False
    quest, layer, group, policy = pin
    gate = n.get('spawn') or {}
    return ('levelRow' in n and n['levelRow'] is None
            and n.get('layer') == layer and n.get('layerClass') == group
            and (n.get('evidence') or {}).get('position') == 'client-layout'
            and gate.get('policy') == policy and gate.get('questIds') == ([quest] if policy == 'quest-gated' else [])
            and any(h.get('kind') == 'Quest' and h.get('handlerId') == h.get('questId') == quest
                    and h.get('role') == 'involved' and h.get('evidence') == 'client-sheet'
                    for h in n.get('handlers') or ()))


def _same_actor(table, n, site):
    if not n or n.get('instanceId') != site['instance'] or table.territory != site['territory']:
        return False
    if site['kind'] == 'npc':
        lr = n.get('levelRow') or {}
        if table.by_instance.get(site['instance']) is not n or n.get('enpcBaseId') != site['actor']:
            return False
        if (lr.get('row') != site['instance'] or lr.get('territory') != site['territory']) and not _layout_contact(n, site):
            return False
    elif n.get('eobjBaseId') != site['actor']:
        return False
    return _at(n.get('position'), site, .02)


def _special_issuer(table, n, site):
    return ((table.territory, n.get('enpcBaseId'), n.get('instanceId')) == (132, 1012398, 5859940)
            and _same_actor(table, n, site)
            and n['spawn'].get('policy') == 'quest-gated'
            and n['spawn'].get('questIds') == [67188, 67190]
            and any(h.get('kind') == 'Quest' and h.get('handlerId') == h.get('questId') == 67189
                    and h.get('role') == 'issuer+target' and h.get('evidence') == 'client-sheet'
                    for h in n.get('handlers', [])))


def _object_row(table, site):
    rows = [r for r in table.doc.get('eobjs', []) if r.get('instanceId') == site['instance']]
    return rows[0] if len(rows) == 1 and _same_actor(table, rows[0], site) else None


def _target(table, s, site):
    kind, inst = site['kind'], site['instance']
    if type(s.target) is not int or s.ctx.get('carrier'):
        return False
    if s.target == ((1 << 32) | inst):
        return True
    spawned = table.spawned.get(s.target)
    return (s.target not in (site['actor'], inst) and table.entity_of.get((kind, inst)) == s.target
            and spawned and spawned[0] == kind and _same_actor(table, spawned[1], site))


def _action(stage, site):
    if site is stage.get('remount'):
        return 'remount'
    if 'triggers' in stage:
        return 'talk' if site['kind'] == 'npc' else 'interact'
    if stage['op'] == 'mixed':
        return 'wait' if 'eventAction' in site else 'talk'
    return 'depart' if site is stage.get('departure') else stage['op']


def _interaction(stage, site=None):
    if site is None:
        site, = stage['sites']
    op, order, clips = _action(stage, site), site['scenes'], site['clips']
    plan, scenes = [], []
    for i, n in enumerate(order):
        role = ('offer' if not i and op == 'accept'
                else 'reward' if op == 'complete' and n == site.get('rewardScene', order[0])
                else 'cutscene' if n in clips else 'talk' if op == 'accept' and len(order) == 4 and i == 1
                else 'accepted' if op == 'accept' else 'talk')
        trade = ('eventItem' in site or 'tradeItems' in site) and i == 0
        explicit = 'eventItem' in site or 'tradeItems' in site or site.get('prompt') == 'flag'
        when = dict(returnIndex=0, op='==', value=1) if explicit and i == 1 else None
        if 'selectItem' in site and i == 1:
            when = dict(returnIndex=0, op='==', value=site['selectItem'])
        plan.append(dict(scene=n, playAfter=order[i-1] if i else None, when=when))
        scenes.append(dict(scene=n, role='item-hand-over' if trade else role, isCutscene=n in clips,
                           cutscenes=[], handsOverItems=trade,
                           fadeOutWithoutFadeIn=site['fade'] and n == order[-1]))
    interaction = dict(sequence=stage['seq'], stepType=op, actor=dict(id=site['actor'], kind=site['kind']),
                       headScene=order[0] if order else None, playPlan=plan, scenes=scenes, completesStep=False)
    if 'tradeItems' in site:
        interaction.update(handsOverItems=True, tradeItems=[dict(eventItemId=k) for k in site['tradeItems']])
    elif 'eventItem' in site:
        item = dict(eventItemId=site['eventItem'])
        if 'tradeCount' in site:
            item['count'] = site['tradeCount']
        interaction.update(handsOverItems=True, tradeItems=[item])
    return interaction


def _object_on():
    return os.environ.get('OF_QUEST_EOBJ') == '1' and os.environ.get('OF_QUEST_EOBJ_SPAWN') == '1'


def _valid_slot(slot):
    return type(slot) is int and 0 <= slot < 30


def _wave_ready(sites, enemy, seen):
    return all(s['instance'] in seen for s in sites if s['enemy']['range'] == enemy['range']
               and s['enemy']['wave'] < enemy['wave'])


def _trigger_progress(stage, seen, values, held, counters):
    # The journal mixes authorized object instances with actual enemy deaths.
    # A search without enemies settles on its own trigger, never on an empty list.
    sites, triggers = stage['sites'], stage['triggers']
    if (not _ids(seen) or seen != sorted(seen) or not set(seen) <= {s['instance'] for s in sites + triggers}
            or len(seen) == len(sites) + len(triggers)):
        return None
    expected = {'UI8CL': 1} if any('subdueItem' in s['enemy'] for s in sites) else {}
    cleared = 0
    for trigger in triggers:
        key = trigger['instance']
        group = [s for s in sites if s['enemy']['range'] == key]
        dead = sum(s['instance'] in seen for s in group)
        if dead and (key not in seen or any(s['instance'] in seen and not _wave_ready(group, s['enemy'], seen)
                                           for s in group)):
            return None
        if 'searchCounter' in trigger:
            expected[trigger['searchCounter']] = int(key in seen)
        if group and _hunt_meter(group[0]['enemy']):
            expected[_hunt_meter(group[0]['enemy'])] = dead
        cleared += key in seen and dead == len(group)
    if 'huntGroupCounter' in stage:
        expected[stage['huntGroupCounter']] = cleared
    if counters is not None and (
            any(type(v) is not int or expected.get(k) != v for k, v in counters.items())
            or any(counters.get(k, 0) != v for k, v in expected.items())):
        return None
    if type(held) is not int or held != expected.get('UI8BH', 0):
        return None
    packed = [0]*6
    for i, field in enumerate(_TARGET_FIELDS):
        packed[i//2] |= expected.get(field, 0) << (4 * (i%2))
    return tuple(seen) if packed == values else None


def _collection_change(q, active, entry, tool, zone):
    rule = {67150: (3, 4, 0, 398), 68847: (1, 2, 2002572, 816), 69957: (2, 255, 2003232, 961)}.get(q)
    if not rule or (active.get('seq'), tool, zone) != (rule[0], rule[2], rule[3]):
        return False
    if q == 69957 and active.get('vars') == [0, 0, 16, 0, 0, 0]:
        return (entry.get('seq') == 2 and entry.get('vars') == [16, 0, 17, 0, 0, 0]
                and entry.get('counters') == {'UI8AH': 1, 'UI8CH': 1, 'UI8CL': 1})
    if q == 69957 and active.get('vars') != [16, 0, 17, 0, 0, 0]:
        return False
    qty = 2 if q == 69957 else 1
    return (entry.get('seq') == rule[1] and entry.get('vars') == [0, qty << 4, 0, 0, 0, 0]
            and entry.get('counters') == {'UI8BH': qty})


def _progress(stage, entry, *, reply=False):
    """Return the exact credited instances, or None for inconsistent journal state."""
    values = entry.get('vars')
    if not isinstance(values, list) or len(values) != 6 or any(type(v) is not int for v in values):
        return None
    # Login snapshots keep just this counter alongside the packed QuestWork bytes.
    held = entry.get('batchHeld', 0)
    if reply:
        counters = entry.get('counters', {})
        if not isinstance(counters, dict):
            return None
        held = counters.get('UI8BH', 0)
    if stage and stage.get('captureReport'):
        return () if (values == [0, 32, 0, 0, 0, 0] and not entry.get('batchSeen')
                      and (not reply or counters == {'UI8BH': 2})) else None
    if stage and 'objectives' in stage:
        if 'batchSeen' in entry:
            return None
        valid = _wild_counts(stage, values, held, counters if reply else None)
        if valid is None or stage['op'] == 'wild' and all(
                valid.get(t['counter']) == t['quantity'] for t in stage['objectives']):
            return None
        return ()
    if stage and stage['op'] == 'kill':
        sites = stage['sites']
        seen = entry.get('batchSeen', [])
        if 'triggers' in stage:
            return _trigger_progress(stage, seen, values, held, counters if reply else None)
        if (not _ids(seen) or seen != sorted(seen) or len(seen) >= len(sites)
                or not set(seen) <= {s['instance'] for s in sites}):
            return None
        expected = {}
        for s in sites:
            if s['instance'] in seen:
                enemy = s['enemy']
                if not _wave_ready(sites, enemy, seen):
                    return None
                key = enemy['counter']
                if key:
                    expected[key] = expected.get(key, 0) + 1
        al, bh = expected.get('UI8AL', 0), expected.get('UI8BH', 0)
        if (type(held) is not int or held != bh or values != [al, bh << 4, 0, 0, 0, 0]
                or reply and (counters != expected or any(type(v) is not int for v in counters.values()))):
            return None
        return tuple(seen)
    seen, packed = (), 0
    if 'batchSeen' in entry:
        seen = entry['batchSeen']
        if (not stage or 'counter' not in stage or not _ids(seen) or not 0 < len(seen) < len(stage['sites'])
                or seen != sorted(seen) or not set(seen) <= {s['instance'] for s in stage['sites']}):
            return None
    if stage and ('batchSelection' in stage or 'batchDelivery' in stage or 'batchCollection' in stage
                  or 'batchKeys' in stage
                  or 'counter' in stage and 'flag' in stage['sites'][0]):
        # Some dialogues pack independent flags into the same six bytes used by
        # delivery quantities. The journal and its credited instances must agree.
        expected = dict(stage.get('batchKeys', {}))
        if 'batchKeys' in stage and reply and 'batchHeld' in entry:
            return None
        for site in stage['sites']:
            if 'flag' in site:
                key = site['flag']
                expected[key] = expected.get(key, 0) + int(site['instance'] in seen)
        if 'batchDelivery' in stage:
            var, total, units = stage['batchDelivery']
            expected[var] = total - len(seen) * units
        if 'batchCollection' in stage:
            var, initial, source = stage['batchCollection']
            expected[var] = initial + (int(source in seen) if source else len(seen))
        if 'batchSelection' in stage:
            var, count = stage['batchSelection']
            expected[var] = count - len(seen)
        if stage.get('counter'):
            expected[stage['counter']] = len(seen)
        if (type(held) is not int or held != expected.get('UI8BH', 0)
                or reply and (any(type(v) is not int or expected.get(k) != v for k, v in counters.items())
                              or any(counters.get(k, 0) != v for k, v in expected.items()))):
            return None
        raw = [0] * 6
        for i, field in enumerate((*_TARGET_FIELDS, 'UI8DL', 'UI8DH')):
            raw[i // 2] |= expected.get(field, 0) << (4 * (i % 2))
        return tuple(seen) if values == raw else None
    if seen:
        packed = len(seen) << (4 if stage['counter'] == 'UI8AH' else 0)
        if reply and counters.get(stage['counter']) != len(seen):
            return None
    remaining = 0
    if stage and stage['op'] == 'deliver':
        remaining = len(stage['sites']) - len(seen)
    elif stage and (stage.get('batchItem') or any('eventItem' in site for site in stage['sites'])):
        remaining = 1
    if type(held) is not int or held != remaining:
        return None
    return tuple(seen) if values == [packed, remaining << 4, 0, 0, 0, 0] else None


def _unchanged_arrival(stage, old, entry):
    """Depart and remount only echo the current journal slot. Arrival earns the next sequence."""
    return (entry['seq'] == stage['seq'] and _progress(stage, old) == ()
            and _progress(stage, entry, reply=True) == ()
            and entry.get('counters', {}) == ({'UI8BH': 0} if 'batchHeld' in old else {})
            and 'batchHeld' not in entry
            and entry.get('reportEmoteConfirmed', False) is old.get('reportEmoteConfirmed', False)
            and all(type(entry.get(k, 0)) is int and entry.get(k, 0) == old.get(k, 0)
                    for k in ('flags', 'acceptJob', 'markerA', 'markerB')))


class MsqRuntime:
    def __init__(self, routes):
        _require(ESCORT not in routes, 'escort collision')
        self.routes = routes
        self.stages = {(q, st['seq']): st for q, r in routes.items() for st in r['steps']}
        if (self.stages.get((67150, 1), {}).get('block') == 'objective-quantity'
                and self.stages.get((67150, 3), {}).get('block') == 'kill'
                and self.stages.get((67150, 4), {}).get('block') == 'deliver-item'):
            contacts = [(1011928, 5802613, [73.204, -49.196, -139.04], 7),
                        (1011929, 5802616, [70.848, -49.241, -141.558], 8),
                        (1011930, 5802668, [81.51, -49.236, -150.035], 9)]
            sites = [dict(kind='npc', actor=a, instance=i, territory=398, position=xyz,
                          scenes=[scene], clips=[], fade=False) for a, i, xyz, scene in contacts]
            self.stages[67150, 1] = dict(seq=1, op='talk', counter='UI8AL', sites=sites, block='')
            site = dict(kind='npc', actor=1011931, instance=5802670, territory=398,
                        position=[56.851, -49.922, -135.908], scenes=[27, 28], clips=[], fade=False, eventItem=2001579)
            self.stages[67150, 4] = dict(seq=4, op='deliver', sites=[site], block='')
        if (self.stages.get((68847, 1), {}).get('block') == 'kill'
                and self.stages.get((68847, 2), {}).get('block') == 'deliver-item'):
            site = dict(kind='npc', actor=1029017, instance=7921732, territory=816,
                        position=[-645.0, 35.862, -223.09], scenes=[13], clips=[], fade=False, eventItem=2002573)
            self.stages[68847, 2] = dict(seq=2, op='deliver', sites=[site], block='')
        if (self.stages.get((68844, 1), {}).get('block') == 'kill'
                and self.stages.get((68844, 255), {}).get('block') == 'site-report-handover'):
            site = dict(kind='npc', actor=1027655, instance=7803868, territory=816,
                        position=[-424.647, 60.464, 490.093], scenes=[11, 12], clips=[],
                        fade=False, rewardScene=12, eventItem=2002535, tradeCount=2)
            self.stages[68844, 255] = dict(seq=255, op='complete', sites=[site], block='', captureReport=True)
        if (self.stages.get((70461, 3), {}).get('block') == 'kill'
                and self.stages.get((70461, 4), {}).get('block') == 'deliver-item'
                and self.stages.get((70461, 5), {}).get('block') == 'scene-unbound'):
            site = dict(kind='npc', actor=1047356, instance=10443232, territory=1190,
                        position=[-226.124, 0.809, 74.388], scenes=[35, 36], clips=[], fade=False, eventItem=2003508)
            self.stages[70461, 4] = dict(seq=4, op='deliver', sites=[site], block='')
            site = dict(kind='npc', actor=1046979, instance=10443308, territory=1190,
                        position=[-156.648, 15.936, -311.015], scenes=[42], clips=[], fade=False)
            self.stages[70461, 5] = dict(seq=5, op='talk', sites=[site], block='')
        if (self.stages.get((69957, 2), {}).get('block') == 'kill'
                and self.stages.get((69957, 255), {}).get('block') == 'site-report-handover'):
            site = dict(kind='npc', actor=1039998, instance=8960221, territory=961,
                        position=[206.063, 20.562, 629.153], scenes=[13, 14, 15], clips=[],
                        fade=True, rewardScene=15, eventItem=2003233, tradeCount=2)
            self.stages[69957, 255] = dict(seq=255, op='complete', sites=[site], block='', captureReport=True)
        self.range_zones = frozenset(s['territory'] for st in self.stages.values() if st['op'] == 'arrival'
                                     for s in st['sites'] if 'halfHeight' in s)
        # Keep derived journal state out of the signed route and the player's regular inventory.
        for q, row in routes.items():
            for seq, guide in _loan_guides(row).items():
                self.stages[q, seq] = dict(self.stages[q, seq], remount=guide)
            if any('tradeCounter' in t for st in row['steps'] for t in st['sites']):
                for seq, balance in _delivery_balances(row['steps']).items():
                    self.stages[q, seq] = dict(self.stages[q, seq], batchDelivery=balance)
            if row['steps'][-2]['op'] == 'wild':
                self.stages[q, 255] = dict(row['steps'][-1], objectives=row['steps'][-2]['objectives'])
            for stage in row['steps']:
                if stage['sites'] and 'selectItem' in stage['sites'][0]:
                    item = stage['sites'][0]
                    for st in row['steps']:
                        if item['selectFrom'] <= st['seq'] <= stage['seq']:
                            self.stages[q, st['seq']] = dict(st, batchSelection=(item['selectCounter'], len(stage['sites'])))
                for site in stage['sites']:
                    if 'consumeItem' in site:
                        for st in row['steps']:
                            if 0 < st['seq'] <= stage['seq']:
                                self.stages[q, st['seq']] = dict(st, batchItem=site['consumeItem'])
            for use in row['steps']:
                if use['op'] == 'probe':
                    for st in row['steps'][1:]:
                        active = dict(st)
                        if q == _LAMP_QUEST:
                            # Keep the lamp when the second item takes UI8BH.
                            seq = st['seq']
                            active['batchKeys'] = ({'UI8BH': 1} if seq <= use['seq'] else
                                                   {'UI8BL': 1, 'UI8BH': 1} if seq == 255 else {'UI8BL': 1})
                        if q != _LAMP_QUEST or st['seq'] <= use['seq']:
                            active['batchItem'] = use['sites'][0]['probeItem']
                        self.stages[q, st['seq']] = active
            for receiver in row['steps'][-1]['sites']:
                if 'heldFrom' in receiver:
                    for st in row['steps']:
                        if 'collectSeq' in receiver and st['seq'] >= receiver['collectSeq']:
                            balance = ((receiver.get('collectField', 'UI8BH'), receiver['collectStart'],
                                        receiver.get('collectInstance', 0)) if st['seq'] == receiver['collectSeq']
                                       else ('UI8BH', receiver['tradeCount'], 0))
                            self.stages[q, st['seq']] = dict(st, batchCollection=balance)
                        elif receiver['heldFrom'] <= st['seq'] < 255:
                            self.stages[q, st['seq']] = dict(st, batchItem=receiver['eventItem'])
        self.multi_objects = frozenset((q, s['instance']) for (q, _), st in self.stages.items()
                                       if 'triggers' in st or 'counter' in st
                                       for s in st.get('triggers', st['sites']) if s['kind'] == 'eobj')

    def __contains__(self, qid):
        return type(qid) is int and qid in self.routes

    def _qualified(self, m, q):
        row = self.routes[q]
        done = m.completed
        return (enabled() and q not in done and type(m.job_id) is int and m.job_id in BATTLE_JOBS
                and type(m.level) is int and row['level'] <= m.level <= 100 and set(row['previous']) <= done)

    def _offer_checks(self, m, q):
        row, done = self.routes[q], m.completed
        return (not set(row['checks']).intersection(m.active)
                and set(row['clears']).issubset(getattr(m, 'duty_clears', ()))
                and (q not in (67199, 69307) or bool(done.intersection((66236, 66237, 66238))))
                and (q != 69307 or 66031 in done))

    def eligible(self, m, q):
        if q not in self or q in m.active or len(m.active) >= 30 or not self._qualified(m, q):
            return False
        if not self._offer_checks(m, q):
            return False
        if getattr(m, 'offers_job', None) is not None and (m.offers_job != m.job_id or q in m.class_blocked):
            return False
        if q in (70401, 70407):
            other = range(70407, 70414) if q == 70401 else range(70401, 70407)
            if other[-1] not in m.completed and any(i in m.completed or i in m.active for i in other):
                return False
        st = self.stages[q, 0]
        return st['op'] == 'accept' and (st['sites'][0]['kind'] == 'npc' or _object_on())

    def visible_ids(self, table, n, existing, mirror):
        if (n.get('instanceId') == 5859940 and 67189 not in existing and self.eligible(mirror, 67189)
                and _special_issuer(table, n, self.stages[67189, 0]['sites'][0])):
            return [*existing, 67189]
        # Drop only this quest's hint. Other quests and standing NPCs keep their visibility.
        return [q for q in existing if not self.credited(mirror, q, n.get('instanceId'))]

    def credited(self, mirror, q, instance):
        active = mirror.active.get(q)
        if not active or q not in self or 'batchSeen' not in active:
            return False
        stage = self.stages.get((q, active['seq']))
        return instance in (_progress(stage, active) or ())

    def _current(self, flow, q):
        if not enabled() or not flow.scene_docs or q not in self:
            return None
        m = flow.mirror
        if q not in m.active:
            return self.stages[q, 0] if self.eligible(m, q) else None
        a = m.active[q]
        seq = a.get('seq')
        if not _ident(seq) or not _valid_slot(a.get('slot')) or not self._qualified(m, q):
            return None
        if q == 69186 and seq == 255 and not m.completed.intersection((68784, 68808, 68814, 69164)):
            return None
        if q == _RUBY_LESSON and os.environ.get('OF_DIVE') != '1':
            return None
        stage = self.stages.get((q, seq))
        return stage if stage and _progress(stage, a) is not None else None

    def subdue(self, flow, item, target):
        """Identify a journal target. The host alone can attest to its downed state."""
        if not isinstance(target, str) or len(target) > 96 or type(item) is not int:
            return None
        if item in (2002572, 2003232) and enabled() and target:
            q, seq, zone = (68847, 1, 816) if item == 2002572 else (69957, 2, 961)
            if q in self and flow.table.territory == zone and flow.mirror.active.get(q, {}).get('seq') == seq:
                return dict(type='quest-subdue', subdueItem=item, target=target)
            return None
        m = re.fullmatch(r'qq([1-9][0-9]*)\.([1-9][0-9]*)\.([1-9][0-9]*)\.[1-9][0-9]*', target)
        if not m:
            return None
        q, seq, row = map(int, m.groups())
        stage = self._current(flow, q) if q in self else None
        if not stage or stage['op'] != 'kill' or stage['seq'] != seq or 'triggers' not in stage:
            return None
        seen = _progress(stage, flow.mirror.active[q])
        if seen is None or row in seen:
            return None
        for site in stage['sites']:
            e = site['enemy']
            if (site['instance'] == row and site['territory'] == flow.table.territory
                    and e.get('subdueItem') == item and e['range'] in seen):
                return dict(type='quest-subdue', questId=q, seq=seq, instance=row, subdueItem=item, target=target)
        return None

    def hunt_update(self, flow, message, entry):
        """Only a verified defeat or subdue receipt can change an active encounter in the mirror."""
        q, row = entry.get('quest'), message.get('hunt')
        if (q not in self or type(row) is not int or not 0 < row < 2**63 or message.get('reward') or message.get('cleared')
                or message.get('completeFlag') or message.get('accepted', True) is not True
                or message.get('questId', q) != q):
            return False
        current = self._current(flow, q)
        active = flow.mirror.active.get(q)
        if (not active or not current or current['op'] not in ('kill', 'wild') or not _valid_slot(entry.get('slot'))
                or entry['slot'] != active['slot'] or not _ident(entry.get('seq'))):
            return False
        if current['op'] == 'wild':
            return _wild_change(current, active, entry, message, self.stages.get((q, 255)), flow.table.territory)
        if not _ident(row) or 'wild' in message:
            return False
        seen = _progress(current, active)
        sites = current['sites']
        site = next((s for s in sites if s['instance'] == row), None)
        if (seen is None or not site or flow.table.territory != site['territory'] or row in seen
                or 'triggers' in current and site['enemy']['range'] not in seen
                or not _wave_ready(sites, site['enemy'], seen)):
            return False
        if 'subdueItem' in site['enemy']:
            frame = self.subdue(flow, message.get('subdueItem'), message.get('target'))
            if not frame or frame['questId'] != q or frame['instance'] != row:
                return False
        elif 'subdueItem' in message:
            return False
        if any(s['instance'] != row and s['instance'] not in seen for s in sites + current.get('triggers', [])):
            return (entry['seq'] == current['seq'] and
                    _progress(current, entry, reply=True) == tuple(sorted((*seen, row))))
        nxt = self.stages.get((q, flow.plans.next_seq(q, current['seq'])))
        return bool(nxt and nxt['seq'] == entry['seq'] and _progress(nxt, entry, reply=True) == ())

    def _arrival_candidate(self, flow, *, within=False):
        """A territory callback and a position trigger are different authorities."""
        match = None
        for q in flow.mirror.active:
            stage = self._current(flow, q)
            if not stage or stage['op'] != 'arrival':
                continue
            site, = stage['sites']
            if site['territory'] != flow.table.territory or ('halfHeight' in site) != within:
                continue
            if within:
                point = getattr(flow, 'attune_position', None)
                if not _point(point) or 'remount' in stage and not _on_mount(flow, 198):
                    continue
                dx, dy, dz = (a-b for a,b in zip(point, site['position']))
                if abs(dy) > site['halfHeight'] or dx*dx+dz*dz > site['radius']**2:
                    continue
            if match is not None:
                return None
            match = q, stage
        return match

    def arrival(self, flow, *, within=False):
        """Territory events run on zone sync. A cylinder waits for forwarded movement."""
        from event_flow import Session, Step, ep

        if flow.open or not _ident(flow.player_id):
            return None
        match = self._arrival_candidate(flow, within=within)
        if within:
            # No retry loop at rest after a cancelled movie. Re-enter to try again.
            if getattr(flow, 'msq_in_range', None) == match:
                return None
            flow.msq_in_range = match
        if match is None:
            return None
        q, stage = match
        event, arg = ('WithinRange', stage['sites'][0]['instance']) if within else ('EnterTerritory', flow.table.territory)
        s = Session('Quest', q, flow.player_id, ev_type=ep.EVENT_TYPE[event], arg=arg,
                    quest=q, seq=stage['seq'], slot=flow.mirror.active[q]['slot'], base=0,
                    returned=[], clips=[], msq_stage=stage)
        step = Step()
        flow._start(s, step)
        flow._scene_begin(s, step, _interaction(stage), 'msq-batch')
        return step

    def signal(self, flow, mode, value, channel=None):
        """Select one active, nearby event. A click never stands in for speech or item use."""
        from event_flow import Session, Step, ep

        if flow.open or mode not in ('say', 'probe') or not _ident(flow.player_id):
            return None
        if mode == 'say' and (type(channel) is not int or channel != 10 or type(value) is not str):
            return None
        if mode == 'probe' and not _ident(value):
            return None
        matches = []
        for q, entry in flow.mirror.active.items():
            stage = self._current(flow, q)
            if not stage or stage['op'] != mode:
                continue
            for site in stage['sites']:
                if site['territory'] != flow.table.territory or site['instance'] in entry.get('batchSeen', ()):
                    continue
                pos = getattr(flow, 'attune_position', None)
                nearby = _at(pos, site, site.get('sayRadius', site.get('radius')))
                if not nearby and not (q == _LAMP_QUEST and mode == 'probe'
                                       and _at(pos, _LAMP_SEARCH, _LAMP_SEARCH['radius'])):
                    continue
                ctx = dict(quest=q, seq=stage['seq'], slot=entry['slot'], returned=[], clips=[],
                           msq_seen=tuple(entry.get('batchSeen', ())), msq_stage=stage, msq_site=site)
                if not nearby:
                    # Native scene 7 gives distance hints and cancels. Never
                    # promote this attempt if the character moves during play.
                    ctx['msq_hint'] = True
                if mode == 'say':
                    if site['sayText'] not in value:
                        continue
                    key = (site['kind'], site['instance'])
                    target = flow.table.entity_of.get(key, (1 << 32) | site['instance'])
                    if site['kind'] == 'npc':
                        ctx.update(npc=flow.table.by_instance.get(site['instance']), base=site['actor'])
                    else:
                        ctx.update(eobj=site['actor'], eobjInstance=site['instance'])
                    args = ep.EVENT_TYPE['Say'], 0
                else:
                    if value != site['probeItem'] or stage.get('batchItem') != value:
                        continue
                    target, args = flow.player_id, (8, value)
                matches.append((q, stage, site, Session('Quest', q, target, *args, msq_signal=mode, **ctx)))
        if len(matches) != 1:
            return None
        q, stage, site, session = matches[0]
        step = Step()
        flow._start(session, step)
        if not session.ctx.get('msq_hint') and self._site(flow, session, stage) is not site:
            flow._finish(session, step, result=0)
        else:
            flow._scene_begin(session, step, _interaction(stage, site), 'msq-batch')
        return step

    def _site(self, flow, s, stage):
        q, table = s.handler, flow.table
        if (not stage or stage['op'] in ('blocked', 'wild') or stage['op'] == 'kill' and not stage.get('triggers')
                or len(flow.open) != 1 or flow.open.get(q) is not s
                or stage['seq'] != s.ctx.get('seq')
                or s.ctx.get('slot') != flow.mirror.active.get(q, {}).get('slot')):
            return None
        if stage['op'] == 'probe':
            item, = stage['sites']
            if (s.ctx.get('msq_signal') == 'probe' and s.ctx.get('msq_site') is item
                    and s.ev_type == 8 and s.arg == item['probeItem'] and s.target == flow.player_id
                    and table.territory == item['territory']
                    and _at(getattr(flow, 'attune_position', None), item, item['radius'])):
                return item
            return None
        if (stage['op'] == 'arrival' or 'departure' in stage and table.territory == stage['departure']['territory']
                or 'remount' in stage and _target(table, s, stage['remount'])):
            from event_packets import EVENT_TYPE
            site, = stage['sites']
            within = 'halfHeight' in site
            event, arg = ('WithinRange', site['instance']) if within else ('EnterTerritory', site['territory'])
            if (stage['op'] == 'arrival' and s.ctx.get('msq_stage') is stage and s.ev_type == EVENT_TYPE[event]
                    and _ident(flow.player_id) and s.target == flow.player_id and s.arg == arg
                    and self._arrival_candidate(flow, within=within) == (q, stage)):
                return site
            site = stage.get('departure') or stage.get('remount')
            if (not site or s.ev_type != EVENT_TYPE['Talk'] or s.arg != 0
                    or getattr(flow, 'msq_departed', None) is stage or not _target(table, s, site)):
                return None
        else:
            site = next((r for r in stage.get('triggers', stage['sites']) if _target(table, s, r)), None)
        limit = site['sayRadius'] if site and s.ctx.get('msq_signal') == 'say' else 6
        if not site or not _at(getattr(flow, 'attune_position', None), site, limit):
            return None
        # Check at click and scene return. A mount result can precede the journal echo.
        on_foot = site is stage.get('remount') or q == _RUBY_LESSON and stage['seq'] != 0
        if on_foot and s.waiting != 'rules' and not _on_mount(flow, 0):
            return None
        if 'counter' in stage or 'triggers' in stage:
            seen = tuple(flow.mirror.active[q].get('batchSeen', ()))
            if (site['instance'] in seen or s.ctx.get('msq_seen', seen) != seen
                    or s.ctx.get('msq_site', site) is not site):
                return None
        if site['kind'] == 'eobj':
            if (_object_on() and s.ctx.get('base') is None and s.ctx.get('eobj') == site['actor']
                    and s.ctx.get('eobjInstance') == site['instance'] and _object_row(table, site)):
                return site
            return None
        n = s.ctx.get('npc')
        if s.ctx.get('base') != site['actor'] or s.ctx.get('eobj') is not None or not _same_actor(table, n, site):
            return None
        spawn = n.get('spawn') or {}
        if (spawn.get('policy') == 'standing'
                or spawn.get('policy') == 'quest-gated' and q in spawn.get('questIds', ())
                or q == 67189 and stage['seq'] == 0 and _special_issuer(table, n, site)):
            return site
        return None

    def route(self, flow, s, step):
        q = s.handler
        a = flow.mirror.active.get(q, {})
        s.ctx.update(quest=q, seq=a.get('seq', 0), slot=a.get('slot'), returned=[], clips=[])
        stage = self._current(flow, q)
        site = self._site(flow, s, stage)
        if not site:
            why = (stage or {}).get('block') or 'ineligible, stale or misplaced'
            step.notes.append('MSQ %d stage %s blocked: %s' % (q, s.ctx['seq'], why))
            flow._finish(s, step, result=0)
            return
        s.ctx['msq_stage'] = stage
        if 'counter' in stage or 'triggers' in stage:
            s.ctx.update(msq_seen=tuple(a.get('batchSeen', ())), msq_site=site)
        if stage['op'] == 'say':
            # The ordinary interaction contains only the instruction scene.
            s.ctx['msq_hint'] = True
            hint = dict(site, scenes=[site['sayHint']], clips=[])
            flow._scene_begin(s, step, _interaction(stage, hint), 'msq-batch')
            return
        if 'eventAction' in site:
            s.ctx['msq_origin'] = tuple(flow.attune_position)
            request = dict(type='quest-op', op='wait-begin', questId=q, seq=stage['seq'], npc=0,
                           instance=site['instance'], eventAction=site['eventAction'])
            request[site['kind']] = site['actor']
            flow._rules(s, step, request)
            return
        flow._scene_begin(s, step, _interaction(stage, site), 'msq-batch')

    def _wait_site(self, flow, s):
        stage = self._current(flow, s.handler)
        if (not stage or stage is not s.ctx.get('msq_stage') or 'msq_origin' not in s.ctx
                or not _point(flow.attune_position)
                or math.dist(flow.attune_position, s.ctx['msq_origin']) > .99):
            return None
        site = self._site(flow, s, stage)
        return site if site and 'eventAction' in site else None

    def begin_reply(self, flow, msg, step):
        """Consume the host challenge before the ordinary journal reply path."""
        if msg.get('op') != 'wait-begin':
            return False
        q = msg.get('questId')
        s = flow.open.get(q) if q in self else None
        if (not s or msg.get('type') != 'quest-result' or s.waiting != 'rules'
                or type(msg.get('ctx')) is not int or msg['ctx'] != s.pending_ctx
                or 'msq_origin' not in s.ctx or 'msq_request' in s.ctx or 'msq_nonce' in s.ctx):
            step.ignored_reply = True
            return True
        s.pending_ctx = None
        site, nonce = self._wait_site(flow, s), msg.get('waitNonce')
        if (not site or msg.get('accepted') is not True or msg.get('entry') is not None
                or msg.get('updated') or msg.get('cleared') or msg.get('completeFlag') or msg.get('reward')
                or msg.get('tradeDone')
                or not isinstance(nonce, str) or not re.fullmatch('[0-9a-f]{32}', nonce)):
            flow._finish(s, step, result=0)
            step.ignored_reply = True
            return True
        import station_flow
        action = site['eventAction']
        seconds = WAIT_SECONDS[action]
        s.ctx.update(msq_nonce=nonce, msq_due=time.monotonic() + seconds)
        try:
            station_flow.cast_start(flow, s, step, _interaction(s.ctx['msq_stage'], site),
                                    'msq-batch', (seconds, action))
        except (ValueError, KeyError, TypeError, AttributeError, RuntimeError, OSError):
            flow._finish(s, step, result=0)
            step.ignored_reply = True
        return True

    def cast_done(self, flow, s, step, cast):
        """Only the live timer may enter the scene. A scene return cannot finish a cast."""
        site = self._wait_site(flow, s)
        if (not site or s.waiting != 'cast' or not s.ctx.get('msq_nonce')
                or time.monotonic() < s.ctx['msq_due'] or cast['mode'] != 'msq-batch'
                or cast['row'] != site['eventAction'] or cast['secs'] != WAIT_SECONDS[site['eventAction']]
                or cast['it'] != _interaction(s.ctx['msq_stage'], site)):
            flow._finish(s, step, result=0)
            return step
        s.ctx['msq_cast_done'] = cast['row']
        if site['eventAction'] == 56 and not site['scenes']:
            # Watch completion directly arms the encounter. No fabricated scene return.
            request = dict(type='quest-op', op='interact', questId=s.handler, npc=0, eobj=site['actor'],
                           seq=s.ctx['msq_stage']['seq'], instance=site['instance'], result=1,
                           eventAction=cast['row'], waitNonce=s.ctx['msq_nonce'])
            s.ctx['msq_request'] = request
            flow._rules(s, step, request)
            return step
        flow._scene_begin(s, step, cast['it'], cast['mode'])
        return step

    def scene_return(self, flow, s, step, scene, status, params):
        """A return acknowledges the current play only. Only the final acknowledgement calls the host."""
        import scene_flow as sf
        from expansion_quests import _choice

        if s.waiting == 'rules':
            return step

        def stop(reason):
            step.notes.append('MSQ %d return rejected: %s' % (s.handler, reason))
            flow._finish(s, step, result=0)
            return step

        q = s.handler
        stage = self._current(flow, q)
        site = self._site(flow, s, stage)
        run = s.ctx.get('run')
        if s.ctx.get('msq_hint'):
            flow._finish(s, step, result=0)
            return step
        if (not site or s.ctx.get('msq_stage') is not stage or s.ctx.get('sceneMode') != 'msq-batch'
                or not run or run.done or s.waiting != 'return' or s.target != run.target or run.handler != q
                or type(status) is not int or status != 0 or type(scene) is not int or run.cur != scene
                or not isinstance(params, (list, tuple)) or not 2 <= len(params) <= 4
                or any(type(i) is not int or not 0 <= i <= 0xffffffff for i in params)):
            return stop('status, actor or stage')
        order, clips = site['scenes'], site['clips']
        seen, returned = s.ctx['returned'], s.ctx['clips']
        i = len(seen)
        expected = _interaction(stage, site)
        if (seen + [scene] != order[:i+1] or returned != [n for n in seen if n in clips]
                or run.it != expected or run.by_scene.get(scene) != expected['scenes'][i]):
            return stop('out of order')
        # The final two uints are the quest tail, never consent or an item choice.
        args, op = list(params[:-2]), _action(stage, site)
        if 'prompt' in site and i and s.ctx.get('msq_prompt') != order[0]:
            return stop('unconfirmed prompt')
        if scene == site.get('selectScene'):
            if args != [site['selectItem']]:
                return stop('wrong quest item')
            s.ctx['msq_selected'] = args[0]
        elif 'prompt' in site and i == 0:
            # Only the first scene answers the question. Later scenes can include a reward choice.
            if args != ([1] if site['prompt'] == 'flag' else []):
                return stop('invalid prompt response')
            s.ctx['msq_prompt'] = scene
        elif op == 'accept' and i == 0:
            if args != [1]:
                return stop('offer not confirmed')
            run.outcome['offerAccepted'] = True
        elif op == 'depart' or op == 'remount' and q == _RUBY_LESSON:
            if args != [1]:
                return stop('travel not confirmed')
        elif ('eventItem' in site or 'tradeItems' in site) and i == 0:
            if args != [1]:
                return stop('delivery not confirmed')
            run.outcome['tradeConfirmed'] = True
        elif ('eventItem' in site or 'tradeItems' in site) and run.outcome.get('tradeConfirmed') is not True:
            return stop('missing delivery confirmation')
        elif op == 'complete' and 'rewardScene' in site and scene != site['rewardScene']:
            if args:
                return stop('prelude is not a reward')
        elif op == 'complete':
            options = [r['id'] for r in self.routes[q]['rewards']['optional']]
            choice = _choice(options, args)
            continuation = len(order) == 2 and 'rewardScene' not in site
            if choice is None or (continuation and (len(args) != 2 or not options and args != [1, 0])):
                return stop('invalid reward choice')
            if scene == site.get('rewardScene', order[0]):
                s.ctx.update(msq_choice=choice, msq_args=tuple(args))
            elif tuple(args) != s.ctx.get('msq_args') or choice != s.ctx.get('msq_choice'):
                return stop('mismatched reward continuation')
        elif args:
            return stop('unexpected branch')

        if scene == site.get('snipeScene'):
            # The native script sends CancelEventScene on failure. A normal
            # return carries no result fields beyond the ordinary quest tail.
            s.ctx['msq_aim'] = scene
        elif scene == site.get('snipeAgain'):
            if s.ctx.get('msq_aim') != site['snipeScene']:
                return stop('missing first aim')
            s.ctx['msq_second_aim'] = scene
        seen.append(scene)
        if scene in clips:
            returned.append(scene)
        out = sf.SceneStep()
        if seen != order:
            nxt = order[len(seen)]
            run._play(out, nxt)
            if op == 'complete' and 'rewardScene' not in site:
                # The script forwards both return values unchanged into the completion clip.
                flags = run.scene_flags.get(nxt, run.cutscene_flags)
                out.packets[:] = [sf.pk('EventPlay', sf.ep.event_play(s.target, q, nxt, args, flags))]
            step.notes.extend(out.notes)
            flow._scene_release(s, step, out.packets, out.finished)
            return step
        if (returned != clips or op == 'accept' and run.outcome.get('offerAccepted') is not True
                or op == 'complete' and self.routes[q]['rewards']['block']):
            return stop('missing acknowledgement')
        request = dict(type='quest-op', op=op, questId=q, seq=stage['seq'], npc=0,
                       instance=site['instance'], scene=scene, scenes=list(seen), result=1)
        request[site['kind']] = site['actor']
        if op in ('say', 'probe'):
            if s.ctx.get('msq_signal') != op or s.ctx.get('msq_site') is not site:
                return stop('unconfirmed action')
            if op == 'say':
                request.update(channel=10, sayBit=site['sayBit'], sayText=site['sayText'])
            else:
                request['probeItem'] = site['probeItem']
        if 'selectItem' in site:
            if s.ctx.get('msq_selected') != site['selectItem']:
                return stop('unconfirmed quest item')
            request['selectedItem'] = site['selectItem']
        if 'snipeScene' in site:
            if s.ctx.get('msq_aim') != site['snipeScene']:
                return stop('unconfirmed aim')
            request['snipeDone'] = site['snipeScene']
            if 'snipeAgain' in site:
                if s.ctx.get('msq_second_aim') != site['snipeAgain']:
                    return stop('missing second aim')
                request['snipeDone'] = [site['snipeScene'], site['snipeAgain']]
        if returned:
            request['cutsceneDone'] = list(returned)
        if op == 'complete':
            request['choice'] = s.ctx['msq_choice']
        if 'tradeItems' in site:
            request.update(eventItem=site['tradeItems'][0], tradeResult=1)
        elif 'eventItem' in site:
            request.update(eventItem=site['eventItem'], tradeResult=1)
        if 'eventAction' in site:
            if s.ctx.get('msq_cast_done') != site['eventAction'] or not s.ctx.get('msq_nonce'):
                return stop('missing timed action')
            request.update(eventAction=site['eventAction'], waitNonce=s.ctx['msq_nonce'])
        if site['fade'] and 'move' not in site:
            step.notes.append('MSQ %d scene %d: verify fade recovery on client, no inferred warp' % (q, scene))
        # Hold EventFinish until the authoritative journal update. The generic
        # SceneRun.on_return would commit the first offer/reward too early.
        run._finish(out)
        s.ctx.update(msq_request=request, deferred=(out.packets, out.finished))
        flow._rules(s, step, request)
        return step

    def matches_reply(self, flow, msg):
        ctx, entry = msg.get('ctx'), msg.get('entry')
        if 'collection' in msg:
            if not enabled() or set(msg) != {'type', 'collection', 'entry'} or msg['type'] != 'quest-update':
                return False
            if not isinstance(entry, dict) or type(msg['collection']) is not int:
                return False
            q = entry.get('quest')
            if type(q) is not int or q not in self:
                return False
            active = flow.mirror.active.get(q)
            if not active or not _valid_slot(entry.get('slot')) or active.get('slot') != entry['slot']:
                return False
            return _collection_change(q, active, entry, msg['collection'], flow.table.territory)
        if 'hunt' in msg:
            return (msg.get('type') == 'quest-update' and ctx is None and not msg.get('updated')
                    and isinstance(entry, dict) and self.hunt_update(flow, msg, entry))
        s = next((v for v in flow.open.values() if v.handler in self and v.waiting == 'rules'
                  and v.pending_ctx == ctx), None)
        if not s:
            return not (msg.get('questId') in self or isinstance(entry, dict) and entry.get('quest') in self)
        q = s.handler
        req, stage = s.ctx.get('msq_request'), s.ctx.get('msq_stage')
        if (not enabled() or msg.get('type') != 'quest-result' or type(ctx) is not int or not req or not stage
                or msg.get('questId') not in self or msg['questId'] != q or msg.get('op') != req['op']
                or type(msg.get('accepted')) is not bool or msg.get('updated') or q in flow.mirror.completed):
            return False
        guide = {'depart': 'departure', 'remount': 'remount'}.get(req['op'])
        origin = stage.get(guide) if guide else stage['sites'][0]
        if not origin or flow.table.territory != origin['territory'] or guide and 'tradeDone' in msg:
            return False
        if not msg['accepted']:
            return not (entry is not None or msg.get('cleared') or msg.get('completeFlag') or msg.get('reward'))
        slot = msg.get('slot')
        if not _valid_slot(slot):
            return False
        old = flow.mirror.active.get(q)
        if req['op'] == 'accept':
            if q in flow.mirror.active or any(e['slot'] == slot for e in flow.mirror.active.values()):
                return False
        elif (not old or old.get('seq') != req['seq'] or old.get('slot') != slot or s.ctx['slot'] != slot):
            return False
        if 'eventItem' in req and 'tradeDone' in msg:
            return False
        if ('eventItem' in req or q == _LAMP_QUEST and old is not None) and _progress(stage, old) is None:
            return False
        if req['op'] == 'complete':
            return (msg.get('cleared') is True and msg.get('completeFlag') is True and entry is None
                    and self._reward(flow, msg, req['choice']))
        if (msg.get('cleared') or msg.get('completeFlag') or msg.get('reward') or not isinstance(entry, dict)
                or not _ident(entry.get('quest')) or entry['quest'] != q or not _valid_slot(entry.get('slot'))
                or entry['slot'] != slot or not _ident(entry.get('seq'))):
            return False
        if guide:
            if (self._current(flow, q) is not stage or self._site(flow, s, stage) is not origin
                    or not _unchanged_arrival(stage, old, entry)):
                return False
            if guide == 'remount':
                return True
            # A successful transfer leaves the source flow alive until zone teardown.
            # Prevent a second dispatch in this gap without crediting the arrival.
            flow.msq_departed = stage
            return True
        if 'counter' in stage or 'triggers' in stage:
            before = _progress(stage, old)
            site = s.ctx.get('msq_site')
            if (before is None or before != s.ctx.get('msq_seen') or not site
                    or req['instance'] != site['instance'] or req['instance'] in before):
                return False
            after = tuple(sorted((*before, req['instance'])))
            if len(after) < len(stage['sites']) + len(stage.get('triggers', [])):
                return entry['seq'] == stage['seq'] and _progress(stage, entry, reply=True) == after
        nxt = self.stages.get((q, flow.plans.next_seq(q, stage['seq'])))
        if (q, stage['seq']) in ((68847, 0), (69957, 1)):
            key, packed = ('UI8BH', [0, 16, 0, 0, 0, 0]) if q == 68847 else ('UI8CH', [0, 0, 16, 0, 0, 0])
            return (nxt is not None and entry['seq'] == nxt['seq'] and entry.get('vars') == packed
                    and entry.get('counters') == {key: 1})
        return nxt is not None and entry['seq'] == nxt['seq'] and _progress(nxt, entry, reply=True) == ()

    @staticmethod
    def mount_packets(msg):
        if (os.environ.get('OF_MOUNT_LIST', '1') == '0' or msg.get('type') != 'quest-result'
                or msg.get('op') != 'complete' or msg.get('accepted') is not True
                or msg.get('completeFlag') is not True or msg.get('cleared') is not True
                or msg.get('questId') != 67204):
            return []
        import travel_flow
        grant = msg['reward']['mount']
        return [(p.name, p.opcode, p.payload) for p in travel_flow.mount_unlock_steps(grant['order'], grant['row'])]

    def _reward(self, flow, msg, choice):
        from inventory_flow import capacity, ip
        from unlock_routes import _inventory
        q = msg['questId']
        pay, reward = self.routes[q]['rewards'], msg.get('reward')
        if isinstance(reward, dict) and 'mount' in reward:
            mount = reward['mount']
            if (q != 67204 or mount != {'row': 50, 'order': 35}
                    or any(type(v) is not int for v in mount.values())):
                return False
        loot = reward.get('loot') if isinstance(reward, dict) else None
        grants = list(pay['items'])
        if pay['optional']:
            grants.append(pay['optional'][choice])
        drops = [dict(item=i['id'], qty=i['count']) for i in grants]
        if (not isinstance(loot, dict) or loot.get('source') != 'quest' or loot.get('accepted') is not True
                or type(reward.get('exp')) is not int or reward['exp'] < 0 or type(reward.get('gil')) is not int
                or reward['gil'] != pay['gil'] or reward.get('items') != drops or loot.get('drops') != drops
                or not isinstance(loot.get('changed'), list)):
            return False
        # Do not infer inventory from a reward screen. Mirror only the host's
        # actual, non-duplicated slot changes for the verified item qualities.
        need, touched = {}, set()
        for g in grants:
            key = g['id'], g['hq']
            need[key] = need.get(key, 0) + g['count']
        for r in loot['changed']:
            if (not isinstance(r, dict) or any(type(r.get(k)) is not int for k in ('c', 's', 'item', 'qty'))
                    or not 0 <= r['s'] < capacity(r['c']) or r['qty'] <= 0 or type(r.get('hq')) is not bool
                    or (r['c'], r['s']) in touched):
                return False
            touched.add((r['c'], r['s']))
            if r['c'] == ip.GIL_CONTAINER:
                if (not pay['gil'] or r['item'] != ip.GIL_ITEM_ID or r['hq'] or type(loot.get('gil')) is not int
                        or not pay['gil'] <= r['qty'] == loot['gil'] <= 999999999):
                    return False
            elif r['c'] in ip.BAGS and (r['item'], r['hq']) in need:
                need[r['item'], r['hq']] -= r['qty']
            else:
                return False
        if ((pay['gil'] > 0) != ((ip.GIL_CONTAINER, 0) in touched) or any(n > 0 for n in need.values())):
            return False
        flow.msq_receipt = (msg, _inventory(flow), [dict(c) for c in loot['changed']])
        return True

    @staticmethod
    def sync_inventory(flow, msg):
        from unlock_routes import _inventory
        receipt = getattr(flow, 'msq_receipt', None)
        if not receipt or receipt[0] is not msg:
            return False
        del flow.msq_receipt
        inv, changes = receipt[1:]
        if inv is None or inv is not _inventory(flow) or msg['questId'] not in flow.mirror.completed:
            return False
        if changes:
            inv.apply(changes)
        return True

    def spawn_objects(self, front, flow, retire):
        """Register the exact current EObj only, including 69312's pre-journal issuer."""
        import e3_exp as e3
        import event_packets as ep
        table = flow.table
        wanted = {}
        if enabled() and _object_on() and table.territory == int(front.a.territory):
            for q in set(flow.mirror.active) | {69312}:
                stage = self._current(flow, q)
                if not stage or not stage['sites']:
                    continue
                seen = flow.mirror.active.get(q, {}).get('batchSeen', ())
                for site in stage.get('triggers', stage['sites']):
                    if site['kind'] != 'eobj' or site['territory'] != table.territory or site['instance'] in seen:
                        continue
                    row = _object_row(table, site)
                    if row:
                        wanted.setdefault(site['instance'], []).append((q, row))
        ours = table.__dict__.setdefault('msq_spawned', {})
        for inst, (q, aid, idx) in list(ours.items()):
            if (len(wanted.get(inst, [])) != 1 or wanted[inst][0][0] != q
                    or table.entity_of.get(('eobj', inst)) != aid):
                retire(inst, aid, idx)
                del ours[inst]
        done = 0
        for inst, matches in wanted.items():
            if len(matches) != 1 or ('eobj', inst) in table.entity_of or not front.free:
                continue
            (q, row), = matches
            idx, aid = min(front.free), front.next_id
            opc, pl = ep.object_spawn(idx, ep.OBJECT_KIND['EventObj'], row['eobjBaseId'], aid, tuple(row['position']),
                                      rotation=e3.quant_rot(float(row.get('yaw') or 0.0)), layout_id=inst,
                                      event_id=q, targetable=0)
            front.c.ipc('ObjectSpawn', pl, opcode=opc, src=aid)
            front.free.remove(idx)
            front.next_id += 1
            table.spawned[aid] = ('eobj', row)
            table.entity_of['eobj', inst] = aid
            ours[inst] = q, aid, idx
            done += 1
        return done
