"""Static MSQ coverage. Default checks the snapshots, --write only refreshes this directory."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import importlib.util
import re
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
DATA = ROOT / 'data'
CLIENT = DATA / 'original-client'
Q = CLIENT / 'quests'
MSQ = DATA / 'story/msq'
PY = ROOT / 'work/original-client-run'
HOST = ROOT / 'src/Reimagined.OriginalFront'
EXP = HERE.parent / 'expansion-quest'
CLIPS = HERE.parent / 'scene-review-5x/clips.json'
XDEFS = {'hw': '3.x', 'sb': '4.x', 'shb': '5.x', 'ew': '6.x', 'dt': '7.0–7.3'}
SPECIAL = {65645: 'quests/e27-gap-data-2/65645.json', 65665: 'quests/e27-gap-order-4/65665.json',
           65697: 'quest-battles/instance-qb14.json', 65917: 'quests/e27-gap-cap-2/65917.json',
           65923: 'quests/e27-gap-cap-3/65923.json', 65981: 'quest-battles/instance-qb11.json',
           65983: 'quests/e27-gap-cap-2/65983.json'}


def require(test, msg):
    if not test:
        raise ValueError(msg)


def read(path):
    resolved = path.resolve(strict=True)
    require(resolved == path and resolved.is_relative_to(ROOT) and
            (resolved == ROOT / 'Play-Trial.cmd' or resolved.relative_to(ROOT).parts[0] in ('data', 'work', 'src')), f'Unexpected source {path.name}')
    return path.read_text(encoding='utf-8-sig')


def doc(path):
    return json.loads(read(path))


def rows(entries, key='id'):
    result = {}
    for row in entries:
        i = row[key]
        require(type(i) is int and 0 < i and i not in result, f'Bad or duplicate {key} {i}')
        result[i] = row
    return result


def constant(path, name):
    module = ast.parse(read(path))
    values = [ast.literal_eval(node.value) for node in module.body if isinstance(node, ast.Assign)
              and any(isinstance(t, ast.Name) and t.id == name for t in node.targets)]
    require(len(values) == 1, f'Check {path.name} {name}')
    return values[0]


def exclusions(program):
    # Parse only the unconditional prefix. A condition such as (id!=... || flag) is optional.
    prefix = program.split('QuestTrialIds.Where(id=>', 1)[1].split('(id!=', 1)[0]
    blocked = set()
    for test in filter(None, map(str.strip, prefix.split('&&'))):
        one = re.fullmatch(r'id!=(\d+)', test)
        span = re.fullmatch(r'\(id<(\d+) \|\| id>(\d+)\)', test)
        require(one or span, 'Review host trial filter')
        if one:
            blocked.add(int(one[1]))
        else:
            blocked.update(range(int(span[1]), int(span[2]) + 1))
    return blocked


def profile_ids():
    # This pure module takes an explicit dictionary, never a player's environment or saves.
    sys.path.insert(0, str(PY))
    try:
        import arr_profile as ap
        require(Path(ap.__file__).resolve() == PY / 'arr_profile.py', 'Unexpected profile module')
        groups = [{int(i) for i in ap.resolve({ap.SELECTOR: p})['OF_QUEST_TRIAL'].split(',')}
                  for p in ap.PROFILES]
        return len(groups), set().union(*groups)
    finally:
        sys.path.pop(0)


def possible(allowed, chain, aliases):
    """Least fixed point for prerequisite IDs alone, not a path for one character."""
    seen = set()
    # Consume proven prerequisites immediately in story order. Revisit until
    # stable for unordered rows, aliases and cycles. Only waves() counts layers.
    ordered = sorted(allowed, key=lambda q: chain[q].get('order', 0))
    while True:
        previous = len(seen)
        for i in ordered:
            if i in seen:
                continue
            row = chain[i]
            test = any if row['prevJoin'] == 'any' else all
            if not row['prev'] or test(({p} | aliases.get(p, set())) & seen for p in row['prev']):
                seen.add(i)
        if len(seen) == previous:
            return seen


def vanilla_blockers(registered):
    legacy = rows(doc(Q / 'playable-e14.json')['quests'], 'questId')
    require(legacy.keys() <= registered.keys(), 'Unexpected legacy-only quest')
    # Mirror QuestPlans and _available with all optional switches unset, before actor/prereq gates.
    supported = set(constant(PY / 'event_flow.py', 'SUPPORTED_CAPABILITIES'))
    supported -= {'hand-over', 'cutscene', 'quest-var-sync', 'quest-battle', 'event-abort-cleanup'}
    caps, scenes = set(), set()
    for i, quest in (registered | legacy).items():
        if set(quest.get('capabilities') or ()) - supported:
            caps.add(i)
        if any(s.get('scenesBlocked') or (i not in legacy and not s.get('scenes')
                and any(a.get('completesStep') for a in s.get('interactions', []))) for s in quest['steps']):
            scenes.add(i)
    return caps, scenes


def trial_sources(msq):
    front = read(PY / 'quest_trial.py')
    host = read(HOST / 'QuestTrial.cs')
    direct = {int(p.stem) for p in (Q / 'trial').glob('*.json') if p.stem.isdigit()} & msq
    for i in direct:
        source = doc(Q / 'trial' / f'{i}.json')
        require(source['questId'] == i and isinstance(source.get('trial'), dict), f'Trial {i}')
    for i, rel in SPECIAL.items():
        source = doc(CLIENT / rel)
        source = source.get('questTrial', source)
        require(str(i) in front and str(i) in host and source['questId'] == i, f'Special {i}')
    require(not direct.intersection(SPECIAL), 'Reconcile overlapping trial sources')
    return direct, set(SPECIAL)


def xdef_lanes(chain, groups):
    lanes = {}
    complete, scenes, simple = set(), set(), set()
    for path in sorted(Q.glob('e28-xdef-*/register.json')):
        lane = path.parent.name.split('-')[2]
        reg = doc(path)
        require(not any(reg.get(k) for k in ('registered', 'enabled', 'live')), 'Recheck enabled E28 lane')
        for row in reg['quests']:
            i = row.get('questId', row.get('id'))
            require(i not in lanes and row['previous'] == chain[i]['prev'], f'XDEF predecessor {i}')
            require(not any(row.get(k) for k in ('registered', 'enabled', 'live')), f'Recheck XDEF status {i}')
            require((path.parent / f'{i}.json').is_file(), f'Missing XDEF {i}')
            lanes[i] = path.parent
            groups[XDEFS[lane]].add(i)
            if (path.parent / 'scenes' / f'{i}.json').is_file():
                scenes.add(i)
            if 'definitionComplete' in row:
                good = row['definitionComplete'] is True
            else:
                good = not row['missingByKind']
            if good:
                complete.add(i)
                if len(row['previous']) == 1 and set(row.get('capabilities', [])) <= {'cutscene'}:
                    simple.add(i)
    return lanes, complete, scenes, simple


def signature(*files):
    return hashlib.sha256('\0'.join(read(p) for p in files).encode()).hexdigest()


def reviewed(lanes, program):
    plans = EXP / 'plans.json'
    routes = rows(doc(plans)['quests'], 'questId')
    source = read(ROOT / 'src/Reimagined.Runs/ExpansionQuestTrials.cs')
    expected = {int(i): digest for i, digest in re.findall(r'\[(\d{5})\]\s*=\s*"([a-f0-9]{64})"', source)}
    order = constant(PY / 'expansion_quests.py', 'ALLOWED')
    require(tuple(routes) == tuple(order) and routes.keys() == expected.keys(), 'Trial lists diverge')
    require('ExpansionQuestBridge.Attach(' in program, 'No host attachment')
    require(signature(plans) == constant(PY / 'expansion_quests.py', '_DIGEST'), 'Client plan seal changed')
    require(f'Manifest = "{signature(plans)}"' in source, 'Plan seal changed')
    exp_file = CLIENT / 'e27-level-cap/quest-exp-1-100.json'
    require(f'Experience = "{signature(exp_file)}"' in source, 'EXP seal changed')
    for i, route in routes.items():
        folder = lanes[i]
        require(route['lane'] == folder.name, f'Lane {i}')
        files = [base / f'{i}.json' for base in (folder, folder / 'scenes', MSQ / 'quests')]
        require(signature(*files) == expected[i], f'Unreviewed definition {i}')
    for i in (67149, 67778):
        clip = signature(DATA / f'story/scenes/{i}.json')
        require(i in routes and re.search(rf'if \(id=={i}\)\s+Verify\("{clip}"', source),
                f'Native scene seal changed {i}')
    selected = re.search(r'Verify\(id==67122\s*\?\s*"([0-9a-f]{64})"\s*:\s*"([0-9a-f]{64})"', source)
    scripts = tuple(signature(DATA / f'story/scenes/{i}.json') for i in (67122, 67129))
    require(selected and selected.groups() == scripts, 'Action scene seals changed')
    selected = re.search(r'Verify\(id==67121\s*\?\s*"([0-9a-f]{64})"\s*:\s*"([0-9a-f]{64})"', source)
    scripts = tuple(signature(DATA / f'story/scenes/{i}.json') for i in (67121, 67128))
    require(selected and selected.groups() == scripts, 'Field scene seals changed')
    placement = signature(HERE.parent / 'expansion-sites/sites.json')
    require(f'Verify("{placement}",placement)' in source, 'Patrol supplement seal changed')
    # The spawn loader hashes the raw bytes, unlike the normalized quest documents.
    spawn = CLIENT / 'e27-xter-hw/spawns/397.json'
    require(spawn.resolve(strict=True) == spawn and not spawn.is_symlink(), 'Unexpected supply source')
    raw = spawn.read_bytes()
    loader = read(ROOT / 'src/Reimagined.Server/FieldWorld.Supply397.cs')
    require(f'SupplyDigest = "{hashlib.sha256(raw).hexdigest().upper()}"' in loader and
            f'file.Length != {len(raw)}' in loader and 'IsConfirmedSupplyDeath(' in loader and
            'CheckSupplyBatch(' in loader, 'Supply placement seal changed')
    # Preserve all original dialogue-only plans, including field 398.
    prior = dict(schema=1, quests=[r for i, r in routes.items() if i not in (67121, 67128)])
    sealed = json.dumps(prior, indent=2, ensure_ascii=False) + '\n'
    require(hashlib.sha256(sealed.encode()).hexdigest() == '9822a7b324960f9485707474524c584a16f88fc3d547a10078cfbedd3c1ee729',
            'Review the first fourteen expansion plans')
    dialogue = dict(schema=1, quests=[r for i, r in routes.items() if i not in (67121, 67122, 67128, 67129)])
    old = json.dumps(dialogue, indent=2, ensure_ascii=False) + '\n'
    require(hashlib.sha256(old.encode()).hexdigest() == '4fca5c8a4e3d886ef7dbf8b75fdd88edd7db2d7f5380213dbe2fd8a3ce1c3f17',
            'Review the existing twelve conversation routes')
    return routes


def read_module(path):
    require(path.resolve(strict=True) == path and path.is_relative_to(ROOT / 'work'), 'Unexpected import path')
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    if path == PY / 'expansion_quests.py':
        # Supply exactly the audited sibling module for this import. Do not search the user's
        # PYTHONPATH, share process settings or leave an added module in the global registry.
        from unittest.mock import patch
        fields = read_module(PY / 'expansion_fields.py')
        proof = read_module(PY / 'expansion_scene_proof.py')
        with patch.dict(sys.modules, expansion_fields=fields, expansion_scene_proof=proof):
            spec.loader.exec_module(module)
        require(module.fields is fields, 'Unexpected field objective source')
        require(module.proof is proof, 'Unexpected scene proof source')
    else:
        spec.loader.exec_module(module)
    return module


def selected_ids(front, settings):
    """Evaluate the reviewed front-end filters without touching the process environment."""
    from types import SimpleNamespace
    original, sibling = front.os, front.fields.os
    try:
        front.os = front.fields.os = SimpleNamespace(environ=dict(settings))
        return front.ids()
    finally:
        front.os, front.fields.os = original, sibling


def trial_settings(front, proof=True):
    """Request every reviewed ID, separately from any character's prerequisite checks."""
    settings = dict(OF_SCENES_NEW='1', OF_E27_EXPANSION_NPCS='1', OF_E27_HW_398='1',
                    OF_QUEST_VARS='1', OF_QUEST_ITEM_RECEIPTS='1', OF_QUEST_ALLOW_HANDOVER='1',
                    OF_QUEST_EMOTE='1', OF_HW_SUPPLY_397='1', OF_HW_PATROL_401='1',
                    OF_QUEST_EOBJ='1', OF_QUEST_EOBJ_SPAWN='1', OF_QUEST_EVENT_ENEMIES='1',
                    OF_EXPANSION_QUEST_TRIAL=','.join(map(str, front.ALLOWED)))
    if proof:
        settings['OF_EXPANSION_SCENE_PROOF'] = '1'
    return settings


def project_trials(front, plans):
    """Mirror the two load stages only. No journal, NPC installation, or application runner."""
    routes = dict(plans)
    loaded = {i: front._load(plan) for i, plan in routes.items()}
    docs = {i: d for i, (_, d) in loaded.items()}
    front.proof.prepare(routes, docs, front._read)
    return routes, {i: (q, docs[i]) for i, (q, _) in loaded.items()}


def load_projection(front, plan):
    """Read one candidate like _load(), including the enabled 5.x clip supplement."""
    qid = plan['questId']
    if qid not in front.proof.QUESTS:
        return front._load(plan)
    settings = dict(OF_SCENES_NEW='1', OF_EXPANSION_SCENE_PROOF='1', OF_EXPANSION_QUEST_TRIAL=str(qid))
    require(selected_ids(front, settings) == (qid,), f'5.x trial not selectable {qid}')
    return project_trials(front, {qid: plan})[1][qid]


def scene_contract():
    """Check the unchanged source manifest, the separate proof, and both admission gates."""
    path = ROOT / 'src/Reimagined.Runs/ExpansionQuestTrials.cs'
    client = read(PY / 'expansion_quests.py')
    host, bridge = (' '.join(read(p).split()) for p in (path, HOST / 'ExpansionQuestBridge.cs'))
    require(signature(EXP / 'plans.json') == 'd2da314ddb916f71af3de92893fcab611a31f4122f23da0bd7030967dbf1d653',
            'Review the sixteen expansion plans')
    digest = signature(CLIPS)
    require(digest == 'c644cc1c8cb3503f550fe174daab74201701d0d27b6abb55d5834f3a2814a404' and
            digest == constant(PY / 'expansion_scene_proof.py', 'DIGEST') and
            f'Verify("{digest}",content)' in host and 'GetProperty("sourceSha256").GetString()==Reviewed[id]' in host and
            'Verify(overlay.GetProperty("storySceneSha256").GetString()!,Read(Path.Combine(data,"story","scenes",file)))' in host,
            'Review 5.x source seals')
    require('SceneProofEnabled => Environment.GetEnvironmentVariable("OF_EXPANSION_SCENE_PROOF")=="1"' in host and
            'if (id is 69546 or 69550) Require(SceneProofEnabled,' in host and
            'if (id is 69546 or 69550) ApplySceneProof(sites,id,lane,data,file)' in host and
            'if ((id is 69546 or 69550 || route.RequiresSceneProof) && !ExpansionQuestTrials.SceneProofEnabled) return false' in bridge,
            'Review 5.x host switches')
    require('proof.prepare(routes, docs, _read)' in client and 'proof.valid_scene(qid, row, run, scene)' in client and
            'not proof.confirm_reward(run, result, args)' in client and "completed != row['cutscenes']" in client and
            'played.Where((v,i)=>!Integer(v,site.Scenes[i])).Any()' in bridge and
            'requiredScene == 0 ? [] : new[] { requiredScene }' in bridge and
            'm["cutsceneDone"] is not JsonArray done || done.Count != required.Length' in bridge and
            'done.Where((v,i)=>!Integer(v,required[i])).Any()' in bridge and
            'else if (m["cutsceneDone"]!=null) return false' in bridge and
            'sites[i+1]=site with { Scenes=scenes }' in host, 'Review 5.x completion proof')
    for key, before, after, clip in [('69546,1', 3, '3,4', 2430), ('69546,255', 9, '8,9', 2431),
                                     ('69550,1', 4, '4,5', 2436), ('69550,255', 11, '11', None)]:
        last = after.split(',')[-1]
        rule = f'({key}) => site.Scenes is [{before}] && scenes is [{after}] && '
        rule += f'cut is [{last}] && clips is [{clip}]' if clip else 'cut.Length==0 && clips.Length==0'
        require(rule in host and (f'({key}) => {last},' in bridge if clip else f'({key})' not in bridge),
                f'Review 5.x server return {key}')


def scene_counts(front, plans, available):
    scene_contract()
    proof_ids = (69546, 69550)
    require(front.proof.QUESTS == proof_ids and front.proof.CLIPS == CLIPS and
            read_module(CLIPS.with_name('verify.py')).render() == read(CLIPS), 'Review 5.x reconstructed clip table')
    supplement = rows(doc(CLIPS)['quests'], 'questId')
    require(tuple(supplement) == proof_ids and not {69545, 69548} & available and 69549 in available and
            [plans[i]['previous'] for i in (69546, 69549, 69550)] == [[69545], [69548], [69549]],
            'Review 5.x prerequisites')
    selected = selected_ids(front, trial_settings(front))
    routes, loaded = project_trials(front, {i: plans[i] for i in selected})
    require(plans == front._manifest() and routes.keys() == plans.keys(), 'Changed 5.x source plan')
    for i, route in routes.items():
        base = plans[i]
        expected = base
        if i in supplement:
            # The overlay changes only playback. Keep the base offer, every listener and every location.
            steps = [base['steps'][0]]
            for row, patch in zip(base['steps'][1:], supplement[i]['steps'], strict=True):
                require(all(row[k] == patch[k] for k in ('seq', 'npc', 'instance', 'op', 'territory', 'position')),
                        f'Changed 5.x placement {i}')
                steps.append(row | patch if patch['clipIds'] else row)
            expected = base | dict(steps=steps)
        require(route == expected, f'Unexpected projection {i}')
        dispatch = loaded[i][1]['interactions']
        for row, it in zip((s for s in route['steps'] if s['scenes']), dispatch, strict=True):
            require(it['sequence'] == row['seq'] and it['headScene'] == row['scenes'][0] and
                    [s['scene'] for s in it['scenes']] == row['scenes'] and it['playPlan'] == row['playPlan'],
                    f'Changed dispatch {i}/{row["seq"]}')
            if i in supplement:
                require(it['actor']['id'] == row['npc'] and
                        [s['scene'] for s in it['scenes'] if s['isCutscene']] == row['cutscenes'] and
                        [c['id'] for s in it['scenes'] for c in s.get('cutscenes', ())] == row.get('clipIds', []),
                        f'Changed clip or actor {i}/{row["seq"]}')
    off = selected_ids(front, trial_settings(front, proof=False))
    raw = sum(len(s['scenes']) for r in plans.values() for s in r['steps'])
    subset = {i: plans[i] for i in off}
    disabled, plain = project_trials(front, subset)
    require(disabled == subset and plain == {i: loaded[i] for i in off}, '5.x proof changed unrelated routes')

    def scene_returns(table):
        return sum(len(it['scenes']) for _, d in table.values() for it in d['interactions'])

    full, reduced = scene_returns(loaded), scene_returns(plain)
    require((len(routes), len(off), raw, reduced, full) == (16, 14, 69, 61, 72), 'Review scene counts')
    return dict(planned_scenes=raw, reviewed_scenes=full, scene_proof={
        'switch': front.proof.SWITCH, 'ids': list(proof_ids), 'without_switch_trials': len(off),
        'without_switch_scenes': reduced, 'added_returns': full - raw,
        'routes': {str(i): [{'seq': s['seq'], 'scenes': s['scenes'], 'clip_ids': s['clipIds']}
                            for s in supplement[i]['steps']] for i in proof_ids}})


