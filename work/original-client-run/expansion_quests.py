"""Opt-in expansion interactions from the reviewed local XDEF and scene tables.

The rules host owns the journal, job eligibility and rewards. Submit one request
only after all scene returns. A trial selection never grants its prerequisites.
"""
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import expansion_fields as fields
import expansion_scene_proof as proof

SWITCH = 'OF_EXPANSION_QUEST_TRIAL'
ALLOWED = (67125, 67127, 67132, 67136, 67149, 67178, 67778, 67891, 69546, 69549, 69550, 70062, 67122, 67129, 67121, 67128)
_PLACEMENT_ROUTES = frozenset((67125, 67127, 67132, 67149, 67778, 67122, 67129, *fields.SOURCES))
_ROOT = Path(__file__).resolve().parents[2]
_MANIFEST = _ROOT / 'work/codex/integration/expansion-quest/plans.json'
_DATA = _ROOT / 'data/original-client/quests'
_DIGEST = 'd2da314ddb916f71af3de92893fcab611a31f4122f23da0bd7030967dbf1d653'
# ExpansionQuestTrials.Reviewed seals XDEF, dispatch and the MSQ sheet together.
_REVIEWED = {
    **{qid: pair[0] for qid, pair in fields.SOURCES.items()},
    67122: 'd019f9335735cd2b19426ed2cb181bb01bf398ae8985d5e00727a38572c54353',
    67129: '2f024e2e9ecaed490cfaece7b59f6b639e966847dedc6cc6f9131616c15e83b0',
    67125: 'dba5b09854cf43752675b0d78d58706ad2e9f4dc746c1b81829896bf6f98e3ce',
    67127: 'b4cb13cdcb0c8bac7ea03b910363c7e2543ac2f6beee31f0276c7093a7636332',
    67132: '17ee1839f0a6a9b593285619af1941728d21fee42cdf64e34d3ab2667c835eee',
    67136: '915e00182566f809311a2883957693fc7246f0e1ed9a769dd7f1c285b86ff050',
    67149: '91d27a43241d5f4a9dce9143967154a30a408c97c7bb6e341e1c11d948ae3500',
    67178: '8dd1f4f556cd055088fc3b90b97c4fd10b29e320261b8c0dc14ab195131f05a8',
    67778: 'd238c5c6b18545fe4ad58e6f045b2c18ff113e16805bad16fbbf6983230edcfd',
    67891: 'cf8f67bb703f6a11297286b3ee40b07d2b35b35c19e7a8c5c80d478a5047202e',
    69546: '581174fc9b85456aaacab241979f95a8f78e2b637432f0b070729616a6f5d21d',
    69549: '060cb246201104c31fe3c5e5569599510b7f099a608ce705b53f7b3d94837573',
    69550: '3f420c514a8976fb49a5b9e777ab6fff9d4ebfb5b473affce566c50eb237d8f7',
    70062: '59e621ebe1a345a0cd18afc6513a9175479f0937660d4bd609436732906e6c0e',
}
_PARCEL = 2001573
_HANDOVER = (1, _PARCEL, 1, 0)
# Each NPC has a separate quest flag (UI8BL, UI8AL, UI8BH). UI8AH stores the total.
_SENTRIES = {1013498: (5885258, 1, 1), 1012359: (5857497, 0, 1), 1012360: (5857501, 1, 16)}


def _action_enabled(qid):
    if qid in proof.QUESTS:
        return os.environ.get(proof.SWITCH) == '1'
    if qid in fields.SOURCES:
        return fields.enabled(qid)
    if qid not in (67122, 67129):
        return True
    if os.environ.get('OF_QUEST_VARS') != '1':
        return False
    if qid == 67122:
        return (os.environ.get('OF_QUEST_ITEM_RECEIPTS') == '1'
                and os.environ.get('OF_QUEST_ALLOW_HANDOVER') == '1'
                and os.environ.get('OF_QUEST_VARS_SEED') != 'off')
    return os.environ.get('OF_QUEST_EMOTE') == '1' and os.environ.get('OF_QUEST_VARS_COMPLETE') != 'first'


def _selection():
    """The host distinguishes an empty selector from an invalid explicit selection."""
    value = os.environ.get(SWITCH, '')
    if not value.strip():
        return ()
    parts = [p.strip() for p in value.split(',')]
    valid = {str(i): i for i in ALLOWED}
    if len(parts) != len(set(parts)) or any(p not in valid for p in parts):
        return None
    return tuple(map(valid.__getitem__, parts))


