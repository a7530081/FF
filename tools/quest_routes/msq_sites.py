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


def _zone_file(ctx, territory):
    _need(_positive(territory), 'site-invalid')
    path = Path(ctx['root']) / 'data/original-client/npcs' / f'{territory}.json'
    _need(path.is_file() and not path.is_symlink() and path.resolve() == path.absolute(),
          'site-no-zone')
    st = path.stat()
    _need(0 < st.st_size <= 32 * 1024 * 1024, 'site-table-size')
    return path, st


def _placement(ctx, kind, actor, instance, territory, position):
    _need(kind in ('npc', 'eobj') and all(_positive(v) for v in (actor, instance, territory)),
          'site-invalid')
    path, st = _zone_file(ctx, territory)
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
            # The supplied scene selects only a cosmetic movie parameter. The
            # client evaluates its own level, never a value from the server.
            if ((ctx['id'], number) == (70436, 11) and call.get('cutsceneIds') == [3311]
                    and args == [{'define': 'NCUT_EVENT_KINGMC104_01'}, None, {'select': {
                        'if': '50 <= p1:GetClassLevel(CLASS_JOB_CULINARIAN)', 'then': 1, 'else': 0}}]
                    and type(test['then']) is type(test['else']) is int):
                continue
            # In this movie only, a conjunction of three completed quests
            # changes one presentation argument, never the selected clip.
            if (ctx["id"],number) == (69154,8) and call.get("cutsceneIds") == [2028]:
                expected = 1
                for symbol, qid in (("QUEST_STMBDR304",68693), ("QUEST_HEAVNR305",67875), ("QUEST_GAIUSD602",66031)):
                    _need(ctx["raw"]["defines"][symbol]["value"] == qid and
                          [v["value"] for v in ctx["story"]["questParams"] if v["instruction"] == symbol] == [qid],
                          "site-clip-options")
                    expected = {"select":{"if":f"p1:IsQuestCompleted({symbol}) == true","then":expected,"else":0}}
                _need(args == [{"define":"NCUT_EVENT_LUCKMD113_02"},None,expected],"site-clip-options")
                continue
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
    if ctx['id'] in _REPEATED_AMBIENT:
        _need([p['value'] for p in ctx['story']['questParams'] if p['instruction'] == key] == ids,
              'site-clip-unbound')
    if key in sheet:
        _need(sheet[key] == ids[0], 'site-clip-mismatch')
    else:
        # A layout-linked clip (e.g. 68719) is not a sheet cutscene. Require
        # its exact scene, named constant and ID in the original dispatch.
        if ctx['id'] in (67184, 67185) and number == 2:
            # These HW handlers use layout constants rather than sheet cutscenes.
            # Match the native quest stem and the local quest parameter as well.
            stem = ctx['story']['nativeId'].split('_', 1)[0].lower()
            keys = {'Ncut_heavna50710': 871, 'Ncut_heavna50810': 872, 'Ncut_heavna50820': 873}
            _need(ctx['lane'] == 'hw-3' and not ctx['dispatch'] and key.startswith('Ncut_' + stem) and
                  keys.get(key) == ids[0] and ids[0] in _REVIEWED_TAILS[ctx['id']][-1] and
                  [p['value'] for p in ctx['story']['questParams'] if p['instruction'] == key] == ids,
                  'site-clip-unbound')
            return
        unused_id = {(68719, 13, 'LOC_NCUT_03'): 2122, (68685, 12, 'LOC_NCUT_02'): 1820,
                     (68684, 4, 'LOC_NCUT_01'): 1816}.get(
            (ctx['id'], number, key))
        if unused_id:
            # This reviewed continuation is explicitly unassigned. Instead
            # of treating that as dispatch evidence, cross-check the sheet
            # parameter, decoder's clip reference and the unused-scene role.
            _need(ids == [unused_id] and call.get('cutsceneFiles') == [f'data/story/cutscenes/{unused_id}.json'] and
                  [p['value'] for p in ctx['story']['questParams'] if p['instruction'] == key] == ids and
                  [s['role'] for s in ctx['dispatch']['unusedScenes'] if s['scene'] == number] == ['cutscene'],
                  'site-clip-unbound')
            return
        _need(key.startswith(('LOC_NCUT_', 'Ncut_')) and
              any(scene['scene'] == number and
                  ({'define': key, 'id': ids[0]} in scene['cutscenes'] or
                   (key.startswith('Ncut_') and scene['cutscenes'] == ids))
                  for it in ctx['dispatch'].get('interactions', ()) for scene in it['scenes']),
              'site-clip-unbound')


