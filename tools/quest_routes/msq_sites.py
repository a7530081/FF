"""Numeric entry/return bindings for the opt-in MSQ compiler.

Only existing local tables and decoded calls are interpreted. No game text,
scene bodies, calculated rewards, progress or live actor state are generated.
"""
from functools import lru_cache
import json
import math
from pathlib import Path
import re


def _need(ok, reason):
    if not ok:
        raise ValueError(reason)


def _positive(v):
    return type(v) is int and 0 < v <= 2_147_483_647


def _point(p):
    return (type(p) in (list, tuple) and len(p) == 3 and
            all(type(x) in (int, float) and math.isfinite(x) and abs(x) < 100_000 for x in p))


@lru_cache(maxsize=128)
def _actors(path, territory, size, mtime_ns):
    # Retain only unique numeric layout identifiers and coordinates. Quest
    # objects may overlap, so proximity never substitutes for instance ID.
    table = json.loads(path.read_bytes())
    _need(table.get('territory') == territory, 'site-territory')
    actors = {}
    for kind, rows, key in (('npc', 'npcs', 'enpcBaseId'), ('eobj', 'eobjs', 'eobjBaseId')):
        for actor in table.get(rows, ()):
            instance = actor.get('instanceId')
            if _positive(instance):
                value = actor.get(key), actor.get('position')
                actors[kind, instance] = None if (kind, instance) in actors else value
    return actors


def _placement(ctx, kind, actor, instance, territory, position):
    _need(kind in ('npc', 'eobj') and all(_positive(v) for v in (actor, instance, territory)),
          'site-invalid')
    path = Path(ctx['root']) / 'data/original-client/npcs' / f'{territory}.json'
    _need(path.is_file() and not path.is_symlink() and path.resolve() == path.absolute(),
          'site-no-zone')
    st = path.stat()
    _need(0 < st.st_size <= 32 * 1024 * 1024, 'site-table-size')
    entry = _actors(path, territory, st.st_size, st.st_mtime_ns).get((kind, instance))
    _need(entry and _positive(entry[0]) and entry[0] == actor and _point(entry[1]), 'site-instance')
    # Some XDEF tables use four decimals. The source sheet uses three.
    if position is None:
        position = entry[1]
    _need(_point(position) and math.dist(entry[1], position) < .01, 'site-position')
    return list(position)


def _script(ctx):
    raw, story = ctx['raw'], ctx['story']
    _need(_positive(ctx['id']) and raw['questId'] == ctx['id'] == story['id'] and
          bool(raw['nativeId']) and raw['nativeId'] == story['nativeId'], 'site-source-id')
    _need(raw['decode']['stats']['unknown_ops'] == 0, 'site-unknown-ops')
    handlers = {}
    for scene in raw['scenes']:
        n = scene['scene']
        _need(type(n) is int and 0 <= n <= 65535 and n not in handlers, 'site-script-scene')
        handlers[n] = scene['steps']
    return handlers


def _check_clip(ctx, number, call):
    # The old decoder can express a direct p0 constant as an expression.
    # It is recognized by syntax only and is never executed.
    args = call['args']
    _need(len(args) >= 1 and not call.get('condition'), 'site-clip-conditional')
    if len(args) != 1:
        # The original client may choose an argument based on a prior quest.
        # Only the single fixed clip is acknowledged here. No quest state is set.
        _need(len(args) in (3, 4) and (args[1] is None or args[1] is False), 'site-clip-options')
        for choice in args[2:]:
            _need(isinstance(choice, dict) and isinstance(choice.get('select'), dict), 'site-clip-options')
            test = choice['select']
            opt = re.fullmatch(r'p1:IsQuestCompleted\(([A-Z_0-9]+)\) == true', test.get('if', ''))
            _need(opt and test.get('then') == 1 and test.get('else') == 0 and
                  _positive(ctx['raw']['defines'].get(opt.group(1), {}).get('value')), 'site-clip-options')
    ref = args[0]
    key = ref.get('define')
    if key is None:
        direct = re.fullmatch(r'p0\.([A-Za-z_][A-Za-z_0-9]*)', ref.get('expr', ''))
        _need(direct, 'site-clip-reference')
        key = direct.group(1)
    ids = call.get('cutsceneIds', [])
    sheet = {c['instruction']: c['cutsceneId'] for c in ctx['story']['cutscenes']}
    _need(len(ids) == 1 and _positive(ids[0]) and
          ctx['raw']['defines'].get(key, {}).get('value') == ids[0], 'site-clip-unbound')
    if key in sheet:
        _need(sheet[key] == ids[0], 'site-clip-mismatch')
    else:
        # A layout-linked clip (e.g. 68719) is not a sheet cutscene. Require
        # its exact scene, named constant and ID in the original dispatch.
        _need(key.startswith(('LOC_NCUT_', 'Ncut_')) and
              any(scene['scene'] == number and
                  ({'define': key, 'id': ids[0]} in scene['cutscenes'] or
                   (key.startswith('Ncut_') and scene['cutscenes'] == ids))
                  for it in ctx['dispatch'].get('interactions', ()) for scene in it['scenes']),
              'site-clip-unbound')


