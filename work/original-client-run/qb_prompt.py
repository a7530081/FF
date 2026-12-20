"""E28 qb-entry-ct9003 (OF_QB_PROMPT=1, default off; spec work/e28/specs/qb-entry-ct9003.md): answer the quest-battle prompt's ClientTrigger
0x232b (9003) so the client can open its Yes/No window.

Why (MEASURED-live, work/e28/live3.md item 3): the prompt scene of a quest battle (Lua `quest:YesNoQuestBattle(QUESTBATTLE0)`) sends CT 0x232b
`[p1 slot 0, p2 kind 10, p3 QuestBattle 35, p4 1]` and then waits; with no answer the owner saw only the system text and stayed locked.
MEASURED-static (local exe, spec section 1.2): p1 is a request slot the reply must echo, p2 the request kind (10 = YesNoQuestBattle(qb),
11 = YesNoQuestBattle(qb, true)), and the reply reaches the client's slot consumer through ActorControl category 925 (carrier A) or the IPC
family 748 / 206 / 845 (carrier B), only while the quest's event is the client's current event. Which carrier opens the window is OPEN.

Hooks (bridge_front.py, one guarded line each; with the switch off every function returns before logging or sending):
  on_client_trigger(b, p)  CT 9003 kind 10/11 -> rules quest-op `battle-check` (side-effect free, spec section 4) -> reply; CT 823 logged
  on_rules(b, m)           (caller holds b.lock) the battle-check answer (consumed here, never reaches event_flow); notes a refused battle-enter of a prompt
  after_rules(b, m)        a refused battle-enter of a prompt session gets a SystemLogMessage line after its EventFinish (refuse=dialog)
  tap(b, op, p)            client EventReturns seen while an unlock waits for them (the section 2.3 recipe)
  before_zone(b, why)      (caller holds b.lock) an open prompt session is closed (unlock) before a zone change
  tick(b, now)             (caller holds b.lock) timers: rules wait, yes=ct823, hard limit, unlock steps (threading timers call it; tests call it with a clock)
Capability gate (event_flow.served_capabilities / ClientQuests.cs QuestCatalog.Served): the token `quest-battle` is served only while
capability_on() (OF_QB_PROMPT=1 + OF_QUEST_BATTLE=instance + OF_DUTY=1) and, per quest, only when quest_served(qid): the quest's battle is in
data/original-client/quest-battles/instance-bindings.json, not marked `waive: false`, and its enemy gate passes (every enemy `bound`, or the
test token names=candidate of OF_QB_WIRE). The rules host applies the same rule to the same file.

OF_QB_PROMPT_WIRE (comma list, read on every call; unknown words logged once and ignored):
  reply=acs925|ac921|ipc748|ipc206|ipc845   carrier of the reply (default acs925, INFERRED choice)
  dialog=1|0                                params[1] dialog flag (default 1, INFERRED)
  refuse=dialog|ff|finish                   a refused battle-check: reply anyway / reply flag 0xFF / no reply and unlock (default dialog)
  unlock=finish-then-recipe|recipe          unlock: EventFinish first, then the live3 L5 recipe / the recipe only
  yes=return|ct823                          Yes = EventReturn [1] (default) / also CT 823 p1 != 0 with no return in YES_CT823_S
  retry=guard|legacy                       cancel stale cleanup on a fresh interaction with the same handler (default legacy)
  check=rules|none                          ask the rules first (default) / reply at once
Labels: MEASURED-live / MEASURED-static / INFERRED / OPEN as in the spec. ENGINEERING ONLY: nothing here was seen by the client.
"""
import os
import struct
import threading
import time

SWITCH, WIRE = 'OF_QB_PROMPT', 'OF_QB_PROMPT_WIRE'
CAPABILITY = 'quest-battle'
CMD = 0x232B                    # 9003 (MEASURED-live F54781)
CT_823 = 0x337                  # MEASURED-static 0x140c6fc8a: sent by the window code with dialog flag 0
KINDS = (10, 11)                # MEASURED-static S3
ACS_CATEGORY = 925              # MEASURED-static S7 (0xa811a4 jump table)
IPC_OPCODE = {'ipc748': 748, 'ipc206': 206, 'ipc845': 845}   # MEASURED-static S8 (opcodes-tc-7.3.json slots 382-384)
FLAG_FF = 0xFF
DEFAULTS = {'reply': 'acs925', 'dialog': '1', 'refuse': 'dialog', 'unlock': 'finish-then-recipe', 'yes': 'return', 'check': 'rules', 'retry': 'legacy'}
CHOICES = {'reply': ('acs925', 'ac921', 'ipc748', 'ipc206', 'ipc845'), 'dialog': ('1', '0'), 'refuse': ('dialog', 'ff', 'finish'),
           'unlock': ('finish-then-recipe', 'recipe'), 'yes': ('return', 'ct823'), 'check': ('rules', 'none'), 'retry': ('legacy', 'guard')}
RULES_WAIT_S = 5.0              # implementation choice (event_flow.RULES_WAIT_S order of magnitude)
UNLOCK_CHECK_S = 2.0            # spec 2.3
YES_CT823_S = 3.0               # spec 3 (yes=ct823)
PROMPT_HARD_LIMIT_S = 600.0     # spec 6 (OPEN timeout policy)
CTX_BASE = 0x51B00000           # battle-check ctx range (never an EventFlow ctx: those count from 1)
RECIPE_SCENE = 1                # MEASURED-live F59742-F59753
TIMERS = True                   # tests set False and drive tick() with their own clock
CLOCK = time.monotonic

_ctx = [CTX_BASE]


# ---------------------------------------------------------------- switches
def on(env=None):
    return (os.environ if env is None else env).get(SWITCH) == '1'


def tokens(env=None):
    """{key: value} with the defaults, plus '_unknown' (sorted words that are not key=value of CHOICES)."""
    env = os.environ if env is None else env
    out = dict(DEFAULTS)
    bad = []
    for w in (env.get(WIRE) or '').split(','):
        w = w.strip().lower()
        if not w:
            continue
        k, _, v = w.partition('=')
        if k in CHOICES and v in CHOICES[k]:
            out[k] = v
        else:
            bad.append(w)
    out['_unknown'] = sorted(bad)
    return out


def capability_on(env=None):
    """The `quest-battle` capability token counts as served: OF_QB_PROMPT=1, OF_QUEST_BATTLE=instance and OF_DUTY=1 (after Yes the battle is
    the instance host's, which needs the duty director lane)."""
    env = os.environ if env is None else env
    return on(env) and (env.get('OF_QUEST_BATTLE') or '').strip().lower() == 'instance' and env.get('OF_DUTY') == '1'


