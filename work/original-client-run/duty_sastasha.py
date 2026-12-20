"""E25-A Sastasha duty director (rule original-front-duty-director-sastasha-v1, OF_DUTY_DIRECTOR=1 default on with OF_DUTY=1).

Pure state machine, no packets: the front (bridge_front.py) feeds it events and executes the returned actions.
Sequence REF Kawari resources/scripts/content/s1d1_re.lua + servers/world/src/server/director.rs (third-party, read only; steps S00-S20 with
file:line in work/e25a/research/sastasha.json), ids from data/original-client/duties/director-4.json (TC sheets / client layout).

Events in:
  setup()                       -> entry actions (hide walls, memos, switch; vars 0)
  commence()                    -> optional entrance release after DutyCommence
  talk(base)                    -> what to do with a Talk on a gimmick EObj before its prompt is answered ('prompt' or actions)
  answer(base, yes)             -> after the client's EventReturn of the gimmick scene (Kawari director.rs GimmickAccessor types 1-4)
  cast_done(base)               -> after the 2 s EventAction (Kawari onEventActionCast)
  mob(ev, layout, pct, pos)     -> 'engaged' | 'dead' | 'hp' from the rules host (duty-mob messages)
  seal_due(wall)                -> the 15 s seal timer of a boss wall
  enter_range(instance)         -> the Denn cutscene range
Actions out (tuples):
  ('show', base) ('hide', base) ('spawn', base, pos|None) ('release', [layouts]) ('afflict', status, name, secs)
  ('log', row, params) ('vars', var0) ('bgm', id) ('event_action', base, actionId, secs) ('finish',) ('shortcut', popRange, pos)
  ('cutscene', row) ('seal_later', wall, secs)
"""
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, '..', '..', 'data', 'original-client', 'duties'))


def load(cfc=4):
    p = os.path.join(DATA, 'director-%d.json' % cfc)
    if not os.path.isfile(p):
        return None
    with open(p, encoding='utf-8') as f:
        return json.load(f)


