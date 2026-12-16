"""Scene playback for quest interactions on the TC 7.3 original-client route: cutscene scenes, item hand-over, quest-battle entry/exit.

Builds on event_packets.py (packet builders, MEASURED layouts) and uses the same Step shape as event_flow.py (packets, rules, finished, notes,
travel) so a SceneRun can be driven from EventFlow._route_Quest in place of its flat scene list. Pure state machines: no sockets, no files except
the explicit loaders. ENGINEERING CHECK ONLY: nothing here was accepted by the client.

Data: changed/data/original-client/quests/scenes/<questId>.json (build_scenes.py in work/lane-scenes), quest-battles/<id>.json.
Evidence tiers: MEASURED = TC exe/sheet/client Lua; REFERENCE = emulators; INFERRED = deduced; MEASURE = open item on PATCH.md's list, behaviour
here is a labelled implementation_choice and is switchable.

Invariant (tested): every EventStart a SceneRun sends is closed by exactly one EventFinish that echoes handler, type and arg, whatever
happens in between (decline, abort, unexpected scene, battle failure).
"""
import json
import os
import sys
from dataclasses import dataclass, field

HERE = os.path.dirname(os.path.abspath(__file__))


def _bootstrap():
    """event_packets.py sits next to this file in the live tree; in a lane copy (changed/work/original-client-run) look upward for work/original-client-run."""
    d = HERE
    for _ in range(8):
        c = os.path.join(d, 'work', 'original-client-run')
        if os.path.isfile(os.path.join(c, 'event_packets.py')) and c not in sys.path:
            sys.path.append(c)
            return
        d = os.path.dirname(d)


if not os.path.isfile(os.path.join(HERE, 'event_packets.py')):
    _bootstrap()
else:
    if HERE not in sys.path:
        sys.path.append(HERE)
import event_packets as ep   # noqa: E402

EV_TALK = ep.EVENT_TYPE['Talk']
FINISH_OK = 1           # EventFinish result byte, same as event_flow.FINISH_RESULT (meaning open, doc U4)
FINISH_ABORT = 0
GUILD_JOIN_STEP = 'guild-join-dialogue'   # E19, same values as event_flow.GUILD_JOIN_STEP / GUILD_JOIN_RESULT
GUILD_JOIN_RESULT = 1   # E21 quest-wire P1: the YesNo boolean, not the scene map's call index 7

# MEASURE (PATCH.md item M1): EventPlay scene flags for cutscene scenes. REFERENCE values (Kawari): CONDITION_CUTSCENE | HIDE_UI | NO_DEFAULT_CAMERA.
# NOT the default: SceneRun(cutscene_flags=CUTSCENE_FLAGS_CANDIDATE) is the experiment; the default 0 is what the flow already sends for talk scenes.
CUTSCENE_FLAGS_CANDIDATE = ep.SCENE_FLAGS['CONDITION_CUTSCENE'] | ep.SCENE_FLAGS['HIDE_UI'] | ep.SCENE_FLAGS['NO_DEFAULT_CAMERA']


def pk(name, op_payload):
    op, payload = op_payload
    return (name, op, payload)


@dataclass
class SceneStep:
    """Same attributes as event_flow.Step plus `outcome` (what the interaction decided so far). `merge_into(step)` copies into an event_flow.Step."""
    packets: list = field(default_factory=list)
    rules: list = field(default_factory=list)
    finished: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    travel: list = field(default_factory=list)
    outcome: dict = field(default_factory=dict)

    def merge_into(self, step):
        step.packets += self.packets
        step.rules += self.rules
        step.finished += self.finished
        step.notes += self.notes
        step.travel += self.travel
        return step


# ---------------------------------------------------------------- data
def exchange_enabled():
    return (all(os.environ.get(k)=='1' for k in ('OF_QUEST_EXCHANGE','OF_SCENES_NEW','OF_QUEST_VARS',
                                                 'OF_QUEST_ALLOW_HANDOVER','OF_QUEST_REPORT_TRADE'))
            and os.environ.get('OF_QUEST_VARS_SEED','').strip().lower()!='off')