def npc_gated(routes):
    source = read(ROOT / 'src/Reimagined.Runs/ExpansionQuestTrials.cs')
    host = re.search(r'if \(site\.Territory is ([\d or]+)\)\s+Require\(Environment\.GetEnvironmentVariable\("OF_E27_EXPANSION_NPCS"', source)
    require(host, 'Check host NPC placement gate')
    host_ids = {int(z) for z in host[1].split(' or ')}
    front = read(PY / 'event_flow.py')
    placements = re.search(r'EXPANSION_PLACEMENTS = frozenset\((\{[^}]*\})\)', front)
    require(placements, 'Check NPC placement table')
    client_ids = ast.literal_eval(placements[1])
    ids = set()
    for i, route in routes.items():
        zones = {s['territory'] for s in route['steps']}
        require(zones & host_ids == zones & client_ids, f'Different host and client placements {i}')
        if zones & host_ids:
            ids.add(i)
    return ids


def terrain_trials(territories, routes):
    """A per-route exception. Never add 398 to the global index or infer other trial fields."""
    terrain = read(ROOT / 'src/Reimagined.Server/Territories.ReviewedField.cs')
    server = read(ROOT / 'src/Reimagined.Server/Territories.cs')
    host = read(ROOT / 'src/Reimagined.Runs/ExpansionQuestTrials.cs')
    front = read(PY / 'expansion_quests.py')
    require('catalog.TryReviewedField398(entries)' in server and
            'ExpansionQuestTrials.RequestsTerrain398(' in terrain and
            'ParseSelection(selection)?.Contains(67149)==true' in host and
            'requested.Contains(67149)' in host and '!served(398)' in host and
            'requested.Remove(67149)' in host and '(q != 67149 or area_398)' in front,
            'Check route-specific territory gate')
    host += read(HOST / 'ExpansionQuestBridge.cs')
    for switch in ('OF_E27_HW_398', 'OF_SCENES_NEW', 'OF_E27_EXPANSION_NPCS', 'OF_EXPANSION_QUEST_TRIAL'):
        require(all(switch in source for source in (terrain, host, front)), f'Check {switch}')
    expected = doc(CLIENT / 'e27-xter-hw/served-expected.json')
    require(expected['schema'] == 'e27-xter-hw-served-expected/1', 'Unexpected terrain manifest')
    old, field = territories['d2f1'], expected['territories']['d2f1']
    require(all(r['territoryId'] == 398 and r['intendedUse'] == 1 and r['city'] is None and
                r['bgPath'] == 'ex1/02_dra_d2/fld/d2f1' for r in (old, field)) and
            old['served'] is None and field['served'] == 'field' and
            old['placeName'] == field['placeName'] and field['collision'] is True and
            field['markers'] is True and {s['territory'] for s in routes[67149]['steps']} == {398} and
            routes[67149]['previous'] == [67148], 'Recheck field 398 and quest 67149')
    return {67149: {398}}


def screen(simple, scenes, lanes, routes, banned):
    """Narrow by index before reading any NPC or scene tables. No game or server startup."""
    territories = doc(DATA / 'territories/served-index.json')['territories']
    served = {r['territoryId'] for r in territories.values() if isinstance(r.get('served'), str)}
    trial_zones = terrain_trials(territories, routes)
    items = {r['id']: r.get('canHq', False) for r in doc(CLIENT / 'items/items.json')['rows']}
    # Both modules are data-only at import. Never call apply() or any runner.
    planner = read_module(EXP / 'verify_plans.py')
    frontend = read_module(PY / 'expansion_quests.py')
    require(npc_gated(routes) == frontend._PLACEMENT_ROUTES, 'Check client NPC switches')
    require(__debug__ and set(planner.LANES) == routes.keys(), 'Run without -O and check reviewed lanes')
    checks = {}
    zone_gaps = {}
    for i in sorted(simple & scenes):
        steps = doc(lanes[i] / f'{i}.json')['steps']
        if i in banned:
            checks[i] = 'host_deny'
        elif any(len(s.get('targetEnpc', [])) != 1 for s in steps):
            checks[i] = 'target'
        elif missing := {s['targetEnpc'][0]['territoryId'] for s in steps} - served - trial_zones.get(i, set()):
            checks[i] = 'zone'
            if len(missing) == 1:
                zone_gaps.setdefault(next(iter(missing)), []).append(i)
        else:
            lane = lanes[i].name.removeprefix('e28-xdef-')
            try:
                plan = planner.candidate(i, lane)
                load_projection(frontend, plan)
            except (AssertionError, FileNotFoundError, KeyError, TypeError, ValueError):
                if i in routes:
                    raise
                checks[i] = 'definition_or_interaction'
                continue
            if i in routes:
                require(plan == routes[i] and planner.LANES[i] == lane, f'Changed reviewed steps {i}')
            rewards = doc(MSQ / 'quests' / f'{i}.json')['rewards']
            prizes = rewards['items'] + rewards['optionalItems']
            if any(r['count'] <= 0 or r['itemId'] not in items or
                   r.get('hq') and not items[r['itemId']] for r in prizes):
                checks[i] = 'item'
            else:
                checks[i] = 'match'
    return checks, zone_gaps, trial_zones, served, items


def duty_regression(banned):
    """Only static cross-checks. An offline result contract is not proof of admission."""
    front = read(PY / 'quest_trial.py')
    host = read(HOST / 'QuestTrial.cs')
    skip = re.search(r'_OFFLINE_DUTIES\s*=\s*frozenset\((\([0-9, ]+\))\)', front)
    require(skip and set(ast.literal_eval(skip[1])) == {65902, 65905} and
            'int(x) not in _OFFLINE_DUTIES' in front and {65902, 65905, 65620} <= banned,
            'Review offline duty exclusions on both sides')
    require(front.count('if qid==65620:') == 1 and host.count('if (id==65620 &&') == 1,
            'Review 65620 admission checks')
    ice = front.split('if qid==65620:', 1)[1].split('continue', 1)[0]
    selector = host.split('if (id==65620 &&', 1)[1].split('say(', 1)[0]
    require(re.findall(r"'result-contracts','(\d+)\.json'", ice) == ['79'] and
            re.findall(r'result-contracts/(\d+)\.json', selector) == ['79'] and
            'cfc-79.json' in ice and 'cfc-79.json' in selector, 'Review 65620 result contract')
    base = CLIENT / 'duties'
    contract = doc(base / 'result-contracts/79.json')
    duty = doc(base / 'cfc-79.json')['duty']
    steps = doc(Q / 'trial/65620.json')['steps']
    require((contract['cfc'], contract['quest'], contract['territory'], contract['clearSequence']) ==
            (79, 65620, 377, [4]) and contract['registered'] is False and
            (duty['cfc'], duty['unlock']['msqQuest']['id'], duty['territoryType']) == (79, 65620, 377) and
            [(s['seq'], s.get('dutyClearCfcId'), s.get('arrivalTerritory')) for s in steps
             if s['type'] == 'instance-entry'] == [(4, 79, None), (5, None, 155)] and
            [(o['seq'], o['territories'], o['acceptsClear']) for o in contract['objectives']] ==
            [(4, [377], True), (5, [155], False)], 'Review 65620 clear and return')


def check_selections(front):
    """Use an isolated module's synthetic configuration only, never update os.environ."""
    base = dict(OF_SCENES_NEW='1', OF_E27_EXPANSION_NPCS='1', OF_QUEST_VARS='1',
                OF_QUEST_ITEM_RECEIPTS='1', OF_QUEST_ALLOW_HANDOVER='1', OF_QUEST_EMOTE='1',
                OF_EXPANSION_QUEST_TRIAL='67122,67129')
    tests = [
        ({}, (67122, 67129)),
        (dict(OF_EXPANSION_QUEST_TRIAL=''), ()),
        (dict(OF_EXPANSION_QUEST_TRIAL='67129,67129'), ()),
        (dict(OF_EXPANSION_QUEST_TRIAL='67122,67120'), ()),
        (dict(OF_EXPANSION_QUEST_TRIAL='67122'), (67122,)),
        (dict(OF_EXPANSION_QUEST_TRIAL='67129'), (67129,)),
        (dict(OF_SCENES_NEW='0'), ()),
        (dict(OF_E27_EXPANSION_NPCS='0'), ()),
        (dict(OF_QUEST_VARS='0'), ()),
        (dict(OF_QUEST_ITEM_RECEIPTS='0'), (67129,)),
        (dict(OF_QUEST_ALLOW_HANDOVER='0'), (67129,)),
        (dict(OF_QUEST_VARS_SEED='off'), (67129,)),
        (dict(OF_QUEST_EMOTE='0'), (67122,)),
        (dict(OF_QUEST_VARS_COMPLETE='first'), (67122,)),
        (dict(OF_EXPANSION_QUEST_TRIAL='67125,67122,67129', OF_QUEST_VARS='0'), (67125,)),
    ]
    trial = dict(OF_EXPANSION_QUEST_TRIAL='67121,67128', OF_HW_SUPPLY_397='1', OF_HW_PATROL_401='1',
                 OF_QUEST_EOBJ='1', OF_QUEST_EOBJ_SPAWN='1', OF_QUEST_EVENT_ENEMIES='1')
    # Exercise the front-end selection logic independently of the server's verified placement gate.
    tests += [(trial | changes, expected) for changes, expected in [
        ({}, (67121, 67128)),
        (dict(OF_EXPANSION_QUEST_TRIAL=''), ()),
        (dict(OF_EXPANSION_QUEST_TRIAL='67121'), (67121,)),
        (dict(OF_EXPANSION_QUEST_TRIAL='67128'), (67128,)),
        (dict(OF_EXPANSION_QUEST_TRIAL='67121,67128,67128'), ()),
        (dict(OF_EXPANSION_QUEST_TRIAL='67121,67120'), ()),
        (dict(OF_SCENES_NEW='0'), ()),
        (dict(OF_E27_EXPANSION_NPCS='0'), ()),
        (dict(OF_QUEST_VARS='0'), ()),
        (dict(OF_QUEST_ITEM_RECEIPTS='0'), (67128,)),
        (dict(OF_QUEST_ALLOW_HANDOVER='0'), (67128,)),
        (dict(OF_QUEST_VARS_SEED='off'), (67128,)),
        (dict(OF_HW_SUPPLY_397='0'), (67128,)),
        (dict(OF_HW_PATROL_401='0'), (67121,)),
        (dict(OF_QUEST_EOBJ='0'), (67121,)),
        (dict(OF_QUEST_EOBJ_SPAWN='0'), (67121,)),
        (dict(OF_QUEST_EVENT_ENEMIES='0'), (67121,)),
        (dict(OF_QUEST_VARS_COMPLETE='first'), (67121,)),
        (dict(OF_EXPANSION_QUEST_TRIAL='67121,67122,67127,67128,67129'), (67121, 67122, 67127, 67128, 67129)),
        (dict(OF_EXPANSION_QUEST_TRIAL='67121,67122,67127,67128,67129',
              OF_HW_SUPPLY_397='0', OF_HW_PATROL_401='0'), (67122, 67127, 67129)),
    ]]
    for changes, expected in tests:
        require(selected_ids(front, base | changes) == expected, f'Interaction selection drift {changes}')
    all_on = trial_settings(front)
    without_proof = tuple(q for q in front.ALLOWED if q not in (69546, 69550))
    trial = dict(OF_SCENES_NEW='1', OF_EXPANSION_QUEST_TRIAL='69546,69549,69550')
    proof = trial | dict(OF_EXPANSION_SCENE_PROOF='1')
    extra = [
        (trial_settings(front, proof=False), without_proof),
        (all_on, front.ALLOWED),
        (all_on | dict(OF_EXPANSION_SCENE_PROOF='0'), without_proof),
        (trial, (69549,)),
        (trial | dict(OF_EXPANSION_SCENE_PROOF='true'), (69549,)),
        (proof, (69546, 69549, 69550)),
        (proof | dict(OF_SCENES_NEW='0'), ()),
        (proof | dict(OF_EXPANSION_QUEST_TRIAL=''), ()),
        (proof | dict(OF_EXPANSION_QUEST_TRIAL='69546,69546'), ()),
        (proof | dict(OF_EXPANSION_QUEST_TRIAL='69546,69545'), ()),
    ]
    for q in (69546, 69550):
        extra += [(trial | dict(OF_EXPANSION_QUEST_TRIAL=str(q)), ()),
                  (proof | dict(OF_EXPANSION_QUEST_TRIAL=str(q)), (q,))]
    for settings, expected in extra:
        require(selected_ids(front, settings) == expected, f'5.x selection drift {settings}')
    return len(tests) + len(extra)


def interaction_rules():
    runs = ROOT / 'src/Reimagined.Runs'
    definition = read(runs / 'ExpansionQuestTrials.cs')
    rules = read(runs / 'ExpansionInteractions.cs')
    gates = read(runs / 'ClientQuests.cs')
    variables = read(runs / 'QuestVars.cs')
    coordinator = read(HOST / 'ExpansionQuestBridge.cs')
    require('Require(ExpansionInteractions.Configured(id)' in definition and
            'Require(ExpansionInteractions.Ready(def)' in definition and
            'QuestVars.On && On("OF_SCENES_NEW") && On("OF_E27_EXPANSION_NPCS")' in rules and
            '67122 => QuestVars.SeedOn && On("OF_QUEST_ITEM_RECEIPTS") && On(TradeMulti.HandOverSwitch)' in rules and
            '67129 => QuestVars.CompleteAll && On("OF_QUEST_EMOTE")' in rules and
            'HandOverSwitch = "OF_QUEST_ALLOW_HANDOVER"' in read(runs / 'QuestTradeMulti.cs') and
            all(t in variables for t in ('Switch = "OF_QUEST_VARS"', 'CompleteSwitch = "OF_QUEST_VARS_COMPLETE"',
                                          'SeedSwitch = "OF_QUEST_VARS_SEED"', 'GetEnvironmentVariable(SeedSwitch) != "off"',
                                          'GetEnvironmentVariable(CompleteSwitch) != "first"')), 'Review interaction settings')
    require('q.Id==67129 && capability=="emote"' in gates and 'q.Id==67122 && capability=="hand-over"' in gates and
            '!ExpansionInteractions.CanReport(q,p,npc)' in gates and 'p.ExpansionReceipt' in rules and
            'QuestHost.ReadEventItem(m) is not { Seq:1, Item:2001573, Quantity:1 }' in coordinator and
            'EmoteTarget(' in coordinator and 's.Seq==1 && s.Op=="emote"' in coordinator and
            's.Territory==territory' in coordinator and 's.Instance' in coordinator and
            'ExpansionEmote = ' in read(HOST / 'Program.cs') and
            '67129 in expansion_quests.ids()' in read(PY / 'event_flow.py') and
            'routes.emote_target(' in read(PY / 'station_flow.py'), 'Review the scoped interaction handlers')


def field_rules():
    runs = ROOT / 'src/Reimagined.Runs'
    definition = read(runs / 'ExpansionQuestTrials.cs')
    rules = read(runs / 'ExpansionFieldObjectives.cs')
    gates = read(runs / 'ClientQuests.cs')
    require('requested.Contains(67121) && !supplyReady' in definition and
            'requested.Remove(67121)' in definition and
            'Require(ExpansionField.Configured(id)' in definition and
            'Require(ExpansionField.Ready(def)' in definition and
            'Require(ExpansionField.CheckPatrol(' in definition and
            'Require(ExpansionField.IsSite(' in definition, 'Review field admission checks')
    compact = ' '.join(rules.split())
    require('QuestVars.On && On("OF_SCENES_NEW") && On("OF_E27_EXPANSION_NPCS")' in compact and
            'Supply => On("OF_HW_SUPPLY_397") && QuestVars.SeedOn && On("OF_QUEST_ITEM_RECEIPTS") && On(TradeMulti.HandOverSwitch)' in compact and
            'Patrol => On("OF_HW_PATROL_401") && QuestVars.CompleteAll && On("OF_QUEST_EOBJ") && On("OF_QUEST_EOBJ_SPAWN") && On("OF_QUEST_EVENT_ENEMIES")' in compact,
            'Review conditional field switches')
    require('q.Id is 67121 or 67128 && q.Capabilities.Contains(capability) ? ExpansionField.Ready(q)' in gates and
            'if (qid is 67121 or 67128) continue;' in gates and
            '!ExpansionField.CanReport(q,p,npc)' in gates and
            'v.Deaths.Contains(receipt' in rules and
            'ExpansionField.Record(' in rules and 'ExpansionField.Trigger(' in rules and
            'out.difference_update(expansion_quests.fields.CLOSED' in read(PY / 'event_flow.py'),
            'Review scoped field operations')
    program = read(HOST / 'Program.cs')
    dispatch = read(HOST / 'ExpansionQuestBridge.cs')
    link = read(HOST / 'ExpansionFieldBridge.cs')
    quest = read(HOST / 'QuestHost.cs')
    require('a.SpawnDataset && ExpansionQuestTrials.RequestsSupply(' in program and
            'FieldWorlds.ReviewedSupplyDataset(' in program and 'sites.Count==14' in program and
            'ExpansionFieldBridge.Credit(' in program and 'FieldWorlds.IsConfirmedSupplyDeath(' in link and
            'FieldWorlds.TryTakeExpansionDeath(' in link and 'quest!=67128' in link and
            'runs.ExpansionDefeat(' in quest and 'runs.ExpansionPatrolSite(' in quest and
            'runs.ExpansionSupplyReport(' in quest and 'QuestHost.ReadSupplyParcel(' in dispatch and
            'id==67128 && op=="interact"' in dispatch, 'Review host field route links')


def validate_field(route, projected, dispatch, complete):
    q = route['questId']
    supply = q == 67121
    prev, zone, caps, closed = (
        (67120, 397, ['event-enemies', 'hand-over'], ['event-enemies']) if supply else
        (67127, 401, ['eobj-interact', 'event-enemies'], ['eobj-interact', 'event-enemies']))
    require(projected['requirements']['categoryId'] == 142 and projected['level'] == 50 and
            projected['requirements']['previous'] == route['previous'] == [prev] and
            projected['capabilities'] == route['capabilities'] == caps and
            projected['closedCapabilities'] == closed and projected['trial'].get('field') is True and
            (q in complete) == supply and projected['definition']['complete'] is supply and
            [(s['seq'], s['type']) for s in projected['steps']] ==
            [(0, 'accept'), (1, 'talk'), (2, 'kill'), (255, 'report')], f'Changed field projection {q}')
    sites = route['steps']
    require({s['territory'] for s in sites} == {zone} and
            [(s['seq'], s['op']) for s in sites] == [(0, 'accept'), (1, 'talk')] +
            ([(2, 'field-kill')] if supply else [(2, 'interact-eobj')] * 3) + [(255, 'complete')] and
            [s['sequence'] for s in dispatch['interactions'] if s['completesStep']] == [0, 1, 255] and
            [s['scenes'] for s in sites] == ([[0, 1], [2], [], [5, 6]] if supply else [[0, 1], [2], [5], [11], [17], [19]]),
            f'Changed field operation or scene order {q}')
    if supply:
        kills = sites[2]
        require((kills['base'], kills['nameId'], kills['item'], kills['quantity']) == (4803, 3471, 2001572, 3)
                and 'instance' not in kills and 'npc' not in kills, 'Supply count or placement changed')
        return
    # This XDEF remains incomplete. Check its local supplement without promoting the original source.
    gaps = Counter(s['kind'] for s in projected['definition']['open'])
    require(gaps == {'eobj-not-placed': 2, 'kill-name-open': 3}, 'Patrol XDEF gaps changed')
    supplement = rows(doc(HERE.parent / 'expansion-sites/sites.json')['quests'], 'quest')[q]
    actual = [(s['object'], s['instance'], s['scene'], len(s['enemies'])) for s in supplement['sites']]
    require(supplement['seq'] == 2 and supplement['territory'] == 401 and
            actual == [(2005409, 5857517, 5, 2), (2005410, 5857520, 11, 2), (2005411, 5857522, 17, 0)] and
            [a[:3] for a in actual] == [(s['eobj'], s['instance'], s['scenes'][0]) for s in sites[2:-1]],
            'Patrol placement groups changed')