# Reviewed after the original scene index was built. Each row identifies the
# only verified interaction *before* an unassigned, nonbranching presentation.
# The client still has to finish that scene. These are not completion grants.
# quest -> sequence, actor, instance, territory, tail scene, ordered clip IDs
_REVIEWED_TAILS = {
    67155: (4, 1012667, 5858228, 400, 12, (822,)),
    67184: (0, 1014575, 5932917, 401, 2, (871,)),
    67185: (0, 1013386, 5883615, 401, 2, (872, 873)),
    67772: (0, 1016566, 6184575, 397, 2, (1145, 1146, 1147)),
    67776: (0, 1016074, 6198441, 155, 2, (1152,)),
    67779: (0, 1016818, 6273615, 418, 2, (1173,)),
    67879: (1, 1012380, 5853388, 418, 5, (1257,)),
    67881: (6, 1017739, 6433088, 180, 41, (1258,)),
    67883: (4, 1017756, 6433880, 146, 23, (1261,)),
    67886: (3, 1017775, 6445511, 351, 11, (1268,)),
    67892: (0, 1017749, 6517240, 351, 2, (1305,)),
    68505: (3, 1024045, 7074976, 212, 6, (1626,)),
    69601: (4, 1003027, 3877984, 205, 16, (2489,)),
    70441: (3, 1047626, 10319118, 1189, 12, (3316,)),
    68044: (0, 1020682, 6864849, 622, 2, (1440, 1441)),
    68679: (1, 1026253, 7591656, 621, 3, (1807,)),
    68685: (2, 1026249, 7588907, 128, 12, (1820,)),
    68715: (1, 1026781, 7732629, 399, 3, (1879,)),
    69912: (1, 1038656, 8932459, 957, 6, (2614, 2615)),
    70424: (0, 1046664, 10318120, 1188, 2, (3297, 3298)),
    70431: (1, 1046916, 10305377, 1187, 9, (3305,)),
    70471: (2, 1048073, 10413574, 1186, 6, (3358,)),
    70480: (0, 1048132, 10415954, 1207, 2, (3374,)),
    70483: (0, 1047804, 10392645, 1185, 2, (3381,)),
}


