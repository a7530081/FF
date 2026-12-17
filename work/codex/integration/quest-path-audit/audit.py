"""Read-only quest surface comparison. No sockets, guest sessions or existing characters."""
from __future__ import annotations
import argparse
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
    if (qid, seq) in ((66957, 1), (68553, 255)):
        variables[1] = 16
    entries = [dict(quest=qid, seq=seq, slot=0, acceptJob=job, vars=variables)] if seq else []
    m.apply_sync(dict(level=100, jobId=job, active=entries, artisanEligible=guilds,
                      completed=q['requirements']['previous']))
    return m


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
    require(t.by_instance[step['instance']] in t.visible(m, plans), ('hidden', key))
    first = f.on_talk((1 << 32) | step['instance'], qid)
    require(qid in f.open and not first.rules, ('no interaction', key, first.notes))
    for index, scene in enumerate(step['scenes']):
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
        elif step['op'] == 'complete':
            args = [1, 0 if choice is None else choice]
        reply = f.on_scene_return(qid, scene, 0, args + [7, 9])
        final = index == len(step['scenes']) - 1
        require(len(reply.rules) == int(final), ('wrong reply count', key, scene, reply.notes))
    command, = reply.rules
    require(command['op'] == step['op'] and command['seq'] == seq, ('wrong action', key))
    if choice is not None:
        require(command['choice'] == choice, ('wrong reward index', key, choice))
    return dict(zone=t.territory, position=step['position'], job=job, command=command,
                vars=m.active[qid]['vars'] if seq else [0] * 6)


def requests(plans, added, docs):
    operations, placements = [], set()
    for qid in sorted(added):
        route = ef._trial_route(plans, qid).routes[qid]
        for step in route['steps']:
            choices = route['optionalItems'] if step['op'] == 'complete' else []
            for choice in range(len(choices)) if choices else [None]:
                operations.append(replay(plans, docs, qid, step, choice))
    for q in plans.quests.values():
        for st in q['steps']:
            for actor in st.get('targetEnpc', []):
                key = (actor.get('territoryId'), actor['enpcBaseId'], actor.get('levelRow'))
                if all(key):
                    placements.add(key)
    return dict(operations=operations, placements=sorted(placements))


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


def parties(qid, plans, docs, host, places, flags):
    q = plans.get(qid)
    if qid in getattr(plans, 'expansion_quests', ()):
        options = plans.expansion_quests.routes[qid]['optionalItems']
    else:
        options = [row['itemId'] for row in q['rewards'].get('optionalItems', [])]
    if options != host['options']:
        flags['options'].append(qid)
    if host['missing']:
        flags['unknownRewardItems'].append([qid, host['missing']])
    if set(ef.unsupported_capabilities(q)) != set(host['unsupported']):
        flags['capabilities'].append(qid)
    if [s['seq'] for s in q['steps']] != [s['seq'] for s in host['steps']]:
        flags['order'].append(qid)
    for step in q['steps']:
        seq = step['seq']
        server = next((x for x in host['steps'] if x['seq'] == seq), None)
        actors = step.get('targetEnpc', [])
        if not server or step['type'] != server['type']:
            flags['stepType'].append([qid, seq])
        if server and set(a['enpcBaseId'] for a in actors) != set(server['targets']):
            flags['targetIds'].append([qid, seq])
        if not actors:
            continue
        m = mirror_for(plans, qid, host['selected'], seq)
        for a in actors:
            zone, base, instance = a.get('territoryId'), a['enpcBaseId'], a.get('levelRow')
            key = [qid, seq, zone, base, instance]
            if not zone or not instance:
                flags['noPlacement'].append(key)
                continue
            p = places[(zone, base, instance)]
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
            if npc not in t.visible(m, plans):
                flags['visibility'].append(key)
            if not any(h.get('questId') == qid for h in npc['handlers']):
                flags['noDirectHandler'].append(key)
    return len(q['steps'])