def _legacy_ids():
    """Reject invalid selections as a whole, then gate the optional placement pack."""
    if os.environ.get('OF_SCENES_NEW') != '1':
        return ()
    placements = os.environ.get('OF_E27_EXPANSION_NPCS') == '1'
    area_398 = os.environ.get('OF_E27_HW_398') == '1'
    return tuple(q for q in _selection() or ()
                 if (placements or q not in _PLACEMENT_ROUTES) and (q != 67149 or area_398) and _action_enabled(q))


def _read(path):
    # Match the host's file limits. This small projection needs no cache or external paths.
    if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= 2_000_000:
        raise ValueError('trial source missing, oversized or linked')
    return path.read_bytes().removeprefix(b'\xef\xbb\xbf').replace(b'\r\n', b'\n')


def _manifest():
    raw = _read(_MANIFEST)
    if hashlib.sha256(raw).hexdigest() != _DIGEST:
        raise ValueError('unreviewed manifest')
    doc = json.loads(raw)
    if doc['schema'] != 1 or tuple(q['questId'] for q in doc['quests']) != ALLOWED:
        raise ValueError('unexpected expansion selection')
    return {q['questId']: q for q in doc['quests']}


_LOAD_ERRORS = (OSError, KeyError, ValueError, TypeError, IndexError, AttributeError)


def _compiled_reader():
    # Keep the legacy-only offline scanner independent of the optional reader.
    if os.environ.get('OF_EXPANSION_ROUTES') != '1' or _selection() is None:
        return None
    import compiled_routes as compiled
    return compiled


def _compiled(log=None):
    compiled = _compiled_reader()
    if compiled is None:
        return {}
    try:
        return compiled.manifest(_DATA, _read)
    except _LOAD_ERRORS as exc:
        if log:
            log('Expansion routes unavailable (%s)' % type(exc).__name__)
        return {}


def _enabled(route):
    if 'sourceSha256' not in route:
        return route['questId'] in _legacy_ids()
    import compiled_routes as compiled
    return compiled.enabled(route)


def _compiled_ids(reserved=False):
    compiled = _compiled_reader()
    if compiled is not None:
        try:
            return compiled.identifiers(_DATA, _read, reserved)
        except _LOAD_ERRORS:
            pass
    return ()


def ids():
    return _legacy_ids() + tuple(q for q in _compiled_ids() if q not in ALLOWED)


def reserved_ids():
    """Keep the loose trial selector from overriding compiled routes or their proof gate."""
    return ALLOWED + _compiled_ids(reserved=True)


def _linked(npc, route, row):
    links = [h for h in npc.get('handlers', ()) if h.get('questId') == route['questId']]
    if len(links) != 1:
        return False
    link = links[0]
    roles = {'accept': ('issuer', 'issuer+target'), 'talk': ('involved',),
             'hand-over': ('involved',), 'emote': ('involved',),
             'complete': ('target', 'issuer+target')}
    if route['questId'] in fields.SOURCES:
        roles['talk'] = ('target',)
    return (link.get('handlerId') == route['questId'] and link.get('kind') == 'Quest'
            and link.get('level') == route['level'] and link.get('role') in roles[row['op']])


def _check_clips(raw, it):
    """One client scene owns both clips. No separate conversation or synthetic completion."""
    scene, = [s for s in raw['scenes'] if s['scene'] == 4]
    script = scene['steps']
    names = ['BeginCutScene', 'PlayCutScene', 'PlayBGM', 'PlayCutScene', 'EndCutScene', 'Skip', 'return']
    if ([s['method'] for s in script] != names or any(s.get('condition') for s in script)
            or script[-1]['args'] != [] or it.get('nextSequenceOnComplete') != 255
            or it['scenes'][0]['returns'] != [dict(cond=None, args='[]')]):
        raise ValueError('unverified scene end')
    clips = it['scenes'][0]['cutscenes']
    for clip, call, expected in zip(clips, (script[1], script[3]), (1171, 1172), strict=True):
        key = clip['define']
        if (clip['id'] != expected or call['cutsceneIds'] != [expected]
                or call['args'] != [dict(define=key)] or raw['defines'][key]['value'] != expected):
            raise ValueError('cutscene order mismatch')


def _parcel_descriptor(items, raw=_HANDOVER):
    return (isinstance(items, list) and len(items) == 1 and isinstance(items[0], dict)
            and items[0].get('define') == 'ITEM0' and items[0].get('eventItemId') == raw[1]
            and type(items[0].get('eventItemId')) is int
            and type(items[0].get('count', raw[2])) is int and items[0].get('count', raw[2]) == raw[2])