def cookie_binding(b, env=None):
    """The caller still checks enemy readiness. Never mutate the shared waive:false row."""
    env = os.environ if env is None else env
    return (env.get('OF_QB18_TRIAL') == '1' and '65856' in [v.strip() for v in env.get('OF_QUEST_TRIAL','').split(',')]
            and all(env.get(k)=='1' for k in ('OF_QUEST_VARS','OF_SCENES_NEW','OF_QUEST_ALLOW_HANDOVER','OF_QUEST_TRADE_MULTI'))
            and capability_on(env) and (env.get('OF_QB_BIND') or '').strip().lower() != 'strict'
            and (env.get('OF_QUEST_VARS_SEED') or '').strip().lower() != 'off'
            and not {'noenemies','seq=early'}.intersection(v.strip().lower() for v in env.get('OF_QB_WIRE','').split(','))
            and (b.get('questId'),b.get('questBattleId'),b.get('promptSeq'),b.get('battleSeq'),
                 b.get('hostTerritoryId'),b.get('territoryTypeId'),b.get('cfc')) == (65856,18,4,5,141,248,312)
            and any(a.get('kind')=='npc' and a.get('id')==1002955 for a in b.get('promptActors',[]))
            and [(x.get('levelRow'),x.get('bnpcBaseId'),x.get('bnpcNameId'),x.get('status'))
                 for x in b.get('enemies',[])] == [(3872242,549,30,'bound')])


# Trial crash sites: quest -> QB, zone, actor, placement, scene, instance territory, CFC.
COMPANY_BATTLES={
    66216:(46,152,1004886,4126725,6,277,340),
    66217:(48,135,1004888,4126875,6,279,342),
    66218:(47,140,1004887,4126792,13,278,341)}


_COMPANY_ALLIES={
    46:[(4103768,1017,1001,'tank'),(4103769,1018,1176,'healer'),(4103770,1019,999,'damage')],
    47:[(4105366,1024,994,'tank'),(4105365,1025,1006,'healer'),(4105364,1026,1005,'damage')],
    48:[(4105799,1030,1003,'tank'),(4105800,1031,1002,'healer'),(4105801,1032,1004,'damage')]}


def _contest_binding(b, env):
    # Fingerprint the canonical instance row, including the four placements, waves,
    # prompt actor and the verified-return objective. The host separately checks the file.
    import hashlib
    import json
    if (not capability_on(env) or env.get('OF_QB59_CONTEST') != '1' or env.get('OF_SCENES_NEW') != '1'
            or env.get('OF_DUTY_COMBAT') == '0' or env.get('OF_QB_BIND', '').strip().lower() == 'strict'
            or {'check=none', 'yes=ct823'}.intersection(v.strip().lower() for v in env.get(WIRE, '').split(','))
            or {'noenemies', 'seq=early', 'names=candidate'}.intersection(
                v.strip().lower() for v in env.get('OF_QB_WIRE', '').split(','))):
        return False
    try:
        row = json.dumps(b, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(',', ':')).encode()
    except (ValueError, TypeError):
        return False
    return hashlib.sha256(row).hexdigest() == 'be93caeb45275be7dd92a7242c4beca17b8980566f92695a006164a11f6c0a8d'


def _pursuit_binding(b,env):
    if (not capability_on(env) or any(env.get(k)!='1' for k in (
            'OF_QB13','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_EVENT_ENEMIES'))
            or env.get('OF_QUEST_VARS_SEED')=='off'
            or '69398' not in (x.strip() for x in env.get('OF_QUEST_TRIAL','').split(','))
            or env.get('OF_QB_BIND','').strip().lower()=='strict'
            or {'noenemies','seq=early'}.intersection(x.strip().lower() for x in env.get('OF_QB_WIRE','').split(','))):
        return False
    try:
        import math
        enemies=b['enemies']
        waves=b['scriptWaves']
        expected=[(4293092,1642,546),(4293093,1642,546),(4293095,1642,546),(4293096,1639,2064),
                  (4293099,1645,57),(4293109,1642,546),(4293110,1643,2065),(4293111,1644,2066)]
        return (b['waive'] is True and (b['questBattleId'],b['hostTerritoryId'],b['territoryTypeId'],b['cfc'],
                b['levelSync'],b['timeLimitMin'],b['promptSeq'],b['battleSeq'],b['promptScene'],b['requestKind'],b['resultSequence'])
                ==(13,153,232,311,27,30,4,4,8,10,255)
                and [(a['kind'],a['id'],a['levelRow']) for a in b['promptActors']]==[('npc',1006203,4250774)]
                and [(e['levelRow'],e['bnpcBaseId'],e['bnpcNameId']) for e in enemies]==expected
                and all(e['status']=='bound' and e['bindingLevel']=='data' and e['name'].strip() for e in enemies)
                and all(len(a['position'])==3 and all(type(x) in (int,float) and math.isfinite(x)
                        for x in (*a['position'],a['yaw'])) for a in [b['start'],*enemies])
                and [len(w) for w in waves]==[4,4]
                and _script_allies(b['scriptAllies'],[(4293097,1646,80,'tank'),(4293098,1640,122,'damage'),
                    (4293125,1641,139,'damage'),(4293126,1641,139,'damage'),(4293127,1641,139,'damage')],[1,1,2,2,2])
                and [a['param'] for a in b['scriptAllies']]==['INIT_P_POP_1_RED_LEADER','INIT_P_POP_1_RED_LNC',
                    'INIT_P_POP_2_ARC_01','INIT_P_POP_2_ARC_02','INIT_P_POP_2_ARC_03']
                and [p for wave in waves for p in wave]==[e['param'] for e in enemies]
                and len({e['param'] for e in enemies})==8)
    except (TypeError,AttributeError,KeyError,OverflowError):
        return False


def _wilred_binding(b,env):
    # The final archer's name is unresolved. Require a local opt-in even
    # when a different battle allows candidate names globally.
    if (not capability_on(env) or any(env.get(k)!='1' for k in (
            'OF_QB58','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN','OF_QUEST_ALLOW_HANDOVER'))
            or env.get('OF_QB58_NAMES')!='candidate' or env.get('OF_QUEST_VARS_SEED')=='off'
            or env.get('OF_QUEST_VARS_COMPLETE','').strip().lower()=='first'
            or '66318' not in (x.strip() for x in env.get('OF_QUEST_TRIAL','').split(','))
            or env.get('OF_QB_BIND','').strip().lower()=='strict'
            or {'noenemies','seq=early'}.intersection(x.strip().lower() for x in env.get('OF_QB_WIRE','').split(','))):
        return False
    try:
        import math
        enemies=b['enemies']
        waves=b['scriptWaves']
        roster=[(4252035,1977,2067),(4252772,1978,253),(4252773,1978,253),(4252774,1978,253),
                (4252775,1980,245),(4252776,1980,245),(4252781,1978,253),(4252782,1978,253),
                (4252783,1980,245),(4252784,1980,245),(4252785,1981,1126),(4252786,1729,2068),
                (4252787,1729,2068),(4252788,1730,2202),(4252789,1730,2202),(4252790,1979,None)]
        return (b['waive'] is True and (b['questBattleId'],b['hostTerritoryId'],b['territoryTypeId'],b['cfc'],
                b['levelSync'],b['timeLimitMin'],b['promptSeq'],b['battleSeq'],b['promptScene'],b['requestKind'],
                b['resultSequence'],b['start']['levelRow'],b['protectedAllyLevelRow'])==(58,146,306,353,31,30,3,3,13,10,255,4251826,4251863)
                and [(a['kind'],a['id'],a['levelRow']) for a in b['promptActors']]==[('npc',1006230,4253834)]
                and [(e['levelRow'],e['bnpcBaseId'],e['bnpcNameId']) for e in enemies]==roster
                and all(e['status']=='bound' and e['bindingLevel']=='data' and e['candidate']['bnpcNameId']==e['bnpcNameId']
                        for e in enemies[:-1])
                and enemies[-1]['status']=='candidate' and enemies[-1]['candidate']['bnpcNameId']==249
                and all(e['candidate']['name'].strip() for e in enemies)
                and all(len(a['position'])==3 and all(type(x) in (int,float) and math.isfinite(x)
                        for x in (*a['position'],a['yaw'])) for a in [b['start'],*enemies])
                and [len(w) for w in waves]==[6,5,5] and len({e['param'] for e in enemies})==16
                and [(i,p) for i,w in enumerate(waves,1) for p in w]==[(e['wave'],e['param']) for e in enemies]
                and _script_allies(b['scriptAllies'],[(4251863,1984,2071,'damage'),(4251864,1985,2072,'damage'),
                    (4251867,1986,2072,'damage'),(4251873,1982,2069,'tank'),(4251874,1983,2070,'healer')]))
    except (TypeError,AttributeError,KeyError,OverflowError):
        return False


