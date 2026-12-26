"""Read-only quest surface comparison. No sockets, guest sessions or existing characters."""
from __future__ import annotations
import argparse
from copy import deepcopy
from types import SimpleNamespace
from collections import Counter, defaultdict
from functools import lru_cache
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
DATA = ROOT / 'data/original-client'
SCRATCH = HERE / 'tmp'
PROBE = SCRATCH / 'out/bin/QuestPathAudit/release/QuestPathAudit.dll'
DOTNET = ROOT / 'work/engine_route/dotnet/dotnet.exe'
RESULT = HERE / 'result.json'
sys.path[:0] = [str(HERE.parent), str(ROOT / 'work/original-client-run')]

import verify_host
import event_flow as ef
import inventory_flow as inv
import quest_trial as trial


def require(value, error):
    if not value:
        raise ValueError(error)


def load_front():
    plans = ef.QuestPlans.load(str(DATA / 'quests/playable.json'))
    added = trial.apply(plans, lambda msg: None) if trial.enabled() else []
    if ef.stn is not None and ef.stn.any_on():
        ef.stn.apply(plans, ef.served_capabilities())
    docs = ef.sf.SceneDocs(str(DATA / 'quests/scenes')) if plans.scenes_new else None
    if docs is not None and trial.enabled():
        docs = trial.scene_docs(docs)
    # Install the same scene registry and quest-variable hooks as the live front.
    ef.EventFlow(table(128), plans, ef.QuestMirror(), scene_docs=docs)
    return plans, set(added), docs


@lru_cache(maxsize=180)
def table(zone):
    if not zone:
        return None
    path = ef.NpcTable.runtime_path(str(DATA), zone)
    return ef.NpcTable.load(path) if path and Path(path).is_file() else None


def mirror_for(plans, qid, job, seq=0):
    q = plans.get(qid)
    m = ef.QuestMirror()
    routes = getattr(plans, 'artisan_routes', None)
    guilds = [routes.routes[qid]['guild']] if routes and qid in routes else []
    variables = [0] * 6
    if (qid, seq) in ((66957, 1), (68553, 255), (67122, 1)):
        variables[1] = 16
    if (qid, seq) == (67121, 255):
        variables[1] = 48
    entries = [dict(quest=qid, seq=seq, slot=0, acceptJob=job, vars=variables)] if seq else []
    if qid == 67128 and entries:
        entries[0]['patrolMask'] = 7 if seq == 255 else 0
    m.apply_sync(dict(level=100, jobId=job, active=entries, artisanEligible=guilds,
                      completed=q['requirements']['previous']))
    return m


def field_row(plans, qid, step):
    # This objective has no NPC, client-reported kill, dialogue or coordinates.
    require((qid, step['seq'], step['territory'], step['scenes']) == (67121, 2, 397, []),
            ('unexpected field objective', qid))
    kill, = plans.step(qid, 2)['kills']
    name, = kill['names']
    require((step['base'], step['nameId'], step['quantity'], step['item']) ==
            (kill['bnpcBaseId'], name['bnpcNameId'], kill['qty'], 2001572) == (4803, 3471, 3, 2001572),
            '67121 field and objective mismatch')
    return dict(step, zone=step['territory'], questId=qid, job=25)


def emote_row(plans, docs, qid, step):
    require((qid, step['seq'], step['territory'], step['scenes']) == (67129, 1, 401, []),
            ('unexpected emote', qid))
    use, = plans.step(qid, 1)['emotes']
    require(use['emoteRows'] == [30] and step['npc'] in {n['enpcBaseId'] for n in use['targets']},
            'unbound sentry')
    t = table(step['territory'])
    m = mirror_for(plans, qid, 25, 1)
    require(t.by_instance[step['instance']] in t.visible(m, plans), 'hidden sentry')
    f = ef.EventFlow(t, plans, m, scene_docs=docs)
    f.attune_position = step['position']
    target = (1 << 32) | step['instance']
    before = deepcopy(m.active)
    front = SimpleNamespace(evflow=f, rules_id=lambda _: None, L=lambda _: None)
    talk = f.on_talk(target, qid)
    require(not talk.rules and not f.open and talk.finished == [qid] and
            not f.on_scene_return(qid, 99, 0, [1, 0, 7, 9]).rules, 'talk cannot trigger an emote')
    require(ef.stn.emote_target(front, target) == 'placed:%s:%s' % (step['npc'], step['instance']) and
            ef.stn.emote_target(front, 0) is None, 'placed emote target')
    f.attune_position = [step['position'][0]+7, *step['position'][1:]]
    require(ef.stn.emote_target(front, target) is None and m.active == before,
            'distant or precredited emote')
    return dict(step, zone=step['territory'], questId=qid, job=25, emote=use['emoteRows'][0])