def _check_sentries(q, route, raw):
    """The three placement rows describe one journal stage, with no advancing dialogue."""
    accept, st, report = q['steps']
    rows = route['steps'][1:-1]
    emote, = st['emotes']
    counter, = st['counters']
    if ([accept['seq'], st['seq'], report['seq']] != [0, 1, 255] or st['type'] != 'use-emote'
            or emote['status'] != 'bound' or emote['emoteRows'] != [30]
            or [t['enpcBaseId'] for t in emote['targets']] != list(_SENTRIES)
            or counter['var'] != 'UI8AH' or counter['max'] != 3 or st['todos'][0]['qty'] != 3
            or any(i['completesStep'] for i in st['interactions'])):
        raise ValueError('invalid sentry objective')
    for base, name, target, row in zip(_SENTRIES, ('ACTOR1', 'ACTOR3', 'ACTOR4'), st['targetEnpc'], rows, strict=True):
        if (row['seq'] != 1 or row['op'] != 'emote' or row['scenes'] or row['playPlan'] or row['cutscenes']
                or row['npc'] != base or raw['defines'][name]['value'] != base or target['enpcBaseId'] != base
                or row['instance'] != _SENTRIES[base][0] or row['instance'] != target['levelRow']
                or row['territory'] != 401 or target['territoryId'] != 401 or row['position'] != target['position']):
            raise ValueError('unverified sentry placement')
    st['interactions'] = []


