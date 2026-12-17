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
    while True:
        more = set()
        for i in allowed - seen:
            row = chain[i]
            test = any if row['prevJoin'] == 'any' else all
            if not row['prev'] or test(({p} | aliases.get(p, set())) & seen for p in row['prev']):
                more.add(i)
        if not more:
            return seen
        seen |= more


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
            'if (id is 69546 or 69550 && !ExpansionQuestTrials.SceneProofEnabled) return false' in bridge,
            'Review 5.x host switches')
    require('proof.prepare(routes, docs, _read)' in client and 'proof.valid_scene(qid, row, run, scene)' in client and
            'not proof.confirm_reward(run, result, args)' in client and "completed != row['cutscenes']" in client and
            'played.Where((v,i)=>!Integer(v,site.Scenes[i])).Any()' in bridge and
            'm["cutsceneDone"] is not JsonArray {Count:1} done || !Integer(done[0],requiredScene)' in bridge and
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


def scan():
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
            ('OF_QUEST_TRIAL', 'OF_ARR_PROFILE', 'OF_EXPANSION_QUEST_TRIAL')), 'Check launcher defaults')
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
    require('_ when q == 66347 && name != "abandon"' in ops and 'qb59-outcome-unavailable' in ops,
            'Recheck QB59 outcome and operation gate')
    require(presets <= (trial - banned) & arr, 'ARR presets changed')
    routes = reviewed(lanes, host)
    expansion = set(routes)
    require(not (default & trial or (default | trial) & expansion), 'Overlapping delivery modes')
    require(banned <= trial, 'Review missing host exclusions')
    selectable = (trial | expansion) - banned
    screened, zone_gaps, trial_zones, served, items = screen(simple, scenes, lanes, routes, banned)
    matched = {i for i, reason in screened.items() if reason == 'match'}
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
    frontier = set()
    for i in msq - available:
        previous = chain[i]['prev']
        gate = any if chain[i]['prevJoin'] == 'any' else all
        if not previous or gate(({p} | aliases.get(p, set())) & reachable for p in previous):
            frontier.add(i)
    require(all((Q / 'scenes' / f'{i}.json').is_file() for i in statuses['arr_no_source']),
            'Recheck ARR gap scenes')

    def tally(members):
        return {'total': len(members), **{k: len(v & members) for k, v in (statuses | overlays).items()}}
    linked = {i for i in expansion if set(chain[i]['prev']) <= expansion | default}
    return {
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


def ids(values):
    return '、'.join(map(str, values)) or '無'


def render(report):
    total = report['all']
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
        f"共 {total['total']:,} 個主線 ID。預設目錄登錄 {total['default']} 筆，另有 "
        f"{total['trial_source']} 筆 ARR 試驗來源未遭主機直接排除、{total['expansion_trial']} 筆資料片指定試驗。"
        f"合計 {total['source_entries']} 筆有登錄或可選來源，仍有 {total['unregistered']} 筆未接入。"
        "前置、角色條件、場景與副本仍會逐項檢查。本表不代表實機通關。",
        '',
        '## 各版本的互斥分類',
        '',
        '| 版本 | 主線 | 預設登錄 | ARR 試驗來源 | 資料片指定試驗 | 主機排除 | ARR 缺入口 | 待審候選 | 僅資料片定義 |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|',
    ]
    columns = ('total', 'default', 'trial_source', 'expansion_trial', 'host_deny', 'arr_no_source',
               'candidate', 'xdef_only')
    for version, row in (report['versions'] | {'合計': total}).items():
        lines.append('| ' + version + ' | ' + ' | '.join(str(row[k]) for k in columns) + ' |')
    lines += [
        '',
        f"- playable.json 共 {report['catalog_entries']} 筆，其中 {report['catalog_entries'] - total['default']} 筆在主線之外。"
        f"主線試驗檔 {total['trial_file']} 筆加上 {total['special_source']} 筆特殊載入來源，已扣除主機明確排除的 {total['host_deny']} 筆才計入 ARR 試驗。",
        "- 65902、65905 同時受前端 quest_trial.py 與主機 Program.cs 排除，各計一次。"
        "65620 的前端與規則載入器均核對副本 79。第 4 段才接受 377 區通關，第 5 段要回到 155 區。"
        "結果表仍標為未登錄，主機也排除此任務。三筆均在表內的主機排除欄。",
        f"- Play-Trial.cmd 一般路徑開啟新場景，沒有直接選取 ARR 設定組或資料片試驗。"
        f"OF_ARR_PROFILE 的 {report['profiles']} 組設定合併去重僅涵蓋 {total['preset_union']} 個試驗 ID。"
        f"獨立的 arr-continuation 有 {report['continuation_profiles']} 組，另涵蓋 {total['continuation_added']} 個試驗 ID，止於 66346。"
        "其他來源另需逐筆檢查 OF_QUEST_TRIAL、戰鬥、地形和事件條件。",
        f"- 若完全不帶開關，依 event_flow.py 的舊場景與能力篩選，{total['no_flag_scene_cap_pass']} 個預設主線 ID 通過兩項靜態條件。"
        "此情境與 Play-Trial.cmd 的設定不同。",
        '',
        '## 主線斷點與優先順序',
        '',
        f"- 依 chain.json 的 all / any、playable.json 的別名逐輪合併。只算預設 ID 可串 {total['default_id_closure']} 筆。"
        f"再計入全部未排除的試驗來源，依賴圖可串 {total['source_id_closure']} 筆。"
        "不同起始城、互斥分支與設定組合併計算，僅檢查前置 ID，未代入角色、職業或通關結果。",
        f"- 66347 的 QB59 勝負尚未驗證，QuestHost 目前只接受放棄。從前置圖排除它後只剩 "
        f"{total['excluding_qb59_closure']} 筆可能串起。此數仍未扣除其他執行條件。"
        "後段用預置進度重播，不能當作自然連續通關。",
        f"- 第一批缺入口的 ID 為 {ids(cases['frontier'])}。2.0 未串起的 ID 為 {ids(cases['remaining_arr_20'])}。",
        f"- ARR 缺入口的 {total['arr_no_source']} 筆為 {ids(cases['arr_no_source'])}。"
        "皆有場景索引，仍缺正式登錄或一般試驗載入入口。不能單憑場景檔推定任務條件已完成。",
    ]
    for i, more in report['closure_gain_if_formalized'].items():
        lines.append(f"- 若 {i} 經驗收並正式接入，僅按前置圖可多串 {len(more)} 筆，含該任務本身。"
                     "這是記憶體內的圖計算，沒有授予任務或更動進度。")
    lines += [
        '',
        '## 資料片的可選接入',
        '',
        f"- 資料片 {total['scene_index']} 筆有場景索引，{total['definition_complete']} 筆定義標為完整。"
        f"其中 {total['simple']} 筆符合單一前置且只需對話或過場的初篩。"
        f"依序排除主機禁用 {score.get('host_deny', 0)} 筆、非單一 NPC {score.get('target', 0)} 筆、"
        f"扣除專用地圖試驗後仍缺區域的 {score.get('zone', 0)} 筆。符合現有檢查 {score.get('match', 0)} 筆，"
        f"{candidates}。",
        f"- {total['conversation_trial']} 筆對話或過場試驗沿用原清單。{total['interaction_trial']} 筆需交件或動作的試驗，"
        f"每筆三個階段。另有 {total['field_trial']} 筆野外試驗，每筆四個階段。這四筆均獨立核對，不計入上列單一 NPC 篩選。",
        f"- 若只缺一個區域索引，最值得先重查的三區為 {zone_head or '無'}。"
        "這只統計缺少哪些區域，補地形後仍要檢查 NPC、場景、獎勵與前置。",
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
        '- 69546、69550 尚未實機。觀察完整播放、跳過與取消後的回覆順序，69546 回報前取消應保留領獎資格，69550 回報應只出現 11。',
        '- 67778 第 2 段觀察兩段演出能否依序播完、回到交付階段。',
        '- 67149 確認 397 往返 398、三次互動、四段場景及五選一獎勵。',
        '- 67121 與 67122 尚未實機。觀察擊殺後的任務道具數量、交件回覆與取消重開後的道具狀態。',
        '- 67128 與 67129 尚未實機。觀察三處互動順序、敵人出場、各組清除後計數，接著核對動作回覆、目標提示及重登後計數。',
        '',
        '## 重跑',
        '',
        '在本目錄執行 `python -I -S -B -X utf8 scan.py --check --self-test`。預設只讀，比對 counts.json 與本報告。'
        '反例只在記憶體替換設定、來源摘要、場景順序、回覆值與副本條件，確認錯誤資料會被拒絕。'
        '更新快照時加 `--write`，只會更新本目錄的兩份輸出。'
        '使用專案現有 Python 3.10 以上版本，保留斷言。沒有啟動客戶端或服務，也不讀存檔。',
        '',
        '索引以 data/story/msq/chain.json 為母表。2.x 採 work/codex/arr-post/scope.json，'
        '資料片採 data/original-client/quests/e28-xdef-*/register.json。'
        '接入核對依據為 Program.cs 的 QuestTrialIds 過濾、QuestTrial.cs、quest_trial.py、'
        'QuestHost.cs、arr-continuation/continuation.py、ExpansionQuestTrials.cs、Territories.ReviewedField.cs、'
        'ExpansionInteractions.cs、ExpansionFieldObjectives.cs、FieldWorld.Supply397.cs、ExpansionQuestBridge.cs、'
        'ExpansionFieldBridge.cs、expansion_quests.py、expansion_fields.py、expansion_scene_proof.py、'
        'scene-review-5x/verify.py、expansion-sites/sites.json 與 expansion-quest/verify_plans.py。',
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
    reject(scene_contract, bridge, '!Integer(done[0],requiredScene)', 'false', 'Review 5.x completion proof')
    reject(scene_contract, host, 'scenes is [8,9]', 'scenes is [9,8]', 'Review 5.x server return 69546,255')
    reject(scene_contract, host, 'scenes is [11]', 'scenes is [11,12]', 'Review 5.x server return 69550,255')
    for key, scene, clip in (('69546,1', 4, 2430), ('69546,255', 9, 2431), ('69550,1', 5, 2436)):
        reject(scene_contract, bridge, f'({key}) => {scene},', f'({key}) => {clip},',
               f'Review 5.x server return {key}')
    print(f'Offline coverage refusals: {refused} passed.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument('--write', action='store_true', help='Refresh counts.json and report.md here')
    options.add_argument('--check', action='store_true', help='Read-only snapshot check (default)')
    parser.add_argument('--self-test', action='store_true', help='Verify refusals with in-memory source changes')
    args = parser.parse_args()
    require(__debug__, 'Do not use -O')
    report = scan()
    if args.self_test:
        self_test()
    outputs = {'counts.json': json.dumps(report, indent=2, ensure_ascii=False) + '\n',
               'report.md': render(report)}
    for name, content in outputs.items():
        path = HERE / name
        require(path.resolve() == path, f'Refusing linked output {name}')
        if args.write:
            path.write_text(content, encoding='utf-8', newline='\n')
        elif not path.is_file() or read(path) != content:
            raise SystemExit(f'{name} differs. Check integration changes before refreshing snapshots.')
    info = report['all']
    print(f"MSQ {info['total']}, catalog {info['default']}, ARR trial sources {info['trial_source']}, "
          f"expansion trials {info['expansion_trial']}, host exclusions {info['host_deny']}, "
          f"candidate IDs {info['candidate']}. Snapshots {'updated' if args.write else 'match'}.")


if __name__ == '__main__':
    main()