def object_site(t, qid, step):
    require((qid, step['seq'], step['territory']) == (67128, 2, 401), 'unexpected object')
    placed, = [e for e in t.doc['eobjs'] if e['instanceId'] == step['instance']]
    require(placed['eobjBaseId'] == step['eobj'] and len(step['position']) == 3 and
            all(abs(a-b) <= .001 for a, b in zip(placed['position'], step['position'], strict=True)),
            ('wrong object or position', step['instance']))


def replay(plans, docs, qid, step, choice=None):
    """Feed a synthetic local scene return into the real existing EventFlow."""
    seq = step['seq']
    artisan = qid in plans.artisan_routes
    unlock = qid in plans.unlock_routes
    job = 7 if artisan else 8 if unlock else 25
    m = mirror_for(plans, qid, job, seq)
    t = table(step['territory'])
    f = ef.EventFlow(t, plans, m, scene_docs=docs)
    f.attune_position = step['position']
    f.inventory = inv.InventoryMirror(dict(gil=40, slots=[
        dict(c=2000, s=0, item=1, qty=40, hq=False, cond=30000, primary=0),
        dict(c=0, s=0, item=4745, qty=2, hq=False, cond=0, primary=0)]))
    f.unlock_inventory = lambda: f.inventory
    key = (qid, seq)
    obj = step['op'] == 'interact-eobj'
    if obj:
        object_site(t, qid, step)
    else:
        require(t.by_instance[step['instance']] in t.visible(m, plans), ('hidden', key))
    target = (1 << 32) | step['instance']
    if key == (69546, 255):
        require(step['scenes'] == [8, 9] and step['cutscenes'] == [9], '69546 report sequence')
    if obj or key == (69546, 255):
        # A wrong scene must not progress or issue a request. Scene 8 is still
        # dialogue, so a premature choice there must also fail closed.
        before = deepcopy(m.active)
        for number, raw in [(99, [1, 0])] + ([(8, [1, 0])] if not obj else []):
            require(not f.on_talk(target, qid).rules and qid in f.open, ('no negative setup', key))
            bad = f.on_scene_return(qid, number, 0, raw+[7, 9])
            require(not bad.rules and not f.open and m.active == before and qid not in m.completed,
                    ('out-of-order scene credited', key, number))
    first = f.on_talk(target, qid)
    require(qid in f.open and not first.rules, ('no interaction', key, first.notes))
    for index, scene in enumerate(step['scenes']):
        require(qid in f.open, ('closed before scene', key, scene))
        run = f.open[qid].ctx['run']
        require(run.cur == scene, ('unexpected scene', key, scene, run.cur))
        args = []
        if artisan:
            args = [1, 0] if seq else [1]
        elif unlock:
            role = run.by_scene[scene]['role']
            if role in ('offer', 'item-hand-over'):
                args = [1]
            if role == 'reward':
                args = [1, 0]
        elif step['op'] == 'accept' and index == 0:
            args = [1]
        elif (qid, scene) == (67121, 5):
            args = [1, 2001572, 3, 0]
        elif (qid, scene) == (67122, 2):
            args = [1, 2001573, 1, 0]
        elif step['op'] == 'complete' and scene == step['scenes'][-1]:
            args = [1, 0 if choice is None else choice]
        reply = f.on_scene_return(qid, scene, 0, args + [7, 9])
        final = index == len(step['scenes']) - 1
        require(len(reply.rules) == int(final), ('wrong reply count', key, scene, reply.notes))
    command, = reply.rules
    require(command['op'] == ('interact' if obj else step['op']) and command['seq'] == seq and
            command['questId'] == qid and command['instance'] == step['instance'], ('wrong action', key))
    if obj:
        require(command['eobj'] == step['eobj'] and command['npc'] == 0, ('wrong object command', key))
    if key in ((67121, 255), (67122, 1)):
        item, qty = (2001572, 3) if qid == 67121 else (2001573, 1)
        require(command['items'] == [dict(eventItemId=item, count=qty)] and command['raw'] == [1, item, qty, 0],
                ('wrong hand-over', key))
    if key in ((67778, 2), (69546, 1), (69546, 255), (69550, 1)):
        require(command['cutsceneDone'] == step['cutscenes'] and command['scenes'] == step['scenes'],
                ('missing cutscene proof', key))
    if choice is not None:
        require(command['choice'] == choice, ('wrong reward index', key, choice))
    return dict(zone=t.territory, position=step['position'], job=job, command=command,
                vars=m.active[qid]['vars'] if seq else [0] * 6,
                patrolMask=m.active[qid].get('patrolMask', 0) if seq else 0)


