"""E27 quest-battle (OF_QUEST_BATTLE=instance, default off): the director of a solo instanced quest battle (handler kind 0x8006).

A quest battle is not a content director (duty_director.HANDLER_QUEST_BATTLE comment, MEASURED-static) and has no cfc-<n>.json, so the
InstanceContent facts of duty_director.DirectorState are replaced by the QuestBattle sheet values the rules host sends (instance-bindings.json:
territory, time limit, level sync). Everything else (ACS 100 / 834 / ACS 101 builders, the logging Pkt) is the duty director's.

Evidence (work/e26/specs/wp-quest-battle.md section 2 and 4.4):
  MEASURED-static  the 0x8006 director takes its QuestBattle row from the current TerritoryType (play.md E24 "任務戰鬥的導演流程");
                   DirectorUpdate 0x4000000x (ACS 109 commence / complete, ACS 130 / 131) has no effect on a quest battle -> never sent here.
  INFERRED         handler low bits = QuestBattle id (REF Kawari HandlerId); ACS 100 contentId 0xFFFF (REF Kawari: not a content director;
                   OF_QB_WIRE `cid=qb` sends the QuestBattle id instead); failure = DirectorVars sequence 0xFE (exe reading via
                   work/lane-instance-wire/findings.md B); win = GameProgress (event type 13) scene 60001 (REF/static, OF_QB_WIRE `result=progress`).
  OPEN             the timer Notice (id 0, count 2: opcode and layout unknown, so nothing is sent), whether the client accepts any of this.
ENGINEERING ONLY: nothing here was seen by the client.
"""
import duty_director as ddr

KIND = ddr.HANDLER_QUEST_BATTLE      # 0x8006
GAME_PROGRESS = 13                   # event type of the result scenes (REF / static; event_packets.EVENT_TYPE has no name for it)
SCENE_START, SCENE_WIN, SCENE_RESULT = 60000, 60001, 6
FAIL_SEQUENCE = 0xFE
CONTENT_ID_NONE = 0xFFFF


class QuestBattleDirector(ddr.DirectorState):
    """Director of one quest battle entry. Every method returns a list of duty_director.Pkt (the bridge sends and logs them)."""

    def __init__(self, qb, territory, cfc, time_limit_s, level_sync, cid_qb=False):
        super().__init__(int(cfc), territory=int(territory), row=int(qb), time_limit_s=int(time_limit_s), win_bgm=0, kind=KIND)
        self.qb = int(qb)
        self.cid_qb = bool(cid_qb)
        self.info = dict(level_sync=int(level_sync or 0), coffers=[], source='QuestBattle sheet via data/original-client/quest-battles/instance-bindings.json')
        self.failed = False

    def describe(self):
        return 'quest battle QB%d territory %d cfc %d handler %#x timeLimit %d s levelSync %d (%s)' % (
            self.qb, self.territory, self.cfc, self.handler, self.time_limit_s, self.info['level_sync'], self.info['source'])

    def init(self, content_id=None, flags=None):
        cid = (self.qb if self.cid_qb else CONTENT_ID_NONE) if content_id is None else content_id
        self.inited = True
        return [ddr.Pkt('ActorControlSelf', None, ddr.p_init_director(self.handler, cid, self.flags if flags is None else flags), 'ACS100 InitDirector',
                        'quest battle: handler kind 0x8006 MEASURED-static; low bits QB id INFERRED; contentId %#x (%s, INFERRED)' % (
                            cid, 'OF_QB_WIRE cid=qb' if self.cid_qb else 'REF Kawari non-content default'))]

    def commence(self, seconds=None):
        """No ACS 109 (no effect on 0x8006, MEASURED-static). The timer Notice is OPEN: nothing is sent; the rules host enforces the limit."""
        self.commenced = True
        return []

    def complete(self, variant='2', bgm=None):
        self.completed = True
        return []

    def clear_flags(self):
        return []

    def wipe(self):
        return []

    def restart(self):
        return []

    def fail(self):
        """The failure signal: DirectorVars with sequence 0xFE (INFERRED from the static reading)."""
        self.failed = True
        return self.vars(seq=FAIL_SEQUENCE)