def _claxio_binding(b,env):
    # The disputed THM name is local to this trial. A global candidate token
    # must not silently opt other routes into the Claxio rescue.
    if not (capability_on(env) and env.get('OF_QB57')=='1' and env.get('OF_SCENES_NEW')=='1'
            and env.get('OF_QB57_NAMES')=='candidate'
            and '66260' in (x.strip() for x in env.get('OF_QUEST_TRIAL','').split(','))
            and env.get('OF_QB_BIND','').strip().lower()!='strict'
            and not {'noenemies','seq=early'}.intersection(x.strip().lower() for x in env.get('OF_QB_WIRE','').split(','))):
        return False
    try:
        enemies=b['enemies']
        waves=b['scriptWaves']
        import math
        def placed(actor):
            return (isinstance(actor['position'],list) and len(actor['position'])==3
                    and all(type(v) in (int,float) and math.isfinite(v) for v in (*actor['position'],actor['yaw'])))
        expected=[(4255868,1582,583),(4255869,1584,69),(4255870,1584,69),(4255871,1584,69),
                  (4255896,1583,68),(4255897,1658,67),(4255898,1658,67),(4255903,1585,2063),
                  (4255904,1585,2063),(4261134,1585,2063),(4261155,1584,None)]
        return (b['waive'] is True and (b['questBattleId'],b['hostTerritoryId'],b['territoryTypeId'],b['cfc'],
                b['levelSync'],b['timeLimitMin'],b['promptSeq'],b['battleSeq'],b['promptScene'],b['requestKind'],b['resultSequence'])
                ==(57,152,303,350,26,30,3,3,4,10,255)
                and [(a['kind'],a['id'],a['levelRow']) for a in b['promptActors']]==[('npc',1002998,3853930)]
                and [(e['levelRow'],e['bnpcBaseId'],e.get('bnpcNameId')) for e in enemies]==expected
                and placed(b['start']) and all(placed(e) and e['candidate']['name'].strip() for e in enemies)
                and all(e['status']=='bound' and e['candidate']['bnpcNameId']==e['bnpcNameId'] for e in enemies[:-1])
                and enemies[-1]['status']=='candidate' and enemies[-1]['candidate']['bnpcNameId']==69
                and [len(w) for w in waves]==[3,5,2,1]
                and [p for wave in waves for p in wave]==[e['param'] for e in enemies[1:]+enemies[:1]]
                and len({e['param'] for e in enemies})==11
                and _script_allies(b['scriptAllies'],[(4255892,1586,619,'tank'),(4255894,1587,620,'healer')]))
    except (TypeError,AttributeError,KeyError,OverflowError):
        return False


def _company_binding(b,env):
    qid=b['questId']
    qb,zone,npc,site,scene,inst,cfc=COMPANY_BATTLES[qid]
    if not (capability_on(env) and all(env.get(k)=='1' for k in (
            f'OF_QB{qb}','OF_SCENES_NEW','OF_QUEST_RANGE','OF_QUEST_RANGE_FALLBACK','OF_ROOM_WARP','OF_QUEST_VARS'))
            and str(qid) in (x.strip() for x in env.get('OF_QUEST_TRIAL','').split(','))
            and (env.get('OF_QB_BIND') or '').strip().lower()!='strict'
            and not {'noenemies','seq=early'}.intersection(x.strip().lower() for x in env.get('OF_QB_WIRE','').split(','))):
        return False
    try:
        enemies=b['enemies']
        party=b['scriptAllies']
        waves=b['scriptWaves']
        return ((b['questBattleId'],b['hostTerritoryId'],b['territoryTypeId'],b['cfc'],
                 b['levelSync'],b['promptSeq'],b['battleSeq'],b['promptScene'],b['requestKind'],b['resultSequence'])
                ==(qb,zone,inst,cfc,24,2,2,scene,10,255)
                and [(a['kind'],a['id'],a['levelRow']) for a in b['promptActors']]==[('npc',npc,site)]
                and len(enemies)==len({e['levelRow'] for e in enemies})==9
                and all(e['status']=='bound' and e['bnpcNameId']>0 for e in enemies)
                and [len(w) for w in waves]==[2,2,4,1]
                and sorted(p for wave in waves for p in wave)==sorted(e['param'] for e in enemies)
                and len({e['param'] for e in enemies})==9
                and _script_allies(party,_COMPANY_ALLIES[qb]))
    except (TypeError,AttributeError,KeyError,OverflowError):
        return False


def _ifrit_allies(party):
    # Keep in sync with QuestBattlePrompt.IfritData. The four roles are ordered.
    expected=[(4098743,964,994,'tank'),(4098744,965,1007,'damage'),
              (4098745,966,1005,'damage'),(4098749,963,993,'healer')]
    return _script_allies(party,expected)


def _script_allies(party,expected,waves=None):
    import math
    if not isinstance(party,list) or len(party)!=len(expected):
        return False
    if waves is None:
        waves=[1]*len(expected)
    if len(waves)!=len(party):
        return False
    for ally,row,wave in zip(party,expected,waves):
        if not isinstance(ally,dict):
            return False
        coords=ally.get('position')
        if (not all(type(ally.get(k)) is int for k in ('levelRow','bnpcBaseId','bnpcNameId','wave'))
                or (ally['levelRow'],ally['bnpcBaseId'],ally['bnpcNameId'],ally.get('role'))!=row
                or ally['wave']!=wave or not all(isinstance(ally.get(k),str) and ally[k].strip() for k in ('name','param'))
                or not isinstance(coords,list) or len(coords)!=3):
            return False
        try:
            if not all(type(x) in (int,float) and math.isfinite(x) for x in (*coords,ally.get('yaw'))):
                return False
        except OverflowError:
            return False
    return True


