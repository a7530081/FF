"""Read-only gap audit of the existing conversation route. --write replaces only its two reports."""
from __future__ import annotations

import argparse
import ast
from collections import Counter, defaultdict
from functools import lru_cache
import importlib.util
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
CLIENT = ROOT / 'data/original-client'
TERR = ROOT / 'data/territories'
MSQ = ROOT / 'data/story/msq'
PY = ROOT / 'work/original-client-run'
BOOK = HERE.parent / 'story-coverage'
SPEC = importlib.util.spec_from_file_location('coverage_static', BOOK / 'scan.py')
coverage = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(coverage)
require, doc = coverage.require, coverage.doc
planner = coverage.read_module(HERE.parent / 'expansion-quest/verify_plans.py')
front = coverage.read_module(PY / 'expansion_quests.py')
VERSIONS = tuple(coverage.XDEFS.values())
INDEXES = (
    CLIENT/'e27-xter-hw/served-expected.json', TERR/'served-expected-sb.json',
    TERR/'served-index-xter-shb.json', CLIENT/'ew-territories/served-index-ew.json',
    TERR/'served-index-dt.json')
TYPES = {'quest-battle': 'battle', 'quest-battle-result': 'battle', 'event-enemies': 'combat',
         'kill': 'combat', 'hand-over': 'delivery', 'deliver-item': 'delivery',
         'instance-duty': 'duty', 'instance-entry': 'duty', 'instance-result': 'duty',
         'content-result': 'duty', 'eobj-interact': 'object', 'interact-eobj': 'object',
         'scene-zone-move': 'transition', 'event-npc': 'npc-event', 'emote': 'action',
         'use-emote': 'action', 'say-phrase': 'action', 'equip-objective': 'action',
         'attune': 'attune', 'wait-at-location': 'location', 'investigate': 'location',
         'enter-area': 'location', 'unknown': 'unknown-step'}
DIALOGUE = {'accept', 'talk', 'report'}
UNIMPLEMENTED_REWARDS = ('currency', 'emote', 'action', 'generalActions', 'systemReward', 'otherReward',
                         'instanceContentUnlock', 'gcTypeReward', 'expAmount', 'unlocks')
REVIEW_ERRORS = (AssertionError, AttributeError, FileNotFoundError, TypeError, KeyError, IndexError, ValueError)


def zone_catalog():
    """A supplement is evidence about the intended use; it never serves a map."""
    main = doc(TERR/'served-index.json')['territories']
    served = {r['territoryId'] for r in main.values() if isinstance(r.get('served'), str)}
    info = defaultdict(list)
    for path in (*INDEXES, TERR/'served-index.json'):
        for bg, row in doc(path)['territories'].items():
            zone = row['territoryId']
            intended = row.get('served') or next((row[k] for k in
                ('expectedServedWhenBaked', 'intendedServed', 'wouldServe', 'servedIfBaked') if row.get(k)), None)
            info[zone].append(dict(source=path.name, bg=bg, type=intended, collision=row.get('collision'),
                                   markers=row.get('markers'), indexed=zone in served))
    return main, served, info


def source_file(p):
    return p.is_file() and not p.is_symlink() and 0 < p.stat().st_size <= 2_000_000


@lru_cache(maxsize=24)
def actors(zone):
    path = CLIENT/'npcs'/f'{zone}.json'
    if not source_file(path):
        return {}
    table = doc(path)
    if table.get('territory') != zone:
        return {}
    sites = {}
    for n in table['npcs']:
        inst = n.get('instanceId')
        if inst is None:
            continue
        if inst in sites:
            sites[inst] = None
        else:
            sites[inst] = {k: n.get(k) for k in ('enpcBaseId','levelRow','position','spawn','handlers')}
    return sites