def validate_site(ctx, kind, actor, instance, territory, position, scenes):
    """Verify a known ordered interaction against local positions and script.

    Caller verifies the stage-specific target, actions and returned arguments.
    A scene ID in clips requires acknowledgement, never a guessed clip ID.
    """
    point = _placement(ctx, kind, actor, instance, territory, position)
    handlers = _script(ctx)
    _need(type(scenes) in (tuple, list) and scenes and
          all(type(n) is int and n in handlers for n in scenes) and
          len(set(scenes)) == len(scenes), 'site-scene-order')
    clips = []
    fade = False
    ambiguous = False
    for n in scenes:
        returned = False
        for call in handlers[n]:
            method = call['method']
            if method == 'return':
                returned = True
            elif method in ('FadeIn', 'FadeOut'):
                ambiguous |= returned or bool(call.get('condition'))
                fade = method == 'FadeOut'
            elif method == 'PlayCutScene':
                _check_clip(ctx, n, call)
                if not clips or clips[-1] != n:
                    clips.append(n)
    return dict(kind=kind, actor=actor, instance=instance, territory=territory,
                position=point, scenes=list(scenes), clips=clips, fade=fade or ambiguous)


def _exactly_one(rows, reason):
    items = list(rows)
    _need(len(items) == 1, reason)
    return items[0]


def _calls(handlers, method):
    return _exactly_one(((n, call) for n, steps in handlers.items() for call in steps
                         if call['method'] == method), 'site-journal-count')


def _returns(handlers, n):
    return [(w['args'], w.get('condition')) for w in handlers[n] if w['method'] == 'return']


def _source(ctx, seq):
    definition, dispatch = ctx['definition'], ctx['dispatch']
    _need(definition['questId'] == ctx['id'] and
          definition['nativeId'] == ctx['raw']['nativeId'], 'site-definition')
    if dispatch:
        _need(dispatch['questId'] == ctx['id'] and dispatch['nativeId'] == ctx['raw']['nativeId'],
              'site-dispatch')
    return _exactly_one((s for s in definition['steps'] if s['seq'] == seq), 'site-missing-step')


def _location(ctx, issuer, scenes):
    node = ctx['story']['issuer' if issuer else 'target']
    x = ctx['definition']['issuer' if issuer else 'receiver']
    actor = node['id']
    kind = {'ENpcResident': 'npc', 'EObj': 'eobj'}.get(node['kind'])
    _need(kind and x['enpcBaseId'] == actor, 'site-actor')
    point = node.get('placement')
    if not point and not issuer:
        # A target can have several placements globally, but only one in the
        # local final objective. Do not use an arbitrary alternative.
        possible = node.get('placementCandidates', [])
        final = _source(ctx, 255)
        levels = {x.get('levelRow')} | {
            p.get('levelRow') for p in final.get('targetEnpc', []) + final.get('targetEobj', [])
            if p.get('enpcBaseId', p.get('eobjBaseId')) == actor}
        point = _exactly_one((z for z in possible if z['levelId'] in levels
                              and z['object'] == actor), 'site-ambiguous-receiver')
    _need(point and point['object'] == actor and point['levelType'] == (8 if kind == 'npc' else 45),
          'site-unplaced')
    z, instance = point['territoryId'], point['levelId']
    _need(not (issuer or x.get('territoryId') or x.get('levelRow')) or
          (x.get('territoryId'), x.get('levelRow')) == (z, instance), 'site-different-location')
    _need(_point(point['position']) and (x.get('position') is None or
          (_point(x['position']) and math.dist(point['position'], x['position']) < .01)),
          'site-position')
    return validate_site(ctx, kind, actor, instance, z, point['position'], scenes)