def profile(name):
    table.cache_clear()
    plans, added, docs = load_front()
    payload = requests(plans, added, docs)
    result = probe(payload)
    places = {(p['territory'], p['npc'], p['instance']): p for p in result['placements']}
    rows = {q['id']: q for q in result['rows']}
    expected = 189 if name == 'disabled' else 225
    require(set(rows) == set(plans.quests) and len(rows) == expected, ('registration', name, len(rows),
            len(plans.quests), sorted(set(rows) ^ set(plans.quests))))
    require(added == {qid for qid, q in rows.items() if q['isTrial']}, 'trial selection')
    require(len(result['results']) == len(payload['operations']), 'missing operations')
    for item in result['results']:
        require(item['ok'] and not any(item[k] for k in ('wrongTarget','wrongZone','invalidChoice')), item)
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
        checks['steps'] += parties(qid, plans, docs, row, places, flags)
        if row['reachable']:
            checks['recursivePrerequisites'] += 1
        if row['options']:
            checks['questsWithChoices'] += 1
    operations = Counter(op['action'] for op in result['results'])
    checks.update(dict(quests=len(rows), trials=len(added), eligibleSamples=len(eligible),
                       uniquePlacements=len(places), authorized=len(result['results']),
                       wrongTargetRejected=len(result['results']), wrongZoneRejected=len(result['results']),
                       badChoiceRejected=operations['complete']))
    opening = {z['zone'] for z in result['openingControl'] if z['registered']}
    require(opening == {181, 182, 183}, 'Opening controls did not register')
    require(all(row[2] in opening for row in flags.get('noMap', [])), 'Unknown destination')
    require(not any(flags.get(k) for k in ('options', 'prerequisite', 'order', 'targetIds', 'stepType',
                'unknownRewardItems', 'noFrontMap', 'noFrontActor', 'noDirectHandler', 'capabilities')),
            'Quest catalog and front no longer agree')
    if name == 'combined':
        hidden = next(row for row in flags['visibility'] if row[0] == 66989)
        end = plans.step(66989, 255)
        require(hidden[1] == 0 and end['scenesBlocked'] and not ef.scene_interaction(docs, 66989, end),
                'Recheck 66989 before treating the NPC as missing')
        for row in (66989,66056):
            it = docs.interaction(row, 255, actor_id=rows[row]['receiverNpc'])
            flags['finalFade'].extend([row, s['scene']] for s in it['scenes'] if s.get('fadeOutWithoutFadeIn'))
    return dict(counts=checks, operations=operations, resolved=changes, concerns=flags,
                openingControl=result['openingControl'])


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
    cli.add_argument('--write', action='store_true', help='refresh local evidence only after review')
    cli.add_argument('--skip-build', action='store_true', help='reuse the existing private build')
    args = cli.parse_args()
    env = {key: value for key, value in os.environ.items() if not key.startswith(('OF_', 'FFXIV_'))}
    env.update(DOTNET_CLI_HOME=str(SCRATCH / 'cli'), DOTNET_NOLOGO='1',
               DOTNET_CLI_TELEMETRY_OPTOUT='1', DOTNET_DbgEnableMiniDump='0',
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true', TEMP=str(SCRATCH), TMP=str(SCRATCH))
    env.update(DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1', DOTNET_GENERATE_ASPNET_CERTIFICATE='false',
               NUGET_PACKAGES=str(SCRATCH / 'packages'))
    if not args.skip_build:
        build(env)
    require(PROBE.is_file(), 'Missing private audit executable')
    result = {}
    for name in ('disabled', 'combined'):
        # Only the 36 dedicated front routes are in this check. Production hand-ins have a separate gate.
        settings = verify_host.settings(name)
        settings.pop('OF_DOH_HANDIN', None)
        with patch.dict(os.environ, {**env, **settings}, clear=True):
            row = result[name] = profile(name)
            print(name, dict(row['counts']), dict(row['operations']))
            print('resolved', {k: len(v) for k, v in row['resolved'].items()})
            print('review', {k: len(v) for k, v in row['concerns'].items()})
    if args.write:
        RESULT.write_text(json.dumps(result, sort_keys=True, indent=2) + '\n', encoding='utf-8', newline='\n')
    else:
        require(json.loads(RESULT.read_bytes()) == result, 'Audit evidence changed; inspect before refreshing')
    print('PASS offline surface comparison. Review concerns, no claim of client completion.')


if __name__ == '__main__':
    main()
