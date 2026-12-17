"""Software-only replay of existing artisan hand-ins; no client decoder or network sender.

A scene result, a bag count and an inventory move do not identify a selected
stack. Only a typed decision bound to the same Session can enter this adapter.
The live event dispatcher has no producer for those decisions.
"""
from collections import Counter
import copy
from dataclasses import dataclass
import hashlib
import json
import math
import os
import re
import time

import artisan_routes as intro
from expansion_quests import _choice, _distance, _read
from inventory_flow import capacity, ip
from unlock_routes import _inventory, _target


_MANIFEST = intro._MANIFEST.with_name('handin-plans.json')
_DIGEST = 'e113d852c0e9e9867ca942ef19659be11a695d00dba6d2516e2db66df821a326'
_ITEMS = '3aa686b7d2432b15db8254a49a07bd735b0d53db7d00fe1ac1bf56ad5be46221'
_SELECTION = {'container', 'slot', 'itemId', 'beforeCount', 'quantity', 'hq'}
_INTS = _SELECTION - {'hq'}


def _requested():
    raw = os.environ.get('OF_DOH_HANDIN', '')
    if not intro.ids() or not re.fullmatch(r'[1-9][0-9]{4}(?:,[1-9][0-9]{4}){0,31}', raw):
        return ()
    ids = tuple(map(int, raw.split(',')))
    return tuple(sorted(ids)) if len(set(ids)) == len(ids) and 66149 not in ids else ()


def _items(rows):
    # Match ClientInventory.CanHold and the supplied stage-one item properties.
    wanted = {q['requirements'][0]['item'] for q in rows}
    wanted.update(g['itemId'] for q in rows for g in q['reward']['items'] + q['reward']['optionalItems'])
    path = intro._CLIENT / 'items/items.json'
    if path.is_symlink() or not 0 < path.stat().st_size <= 12_000_000:
        raise ValueError('item source')
    data = json.loads(path.read_bytes())['rows']
    props = sorted((i['id'], i['stack'], i.get('canHq', False), i.get('slots', []))
                   for i in data if i['id'] in wanted)
    if len(props) != len(wanted) or intro._digest(props) != _ITEMS:
        raise ValueError('changed item rules')
    # All occupied equipment slots in this subset are in 0..10, in armoury order.
    return {i: (count, hq, ip.ARMOURY[slots[0]] if slots else None) for i, count, hq, slots in props}


def load(plans):
    requested = _requested()
    if not requested:
        return None
    try:
        raw = _read(_MANIFEST)
        if hashlib.sha256(raw).hexdigest() != _DIGEST:
            return None
        manifest = json.loads(raw)
        routes = {r['questId']: r for r in manifest['quests']}
        if (manifest['schema'] != 1 or len(routes) != 32 or 66149 in routes or not set(requested) <= routes.keys()
                or any(plans.get(i) is not None for i in requested)):
            return None
        stage = json.loads(_read(intro._CLIENT / 'systems/doh-stage1/stage1.json'))
        jobs = {c['abbr']: c['classJob'] for c in stage['classes']}
        quests = [q for q in stage['quests'] if q['kind'] == 'item-hand-over' and q['quest'] != 66149]
        if tuple(q['quest'] for q in quests) != tuple(routes):
            return None
        selected = {}
        for q in quests:
            qid = q['quest']
            row = routes[qid]
            if intro._digest(q) != row['stageHash']:
                return None
            if qid not in requested:
                continue
            prev, = q['previous']
            if prev not in requested and (prev not in plans.artisan_routes or plans.get(prev) is None):
                return None
            story = json.loads(_read(intro._ROOT / f'data/story/scenes/{qid}.json'))
            job = jobs[q['class']]
            if intro._digest(story) != row['sceneHash'] or job + 1 != q['classJobCategory']['id']:
                return None
            selected[qid] = dict(row, source=q, job=job)
        return HandIns(plans, requested, selected, _items(quests))
    except (OSError, AttributeError, KeyError, IndexError, TypeError, ValueError):
        return None


@dataclass(frozen=True)
class Decision:
    """Test input only. No implicit success, rewards, selected addresses or item grades."""
    session: object
    scenes: tuple
    confirmed: bool
    selection: tuple = ()
    selection_ctx: int | None = None
    choice: int | None = None


