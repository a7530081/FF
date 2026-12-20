"""E26-testplay: quests offered ONLY as a labelled trial (switch OF_QUEST_TRIAL=<quest id>[,<quest id>...], default off).

A trial quest may have inferred scene order or partial client evidence. Trial-only definitions are outside
data/original-client/quests/playable.json. With the switch set, the front adds the quest objects of
data/original-client/quests/trial/<id>.json to its in-memory plans and reads the scene maps of trial/scenes/<id>.json for those ids.
Nothing on disk changes and QuestPlans.load / SceneDocs themselves never read the trial folder: the only entry points are the guarded
lines in bridge_front.py (_events_build, _events_client, _events_rules). The rules host needs the same switch (QuestTrial.cs); if only
the front has it the accept is refused with `unknown-quest`.

OF_EXPANSION_QUEST_TRIAL and OF_UNLOCK_ROUTE_TRIAL are separate. Their reviewed conversations
use expansion_quests.py and unlock_routes.py, never the loose trial files.

Needs OF_SCENES_NEW=1 (trial quests are played by scene_flow.SceneRun); refused with a log line otherwise.

First trial: 65643 (territory 181; generator work/e26/tools/build_quest_trial.py):
  seq 1   NPC 1002732 scene 5 (YesNo). INFERRED: Yes = return [1, ...]; anything else, including an EMPTY return, does not advance
          (before_client guard). After the rules accept the talk the front sends the command "trial move 65643" (after_rules); the rules
          host (Program.cs TrialMoveInside, E26-fix) takes PopRange 4127803 from the trial file, moves its own town position, SAVES the
          location (so a relog returns to the upper deck) and answers with `warp`, which the front sends as ActorSetPos (INFERRED
          mechanism, the reference requests a territory warp). A host built before E26-fix answers `unknown command` and nothing moves.
  seq 255 NPC 1002697 scene 11 (cutscene 202) then scene 12 (reward). INFERRED: who starts scene 11.
For 65643, see work/e28/live3.md:142-147 for the observed flow. Matching replayed replies is checked offline only.
"""
import copy
import json
import os

import expansion_quests
import unlock_routes
import artisan_routes
import msq_runtime
import hw_quests

HERE = os.path.dirname(os.path.abspath(__file__))
TRIAL_DIR = os.path.join(HERE, '..', '..', 'data', 'original-client', 'quests', 'trial')
SWITCH = 'OF_QUEST_TRIAL'
# These isolated result checks have no corresponding front-end arrival handlers.
# Match the host exclusion in Program.cs for both offer plans and scene overrides.
_OFFLINE_DUTIES = frozenset((65902, 65905))
MOVE_COMMAND = 'trial move '      # + quest id; rules host: QuestTrial.LiftCommand (E26-fix)


def finale_files(exists):
    return all(exists(p) for p in (
        "duties/index.json",
        "duties/cfc-16.json",
        "duties/cfc-830.json",
        "spawns/encounters/1044.json",
        "spawns/encounters/1048.json",
        "quest-battles/instance-bindings.json",
        "quest-battles/instance-qb5061.json",
        "npcs/1053.json",
        "travel/zone-lines.json",
        "quests/scenes/70058.json"
    )) and not any(exists(p) for p in ('spawns/1044.json','spawns/1048.json'))


def ids():
    """Quest ids named by the switch, read from the environment on every call (never cached)."""
    out = []
    requested = os.environ.get(SWITCH)
    if not requested:
        return out
    reserved = set(expansion_quests.reserved_ids()) | msq_runtime.reserved_ids() | hw_quests.ALLOWED
    for x in requested.split(','):
        x = x.strip()
        if (x.isdigit() and int(x) not in out and int(x) not in _OFFLINE_DUTIES
                and int(x) not in reserved
                and int(x) not in unlock_routes.ALLOWED and int(x) not in artisan_routes.ALLOWED):
            out.append(int(x))
    return out


def enabled():
    return bool(ids() or expansion_quests.ids() or unlock_routes.ids() or artisan_routes.ids() or msq_runtime.enabled() or hw_quests.enabled())


def load(qid, root=None):
    """The trial quest object, or None when there is no (readable) trial file for this id."""
    if qid == 65645:
        folder = os.path.join(root or TRIAL_DIR, '..')
        if not os.path.isfile(os.path.join(folder, 'scenes', '65645.json')):
            return None
        try:
            import intro_tour
            with open(os.path.join(folder, 'e27-gap-data-2', '65645.json'), encoding='utf-8') as src:
                bundle = json.load(src)
            q, row = bundle['definition'], bundle['introTourRow']
            counters = {row[k]['counter'] for k in ('guild','merchant','item','aetheryte')}
            if (q['questId'] != qid or row['questId'] != qid or row['city'] != 'limsa'
                    or q['requirements']['previous'] != [65643] or q['requirements']['startClassJobId'] != 26
                    or row['startClassJobId'] != 26 or row['scenes']['report'] != 7
                    or len(counters) != 4 or not counters.issubset(intro_tour.UI8) or not intro_tour.table()):
                return None
            q['trial'] = {'status':'INFERRED intro tour', 'introTourRow':row}
            return q
        except (OSError, KeyError, TypeError, ValueError):
            return None
    p = (os.path.join(root or TRIAL_DIR, '..','..','quest-battles','instance-qb11.json') if qid==65981
         else os.path.join(root or TRIAL_DIR, '%d.json' % int(qid)))
    if qid==65951 and os.environ.get('OF_QUEST_SHIP_PARTS')=='1':
        p=os.path.join(root or TRIAL_DIR,'ship-parts','65951.json')
    if qid==65697:
        p=os.path.join(root or TRIAL_DIR,'..','..','quest-battles','instance-qb14.json')
    if qid==65923:
        p=os.path.join(root or TRIAL_DIR,'..','e27-gap-cap-3','65923.json')
    if qid in (65917,65983):
        p=os.path.join(root or TRIAL_DIR,'..','e27-gap-cap-2',f'{qid}.json')
    guardian=qid==65983 and os.environ.get('OF_QB12')=='1'
    if guardian:
        p=os.path.join(root or TRIAL_DIR,'..','..','quest-battles','instance-qb12.json')
    if qid==65665:
        p=os.path.join(root or TRIAL_DIR,'..','e27-gap-order-4','65665.json')
    if not os.path.isfile(p):
        return None
    try:
        with open(p, encoding='utf-8') as f:
            q = json.load(f)
            if qid==65923 and isinstance(q,dict):
                q=q['definition']
                cargo={(2001016,3842564):-1.04031,(2001018,3875402):0.0}
                sites=[o for o in q['steps'][1]['targetEobj'] if (o['eobjId'],o['levelRow']) in cargo]
                if len(sites)!=2 or {o['levelRow'] for o in sites}!={3842564,3875402}:
                    return None
                for o in sites:
                    o['yaw']=cargo[o['eobjId'],o['levelRow']]
                q['steps'][1]['targetEobj']=sites
                q['steps'][-1]['targetEobj']=[]
                q['capabilities']=['eobj-interact','event-enemies']
                q['trial']=dict(order='INFERRED',source='e27-gap-cap-3',unverified=['cargo scene order and toad timing'])
            if guardian and isinstance(q,dict):
                q=q.get('questTrial')
            elif qid==65983 and isinstance(q,dict):
                q['trial']=dict(order='INFERRED',source='e27-gap-cap-2',unverified=['guide and QB12'])
            if qid==65917 and isinstance(q,dict):
                sites=[o for o in q.get('e27',{}).get('resolvedPlacements',[]) if
                       (o.get('id'),o.get('seq'),o.get('levelRow'),o.get('territoryId'))==(2001006,1,3838947,148)]
                if len(sites)!=1 or q['steps'][1]['targetEobj'][0]['eobjId']!=2001006:
                    return None
                q['steps'][1]['targetEobj'][0].update(territoryId=148,levelRow=3838947,position=sites[0]['position'],yaw=0)
                q['trial']=dict(order='INFERRED',source='e27-gap-cap-2',unverified=['nest interaction and spawn timing'])
            if qid==65665 and isinstance(q,dict):
                q['trial']=dict(order='INFERRED',source='e27-gap-order-4',unverified=['rescue dialogue and QB15 entry'])
            if qid in (65697,65981) and isinstance(q,dict): q = q.get("questTrial")
    except (OSError, ValueError):
        return None
    return q if isinstance(q, dict) and q.get('questId') == int(qid) and isinstance(q.get('trial'), dict) else None


def archon_route(q, root=None):
    """Use only the reviewed trial order. The base scene order is unresolved."""
    import qb_prompt
    trial_root = root or TRIAL_DIR
    if (not qb_prompt.quest_served(70057) or os.environ.get('OF_NO_TRAVEL') == '1'
            or not os.path.isfile(os.path.join(trial_root, '..', '..', 'bnpc-models-trials.json'))):
        return False
    try:
        with open(os.path.join(trial_root, 'scenes', '70057.json'), encoding='utf-8') as f:
            doc = json.load(f)
        route = [(0, 'accept', 1006690, [0, 1]), (1, 'talk', 1006578, [2]), (2, 'talk', 1006633, [3]),
                 (3, 'quest-battle', 2002252, [7]), (4, 'enter-area', 5020000, [11]), (255, 'report', 1006578, [12])]
        steps, interactions = q['steps'], doc['interactions']
        if (doc['questId'] != 70057 or q['level'] != 49 or q['requirements']['previous'] != [66058]
                or [(s['seq'], s['type'], s['interactions'][0]['actorId'], [x['scene'] for x in s['scenes']])
                    for s in steps] != route or any(len(s['interactions']) != 1 for s in steps)
                or any([(i['sequence'], i['stepType'], i['actor']['id'], [x['scene'] for x in i[k]])
                        for i in interactions] != route for k in ('scenes', 'playPlan'))):
            return False
        site, prompt, arrival = steps[3]['targetEobj'], interactions[3], interactions[4]
        sc = prompt['scenes'][0]
        return (len(site) == 1 and (site[0]['territoryId'], site[0]['eobjId'], site[0]['levelRow']) == (140, 2002252, 4301817)
                and steps[3]['questBattleId'] == sc['startsQuestBattle']['questBattleId'] == 5060
                and sc['requestKind'] == 11 and sc['role'] == 'quest-battle-prompt'
                and prompt['trigger'] == 'interact-eobj' and prompt['completesStep'] is False
                and steps[4]['arrivalTerritory'] == 140 and arrival['trigger'] == 'duty-entry'
                and arrival['completesStep'] is False)
    except (OSError, ValueError, TypeError, KeyError, IndexError):
        return False


def moogle_enabled():
    return (all(os.environ.get(key) == '1' for key in (
            'OF_MOOGLE_ESCORT', 'OF_DAWN', 'OF_CHASE', 'OF_SCENES_NEW', 'OF_QUEST_ALLOW_HANDOVER',
            'OF_QUEST_EOBJ', 'OF_QUEST_EOBJ_SPAWN', 'OF_QUEST_VARS', 'OF_QUEST_RANGE', 'OF_QUEST_EVENT_ENEMIES'))
            and os.environ.get('OF_QUEST_RANGE_FALLBACK') != '0' and os.environ.get('OF_QUEST_VARS_SEED') != 'off'
            and os.environ.get('OF_QUEST_VARS_COMPLETE', '').strip().lower() != 'first'
            and {69410, 66726}.issubset(ids()))


def moogle_trial_enabled():
    wire = {t.strip().lower() for t in os.environ.get('OF_DUTY_WIRE', '').split(',')}
    return (os.environ.get('OF_DUTY_MOOGLE_TRIAL') == '1' and moogle_enabled()
            and os.environ.get('OF_DUTY') == os.environ.get('OF_DUTY_COMBAT') == '1'
            and os.environ.get('OF_NO_TRAVEL') != '1' and {'finder', 'finder-929'} <= wire
            and not wire.intersection(('finder-auto', 'finder-797'))
            and not any(t.startswith('finder-only-') for t in wire))


def moogle_models(doc):
    """Validate only this trial's eight numeric appearance rows. No model aliases."""
    rows = doc.get('bases') if isinstance(doc, dict) else None
    if not isinstance(rows, dict) or set(rows) != {str(i) for i in range(14620, 14628)}:
        raise ValueError('unexpected CFC 66 model set')
    out = {}
    for i in range(8):
        row = rows[str(14620 + i)]
        expected = dict(modelChara=8, modelType=2, npcEquip=328+i, scale=10.0 if i == 7 else 3.0,
                        main=0, off=0, gear=[0, 65538 + 65536*i, 65538+i] + [0]*7)
        if (row != expected or any(type(row[k]) is not int for k in ('modelChara','modelType','npcEquip','main','off'))
                or any(type(v) is not int for v in row['gear']) or type(row['scale']) not in (int, float)):
            raise ValueError('unexpected CFC 66 model %s' % (14620+i))
        out[14620+i] = row
    return out


def _moogle_duty_data(root):
    def read(*parts):
        with open(os.path.join(root or TRIAL_DIR, '..', '..', *parts), encoding='utf-8') as f:
            return json.load(f)
    actors = moogle_models(read('bnpc-models-moogle.json'))
    source = read('duties', 'cfc-66.json')
    duty = source['duty']
    names = [(r['bnpcBase'], r['bnpcNameId']) for boss in source['bosses'] for r in boss['observedNames']
             if r['bnpcBase'] in actors]
    result = read('duties', 'result-contracts', '66.json')
    return (sorted(names) == [(14620+i, 718+i) for i in range(8)]
            and (duty['cfc'], duty['territoryType'], duty['instanceContentRow'], duty['totalPlayers']) == (66, 1067, 20011, 8)
            and (result['quest'], result['cfc'], result['territory'], result['partySize'], result['clearSequence'])
                == (66726, 66, 1067, 8, [7])
            and [(r['seq'], r['result'], r['territories'], r['acceptsClear']) for r in result['objectives']]
                == [(7, 5010000, [1067], True), (8, 5020000, [152], False)])