def _journal(ctx, seq, builder):
    if ctx['id'] == 66726:
        return dict(seq=seq, op='blocked', sites=[], block='dedicated-escort')
    try:
        site = builder(ctx)
        return dict(seq=seq, op='accept' if seq == 0 else 'complete', sites=[site], block='')
    except ValueError as error:
        code = str(error)
        if not re.fullmatch(r'site-[a-z0-9-]+', code):
            code = 'site-data'
    except (TypeError, KeyError, AttributeError, IndexError, OSError):
        code = 'site-source'
    return dict(seq=seq, op='blocked', sites=[], block=code)


def _offer(ctx):
    handlers = _script(ctx)
    st = _source(ctx, 0)
    _need(st['type'] == 'accept', 'site-accept-step')
    head, offer = _calls(handlers, 'QuestOffer')
    stop, accepted = _calls(handlers, 'QuestAccepted')
    ident = 'ret#' + str(offer['id'])
    _need(head == 0 and stop in (0, 1, 2) and not offer.get('condition') and
          offer.get('args') == [{'param': 2}, {'param': 1}] and
          _returns(handlers, 0) == [([1], ident), ([0], 'not (' + ident + ')'), ([], None)],
          'site-offer-return')
    _need(accepted.get('condition') == (ident if stop == 0 else None) and
          (stop > 0 or accepted['i'] > offer['i']), 'site-accept-condition')
    ordered = [0, 1, 2] if ctx['id'] == 65963 else list(range(stop + 1))
    site = _location(ctx, True, ordered)
    actor_key = 'ACTOR0' if site['kind'] == 'npc' else 'EOBJECT0'
    _need(ctx['raw']['defines'][actor_key]['value'] == site['actor'], 'site-offer-define')
    dispatch = ctx['dispatch']
    if dispatch:
        it = _exactly_one((s for s in dispatch['interactions'] if s['sequence'] == 0
                           and s['completesStep']), 'site-accept-dispatch')
        _need(it['trigger'] == 'talk-issuer' and it['actor']['id'] == site['actor'] and
              not it.get('isAcceptConflict') and it['confidence'] == 'structure' and
              it['headScene'] == 0 and ordered == [c['scene'] for c in it['scenes']] ==
              [p['scene'] for p in it['playPlan']], 'site-offer-plan')
    else:
        # The older HW table records the two journal handlers only. 67197 has
        # a cutscene between them. The original handler and sheet both bind it.
        _need(ctx.get('lane') == 'hw-3' and
              [v['scene'] for v in st['scenes']] == sorted({0, stop}) and
              (stop != 2 or 1 in site['clips']), 'site-offer-index')
    if ctx['id'] == 65963:
        # The trial extends the regular offer with one more cutscene handler.
        plan = _exactly_one((v['playPlan'] for v in st['interactions']
                             if v['actorId'] == site['actor'] and v['trigger'] == 'talk-issuer'),
                            'site-offer-trial')
        _need(stop == 1 and [v['scene'] for v in plan] == ordered, 'site-offer-trial')
        _need(2 in site['clips'], 'site-offer-trial')
    # Two reviewed follow-ups to the structural offer. Both scenes have
    # only the two pinned clips, a single empty return and no other dispatch.
    if ctx['id'] in (67997, 70446):
        expected = [1610, 1390] if ctx['id'] == 67997 else [3322, 3323]
        _need(ordered == [0, 1] and
              not any(v['scene'] == 2 for it in dispatch['interactions'] for v in it['scenes']) and
              [v['cutsceneIds'][0] for v in handlers[2] if v['method'] == 'PlayCutScene'] == expected and
              all(v['method'] in _CINEMATIC or v['method'] == 'ContinueEventBGMUntilWarp'
                  for v in handlers[2]), 'site-accept-followup')
        ordered = [0, 1, 2]
        site = _location(ctx, True, ordered)
    _need(all(_returns(handlers, n) == [([], None)] for n in ordered[1:]), 'site-accept-return')
    return site


def make_offer(ctx):
    return _journal(ctx, 0, _offer)