def interaction_screen(routes, lanes, simple, complete, scenes, banned, available, served, items):
    """Check the four scoped non-dialogue objectives independently of the conversation sieve."""
    reviewed_ids = {67122, 67129}
    field_ids = {67121, 67128}
    special = reviewed_ids | field_ids
    require(special <= (routes.keys() & scenes) and (special - complete) == {67128} and
            not special & (simple | banned) and not {67120, 67126} & available and
            {67121, 67127, 67128} <= available, 'Review interactive candidates or prerequisites')
    require((set(routes) - special) <= simple, 'Unexpected reviewed capability')
    interaction_rules()
    field_rules()
    planner = read_module(EXP / 'verify_plans.py')
    front = read_module(PY / 'expansion_quests.py')
    require(front._manifest() == routes and set(planner.SITES) == reviewed_ids and
            set(planner.FIELD_NPCS) == set(front.fields.SOURCES) == field_ids, 'Reviewed action scope changed')
    selection_tests = check_selections(front)
    for i, prev, zone, operation, step_type, targets in (
        (67122, 67121, 397, 'hand-over', 'deliver-item', [(1011903, 5789834)]),
        (67129, 67128, 401, 'emote', 'use-emote', [(1013498, 5885258), (1012359, 5857497), (1012360, 5857501)]),
    ):
        route = routes[i]
        lane = lanes[i].name.removeprefix('e28-xdef-')
        require(planner.LANES[i] == lane and route == planner.candidate(i, lane), f'Changed action plan {i}')
        projected, dispatch = front._load(route)
        require(projected['requirements']['categoryId'] == 142 and projected['level'] == 50 and
                projected['requirements']['previous'] == route['previous'] == [prev] and
                projected['capabilities'] == route['capabilities'] == [operation] and
                (projected.get('closedCapabilities') or []) == (['emote'] if i == 67129 else []) and
                [(s['seq'], s['type']) for s in projected['steps']] == [(0, 'accept'), (1, step_type), (255, 'report')],
                f'Projected journal changed {i}')
        sites = route['steps']
        require(zone in served and {s['territory'] for s in sites} == {zone} and
                [(s['seq'], s['op']) for s in sites] == [(0, 'accept')] + [(1, operation)] * len(targets) + [(255, 'complete')] and
                [(s['npc'], s['instance']) for s in sites[1:-1]] == targets and
                [s['scenes'] for s in sites] == ([[0, 1], [2, 3], [5]] if i == 67122 else [[0, 1], [], [], [], [13]]) and
                [s['sequence'] for s in dispatch['interactions'] if s['completesStep']] ==
                ([0, 1, 255] if i == 67122 else [0, 255]), f'Action sites or scene order changed {i}')
        rewards = doc(MSQ / 'quests' / f'{i}.json')['rewards']
        choices = rewards['optionalItems']
        require(len(choices) == 5 and [r['itemId'] for r in choices] == route['optionalItems'] and
                all(r['count'] > 0 and r['itemId'] in items and (not r.get('hq') or items[r['itemId']])
                    for r in rewards['items'] + choices), f'Review action rewards {i}')
    for i in sorted(field_ids):
        route = routes[i]
        lane = lanes[i].name.removeprefix('e28-xdef-')
        require(planner.LANES[i] == lane and route == planner.candidate(i, lane) and
                all(s['territory'] in served for s in route['steps']), f'Changed field plan {i}')
        projected, dispatch = front._load(route)
        validate_field(route, projected, dispatch, complete)
        rewards = doc(MSQ / 'quests' / f'{i}.json')['rewards']
        choices = rewards['optionalItems']
        require(len(choices) == 4 and [r['itemId'] for r in choices] == route['optionalItems'] and
                all(r['count'] > 0 and r['itemId'] in items and (not r.get('hq') or items[r['itemId']])
                    for r in rewards['items'] + choices), f'Review field rewards {i}')
    return reviewed_ids, field_ids, selection_tests, scene_counts(front, routes, available)


# Cross-check the actual resolver against the MSQ ordering and the per-stage
# switches. These are milestones, not alternate sources for the quest data.
# Direct trials added since the immutable counts.json baseline. The other
# finale quests already had a source, even before they had a named profile.
ESCORT = 66726
ARR_ADDITIONS = {70057, 69421, ESCORT}
CROWN_SWITCHES = dict(OF_DUTY_MOOGLE_TRIAL='1', OF_EXPANSION_TERRAIN='1',
                      OF_DUTY_WIRE='spawnid,acs-late,finder,finder-929')
CROWN_TAIL = dict(switch='OF_DUTY_MOOGLE_TRIAL', fromSequence=7, cfcId=66,
                  territoryId=1067, arrivalTerritory=152, reportSequence=255)
ARR_STAGES = (
    ('contest', 66347, ('QB59_CONTEST',)),
    ('banquet', 66392, ('DUTY_BRAY_TRIAL',)),
    ('titan', 66393, ('DUTY_TITAN_TRIAL',)),
    ('aftermath', 66414, ()),
    ('highlands', 66447, ()),
    ('vigil', 66488, ('DUTY_VIGIL_TRIAL', 'QB60', 'QB61')),
    ('return', 66499, ()),
    ('campfire', 66511, ('QB86',)),
    ('wind', 66516, ('DUTY_GARUDA_TRIAL', 'SPARK_REPORT')),
    ('breakout', 69407, ('QB62',)),
    ('council', 66058, ('QB63', 'QB64', 'QB65', 'WORKSHOP_TRIAL')),
    ('archon', 70057, ('QB5060',)),
    ('finale', 66711, ('DUTY_CASTRUM_TRIAL', 'DUTY_PRAETORIUM_TRIAL', 'DUTY_ULTIMA_TRIAL', 'QB5061')),
    ('dawn', 66725, ('DAWN', 'CHASE')),
    ('escort', ESCORT, ('MOOGLE_ESCORT',)),
)
EARLY_COMBAT = dict(OF_DUTY_HP_REFERENCE='1', OF_DUTY_HP_ESTIMATES='1', OF_MOB_SKILLS='1',
                    OF_FIELD_ACTION_RANGE='1', OF_DUTY_COMPANION_DODGE='1')
DUTY_CHECKS = {
    'sastasha': dict(EARLY_COMBAT, OF_DUTY_SASTASHA_GATE='1', OF_DUTY_EOBJ_HANDLER='coral',
                     OF_DUTY_ENTER_ARG='1', OF_SASTASHA_PRESENCE='1', OF_E27_LOOT_COFFERS='1',
                     OF_DUTY_WIRE='spawnid,acs-late,finder'),
    **{name: dict(EARLY_COMBAT, OF_CITY_FLIGHT='1', OF_CITY_FLIGHT_CONFIRM='1', OF_DUTY_CAST_TRIAL='1',
                  **({'OF_COPPERBELL_ARENA': '1'} if cfc == 3 else {}),
                  OF_DUTY_WIRE=f'spawnid,acs-late,finder,finder-929,finder-only-{cfc}')
       for name, cfc in (('tamtara', 2), ('copperbell', 3))}
}
THUNDER_CHECK = dict(OF_OPENING='1', OF_SCENES_NEW='1', OF_QUEST_INTRO='1', OF_QUEST_CUTSCENE_FLAGS='0',
                     OF_QUEST_SCENE_FLAGS='1', OF_QUEST_VARS='1', OF_QUEST_ALLOW_HANDOVER='1',
                     OF_QB_PROMPT='1', OF_QUEST_BATTLE='instance', OF_DUTY='1', OF_DUTY_COMBAT='1',
                     OF_DUTY_WIRE='spawnid,acs-late,finder,finder-929,finder-only-77',
                     OF_QUEST_TRIAL='69421', OF_QUEST_LOCK_INTERIM='0', OF_DUTY_THUNDER_TRIAL='1',
                     OF_QUEST_RANGE='1', OF_QUEST_RANGE_FALLBACK='1', OF_EXPANSION_TERRAIN='1')
THUNDER_PROFILES = {'thunder-check': THUNDER_CHECK,
                    'thunder-phases-check': THUNDER_CHECK | {'OF_THUNDER_PHASES': '1'}}


def late_arr_contract(chain):
    """Verify static trial admission separately from the historical replay and default duty list."""
    front = read(PY / 'quest_trial.py')
    host = read(HOST / 'QuestTrial.cs')
    program = read(HOST / 'Program.cs')
    rules = read(ROOT / 'src/Reimagined.Runs/ClientQuests.cs')
    for q, gate in ((70057, 'archon'), (69409, 'castrum'), (70058, 'finale'), (69421, 'thunder')):
        require(f'(id!={q} || {gate}Trial)' in program, f'Review conditional host admission {q}')
    require('not archon_route(load(qid, root), root)' in front and '!QuestBattlePrompt.ArchonTrial' in host and
            'q.Id==70057 && !log.Completed.Overlaps([66236,66237,66238])' in rules and
            'q.Id==70057 && !log.Completed.Contains(66058)' in rules, 'Review Archon prerequisites')
    require('not thunder_route(q, root)' in front and '!QuestRules.ThunderTrial' in host and
            'QuestBattlePrompt.TrialSelected("69421")' in rules and 'PrepareThunder(project)' in program and
            'AttachThunderCombat(project)' in program, 'Review Thunder admission')
    require(all(key in front and key in host for key in ('OF_DUTY_CASTRUM_TRIAL', 'OF_DUTY_PRAETORIUM_TRIAL',
            'OF_DUTY_ULTIMA_TRIAL', 'OF_QB5061')), 'Review finale trial switches')
    for q, previous in ((70057, 66058), (69408, 66573), (69409, 69408), (70058, 69409),
                        (69410, 66711), (69421, 66984)):
        req = doc(Q / 'trial' / f'{q}.json')['requirements']
        require(req['previous'] == chain[q]['prev'] == [previous] and
                req['previousJoin'] == chain[q]['prevJoin'] == 'all', f'Review trial prerequisite {q}')
    ops = read(HOST / 'QuestHost.cs')
    receipts = read(ROOT / 'src/Reimagined.Runs/RunService.StationReceipts.cs')
    require(doc(Q / 'trial/69410.json')['trial']['switch'] == 'OF_CHASE' and
            "required=('OF_CHASE','OF_QUEST_RANGE','OF_QUEST_EVENT_ENEMIES','OF_SCENES_NEW','OF_QUEST_VARS')" in front and
            'if (id==69410 && (!RunService.ChaseEnabled' in host and
            'DawnEnabled => DawnRequested && RunService.ChaseEnabled' in rules and
            'IsDawnQuest(int id) => id is 69410 or 69411 or 69412 or 69413 or 66725' in rules and
            'Environment.GetEnvironmentVariable("OF_DAWN")=="1"' in rules and
            '"OF_CHASE","OF_SCENES_NEW","OF_QUEST_EVENT_ENEMIES"' in receipts and
            'QuestRules.IsDawnQuest(q) && QuestRules.DawnRequested && name!="abandon" && !DawnSite(q,name,m)' in ops,
            'Review Dawn trial admission')
    require('(69412,"hand-over",156,255,1006530,4264514,4)' in ops and
            '(69412,"complete",156,255,1006530,4264514,5)' in ops and
            '(69412,255,1006530,2002997)' in rules, 'Review Dawn handover')
    bridge = read(PY / 'bridge_front.py')
    require("if env.get('OF_THUNDER_PHASES') == '1':" in bridge and
            'need[2989] = (418, None)' in bridge, 'Review Thunder phase model gate')
    contract = doc(CLIENT / 'duties/result-contracts/77.json')
    require((contract['cfc'], contract['quest'], contract['territory'], contract['partySize'],
             contract['clearSequence']) == (77, 69421, 374, 8, [5]) and contract['registered'] is False and
            [(o['seq'], o['territories'], o['acceptsClear']) for o in contract['objectives']] ==
            [(5, [374], True), (6, [152], False)], 'Review Thunder clear and return')


def route_stages(chain, default):
    # The two branches split after 66522 and must BOTH finish before 66540.
    ordered = [qid for qid, row in chain.items() if 144 <= row['order'] <= 224]
    ordered.sort(key=lambda q: chain[q]['order'])
    require([chain[q]['order'] for q in ordered] == list(range(144, 225)) and
            ordered[0] == 66347 and 66347 in default and
            ordered[-13:] == [66058, 70057, 66573, 69408, 69409, 70058, 66711,
                              69410, 69411, 69412, 69413, 66725, ESCORT] and
            default.intersection(ordered[-12:]) == {66573, 66711, 69411, 69412, 69413, 66725} and
            66727 in default and chain[66727]['prev'] == [ESCORT],
            'Review ARR continuation order')
    previous = 66346
    for q in ordered:
        parents = {66538: [66522], 66540: [66537, 69407]}.get(q, [previous])
        require(chain[q]['prev'] == parents and chain[q]['prevJoin'] == 'all',
                f'Review ARR prerequisite {q}')
        previous = q
    return ordered


def check_arr_overlays(overlays, cities, known, ordered, default):
    stages = {f'{city}-{phase}' for city in cities for phase, _, _ in ARR_STAGES}
    stages.update(city + '-crown' for city in cities)
    probes = {f'{city}-{duty}-check' for city in cities for duty in DUTY_CHECKS}
    require(set(overlays) == set(known) | stages | probes | THUNDER_PROFILES.keys() and
            len(overlays) == len(known) + len(stages) + len(probes) + len(THUNDER_PROFILES), 'Review named selections')
    for name, expected in THUNDER_PROFILES.items():
        require(overlays[name] == expected, f'Review independent {name}')
    controlled = {'OF_' + key for _, _, keys in ARR_STAGES for key in keys}
    controlled.update(('OF_DUTY_THUNDER_TRIAL', 'OF_THUNDER_PHASES', 'OF_DUTY_MOOGLE_TRIAL'))
    controlled.update(set().union(*DUTY_CHECKS.values()) - {'OF_DUTY_WIRE'})
    for name in known:
        require(not (overlays[name].keys() & controlled), f'Named switch leaked into {name}')
    for city in cities:
        for duty, changes in DUTY_CHECKS.items():
            base = f'{city}-{duty}'
            require(overlays[base + '-check'] == overlays[base] | changes,
                    f'Review observation profile {base}')
        expected = overlays[city + '-coast'].copy()
        begin = 0
        for phase, through, switches in ARR_STAGES:
            require(through in ordered[begin:], f'Review ARR milestone {phase}')
            end = ordered.index(through) + 1
            for q in ordered[begin:end]:
                if q not in default:
                    expected['OF_QUEST_TRIAL'] += f',{q}'
            expected.update({'OF_' + key: '1' for key in switches})
            name = f'{city}-{phase}'
            require(overlays[name] == expected, f'Review named profile {name}')
            begin = end
        require(overlays[city + '-crown'] == expected | CROWN_SWITCHES, f'Review named profile {city}-crown')
    return sorted(probes)


def escort_profiles(profiles, trial, default, chain, aliases):
    """Reuse the pinned 98-selector snapshot and validate the three opt-in tails."""
    old = doc(HERE / 'current.json')['named_arr']
    cities = profiles.continuation.CITIES
    extras = {city + '-crown' for city in cities}
    if extras <= old['trial_counts'].keys():
        # Recover the unchanged fields after a refresh. Validate the entire
        # old snapshot before relying on it, including every trial count.
        for city in cities:
            old['city_id_closure'][city].pop('crown')
            del old['trial_counts'][city + '-crown']
        old['count'] -= len(extras)
    require(pin(old) == 'd09cac08eb63e7faea72a9e00eb4e0a41624cfa63141059baa9ca14850b5af2e' and
            set(profiles.PROFILES) == old['trial_counts'].keys() | extras and
            len(profiles.PROFILES) == len(set(profiles.PROFILES)), 'Review prior ARR profile snapshot')
    require(route_stages(chain, default) + [66727] == old['shared_gain'] and
            ESCORT in trial and ESCORT in old['named_trial_ids'], 'Review escort source')
    for city in cities:
        base, name = city + '-escort', city + '-crown'
        dawn = profiles.resolve({profiles.SELECTOR: city + '-dawn'})
        escort = profiles.resolve({profiles.SELECTOR: base})
        stage = profiles.resolve({profiles.SELECTOR: name})
        require(escort == dawn | dict(OF_MOOGLE_ESCORT='1', OF_QUEST_TRIAL=dawn['OF_QUEST_TRIAL'] + ',66726') and
                'OF_MOOGLE_ESCORT' not in dawn and 'OF_DUTY_MOOGLE_TRIAL' not in escort and
                stage == escort | CROWN_SWITCHES and stage['OF_QUEST_LOCK_INTERIM'] == '0', f'Review named profile {name}')
        selected = list(map(int, stage['OF_QUEST_TRIAL'].split(',')))
        require(len(set(selected)) == len(selected) == old['trial_counts'][base] and set(selected) <= trial and
                set(selected) <= set(old['named_trial_ids']), f'Review escort trials {city}')
        actual = possible(default | set(selected), chain, aliases)
        require({ESCORT, 66727} <= actual and len(actual) == old['city_id_closure'][city]['escort'],
                f'Review escort prerequisites {city}')
        old['city_id_closure'][city]['crown'] = len(actual)
        old['trial_counts'][name] = len(selected)
    old['trial_counts'] = dict(sorted(old['trial_counts'].items()))
    old['count'] += len(extras)
    return old


