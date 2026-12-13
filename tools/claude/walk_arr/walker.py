"""E27 lane tool-walker: offline 2.0 chain walker over the REAL rules host (engineering only; never the client).

One new character per start class is created through the host's charamake `select`, then the walker tries the class city's MSQ route and
the class/job chain (data files, see arrdata.py) in level order, sending only messages the Python front sends to the host:
  quest-op accept|talk|interact|emote|hand-over|complete|battle-enter|intro-todo|duty-cleared, emote, aetheryte-op attune,
  zonejump (client 527), teleport + travel-op teleport-commit, pos, command auto/engage/recruit, duty-op register/commence, inv-op.
The HOST decides every refusal; the walker records the reason verbatim and never re-implements AcceptBlock.

Two columns are kept apart:
  normal  = everything up to and including this quest happened without any labelled TEST AID (host-protocol normal flow; the front's own
            routing, the client's markers and proximity are NOT exercised: see frontServed from coverage-arr.json)
  aided   = after a break the walker continues with labelled TEST AIDs (quest-grant, setlevel, travel to, test questkill, qb win, duty clear)
            so later quests are still evaluated; an aided step is never counted as normal.
"""
import argparse
import json
import os
import shutil
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import arrdata  # noqa: E402
import hostlink  # noqa: E402

# Switch profiles. live3 = the session-B set of work/e28/live3.md "Sessions" (B) plus Play-Trial.cmd lines 4-8; OF_QUEST_TEST_AID is in that set.
PROFILES = {
    'live3': {
        'OF_OPENING': '1', 'OF_SCENES_NEW': '1', 'OF_QUEST_CUTSCENE_FLAGS': '0', 'OF_QUEST_INTRO': '1', 'OF_QUEST_SCENE_FLAGS': '1',
        'OF_ZONELINE_RESCUE': '1', 'OF_QUEST_TRIAL': '65913,66003,66207,69389', 'OF_QUEST_EOBJ': '1', 'OF_QUEST_BATTLE': 'prompt',
        'OF_QUEST_EVENT_ENEMIES': '1', 'OF_QUEST_ALLOW_HANDOVER': '1', 'OF_QUEST_TRADE_MULTI': '1', 'OF_QUEST_TEST_AID': '1',
        'OF_OWNER_TEST': '1', 'OF_SCENE_PROBE': '1', 'OF_QUEST_EMOTE': '1', 'OF_QUEST_RANGE': '1', 'OF_DUTY': '1',
        'OF_DUTY_WIRE': 'spawnid,finder-log',
    },
}
PROFILES['all-on'] = dict(PROFILES['live3'], OF_QUEST_BATTLE='instance', OF_ROOM_WARP='1')
PROFILES['default'] = {'OF_QUEST_TEST_AID': '1'}

INTERACT_TYPES = ('interact-eobj', 'wait-at-location', 'investigate', 'enter-area', 'use-action-at-location')


class Budget:
    def __init__(self, kill=60, grind=60, battle=90, duty=180, travel=20, op=8):
        self.kill, self.grind, self.battle, self.duty, self.travel, self.op = kill, grind, battle, duty, travel, op


class Break(Exception):
    def __init__(self, op, reason, detail=None):
        super().__init__('%s: %s' % (op, reason))
        self.op, self.reason, self.detail = op, reason, detail