def shadow_binding(b, env):
    """Only the paired 66087 trial, location and five-wave layout, with late credit."""
    if not (capability_on(env) and all(env.get(k)=='1' for k in (
            'OF_QB38','OF_SCENES_NEW','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN','OF_ROOM_WARP',
            'OF_QUEST_VARS','OF_QUEST_ALLOW_HANDOVER')) and env.get('OF_QUEST_VARS_SEED')!='off'
            and '66087' in (x.strip() for x in env.get('OF_QUEST_TRIAL','').split(','))
            and (env.get('OF_QB_BIND') or '').strip().lower()!='strict'
            and not {'noenemies','seq=early'}.intersection(x.strip().lower() for x in env.get('OF_QB_WIRE','').split(','))):
        return False
    try:
        waves=b['scriptWaves']
        enemies={e['param']:e for e in b['enemies']}
        order=[param for w in waves for param in w]
        def row(e):
            return e['levelRow'],e['bnpcBaseId'],e['bnpcNameId'],e['wave']
        return (b['requestKind']==10 and b['levelSync']==18 and b['resultSequence']==255
                and (b['questBattleId'],b['promptSeq'],b['battleSeq'],b['promptScene'],
                     b['hostTerritoryId'],b['territoryTypeId'],b['cfc'])==(38,2,3,8,141,271,336)
                and [(a['kind'],a['id'],a['levelRow']) for a in b['promptActors']]==[('eobj',2001427,3978247)]
                and [row(a) for a in b['scriptAllies']]==[
                    (4087433,888,935,1),(4087434,887,936,1),(4087459,894,970,1),(4087460,895,970,1),(4087577,889,713,5)]
                and [len(w) for w in waves]==[6,6,1,1,2] and waves[3]==['INIT_POP_1ST_BOSS']
                and waves[4]==['INIT_POP_2ND_01','INIT_POP_2ND_02'] and len(b['enemies'])==16
                and sorted(order)==sorted(enemies) and all(p.startswith('INIT_POP_') and enemies[p]['status']=='bound' for p in order)
                and [row(enemies[p]) for p in order]==[
                    (4087440,892,974,1),(4087443,892,974,1),(4087445,892,974,1),(4087449,893,973,1),(4087451,893,973,1),(4087452,893,973,1),
                    (4087493,896,972,2),(4087494,897,971,2),(4087498,892,974,2),(4087499,892,974,2),(4087502,893,973,2),(4087504,893,973,2),
                    (4087563,898,945,3),(4087437,891,949,4),(4087572,899,980,5),(4087573,900,617,5)])
    except (AttributeError,KeyError,TypeError):
        return False


def captain_binding(b, env):
    """SubWil088: exactly four scripted waves, with the captain's ally present."""
    return (capability_on(env) and env.get('OF_QB39')=='1' and env.get('OF_SCENES_NEW')=='1'
            and b.get('requestKind')==10 and b.get('levelSync')==18 and b.get('waive') is not False
            and '65872' in (x.strip() for x in env.get('OF_QUEST_TRIAL','').split(','))
            and (env.get('OF_QB_BIND') or '').strip().lower()!='strict'
            and not {'noenemies','seq=early'}.intersection(x.strip().lower() for x in env.get('OF_QB_WIRE','').split(','))
            and (b.get('questBattleId'),b.get('promptSeq'),b.get('battleSeq'),b.get('promptScene'),
                 b.get('hostTerritoryId'),b.get('territoryTypeId'),b.get('cfc'))==(39,1,1,2,140,273,337)
            and [(a.get('kind'),a.get('id')) for a in b.get('promptActors',[])]==[('npc',1003816)]
            and [(a.get('param'),a.get('levelRow'),a.get('bnpcBaseId'),a.get('bnpcNameId'),a.get('wave'))
                 for a in b.get('scriptAllies',[])]==[('INIT_P_POP_01',4093947,953,1378,1)]
            and b.get('scriptWaves')==[['INIT_POP_%02d'%n] for n in range(1,5)]
            and [(e.get('param'),e.get('levelRow'),e.get('bnpcBaseId'),e.get('bnpcNameId'),e.get('status'))
                 for e in b.get('enemies',[])]==[
                    ('INIT_POP_01',4093955,954,1381,'bound'),('INIT_POP_02',4093957,955,1380,'bound'),
                    ('INIT_POP_03',4093961,956,1277,'bound'),('INIT_POP_04',4093962,956,1277,'bound')])


def _archon_binding(b, env):
    # The host verifies the individual bindings. Do not advertise an incomplete
    # rehearsal, accept a skip-combat option, or fall back to the generic prompt.
    if (not capability_on(env) or any(env.get(key) != '1' for key in (
            'OF_QB5060', 'OF_SCENES_NEW', 'OF_QUEST_EOBJ', 'OF_QUEST_EOBJ_SPAWN', 'OF_QUEST_VARS'))
            or '70057' not in (v.strip() for v in env.get('OF_QUEST_TRIAL', '').split(','))
            or env.get('OF_DUTY_COMBAT') == '0' or env.get('OF_QB_BIND', '').strip().lower() == 'strict'
            or {'check=none', 'yes=ct823'}.intersection(v.strip().lower() for v in env.get(WIRE, '').split(','))
            or {'noenemies', 'seq=early', 'names=candidate'}.intersection(
                v.strip().lower() for v in env.get('OF_QB_WIRE', '').split(','))):
        return False
    fields = ('questId', 'questBattleId', 'hostTerritoryId', 'territoryTypeId', 'cfc', 'levelSync',
              'promptSeq', 'battleSeq', 'promptScene', 'requestKind')
    if tuple(b.get(k) for k in fields) != (70057, 5060, 140, 1049, 865, 50, 3, 3, 7, 11):
        return False
    actors, enemies = b.get('promptActors'), b.get('enemies')
    waves = [['opening'], ['a', 'b', 'c', 'd'], ['return']]
    if (not isinstance(actors, list) or len(actors) != 1 or not isinstance(actors[0], dict)
            or tuple(actors[0].get(k) for k in ('kind', 'id', 'levelRow')) != ('eobj', 2002252, 4301817)
            or b.get('scriptWaves') != waves or not isinstance(enemies, list) or len(enemies) != 6):
        return False
    return (all(isinstance(e, dict) and e.get('status') == 'bound' and e.get('bindingLevel') == 'data'
                and all(type(e.get(k)) is int and e[k] > 0 for k in ('levelRow', 'bnpcNameId', 'bnpcBaseId'))
                and isinstance(e.get('param'), str) for e in enemies)
            and {e['param'] for e in enemies} == {p for wave in waves for p in wave})


def archon_prompt_ready(flow, s, run):
    active = flow.mirror.active.get(70057) or {}
    flags = active.get('vars') or []
    return (quest_served(70057) and flow.mirror.level >= 49 and active.get('seq') == 3
            and 70057 not in flow.mirror.completed and bool(flags) and not (flags[0] & 15)
            and s.ctx.get('sceneMode') == 'archon-prompt' and flow.table.territory == 140
            and (s.ctx.get('eobj'), s.ctx.get('eobjInstance')) == (2002252, 4301817)
            and (run.q, run.cur, run.npc or 0, run.it.get('sequence')) == (70057, 7, 0, 3))