def joint_profiles(trial, presets, continuation, default, chain, aliases, *, reuse=False):
    """Resolve the current dispatcher with synthetic switches, never a real shell or character."""
    profiles = read_module(PY / 'content_profiles.py')
    stages = profiles.continuation
    require(Path(stages.__file__).resolve() == HERE.parent / 'arr-continuation/continuation.py' and
            Path(profiles.local_services.__file__).resolve() == PY / 'local_services.py' and
            Path(profiles.arr_profile.__file__).resolve() == PY / 'arr_profile.py', 'Unexpected profile source')
    known = profiles.arr_profile.PROFILES + stages.PROFILES
    require(tuple(stages.CITIES) == ('uldah', 'gridania', 'limsa') and
            len(profiles.PROFILES) == len(set(profiles.PROFILES)), 'Review profile names')
    if reuse:
        return escort_profiles(profiles, trial, default, chain, aliases)
    overlays = {name: profiles.resolve({profiles.SELECTOR: name}) for name in profiles.PROFILES}
    ordered = route_stages(chain, default)
    probes = check_arr_overlays(overlays, stages.CITIES, known, ordered, default)
    plans = {}
    for name, overlay in overlays.items():
        selected = tuple(map(int, overlay['OF_QUEST_TRIAL'].split(',')))
        require(len(set(selected)) == len(selected) and set(selected) <= trial and
                overlay.get('OF_QUEST_LOCK_INTERIM') == '0', f'Review named profile {name}')
        plans[name] = set(selected)
    require(set().union(*(plans[n] for n in known)) == presets | continuation, 'Legacy preset union drift')
    require([q for q, _ in profiles.BANQUET] == ordered[1:17] and
            all((origin == 'base') == (q in default) for q, origin in profiles.BANQUET),
            'Review banquet sources')
    extra = set(ordered) - default
    require(not extra & (presets | continuation) and extra <= trial, 'Repeated or unavailable ARR trial')
    union = set().union(*plans.values())
    require(69421 not in presets | continuation | extra and union == presets | continuation | extra | {69421},
            'Review independent ARR selection')
    by_city = {}
    for city in stages.CITIES:
        prior = possible((default | plans[city + '-coast']) - {66347}, chain, aliases)
        require(66346 in prior and not prior.intersection(ordered), f'Coast prerequisites {city}')
        counts = {'coast': len(prior)}
        for phase, through, _ in ARR_STAGES:
            actual = possible(default | plans[f'{city}-{phase}'], chain, aliases)
            # The following base quests do not wait for the next profile.
            end = {'vigil': 66491, 'archon': 66573}.get(phase, through)
            extra_base = {66727} if phase == 'escort' else set()
            require(actual == prior | set(ordered[:ordered.index(end) + 1]) | extra_base,
                    f'Profile reachability drift {city}-{phase}')
            counts[phase] = len(actual)
        counts['crown'] = counts['escort']
        by_city[city] = counts
    return dict(count=len(plans), named_trial_ids=sorted(union),
                independent_profiles={name: dict(quest=69421, previous=66984, cfc=77,
                                                 phase_flag='OF_THUNDER_PHASES' in overlays[name])
                                      for name in THUNDER_PROFILES},
                city_id_closure=by_city, shared_gain=ordered + [66727], extensions=sorted(extra),
                banquet_steps=len(profiles.BANQUET), through=ordered[-1], observation_profiles=probes,
                trial_counts={k: len(plans[k]) for k in sorted(plans)})


def compiled_contract():
    """The manifest, map descriptors and loader gates must describe the same opt-in."""
    runs = ROOT / 'src/Reimagined.Runs'
    server = ROOT / 'src/Reimagined.Server'
    source = read(runs / 'ExpansionQuestTrials.cs')
    loader = read(runs / 'ExpansionQuestTrials.Compiled.cs')
    terrain = read(server / 'Territories.Expansion.cs')
    bridge = read(HOST / 'ExpansionQuestBridge.cs')
    manifest = Q / 'expansion-routes.json'
    maps = HERE.parent / 'terrain-runtime/packs.json'
    digest = signature(manifest)
    require(digest == constant(PY / 'compiled_routes.py', 'MANIFEST_SHA256') and
            f'CompiledDigest = "{digest}"' in loader and 'Verify(CompiledDigest, raw)' in loader,
            'Compiled manifest seal changed')
    require(f'ExpansionHash = "{signature(maps)}"' in terrain and 'catalog.LoadExpansionMaps()' in
            read(server / 'Territories.cs') and 'hash.Equals(ExpansionHash,' in terrain and
            'Environment.GetEnvironmentVariable("OF_EXPANSION_TERRAIN")!="1"' in terrain and
            'if (map.Kind=="instance") instanceCandidates.Add(id,' in terrain,
            'Review territory index or activation')
    require('newScenes && CompiledEnabled' in source and 'result.AttachCompiled(' in source and
            'Require(served(site.Territory)' in source and 'CompiledRoute = compiled' in source and
            'NeedsSceneReview(plan) && !SceneProofEnabled' in loader and
            'RequiresSceneProof = compiled && NeedsSceneReview(plan)' in source and
            'plan.GetProperty("terminalFadeSites").GetArrayLength() != 0 || '
            'plan.GetProperty("requiresSceneProof").GetBoolean()' in ' '.join(loader.split()) and
            'route.Compiled && (!ExpansionQuestTrials.CompiledEnabled' in bridge and
            'route.RequiresSceneProof) && !ExpansionQuestTrials.SceneProofEnabled' in bridge and
            all(f'Environment.GetEnvironmentVariable("{gate}") == "1"' in loader for gate in
                ('OF_EXPANSION_ROUTES', 'OF_EXPANSION_TERRAIN', 'OF_E27_EXPANSION_NPCS')),
            'Review compiled host guards')
    return manifest, maps


def terminal_sites(route):
    """Reconstruct the final screen transition of each interaction from its ordered script."""
    q = route['questId']
    source = doc(DATA / 'story/scenes' / f'{q}.json')
    scenes = {s['scene']: s['steps'] for s in source['scenes']}
    require(source['questId'] == q and len(scenes) == len(source['scenes']), f'Check scene numbers {q}')
    exits = []
    for site in route['steps']:
        # A later scene in the same interaction can restore an earlier fade.
        last = None
        for scene in site['scenes']:
            for call in scenes[scene]:
                if call['method'] in ('FadeIn', 'FadeOut'):
                    require(not call.get('condition') and type(call['i']) is int, f'Check conditional fade {q}')
                    last = (scene, call)
        if last and last[1]['method'] == 'FadeOut':
            scene, call = last
            exits.append(dict(seq=site['seq'], scene=scene, i=call['i']))
    declared = route.get('terminalFadeSites')
    require(isinstance(declared, list) and declared == exits and
            all(type(value) is int for row in declared for value in row.values()),
            f'Terminal fade mismatch {q}')
    return exits


def compiled_settings(front, plans, *, reuse=False):
    """Assert opt-in combinations with the actual projector and fresh synthetic settings."""
    from types import SimpleNamespace
    from unittest.mock import patch
    compiled = read_module(PY / 'compiled_routes.py')
    gates = ('OF_EXPANSION_ROUTES', 'OF_EXPANSION_TERRAIN', 'OF_SCENES_NEW', 'OF_E27_EXPANSION_NPCS')
    require(set(compiled.GATES) == set(gates), 'Review compiled front switches')
    switches = {k: '1' for k in gates}
    without = tuple(i for i, p in plans.items() if not p['requiresSceneProof'] and not p['terminalFadeSites'])
    legacy = tuple(i for i in front.ALLOWED if i not in front.proof.QUESTS)
    cases = [({}, ()), (switches, without), (switches | {front.proof.SWITCH: '1'}, tuple(plans)),
             (switches | trial_settings(front, proof=False), legacy + without),
             (switches | trial_settings(front), front.ALLOWED + tuple(plans))]
    cases += [(switches | {k: '0', front.proof.SWITCH: '1'}, ()) for k in gates]
    profiles = read_module(PY / 'content_profiles.py')
    named = {'chapters': legacy + without, 'chapters-scenes': front.ALLOWED + tuple(plans)}
    require(set(profiles.CHAPTER_PROFILES) == named.keys() | {'chapters-batch'}, 'Review profile names')
    for mode, expected in named.items():
        overlay = profiles.resolve({profiles.CONTENT: mode})
        require(all(overlay.get(k) == '1' for k in gates) and
                overlay.get(front.proof.SWITCH) == str(int(mode == 'chapters-scenes')),
                f'Check profile switches {mode}')
        cases.append((overlay, expected))
    if reuse:
        # Only the unchanged expansion selectors and their prior checks are
        # carried over. The new batch selector is checked independently.
        old = doc(HERE / 'current.json')['selection']
        old['profiles'].pop('chapters-batch', None)
        require(pin(old) == '73560a5c1bbf00f69e09c98f738a2f0539c570b94ced97bb23f8a506dabb0b46'
                and old['profiles'] == {k: list(v) for k, v in named.items()}, 'Review legacy chapter snapshot')
        return old
    with patch.dict(sys.modules, compiled_routes=compiled):
        for settings, expected in cases:
            with patch.object(compiled, 'os', SimpleNamespace(environ=settings)):
                require(selected_ids(front, settings) == expected and
                        {i for i, r in plans.items() if compiled.enabled(r)} == set(expected) & plans.keys(),
                        'Compiled selection drift')
        enabled = switches | {front.proof.SWITCH: '1'}
        config = SimpleNamespace(environ=enabled)
        with patch.object(compiled, 'os', config), patch.object(front, 'os', config):
            require(front._compiled() == plans, 'Compiled projection missing')
            for i, route in plans.items():
                quest, dispatch = front._load(route)
                require(quest['trial']['requires'] == compiled.SWITCH and
                        [r['seq'] for r in route['steps']] == [s['seq'] for s in quest['steps']],
                        f'Compiled trial registration {i}')
                for site, it in zip(route['steps'], dispatch['interactions'], strict=True):
                    require(it['sequence'] == site['seq'] and it['actor']['id'] == site['npc'] and
                            it['playPlan'] == site['playPlan'] and
                            [s['scene'] for s in it['scenes']] == site['scenes'] and
                            [s['scene'] for s in it['scenes'] if s['isCutscene']] == site['cutscenes'],
                            f'Compiled projection {i}/{site["seq"]}')
    return dict(checks=len(cases), without_proof=len(without), legacy_without_proof=len(legacy),
                combined_without_proof=len(legacy) + len(without), combined=len(front.ALLOWED) + len(plans),
                profiles={k: list(v) for k, v in named.items()})


def missing_frontier(chain, aliases, available, reachable):
    """Missing sources whose prerequisites are already met in this specific inventory."""
    frontier = set()
    for i in chain.keys() - available:
        previous = chain[i]['prev']
        gate = any if chain[i]['prevJoin'] == 'any' else all
        if not previous or gate(({p} | aliases.get(p, set())) & reachable for p in previous):
            frontier.add(i)
    return frontier