def npc_site(q, actor, get_table=table):
    """Keep explicit rows. For an empty target try only other maps named by this quest."""
    zone, base, level = actor.get('territoryId'), actor['enpcBaseId'], actor.get('levelRow')
    if zone and level:
        return zone, base, level
    if zone or level or not base:
        return None  # never override a partially declared address
    qid = q['questId']
    anchors = [q.get('issuer'), q.get('receiver')]
    anchors.extend(n for step in q['steps'] for n in step.get('targetEnpc', []))
    territories = {a['territoryId'] for a in anchors if a and a.get('territoryId')}
    candidates = []
    for area in sorted(territories):
        t = get_table(area)
        if t is None or t.territory != area:
            return None
        for npc in t.by_base.get(base, []):
            instance = npc.get('instanceId')
            spawn = npc.get('spawn') or {}
            if (npc.get('enpcBaseId') != base or npc.get('layerClass') != 'quest'
                    or spawn.get('policy') != 'quest-gated' or qid not in spawn.get('questIds', [])
                    or not any(h.get('kind') == 'Quest' and h.get('questId') == qid for h in npc['handlers'])):
                continue
            if (type(instance) is not int or instance <= 0 or t.by_instance.get(instance) is not npc
                    or sum(n.get('instanceId') == instance for n in t.npcs) != 1):
                return None
            candidates.append((area, base, instance))
    return candidates[0] if len(candidates) == 1 else None


def compare_layout(site, npc, host):
    # The front stores decimal coordinates, the rules host loads Vector3 (single precision).
    zone, base, instance = site
    if not host['map'] or not host['actor'] or host['layer'] != 'quest':
        return False
    level = npc.get('levelRow')
    if isinstance(level, dict):
        if (level.get('territory'), level.get('row')) != (zone, instance):
            return False
        level = level['row']
    if not (level == host['levelRow'] and level in (None, instance)):
        return False
    a, b = npc['position'], host['position']
    return (site == (host['territory'], host['npc'], host['instance']) and
            base == npc['enpcBaseId'] and instance == npc['instanceId'] and
            len(a) == len(b) == 3 and all(abs(x - y) <= 0.0001 for x, y in zip(a, b)))


def requests(plans, added, docs):
    operations, placements, field_kills, emotes = [], set(), [], []
    for qid in sorted(added):
        route = ef._trial_route(plans, qid).routes[qid]
        for step in route['steps']:
            if step['op'] == 'field-kill':
                field_kills.append(field_row(plans, qid, step))
                continue
            if step['op'] == 'emote':
                emotes.append(emote_row(plans, docs, qid, step))
                continue
            choices = route['optionalItems'] if step['op'] == 'complete' else []
            for choice in range(len(choices)) if choices else [None]:
                operations.append(replay(plans, docs, qid, step, choice))
    for q in plans.quests.values():
        for st in q['steps']:
            for actor in st.get('targetEnpc', []):
                key = npc_site(q, actor)
                if key:
                    placements.add(key)
    return dict(operations=operations, placements=sorted(placements), field=field_kills, emotes=emotes)