def _moogle_tail(q, interactions):
    registration, arrival, report = q['steps'][7:]
    after, reward = interactions[9:]
    return (q['trial']['continuation'] == dict(switch='OF_DUTY_MOOGLE_TRIAL', fromSequence=7, cfcId=66,
                                              territoryId=1067, arrivalTerritory=152, reportSequence=255)
            and [(d['cfcId'], d['territoryId'], d['levelRequired']) for d in q['instances']] == [(66, 1067, 50)]
            and (registration['type'], registration['listener'], registration['territoryId'],
                 registration['dutyClearCfcId'], registration['instanceContentRow']) == ('instance-entry', 5010000, 1067, 66, 20011)
            and not registration['scenes'] and not registration['interactions']
            and (arrival['type'], arrival['listener'], arrival['arrivalTerritory']) == ('instance-entry', 5020000, 152)
            and not arrival.get('dutyClearCfcId') and not arrival['targetEnpc']
            and report['type'] == 'report' and not q['rewards']['optionalItems']
            and [(n['territoryId'], n['enpcBaseId'], n['levelRow']) for n in report['targetEnpc']] == [(153, 1007862, 4307834)]
            and after['trigger'] == 'duty-entry' and after['completesStep'] is False
            and after['scenes'][0]['fadeOutWithoutFadeIn'] is True
            and reward['trigger'] == 'talk' and reward['scenes'][0]['reward'] is True and reward['scenes'][0]['completed'] is True
            and all([s['scene'] for s in step['scenes']] == [head] and it['headScene'] == head
                    and it['playPlan'] == [dict(scene=head, playAfter=None, when=None)]
                    for step, it, head in ((arrival, after, 32), (report, reward, 35))))


def moogle_route(q, root=None):
    """The escort profile still stops at the ward. Registration needs its own validated switch."""
    if not moogle_enabled():
        return False
    try:
        with open(os.path.join(root or TRIAL_DIR, 'scenes', '66726.json'), encoding='utf-8') as f:
            doc = json.load(f)
        st = q['steps']
        if (q['questId'] != 66726 or doc['questId'] != 66726 or q['level'] != 50
                or q['requirements']['previous'] != [66725] or q['trial']['stopAt'] != 7
                or [s['seq'] for s in st] != [0, 1, 2, 3, 4, 5, 6, 7, 8, 255]
                or [s['type'] for s in st[:7]] != ['accept', 'talk', 'enter-area', 'talk', 'escort', 'talk', 'interact-eobj']
                or st[2]['rangeLevelRow'] != 4500856
                or [(s['seq'], e['territoryId'], e['eobjId'], e['levelRow']) for s in st for e in s['targetEobj']]
                    != [(4, 152, 2003347, 4550125), (6, 152, 2003046, 4516242)]
                or [(s['seq'], n['territoryId'], n['enpcBaseId'], n['levelRow']) for s in st[:7] for n in s['targetEnpc']]
                    != [(0, 133, 1000692, 1170796), (1, 133, 1008275, 4491746), (3, 152, 1008276, 4491855),
                        (4, 152, 1008276, 4491855), (5, 152, 1008277, 4491865)]):
            return False
        expected = [(0, 1000692, [0, 1]), (1, 1008275, [2]), (2, 5000000, [3]), (3, 1008276, [8]),
                    (4, 2003347, [9]), (4, 2003347, [10]), (4, 1008276, [17]),
                    (5, 1008277, [20]), (6, 2003046, [24, 25])]
        interactions = doc['interactions']
        fades = [3, 25]
        if q['trial'].get('continuation'):
            if not _moogle_tail(q, interactions):
                return False
            expected += [(8, 5020000, [32]), (255, 1007862, [35])]
            fades.append(32)
            if os.environ.get('OF_DUTY_MOOGLE_TRIAL') == '1' and (not moogle_trial_enabled() or not _moogle_duty_data(root)):
                return False
        elif any(s['interactions'] for s in st[7:]) or os.environ.get('OF_DUTY_MOOGLE_TRIAL') == '1':
            return False
        return (all([(it['sequence'], it['actor']['id'], [r['scene'] for r in it[key]]) for it in interactions]
                    == expected for key in ('scenes', 'playPlan'))
                and [(s['seq'], i['actorId'], i['headScene']) for s in st for i in s['interactions']]
                    == [(seq, actor, chain[0]) for seq, actor, chain in expected]
                and [(it['hostBranch'], it['completesStep']) for it in interactions if it['sequence'] == 4]
                    == [('arrived', False), ('waiting-or-lost', False), ('retry', False)]
                and [sc['scene'] for it in interactions for sc in it['scenes'] if sc.get('terminalFadeOut')] == fades
                and [(p['playAfter'], p['when']) for p in interactions[8]['playPlan']] == [(None, None), (24, None)]
                and interactions[0]['playPlan'][1]['playAfter'] == 0
                and interactions[0]['playPlan'][1]['when']['value'] == 1)
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError):
        return False


LEVIATHAN_SITES = {
    (0, 135): (135, 1008693, 4629181, [0, 1]),
    (255, 129): (129, 1001029, 4054953, [17]),
    (255, 198): (198, 1002694, 4087076, [15]),
}


def leviathan_enabled(env=None):
    env = os.environ if env is None else env
    tags = {t.strip() for t in env.get('OF_DUTY_WIRE', '').split(',')}
    return (env.get(SWITCH, '').strip() == '66897'
            and env.get('OF_MSQ_BATCH') != '1' and env.get('OF_NO_TRAVEL') != '1'
            and all(env.get(k) == '1' for k in ('OF_DUTY_LEVIATHAN_TRIAL', 'OF_EXPANSION_TERRAIN',
                    'OF_DUTY', 'OF_DUTY_COMBAT', 'OF_SCENES_NEW', 'OF_ROOM_WARP'))
            and {'finder', 'finder-929'} <= tags and not tags & {'finder-auto', 'finder-797'}
            and not any(t.startswith('finder-only-') for t in tags))


def leviathan_models(doc):
    # Head and tail use different non-humanoid models. Never match by name.
    rows = doc['bases']
    if (set(rows) != {'2663', '2694'} or any(
            rows[k] != dict(modelChara=model, scale=4.5, modelType=3)
            or type(rows[k]['modelChara']) is not int or type(rows[k]['modelType']) is not int
            for k, model in (('2663', 305), ('2694', 642)))):
        raise ValueError('invalid CFC 72 head or tail')
    return {int(k): v for k, v in rows.items()}


def leviathan_route(q, root=None):
    """CFC 72 has a clear listener only. Room entry and the actual report are separate talks."""
    def read(*parts):
        with open(os.path.join(root or TRIAL_DIR, *parts), encoding='utf-8') as src:
            return json.load(src)

    try:
        if (not leviathan_enabled() or not q or q['questId'] != 66897 or q['level'] != 50
                or q['trial']['switch'] != 'OF_DUTY_LEVIATHAN_TRIAL' or q['questBattles']
                or q['requirements']['previous'] != [66896] or q['requirements']['categoryId'] != 142
                or q['capabilities'] != ['instance-duty']
                or [(i['cfcId'], i['territoryId'], i['instanceContentRow']) for i in q['instances']] != [(72, 281, 20017)]
                or [(s['seq'], s['type']) for s in q['steps']] != [(0, 'accept'), (1, 'instance-entry'), (255, 'report')]):
            return False
        start, duty_step, report = q['steps']
        if ((duty_step['listener'], duty_step['territoryId'], duty_step['instanceContentRow']) != (5010000, 281, 20017)
                or any(duty_step[k] for k in ('targetEnpc', 'targetEobj', 'scenes', 'interactions', 'kills'))):
            return False
        for st, zone in ((start, 135), (report, 198)):
            expected = LEVIATHAN_SITES[st['seq'], zone][:3]
            if [(r['territoryId'], r['enpcBaseId'], r['levelRow']) for r in st['targetEnpc']] != [expected]:
                return False
        doc = read('scenes', '66897.json')
        if doc['questId'] != 66897 or len(doc['interactions']) != len(LEVIATHAN_SITES):
            return False
        for (seq, zone), (_, npc, _, scenes) in LEVIATHAN_SITES.items():
            it, = [i for i in doc['interactions'] if i['sequence'] == seq and i['actor']['id'] == npc]
            if (it['completesStep'] is not (zone != 129) or it['headScene'] != scenes[0]
                    or any([p['scene'] for p in it[k]] != scenes for k in ('scenes', 'playPlan'))
                    or any(bool(sc.get('terminalFadeOut')) != (sc['scene'] in (1, 15)) for sc in it['scenes'])):
                return False
            if seq == 0:
                tail = it['playPlan'][1]
                gate = tail['when']
                if (tail['playAfter'], gate['returnIndex'], gate['op'], gate['value']) != (0, 0, '==', 1):
                    return False
        leviathan_models(read('..', '..', 'bnpc-models-leviathan.json'))
        sheet = read('..', '..', 'duties', 'cfc-72.json')
        duty = sheet['duty']
        result = read('..', '..', 'duties', 'result-contracts', '72.json')
        return ((duty['cfc'], duty['territoryType'], duty['instanceContentRow'], duty['totalPlayers']) == (72, 281, 20017, 8)
                and sheet['entrance']['marker']['instanceId'] == 4600249
                and any((o['instanceId'], o['eobjBase']) == (4600461, 2000139) for o in sheet['eventObjects'])
                and (result['quest'], result['cfc'], result['territory'], result['partySize'], result['clearSequence'])
                    == (66897, 72, 281, 8, [1])
                and [(r['seq'], r['result'], r['territories'], r['acceptsClear']) for r in result['objectives']]
                    == [(1, 5010000, [281], True)])
    except (OSError, KeyError, IndexError, TypeError, ValueError):
        return False


THUNDER_NPCS = {
    0: (152, 1009097, 4841613, [0, 1]),
    1: (152, 1009098, 4867981, [2]),
    2: (152, 1033555, 8361396, [4]),
    3: (152, 1009119, 4841604, [6]),
    255: (152, 1009097, 4841613, [20]),
}


def thunder_enabled():
    return (all(os.environ.get(k) == '1' for k in ('OF_DUTY_THUNDER_TRIAL', 'OF_DUTY', 'OF_SCENES_NEW', 'OF_QUEST_RANGE'))
            and os.environ.get('OF_DUTY_COMBAT') != '0' and os.environ.get('OF_QUEST_RANGE_FALLBACK') != '0'
            and os.environ.get('OF_NO_TRAVEL') != '1'
            and '69421' in (v.strip() for v in os.environ.get(SWITCH, '').split(',')))


def thunder_route(q, root=None):
    """Require the supplied trial map and distinguish the field trigger, duty result and return."""
    def read(*parts):
        with open(os.path.join(root or TRIAL_DIR, *parts), encoding='utf-8') as src:
            return json.load(src)

    try:
        if (not thunder_enabled() or q['questId'] != 69421 or q['trial']['switch'] != 'OF_DUTY_THUNDER_TRIAL'
                or q['level'] != 50 or q['requirements']['previous'] != [66984] or q['requirements']['categoryId'] != 142
                or q['rewards']['optionalItems'] or any(st['targetEobj'] for st in q['steps'])
                or [st['seq'] for st in q['steps']] != [0, 1, 2, 3, 4, 5, 6, 255]):
            return False
        steps = {st['seq']: st for st in q['steps']}
        if ([(steps[n]['type'], [s['scene'] for s in steps[n]['scenes']]) for n in (4, 5, 6)] != [
                ('enter-area', [11, 12]), ('instance-entry', []), ('instance-entry', [18])]
                or steps[4]['rangeLevelRow'] != 8361398 or any(steps[n].get('dutyClearCfcId') is not None for n in (5, 6))
                or [(i['cfcId'],i['territoryId']) for i in q['instances']] != [(77,374)]
                or steps[5]['interactions'] or steps[6]['arrivalTerritory'] != 152):
            return False
        doc = read('scenes', '69421.json')
        if doc['questId'] != 69421:
            return False
        for n, (zone, npc, row, _) in THUNDER_NPCS.items():
            if [(t['territoryId'], t['enpcBaseId'], t['levelRow']) for t in steps[n]['targetEnpc']] != [(zone, npc, row)]:
                return False
        expected = {n: (npc, scenes) for n, (_, npc, _, scenes) in THUNDER_NPCS.items()}
        expected.update({4: (5000000, [11, 12]), 6: (5020000, [18])})
        for n, (actor, scenes) in expected.items():
            items = [it for it in doc['interactions'] if it['sequence'] == n and it['completesStep']]
            if (len(items) != 1 or items[0]['actor']['id'] != actor or items[0]['headScene'] != scenes[0]
                    or [sc['scene'] for sc in items[0]['scenes']] != scenes
                    or [p['scene'] for p in items[0]['playPlan']] != scenes
                    or [(it['actorId'], it['headScene']) for it in steps[n]['interactions'] if it['completesStep']]
                    != [(actor, scenes[0])]):
                return False
            if n == 0:
                tail = items[0]['playPlan'][1]
                gate = tail['when']
                if (tail['playAfter'], gate['returnIndex'], gate['op'], gate['value']) != (0, 0, '==', 1):
                    return False
        points = [r for r in read('..', 'range-triggers.json')['rows'] if r['questId'] == 69421]
        actor = read('..', '..', 'bnpc-models-trials.json')['bases']['2987']
        if (actor['modelChara'], actor['npcEquip']) != (345, 795):
            return False
        duty = read('..', '..', 'duties', 'cfc-77.json')['duty']
        result = read('..', '..', 'duties', 'result-contracts', '77.json')
        return ([(r['seq'], r['levelRow'], r['territory'], r['eventType'], r['shape'], r['counter'], r['threshold'])
                 for r in points] == [(4, 8361398, 152, 10, 'cylinder', 'UI8AL', 1)]
                and (duty['cfc'], duty['territoryType'], duty['instanceContentRow'], duty['totalPlayers']) == (77, 374, 20022, 8)
                and (result['quest'], result['cfc'], result['territory'], result['partySize'], result['clearSequence'])
                    == (69421, 77, 374, 8, [5])
                and [(r['seq'], r['result'], r['territories'], r['acceptsClear']) for r in result['objectives']]
                    == [(5, 5010000, [374], True), (6, 5020000, [152], False)])
    except (OSError, KeyError, IndexError, TypeError, ValueError):
        return False