def npc_issue(q, level, role, t, expanded):
    zone = t.get('territoryId')
    inst = t.get('levelRow')
    base = t.get('enpcBaseId')
    if any(type(k) != int or k <= 0 for k in (base, inst, zone)):
        return 'identity'
    actor = actors(zone).get(inst)
    if not actor or actor['enpcBaseId'] != base:
        return 'instance'
    row, spawn = actor['levelRow'] or {}, actor['spawn'] or {}
    if row.get('territory') != zone or row.get('row') != inst:
        return 'marker'
    if not (spawn.get('policy') == 'standing' or
            spawn.get('policy') == 'quest-gated' and q in spawn.get('questIds', ())):
        return 'policy'
    if not front._distance(actor['position'], t.get('position')) < .02:
        return 'position'
    handlers = [h for h in actor['handlers'] or [] if h.get('questId') == q]
    if len(handlers) != 1:
        return 'handler-count'
    h = handlers[0]
    if (h.get('handlerId') != q or h.get('kind') != 'Quest' or h.get('level') != level or
            h.get('role') not in {'accept': ('issuer','issuer+target'), 'talk': ('involved','target'),
                                  'report': ('issuer+target','target')}[role]):
        return 'handler'
    if expanded and not front._linked(actor, dict(questId=q, level=level),
                                      dict(op='complete' if role == 'report' else role)):
        return 'placement-role'
    return None


def reward_issues(rewards, items):
    flags = set()
    for prize in rewards['items'] + rewards['optionalItems']:
        if (prize['count'] <= 0 or prize['itemId'] not in items or
                prize.get('hq') and not items[prize['itemId']]):
            flags.add('item')
    other = rewards.get('otherReward') or {}
    if other.get('id') == 2 and other.get('name') == '風脈泉':
        flags.add('current-reward')
    extras = [k for k in UNIMPLEMENTED_REWARDS if rewards.get(k)]
    if 'current-reward' in flags:
        extras = [k for k in extras if k not in ('otherReward','unlocks')]
        if any(r.get('kind') != 'otherReward' for r in rewards.get('unlocks', [])):
            extras.append('unlocks')
    if extras:
        flags.add('special-reward')
    return flags


def inspect_scene(q, step, scenes, qdef):
    seq, kind = step['seq'], step['type']
    targets = step['targetEnpc']
    if len(targets) != 1:
        return 'targets'
    npc = targets[0].get('enpcBaseId')
    actions = [s for s in step.get('interactions', []) if s.get('completesStep')]
    if len(actions) != 1:
        return 'actions'
    act = actions[0]
    matches = [s for s in scenes['interactions'] if s['sequence'] == seq and (s.get('actor') or {}).get('id') == npc]
    if len(matches) != 1:
        return 'ambiguous'
    it = matches[0]
    if (act.get('actorId') != npc or not act.get('pinned', q == 67178) or act.get('isAcceptConflict') or
            not it.get('completesStep') or it.get('stepType') != kind or not act.get('playPlan') or
            it.get('playPlan') != act['playPlan']):
        return 'mapping'
    if it.get('confidence') == 'order-dp' and (act.get('isAcceptPin') or {}).get('scenes') != act.get('scenes'):
        return 'pin'
    expected = {'accept': ['offer','accepted'], 'talk': ['talk'], 'report': ['reward']}[kind]
    if (q,seq) == (70062,0):
        expected = ['offer','talk','accepted']
    if (q,seq) == (67778,2):
        expected = ['cutscene']
    roles = [s['role'] for s in it['scenes']]
    if roles != expected:
        return 'roles=' + '+'.join(roles)
    if qdef is not None:
        actor = it['actor']
        if ((qdef['defines'].get(actor.get('define')) or {}).get('value') != npc or
                actor.get('listenerKind') not in ('npc','offer')):
            return 'script-actor'
        scene_ids = Counter(s['scene'] for s in qdef['scenes'])
        if any(scene_ids[s['scene']] != 1 for s in it['scenes']):
            return 'script-scene'
    return None


