"""Trial-only appearance unlocks. Reuse the reviewed conversation/reply checks.

Never infer a delivery from a reward or an NPC visit. Only an accepted, matching
host reply may change the journal or the inventory mirror.
"""
import hashlib
import json
import os
from pathlib import Path

from expansion_quests import Expansion, _choice, _distance, _read

SWITCH = 'OF_UNLOCK_ROUTE_TRIAL'
ALLOWED = (66957, 68553, 66235)
_REQUIRED = ('OF_SCENES_NEW', 'OF_E27_GLAMOUR', 'OF_QUEST_ALLOW_HANDOVER', 'OF_QUEST_VARS')
_ROOT = Path(__file__).resolve().parents[2]
_MANIFEST = _ROOT / 'work/codex/integration/unlock-routes/plans.json'
_DIGEST = 'b940541250fa80495e8223ee143392d645616c067c23b2d7b6672877c168a897'
_CLIENT = _ROOT / 'data/original-client'
_ROLES = {(66957, 0): ['offer', 'accepted'], (66957, 1): ['item-hand-over', 'talk'],
          (66957, 255): ['reward'], (68553, 0): ['offer', 'accepted'], (68553, 1): ['talk'],
          (68553, 255): ['item-hand-over', 'reward'], (66235, 0): ['offer'],
          (66235, 255): ['item-hand-over', 'reward']}


def ids():
    if not os.environ.get(SWITCH) or any(os.environ.get(k) != '1' for k in _REQUIRED):
        return ()
    if os.environ.get('OF_QUEST_VARS_SEED') == 'off':
        return ()
    values = [s.strip() for s in os.environ[SWITCH].split(',')]
    known = {str(q): q for q in ALLOWED}
    if len(values) != len(set(values)) or any(s not in known for s in values):
        return ()
    return tuple(known[s] for s in values)


def _load(route):
    qid = route['questId']
    folder = _CLIENT / 'quests' / route['lane']
    name = f'{qid}.json'
    bundle = json.loads(_read(folder / name))
    q = bundle if qid == 66957 else bundle['definition']
    doc = json.loads(_read(folder / 'scenes' / name))
    raw = json.loads(_read(_ROOT / 'data/story/scenes' / name))
    req = q['requirements']
    if (any(d['questId'] != qid or d['nativeId'] != q['nativeId'] for d in (q, doc, raw))
            or q['level'] != route['level'] or doc['level'] != route['level'] or req['categoryId'] != 1
            or req['previous'] != route['previous'] or req['previousJoin'] != 'all'
            or q['rewards']['optionalItems'] or q['capabilities'] not in ([], ['hand-over'])):
        raise ValueError('unlock definition mismatch')
    selected = []
    for st, row in zip(q['steps'], route['steps'], strict=True):
        seq, actor = row['seq'], row['npc']
        target, = st['targetEnpc']
        action, = [a for a in st['interactions'] if a['completesStep']]
        it, = [a for a in doc['interactions'] if a['sequence'] == seq and a['actor']['id'] == actor]
        expected = {'hand-over': 'deliver-item', 'complete': 'report'}.get(row['op'], row['op'])
        scenes = it['scenes']
        trades = [p['scene'] for p in scenes if p['handsOverItems']]
        if (st['seq'] != seq or st['type'] != expected or it['stepType'] != expected
                or target['enpcBaseId'] != actor or target['levelRow'] != row['instance']
                or target['territoryId'] != row['territory'] or target['position'] != row['position']
                or action['actorId'] != actor or action['playPlan'] != row['playPlan']
                or not it['completesStep'] or it['playPlan'] != row['playPlan']
                or it['headScene'] != row['scenes'][0] or [p['scene'] for p in scenes] != row['scenes']
                or [p['role'] for p in scenes] != _ROLES[qid, seq]
                or any(p.get('startsQuestBattle') or p.get('fadeOutWithoutFadeIn') or p['isCutscene'] for p in scenes)
                or trades != (row['scenes'][:1] if row['eventItem'] or row['item'] else [])):
            raise ValueError('unlock dialogue mismatch')
        if trades:
            scene, = [p for p in raw['scenes'] if p['scene'] == trades[0]]
            trade, = [p for p in scene['steps'] if p.get('method') == 'NpcTrade']
            mode = 'EVENT' if row['eventItem'] else 'NORMAL'
            if trade['args'] != [{'define': 'NPC_TRADE_INVENTORY_MODE_' + mode}, None, None, 1]:
                raise ValueError('trade mode mismatch')
            if row['eventItem']:
                item, = it['tradeItems']
                var, = [r for r in doc['eventItemVars'] if r['sequence'] == seq]
                event = row['eventItem']
                if (item['eventItemId'] != event or item.get('count', 1) != 1 or raw['defines']['ITEM0']['value'] != event
                        or var['items'] != [dict(define='ITEM0', eventItemId=event, var='UI8BH')]):
                    raise ValueError('event item mismatch')
            elif it['tradeItems'] or raw['defines']['RITEM0']['value'] != row['item'] or row['qty'] != 1:
                raise ValueError('bag item mismatch')
        st['interactions'] = [action]
        selected.append(it)
    q['trial'] = dict(source=route['lane'], requires=SWITCH, order='offline replay')
    # The Thanalan sidecar marks the trade on the report rather than the definition.
    q['capabilities'] = list(route['capabilities'])
    return q, dict(doc, interactions=selected)