def cookie_route(q, doc):
    """SubWil066. The legacy trade-only definition is insufficient for an offer."""
    try:
        if (q['questId'] != 65856 or q['trial']['cookieBattle'] != 18 or doc['questId'] != 65856
                or doc['override']['cookieBattle'] != 18 or q['requirements']['previous'] != [65843]
                or q['capabilities'] != ['hand-over','quest-battle','hand-over-multi']
                or [s['seq'] for s in q['steps']] != [0,1,2,3,4,5,6,255]
                or q['steps'][5]['questBattleId'] != 18):
            return False
        for seq, npc, head in [(0,1001578,0),(1,1002947,2),(2,1002948,3),(2,1002949,6),(2,1002950,9),
                              (2,1002951,12),(3,1002947,16),(4,1002955,17),(6,1002947,27),(255,1001353,28)]:
            step = q['steps'][seq if seq != 255 else -1]
            it, = [i for i in doc['interactions'] if i['sequence']==seq and i['actor']['id']==npc]
            rule, = [i for i in step['interactions'] if i['actorId']==npc]
            expected = [head,head+1] if seq in (0,2) else [head]
            if (it['headScene'] != head or rule['headScene'] != head
                    or npc not in [n['enpcBaseId'] for n in step['targetEnpc']]
                    or [p['scene'] for p in it['playPlan']] != expected
                    or [p['scene'] for p in it['scenes']] != expected
                    or (seq == 2 and [(t['eventItemId'],t.get('count',1)) for t in it['tradeItems']] != [(2000239,1)])
                    or (it['scenes'][0].get('startsQuestBattle') or {}).get('questBattleId') != (18 if seq==4 else None)):
                return False
        return True
    except (TypeError, KeyError, ValueError, AttributeError, IndexError):
        return False