def _load(route):
    """Project the reviewed steps only. Keep original cutscene metadata for SceneRun."""
    qid = route['questId']
    generated = 'sourceSha256' in route
    if generated:
        import compiled_routes as compiled
        compiled.check_route(route)
    folder = _DATA / route['lane']
    xdef = _read(folder / f'{qid}.json')
    scenes_data = _read(folder / 'scenes' / f'{qid}.json')
    if generated or qid in ALLOWED:
        msq = _read(_ROOT / 'data/story/msq/quests' / f'{qid}.json')
        if not generated and hashlib.sha256(b'\0'.join((xdef, scenes_data, msq))).hexdigest() != _REVIEWED[qid]:
            raise ValueError('unreviewed trial source')
    q, doc = json.loads(xdef), json.loads(scenes_data)
    req = q['requirements']
    raw = None
    if qid in _PLACEMENT_ROUTES or generated:
        script = _read(_ROOT / 'data/story/scenes' / f'{qid}.json')
        if generated:
            compiled.verify(route, xdef, scenes_data, msq, script, q['nativeId'])
        if qid in fields.SOURCES:
            fields.verify(qid, xdef, scenes_data, msq, script)
        # These scripts also own the trade quantity and the three per-actor gates.
        expected_script = {67122: 'fcd04cf0a4a4328baca1167c548c69dd45415a9825762462f6c78d04df1eec57',
                           67129: 'cdaab3b6e646570db89c5a35bf114e45e436cbf698b3e6eec5f9c5637f454d05'}
        if qid in expected_script and hashlib.sha256(script).hexdigest() != expected_script[qid]:
            raise ValueError('unreviewed interaction script')
        raw = json.loads(script)
        if raw['questId'] != qid or raw['nativeId'] != q['nativeId']:
            raise ValueError('script mismatch')
    # Only the sealed patrol version has stale placement warnings in its source.
    expected_complete = qid != fields.PATROL
    if (q['questId'] != qid or doc['questId'] != qid or q['nativeId'] != doc['nativeId']
            or q['level'] != route['level'] or doc['level'] != route['level']
            or req['previous'] != route['previous'] or req['previousJoin'] != 'all'
            or req['categoryId'] != 142 or req.get('acceptChecks') or req.get('questLock')
            or q['capabilities'] != route['capabilities']
            or (q.get('closedCapabilities') or []) != fields.CLOSED.get(qid, ['emote'] if qid == 67129 else [])
            or (q['missing'] != [] if qid == 67178 else q['definition']['complete'] is not expected_complete)):
        raise ValueError('definition mismatch')
    selected = []
    rows = route['steps']
    if generated:
        # Validate original local XDEF first. The verified overlay changes only playback.
        rows = [row.get('original', row) for row in rows]
    if qid == 67129:
        _check_sentries(q, route, raw)
        rows = [rows[0], rows[1], rows[-1]]
    if qid in fields.SOURCES:
        rows = [rows[0], rows[1], rows[2], rows[-1]]
    for index, (st, row) in enumerate(zip(q['steps'], rows, strict=True)):
        if qid == 67129 and index == 1:
            continue
        if qid in fields.SOURCES and index == 2:
            selected.extend(fields.review_stage(route, st, doc, raw))
            continue
        target, = st['targetEnpc']
        action, = [a for a in st['interactions'] if a['completesStep']]
        it, = [a for a in doc['interactions'] if a['sequence'] == row['seq'] and a['actor']['id'] == row['npc']]
        parcel = (qid, row['seq']) == (67122, 1)
        supply = (qid, row['seq']) == (fields.SUPPLY, 255)
        trade = parcel or supply
        expected = 'deliver-item' if parcel else 'report' if row['op'] == 'complete' else row['op']
        scenes = it['scenes']
        roles = ['offer', 'talk', 'accepted'] if (qid, row['seq']) == (70062, 0) else {
            'accept': ['offer', 'accepted'], 'talk': ['talk'], 'report': ['reward'],
            'deliver-item': ['item-hand-over', 'talk']}[expected]
        if supply:
            roles = ['item-hand-over', 'reward']
        receipt = fields.SUPPLY_RAW if supply else _HANDOVER
        if trade and (row['op'] != ('complete' if supply else 'hand-over') or row['scenes'] != ([5, 6] if supply else [2, 3])
                      or not _parcel_descriptor(action['tradeItems'], receipt) or action['tradeItems'] != it['tradeItems']
                      or raw['defines']['ITEM0']['value'] != receipt[1]
                      or [p['handsOverItems'] for p in scenes] != [True, False]):
            raise ValueError('unverified parcel hand-over')
        if raw is not None:
            if (action.get('pinned') is not True or raw['defines'][it['actor']['define']]['value'] != row['npc']
                    or it['actor']['listenerKind'] not in ('npc', 'offer')):
                raise ValueError('unverified actor')
            after = rows[index + 1]['seq'] if index + 1 < len(rows) else None
            if (action.get('isAcceptConflict') or (not trade and action.get('tradeItems')) or action.get('startsQuestBattle')
                    or action.get('nextSequenceOnComplete') != after or it.get('nextSequenceOnComplete') != after
                    or it.get('needsFadeOrZoneMove')
                    or (it['confidence'] == 'order-dp' and (action.get('isAcceptPin') or {}).get('scenes') != row['scenes'])):
                raise ValueError('unverified progression')
            if (qid, row['seq']) == (67778, 2):
                roles = ['cutscene']
                _check_clips(raw, it)
        if (st['seq'] != row['seq'] or st['type'] != expected or it['stepType'] != expected
                or target['enpcBaseId'] != row['npc'] or target['levelRow'] != row['instance']
                or target['territoryId'] != row['territory'] or target['position'] != row['position']
                or action['actorId'] != row['npc'] or action['playPlan'] != row['playPlan']
                or not it['completesStep'] or it['playPlan'] != row['playPlan']
                or it['headScene'] != row['scenes'][0] or [p['scene'] for p in scenes] != row['scenes']
                or [p['role'] for p in scenes] != roles
                or [p['scene'] for p in scenes if p['isCutscene']] != row['cutscenes']
                or any((not trade and p['handsOverItems']) or p.get('startsQuestBattle') for p in scenes)
                or any(p.get('fadeOutWithoutFadeIn') and (qid, p['scene']) != (70062, 2) for p in scenes)):
            raise ValueError('interaction mismatch')
        # 67178 supplies a list of numeric IDs. SceneRun expects objects.
        for scene in scenes:
            if scene['isCutscene']:
                clips = scene['cutscenes']
                scene['cutscenes'] = [dict(id=c) if type(c) is int else c for c in clips]
                if not clips or any(type(c.get('id')) is not int or c['id'] <= 0 for c in scene['cutscenes']):
                    raise ValueError('invalid cutscene metadata')
        st['interactions'] = [action]
        selected.append(it)
    q['trial'] = {'source': route['lane'], 'order': 'offline replay', 'requires': SWITCH}
    if generated:
        compiled.project(route, selected, raw, doc)
        q['trial']['requires'] = compiled.SWITCH
    if qid == 67129:
        q['trial']['sentries'] = True
    if qid in fields.SOURCES:
        q['trial']['field'] = True
    return q, dict(doc, interactions=selected)


def _legacy_route(qid, route):
    if route['questId'] != qid:
        raise ValueError('mismatched trial identity')
    quest, doc = _load(route)
    # An optional scene projection can fail independently of its siblings.
    routes, docs = {qid: route}, {qid: doc}
    proof.prepare(routes, docs, _read)
    return routes[qid], docs[qid], quest


