"""Front end for the twelve pre-existing ARR handoff routes.

Only the dedicated profile enables them. The rules host owns all journal and
battle transitions. A range or a watch point can start a fight, never clear it.
"""
import copy
import math
import time

import arr_handoff as config

# Sequence order ends at the report (255). Empty chains correspond to a real
# field trigger only. The receiver and actor come from the pinned trial data.
SCENES = {
    65900: ((0, 1), (3,), (4,), (11,), (12,)),
    65901: ((0, 1), (5,), (9, 10), (15,), (16,)),
    65904: ((0, 1), (9,), (17,), (), (), (33,), (37,)),
    65965: ((0, 1), (6, 7), (13,)),
    65954: ((0, 1), (2,), (6,), (8,), (), (), (52,)),
    65956: ((0, 1), (3,), (5,), (6,), (7,)),
    65957: ((0, 1), (2,), (4,), (5, 6), (8,), (10,)),
    65958: ((0, 1), (3,), (4,), (), (10,), (11,)),
    65959: ((0, 1), (2,), (4,), (5,), (), (15,), (16,), (), (26,), (27,), (), (41,), (42,)),
    65960: ((0, 1), (2,), (3, 4), (6,)),
    65962: ((0, 1), (6,), (8,), (12,), (16,), (19, 20)),
    65963: ((0, 1, 2), (3, 4), (7, 8), (10,)),
}
STARTS = {65900: 'marketStarted', 65904: 'interceptStarted', 65954: 'crossroadsStarted',
          65958: 'forkStarted', 65959: 'forkStarted'}
RANGES = {(65904, 3): 5584274, (65904, 4): 5584276, (65954, 4): 5607357, (65954, 5): 5607356}
WATCH = {(65958, 3), (65959, 4), (65959, 7), (65959, 10)}
BATTLES = WATCH | RANGES.keys() | {(65900, 2)}
DELIVERIES = {(65901, 2): 2001498, (65962, 255): 2001545}
# Level row -> (EventAction row, CastTime). No animation or cast is invented for the oath.
OBJECTS = {5581446: (12, 5), 5581649: (2, 2), 5580959: (0, 0), 5607483: (41, 10),
           5583562: (41, 10), 5584487: (56, 5), 5607524: (56, 5), 5607529: (56, 5),
           5607536: (56, 5), 5607547: (56, 5), 5608173: (12, 5), 5608174: (13, 10), 5572886: (20, 1)}


def snapshot(q, entry, active):
    if q in STARTS:
        active['arrStarted'] = (entry.get('counters') or {}).get(STARTS[q])
    elif q == 65962:
        active['reportTradeConfirmed'] = entry.get('reportTradeConfirmed', 0)


def attach(flow):
    plans = flow.plans
    # Batch owns its projected definitions, including replies for overlapping ARR IDs.
    batch = getattr(plans, 'msq_runtime', None)
    if any(plans.get(q) and (batch is None or q not in batch) for q in config.IDS):
        # Retain the guard even if a required switch is disabled after login.
        plans.arr_events = Handoff(plans)


def _bytes(v):
    return isinstance(v, list) and len(v) == 6 and all(type(x) is int and 0 <= x < 256 for x in v)


def _slot(v):
    return type(v) is int and 0 <= v < 30


def _close(a, b, distance):
    return all(isinstance(p, (list, tuple)) and len(p) == 3 and
               all(type(v) in (float, int) and math.isfinite(v) for v in p) for p in (a, b)) and math.dist(a, b) <= distance


def _stop(flow, s, step, why):
    step.notes.append('ARR %s blocked: %s' % (s.handler, why))
    flow._finish(s, step, result=0)
    return step


def _receipt(active):
    return active.get('reportTradeConfirmed') == 1001353 and active['vars'][1] >> 4 == 0


def _stage_ok(q, seq, active):
    if (not _slot(active.get('slot')) or type(seq) is not int or not 1 <= seq <= 255
            or active.get('seq') != seq or not _bytes(active.get('vars'))):
        return False
    if (q, seq) in BATTLES:
        return type(active.get('arrStarted')) is int and active['arrStarted'] == 0
    if (q, seq) in DELIVERIES:
        return ((active['vars'][1] >> 4 == 1 and active.get('reportTradeConfirmed', 0) == 0)
                or q == 65962 and _receipt(active))
    return True