def _tail_anchor(ctx, seq, actor, instance, territory, order, n):
    why = 'site-tail-owner'
    st = _source(ctx, seq)
    _exactly_one((r for r in st['targetEnpc'] if (r['enpcBaseId'], r['levelRow'], r['territoryId'])
                  == (actor, instance, territory)), why)
    table = json.loads(_zone_file(ctx, territory)[0].read_bytes())
    npc = _exactly_one((r for r in table['npcs'] if r['enpcBaseId'] == actor), why)
    role = 'issuer' if seq == 0 else 'target' if ctx['id'] in (68505, 68715, 70431) else 'involved'
    spawn = npc['spawn']
    _need(npc['instanceId'] == instance and
          (spawn['policy'] == 'standing' or
           (spawn['policy'] == 'quest-gated' and ctx['id'] in spawn['questIds'])), why)
    _exactly_one((r for r in npc['handlers'] if r['kind'] == 'Quest' and r['role'] == role
                  and r['handlerId'] == r['questId'] == ctx['id']), why)

    dispatch = ctx['dispatch']
    if dispatch:
        _need(not any(s['scene'] == n for j in dispatch['interactions'] for s in j['scenes']) and
              not any(p['scene'] == n for j in dispatch['interactions'] for p in j['playPlan']), why)
        unused = dispatch['unusedScenes']
        _need(unused.count(n) == 1 if ctx['id'] == 67155 else
              [s['role'] for s in unused if s['scene'] == n] == ['cutscene'], why)
        link = _exactly_one((r for r in dispatch['interactions'] if r['sequence'] == seq
                             and r['completesStep']), why)
        _need(link['actor']['id'] == actor and link['headScene'] == order[0] and
              link['trigger'] == ('talk' if seq else 'talk-issuer') and
              link['actor']['condition'] == ([0, 0] if seq else None) and
              [p['scene'] for p in link['playPlan']] == [s['scene'] for s in link['scenes']] == order and
              not link.get('handsOverItems') and not link.get('startsQuestBattle'), why)
        token = link['actor']['define']
    else:
        index = ctx['definition']['sceneDispatch']
        _need(ctx['lane'] == 'hw-3' and ctx['id'] in (67184, 67185) and seq == 0 and
              [s['scene'] for s in st['scenes']] == order and index['mapComplete'] and
              index['unassignedContentScenes'].count(n) == 1 and n not in index['warpScenes'] and
              not index['textOrderViolations'] and not index['openSteps'], why)
        token = 'ACTOR0'
    _need(ctx['raw']['defines'][token]['value'] == actor, why)
    if seq:
        timeline = ctx['story']['objectives']['sequences']
        listeners = _exactly_one((s['listeners'] for s in timeline if s['seq'] == seq), why)
        _need([v['id'] for v in listeners if v['role'] == 'target'] == [actor], why)
        if ctx['id'] in (68715, 70431):
            # The progress contact and the later report share this exact actor.
            # Each other listener in the intervening block is ambient only.
            owner = ctx['definition']['receiver']
            target = _exactly_one((r for r in timeline if r['seq'] == 255), why)
            final = _exactly_one((r for r in dispatch['interactions']
                                  if r['sequence'] == 255 and r['completesStep']), why)
            neighbors = sorted((r for r in dispatch['interactions'] if r['sequence'] == seq),
                               key=lambda r: r['headScene'])
            _need((owner['enpcBaseId'], owner['levelRow'], owner['territoryId']) == (actor, instance, territory)
                  and [r['id'] for r in target['listeners'] if r['role'] == 'target'] == [actor]
                  and [r['id'] for r in listeners] == [r['actor']['id'] for r in neighbors]
                  and all(r['role'] == 'present' for r in listeners[1:])
                  and [r['headScene'] for r in neighbors[1:]] == list(range(n + 1, n + len(neighbors)))
                  and final['headScene'] == n + len(neighbors) and final['actor']['id'] == actor, why)
        if ctx['id'] == 68505:
            # Only this NPC listens at 3 and 255, in the same placement.
            # Keep 5 -> 6 together on 3. The distinct reward click remains 7.
            final = _exactly_one((s['listeners'] for s in timeline if s['seq'] == 255), why)
            receiver = ctx['definition']['receiver']
            _need(len(listeners) == 1 and [v['id'] for v in final] == [actor] and
                  final[0]['role'] == 'target' and receiver['levelRow'] == instance and
                  receiver['territoryId'] == territory and receiver['enpcBaseId'] == actor and
                  [r['headScene'] for r in dispatch['interactions'] if r['sequence'] == 255
                   and r['actor']['id'] == actor and r['completesStep']] == [7], why)

    # A sheet-only issuer needs matching placement and an acceptance script,
    # never an inferred fallback for a rejected sequence-zero guard.
    check = f'p1:GetQuestSequence(p0:GetQuestId()) == SEQ_{seq} and p3 == {token}'
    guards = [v for v in ctx['raw']['hooks']['IsAcceptEvent']['steps']
              if check in v.get('condition', '')]
    if ctx['id'] in (68044, 70424, 70480):
        issuer, point = ctx['definition']['issuer'], ctx['story']['issuer']['placement']
        rows = ctx['raw']['hooks']['IsAcceptEvent']['steps']
        _need(seq == 0 and token == 'ACTOR0' and not guards and not any(
              re.search(r'\bSEQ_(?:0|OFFER)\b', r.get('condition') or '') for r in rows)
              and not any(t['seq'] == 0 for t in ctx['story']['objectives']['sequences'])
              and (issuer['enpcBaseId'], issuer['levelRow'], issuer['territoryId']) ==
                  (point['object'], point['levelId'], point['territoryId']) == (actor, instance, territory)
              and link['confidence'] == 'structure' and link['scenes'][-1]['accepted'] is True
              and [r['scene'] for r in link['scenes']] == [0, 1], 'site-tail-guard')
    elif ctx['id'] in (68505, 67892):
        _need(not guards, 'site-tail-guard')
    else:
        prefix = re.compile(r'^(?:not \(p1:GetQuestSequence\(p0:GetQuestId\(\)\) == SEQ_[0-9]+\) and )*')
        _need(len(guards) == 2 and guards[0]['args'][0] is False and guards[1]['args'][0] is True and
              all(v['method'] == 'return' and len(v['args']) == 1 for v in guards) and
              [prefix.sub('', v['condition']) for v in guards] ==
              [check + ' and 1 <= p1:GetQuestUI8AL(p0:GetQuestId())', check], 'site-tail-guard')


