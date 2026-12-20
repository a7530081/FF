"""Scene acknowledgements for three independent job introductions.

The host authorizes each site before play. The front never creates journal
entries, inventory grants, flags or qualifications on its own.
"""
import json
import os
import re
import time
from pathlib import Path

import msq_runtime as batch
from unlock_routes import _inventory

ROOT = Path(__file__).resolve().parents[2]
SITES = ROOT / 'data/original-client/quests/hw-job-sites.json'
DIGEST = 'ebc3b1b8a3742e6c31c430e19381009c8098708abde43fc348b0c299ce00e08d'
GATES = ('OF_HW_JOBS', 'OF_HW_QUESTS', 'OF_SCENES_NEW', 'OF_QUEST_VARS',
         'OF_EXPANSION_TERRAIN', 'OF_E27_EXPANSION_NPCS')
# Existing job payments in Runs.OptionalQualification, in equipped slot order.
PAYMENTS = {67232: (8574, 10462, 3100, 3367), 67589: (8839, 10400, 3102, 3370),
            67548: (8840, 10524, 3090, 3355)}
LEADS = {67232: 67645, 67589: 67646, 67548: 67659}
ALLOWED = frozenset((*LEADS, *LEADS.values()))
# Original promotion and physical stone checks are applied again at the host.
ENTRY_CLASSES = frozenset((*range(1, 8), *range(19, 31)))


def enabled():
    return all(os.environ.get(flag) == '1' for flag in GATES)


def apply(plans, log):
    if not enabled() or not plans.scenes_new or hasattr(plans, 'hw_quests'):
        return []
    try:
        from hw_job_view import classes
        if {r['unlockQuest'] for r in classes().values()} != PAYMENTS.keys():
            raise ValueError('job profile')
        manifest = batch._source(SITES, DIGEST)
        routes = {q['questId']: q for q in manifest['quests']}
        if manifest['schema'] != 1 or routes.keys() != ALLOWED or ALLOWED.intersection(plans.quests):
            raise ValueError('duplicate or missing job route')
        projected = {}
        for q, row in routes.items():
            # The shared file carries only reviewed sites. Read the local name,
            # without adding another copy of the scene script to the runtime.
            doc = json.loads((ROOT / ('data/story/scenes/%s.json' % q)).read_text(encoding='utf-8-sig'))
            if doc['questId'] != q or row['level'] != 50 or row['previous'] != [LEADS.get(q, 65964)]:
                raise ValueError('job source')
            stages = []
            for st in row['steps']:
                kind = ('guild-join-dialogue' if q not in PAYMENTS else
                        'report' if st['seq'] == 255 else st['op'])
                targets = [dict(enpcBaseId=p['actor'], levelRow=p['instance'], territoryId=p['territory'],
                                position=p['position']) for p in st['sites']]
                stages.append(dict(seq=st['seq'], type=kind, targetEnpc=targets, targetEobj=[], scenes=[]))
            items = [dict(itemId=i, count=1, hq=False) for i in PAYMENTS.get(q, ())]
            projected[q] = dict(questId=q, level=50, name=doc['name'], steps=stages,
                                requirements=dict(previous=row['previous'], previousJoin='all', startClassJobId=0),
                                rewards=dict(gil=0, expFactor=200 if items else 0, items=items, optionalItems=[]),
                                trial=dict(source='hw-job-sites', requires='OF_HW_QUESTS'))
    except (ImportError, OSError, KeyError, ValueError, TypeError, AttributeError) as exc:
        log('HW introductions disabled: unverified source (%s)' % type(exc).__name__)
        return []
    plans.hw_quests = JobSites(routes)
    plans.quests.update(projected)
    return list(routes)


def _interaction(stage, site):
    scenes, clips, op = site['scenes'], site['clips'], stage['op']
    play, rows = [], []
    for i, scene in enumerate(scenes):
        # MCH has a separate clip (20) before reward (21). AST has both in 21.
        clip = clips if not i else []
        role = ('offer' if op == 'accept' and not i else 'accepted' if op == 'accept' else
                'reward' if stage['seq'] == 255 and scene == scenes[-1] else 'cutscene' if clip else 'talk')
        play.append(dict(scene=scene, playAfter=scenes[i-1] if i else None, when=None))
        rows.append(dict(scene=scene, role=role, isCutscene=bool(clip), cutscenes=[dict(id=n) for n in clip],
                         handsOverItems=False, fadeOutWithoutFadeIn=False))
    return dict(sequence=stage['seq'], stepType=op, actor=dict(id=site['actor'], kind='npc'),
                headScene=scenes[0], playPlan=play, scenes=rows, completesStep=False)