def battle_entry_served(b, env=None):
    """Enemy gate of one instance-bindings.json battle entry, the same rule as QuestBattleInstanceHost.Enter: every enemy bound (status bound
    and a BNpcName id; with OF_QB_BIND=strict a data-level row (bindingLevel data, nameplate check OPEN) does not count), or names=candidate in OF_QB_WIRE and every enemy has a candidate id and name. Only the gated cookie trial can serve a closed binding.
    `noenemies` is a measurement token and does not make a quest playable."""
    env = os.environ if env is None else env
    if b is None or (b.get('waive') is False and not cookie_binding(b, env)):
        return False
    if b.get('questId') == 70057 or b.get('questBattleId') == 5060:
        return _archon_binding(b, env)
    if b.get('questId') == 66347 or b.get('questBattleId') == 59:
        return _contest_binding(b, env)
    if b.get('questId')==69398:
        return _pursuit_binding(b,env)
    if b.get('questId')==66318:
        return _wilred_binding(b,env)
    if b.get('questId')==66260:
        return _claxio_binding(b,env)
    if b.get('questId') in COMPANY_BATTLES:
        return _company_binding(b,env)
    if b.get('questId')==65879:
        if not (capability_on(env) and all(env.get(k)=='1' for k in (
                'OF_QB45','OF_SCENES_NEW','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN','OF_ROOM_WARP','OF_QUEST_VARS'))
                and '65879' in (x.strip() for x in env.get('OF_QUEST_TRIAL','').split(','))
                and env.get('OF_DUTY_COMBAT')!='0' and (env.get('OF_QB_BIND') or '').strip().lower()!='strict'
                and not {'noenemies','seq=early'}.intersection(x.strip().lower() for x in env.get('OF_QB_WIRE','').split(','))):
            return False
        enemies=b.get('enemies') or []
        return ((b.get('questBattleId'),b.get('hostTerritoryId'),b.get('territoryTypeId'),b.get('cfc'),
                 b.get('levelSync'),b.get('promptSeq'),b.get('battleSeq'),b.get('promptScene'),b.get('requestKind'))
                ==(45,145,275,339,24,2,2,8,10)
                and [(a.get('kind'),a.get('id'),a.get('levelRow')) for a in b.get('promptActors',[])]==[('eobj',2001592,4092602)]
                and _ifrit_allies(b.get('scriptAllies'))
                and b.get('resultSequence')==3 and len(enemies)==len({e.get('levelRow') for e in enemies})==22
                and all(e.get('status')=='bound' and (e.get('bnpcNameId') or 0)>0 for e in enemies))
    if b.get('questId')==66087:
        return shadow_binding(b, env)
    if b.get('questId')==65872:
        return captain_binding(b, env)
    en = b.get('enemies') or []
    if not en:
        return False
    strict = (env.get('OF_QB_BIND') or '').strip().lower() == 'strict'     # E28 build-2: data-level bound rows count as unbound
    if all(e.get('status') == 'bound' and int(e.get('bnpcNameId') or 0) > 0 and not (strict and e.get('bindingLevel') == 'data') for e in en):
        return True
    wire = {t.strip().lower() for t in (env.get('OF_QB_WIRE') or '').split(',') if t.strip()}
    return 'names=candidate' in wire and all(int((e.get('candidate') or {}).get('bnpcNameId') or 0) > 0 and (e.get('candidate') or {}).get('name')
                                             for e in en)


def quest_served(qid, env=None):
    """Per quest: capability_on() and the quest's instance battle passes battle_entry_served()."""
    if not capability_on(env):
        return False
    try:
        import station_flow as stn
    except ImportError:   # pragma: no cover
        return False
    return battle_entry_served(stn.instance_quests().get(int(qid or 0)), env)


def served_quests(env=None):
    """Sorted quest ids of quest_served() (parity checks against the rules host)."""
    if not capability_on(env):
        return []
    import station_flow as stn
    return sorted(q for q, b in stn.instance_quests().items() if battle_entry_served(b, env))


# ---------------------------------------------------------------- packets
def decode(p):
    """CT 119 payload -> (cmd, p1, p2, p3, p4, p5) or None (MEASURED-live layout L2)."""
    if len(p) < 0x18:
        return None
    cmd = struct.unpack_from('<H', p, 0)[0]
    return (cmd,) + struct.unpack_from('<5I', p, 4)


def reply_packet(slot, kind, qb, flag, p2=0, token='acs925'):
    """(name, opcode or None, payload) of the reply (spec 2.2). acs925 = ActorControlSelf category 925 {slot, kind, qb, flag, p2, 0};
    ac921 = ActorControl 921 category 925 {slot, kind, qb, flag}; ipcNNN = {u32 slot, u32 kind, u8 count, 3 pad, u32 params[count]} padded to 32."""
    m = 0xFFFFFFFF
    if token == 'ac921':
        import e3_exp as e3
        return ('ActorControl', None, e3.p_actor_control(ACS_CATEGORY, slot & m, kind & m, qb & m, flag & m))
    if token in IPC_OPCODE:
        params = [qb, flag] + ([p2] if kind == 11 else [])
        b = struct.pack('<IIB3x', slot & m, kind & m, len(params)) + b''.join(struct.pack('<I', x & m) for x in params)
        return ('QbPromptReply%d' % IPC_OPCODE[token], IPC_OPCODE[token], b + bytes(32 - len(b)))
    import duty_director as ddr
    return ('ActorControlSelf', None, ddr.p_acs(ACS_CATEGORY, slot, kind, qb, flag, p2, 0))


# ---------------------------------------------------------------- helpers
def _log(b, text):
    try:
        b.L('QB PROMPT ' + text)
    except Exception:   # noqa: BLE001  a log line never stops the event path
        pass


def _tk(b):
    t = tokens()
    if t['_unknown'] and b.__dict__.get('qbp_warned') != t['_unknown']:
        b.qbp_warned = t['_unknown']
        _log(b, 'unknown %s words ignored: %s' % (WIRE, ','.join(t['_unknown'])))
    return t


def _arm(b, delay):
    if not TIMERS:
        return
    tm = threading.Timer(max(0.0, delay) + 0.05, _timer, args=(b,))
    tm.daemon = True
    tm.start()


def _timer(b):
    try:
        with b.lock:
            tick(b)
    except Exception as e:   # noqa: BLE001
        _log(b, 'timer error %r (ignored)' % (e,))


def _run_scene(s):
    """(run, scene dict) of a SceneRun session waiting on its current scene, else (None, None)."""
    run = s.ctx.get('run')
    if run is None or getattr(run, 'done', True) or run.cur is None:
        return None, None
    return run, run.by_scene.get(run.cur) or {}


def is_prompt_scene(s, qb=None):
    run, sd = _run_scene(s)
    if run is None or sd.get('role') != 'quest-battle-prompt':
        return False
    return qb is None or (sd.get('startsQuestBattle') or {}).get('questBattleId') == qb