def _row(table, target, kind):
    inst = target['levelRow']
    if table.territory != target['territoryId']:
        return None
    if kind == 'npc':
        row = table.by_instance.get(inst)
        lr = (row or {}).get('levelRow') or {}
        if (not row or row.get('enpcBaseId') != target['enpcBaseId'] or lr.get('row') != inst
                or lr.get('territory') != table.territory):
            return None
    else:
        rows = [obj for obj in table.doc.get('eobjs', ()) if obj.get('instanceId') == inst]
        if len(rows) != 1 or rows[0].get('eobjBaseId') != target['eobjId']:
            return None
        row, = rows
    if row.get('instanceId') == inst and _close(row.get('position'), target.get('position'), .02):
        return row
    return None


def _script(flow, q, seq, actor):
    doc = flow.scene_docs.get(q)
    chain = SCENES[q][-1 if seq == 255 else seq]
    if not doc or doc.get('questId') != q or not chain:
        return None
    matches = [it for it in doc['interactions'] if it['sequence'] == seq]
    if len(matches) != 1:
        return None
    it, = matches
    plan = it['playPlan']
    if (it['actor']['id'] != actor or it['headScene'] != chain[0] or it.get('startsQuestBattle')
            or tuple(p['scene'] for p in plan) != chain or tuple(p['playAfter'] for p in plan) != (None, *chain[:-1])
            or tuple(p['scene'] for p in it['scenes']) != chain):
        return None
    trade = DELIVERIES.get((q, seq))
    if trade:
        gifts = it.get('tradeItems') or []
        if len(gifts) != 1 or gifts[0].get('eventItemId') != trade or gifts[0].get('count', 1) != 1:
            return None
    if (q, seq) == (65962, 255) and _receipt(flow.mirror.active[q]):
        # The rules host already confirmed the trade before a cancel or a relog.
        it = dict(it, headScene=20, scenes=it['scenes'][1:], playPlan=[dict(scene=20, playAfter=None, when=None)],
                  tradeItems=[], handsOverItems=False)
    return it