class ClassWalk:
    def __init__(self, link, data, abbr, root, state_dir, budget, aids=True, max_quests=0, log=print, deadline=None):
        self.link, self.data, self.abbr, self.root, self.state_dir = link, data, abbr, root, state_dir
        self.b, self.aids, self.max_quests, self.log = budget, aids, max_quests, log
        self.deadline = deadline
        self.territory = None
        self.level, self.exp, self.exp_next, self.job = 1, None, None, abbr
        self.aid_count = 0
        self.results = []
        self.gates = []
        self.events = []
        self.cat = {}
        self.aliases = {}
        self.completed = set()
        self.active = {}
        self.attuned = set()
        self.in_combat = False
        self.job_tried = set()
        self.enemies = {}          # id -> spawn message (living enemies the host showed)
        self.confirms = 0
        self.char_id = None
        link.responders.append(self.respond)
        self.granted = set()

    # ------------------------------------------------------------------ host i/o
    def respond(self, m):
        """Client side of client-timed casts (Program.cs Confirm; bridge_front.py r_intent -> 'confirm'): the walker answers every intent
        of its own character at once, as a client that never refuses or delays (INFERRED emulation; the real client queues and may refuse).
        Also keeps the living enemies the host spawned (spawn / despawn / death) for targeting."""
        t = m.get('type')
        if t == 'intent' and self.char_id and m.get('source') == self.char_id:
            self.confirms += 1
            self.link.send({'type': 'confirm', 'seq': 100000 + self.confirms, 'actionId': m.get('actionId'), 'target': m.get('target'),
                            'intent': m.get('instance'), 'clientT': time.time()})
        elif t == 'spawn' and m.get('kind') == 'enemy':
            self.enemies[m.get('id')] = m
        elif t in ('despawn', 'death'):
            self.enemies.pop(m.get('id'), None)
        elif t in ('zone', 'entered'):
            self.enemies.clear()

    def note(self, kind, **kw):
        e = dict(kind=kind, **kw)
        self.events.append(e)
        return e

    def aid(self, what, **kw):
        self.aid_count += 1
        self.note('TEST-AID', what=what, **kw)

    def watch(self, since):
        for m in self.link.since(since):
            t = m.get('type')
            if t in ('entered', 'zone'):
                self.territory = m.get('territory')
                self.level = m.get('level', self.level)
                self.job = m.get('jobId', self.job)
            elif t == 'level':
                self.level = m.get('level', self.level)
                self.exp, self.exp_next = m.get('exp'), m.get('expToNext')
            elif t == 'combat':
                self.in_combat = bool(m.get('on'))
            elif t == 'class-change':
                self.job = m.get('jobId', self.job)

    def call(self, m, pred, timeout=None):
        c = self.link.cursor()
        self.link.send(m)
        r = self.link.wait(pred, c, timeout or self.b.op)
        self.watch(c)
        return r

    def sync(self):
        st = self.call({'type': 'quest-sync'}, lambda m: m.get('type') == 'quest-state')
        if st is None:
            raise Break('quest-sync', 'no-answer')
        self.completed = set(st.get('completed', []))
        self.active = {e['quest']: e for e in st.get('active', [])}
        self.attuned = set(st.get('attuned', []))
        self.level = st.get('level', self.level)
        self.job = st.get('job') or self.job
        return st

    def qop(self, op, qid, **kw):
        ctx = self.link.next_ctx()
        m = dict(type='quest-op', op=op, questId=qid, ctx=ctx, **kw)
        r = self.call(m, lambda x: x.get('type') == 'quest-result' and x.get('ctx') == ctx)
        if r is None:
            return dict(accepted=False, reason='no-answer')
        return r

    def command(self, name, settle=0.3):
        c = self.link.cursor()
        self.link.send({'type': 'command', 'name': name})
        time.sleep(settle)
        self.watch(c)
        return [m for m in self.link.since(c) if m.get('type') == 'log']

    # ------------------------------------------------------------------ travel
    def leave_combat(self):
        if not self.in_combat:
            return
        self.command('auto off', settle=0.1)
        c = self.link.cursor()
        self.link.wait(lambda m: m.get('type') == 'combat' and not m.get('on'), c, 20)
        self.watch(c)

    def ensure_territory(self, t, why):
        if t is None or self.territory == t:
            return True
        self.leave_combat()
        # teleport when an attuned aetheryte stands in the target territory (normal flow: the teleport window)
        for a in self.data.aetherytes_in(t):
            if a in self.attuned:
                q = self.call({'type': 'teleport', 'aetheryte': a, 'ticket': False}, lambda m: m.get('type') == 'travel-result')
                if q and q.get('accepted'):
                    ctx = self.link.next_ctx()
                    c = self.link.cursor()
                    self.link.send({'type': 'travel-op', 'ctx': ctx, 'op': 'teleport-commit'})
                    z = self.link.wait(lambda m: m.get('type') in ('zone', 'entered') and m.get('territory') == t, c, self.b.travel)
                    self.watch(c)
                    if z:
                        self.after_arrival(t)
                        self.note('travel', how='teleport', aetheryte=a, to=t, why=why)
                        return True
                self.note('travel-refused', how='teleport', aetheryte=a, to=t, answer=q and {k: q.get(k) for k in ('accepted', 'reason', 'code')})
        hops = self.data.path(self.territory, t)
        if hops is None:
            self.note('travel-refused', how='zone-line', to=t, reason='no-zone-line-path', at=self.territory)
            return False
        for a, b, exit_id in hops:
            c = self.link.cursor()
            self.link.send({'type': 'zonejump', 'exitId': exit_id})
            z = self.link.wait(lambda m: m.get('type') in ('zone', 'entered') or (m.get('type') == 'travel-result' and not m.get('accepted')), c, self.b.travel)
            self.watch(c)
            if not z or z.get('type') == 'travel-result' or z.get('territory') != b:
                logs = [m.get('text') for m in self.link.since(c) if m.get('type') == 'log'][-3:]
                self.note('travel-refused', how='zone-line', exit=exit_id, frm=a, to=b,
                          answer=z and {k: z.get(k) for k in ('type', 'territory', 'reason', 'code')}, logs=logs)
                return False
            self.after_arrival(b)
            self.note('travel', how='zone-line', exit=exit_id, frm=a, to=b, why=why)
        return self.territory == t

    def after_arrival(self, t):
        c = self.link.cursor()
        self.link.send({'type': 'ready'})
        self.watch(c)
        for a in self.data.aetherytes_in(t):
            if a not in self.attuned:
                ctx = self.link.next_ctx()
                r = self.call({'type': 'aetheryte-op', 'ctx': ctx, 'op': 'attune', 'id': a}, lambda m: m.get('type') == 'aetheryte-result' and m.get('ctx') == ctx)
                if r and r.get('accepted'):
                    self.attuned.add(a)

    def travel_or_aid(self, t, why, pos=None):
        if self.ensure_territory(t, why):
            return False
        if not self.aids:
            raise Break('travel', 'territory-unreachable', {'to': t, 'at': self.territory})
        p = pos or [0.0, 0.0, 0.0]
        c = self.link.cursor()
        self.command('travel to %d %.2f %.2f %.2f' % (t, p[0], p[1], p[2]), settle=1.0)
        self.link.wait(lambda m: m.get('type') in ('zone', 'entered') and m.get('territory') == t, c, self.b.travel)
        self.watch(c)
        self.aid('travel to', to=t, why=why)
        if self.territory == t:
            self.after_arrival(t)
            return True
        raise Break('travel', 'territory-unreachable-even-with-aid', {'to': t, 'at': self.territory})

    # ------------------------------------------------------------------ combat
    def fight_at(self, pos, until, seconds, what, bnpc=None):
        """Report the human at pos (a client walking there would), auto on, engage; wait until until() or the budget. With bnpc, the walker
        targets a living spawned enemy of that BNpcName (client: walk to it, select it = player-target, then engage)."""
        c0 = self.link.cursor()
        self.link.send({'type': 'pos', 'x': pos[0], 'y': pos[1], 'z': pos[2], 'rot': 0.0})
        self.link.send({'type': 'ready'})
        self.command('auto on', settle=0.1)
        end = time.monotonic() + seconds
        last_engage = 0
        target = None
        while time.monotonic() < end:
            if self.deadline and time.monotonic() > self.deadline:
                break
            if bnpc and (target is None or target not in self.enemies):
                cands = [e for e in list(self.enemies.values()) if e.get('bnpcName') == bnpc and (e.get('hp') or 1) > 0]
                if cands:
                    e = min(cands, key=lambda e: (e['x'] - pos[0]) ** 2 + (e['z'] - pos[2]) ** 2)
                    target = e['id']
                    pos = [e['x'], e['y'], e['z']]
                    self.link.send({'type': 'pos', 'x': pos[0], 'y': pos[1], 'z': pos[2], 'rot': 0.0})
                    self.link.send({'type': 'player-target', 'target': target})
                    self.link.send({'type': 'command', 'name': 'engage'})
                    last_engage = time.monotonic()
            if time.monotonic() - last_engage > 5:
                self.link.send({'type': 'pos', 'x': pos[0], 'y': pos[1], 'z': pos[2], 'rot': 0.0})
                if target:
                    self.link.send({'type': 'player-target', 'target': target})
                self.link.send({'type': 'command', 'name': 'engage'})
                last_engage = time.monotonic()
            time.sleep(1.0)
            self.watch(c0)
            c0 = self.link.cursor()
            if until():
                return True
        return until()

    # ------------------------------------------------------------------ steps
    def entry(self, qid):
        self.sync()
        return self.active.get(qid)

    def do_step(self, q, entry, trace):
        qid = q['questId']
        seq = entry['seq']
        step = next((s for s in q['steps'] if s['seq'] == seq), None)
        if step is None:
            raise Break('step', 'no-step-data-for-seq', {'seq': seq})
        st = step['type']
        npcs = step.get('targetEnpc') or []

        def moved():
            e = self.entry(qid)
            return e is None or e['seq'] != seq

        def rec(op, r, **kw):
            trace.append(dict(seq=seq, type=st, op=op, accepted=r.get('accepted'), reason=r.get('reason'), **kw))
            return r

        if st in ('talk', 'attune-aetheryte'):
            if st == 'attune-aetheryte':
                for n in npcs[:1]:
                    self.travel_or_aid(n.get('territoryId'), 'attune', n.get('position'))
                for a in self.data.aetherytes_in(self.territory):
                    ctx = self.link.next_ctx()
                    r = self.call({'type': 'aetheryte-op', 'ctx': ctx, 'op': 'attune', 'id': a}, lambda m: m.get('type') == 'aetheryte-result' and m.get('ctx') == ctx)
                    rec('attune', r or {'accepted': False, 'reason': 'no-answer'}, aetheryte=a)
                    if r and r.get('accepted'):
                        self.attuned.add(a)
            last = None
            for n in npcs:
                self.travel_or_aid(n.get('territoryId'), 'talk', n.get('position'))
                r = rec('talk', self.qop('talk', qid, npc=n['enpcBaseId']), npc=n['enpcBaseId'])
                last = r
                if r.get('reason') == 'intro-uses-todo-op':
                    return self.intro_todo(q, seq, trace)
                if moved():
                    return
            raise Break('talk', (last or {}).get('reason') or 'no-target-npc', {'seq': seq})
        if st in INTERACT_TYPES:
            last = None
            for o in step.get('targetEobj') or []:
                self.travel_or_aid(o.get('territoryId'), st, o.get('position'))
                if o.get('position'):
                    self.link.send({'type': 'pos', 'x': o['position'][0], 'y': o['position'][1], 'z': o['position'][2], 'rot': 0.0})
                r = rec('interact', self.qop('interact', qid, eobj=o['eobjId'], instance=o.get('levelRow') or 0), eobj=o['eobjId'])
                last = r
                if moved():
                    return
            raise Break('interact', (last or {}).get('reason') or 'no-target-eobj', {'seq': seq})
        if st == 'use-emote':
            ids = step.get('emoteIds') or []
            if not ids:
                raise Break('emote', 'no-emote-data', {'seq': seq})
            last = None
            for n in npcs:
                self.travel_or_aid(n.get('territoryId'), 'emote', n.get('position'))
                c = self.link.cursor()
                self.link.send({'type': 'emote', 'emote': ids[0], 'target': str(n['enpcBaseId'])})
                u = self.link.wait(lambda m: m.get('type') == 'quest-update' and (m.get('entry') or {}).get('quest') == qid, c, 3)
                self.watch(c)
                last = rec('emote', {'accepted': bool(u), 'reason': None if u else 'no-quest-update'}, npc=n['enpcBaseId'], emote=ids[0])
                if moved():
                    return
            raise Break('emote', (last or {}).get('reason') or 'no-target-npc', {'seq': seq})
        if st == 'deliver-item':
            last = None
            for n in npcs:
                self.travel_or_aid(n.get('territoryId'), 'hand-over', n.get('position'))
                last = rec('hand-over', self.qop('hand-over', qid, npc=n['enpcBaseId']), npc=n['enpcBaseId'])
                if moved():
                    return
            raise Break('hand-over', (last or {}).get('reason') or 'no-target-npc', {'seq': seq})
        if st == 'kill':
            return self.kill_step(q, step, seq, trace, moved)
        if st == 'quest-battle':
            return self.battle_step(q, step, seq, trace, moved)
        if st == 'instance-entry':
            return self.duty_step(q, step, seq, trace, moved)
        if st == 'report':
            # a report step may also be a hand-over (deliver at the turn-in); the host answers complete with not-ready otherwise
            last = None
            for n in npcs:
                self.travel_or_aid(n.get('territoryId'), 'report', n.get('position'))
                r = rec('complete', self.qop('complete', qid, npc=n['enpcBaseId'], choice=0), npc=n['enpcBaseId'])
                last = r
                if r.get('accepted'):
                    return
                if r.get('reason') in ('trade-first', 'hand-over-first') or 'trade' in str(r.get('reason')):
                    rec('hand-over', self.qop('hand-over', qid, npc=n['enpcBaseId']), npc=n['enpcBaseId'])
                    r = rec('complete', self.qop('complete', qid, npc=n['enpcBaseId'], choice=0), npc=n['enpcBaseId'])
                    if r.get('accepted'):
                        return
            raise Break('complete', (last or {}).get('reason') or 'no-receiver', {'seq': seq})
        if st == 'guild-join-dialogue':
            n = (npcs or [{}])[0] or q.get('issuer') or {}
            npc = n.get('enpcBaseId') or (q.get('issuer') or {}).get('enpcBaseId')
            self.travel_or_aid(n.get('territoryId'), 'guild-join', n.get('position'))
            r = rec('complete', self.qop('complete', qid, npc=npc, choice=0), npc=npc)
            if r.get('accepted'):
                return
            raise Break('complete', r.get('reason'), {'seq': seq})
        raise Break('step', 'unsupported-step-type:' + st, {'seq': seq})

    def intro_todo(self, q, seq, trace):
        qid = q['questId']
        row = self.data.intro.get(qid)
        if not row:
            raise Break('intro-todo', 'no-intro-row', {'seq': seq})
        a = row['aetheryte']
        self.travel_or_aid(a['territoryId'], 'intro aetheryte')
        ctx = self.link.next_ctx()
        r = self.call({'type': 'aetheryte-op', 'ctx': ctx, 'op': 'attune', 'id': a['aetheryteId']}, lambda m: m.get('type') == 'aetheryte-result' and m.get('ctx') == ctx)
        trace.append(dict(seq=seq, type='intro', op='attune', accepted=(r or {}).get('accepted'), reason=(r or {}).get('reason')))
        if r and r.get('accepted'):
            self.attuned.add(a['aetheryteId'])
        for kind, extra in (('aetheryte', {'aetheryte': a['aetheryteId'], 'npc': 0}), ('guild', {'npc': row['guild']['enpcBaseId']}),
                            ('merchant', {'npc': row['merchant']['enpcBaseId']})):
            t = a['territoryId'] if kind == 'aetheryte' else row[kind]['territoryId']
            self.travel_or_aid(t, 'intro ' + kind)
            r = self.qop('intro-todo', qid, kind=kind, **extra)
            trace.append(dict(seq=seq, type='intro', op='intro-todo:' + kind, accepted=r.get('accepted'), reason=r.get('reason')))
        e = self.entry(qid)
        if e is not None and e['seq'] == seq:
            raise Break('intro-todo', 'still-at-seq-%d' % seq, {'seq': seq})

    def kill_step(self, q, step, seq, trace, moved):
        qid = q['questId']
        kills = step.get('kills') or []
        if not kills:
            raise Break('kill', 'no-kill-data', {'seq': seq})
        for k in kills:
            if not moved() and k.get('eventEnemy'):
                pl = k.get('placement') or {}
                pos = pl.get('position')
                if not pos:
                    raise Break('kill', 'event-enemy-without-placement', {'seq': seq, 'bnpcName': k.get('bnpcNameId')})
                self.travel_or_aid(pl.get('territoryId'), 'event enemy', pos)
                ok = self.fight_at(pos, moved, self.b.kill, 'event enemy %s' % k.get('name'), bnpc=k.get('bnpcNameId'))
                trace.append(dict(seq=seq, type='kill', op='fight-event-enemy', accepted=ok, reason=None if ok else 'not-killed-in-budget',
                                  bnpcName=k.get('bnpcNameId'), name=k.get('name')))
                continue
        if moved():
            return
        for k in [k for k in kills if not k.get('eventEnemy')]:
            if moved():
                return
            e = self.active.get(qid) or {}
            if (e.get('counters') or {}).get(k.get('counter'), 0) >= (k.get('qty') or 1):
                continue
            # the nearest spawn territory by zone lines (the current one first); unreachable ones last
            target = None
            for t in sorted(k.get('spawnTerritories') or [], key=lambda t: (len(p) if (p := self.data.path(self.territory, t)) is not None else 999)):
                g = next((g for g in self.data.spawns(t) if g['bnpcName'] == k['bnpcNameId']), None)
                if g:
                    target = (t, g)
                    break
            if target is None:
                trace.append(dict(seq=seq, type='kill', op='find-spawn', accepted=False, reason='no-spawn-point', bnpcName=k.get('bnpcNameId'), name=k.get('name')))
                continue
            t, g = target
            self.travel_or_aid(t, 'kill %s' % k.get('name'), g['points'][0])

            def full(k=k):
                e = self.entry(qid)
                return e is None or e['seq'] != seq or (e.get('counters') or {}).get(k.get('counter'), 0) >= (k.get('qty') or 1)
            c0 = self.link.cursor()
            ok = self.fight_at(g['points'][0], full, self.b.kill, 'kill %s' % k.get('name'), bnpc=k['bnpcNameId'])
            deaths = sum(1 for m in self.link.since(c0) if m.get('type') == 'death' and str(m.get('id', '')).startswith('m'))
            e = self.active.get(qid) or {}
            trace.append(dict(seq=seq, type='kill', op='fight', accepted=ok, reason=None if ok else 'not-full-in-budget', bnpcName=k.get('bnpcNameId'),
                              name=k.get('name'), territory=t, counter=(e.get('counters') or {}).get(k.get('counter')), monsterDeaths=deaths,
                              at=g['points'][0], group=g['group']))
        if not moved():
            bad = [x for x in trace if x.get('seq') == seq and x.get('type') == 'kill' and not x.get('accepted')]
            raise Break('kill', (bad[-1]['reason'] if bad else 'step-did-not-advance'), {'seq': seq})

    def battle_step(self, q, step, seq, trace, moved):
        qid = q['questId']
        qb = step.get('questBattleId') or 0
        n = (q.get('steps')[0].get('targetEnpc') or [{}])[0] if q.get('steps') else {}
        r = self.qop('battle-enter', qid, questBattleId=qb, npc=n.get('enpcBaseId', 0))
        trace.append(dict(seq=seq, type='quest-battle', op='battle-enter', accepted=r.get('accepted'), reason=r.get('reason'), questBattleId=qb))
        if not r.get('accepted'):
            raise Break('battle-enter', r.get('reason'), {'seq': seq, 'questBattleId': qb})
        if moved():
            return
        self.command('recruit', settle=0.2)
        ok = self.wait_moved(moved, self.b.battle)
        trace.append(dict(seq=seq, type='quest-battle', op='fight', accepted=ok, reason=None if ok else 'not-won-in-budget'))
        if not ok:
            raise Break('quest-battle', 'not-won-in-budget', {'seq': seq, 'questBattleId': qb})

    def wait_moved(self, moved, seconds):
        self.command('auto on', settle=0.1)
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self.link.send({'type': 'command', 'name': 'engage'})
            time.sleep(2.0)
            if moved():
                return True
        return moved()

    def duty_step(self, q, step, seq, trace, moved):
        cfcs = q.get('instances') or []
        cfc = step.get('dutyClearCfcId') or (cfcs[0] if cfcs and isinstance(cfcs[0], int) else (cfcs[0].get('cfcId') if cfcs else None))
        if not cfc:
            raise Break('duty', 'no-cfc-data', {'seq': seq})
        self.command('recruit', settle=0.2)
        ctx = self.link.next_ctx()
        r = self.call({'type': 'duty-op', 'ctx': ctx, 'op': 'register', 'cfc': cfc}, lambda m: m.get('type') == 'duty-result' and m.get('ctx') == ctx)
        trace.append(dict(seq=seq, type='instance-entry', op='duty-register', accepted=(r or {}).get('accepted'), reason=(r or {}).get('reason'), cfc=cfc))
        if not r or not r.get('accepted'):
            raise Break('duty-register', (r or {}).get('reason') or 'no-answer', {'seq': seq, 'cfc': cfc})
        ctx = self.link.next_ctx()
        r = self.call({'type': 'duty-op', 'ctx': ctx, 'op': 'commence', 'answer': 'commence'}, lambda m: m.get('type') == 'duty-result' and m.get('ctx') == ctx)
        trace.append(dict(seq=seq, type='instance-entry', op='duty-commence', accepted=(r or {}).get('accepted'), reason=(r or {}).get('reason'), cfc=cfc))
        if not r or not r.get('accepted'):
            raise Break('duty-commence', (r or {}).get('reason') or 'no-answer', {'seq': seq, 'cfc': cfc})
        ok = self.wait_moved(moved, self.b.duty)
        trace.append(dict(seq=seq, type='instance-entry', op='duty-fight', accepted=ok, reason=None if ok else 'not-cleared-in-budget', cfc=cfc))
        if not ok:
            raise Break('duty', 'not-cleared-in-budget', {'seq': seq, 'cfc': cfc})

    # ------------------------------------------------------------------ aids after a break
    def aid_step(self, q, entry, brk):
        """Labelled TEST AIDs that pass the broken step, so the walk can go on. Returns True when the quest moved."""
        qid = q['questId']
        seq = entry['seq'] if entry else None
        step = next((s for s in q['steps'] if s['seq'] == seq), None) if entry else None
        st = step['type'] if step else None
        if st == 'kill':
            for k in step.get('kills') or []:
                if not k.get('eventEnemy'):
                    self.command('test questkill %d %d' % (k['bnpcNameId'], k.get('qty') or 1), settle=0.3)
                    self.aid('test questkill', quest=qid, bnpcName=k['bnpcNameId'])
            e = self.entry(qid)
            if e is None or e['seq'] != seq:
                return True
        if st == 'quest-battle':
            self.command('qb win', settle=1.0)
            self.aid('qb win', quest=qid)
            e = self.entry(qid)
            if e is None or e['seq'] != seq:
                return True
        if st == 'instance-entry':
            self.command('duty clear', settle=1.0)
            self.aid('duty clear', quest=qid)
            e = self.entry(qid)
            if e is None or e['seq'] != seq:
                return True
        return False

    def grant(self, qid, why):
        c = self.link.cursor()
        self.link.send({'type': 'quest-grant', 'quests': [qid]})
        st = self.link.wait(lambda m: m.get('type') == 'quest-state', c, self.b.op)
        self.watch(c)
        self.aid('quest-grant', quest=qid, why=why)
        if st:
            self.completed = set(st.get('completed', []))
        return qid in self.completed

    # ------------------------------------------------------------------ level gates and job change
    def level_gate(self, t, gate):
        before = dict(level=self.level, exp=self.exp, expToNext=self.exp_next)
        need = arrdata.shortfall(self.level, self.exp, gate)
        rec = dict(quest=t['questId'], name=t['name'], gate=gate, level=self.level, exp=self.exp, expToNext=self.exp_next, shortfall=need,
                   shortfallLabel='INFERRED (RunService.CareerExperienceToNext 100xLv mirrored; exp from the last host level message)')
        # normal flow: fight monsters of the character's level in a field (kills)
        t0 = time.monotonic()
        lv0, gained = self.level, 0
        grp = self.grind_spot()
        if grp and self.b.grind > 0:
            terr, g = grp
            if self.ensure_territory(terr, 'grind'):
                c = self.link.cursor()
                self.fight_at(g['points'][0], lambda: self.level >= gate, self.b.grind, 'grind', bnpc=g['bnpcName'])
                gained = sum((m.get('gained') or 0) for m in self.link.since(c) if m.get('type') == 'level')
                rec.update(grindTerritory=terr, grindGroup=g['group'], grindName=g['name'])
            else:
                rec.update(grindTerritory=terr, grindTravel='refused')
        else:
            rec.update(grindSpot=None)
        self.sync()
        rec.update(grindSeconds=round(time.monotonic() - t0, 1), levelAfterGrind=self.level, levelsByKills=self.level - lv0, expGainedMsgs=gained,
                   expAfterGrind=self.exp)
        if self.level < gate and self.aids:
            self.command('setlevel %d' % gate, settle=1.0)
            self.sync()
            self.aid('setlevel', to=gate, quest=t['questId'])
            rec['aid'] = 'setlevel %d -> Lv%d' % (gate, self.level)
        rec['before'] = before
        self.gates.append(rec)
        return self.level >= gate

    def grind_spot(self):
        best = None
        for terr in [self.territory] + [t for t in self.data.spawn_territories() if t != self.territory]:
            if terr is None:
                continue
            path = self.data.path(self.territory, terr) if self.territory else None
            if path is None and terr != self.territory:
                continue
            for g in self.data.spawns(terr):
                lo, hi = (g['levels'] + [0, 0])[:2]
                if lo <= self.level <= hi + 1:
                    d = len(path or [])
                    if best is None or d < best[0]:
                        best = (d, terr, g)
        return (best[1], best[2]) if best else None

    def job_change(self, target_abbr):
        """Equip the job's soul crystal (inv-op move to Equipped 1000 slot 13), as the client's armoury does. The host decides."""
        c = self.link.cursor()
        self.link.send({'type': 'inv-sync'})
        inv = self.link.wait(lambda m: m.get('type') == 'inv', c, self.b.op)
        self.watch(c)
        souls = self.data.soul_crystals()
        have = [s for s in (inv or {}).get('slots', []) if s.get('item') in souls and s.get('c') != 1000]
        if not have:
            self.note('job-change', to=target_abbr, result='no-soul-crystal-in-inventory')
            return 'no-soul-crystal-in-inventory'
        s = have[0]
        ctx = self.link.next_ctx()
        r = self.call({'type': 'inv-op', 'ctx': ctx, 'op': 'move', 'srcC': s['c'], 'srcS': s['s'], 'srcQ': s.get('qty', 1), 'srcItem': s['item'],
                       'dstC': 1000, 'dstS': 13, 'dstQ': 0, 'dstItem': 0}, lambda m: m.get('type') == 'inv-result' and m.get('ctx') == ctx)
        self.sync()
        res = 'job now %s (inv-result accepted=%s reason=%s)' % (self.job, (r or {}).get('accepted'), (r or {}).get('reason'))
        self.note('job-change', to=target_abbr, item=s['item'], result=res)
        return res

    # ------------------------------------------------------------------ the walk
    def create(self):
        sp = self.data.start_point(self.abbr)
        m = {'type': 'select', 'careerId': 'walk-%s' % self.abbr.lower(), 'name': 'Walker', 'job': self.abbr, 'classJob': sp['classJob'],
             'startTerritory': sp['startTerritory'], 'startPos': sp['startPos'], 'weaponItem': sp['weaponItem']}
        if os.environ.get('WALK_OPENING', '1') == '1':
            m['openingTerritory'] = sp['openingTerritory']
        self.call({'type': 'hello'}, lambda x: x.get('type') == 'entered', timeout=30)
        e = self.call(m, lambda x: x.get('type') in ('entered', 'select-failed'), timeout=30)
        if not e or e.get('type') != 'entered':
            raise Break('select', (e or {}).get('reason') or 'no-entered')
        self.char_id = e.get('characterId')
        self.link.send({'type': 'ready'})
        self.sync()
        self.path, self.cat, self.aliases = self.data.catalogue(self.root, self.state_dir)
        return sp, e

    def walk(self):
        sp, entered = self.create()
        targets = self.data.targets(self.abbr)
        self.start = dict(sp, entered={k: entered.get(k) for k in ('territory', 'level', 'jobId', 'characterId')}, catalogue=self.path,
                          catalogueSize=len(self.cat), targets=len(targets))
        pending = list(targets)
        state = {}
        done_n = 0
        stalled_keys = set()
        hint_keys = set()
        while pending:
            if self.deadline and time.monotonic() > self.deadline:
                for t in pending:
                    self.results.append(self.result(t, None, 'walk', 'deadline', None, []))
                pending = []
                break
            pending.sort(key=lambda t: (t['level'], 0 if t['kind'] == 'msq' else 1, t['index']))
            progressed = False
            refusals = {}
            for t in list(pending):
                qid = t['questId']
                if qid in self.completed:
                    pending.remove(t)
                    self.results.append(self.result(t, True, None, 'already-completed', None, [], note='completed before its own attempt (alias or grant)'))
                    progressed = True
                    break
                if t['level'] > self.level:
                    refusals[qid] = 'level(walker-order)'
                    continue
                prev, join = self.data.requirement_previous(qid, t.get('abbr'))
                if prev and not (any if join == 'any' else all)(p in self.completed for p in prev):
                    refusals[qid] = 'prerequisite(walker-order)'
                    continue
                key = (qid, self.level, self.job, len(self.completed))
                if key in stalled_keys:
                    continue
                out = self.try_quest(t)
                stalled_keys.add(key)
                if out is not None:
                    pending.remove(t)
                    self.results.append(out)
                    progressed = True
                    done_n += 1
                    break
                refusals[qid] = state.get(qid, {}).get('reason') or self.last_refusal
                state[qid] = {'reason': self.last_refusal}
            if self.max_quests and done_n >= self.max_quests:
                for t in pending:
                    self.results.append(self.result(t, None, 'walk', 'max-quests', None, []))
                break
            if progressed:
                continue
            # nothing accepted now. 1: host refusals that cannot change for this character (variants of other start classes, aliases)
            dropped = [x for x in pending if self.terminal(x, state.get(x['questId'], {}).get('reason'))]
            for x in dropped:
                pending.remove(x)
                self.results.append(self.result(x, False, 'accept', state[x['questId']]['reason'], 0, [], reachable=False,
                                                note='not applicable to this character (host refusal)'))
            if dropped:
                continue
            # 2: quests the walker's order hint held back (local previous-quest records): the host decides once per state
            for x in list(pending):
                hk = (x['questId'], self.level, self.job, len(self.completed))
                if refusals.get(x['questId']) != 'prerequisite(walker-order)' or x['level'] > self.level or hk in hint_keys:
                    continue
                hint_keys.add(hk)
                out = self.try_quest(x)
                if out is not None:
                    out['note'] = ((out.get('note') or '') + ' accepted although the local previous-quest records say a prerequisite is missing').strip()
                    pending.remove(x)
                    self.results.append(out)
                    progressed = True
                    done_n += 1
                    break
                state[x['questId']] = {'reason': self.last_refusal}
            if progressed:
                continue
            # 3: a job quest refused for class: change job by its soul crystal
            jobq = next((x for x in pending if x['kind'] == 'job' and x['level'] <= self.level and x.get('abbr') and self.job != x['abbr']
                         and state.get(x['questId'], {}).get('reason') == 'class' and x['abbr'] not in self.job_tried), None)
            if jobq:
                self.job_tried.add(jobq['abbr'])
                self.job_change(jobq['abbr'])
                stalled_keys.clear()
                continue
            # 4: the next quest is above the character's level: a level gate (kills, then the labelled setlevel aid)
            above = [x for x in pending if x['level'] > self.level]
            if above:
                gate = min(x['level'] for x in above)
                t = min(above, key=lambda x: (x['level'], x['index']))
                lv = self.level
                self.level_gate(t, gate)
                stalled_keys.clear()
                if self.level > lv:
                    continue
            # 5: aid one missing prerequisite of the lowest blocked quest
            unblocked = False
            if self.aids:
                for x in pending:
                    prev, _ = self.data.requirement_previous(x['questId'], x.get('abbr'))
                    missing = [p for p in prev if p not in self.completed and p not in self.granted]
                    if missing:
                        self.granted.add(missing[0])
                        self.grant(missing[0], 'prerequisite of %d (%s)' % (x['questId'], state.get(x['questId'], {}).get('reason') or refusals.get(x['questId'])))
                        unblocked = True
                        stalled_keys.clear()
                        break
            if not unblocked:
                for x in pending:
                    iss = (self.cat.get(x['questId']) or {}).get('issuer') or {}
                    a = self.qop('accept', x['questId'], npc=iss.get('enpcBaseId', 0))
                    r = 'host: %s' % a.get('reason') if not a.get('accepted') else 'host accepted on the final probe (walker order: %s)' % refusals.get(x['questId'])
                    if a.get('accepted'):
                        self.qop('abandon', x['questId'])
                    self.results.append(self.result(x, False, 'accept', r, None, [], reachable=False,
                                                    note='walk stalled here; walker order hint: %s' % refusals.get(x['questId'])))
                pending = []
        return self.results

    last_refusal = None

    @staticmethod
    def terminal(t, reason):
        if reason in ('alias-taken', 'guild-join-completes-directly', 'already-completed'):
            return True
        return reason == 'class' and t['kind'] != 'job'

    def result(self, t, completed, op, reason, seq, trace, reachable=None, note=None, aided=None):
        reg = t['questId'] in self.cat
        return dict(questId=t['questId'], name=t['name'], level=t['level'], kind=t['kind'], abbr=t.get('abbr'), role=t.get('role'),
                    source=t['source'], registered=reg, frontServed=self.data.front_served.get(t['questId']),
                    coverageStatus=self.data.coverage_status.get(t['questId']), reachableNormal=reachable, completedNormal=completed,
                    completedAided=aided, firstBreak=None if not op else dict(op=op, reason=reason, seq=seq), note=note,
                    levelAtAccept=self.level, job=self.job, steps=trace)

    def try_quest(self, t):
        """None = not accepted now (keep pending; self.last_refusal says why). Otherwise the result row."""
        qid = t['questId']
        q = self.cat.get(qid)
        aids_before = self.aid_count
        ev0 = len(self.events)
        if q is None:
            # not registered: the host answers unknown-quest to anything; ask once so the reason is the host's
            r = self.qop('accept', qid, npc=0)
            self.last_refusal = r.get('reason')
            if r.get('reason') != 'unknown-quest':
                return None
            row = self.result(t, False, 'accept', 'not-registered (host: unknown-quest)', None, [], reachable=False)
            if self.aids:
                row['completedAided'] = self.grant(qid, 'not registered')
            return row
        issuer = q.get('issuer') or {}
        trace = []
        # normal travel to the issuer first; when that fails, ask the host before any aid so a quest the rules refuse costs no aid
        reachable = self.aid_count == 0
        placed = self.ensure_territory(issuer.get('territoryId'), 'accept %d' % qid)
        if not placed:
            steps_ = q.get('steps') or []
            guild = len(steps_) == 1 and steps_[0]['type'] == 'guild-join-dialogue'
            if not guild:
                r = self.qop('accept', qid, npc=issuer.get('enpcBaseId', 0))
                trace.append(dict(seq=0, type='accept', op='accept-probe (issuer territory not reached)', accepted=r.get('accepted'), reason=r.get('reason'),
                                  territory=self.territory, issuerTerritory=issuer.get('territoryId')))
                if not r.get('accepted'):
                    self.last_refusal = r.get('reason')
                    if r.get('reason') in ('alias-taken', 'guild-join-completes-directly'):
                        return self.result(t, False, 'accept', r.get('reason'), 0, trace, reachable=False, note='alternative not applicable to this character')
                    if r.get('reason') == 'class' and t['kind'] == 'class' and str(t.get('role', '')).startswith('alternative'):
                        return self.result(t, False, 'accept', 'class', 0, trace, reachable=False, note='start-class alternative not applicable')
                    return None
                # accepted although the character stands elsewhere: the host does not check the place; the walk goes on with an aid
                reachable = False
                try:
                    self.travel_or_aid(issuer.get('territoryId'), 'after accept %d' % qid, issuer.get('position'))
                except Break as b:
                    trace.append(dict(seq=0, type='travel', op='travel', accepted=False, reason=b.reason, detail=b.detail))
                pre_accepted = True
            else:
                try:
                    self.travel_or_aid(issuer.get('territoryId'), 'guild %d' % qid, issuer.get('position'))
                except Break as b:
                    trace.append(dict(seq=0, type='travel', op='travel', accepted=False, reason=b.reason, detail=b.detail))
                reachable = False
                pre_accepted = False
        else:
            pre_accepted = False
        steps0 = q['steps'][0]['type'] if q.get('steps') else None
        if steps0 == 'guild-join-dialogue' or (len(q.get('steps', [])) == 1 and q['steps'][0]['type'] == 'guild-join-dialogue'):
            r = self.qop('complete', qid, npc=issuer.get('enpcBaseId', 0), choice=0)
            trace.append(dict(seq=0, type='guild-join-dialogue', op='complete', accepted=r.get('accepted'), reason=r.get('reason')))
            if not r.get('accepted'):
                self.last_refusal = r.get('reason')
                if r.get('reason') in ('alias-taken', 'class', 'already-completed'):
                    return self.result(t, False, 'complete', r.get('reason'), 0, trace, reachable=False, note='not applicable to this character')
                return None
            self.sync()
            ok = qid in self.completed
            normal = ok and self.aid_count == aids_before and reachable
            return self.result(t, normal, None if ok else 'complete', None if ok else 'not-completed', None, trace, reachable=reachable, aided=ok)
        r = {'accepted': True, 'reason': None} if pre_accepted else self.qop('accept', qid, npc=issuer.get('enpcBaseId', 0))
        reachable = reachable and r.get('accepted')
        trace.append(dict(seq=0, type='accept', op='accept', accepted=r.get('accepted'), reason=r.get('reason'), territory=self.territory,
                          issuerTerritory=issuer.get('territoryId')))
        if not r.get('accepted'):
            self.last_refusal = r.get('reason')
            if r.get('reason') in ('alias-taken', 'guild-join-completes-directly'):
                return self.result(t, False, 'accept', r.get('reason'), 0, trace, reachable=False, note='alternative not applicable to this character')
            if r.get('reason') == 'class' and t['kind'] == 'class' and t.get('role', '').startswith('alternative'):
                return self.result(t, False, 'accept', 'class', 0, trace, reachable=False, note='start-class alternative not applicable')
            return None
        broke = None
        guard = 0
        while True:
            guard += 1
            e = self.entry(qid)
            if qid in self.completed:
                break
            if e is None:
                broke = broke or Break('walk', 'quest-left-the-log-without-completion')
                break
            if guard > 40:
                broke = broke or Break('walk', 'step-loop-guard', {'seq': e['seq']})
                break
            try:
                self.do_step(q, e, trace)
            except Break as b:
                if broke is None:
                    broke = b
                    broke.detail = dict(broke.detail or {}, seq=e['seq'])
                if not self.aids:
                    break
                if not self.aid_step(q, e, b):
                    break
        completed = qid in self.completed
        normal = completed and broke is None and self.aid_count == aids_before and reachable
        row = self.result(t, normal, broke.op if broke else None, broke.reason if broke else None,
                          (broke.detail or {}).get('seq') if broke else None, trace, reachable=reachable, aided=completed)
        if broke and broke.detail:
            row['firstBreak']['detail'] = broke.detail
        used = [e for e in self.events[ev0:] if e['kind'] == 'TEST-AID']
        if used:
            row['aidsUsed'] = [dict(what=e.get('what'), why=e.get('why'), to=e.get('to')) for e in used]
            if row['firstBreak'] is None and not row['completedNormal']:
                row['firstBreak'] = dict(op='aid', reason='aid inside the quest: ' + ', '.join('%s (%s)' % (e.get('what'), e.get('why')) for e in used[:3]), seq=None)
        if not completed and self.aids:
            row['completedAided'] = self.grant(qid, 'break: %s' % (broke.reason if broke else '?'))
        return row


