"""Check an offline dialogue route against its XDEF, dispatch, MSQ and local scene script.

Only ordinary dialogue is supported here. Non-advancing NPC dialogue is counted
separately. An unused nonempty handler is not safe to drop, even when the
dispatch table calls it 'talk' and there are no external movie files.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re

DATA = Path(__file__).resolve().parents[2] / 'data'
READ_ERRORS = (AttributeError, IndexError, KeyError, OSError, TypeError, ValueError, RecursionError)


class _Mismatch(ValueError):
    pass


def _require(ok, reason):
    if not ok:
        raise _Mismatch(reason)


def _read(path):
    _require(path.resolve(strict=True) == path and path.is_file()
             and 0 < path.stat().st_size <= 2_000_000, 'bad-source')
    return path.read_bytes().removeprefix(b'\xef\xbb\xbf').replace(b'\r\n', b'\n')


def _sources(route):
    q, lane = route['questId'], route['lane']
    _require(type(q) is int and 10000 <= q <= 99999 and
             re.fullmatch(r'e28-xdef-(?:hw|sb|shb|ew|dt)-[1-9][0-9]?', lane), 'bad-selector')
    x = DATA / 'original-client' / 'quests' / lane
    name = f'{q}.json'
    raw = tuple(_read(p / name) for p in (x, x/'scenes', DATA/'story/msq/quests', DATA/'story/scenes'))
    return tuple(json.loads(s) for s in raw), hashlib.sha256(b'\0'.join(raw)).hexdigest()


def _scene_id(value):
    _require(type(value) is int and 0 <= value <= 65535, 'bad-scene')
    return value


def _check_steps(route, x, dispatch, script):
    steps = route['steps']
    seqs = [row['seq'] for row in steps]
    _require(len(steps) >= 2 and seqs == [*range(len(steps)-1), 255] == dispatch['sequences']
             and dispatch['readiness']['mappedForPlay'] is True, 'sequence')
    selected = {}
    for row, source in zip(steps, x['steps'], strict=True):
        seq = row['seq']
        kind = 'accept' if seq == 0 else 'report' if seq == 255 else 'talk'
        target, = source['targetEnpc']
        action, = (a for a in source['interactions'] if a['completesStep'])
        it, = (t for t in dispatch['interactions'] if t['sequence'] == seq and t['completesStep'])
        actor = it['actor']
        _require(seq == source['seq'] and source['type'] == it['stepType'] == kind and
                 row['op'] == ('complete' if seq == 255 else kind) and
                 row['npc'] == target['enpcBaseId'] == action['actorId'] == actor['id'] ==
                 script['defines'][actor['define']]['value'] and
                 row['instance'] == target['levelRow'] and row['territory'] == target['territoryId']
                 and row['position'] == target['position'], 'actor-or-step')
        played = [_scene_id(p['scene']) for p in it['scenes']]
        if seq == 255:
            last = it['scenes'][-1]
            _require(last['role'] == 'reward' and last.get('completed', True) is True and
                     last['reward'] is True, 'final-reward')
        _require(played and played == row['scenes'] == [p['scene'] for p in row['playPlan']]
                 and row['playPlan'] == it['playPlan'] == action['playPlan'] and
                 row['cutscenes'] == [p['scene'] for p in it['scenes'] if p['isCutscene']]
                 and it['headScene'] == played[0], 'play-plan')
        for scene in it['scenes']:
            n = scene['scene']
            _require(n not in selected, 'duplicate-selected-scene')
            selected[n] = (seq, scene)
    return selected


def terminal_fade_sites(steps, script):
    """Record the last fade within each click, in playback order.

    A later actor is a separate interaction. A FadeIn earlier in the current
    scene or a Skip hint cannot establish screen recovery after the click.
    Reject ambiguous control flow even when the order looks plausible.
    """
    raw = {_scene_id(s['scene']): s['steps'] for s in script['scenes']}
    _require(len(raw) == len(script['scenes']), 'duplicate-scene')
    exits = []
    for step in steps:
        last = None
        for scene in step['scenes']:
            returned = False
            for call in raw[_scene_id(scene)]:
                method = call['method']
                if method == 'return':
                    returned = True
                elif method in ('FadeIn', 'FadeOut'):
                    _require(not returned and not call.get('condition') and
                             type(call['i']) is int and call['i'] >= 0, 'ambiguous-fade')
                    last = (dict(seq=step['seq'], scene=scene, i=call['i'])
                            if method == 'FadeOut' else None)
        if last is not None:
            exits.append(last)
    return exits


def _inspect(route, x, mapped, book, script):
    q = route['questId']
    _require(q == x['questId'] == mapped['questId'] == book['id'] == script['questId'] and
             x['nativeId'] == mapped['nativeId'] == book['nativeId'] == script['nativeId'], 'source-id')
    _require(script['decode']['stats']['unknown_ops'] == 0, 'incomplete-decode')
    picked = _check_steps(route, x, mapped, script)
    scenes = {_scene_id(s['scene']): s for s in script['scenes']}
    _require(len(scenes) == len(script['scenes']), 'duplicate-source-scene')
    assigned = [_scene_id(p['scene']) for t in mapped['interactions'] for p in t['scenes']]
    _require(len(assigned) == len(set(assigned)) and set(assigned) <= scenes.keys(), 'dispatch')
    unused = sorted(scenes.keys() - set(assigned))
    _require(unused == sorted(s['scene'] for s in mapped['unusedScenes']), 'unused-index')
    sheet = {(c['instruction'], c['cutsceneId']) for c in book['cutscenes']}
    # Earlier XDEF rows used "define" for the same MSQ instruction key.
    _require(sheet == {(c.get('instruction', c.get('define')), c['cutsceneId']) for c in x['cutscenes']},
             'clip-sheet')
    unmatched, empty, clips, risks, called = [], [], [], [], set()
    journal = []
    report_scene = route['steps'][-1]['scenes'][-1]
    for n, scene in sorted(scenes.items()):
        calls = scene['steps']
        if n in unused:
            if len(calls) == 1 and calls[0]['method'] == 'return' and calls[0]['args'] == [] and not calls[0].get('condition'):
                empty.append(n)
            else:
                unmatched.append(n)
                risks.append(f'unmapped-scene:{n}')
        ids = []
        for call in calls:
            method = call['method']
            if method in ('QuestReward', 'QuestCompleted', 'QuestOffer', 'QuestAccepted'):
                journal.append(method)
                expected = 255 if method in ('QuestReward', 'QuestCompleted') else 0
                _require(n in picked and picked[n][0] == expected and (expected == 0 or n == report_scene),
                         'out-of-stage-journal-operation')
            if method != 'PlayCutScene':
                continue
            ref = call['args'][0]
            # The older decoder emitted an expression for a direct p0 constant.
            # Permit a single identifier, never evaluate the encoded expression.
            if 'define' in ref:
                key = ref['define']
            else:
                direct = re.fullmatch(r'p0\.([A-Za-z_][A-Za-z_0-9]*)', ref['expr'])
                _require(direct is not None, 'indirect-clip')
                key = direct.group(1)
            clip, = call['cutsceneIds']
            _require(type(clip) is int and clip > 0 and (key, clip) in sheet and
                     script['defines'][key]['value'] == clip, 'clip-binding')
            if call.get('condition') or len(call['args']) != 1:
                risks.append(f'conditional-clip:{n}')
            called.add((key, clip))
            ids.append(clip)
        if ids:
            clips.append(dict(scene=n, seq=picked[n][0] if n in picked else None,
                              clipIds=ids, lines=scene['lines']))
            if n not in picked:
                risks.append(f'omitted-clip:{n}')
        if n in picked:
            entry = picked[n][1]
            _require(entry['isCutscene'] is bool(ids) and
                     ids == [c if type(c) is int else c['id'] for c in entry['cutscenes']], 'clip-order')
    if journal != ['QuestOffer', 'QuestAccepted', 'QuestReward', 'QuestCompleted']:
        risks.append('unexpected-journal-sequence')
    if called != sheet:
        risks.append('unresolved-clip-reference')
    return dict(questId=q, ok=not risks, risks=risks, clips=clips, unmapped=unmatched,
                empty=empty, secondary=len(assigned)-len(picked))


def audit(route):
    """Return a JSON-safe report. The source manifest and route are never modified."""
    try:
        docs, _ = _sources(route)
        return _inspect(route, *docs)
    except READ_ERRORS as exc:
        return dict(questId=route.get('questId') if isinstance(route, dict) else None,
                    ok=False, risks=[str(exc) if isinstance(exc, _Mismatch) else
                                     'invalid-source-or-plan:' + type(exc).__name__],
                    clips=[], unmapped=[], empty=[], secondary=0)


# The actor, final objective and launch/return scripts have been reviewed together.
# This pins the normalized XDEF, dispatch, MSQ and native script in _sources order.
# The source supports a candidate order but does not establish on-click behavior.
_TRIALS = {
    67984: (9, 1383, 1019466, 6708349, 635,
            'be04b43e89bd2aa7aae97c683bfa4e9e9da46c29c797b18d9bceb7e87893121e'),
    67988: (5, 1385, 1020304, 6829367, 612,
            '6167d7be91aed8d1e1c9394602855b7d85be44818aab2b08d1ace5426106dd18'),
}


def trial_overlay(route):
    """Return a separate opt-in report step and scene_flow interaction, or None.

    No implicit approval. The caller must require the first clip-only return and
    the separate reward confirmation, keeping the original journal on cancellation.
    """
    try:
        q = route['questId']
        if q not in _TRIALS or route['lane'] != 'e28-xdef-sb-1':
            return None
        first, clip, npc, instance, zone, expected = _TRIALS[q]
        last = first + 1
        docs, digest = _sources(route)
        if digest != expected:
            return None
        x, mapped, book, script = docs
        check = _inspect(route, *docs)
        if check['risks'] != [f'unmapped-scene:{first}', f'omitted-clip:{first}']:
            return None
        row = route['steps'][-1]
        it, = (deepcopy(t) for t in mapped['interactions'] if t['sequence'] == 255 and t['completesStep'])
        reward, = it['scenes']
        objective, = (s for s in book['objectives']['todos'] if s['completesSeq'] == 255)
        if (row['scenes'] != [last] or (row['npc'], row['instance'], row['territory']) != (npc, instance, zone)
                or objective['levels'] != [instance] or x['zone']['popRanges']
                or it['actor']['id'] != npc or it['tradeItems'] or it['needsFadeOrZoneMove']
                or reward['role'] != 'reward' or not reward['completed'] or not reward['reward']
                or reward['isCutscene'] or row['cutscenes']):
            return None
        raw = {s['scene']: s['steps'] for s in script['scenes']}
        before, after = raw[first], raw[last]
        methods = [s['method'] for s in before]
        next_methods = [s['method'] for s in after]
        call, = (c for c in before if c['method'] == 'PlayCutScene')
        if (call['cutsceneIds'] != [clip] or any(c.get('condition') for c in before)
                or before[-1]['method'] != 'return' or before[-1]['args'] or
                not methods.index('BeginCutScene') < methods.index('PlayCutScene') < methods.index('EndCutScene') or
                not next_methods.index('QuestReward') < next_methods.index('QuestCompleted')):
            return None
        # 67984 closes on a fade and the next script restores the screen.
        # 67988 carries event music into the next script which explicitly stops it.
        if q == 67984:
            if methods[-4:] != ['FadeOut', 'WaitForFade', 'Skip', 'return'] or next_methods[:2] != ['FadeIn', 'WaitForFade']:
                return None
        elif 'ContinueEventBGM' not in methods or next_methods[:2] != ['DisableSceneSkip', 'StopEventBGM']:
            return None
        plan = [dict(scene=first, playAfter=None, when=None), dict(scene=last, playAfter=first, when=None)]
        # fadeOutWithoutFadeIn signals a host transfer. The paired scene 10 owns the
        # FadeIn itself. No external travel should be requested between the scenes.
        preface = dict(scene=first, role='cutscene', isCutscene=True,
                       cutscenes=[dict(define=call['args'][0]['define'], id=clip)],
                       hasFade='FadeOut' in methods, fadeOutWithoutFadeIn=False,
                       handsOverItems=False, startsQuestBattle=None, returns=[dict(cond=None, args='[]')],
                       reward=False, completed=False, offer=False, accepted=False, empty=False,
                       speakers=[], talkLines=0)
        it.update(headScene=first, scenes=[preface, reward], hasCutscene=True, playPlan=deepcopy(plan))
        return dict(deepcopy(row), scenes=[first, last], playPlan=plan, cutscenes=[first],
                    clipIds=[clip], interaction=it)
    except READ_ERRORS:
        return None


# Public walkthroughs establish the sequence of interactions only. All scene
# numbers, actors, locations and movies below come from the four pinned sources.
# https://ffxiv.gamerescape.com/wiki/The_Way_Home
# https://www.thonky.com/final-fantasy-xiv/quests/when-one-door-closes
_CHAINS = {
    69298: ('e28-xdef-shb-3', 'cbf92dfc465b2ca99aac8fb40567110437dca683608410195ca7bda32ab5f6a3',
            {255: (2, 3)}, ['unmapped-scene:2']),
    70287: ('e28-xdef-ew-4', '7350d4957e20a48c9d4f8a7764a58d091b2fbb791b2b856ac46e8ff814a068c9',
            {1: (2, 3), 255: (4, 5, 6)},
            ['unmapped-scene:3', 'unmapped-scene:4', 'unmapped-scene:5', 'omitted-clip:5']),
}


def _check_chain(q, raw):
    """Check the joins separately from the source pin and the actor/step checks."""
    def dialogue(n):
        return [(c['speakerKey'], int(c['textKey'][-3:])) for c in raw[n] if c['method'] == 'Talk']

    def methods(n):
        return [c['method'] for c in raw[n]]

    if q == 69298:
        _require(dialogue(2) == [('MYSTERYVOICE', i) for i in (10, 11, 12)]
                 and not any(c.get('condition') for c in raw[2]), 'exarch-preface')
        movie, last, clip = 3, 3, 2233
    else:
        # Two lines from Ojika lead into the in-place dialogue. 70328 only
        # changes dialogue inside scene 3. It is not a route prerequisite.
        _require(dialogue(2) == [('OJIKATSUNJIKA', 100), ('OJIKATSUNJIKA', 101)]
                 and [k for _, k in dialogue(3)] == [102, 102, 102, 103, 104, 105, 106, 108, 109]
                 and dialogue(4) == [('KRILE', 200)], 'studium-dialogue')
        _require(all(c['kind'] in ('camera', 'talk') for c in raw[3] if c.get('condition'))
                 and all(not c.get('condition') for n in (2, 4, 5) for c in raw[n]), 'conditional-link')
        _require(methods(4)[-4:] == ['FadeOut', 'WaitForFade', 'Skip', 'return']
                 and 'ContinueEventBGM' in methods(5)
                 and methods(6).index('StopEventBGM') < methods(6).index('FadeIn')
                 < methods(6).index('QuestReward'), 'local-fade')
        movie, last, clip = 5, 6, 3180
    call, = (c for c in raw[movie] if c['method'] == 'PlayCutScene')
    _require(call['cutsceneIds'] == [clip] and methods(movie).index('BeginCutScene')
             < methods(movie).index('PlayCutScene') < methods(movie).index('EndCutScene'), 'movie')
    reward, = (c for c in raw[last] if c['method'] == 'QuestReward')
    done, = (c for c in raw[last] if c['method'] == 'QuestCompleted')
    _require(reward['i'] < done['i'] and done['condition'] == f"ret#{reward['id']}"
             and (movie < last or methods(movie).index('EndCutScene') < reward['i']), 'reward-order')
    for n in range(2, last + 1):
        _require(not any('Warp' in method for method in methods(n)), 'warp')
        if n != last:
            ret, = (c for c in raw[n] if c['method'] == 'return')
            _require(ret == raw[n][-1] and not ret.get('condition') and ret['args'] == [], 'link-return')


def _extra_scene(n, role, calls):
    """Project an unassigned local handler, without guessing a host transfer."""
    talks = [c for c in calls if c['method'] == 'Talk']
    clips = [dict(define=c['args'][0]['define'], id=c['cutsceneIds'][0])
             for c in calls if c['method'] == 'PlayCutScene']
    _require((role == 'talk' and talks and not clips) or
             (role == 'cutscene' and len(clips) == 1 and not talks), 'handler-role')
    fades = {c['method'] for c in calls if c['method'] in ('FadeIn', 'FadeOut')}
    scene = dict(scene=n, role=role, isCutscene=bool(clips), cutscenes=clips, hasFade=bool(fades),
                 fadeOutWithoutFadeIn=False, handsOverItems=False, startsQuestBattle=None,
                 returns=[dict(cond=None, args='[]')], reward=False, completed=False,
                 offer=False, accepted=False, empty=False, talkLines=len(talks),
                 speakers=list(dict.fromkeys(c['speakerKey'] for c in talks)))
    if fades == {'FadeOut'}:
        # The paired reward handler restores the screen. No server move.
        scene['localFade'] = True
    return scene


def _expanded_step(row, order, mapped, book, raw):
    seq = row['seq']
    it, = (deepcopy(t) for t in mapped['interactions'] if t['sequence'] == seq and t['completesStep'])
    original, = it['scenes']
    todo, = (s for s in book['objectives']['todos'] if s['completesSeq'] == seq)
    level, = todo['levelDetails']
    _require(original['scene'] in order and todo['levels'] == [row['instance']]
             and (level['object'], level['territoryId'], level['position'])
             == (row['npc'], row['territory'], row['position'])
             and not (it['tradeItems'] or it['handsOverItems'] or it['startsQuestBattle']
                      or it['needsFadeOrZoneMove']), 'step-dependency')
    extra = {s['scene']: s['role'] for s in mapped['unusedScenes']}
    scenes = [original if n == original['scene'] else _extra_scene(n, extra[n], raw[n]) for n in order]
    plan = [dict(scene=n, playAfter=order[i-1] if i else None, when=None) for i, n in enumerate(order)]
    movies = [s['scene'] for s in scenes if s['isCutscene']]
    clip_ids = [clip['id'] for s in scenes for clip in s['cutscenes']]
    it.update(headScene=order[0], scenes=scenes, hasCutscene=bool(movies), playPlan=deepcopy(plan))
    return dict(deepcopy(row), original=deepcopy(row), scenes=list(order), playPlan=plan,
                cutscenes=movies, clipIds=clip_ids, interaction=it)


def reviewed_steps(route):
    """Return a separate opt-in list only for fully reviewed, same-actor chains.

    Each changed row carries its entire original step. The input and audit
    verdict stay intact. A caller still has to check return order and rewards.
    """
    try:
        q = route['questId']
        if any('original' in row or 'interaction' in row or 'clipIds' in row for row in route['steps']):
            return None
        if q in _TRIALS:
            overlay = trial_overlay(route)
            if not overlay:
                return None
            rows = deepcopy(route['steps'])
            overlay['original'] = rows[-1]
            rows[-1] = overlay
            return rows
        if q not in _CHAINS:
            return None
        lane, pin, orders, risks = _CHAINS[q]
        if route['lane'] != lane:
            return None
        docs, digest = _sources(route)
        x, mapped, book, script = docs
        if digest != pin or x['zone']['popRanges'] or _inspect(route, *docs)['risks'] != risks:
            return None
        raw = {s['scene']: s['steps'] for s in script['scenes']}
        _check_chain(q, raw)
        return [_expanded_step(row, orders[row['seq']], mapped, book, raw)
                if row['seq'] in orders else deepcopy(row) for row in route['steps']]
    except READ_ERRORS:
        return None
