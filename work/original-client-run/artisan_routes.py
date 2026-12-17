"""Verified, opt-in guild and introductory conversations for the eleven stage-one artisans.

One ordinary guild dialogue, one offer and one tool report per profession.
Scene numbers come from the supplied script records. No entry, item, skill or
class is unlocked locally. Only the host can confirm a journal change.
"""
import hashlib
import json
import os
from pathlib import Path

from expansion_quests import Expansion, _distance, _read
from unlock_routes import _inventory, _target

_ROOT = Path(__file__).resolve().parents[2]
_CLIENT = _ROOT / 'data/original-client'
_MANIFEST = _ROOT / 'work/codex/integration/artisan-front/plans.json'
_DIGEST = 'bc3de1438cd762e02460b9ab84d77cd2d0972bac6f84a5da4e1ba031410d73ab'
ALLOWED = (65720, 65674, 65721, 65827, 65722, 65809, 65723, 66144,
           65724, 65641, 65725, 66070, 65726, 66111, 65727, 65807,
           65728, 66133, 65729, 65539, 66670, 66643)
_SWITCHES = ('OF_SCENES_NEW', 'OF_DOH', 'OF_DOH_INTRO')


def ids():
    return ALLOWED if all(os.environ.get(k) == '1' for k in _SWITCHES) else ()


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':')).encode()).hexdigest()


def _binding(npc, qid, row, required_level=1):
    if not npc:
        return False
    level = npc.get('levelRow') or {}
    links = [h for h in npc.get('handlers', ()) if h.get('questId') == qid]
    return (npc.get('instanceId') == level.get('row') == row['instance']
            and level.get('territory') == row['territory'] and level.get('match') == 'instanceId'
            and npc.get('enpcBaseId') == row['npc'] and (npc.get('spawn') or {}).get('policy') == 'standing'
            and _distance(npc.get('position'), row['position']) < .02 and len(links) == 1
            and links[0].get('kind') == 'Quest' and links[0].get('handlerId') == qid
            and links[0].get('level') == required_level and links[0].get('role') == row['role'])


def _project(route, source, tables):
    qid = route['questId']
    story = json.loads(_read(_ROOT / f'data/story/scenes/{qid}.json'))
    if (_digest(source) != route['stageHash'] or _digest(story) != route['sceneHash'] or
            source['quest'] != story['questId'] or route['nativeId'] != story['nativeId']):
        raise ValueError('unreviewed introduction')
    guild = route['kind'] == 'guild-join'
    route.update(level=source['level'], previous=source['previous'], optionalItems=[],
                 guild=qid if guild else source['previous'][0])
    steps, interactions = [], []
    for row in route['steps']:
        z = row['territory']
        if z not in tables:
            tables[z] = json.loads(_read(_CLIENT / f'npcs/{z}.json'))['npcs']
        npc, = [a for a in tables[z] if a['instanceId'] == row['instance']]
        if not _binding(npc, qid, row):
            raise ValueError('unreviewed placement')
        seq, actor = row['seq'], row['npc']
        scene, = row['scenes']
        kind = 'guild-join-dialogue' if guild else ('accept' if seq == 0 else 'report')
        role = 'talk' if guild else ('offer' if seq == 0 else 'reward')
        play = [dict(scene=scene, playAfter=None, when=None)]
        item = dict(scene=scene, role=role, isCutscene=False, cutscenes=[], handsOverItems=False,
                    offer=role == 'offer', accepted=role == 'offer', reward=role == 'reward',
                    completed=role == 'reward')
        interaction = dict(sequence=seq, stepType=kind, actor=dict(id=actor, kind='ENpc'),
                           headScene=scene, playPlan=play, scenes=[item], completesStep=True,
                           confidence='static-verified', tradeItems=[])
        interactions.append(interaction)
        target = dict(enpcBaseId=actor, levelRow=row['instance'], territoryId=z, position=row['position'])
        steps.append(dict(seq=seq, type=kind, targetEnpc=[target], scenes=[item],
                          interactions=[dict(actorId=actor, playPlan=play, completesStep=True)]))
    q = dict(questId=qid, name=source['name'], nativeId=route['nativeId'], level=source['level'],
             requirements=dict(categoryId=1, previous=source['previous'], previousJoin='all'),
             rewards=source['reward'] or dict(gil=0, expFactor=0, items=[], optionalItems=[]),
             steps=steps, capabilities=['guild-join'] if guild else [],
             trial=dict(source='doh-stage1', requires='OF_DOH_INTRO'))
    return q, dict(questId=qid, interactions=interactions)