class Sastasha:
    RULE = 'original-front-duty-director-sastasha-v1'

    def __init__(self, doc, color=None, rng=None):
        self.d = doc
        self.gate_enabled = (doc.get('cfc') == 4 and doc.get('territory') == 1036
                             and os.environ.get('OF_DUTY_SASTASHA_GATE') == '1')
        self._setup_done = False
        self._gate_released = False
        self.encounters = (doc.get('cfc') == 4 and doc.get('territory') == 1036
                           and os.environ.get('OF_SASTASHA_PRESENCE') == '1')
        # The same opt-in is required on the rules host, which holds these four placements.
        self.ripples = {int(k): v for k, v in doc['ripples']['guards'].items()} if self.encounters else {}
        self.active_ripples = set()
        self.ripple_generation = 0
        self.ripple_stage = 0
        self.pull = {}
        rng = rng or random.Random()
        self._rng = rng
        self.color = color if color in ('blue', 'red', 'green') else rng.choice(('blue', 'red', 'green'))   # lua:125 math.random 0..2
        self.var0 = 0
        self.flags = set()          # chopper_spawned, chopper_defeated, cq_key, wr_key, hole_key, denn_cutscene, hounds
        self.dead = set()
        self.engaged = set()
        self.sealed = set()
        self.log = []
        b = doc['bosses']
        self.boss_by_layout = {v['layout']: k for k, v in b.items()}
        self.wall_of = {v['wall']: v for v in b.values()}
        self.sapphire_logs = os.environ.get('OF_DUTY_DIRECTOR_SAPPHIRE_LOGS') == '1'

    # ---- helpers
    def _note(self, s):
        self.log.append(s)

    def _shortcut(self, pr):
        pos = self.d['shortcutPopRanges'].get(str(pr))
        return [('show', 2000700), ('shortcut', pr, pos)]

    def _spawn_boss(self, name):
        b = self.d['bosses'][name]
        return [('bgm', self.d['battleBgm']), ('release', [b['layout']])]

    def gimmick_bases(self):
        d = self.d
        return (set(d['coral'].values()) | {d['switch']} | set(d['keys'].values())
                | set(d['doors'].values()) | set(self.ripples))

    def objective_row(self):
        return self.d['objectiveVars'].get(str(self.var0))

    def entry_skips(self):
        skip = set(self.d.get('skipAtEntry') or [])
        if self.gate_enabled:
            # 32 EObj slots, including both later key drops. Omit the two already-hidden memos.
            skip.discard(2000182)
            skip.update(m for c, m in self.d['memo'].items() if c != self.color)
        return skip

    def commence(self):
        # CFC4 layout 4096707 binds 4096706 (s1d1 lock near X362.5/Z-225.4).
        # Whether hiding the bound EObj clears the client collision remains a live probe.
        if not self.gate_enabled or not self._setup_done or self._gate_released:
            return []
        self._gate_released = True
        self._note('DutyCommence: hide entrance 2000182 (collision probe)')
        return [('hide', 2000182)]

    # ---- S00/S01 setup
    def setup(self):
        d = self.d
        acts = [('hide', v['wall']) for v in d['bosses'].values()]
        acts += [('hide', v['line']) for v in d['bosses'].values()]     # lines show with the seal (Kawari hides only walls: lines INFERRED)
        if not self.gate_enabled:
            acts += [('hide', m) for c, m in d['memo'].items() if c != self.color]
        self._setup_done = True
        acts += [('hide', d['switch'])]
        acts += [('vars', 0)]
        self._note('setup: coral colour %s (memo %d visible)' % (self.color, d['memo'][self.color]))
        return acts

    # ---- Kawari isGimmickFunctional (lua:191-205)
    def functional(self, base):
        if base in self.ripples:
            return base in self.active_ripples
        d = self.d
        if base == d['switch']:
            return not ('chopper_spawned' in self.flags and 'chopper_defeated' not in self.flags)
        if base == d['doors']['captainsQuarters']:
            return 'cq_key' in self.flags
        if base == d['doors']['waveriderGate']:
            return 'wr_key' in self.flags
        if base == d['doors']['hole']:
            return 'hole_key' in self.flags
        return True

    def answer(self, base, gtype, params, yes):
        """Kawari director.rs:990-1045 GimmickAccessor by type. gtype 1 Interactable, 2 InfalliblePrompt, 3 FalliblePrompt, 4 Message."""
        p0 = params[0] if params else 0
        p1 = params[1] if params and len(params) > 1 else 0
        if gtype == 3:
            if yes and self.functional(base):
                return self.accessor(base)
            return ([('log', p1, [])] if yes else []) + [('finish',)]
        if gtype == 4:
            if self.functional(base):
                return self.accessor(base)
            return [('log', p0, []), ('finish',)]
        if gtype == 2:
            return self.accessor(base) if yes else [('finish',)]
        return self.accessor(base)

    def accessor(self, base):
        """lua onGimmickAccessor (156-189): the switch's first press spawns Chopper and finishes; the rest cast EventAction 24."""
        d = self.d
        if base == d['switch'] and 'chopper_spawned' not in self.flags:
            self.flags.add('chopper_spawned')
            self._note('switch first press: Chopper')
            return self._spawn_boss('chopper') + [('finish',)]
        ea = d['eventAction']
        return [('event_action', base, ea['id'], ea['seconds'])]

    def cast_done(self, base):
        """lua onEventActionCast (218-256)."""
        d = self.d
        acts = [('finish',)]
        if base in self.ripples:
            if base in self.active_ripples:
                self.active_ripples.remove(base)
                acts.append(('hide', base))
                self._note('sealed ripple %d in wave %d' % (base, self.ripple_stage))
            return acts
        if base in d['coral'].values():
            acts.append(('hide', base))
            if base == d['coral'][self.color]:
                self.var0 = 1
                acts += [('vars', 1), ('log', d['logs']['coralRight'], [])]
                acts += [('hide', c) for c in d['coral'].values()] + [('show', d['switch'])]
                self._note('coral right')
            else:
                colour = [c for c, v in d['coral'].items() if v == base][0]
                acts += [('log', d['logs']['coralWrong'], []), ('afflict', d['poison']['status'], d['poison']['name'], d['poison']['seconds'])]
                add = d['coralWrongAdd'].get(colour) or 0
                if add:
                    acts.append(('release', [add]))
                self._note('coral wrong (%s)' % colour)
        elif base == d['switch']:
            self.var0 = 3
            acts += [('vars', 3), ('hide', d['switch']), ('hide', d['hiddenDoor']), ('hide', d['bosses']['madison1']['wall'])]
            if self.sapphire_logs:
                acts.append(('log', d['logs']['hiddenDoorOpened'], []))
            acts += self._shortcut(11432970)
            acts.append(('release', list(d['madison1Adds'])))
            acts += self._spawn_boss('madison1')
            self._note('switch second press: hidden door, Madison #1')
        elif base == d['keys']['captainsQuarters']:
            self.flags.add('cq_key'); acts.append(('hide', base))
            if self.sapphire_logs:
                acts.append(('log', d['logs']['keyObtained'], [2000512]))
        elif base == d['doors']['captainsQuarters']:
            acts += [('release', [d['cqReaver']]), ('hide', base)]
        elif base == d['keys']['waveriderGate']:
            self.flags.add('wr_key'); self.var0 = 15
            acts += [('hide', base), ('vars', 15), ('hide', d['bosses']['madison2']['wall']), ('release', list(d['madison2Adds']))]
            if self.sapphire_logs:
                acts.append(('log', d['logs']['keyObtained'], [2000513]))
            acts += self._shortcut(11432971)
            acts += self._spawn_boss('madison2')
        elif base == d['doors']['waveriderGate']:
            self.flags.add('wr_gate'); acts.append(('hide', base))
        elif base == d['keys']['hole']:
            self.flags.add('hole_key'); acts.append(('hide', base))
        elif base == d['doors']['hole']:
            acts.append(('hide', base))
        return acts

    def _close_ripples(self):
        # Timers and any Talk already in progress belong to one wave in one pull.
        self.ripple_generation += 1
        actions = [('hide', base) for base in sorted(self.active_ripples)]
        self.active_ripples.clear()
        return actions

    def _ripple_hp(self, pct):
        config = self.d['ripples']
        stage = sum(pct <= threshold for threshold, _ in config['waves'])
        if pct <= 0 or stage <= self.ripple_stage:
            return []
        # The next threshold replaces a pending wave, even across a large damage step.
        acts = self._close_ripples()
        self.ripple_stage = stage
        count = config['waves'][stage - 1][1]
        self.active_ripples.update(self._rng.sample(sorted(self.ripples), count))
        self._note('ripple wave %d, active %s, timeout %d s' %
                   (stage, sorted(self.active_ripples), config['seconds']))
        acts.append(('log', self.d['logs']['rippleWarning'], []))
        return acts + [('show', k) for k in sorted(self.active_ripples)] + [
            ('ripple_later', self.ripple_generation, config['seconds'])]

    def ripple_due(self, generation):
        if (generation != self.ripple_generation or not self.active_ripples
                or self.d['bosses']['denn']['layout'] not in self.engaged):
            return []
        layouts = [self.ripples[k] for k in sorted(self.active_ripples)]
        return self._close_ripples() + [('guards', layouts)]

    def reset_pull(self, layout):
        if (not self.encounters or layout in self.dead or layout not in self.engaged
                or self.boss_by_layout.get(layout) not in ('denn', 'madison2')):
            return []
        self.engaged.discard(layout)
        self.pull[layout] = self.pull.get(layout, 0) + 1
        b = self.d['bosses'][self.boss_by_layout[layout]]
        self.sealed.discard(b['wall'])
        acts = [('hide', b['wall']), ('hide', b['line'])]
        if self.boss_by_layout[layout] == 'denn':
            self.ripple_stage = 0
            acts += self._close_ripples()
        elif 'hounds' in self.flags:
            self.flags.remove('hounds')
            acts.append(('show', self.d['houndGate']))
        return acts

    def reset_encounters(self):
        return self.reset_pull(self.d['bosses']['madison2']['layout']) + self.reset_pull(self.d['bosses']['denn']['layout'])

    # ---- rules-host events
    def mob(self, ev, layout, pct=100.0, pos=None):
        d = self.d
        acts = []
        boss = self.boss_by_layout.get(layout)
        if ev == 'reset':
            return self.reset_pull(layout)
        if ev == 'engaged' and boss and layout not in self.engaged and layout not in self.dead:
            self.engaged.add(layout)
            b = d['bosses'][boss]
            acts += [('log', d['logs']['sealSoon'], [b['place'], d['sealDelaySeconds']]), ('seal_later', b['wall'], d['sealDelaySeconds'])]
        if ev == 'hp' and (layout in self.dead or (self.encounters and layout not in self.engaged)):
            return []
        if ev == 'hp' and self.encounters and boss == 'denn':
            return self._ripple_hp(pct)
        if ev == 'hp' and boss == 'madison2' and 0 < pct <= 50 and 'hounds' not in self.flags:
            self.flags.add('hounds')
            acts.append(('log', d['logs']['houndsCall'], [1382, 1205]))
            if self.encounters:
                acts.append(('hide', d['houndGate']))
            acts.append(('release', list(d['hounds'])))
        if ev != 'dead' or layout in self.dead:
            return acts
        self.dead.add(layout)
        if self.encounters and boss == 'denn':
            acts += self._close_ripples()
        if boss:
            b = d['bosses'][boss]
            acts += [('hide', b['wall']), ('hide', b['line'])]
            if b['wall'] in self.sealed or layout in self.engaged:
                acts.append(('log', d['logs']['unsealed'], [b['place']]))
            self.sealed.discard(b['wall'])
            acts.append(('bgm', 0))
        if boss == 'chopper':
            self.flags.add('chopper_defeated')
            acts += self._shortcut(4033741)
        elif boss == 'madison1':
            self.var0 = 7
            acts += [('vars', 7), ('hide', d['gangway1']), ('release', [d['keyholder']])]
            acts += self._shortcut(4033745)
        elif layout == d['keyholder']:
            acts.append(('spawn', d['keys']['captainsQuarters'], pos))
        elif layout == d['cqReaver']:
            acts.append(('spawn', d['keys']['waveriderGate'], pos))
        elif boss == 'madison2':
            acts += [('hide', d['gangway2'])] + self._shortcut(11432972) + self._spawn_boss('denn') + self._shortcut(4165184)
        elif boss == 'denn':
            acts += self._shortcut(7372594) + [('cutscene', d['clearCutscene'])]
        if boss or layout in (d['keyholder'], d['cqReaver']):
            self._note('dead %s %d' % (boss or 'mob', layout))
        return acts

    def seal_due(self, wall):
        b = self.wall_of.get(wall)
        if b is None or b['layout'] in self.dead:
            return []
        self.sealed.add(wall)
        return [('log', self.d['logs']['sealed'], [b['place']]), ('show', wall), ('show', b['line'])]

    def enter_range(self, instance):
        r = self.d['dennCutsceneRange']
        if instance != r['instanceId'] or 'denn_cutscene' in self.flags:
            return []
        self.flags.add('denn_cutscene')
        return [('cutscene', r['cutscene'])]

    def in_denn_range(self, pos):
        r = self.d['dennCutsceneRange']
        c, h = r['center'], r['halfExtents']
        return all(abs(pos[i] - c[i]) <= h[i] for i in range(3))

    # ---- test aid: what the sequence is blocked on
    def next_step(self, living):
        """('gimmick', base) when the next progress is an EObj, ('kill', layout) when a released placement blocks, None when done.
        living: set of living released layout ids (from duty-mob)."""
        d = self.d
        if self.var0 == 0:
            return ('gimmick', d['coral'][self.color])
        if 'chopper_spawned' not in self.flags:
            return ('gimmick', d['switch'])
        if 'chopper_defeated' not in self.flags:
            return ('kill', d['bosses']['chopper']['layout'])
        if self.var0 == 1:
            return ('gimmick', d['switch'])
        if d['bosses']['madison1']['layout'] not in self.dead:
            return ('kill', d['bosses']['madison1']['layout'])
        if 'cq_key' not in self.flags:
            return ('kill', d['keyholder']) if d['keyholder'] not in self.dead else ('gimmick', d['keys']['captainsQuarters'])
        if d['cqReaver'] not in self.dead:
            return ('gimmick', d['doors']['captainsQuarters']) if d['cqReaver'] not in living else ('kill', d['cqReaver'])
        if 'wr_key' not in self.flags:
            return ('gimmick', d['keys']['waveriderGate'])
        if 'wr_gate' not in self.flags:
            return ('gimmick', d['doors']['waveriderGate'])
        if d['bosses']['madison2']['layout'] not in self.dead:
            return ('kill', d['bosses']['madison2']['layout'])
        if d['bosses']['denn']['layout'] not in self.dead:
            return ('kill', d['bosses']['denn']['layout'])
        return None