class HandIns:
    def __init__(self, plans, requested, routes, items):
        self.plans, self.requested, self.routes, self.items = plans, requested, routes, items

    def begin(self, flow, session, *, clock=time.monotonic):
        qid = session.handler
        if (type(qid) is not int or qid not in self.routes or flow.plans is not self.plans
                or 'artisan_replay' in session.ctx):
            return None
        candidate = Exchange(self, flow, session, self.routes[qid], clock)
        session.ctx['artisan_replay'] = candidate.token
        if not candidate.valid():
            session.ctx.pop('artisan_replay', None)
            return None
        return candidate

    def stack(self, c, index, item, qty, hq):
        if item not in self.items or type(qty) is not int or type(hq) is not bool:
            return False
        maximum, can_hq, armoury = self.items[item]
        return (0 <= index < capacity(c) and (c in ip.BAGS or c == armoury)
                and 0 < qty <= maximum and (not hq or can_hq))


class Exchange:
    def __init__(self, book, flow, session, row, clock):
        self.book, self.flow, self.session, self.clock = book, flow, session, clock
        self.q, self.job = row['source'], row['job']
        self.seq, self.slot = session.ctx.get('seq'), session.ctx.get('slot')
        self.site = row['steps'][int(self.seq == 255)]
        self.slots = 3 if row['tradeKind'] == 'slots-3' else 1
        self.inv = _inventory(flow)
        self.pending = self.selection_ctx = self.started = None
        self.position = self.snapshot = None
        self.token = object()
        self.selection = ()
        self.closed = False

    def valid(self):
        f, s, q, site = self.flow, self.session, self.q, self.site
        m, qid = f.mirror, q['quest']
        actor = f.table.by_instance.get(site['instance'])
        from event_flow import EV_TALK
        if (self.closed or self.book.requested != _requested() or f.plans is not self.book.plans
                or s.kind != 'Quest' or s.ev_type != EV_TALK or s.pending_ctx is not None or s.waiting != 'return'
                or len(f.open) != 1 or f.open.get(qid) is not s or s.handler != qid or not f.scene_docs
                or s.ctx.get('artisan_replay') is not self.token
                or self.inv is None or _inventory(f) is not self.inv or f.table.territory != site['territory']
                or _distance(getattr(f, 'attune_position', None), site['position']) > 6
                or actor is not s.ctx.get('npc') or s.ctx.get('base') != site['npc']
                or not _target(f.table, s, site) or not intro._binding(actor, qid, site, q['level'])
                or type(self.seq) is not int or self.seq != site['seq'] or s.ctx.get('seq') != self.seq
                or m.job_id != self.job or m.level < q['level'] or qid in m.completed
                or not set(q['previous']) <= m.completed):
            return False
        if self.seq == 0:
            return qid not in m.active and self.slot is None
        active = m.active.get(qid)
        return (active is not None and type(self.slot) is int and 0 <= self.slot < 30
                and active.get('slot') == self.slot == s.ctx.get('slot') and active.get('seq') == 255
                and (self.started is None or (0 <= self.clock() - self.started < 60
                                             and _distance(f.attune_position, self.position) <= .25)))

    def _state(self):
        m = self.flow.mirror
        return m.level, m.active.get(self.q['quest']), self.inv.gil, self.inv.slots

    def _selected(self, selected):
        if type(selected) is not tuple or len(selected) != self.slots:
            return False
        req, = self.q['requirements']
        seen = set()
        for v in selected:
            if (type(v) is not dict or set(v) != _SELECTION or any(type(v[k]) is not int for k in _INTS)
                    or type(v['hq']) is not bool):
                return False
            key = v['container'], v['slot']
            before = self.inv.slots.get(key)
            if (key in seen or not before or v['itemId'] != req['item'] or v['quantity'] * self.slots != req['count']
                    or v['quantity'] > v['beforeCount'] or v['quantity'] <= 0
                    or not self.book.stack(*key, v['itemId'], v['beforeCount'], v['hq'])
                    or before.get('item') != v['itemId'] or before.get('qty') != v['beforeCount']
                    or before.get('hq') is not v['hq'] or before.get('cond') != 30000
                    or any(k in before for k in ('glamour', 'stains', 'look'))):
                return False
            seen.add(key)
        return True

    def request(self, event):
        """Produce a local rules request for offline replay. Never send it to a client or host."""
        if (type(event) is not Decision or event.session is not self.session or not self.valid()
                or self.pending is not None or type(event.confirmed) is not bool
                or type(event.scenes) is not tuple or any(type(i) is not int for i in event.scenes)
                or type(event.selection) is not tuple):
            return None
        site = self.site
        seq = self.seq
        expected = tuple(site['scenes'])
        extra = {}
        if self.selection_ctx is None:
            if not event.confirmed:
                self.closed = True
                return None
            if event.choice is not None or event.selection_ctx is not None:
                return None
            op = site['op']
            if seq == 255:
                expected = expected[:1]
                if not self._selected(event.selection):
                    return None
                extra['selection'] = list(event.selection)
            elif event.selection:
                return None
        else:
            if (type(event.selection_ctx) is not int or event.selection_ctx != self.selection_ctx
                    or event.selection):
                return None
            extra['selectionCtx'] = self.selection_ctx
            if event.confirmed:
                choices = [r['itemId'] for r in self.q['reward']['optionalItems']]
                if (self.snapshot != self._state() or not self._selected(self.selection) or type(event.choice) is not int
                        or (not choices and event.choice != -1)
                        or (choices and _choice(choices, [1, event.choice]) is None)):
                    return None
                op, extra['choice'] = 'artisan-confirm', event.choice
            else:
                if event.choice is not None:
                    return None
                op, expected = 'artisan-cancel', expected[:1]
        if event.scenes != expected:
            return None
        ctx = next(self.flow._ctx)
        if type(ctx) is not int or not (self.selection_ctx or 0) < ctx <= 0x7fffffffffffffff:
            return None
        if op == 'artisan-select':
            self.position = tuple(self.flow.attune_position)
            self.snapshot = copy.deepcopy(self._state())
            self.started = self.clock()
            if not math.isfinite(self.started):
                return None
        self.pending = copy.deepcopy(dict(type='quest-op', ctx=ctx, op=op, questId=self.q['quest'],
                                         npc=site['npc'], instance=site['instance'], seq=seq, scene=expected[-1],
                                         scenes=list(expected), result=int(event.confirmed), **extra))
        return copy.deepcopy(self.pending)

    def receive(self, message):
        """Return one checked receipt. Mirrors belong to the caller and are never changed here."""
        p = self.pending
        if (p is None or not self.valid() or type(message) is not dict or message.get('type') != 'quest-result'
                or message.get('op') != p['op'] or type(message.get('ctx')) is not int
                or message['ctx'] != p['ctx'] or type(message.get('questId')) is not int
                or message['questId'] != p['questId'] or type(message.get('accepted')) is not bool
                or message.get('updated', []) != [] or 'tradeDone' in message):
            return None
        msg, op = message, p['op']
        entry, reward = msg.get('entry'), msg.get('reward')
        if not msg['accepted']:
            if (entry is not None or reward is not None or msg.get('cleared', False) is not False
                    or msg.get('completeFlag', False) is not False):
                return None
        else:
            if op in ('artisan-select', 'artisan-confirm') and self.snapshot != self._state():
                return None
            final = op == 'artisan-confirm'
            slot = msg.get('slot')
            if (type(slot) is not int or msg.get('reason') is not None
                    or msg.get('cleared') is not final or msg.get('completeFlag') is not final
                    or (op != 'artisan-offer' and entry is not None) or (not final and reward is not None)):
                return None
            if op == 'artisan-offer':
                if (not 0 <= slot < 30 or any(a['slot'] == slot for a in self.flow.mirror.active.values())
                        or not isinstance(entry, dict) or type(entry.get('slot')) is not int or entry['slot'] != slot
                        or type(entry.get('quest')) is not int or entry['quest'] != p['questId']
                        or type(entry.get('seq')) is not int or entry['seq'] != 255
                        or entry.get('acceptJob') != self.job or entry.get('flags') != 0
                        or entry.get('vars') != [0]*6 or any(type(v) is not int for v in entry['vars'])):
                    return None
            elif final:
                if slot != self.slot or not self._selected(self.selection) or not self._settled(reward, p['choice']):
                    return None
            elif slot != -1:
                return None
        self.pending = None
        if msg['accepted'] and op == 'artisan-select':
            self.selection = tuple(p['selection'])
            self.selection_ctx = p['ctx']
        else:
            self.closed = True
        return copy.deepcopy(msg)

    def _settled(self, reward, choice):
        # Compare the host's consolidated final slots with the exact approved addresses.
        # Neither a requested quantity nor an empty slot is a source of payment.
        expected = self.q['reward']
        grants = list(expected['items'])
        opts = expected['optionalItems']
        if opts:
            grants.append(opts[_choice([i['itemId'] for i in opts], [1, choice])])
        drops = [dict(item=i['itemId'], qty=i['count']) for i in grants]
        by_item = {g['itemId']: g for g in grants}
        loot = reward.get('loot') if isinstance(reward, dict) else None
        if (not isinstance(loot, dict) or loot.get('type') != 'inv-loot' or loot.get('source') != 'quest'
                or loot.get('accepted') is not True or loot.get('reason') is not None
                or type(reward.get('exp')) is not int or reward['exp'] < 0
                or type(reward.get('gil')) is not int or reward['gil'] != expected['gil']
                or type(loot.get('gil')) is not int or not 0 <= loot['gil'] <= 999999999
                or loot['gil'] != self.inv.gil + expected['gil']
                or reward.get('items') != drops or loot.get('drops') != drops
                or any(type(d[k]) is not int for rows in (reward['items'], loot['drops'])
                       for d in rows for k in ('item', 'qty'))
                or not isinstance(loot.get('changed'), list)):
            return False
        to_check = {(v['container'], v['slot']): v for v in self.selection}
        counts, seen = Counter(), set()
        for slot in loot['changed']:
            if (type(slot) is not dict or any(type(slot.get(k)) is not int for k in ('c', 's', 'item', 'qty', 'cond'))
                    or type(slot.get('hq')) is not bool or type(slot.get('primary')) is not bool):
                return False
            key = slot['c'], slot['s']
            if key in seen:
                return False
            seen.add(key)
            item, qty = slot['item'], slot['qty']
            decorated = 'glamour' in slot or 'stains' in slot
            if key == (ip.GIL_CONTAINER, 0):
                if (not expected['gil'] or item != 1 or qty != loot['gil'] or slot['hq'] or decorated
                        or slot['cond'] != 30000):
                    return False
                continue
            selected = to_check.pop(key, None)
            before = self.inv.slots.get(key)
            if selected:
                left = selected['beforeCount'] - selected['quantity']
                if left or item == 0:
                    if (qty != left or item != (selected['itemId'] if left else 0)
                            or slot['hq'] is not (selected['hq'] if left else False)
                            or slot['cond'] != (30000 if left else 0) or decorated):
                        return False
                    continue
                # All selected items left the slot. The host may have put a reward there.
                before = None
            grant = by_item.get(item)
            if (not grant or not self.book.stack(*key, item, qty, slot['hq']) or slot['cond'] != 30000
                    or slot['hq'] is not grant.get('hq', False)):
                return False
            stain = grant.get('stain', 0)
            expose = bool(stain and os.environ.get('OF_E27_GLAMOUR') == '1')
            if expose != decorated or (expose and (slot.get('glamour') != 0 or slot.get('stains') != [stain, 0])):
                return False
            prior = 0
            if before is not None:
                prior = before.get('qty')
                if (type(prior) is not int or not 0 < prior < qty or before.get('item') != item
                        or before.get('hq') is not slot['hq'] or before.get('cond') != slot['cond']
                        or any(k in before for k in ('glamour', 'stains', 'look'))):
                    return False
            counts[item] += qty - prior
        return (not to_check and ((ip.GIL_CONTAINER, 0) in seen) == bool(expected['gil'])
                and dict(counts) == {d['item']: d['qty'] for d in drops})