def find_prompt(flow, qb):
    """(session, how): the open session whose SceneRun's CURRENT scene is the prompt of battle `qb` ('scene'); else the newest open Quest
    session whose quest has any interaction with that battle ('quest'); else (None, None)."""
    if flow is None:
        return None, None
    for s in flow.open.values():
        if is_prompt_scene(s, qb):
            return s, 'scene'
    docs = getattr(flow, 'scene_docs', None)
    for s in reversed(list(flow.open.values())):
        if s.kind != 'Quest' or docs is None:
            continue
        doc = docs.get(s.handler) if hasattr(docs, 'get') else None
        if doc and any((sc.get('startsQuestBattle') or {}).get('questBattleId') == qb for it in doc.get('interactions', []) for sc in it.get('scenes', [])):
            return s, 'quest'
    return None, None


def _alive(b, s):
    flow = getattr(b, 'evflow', None)
    run = s.ctx.get('run')
    return flow is not None and flow.open.get(s.handler) is s and run is not None and not run.done


# ---------------------------------------------------------------- client trigger
def on_client_trigger(b, p):
    """bridge_front on_client_ipc, CT block, before _travel_trigger. True only for CT 9003 kind 10/11 while the switch is on."""
    if not on():
        return False
    d = decode(p)
    if d is None:
        return False
    cmd, slot, kind, qb, p4, p5 = d
    if cmd == CT_823:
        with b.lock:
            _on_ct823(b, slot, kind, qb, p4)
        return False
    if cmd != CMD:
        return False
    if kind not in KINDS:
        _log(b, 'CT 9003 slot %d kind %d qb %d p4 %d: not a quest-battle request (retainer bell / Mogpendium / other caller), logged only' % (slot, kind, qb, p4))
        return False
    with b.lock:
        t = _tk(b)
        flow = getattr(b, 'evflow', None)
        _drop_reopened(b)
        s, how = find_prompt(flow, qb)
        if s is None:
            _log(b, 'CT 9003 slot %d kind %d qb %d p4 %d -> no open prompt session: no reply (logged only)' % (slot, kind, qb, p4))
            return True
        run, sd = _run_scene(s)
        if how != 'scene':
            _log(b, 'CT 9003 slot %d kind %d qb %d p4 %d -> session %#x matched by quest only (current scene %s is not the prompt): unlock, no reply'
                 % (slot, kind, qb, p4, s.handler, run.cur if run else None))
            unlock(b, s, 'CT 9003 without a prompt scene')
            return True
        if s.handler == 70058 and (s.ctx.get('sceneMode') != 'finale-prompt' or t['check'] == 'none'
                or (kind, qb, run.cur, run.npc, s.ctx.get('finaleInstance'), flow.table.territory) !=
                   (11, 5061, 24, 1039201, 9164247, 1053)
                or (flow.mirror.active.get(70058) or {}).get('seq') != 6 or not quest_served(70058)):
            unlock(b, s, 'incorrect finale prompt or inactive stage')
            return True
        if s.handler == 70057 and ((kind, qb) != (11, 5060) or t['check'] == 'none'
                                   or not archon_prompt_ready(flow, s, run)):
            unlock(b, s, 'incorrect Archon prompt or inactive stage')
            return True
        if s.handler == 66347:
            if (s.ctx.get('sceneMode') != 'contest' or t['check'] == 'none' or not quest_served(s.handler)
                    or (kind, qb, run.cur, run.npc, s.ctx.get('promptInstance'), flow.table.territory) !=
                    (10, 59, 2, 1006265, 4259892, 135)
                    or (flow.mirror.active.get(s.handler) or {}).get('seq') != 1):
                unlock(b, s, 'incorrect contest prompt or inactive stage')
                return True
        if s.ctx.get('sceneMode')=='pursuit':
            if ((kind,qb,run.cur,run.npc,s.ctx.get('promptInstance'),flow.table.territory)!=(10,13,8,1006203,4250774,153)
                    or t['check']=='none' or (flow.mirror.active.get(69398) or {}).get('seq')!=4):
                unlock(b,s,'wrong pursuit prompt')
                return True
        if s.ctx.get('sceneMode')=='wilred':
            if ((kind,qb,run.cur,run.npc,s.ctx.get('promptInstance'),flow.table.territory)!=(10,58,13,1006230,4253834,146)
                    or t['check']=='none' or (flow.mirror.active.get(66318) or {}).get('seq')!=3):
                unlock(b,s,'wrong Wilred prompt')
                return True
        if s.ctx.get('sceneMode')=='claxio':
            if ((kind,qb,run.cur,run.npc,s.ctx.get('promptInstance'),flow.table.territory)!=(10,57,4,1002998,3853930,152)
                    or t['check']=='none' or (flow.mirror.active.get(66260) or {}).get('seq')!=3):
                unlock(b,s,'wrong Claxio rescue prompt')
                return True
        if s.ctx.get('sceneMode')=='company-rescue':
            battle,zone,npc,site,scene,_,_=COMPANY_BATTLES[run.q]
            active=flow.mirror.active.get(run.q) or {}
            if (kind!=10 or qb!=battle or run.cur!=scene or t['check']=='none' or active.get('seq')!=2
                    or active['vars'][1]>>4!=1 or flow.table.territory!=zone or run.npc!=npc
                    or s.ctx.get('promptInstance')!=site):
                unlock(b,s,'wrong company rescue prompt or inactive crash site')
                return True
        if s.ctx.get('sceneMode')=='ifrit-qb45' and (kind!=10 or qb!=45 or run.cur!=8 or t['check']=='none'):
            unlock(b, s, 'wrong Ifrit ambush prompt or missing check')
            return True
        if s.ctx.get('sceneMode')=='uldah-qb44' and (kind!=10 or qb!=44 or run.cur!=10):
            unlock(b, s, 'wrong Copperbell prompt')
            return True
        if s.ctx.get('sceneMode')=='uldah-qb38' and (kind!=10 or qb!=38 or run.cur!=8):
            unlock(b, s, 'wrong shadow prompt')
            return True
        st = s.ctx.get('qbPrompt')
        if st is not None and st.get('slot') == slot and st.get('phase') in ('checking', 'replied'):
            _log(b, 'CT 9003 slot %d again for session %#x (phase %s): at most one reply per slot, ignored' % (slot, s.handler, st['phase']))
            return True
        want = sd.get('requestKind')
        st = dict(slot=slot, kind=kind, qb=qb, p4=p4, phase='checking', t0=CLOCK(), reason=None, scene=run.cur, ctx=None)
        s.ctx['qbPrompt'] = st
        _log(b, 'CT 9003 slot %d kind %d qb %d p4 %d -> session %#x scene %d%s' % (slot, kind, qb, p4, s.handler, run.cur,
             '' if want in (None, kind) else ' (scene map requestKind %s differs: the client value is echoed)' % want))
        if t['check'] == 'none':
            decide(b, s, True, 'check=none')
            return True
        _ctx[0] += 1
        st['ctx'] = _ctx[0]
        # the same fields as the battle-enter the run sends after Yes (scene_flow.SceneRun.on_return + station_flow.rewrite_rules)
        msg = dict(type='quest-op', ctx=st['ctx'], op='battle-check', questId=run.q, questBattleId=qb, seq=run.it.get('sequence'), npc=run.npc or 0,
                   eobj=s.ctx.get('eobj') or 0, instance=s.ctx.get('finaleInstance') or s.ctx.get('eobjInstance') or 0, kind=kind)
        if s.ctx.get('sceneMode') in ('limsa-qb24', 'limsa-qb29', 'limsa-qb36', 'uldah-qb18', 'uldah-qb39', 'uldah-qb44'):
            msg['instance'] = s.ctx['promptInstance']
        if s.ctx.get('sceneMode') in ('company-rescue','claxio','pursuit','wilred','contest'):
            msg.update(instance=s.ctx['promptInstance'],scene=run.cur)
        if s.handler in (70057, 70058):
            msg['scene'] = run.cur
        if s.ctx.get('sceneMode')=='ifrit-qb45':
            msg['scene']=8
        b.__dict__.setdefault('qbp_pending', {})[st['ctx']] = s
        if getattr(b, 'link', None) is not None:
            b.link.send(**msg)
        _arm(b, RULES_WAIT_S)
        return True