def apply(plans, log):
    selected = ids()
    if not selected or not getattr(plans, 'scenes_new', False) or hasattr(plans, 'unlock_routes'):
        return []
    try:
        data = _read(_MANIFEST)
        if hashlib.sha256(data).hexdigest() != _DIGEST:
            raise ValueError('unlock manifest changed')
        manifest = json.loads(data)
        if manifest['schema'] != 1 or tuple(r['questId'] for r in manifest['quests']) != ALLOWED:
            raise ValueError('unexpected unlock selection')
        routes = {r['questId']: r for r in manifest['quests'] if r['questId'] in selected}
        if any(plans.get(qid) is not None for qid in selected):
            raise ValueError('existing unlock definition')
        loaded = {qid: _load(routes[qid]) for qid in selected}
    except (OSError, KeyError, ValueError, TypeError, IndexError, AttributeError) as exc:
        log('Unlock routes disabled: sources unavailable or inconsistent (%s)' % type(exc).__name__)
        return []
    plans.unlock_routes = UnlockRoutes(routes, {k: v[1] for k, v in loaded.items()})
    plans.quests.update({k: v[0] for k, v in loaded.items()})
    log('Appearance unlock trial: %s (client confirmation pending)' % ','.join(map(str, selected)))
    return list(selected)


def _counter(qid, seq, values):
    """UI8BH is the high nibble of the second quest byte, not a normal inventory slot."""
    expected = int((qid, seq) in ((66957, 1), (68553, 255)))
    return (isinstance(values, list) and len(values) == 6 and type(values[1]) is int
            and 0 <= values[1] <= 255 and values[1] >> 4 == expected)


def _inventory(flow):
    provider = getattr(flow, 'unlock_inventory', None)
    return provider() if callable(provider) else None


def _bag_quantity(slots, item):
    from inventory_flow import BAG_SIZE, ip
    return sum(v['qty'] for (c, s), v in slots.items()
               if c in ip.BAGS and 0 <= s < BAG_SIZE and v.get('item') == item
               and v.get('hq') is False and type(v.get('qty')) is int and v['qty'] > 0)


def _npc(table, n, qid, row):
    if not n or not row:
        return False
    level = n.get('levelRow') or {}
    if (table.territory != row['territory'] or level.get('territory') != row['territory']
            or n.get('instanceId') != row['instance'] or level.get('row') != row['instance']
            or n.get('enpcBaseId') != row['npc'] or _distance(n.get('position'), row['position']) >= .02):
        return False
    links = [h for h in n.get('handlers', []) if h.get('questId') == qid]
    policy = (n.get('spawn') or {}).get('policy')
    expected = 'quest-gated' if (table.territory, row['instance'], row['npc']) == (140, 4201198, 1004990) else 'standing'
    role = 'involved' if row['seq'] == 1 else 'issuer+target'
    return (policy == expected and len(links) == 1 and links[0].get('kind') == 'Quest'
            and links[0].get('handlerId') == qid and links[0].get('role') == role and links[0].get('level') == 15)