class SceneDocs:
    """Loader for the per-quest scene maps."""

    def __init__(self, root):
        self.root = root
        self._cache = {}

    def get(self, quest_id):
        if quest_id not in self._cache:
            p = os.path.join(self.root, '%d.json' % quest_id)
            if quest_id==65808 and exchange_enabled():
                # Only the trial scene path changes. Keep the ordinary playable quest and its requirements.
                p = os.path.join(self.root, '..', 'trial', 'scenes', '65808.json')
            if os.path.isfile(p):
                with open(p, encoding='utf-8') as source:
                    self._cache[quest_id] = json.load(source)
            else:
                self._cache[quest_id] = None
            if (quest_id in (65916,65982) and self._cache[quest_id] and all(os.environ.get(k)=='1'
                    for k in ('OF_SCENES_NEW','OF_QUEST_REPORT_TRADE','OF_QUEST_ALLOW_HANDOVER'))):
                # GetEventItems lists neighbouring letter versions. Each NpcTrade requests just one.
                import trade_multi
                doc=self._cache[quest_id]
                if quest_id==65916:
                    for row in doc['interactions']:
                        seq=row['sequence']
                        if seq in (1,2) and row['actor']['id']==(1001280,1000483)[seq-1]:
                            row['tradeItems']=[dict(define='ITEM%d'%(seq-1),eventItemId=2000185+seq,count=1)]
                    actor,trade,reward,item,key=1000741,3,96,2000188,'ITEM2'
                else:
                    actor,trade,reward,item,key=1000100,1,100,2000240,'ITEM0'
                self._cache[quest_id]=trade_multi._patched(doc,[dict(seq=255,actorId=actor,
                    basis=f'Quest {quest_id} scene {trade} NpcTrade; inferred reward link',
                    scenes=[dict(scene=trade,role='item-hand-over',handsOverItems=True,isCutscene=False)],
                    tradeItems=[dict(define=key,eventItemId=item,count=1)],
                    playPlan=[dict(scene=trade,playAfter=None,when=None),
                              dict(scene=reward,playAfter=trade,when=dict(returnIndex=0,op='==',value=1))])])
        return self._cache[quest_id]

    def interaction(self, quest_id, seq, actor_id=None, trigger=None, min_rank=0):
        """Best interaction for (sequence, actor). `min_rank`: 0 any, 1 order-dp, 2 order-exact/reference, 3 join, 4 structure."""
        doc = self.get(quest_id)
        if not doc:
            return None
        rank = {'structure': 4, 'join': 3, 'reference': 2, 'order-exact': 2, 'order-dp': 1}
        cands = [m for m in doc['interactions'] if m['sequence'] == seq
                 and (actor_id is None or m['actor']['id'] == actor_id)
                 and (trigger is None or m['trigger'] == trigger)
                 and rank.get(m['confidence'], 0) >= min_rank]
        cands.sort(key=lambda m: -rank.get(m['confidence'], 0))
        return cands[0] if cands else None

    def event_item_vars(self, quest_id, seq):
        doc = self.get(quest_id) or {}
        for e in doc.get('eventItemVars', []):
            if e['sequence'] == seq:
                return e['items']
        return []


def _cond_ok(when, params):
    if when is None:
        return True
    op = when.get('op')
    if op == 'any':
        return True
    i = when.get('returnIndex')
    v = params[i] if params is not None and i is not None and i < len(params) else None
    if op == '==':
        return v == when['value']
    if op == '!=':
        return v != when['value']
    return False