# These operations do not change character state or grant quest progress.
_CINEMATIC = frozenset(('BeginCutScene', 'PlayCutScene', 'EndCutScene', 'PlayBGM', 'StopEventBGM',
                        'ContinueEventBGM', 'ResetSkip', 'DisableSceneSkip', 'EnableSceneSkip',
                        'Wait', 'Skip', 'return'))


def _after_reward(ctx, handlers, n, site):
    # Passing the reward selection unchanged across a cinematic is distinct
    # from a second grant. The front must compare both returns, on one run.
    follow = handlers.get(n + 1, [])
    if not any(call['method'] == 'PlayCutScene' for call in follow):
        return site
    _need(ctx['id'] != 70446, 'site-report-private-transition')
    _need(not any(v['scene'] == n + 1 for it in ctx['dispatch'].get('interactions', ())
                  for v in it['scenes']), 'site-report-clip-owner')
    methods = [v['method'] for v in follow]
    _need(_returns(handlers, n + 1) == [([{'expr': '...'}], None), ([], None)] and
          all(v['method'] in _CINEMATIC and not v.get('condition') for v in follow) and
          methods.count('BeginCutScene') == methods.count('EndCutScene') == 1 and
          methods.index('BeginCutScene') < methods.index('PlayCutScene') < methods.index('EndCutScene') <
          methods.index('return') and
          not any(v['method'] in ('LoadMovePosition', 'ContinueEventBGMUntilWarp') for v in handlers[n]),
          'site-report-continuation')
    result = _location(ctx, False, [n, n + 1])
    _need(result['clips'] == [n + 1], 'site-report-clip-plan')
    return result


def _report(ctx):
    handlers = _script(ctx)
    st = _source(ctx, 255)
    # SEQ_FINISH calls IsQuestEffect(EFFECT0, questId, true) on the
    # receiver. A reward dialog alone cannot establish this condition.
    _need(ctx['id'] not in (69946, 69959, 70837), 'site-report-effect')
    _need(st['type'] == 'report', 'site-report-action')
    n, reward = _calls(handlers, 'QuestReward')
    c, done = _calls(handlers, 'QuestCompleted')
    _need(n == c, 'site-report-split')
    ident = 'ret#' + str(reward['id'])
    _need(not reward.get('condition') and reward.get('args') == [{'param': 2}, {'param': 1}] and
          done['i'] > reward['i'] and done.get('condition') == ident and
          _returns(handlers, n) == [([{'result': reward['id']}, {'expr': ident + '[1]'}], None),
                                    ([], None)], 'site-reward-return')
    # The reward click is not evidence that an earlier trade actually succeeded.
    _need(not any(call['method'] in ('CancelNpcTrade', 'OpenNpcTrade', 'NpcTrade')
                  for call in handlers[n]), 'site-report-handover')
    site = _location(ctx, False, [n])
    dispatch = ctx['dispatch']
    if dispatch:
        it = _exactly_one((a for a in dispatch['interactions'] if a['sequence'] == 255 and
                           any(v.get('reward') for v in a['scenes'])), 'site-report-dispatch')
        _need(len(it['scenes']) == 1 and not it['scenes'][0].get('handsOverItems'),
              'site-report-handover')
        _need(it['actor']['id'] == site['actor'] and
              ctx['raw']['defines'][it['actor']['define']]['value'] == site['actor'] and
              it['completesStep'] and it['stepType'] == 'report' and
              it['confidence'] == 'structure' and it['headScene'] == n and
              it['scenes'][0]['role'] == 'reward' and it['scenes'][0]['scene'] == n and
              [p['scene'] for p in it['playPlan']] == [n], 'site-report-plan')
    else:
        # There is no dispatch on the older hw-3 lane. Require the sheet,
        # the final objective and a single script actor for the same target.
        _need(ctx.get('lane') == 'hw-3', 'site-report-index')
        actor = site['actor']
        _exactly_one((k for k, d in ctx['raw']['defines'].items()
                      if d.get('value') == actor and k.startswith(('ACTOR', 'EOBJECT'))),
                     'site-report-actor')
        _need(any(a.get('actorId') == actor for a in st.get('interactions', ())),
              'site-report-target')
    return _after_reward(ctx, handlers, n, site)


def make_report(ctx):
    return _journal(ctx, 255, _report)