def apply(plans, log=None, root=None):
    """Add the trial quests to an already loaded QuestPlans (in memory only). Returns the ids added."""
    log = log or (lambda s: None)
    if os.environ.get('OF_DUTY_LEVIATHAN_TRIAL') == os.environ.get('OF_MSQ_BATCH') == '1':
        log('TRIAL 66897 conflicts with OF_MSQ_BATCH')
        return []
    added = expansion_quests.apply(plans, log) if root is None else []
    if root is None:
        added.extend(unlock_routes.apply(plans, log))
        added.extend(artisan_routes.apply(plans, log))
        added.extend(msq_runtime.apply(plans, log))
        added.extend(hw_quests.apply(plans, log))
    want = ids()
    if not want:
        return added
    if not getattr(plans, 'scenes_new', False):
        log('TRIAL %s=%s ignored: trial quests need OF_SCENES_NEW=1 (SceneRun path); nothing added' % (SWITCH, ','.join(map(str, want))))
        return added
    for qid in sorted(want, key=lambda x: x in (65645,66335,66337)):
        if qid==65951 and os.environ.get('OF_QUEST_SHIP_PARTS')=='1' and (
                any(os.environ.get(key)!='1' for key in ('OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN','OF_QUEST_EVENT_ENEMIES','OF_QUEST_ALLOW_HANDOVER'))
                or not os.path.isfile(os.path.join(root or TRIAL_DIR,'..','scenes','65951.json'))):
            log('TRIAL 65951 needs all ship part gates and scenes')
            continue
        if qid==66047 and (any(os.environ.get(k)!='1' for k in (
                'OF_ROOM_WARP','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN'))
                or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66047.json'))):
            log('TRIAL 66047 requires all three speeches and both waiting sites')
            continue
        if qid==66110 and (any(os.environ.get(k)!='1' for k in ('OF_ROOM_WARP','OF_SCENES_NEW','OF_QUEST_VARS'))
                or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66110.json'))):
            log('TRIAL 66110 needs all five conversations, disguise scenes and room warp')
            continue
        if qid in (66157,66158):
            required = ('OF_SCENES_NEW','OF_QUEST_VARS') + (
                ('OF_QUEST_EVENT_ENEMIES','OF_QUEST_RANGE','OF_QUEST_RANGE_FALLBACK') if qid==66157 else
                ('OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN','OF_QUEST_ALLOW_HANDOVER','OF_QUEST_TRADE_MULTI'))
            if (any(os.environ.get(key)!='1' for key in required) or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes',f'{qid}.json'))):
                log(f'TRIAL {qid} missing camp switches or scenes')
                continue
        if qid==66156 and (any(os.environ.get(key)!='1' for key in
                ('OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN'))
                or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66156.json'))):
            log('TRIAL 66156 requires both burial sites, inventory and scenes')
            continue
        if qid == 66154 and (any(os.environ.get(key)!='1' for key in
                ('OF_QUEST_EVENT_ENEMIES','OF_QUEST_REPORT_TRADE','OF_QUEST_ALLOW_HANDOVER'))
                or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66154.json'))):
            log('TRIAL 66154 requires recovery encounters, handover, report trade and scenes')
            continue
        if qid == 66039 and (any(os.environ.get(key)!='1' for key in ('OF_SCENES_NEW','OF_QUEST_VARS',
                'OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN','OF_QUEST_EVENT_ENEMIES','OF_QUEST_REPORT_TRADE','OF_QUEST_ALLOW_HANDOVER'))
                or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66039.json'))):
            log('TRIAL 66039 requires three stone sites, field enemies, scenes and report trade')
            continue
        if qid == 65843 and (any(os.environ.get(key)!='1' for key in ('OF_SCENES_NEW','OF_QUEST_VARS',
                'OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN','OF_QUEST_EVENT_ENEMIES'))
                or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','65843.json'))):
            log('TRIAL 65843 requires the seeded ore, crevice, encounter and scenes')
            continue
        if qid == 65939 and (any(os.environ.get(key) != '1' for key in ("OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_EVENT_ENEMIES","OF_QUEST_ALLOW_HANDOVER"))
                or not os.path.isfile(os.path.join(root or TRIAL_DIR, 'scenes', '65939.json'))
                or not os.path.isfile(os.path.join(root or TRIAL_DIR, '..', 'spawn-groups-e25d.json'))):
            log('TRIAL 65939 requires cage placement, dedicated spawn, variables and handover')
            continue
        if qid == 66002 and (any(os.environ.get(key) != '1' for key in ("OF_SCENES_NEW","OF_QUEST_EMOTE","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_REPORT_TRADE","OF_QUEST_VARS"))
                or not os.path.isfile(os.path.join(root or TRIAL_DIR, 'scenes', '66002.json'))):
            log('TRIAL 66002 requires rescue scenes, emote, variables, bag placement and both trades')
            continue
        if qid == 65645 and (65643 not in plans.quests or any(os.environ.get(k) != '1'
                for k in ('OF_QUEST_INTRO','OF_SCENES_NEW','OF_QUEST_ALLOW_HANDOVER'))):
            log('TRIAL 65645 requires 65643, intro, handover and new scenes')
            continue
        if qid in (66422, 66425, 66475) and (os.environ.get('OF_QUEST_RANGE') != '1' or os.environ.get('OF_QUEST_RANGE_FALLBACK') == '0'
                or os.environ.get('OF_QUEST_EVENT_ENEMIES') != '1'
                or not os.path.isfile(os.path.join(root or TRIAL_DIR, 'scenes', '%d.json' % qid))
                or not os.path.isfile(os.path.join(root or TRIAL_DIR, '..', 'range-triggers.json'))):
            log('TRIAL %d requires range positions, event enemies and ambush scenes' % qid)
            continue
        if qid == 66538 and (os.environ.get('OF_QUEST_RANGE') != '1' or os.environ.get('OF_QUEST_RANGE_FALLBACK') == '0'
                or not os.path.isfile(os.path.join(root or TRIAL_DIR,'..','range-triggers.json'))):
            continue
        if qid in (66537,66538,69407) and os.environ.get('OF_SCENES_NEW') != '1':
            continue
        if qid in (66518,66522) and any(os.environ.get(k) != '1' for k in ('OF_QUEST_EOBJ','OF_QUEST_EVENT_ENEMIES','OF_SCENES_NEW')):
            log(f'TRIAL {qid} requires search objects, event enemies and scenes')
            continue
        if qid == 66517 and any(os.environ.get(k) != '1' for k in ('OF_QUEST_EOBJ','OF_SCENES_NEW')):
            log('TRIAL 66517 requires footprint objects and scenes')
            continue
        if qid == 69409 and (os.environ.get('OF_DUTY_CASTRUM_TRIAL') != '1' or os.environ.get('OF_DUTY') != '1'
                             or os.environ.get('OF_DUTY_COMBAT') == '0'
                             or not os.path.isfile(os.path.join(root or TRIAL_DIR,'..','scenes','69409.json'))):
            log('TRIAL 69409 needs Castrum combat and scenes')
            continue
        if qid == 70057 and not archon_route(load(qid, root), root):
            log('TRIAL 70057 needs the isolated Archon scenes and enabled QB5060 host')
            continue
        if qid == 70058:
            import qb_prompt
            if (any(os.environ.get(key) != '1' for key in ('OF_DUTY_PRAETORIUM_TRIAL','OF_DUTY_ULTIMA_TRIAL','OF_DUTY','OF_SCENES_NEW'))
                    or os.environ.get('OF_QB5061') != '1' or os.environ.get('OF_DUTY_COMBAT') == '0'
                    or os.environ.get('OF_NO_TRAVEL') == '1' or not qb_prompt.quest_served(qid)
                    or (os.environ.get('OF_QB_BIND') or '').strip().lower() == 'strict'
                    or 'noenemies' in {x.strip().lower() for x in os.environ.get('OF_QB_WIRE','').split(',')}
                    or not finale_files(lambda path: os.path.isfile(os.path.join(root or TRIAL_DIR,'..','..',path)))):
                log('TRIAL 70058 needs both duty trials, finale scenes, duty combat, travel and adapted 5061')
                continue
        if qid == 66058 and (os.environ.get('OF_SCENES_NEW') != '1' or
                             not os.path.isfile(os.path.join(root or TRIAL_DIR, 'scenes', '66058.json'))):
            log('TRIAL 66058 needs council scenes')
            continue
        if qid == 66057:
            import qb_prompt
            if (any(os.environ.get(k) != '1' for k in ('OF_SCENES_NEW','OF_QB65','OF_QUEST_EOBJ','OF_QUEST_EMOTE',
                    'OF_QUEST_VARS','OF_ROOM_WARP','OF_WORKSHOP_TRIAL','OF_QUEST_ALLOW_HANDOVER'))
                    or os.environ.get('OF_QUEST_VARS_SEED') == 'off' or os.environ.get('OF_NO_TRAVEL') == '1'
                    or (os.environ.get('OF_QB_BIND') or '').strip().lower() == 'strict' or not qb_prompt.quest_served(qid)
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR, 'scenes', '66057.json'))):
                log('TRIAL 66057 needs workshop travel, key trade, tower and QB65')
                continue
        if qid == 66541:
            import qb_prompt
            if (any(os.environ.get(k) != '1' for k in ('OF_SCENES_NEW','OF_QB64','OF_QUEST_RANGE','OF_QUEST_EMOTE',
                    'OF_QUEST_VARS','OF_ROOM_WARP','OF_WORKSHOP_TRIAL','OF_QUEST_ALLOW_HANDOVER'))
                    or os.environ.get('OF_QUEST_VARS_SEED') == 'off' or os.environ.get('OF_NO_TRAVEL') == '1'
                    or os.environ.get('OF_QUEST_RANGE_FALLBACK') == '0'
                    or (os.environ.get('OF_QB_BIND') or '').strip().lower() == 'strict' or not qb_prompt.quest_served(qid)
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR, 'scenes', '66541.json'))):
                log('TRIAL 66541 needs workshop travel, core trade, ride ranges and QB64')
                continue
        if qid == 66540:
            import qb_prompt
            if (any(os.environ.get(k) != '1' for k in ('OF_SCENES_NEW','OF_QB63','OF_QUEST_EOBJ','OF_QUEST_EMOTE',
                    'OF_QUEST_VARS')) or os.environ.get('OF_QUEST_VARS_SEED') == 'off'
                    or (os.environ.get('OF_QB_BIND') or '').strip().lower() == 'strict' or not qb_prompt.quest_served(qid)
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR, 'scenes', '66540.json'))):
                log('TRIAL 66540 needs QB63 patrol, targeted emote and seeded item')
                continue
        if qid in (66043,66064,66082) and (any(os.environ.get(k)!='1' for k in ('OF_ROOM_WARP','OF_QUEST_ALLOW_HANDOVER',
                'OF_QUEST_REPORT_TRADE','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN','OF_QUEST_VARS')) or
                os.environ.get('OF_QUEST_VARS_SEED')=='off' or
                not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes',f'{qid}.json'))):
            log(f'TRIAL {qid} needs boarding sites, guide, letters and scenes')
            continue
        if qid==66081 and (os.environ.get('OF_ROOM_WARP')!='1' or os.environ.get('OF_QUEST_VARS')!='1'
                or os.environ.get('OF_SCENES_NEW')!='1'
                or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66081.json'))):
            log('TRIAL 66081 requires banquet scenes, quest variables and the admiral room guide')
            continue
        if qid==65985 and (os.environ.get('OF_ROOM_WARP')!='1' or
                not os.path.isfile(os.path.join(root or TRIAL_DIR,'..','scenes','65985.json'))):
            log('TRIAL 65985 needs Lotus Stand guide and festival scenes')
            continue
        if qid==65983 and os.environ.get('OF_QB12')=='1':
            import qb_prompt
            if (os.environ.get('OF_QUEST_VARS')!='1' or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or (os.environ.get('OF_QB_BIND') or '').strip().lower()=='strict'
                    or {'noenemies','seq=early'}.intersection(v.strip().lower() for v in os.environ.get('OF_QB_WIRE','').split(','))
                    or not qb_prompt.quest_served(qid)):
                log('TRIAL 65983 needs bound QB12, counters and victory-only progress')
                continue
        if qid==65983 and (any(os.environ.get(k)!='1' for k in ('OF_ROOM_WARP','OF_SCENES_NEW','OF_QUEST_ALLOW_HANDOVER'))
                or not os.path.isfile(os.path.join(root or TRIAL_DIR,'..','scenes','65983.json'))):
            log('TRIAL 65983 needs guide, scenes and trade')
            continue
        if qid==65923 and (any(os.environ.get(k)!='1' for k in ('OF_SCENES_NEW','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN',
                'OF_QUEST_EVENT_ENEMIES','OF_QUEST_REPORT_TRADE','OF_QUEST_ALLOW_HANDOVER','OF_QUEST_VARS'))
                or not os.path.isfile(os.path.join(root or TRIAL_DIR,'..','scenes','65923.json'))):
            log('TRIAL 65923 needs two cargo sites, event enemy and report trade')
            continue
        if qid==65917 and (any(os.environ.get(k)!='1' for k in ('OF_SCENES_NEW','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN','OF_QUEST_EVENT_ENEMIES'))
                or not all(os.path.isfile(os.path.join(root or TRIAL_DIR,'..',path)) for path in ('scenes/65917.json','spawn-groups-e25d.json'))):
            log('TRIAL 65917 needs nest interaction and field enemy placements')
            continue
        if qid==65697 and (os.environ.get('OF_QB14')!='1' or os.environ.get('OF_QUEST_ALLOW_HANDOVER')!='1'
                           or os.environ.get('OF_QUEST_VARS_SEED')=='off'):
            log('TRIAL 65697 needs QB14 and seeded handover')
            continue
        if qid==66087:
            import qb_prompt
            if (not qb_prompt.quest_served(qid) or
                    not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66087.json'))):
                log('TRIAL 66087 needs the guard, seeded letter, exact wait site, scenes and five QB38 waves')
                continue
        if qid==65872:
            import qb_prompt
            if not qb_prompt.quest_served(qid):
                log('TRIAL 65872 needs QB39 with the bound four waves, ally, scenes and late result')
                continue
        if qid == 66080:
            import qb_prompt, station_flow
            battle = station_flow.instance_quests().get(qid) or {}
            enemies = battle.get('enemies') or []
            if (any(os.environ.get(k) != '1' for k in ('OF_QB36','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_ALLOW_HANDOVER'))
                    or (os.environ.get('OF_QUEST_VARS_SEED') or '').strip().lower() == 'off'
                    or (os.environ.get('OF_QB_BIND') or '').strip().lower() == 'strict'
                    or {'noenemies','seq=early'}.intersection(v.strip().lower() for v in os.environ.get('OF_QB_WIRE','').split(','))
                    or battle.get('questBattleId') != 36 or battle.get('promptSeq') != 2
                    or battle.get('hostTerritoryId') != 138 or battle.get('territoryTypeId') != 280
                    or battle.get('battleSeq') != 3 or battle.get('resultSequence') != 255
                    or battle.get('promptScene') != 4 or battle.get('cfc') != 334
                    or [(actor.get('id'), actor.get('levelRow')) for actor in battle.get('promptActors', [])]
                        != [(1003283, 4102420)]
                    or [a.get('levelRow') for a in battle.get('scriptAllies', [])] != [4102995,4102998,4103009,4103010,4103188]
                    or len(enemies) != 16 or {e.get('levelRow') for e in enemies} != {
                        4102991,4102992,4102993,4102994,4102999,4103000,4103001,4103170,
                        4103171,4103160,4103161,4103168,4103169,4103180,4103186,4103187}
                    or not all(e.get('status') == 'bound' and e.get('bnpcNameId')
                               and (e.get('param') or '').startswith('INIT_POP_') for e in enemies)
                    or not qb_prompt.quest_served(qid)
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR, 'scenes', '66080.json'))):
                log('TRIAL 66080 requires seeded letter, bound QB36, scenes and victory-only credit')
                continue
        if qid == 65950:
            import qb_prompt, station_flow
            battle = station_flow.instance_quests().get(qid) or {}
            enemies = battle.get('enemies') or []
            if (os.environ.get('OF_QB24') != '1' or os.environ.get('OF_SCENES_NEW') != '1'
                    or os.environ.get('OF_QUEST_VARS') != '1'
                    or (os.environ.get('OF_QB_BIND') or '').strip().lower() == 'strict'
                    or {'noenemies','seq=early'}.intersection(v.strip().lower() for v in os.environ.get('OF_QB_WIRE','').split(','))
                    or battle.get('questBattleId') != 24 or battle.get('promptSeq') != 3
                    or battle.get('hostTerritoryId') != 135 or battle.get('territoryTypeId') != 249
                    or [a.get('levelRow') for a in battle.get('scriptAllies', [])] != [3970427,3970428]
                    or battle.get('battleSeq') != 254 or battle.get('resultSequence') != 4
                    or battle.get('promptScene') != 4 or battle.get('cfc') != 313
                    or [(actor.get('id'), actor.get('levelRow')) for actor in battle.get('promptActors', [])]
                        != [(1002237, 3766655)]
                    or len(enemies) != 13 or {e.get('levelRow') for e in enemies} != {
                        3970651,3970655,3970671,3970673,3970684,3970685,3970686,3970675,4103658,
                        4167378,4167379,4167390,4167391}
                    or not all(e.get('status') == 'bound' and e.get('bnpcNameId') for e in enemies)
                    or not qb_prompt.quest_served(qid)
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR, 'scenes', '65950.json'))):
                log('TRIAL 65950 requires bound QB24, both guards, scenes and victory-only credit')
                continue
        if qid == 66005:
            import qb_prompt, station_flow
            battle = station_flow.instance_quests().get(qid) or {}
            if (os.environ.get('OF_SCENES_NEW') != '1' or os.environ.get('OF_QUEST_VARS') != '1'
                    or (os.environ.get('OF_QB_BIND') or '').strip().lower() == 'strict'
                    or {'noenemies','seq=early'}.intersection(v.strip().lower() for v in os.environ.get('OF_QB_WIRE','').split(','))
                    or battle.get('questBattleId') != 29 or not qb_prompt.quest_served(qid)
                    or not all(e.get('status') == 'bound' and e.get('bnpcNameId') for e in battle['enemies'])
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR, 'scenes', '66005.json'))):
                log('TRIAL 66005 requires bound QB29, scenes, counters and victory-only credit')
                continue
        if qid in (65665,65697):
            import qb_prompt
            if (os.environ.get('OF_SCENES_NEW')!='1' or os.environ.get('OF_QUEST_VARS')!='1'
                    or (os.environ.get('OF_QB_BIND') or '').strip().lower()=='strict'
                    or {'noenemies','seq=early'}.intersection(v.strip().lower() for v in os.environ.get('OF_QB_WIRE','').split(','))
                    or not qb_prompt.quest_served(qid)
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'..','e27-gap-order-4','scenes',f'{qid}.json'))):
                log(f'TRIAL {qid} needs scenes and a bound instance with credit on victory')
                continue
        if qid in (65711,69391) and (any(os.environ.get(k)!='1' for k in ('OF_SCENES_NEW','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN',
                'OF_QUEST_VARS','OF_QUEST_REPORT_TRADE','OF_QUEST_ALLOW_HANDOVER')) or
                not os.path.isfile(os.path.join(root or TRIAL_DIR, '.' if qid==65711 else '..','scenes',f'{qid}.json'))):
            log(f'TRIAL {qid} needs forest placements, counters and report trade')
            continue
        if qid == 65981:
            import qb_prompt
            if (any(os.environ.get(k) != '1' for k in ('OF_SCENES_NEW','OF_QB11','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN',
                    'OF_QUEST_REPORT_TRADE','OF_QUEST_ALLOW_HANDOVER','OF_QUEST_VARS')) or os.environ.get('OF_QUEST_VARS_SEED') == 'off'
                    or (os.environ.get('OF_QB_BIND') or '').strip().lower() == 'strict' or not qb_prompt.quest_served(qid)
                    or any(v.strip().lower() in ('noenemies','seq=early') for v in os.environ.get('OF_QB_WIRE','').split(','))
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'..','scenes','65981.json'))):
                log('TRIAL 65981 needs QB11, staged objects, scenes and seeded handover')
                continue
        if qid == 66503:
            import qb_prompt
            if (any(os.environ.get(k) != '1' for k in ('OF_SCENES_NEW','OF_QB86','OF_QUEST_EOBJ','OF_QUEST_REPORT_TRADE',
                    'OF_QUEST_ALLOW_HANDOVER','OF_QUEST_VARS')) or os.environ.get('OF_QUEST_VARS_SEED') == 'off'
                    or (os.environ.get('OF_QB_BIND') or '').strip().lower() == 'strict' or not qb_prompt.quest_served(qid)
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR, 'scenes', '66503.json'))):
                log('TRIAL 66503 needs QB86 campfire, scenes and seeded handover')
                continue
        if qid == 66519:
            import qb_prompt
            if (os.environ.get('OF_SCENES_NEW') != '1' or os.environ.get('OF_QB62') != '1' or (os.environ.get('OF_QB_BIND') or '').strip().lower() == 'strict'
                    or not qb_prompt.quest_served(qid)
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR, 'scenes', '66519.json'))):
                log('TRIAL 66519 needs QB62 instance, data bindings and rescue scene 3')
                continue
        if qid == 66477:
            import qb_prompt
            if (os.environ.get('OF_QB61') != '1' or (os.environ.get('OF_QB_BIND') or '').strip().lower() == 'strict'
                    or not qb_prompt.quest_served(qid)
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR, 'scenes', '66477.json'))):
                log('TRIAL 66477 needs QB61 instance, data bindings and rider scene 2')
                continue
        if qid == 66448:
            import qb_prompt
            if (os.environ.get('OF_QB60') != '1' or (os.environ.get('OF_QB_BIND') or '').strip().lower() == 'strict'
                    or not qb_prompt.quest_served(qid)
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR, 'scenes', '66448.json'))):
                log('TRIAL 66448 needs QB60 instance, data bindings and corrected scene 4')
                continue
        if qid == 66447 and (os.environ.get('OF_QUEST_EOBJ') != '1' or os.environ.get('OF_QUEST_VARS_COMPLETE') == 'first'
                or not os.path.isfile(os.path.join(root or TRIAL_DIR, 'scenes', '66447.json'))):
            log('TRIAL 66447 needs three crates and the trial scene map')
            continue
        if qid == 66446 and (os.environ.get('OF_QUEST_VARS') != '1' or os.environ.get('OF_QUEST_EVENT_ENEMIES') != '1'
                or os.environ.get('OF_QUEST_VARS_COMPLETE') == 'first'
                or not os.path.isfile(os.path.join(root or TRIAL_DIR, '..', 'scenes', '66446.json'))):
            log('TRIAL 66446 needs the event enemy, rescue scenes and all three credits')
            continue
        if qid == 66426 and (os.environ.get('OF_QUEST_VARS') != '1' or os.environ.get('OF_QUEST_VARS_SEED') == 'off'
                or not os.path.isfile(os.path.join(root or TRIAL_DIR, 'scenes', '66426.json'))):
            log('TRIAL 66426 needs password scenes and seeded letter')
            continue
        if qid == 66412 and (any(os.environ.get(k) != '1' for k in ('OF_QUEST_VARS', 'OF_QUEST_ALLOW_HANDOVER'))
                or os.environ.get('OF_QUEST_VARS_COMPLETE') == 'first' or os.environ.get('OF_QUEST_VARS_SEED') == 'off'
                or not os.path.isfile(os.path.join(root or TRIAL_DIR, 'scenes', '66412.json'))):
            log('TRIAL 66412 requires all eight targets and handovers')
            continue
        if qid in (66391, 66392) and (any(os.environ.get(k) != '1' for k in ('OF_QUEST_VARS', 'OF_QUEST_EOBJ'))
                or os.environ.get('OF_QUEST_VARS_COMPLETE') == 'first' or os.environ.get('OF_QUEST_VARS_SEED') == 'off'
                or not os.path.isfile(os.path.join(root or TRIAL_DIR, 'scenes/66391.json' if qid == 66391 else '../scenes/66392.json'))):
            log('TRIAL %d needs separate target credit and scene map' % qid)
            continue
        if qid == 66492 and (os.environ.get('OF_QUEST_EOBJ') != '1' or os.environ.get('OF_QUEST_VARS_COMPLETE') == 'first'
                             or not os.path.isfile(os.path.join(root or TRIAL_DIR, 'scenes', '66492.json'))):
            log('TRIAL 66492 needs crystal objects and the trial map')
            continue
        if qid in (66384, 66425, 66475, 66476) and (os.environ.get('OF_QUEST_EOBJ') != '1' or os.environ.get('OF_QUEST_VARS_COMPLETE') == 'first'):
            log('TRIAL cargo needs three separate object credits')
            continue
        if qid == 66393 and (any(os.environ.get(k) != '1' for k in ('OF_DUTY', 'OF_DUTY_TITAN_TRIAL', 'OF_QUEST_EOBJ'))
                or os.environ.get('OF_DUTY_COMBAT') == '0'
                or not os.path.isfile(os.path.join(root or TRIAL_DIR, '..', 'scenes', '66393.json'))):
            log('TRIAL 66393 needs Titan duty combat and object scenes')
            continue
        if qid == 66055 and (os.environ.get('OF_DUTY') != '1' or os.environ.get('OF_DUTY_GARUDA_TRIAL') != '1'
                             or os.environ.get('OF_DUTY_COMBAT') == '0' or os.environ.get('OF_SCENES_NEW') != '1'
                             or not os.path.isfile(os.path.join(root or TRIAL_DIR, 'scenes', '66055.json'))):
            log('TRIAL 66055 needs Garuda combat and arrival scenes')
            continue
        if qid == 66488 and (os.environ.get('OF_DUTY') != '1' or os.environ.get('OF_DUTY_VIGIL_TRIAL') != '1'
                             or os.environ.get('OF_DUTY_COMBAT') == '0' or os.environ.get('OF_SCENES_NEW') != '1'
                             or not os.path.isfile(os.path.join(root or TRIAL_DIR, 'scenes', '66488.json'))):
            log('TRIAL 66488 needs Vigil combat and arrival scenes')
            continue
        if qid == 66368 and (os.environ.get('OF_DUTY') != '1' or os.environ.get('OF_DUTY_BRAY_TRIAL') != '1'
                             or os.environ.get('OF_DUTY_COMBAT') == '0'):
            log('TRIAL 66368 requires the Brayflox duty trial and combat')
            continue
        if qid == 69406 and not os.path.isfile(os.path.join(root or TRIAL_DIR, 'scenes', '69406.json')):
            log('TRIAL missing 69406 trial scene map')
            continue
        if qid == 69401 and (any(os.environ.get(k) != '1' for k in
                                 ('OF_QUEST_EOBJ_SPAWN', 'OF_QUEST_ALLOW_HANDOVER', 'OF_QUEST_VARS')) or
                             os.environ.get('OF_QUEST_VARS_SEED') == 'off'):
            log('TRIAL 69401 needs spawned objects, handovers and seeded quest variables')
            continue
        if qid == 66463 and os.environ.get('OF_QUEST_VARS_COMPLETE') == 'first':
            log('TRIAL 66463 needs three distinct deliveries')
            continue
        if qid == 66054 and not os.path.isfile(os.path.join(root or TRIAL_DIR, 'scenes', '66054.json')):
            log('TRIAL 66054 needs concluding scene 7')
            continue
        if qid in (66054, 66345, 66346, 66348, 66357, 66358, 66386, 66463, 66537, 66538, 69401, 69406) and (os.environ.get('OF_QUEST_EOBJ') != '1' or
                                      os.environ.get('OF_QUEST_EVENT_ENEMIES') != '1' or
                                      not os.path.isfile(os.path.join(root or TRIAL_DIR, '..', 'scenes', '%d.json' % qid))):
            log('TRIAL %d needs quest objects and event enemies' % qid)
            continue
        if qid in (66054, 66336, 66348, 66357, 66358, 66368, 66384, 66386, 66425, 66447, 66463, 66475, 66476, 66492, 66537, 69406, 69407) and (any(os.environ.get(k) != '1' for k in
                                 ('OF_QUEST_REPORT_TRADE', 'OF_QUEST_ALLOW_HANDOVER', 'OF_QUEST_VARS')) or
                             os.environ.get('OF_QUEST_VARS_SEED') == 'off' or
                             not os.path.isfile(os.path.join(root or TRIAL_DIR, '..', 'scenes', '%d.json' % qid))):
            log('TRIAL %d requires report trades, handovers and seeded quest variables' % qid)
            continue
        if qid in (69399, 66476, 69408) and (os.environ.get('OF_QUEST_EMOTE') != '1' or
                             not os.path.isfile(os.path.join(root or TRIAL_DIR, 'scenes', '%d.json' % qid))):
            log(f'TRIAL {qid} requires targeted emotes and the trial scene map')
            continue
        q = load(qid, root)
        if q is None:
            log('TRIAL quest %d: no trial file data/original-client/quests/trial/%d.json; not added' % (qid, qid))
            continue
        if qid == 65856 and os.environ.get('OF_QB18_TRIAL') == '1':
            import qb_prompt
            try:
                with open(os.path.join(root or TRIAL_DIR, 'scenes', '65856.json'), encoding='utf-8') as f:
                    valid = cookie_route(q, json.load(f))
            except (OSError, ValueError):
                valid = False
            if not valid or not qb_prompt.quest_served(qid):
                log('TRIAL 65856 requires matched cookie scenes, four trades and bound QB18')
                continue
        if qid in plans.quests:
            log('TRIAL quest %d is already in playable.json; trial file not used' % qid)
            continue
        if qid==66255:
            required=('OF_SUPPLY','OF_QUEST_RANGE','OF_QUEST_RANGE_FALLBACK','OF_SCENES_NEW','OF_QUEST_VARS',
                      'OF_QUEST_REPORT_TRADE','OF_QUEST_ALLOW_HANDOVER','OF_QUEST_EVENT_ENEMIES',
                      'OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN')
            if (any(os.environ.get(k)!='1' for k in required) or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66255.json'))):
                log('TRIAL 66255 needs the witnesses, ambush, supply chest and report trade')
                continue
        if qid==66274:
            required=('OF_SURVEY','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN','OF_QUEST_EVENT_ENEMIES')
            if (any(os.environ.get(k)!='1' for k in required) or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66274.json'))
                    or [(x.get('eventEnemy') or {}).get('levelRow') for x in q['trial'].get('eventEnemies',[])]!=[4278548,4278551,4278555]
                    or sorted((o.get('eobjId',0),o.get('layoutInstanceId'),o.get('levelRow'),o.get('territoryId'))
                              for st in q['steps'] if st['seq']==1 for o in st.get('targetEobj',[]))
                       !=[(2001949+i,4268899+i,4268899+i,153) for i in range(5)]):
                log('TRIAL 66274 needs five survey sites and both ambushes')
                continue
        if qid==69394:
            required=('OF_MUSHROOMS','OF_QUEST_REPORT_TRADE','OF_QUEST_ALLOW_HANDOVER',
                      'OF_QUEST_VARS','OF_SCENES_NEW','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN')
            if (any(os.environ.get(k)!='1' for k in required) or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','69394.json'))
                    or sorted((o.get('eobjId',0),o.get('layoutInstanceId'),o.get('territoryId'))
                              for st in q['steps'] if st['seq']==2 for o in st.get('targetEobj',[]))
                       !=[(2001913+i,4268626+i,152) for i in range(3)]):
                log('TRIAL 69394 needs all three mushroom sites, inventory and report trade')
                continue
        if qid==66251:
            required=('OF_CONTACT','OF_QUEST_REPORT_TRADE','OF_QUEST_ALLOW_HANDOVER',
                      'OF_QUEST_EMOTE','OF_QUEST_VARS','OF_SCENES_NEW')
            if (any(os.environ.get(k)!='1' for k in required) or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66251.json'))):
                log('TRIAL 66251 needs the dance, inventory, trade and contact scenes')
                continue
        if qid in (66322,66323):
            required=('OF_FLOATING','OF_QUEST_REPORT_TRADE','OF_QUEST_ALLOW_HANDOVER','OF_QUEST_EVENT_ENEMIES',
                      'OF_QUEST_VARS','OF_SCENES_NEW','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN')
            sites=[(1,2001982,4273283)] if qid==66322 else [(1,2001983,4273290)]+[
                (2,2001984+i,row) for i,row in enumerate((4273291,4273292,4273293,4273294,4273296))]
            if (any(os.environ.get(k)!='1' for k in required) or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not {66322,66323}.issubset(ids())
                    or any(not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes',f'{i}.json')) for i in (66322,66323))
                    or [(e.get('bnpcBaseId'),e.get('bnpcNameId'),(e.get('eventEnemy') or {}).get('levelRow'))
                        for e in q['trial'].get('eventEnemies',[])]!=([(1899,1985,4285321)] if qid==66322 else [])
                    or [(s['seq'],o['eobjId'],o['levelRow']) for s in q['steps'] for o in s.get('targetEobj',[])
                        if o.get('territoryId')==154 and o.get('layoutInstanceId')==o['levelRow']]!=sites):
                log('TRIAL floating requires search, rock, five crystal sites, inventory and trade')
                continue
        if qid in (66311,66314):
            required=('OF_AMBUSH','OF_QUEST_EVENT_ENEMIES','OF_QUEST_VARS','OF_SCENES_NEW',
                      'OF_QUEST_REPORT_TRADE','OF_QUEST_ALLOW_HANDOVER')
            enemies={66311:[(1909,2001,4278416)],66314:[(2257,1984,4279871),(2258,1984,4279874)]}
            if (any(os.environ.get(k)!='1' for k in required) or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not set(enemies).issubset(ids())
                    or any(not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes',f'{i}.json')) for i in enemies)
                    or [(e.get('bnpcBaseId'),e.get('bnpcNameId'),(e.get('eventEnemy') or {}).get('levelRow'))
                        for e in q['trial'].get('eventEnemies',[])]!=enemies[qid]):
                log('TRIAL ambush pair requires both quests, scenes, trade and distinct field attackers')
                continue
        if qid==66292:
            required=('OF_BEACON','OF_QUEST_REPORT_TRADE','OF_QUEST_ALLOW_HANDOVER','OF_QUEST_EVENT_ENEMIES',
                      'OF_QUEST_VARS','OF_SCENES_NEW','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN')
            if (any(os.environ.get(k)!='1' for k in required) or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66292.json'))
                    or [(x.get('bnpcBaseId'),x.get('bnpcNameId'),(x.get('eventEnemy') or {}).get('levelRow'))
                        for x in q['trial'].get('eventEnemies',[])]!=[(363,1997,4279981)]
                    or [(o['eobjId'],o['levelRow'],o['territoryId']) for s in q['steps'] if s['seq']==1
                        for o in s.get('targetEobj',[])]!=[(2001965,4269998,145)]):
                log('TRIAL 66292 needs beacon site, guard, inventory and trade')
                continue
        if qid==66246:
            required=('OF_MILKROOT','OF_QUEST_REPORT_TRADE','OF_QUEST_ALLOW_HANDOVER','OF_QUEST_EVENT_ENEMIES',
                      'OF_QUEST_VARS','OF_SCENES_NEW','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN')
            if (any(os.environ.get(k)!='1' for k in required) or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66246.json'))
                    or [(o['eobjId'],o['levelRow'],o['territoryId']) for st in q['steps'] if st['seq']==2
                        for o in st.get('targetEobj',[])]!=[(2001902,4268415,152)]):
                log('TRIAL 66246 needs the milkroot site, event enemy, inventory and report trade')
                continue
        q = copy.deepcopy(q)
        if qid in (66422, 66425, 66446, 66475):
            q['capabilities'] = [c for c in q['capabilities'] if c != 'event-enemies']
        if qid==66196:
            import qb_prompt
            if (os.environ.get('OF_QB44')!='1' or not qb_prompt.quest_served(qid) or
                    [(s['seq'],s.get('questBattleId')) for s in q['steps'] if s['type']=='quest-battle']!=[(5,44)]):
                log('TRIAL 66196 needs post-duty QB44 and prompt support')
                continue
        if qid==69398:
            import qb_prompt
            if (not qb_prompt.quest_served(qid)
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','69398.json'))
                    or [(s['seq'],s.get('questBattleId')) for s in q['steps'] if s['type']=='quest-battle']!=[(4,13)]
                    or [(x.get('bnpcBaseId'),x.get('bnpcNameId'),(x.get('eventEnemy') or {}).get('levelRow'))
                        for x in q['trial'].get('eventEnemies',[])]!=[(62,59,4293402)]):
                log('TRIAL 69398 needs the pursuit scenes, ambush and QB13')
                continue
        if qid==66318:
            import qb_prompt
            if (not qb_prompt.quest_served(qid)
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66318.json'))
                    or [(s['seq'],s.get('questBattleId')) for s in q['steps'] if s['type']=='quest-battle']!=[(3,58)]
                    or [(o.get('eobjId'),o.get('layoutInstanceId'),o.get('territoryId'))
                        for s in q['steps'] if s['seq']==1 for o in s.get('targetEobj',[])]
                        !=[(2001980,4272326,146),(2001981,4272327,146)]):
                log('TRIAL 66318 needs five clues, trade and candidate-only QB58')
                continue
        if qid==66260:
            import qb_prompt
            if (not qb_prompt.quest_served(qid)
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66260.json'))
                    or [(s['seq'],s.get('questBattleId')) for s in q['steps'] if s['type']=='quest-battle']!=[(3,57)]):
                log('TRIAL 66260 needs the Claxio scene, battle and explicit QB57 candidate name')
                continue
        if qid in (66216,66217,66218):
            import qb_prompt
            if (not qb_prompt.quest_served(qid)
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes',f'{qid}.json'))
                    or [(s['seq'],s.get('questBattleId')) for s in q['steps'] if s['type']=='quest-battle']
                       !=[(2,qb_prompt.COMPANY_BATTLES[qid][0])]):
                log(f'TRIAL {qid} needs the crash site, crew prompt and matching company battle')
                continue
        if qid==65879:
            import qb_prompt
            entrance=q['trial'].get('dutyEntrance') or {}
            data=os.path.join(root or TRIAL_DIR,'..','..')
            if (not qb_prompt.quest_served(qid) or
                    not os.path.isfile(os.path.join(data,'duties','cfc-56.json')) or
                    not os.path.isfile(os.path.join(data,'spawns','encounters','1045.json')) or
                    os.path.isfile(os.path.join(data,'spawns','1045.json')) or
                    tuple(entrance.get(k) for k in ('territoryId','eobjId','levelRow','instanceContentGuide','instanceContentId','cfcId'))!=
                    (146,2002688,4374408,1900561,20001,56) or
                    [(s['seq'],s.get('questBattleId')) for s in q['steps'] if s['type']=='quest-battle']!=[(2,45)]):
                log('TRIAL 65879 needs the camp ambush and bound QB45')
                continue
        if qid in (66280,66282):
            required=('OF_SYLPH_LETTER','OF_QUEST_EMOTE','OF_SCENES_NEW','OF_QUEST_VARS',
                      'OF_QUEST_REPORT_TRADE','OF_QUEST_ALLOW_HANDOVER')
            if (any(os.environ.get(k)!='1' for k in required) or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or not {66280,66282}.issubset(ids())
                    or not all(os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes',f'{i}.json')) for i in (66280,66282))
                    or [(s['seq'],s.get('arrivalTerritory'),[r.get('actorId') for r in s['interactions']],
                         [r.get('scene') for r in s['scenes']]) for s in q['steps'] if s['type']=='station-proof']
                        !=([(1,None,[2001957],[3])] if qid==66280 else [(2,212,[5020000],[3])])):
                log('TRIAL sylph letter needs the emote, trade and both scene files')
                continue
        if qid==65899:
            if (any(os.environ.get(k)!='1' for k in ('OF_PILLARS','OF_SCENES_NEW','OF_QUEST_VARS'))
                    or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','65899.json'))
                    or q['requirements']['previous']!=[65625] or q['level']!=50
                    or q.get('capabilities')!=['cutscene','instance-duty']
                    or q['trial'].get('requiredClears')!=[59,60,61]
                    or [r.get('cfcId') for r in q.get('instances',[])]!=[59,60,61]
                    or [(s['seq'],s['type']) for s in q['steps']]!=[(0,'accept'),(1,'talk'),(255,'report')]
                    or q['rewards'].get('optionalItems')):
                log('TRIAL 65899 requires three prior duty checks on the host and the exact talk route')
                continue
        if qid==65624:
            if (any(os.environ.get(k)!='1' for k in ('OF_MARSHAL','OF_SCENES_NEW','OF_QUEST_VARS'))
                    or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','65624.json'))
                    or q['requirements']['previous']!=[65623] or q['level']!=50
                    or [s['seq'] for s in q['steps']]!=[0,1,2,3,255] or q['rewards'].get('optionalItems')
                    or [(i['actorId'],i['headScene']) for s in q['steps'][2:4] for i in s['interactions']
                        if i['actorId'] in (1010533,1010046)]!=[(1010533,5),(1010046,6)]):
                log('TRIAL 65624 requires separate meetings at 5110417 and 5041818')
                continue
        if qid==65618:
            if (any(os.environ.get(k)!='1' for k in ('OF_SCHOLAR','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN'))
                    or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','65618.json'))
                    or q['requirements']['previous']!=[69423] or q['level']!=50
                    or [s['seq'] for s in q['steps']]!=[0,1,2,255] or q['steps'][1]['type']!='wait-at-location'
                    or q['steps'][1].get('eventActionId')!=12 or q['steps'][1].get('eventAction',{}).get('CastTime')!=5
                    or [(o['eobjId'],o['levelRow'],o['territoryId']) for o in q['steps'][1].get('targetEobj',[])]!=[(2004661,5035253,156)]
                    or q['rewards'].get('optionalItems') or [(i['itemId'],i['count']) for i in q['rewards']['items']]!=[(9335,1)]):
                log('TRIAL 65618 requires the wait action, scene 3 and the fixed reward')
                continue
        if qid==65614:
            if (any(os.environ.get(k)!='1' for k in ('OF_COUNCIL','OF_SCENES_NEW','OF_QUEST_VARS'))
                    or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','65614.json'))
                    or q['requirements']['previous']!=[65613] or q['level']!=50
                    or [s['seq'] for s in q['steps']]!=[0,1,2,3,4,255]
                    or [sc.get('scene') for it in q['steps'][3]['interactions'] if it['actorId']==1000460 for sc in it['playPlan']]!=[6,7]):
                log('TRIAL 65614 requires the council confirmation and scene 7')
                continue
        if qid==65613:
            if (any(os.environ.get(k)!='1' for k in ('OF_HARRIERS','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_RANGE',
                        'OF_QUEST_RANGE_FALLBACK','OF_QUEST_EVENT_ENEMIES','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN'))
                    or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','65613.json'))
                    or q['requirements']['previous']!=[65611] or q['level']!=50
                    or [s['seq'] for s in q['steps']]!=[*range(8),255]
                    or q['steps'][5]['type']!='station-proof' or q['steps'][5].get('eventRange',{}).get('levelRow')!=5040702
                    or [(t.get('qty'),t.get('counter')) for t in q['steps'][5].get('todos',[])]!=[(2,None)]
                    or [(e.get('seq'),e.get('bnpcBaseId'),e.get('bnpcNameId'),e.get('eventEnemy',{}).get('levelRow'))
                        for e in q['trial'].get('eventEnemies',[])]!=[(5,726,3182,5040708),(5,3122,3182,5040710)]
                    or q['steps'][3].get('eventActionId')!=1 or q['steps'][3].get('eventAction',{}).get('CastTime')!=2
                    or [(o['eobjId'],o['levelRow'],o['territoryId']) for o in q['steps'][3].get('targetEobj',[])]!=[(2004657,5040259,155)]):
                log('TRIAL 65613 requires the search, range and both host enemies')
                continue
        if qid==65610:
            if (any(os.environ.get(k)!='1' for k in ('OF_STRIKE','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_RANGE',
                        'OF_QUEST_RANGE_FALLBACK','OF_QUEST_EVENT_ENEMIES','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN',
                        'OF_QUEST_ALLOW_HANDOVER','OF_QUEST_REPORT_TRADE'))
                    or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','65610.json'))
                    or q['requirements']['previous']!=[65605] or q['level']!=50
                    or [(s['seq'],s['type']) for s in q['steps']]!=[(0,'accept'),(1,'station-proof'),(2,'interact-eobj'),(255,'report')]
                    or q['steps'][1].get('eventRange',{}).get('levelRow')!=5099943
                    or [(e.get('seq'),e.get('wave'),e.get('bnpcBaseId'),e.get('bnpcNameId'),e.get('eventEnemy',{}).get('levelRow'))
                        for e in q['trial'].get('eventEnemies',[])]!=[(1,1,724,3182,5034793),(1,1,726,3182,5034794),
                        (1,1,725,3182,5034795),(1,2,724,3182,5034803),(1,2,725,3182,5034804)]
                    or q['steps'][2].get('eventActionId')!=1 or q['steps'][2].get('eventAction',{}).get('CastTime')!=2
                    or [(o['eobjId'],o['levelRow'],o['territoryId']) for o in q['steps'][2].get('targetEobj',[])]!=[(2005002,5391928,155)]):
                log('TRIAL 65610 requires the range, 3+2 host enemies and a single search')
                continue
        if qid==65605:
            if (any(os.environ.get(k)!='1' for k in ('OF_TRAITOR','OF_SCENES_NEW','OF_QUEST_VARS',
                                                       'OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN'))
                    or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','65605.json'))
                    or q['requirements']['previous']!=[65598] or q['level']!=50
                    or [s['seq'] for s in q['steps']]!=[0,1,2,3,4,255]
                    or [(s['type'],s.get('eventActionId'),[(o['eobjId'],o['levelRow'],o['territoryId'])
                         for o in s.get('targetEobj',[])]) for s in q['steps'][1:5]]!=[
                            ('wait-at-location',12,[(2004652,5033626,155)]),('wait-at-location',12,[(2004653,5033627,155)]),
                            ('wait-at-location',12,[(2004654,5033628,155)]),('interact-eobj',41,[(2004655,5033631,155)])]):
                log('TRIAL 65605 requires three waits and the final lookout')
                continue
        if qid==65589:
            required=('OF_FOURTH','OF_SCENES_NEW','OF_QUEST_EVENT_ENEMIES','OF_QUEST_VARS','OF_QUEST_RANGE',
                      'OF_QUEST_RANGE_FALLBACK')
            groups={5045803:[(5045805,61,1810),(5045806,62,1811),(5045807,63,1812)],
                    5045922:[(5045957,3566,3179),(5045960,64,1813),(5045961,63,1812)],
                    5046024:[(5046029,3566,3179),(5046030,3566,3179),(5046031,55,1809)],
                    5046034:[(5046037,61,1810),(5046039,62,1811),(5046040,55,1809),(5046042,64,1813),(5046043,64,1813)]}
            if (any(os.environ.get(k)!='1' for k in required) or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','65589.json'))
                    or q['requirements']['previous']!=[65588] or q['level']!=50
                    or [s['seq'] for s in q['steps']]!=[0,1,2,3,4,5,255]
                    or [s['seq'] for s in q['steps'] if s['type']=='station-proof']!=[3,4]
                    or q['steps'][3].get('eventRange',{}).get('levelRow')!=5045803
                    or [r['levelRow'] for r in q['steps'][4].get('eventRanges',[])]!=[5045922,5046024,5046034]
                    or [(e.get('seq'),e.get('rangeLevelRow'),e.get('eventEnemy',{}).get('levelRow'),
                         e.get('bnpcBaseId'),e.get('bnpcNameId')) for e in q['trial'].get('eventEnemies',[])]!=[
                            (3 if site==5045803 else 4,site,*enemy) for site,pack in groups.items() for enemy in pack]):
                log('TRIAL 65589 requires four battle sites with 3/3/3/5 enemies')
                continue
        if qid==65588:
            if (any(os.environ.get(k)!='1' for k in ('OF_SCRIBE','OF_SCENES_NEW','OF_QUEST_VARS'))
                    or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','65588.json'))
                    or q['requirements']['previous']!=[66996] or q['level']!=50
                    or [(s['seq'],s['type'],[n['enpcBaseId'] for n in s['targetEnpc']]) for s in q['steps']]!=[
                        (0,'accept',[1008969]),(1,'talk',[1010078]),(2,'talk',[1009959]),(255,'report',[1008700])]):
                log('TRIAL 65588 requires the four verified target rows and new scenes')
                continue
        if qid==66996:
            if (any(os.environ.get(k)!='1' for k in ('OF_UNIFORMS','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_ALLOW_HANDOVER'))
                    or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66996.json'))
                    or q['requirements']['previous']!=[66995] or q['level']!=50
                    or [s['seq'] for s in q['steps']]!=[0,1,2,3,255]
                    or q['steps'][2]['type']!='deliver-item'
                    or [(n['enpcBaseId'],n['levelRow'],n['territoryId']) for n in q['steps'][2]['targetEnpc']]
                       !=[(1009141+i,4867622+i,156) for i in range(8)]):
                log('TRIAL 66996 requires eight uniform recipients, inventory and handover')
                continue
        if qid==66995:
            required=('OF_FROST','OF_SCENES_NEW','OF_QUEST_EVENT_ENEMIES','OF_QUEST_VARS','OF_QUEST_RANGE',
                      'OF_QUEST_RANGE_FALLBACK')
            if (any(os.environ.get(k)!='1' for k in required) or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66995.json'))
                    or q['requirements']['previous']!=[66994] or q['level']!=50
                    or [s['seq'] for s in q['steps']]!=[*range(8),255]
                    or q['steps'][3]['type']!='station-proof'
                    or q['steps'][3].get('eventRange',{}).get('levelRow')!=4867918
                    or [(e.get('seq'),e.get('bnpcBaseId'),e.get('bnpcNameId'),e.get('eventEnemy',{}).get('levelRow'))
                        for e in q['trial'].get('eventEnemies',[])]!=[(3,3119,2875,4867904),(3,3120,2875,4867905)]):
                log('TRIAL 66995 requires the ice wall trigger and two distinct host enemies')
                continue
        if qid==66993:
            # The host assigns bits in targetEnpc order, not in scene-number order.
            groups={2:[1009133,1003282,1000915,1000918,1001000],5:[1009138,1009139,1000248,1006263],
                    8:[1009135,1009136,1001679,1001657,1001691]}
            if (any(os.environ.get(k)!='1' for k in ('OF_RECRUITMENT','OF_SCENES_NEW','OF_QUEST_VARS'))
                    or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66993.json'))
                    or q['requirements']['previous']!=[66992] or q['level']!=50
                    or [s['seq'] for s in q['steps']]!=[*range(10),255]
                    or any([n['enpcBaseId'] for n in q['steps'][seq]['targetEnpc']]!=ids
                           for seq,ids in groups.items())):
                log('TRIAL 66993 requires all three ordered recruitment rosters')
                continue
        if qid==69419:
            if (any(os.environ.get(k)!='1' for k in ('OF_UPRISING','OF_SCENES_NEW','OF_QUEST_EVENT_ENEMIES','OF_QUEST_VARS'))
                    or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','69419.json'))
                    or q['requirements']['previous']!=[66979] or q['level']!=50
                    or [(s['seq'],s['type']) for s in q['steps']]!=[(0,'accept'),(1,'station-proof'),(2,'talk'),(255,'report')]
                    or [(e.get('seq'),e.get('bnpcBaseId'),e.get('bnpcNameId'),e.get('eventEnemy',{}).get('levelRow'))
                        for e in q['trial'].get('eventEnemies',[])]!=[
                            (1,2852,2868,4841637),(1,2852,2868,4841638),(1,3114,2868,4841640),(1,3115,2868,4841641),
                            (1,3115,2868,4841642),(1,3116,2869,4841643),(1,3117,2870,4841644)]):
                log('TRIAL 69419 requires the seven enemy placements and post-battle talk')
                continue
        if qid==66979:
            if (any(os.environ.get(k)!='1' for k in ('OF_UNREST','OF_SCENES_NEW','OF_QUEST_EMOTE','OF_QUEST_VARS'))
                    or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66979.json'))
                    or q['requirements']['previous']!=[66978] or q['level']!=50
                    or [st['seq'] for st in q['steps']]!=[0,1,2,3,4,5,255]
                    or q['steps'][-1].get('emoteIds')!=[35]):
                log('TRIAL 66979 requires the two guards and targeted soothe')
                continue
        if qid==66895:
            required=('OF_GATES','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_RANGE','OF_QUEST_RANGE_FALLBACK',
                      'OF_QUEST_EVENT_ENEMIES')
            groups=[(1,4628666,[75,76]),(1,4628667,[78,79]),(2,4628668,[80,81,82,83]),
                    (2,4628669,[84,85,87,88]),(3,4628672,[92,93,94])]
            bases={1:2890,2:2892,3:2896}
            names={1:[2678,2679],2:[2680,2678,2679,2681],3:[2680,2681,2682]}
            if (any(os.environ.get(k)!='1' for k in required) or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66895.json'))
                    or q['requirements']['previous']!=[66894] or q['level']!=50
                    or [(s['seq'],[r['levelRow'] for r in s.get('eventRanges',[])]) for s in q['steps']
                        if s['type']=='station-proof']!=[(1,[4628666,4628667]),(2,[4628668,4628669]),(3,[4628672])]
                    or [(e.get('seq'),e.get('rangeLevelRow'),e.get('bnpcBaseId'),e.get('bnpcNameId'),
                         e.get('eventEnemy',{}).get('levelRow')) for e in q['trial'].get('eventEnemies',[])]!=[
                            (seq,site,bases[seq]+i,names[seq][i],4628600+n)
                            for seq,site,ids in groups for i,n in enumerate(ids)]):
                log('TRIAL 66895 requires three gates, five approaches and matching host enemies')
                continue
        if qid==66894:
            required=('OF_SCOUTS','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_RANGE','OF_QUEST_RANGE_FALLBACK',
                      'OF_QUEST_ALLOW_HANDOVER','OF_QUEST_REPORT_TRADE','OF_QUEST_EVENT_ENEMIES')
            if (any(os.environ.get(k)!='1' for k in required) or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66894.json'))
                    or q['requirements']['previous']!=[66892] or q['level']!=50
                    or [s['seq'] for s in q['steps'] if s['type']=='station-proof']!=[1,2,3]
                    or q['steps'][2].get('eventRange',{}).get('levelRow')!=4628585
                    or [(e.get('bnpcBaseId'),e.get('bnpcNameId'),e.get('eventEnemy',{}).get('levelRow'))
                        for e in q['trial'].get('eventEnemies',[])]!=[
                            (2861,2677,4628586),(2862,2677,4628587),(2863,2677,4628588)]):
                log('TRIAL 66894 requires medicine, range, three enemies and two distinct recoveries')
                continue
        if qid==66883:
            required=('OF_INQUIRY','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_RANGE',
                      'OF_QUEST_RANGE_FALLBACK','OF_QUEST_ALLOW_HANDOVER')
            if (any(os.environ.get(k)!='1' for k in required) or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66883.json'))
                    or q['requirements']['previous']!=[66882] or q['level']!=50
                    or [(s['type'],s.get('eventRange',{}).get('levelRow')) for s in q['steps']
                        if s['seq']==2]!=[('enter-area',4663959)]
                    or [(i['actorId'],i['headScene'],[(x.get('eventItemId'),x.get('count')) for x in i['tradeItems']])
                        for s in q['steps'] if s['seq']==6 and s['type']=='deliver-item'
                        for i in s['interactions'] if i.get('handsOverItems')]!=[
                            (1001966,20,[(2001202,1)]),(1001968,22,[(2001203,1)])]):
                log('TRIAL 66883 requires the Royal Promenade trigger and two distinct deliveries')
                continue
        if qid==66888:
            required=('OF_CARAVAN','OF_SCENES_NEW','OF_QUEST_EVENT_ENEMIES','OF_QUEST_VARS',
                      'OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN')
            if (any(os.environ.get(k)!='1' for k in required) or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66888.json'))
                    or q['requirements']['previous']!=[69417] or q['level']!=50
                    or [(e.get('bnpcBaseId'),e.get('bnpcNameId'),e.get('eventEnemy',{}).get('levelRow'))
                        for e in q['trial'].get('eventEnemies',[])]!=[(2848,2672,4622373)]
                    or [(o['eobjId'],o['levelRow'],o['territoryId']) for s in q['steps']
                        if s['seq']==2 and s['type']=='station-proof' for o in s.get('targetEobj',[])]
                       !=[(2003573,4622363,140)]):
                log('TRIAL 66888 requires the caravan lookout and a single host enemy')
                continue
        if qid==66882:
            required=('OF_CRYSTAL_THEFT','OF_SCENES_NEW','OF_QUEST_EVENT_ENEMIES','OF_QUEST_VARS',
                      'OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN')
            if (any(os.environ.get(k)!='1' for k in required) or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66882.json'))
                    or q['requirements']['previous']!=[69415] or q['level']!=50
                    or [(e.get('bnpcBaseId'),e.get('bnpcNameId'),e.get('eventEnemy',{}).get('levelRow'))
                        for e in q['trial'].get('eventEnemies',[])]!=[
                            (2853,2670,4620255),(2853,2670,4620256),(2877,2670,4620257),(2877,2670,4620258)]
                    or [(o['eobjId'],o['levelRow'],o['territoryId']) for s in q['steps']
                        if s['seq']==2 and s['type']=='station-proof' for o in s.get('targetEobj',[])
                        if o['eobjId']==2003561]!=[(2003561,4620227,140)]):
                log('TRIAL 66882 requires observation post and four distinct host event enemies')
                continue
        if qid==66728:
            required=('OF_WHITE_TRAIL','OF_QUEST_RANGE','OF_QUEST_EVENT_ENEMIES','OF_SCENES_NEW','OF_QUEST_VARS')
            if (any(os.environ.get(k)!='1' for k in required) or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_RANGE_FALLBACK')=='0'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66728.json'))
                    or q['requirements']['previous']!=[66727] or q['level']!=50
                    or [(v.get('bnpcBaseId'),v.get('bnpcNameId'),v.get('eventEnemy',{}).get('levelRow'))
                        for v in q['trial'].get('eventEnemies',[])]!=[
                            (2477,692,4502922),(2477,692,4502923),(2477,692,4502924),(2478,693,4502925),
                            (2479,694,4502927),(2479,694,4502928),(2480,695,4502929),(2480,695,4502930),
                            (2481,697,4502931),(2481,697,4502932)]
                    or [(s['seq'],s.get('eventRange',{}).get('levelRow')) for s in q['steps']
                        if s['type']=='station-proof']!=list(enumerate((4502916,4502918,4502919,4502920,4502921),2))):
                log('TRIAL 66728 requires all five trail ranges and host enemies')
                continue
        if qid==69410:
            required=('OF_CHASE','OF_QUEST_RANGE','OF_QUEST_EVENT_ENEMIES','OF_SCENES_NEW','OF_QUEST_VARS')
            if (any(os.environ.get(k)!='1' for k in required) or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_RANGE_FALLBACK')=='0'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','69410.json'))
                    or q['requirements']['previous']!=[66711] or q['level']!=50
                    or [(e.get('bnpcBaseId'),e.get('bnpcNameId'),(e.get('eventEnemy') or {}).get('levelRow'))
                        for e in q['trial'].get('eventEnemies',[])]!=[(320,687,4500980)]
                    or [(s['seq'],s.get('eventRange',{}).get('levelRow')) for s in q['steps']
                        if s['type']=='station-proof']!=[(5,8308399)]
                    or [(n['enpcBaseId'],n['levelRow']) for s in q['steps'] if s['seq']==3 for n in s['targetEnpc']]
                       !=[(1006309,4258213),(1006306,4258196)]):
                log('TRIAL 69410 requires two interviews, verified range and host event enemy')
                continue
        if qid==66335:
            required=('OF_FLOATING','OF_QUEST_RANGE','OF_QUEST_RANGE_FALLBACK','OF_QUEST_EVENT_ENEMIES',
                      'OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_REPORT_TRADE','OF_QUEST_ALLOW_HANDOVER')
            if (any(os.environ.get(k)!='1' for k in required) or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or not {66322,66323}.issubset(ids())
                    or not all((plans.get(x) or {}).get('trial') for x in (66322,66323))
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66335.json'))
                    or sorted(q['requirements']['previous'])!=[66322,66323] or q['requirements']['previousJoin']!='all'
                    or [(e.get('bnpcBaseId'),e.get('bnpcNameId'),(e.get('eventEnemy') or {}).get('levelRow'))
                        for e in q['trial'].get('eventEnemies',[])]!=[(182,207,4299601)]
                    or [(st.get('eventRange',{}).get('levelRow'),[i['actorId'] for i in st['interactions']])
                        for st in q['steps'] if st['seq']==1 and not st.get('targetEobj')]!=[(4299594,[5000000,1007541])]):
                log('TRIAL 66335 requires both branches, range, ambush and NPC recovery')
                continue
        if qid==66337:
            if (any(os.environ.get(k)!='1' for k in ('OF_DUTY_MANOR_TRIAL','OF_DUTY','OF_SCENES_NEW',
                    'OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN','OF_QUEST_VARS'))
                    or not (plans.get(66336) or {}).get('trial') or os.environ.get('OF_DUTY_COMBAT')=='0'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66337.json'))
                    or not all(os.path.isfile(os.path.join(root or TRIAL_DIR,'..','..',p))
                               for p in ('duties/cfc-6.json','spawns/encounters/1040.json'))
                    or [(s['seq'],s.get('dutyClearCfcId')) for s in q['steps'] if s['type']=='instance-entry']!=[(2,6)]
                    or [(s['seq'],s.get('arrivalTerritory'),[r.get('actorId') for r in s['interactions']],
                         [r.get('scene') for r in s['scenes']]) for s in q['steps'] if s['type']=='station-proof']
                        !=[(3,148,[5020000],[4])]):
                log('TRIAL 66337 requires 66336, manor gate, CFC6 and return scene')
                continue
        if qid==65620:
            if (any(os.environ.get(k)!='1' for k in ('OF_ICE','OF_DUTY','OF_SCENES_NEW','OF_QUEST_VARS'))
                    or os.environ.get('OF_DUTY_COMBAT')=='0' or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','65620.json'))
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'..','..','duties','cfc-79.json'))
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'..','..','duties','result-contracts','79.json'))
                    or q['requirements']['previous']!=[65618] or q['level']!=50
                    or [s['seq'] for s in q['steps']]!=[0,1,2,3,4,5,255]
                    or [(s['seq'],s.get('dutyClearCfcId')) for s in q['steps'] if s['type']=='instance-entry']!=[(4,79),(5,None)]
                    or q['steps'][5].get('arrivalTerritory')!=155
                    or [r.get('actorId') for r in q['steps'][5]['interactions']]!=[5020000]
                    or [r.get('scene') for r in q['steps'][5]['scenes']]!=[12]):
                log('TRIAL 65620 requires CFC79 and a distinct host-confirmed return')
                continue
        if qid == 66726:
            if not moogle_route(q, root):
                log('TRIAL 66726 needs the escort route, exact targets and separated host outcomes')
                continue
            plans.moogle_enabled = moogle_enabled
            if moogle_trial_enabled():
                plans.moogle_trial_enabled = moogle_trial_enabled
            # The dedicated routes never use the generic instance handler.
            q['capabilities'] = [c for c in q['capabilities'] if c != 'instance-duty']
        if qid == 66897:
            if not leviathan_route(q, root):
                log('TRIAL 66897 requires standalone CFC 72, both actors, travel and room 198')
                continue
            plans.leviathan_enabled = leviathan_enabled
            plans.leviathan_sites = LEVIATHAN_SITES
            q['capabilities'] = []  # Host-only clear. No general NPC grants this step.
        if qid == 69421:
            if not thunder_route(q, root):
                log('TRIAL 69421 requires enabled travel, EVENTRANGE0, trial actor 2987, CFC 77 and a distinct return to 152')
                continue
            plans.thunder_enabled = thunder_enabled
            plans.thunder_sites = THUNDER_NPCS
            # There is no EObj in this definition. The host alone accepts the eight-player clear.
            q['capabilities'] = [c for c in q['capabilities'] if c not in ('eobj-interact', 'instance-duty')]
        if qid==65611:
            if (any(os.environ.get(k)!='1' for k in ('OF_SNOW','OF_DUTY','OF_SCENES_NEW','OF_QUEST_VARS'))
                    or os.environ.get('OF_DUTY_COMBAT')=='0' or os.environ.get('OF_QUEST_VARS_SEED')=='off'
                    or os.environ.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','65611.json'))
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'..','..','duties','cfc-27.json'))
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'..','..','duties','result-contracts','27.json'))
                    or q['requirements']['previous']!=[65610] or q['level']!=50
                    or [s['seq'] for s in q['steps']]!=[0,1,2,3,4,5,255]
                    or [(s['seq'],s.get('dutyClearCfcId')) for s in q['steps'] if s['type']=='instance-entry']!=[(4,27),(5,None)]
                    or q['steps'][5].get('arrivalTerritory')!=155
                    or [r.get('actorId') for r in q['steps'][5]['interactions']]!=[5020000]
                    or [r.get('scene') for r in q['steps'][5]['scenes']]!=[26]):
                log('TRIAL 65611 requires CFC27 and a distinct host-confirmed return')
                continue
        if qid==66050:
            if (any(os.environ.get(k)!='1' for k in ('OF_DUTY_TOTO_TRIAL','OF_DUTY','OF_SCENES_NEW'))
                    or os.environ.get('OF_DUTY_COMBAT')=='0'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes','66050.json'))
                    or not all(os.path.isfile(os.path.join(root or TRIAL_DIR,'..','..',p))
                               for p in ('duties/cfc-1.json','spawns/encounters/1039.json'))
                    or [(s['seq'],s.get('dutyClearCfcId')) for s in q['steps'] if s['type']=='instance-entry']!=[(2,1)]
                    or [(s['seq'],s.get('arrivalTerritory'),[r.get('actorId') for r in s['interactions']],
                         [r.get('scene') for r in s['scenes']]) for s in q['steps'] if s['type']=='station-proof']
                        !=[(3,153,[5020000],[4])]):
                log('TRIAL 66050 requires CFC1 and post-clear arrival scene 4')
                continue
        if qid in (65781,66213,66196,65879):
            required={65781:(4,4),66213:(2,2),66196:(3,3),65879:(4,56)}[qid]
            if (os.environ.get('OF_DUTY')!='1' or os.environ.get('OF_DUTY_COMBAT')=='0'
                    or not os.path.isfile(os.path.join(root or TRIAL_DIR,'scenes',str(qid)+'.json'))
                    or [(s['seq'],s.get('dutyClearCfcId')) for s in q['steps'] if s['type']=='instance-entry']!=[required]):
                log('TRIAL %d requires scenes, combat and CFC %d clear' % (qid,required[1]))
                continue
            q['capabilities'] = [c for c in q['capabilities'] if c != 'instance-duty']
        if qid == 70058:
            if [(s['seq'],s.get('dutyClearCfcId')) for s in q['steps'] if s['type']=='instance-entry'] != [(2,16),(4,830)]:
                continue
            if [s['seq'] for s in q['steps'] if s['type']=='enter-area'] != [3,5,7]:
                continue
            q['capabilities'] = [c for c in q['capabilities'] if c not in ('instance-duty','scene-zone-move')]
        if qid == 69409:
            if [(s['seq'],s.get('dutyClearCfcId')) for s in q['steps'] if s['type']=='instance-entry'] != [(2,15)]:
                continue
            log('TRIAL 69409 adapted three-placement clear, native terminal phase OPEN')
            q['capabilities'] = [c for c in q['capabilities'] if c != 'instance-duty']
        if qid == 66055:
            if not any(s['seq']==2 and s.get('dutyClearCfcId')==58 for s in q['steps']):
                continue
            q['capabilities'] = [c for c in q['capabilities'] if c != 'instance-duty']
        if qid == 66488:
            if not any(s['seq']==3 and s.get('dutyClearCfcId')==11 for s in q['steps']):
                continue
            q['capabilities'] = [c for c in q['capabilities'] if c != 'instance-duty']
        if qid == 66393:
            # Sequence 2 is completed by the duty host only. Scene 3 ends faded.
            if not any(s['seq'] == 2 and s.get('dutyClearCfcId') == 57 for s in q['steps']):
                continue
            q['capabilities'] = [c for c in q['capabilities'] if c != 'instance-duty']
        if qid == 66391:
            path = os.path.join(root or TRIAL_DIR, '..', '..', 'npcs-additions', '137.json')
            try:
                with open(path, encoding='utf-8') as src:
                    nodes = [n for n in json.load(src)['npcs'] if n['enpcBaseId'] == 1006676 and n['instanceId'] == 4258769
                             and n['spawn']['policy'] == 'quest-gated' and n['spawn']['questIds'] == [qid]
                             and n['levelRow']['territory'] == 137 and n['appearance']['complete']]
            except (OSError, KeyError, ValueError, TypeError):
                nodes = []
            if len(nodes) != 1:
                log('TRIAL 66391 missing banquet issuer')
                continue
            q['banquetIssuer'] = nodes[0]
            q['capabilities'] = [c for c in q['capabilities'] if c != 'event-npc']
        for st in q['steps']:
            if qid==66087 and st['seq'] in (2,3):
                continue  # The waiting point opens the prompt. Only the battle host can credit victory.
            if qid==65951 and st['seq']==2 and q['trial'].get('shipParts'):
                continue  # Pickup and ambush notices are driven by the host receipt.
            if (qid,st['seq']) in ((66280,1),(66282,2)):
                continue  # Targetless lookout and territory arrival are not NPC dialogue.
            if qid==69419 and st['seq']==1:
                continue  # Opening talk only starts the battle.
            if qid==66996 and st['seq']==2:
                continue  # Each volunteer has a separate conditional trade.
            if qid==65624 and st['seq']==3:
                continue  # Prompt only. It cannot grant a win or launch the unbound battle.
            if qid==65618 and st['seq']==1:
                continue  # Only the timed interaction at 5035253 can start scene 3.
            if qid==65613 and st['seq'] in (3,5):
                continue  # Search and range are not NPC dialogue.
            if qid==65610 and st['seq'] in (1,2):
                continue
            if qid==65605 and st['seq'] in (1,2,3,4):
                continue  # Only the matching field object and event action can finish the step.
            if qid==65589 and st['seq'] in (3,4):
                continue  # Area battles. The rescue dialogue also needs three confirmed defeats.
            if qid==66995 and st['seq']==3:
                continue  # The cylinder, not an NPC or object, triggers the fight.
            if qid in (66894,66895) and st['seq'] in (1,2,3):
                continue  # Scouts and gates use dedicated triggers.
            if qid==66883 and st['seq'] in (2,6):
                continue  # Area and two individually routed deliveries.
            if qid in (66882,66888) and st['seq']==2:
                continue  # One lookout starts the ambush. Only the host credits defeats.
            if qid==66728 and 2<=st['seq']<=6:
                continue  # Armed cylinders, never a talk or map-object credit.
            if qid==69410 and st['seq']==5:
                continue  # The field host confirms the kill. Neither warning nor denial is a receipt.
            if (qid==66335 and st['seq']==1) or (qid==66337 and st['seq'] in (1,2,3)):
                continue  # Range and recovery, gate, duty and return are not NPC dialogue.
            if qid in (66726, 66897):
                continue  # Dedicated map, including mutually exclusive waiting and success branches.
            if qid == 69421 and st['seq'] in (4, 5, 6):
                continue  # Server-position entry, real duty clear and return are not NPC interactions.
            if qid in (65611,65620) and st['seq'] in (4,5):
                continue  # No local clear. Only a host-issued seq 5 can play the return.
            if qid==66050 and st['seq'] in (2,3):
                continue  # Duty clear and return scene, never generic NPC credit.
            if qid==69398 and st['seq'] in (2,4):
                continue  # Wait for host confirmation of the field defeat and battle result.
            if qid==66318 and st['seq'] in (1,3):
                continue  # Five host receipts and the battle outcome own these two steps.
            if qid==66260 and st['seq']==3:
                continue  # The rescue is a battle prompt, not a talk completion.
            if qid in (66216,66217,66218) and st['seq']==2:
                continue  # The crew prompt waits for the range; only battle victory can advance it.
            if qid==66047 and st['seq']==2:
                continue  # Two waiting sites plus the Limsa NPC, not a single mandatory NPC.
            if qid==66158 and st['seq']==2 and st['type']=='interact-eobj':
                continue
            if qid==66156 and st['seq'] in (2,3) and st['type']=='interact-eobj':
                continue  # Only the two consecutive object interactions advance these stages.
            if qid==66255 and st['seq']==3 and st['type']=='station-proof':
                continue  # Only the field can confirm four deaths before chest recovery.
            if qid==66274 and st['seq']==1 and st['type']=='station-proof':
                continue  # Survey and ambush receipts, not NPC talk.
            if qid==69394 and st['seq']==2 and st['type']=='kill':
                continue  # Three individually credited mushrooms and two field kills.
            if qid==66251 and st['seq']==3 and st['type']=='use-emote':
                continue  # Talk is only a reminder. The host confirms the targeted dance.
            if (qid,st['seq']) in ((66311,3),(66314,1)) and st['type']=='station-proof':
                continue  # NPC triggers the ambush. Only host defeats can clear it.
            if qid==66323 and st['seq']==2 and st['type']=='interact-eobj':
                continue  # Five host-credited sites, no NPC dialogue.
            if qid in (66322,66323) and st['seq']==1 and st['type']=='station-proof':
                continue
            if qid==66292 and st['seq']==1 and st['type']=='station-proof':
                continue  # Ignition and enemy defeat belong to the field host.
            if qid==66246 and st['seq']==2 and st['type']=='station-proof':
                continue  # The field records item use, defeat and recovery.
            if qid==66154 and st['seq']==1 and st['type']=='station-proof':
                continue  # The three body placements have no client dialogue.
            if qid==66039 and st['seq']==1:
                continue  # Site searches start ambushes. Field deaths grant stones.
            if qid==65843 and st['seq']==1:
                continue  # Inventory confirmation triggers the ambush. The popup grants nothing.
            if qid==65939 and st['seq'] in (2,3):
                continue  # Object selection and ignition have separate, non-dialogue receipts.
            if qid in (66043,66064,66082) and st['type']=='envoy-flight':
                continue  # Only the host confirms arrival after the boarding scene.
            if qid == 69391 and st['seq']==1:
                continue  # Object plus ambient kills, not an NPC interaction.
            if qid == 65981 and st['seq']==2:
                continue  # The instance host owns the result, no NPC scene.
            if (qid,st['seq']) in ((65781,4),(66213,2),(66196,3),(66196,5),(65879,2),(65879,4)):
                continue  # During a dungeon step, dialogue is reminder-only.
            if qid == 69409 and st['seq'] == 2:
                continue  # Duty guide only, no talk credit.
            if qid == 70057 and st['seq'] in (3, 4):
                continue  # Battle prompt and verified return have no NPC action.
            if qid == 70058 and st['seq'] in (2,3,4,5,6,7):
                continue  # Guide, arrival and exact ACTOR5 prompt have dedicated handlers.
            if qid == 69406 and st['seq']==2 and st['type']=='kill' and not st.get('targetEnpc'):
                continue  # Only the credited guardian advances this objective.
            if (qid == 66446 and st['seq'] == 1 and st['type'] == 'kill' and not st.get('targetEnpc')
                    and [k['eventEnemy']['levelRow'] for k in st['kills']] == [4293113]
                    and not any(i['completesStep'] for i in st['interactions'])):
                # The enemy defeat advances this step. All four NPC scenes are warnings only.
                continue
            if qid in (66475,66538) and st['seq'] == 1 and st['type'] == 'kill':
                continue  # The snowdrift is an object, not an NPC.
            if qid == 66517 and st['type'] == 'interact-eobj':
                continue  # The footprint object supplies the scene.
            if qid == 66447 and st['seq'] == 3 and st['type'] == 'interact-eobj':
                continue  # Three distinct objects, not an NPC scene.
            if qid == 69408 and st['seq'] == 2:
                continue  # Targeted emote only.
            if qid == 66057 and st['seq'] in (5,6):
                continue  # Tower prompt and Ul'dah arrival.
            if qid == 66540 and st['seq'] == 2 and st.get('questBattleId') == 63:
                continue  # Entry only via the designated object.
            if qid == 66503 and st['seq'] == 3 and st.get('questBattleId') == 86:
                continue  # Only the campfire starts the battle.
            if qid == 66055 and st['seq'] in (2,3):
                continue  # Handled by duty clear and the Ul’dah arrival event.
            if qid == 66488 and st['seq'] in (3,4):
                continue  # Handled by duty clear and the Gridania arrival event.
            plans._scenes_from_interactions(st)
            if qid == 66393 and st['seq'] == 2 and st['type'] == 'instance-entry':
                st.pop('scenesBlocked', None)
        plans.quests[qid] = q
        added.append(qid)
        t = q['trial']
        log('TRIAL quest %d %s added to the offer list (%s=%s): scene order %s, source %s; NEVER played in the client; unverified: %s'
            % (qid, q.get('name'), SWITCH, os.environ.get(SWITCH), t.get('order'), t.get('source'), '; '.join(t.get('unverified') or [])))
    return added