# ---------------------------------------------------------------- quest scene run
class SceneRun:
    """One interaction (EventStart ... EventFinish) over an interaction record of the scene map.

    start() -> EventStart + EventPlay(first scene). on_return(scene, params) -> next EventPlay (by the play plan) or EventFinish.
    Rules messages (JSON dicts for the rules host), all optional and labelled:
      {'type': 'quest-op', 'op': 'accept', 'questId'}                 offer accepted (scene role 'offer', return[0] == 1)
      {'type': 'quest-op', 'op': 'hand-over', 'questId', 'seq', 'items': [...], 'raw': params}   hand-over confirmed (role 'item-hand-over')
      {'type': 'quest-op', 'op': 'complete', 'questId', 'choice'}      reward taken (role 'reward', return[0] == 1; return[1] = optional reward index)
      {'type': 'quest-op', 'op': 'talk', 'questId', 'seq'}             a completing talk finished (advance the sequence)
      {'type': 'quest-op', 'op': 'battle-enter', 'questBattleId', ...} prompt accepted (hand to QuestBattleRun)
    The caller decides when to ask the rules host; `defer_rules=False` (default) emits them in the Step that closes the scene.
    """

    def __init__(self, quest_id, interaction, handler, target, *, ev_type=EV_TALK, arg=0, cutscene_flags=0, scene_flags=None, npc=None):
        self.q, self.it = quest_id, interaction
        self.handler, self.target, self.ev_type, self.arg = handler, target, ev_type, arg
        self.cutscene_flags = cutscene_flags
        self.scene_flags = scene_flags or {}
        self.npc = npc
        self.plan = interaction['playPlan']
        self.by_scene = {sd['scene']: sd for sd in interaction['scenes']}
        self.cur = None
        self.done = False
        self.started = False
        self.outcome = {}

    # -- plumbing
    def _play(self, step, scene):
        sd = self.by_scene[scene]
        if (sd.get("promptEvidence") or {}).get("entryTriggerStatus") == "unverified":
            step.notes.append("quest battle prompt withheld: actor-to-scene trigger unverified")
            self._finish(step, FINISH_ABORT)
            return
        flags = self.scene_flags.get(scene, self.cutscene_flags if sd['isCutscene'] else 0)
        self.cur = scene
        step.packets.append(pk('EventPlay', ep.event_play(self.target, self.handler, scene, [], flags)))
        if sd['isCutscene']:
            step.notes.append('scene %d plays cutscene(s) %s with flags %#x (MEASURE M1)' % (scene, [c.get('id') for c in sd['cutscenes']], flags))
        if sd['handsOverItems']:
            step.notes.append('scene %d opens the hand-over window; carrier of its answer is MEASURE M2 (return 710-family assumed)' % scene)

    def _finish(self, step, result=FINISH_OK):
        if self.done:
            return
        self.done = True
        self.cur = None
        step.packets.append(pk('EventFinish', ep.event_finish(self.handler, self.ev_type, result, self.arg)))
        step.finished.append(self.handler)

    def _next(self, step, scene, params, explicit_only=False):
        for e in self.plan:
            if explicit_only and (e['when'] is None or e['when'].get('op') in (None, 'any')):
                continue   # E26-live2: after a declined offer only an explicit (conditional) branch, e.g. a 'declined' reply scene, plays
            if e['playAfter'] == scene and _cond_ok(e['when'], params):
                self._play(step, e['scene'])
                return True
        return False

    # -- API
    def start(self):
        step = SceneStep()
        self.started = True
        step.packets.append(pk('EventStart', ep.event_start(self.target, self.handler, self.ev_type, 0, self.arg)))
        if not self.plan:
            step.notes.append('interaction has no scene: started and finished')
            self._finish(step)
            return step
        self._play(step, self.plan[0]['scene'])
        return step

    def on_return(self, scene, params):
        step = SceneStep()
        if self.done:
            step.notes.append('return after finish ignored')
            return step
        if scene != self.cur:
            step.notes.append('unexpected scene %s (expected %s): session aborted' % (scene, self.cur))
            self._finish(step, FINISH_ABORT)
            return step
        params = list(params or [])
        sd = self.by_scene[scene]
        role = sd['role']
        step.outcome = self.outcome
        stop = False
        declined = False
        if self.q==65899:
            # The host owns the clear history. Never accept on the offer alone.
            if scene==0 and role=='offer' and params==[1]:
                self.outcome['offerAccepted']=True
                if self._next(step,scene,params):
                    return step
            elif scene==1 and role=='accepted' and not params and self.outcome.get('offerAccepted'):
                step.rules.append(dict(type='quest-op',op='accept',questId=self.q,npc=self.npc,raw=[1]))
            elif scene==3 and role=='talk' and not params:
                step.rules.append(dict(type='quest-op',op='talk',questId=self.q,npc=self.npc))
            elif scene==6 and role=='reward' and params==[1,0]:
                step.rules.append(dict(type='quest-op',op='complete',questId=self.q,npc=self.npc,raw=params,choice=-1))
            self._finish(step,FINISH_OK if step.rules else FINISH_ABORT)
            return step
        if self.q==65624 and scene in (6,11,12):
            # QB101 is not runnable. A positive prompt can only ask the host to check.
            if scene==6 and role=='quest-battle-prompt' and params==[1]:
                step.rules.append(dict(type='quest-op',op='battle-check',questId=self.q,npc=self.npc,questBattleId=101,raw=params))
            elif scene==11 and role=='reward' and params==[1,0]:
                self.outcome['marshalReward']=params
                if self._next(step,scene,params):
                    return step
            elif scene==12 and role=='completed' and not params and self.outcome.get('marshalReward')==[1,0]:
                step.rules.append(dict(type='quest-op',op='complete',questId=self.q,npc=self.npc,
                                       raw=self.outcome['marshalReward'],choice=-1))
            self._finish(step,FINISH_OK if step.rules else FINISH_ABORT)
            return step
        if self.q == 66541 and self.npc == 1006559 and scene in (9,17,23,30):
            self.outcome['rideConfirmed'] = not params
        if self.q == 66055 and self.npc == 1006492 and scene in (1,4):
            self.outcome['flightConfirmed'] = (scene == 1 and self.outcome.get('offerAccepted') and not params
                                               or scene == 4 and params == [1])
        if role == 'escape-entry':
            self.outcome['escapeConfirmed'] = params == [1]
        if self.q == 66057 and self.npc == 1006562 and scene == 30 and self.outcome.get('handOverConfirmed'):
            self.outcome['towerReady'] = True
        if role in ('workshop-entry','command-room-entry'):
            self.outcome['guideConfirmed'] = params == [1]
        if role == 'select-event-item':
            # Trial shape only. A generic success, missing return or another item cannot confirm selection.
            if not sd.get('requiredItem') or params != [sd['requiredItem']]:
                step.notes.append('event item selection unconfirmed at scene %s' % scene)
                self._finish(step, FINISH_OK)
                return step
            self.outcome['selectedEventItem'] = params[0]
        if self.q in (66043,66064,66082) and self.it.get('pendingArrival'):
            if role=='confirm' and params!=[1]:
                self._finish(step, FINISH_OK)
                return step
            if role=='cutscene' and scene in (8,30):
                self.outcome['envoyArrival']=scene
        if role == 'confirm' and params[:1] != [1]:
            # Explicit opt-in confirmation. A missing answer is not a successful check-in.
            self._finish(step, FINISH_OK)
            return step
        if role == 'offer':
            accepted = bool(params) and params[0] == 1
            self.outcome['offerAccepted'] = accepted
            if accepted:
                step.rules.append({'type': 'quest-op', 'op': 'accept', 'questId': self.q, 'npc': self.npc})
            else:
                # E26-live2 (MEASURED-live: Esc on the 66130 offer returned scene 0 [0]; the plan's unconditional scenes 1, 2 still played).
                # Like the flat path (s.scenes = []) and intro_tour (_finish): no accept, no unconditional follow-up; an explicit decline branch
                # (when return != 1, e.g. 65847 / 65881 role 'declined') still plays.
                declined = True
        elif role == 'item-hand-over':
            confirmed = bool(params) and params[0] == 1
            self.outcome['handOverConfirmed'] = confirmed
            self.outcome['handOverRaw'] = params
            if confirmed:
                step.rules.append({'type': 'quest-op', 'op': 'hand-over', 'questId': self.q, 'seq': self.it['sequence'], 'npc': self.npc,
                                   'items': self.it.get('tradeItems', []), 'raw': params})
            else:
                stop = True          # cancelled window: no follow-up scene, interaction ends without progress
        elif role == 'reward' or sd.get('reward', False):
            taken = bool(params) and params[0] == 1
            self.outcome['rewardTaken'] = taken
            if taken:
                self.outcome['rewardChoice'] = params[1] if len(params) > 1 else 0
                step.rules.append({'type': 'quest-op', 'op': 'complete', 'questId': self.q, 'npc': self.npc, 'choice': self.outcome['rewardChoice']})
            else:
                stop = True
        elif role == 'quest-battle-prompt':
            go = bool(params) and params[0] == 1
            self.outcome['battleAccepted'] = go
            if go:
                qb = sd['startsQuestBattle'] or {}
                step.rules.append({'type': 'quest-op', 'op': 'battle-enter', 'questId': self.q, 'seq': self.it['sequence'],
                                   'questBattleId': qb.get('questBattleId'), 'npc': self.npc})
                stop = True          # the duty takes over; the event is finished here (see QuestBattleRun)
            else:
                stop = True
        elif role == 'cutscene':
            self.outcome['cutsceneDone'] = self.outcome.get('cutsceneDone', []) + [scene]
        elif self.it.get('stepType') == GUILD_JOIN_STEP and role == 'talk':
            # E19: the class-guild dialogue (65719). Its Yes branch returns {result: 7} (client-lua-static); the carrier of that table in the
            # EventReturn params is INFERRED: params[0] == 7 is a join, anything else a decline. A join completes the quest (no reward) via the rules.
            try:
                from event_flow import guild_join_result as _gjr      # E21: per-class answer (guild-join-results.json)
                want = _gjr(self.q)
            except Exception:
                want = GUILD_JOIN_RESULT
            joined = bool(params) and params[0] == want
            self.outcome['guildJoined'] = joined
            self.outcome['guildJoinRaw'] = params
            step.notes.append('guild dialogue scene %d returned %s: %s' % (scene, params, 'join' if joined else 'declined'))
            if joined:
                step.rules.append({'type': 'quest-op', 'op': 'complete', 'questId': self.q, 'npc': self.npc, 'choice': 0})
        # A prompt may contain a fade in the accepted branch. A declined battle
        # has no destination, even when the static scene metadata includes a fade.
        if sd.get('fadeOutWithoutFadeIn') and (role != 'quest-battle-prompt' or self.outcome.get('battleAccepted')):
            self.outcome['zoneMoveAfter'] = True
            step.travel.append({'op': 'scene-zone-move', 'questId': self.q, 'scene': scene, 'status': 'MEASURE M3: target not in the scene data'})
        if not stop and self._next(step, scene, params, explicit_only=declined):
            return step
        if declined:
            step.notes.append('offer scene %d declined (return %s): no accept, remaining plan scenes skipped' % (scene, params))
        # run finished: a completing plain talk advances the sequence (hand-over / reward / battle have their own op)
        # E21 quest-wire P4: a non-empty return from a plain talk scene is a Yes/No (params already stripped of the 2-dword quest tail);
        # only Yes ([1, ...]) advances the step. Empty returns (a plain talk) advance as before.
        talk_no = role == 'talk' and bool(params) and params[0] != 1
        if talk_no:
            step.notes.append('talk scene %d returned %s: not a Yes, step not advanced' % (scene, params))
        if (self.it.get('completesStep') and self.it['sequence'] not in (0, 255) and not stop and not talk_no
                and 'handOverConfirmed' not in self.outcome and 'battleAccepted' not in self.outcome):
            step.rules.append({'type': 'quest-op', 'op': 'talk', 'questId': self.q, 'seq': self.it['sequence'], 'npc': self.npc})
        self._finish(step, FINISH_OK)
        return step

    def on_yield(self, scene, yield_id, params):
        """A mid-scene client request (147 family). For the hand-over window the carrier is unmeasured (M2); we note it and keep waiting."""
        step = SceneStep()
        step.notes.append('yield during scene %s (id %s, params %s) ignored: hand-over carrier not measured (M2)' % (scene, yield_id, list(params or [])))
        return step

    def abort(self):
        step = SceneStep()
        if self.started and not self.done:
            self._finish(step, FINISH_ABORT)
        return step