def _state(m, q):
    if q not in m.active:
        return (0, None, 0)
    e = m.active[q]
    seq, slot, mask, values = e.get('seq'), e.get('slot'), e.get('hwSeen', 0), e.get('vars')
    if (q not in PAYMENTS or not batch._ident(seq) or not batch._valid_slot(slot)
            or type(e.get('acceptJob')) is not int or e['acceptJob'] != m.job_id
            or type(mask) is not int or not 0 <= mask < 7
            or mask and (q, seq) not in ((67232, 3), (67548, 2))
            or not _vars(values, mask)):
        return None
    return seq, slot, mask


def _vars(values, mask):
    # Inferred client layout from multi-talk-flags. Only the host's explicit
    # hwSeen counter can identify a previously credited actor.
    flags = sum(128 >> i for i in range(3) if mask & (1 << i))
    return (isinstance(values, list) and all(type(v) is int for v in values)
            and values == [mask.bit_count(), 0, 0, 0, 0, flags])


def _empty(msg):
    return (msg.get('entry') is None and not msg.get('completeFlag') and not msg.get('cleared')
            and not msg.get('reward') and not msg.get('updated') and not msg.get('tradeDone'))


class JobSites:
    def __init__(self, routes):
        self.routes = routes
        self.stages = {(q, st['seq']): st for q, row in routes.items() for st in row['steps']}

    def __contains__(self, q):
        return type(q) is int and q in self.routes

    def _qualified(self, m, q):
        required = {65964, *self.routes[q]['previous']}
        return (enabled() and q not in m.completed and required <= m.completed and not required.intersection(m.active)
                and type(m.level) is int and 50 <= m.level <= 100
                and type(m.job_id) is int and m.job_id in ENTRY_CLASSES
                and (m.offers_job is None or m.offers_job == m.job_id and q not in m.class_blocked))

    def eligible(self, m, q):
        return (q in self and q not in m.active and (q not in PAYMENTS or len(m.active) < 30)
                and self._qualified(m, q))

    def _site(self, flow, s):
        m, q, table, n = flow.mirror, s.handler, flow.table, s.ctx.get('npc')
        state = _state(m, q)
        if (not state or not n or not flow.scene_docs or len(flow.open) != 1 or flow.open.get(q) is not s
                or state != s.ctx['hw_state'] or (m.job_id, m.level) != s.ctx['hw_role']
                or not self._qualified(m, q) or not state[0] and not self.eligible(m, q)
                or state[0] == 255 and _inventory(flow) is None):
            return None
        stage = self.stages.get((q, state[0]))
        if not stage:
            return None
        for index, site in enumerate(stage['sites']):
            if (state[2] & (1 << index) or s.ctx.get('base') != site['actor']
                    or not batch._same_actor(table, n, site) or not batch._target(table, s, site)
                    or not batch._at(getattr(flow, 'attune_position', None), site, 6)):
                continue
            spawn = n.get('spawn', {})
            if (spawn.get('policy') == 'standing' or
                    spawn.get('policy') == 'quest-gated' and q in spawn.get('questIds', ())):
                if any(h.get('kind') == 'Quest' and h.get('questId') == h.get('handlerId') == q
                       and h.get('evidence') == 'client-sheet' for h in n.get('handlers', ())):
                    return stage, site, index
        return None

    def route(self, flow, s, step):
        q, m = s.handler, flow.mirror
        s.ctx.update(quest=q, hw_state=_state(m, q), hw_role=(m.job_id, m.level))
        location = self._site(flow, s)
        if not location:
            flow._finish(s, step, result=0)
            return
        stage, site, _ = location
        s.ctx.update(hw_location=location, seq=stage['seq'], hw_phase='begin')
        flow._rules(s, step, dict(type='quest-op', op='hw-begin', questId=q, seq=stage['seq'],
                                  npc=site['actor'], instance=site['instance']))

    def begin_reply(self, flow, msg, step):
        if msg.get('op') != 'hw-begin':
            return False
        q = msg.get('questId')
        s = flow.open.get(q) if q in self else None
        if (not s or msg.get('type') != 'quest-result' or s.waiting != 'rules'
                or type(msg.get('ctx')) is not int or msg['ctx'] != s.pending_ctx
                or s.ctx.get('hw_phase') != 'begin'):
            step.ignored_reply = True
            return True
        s.pending_ctx = None
        nonce = msg.get('nonce')
        if (msg.get('accepted') is not True or not _empty(msg)
                or not isinstance(nonce, str) or not re.fullmatch('[0-9a-f]{32}', nonce)
                or self._site(flow, s) != s.ctx['hw_location']):
            flow._finish(s, step, result=0)
            step.ignored_reply = True
            return True
        stage, site, _ = s.ctx['hw_location']
        s.ctx.update(hw_phase='playing', hw_nonce=nonce, hw_started=time.monotonic(), hw_seen=[])
        try:
            flow._scene_begin(s, step, _interaction(stage, site), 'hw-job')
        except (AttributeError, IndexError, KeyError, TypeError, ValueError):
            if flow.open.get(q) is s:
                flow._finish(s, step, result=0)
            step.ignored_reply = True
        return True

    def scene_return(self, flow, s, step, scene, status, params):
        import scene_flow as sf

        def stop():
            flow._finish(s, step, result=0)
            return step

        if s.waiting == 'rules':
            return step
        run = s.ctx.get('run')
        if (s.waiting != 'return' or s.ctx.get('hw_phase') != 'playing' or s.ctx.get('sceneMode') != 'hw-job'
                or time.monotonic() - s.ctx['hw_started'] >= 1200 or self._site(flow, s) != s.ctx['hw_location']
                or not run or run.done or run.target != s.target or run.handler != s.handler
                or type(scene) is not int or run.cur != scene or type(status) is not int or status != 0
                or not isinstance(params, (list, tuple)) or not 2 <= len(params) <= 4
                or any(type(v) is not int or not 0 <= v <= 0xffffffff for v in params)):
            return stop()
        stage, site, _ = s.ctx['hw_location']
        order, seen = site['scenes'], s.ctx['hw_seen']
        i = len(seen)
        expected = _interaction(stage, site)
        if (seen + [scene] != order[:i+1] or run.it != expected
                or run.by_scene.get(scene) != expected['scenes'][i]):
            return stop()
        # The final two uint32s are the quest handler tail, never dialogue results.
        # The lead-in returns its final YesNo result. MCH scene 20 is a clip,
        # and only the following 21 carries the reward answer.
        op, args = stage['op'], list(params[:-2])
        required = ([1] if op == 'accept' and i == 0 else
                    [1, 0] if op == 'complete' and scene == order[-1] else [])
        if args != required:
            return stop()
        seen.append(scene)
        out = sf.SceneStep()
        if seen != order:
            run._play(out, order[len(seen)])
            step.notes.extend(out.notes)
            flow._scene_release(s, step, out.packets, out.finished)
            return step
        nonce = s.ctx.pop('hw_nonce', None)
        if not nonce:
            return stop()
        request = dict(type='quest-op', op=op, questId=s.handler, seq=stage['seq'], npc=site['actor'],
                       instance=site['instance'], scene=scene, scenes=list(seen), nonce=nonce, result=1)
        if op == 'accept':
            request['args'] = [1]
        if op == 'complete':
            request['args'] = args
        if stage['seq'] == 255:
            request['choice'] = -1
        if site['clips']:
            request['cutsceneDone'] = list(site['clips'])
        run._finish(out)
        s.ctx.update(hw_phase='commit', deferred=(out.packets, out.finished))
        flow._rules(s, step, request)
        return step

    def matches_reply(self, flow, msg):
        ctx = msg.get('ctx')
        s = next((x for x in flow.open.values() if x.handler in self and x.waiting == 'rules'
                  and x.pending_ctx == ctx), None)
        entry, q = msg.get('entry'), msg.get('questId')
        if s is None:
            # Other jobs and ordinary updates have independent reply checks.
            return not (q in self or isinstance(entry, dict) and entry.get('quest') in self)
        if (msg.get('type') != 'quest-result' or q not in self or q != s.handler or type(ctx) is not int
                or type(msg.get('accepted')) is not bool or s.ctx.get('hw_phase') != 'commit'
                or not enabled() or msg.get('updated') or msg.get('tradeDone')):
            return False
        stage, site, index = s.ctx['hw_location']
        seq, slot, mask = s.ctx['hw_state']
        if (msg.get('op') != stage['op'] or flow.table.territory != site['territory']
                or _state(flow.mirror, q) != s.ctx['hw_state'] or q in flow.mirror.completed
                or (flow.mirror.job_id, flow.mirror.level) != s.ctx['hw_role']):
            return False
        if not msg['accepted']:
            return _empty(msg)
        if q not in PAYMENTS:
            return (msg.get('completeFlag') is True and msg.get('cleared') is False
                    and entry is None and msg.get('reward') is None and msg.get('slot') == -1)
        if not batch._valid_slot(msg.get('slot')):
            return False
        if seq == 0:
            slot = msg['slot']
            if any(a['slot'] == slot for a in flow.mirror.active.values()):
                return False
        elif slot != msg['slot']:
            return False
        if seq == 255:
            return (msg.get('cleared') is True and msg.get('completeFlag') is True and entry is None
                    and _reward(flow, msg))
        next_seq = flow.plans.next_seq(q, seq)
        if len(stage['sites']) == 3:
            mask |= 1 << index
            if mask < 7:
                next_seq = seq
            else:
                mask = 0
        if (msg.get('cleared') or msg.get('completeFlag') or msg.get('reward') is not None
                or not isinstance(entry, dict) or not batch._valid_slot(entry.get('slot')) or slot != entry['slot']
                or not batch._ident(entry.get('quest')) or entry['quest'] != q
                or not batch._ident(entry.get('seq')) or entry['seq'] != next_seq
                or type(entry.get('acceptJob')) is not int or entry['acceptJob'] != flow.mirror.job_id):
            return False
        counters = entry.get('counters') or {}
        actual = counters.get('hwSeen', 0) if isinstance(counters, dict) else None
        return type(actual) is int and actual == mask and _vars(entry.get('vars'), mask)

    @staticmethod
    def sync_inventory(flow, msg):
        proof = getattr(flow, 'hw_reward', None)
        if proof is None or proof[0] is not msg:
            return False
        del flow.hw_reward
        inv, changes = proof[1:]
        if inv is not _inventory(flow) or msg['questId'] not in flow.mirror.completed:
            return False
        inv.apply(changes)
        return True