def probe(payload):
    process = subprocess.run([str(DOTNET), str(PROBE)], cwd=ROOT, text=True, encoding='utf-8',
                             input=json.dumps(payload), capture_output=True, timeout=180)
    lines = [s.partition(' ')[2] for s in process.stdout.splitlines() if s.startswith('QUEST_AUDIT ')]
    require(process.returncode == 0 and len(lines) == 1, process.stderr[-1300:])
    return json.loads(lines[0])


def sync_samples(plans, sessions):
    # The payloads below came directly from QuestHost.Sync(), with no fixture overrides.
    m = ef.QuestMirror()
    require(len(sessions) == 5, 'roster session count')
    for msg, thm, gla in zip(sessions, (True,False,False,False,True), (False,False,True,False,False), strict=True):
        m.apply_sync(msg)
        require(ef._available(plans, m, 65881) == thm and ef._available(plans, m, 65789) == gla,
                ('unexpected class offer', msg.get('jobId')))
    for value in (None, {}, [True], ['65789'], [0], [65001, None]):
        m.apply_sync(dict(sessions[0], classBlocked=value))
        require(not ef._available(plans, m, 65881), 'malformed role restrictions')
    m.apply_sync(sessions[0])
    m.job_id = 1
    require(not ef._available(plans, m, 65881), 'stale job after local switch')
    legacy = {k:v for k,v in sessions[0].items() if k != 'classBlocked'}
    m.apply_sync(legacy)
    require(not ef._available(plans, m, 65881), 'downgrade of authority')
    old_mirror = ef.QuestMirror()
    old_mirror.apply_sync(legacy)
    require(ef._available(plans, old_mirror, 65881), 'legacy host compatibility')
    m.apply_sync(sessions[0])
    for i in range(30):
        m.apply_entry(dict(quest=80000+i, slot=i, seq=1, flags=0, acceptJob=7, vars=[0]*6))
    require(not ef._available(plans, m, 65881) and ef._available(plans, m, 65713),
            'journal capacity and direct guild join')
    m.clear(80005)
    require(ef._available(plans, m, 65881), 'free slot after report')
    m.apply_sync(sessions[-1])
    require(65713 in m.completed and not ef._available(plans,m,65713), 'guild credit after switching back')
    return len(sessions)


def wine_visibility(plans):
    # Keep only this confirmed actor to separate unrelated quests from visibility of 69397.
    n = table(139).by_instance[4250526]
    require(69397 not in n['spawn']['questIds'], 'update test if source placement is corrected')
    ids = tuple(n['spawn']['questIds'])

    def visible(m, actor=n, territory=139):
        t = ef.NpcTable(dict(territory=territory, npcs=[actor]))
        return bool(t.visible(m, plans))

    m = mirror_for(plans, 69397, 7)
    require(visible(m), 'eligible offer hidden')
    m.completed.clear()
    m.level = 1
    require(not visible(m), 'missing offer prerequisite')
    for seq in (0, 255):
        m = mirror_for(plans, 69397, 7, seq)
        require(visible(m) and not visible(m, territory=140) and visible(m), 'leave and return')
        require(not visible(m, dict(n, instanceId=4250527)), 'wrong instance')
        require(not visible(m, dict(n, enpcBaseId=1006194)), 'wrong actor')
        require(not visible(m, dict(n, handlers=[])), 'absent handler')
        require(not visible(m, dict(n, handlers=[dict(kind='Quest', handlerId=0, questId=69397,
                                                       role='issuer+target')])), 'mismatched handler')
    m = mirror_for(plans, 69397, 7, 1)
    require(not visible(m), 'kill stage must not enable a report')
    require(tuple(n['spawn']['questIds']) == ids, 'placement mutation')
    return True