def scene_docs(base_docs, root=None):
    """A SceneDocs that reads trial/scenes/<id>.json for the trial ids and the normal folder for every other quest."""
    cls = type(base_docs)
    trial_root = os.path.join(root or TRIAL_DIR, 'scenes')

    class TrialSceneDocs(cls):
        def get(self, quest_id):
            if quest_id == 66726 and (not moogle_enabled() or (quest_id not in self._cache
                    and not moogle_route(load(quest_id, root), root))):
                return None
            if quest_id == 66897 and quest_id in ids() and (not leviathan_enabled() or (
                    quest_id not in self._cache and not leviathan_route(load(quest_id, root), root))):
                return None
            if quest_id == 69421 and (not thunder_enabled() or (quest_id not in self._cache
                    and (quest_id not in ids() or not thunder_route(load(quest_id, root), root)))):
                return None
            if quest_id == 70057 and quest_id not in self._cache and (
                    quest_id not in ids() or not archon_route(load(quest_id, root), root)):
                return None
            if quest_id not in self._cache and quest_id in ids():
                p = os.path.join(trial_root, '%d.json' % quest_id)
                if quest_id in (65665,65697):
                    p=os.path.join(root or TRIAL_DIR,'..','e27-gap-order-4','scenes',f'{quest_id}.json')
                if os.path.isfile(p) and load(quest_id, root) is not None:
                    with open(p, encoding='utf-8') as f:
                        self._cache[quest_id] = json.load(f)
            doc = cls.get(self, quest_id)
            if quest_id==65983 and doc and quest_id in ids() and os.environ.get('OF_QB12')=='1':
                # Scene 5 belongs to the doorman. Keep the TC battle prompt alone, on ACTOR3.
                rows=[row for row in doc['interactions'] if row['sequence']==2 and row['actor']['id']==1000456]
                if len(rows)!=1:
                    return None
                prompts=[sc for sc in rows[0]['scenes'] if sc['scene']==6 and (sc.get('startsQuestBattle') or {}).get('questBattleId')==12]
                if len(prompts)!=1:
                    return None
                prompt=dict(rows[0],headScene=6,scenes=prompts,playPlan=[dict(scene=6,playAfter=None,when=None)])
                return dict(doc,interactions=[row for row in doc['interactions'] if row['sequence']!=2]+[prompt])
            if quest_id==65923 and doc and quest_id in ids():
                for row in doc['interactions']:
                    if row['sequence']==255 and row['actor']['id']==1000470 and row['headScene']==23:
                        row['tradeItems']=[dict(define='ITEM0',eventItemId=2000237,count=2)]
            if (quest_id==65915 and doc and not getattr(self,'_pouch_trade',False) and quest_id in ids()
                    and all(os.environ.get(k)=='1' for k in ('OF_SCENES_NEW','OF_QUEST_ALLOW_HANDOVER','OF_QUEST_REPORT_TRADE'))):
                # TC scene 5 trades ITEM0 x1. The link to the sole reward scene is inferred.
                import trade_multi
                self._cache[quest_id] = doc = trade_multi._patched(doc,[dict(seq=255,actorId=1000748,
                    basis='SubFst058 scene 5 NpcTrade; inferred reward link',
                    scenes=[dict(scene=5,role='item-hand-over',handsOverItems=True,isCutscene=False)],
                    tradeItems=[dict(define='ITEM0',eventItemId=2000191,count=1)],
                    playPlan=[dict(scene=5,playAfter=None,when=None),
                              dict(scene=94,playAfter=5,when=dict(returnIndex=0,op='==',value=1))])])
                self._pouch_trade = True
            return doc

    return TrialSceneDocs(base_docs.root)