def pin(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def escort_boundary(quest):
    trial = quest['trial']
    steps = quest['steps']
    require(quest['questId'] == ESCORT and quest['requirements']['previous'] == [66725] and
            trial['switch'] == 'OF_QUEST_TRIAL + OF_MOOGLE_ESCORT' and trial['stopAt'] == 7 and
            trial['blocked'] == ['CFC 66', 'report', 'reward'] and
            [s['seq'] for s in steps] == [*range(9), 255] and
            not steps[7]['scenes'] and not steps[7]['interactions'] and
            all(not s.get('dutyClearCfcId') and not s.get('arrivalTerritory') for s in steps[:7]),
            'Review escort stop before CFC 66')
    duty, arrival, report = steps[7:]
    require(trial.get('continuation') == CROWN_TAIL and
            (duty.get('dutyClearCfcId'), duty.get('territoryId'), duty.get('instanceContentRow')) == (66, 1067, 20011) and
            arrival.get('arrivalTerritory') == 152 and report['type'] == 'report' and
            [(n['territoryId'], n['enpcBaseId'], n['levelRow']) for n in report['targetEnpc']] == [(153, 1007862, 4307834)] and
            all(len(step['scenes']) == 1 and isinstance(step['scenes'][0], dict) and
                step['scenes'][0].get('scene') == head and
                [(i['trigger'], i['headScene']) for i in step['interactions']] == [(trigger, head)]
                for step, trigger, head in ((arrival, 'duty-entry', 32), (report, 'talk', 35))) and
            report['scenes'][0]['reward'] and report['scenes'][0]['completed'], 'Review crown return and report')


def batch_stages(loaded, expected, chain):
    """Classify a report separately from a contiguous route through that report."""
    require(loaded.keys() == expected and ESCORT in loaded, 'Review batch membership')
    reserved = loaded[ESCORT]['steps']
    require([s['seq'] for s in reserved] == [*range(9), 255] and
            all(s['op'] == 'blocked' and s['block'] == 'reserved-escort' and not s['sites'] for s in reserved),
            'Review reserved escort collision')
    offers, reports, whole = set(), set(), set()
    first_block = Counter()
    stages = Counter()
    prefix = 0
    for q, route in loaded.items():
        steps = route['steps']
        require(route['id'] == q and route['order'] == chain[q]['order'] and
                route['previous'] == chain[q]['prev'] and chain[q]['prevJoin'] == 'all',
                f'Review batch prerequisites {q}')
        if q == ESCORT:
            continue
        require(len(steps) >= 2 and [s['seq'] for s in steps] == [*range(len(steps) - 1), 255] and
                all((s['op'] == 'blocked' and s['block'] and not s['sites']) or
                    (s['op'] in (('accept',) if s['seq'] == 0 else ('complete',) if s['seq'] == 255
                                 else ('talk', 'interact')) and not s['block'] and len(s['sites']) == 1)
                    for s in steps), f'Review batch sequence {q}')
        stages.update(s['op'] for s in steps)
        if steps[0]['op'] == 'accept':
            offers.add(q)
        if steps[-1]['op'] == 'complete':
            require(not route['rewards']['block'], f'Review blocked batch reward {q}')
            reports.add(q)
        for s in steps:
            if s['op'] == 'blocked':
                first_block[s['block']] += 1
                break
            prefix += 1
        else:
            whole.add(q)
    require(whole <= offers & reports and len(whole) + sum(first_block.values()) == len(expected) - 1,
            'Review batch stage partition')
    return offers, reports, whole, dict(
        operations=dict(sorted(stages.items())), contiguous_prefix_operations=prefix,
        first_block=dict(sorted(first_block.items())), all_stages_ids=sorted(whole))


def batch_sources(expected, chain):
    """Load the two pinned identities. Never read a live character or imply a server run."""
    from types import SimpleNamespace
    from unittest.mock import patch
    runtime = read_module(PY / 'msq_runtime.py')
    profiles = read_module(PY / 'content_profiles.py')
    base = profiles.resolve({profiles.CONTENT: 'chapters-scenes'})
    overlay = profiles.resolve({profiles.CONTENT: 'chapters-batch'})
    require(profiles.resolve({}) == {} and overlay == base | {'OF_MSQ_BATCH': '1'} and
            'OF_MSQ_BATCH' not in base and all(overlay.get(k) == '1' for k in runtime.GATES),
            'Review batch opt-in')
    runtime_dir = Q / 'msq-batch'
    require(runtime.DIRECTORY == runtime_dir and runtime.ESCORT == ESCORT and
            runtime_dir.resolve(strict=True) == runtime_dir, 'Unexpected batch path')
    loaded = runtime.load_manifest(runtime_dir)
    rows_ = set(loaded) - {ESCORT}
    offers, reports, whole, details = batch_stages(loaded, expected, chain)
    require(offers == rows_ and len(rows_) == 723 and len(loaded) == 724 and
            loaded[66897]['steps'][1]['block'] == 'instance-entry' and 66897 not in reports and
            loaded[66992]['steps'][1]['op'] == 'blocked' and 66992 in reports - whole,
            'Review batch offer coverage')
    membership = hashlib.sha256(','.join(map(str, loaded)).encode()).hexdigest()
    catalog = read(ROOT / 'src/Reimagined.Runs/MsqBatchCatalog.cs')
    require(f'IndexHash = "{runtime.INDEX_SHA256}"' in catalog and f'MembershipHash = "{membership}"' in catalog and
            'DedicatedEscort = 66726' in catalog and 'result.Count == 723' in catalog and
            'original.Find(id) is null' in catalog and
            all(f'GetEnvironmentVariable("{key}") == "1"' in catalog for key in runtime.GATES),
            'Review shared batch manifests and admission')
    # Exercise only the new in-memory projector against the already validated rows.
    plans = SimpleNamespace(scenes_new=True, quests={ESCORT: 'dedicated'})
    with patch.object(runtime, 'os', SimpleNamespace(environ=overlay)), \
            patch.object(runtime, 'load_manifest', lambda directory: loaded.copy()):
        require(set(runtime.apply(plans)) == rows_ and plans.quests[ESCORT] == 'dedicated' and
                plans.msq_runtime.routes.keys() == rows_ and runtime.apply(plans) == [],
                'Review batch projection or duplicate load')
    escort_boundary(doc(Q / 'trial/66726.json'))
    program, host = read(HOST / 'Program.cs'), read(HOST / 'QuestHost.cs')
    bridge = read(HOST / 'MsqBatchBridge.cs')
    rules = read(ROOT / 'src/Reimagined.Runs/ClientQuests.cs')
    service = read(ROOT / 'src/Reimagined.Runs/RunService.MsqBatch.cs')
    front, events = read(PY / 'quest_trial.py'), read(PY / 'event_flow.py')
    require('added.extend(msq_runtime.apply(plans, log))' in front and 'msq_runtime.reserved_ids()' in front and
            'if not moogle_route(q, root):' in front and "getattr(plans, 'msq_runtime', None)" in events and
            'if qid == 66726 and not _moogle_enabled(plans)' in events and
            'if moogle_trial_enabled():' in front and 'if not _moogle_tail(q, interactions)' in front and
            'seq in (7, 8, 255) and enabled is not None and enabled() and _moogle_enabled(flow.plans)' in events,
            'Review batch front dispatch and escort admission')
    require('MsqBatchCatalog.Attach(' in program and 'new MsqBatchBridge(' in program and
            'batch.Contains(q) => batch.Dispatch(' in host and 'return No("batch-stage-blocked")' in bridge and
            'action == "complete" && seq == 255' in service and 'return QuestCompleteCore(' in service and
            'action is not ("talk" or "interact")' in service and 'MsqBatchEligibility.Block(' in service and
            'return runs.ApplyMsqBatch(' in bridge and 'q==66726 => MoogleAction(' in host and
            'if (!QuestRules.MoogleTrial || MoogleDutyAt==null)' in host and
            'MoogleFieldCleared:true' in host and 'runs.MoogleClear(' in host and
            'runs.MoogleReturn(' in host and 'runs.MoogleReport(' in host and
            'MoogleDutyReady(q) && p.MoogleRoute && p.MoogleRegistration!=null' in rules and
            'MoogleRoute:true,MoogleReturned:true,MoogleInstance:>0' in rules and
            'MoogleRegistration:not null,PendingDutyReturn:null,Seq:255' in rules,
            'Review batch host dispatch and conditional crown handoff')
    details.update(index_sha256=runtime.INDEX_SHA256, membership_sha256=membership,
                   manifest_rows=len(loaded), reserved_escort=ESCORT, selected=len(rows_),
                   offer_actions=len(offers), report_actions=len(reports), all_stages=len(whole),
                   report_with_earlier_block=len(reports - whole), blocked_report=len(rows_ - reports),
                   host_acceptance=None, live_client=None)
    return rows_, reports, whole, details


def current_catalog(base, chain, aliases, lanes, groups, statuses, available, served, named, *, reuse=False):
    """Build a separate delta so an old release pin is never repurposed as a current count."""
    manifest, maps = compiled_contract()
    plans = rows(doc(manifest)['quests'], 'questId')
    zones = rows(doc(maps)['packs'], 'territoryId')
    compiled = set(plans)
    require(compiled and compiled <= statuses['xdef_only'], 'Duplicate or unknown compiled IDs')
    planner = read_module(EXP / 'verify_plans.py')
    indexed = rows(doc(HERE.parent / 'expansion-gaps/quests.json')['rows'])
    candidates = {q for q, row in indexed.items() if row['status'] == 'unregistered' and
                  row['route'] == 'shape-checked' and row['flags'] == ['zone']}
    proof, terminal = set(), {}
    for i, route in plans.items():
        folder = lanes[i]
        require(folder.name == route['lane'] and len(route['previous']) == 1 and
                route['previous'] == chain[i]['prev'] and type(route['requiresSceneProof']) is bool,
                f'Compiled prerequisite {i}')
        require(signature(folder / f'{i}.json', folder / 'scenes' / f'{i}.json', MSQ / 'quests' / f'{i}.json') ==
                route['sourceSha256'] and signature(DATA / 'story/scenes' / f'{i}.json') == route['storySceneSha256'],
                f'Compiled source drift {i}')
        checked = planner.candidate(i, folder.name.removeprefix('e28-xdef-'))
        for step, origin in zip(route['steps'], checked['steps'], strict=True):
            target = step['territory']
            require(target in served or (target in zones and zones[target]['kind'] != 'instance' and
                    step['instance'] in zones[target]['sites']), f'Compiled position {i}/{step["seq"]}')
            original = step.get('original', step)
            require(all(k in original and original[k] == v for k, v in origin.items()),
                    f'Changed compiled actor or step {i}/{step["seq"]}')
        require(route['requiresSceneProof'] == any('original' in step for step in route['steps']),
                f'Check compiled scene supplement {i}')
        if route['requiresSceneProof']:
            proof.add(i)
        if exits := terminal_sites(route):
            terminal[i] = exits
    scene_guard = proof | terminal.keys()
    both = proof & terminal.keys()
    front = read_module(PY / 'expansion_quests.py')
    selection = compiled_settings(front, plans, reuse=reuse)
    require(selection['without_proof'] == len(compiled - scene_guard), 'Check scene gate union')
    exit_ops = Counter('accept' if s['seq'] == 0 else 'report' if s['seq'] == 255 else 'talk'
                       for rows_ in terminal.values() for s in rows_)
    routes = [s for plan in plans.values() for s in plan['steps']]
    terrain = {s['territory'] for s in routes}
    require(ARR_ADDITIONS <= statuses['arr_no_source'], 'Unexpected ARR baseline overlap')
    before = available | compiled | (ARR_ADDITIONS - {ESCORT})
    batch, reports, whole, detail = batch_sources(chain.keys() - before, chain)
    chapter_ids = selection['profiles']['chapters-scenes'] + sorted(batch, key=lambda q: chain[q]['order'])
    require(len(chapter_ids) == len(set(chapter_ids)) and ESCORT not in chapter_ids,
            'Review combined chapter selection')
    selection['profiles']['chapters-batch'] = chapter_ids
    now = before | {ESCORT} | batch
    baseline = possible(available, chain, aliases)
    linked = possible(now, chain, aliases)
    require(len(available) == base['source_entries'] and len(baseline) == base['source_id_closure'],
            'Historical baseline drift')
    categories = dict(statuses, trial_source=statuses['trial_source'] | ARR_ADDITIONS,
                      host_deny=statuses['host_deny'] - batch,
                      arr_no_source=statuses['arr_no_source'] - ARR_ADDITIONS - batch,
                      compiled_standard=compiled-proof, compiled_proof=proof,
                      xdef_only=statuses['xdef_only'] - compiled - batch, batch=batch)
    require(set.union(*categories.values()) == chain.keys() and
            sum(map(len, categories.values())) == len(chain), 'Current categories must form a partition')

    require(len(before) == 311 and now == linked == chain.keys() and statuses['host_deny'] <= batch,
            'Review legacy exclusions or total MSQ source coverage')
    # Include edge reachability for comparison, then remove known incomplete
    # routes before propagating prerequisites. Old sources are an upper bound.
    eligible = before | {ESCORT} | whole
    optimistic = possible(eligible, chain, aliases)
    frontier = missing_frontier(chain, aliases, eligible, optimistic)
    require({66725, ESCORT, 66727} <= optimistic and not optimistic & {66984, 69421} and frontier == {66897},
            'Review crown completion boundary')
    menu = categories['default'] | set(named['named_trial_ids'])
    menu_linked = possible(menu, chain, aliases)
    menu_frontier = missing_frontier(chain, aliases, menu, menu_linked)
    unnamed = categories['trial_source'] - menu
    all_named = menu | batch | compiled | categories['expansion_trial']
    named_linked = possible(all_named, chain, aliases)
    require(unnamed <= groups['2.x'] and now - all_named == unnamed and
            menu_frontier == {66728} and menu_frontier <= unnamed and
            menu_linked == named_linked < optimistic and ESCORT in menu_linked,
            'Review ARR menu gap and completion boundary')

    def counts(ids):
        return {'total': len(ids), **{k: len(v & ids) for k, v in categories.items()},
                'terminal_fade_routes': len(terminal.keys() & ids),
                'terminal_fade_sites': sum(len(terminal[q]) for q in terminal.keys() & ids),
                'proof_and_fade': len(both & ids), 'compiled_scene_gate': len(scene_guard & ids),
                'batch_report_actions': len(reports & ids), 'batch_all_stages': len(whole & ids),
                'legacy_host_deny': len(statuses['host_deny'] & ids),
                'source_entries': len(now & ids), 'unregistered': len(ids - now),
                'source_id_closure': len(linked & ids), 'prerequisite_upper_bound': len(optimistic & ids)}

    return {
        'schema': 2, 'all': counts(set(chain)), 'versions': {k: counts(v) for k, v in groups.items()},
        'baseline_source_entries': len(available), 'pre_batch_sources': len(before),
        'scope': 'static sources, manifest actions and prerequisite IDs, with separate recorded host_evidence',
        'batch': detail,
        'named_union': dict(source_entries=len(all_named), source_id_closure=len(named_linked),
                            chapter_profiles=['chapters', 'chapters-scenes', 'chapters-batch']),
        'arr': {
            'added_trial_sources': sorted(ARR_ADDITIONS), 'trial_file': base['trial_file'] + len(ARR_ADDITIONS),
            'arr_no_source': sorted(categories['arr_no_source']),
            'without_named_profile': sorted(unnamed), 'named_frontier': sorted(menu_frontier),
            'named_source_entries': len(menu), 'named_id_closure': len(menu_linked),
            'escort': dict(quest=ESCORT, stop_before_seq=7, blocked=['CFC 66', 'report', 'reward']),
            'crown': dict(quest=ESCORT, continuation=CROWN_TAIL, switches=CROWN_SWITCHES,
                          arrival_scene=32, report_scene=35, report_territory=153),
            'prerequisite_upper_bound_frontier': sorted(frontier),
            'remaining_arr_20': sorted(groups['2.0'] - linked),
            'excluding_qb59_closure': len(possible(now - {66347}, chain, aliases)),
            'frontier': sorted(missing_frontier(chain, aliases, now, linked)),
        },
        'named_arr': named, 'selection': selection,
        'compiled': {
            'ids': sorted(compiled), 'proof': sorted(proof), 'standard': sorted(compiled-proof),
            'terminal_fade_sites': {str(q): terminal[q] for q in sorted(terminal)},
            'terminal_fade_by_action': dict(sorted(exit_ops.items())),
            'proof_and_fade': sorted(both), 'requires_scene_gate': sorted(scene_guard),
            'stages': len(routes), 'scene_returns': sum(len(s['scenes']) for s in routes),
            'territories': sorted(terrain), 'conditional_territories': sorted(terrain - served),
            'zone_candidates': len(candidates), 'held': sorted(candidates - compiled),
            'outside_original_candidates': sorted(compiled - candidates),
            'direct_links': {str(i): plans[i]['previous'] for i in sorted(compiled)
                             if set(plans[i]['previous']) <= before},
            'missing_direct': {str(i): sorted(set(plans[i]['previous']) - before) for i in sorted(compiled)
                               if not set(plans[i]['previous']) <= before},
            'proof_stages': {str(i): [dict(seq=s['seq'], scenes=s['scenes'], clip_ids=s.get('clipIds', []))
                                      for s in plans[i]['steps'] if 'original' in s] for i in sorted(proof)},
        }
    }


def scan(*, include_current=False, sensitivity=None, reuse=False):
    chain = rows(doc(MSQ / 'chain.json')['quests'])
    msq = set(chain)
    require(all(r['prevJoin'] in ('any', 'all') and set(r['prev']) <= msq for r in chain.values()),
            'Bad dependencies')
    require(possible(msq, chain, {}) == msq, 'Unexpected prerequisite cycle')
    arr = set(rows(doc(Q / 'msq-arr.json')['quests'], 'questId'))
    post = set(rows(doc(ROOT / 'work/codex/arr-post/scope.json')['quests']))
    require(post <= arr, 'Invalid 2.x partition')
    groups = {'2.0': arr - post, '2.x': post, **{v: set() for v in XDEFS.values()}}
    lanes, complete, scenes, simple = xdef_lanes(chain, groups)
    require(sum(map(len, groups.values())) == len(chain) and set.union(*groups.values()) == msq,
            'MSQ and version partitions diverge')
    flags = dict(re.findall(r'^set (OF_\w+)=(\S+)', read(ROOT / 'Play-Trial.cmd'), flags=re.MULTILINE))
    require(flags.get('OF_SCENES_NEW') == '1' and not any(flags.get(k) for k in
            ('OF_QUEST_TRIAL', 'OF_ARR_PROFILE', 'OF_CONTENT_PROFILE', 'OF_EXPANSION_QUEST_TRIAL',
             'OF_MSQ_BATCH', 'OF_MOOGLE_ESCORT', 'OF_DUTY_MOOGLE_TRIAL')), 'Check launcher defaults')
    catalog = doc(Q / 'playable.json')
    registered = rows(catalog['quests'], 'questId')
    aliases = {int(k): set(v) for k, v in catalog.get('aliases', {}).items()}
    default = msq & registered.keys()
    for i in default:
        req = registered[i]['requirements']
        require(req['previous'] == chain[i]['prev'] and req['previousJoin'] == chain[i]['prevJoin'],
                f'Catalog prerequisite {i}')
    caps, blocked_scenes = vanilla_blockers(registered)
    no_flags = default - caps - blocked_scenes
    direct, special = trial_sources(msq)
    # Recompute the old index with its original sources. These are the only
    # direct files added since that pin. They re-enter the current inventory
    # once, regardless of how many profiles select them.
    require(ARR_ADDITIONS <= direct & arr, 'Missing new ARR trial sources')
    direct -= ARR_ADDITIONS
    trial = direct | special
    host = read(HOST / 'Program.cs')
    banned = exclusions(host)
    duty_regression(banned)
    profile_count, presets = profile_ids()
    extra = HERE.parent / 'arr-continuation/continuation.py'
    stages = constant(extra, 'STEPS')
    cities = constant(extra, 'CITIES')
    continuation = {i for _, _, quests, _ in stages for i in quests}
    require(stages[-1][1] == (66346,) and 66347 not in presets | continuation and
            not presets & continuation and continuation <= (trial - banned) & arr,
            'Check ARR continuation')
    ops = read(HOST / 'QuestHost.cs')
    contest = read(ROOT / 'src/Reimagined.Runs/QuestContest.cs')
    require('Quest = 66347, Battle = 59' in contest and
            'Environment.GetEnvironmentVariable("OF_QB59_CONTEST") == "1"' in contest and
            'catalog.Battles.Served(Quest) && Shape(catalog.Find(Quest))' in contest and
            '_ when q == QuestContest.Quest && name != "abandon" && !runs.QuestContestReady' in ops and
            '_ when q == QuestContest.Quest && name != "abandon" && !ContestSite(name,m)' in ops and
            'qb59-outcome-unavailable' in ops and 'qb59-invalid-site' in ops and
            'fields.TakeQuestContestVictory(' in host and 'runs.ReturnQuestContest(' in host,
            'Recheck QB59 outcome and operation gate')
    require(presets <= (trial - banned) & arr, 'ARR presets changed')
    routes = reviewed(lanes, host)
    expansion = set(routes)
    require(not (default & trial or (default | trial) & expansion), 'Overlapping delivery modes')
    require(banned <= trial, 'Review missing host exclusions')
    selectable = (trial | expansion) - banned
    screened, zone_gaps, trial_zones, served, items = screen(simple, scenes, lanes, routes, banned)
    matched = {i for i, reason in screened.items() if reason == 'match'}
    if reuse:
        require(signature(HERE / 'counts.json') == '04e4c82456beab06026774f412f12604d1b6c0a7b867c5e37cd47060b0305179',
                'Review historical counts')
        old = doc(HERE / 'counts.json')
        interactions, field = (set(old['ids'][k]) for k in ('interaction_trial', 'field_trial'))
        selection_tests = old['selection_checks']
        scene_info = {k: old[k] for k in ('planned_scenes', 'reviewed_scenes', 'scene_proof')}
    else:
        interactions, field, selection_tests, scene_info = interaction_screen(
            routes, lanes, simple, complete, scenes, banned, default | selectable, served, items)
    require(expansion <= (matched | interactions | field) and not (matched & (interactions | field)),
            f'Check enabled candidates {sorted(expansion - matched - interactions - field)}')
    short = matched - expansion - default - trial - banned
    npc_switch = npc_gated(routes)
    statuses = {'default': default, 'host_deny': banned, 'trial_source': trial - banned,
                'expansion_trial': expansion, 'arr_no_source': arr - default - trial,
                'candidate': short, 'xdef_only': set(lanes) - default - trial - expansion - short}
    require(set.union(*statuses.values()) == msq and sum(map(len, statuses.values())) == len(msq),
            'Categories must form a partition')
    overlays = {'no_flag_scene_cap_pass': no_flags, 'no_flag_cap_block': default & caps,
                'no_flag_scene_block': default & blocked_scenes, 'preset_union': presets,
                'trial_file': direct, 'special_source': special, 'scene_index': scenes,
                'definition_complete': complete, 'simple': simple, 'npc_switch': npc_switch,
                'default_id_closure': possible(default, chain, aliases),
                'no_flag_closure': possible(no_flags, chain, aliases),
                'source_id_closure': possible(default | selectable, chain, aliases)}
    available = default | selectable
    reachable = overlays['source_id_closure']
    require(66347 in reachable, 'Recheck QB59 prerequisites')
    without_contest = possible(available - {66347}, chain, aliases)
    overlays.update(continuation_added=continuation, terrain_switch=set(trial_zones),
                    conversation_trial=expansion - interactions - field, interaction_trial=interactions, field_trial=field,
                    source_entries=available, unregistered=msq - available,
                    excluding_qb59_closure=without_contest)
    frontier = missing_frontier(chain, aliases, available, reachable)
    require(all((Q / 'scenes' / f'{i}.json').is_file() for i in statuses['arr_no_source']),
            'Recheck ARR gap scenes')

    def tally(members):
        return {'total': len(members), **{k: len(v & members) for k, v in (statuses | overlays).items()}}
    linked = {i for i in expansion if set(chain[i]['prev']) <= expansion | default}
    fixed = {
        'schema': 1, 'catalog_entries': len(registered), 'profiles': profile_count,
        'continuation_profiles': len(stages) * len(cities),
        'conditional_zones': {str(i): sorted(zones) for i, zones in trial_zones.items()},
        'reviewed_zones': len({s['territory'] for r in routes.values() for s in r['steps']}),
        **scene_info,
        'reviewed_steps': sum(len({s['seq'] for s in r['steps']}) for r in routes.values()),
        'reviewed_sites': sum(len(r['steps']) for r in routes.values()),
        'selection_checks': selection_tests,
        'versions': {k: tally(v) for k, v in groups.items()}, 'all': tally(msq),
        'screen': dict(sorted(Counter(screened.values()).items())),
        'single_zone_rechecks': {str(k): v for k, v in sorted(zone_gaps.items(), key=lambda p: (-len(p[1]), p[0]))},
        'ids': {k: sorted(v) for k, v in {
            'frontier': frontier, 'remaining_arr_20': groups['2.0'] - reachable,
            'host_deny': banned, 'special_source': special, 'arr_no_source': statuses['arr_no_source'],
            'expansion_trial': expansion, 'interaction_trial': interactions, 'field_trial': field,
            'already_linked_to_another_catalog_entry': linked,
            'candidate': short, 'npc_switch': npc_switch}.items()},
        'closure_gain_if_formalized': {str(i): sorted(possible(available | {i}, chain, aliases) - reachable)
                                      for i in sorted(frontier)},
        'prerequisites': {str(i): chain[i]['prev'] for i in sorted(expansion | short)}
    }
    if not include_current:
        return fixed
    late_arr_contract(chain)
    named = joint_profiles(statuses['trial_source'] | ARR_ADDITIONS, presets, continuation, default, chain, aliases,
                           reuse=reuse)
    current = current_catalog(fixed['all'], chain, aliases, lanes, groups, statuses, available, served, named, reuse=reuse)
    current['host_evidence'] = recorded_evidence(current)
    if sensitivity is not None:
        analyzer = read_module(HERE / 'sensitivity.py')
        sources = msq - set(current['arr']['arr_no_source'])
        require(len(sources) == current['all']['source_entries'], 'Review sensitivity source set')
        result = analyzer.summary(chain, aliases, sources, statuses, possible if sensitivity.get('verify') else None)
        require(result['linked'] == current['all']['source_id_closure'] and
                result['missing'] == current['all']['unregistered'], 'Dependency audit differs from current inventory')
        sensitivity.update(result)
    return fixed, current


def ids(values):
    return '、'.join(map(str, values)) or '無'


def render(report, current):
    total, updated = report['all'], current['all']
    arr = current['arr']
    batch, menus = current['batch'], current['named_union']
    evidence, crown = current['host_evidence']['batch'], current['host_evidence']['crown']
    tested, combined = evidence['tested_now'], evidence['cross_release_latest_by_id']
    named, filters, compiled = current['named_arr'], current['selection'], current['compiled']
    fades = compiled['terminal_fade_by_action']
    links = '、'.join(f'{req[0]} → {i}' for i, req in compiled['direct_links'].items()) or '無'
    cities = {'uldah': '烏爾達哈', 'gridania': '格里達尼亞', 'limsa': '利姆薩'}
    proof_stages = '、'.join(
        f"{q} 第 {s['seq']} 段 {' → '.join(map(str, s['scenes']))}"
        for q, entries in compiled['proof_stages'].items() for s in entries)
    cases = report['ids']
    selection = set(cases['expansion_trial'])
    npc = set(cases['npc_switch'])
    linked = set(cases['already_linked_to_another_catalog_entry'])
    score = report['screen']
    proof = report['scene_proof']
    zone_head = '、'.join(f"{z} 區 {len(qs)} 筆" for z, qs in list(report['single_zone_rechecks'].items())[:3])
    candidates = '額外待審 ID 為 ' + ids(cases['candidate']) if cases['candidate'] else '未發現可直接增列的額外項目'
    lines = [
        '# 2.0 至 7.3 主線接入盤點',
        '',
        f"**預設目錄有 {updated['default']} 筆主線。** 其餘來源需要另選設定。"
        f"本批新增的 {batch['selected']} 筆都有接取動作，只有 **{batch['all_stages']} 筆**"
        "在清單中具備從接取到回報的全部階段。另有專用的 66726，"
        "`*-escort` 停在副本前，`*-crown` 可接續副本、返回和回報。兩者共用同一任務 ID。",
        '',
        '| 合併範圍 | 來源 ID 數 | 僅核對前置 ID 可串數 |',
        '|---|---:|---:|',
        f"| 預設目錄 | {updated['default']} | {total['default_id_closure']} |",
        f"| 預設與所有 ARR 命名設定 | {arr['named_source_entries']} | {arr['named_id_closure']} |",
        f"| 預設與兩個選單的全部設定 | {menus['source_entries']:,} | {menus['source_id_closure']} |",
        f"| 全部來源，含未列入選單的試驗檔 | {updated['source_entries']:,} | {updated['source_id_closure']:,} |",
        '',
        "表中的聯集跨三城和互斥設定。最後一欄假設有來源就能完成，僅核對 ID 依賴。"
        f"排除仍有封鎖階段的批次任務，假設原有 {current['pre_batch_sources']} 筆與 66726 的專用路線都能完成，"
        f"依前置圖也最多可串 **{updated['prerequisite_upper_bound']} 筆**。角色條件、地形與場景還可能縮小範圍。",
        '',
        '## 隔離主機的既有驗收',
        '',
        f"本輪套件 `{evidence['stage']}`，版本 `{evidence['release']}`。"
        f"[增量驗收](../msq-delta/README.md)只測了 **{tested['tested']} 筆**。"
        f"合併時依任務 ID 取代[前版](../msq-host/RESULTS.md)對應紀錄，"
        f"另 {evidence['carried_forward']} 筆沿用 `{evidence['prior_release']}`，未在本版重測。",
        '',
        '| 批次驗收範圍 | 註冊 | 接取 | 有中間進度的任務 | 中間操作 | 領獎 | 拒重領 | 尚未交付 | 拒絕次數 |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|',
        *('| ' + label + ' | ' + ' | '.join(str(r[k]) for k in
           ('registered', 'accepted', 'progressed', 'intermediate', 'paid', 'replayDenied', 'open', 'refusals')) + ' |'
          for label, r in (('本版增量', tested), ('跨版逐筆去重', combined))),
        '',
        f"- 本版新增領獎並拒重領的任務為 {ids(evidence['newly_paid'])}。跨版紀錄共 {combined['operations']:,} 個操作，"
        f"其中 {combined['talk']} 次中間對話、{combined['interact']} 次物件互動。"
        "613 區缺可站立位置，68022 停在第 1 段，68023 停在接取前，兩筆各少一個清單動作。",
        f"- [66726 專用驗收](../crown-host/evidence.json)另計一場 `{crown['profile']}`，通過 {crown['checks']} 項檢查。"
        "由預置的第 7 段開始，八人隊在 1067 區完成副本 66，返回 152 區觸發場景 32，"
        f"到 153 區場景 35 交件，取得 {crown['report']['gil']:,} 金幣與 {crown['report']['exp']} 經驗。"
        "重送被拒，重開後仍只記錄一次首通與領獎。未驗其餘兩城或從接取連續走到交件。",
        "- 驗收使用預置進度、輔助定位和模擬輸入，未操作原版客戶端。盤點只讀取既有證據，未啟動主機。"
        "詳見[現況](current.json)與[歷史基準](counts.json)。",
        '',
        '## 各版本的互斥分類',
        '',
        '來源欄從預設目錄到批次選用，每個 ID 只計一次。最後兩欄是批次子集，不再加進來源總數。',
        '',
        '| 版本 | 主線 | 預設登錄 | ARR 試驗來源 | 資料片指定試驗 | 編譯沿用場景 | 編譯補充場景 | 批次選用 | 批次有回報 | 批次各段皆有動作 |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',
    ]
    columns = ('total', 'default', 'trial_source', 'expansion_trial', 'compiled_standard', 'compiled_proof',
               'batch', 'batch_report_actions', 'batch_all_stages')
    for version, row in (current['versions'] | {'合計': updated}).items():
        lines.append('| ' + version + ' | ' + ' | '.join(str(row[k]) for k in columns) + ' |')
    lines += [
        '',
        f"- playable.json 共 {report['catalog_entries']} 筆，其中 {report['catalog_entries'] - total['default']} 筆在主線之外。"
        f"主線試驗檔 {arr['trial_file']} 筆加上 {total['special_source']} 筆特殊載入來源，"
        f"扣除舊載入器排除的 {updated['legacy_host_deny']} 筆才計入 ARR 試驗。",
        "- 65902、65905、65620 等舊載入器排除的任務只計入批次。批次能提供接取動作，原副本條件仍需另驗。",
        f"- Play-Trial.cmd 一般路徑開啟新場景，沒有直接選取 ARR 設定組或資料片試驗。"
        f"統一選擇器 `OF_ARR_PROFILE` 實際可解析 {named['count']} 組，合併去重涵蓋 {len(named['named_trial_ids'])} 個試驗 ID。"
        f"原有 {report['profiles']} 組與接續的 {report['continuation_profiles']} 組涵蓋 "
        f"{total['preset_union'] + total['continuation_added']} 個試驗 ID。"
        f"每城另有 {len(ARR_STAGES) + 1} 組從競賽延伸至 `*-crown`，"
        f"依次加入 {len(named['extensions'])} 個試驗 ID。"
        f"三城合計 {len(named['observation_profiles'])} 組副本觀察設定沿用原有任務。"
        f"獨立的 {len(named['independent_profiles'])} 組雷神設定只選同一筆 69421。"
        f"另計 `OF_CONTENT_PROFILE` 的 {len(menus['chapter_profiles'])} 組，兩個選單共 "
        f"{named['count'] + len(menus['chapter_profiles'])} 組。"
        "其他來源另需逐筆檢查 OF_QUEST_TRIAL、戰鬥、地形和事件條件。",
        f"- 若完全不帶開關，依 event_flow.py 的舊場景與能力篩選，{total['no_flag_scene_cap_pass']} 個預設主線 ID 通過兩項靜態條件。"
        "此情境與 Play-Trial.cmd 的設定不同。",
        '',
        '## 批次任務的實作範圍',
        '',
        f"- [批次索引](../../../../data/original-client/quests/msq-batch/index.json)對應批次加入前的 {batch['manifest_rows']} 個缺口。"
        f"66726 的批次列全數封鎖，交由專用護送路線處理。`chapters-batch` 沿用 `chapters-scenes` 的 "
        f"{filters['combined']} 筆，另選 {batch['selected']} 筆，共 {filters['combined'] + batch['selected']} 筆。"
        "預設不會啟用批次。",
        f"- 有回報動作的 {batch['report_actions']} 筆中，{batch['report_with_earlier_block']} 筆在回報前已有封鎖階段。"
        f"另有 {batch['blocked_report']} 筆的回報本身被封鎖。"
        f"逐筆從接取起算、遇到第一個封鎖即停止，共有 {batch['contiguous_prefix_operations']:,} 個連續動作。"
        "這是清單動作數，未替角色執行。",
        f"- 全部階段含回報皆有動作的 {batch['all_stages']} 筆為 {ids(batch['all_stages_ids'])}。"
        "清單動作仍須通過職業、等級、前置、現場位置、演出回覆及獎勵條件。",
        '',
        '## 三城設定的主線前置條件',
        '',
        '使用同一預設目錄，依序套用每城的設定。海岸組關閉競賽，排除 66347。'
        '以下數字只檢查任務前置與競賽開關，新增欄相對於上一列。三城新增的任務相同，只計一次。',
        '',
        '| 設定 | 最後納入任務 | 烏爾達哈 | 格里達尼亞 | 利姆薩 | 每城新增可串數 |',
        '|---|---:|---:|---:|---:|---:|',
    ]
    previous = None
    for phase, last, _ in (('coast', 66346, ()), *ARR_STAGES, ('crown', ESCORT, ())):
        values = [named['city_id_closure'][key][phase] for key in cities]
        gain = '—' if previous is None else str(values[0] - previous)
        previous = values[0]
        lines.append(f"| `{phase}` | {last} | {values[0]} | {values[1]} | {values[2]} | {gain} |")
    lines += [
        '',
        f"從競賽 66347 起，前置圖包含護送 66726 及其後的預設 66727，共 {len(named['shared_gain'])} 筆。"
        "石衛塔後的 66489、66491 已在預設目錄，故 `vigil` 能多串這兩筆，`return` 才加入 66492。"
        "66522 後分成兩路，66540 要求 66537 與 69407 都完成。",
        '',
        '- `*-archon` 承接議會 66058，新增 70057 與 QB5060。66573 已在預設目錄，故前置圖多串兩筆。'
        '主機接取 70057 另要求完成 66236、66237 或 66238 其中一筆，圖上未計這項條件。',
        '- `*-finale` 承接 `*-archon`，依序經過 66573、69408、69409、70058、66711。'
        '其中 66573、66711 來自預設目錄，另外三筆已有試驗來源。選單加開三個副本試驗與 QB5061。'
        '上述五筆不重複增加來源數。',
        '- `*-dawn` 承接 66711，啟用 `OF_DAWN`、`OF_CHASE`。新增試驗選取 69410，接續預設的 '
        '69411、69412、69413、66725。69410 需要追擊事件，69412 在第 255 段以場景 4 交付 2002997，場景 5 回報。'
        '三城前置圖各增加五筆。另見[隔離主機驗收範圍](../dawn-live-host/README.md)。',
        '- `*-escort` 沿用 `*-dawn`，只新增 66726 與 `OF_MOOGLE_ESCORT`。第 7 段起的副本 66、'
        '返回、回報和獎勵在此設定下未開放。單用此設定無法取得 66727 的前置完成資格。',
        '- `*-crown` 沿用同城 `*-escort` 的任務清單，加開 `OF_DUTY_MOOGLE_TRIAL`、地形與副本通訊設定。'
        '第 7 段起由主機核對通關、返回與交件條件。前置 ID 數量不變。',
        '- `thunder-check` 和 `thunder-phases-check` 都是獨立的 2.x 試驗，後者多開 `OF_THUNDER_PHASES`。'
        '本盤點只確認此差異與前端增援模型選取，無法驗證實際分階段戰鬥。'
        '69421 需要 66984，現有護送路線仍無法連續完成此前置。'
        'CFC 77 的一般結果表仍標為未登錄。選單另有條件式主機入口，第 5 段在 374 區通關，第 6 段返回 152 區。'
        '未計入三城增量，也沒有授予前置資格。',
        '',
        '三城的 `*-sastasha-check`、`*-tamtara-check` 和 `*-copperbell-check` '
        '逐一與同城對應設定比對。只容許指定的觀察、報名、戰鬥及交通開關改變，任務 ID 和順序須完全相同。'
        '這些設定不會補發使節資格。詳見[交通與隔離驗證](../arr-profile/README.md)。',
        '',
        '## 主線斷點與優先順序',
        '',
        f"- 依 chain.json 的 all / any、playable.json 的別名逐輪合併。只算預設 ID 可串 {total['default_id_closure']} 筆。"
        f"若忽略單一設定的限制，合併全部未排除的試驗及編譯來源，依賴圖可串 {updated['source_id_closure']} 筆。"
        "不同起始城、互斥分支與設定組合併計算，僅檢查前置 ID，未代入角色、職業或通關結果。",
        "- 66347 從 `*-contest` 至 `*-crown` 皆啟用 QB59。"
        "試驗路徑要求勝利後返回 135 區，再到 137 區交件。"
        "[離線主機驗證](../route-qb59/host/README.md)涵蓋敗北、重試、勝利返回及拒絕重複領獎。"
        "關閉時只允許放棄。從前置圖排除它後只剩 "
        f"{arr['excluding_qb59_closure']} 筆可能串起。此數仍未扣除其他執行條件。"
        "後段用預置進度重播，不能當作自然連續通關。",
        f"- 只合併預設目錄與 ARR 命名選單，共 {arr['named_source_entries']} 筆來源，前置圖可串 {arr['named_id_closure']} 筆。"
        f"另有 {len(arr['without_named_profile'])} 筆 2.x 試驗來源沒有命名選單。"
        f"單看 ID，第一個缺少命名設定的任務是 {ids(arr['named_frontier'])}。",
        f"- 若納入未列選單的試驗來源，第一個缺完整階段的任務是 {ids(arr['prerequisite_upper_bound_frontier'])}。已有批次接取動作，"
        "第 1 段副本和回報仍封鎖。66992 雖有回報動作，第 1 段已被封鎖。",
        '',
        '## 新增的資料片路線',
        '',
        f"- [編譯清單](../../../../data/original-client/quests/expansion-routes.json)涵蓋 {len(compiled['ids'])} 筆、"
        f"{compiled['stages']} 個任務階段、{compiled['scene_returns']} 次場景回覆，涉及 {len(compiled['territories'])} 區。"
        f"其中 {len(compiled['conditional_territories'])} 區依賴[本機地形清單](../terrain-runtime/packs.json)。"
        "本報表查核清單與點位，實際啟用仍須通過地形載入。",
        f"- {updated['compiled_standard']} 筆沿用場景，{updated['compiled_proof']} 筆補充場景。"
        f"補充順序為 {proof_stages}。這些次序仍待實機確認。",
        f"- 逐站檢查互動最後一次明暗變化，{updated['terminal_fade_routes']} 筆有 "
        f"{updated['terminal_fade_sites']} 處以淡出收尾，含接取 {fades['accept']} 處、"
        f"中途對話 {fades['talk']} 處、回報 {fades['report']} 處。離線尚無法確認畫面正常恢復。"
        "67984 的場景 9 淡出後由同一次互動的場景 10 淡入，故不計入。"
        "68081 的場景 1 有兩次淡出，只計最後一次。",
        f"- 同時補場景且以淡出收尾的 {updated['proof_and_fade']} 筆為 {ids(compiled['proof_and_fade'])}。"
        f"合併去重後，{updated['compiled_scene_gate']} 筆都需要 `OF_EXPANSION_SCENE_PROOF=1`。"
        "另外仍須開啟 `OF_EXPANSION_ROUTES`、`OF_EXPANSION_TERRAIN`、`OF_E27_EXPANSION_NPCS` 與 `OF_SCENES_NEW`。",
        f"- `chapters` 選到原資料片 {filters['legacy_without_proof']} 筆、編譯 {filters['without_proof']} 筆。"
        f"`chapters-scenes` 選到原資料片 {len(selection)} 筆、編譯 {len(compiled['ids'])} 筆。"
        f"舊快照的 {filters['checks']} 組前端條件涵蓋這兩組設定。"
        f"批次加入前，編譯路線的直接前置已有來源者為 {links}，當時另有 {len(compiled['missing_direct'])} 筆缺直接前置。",
        f"- 先前[只有區域缺口的候選](../expansion-gaps/quests.json)共 {compiled['zone_candidates']} 筆，"
        f"仍保留 {len(compiled['held'])} 筆待核對，分別為 {ids(compiled['held'])}。"
        "未把地形登錄視為場景順序的證據。",
        '',
        '## 批次加入前的資料片試驗基準',
        '',
        '下列缺口依歷史數表判定，只涵蓋當時的試驗清單。現在的接取及各段實作範圍見上方批次統計。',
        '',
        f"- 下列初篩沿用未加掛新地形時的索引。資料片 {total['scene_index']} 筆有場景索引，{total['definition_complete']} 筆定義標為完整。"
        f"其中 {total['simple']} 筆符合單一前置且只需對話或過場的初篩。"
        f"依序排除主機禁用 {score.get('host_deny', 0)} 筆、非單一 NPC {score.get('target', 0)} 筆、"
        f"扣除專用地圖試驗後仍缺區域的 {score.get('zone', 0)} 筆。符合現有檢查 {score.get('match', 0)} 筆，"
        f"{candidates}。",
        f"- {total['conversation_trial']} 筆對話或過場試驗沿用原清單。{total['interaction_trial']} 筆需交件或動作的試驗，"
        f"每筆三個階段。另有 {total['field_trial']} 筆野外試驗，每筆四個階段。這四筆均獨立核對，不計入上列單一 NPC 篩選。",
        f"- 當時僅缺一區的前三區為 {zone_head or '無'}。新增地形與編譯路線的驗證結果見上一節。",
        f"- 已以試驗清單、前後端允許 ID、檔案摘要、NPC 點位、演出順序與獎勵表核對 "
        f"{len(selection)} 個任務、{report['reviewed_steps']} 個任務階段、{report['reviewed_sites']} 個操作列，"
        f"涉及 {report['reviewed_zones']} 區。每個任務內依階段編號去重，野外擊殺列未指定單一位置。未載入任何區域快取。"
        f"前端另核對 {report['selection_checks']} 組模擬設定，含未選取、重複選取、缺開關與混合選取。",
        f"- 需 OF_SCENES_NEW=1 並用 OF_EXPANSION_QUEST_TRIAL 指定 ID。"
        f"其中 {len(selection - npc)} 筆不需額外 NPC 開關，包含 {ids(sorted(selection - npc))}。"
        f"另 {len(npc)} 筆 {ids(sorted(npc))} 還需要 OF_E27_EXPANSION_NPCS=1。",
        "- 67149 還需要 OF_E27_HW_398=1、398 地形與雙向落點檢查通過。"
        "只在選取此任務時檢查專用地圖，通用 served-index 不變。前置 67148 仍需另行接通。",
        f"- {ids(sorted(linked))} 的直接前置也已列入試驗或預設清單。其餘 {len(selection - linked)} 筆缺對應的已接入前置。"
        "完整前置 ID 見 [counts.json](counts.json)。",
        '',
        '### 5.x 過場試驗',
        '',
        f"[原清單](../expansion-quest/plans.json)保留 {len(selection)} 筆，共列出 {report['planned_scenes']} 次場景回覆。"
        f"套用[過場補表](../scene-review-5x/clips.json)後增加 {proof['added_returns']} 次回覆，不增加任務或階段。"
        f"同時選取全部 ID 並開啟其他必要條件，缺少 `{proof['switch']}=1` 時，前端排除 {ids(proof['ids'])}，"
        f"可選 {proof['without_switch_trials']} 筆、共 {proof['without_switch_scenes']} 次場景回覆。"
        f"開啟後可選 {len(selection)} 筆、共 {report['reviewed_scenes']} 次。這是離線預期次數，尚未實機。",
        '',
        '| 任務 | 第 1 段 | 回報 | 前置缺口 |',
        '|---|---|---|---|',
        '| 69546 | 3 → 4，演出 2430 | 8 → 9，演出 2431 與獎勵 | 缺 69545 |',
        '| 69550 | 4 → 5，演出 2436 | 保留 11，不加演出 | 69549 可選，仍缺 69548 |',
        '',
        '兩筆都是 80 級、職業類別 142。規則端要求依序回覆場景，演出完成值為對應的 4、9、5。'
        '69550 回報無演出完成值。任務與演出編號已核對，觸發順序仍待實機確認。',
        '',
        '### 兩段蒼天路線',
        '',
        '67121 → 67122 仍缺 67120，67127 → 67128 → 67129 仍缺 67126。前置關係已核對，尚無從更早任務自然進入的證據。',
        '',
        f"下表四項均要求選取對應任務、50 級、職業類別 142 與 `OF_QUEST_VARS=1`。"
        "表內開關省略 `OF_` 前綴。",
        '',
        '| 任務與區域 | 附加條件 | 已核對的本機規則 |',
        '|---|---|---|',
        '| 67121，397 | `HW_SUPPLY_397=1`、`QUEST_ITEM_RECEIPTS=1`、`QUEST_ALLOW_HANDOVER=1`、`QUEST_VARS_SEED` 不得為 `off` |'
        ' 啟用生成資料，14 個候選位置均須通過地形核對。三次有效擊殺累計道具 2001572 三件，回報依序核對場景 5、6。 |',
        '| 67122，397 | `QUEST_ITEM_RECEIPTS=1`、`QUEST_ALLOW_HANDOVER=1`、`QUEST_VARS_SEED` 不得為 `off` |'
        ' 第 1 段核對場景 2、3、收件人 1011903 及道具 2001573 一件。 |',
        '| 67128，401 | `HW_PATROL_401=1`、`QUEST_EOBJ=1`、`QUEST_EOBJ_SPAWN=1`、`QUEST_EVENT_ENEMIES=1`、'
        '`QUEST_VARS_COMPLETE` 不得為 `first` | 三個調查點同屬第 2 段。前兩點各有兩個敵人，第三點只出訊息。按完成的地點計數。 |',
        '| 67129，401 | `QUEST_EMOTE=1`、`QUEST_VARS_COMPLETE` 不得為 `first` |'
        ' 第 1 段需以動作 30 分別命中三個指定位置。重複目標及一般對話不可推段。 |',
        '',
        '[67121 的生成位置](../supply-field/README.md)與每次擊殺取得一件均為估算。'
        '67128 原定義仍有兩項地點、三項敵人名稱疑點，已用[補充表](../expansion-sites/sites.json)核對地點。'
        '名稱與戰鬥等級仍屬推定，未計入完整定義。',
        '',
        '## 留給實機的項目',
        '',
        '有合法前置進度時，確認區域切換後 NPC 出現、對話結束後回到操作狀態、交付與獎勵只結算一次。'
        '缺入口、地圖未登錄、主機排除等先在離線環境處理。',
        '',
        '- 66347 觀察入口提示、競賽判勝、失敗返回及重新挑戰。確認正常交付後不重複領獎。',
        '- 66726 要從接取連走至交件，核對護送、搜尋器報名、判勝、返回 152 區的場景 32 與 153 區場景 35。'
        '另驗取消、略過、重登與領獎狀態。',
        f"- {ids(compiled['proof'])} 需觀察前述補充場景的先後關係、略過與取消後的交付行為。",
        f"- {updated['terminal_fade_sites']} 處末次淡出詳見 [current.json](current.json) 的 "
        "`compiled.terminal_fade_sites`。逐站記錄淡出後畫面是否恢復、操作與下一次互動是否可用。",
        '- 69546、69550 尚未實機。觀察完整播放、跳過與取消後的回覆順序，69546 回報前取消應保留領獎資格，69550 回報應只出現 11。',
        '- 67778 第 2 段觀察兩段演出能否依序播完、回到交付階段。',
        '- 67149 確認 397 往返 398、三次互動、四段場景及五選一獎勵。',
        '- 67121 與 67122 尚未實機。觀察擊殺後的任務道具數量、交件回覆與取消重開後的道具狀態。',
        '- 67128 與 67129 尚未實機。觀察三處互動順序、敵人出場、各組清除後計數，接著核對動作回覆、目標提示及重登後計數。',
        '',
        '## 重跑',
        '',
        '在本目錄以專案 Python 執行 `python -I -S -B -X utf8 scan.py --check --batch-only`。'
        '沿用已固定的舊選單、舊反例結果與場景快照，核對三城護送、批次清單、階段分類及本輪反例。'
        '用 `--write` 取代 `--check` 只更新 current.json 和 report.md，保留 counts.json。'
        '完整重查舊規則時才使用 `--check --self-test`。',
        '',
        f"有本機原始摘要時，可另行使用 `scan.py --host-summary {evidence['run']}`。"
        "比對前版完整摘要、增量紀錄、兩版套件清單、本機設定與任務索引，另列早於首個封鎖段停止的任務。"
        "一般盤點沿用已核對摘要，單獨驗證結果只輸出至終端。"
        '主機測試使用輔助定位、預置前置與代送場景回覆，無法替代原版客戶端操作。',
        '',
        '索引以 data/story/msq/chain.json 為母表。2.x 採 work/codex/arr-post/scope.json，'
        '資料片採 data/original-client/quests/e28-xdef-*/register.json。'
        '接入核對依據為 Program.cs 的 QuestTrialIds 過濾、QuestTrial.cs、quest_trial.py、'
        'QuestHost.cs、arr-continuation/continuation.py、ExpansionQuestTrials.cs、Territories.ReviewedField.cs、'
        'ExpansionInteractions.cs、ExpansionFieldObjectives.cs、FieldWorld.Supply397.cs、ExpansionQuestBridge.cs、'
        'ExpansionFieldBridge.cs、expansion_quests.py、expansion_fields.py、expansion_scene_proof.py、'
        'scene-review-5x/verify.py、expansion-sites/sites.json 與 expansion-quest/verify_plans.py。'
        '新增項目核對 content_profiles.py、bridge_front.py、QuestContest.cs、ClientQuests.cs、RunService.StationReceipts.cs、'
        'msq_runtime.py、msq-batch/index.json、MsqBatchCatalog.cs、MsqBatchBridge.cs、RunService.MsqBatch.cs、'
        'duties/result-contracts/77.json、compiled_routes.py、'
        'ExpansionQuestTrials.Compiled.cs 與 Territories.Expansion.cs。',
    ]
    return '\n'.join(lines) + '\n'


def self_test():
    """Test scanner failures by changing only the in-memory view of one source at a time."""
    from unittest.mock import patch
    original = read
    program = original(HOST / 'Program.cs')
    banned = exclusions(program)
    plans = doc(EXP / 'plans.json')['quests']
    lanes = {r['questId']: Q / r['lane'] for r in plans}
    refused = 0

    def reject(check, path, previous, replacement, expected):
        nonlocal refused
        baseline = original(path)
        require(baseline.count(previous) == 1, f'Check test fixture {path.name}')
        altered = baseline.replace(previous, replacement)
        with patch.dict(globals(), read=lambda p: altered if p == path else original(p)):
            try:
                check()
            except ValueError as error:
                require(str(error) == expected, f'Unexpected refusal {error}')
                refused += 1
                return
        raise ValueError(f'Unexpected acceptance {path.name}')

    def contracts():
        duty_regression(banned)

    reject(contracts, PY / 'quest_trial.py', 'int(x) not in _OFFLINE_DUTIES', 'True',
           'Review offline duty exclusions on both sides')
    reject(contracts, PY / 'quest_trial.py', "'result-contracts','79.json'", "'result-contracts','27.json'",
           'Review 65620 result contract')
    reject(contracts, HOST / 'QuestTrial.cs', 'result-contracts/79.json', 'result-contracts/27.json',
           'Review 65620 result contract')
    reject(contracts, CLIENT / 'duties/result-contracts/79.json', '"acceptsClear": false',
           '"acceptsClear": true', 'Review 65620 clear and return')
    runs = ROOT / 'src/Reimagined.Runs'
    for flag in ('OF_QUEST_ITEM_RECEIPTS', 'OF_QUEST_EMOTE'):
        reject(interaction_rules, runs / 'ExpansionInteractions.cs', f'On("{flag}")',
               'true', 'Review interaction settings')
    reject(interaction_rules, HOST / 'ExpansionQuestBridge.cs', 'Item:2001573, Quantity:1',
           'Item:2001573, Quantity:2', 'Review the scoped interaction handlers')
    reject(interaction_rules, PY / 'event_flow.py', '67129 in expansion_quests.ids()',
           'True', 'Review the scoped interaction handlers')
    for q in (67122, 67129):
        seal = signature(DATA / f'story/scenes/{q}.json')
        reject(lambda: reviewed(lanes, program), runs / 'ExpansionQuestTrials.cs',
               seal, '0'*64, 'Action scene seals changed')
    for q in (67121, 67128):
        seal = signature(DATA / f'story/scenes/{q}.json')
        reject(lambda: reviewed(lanes, program), runs / 'ExpansionQuestTrials.cs',
               seal, '0'*64, 'Field scene seals changed')
    seal = signature(HERE.parent / 'expansion-sites/sites.json')
    reject(lambda: reviewed(lanes, program), runs / 'ExpansionQuestTrials.cs',
           seal, '0'*64, 'Patrol supplement seal changed')
    reject(field_rules, runs / 'ExpansionQuestTrials.cs', 'requested.Remove(67121)', 'true',
           'Review field admission checks')
    for flag in ('OF_HW_SUPPLY_397', 'OF_HW_PATROL_401', 'OF_QUEST_EOBJ_SPAWN'):
        reject(field_rules, runs / 'ExpansionFieldObjectives.cs', f'On("{flag}")',
               'true', 'Review conditional field switches')
    reject(field_rules, HOST / 'ExpansionFieldBridge.cs', 'FieldWorlds.TryTakeExpansionDeath(',
           'Unverified(', 'Review host field route links')
    host = runs / 'ExpansionQuestTrials.cs'
    bridge = HOST / 'ExpansionQuestBridge.cs'
    for path in (host, PY / 'expansion_scene_proof.py'):
        reject(scene_contract, path, signature(CLIPS), '0'*64, 'Review 5.x source seals')
    reject(scene_contract, CLIPS, '2431', '2430', 'Review 5.x source seals')
    reject(scene_contract, host, 'Require(SceneProofEnabled,', 'Require(true,', 'Review 5.x host switches')
    reject(scene_contract, bridge, '!ExpansionQuestTrials.SceneProofEnabled', 'false', 'Review 5.x host switches')
    reject(scene_contract, PY / 'expansion_quests.py', 'proof.prepare(routes, docs, _read)', 'pass',
           'Review 5.x completion proof')
    reject(scene_contract, bridge, '!Integer(v,required[i])', 'false', 'Review 5.x completion proof')
    reject(scene_contract, host, 'scenes is [8,9]', 'scenes is [9,8]', 'Review 5.x server return 69546,255')
    reject(scene_contract, host, 'scenes is [11]', 'scenes is [11,12]', 'Review 5.x server return 69550,255')
    for key, scene, clip in (('69546,1', 4, 2430), ('69546,255', 9, 2431), ('69550,1', 5, 2436)):
        reject(scene_contract, bridge, f'({key}) => {scene},', f'({key}) => {clip},',
               f'Review 5.x server return {key}')
    loader = runs / 'ExpansionQuestTrials.Compiled.cs'
    terrain = ROOT / 'src/Reimagined.Server/Territories.Expansion.cs'
    index = Q / 'expansion-routes.json'
    for path in (loader, PY / 'compiled_routes.py'):
        reject(compiled_contract, path, signature(index), '0'*64, 'Compiled manifest seal changed')
    reject(compiled_contract, terrain, signature(HERE.parent / 'terrain-runtime/packs.json'),
           '0'*64, 'Review territory index or activation')
    reject(compiled_contract, loader, '&& !SceneProofEnabled', '&& false', 'Review compiled host guards')
    reject(compiled_contract, loader, 'GetArrayLength() != 0 ||', 'GetArrayLength() != 0 &&',
           'Review compiled host guards')
    reject(compiled_contract, host, 'compiled && NeedsSceneReview(plan)', 'false', 'Review compiled host guards')
    reject(compiled_contract, bridge, 'route.RequiresSceneProof) && !ExpansionQuestTrials.SceneProofEnabled',
           'false) && !ExpansionQuestTrials.SceneProofEnabled', 'Review compiled host guards')
    current = rows(doc(index)['quests'], 'questId')
    for q, invalid in [
        (67984, [{'seq': 255, 'scene': 9, 'i': 0}]),  # the next scene restores the screen
        (68081, [{'seq': 0, 'scene': 1, 'i': 49}]),   # a subsequent fade supersedes this one
        (67988, []),                                 # a reward can also end on a fade
        (70287, current[70287]['terminalFadeSites'] * 2),
        (67985, current[67985]['terminalFadeSites'][::-1]),
    ]:
        try:
            terminal_sites(current[q] | dict(terminalFadeSites=invalid))
        except ValueError as error:
            require(str(error) == f'Terminal fade mismatch {q}', f'Unexpected fade refusal {error}')
            refused += 1
        else:
            raise ValueError(f'Terminal fade mutation escaped {q}')
    # Reuse a single resolver pass for negative tests. Keep real dispatch,
    # files and the process environment untouched.
    profiles = read_module(PY / 'content_profiles.py')
    cities = profiles.continuation.CITIES
    known = profiles.arr_profile.PROFILES + profiles.continuation.PROFILES
    chain = rows(doc(MSQ / 'chain.json')['quests'])
    default = set(rows(doc(Q / 'playable.json')['quests'], 'questId'))
    def late_contract():
        late_arr_contract(chain)

    for quest, gate in ((70057, 'archon'), (69409, 'castrum'), (70058, 'finale'), (69421, 'thunder')):
        reject(late_contract, HOST / 'Program.cs', f'(id!={quest} || {gate}Trial)', 'true',
               f'Review conditional host admission {quest}')
    reject(late_contract, runs / 'ClientQuests.cs', 'q.Id==70057 && !log.Completed.Overlaps([66236,66237,66238])',
           'false', 'Review Archon prerequisites')
    reject(late_contract, PY / 'quest_trial.py', 'not thunder_route(q, root)', 'False', 'Review Thunder admission')
    reject(late_contract, runs / 'ClientQuests.cs', 'DawnEnabled => DawnRequested && RunService.ChaseEnabled',
           'DawnEnabled => DawnRequested', 'Review Dawn trial admission')
    reject(late_contract, HOST / 'QuestHost.cs', '(69412,"hand-over",156,255,1006530,4264514,4)',
           '(69412,"hand-over",156,255,1006530,4264514,5)', 'Review Dawn handover')
    reject(late_contract, PY / 'bridge_front.py', 'need[2989] = (418, None)', 'need[2989] = (345, None)',
           'Review Thunder phase model gate')
    reject(late_contract, CLIENT / 'duties/result-contracts/77.json', '"acceptsClear": false',
           '"acceptsClear": true', 'Review Thunder clear and return')
    ordered = route_stages(chain, default)
    overlays = {name: profiles.resolve({profiles.SELECTOR: name}) for name in profiles.PROFILES}
    check_arr_overlays(overlays, cities, known, ordered, default)
    for name, change, error_text in (
        ('uldah-council', None, 'Review named selections'),
        ('limsa-coast', {'OF_QB59_CONTEST': '1'}, 'Named switch leaked into limsa-coast'),
        ('gridania-vigil', {'OF_DUTY_VIGIL_TRIAL': '0'}, 'Review named profile gridania-vigil'),
        ('uldah-council', {'OF_QUEST_TRIAL': overlays['uldah-breakout']['OF_QUEST_TRIAL']},
         'Review named profile uldah-council'),
        ('uldah-council', {'OF_QB5060': '1'}, 'Review named profile uldah-council'),
        ('limsa-archon', {'OF_QB5060': '0'}, 'Review named profile limsa-archon'),
        ('gridania-archon', {'OF_QUEST_TRIAL': overlays['gridania-archon']['OF_QUEST_TRIAL'] + ',70057'},
         'Review named profile gridania-archon'),
        ('uldah-finale', {'OF_QUEST_TRIAL': overlays['uldah-finale']['OF_QUEST_TRIAL'] + ',66711'},
         'Review named profile uldah-finale'),
        ('gridania-finale', {'OF_DUTY_ULTIMA_TRIAL': '0'}, 'Review named profile gridania-finale'),
        ('limsa-finale', {'OF_QB5061': '0'}, 'Review named profile limsa-finale'),
        ('limsa-finale', {'OF_DUTY_THUNDER_TRIAL': '1'}, 'Review named profile limsa-finale'),
        ('gridania-finale', {'OF_CHASE': '1'}, 'Review named profile gridania-finale'),
        ('limsa-dawn', {'OF_DAWN': '0'}, 'Review named profile limsa-dawn'),
        ('uldah-dawn', {'OF_CHASE': '0'}, 'Review named profile uldah-dawn'),
        ('gridania-dawn', {'OF_QUEST_TRIAL': overlays['gridania-finale']['OF_QUEST_TRIAL']},
         'Review named profile gridania-dawn'),
        ('uldah-dawn', {'OF_QUEST_TRIAL': overlays['uldah-dawn']['OF_QUEST_TRIAL'] + ',69411'},
         'Review named profile uldah-dawn'),
        ('limsa-dawn', {'OF_THUNDER_PHASES': '1'}, 'Review named profile limsa-dawn'),
        ('thunder-check', None, 'Review named selections'),
        ('thunder-check', {'OF_QUEST_TRIAL': '66984,69421'}, 'Review independent thunder-check'),
        ('thunder-check', {'OF_QB5060': '1'}, 'Review independent thunder-check'),
        ('thunder-check', {'OF_DUTY_WIRE': DUTY_CHECKS['tamtara']['OF_DUTY_WIRE']},
         'Review independent thunder-check'),
        ('thunder-check', {'OF_DUTY_THUNDER_TRIAL': '0'}, 'Review independent thunder-check'),
        ('thunder-check', {'OF_THUNDER_PHASES': '1'}, 'Review independent thunder-check'),
        ('thunder-phases-check', None, 'Review named selections'),
        ('thunder-phases-check', {'OF_THUNDER_PHASES': '0'}, 'Review independent thunder-phases-check'),
        ('thunder-phases-check', {'OF_QUEST_TRIAL': '69410,69421'}, 'Review independent thunder-phases-check'),
        ('thunder-phases-check', {'OF_DUTY_THUNDER_TRIAL': '0'}, 'Review independent thunder-phases-check'),
        ('limsa-copperbell-check', {'OF_COPPERBELL_ARENA': '0'}, 'Review observation profile limsa-copperbell'),
        ('gridania-tamtara-check', {'OF_DUTY_CAST_TRIAL': '0'}, 'Review observation profile gridania-tamtara'),
        ('uldah-sastasha-check', {'OF_DUTY_HP_REFERENCE': '0'}, 'Review observation profile uldah-sastasha'),
        ('gridania-sastasha-check', {'OF_QUEST_TRIAL': '65781'}, 'Review observation profile gridania-sastasha'),
        ('limsa-tamtara-check', {'OF_CITY_FLIGHT_CONFIRM': '0'}, 'Review observation profile limsa-tamtara'),
        ('uldah-copperbell-check', {'OF_DUTY_WIRE': DUTY_CHECKS['tamtara']['OF_DUTY_WIRE']},
         'Review observation profile uldah-copperbell'),
    ):
        mutated = overlays.copy()
        if change is None:
            del mutated[name]
        else:
            mutated[name] = overlays[name] | change
        try:
            check_arr_overlays(mutated, cities, known, ordered, default)
        except ValueError as error:
            require(str(error) == error_text, f'Unexpected profile refusal {error}')
            refused += 1
        else:
            raise ValueError(f'Unexpected profile acceptance {name}')
    for q, change in ((66538, dict(prev=[66537])), (66540, dict(prevJoin='any')),
                      (70057, dict(prev=[66057])), (66711, dict(prev=[69409])),
                      (69410, dict(prev=[70058])), (66725, dict(prev=[69412]))):
        try:
            route_stages(chain | {q: chain[q] | change}, default)
        except ValueError as error:
            require(str(error) == f'Review ARR prerequisite {q}', f'Unexpected prerequisite refusal {error}')
            refused += 1
        else:
            raise ValueError(f'Unexpected prerequisite acceptance {q}')
    print(f'Offline coverage refusals: {refused} passed.')


def host_outcome(evidence, route):
    """Reconcile one isolated host trace with its contiguous manifest prefix."""
    q = route['id']
    progress, steps = evidence['progress'], route['steps']
    paid = evidence['paid']
    deny = {(r['test'], r['seq']) for r in evidence['refusals']}
    require(evidence['fault'] is None and evidence['registered'] is True and
            evidence['required'] == route['previous'] and evidence['historical'] == route['clears'] and
            evidence['level'] == route['level'] and q not in evidence['seeded'] and
            evidence['accepted'] is bool(progress) and len(progress) <= len(steps) and
            paid is (len(progress) == len(steps)) and paid is (evidence['blocker'] is None) and
            evidence['claimReplayRejected'] is paid, f'Inconsistent host outcome {q}')
    if progress:
        require(evidence['offerMapServed'] is True and evidence['characterReady'] is True and
                set(route['previous']) <= set(evidence['seeded']) and
                {('outside-range', 0), ('missing-prerequisite', 0)} <= deny, f'Unverified host offer {q}')
    for index, record in enumerate(progress):
        stage = steps[index]
        require(stage['op'] != 'blocked' and not stage['block'] and len(stage['sites']) == 1,
                f'Host advanced past blocked stage {q}')
        site, = stage['sites']
        following = steps[index + 1]['seq'] if index + 1 < len(steps) else None
        require((record['seq'], record['op'], record['zone'], record['instance'], record['scenes'], record['next']) ==
                (stage['seq'], stage['op'], site['territory'], site['instance'], site['scenes'], following) and
                0 <= record['distance'] <= 6 and ('wrong-instance', stage['seq']) in deny and
                ('cancelled', stage['seq']) in deny, f'Unexpected host operation {q}/{stage["seq"]}')
    if paid:
        pay = route['rewards']
        drops = pay['items'] + pay['optional'][:1]
        require(not pay['block'] and evidence['stoppedAt'] is None and ('repeat-claim', 255) in deny and
                evidence['gil'] == pay['gil'] and evidence['itemCount'] == sum(i['count'] for i in drops) and
                evidence['choice'] == (0 if pay['optional'] else None), f'Unverified host payout {q}')
    else:
        stop = steps[len(progress)]
        require(evidence['stoppedAt'] == stop['seq'] and bool(evidence['blocker']) and
                evidence['stoppedZone'] == (stop['sites'][0]['territory'] if stop['sites'] else None) and
                (stop['op'] != 'blocked' or evidence['blocker'] == 'manifest/' + stop['block']) and
                not any(evidence[k] for k in ('gil', 'experience', 'itemCount')), f'Unexpected host stop {q}')


def host_totals(entries):
    def denials(key):
        return sum(any(r['test'] == key for r in ev['refusals']) for ev in entries)
    middle = [sum(0 < p['seq'] < 255 for p in ev['progress']) for ev in entries]
    return dict(tested=len(entries), registered=sum(ev['registered'] for ev in entries),
                offerMapServed=sum(ev['offerMapServed'] for ev in entries),
                qualified=sum(ev['characterReady'] for ev in entries),
                deniedMissingPrerequisite=denials('missing-prerequisite'), deniedOutsideRange=denials('outside-range'),
                accepted=sum(ev['accepted'] for ev in entries), progressed=sum(bool(n) for n in middle),
                operations=sum(len(ev['progress']) for ev in entries), intermediate=sum(middle),
                paid=sum(ev['paid'] for ev in entries), replayDenied=sum(ev['claimReplayRejected'] for ev in entries),
                refusals=sum(len(ev['refusals']) for ev in entries),
                open=sum(ev['blocker'] is not None for ev in entries), faults=sum(ev['fault'] is not None for ev in entries))


DELTA_RUN = 'msq-host-0ca6661c2d974ee0b49b0339a01eae4f'
SUITE = ROOT / 'work/e27/suite'
DELTA_PIN = '4894d18978e6d7151d9df8afe9acc158eb241785c9af03292a442a25b30879e4'


def recorded_evidence(current):
    """Pin verified, compact receipts. Static checks need no local raw test output."""
    batch = doc(HERE / 'current.json').get('host_evidence', {}).get('batch')
    if batch is None or batch['run'] != DELTA_RUN:
        batch = host_summary(DELTA_RUN, current['batch'])
    require(pin(batch) == DELTA_PIN and batch['catalog_sha256'] == current['batch']['index_sha256'],
            'Refresh the host evidence separately for a changed catalog')
    crown = doc(HERE.parent / 'crown-host/evidence.json')
    require(pin(crown) == '8a45a45a8b2548ded7b2c192619dc47a4329d859f09e3518315dce33c0933478' and
            crown['stage'] == batch['stage'] and crown['release'] == batch['release'] and
            crown['profile'] == crown['applied']['selector'] == 'uldah-crown' and
            crown['applied']['trialCount'] == current['named_arr']['trial_counts'][crown['profile']] and
            crown['quest'] == ESCORT and crown['initialSeq'] == 7 and crown['liveClient'] is False and
            crown['simulatedInput'] and crown['positionAssist'] and crown['loadedAssembliesMatch'],
            'Review packaged crown evidence')
    start, entry, *waves, clear, back, arrival, report, saved = crown['milestones']
    require(start['initialCompleted'] == [66725] and not start['paid'] and entry['entered'] == crown['cfc'] == 66 and
            entry['zone'] == 1067 and entry['party'] == 8 and len(waves) == 5 and clear['MoogleFieldCleared'] and
            clear['awards'] == clear['updates'] == 1 and clear['after'] == 8 and back['returned'] == 152 and
            arrival['scene'] == 32 and arrival['after'] == report['seq'] == 255 and
            report['zone'] == 153 and report['scene'] == 35 and report['paidOnce'] and report['rejectedReplay'] and
            saved['closed'] and saved['paid'] == [ESCORT] and saved['firstClears'] == [66], 'Review crown milestones')
    return dict(batch=batch, crown=dict(
        source='../crown-host/evidence.json', release=crown['release'], profile=crown['profile'], checks=crown['checks'],
        quest=ESCORT, initial_sequence=start['start'], cfc=entry['entered'], party=entry['party'],
        returned_to=back['returned'], report=report, persisted=saved, simulated_input=True, position_assist=True,
        live_client=False))


def receipt(run, name, digest=None):
    require(re.fullmatch(r'msq-host-[0-9a-f]{32}', run), 'Expected a single MSQ result directory name')
    path = SUITE / 'results' / run / (name + '.json')
    require(path.resolve(strict=True) == path and 0 < path.stat().st_size <= 64_000_000, 'Invalid host summary path')
    raw = path.read_bytes()
    require(digest is None or hashlib.sha256(raw).hexdigest() == digest, f'Changed {name} evidence')
    return json.loads(raw)


def host_identity(result):
    stage, release = result['stage'], result['release']
    require(result['schema'] == 1 and result['mode'] in ('combined', 'all', 'delta') and
            re.fullmatch(r'v2-[a-z0-9_-]{6,40}', stage) and re.fullmatch(r'v2-[a-f0-9]{16}', release) and
            result['profile'] == 'chapters-batch', 'Expected a packaged batch run')
    meta = doc(SUITE / stage / 'package/manifest.json')
    modules = {'Reimagined.' + k + '.dll' for k in ('OriginalFront', 'Runs', 'Server', 'Combat', 'Geometry')}
    require(meta['release'] == release and result['modules'].keys() == modules and
            all(re.fullmatch('[a-f0-9]{64}', h) and meta['sha256'][name] == h
                for name, h in result['modules'].items()), 'Host module pins differ')
    profiles = read_module(PY / 'content_profiles.py')
    flags = profiles.resolve({profiles.CONTENT: 'chapters-batch', 'OF_LOCAL_SERVICES': 'systems'})
    wire = json.dumps(flags, separators=(',', ':'), sort_keys=True)
    require(result['profileHash'] in {hashlib.sha256((wire + eol).encode()).hexdigest() for eol in ('\n', '\r\n')},
            'Host profile differs')


def cumulative_counts(entries):
    result = host_totals(entries)
    for key in ('offerMapServed', 'qualified', 'deniedMissingPrerequisite', 'deniedOutsideRange', 'faults'):
        del result[key]
    for op in ('talk', 'interact'):
        result[op] = sum(p['op'] == op for ev in entries for p in ev['progress'])
    return result


def reconcile_delta(run):
    """Replace rows by ID. Carrying an older row never makes it a current release test."""
    summary = receipt(run, 'cumulative')
    delta = receipt(run, 'delta', summary['newEvidenceHash'])
    baseline = receipt(delta['baseline'], 'baseline', delta['baselineHash'])
    updated = receipt(run, 'baseline')
    prior = receipt(summary['priorResult'], 'summary', delta['priorEvidenceHash'])
    host_identity(delta)
    host_identity(prior)
    crown = doc(HERE.parent / 'crown-host/evidence.json')
    require(crown['release'] == delta['release'] and crown['stage'] == delta['stage'] and
            {m['name'] + '.dll': m['sha256'] for m in crown['modules']} == delta['modules'],
            'Crown and batch packages differ')
    require(delta['mode'] == 'delta' and summary['mode'] == 'cumulative-by-id' and
            summary['deltaResult'] == run and summary['crossRelease'] and summary['runSubsetOnly'] and
            prior['release'] != delta['release'] and prior['release'] == delta['priorRelease'] and
            delta['liveClient'] is summary['liveClient'] is False and not delta['includesUnchangedEvidence'] and
            delta['assistedPlacement'] and delta['syntheticScenes'] and
            not delta['removedRows'] and not delta['profileChanged'] and
            all(summary[k] == delta[k] for k in ('priorRelease', 'release', 'catalogHash', 'priorEvidenceHash',
                                                  'baselineHash', 'addedMaps')) and
            updated['evidenceHash'] == summary['newEvidenceHash'] and
            baseline['evidenceHash'] == delta['priorEvidenceHash'], 'Review delta scope or evidence chain')
    for mark, result in ((baseline, prior), (updated, delta)):
        require(all(mark[k] == result[k] for k in ('stage', 'release', 'modules', 'profileHash', 'catalogHash')),
                'Baseline provenance differs')
    old, new = rows(baseline['rows']), rows(updated['rows'])
    previous, changes = rows(prior['rows']), rows(delta['changes'])
    tested = rows([r['now'] for r in changes.values()])
    latest = previous | tested
    changed = {q for q in old if old[q]['hash'] != new[q]['hash']}
    require(old.keys() == new.keys() == previous.keys() == latest.keys() and
            changed == changes.keys() == tested.keys() == rows(delta['scope']).keys() == set(summary['targets']) and
            len(changed) == summary['changedCount'] == len(summary['targets']) and
            len(latest) - len(changed) == delta['skipped'] == summary['carriedForward'] and
            all(c['before'] == old[q] and c['now']['id'] == q for q, c in changes.items()),
            'Changed IDs, replacement rows or carried count differ')
    for index, events in ((old, previous), (new, latest)):
        for q, event in events.items():
            fact = index[q]
            require((fact['accepted'], fact['paid'], fact['blocker'], fact['stop'], fact['zone']) ==
                    (event['accepted'], event['paid'], event['blocker'], event['stoppedAt'], event['stoppedZone']),
                    f'Baseline outcome differs for {q}')
    require(host_totals(tested.values()) == delta['totals'] and host_totals(previous.values()) == prior['totals'] and
            cumulative_counts(previous.values()) == summary['prior'] and
            cumulative_counts(tested.values()) == summary['testedNow'] and
            cumulative_counts([previous[q] for q in changed]) == summary['replaced'] and
            cumulative_counts(latest.values()) == summary['latestById'] and
            summary['improvement'] == {k: v - summary['prior'][k] for k, v in summary['latestById'].items()} and
            summary['newlyPaid'] == sorted(q for q in changed if tested[q]['paid'] and not previous[q]['paid']) and
            not any(previous[q]['paid'] and not tested[q]['paid'] for q in changed), 'Delta totals differ')
    return delta, summary, prior, latest


def host_summary(run, current=None):
    """Read a full receipt or the specific evidence chain for a delta. No character I/O."""
    difference = run == DELTA_RUN
    if difference:
        result, summary, prior, entries = reconcile_delta(run)
    else:
        result = prior = receipt(run, 'summary')
        host_identity(result)
        entries = rows(result['rows'])
    require(prior['mode'] in ('combined', 'all') and prior['reserved'] == ESCORT and not prior['faults'],
            'Need a complete packaged host run without faults')
    stage, release = result['stage'], result['release']
    runtime = read_module(PY / 'msq_runtime.py')
    catalog = runtime.load_manifest(runtime.DIRECTORY)
    del catalog[ESCORT]
    if current is None:
        current = doc(HERE / 'current.json')['batch']
    require(result['catalogHash'] == runtime.INDEX_SHA256 == current['index_sha256'] and
            len(catalog) == current['selected'] == 723, 'Host manifest differs')
    verification = prior['verification']
    require(verification['host'] == 'Bridge.Load/Handle' and verification['liveClient'] is False and
            verification['network'] is False and verification['preparedCurrentObjective'] is False and
            all(verification[k] is True for k in ('assistedPlacement', 'syntheticSceneCompletions',
                                                  'syntheticPriorCompletions')), 'Review host test scope')
    require(entries.keys() == catalog.keys(), 'Incomplete host coverage')
    for q, evidence in entries.items():
        host_outcome(evidence, catalog[q])
    versions = (v for v, count in runtime.COUNTS.items() for _ in range(count - (v == '2x')))
    require(all(entries[q]['version'] == v for q, v in zip(catalog, versions, strict=True)),
            'Host version assignment differs')
    totals = host_totals(entries.values())
    count = cumulative_counts if difference else host_totals
    by_version = {v: count([r for r in entries.values() if r['version'] == v]) for v in runtime.COUNTS}
    if difference:
        require(by_version == summary['byVersion'], 'Cross-release version totals differ')
    else:
        require(totals == result['totals'] and by_version == result['byVersion'] and
                dict(Counter(r['blocker'] for r in entries.values() if r['blocker'])) == result['blockers'],
                'Host totals differ from individual outcomes')
    paid_ids = {q for q, ev in entries.items() if ev['paid']}
    whole = set(current['all_stages_ids'])
    require(paid_ids <= whole, 'Payout outside fully implemented stages')
    short = []
    for q, event in entries.items():
        steps = catalog[q]['steps']
        prefix = next((i for i, s in enumerate(steps) if s['op'] == 'blocked'), len(steps))
        if missing := prefix - len(event['progress']):
            require(missing > 0, f'Operation beyond batch prefix {q}')
            short.append(dict(quest=q, seq=event['stoppedAt'], territory=event['stoppedZone'],
                              blocker=event['blocker'], missing_operations=missing))
    require(totals['operations'] + sum(r['missing_operations'] for r in short) ==
            current['contiguous_prefix_operations'], 'Host operations differ from manifest prefixes')
    if difference:
        require([dict(id=r['quest'], seq=r['seq'], zone=r['territory'], reason=r['blocker'])
                 for r in sorted(short, key=lambda r: r['quest'])] == summary['unresolvedGeometry'],
                'Review unresolved host stops')
        evidence = dict(run=run, stage=stage, release=release, profile=result['profile'], catalog_sha256=result['catalogHash'],
                    delta_sha256=summary['newEvidenceHash'], prior_run=summary['priorResult'], prior_release=prior['release'],
                    prior_sha256=result['priorEvidenceHash'], tested_now=result['totals'], carried_forward=result['skipped'],
                    newly_paid=summary['newlyPaid'], cross_release_latest_by_id=summary['latestById'],
                    cross_release_by_version=by_version, earlier_stops=short,
                    all_stages_without_verified_payout=sorted(whole - paid_ids),
                    assisted_placement=True, synthetic_scenes=True, live_client=False)
        require(pin(evidence) == DELTA_PIN, 'Changed cross-release summary')
        return evidence
    return dict(run=run, stage=stage, release=release, profile=result['profile'], totals=totals,
                expected_prefix_operations=current['contiguous_prefix_operations'], earlier_stops=short,
                all_stages_without_verified_payout=sorted(whole - paid_ids), verification=verification)


def batch_test():
    """Small in-memory checks for the new projection only."""
    from copy import deepcopy
    runtime = read_module(PY / 'msq_runtime.py')
    loaded = runtime.load_manifest(runtime.DIRECTORY)
    chain = rows(doc(MSQ / 'chain.json')['quests'])
    complete = next(q for q, row in loaded.items() if all(not step['block'] for step in row['steps']))
    sample = {q: loaded[q] for q in (ESCORT, 66897, 66992, complete)}
    expected = set(sample)
    offers, reports, whole, _ = batch_stages(sample, expected, chain)
    require(offers == {66897, 66992, complete} and reports == {66992, complete} and whole == {complete},
            'An offer or isolated report was counted as a complete route')
    refused = 0

    def reject(check, reason):
        nonlocal refused
        try:
            check()
        except ValueError as exc:
            require(str(exc) == reason, f'Unexpected batch refusal {exc}')
            refused += 1
            return
        raise ValueError(f'Expected refusal {reason}')

    for q, seq, update, reason in (
        (ESCORT, 0, {'op': 'accept'}, 'Review reserved escort collision'),
        (ESCORT, 7, {'block': 'instance-entry'}, 'Review reserved escort collision'),
        (66992, 1, {'seq': 2}, 'Review batch sequence 66992'),
        (66992, 1, {'sites': [{}]}, 'Review batch sequence 66992'),
        (66897, 0, {'sites': []}, 'Review batch sequence 66897'),
        (66897, -1, {'op': 'complete'}, 'Review batch sequence 66897'),
    ):
        bad = deepcopy(sample)
        bad[q]['steps'][seq].update(update)
        reject(lambda: batch_stages(bad, expected, chain), reason)
    bad = deepcopy(sample)
    bad[complete]['rewards']['block'] = 'unverified'
    reject(lambda: batch_stages(bad, expected, chain), f'Review blocked batch reward {complete}')
    reject(lambda: batch_stages(sample, expected - {ESCORT}, chain), 'Review batch membership')
    bad = deepcopy(sample)
    bad[66992]['previous'] = []
    reject(lambda: batch_stages(bad, expected, chain), 'Review batch prerequisites 66992')
    for key, value in (('blocked', []), ('stopAt', 8)):
        quest = doc(Q / 'trial/66726.json')
        quest['trial'][key] = value
        reject(lambda: escort_boundary(quest), 'Review escort stop before CFC 66')
    quest = doc(Q / 'trial/66726.json')
    quest['steps'][-1]['scenes'][0]['scene'] = 1
    reject(lambda: escort_boundary(quest), 'Review crown return and report')
    quest = doc(Q / 'trial/66726.json')
    quest['trial']['continuation']['switch'] = 'OF_MOOGLE_ESCORT'
    reject(lambda: escort_boundary(quest), 'Review crown return and report')
    print(f'Batch projection: 3 distinct outcomes, {refused} refusals passed.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument('--write', action='store_true', help='Refresh current.json and report.md here')
    options.add_argument('--check', action='store_true', help='Read-only snapshot check (default)')
    options.add_argument('--host-summary', metavar='msq-host-GUID', help='Check a complete host summary or the pinned delta')
    parser.add_argument('--self-test', action='store_true', help='Verify refusals with in-memory source changes')
    parser.add_argument('--batch-only', action='store_true', help='Reuse pinned legacy checks and test new stages')
    options.add_argument('--sensitivity', action='store_true', help='Read-only single-source analysis against current snapshots')
    args = parser.parse_args()
    require(__debug__, 'Do not use -O')
    if args.host_summary is not None:
        require(not args.batch_only and not args.self_test, 'Keep host receipts separate from static tests')
        print(json.dumps(host_summary(args.host_summary), indent=2, ensure_ascii=False))
        return
    comparison = dict(verify=args.self_test) if args.sensitivity else None
    require(not args.batch_only or not (args.self_test or args.sensitivity), 'Keep batch checks separate')
    report, current = scan(include_current=True, sensitivity=comparison, reuse=args.batch_only)
    if args.batch_only:
        batch_test()
    if args.self_test:
        self_test()
    fixed = json.dumps(report, indent=2, ensure_ascii=False) + '\n'
    require(read(HERE / 'counts.json') == fixed, 'Check legacy index inputs. No baseline overwrite allowed.')
    outputs = {'current.json': json.dumps(current, indent=2, ensure_ascii=False) + '\n',
               'report.md': render(report, current)}
    for name, content in outputs.items():
        path = HERE / name
        require(path.resolve() == path, f'Refusing linked output {name}')
        if args.write:
            path.write_text(content, encoding='utf-8', newline='\n')
        elif not path.is_file() or read(path) != content:
            raise SystemExit(f'{name} differs. Check integration changes before refreshing snapshots.')
    if comparison is not None:
        print(json.dumps(comparison, sort_keys=True))
    info = current['all']
    print(f"MSQ {info['total']}, catalog {info['default']}, ARR trial sources {info['trial_source']}, "
          f"expansion trials {info['expansion_trial']}, legacy exclusions {info['legacy_host_deny']}, "
          f"batch offers {info['batch']}, all batch stages {info['batch_all_stages']}, "
          f"compiled {info['compiled_standard']} original + {info['compiled_proof']} supplemented, "
          f"terminal fade {info['terminal_fade_routes']} routes/{info['terminal_fade_sites']} sites, "
          f"scene gate {info['compiled_scene_gate']}, "
          f"source entries {info['source_entries']}, ID graph {info['source_id_closure']}, "
          f"prerequisite ceiling {info['prerequisite_upper_bound']}, recorded host evidence only. Snapshots {'updated' if args.write else 'match'}.")


if __name__ == '__main__':
    main()