def class_sample(plans, qid, job, blocked):
    m = mirror_for(plans, qid, job)
    m.apply_sync(dict(jobId=job, level=100, active=[], completed=list(m.completed),
                      artisanEligible=list(m.artisan_eligible), classBlocked=[qid] if blocked else []))
    return ef._available(plans, m, qid)


def role_visibilities(plans, qid, host):
    by_rule = {int(j): v for j, v in host['jobResults'].items()}
    before = {j: ef._available(plans, mirror_for(plans, qid, j), qid) for j in by_rule}
    tests = {j: class_sample(plans, qid, j, j in host['blocked']) for j in by_rule}
    wrong = sorted(j for j, value in before.items() if value and by_rule[j] == 'class')
    require(all(not tests[j] for j in wrong), ('class offer leakage', qid))
    require(all(tests[j] == (before[j] and j not in host['blocked']) for j in by_rule),
            ('class projection changed other offers', qid))
    if host['otherOriginal'] == 'class':
        require(not class_sample(plans, qid, host['selected'], host['wrongStart']), ('start class', qid))
    low = mirror_for(plans, qid, host['selected'])
    low.level = host['level'] - 1
    require(not ef._available(plans, low, qid), ('under-level', qid))
    m = mirror_for(plans, qid, host['selected'])
    m.completed.add(qid)
    require(not ef._available(plans, m, qid), ('completed', qid))
    full = mirror_for(plans, qid, host['selected'])
    for slot in range(30):
        full.active[-1-slot] = dict(seq=1, slot=slot)
    if host['noSpace'] == 'quest-log-full':
        require(not ef._available(plans, full, qid), ('full journal', qid))
        full.clear(-1)
        require(ef._available(plans, full, qid) == before[host['selected']], ('slot release', qid))
    return dict(matching=tests[host['selected']], wrong=wrong,
                full=host['noSpace'] == 'quest-log-full' and before[host['selected']],
                start=before[host['selected']] and host['otherOriginal'] == 'class',
                pairs=len(by_rule))


def station_projection(plans, docs):
    """Compare the generic catalog separately from the optional front-only station overlay."""
    expected = {69393: ['emote']} if ef.stn.on('emote') else {}
    overrides = {qid: q['stationTrial'] for qid, q in plans.quests.items() if q.get('stationTrial')}
    require(overrides == expected, ('review station overrides', overrides))
    if not overrides:
        return {}
    base = ef.QuestPlans.load(str(DATA / 'quests/playable.json')).get(69393)
    require(base['capabilities'] == ['emote'] and ef.unsupported_capabilities(base) == ['emote'] and
            ef.stn.waived(base['capabilities'], ef.served_capabilities()) == ['emote'] and
            plans.get(69393)['capabilities'] == [] and not ef.unsupported_capabilities(plans.get(69393)),
            '69393 unexpected effective capability')
    with patch.dict(os.environ, OF_QUEST_EMOTE='0'):
        require(ef.stn.waived(base['capabilities'], ef.served_capabilities()) is None, 'station off still waived')
    step = plans.step(69393, 1)
    require(step['type'] == 'use-emote' and step['emoteIds'] == [11] and step.get('stationUnblocked') and
            {n['enpcBaseId'] for n in step['targetEnpc']} == {1000563, 1000576, 1000587}, '69393 dance targets')
    t = table(152)
    m = mirror_for(plans, 69393, 25, 1)
    flow = ef.EventFlow(t, plans, m, scene_docs=docs)
    front = SimpleNamespace(evflow=flow, rules_id=lambda _: None, L=lambda _: None)
    for actor in step['targetEnpc']:
        site = actor['levelRow']
        flow.attune_position = actor['position']
        require(actor['territoryId'] == 152 and t.by_instance[site] in t.visible(m, plans) and
                ef.stn.emote_target(front, (1 << 32) | site) == str(actor['enpcBaseId']),
                ('69393 station target', site))
    return {69393: base}


