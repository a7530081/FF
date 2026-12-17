"""Opt-in expansion conversations from the reviewed local XDEF and scene tables.

The rules host owns the journal, job eligibility and rewards. Submit one request
only after all scene returns. A trial selection never grants its prerequisites.
"""
import copy
import hashlib
import json
import math
import os
from pathlib import Path

SWITCH = 'OF_EXPANSION_QUEST_TRIAL'
ALLOWED = (67125, 67127, 67132, 67136, 67149, 67178, 67778, 67891, 69546, 69549, 69550, 70062)
_PLACEMENT_ROUTES = frozenset((67125, 67127, 67132, 67149, 67778))
_ROOT = Path(__file__).resolve().parents[2]
_MANIFEST = _ROOT / 'work/codex/integration/expansion-quest/plans.json'
_DATA = _ROOT / 'data/original-client/quests'
_DIGEST = '4fca5c8a4e3d886ef7dbf8b75fdd88edd7db2d7f5380213dbe2fd8a3ce1c3f17'


def ids():
    """Reject invalid selections as a whole, then gate the optional placement pack."""
    if os.environ.get('OF_SCENES_NEW') != '1' or not os.environ.get(SWITCH):
        return ()
    parts = [p.strip() for p in os.environ[SWITCH].split(',')]
    valid = {str(i): i for i in ALLOWED}
    if len(parts) != len(set(parts)) or any(p not in valid for p in parts):
        return ()
    placements = os.environ.get('OF_E27_EXPANSION_NPCS') == '1'
    area_398 = os.environ.get('OF_E27_HW_398') == '1'
    return tuple(q for q in map(valid.__getitem__, parts)
                 if (placements or q not in _PLACEMENT_ROUTES) and (q != 67149 or area_398))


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


def _linked(npc, route, row):
    links = [h for h in npc.get('handlers', ()) if h.get('questId') == route['questId']]
    if len(links) != 1:
        return False
    link = links[0]
    roles = {'accept': ('issuer', 'issuer+target'), 'talk': ('involved',),
             'complete': ('target', 'issuer+target')}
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