_HEAD_PRESENTATION = frozenset("""animation bind bgm camera fade position quest_accepted return
    skip_control sound spawn talk turn visibility wait walk_out""".split())


def _with_tail(ctx, kind, actor, instance, territory, scenes, handlers):
    anchor = _REVIEWED_TAILS.get(ctx['id'])
    if not anchor:
        return scenes
    seq, base, layout, zone, n, ids = anchor
    order = [n - 1] if seq else [0, 1]
    if list(scenes) not in (order, [*order, n]):
        _need(n not in scenes, 'site-tail-order')
        return scenes
    why = 'site-tail-script'
    _need((kind, actor, instance, territory) == ('npc', base, layout, zone), 'site-tail-owner')
    _tail_anchor(ctx, seq, actor, instance, territory, order, n)
    head, follow = handlers[n - 1], handlers[n]
    record = _exactly_one((r for r in ctx['raw']['scenes'] if r['scene'] == n), why)
    _need(record['handler'] == f'OnScene{n:05d}' and record['params'] == ['quest', 'player', 'target'] and
          _returns(handlers, n - 1) == _returns(handlers, n) == [([], None)] and
          head[-1]['method'] == follow[-1]['method'] == 'return' and
          not any(v['method'] in ('Menu', 'YesNo', 'QuestReward', 'NpcTrade', 'ContinueEventBGMUntilWarp')
                  or v['kind'] not in _HEAD_PRESENTATION
                  or v.get('condition') and v['kind'] != 'camera' for v in head), why)
    effects = _CINEMATIC | {'ChangeBGMVolume', 'FadeIn', 'FadeOut', 'WaitForFade'}
    if ctx['id'] == 68685:
        _need([(v['method'], v['actor'], v['args']) for v in follow
               if v['method'] in ('FootStep', 'TurnTo')] == [
                   ('FootStep', 'target', [{'define': 'FOOTSTEP_OFF'}]),
                   ('TurnTo', 'target', [0, False, True]),
                   ('FootStep', 'target', [{'define': 'FOOTSTEP_ON'}])], why)
        effects = _CINEMATIC | {'FootStep', 'TurnTo'}
    if ctx['id'] in (70424, 70431):
        changes = [v for v in follow if v['method'] == 'PlayBGMWithVolume']
        silence = [{'define': 'BGM_MUSIC_NO_MUSIC'}, {'define': 'BGMVOLUME_TYPE_NO_MUSIC'}, False]
        _need(len(changes) == (2 if ctx['id'] == 70424 else 1) and
              all(v['args'] == silence for v in changes), why)
        effects = effects | {'PlayBGMWithVolume'}
    methods = [v['method'] for v in follow]
    _need(all(v['method'] in effects and not v.get('condition') for v in follow) and
          methods.count('BeginCutScene') == methods.count('EndCutScene') == 1 and
          all(methods.index('BeginCutScene') < i < methods.index('EndCutScene')
              for i, name in enumerate(methods) if name == 'PlayCutScene'), why)
    calls = [v for v in follow if v['method'] == 'PlayCutScene']
    _need([v.get('cutsceneIds') for v in calls] == [[i] for i in ids] and
          [v.get('cutsceneFiles') for v in calls] == [[f'data/story/cutscenes/{i}.json'] for i in ids],
          'site-tail-clip')
    return [*order, n]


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
    scenes = _with_tail(ctx, kind, actor, instance, territory, scenes, handlers)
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