def patrol_projection(plans):
    """The host models the three contacts. The original journal includes both contacts and kills."""
    step = plans.step(67128, 2)
    contacts = {(s['eobj'], s['instance'], tuple(s['position']))
                for s in plans.expansion_quests.routes[67128]['steps']
                if s['op'] == 'interact-eobj' and s['seq'] == 2}
    sites = {(v['eobjObject'], v['levelRow'], tuple(v['position']))
             for e in step['targetEobj'] for v in e['levelRows'] if v['territoryId'] == 401}
    require(len(contacts) == 3 and contacts == sites and
            {(e, site) for e, site, _ in contacts} == {(2005409, 5857517), (2005410, 5857520), (2005411, 5857522)}
            and {e['eobjId'] for e in step['targetEobj']} == {e for e, _, _ in contacts},
            '67128 contact projection')
    require(step['type'] == 'kill' and step['alsoTypes'] == ['interact-eobj'] and
            step['kinds'] == ['interact-eobj', 'kill'] and
            sorted((k['bnpcBaseId'], k['qty']) for k in step['kills']) == [(4380, 3), (4381, 3), (4382, 3)],
            '67128 mixed objective')
    return 'interact-eobj'


def parties(qid, plans, docs, host, places, flags, declared, recovered):
    q = plans.get(qid)
    if qid in getattr(plans, 'expansion_quests', ()):
        options = plans.expansion_quests.routes[qid]['optionalItems']
    else:
        options = [row['itemId'] for row in q['rewards'].get('optionalItems', [])]
    if options != host['options']:
        flags['options'].append(qid)
    if host['missing']:
        flags['unknownRewardItems'].append([qid, host['missing']])
    if set(ef.unsupported_capabilities(declared.get(qid, q))) != set(host['unsupported']):
        flags['capabilities'].append(qid)
    if [s['seq'] for s in q['steps']] != [s['seq'] for s in host['steps']]:
        flags['order'].append(qid)
    for step in q['steps']:
        seq = step['seq']
        server = next((x for x in host['steps'] if x['seq'] == seq), None)
        actors = step.get('targetEnpc', [])
        expected = patrol_projection(plans) if (qid, seq) == (67128, 2) else step['type']
        if not server or expected != server['type']:
            flags['stepType'].append([qid, seq])
        if server and set(a['enpcBaseId'] for a in actors) != set(server['targets']):
            flags['targetIds'].append([qid, seq])
        if not actors:
            continue
        m = mirror_for(plans, qid, host['selected'], seq)
        for a in actors:
            site = npc_site(q, a)
            if not site:
                flags['noPlacement'].append([qid, seq, a.get('territoryId'), a['enpcBaseId'], a.get('levelRow')])
                continue
            zone, base, instance = site
            key = [qid, seq, *site]
            p = places[site]
            if not p['map']:
                flags['noMap'].append(key)
            if not p['actor']:
                flags['noHostActor'].append(key)
            t = table(zone)
            if t is None:
                flags['noFrontMap'].append(key)
                continue
            npc = t.by_instance.get(instance)
            if not npc or npc['enpcBaseId'] != base:
                flags['noFrontActor'].append(key)
                continue
            if not a.get('levelRow'):
                require(compare_layout(site, npc, p), ('layout mismatch', key))
                recovered.append([*key, p['levelRow']])
            if npc not in t.visible(m, plans):
                flags['visibility'].append(key)
            if not any(h.get('questId') == qid for h in npc['handlers']):
                flags['noDirectHandler'].append(key)
    return len(q['steps'])