def _reward(flow, msg):
    from inventory_flow import capacity, ip
    q = msg['questId']
    wanted = dict(zip(PAYMENTS[q], (13, 0, 3, 6), strict=True))
    inv, reward = _inventory(flow), msg.get('reward')
    loot = reward.get('loot') if isinstance(reward, dict) else None
    if (inv is None or not isinstance(loot, dict) or loot.get('type') != 'inv-loot' or loot.get('source') != 'quest'
            or loot.get('accepted') is not True or type(reward.get('exp')) is not int or reward['exp'] <= 0
            or type(reward.get('gil')) is not int or reward['gil'] != 0 or type(loot.get('gil')) is not int
            or loot['gil'] != inv.gil or not isinstance(loot.get('changed'), list) or len(loot['changed']) != 4):
        return False
    for grants in (reward.get('items'), loot.get('drops')):
        if (not isinstance(grants, list) or len(grants) != 4
                or any(not isinstance(g, dict) or type(g.get('item')) is not int
                       or type(g.get('qty')) is not int or g['qty'] != 1 for g in grants)
                or {g['item'] for g in grants} != wanted.keys()):
            return False
    touched = set()
    for change in loot['changed']:
        if (not isinstance(change, dict) or any(type(change.get(k)) is not int for k in ('c', 's', 'item', 'qty', 'cond'))
                or change['item'] not in wanted or change['qty'] != 1 or change['cond'] != 30000
                or change.get('primary') is not True or change.get('hq') is not False):
            return False
        c, slot, item = change['c'], change['s'], change['item']
        if (c not in (*ip.BAGS, ip.armoury_for_equip_slot(wanted.pop(item)))
                or not 0 <= slot < capacity(c) or (c, slot) in touched or inv.slots.get((c, slot))):
            return False
        expected_look = item in (3102, 3370) and os.environ.get('OF_E27_GLAMOUR') == '1'
        if expected_look or 'glamour' in change or 'stains' in change:
            if (item not in (3102, 3370) or type(change.get('glamour')) is not int
                    or change['glamour'] != 0 or change.get('stains') != [6, 0]
                    or any(type(v) is not int for v in change['stains'])):
                return False
        touched.add((c, slot))
    flow.hw_reward = msg, inv, [dict(c) for c in loot['changed']]
    return True
