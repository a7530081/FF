"""Verified expansion routes. No journal mutation, scene playback or host I/O here."""
from functools import lru_cache
import hashlib
import json
import os
import re

SWITCH = 'OF_EXPANSION_ROUTES'
GATES = (SWITCH, 'OF_EXPANSION_TERRAIN', 'OF_SCENES_NEW', 'OF_E27_EXPANSION_NPCS')
PROOF = 'OF_EXPANSION_SCENE_PROOF'
MANIFEST_SHA256 = '0ff0902f76b6546d6ff4359707a718ce404fae55e9d9d475670acb16ac4c0119'


def _requires_proof(route):
    """Overlay ownership and unconfirmed screen recovery are independent risks."""
    overlay, sites = route.get('requiresSceneProof'), route.get('terminalFadeSites')
    if (type(overlay) is not bool or not isinstance(sites, list)
            or any(not isinstance(site, dict) or site.keys() != {'seq', 'scene', 'i'}
                   or any(type(value) is not int or value < 0 for value in site.values())
                   for site in sites)):
        raise ValueError('invalid scene proof metadata')
    return overlay or bool(sites)


def enabled(route=None):
    if not all(os.environ.get(gate) == '1' for gate in GATES):
        return False
    if route is None:
        return True
    try:
        return not _requires_proof(route) or os.environ.get(PROOF) == '1'
    except ValueError:
        return False


def manifest(data, read):
    return _manifest(data, read, MANIFEST_SHA256) if enabled() else {}


def _manifest(data, read, digest):
    raw = read(data / 'expansion-routes.json')
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError('unreviewed expansion routes')
    doc = json.loads(raw)
    if doc['schema'] != 1 or not isinstance(doc['quests'], list):
        raise ValueError('wrong route schema')
    result = {}
    for route in doc['quests']:
        qid = route['questId']
        if type(qid) is not int or qid <= 0 or qid in result:
            raise ValueError('invalid route identity')
        result[qid] = route
    return result


@lru_cache(maxsize=1)
def _groups(data, read, digest):
    # enabled() is queried frequently. Only cache identifiers, never install from this index.
    rows = _manifest(data, read, digest)
    return tuple(rows), tuple(q for q, r in rows.items() if not _requires_proof(r))


def identifiers(data, read, reserved=False):
    if not enabled():
        return ()
    all_ids, basic = _groups(data, read, MANIFEST_SHA256)
    return all_ids if reserved or os.environ.get(PROOF) == '1' else basic


def check_route(route):
    if (not enabled(route) or type(route['questId']) is not int or route['questId'] <= 0
            or not re.fullmatch(r'e28-xdef-(hw|sb|shb|ew|dt)-[0-9]+', route['lane'])):
        raise ValueError('invalid expansion route')


def verify(route, xdef, scenes, msq, script, native_id):
    """Bind each row to its own reviewed sources, separately from the legacy bundle."""
    if (hashlib.sha256(b'\0'.join((xdef, scenes, msq))).hexdigest() != route['sourceSha256']
            or hashlib.sha256(script).hexdigest() != route['storySceneSha256']):
        raise ValueError('route source mismatch')
    quest = json.loads(msq)
    req = quest['requirements']
    steps = route['steps']
    if (quest['id'] != route['questId'] or quest['nativeId'] != native_id
            or req['classJobLevel'] != route['level'] or req['classJobCategory']['id'] != 142
            or req['previousQuestJoinMeaning'] != 'all' or req.get('questLock') or req.get('acceptChecks')
            or [q['id'] for q in req['previousQuests']] != route['previous']
            or [item['itemId'] for item in quest['rewards']['optionalItems']] != route['optionalItems']
            or [s['op'] for s in steps] != ['accept'] + ['talk'] * (len(steps) - 2) + ['complete']
            or steps[0]['seq'] != 0 or steps[-1]['seq'] != 255
            or [s['seq'] for s in steps] != sorted({s['seq'] for s in steps})
            or 'original' in steps[0]
            or any(('original' in s) != ('interaction' in s) for s in steps)
            or any('original' in s for s in steps) != route['requiresSceneProof']):
        raise ValueError('route progression mismatch')
    for actor, step in ((quest['issuer'], steps[0]), (quest['target'], steps[-1])):
        if (actor['id'] != step['npc'] or actor['placement']['levelId'] != step['instance']
                or actor['placement']['territoryId'] != step['territory']):
            raise ValueError('route actor mismatch')