def before_client(front, op, p):
    """Guard, called under front.lock just before EventFlow.on_client: a status-0 return of a trial scene marked `trialRequireYes` that
    carries NO params (after the 2-dword quest tail) is not a Yes. scene_flow.SceneRun would advance the step on an empty talk return, so the
    run gets a private copy of its interaction with completesStep off (the cached scene map is not touched). INFERRED rule, never seen live."""
    try:
        flow = getattr(front, 'evflow', None)
        if flow is None or not ids():
            return False
        import event_packets as ep
        d = ep.decode_client(op, p)
        if not d or d.get('kind') not in ('return', 'return_ext') or d.get('handler') not in ids() or d.get('status'):
            return False
        s = flow.open.get(d['handler'])
        run = s.ctx.get('run') if s is not None else None
        if run is None or run.done or run.cur != d.get('scene') or not run.by_scene[run.cur].get('trialRequireYes'):
            return False
        params = list(d.get('params') or [])
        if len(params) >= 2:
            params = params[:-2]
        if params:
            return False
        run.it = dict(run.it, completesStep=False)
        front.L('TRIAL guard quest %d scene %d: empty return (raw %s) is not a Yes; step not advanced (INFERRED rule)'
                % (d['handler'], d['scene'], list(d.get('params') or [])))
        return True
    except Exception as e:   # never break the client packet path
        try:
            front.L('TRIAL guard error %r (ignored)' % (e,))
        except Exception:
            pass
        return False