class Handoff:
    def __init__(self, plans):
        self.plans = plans
        self.pending = {}
        self.expires = {}
        self.receipt = None

    def __contains__(self, q):
        batch = getattr(self.plans, 'msq_runtime', None)
        return type(q) is int and q in SCENES and (batch is None or q not in batch)

    def _qualified(self, m, q):
        plan = self.plans.get(q)
        if (not config.enabled() or q not in self or not plan or not plan.get('trial') or not self.plans.scenes_new
                or not getattr(self.plans, 'scene_docs', None) or not all(self.plans.get(k) for k in config.IDS)):
            return False
        req = plan['requirements']
        return (plan['questId'] == q and len(plan['steps']) == len(SCENES[q]) and req['categoryId'] == 142
                and req['previousJoin'] == 'all' and len(req['previous']) == 1 and req['previous'][0] in m.completed
                and q not in m.completed and type(m.level) is int and 50 == plan['level'] <= m.level <= 100
                and type(m.job_id) is int and (1 <= m.job_id <= 7 or 19 <= m.job_id <= 35 or 37 <= m.job_id <= 42))

    def eligible(self, mirror, q):
        return (self._qualified(mirror, q) and q not in mirror.active and len(mirror.active) < 30
                and mirror.offers_job in (None, mirror.job_id) and q not in mirror.class_blocked)

    def _current(self, flow, q, seq):
        m = flow.mirror
        if type(seq) is not int or not 0 <= seq <= 255 or not self._qualified(m, q):
            return None
        if seq == 0:
            if not self.eligible(m, q):
                return None
        elif not _stage_ok(q, seq, m.active.get(q, {})):
            return None
        return flow.plans.step(q, seq)

    def _site(self, flow, s):
        q, seq = s.handler, s.ctx['seq']
        st = self._current(flow, q, seq)
        if (not st or (q, seq) in RANGES or flow.open.get(q) is not s or len(flow.open) != 1
                or s.ctx.get('carrier') or flow.mirror.active.get(q, {}).get('slot') != s.ctx.get('slot')):
            return None
        npc, obj = st.get('targetEnpc', []), st.get('targetEobj', [])
        if len(npc) + len(obj) != 1:
            return None
        target, = npc or obj
        inst = target['levelRow']
        kind = 'npc' if npc else 'eobj'
        table = flow.table
        row = _row(table, target, kind)
        if not row or type(s.target) is not int:
            return None
        if s.target != ((1 << 32) | inst):
            if (s.target == inst or table.entity_of.get((kind, inst)) != s.target
                    or table.spawned.get(s.target) != (kind, row)):
                return None
        if npc:
            spawn = row.get('spawn', {})
            if (s.ctx.get('npc') is not row or target['enpcBaseId'] != s.ctx.get('base')
                    or not (spawn.get('policy') == 'standing'
                            or spawn.get('policy') == 'quest-gated' and q in spawn.get('questIds', ()))):
                return None
            radius = 6
        else:
            effect = st.get('eventActionId'), (st.get('eventAction') or {}).get('CastTime', 0)
            if (OBJECTS.get(inst) != effect or s.ctx.get('base') is not None or s.ctx.get('eobjInstance') != inst
                    or s.ctx.get('eobj') != target.get('eobjId')):
                return None
            radius = min(target.get('radius') or 1, 1)
        if not _close(getattr(flow, 'attune_position', None), target['position'], radius):
            return None
        return target

    def route(self, flow, s, step):
        q = s.handler
        active = flow.mirror.active.get(q, {})
        seq = active.get('seq', 0)
        s.ctx.update(quest=q, seq=seq, slot=active.get('slot'), returned=[])
        target = self._site(flow, s)
        if not target:
            return _stop(flow, s, step, 'wrong placement or journal')
        s.ctx['arr_target'] = target
        actor = target.get('eobjId', target.get('enpcBaseId'))
        it = _script(flow, q, seq, actor)
        if not it and (q, seq) not in WATCH:
            return _stop(flow, s, step, 'missing scene evidence')
        if 'eobjId' in target:
            effect, seconds = OBJECTS[target['levelRow']]
            if effect:
                import station_flow
                s.ctx['arr_origin'] = tuple(flow.attune_position)
                return station_flow.cast_start(flow, s, step, it, config.PROFILE, (seconds, effect))
        flow._scene_begin(s, step, copy.deepcopy(it), config.PROFILE)

    def cast_done(self, flow, s, step, cast):
        target = self._site(flow, s)
        if (not target or target != s.ctx['arr_target'] or (cast['row'], cast['secs']) != OBJECTS[target['levelRow']]
                or not _close(flow.attune_position, s.ctx['arr_origin'], .99)):
            return _stop(flow, s, step, 'cast cancelled')
        s.ctx['arr_cast'] = cast['row']
        if (s.handler, s.ctx['seq']) in WATCH:
            self._request(flow, s, step, 'interact', -1)
        else:
            flow._scene_begin(s, step, copy.deepcopy(cast['it']), config.PROFILE)
        return step

    def scene_return(self, flow, s, step, scene, status, params):
        import scene_flow as sf
        if s.waiting == 'rules':
            return step
        q, seq = s.handler, s.ctx['seq']
        target = self._site(flow, s)
        run = s.ctx.get('run')
        if (not target or target != s.ctx['arr_target'] or not run or run.done or s.waiting != 'return'
                or s.ctx.get('sceneMode') != config.PROFILE or run.target != s.target
                or type(status) is not int or status != 0 or type(scene) is not int or run.cur != scene
                or not isinstance(params, (list, tuple)) or not 2 <= len(params) <= 4
                or any(type(n) is not int or not 0 <= n <= 0xffffffff for n in params)):
            return _stop(flow, s, step, 'stale, cancelled or malformed return')
        it = _script(flow, q, seq, target.get('enpcBaseId', target.get('eobjId')))
        if not it or run.it != it:
            return _stop(flow, s, step, 'scene source changed')
        chain = [r['scene'] for r in it['playPlan']]
        seen = s.ctx['returned']
        if seen + [scene] != chain[:len(seen)+1]:
            return _stop(flow, s, step, 'out of order')
        args = list(params[:-2])
        if scene == 0 or (q, scene) in ((65901, 9), (65962, 19), (65963, 3)):
            if args != [1]:
                return _stop(flow, s, step, 'not confirmed')
            s.ctx['confirmed'] = scene
        elif seq == 255:
            if len(args) != 2 or args[0] != 1 or args[1] not in (range(3) if q == 65960 else (0,)):
                return _stop(flow, s, step, 'invalid reward choice')
        elif args:
            return _stop(flow, s, step, 'unverified response')
        seen.append(scene)
        if (q, scene) == (65962, 19):
            # Stop here until the host actually consumes the quest item.
            self._request(flow, s, step, 'hand-over', scene, args)
            return step
        if seen != chain:
            out = sf.SceneStep()
            run._play(out, chain[len(seen)])
            step.notes.extend(out.notes)
            flow._scene_release(s, step, out.packets, out.finished)
            return step
        op = ('accept' if seq == 0 else 'complete' if seq == 255 else 'interact' if 'eobjId' in target
              else 'hand-over' if q == 65901 and seq == 2 else 'talk')
        if op == 'accept' or op == 'hand-over':
            if s.ctx.get('confirmed') != chain[0]:
                return _stop(flow, s, step, 'missing consent')
            args = [1]
        if (q, seq) == (65963, 1) and s.ctx.get('confirmed') != 3:
            return _stop(flow, s, step, 'missing scene 3 confirmation')
        if (q, seq) == (65962, 255) and not _receipt(flow.mirror.active[q]):
            return _stop(flow, s, step, 'missing hand-over receipt')
        self._request(flow, s, step, op, scene, args)
        return step

    def _request(self, flow, s, step, op, scene, raw=None):
        q, seq = s.handler, s.ctx['seq']
        target = s.ctx['arr_target']
        req = dict(type='quest-op', questId=q, seq=seq, op=op, npc=target.get('enpcBaseId', 0),
                   instance=target['levelRow'], scene=scene, result=1)
        if raw:
            req['raw'] = list(raw)
        if op == 'complete':
            req['choice'] = raw[1] if q == 65960 else -1
        if op == 'interact':
            action = OBJECTS[target['levelRow']][0]
            if action != s.ctx.get('arr_cast', 0):
                return _stop(flow, s, step, 'missing event action')
            req['eobj'] = target['eobjId']
            if action:
                req['eventAction'] = action
        if op == 'hand-over':
            item = DELIVERIES[q, seq]
            req.update(eventItem=item, items=[dict(eventItemId=item, count=1)])
        if (q, seq) == (65963, 1):
            req['confirmed'] = True
        seen = s.ctx['returned']
        if len(seen) > 1:
            req['previousScene'] = seen[-2]
        if (q, seq, op) == (65962, 255, 'complete'):
            req['previousScene'] = 19
        s.ctx['arr_request'] = req
        flow._rules(s, step, req)

    def after_rules(self, flow, s, step, msg):
        if not msg['accepted']:
            return _stop(flow, s, step, 'host refused ' + msg['op'])
        if (s.handler, msg['op']) == (65962, 'hand-over'):
            if not self._site(flow, s) or not _receipt(flow.mirror.active[65962]):
                return _stop(flow, s, step, 'missing banquet trade')
            it = _script(flow, 65962, 255, s.ctx['base'])
            s.ctx.update(returned=[], arr_request=None)
            flow._scene_begin(s, step, copy.deepcopy(it), config.PROFILE)
            return step
        flow._finish(s, step)
        return step

    def _update(self, flow, entry):
        # Only host battle updates can move a started field encounter forward.
        q = entry.get('quest')
        a = flow.mirror.active.get(q, {})
        old = a.get('seq')
        if ((q, old) not in BATTLES or not config.enabled() or not _slot(entry.get('slot'))
                or entry['slot'] != a.get('slot') or not _bytes(entry.get('vars'))
                or type(entry.get('seq')) is not int or a.get('arrStarted') != 1):
            return False
        if entry['seq'] == old:
            return (entry.get('counters') or {}).get(STARTS[q]) == 1
        return entry['seq'] == flow.plans.next_seq(q, old)

    def matches_reply(self, flow, msg):
        q, ctx, entry = msg.get('questId'), msg.get('ctx'), msg.get('entry')
        if msg.get('type') == 'quest-update' and isinstance(entry, dict) and entry.get('quest') in self:
            return set(msg) == {'type', 'entry'} and self._update(flow, entry)
        self._prune()
        s = next((v for v in flow.open.values() if v.handler in self and v.waiting == 'rules'
                  and v.pending_ctx == ctx), None)
        pending = self.pending.get(ctx) if type(ctx) is int else None
        if not s and not pending:
            return not (q in self or isinstance(entry, dict) and entry.get('quest') in self)
        req = pending or s.ctx.get('arr_request')
        if (not req or not config.enabled() or type(ctx) is not int or msg.get('type') != 'quest-result'
                or type(msg.get('accepted')) is not bool or q not in self or q != req['questId']
                or msg.get('op') != req['op'] or msg.get('updated') or q in flow.mirror.completed):
            return False
        seq = req['seq']
        active = flow.mirror.active.get(q)
        if not msg['accepted']:
            if entry or msg.get('cleared') or msg.get('completeFlag') or msg.get('reward'):
                return False
            self._forget(ctx)
            return True
        slot = msg.get('slot')
        if not _slot(slot):
            return False
        if req['op'] == 'accept':
            if active or any(e['slot'] == slot for e in flow.mirror.active.values()):
                return False
        elif (not active or active['seq'] != seq or active['slot'] != slot
              or s and slot != s.ctx.get('slot')):
            return False
        if req['op'] == 'complete':
            return (entry is None and msg.get('cleared') is True and msg.get('completeFlag') is True
                    and self._reward(flow, msg, req['choice']))
        if (msg.get('cleared') or msg.get('completeFlag') or msg.get('reward') or not isinstance(entry, dict)
                or type(entry.get('quest')) is not int or entry['quest'] != q or not _slot(entry.get('slot'))
                or entry['slot'] != slot or type(entry.get('seq')) is not int or not _bytes(entry.get('vars'))):
            return False
        if (q, seq) in BATTLES:
            started = (entry.get('counters') or {}).get(STARTS[q])
            if entry['seq'] != seq or type(started) is not int or started != 1:
                return False
        elif (q, req['op']) == (65962, 'hand-over'):
            if entry['seq'] != 255 or not _receipt(entry):
                return False
        elif entry['seq'] != flow.plans.next_seq(q, seq):
            return False
        self._forget(ctx)
        return True

    def _reward(self, flow, msg, choice):
        from inventory_flow import capacity, ip
        from unlock_routes import _inventory
        pay = self.plans.get(msg['questId'])['rewards']
        reward = msg.get('reward')
        loot = reward.get('loot') if isinstance(reward, dict) else None
        grants = pay['items'] + ([pay['optionalItems'][choice]] if choice >= 0 else [])
        drops = [dict(item=g['itemId'], qty=g['count']) for g in grants]
        if (not isinstance(loot, dict) or loot.get('source') != 'quest' or loot.get('accepted') is not True
                or type(reward.get('exp')) is not int or reward['exp'] < 0 or reward.get('gil') != pay['gil']
                or reward.get('items') != drops or loot.get('drops') != drops or not isinstance(loot.get('changed'), list)):
            return False
        touched, need = set(), {g['item']: g['qty'] for g in drops}
        for r in loot['changed']:
            if (not isinstance(r, dict) or any(type(r.get(k)) is not int for k in ('c', 's', 'item', 'qty'))
                    or not 0 <= r['s'] < capacity(r['c']) or r['qty'] <= 0 or r.get('hq') is not False
                    or (r['c'], r['s']) in touched):
                return False
            touched.add((r['c'], r['s']))
            if r['c'] == ip.GIL_CONTAINER:
                if r['item'] != ip.GIL_ITEM_ID or r['qty'] != loot.get('gil') or r['qty'] < pay['gil']:
                    return False
            elif r['c'] in ip.BAGS and r['item'] in need:
                need[r['item']] -= r['qty']
            else:
                return False
        if (ip.GIL_CONTAINER, 0) not in touched or any(v > 0 for v in need.values()):
            return False
        self.receipt = (msg, _inventory(flow), [dict(c) for c in loot['changed']])
        return True

    def sync_inventory(self, flow, msg):
        from unlock_routes import _inventory
        if self.receipt and self.receipt[0] is msg:
            _, inv, changes = self.receipt
            self.receipt = None
            if inv is not None and inv is _inventory(flow) and msg['questId'] in flow.mirror.completed:
                inv.apply(changes)
                return True
        return False

    def _forget(self, ctx):
        self.pending.pop(ctx, None)
        self.expires.pop(ctx, None)

    def _prune(self):
        for ctx, deadline in list(self.expires.items()):
            if deadline <= time.monotonic():
                self._forget(ctx)

    def position(self, bridge, rows, pos):
        import range_flow as rg
        from event_flow import RULES_WAIT_S
        self._prune()
        f = bridge.evflow
        if not config.enabled() or f.open or f.table.territory != int(bridge.a.territory):
            return
        for row in rows:
            q, seq, inst = rg.key_of(row)
            if RANGES.get((q, seq)) != inst or row['eventType'] != rg.TYPE_WITHIN or row.get('shape') != 'cylinder':
                continue
            st = self._current(f, q, seq)
            target = (st or {}).get('eventRange')
            if (not target or target['levelRow'] != inst or target['territory'] != f.table.territory
                    or target.get('matrix') != row.get('matrix')):
                continue
            tracker = rg.tracker_of(f)
            key = rg.key_of(row)
            if not _close(pos, pos, 0):
                continue
            if not rg.contains(row, pos):
                tracker.sent.pop(key, None)
                continue
            if key in tracker.sent or any(r['questId'] == q for r in self.pending.values()):
                continue
            ctx = next(f._ctx)
            req = dict(type='quest-op', op='range', questId=q, seq=seq, npc=0, scene=-1, listener=5000000,
                       levelRow=inst, instance=inst, result=1, ctx=ctx)
            self.pending[ctx] = req
            self.expires[ctx] = time.monotonic() + RULES_WAIT_S
            tracker.sent[key] = config.PROFILE
            try:
                bridge.link.send(**req)
            except Exception:
                self._forget(ctx)
                tracker.sent.pop(key, None)
                raise

    def spawn_objects(self, front, flow, retire):
        import e3_exp as e3
        import event_packets as ep
        table, wanted = flow.table, {}
        for q, active in flow.mirror.active.items():
            if q not in self or int(front.a.territory) != table.territory:
                continue
            st = self._current(flow, q, active['seq'])
            for obj in (st or {}).get('targetEobj', []):
                row = _row(table, obj, 'eobj')
                if row and obj['levelRow'] in OBJECTS:
                    wanted[obj['levelRow']] = q, row
        ours = table.__dict__.setdefault('arr_spawned', {})
        for inst, (q, aid, idx) in list(ours.items()):
            if inst not in wanted or wanted[inst][0] != q or table.entity_of.get(('eobj', inst)) != aid:
                retire(inst, aid, idx)
                del ours[inst]
        count = 0
        for inst, (q, row) in wanted.items():
            if ('eobj', inst) in table.entity_of or not front.free:
                continue
            idx, aid = min(front.free), front.next_id
            opc, payload = ep.object_spawn(idx, ep.OBJECT_KIND['EventObj'], row['eobjBaseId'], aid, tuple(row['position']),
                                           rotation=e3.quant_rot(float(row.get('yaw') or 0)), layout_id=inst,
                                           event_id=q, targetable=0)
            front.c.ipc('ObjectSpawn', payload, opcode=opc, src=aid)
            front.free.remove(idx)
            front.next_id += 1
            table.spawned[aid] = ('eobj', row)
            table.entity_of['eobj', inst] = aid
            ours[inst] = q, aid, idx
            count += 1
        return count