# ---------------------------------------------------------------- quest battle (instance-less solo duty)
class QuestBattleRun:
    """Entry / exit of a quest battle as a solo duty without an instance server. Packets for zone-in, director start and result are NOT known
    (docs/original-client-features.md U8: instance packets untraced; director packets unnamed), so this machine only emits **requests** the front
    executes with its travel lane and the rules host:

        enter:  travel {'op': 'enter-quest-battle', questBattleId, territoryTypeId, start: {position, yaw}, returnTo: {...}}      (MEASURE M4)
                rules  {'type': 'quest-battle', 'op': 'start', questBattleId, enemies, allies, waves, timeLimitMinutes}               (adapted data)
        result: on_result('win'|'lose'|'timeout'|'abandon')
                win     -> rules {'type': 'quest-op', 'op': 'battle-result', 'result': 'win', 'won': True}  (advances the sequence), travel 'leave-quest-battle'
                others  -> travel 'leave-quest-battle'; quest stays at the same sequence (改編 retry rule)

    Phases: IDLE -> ENTERING -> ACTIVE -> LEAVING -> DONE. Time limit and win/lose conditions are the labelled adaptations of the data file.
    """

    def __init__(self, battle_doc, quest_id, return_to=None):
        self.b, self.q = battle_doc, quest_id
        self.phase = 'IDLE'
        self.return_to = return_to
        self.result = None

    def enter(self):
        s = SceneStep()
        if self.phase != 'IDLE':
            s.notes.append('enter ignored in phase %s' % self.phase)
            return s
        prop = self.b.get('adaptedProposal') or {}
        # Use the proposal's participating enemies, or all layout enemies for a legacy battle.
        layout = self.b['enemies']['layout']
        named = {e['param'] for e in layout if ((e.get('nameCandidate') or {}).get('bnpcNameId') or 0) > 0}
        waves = prop.get('waves') or []
        groups = [w['members'] for w in waves] if waves else [[e['param'] for e in layout]]
        if self.b['quest']['id'] != self.q or any(not group or not named.issuperset(group) for group in groups):
            s.notes.append('quest battle refused: incomplete layout or mismatched quest')
            return s
        s.travel.append({'op': 'enter-quest-battle', 'questBattleId': self.b['questBattleId'], 'territoryTypeId': (self.b['territory']['territoryTypeIds'] or [None])[0],
                         'start': prop.get('start'), 'returnTo': self.return_to, 'status': 'MEASURE M4: zone-in packets for a solo duty are not traced'})
        s.rules.append({'type': 'quest-battle', 'op': 'start', 'questBattleId': self.b['questBattleId'], 'questId': self.q,
                        'enemies': self.b['enemies']['layout'], 'allies': self.b['allies']['layout'], 'waves': prop.get('waves'),
                        'timeLimitMinutes': self.b['sheet']['timeLimit'], 'label': '改編'})
        self.phase = 'ACTIVE'
        return s

    def on_result(self, result):
        s = SceneStep()
        if self.phase != 'ACTIVE':
            s.notes.append('result %s ignored in phase %s' % (result, self.phase))
            return s
        self.result = result
        s.travel.append({'op': 'leave-quest-battle', 'questBattleId': self.b['questBattleId'], 'returnTo': self.return_to, 'status': 'MEASURE M4'})
        if result == 'win':
            s.rules.append({'type': 'quest-op', 'op': 'battle-result', 'questId': self.q, 'questBattleId': self.b['questBattleId'], 'result': 'win',
                            'won': True})   # the rules host reads the boolean 'won' (QuestHost.cs battle-result); 'result' stays for the logs
        else:
            s.notes.append('quest battle %s: %s; the quest stays at its sequence (改編 retry rule)' % (self.b['questBattleId'], result))
        self.phase = 'DONE'
        return s


def zone_move_hint(quest_record, seq):
    """Territory of the next step's first issuer/target when it differs from this step's (client-sheet). Used for scenes that end in FadeOut only.
    Returns (territory_id or None, basis). Not a packet: the front's travel lane performs the move (M3)."""
    steps = [s for s in quest_record['steps'] if s.get('seq') is not None]
    for i, st in enumerate(steps):
        if st['seq'] == seq and i + 1 < len(steps):
            def terr(x):
                for a in x.get('actors', []):
                    if a.get('territoryId') and a.get('role') in ('issuer', 'target', 'area-target'):
                        return a['territoryId']
            a, b = terr(st), terr(steps[i + 1])
            if b and a != b:
                return b, 'client-sheet: next step actor territory'
    return None, 'no territory change between this and the next step'