def _target(table, s, row):
    # A client placement uses a layout ID. An optional front-spawned actor
    # must still resolve to that same object in both current allocation maps.
    if s.target == ((1 << 32) | row['instance']):
        return True
    actor = table.spawned.get(s.target)
    return (os.environ.get('OF_NPC_SPAWN') == '1' and type(s.target) is int and 0 < s.target <= 0xffffffff
            and table.entity_of.get(('npc', row['instance'])) == s.target and actor is not None
            and actor[0] == 'npc' and actor[1] is s.ctx.get('npc'))


class UnlockRoutes(Expansion):
    def eligible(self, mirror, qid):
        route = self.routes[qid]
        return (qid in ids() and mirror.level >= route['level'] and qid not in mirror.completed
                and not any(q in mirror.completed or q in mirror.active for q in route['excludes']))

    def visible_ids(self, table, n, existing, mirror):
        # The shared issuer's original layer names only 68554. Preserve it, and
        # add only eligible, matching issuer/report links, never a permanent spawn.
        if (table.territory, n.get('instanceId'), n.get('enpcBaseId')) != (140, 4201198, 1004990):
            return existing
        result = [q for q in existing if q not in self]
        for qid, route in self.routes.items():
            if not self.eligible(mirror, qid):
                continue
            active = mirror.active.get(qid)
            seq = active.get('seq') if active is not None else 0
            row = next((r for r in route['steps'] if r['seq'] == seq), None)
            if _npc(table, n, qid, row):
                result.append(qid)
        return result

    def _site(self, flow, s, seq):
        from event_flow import _available
        qid = s.handler
        row = next((r for r in self.routes[qid]['steps'] if r['seq'] == seq), None)
        active = flow.mirror.active.get(qid)
        if (type(seq) is not int or row is None or not flow.scene_docs or not self.eligible(flow.mirror, qid)
                or s.ctx.get('base') != row['npc'] or not _target(flow.table, s, row)
                or flow.table.by_instance.get(row['instance']) is not s.ctx.get('npc')
                or not _npc(flow.table, s.ctx.get('npc'), qid, row)
                or _distance(getattr(flow, 'attune_position', None), row['position']) > 6):
            return None
        if seq == 0:
            return row if _available(flow.plans, flow.mirror, qid) else None
        if (not active or type(active.get('seq')) is not int or active['seq'] != seq
                or type(active.get('slot')) is not int or not 0 <= active['slot'] < 30
                or active['slot'] != s.ctx.get('slot') or not _counter(qid, seq, active.get('vars'))):
            return None
        if row['item']:
            inv = _inventory(flow)
            if inv is None or _bag_quantity(inv.slots, row['item']) < row['qty']:
                return None
        return row

    def scene_return(self, flow, s, step, scene, status, params):
        if s.waiting == 'rules':
            return step

        def stop():
            flow._finish(s, step, result=0)
            return step

        if type(status) is not int or status != 0 or s.waiting != 'return':
            return stop()
        qid = s.handler
        row = self._site(flow, s, s.ctx.get('seq'))
        run, seen = s.ctx.get('run'), s.ctx.get('returned')
        if (not row or not run or run.done or type(scene) is not int or run.cur != scene
                or not isinstance(seen, list) or seen + [scene] != row['scenes'][:len(seen)+1]
                or not isinstance(params, (list, tuple)) or not 2 <= len(params) <= 4
                or any(type(v) is not int or not 0 <= v <= 0xffffffff for v in params)):
            return stop()
        args = list(params[:-2])
        role = run.by_scene[scene]['role']
        if role in ('offer', 'item-hand-over'):
            if args != [1]:
                return stop()
        elif role == 'reward':
            if _choice([], args) != -1:
                return stop()
        elif role not in ('accepted', 'talk') or args:
            return stop()

        result = run.on_return(scene, args)
        seen.append(scene)
        expected = {'offer': 'accept', 'item-hand-over': 'hand-over', 'reward': 'complete'}.get(role)
        if role == 'talk' and row['op'] == 'talk':
            expected = 'talk'
        if result.travel or [r.get('op') for r in result.rules] != ([expected] if expected else []):
            return stop()
        # Keep the trade tentative. No grant or consumption until the entire
        # conversation and the host's corresponding transaction have succeeded.
        result.rules.clear()
        if not run.done:
            if len(seen) >= len(row['scenes']) or run.cur != row['scenes'][len(seen)]:
                return stop()
        else:
            if (seen != row['scenes'] or result.finished != [qid]
                    or (row['op'] == 'accept' and run.outcome.get('offerAccepted') is not True)
                    or (row['op'] == 'complete' and run.outcome.get('rewardTaken') is not True)
                    or ((row['item'] or row['eventItem']) and run.outcome.get('handOverConfirmed') is not True)):
                return stop()
            request = dict(type='quest-op', op=row['op'], questId=qid, npc=row['npc'], instance=row['instance'],
                           seq=row['seq'], scene=scene, scenes=list(seen), result=1)
            if row['eventItem']:
                request.update(eventItem=row['eventItem'])
            if row['item']:
                request.update(item=row['item'], qty=row['qty'])
            if row['op'] == 'complete':
                request.update(choice=-1)
            s.ctx['expansion_request'] = row
            result.rules.append(request)
        flow._scene_apply(s, step, result)
        return step

    def matches_reply(self, flow, msg):
        if not super().matches_reply(flow, msg):
            return False
        qid = msg.get('questId')
        if qid not in self or not msg.get('accepted'):
            return True
        active = flow.mirror.active.get(qid)
        if active and not _counter(qid, active['seq'], active.get('vars')):
            return False
        if msg['op'] != 'complete':
            e = msg['entry']
            return _counter(qid, e['seq'], e['vars'])

        # The host emits a single slot-change set for consumption and rewards.
        # Validate it before EventFlow applies the journal or announces any loot.
        from inventory_flow import capacity
        reward = msg.get('reward')
        loot = reward.get('loot') if isinstance(reward, dict) else None
        if (not isinstance(loot, dict) or loot.get('accepted') is not True or loot.get('source') != 'quest'
                or not isinstance(loot.get('changed'), list) or not loot['changed']):
            return False
        drops = [dict(item=i['itemId'], qty=i['count']) for i in flow.plans.get(qid)['rewards']['items']]
        if loot.get('drops') != drops:
            return False
        inv = _inventory(flow)
        after = dict(inv.slots) if inv is not None else {}
        row = self.routes[qid]['steps'][-1]
        # An item the host says it awarded must appear in its final slot set.
        # A depleted bottle can disappear or leave its slot to one of the dyes.
        items = {d['item']: 0 for d in drops}
        touched = set()
        for sl in loot['changed']:
            if (not isinstance(sl, dict) or any(type(sl.get(k)) is not int for k in ('c', 's', 'item', 'qty'))
                    or not 0 <= sl['s'] < capacity(sl['c']) or sl['item'] < 0 or sl['qty'] < 0
                    or type(sl.get('hq')) is not bool):
                return False
            key = (sl['c'], sl['s'])
            if key in touched or bool(sl['item']) != bool(sl['qty']):
                return False
            touched.add(key)
            if sl['item'] in items:
                items[sl['item']] += sl['qty']
            elif not row['item'] or sl['item'] not in (0, row['item']) or after.get(key, {}).get('item') != row['item']:
                return False
            after[key] = sl
        if any(items[d['item']] < d['qty'] for d in drops):
            return False
        if row['item'] and (inv is None or _bag_quantity(inv.slots, row['item'])
                            - _bag_quantity(after, row['item']) != row['qty']):
            return False
        flow.unlock_receipt = (msg, msg['ctx'], qid, inv, [dict(c) for c in loot['changed']])
        return True

    @staticmethod
    def sync_inventory(flow, msg):
        """Mirror this exact accepted completion once. Never synthesize a slot deduction."""
        receipt = getattr(flow, 'unlock_receipt', None)
        if not receipt or receipt[0] is not msg or receipt[1:3] != (msg.get('ctx'), msg.get('questId')):
            return False
        del flow.unlock_receipt
        inv = receipt[3]
        if (inv is None or _inventory(flow) is not inv or receipt[2] not in flow.mirror.completed
                or msg.get('accepted') is not True or msg.get('op') != 'complete'):
            return False
        inv.apply(receipt[4])
        return True