def _legacy_bundle(plans, log):
    selected = _legacy_ids()
    if not selected:
        return {}, {}, {}
    try:
        manifest = _manifest()
    except _LOAD_ERRORS as exc:
        log('Expansion quests disabled: invalid reviewed manifest (%s)' % type(exc).__name__)
        return {}, {}, {}
    routes, docs, quests = {}, {}, {}
    for qid in selected:
        try:
            if plans.get(qid) is not None:
                raise ValueError('existing quest definition')
            routes[qid], docs[qid], quests[qid] = _legacy_route(qid, manifest[qid])
        except _LOAD_ERRORS as exc:
            log('Expansion quest %d unavailable (%s)' % (qid, type(exc).__name__))
    return routes, docs, quests


def apply(plans, log):
    if not getattr(plans, 'scenes_new', False) or hasattr(plans, 'expansion_quests'):
        return []
    routes, docs, quests = _legacy_bundle(plans, log)
    for qid, route in _compiled(log).items():
        try:
            if qid != route['questId'] or 'sourceSha256' not in route:
                raise ValueError('invalid expansion route')
            if qid in ALLOWED or plans.get(qid) is not None or not _enabled(route):
                continue
            quest, doc = _load(route)
        except _LOAD_ERRORS as exc:
            log('Expansion route %d unavailable (%s)' % (qid, type(exc).__name__))
            continue
        routes[qid], docs[qid], quests[qid] = route, doc, quest
    if not routes:
        return []
    plans.expansion_quests = Expansion(routes, docs)
    plans.quests.update(quests)
    log('Expansion quest trial: %s (client confirmation pending)' % ','.join(map(str, routes)))
    return list(routes)


def _distance(pos, origin):
    if (isinstance(pos, (tuple, list)) and len(pos) == 3
            and all(type(v) in (int, float) and math.isfinite(v) for v in pos)):
        return math.dist(pos, origin)
    return math.inf


def _choice(items, args):
    if not items:
        return -1 if args in ([1], [1, 0], [1, 0xffffffff]) else None
    if len(args) != 2 or args[0] != 1:
        return None
    choice = args[1]
    if 0 <= choice < len(items):
        return choice
    return items.index(choice) if items.count(choice) == 1 else None


def _vars(values):
    return (isinstance(values, list) and len(values) == 6
            and all(type(v) is int and 0 <= v <= 255 for v in values))


def _sentry_progress(values):
    if not _vars(values):
        return None
    found = {npc for npc, (_, index, flag) in _SENTRIES.items() if values[index] & flag}
    expected = [len(found) << 4, 0, 0, 0, 0, 0]
    for npc in found:
        _, index, flag = _SENTRIES[npc]
        expected[index] |= flag
    return found if values == expected and len(found) < 3 else None


def _placement(flow, route, row, npc):
    if (not npc or flow.table.by_instance.get(row['instance']) is not npc or npc.get('instanceId') != row['instance']
            or npc.get('enpcBaseId') != row['npc'] or (npc.get('levelRow') or {}).get('row') != row['instance']
            or npc['levelRow'].get('territory') != row['territory']
            or _distance(npc.get('position'), row['position']) >= .02):
        return False
    if (route['questId'] in _PLACEMENT_ROUTES or 'sourceSha256' in route) and not _linked(npc, route, row):
        return False
    spawn = npc.get('spawn') or {}
    return (spawn.get('policy') == 'standing'
            or spawn.get('policy') == 'quest-gated' and route['questId'] in spawn.get('questIds', ()))