def _location(ctx, issuer, scenes, *, area=None):
    node = ctx['story']['issuer' if issuer else 'target']
    x = ctx['definition']['issuer' if issuer else 'receiver']
    actor = node['id']
    kind = {'ENpcResident': 'npc', 'EObj': 'eobj'}.get(node['kind'])
    _need(kind and x['enpcBaseId'] == actor, 'site-actor')
    point = node.get('placement')
    if area is not None:
        _need(not issuer and point is None, 'site-report-area')
        point = area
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


def _ambient(ctx, seq, actor, n, role, why):
    """Identify a unique, unpinned alignment on a non-objective listener."""
    slots = ctx['dispatch']['interactions']
    it = _exactly_one((t for t in slots if t['headScene'] == n or
                       any(v['scene'] == n for v in t['scenes'] + t['playPlan'])), why)
    step = _source(ctx, seq)
    link = _exactly_one((v for v in step['interactions'] if v['actorId'] == actor), why)
    listeners = _exactly_one((s['listeners'] for s in ctx['story']['objectives']['sequences']
                              if s['seq'] == seq), why)
    listener = _exactly_one((v for v in listeners if v['id'] == actor), why)
    scene = _exactly_one(it['scenes'], why)
    _need([v for s in ctx['definition']['steps'] for v in s['interactions'] if n in v['scenes']] == [link] and
          listener['role'] == 'present' and listener['todoIndex'] == 255 and
          it['sequence'] == seq and it['actor']['id'] == actor and it['actor']['condition'] == [0, 0] and
          it['actor']['define'] == link['actorDefine'] and
          ctx['raw']['defines'][link['actorDefine']]['value'] == actor and
          link['pinned'] is False and link['scenes'] == [n] and link['sceneRoles'] == [role] and
          scene['scene'] == n and scene['role'] == role and
          all(v['trigger'] == 'talk' and v['confidence'] == 'order-dp' and v['basis'] == [] and
              v['completesStep'] is False and v['nextSequenceOnComplete'] is None and
              v['headScene'] == n and v['playPlan'] == [dict(scene=n, playAfter=None, when=None)] and
              not v['handsOverItems'] and not v['startsQuestBattle'] for v in (link, it)), why)
    return scene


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
    if ctx['id'] == 68685:
        # Slot 1 was assigned the film, slot 2 the named line. The line
        # names slot 1, while the following empty handler fits slot 2.
        why = 'site-accept-followup'
        clip = _ambient(ctx, 0, 1026243, 2, 'cutscene', why)
        _ambient(ctx, 0, 1026244, 3, 'talk', why)
        speaker = _exactly_one((v for v in handlers[3] if v['method'] == 'Talk'), why)
        film = [v['method'] for v in handlers[2] if v['method'] in
                ('BeginCutScene', 'PlayCutScene', 'EndCutScene', 'return')]
        _need(ordered == [0, 1] and site['actor'] == 1026242 and speaker['actor'] == 'target' and
              speaker['speaker'] == ctx['raw']['defines']['ACTOR1']['name'] and
              not ctx['raw']['defines']['ACTOR2'].get('name') and
              handlers[4] == [dict(kind='return', method='return', args=[], i=0)] and
              dict(scene=4, role='empty-handler') in dispatch['unusedScenes'] and
              film == ['BeginCutScene', 'PlayCutScene', 'EndCutScene', 'return'] and
              clip['cutscenes'] == [dict(define='LOC_NCUT_01', id=1819)] and
              [v.get('cutsceneIds') for v in handlers[2] if v['method'] == 'PlayCutScene'] == [[1819]] and
              all(v['method'] in _CINEMATIC and not v.get('condition') for v in handlers[2]), why)
        ordered = [0, 1, 2]
        site = _location(ctx, True, ordered)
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