def route_checks(q, directory, x, scenes, expanded, simple):
    """Repeat the stock pure loaders without calling ids(), apply() or changing any whitelist."""
    flags, details = set(), []
    script = None
    if simple and expanded:
        raw = ROOT/'data/story/scenes'/f'{q}.json'
        if source_file(raw):
            script = doc(raw)
        if not script or script['questId'] != q or script['nativeId'] != x['nativeId']:
            flags.add('raw-script')
            script = None
    for step in x['steps']:
        kind, seq = step['type'], step['seq']
        if simple and scenes:
            if any(it.get('needsFadeOrZoneMove') and it.get('completesStep') and it['sequence'] == seq
                   for it in scenes['interactions']) and (q,seq) != (70062,0):
                flags.add('transition')
                details.append(f'{seq}:fade-or-move')
        for key, reason in (('targetEobj','object'), ('areaRows','location'), ('kills','combat'),
                            ('emotes','action'), ('alsoTypes','secondary')):
            if step.get(key):
                flags.add(reason)
                if simple:
                    details.append(f'{seq}:{key}')
        if kind not in DIALOGUE:
            continue
        if len(step['targetEnpc']) != 1:
            flags.add('npc-selection')
        for t in step['targetEnpc']:
            issue = npc_issue(q, x['level'], kind, t, expanded)
            if issue:
                flags.add('npc-binding')
                details.append(f"{seq}@{t.get('levelRow')}:{issue}")
        if scenes and simple:
            issue = inspect_scene(q,step,scenes,script)
            if issue and issue != 'targets':
                flags.add('scene')
                details.append(f'{seq}:{issue}')
    route = 'not-applicable'
    if simple and scenes:
        try:
            plan = planner.candidate(q, directory.name.removeprefix('e28-xdef-'))
        except REVIEW_ERRORS as exc:
            route = 'planner-rejected'
            # A stock loader failure not already diagnosed must be checked separately.
            if not (flags or not scenes['readiness']['mappedForPlay']):
                flags.add('plan')
            if not details:
                details.append(f'planner:{type(exc).__name__}')
        else:
            try:
                front._load(plan)
            except REVIEW_ERRORS as exc:
                route = 'front-rejected'
                if not flags:
                    flags.add('front')
                details.append(f'front:{type(exc).__name__}')
            else:
                route = 'shape-checked'
    return flags, details, route


def required_zones(steps):
    zones = set()
    for step in steps:
        entries = [*step.get('targetEnpc',[]), *step.get('areaRows',[])]
        for e in step.get('targetEobj',[]):
            entries.extend(e.get('levelRows') or [])
        for detail in entries:
            z = detail.get('territoryId') if isinstance(detail,dict) else None
            if type(z) == int and z > 0:
                zones.add(z)
    return zones


def examine(q,directory,context):
    chain,approved,simple,complete,banned,served,conditional,placements,items = context
    filename = f'{q}.json'
    x, source = doc(directory/filename), doc(MSQ/'quests'/filename)
    gate = directory/'scenes'/filename
    scenes = doc(gate) if gate.is_file() else None
    require(x['questId'] == source['id'] == q and x['nativeId'] == source['nativeId'] and
            x['level'] == source['requirements']['classJobLevel'], f'identity changed {q}')
    req = source['requirements']
    prev = [prev['id'] for prev in req['previousQuests']]
    require(prev == chain[q]['prev'] == x['requirements']['previous'], f'prerequisite changed {q}')
    flags = reward_issues(source['rewards'], items)
    if (len(prev) != 1 or req['previousQuestJoinMeaning'] != 'all' or req['classJobCategory']['id'] != 142 or
            any(req.get(k) for k in ('questLock','acceptChecks','classJobRequired','classJobLevel2',
                                      'classJobCategory1','grandCompany','grandCompanyRank','startClassVariant'))):
        flags.add('requirements')
    if q in banned:
        flags.add('host-hold')
    if not scenes:
        flags.add('dispatch-file')
    elif not scenes['readiness']['mappedForPlay']:
        flags.add('scene')
    if not all(source_file(p) for p in (directory/filename, MSQ/'quests'/filename)
               ) or (scenes and not source_file(gate)):
        flags.add('source-file')
    if q not in complete:
        flags.add('definition')
    if 'definition' not in x and q != 67178:
        flags.add('schema')
    caps = set(x['capabilities']) | set(x.get('closedCapabilities',[]))
    steps = x['steps']
    kinds = {s['type'] for s in steps}
    for category in sorted((caps-{'cutscene'}) | (kinds-DIALOGUE)):
        flags.add(TYPES.get(category, 'unsupported'))
    seqs = [s['seq'] for s in steps]
    if (len(steps)<2 or seqs != [*range(len(steps)-1),255] or
            steps[0]['type'] != 'accept' or steps[-1]['type'] != 'report'):
        flags.add('sequence')
    zones = required_zones(steps)
    missing = zones - served - conditional.get(q, set())
    if missing:
        flags.add('zone')
    expanded = bool(zones & placements)
    test, notes, route = route_checks(q,directory,x,scenes,expanded,q in simple)
    flags.update(test)
    if 'item' in flags:
        rewards = source['rewards']
        for item in rewards['items'] + rewards['optionalItems']:
            i = item['itemId']
            if i not in items:
                notes.append(f'item-missing-{i}')
            elif item.get('hq') and not items[i]:
                notes.append(f'item-hq-{i}')
            if item['count'] <= 0:
                notes.append(f'item-count-{i}')
    if q in approved:
        require(not flags and route == 'shape-checked', f'approved route changed {q} {flags} {notes}')
    if not flags and route != 'shape-checked':
        flags.add('unverified')
    open_data = x.get('definition',{}).get('open') or x.get('missing') or x.get('open') or []
    causes = Counter(k.get('kind','other') if isinstance(k,dict) else 'other' for k in open_data)
    return dict(id=q,lane=directory.name.removeprefix('e28-xdef-'),previous=prev,
                status='reviewed-trial' if q in approved else 'excluded' if q in banned else 'unregistered',
                route=route, zones=sorted(zones),missing=sorted(missing),flags=sorted(flags),details=notes,
                capabilities=sorted(caps),types=[s['type'] for s in steps],openKinds=dict(sorted(causes.items())))