class Expansion:
    def __init__(self, routes, docs):
        self.routes = routes
        self.docs = docs

    def __contains__(self, qid):
        return type(qid) is int and qid in self.routes

    def _site(self, flow, s, seq):
        """Recheck the actual actor and live journal on each return, including the last one."""
        from event_flow import _available
        qid = s.handler
        route = self.routes[qid]
        mirror = flow.mirror
        active = mirror.active.get(qid)
        is_object = (qid, seq) == (fields.PATROL, 2)
        row = fields.object_site(flow, s) if is_object else next((r for r in route['steps'] if r['seq'] == seq), None)
        if (type(seq) is not int or row is None or row['op'] in ('emote', 'field-kill') or not _enabled(route) or not flow.scene_docs
                or ('sourceSha256' in route and (type(mirror.job_id) is not int or mirror.job_id <= 0))
                or qid in mirror.completed or mirror.level < route['level']
                or not set(route['previous']).issubset(mirror.completed)
                or 8 <= mirror.job_id <= 18 or mirror.job_id == 36
                or (seq == 0 and not _available(flow.plans, mirror, qid))
                or (seq != 0 and (not active or type(active.get('seq')) is not int or active['seq'] != seq
                                  or type(active.get('slot')) is not int or not 0 <= active['slot'] < 30
                                  or s.ctx.get('slot') != active['slot']))
                or flow.table.territory != row['territory']
                or _distance(getattr(flow, 'attune_position', None), row['position']) > 6):
            return None
        if qid in fields.SOURCES and (mirror.job_id <= 0 or (seq and fields.state(qid, active) is None)):
            return None
        if is_object:
            return row
        if s.ctx.get('base') != row['npc'] or s.target != ((1 << 32) | row['instance']):
            return None
        if qid in (67122, 67129) and seq:
            values = active.get('vars')
            if not _vars(values) or values != ([0, 16, 0, 0, 0, 0] if row['op'] == 'hand-over' else [0]*6):
                return None
        if not _placement(flow, route, row, s.ctx.get('npc')):
            return None
        return row if proof.linked(s, seq, route['level']) else None

    def emote_target(self, flow, target, resolved):
        """Only a live placement can identify a sentry. The host checks the actual emote and distance."""
        if 67129 not in self or not resolved or resolved[0] != 'npc':
            return NotImplemented
        npc = resolved[1]
        base = npc.get('enpcBaseId')
        if base not in _SENTRIES:
            return NotImplemented
        route = self.routes[67129]
        row = next(r for r in route['steps'] if r['npc'] == base)
        mirror = flow.mirror
        active = mirror.active.get(67129) or {}
        slot = active.get('slot')
        instance = row['instance']
        current = _sentry_progress(active.get('vars'))
        if (67129 not in ids() or not flow.scene_docs or flow.open or flow.table.territory != row['territory']
                or type(active.get('seq')) is not int or active['seq'] != 1 or type(slot) is not int or not 0 <= slot < 30
                or 67129 in mirror.completed or not set(route['previous']).issubset(mirror.completed)
                or mirror.level < route['level'] or mirror.job_id <= 0 or 8 <= mirror.job_id <= 18 or mirror.job_id == 36
                or current is None or base in current or not _placement(flow, route, row, npc)
                or npc['spawn']['policy'] != 'quest-gated'
                or _distance(getattr(flow, 'attune_position', None), row['position']) > 6):
            return None
        if target != (1 << 32) | instance:
            if (target in (instance, base) or flow.table.entity_of.get(('npc', instance)) != target
                    or flow.table.spawned.get(target) != ('npc', npc)):
                return None
        # Correlate only the next journal transition. No local credit or quest-op.
        flow.sentry_target = (slot, tuple(active['vars']), base)
        return f'placed:{base}:{instance}'

    def _sentry_update(self, flow, msg, entry):
        active = flow.mirror.active.get(67129) or {}
        proof = getattr(flow, 'sentry_target', None)
        current = _sentry_progress(active.get('vars'))
        if (not proof or set(msg) != {'type', 'entry'} or 67129 not in ids() or flow.table.territory != 401
                or 67129 in flow.mirror.completed or 67128 not in flow.mirror.completed
                or current is None or active.get('seq') != 1 or proof[:2] != (active.get('slot'), tuple(active['vars']))
                or type(entry.get('quest')) is not int or type(entry.get('seq')) is not int
                or type(entry.get('slot')) is not int or entry['slot'] != active['slot'] or not _vars(entry.get('vars'))):
            return False
        expected = current | {proof[2]}
        if len(expected) == 3:
            return entry['seq'] == 255 and entry['vars'] == [0]*6
        return entry['seq'] == 1 and _sentry_progress(entry['vars']) == expected

    def route(self, flow, s, step):
        qid = s.handler
        active = flow.mirror.active.get(qid)
        seq = active.get('seq') if active is not None else 0
        s.ctx.update(quest=qid, seq=seq, slot=(active or {}).get('slot'), returned=[])
        row = self._site(flow, s, seq)
        if not row or len(flow.open) != 1:
            step.notes.append('expansion quest: unavailable stage or placement')
            flow._finish(s, step, result=0)
            return
        it, = [i for i in self.docs[qid]['interactions'] if i['sequence'] == seq
               and ('eobj' not in row or i['actor']['id'] == row['eobj'])]
        flow._scene_begin(s, step, copy.deepcopy(it), 'expansion')

    def scene_return(self, flow, s, step, scene, status, params):
        if s.waiting == 'rules':
            return step

        def stop():
            flow._finish(s, step, result=0)
            return step

        # A non-zero status carries no usable arguments. Never read them.
        if type(status) is not int or status != 0 or s.waiting != 'return':
            return stop()
        qid = s.handler
        row = self._site(flow, s, s.ctx.get('seq'))
        run, seen = s.ctx.get('run'), s.ctx.get('returned')
        supply = (qid, s.ctx.get('seq')) == (fields.SUPPLY, 255)
        receipt = fields.SUPPLY_RAW if supply else _HANDOVER
        handing_over = (qid, s.ctx.get('seq'), scene) in ((67122, 1, 2), (fields.SUPPLY, 255, 5))
        if (not row or not run or run.done or type(scene) is not int or run.cur != scene
                or not isinstance(seen, list) or seen + [scene] != row['scenes'][:len(seen)+1]
                or not isinstance(params, (list, tuple)) or len(params) not in ((4, 6) if handing_over else (2, 3, 4))
                or any(type(x) is not int or not 0 <= x <= 0xffffffff for x in params)):
            return stop()
        # A parcel receipt has four fields, optionally followed by the two quest-tail values.
        args = list(params[:4] if handing_over else params[:-2])
        generated = 'sourceSha256' in self.routes[qid]
        if generated:
            import compiled_routes as compiled
            it = next((i for i in self.docs[qid]['interactions'] if i['sequence'] == row['seq']), None)
            if not it or not compiled.valid_scene(qid, row, it, run, seen):
                return stop()
        role = run.by_scene[scene]['role']
        extended = proof.changed(qid, row['seq'])
        if extended and not proof.valid_scene(qid, row, run, scene):
            return stop()
        choice = None
        if handing_over:
            if role != 'item-hand-over' or tuple(args) != receipt or not _parcel_descriptor(run.it.get('tradeItems'), receipt):
                return stop()
        elif row['op'] == 'interact-eobj':
            if qid != fields.PATROL or role != ('system-message' if scene == 17 else 'other') or args:
                return stop()
        elif role == 'offer':
            if args != [1]:
                return stop()
        elif role == 'reward':
            choice = _choice(self.routes[qid]['optionalItems'], args)
            if choice is None:
                return stop()
        elif role == 'cutscene':
            if ((not extended and not generated and (qid, row['seq'], scene) != (67778, 2, 4))
                    or args or not run.by_scene[scene]['isCutscene']):
                return stop()
        elif args or role not in ('accepted', 'talk'):
            return stop()

        result = run.on_return(scene, args)
        seen.append(scene)
        # SceneRun normally emits accept on the offer. Here it is only consent.
        if role == 'offer':
            if [m.get('op') for m in result.rules] != ['accept'] or run.outcome.get('offerAccepted') is not True:
                return stop()
            result.rules.clear()
        if handing_over:
            # SceneRun would normally send the receipt now. The second scene is mandatory here.
            if (run.done or run.cur != row['scenes'][1] or run.outcome.get('handOverConfirmed') is not True
                    or len(result.rules) != 1 or result.rules[0].get('op') != 'hand-over'
                    or result.rules[0].get('raw') != args or not _parcel_descriptor(result.rules[0].get('items'), receipt)):
                return stop()
            s.ctx['parcel'] = tuple(args)
            result.rules.clear()
        if not run.done:
            if result.rules or result.travel or len(seen) >= len(row['scenes']) or run.cur != row['scenes'][len(seen)]:
                return stop()
        else:
            expected = [] if row['op'] in ('accept', 'hand-over', 'interact-eobj') else [row['op']]
            if (seen != row['scenes'] or result.finished != [qid]
                    or [m.get('op') for m in result.rules] != expected
                    or (row['op'] == 'accept' and run.outcome.get('offerAccepted') is not True)
                    or (result.travel and (qid, scene) != (70062, 2))):
                return stop()
            # A fade in 70062 is recorded by SceneRun. No inferred warp or credit
            # for reaching the recipient. A separate conversation remains mandatory.
            request = dict(type='quest-op', op=row['op'], questId=qid, npc=row.get('npc', 0), instance=row['instance'],
                           seq=row['seq'], scene=scene, scenes=list(seen), result=1)
            if row['op'] == 'interact-eobj':
                request.update(op='interact', eobj=row['eobj'])
            if row['op'] == 'hand-over' or supply:
                if ((qid, scene) not in ((67122, 3), (fields.SUPPLY, 6)) or s.ctx.get('parcel') != receipt
                        or run.outcome.get('handOverConfirmed') is not True or run.outcome.get('handOverRaw') != list(receipt)
                        or not _parcel_descriptor(run.it.get('tradeItems'), receipt)):
                    return stop()
                request.update(items=[dict(eventItemId=receipt[1], count=receipt[2])], raw=list(s.ctx['parcel']))
            if extended and role == 'reward' and not proof.confirm_reward(run, result, args):
                return stop()
            if generated and role == 'reward' and not compiled.confirm_reward(run, result, args):
                return stop()
            if extended or ((generated or row['op'] == 'talk') and row['cutscenes']):
                completed = run.outcome.get('cutsceneDone')
                if completed != row['cutscenes'] or (not extended and not generated and completed != seen):
                    return stop()
                request['cutsceneDone'] = list(completed)
            if row['op'] == 'complete':
                request['choice'] = choice
            result.rules[:] = [request]
            s.ctx['expansion_request'] = row
        flow._scene_apply(s, step, result)
        return step

    def matches_reply(self, flow, msg):
        """Before EventFlow applies rewards or changes the mirror, match the one pending operation."""
        entry = msg.get('entry')
        if (msg.get('type') == 'quest-update' and isinstance(entry, dict)
                and entry.get('quest') in self and entry['quest'] in fields.SOURCES):
            qid = entry['quest']
            return qid in ids() and fields.host_update(flow, msg, qid)
        if (67129 in self and msg.get('type') == 'quest-update'
                and isinstance(entry, dict) and entry.get('quest') == 67129):
            return self._sentry_update(flow, msg, entry)
        ctx = msg.get('ctx')
        pending = next((s for s in flow.open.values() if s.handler in self and s.waiting == 'rules'
                        and s.pending_ctx == ctx), None)
        mentions = msg.get('questId') in self or (isinstance(entry, dict) and entry.get('quest') in self)
        if not pending and not mentions:
            return True
        if not pending or msg.get('type') != 'quest-result' or type(ctx) is not int:
            return False
        row = pending.ctx.get('expansion_request')
        qid = pending.handler
        if 'sourceSha256' in self.routes[qid] and not _enabled(self.routes[qid]):
            return False
        if (not row or type(msg.get('questId')) is not int or msg['questId'] != qid
                or msg.get('op') != ('interact' if row['op'] == 'interact-eobj' else row['op'])
                or type(msg.get('accepted')) is not bool or msg.get('updated')
                or flow.table.territory != row['territory'] or qid in flow.mirror.completed):
            return False
        if not msg['accepted']:
            return not (entry is not None or msg.get('cleared') or msg.get('completeFlag') or msg.get('reward'))
        slot = msg.get('slot')
        if type(slot) is not int or not 0 <= slot < 30:
            return False
        active = flow.mirror.active.get(qid)
        if row['op'] == 'accept':
            if active or any(e['slot'] == slot for e in flow.mirror.active.values()):
                return False
        elif (not active or active.get('seq') != row['seq'] or active.get('slot') != slot
              or pending.ctx.get('slot') != slot):
            return False
        if qid in fields.SOURCES:
            if qid not in ids() or row['seq'] and fields.state(qid, active) is None:
                return False
            if row['op'] == 'interact-eobj':
                return (not msg.get('cleared') and not msg.get('completeFlag') and not msg.get('reward')
                        and isinstance(entry, dict) and type(entry.get('quest')) is int and entry['quest'] == qid
                        and fields.transition(qid, active, entry, row['eobj']))
            if row['op'] != 'complete' and fields.state(qid, entry) != (row['seq'] + 1, 0, fields.ZERO):
                return False
        if row['op'] == 'complete':
            return msg.get('cleared') is True and msg.get('completeFlag') is True and entry is None
        values = entry.get('vars') if isinstance(entry, dict) else None
        if qid in (67122, 67129) and values != ([0, 16, 0, 0, 0, 0] if (qid, row['op']) == (67122, 'accept') else [0]*6):
            return False
        return (not msg.get('cleared') and not msg.get('completeFlag') and not msg.get('reward')
                and _vars(values)
                and type(entry.get('quest')) is int and entry['quest'] == qid and type(entry.get('slot')) is int
                and entry['slot'] == slot and type(entry.get('seq')) is int
                and entry['seq'] == flow.plans.next_seq(qid, row['seq']))