def profile(name):
    table.cache_clear()
    plans, added, docs = load_front()
    declared = station_projection(plans, docs)
    payload = requests(plans, added, docs)
    result = probe(payload)
    places = {(p['territory'], p['npc'], p['instance']): p for p in result['placements']}
    rows = {q['id']: q for q in result['rows']}
    expected = 189 if name == 'disabled' else 230
    require(set(rows) == set(plans.quests) and len(rows) == expected, ('registration', name, len(rows),
            len(plans.quests), sorted(set(rows) ^ set(plans.quests))))
    require(added == {qid for qid, q in rows.items() if q['isTrial']}, 'trial selection')
    require(len(added) == (41 if name == 'combined' else 0), 'trial count')
    require(len(places) == len(result['placements']) == len(payload['placements']), 'placement count')
    require(len(result['results']) == len(payload['operations']), 'missing operations')
    for item, sent in zip(result['results'], payload['operations'], strict=True):
        cmd = sent['command']
        require((item['id'], item['seq'], item['action']) == (cmd['questId'], cmd['seq'], cmd['op']) and
                item['ok'] and not any(item[k] for k in ('wrongTarget','wrongZone','invalidChoice')), item)
    require((len(result['field']), len(result['emotes'])) == ((1, 3) if name == 'combined' else (0, 0)),
            'non-dialogue objectives')
    for item, sent in zip(result['field'], payload['field'], strict=True):
        require(item == dict(id=sent['questId'], seq=sent['seq'], zone=sent['zone'], baseId=sent['base'],
                             nameId=sent['nameId'], quantity=sent['quantity'], item=sent['item'], sites=14,
                             denied=True, wrongZoneDenied=True, missingDataDenied=True), item)
    for item, sent in zip(result['emotes'], payload['emotes'], strict=True):
        require(item == dict(id=sent['questId'], seq=sent['seq'], npc=sent['npc'], instance=sent['instance'],
                             ok=True, wrongZoneRejected=True, wrongTargetRejected=True, wrongEmoteRejected=True,
                             outOfRangeRejected=True, directOpRejected=True), item)
    flags, eligible, checks = defaultdict(list), [], Counter()
    changes = defaultdict(list)
    checks['rosterSnapshots'] = sync_samples(plans, result['sessions'])
    checks['wineActor'] = wine_visibility(plans)
    for qid, row in rows.items():
        q = plans.get(qid)
        role = role_visibilities(plans, qid, row)
        checks['roleSamples'] += role['pairs']
        if role['matching']:
            eligible.append(qid)
        if role['wrong']:
            changes['differentJob'].append([qid, len(role['wrong']), role['wrong'][0]])
        if role['start']:
            changes['differentStartingClass'].append(qid)
        if role['full']:
            changes['fullLog'].append(qid)
        if q['level'] != row['level'] or q['requirements']['previous'] != row['previous']:
            flags['prerequisite'].append(qid)
        checks['steps'] += parties(qid, plans, docs, row, places, flags, declared, changes['layout'])
        if row['reachable']:
            checks['recursivePrerequisites'] += 1
        if row['options']:
            checks['questsWithChoices'] += 1
    operations = Counter(op['action'] for op in result['results'])
    if name == 'combined':
        require(operations == Counter(accept=30, talk=15, complete=75, interact=3, **{'hand-over': 2}),
                ('changed dialogue coverage', operations))
    checks.update(dict(quests=len(rows), trials=len(added), eligibleSamples=len(eligible),
                       uniquePlacements=len(places), authorized=len(result['results']),
                       wrongTargetRejected=len(result['results']), wrongZoneRejected=len(result['results']),
                       badChoiceRejected=operations['complete']))
    opening = {z['zone'] for z in result['openingControl'] if z['registered']}
    require(opening == {181, 182, 183}, 'Opening controls did not register')
    require(all(row[2] in opening for row in flags.get('noMap', [])), 'Unknown destination')
    require(Counter(row[0] for row in changes['layout']) == {66001: 5, 69417: 3, 69420: 2} and
            sum(row[-1] is None for row in changes['layout']) == 5, 'review layout coverage')
    strict = ('options', 'prerequisite', 'order', 'targetIds', 'stepType', 'unknownRewardItems',
              'noFrontMap', 'noFrontActor', 'noDirectHandler', 'capabilities')
    errors = {k: flags[k][:3] for k in strict if flags.get(k)}
    require(not errors, ('Quest catalog and front no longer agree', errors))
    if name == 'combined':
        hidden = next(row for row in flags['visibility'] if row[0] == 66989)
        end = plans.step(66989, 255)
        require(hidden[1] == 0 and end['scenesBlocked'] and not ef.scene_interaction(docs, 66989, end),
                'Recheck 66989 before treating the NPC as missing')
        for row in (66989,66056):
            it = docs.interaction(row, 255, actor_id=rows[row]['receiverNpc'])
            flags['finalFade'].extend([row, s['scene']] for s in it['scenes'] if s.get('fadeOutWithoutFadeIn'))
    report = dict(counts=checks, operations=operations, resolved=changes, concerns=flags,
                  openingControl=result['openingControl'])
    if name == 'combined':
        require(set(declared) == {69393}, 'combined station not active')
        report.update(field=result['field'], emotes=result['emotes'], projections={
            '67128': dict(seq=2, journal=plans.step(67128, 2)['kinds'], host='interact-eobj', contacts=3),
            '69393': dict(seq=1, genericUnsupported=rows[69393]['unsupported'],
                          frontStation=plans.get(69393)['stationTrial'], targets=3)})
    return report