def _finish_actor(ctx, actor):
    # Match the decoder's literal guard, without executing any script. The
    # preceding negated sequence comparisons are redundant on SEQ_FINISH.
    token = _exactly_one((k for k, d in ctx['raw']['defines'].items()
                          if d.get('value') == actor and re.fullmatch(r'ACTOR[0-9]+', k)),
                         'site-report-actor')
    hooks = ctx['raw']['hooks']
    check = 'p1:GetQuestSequence(p0:GetQuestId()) == SEQ_'
    expected = check + 'FINISH and p3 == ' + token
    steps = hooks['IsAcceptEvent']['steps']
    final = [v for v in steps if 'SEQ_FINISH' in v.get('condition', '')]
    _need(not any('SEQ_FINISH' in str(v) for v in hooks.get('IsQualified', {}).get('steps', ()))
          and all(v['method'] == 'return' and v['args'] == [True] for v in final),
          'site-report-condition')
    prefix = re.compile(r'^(?:not \(' + re.escape(check) + r'[0-9]+\) and )*')
    _exactly_one((v for v in final if prefix.sub('', v['condition']) == expected),
                 'site-report-condition')
    return token


def _area_point(ctx, st, it, calls):
    # The area is a search hint, not the interaction radius. Require the
    # sheet's only target, its quest-bound layout, script guard and grant.
    node = ctx['story']['target']
    actor = node['id']
    why = 'site-report-area'
    _need(node['kind'] == 'ENpcResident' and it['actor']['id'] == actor and
          it['actor']['condition'] == [0, 0] and it['trigger'] == 'talk' and
          it['actor']['define'] == _finish_actor(ctx, actor) and
          not any(i['completesStep'] for i in ctx['dispatch']['interactions'] if i['sequence'] == 255) and
          not any(c['method'] in ('Menu', 'YesNo', 'SelectString') for c in calls) and
          it['scenes'][0]['completed'] and not it.get('handsOverItems') and
          not it.get('startsQuestBattle') and not st['targetEobj'] and not st['kills'] and not st.get('emotes') and
          st['kinds'] == ['talk'] and not st['alsoTypes'] and len(st['todos']) == 1 and
          all(v['max'] == 0 for v in st['counters']), why)
    link = _exactly_one((v for v in st['interactions'] if v['actorId'] == actor), why)
    _need(link['actorDefine'] == it['actor']['define'] and link['scenes'] == [it['headScene']] and
          not link['handsOverItems'] and not link.get('startsQuestBattle'), why)
    todo = _exactly_one((v for v in ctx['story']['objectives']['todos'] if v['completesSeq'] == 255), why)
    target = _exactly_one(todo['targets'], why)
    point = _exactly_one(node['placementCandidates'], why)
    area = _exactly_one(node['finalTodoLevels'], why)
    z, instance = point['territoryId'], point['levelId']
    _need(todo['qty'] == 1 and todo['countableNum'] == 255 and not todo['standingBy'] and
          todo['index'] == st['todos'][0]['index'] and st['todos'][0]['qty'] == 1 and
          (target['kind'], target['id'], target['role']) == ('ENpcResident', actor, 'area-target') and
          todo['levelDetails'] == [area] and todo['levels'] == [area['levelId']] and
          area['levelType'] == 51 and z == area['territoryId'] and
          _point(area['position']) and _point(point['position']) and
          math.dist(area['position'], point['position']) < area['radius'] < 100_000, why)
    table = json.loads(_zone_file(ctx, z)[0].read_bytes())
    row = _exactly_one((v for v in table['npcs'] if v['enpcBaseId'] == actor), why)
    _need(row['instanceId'] == instance and ctx['id'] in row['spawn']['questIds'], why)
    _exactly_one((v for v in row['handlers'] if v['kind'] == 'Quest' and
                  v['questId'] == v['handlerId'] == ctx['id'] and v['role'] == 'target'), why)
    return point


_SPLIT_CLIPS = {65624: (11, [626]), 67116: (15, [788]), 67195: (15, [882, 911])}


def _split_dispatch(it, n, clips):
    why = 'site-report-split'
    _need(len(it['scenes']) == len(it['playPlan']) == 2 and it['completesStep'] and
          it['trigger'] == 'talk' and it['actor']['condition'] == [0, 0], why)
    first, last = it['scenes']
    a, b = it['playPlan']
    _need(first['reward'] and not first['completed'] and last['completed'] and not last['reward'] and
          last['role'] == 'completed' and last['scene'] == n + 1 and last['isCutscene'] and
          [v['id'] for v in last['cutscenes']] == clips and
          not any(s.get('handsOverItems') or s.get('startsQuestBattle') for s in it['scenes']) and
          a['playAfter'] is None and a['when'] is None and b['playAfter'] == n, why)
    # Older dispatches say "any". In either case the runtime only continues
    # after a positive first return and must compare the entire selection.
    when = b['when']
    _need((when['returnIndex'], when['op'], when['value']) in ((0, '==', 1), (None, 'any', None)), why)