def after_rules(front, msg, step=None):
    """Called after the flow applied a rules answer (the EventFinish is already out): an ACCEPTED quest-result `talk` of a trial quest whose
    entry reached the `nextSeq` of a trial afterStep asks the rules host for the move (command MOVE_COMMAND + quest id). The host owns the
    point and the saved location and answers with `warp` (-> front.r_warp -> ActorSetPos), so there is exactly one ActorSetPos and a relog
    returns to the same point (E26-fix; before it the front moved alone and the host never knew). INFERRED mechanism."""
    try:
        if not ids() or msg.get('type') != 'quest-result' or not msg.get('accepted'):
            return False
        qid = int(msg.get('questId') or 0)
        # 66055 travels only on a confirmed scene return. A rules reply alone
        # (including a late or duplicate one) must never move the character.
        if qid == 66055 or qid not in ids():
            return False
        if qid == 65643:
            # Only the matching, finished conversation may request a lift, once.
            if getattr(step, 'lift_reply', None) is not msg:
                return False
            step.lift_reply = None
        q = load(qid)
        entry = msg.get('entry') or {}
        for a in (q or {}).get('trial', {}).get('afterStep', []):
            if a.get('op') == msg.get('op') and a.get('warp') and int(entry.get('seq', -1)) == int(a.get('nextSeq', -2)):
                link = getattr(front, 'link', None)
                if link is None:
                    front.L('TRIAL quest %d after seq %s: no rules link, move to PopRange %s not requested' % (qid, a.get('seq'), a['warp'].get('popRange')))
                    return False
                link.send(type='command', name=MOVE_COMMAND + str(qid))
                front.L('TRIAL quest %d after seq %s: asked the rules host for the move to PopRange %s ("%s%d"; expect a WARP line next; '
                        'none = the host is older than E26-fix or refused; INFERRED mechanism)' % (qid, a.get('seq'), a['warp'].get('popRange'), MOVE_COMMAND, qid))
                return True
        return False
    except Exception as e:
        try:
            front.L('TRIAL after-step error %r (ignored)' % (e,))
        except Exception:
            pass
        return False