def scan():
    chain = coverage.rows(doc(MSQ/'chain.json')['quests'])
    groups = {version:set() for version in VERSIONS}
    lanes,complete,scenes,simple = coverage.xdef_lanes(chain, groups)
    program = coverage.read(coverage.HOST/'Program.cs')
    approved = coverage.reviewed(lanes,program)
    require(set(approved) == set(planner.LANES) and coverage.npc_gated(approved) == front._PLACEMENT_ROUTES,
            'placement gate changed')
    banned = coverage.exclusions(program) & set(lanes)
    direct, special = coverage.trial_sources(set(chain))
    default = coverage.rows(doc(CLIENT/'quests/playable.json')['quests'], 'questId')
    require((set(default) | direct | special) & set(lanes) == banned, 'review overlapping route sources')
    require(__debug__, 'static plan assertions require Python without -O')
    require(planner.render() == coverage.read(HERE.parent/'expansion-quest/plans.json'),
            'reviewed plan contents no longer match source')
    index,served,info = zone_catalog()
    conditional = coverage.terrain_trials(index, approved)
    raw = coverage.read(PY/'event_flow.py')
    placements = ast.literal_eval(re.search(r'EXPANSION_PLACEMENTS = frozenset\((\{[^}]*\})\)', raw)[1])
    items = {r['id']:r.get('canHq',False) for r in doc(CLIENT/'items/items.json')['rows']}
    context = chain,approved,simple,complete,banned,served,conditional,placements,items
    rows = [examine(q,lanes[q],context) for q in chain if q in lanes]
    # Do not infer flight from a current. Explicitly check the separate flight policy.
    currents = {}
    for subset in doc(CLIENT/'travel/flight.json')['compFlgSets']:
        for row in subset['currents']:
            q = row.get('quest')
            if q in lanes:
                require(q not in currents, f'ambiguous current for {q}')
                currents[q] = dict(territory=subset['territory'],set=subset['compFlgSetRow'],
                                   current=row['aetherCurrentRow'])
    actual = {r['id'] for r in rows if 'current-reward' in r['flags']}
    require(actual == currents.keys(), 'flight reward sources disagree')
    milestones = {row['quest'] for row in doc(CLIENT/'travel/flight-e17.json')['milestones'].values()}
    require(not (milestones & actual), 're-evaluate flight milestones')
    successors = defaultdict(list)
    for i, node in chain.items():
        for parent in node['prev']:
            successors[parent].append(i)
    for row in rows:
        q = row['id']
        row['next'] = successors[q]
        if q in currents:
            row['flightReward'] = currents[q]
    return rows,info,chain,groups,simple,scenes