def _on_ct823(b, p1, p2, p3, p4):
    flow = getattr(b, 'evflow', None)
    s = next((x for x in (flow.open.values() if flow else ()) if (x.ctx.get('qbPrompt') or {}).get('phase') == 'replied'), None)
    _log(b, 'CT 823 p1 %d p2 %d p3 %d p4 %d (session %s; OPEN meaning, spec S11/S12)' % (p1, p2, p3, p4, '%#x' % s.handler if s else 'none'))
    if s is None or tokens()['yes'] != 'ct823' or not p1:
        return
    st = s.ctx['qbPrompt']
    if st.get('ct823_at') is None:
        st['ct823_at'] = CLOCK()
        _arm(b, YES_CT823_S)


# ---------------------------------------------------------------- rules
def on_rules(b, m):
    """bridge_front r_quest_result, before event_flow. True = consumed (only a battle-check answer while on)."""
    if not on() or m.get('type') != 'quest-result':
        return False
    if m.get('op') == 'battle-check':      # the caller (bridge on_rules dispatch) already holds b.lock (a plain Lock: never taken again here)
        pending = b.__dict__.get('qbp_pending') or {}
        ctx = m.get('ctx')
        s = pending.get(ctx) if type(ctx) is int else None
        if s is None:
            _log(b, 'battle-check answer ctx %s matches no prompt (late or duplicate): dropped' % m.get('ctx'))
            return True
        st = s.ctx.get('qbPrompt') or {}
        if st.get('ctx') != ctx:
            pending.pop(ctx, None)
            _log(b, 'battle-check answer for a superseded prompt ignored')
            return True
        # A malformed answer must not consume the outstanding request. Older isolated
        # adapters omit questId. The stele, contest and Archon require the host to echo it.
        if (type(m.get('accepted')) is not bool or
                (s.handler in (70057, 70058) and any(m.get(k) for k in ('entry','updated','cleared','completeFlag','reward'))) or
                (('questId' in m or s.handler in (66079, 66347, 70057, 70058)) and
                 (type(m.get('questId')) is not int or m['questId'] != s.handler))):
            _log(b, 'battle-check answer does not match the pending quest')
            return True
        pending.pop(ctx)
        decide(b, s, m['accepted'], m.get('reason'))
        return True
    if m.get('op') == 'battle-enter' and not m.get('accepted'):
        flow = getattr(b, 'evflow', None)
        s = next((x for x in (flow.open.values() if flow else ()) if x.pending_ctx == m.get('ctx') and x.ctx.get('qbPrompt')), None)
        if s is not None:
            b.qbp_after = (s.handler, m.get('reason'))
    return False


def after_rules(b, m):
    """After event_flow handled a refused battle-enter of a prompt session (EventFinish result 0 already out): one SystemLogMessage line."""
    if not on():
        return
    got = b.__dict__.pop('qbp_after', None)
    if got is None:
        return
    try:
        import event_flow as evf
        row = evf.unsupported_quest_log_row()
        if row > 0:
            op, payload = evf.ip.system_log_message(row, [], handler_id=0)
            b.c.ipc('SystemLogMessage', payload, opcode=op)
        _log(b, 'Yes refused by the rules (%s): event finished with result 0, SystemLogMessage row %d' % (got[1], row))
    except Exception as e:   # noqa: BLE001
        _log(b, 'refusal line failed %r (ignored)' % (e,))


def decide(b, s, accepted, reason):
    """The battle-check answer (or check=none / rules-timeout): reply, or apply the refuse= policy."""
    st = s.ctx.get('qbPrompt')
    if st is None or st.get('phase') != 'checking':
        return
    st['reason'] = reason
    st['accepted'] = bool(accepted)
    _log(b, 'check -> %s%s' % ('accepted' if accepted else 'refused', '' if not reason else ' (%s)' % reason))
    if not _alive(b, s):
        st['phase'] = 'gone'
        _log(b, 'session %#x is no longer open: no reply' % s.handler)
        return
    t = _tk(b)
    if accepted or t['refuse'] == 'dialog':
        _reply(b, s, 0 if t['dialog'] == '0' else 1)
    elif t['refuse'] == 'ff':
        _reply(b, s, FLAG_FF)
    else:
        unlock(b, s, 'refuse=finish (%s)' % reason)


def _reply(b, s, flag):
    st = s.ctx['qbPrompt']
    t = _tk(b)
    name, opcode, payload = reply_packet(st['slot'], st['kind'], st['qb'], flag, 0, t['reply'])
    b.c.ipc(name, payload, opcode=opcode)
    st.update(phase='replied', flag=flag, t_reply=CLOCK())
    _log(b, 'reply %s %s (slot %d kind %d qb %d flag %#x; INFERRED carrier, OF_QB_PROMPT_WIRE reply=)' % (t['reply'], payload.hex(), st['slot'], st['kind'],
         st['qb'], flag))
    _arm(b, PROMPT_HARD_LIMIT_S)


# ---------------------------------------------------------------- unlock (spec 2.3)
def unlock(b, s, why):
    """Close a prompt session the client may still hold: EventFinish (unless unlock=recipe), then the live3 L5 recipe when no EventReturn
    arrives within UNLOCK_CHECK_S."""
    import event_flow as evf
    import event_packets as ep
    t = _tk(b)
    flow = getattr(b, 'evflow', None)
    st = s.ctx.get('qbPrompt')
    if st is not None:
        st['phase'] = 'unlocking'
    ent = dict(handler=s.handler, target=s.target & 0xFFFFFFFF, ev_type=s.ev_type, arg=s.arg, t=CLOCK(), returned=False, why=why)
    run = s.ctx.get('run')
    if t['unlock'] == 'recipe':
        if run is not None:
            run.done = True
        if flow is not None and flow.open.get(s.handler) is s:
            flow.open.pop(s.handler, None)
        _log(b, 'unlock step 2 now (unlock=recipe): %s' % why)
        b.__dict__.setdefault('qbp_unlock', []).append(ent)
        _recipe(b, ent)
        return
    step = evf.Step()
    if flow is not None and flow.open.get(s.handler) is s:
        flow._finish(s, step, result=0)
    else:
        step.packets.append(evf.pk('EventFinish', ep.event_finish(s.handler, s.ev_type, 0, s.arg)))
        step.finished.append(s.handler)
    ent['phase'] = 'finish'
    b.__dict__.setdefault('qbp_unlock', []).append(ent)
    _log(b, 'unlock step 1 EventFinish handler %#x (%s); recipe in %.1f s without an EventReturn' % (s.handler, why, UNLOCK_CHECK_S))
    if hasattr(b, '_events_apply'):
        b._events_apply(step)
    _arm(b, UNLOCK_CHECK_S)