def run_class(args, abbr, data, out_dir):
    tmp = tempfile.mkdtemp(prefix='walkarr-%s-' % abbr.lower())
    # TEST AID setlevel refuses unless the save path contains /state/original-client-runs/ (Program.cs SetLevelTestAid): a temp path of that shape
    state = os.path.join(tmp, 'state', 'original-client-runs', 'walk-%s' % abbr.lower())
    os.makedirs(state)
    link = hostlink.Link(os.path.join(out_dir, 'transcript-%s.jsonl' % abbr))
    t0 = time.monotonic()
    rep = dict(abbr=abbr, profile=args.profile, startedAt=time.strftime('%Y-%m-%d %H:%M:%S'))
    try:
        host = hostlink.SocketHost(args.dll, args.root, state, PROFILES[args.profile], os.path.join(out_dir, 'host-%s.out' % abbr),
                                   territory=130, seconds=args.host_seconds, dotnet=args.dotnet, on_message=link.on_message)
        link.attach(host)
        rep['port'] = host.port
        w = ClassWalk(link, data, abbr, args.root, state, Budget(args.kill_seconds, args.grind_seconds, args.battle_seconds, args.duty_seconds),
                      aids=not args.no_aids, max_quests=args.max_quests, deadline=t0 + args.class_seconds)
        try:
            w.walk()
        except Break as b:
            rep['abort'] = dict(op=b.op, reason=b.reason, detail=b.detail)
        except Exception as e:  # noqa: BLE001 - recorded, the other classes go on
            rep['abort'] = dict(op='walker', reason='%s: %s' % (type(e).__name__, e))
        rep.update(confirms=w.confirms, start=getattr(w, 'start', None), results=w.results, gates=w.gates, events=w.events[-400:], aids=w.aid_count,
                   finalLevel=w.level, finalJob=w.job)
    except Exception as e:  # noqa: BLE001
        rep['abort'] = dict(op='host-start', reason='%s: %s' % (type(e).__name__, e))
    finally:
        link.close()
        rep['seconds'] = round(time.monotonic() - t0, 1)
        if not args.keep:
            shutil.rmtree(tmp, ignore_errors=True)
        else:
            rep['state'] = state
    with open(os.path.join(out_dir, 'walk-%s.json' % abbr), 'w', encoding='utf-8') as f:
        json.dump(rep, f, ensure_ascii=False, indent=1)
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(description='offline 2.0 chain walker over the real rules host (engineering only)')
    ap.add_argument('--dll', default=os.environ.get('WALK_ARR_DLL'), help='built Reimagined.OriginalFront.dll (private artifacts path)')
    ap.add_argument('--root', default=os.path.abspath(os.path.join(HERE, '..', '..', '..')), help='project root the host reads data from')
    ap.add_argument('--dotnet', default=os.environ.get('WALK_ARR_DOTNET', 'dotnet'))
    ap.add_argument('--out', required=True, help='output directory (outside data/, state/)')
    ap.add_argument('--classes', default=','.join(arrdata.START_CLASSES))
    ap.add_argument('--profile', default='live3', choices=sorted(PROFILES))
    ap.add_argument('--no-aids', action='store_true', help='stop at the first break (no TEST AID continuation)')
    ap.add_argument('--max-quests', type=int, default=0)
    ap.add_argument('--kill-seconds', type=float, default=60)
    ap.add_argument('--grind-seconds', type=float, default=45)
    ap.add_argument('--battle-seconds', type=float, default=60)
    ap.add_argument('--duty-seconds', type=float, default=120)
    ap.add_argument('--class-seconds', type=float, default=3000, help='wall budget per class')
    ap.add_argument('--host-seconds', type=float, default=3600)
    ap.add_argument('--parallel', type=int, default=8)
    ap.add_argument('--keep', action='store_true')
    args = ap.parse_args(argv)
    if not args.dll or not os.path.isfile(args.dll):
        print('SKIP walk_arr: --dll / WALK_ARR_DLL does not name a built Reimagined.OriginalFront.dll')
        return 0
    os.makedirs(args.out, exist_ok=True)
    if not hostlink.state_dir_ok(args.out, os.path.join(args.root, 'state')) or os.path.abspath(args.out).startswith(os.path.abspath(os.path.join(args.root, 'data'))):
        print('refused: --out inside data/ or state/')
        return 2
    data = arrdata.ArrData(args.root)
    classes = [c.strip().upper() for c in args.classes.split(',') if c.strip()]
    reps = {}
    threads = []
    sem = threading.Semaphore(max(1, args.parallel))

    def one(c):
        with sem:
            reps[c] = run_class(args, c, data, args.out)
            print('walk %s done: %d results, abort=%s, %.0fs' % (c, len(reps[c].get('results') or []), reps[c].get('abort'), reps[c]['seconds']), flush=True)
    for c in classes:
        th = threading.Thread(target=one, args=(c,))
        th.start()
        threads.append(th)
        time.sleep(2.0)
    for th in threads:
        th.join()
    import report
    path = report.write(args.out, [reps[c] for c in classes], args)
    print('report', path)
    return 0


if __name__ == '__main__':
    sys.exit(main())