# Local camera and audio setup in two reviewed follow-ups. No menu,
# inventory operation, area change or arbitrary continuation is accepted.
_PRESENTATION = frozenset(('ChangeBGMVolume', 'CreateCharacter', 'Direction', 'FadeIn', 'FadeOut',
                           'FootStep', 'LookAt', 'Orbit', 'PlayActionTimeline', 'PlayCamera', 'Position',
                           'SideDolly', 'SidePan', 'Talk', 'TurnTo', 'UpdownDolly', 'UpdownPan', 'Visible',
                           'WaitForFade', 'WaitForOrbit', 'WaitForTurn', 'Zoom'))
_PRESENTATION_CLIPS = {65965: (14, [749]), 68719: (13, [2122])}


# The final ambient listener appears both before and after the reward.
# In both records the two complete dialogue handlers are identical.
_REPEATED_AMBIENT = {
    67886: (16, 1017776, 1017773, 'FLHAMINN', [1269, 1270, 1271]),
    68685: (19, 1025549, 1026251, 'MAELSTROMOFFICER', [1821, 1822]),
}


def _review_report_tail(ctx, handlers, n, site, owner):
    why = 'site-report-clip-owner'
    reward, receiver, ambient, speaker, clips = _REPEATED_AMBIENT[ctx['id']]
    _need(n == reward and site['actor'] == receiver and owner['actor']['define'] == _finish_actor(ctx, receiver)
          and 'join:speaker-name' in owner['basis'] and not ctx['dispatch']['previousBuildDisagreements']
          and not ctx['dispatch']['override'], why)
    movie = _ambient(ctx, 3, ambient, n + 1, 'cutscene', why)
    talk = _ambient(ctx, 255, ambient, n + 2, 'talk', why)
    _need(handlers[n - 1] == handlers[n + 2] and talk['speakers'] == [speaker] and
          {v['speakerKey'] for v in handlers[n - 1] if v['method'] == 'Talk'} == {speaker} and
          _returns(handlers, n - 1) == [([], None)] and
          [v['id'] for v in movie['cutscenes']] == clips and
          [v.get('cutsceneIds') for v in handlers[n + 1] if v['method'] == 'PlayCutScene'] ==
          [[k] for k in clips], why)
    if ctx['id'] == 67886:
        # Three adjacent inferred slots moved by one dialogue. The alternate
        # exact-order index puts the last one immediately before the reward.
        shifted = [v for v in _source(ctx, 3)['interactions'] if v.get('alternativeHeadScene')]
        _need(dict(scene=13, role='talk') in ctx['dispatch']['unusedScenes'] and
              [(v['actorId'], v['headScene'], v['alternativeHeadScene']['headScene']) for v in shifted] ==
              [(1017792, 14, 13), (1017793, 15, 14), (ambient, 17, 15)] and
              all(v['alternativeHeadScene']['confidence'] == 'order-exact' and v['confidence'] == 'order-dp'
                  and not v['pinned'] and not v['completesStep'] for v in shifted), why)
    else:
        _need(dict(scene=n - 1, role='talk') in ctx['dispatch']['unusedScenes'], why)