# The order is a review decision, not a gameplay unlock. Rank connected steps, then shared maps.
PRIORITY = ((67892,67122,67129), (67984,67985,67988), (68877,69158,69298),
            (69937,70287,70206), (70416,70446,70454))


def summarize(rows, info, chain, groups, simple, scenes):
    by_id = {r['id']:r for r in rows}
    reviewed = {q for q,r in by_id.items() if r['status']=='reviewed-trial'}
    held = [q for q,r in by_id.items() if r['status']=='excluded']
    singles = defaultdict(list)
    doubles = {}
    missing = set()
    coarse = []
    for q,r in by_id.items():
        if r['status'] != 'unregistered':
            continue
        zones = r['missing']
        if q in simple and q in scenes and len(zones)==1 and 'npc-selection' not in r['flags']:
            coarse.append(q)
        if r['route']=='shape-checked' and r['flags']==['zone']:
            require(len(zones) in (1,2), f'new map combination {q}')
            if len(zones) == 1:
                singles[zones[0]].append(q)
            else:
                doubles[q] = zones
            missing.update(zones)
    require(all(z in info for z in missing), 'missing supplemental zone evidence')
    indexed = {z:info[z] for z in sorted(missing)}
    planned = [q for q in coarse if by_id[q]['route'] in ('shape-checked','front-rejected')]
    accepted = [q for q in planned if by_id[q]['route']=='shape-checked']
    one = {i for ids in singles.values() for i in ids}
    require(one <= set(accepted), 'coarse screen missed strict single-zone candidate')
    for q,r in by_id.items():
        r['adjacentTrials'] = dict(before=sorted(reviewed.intersection(r['previous'])),
                                   after=sorted(reviewed.intersection(r['next'])))
    def edges(source, target):
        return [[a,b] for a in sorted(source) for b in by_id[a]['next'] if b in target]
    versions = {}
    for (version, ids), picks in zip(groups.items(), PRIORITY, strict=True):
        require(set(picks) <= ids and all(by_id[q]['status']=='unregistered' for q in picks),
                f'review {version} priority')
        counts = Counter(by_id[q]['status'] for q in ids)
        versions[version] = dict(total=len(ids), trial=counts['reviewed-trial'], excluded=counts['excluded'],
                                 unregistered=counts['unregistered'], simple=len(simple & ids),
                                 oneZone=len(one & ids), twoZones=len(ids & doubles.keys()), priority=picks)
    snapshot = dict(
        schema=1, total=len(rows), versions=versions, reviewed=sorted(reviewed), excluded=held,
        dispatchFiles=len(scenes), broadScreen=len(simple), flags=dict(sorted(
            Counter(f for r in rows for f in r['flags']).items())),
        coarse=coarse, passedPlanner=planned, passedFront=accepted,
        oneZone={z:singles[z] for z in sorted(singles)}, twoZones=doubles, zones=indexed,
        noZoneOneFlag=[q for q,r in by_id.items() if r['status']=='unregistered' and
                       len(r['flags'])==1 and not r['missing']],
        links=dict(trial=edges(reviewed, reviewed), sameTier=edges(one,one),
                   fromTrial=edges(reviewed,one), toTrial=edges(one,reviewed),
                   fromOneToTwo=edges(one,set(doubles))),
        rows=rows)
    return snapshot