def _load(route):
    """Project the reviewed steps only. Keep original cutscene metadata for SceneRun."""
    qid = route['questId']
    folder = _DATA / route['lane']
    q = json.loads(_read(folder / f'{qid}.json'))
    doc = json.loads(_read(folder / 'scenes' / f'{qid}.json'))
    req = q['requirements']
    raw = None
    if qid in _PLACEMENT_ROUTES:
        raw = json.loads(_read(_ROOT / 'data/story/scenes' / f'{qid}.json'))
        if raw['questId'] != qid or raw['nativeId'] != q['nativeId']:
            raise ValueError('script mismatch')
    if (q['questId'] != qid or doc['questId'] != qid or q['nativeId'] != doc['nativeId']
            or q['level'] != route['level'] or doc['level'] != route['level']
            or req['previous'] != route['previous'] or req['previousJoin'] != 'all'
            or req['categoryId'] != 142 or req.get('acceptChecks') or req.get('questLock')
            or q['capabilities'] != route['capabilities'] or q.get('closedCapabilities')
            or (q['missing'] != [] if qid == 67178 else q['definition']['complete'] is not True)):
        raise ValueError('definition mismatch')
    selected = []
    for index, (st, row) in enumerate(zip(q['steps'], route['steps'], strict=True)):
        target, = st['targetEnpc']
        action, = [a for a in st['interactions'] if a['completesStep']]
        it, = [a for a in doc['interactions'] if a['sequence'] == row['seq'] and a['actor']['id'] == row['npc']]
        expected = 'report' if row['op'] == 'complete' else row['op']
        scenes = it['scenes']
        roles = ['offer', 'talk', 'accepted'] if (qid, row['seq']) == (70062, 0) else {
            'accept': ['offer', 'accepted'], 'talk': ['talk'], 'report': ['reward']}[expected]
        if raw is not None:
            if (action.get('pinned') is not True or raw['defines'][it['actor']['define']]['value'] != row['npc']
                    or it['actor']['listenerKind'] not in ('npc', 'offer')):
                raise ValueError('unverified actor')
            after = route['steps'][index + 1]['seq'] if index + 1 < len(route['steps']) else None
            if (action.get('isAcceptConflict') or action.get('tradeItems') or action.get('startsQuestBattle')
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
                or any(p['handsOverItems'] or p.get('startsQuestBattle') for p in scenes)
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
    return q, dict(doc, interactions=selected)


def apply(plans, log):
    selected = ids()
    if not selected or not getattr(plans, 'scenes_new', False) or hasattr(plans, 'expansion_quests'):
        return []
    try:
        manifest = _manifest()
        if any(plans.get(qid) is not None for qid in selected):
            raise ValueError('existing quest definition')
        loaded = {qid: _load(manifest[qid]) for qid in selected}
    except (OSError, KeyError, ValueError, TypeError, IndexError, AttributeError) as exc:
        log('Expansion quests disabled: reviewed sources unavailable or inconsistent (%s)' % type(exc).__name__)
        return []
    plans.expansion_quests = Expansion({k: manifest[k] for k in selected}, {k: v[1] for k, v in loaded.items()})
    plans.quests.update({k: v[0] for k, v in loaded.items()})
    log('Expansion quest trial: %s (client confirmation pending)' % ','.join(map(str, selected)))
    return list(selected)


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
        row = next((r for r in route['steps'] if r['seq'] == seq), None)
        if (type(seq) is not int or row is None or qid not in ids() or not flow.scene_docs
                or qid in mirror.completed or mirror.level < route['level']
                or not set(route['previous']).issubset(mirror.completed)
                or 8 <= mirror.job_id <= 18 or mirror.job_id == 36
                or (seq == 0 and not _available(flow.plans, mirror, qid))
                or (seq != 0 and (not active or type(active.get('seq')) is not int or active['seq'] != seq
                                  or type(active.get('slot')) is not int or not 0 <= active['slot'] < 30
                                  or s.ctx.get('slot') != active['slot']))
                or flow.table.territory != row['territory'] or s.ctx.get('base') != row['npc']
                or s.target != ((1 << 32) | row['instance'])
                or _distance(getattr(flow, 'attune_position', None), row['position']) > 6):
            return None
        npc = flow.table.by_instance.get(row['instance'])
        if (not npc or npc is not s.ctx.get('npc') or npc.get('instanceId') != row['instance']
                or npc.get('enpcBaseId') != row['npc'] or (npc.get('levelRow') or {}).get('row') != row['instance']
                or npc['levelRow'].get('territory') != row['territory']
                or _distance(npc.get('position'), row['position']) >= .02):
            return None
        if qid in _PLACEMENT_ROUTES and not _linked(npc, route, row):
            return None
        spawn = npc.get('spawn') or {}
        if spawn.get('policy') == 'standing' or (spawn.get('policy') == 'quest-gated' and qid in spawn.get('questIds', ())):
            return row
        return None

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
        it, = [i for i in self.docs[qid]['interactions'] if i['sequence'] == seq]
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
        if (not row or not run or run.done or type(scene) is not int or run.cur != scene
                or not isinstance(seen, list) or seen + [scene] != row['scenes'][:len(seen)+1]
                or not isinstance(params, (list, tuple)) or not 2 <= len(params) <= 4
                or any(type(x) is not int or not 0 <= x <= 0xffffffff for x in params)):
            return stop()
        args = list(params[:-2])  # Same two quest-tail values as EventFlow.on_scene_return.
        role = run.by_scene[scene]['role']
        choice = None
        if role == 'offer':
            if args != [1]:
                return stop()
        elif role == 'reward':
            choice = _choice(self.routes[qid]['optionalItems'], args)
            if choice is None:
                return stop()
        elif role == 'cutscene':
            if (qid, row['seq'], scene) != (67778, 2, 4) or args or not run.by_scene[scene]['isCutscene']:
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
        if not run.done:
            if result.rules or result.travel or len(seen) >= len(row['scenes']) or run.cur != row['scenes'][len(seen)]:
                return stop()
        else:
            expected = [] if row['op'] == 'accept' else [row['op']]
            if (seen != row['scenes'] or result.finished != [qid]
                    or [m.get('op') for m in result.rules] != expected
                    or (row['op'] == 'accept' and run.outcome.get('offerAccepted') is not True)
                    or (result.travel and (qid, scene) != (70062, 2))):
                return stop()
            # A fade in 70062 is recorded by SceneRun. No inferred warp or credit
            # for reaching the recipient. A separate conversation remains mandatory.
            request = dict(type='quest-op', op=row['op'], questId=qid, npc=row['npc'], instance=row['instance'],
                           seq=row['seq'], scene=scene, scenes=list(seen), result=1)
            if row['op'] == 'talk' and row['cutscenes']:
                completed = run.outcome.get('cutsceneDone')
                if completed != row['cutscenes'] or completed != seen:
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
        if (not row or type(msg.get('questId')) is not int or msg['questId'] != qid or msg.get('op') != row['op']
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
        if row['op'] == 'complete':
            return msg.get('cleared') is True and msg.get('completeFlag') is True and entry is None
        values = entry.get('vars') if isinstance(entry, dict) else None
        return (not msg.get('cleared') and not msg.get('completeFlag') and not msg.get('reward')
                and isinstance(values, list) and len(values) == 6
                and all(type(v) is int and 0 <= v <= 255 for v in values)
                and type(entry.get('quest')) is int and entry['quest'] == qid and type(entry.get('slot')) is int
                and entry['slot'] == slot and type(entry.get('seq')) is int
                and entry['seq'] == flow.plans.next_seq(qid, row['seq']))