def apply(plans, log):
    selected = ids()
    if not selected or not getattr(plans, 'scenes_new', False) or hasattr(plans, 'artisan_routes'):
        return []
    try:
        raw = _read(_MANIFEST)
        if hashlib.sha256(raw).hexdigest() != _DIGEST:
            raise ValueError('unreviewed artisan plan')
        data = json.loads(raw)
        if (data['schema'] != 1 or tuple(q['questId'] for q in data['quests']) != ALLOWED
                or any(plans.get(qid) is not None for qid in selected)):
            raise ValueError('existing or unexpected quest')
        stage = json.loads(_read(_CLIENT / 'systems/doh-stage1/stage1.json'))
        sources = [s for s in stage['quests'] if s['kind'] in ('guild-join', 'talk')]
        if tuple(s['quest'] for s in sources) != ALLOWED:
            raise ValueError('stage-one mismatch')
        tables, routes, definitions, docs = {}, {}, {}, {}
        for row, source in zip(data['quests'], sources, strict=True):
            qid = row['questId']
            definitions[qid], docs[qid] = _project(row, source, tables)
            routes[qid] = row
    except (OSError, KeyError, TypeError, ValueError, AttributeError, IndexError) as exc:
        log('Artisan introductions disabled: sources unavailable or inconsistent (%s)' % type(exc).__name__)
        return []
    plans.artisan_routes = ArtisanRoutes(routes, docs)
    plans.quests.update(definitions)
    log('Artisan introductions loaded: 11 guilds and 11 tools, host authorization required')
    return list(selected)