def verify(s):
    by_id = {r['id']:r for r in s['rows']}
    examples = {67892:['definition','scene'], 67122:['delivery'], 67129:['action'], 67783:['definition'],
                67986:['scene','zone'], 68003:['npc-binding','zone'], 68006:['scene','zone'],
                70206:['scene','zone'], 70424:['current-reward','zone'],
                70431:['current-reward','npc-binding','zone']}
    require(s['total']==len(by_id)==737 and len(s['reviewed'])==12 and
            s['excluded']==[67116,67117,67118,67119], 'review denominator')
    require(len(s['oneZone'])==11 and sum(map(len,s['oneZone'].values()))==17 and
            len(s['twoZones'])==7 and s['oneZone'][635]==[67984,67985], 'review zone screening')
    require(s['links']==dict(trial=[[69549,69550]], sameTier=[[67984,67985]], fromTrial=[],
                             toTrial=[], fromOneToTwo=[[68053,68054]]), 'review adjacency')
    require(s['broadScreen']==63 and s['dispatchFiles']==703 and
            [len(s[k]) for k in ('coarse','passedPlanner','passedFront')]==[30,21,20] and
            s['noZoneOneFlag']==[67122,67129,67783], 'review filter changes')
    require(all(by_id[q]['flags']==v for q,v in examples.items()), 'review individual blockers')
    require(all(row['collision'] is False and row['markers'] is False and not row['indexed']
                for z in s['oneZone'] for row in s['zones'][z]), 'check availability before reporting')
    require(not by_id[67149]['missing'] and by_id[67149]['zones']==[398] and
            67891 in by_id[67892]['adjacentTrials']['before'], 'review conditional route')
    require(s['flags']['current-reward']==34 and by_id[70424]['flightReward']['current']==2818414 and
            by_id[70431]['flightReward']['current']==2818399, 'review current mapping')
    absent = {d for r in s['rows'] for d in r['details'] if d.startswith('item-missing-')}
    require(len(absent)==21 and s['flags']['item']==6 and 'item-count-41759' in by_id[70493]['details'],
            'review item coverage')
    require(all(r['flags'] for r in s['rows'] if r['status']!='reviewed-trial'), 'new candidate needs review')


def self_test():
    def reward(i=4, hq=False, qty=1, **other):
        return reward_issues(dict(items=[], optionalItems=[dict(itemId=i, count=qty, hq=hq)], **other),
                             {4:False, 5:True})
    require(not reward() and not reward(5,True), 'valid item')
    require(reward(9)==reward(hq=True)==reward(qty=0)=={'item'}, 'missing/HQ/quantity safeguards')
    require(reward(otherReward={'id':2,'name':'風脈泉'})=={'current-reward'}, 'current detection')
    require(reward(currency=[1])=={'special-reward'}, 'other rewards')
    require(required_zones([dict(targetEnpc=[dict(territoryId=2)], areaRows=[dict(territoryId=3)],
                                 targetEobj=[dict(levelRows=[dict(territoryId=4)])])])=={2,3,4}, 'zone evidence')


def as_json(s):
    # Keep each quest addressable by line while retaining a compact, valid JSON document.
    header = json.dumps({k:v for k,v in s.items() if k!='rows'}, ensure_ascii=False, indent=2)
    lines = [json.dumps(r,ensure_ascii=False,separators=(',',':')) for r in s['rows']]
    return header[:-2]+',\n  "rows": [\n    '+',\n    '.join(lines)+'\n  ]\n}\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--write',action='store_true',help='refresh README.md and quests.json only')
    mode.add_argument('--check',action='store_true',help='check both snapshots without writing (default)')
    parser.add_argument('--self-test',action='store_true',help='add negative checks on synthetic inputs')
    args = parser.parse_args()
    if args.self_test:
        self_test()
    s = summarize(*scan())
    verify(s)
    render = coverage.read_module(HERE/'report.py').render
    outputs = {'README.md':render(s), 'quests.json':as_json(s)}
    require(json.loads(outputs['quests.json'])['rows']==s['rows'], 'row serialization failed')
    for file, body in outputs.items():
        target = HERE/file
        require(not target.is_symlink() and target.resolve().parent==HERE, 'unexpected report destination')
        if args.write:
            target.write_text(body,encoding='utf-8',newline='\n')
        else:
            require(target.read_text(encoding='utf-8')==body, f'check {file} before regenerating')
    print(f"Expansion gap audit OK. {s['total']} quests, {len(s['reviewed'])} trials, "
          f"{sum(map(len,s['oneZone'].values()))} single-zone and {len(s['twoZones'])} two-zone candidates.")


if __name__ == '__main__':
    main()