def _overlay(row, base, unused, scripts):
    """Add only consecutive, previously unassigned scenes at the same NPC and objective."""
    original, it = row['original'], row['interaction']
    scenes, numbers = it['scenes'], row['scenes']
    roles = tuple(s['role'] for s in scenes)
    plan = [dict(scene=n, playAfter=numbers[i-1] if i else None, when=None) for i, n in enumerate(numbers)]
    if row['op'] == 'complete':
        patterns = (('cutscene', 'reward'), ('talk', 'reward'), ('talk', 'cutscene', 'reward'))
        anchor = -1
    else:
        patterns = (('talk', 'talk'),)
        anchor = 0
    if (roles not in patterns or [scenes[anchor]] != base['scenes']
            or any(row[k] != original[k] for k in ('seq', 'op', 'npc', 'instance', 'territory', 'position'))
            or numbers != [s['scene'] for s in scenes] or numbers != list(range(numbers[0], numbers[-1]+1))
            or row['playPlan'] != plan or it != dict(base, scenes=scenes, headScene=numbers[0],
                                                     playPlan=plan, hasCutscene=bool(row['cutscenes']))):
        raise ValueError('invalid scene order or placement')
    for scene in scenes:
        n = scene['scene']
        if n == base['headScene']:
            continue
        calls = scripts[n]
        methods = [s['method'] for s in calls]
        returns = [s for s in calls if s['method'] == 'return']
        if (unused.pop(n) != scene['role'] or scene['role'] not in ('talk', 'cutscene')
                or scene['isCutscene'] is not (scene['role'] == 'cutscene')
                or scene['returns'] != [dict(cond=None, args='[]')] or scene['reward']
                or scene['handsOverItems'] or scene['startsQuestBattle'] or scene['fadeOutWithoutFadeIn']
                or len(returns) != 1 or returns[0]['args'] != [] or returns[0].get('condition')
                or ('PlayCutScene' in methods) != scene['isCutscene']
                or any('Warp' in method or method in ('QuestCompleted', 'QuestReward') for method in methods)):
            raise ValueError('unverified scene extension')
    return it


def _terminal_fade_sites(rows, scripts):
    """Follow the selected scene order per click. Skip and EventFinish do not prove a fade-in."""
    sites = []
    for row in rows:
        last = None
        for scene in row['scenes']:
            returned = False
            for i, call in enumerate(scripts[scene]):
                method = call['method']
                if method == 'return':
                    returned = True
                elif method in ('FadeIn', 'FadeOut'):
                    if (returned or call.get('condition') is not None or call.get('kind') != 'fade'
                            or type(call.get('i')) is not int or call['i'] != i):
                        raise ValueError('ambiguous scene fade')
                    last = dict(seq=row['seq'], scene=scene, i=i) if method == 'FadeOut' else None
                elif call.get('kind') == 'fade':
                    raise ValueError('unsupported scene fade')
            if not returned:
                raise ValueError('missing scene return')
        if last is not None:
            sites.append(last)
    return sites


def project(route, selected, raw, doc):
    """Verify per-step clip ownership. No promotion of a talk to an independent reward."""
    unused = {s['scene']: s['role'] for s in doc['unusedScenes']}
    scripts = {s['scene']: s['steps'] for s in raw['scenes']}
    if (len(scripts) != len(raw['scenes']) or any(type(n) is not int or not 0 <= n <= 65535 for n in scripts)
            or _terminal_fade_sites(route['steps'], scripts) != route['terminalFadeSites']):
        raise ValueError('terminal fade evidence mismatch')
    for i, row in enumerate(route['steps']):
        if 'original' in row:
            selected[i] = _overlay(row, selected[i], unused, scripts)
        items = selected[i]['scenes']
        if ([s['scene'] for s in items if s['isCutscene']] != row['cutscenes']
                or any(bool(s['cutscenes']) != s['isCutscene'] for s in items)):
            raise ValueError('unverified clip ownership')
        if not row['cutscenes']:
            if row.get('clipIds'):
                raise ValueError('clip without scene')
            continue
        scene, = row['cutscenes']
        clip_id, = row['clipIds']
        item, = [s for s in items if s['isCutscene']]
        clip, = item['cutscenes']
        call, = [s for s in scripts[scene] if s['method'] == 'PlayCutScene']
        define = clip['define']
        if (item['role'] not in ('cutscene', 'reward') or type(clip_id) is not int or clip_id <= 0
                or clip['id'] != clip_id or call.get('condition') or call['cutsceneIds'] != [clip_id]
                or call['args'] != [dict(define=define)] or raw['defines'][define]['value'] != clip_id):
            raise ValueError('route clip mismatch')
    for n, role in unused.items():
        call, = scripts[n]
        if role != 'empty-handler' or call['method'] != 'return' or call['args'] != [] or call.get('condition'):
            raise ValueError('unassigned scene')


def valid_scene(qid, row, it, run, seen):
    """Compare the live SceneRun to the verified interaction, including previously returned clips."""
    previous = [n for n in seen if n in row['cutscenes']]
    return (run.q == qid and run.handler == qid and run.npc == row['npc']
            and run.it == it and run.plan == row['playPlan']
            and run.by_scene == {s['scene']: s for s in it['scenes']}
            and (run.outcome.get('cutsceneDone') == previous if previous else 'cutsceneDone' not in run.outcome))


def confirm_reward(run, result, args):
    """A reward carrying its own clip has no separate cutscene return in SceneRun."""
    raw_choice = args[1] if len(args) == 2 else 0
    if (not run.done or result.finished != [run.q] or not args or args[0] != 1
            or run.outcome.get('rewardTaken') is not True or run.outcome.get('rewardChoice') != raw_choice
            or len(result.rules) != 1 or result.rules[0].get('op') != 'complete'
            or result.rules[0].get('questId') != run.q or result.rules[0].get('choice') != raw_choice):
        return False
    reward = run.it['scenes'][-1]
    if reward['isCutscene']:
        if 'cutsceneDone' in run.outcome:
            return False
        run.outcome['cutsceneDone'] = [reward['scene']]
    return True