def _recipe(b, ent):
    """MEASURED-live L5 (F59742-F59753): EventStart (target low dword, type byte 0) + EventPlay scene 1 flags 0; the client answers status 0x39
    and EventFinish + Conditions 792 byte0 0 follow."""
    import event_packets as ep
    o1, p1 = ep.event_start(ent['target'], ent['handler'], ent['ev_type'], 0, ent['arg'])
    o2, p2 = ep.event_play(ent['target'], ent['handler'], RECIPE_SCENE, (), 0)
    b.c.ipc('EventStart', p1, opcode=o1)
    b.c.ipc('EventPlay', p2, opcode=o2)
    ent.update(phase='recipe', t=CLOCK(), returned=False)
    _log(b, 'unlock step 2 recipe EventStart + EventPlay scene %d handler %#x (MEASURED-live L5)' % (RECIPE_SCENE, ent['handler']))
    _arm(b, UNLOCK_CHECK_S)


def _recipe_finish(b, ent, why):
    import event_packets as ep
    o, p = ep.event_finish(ent['handler'], ent['ev_type'], 0, ent['arg'])
    b.c.ipc('EventFinish', p, opcode=o)
    if hasattr(b, '_conditions_release'):
        b._conditions_release('quest-battle prompt unlock', byte0=0)
    ent['phase'] = 'done'
    _log(b, 'unlock step 3 EventFinish + Conditions handler %#x (%s)' % (ent['handler'], why))


def _drop_reopened(b):
    # An unlock never has its own live EventFlow session. A new session owns
    # the handler, even if its scene and slot match the previous interaction.
    pending = b.__dict__.get('qbp_unlock')
    flow = getattr(b, 'evflow', None)
    if pending and flow is not None and tokens()['retry'] == 'guard':
        pending[:] = [e for e in pending if e['handler'] not in flow.open]


def tap(b, op, p):
    """Every client packet (bridge on_client_ipc, before _events_client): an EventReturn for a handler being unlocked."""
    if not on() or not b.__dict__.get('qbp_unlock'):
        return
    try:
        import event_packets as ep
        d = ep.decode_client(op, p)
    except Exception:   # noqa: BLE001
        return
    if not d or d.get('kind') not in ('return', 'return_ext'):
        return
    with b.lock:
        _drop_reopened(b)
        for ent in b.qbp_unlock:
            if ent['handler'] != d['handler'] or ent.get('phase') in ('done', None):
                continue
            _log(b, 'return scene %d status %#x params %s for handler %#x during unlock (%s)' % (d['scene'], d.get('status', 0), d.get('params'),
                 ent['handler'], ent['phase']))
            if ent['phase'] == 'finish':
                ent['phase'] = 'done'
            elif ent['phase'] == 'recipe':
                _recipe_finish(b, ent, 'client return')
        b.qbp_unlock = [e for e in b.qbp_unlock if e.get('phase') != 'done']


def before_zone(b, why):
    """bridge_front.zone_change (top, under the lock): an open prompt session is unlocked before the client leaves the zone."""
    if not on():
        return
    flow = getattr(b, 'evflow', None)
    if flow is None:
        return
    _drop_reopened(b)
    for s in list(flow.open.values()):
        if s.ctx.get('qbPrompt') is not None or is_prompt_scene(s):
            _log(b, 'closed before zone change (%s): session %#x' % (why, s.handler))
            unlock(b, s, 'zone change: %s' % why)


def tick(b, now=None):
    """Timers (under the bridge lock): rules wait, yes=ct823, hard limit, unlock steps."""
    if not on():
        return
    now = CLOCK() if now is None else now
    flow = getattr(b, 'evflow', None)
    _drop_reopened(b)
    for ctx, s in list((b.__dict__.get('qbp_pending') or {}).items()):
        st = s.ctx.get('qbPrompt') or {}
        if st.get('ctx') != ctx:
            b.qbp_pending.pop(ctx, None)
            continue
        if now - st.get('t0', now) >= RULES_WAIT_S:
            b.qbp_pending.pop(ctx, None)
            _log(b, 'battle-check ctx %s: no rules answer in %.1f s' % (ctx, RULES_WAIT_S))
            decide(b, s, False, 'rules-timeout')
    for s in list(flow.open.values()) if flow is not None else ():
        st = s.ctx.get('qbPrompt')
        if not st or st.get('phase') != 'replied':
            continue
        if st.get('ct823_at') is not None and not st.get('ct823_done') and now - st['ct823_at'] >= YES_CT823_S and is_prompt_scene(s, st['qb']) \
                and s.waiting == 'return':
            st['ct823_done'] = True
            _log(b, 'yes=ct823: no EventReturn %.1f s after CT 823: counted as Yes (INFERRED)' % YES_CT823_S)
            b._events_apply(flow.on_scene_return(s.handler, st['scene'], 0, [1, 0, 0]))
            continue
        if now - st.get('t_reply', now) >= PROMPT_HARD_LIMIT_S:
            _log(b, 'no return %.0f s after the reply (OPEN timeout policy)' % PROMPT_HARD_LIMIT_S)
            unlock(b, s, 'hard limit')
    for ent in list(b.__dict__.get('qbp_unlock') or ()):
        if now - ent['t'] < UNLOCK_CHECK_S:
            continue
        if getattr(b, 'zoning', False) or not getattr(b, 'in_world', True):
            _arm(b, UNLOCK_CHECK_S)        # the recipe needs the new zone first
            continue
        if ent['phase'] == 'finish':
            _recipe(b, ent)
        elif ent['phase'] == 'recipe':
            _recipe_finish(b, ent, 'no return in %.1f s' % UNLOCK_CHECK_S)
    if b.__dict__.get('qbp_unlock'):
        b.qbp_unlock = [e for e in b.qbp_unlock if e.get('phase') != 'done']


def describe(env=None):
    t = tokens(env)
    return 'qb prompt on (%s=1): reply %s dialog %s refuse %s unlock %s yes %s check %s; capability quest-battle %s; served quests %s; INFERRED carrier, never run live' % (
        SWITCH, t['reply'], t['dialog'], t['refuse'], t['unlock'], t['yes'], t['check'], 'served' if capability_on(env) else 'not served (needs OF_QUEST_BATTLE=instance + OF_DUTY=1)',
        served_quests(env))