def _after_reward(ctx, handlers, n, site, owner=None, split=False):
    # Passing the reward selection unchanged across a cinematic is distinct
    # from a second grant. The front must compare both returns, on one run.
    follow = handlers.get(n + 1, [])
    repeated = ctx['id'] in _REPEATED_AMBIENT
    if repeated:
        _review_report_tail(ctx, handlers, n, site, owner)
    if not any(call['method'] == 'PlayCutScene' for call in follow):
        _need(not split, 'site-report-split')
        return site
    _need(ctx['id'] != 70446, 'site-report-private-transition')
    if not repeated:
        _need(not any(v['scene'] == n + 1 for it in ctx['dispatch'].get('interactions', ())
                      if not (split and it is owner) for v in it['scenes']), 'site-report-clip-owner')
    methods = [v['method'] for v in follow]
    allowed = _CINEMATIC
    if ctx['id'] == 68685:
        turn = {'FootStep', 'TurnTo', 'WaitForTurn'}
        _need(all(v['actor'] == 'target' for v in follow if v['method'] in turn), 'site-report-continuation')
        allowed = allowed | turn
    if split:
        allowed = allowed | {'QuestCompleted'}
        _need(not any(v['method'] not in ('Talk', 'TurnTo', 'WaitForTurn', 'PlayActionTimeline',
                                          'QuestReward', 'Wait', 'return') or v.get('condition')
                      for v in handlers[n]), 'site-report-split')
    elif ctx['id'] in _PRESENTATION_CLIPS:
        _finish_actor(ctx, site['actor'])
        clips = [v['cutsceneIds'][0] for v in follow if v['method'] == 'PlayCutScene']
        _need((n + 1, clips) == _PRESENTATION_CLIPS[ctx['id']], 'site-report-clip-plan')
        allowed = allowed | _PRESENTATION
    _need(_returns(handlers, n + 1) == [([{'expr': '...'}], None), ([], None)] and
          all(v['method'] in allowed and not v.get('condition') for v in follow) and
          methods.count('BeginCutScene') == methods.count('EndCutScene') == 1 and
          all(methods.index('BeginCutScene') < i < methods.index('EndCutScene')
              for i, method in enumerate(methods) if method == 'PlayCutScene') and
          methods.index('EndCutScene') < methods.index('return') and
          (not split or methods.index('EndCutScene') < methods.index('QuestCompleted') <
           methods.index('return')) and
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
    split = n != c
    ident = 'ret#' + str(reward['id'])
    if split:
        _need(c == n + 1 and not done.get('condition') and done['args'] == [] and
              done['actor'] == 'quest', 'site-report-split')
        _finish_actor(ctx, ctx['story']['target']['id'])
        clips = [v['cutsceneIds'][0] for v in handlers[c] if v['method'] == 'PlayCutScene']
        _need((n, clips) == _SPLIT_CLIPS.get(ctx['id']), 'site-report-split')
    else:
        _need(done['i'] > reward['i'] and done.get('condition') == ident, 'site-reward-return')
    _need(not reward.get('condition') and reward.get('args') == [{'param': 2}, {'param': 1}] and
          _returns(handlers, n) == [([{'result': reward['id']}, {'expr': ident + '[1]'}], None),
                                    ([], None)], 'site-reward-return')
    # The reward click is not evidence that an earlier trade actually succeeded.
    _need(not any(call['method'] in ('CancelNpcTrade', 'OpenNpcTrade', 'NpcTrade')
                  for call in handlers[n]), 'site-report-handover')
    dispatch = ctx['dispatch']
    it, area = None, None
    if dispatch:
        it = _exactly_one((a for a in dispatch['interactions'] if a['sequence'] == 255 and
                           any(v.get('reward') for v in a['scenes'])), 'site-report-dispatch')
        if split:
            _split_dispatch(it, n, clips)
        else:
            _need(len(it['scenes']) == 1 and not it['scenes'][0].get('handsOverItems'),
                  'site-report-handover')
            if (not it['completesStep'] and st.get('kinds') == ['talk'] and
                    ctx['story']['target'].get('finalTodoLevels')):
                area = _area_point(ctx, st, it, handlers[n])
    site = _location(ctx, False, [n], area=area)
    if it is not None:
        _need(it['actor']['id'] == site['actor'] and
              ctx['raw']['defines'][it['actor']['define']]['value'] == site['actor'] and
              (it['completesStep'] or area is not None) and it['stepType'] == 'report' and
              it['confidence'] == 'structure' and it['headScene'] == n and
              it['scenes'][0]['role'] == 'reward' and it['scenes'][0]['scene'] == n and
              [p['scene'] for p in it['playPlan']] == ([n, c] if split else [n]), 'site-report-plan')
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
    return _after_reward(ctx, handlers, n, site, it, split)


def make_report(ctx):
    return _journal(ctx, 255, _report)