def build(env):
    # Locally installed SDK only. The restore source is an empty private directory.
    feed = SCRATCH / 'offline'
    feed.mkdir(parents=True, exist_ok=True)
    command = [str(DOTNET), 'build', str(HERE / 'QuestPathAudit.csproj'), '-c', 'Release',
               '--artifacts-path', str(SCRATCH / 'out'), '-nologo', '-v:minimal',
               '-clp:ErrorsOnly;Summary', '--disable-build-servers', '-p:UseSharedCompilation=false',
               '-p:NuGetAudit=false', '-p:RestoreSources=' + str(feed), '-m:1']
    subprocess.run(command, cwd=ROOT, env=env, check=True, timeout=240)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument('--write', action='store_true', help='refresh local evidence only after review')
    mode.add_argument('--preview', action='store_true', help='write a local candidate to tmp for comparison')
    cli.add_argument('--skip-build', action='store_true', help='reuse the existing private build')
    args = cli.parse_args()
    require(SCRATCH.resolve() == SCRATCH and RESULT.resolve() == RESULT, 'unexpected path redirection')
    env = {key: value for key, value in os.environ.items() if not key.startswith(('OF_', 'FFXIV_'))}
    env.update(DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(SCRATCH / 'cli'), DOTNET_NOLOGO='1',
               DOTNET_CLI_TELEMETRY_OPTOUT='1', DOTNET_DbgEnableMiniDump='0',
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true', TEMP=str(SCRATCH), TMP=str(SCRATCH))
    env.update(DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1', DOTNET_GENERATE_ASPNET_CERTIFICATE='false',
               NUGET_PACKAGES=str(SCRATCH / 'packages'))
    if not args.skip_build:
        build(env)
    require(PROBE.is_file(), 'Missing private audit executable')
    result = {}
    for name in ('disabled', 'combined'):
        # Only the 41 dedicated front routes are in this check. Production hand-ins have a separate gate.
        settings = verify_host.settings(name)
        settings.pop('OF_DOH_HANDIN', None)
        with patch.dict(os.environ, {**env, **settings}, clear=True):
            row = result[name] = profile(name)
            print(name, dict(row['counts']), dict(row['operations']))
            print('resolved', {k: len(v) for k, v in row['resolved'].items()})
            print('review', {k: len(v) for k, v in row['concerns'].items()})
    if args.write or args.preview:
        target = SCRATCH / 'candidate.json' if args.preview else RESULT
        require(target.resolve() == target and (not target.exists() or target.stat().st_nlink == 1),
                'unsafe audit output')
        target.write_text(json.dumps(result, sort_keys=True, indent=2) + '\n', encoding='utf-8', newline='\n')
    else:
        require(json.loads(RESULT.read_bytes()) == result, 'Audit evidence changed; inspect --preview before refreshing')
    print('PASS offline surface comparison. Review concerns, no claim of client completion.')


if __name__ == '__main__':
    main()