class ArtisanRoutes(Expansion):
    def handin_replay(self, plans):
        # No live client producer identifies a selected bag slot. Keep the
        # synthetic hand-in path separate from the 22 conversation routes.
        if getattr(plans, 'artisan_routes', None) is self and ids():
            import artisan_handins
            return artisan_handins.load(plans)
        return None

    def eligible(self, mirror, qid):
        row = self.routes[qid]
        return (qid in ids() and mirror.level >= row['level'] and qid not in mirror.completed
                and row['guild'] in getattr(mirror, 'artisan_eligible', ())
                and all(i in mirror.completed for i in row['previous']))

    @staticmethod
    def visible_ids(table, n, existing, mirror):
        # Both participants in every registered route already use standing placements.
        return existing

    def _site(self, flow, s, seq):
        from event_flow import _available
        qid, m = s.handler, flow.mirror
        active = m.active.get(qid)
        row = next((r for r in self.routes[qid]['steps'] if r['seq'] == seq), None)
        if (type(seq) is not int or row is None or not flow.scene_docs or not self.eligible(m, qid)
                or flow.table.territory != row['territory'] or s.ctx.get('base') != row['npc']
                or _distance(getattr(flow, 'attune_position', None), row['position']) > 6
                or not _target(flow.table, s, row)):
            return None
        if seq == 0:
            if not _available(flow.plans, m, qid):
                return None
        elif (_inventory(flow) is None or not active or type(active.get('seq')) is not int or active['seq'] != seq
              or type(active.get('slot')) is not int or not 0 <= active['slot'] < 30
              or s.ctx.get('slot') != active['slot']):
            return None
        npc = flow.table.by_instance.get(row['instance'])
        if npc is not s.ctx.get('npc') or not _binding(npc, qid, row):
            return None
        return row

    def scene_return(self, flow, s, step, scene, status, params):
        if s.waiting == 'rules':
            return step
        qid = s.handler
        if self.routes[qid]['kind'] != 'guild-join':
            return super().scene_return(flow, s, step, scene, status, params)

        def abort():
            flow._finish(s, step, result=0)
            return step

        # A declined guild dialogue has no journal slot. Its decoded YesNo call
        # ordinal is not the player's reply. Use the existing guild confirmation.
        from event_flow import guild_join_result
        if type(status) is not int or status != 0 or s.waiting != 'return':
            return abort()
        row = self._site(flow, s, s.ctx.get('seq'))
        run = s.ctx.get('run')
        if (not row or not run or run.done or type(scene) is not int or run.cur != scene or [scene] != row['scenes']
                or s.ctx.get('returned') != [] or not isinstance(params, (list, tuple)) or len(params) != 3
                or any(type(n) is not int or not 0 <= n <= 0xffffffff for n in params)
                or params[0] != guild_join_result(qid)):
            return abort()
        result = run.on_return(scene, [params[0]])
        if (not run.done or run.outcome.get('guildJoined') is not True or result.finished != [qid]
                or result.travel or [a.get('op') for a in result.rules] != ['complete']):
            return abort()
        result.rules[0].update(instance=row['instance'], seq=0, scene=scene, scenes=[scene], result=1)
        s.ctx.update(expansion_request=row, returned=[scene])
        flow._scene_apply(s, step, result)
        return step

    def matches_reply(self, flow, msg):
        # A synthetic receipt must never be interpreted as a generic quest update.
        if msg.get('op') in ('artisan-offer', 'artisan-select', 'artisan-confirm', 'artisan-cancel'):
            return False
        qid = msg.get('questId')
        if qid not in self or msg.get('accepted') is not True:
            return super().matches_reply(flow, msg)
        row = self.routes[qid]
        if not self.eligible(flow.mirror, qid):
            return False
        if row['kind'] == 'guild-join':
            s = flow.open.get(qid)
            site, = row['steps']
            return (s is not None and s.waiting == 'rules' and s.ctx.get('expansion_request') is site
                    and type(msg.get('ctx')) is int and msg['ctx'] == s.pending_ctx
                    and msg.get('type') == 'quest-result' and msg.get('op') == 'complete'
                    and flow.table.territory == site['territory'] and qid not in flow.mirror.active
                    and msg.get('entry') is None and msg.get('reward') is None and not msg.get('updated')
                    and msg.get('completeFlag') is True and msg.get('cleared') is False
                    and type(msg.get('slot')) is int and msg['slot'] == -1)
        if not super().matches_reply(flow, msg):
            return False
        if msg['op'] == 'accept':
            return msg['entry']['vars'] == [0]*6
        return self._check_reward(flow, msg)

    @staticmethod
    def _check_reward(flow, msg):
        from inventory_flow import capacity, ip
        qid = msg['questId']
        expected = flow.plans.get(qid)['rewards']
        drops = [dict(item=g['itemId'], qty=g['count']) for g in expected['items']]
        reward = msg.get('reward')
        loot = reward.get('loot') if isinstance(reward, dict) else None
        if (not isinstance(loot, dict) or loot.get('accepted') is not True or loot.get('source') != 'quest'
                or type(reward.get('exp')) is not int or reward['exp'] < 0
                or type(loot.get('gil')) is not int or not 0 <= loot['gil'] <= 999999999
                or loot.get('type') != 'inv-loot' or loot.get('drops') != drops or reward.get('items') != drops
                or type(reward.get('gil')) is not int or reward['gil'] != expected['gil']
                or not isinstance(loot.get('changed'), list)):
            return False
        if any(type(d[k]) is not int for rows in (reward['items'], loot['drops'])
               for d in rows for k in ('item', 'qty')):
            return False
        inv = _inventory(flow)
        if inv is None or (expected['gil'] and inv.gil + expected['gil'] != loot['gil']):
            return False
        seen, counts = set(), {d['item']: 0 for d in drops}
        for slot in loot['changed']:
            if (not isinstance(slot, dict) or any(type(slot.get(k)) is not int for k in ('c', 's', 'item', 'qty'))
                    or type(slot.get('cond')) is not int or not 0 <= slot['cond'] <= 65535
                    or not 0 <= slot['s'] < capacity(slot['c']) or slot.get('hq') is not False):
                return False
            key = (slot['c'], slot['s'])
            if key in seen:
                return False
            seen.add(key)
            if key == (ip.GIL_CONTAINER, 0):
                if slot['item'] != 1 or loot['gil'] != slot['qty']:
                    return False
                continue
            item = slot['item']
            if (item not in counts or slot['qty'] <= 0 or slot['c'] not in (*ip.BAGS, 3500)
                    or (slot['c'] == 3500 and item != drops[0]['item'])):
                return False
            before = inv.slots.get(key)
            prior = before.get('qty') if before and before.get('item') == item else 0
            if (type(prior) is not int or slot['qty'] <= prior
                    or (before and (prior <= 0 or item == drops[0]['item'] or before.get('hq') is not False))):
                return False
            counts[item] += slot['qty'] - prior
        if ((ip.GIL_CONTAINER, 0) in seen) != bool(expected['gil']):
            return False
        if counts != {d['item']: d['qty'] for d in drops}:
            return False
        flow.artisan_receipt = (msg, msg['ctx'], qid, inv, [dict(s) for s in loot['changed']])
        return True

    @staticmethod
    def sync_inventory(flow, msg):
        receipt = getattr(flow, 'artisan_receipt', None)
        if not receipt or receipt[0] is not msg or receipt[1:3] != (msg.get('ctx'), msg.get('questId')):
            return False
        del flow.artisan_receipt
        inv = receipt[3]
        if (inv is None or _inventory(flow) is not inv or receipt[2] not in flow.mirror.completed
                or msg.get('accepted') is not True or msg.get('op') != 'complete'):
            return False
        inv.apply(receipt[4])
        return True
