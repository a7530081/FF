"""E28 lane kit-SAM builder. Reads ONLY data/jobs/generated/sam/{actions,traits}.json (local TC 7.3 sheet export) and the DRG kit
(for the autoRotation thresholds) and writes data/jobs/e28-kits/SAM/*.
Usage: python -I -B -X utf8 build_sam_kit.py <repo root> <out dir>   (out dir = .../data/jobs/e28-kits/SAM)"""
import json, sys, os
root, out = sys.argv[1], sys.argv[2]
RESULT = json.load(open(sys.argv[3], encoding='utf8')) if len(sys.argv) > 3 else None   # optional: the checker's result.json -> oracle openers
G = json.load(open(os.path.join(root, 'data/jobs/generated/sam/actions.json'), encoding='utf8'))
T = json.load(open(os.path.join(root, 'data/jobs/generated/sam/traits.json'), encoding='utf8'))
ROW = {a['id']: a for a in G['actions']}
VER = G['sourceClientVersion']


def brackets(aid):
    return ROW[aid]['parsed']['levelBrackets'] if ROW[aid].get('parsed') else []


def table(aid, key):
    t = {}
    for b in brackets(aid):
        v = b.get('values', {}).get(key)
        if v is not None:
            t[b['fromLevel']] = v['value'] if isinstance(v, dict) else v
    return t


def at(t, lvl):
    r = None
    for k in sorted(t):
        if k <= lvl:
            r = t[k]
    return r


ABIL = []
BIND = []
ALLKEYS = ['potency', 'comboPotency', 'dotPotency', 'positionalPotency', 'comboPositionalPotency']


def ab(name, action, cat='active', tags=(), replaces=(), _bind=None, **gp):
    row = ROW[action]
    s = row['sheet']
    lvl = max(1, s['unlockLevel'])
    g = {'element': 'physical'}
    g.update(gp)
    want = ALLKEYS if _bind is None else _bind
    bind = {}
    for gk, genk in (('potency', 'potency'), ('comboPotency', 'comboPotency'), ('dotPotency', 'dotPotency'),
                     ('positionalPotency', 'positionalPotency.rear'), ('positionalPotency', 'positionalPotency.flank'),
                     ('comboPositionalPotency', 'comboPositionalPotency.rear'), ('comboPositionalPotency', 'comboPositionalPotency.flank')):
        t = table(action, genk)
        if t and gk not in bind and gk in want:
            bind[gk] = genk
            g[gk] = at(t, lvl)
    if g.get('ogcd') and 'cooldownSeconds' not in g:
        g['cooldownSeconds'] = s['recastSeconds']
    if 'castSeconds' not in g:
        g['castSeconds'] = s['castSeconds'] or 0.0
    d = {'id': name, 'name': row['name'], 'sourceActionIds': [action], 'sourceUnlockLevel': s['unlockLevel'],
         'iconId': (s.get('icon') or {}).get('id', 0), 'minPermanentLevel': lvl, 'category': cat, 'jobIds': ['SAM'],
         'familyId': 'samurai.' + name.split('.')[1], 'tags': ['physical', 'melee'] + list(tags), 'gameplay': g}
    if replaces:
        d['replaces'] = list(replaces)
    ABIL.append(d)
    if bind:
        BIND.append({'abilityId': name, 'actionId': action, 'keys': bind})


def st(sid, name, seconds, **kw):
    d = {'id': sid, 'name': name, 'seconds': seconds}
    d.update(kw)
    return d


FUGETSU = st('sam.fugetsu', '風月', 40, damageDealtByLevel={'1': 1.10, '78': 1.13})
FUKA = st('sam.fuka', '風花', 40, hasteByLevel={'1': 0.90, '78': 0.87})
MEIKYO = st('sam.meikyo', '明鏡止水', 20, stacks=3, consumedBy='weaponskill', comboBypass=1)
TENDO = st('sam.tendo', '天道', 30, fromLevel=100)
OGI = st('sam.ogi_ready', '奧義斬浪預備', 30, fromLevel=90)
ZANSHIN = st('sam.zanshin_ready', '殘心預備', 30, fromLevel=96)
KAESHI_NAMIKIRI = st('sam.kaeshi_namikiri_ready', '回返斬浪預備', 30, fromLevel=90, laneMarker=True)   # no local Status row: lane-internal marker
TS_GOKEN = st('sam.tsubame_goken', '燕回返預備', 30, fromLevel=74)
TS_SETSU = st('sam.tsubame_setsugekka', '燕回返預備', 30, fromLevel=74)
TS_TGOKEN = st('sam.tsubame_tendo_goken', '燕回返預備', 30, fromLevel=100)
TS_TSETSU = st('sam.tsubame_tendo_setsugekka', '燕回返預備', 30, fromLevel=100)
ENPI = st('sam.enhanced_enpi', '燕飛效果提高', 15)
HIGAN = st('sam.higanbana', '彼岸花', 60, target='target', dotPotency=45)
MED = st('sam.meditate', '默想', 15, meditate={'kenki': 10, 'stacks': 1, 'stackFromLevel': 80})
THIRD = st('sam.third_eye', '心眼', 4)
TENGEN = st('sam.tengentsu', '天眼通', 4)

# ---- GCD weaponskills ----
ab('sam.hakaze', 7477, tags=['combo'], rangeMeters=3, filler=True, weaponskill=True, samGaugeByLevel={'kenki': {'62': 5}})
ab('sam.jinpu', 7478, tags=['combo'], rangeMeters=3, weaponskill=True, comboAfter=['sam.hakaze', 'sam.gyofu'],
   comboApplyStatus=FUGETSU, samComboGaugeByLevel={'kenki': {'62': 5}})
ab('sam.shifu', 7479, tags=['combo'], rangeMeters=3, weaponskill=True, comboAfter=['sam.hakaze', 'sam.gyofu'],
   comboApplyStatus=FUKA, samComboGaugeByLevel={'kenki': {'62': 5}})
ab('sam.enpi', 7486, rangeMeters=20, weaponskill=True, preservesCombo=True, consumesStatus='sam.enhanced_enpi',
   samStatusPotency={'status': 'sam.enhanced_enpi', 'potencyByLevel': {'56': 260, '94': 270}},
   samGaugeByLevel={'kenki': {'52': 5, '62': 10}})
ab('sam.fuga', 7483, tags=['aoe'], weaponskill=True, areaCenteredOnCaster=True, radiusMeters=8, rangeMeters=8,
   samGaugeByLevel={'kenki': {'62': 5}})
ab('sam.gekko', 7481, tags=['combo'], rangeMeters=3, weaponskill=True, comboAfter=['sam.jinpu'], positional='rear',
   comboGaugeGain={'getsu': 1}, samComboGaugeByLevel={'kenki': {'52': 5, '62': 10}}, meikyoApplyStatus=dict(FUGETSU))
ab('sam.mangetsu', 7484, tags=['combo', 'aoe'], weaponskill=True, areaCenteredOnCaster=True, radiusMeters=5, rangeMeters=5,
   comboAfter=['sam.fuga', 'sam.fuko'], comboApplyStatus=FUGETSU, comboGaugeGain={'getsu': 1},
   samComboGaugeByLevel={'kenki': {'52': 5, '62': 10}}, _bind=['potency', 'comboPotency'])
ab('sam.kasha', 7482, tags=['combo'], rangeMeters=3, weaponskill=True, comboAfter=['sam.shifu'], positional='flank',
   comboGaugeGain={'ka': 1}, samComboGaugeByLevel={'kenki': {'52': 5, '62': 10}}, meikyoApplyStatus=dict(FUKA))
ab('sam.oka', 7485, tags=['combo', 'aoe'], weaponskill=True, areaCenteredOnCaster=True, radiusMeters=5, rangeMeters=5,
   comboAfter=['sam.fuga', 'sam.fuko'], comboApplyStatus=FUKA, comboGaugeGain={'ka': 1},
   samComboGaugeByLevel={'kenki': {'52': 5, '62': 10}}, _bind=['potency', 'comboPotency'])
ab('sam.yukikaze', 7480, tags=['combo'], rangeMeters=3, weaponskill=True, comboAfter=['sam.hakaze', 'sam.gyofu'],
   comboGaugeGain={'setsu': 1}, samComboGaugeByLevel={'kenki': {'52': 10, '62': 15}})
ab('sam.fuko', 25780, cat='evolution', replaces=['sam.fuga'], tags=['aoe'], weaponskill=True, areaCenteredOnCaster=True,
   radiusMeters=5, rangeMeters=5, samGaugeByLevel={'kenki': {'86': 10}})
ab('sam.gyofu', 36963, cat='evolution', replaces=['sam.hakaze'], tags=['combo'], rangeMeters=3, weaponskill=True, filler=True,
   samGaugeByLevel={'kenki': {'92': 5}})
# ---- iaijutsu family ----
ab('sam.iaijutsu', 7867, _bind=[], morph=['sam.higanbana', 'sam.tenka_goken', 'sam.midare_setsugekka', 'sam.tendo_goken', 'sam.tendo_setsugekka'])
ab('sam.tsubame_gaeshi', 16483, _bind=[], morph=['sam.kaeshi_goken', 'sam.kaeshi_setsugekka', 'sam.tendo_kaeshi_goken', 'sam.tendo_kaeshi_setsugekka'])
CAST = {'1': 1.8, '74': 1.3}
MEDSTACK = {'meditation': {'80': 1}}
ab('sam.higanbana', 7489, rangeMeters=6, iaijutsuSen=1, castSecondsByLevel=CAST, applyStatus=HIGAN, samGaugeByLevel=MEDSTACK)
ab('sam.tenka_goken', 7488, tags=['aoe'], areaCenteredOnCaster=True, radiusMeters=8, rangeMeters=8, iaijutsuSen=2,
   castSecondsByLevel=CAST, forbidsStatus='sam.tendo', levelStatuses=[TS_GOKEN], samGaugeByLevel=MEDSTACK)
ab('sam.midare_setsugekka', 7487, rangeMeters=6, iaijutsuSen=3, castSecondsByLevel=CAST, forbidsStatus='sam.tendo',
   levelStatuses=[TS_SETSU], samGaugeByLevel=MEDSTACK, guaranteedCrit=True)
ab('sam.tendo_goken', 36965, tags=['aoe'], areaCenteredOnCaster=True, radiusMeters=8, rangeMeters=8, iaijutsuSen=2,
   castSecondsByLevel=CAST, requiresStatus='sam.tendo', consumesStatus='sam.tendo', levelStatuses=[TS_TGOKEN], samGaugeByLevel=MEDSTACK)
ab('sam.tendo_setsugekka', 36966, rangeMeters=6, iaijutsuSen=3, castSecondsByLevel=CAST, requiresStatus='sam.tendo',
   consumesStatus='sam.tendo', levelStatuses=[TS_TSETSU], samGaugeByLevel=MEDSTACK, guaranteedCrit=True)
ab('sam.kaeshi_goken', 16485, tags=['aoe'], areaCenteredOnCaster=True, radiusMeters=8, rangeMeters=8,
   requiresStatus='sam.tsubame_goken', consumesStatus='sam.tsubame_goken')
ab('sam.kaeshi_setsugekka', 16486, rangeMeters=6, requiresStatus='sam.tsubame_setsugekka',
   consumesStatus='sam.tsubame_setsugekka', guaranteedCrit=True)
ab('sam.tendo_kaeshi_goken', 36967, tags=['aoe'], areaCenteredOnCaster=True, radiusMeters=8, rangeMeters=8,
   requiresStatus='sam.tsubame_tendo_goken', consumesStatus='sam.tsubame_tendo_goken')
ab('sam.tendo_kaeshi_setsugekka', 36968, rangeMeters=6, requiresStatus='sam.tsubame_tendo_setsugekka',
   consumesStatus='sam.tsubame_tendo_setsugekka', guaranteedCrit=True)
ab('sam.ogi_namikiri', 25781, tags=['aoe'], areaCenteredOnCaster=True, radiusMeters=8, rangeMeters=8,
   requiresStatus='sam.ogi_ready', consumesStatus='sam.ogi_ready', levelStatuses=[KAESHI_NAMIKIRI],
   samGaugeByLevel={'meditation': {'90': 1}}, guaranteedCrit=True, secondaryTargetMultiplier=0.6)
ab('sam.kaeshi_namikiri', 25782, tags=['aoe'], areaCenteredOnCaster=True, radiusMeters=8, rangeMeters=8,
   requiresStatus='sam.kaeshi_namikiri_ready', consumesStatus='sam.kaeshi_namikiri_ready', guaranteedCrit=True,
   secondaryTargetMultiplier=0.6)
# ---- oGCD attacks ----
KS = lambda n: {'kenki': n}
ab('sam.shinten', 7490, ogcd=True, rangeMeters=3, gaugeCost=KS(25))
ab('sam.gyoten', 7492, ogcd=True, rangeMeters=20, gaugeCost=KS(10))
ab('sam.yaten', 7493, ogcd=True, rangeMeters=5, gaugeCost=KS(10), applyStatus=ENPI)
ab('sam.kyuten', 7491, tags=['aoe'], ogcd=True, areaCenteredOnCaster=True, radiusMeters=5, rangeMeters=5, gaugeCost=KS(25))
ab('sam.guren', 7496, tags=['aoe'], ogcd=True, areaCenteredOnCaster=True, radiusMeters=10, rangeMeters=10, gaugeCost=KS(25),
   cooldownGroup='sam.senei', cooldownByPermanentLevel={'70': 120, '94': 60})
ab('sam.senei', 16481, ogcd=True, rangeMeters=3, gaugeCost=KS(25), cooldownGroup='sam.senei',
   cooldownByPermanentLevel={'72': 120, '94': 60})
ab('sam.shoha', 16487, tags=['aoe'], ogcd=True, areaCenteredOnCaster=True, radiusMeters=10, rangeMeters=10,
   gaugeCost={'meditation': 3}, secondaryTargetMultiplier=0.6)
ab('sam.zanshin', 36964, tags=['aoe'], ogcd=True, areaCenteredOnCaster=True, radiusMeters=8, rangeMeters=8, gaugeCost=KS(50),
   requiresStatus='sam.zanshin_ready', consumesStatus='sam.zanshin_ready', secondaryTargetMultiplier=0.6)
# ---- utilities ----
ab('sam.meikyo_shisui', 7499, ogcd=True, applyStatus=MEIKYO, levelStatuses=[TENDO], cooldownGroup='sam.meikyo',
   chargesByPermanentLevel={'76': 2}, cooldownSeconds=55.0)
ab('sam.ikishoten', 16482, ogcd=True, gaugeGain=KS(50), requiresCombat=True, levelStatuses=[OGI, ZANSHIN], cooldownSeconds=120.0)
ab('sam.hagakure', 7495, ogcd=True, senToKenki=10, cooldownSeconds=5.0, applyStatus=st('sam.hagakure_mark', '葉隱', 1, laneMarker=True))   # carrier only: BeginAbility needs a status/gauge effect (Casting.cs:549) and a gaugeGain placeholder would let PlanGaugeGenerator auto-cast it
ab('sam.meditate', 7497, startsGcd=True, applyStatus=MED, cooldownSeconds=60.0)
ab('sam.third_eye', 7498, ogcd=True, applyStatus=THIRD, cooldownSeconds=15.0)
ab('sam.tengentsu', 36962, cat='evolution', replaces=['sam.third_eye'], ogcd=True, applyStatus=TENGEN, cooldownSeconds=15.0)
for a in ABIL:
    if a['id'] in ('sam.iaijutsu', 'sam.tsubame_gaeshi'):
        a['gameplay'].pop('element', None)
BYID = {a['id']: a for a in ABIL}

ROLE_REF = ['melee.second_wind', 'melee.leg_sweep']
ALLOWED = [a['id'] for a in ABIL] + ROLE_REF
catalog = {
    'schemaVersion': 1, 'sourceClientVersion': VER,
    'reference': 'https://www.ffxiv.com.tw/web/intro/guide/battle/samurai/',
    'scope': 'TC ClassJob 34 (SAM 武士), starts at Lv50 (ClassJob StartingLevel); unlock quest 68095 (traits export job.unlockQuestId). '
             'Every owned action Lv1-100 from data/jobs/generated/sam; role actions 浴血/牽制/親疏自行/真北 are not in the main catalogue (kit-inventory.json).',
    'jobs': [{'id': 'SAM', 'name': '武士', 'partyRole': 'damage', 'sourceClassJobId': 34, 'promotionLevel': 50,
              'requiredUnlocks': ['jobquest.68095'], 'requiredRoleAbilityIds': ROLE_REF, 'allowedSkillIds': ALLOWED}],
    'abilities': ABIL,
    'builds': [{'id': 'sam.foundation', 'name': '武士・居合', 'jobIds': ['SAM'], 'startingAbilityIds': ['sam.hakaze'],
                'preferredTags': ['melee', 'combo'], 'preferredFamilyIds': ['samurai.hakaze'],
                'abilityPriority': ['sam.midare_setsugekka', 'sam.gekko', 'sam.kasha', 'sam.yukikaze', 'sam.hakaze'],
                'approachDistance': 2.4, 'burstPolicy': 'contextual'}]}

IMPL = {a['sourceActionIds'][0]: a['id'] for a in ABIL}
COND = {r['id'] for r in G['actions'] if r['flags']['conditionalOnly']}
disp = []
for r in G['actions']:
    i, n, lv = r['id'], r['name'], r['sheet']['unlockLevel']
    if r['flags']['limitBreakTier'] is not None:
        d = ('not-applicable', 'Limit break tier %d; belongs to the shared party limit-break system, not the job kit.' % r['flags']['limitBreakTier'],
             'TC Action.ClassJobLevel 0; generated classJob-limitBreak')
    elif i in (7541, 7863):
        d = ('tactical', 'Implemented as %s; a granted role tool used by the kit and the AI.' % ('melee.second_wind' if i == 7541 else 'melee.leg_sweep'),
             'TC Action.ClassJobLevel %d; role action' % lv)
    elif r['flags']['roleAction']:
        d = ('tactical', 'Role action not in the main catalogue yet (shared melee role lane); kept for a later slice, never auto-cast now.',
             'TC Action.ClassJobLevel %d; role action' % lv)
    elif i in IMPL:
        d = ('keep', 'Implemented as %s with the TC sheet values (data/jobs/e28-kits/SAM).' % IMPL[i], 'TC Action.ClassJobLevel %d' % lv)
    else:
        d = ('not-applicable', 'Not modelled in the rules engine.', 'TC Action row %d' % i)
    disp.append({'actionId': i, 'name': n, 'disposition': d[0], 'reason': d[1], 'evidence': d[2]})
pool = [{'actionId': r['id'], 'reason': '%s %d is implemented by %s.' % (r['name'], r['id'], IMPL[r['id']]),
         'minPermanentLevel': max(1, r['sheet']['unlockLevel']), 'recommendedBuilds': []}
        for r in G['actions'] if r['id'] in IMPL and r['id'] not in COND and not r['flags']['roleAction']]
curated = {'schemaVersion': 1, 'job': 'SAM', 'generatedFrom': {'file': 'data/jobs/generated/sam/actions.json'}, 'curationStatus': 'reviewed',
           'notes': 'E28 kit-SAM. Roguelike drafts are cancelled (2026-12-08); the pool exists only because JobData.Validate still requires one. '
                    'Every action keeps its TC unlock level.',
           'dispositions': disp, 'draftPool': {'entries': pool}, 'adaptedValues': [],
           'externalValues': [
               {'subject': 'cone/line actions', 'gameplayKey': 'areaCenteredOnCaster', 'value': 1, 'status': 'adopted',
                'source': 'TC 風雅/奧義斬浪/殘心/照破/必殺劍・紅蓮 are cone (CastType 3) or line (CastType 4) attacks; the engine has no such '
                          'shape, so they hit a circle around the caster with the sheet range as radius (same adaptation as DRG 死天槍, docs/jobs.md).'},
               {'subject': 'guaranteedCrit', 'gameplayKey': 'guaranteedCrit', 'value': 1, 'status': 'adopted',
                'source': 'Metadata only: the rules have no critical-hit model, so 必定暴擊 is recorded and not applied.'}],
           'strategyBrackets': [{'fromLevel': 1, 'toLevel': 100, 'status': 'recorded', 'strategyRef': 'data/jobs/e28-kits/SAM/spec-rotations/sam.json'}]}

resources = [
    {'id': 'kenki', 'name': '劍氣', 'maximum': 100, 'unlockLevel': 52, 'kind': 'gauge',
     'source': 'TC Trait 215 劍氣精通 Lv52; costs = Action cost type 39 (25/10/50). Maximum 100 is NOT in any local sheet (INFERRED; 意氣衝天 +50 and 殘心 cost 50 fit it; the official job guide page does not state it). OPEN.'},
    {'id': 'setsu', 'name': '雪之閃', 'maximum': 1, 'unlockLevel': 50, 'kind': 'gauge', 'source': 'TC Action 7480 雪風「連擊成功：雪之閃」'},
    {'id': 'getsu', 'name': '月之閃', 'maximum': 1, 'unlockLevel': 30, 'kind': 'gauge', 'source': 'TC Action 7481 月光「連擊成功：月之閃」'},
    {'id': 'ka', 'name': '花之閃', 'maximum': 1, 'unlockLevel': 40, 'kind': 'gauge', 'source': 'TC Action 7482 花車「連擊成功：花之閃」'},
    {'id': 'sen', 'name': '閃', 'maximum': 3, 'unlockLevel': 30, 'kind': 'derived',
     'source': 'Derived = setsu + getsu + ka (居合術 1/2/3閃 -> 彼岸花/天下五劍/紛亂雪月花, Action 7867); synced by SamuraiGauges.cs'},
    {'id': 'meditation', 'name': '劍壓', 'maximum': 3, 'unlockLevel': 80, 'kind': 'gauge',
     'source': 'TC Status 1865 劍壓 maxStacks 3; Action 16487 照破「發動條件：劍壓3階」'}]
traits = [{'traitId': t['id'], 'name': t['name'], 'level': t['sheet']['level'], 'effects': [],
           'note': 'TC Trait %d「%s」: %s -- carried by the ability data (kit-inventory.json carrier).' % (t['id'], t['name'], t['description'].replace('\n', ' / '))}
          for t in sorted(T['traits'], key=lambda x: x['sheet']['level'])]
kit = json.load(open(os.path.join(root, 'data/jobs/curated/drg.kit.json'), encoding='utf8'))
kit.update({'job': 'SAM', 'levelBindings': BIND + [{'abilityId': 'melee.second_wind', 'actionId': 7541, 'keys': {'healPotency': 'healPotency'}}],
            'resources': resources, 'traits': traits})
kit['projectAbilities'] = [{'abilityId': a['id'], 'pool': False,
                           'reason': 'Conditional follow-up of %s (TC membership actionIndirection-followUp); not offered by any pool.' % a['name']}
                          for a in ABIL if a['sourceActionIds'][0] in COND]
kit['autoRotation'] = {'model': 'outline-v1',
                       'quality': 'E28 kit-SAM: decisions come from spec-rotations/sam.json (CombatRules.SpecRotations); this block only routes the actor into RoleRotation.PlanRole. Order web-informed (rotations/sam.json S4-S7).',
                       'design': 'docs/auto-rotation-design.md 3.9.4; engine: src/Reimagined.Combat/RoleRotation.cs + SpecRotation.cs',
                       'thresholds': kit['autoRotation']['thresholds'],
                       'areaBreakpoints': [{'fromLevel': 1, 'targets': 3, 'source': 'implementation_choice (3 targets, as the ARC/DRG outline blocks; rotations/sam.json S4/S6)'}]}
strategy = {'schemaVersion': 1, 'job': 'SAM', 'note': 'Generic selector order; the live loop is spec-rotations/sam.json.',
            'brackets': [{'fromLevel': 50, 'toLevel': 100, 'status': 'pending-reference', 'source': 'TC tooltips; spec-rotations/sam.json',
                          'steps': [{'selector': s} for s in ['heal-forecast', 'cleanse', 'acquire-target', 'song', 'charged-arrow', 'haste-on-boss',
                                                              'mitigation-on-telegraph', 'barrier-when-low', 'combo-heal', 'area-sweep', 'priority']]}]}

LV = {a['id']: a['minPermanentLevel'] for a in ABIL}
QL = {a['id']: (ROW[a['sourceActionIds'][0]]['sheet']['unlockLink'] or 0) for a in ABIL}


def E(do, when, basis):
    return {'do': do, 'when': list(when), 'basis': basis, 'action': BYID[do]['sourceActionIds'][0], 'questLock': QL[do]}


def spec(top):
    def add(lst, do, *when, basis='sourced'):
        if LV[do] <= top:
            lst.append(E(do, when, basis))
    stl, aoe, og = [], [], []
    for lst, kind in ((stl, 'st'), (aoe, 'aoe')):
        add(lst, 'sam.kaeshi_namikiri', 'status.self:sam.kaeshi_namikiri_ready present')
        add(lst, 'sam.ogi_namikiri', 'status.self:sam.ogi_ready present')
        if kind == 'st':
            add(lst, 'sam.tendo_kaeshi_setsugekka', 'status.self:sam.tsubame_tendo_setsugekka present')
            add(lst, 'sam.kaeshi_setsugekka', 'status.self:sam.tsubame_setsugekka present')
            add(lst, 'sam.tendo_setsugekka', 'gauge:sen==3', 'status.self:sam.tendo present')
            add(lst, 'sam.midare_setsugekka', 'gauge:sen==3')
            add(lst, 'sam.higanbana', 'gauge:sen==1', 'target.boss', 'target.ttk>=20', 'status.target:sam.higanbana remaining<=3s')
            add(lst, 'sam.gekko', 'status.self:sam.meikyo present', 'gauge:getsu==0')
            add(lst, 'sam.kasha', 'status.self:sam.meikyo present', 'gauge:ka==0')
            add(lst, 'sam.yukikaze', 'status.self:sam.meikyo present', 'gauge:setsu==0')
            add(lst, 'sam.gekko', 'combo.last:sam.jinpu')
            add(lst, 'sam.kasha', 'combo.last:sam.shifu')
            for starter in ('sam.hakaze', 'sam.gyofu'):
                add(lst, 'sam.jinpu', 'combo.last:' + starter, 'gauge:getsu==0')
                add(lst, 'sam.shifu', 'combo.last:' + starter, 'gauge:ka==0')
                add(lst, 'sam.yukikaze', 'combo.last:' + starter, 'gauge:setsu==0')
                add(lst, 'sam.jinpu', 'combo.last:' + starter)
            add(lst, 'sam.gyofu')
            add(lst, 'sam.hakaze')
            add(lst, 'sam.enpi', basis='derived')
        else:
            add(lst, 'sam.tendo_kaeshi_goken', 'status.self:sam.tsubame_tendo_goken present')
            add(lst, 'sam.kaeshi_goken', 'status.self:sam.tsubame_goken present')
            add(lst, 'sam.tendo_goken', 'gauge:sen==2', 'status.self:sam.tendo present')
            add(lst, 'sam.tenka_goken', 'gauge:sen==2')
            for fin in ('sam.fuga', 'sam.fuko'):
                add(lst, 'sam.mangetsu', 'combo.last:' + fin, 'gauge:getsu==0')
                add(lst, 'sam.oka', 'combo.last:' + fin, 'gauge:ka==0')
                add(lst, 'sam.mangetsu', 'combo.last:' + fin)
            add(lst, 'sam.fuko')
            add(lst, 'sam.fuga')
    add(og, 'sam.meikyo_shisui', 'status.self:sam.meikyo absent', 'gauge:sen==0')
    add(og, 'sam.ikishoten', 'gauge:kenki<=50')
    add(og, 'sam.shoha', 'gauge:meditation>=3')
    add(og, 'sam.zanshin', 'status.self:sam.zanshin_ready present', 'gauge:kenki>=50')
    add(og, 'sam.guren', 'enemies.near.self(10)>=2', 'gauge:kenki>=25')
    add(og, 'sam.senei', 'enemies.near.self(10)<=1', 'gauge:kenki>=25')
    if top >= 70:
        add(og, 'sam.guren', 'level<72', 'gauge:kenki>=25')   # single target before 閃影 (Lv72)
    add(og, 'sam.kyuten', 'enemies.near.self(5)>=3', 'gauge:kenki>=25')
    if top >= 72:
        add(og, 'sam.shinten', 'gauge:kenki>=25', 'cooldown.remaining:sam.senei>=10', basis='derived')
        add(og, 'sam.shinten', 'gauge:kenki>=50', basis='derived')
    else:
        add(og, 'sam.shinten', 'gauge:kenki>=25', basis='derived')
    return stl, aoe, og


BR = [(50, 59), (60, 69), (70, 79), (80, 89), (90, 99), (100, 100)]
brs = []
REP = {50: 56, 60: 66, 70: 78, 80: 84, 90: 96, 100: 100}   # representative level per bracket for the recorded opener
NAME = {a['id']: a['name'] for a in ABIL}
def opener(kind, lvl):
    if RESULT is None: return None
    for c in RESULT['cases']:
        if c['key'] == '%s L%d' % (kind, lvl): return [NAME[i if i.startswith('sam.') else 'sam.' + i] for i in c['opening'].split(',')]
    return None
for lo, hi in BR:
    s, a, o = spec(hi)
    brs.append({'fromLevel': lo, 'toLevel': hi, 'source': 'ordering web-informed (data/jobs/rotations/sam.json S4-S7); ids/gauges/statuses/recasts from local sheets',
                'fidelity': 'simulated (SamuraiGauges.cs: 閃, 劍氣, 劍壓, 明鏡止水, 燕回返預備)',
                'fidelityGaps': ['no positional steering', 'no downtime 默想', 'no crit model'],
                'aoeMinTargets': 3, 'st': s, 'solo': None, 'ogcd': o, 'soloOgcd': None, 'aoe': a,
                'oracle': {'level': REP[lo], 'opener': opener('boss', REP[lo]), 'openerAoe': opener('pack', REP[lo]),
                           'note': 'observed on the planner path by tests/Reimagined.SamKit.Checks (engineering check, not client play)'}})
specfile = {'schemaVersion': 1, 'job': 'SAM', 'rule': 'e28-kit-sam-v1',
            'note': 'Built by tools/e28_kits/build_sam_kit.py; brackets start at the SAM start level 50.', 'brackets': brs}

inv = {'schemaVersion': 1, 'job': 'SAM', 'sourceClientVersion': VER, 'startLevel': 50, 'unlockQuest': 68095, 'actions': [], 'traits': []}
for r in G['actions']:
    s = r['sheet']
    inv['actions'].append({'actionId': r['id'], 'name': r['name'], 'level': s['unlockLevel'], 'questLock': s['unlockLink'] or 0,
                           'gcd': s['gcd'], 'castSeconds': s['castSeconds'], 'recastSeconds': s['recastSeconds'], 'rangeMeters': s['rangeMeters'],
                           'effectRangeMeters': s['effectRangeMeters'], 'cost': s['primaryCost'], 'role': r['flags']['roleAction'],
                           'conditionalOnly': r['flags']['conditionalOnly'], 'limitBreakTier': r['flags']['limitBreakTier'],
                           'catalogAbility': IMPL.get(r['id']), 'disposition': next(d['disposition'] for d in disp if d['actionId'] == r['id'])})
carrier = {215: 'samGaugeByLevel kenki (Lv52)', 208: 'samGaugeByLevel kenki (Lv62)', 520: 'level bindings potency 66',
           277: 'castSecondsByLevel 1.3 + levelStatuses 燕回返預備', 443: 'chargesByPermanentLevel 76',
           278: 'status hasteByLevel / damageDealtByLevel 78', 589: 'evolution sam.tengentsu', 521: 'level bindings potency 84',
           519: 'evolution sam.fuko', 514: 'levelStatuses sam.ogi_ready', 590: 'evolution sam.gyofu', 591: 'cooldownByPermanentLevel 94',
           642: 'role (melee.second_wind healPotency binding)', 655: 'level bindings potency 94', 592: 'levelStatuses sam.zanshin_ready',
           641: 'role 牽制 (not modelled)', 593: 'levelStatuses sam.tendo'}
for t in T['traits']:
    inv['traits'].append({'traitId': t['id'], 'name': t['name'], 'level': t['sheet']['level'], 'carrier': carrier.get(t['id'], 'UNMAPPED')})


def w(rel, obj):
    p = os.path.join(out, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf8', newline='\n').write(json.dumps(obj, ensure_ascii=False, indent=1) + '\n')


w('catalog.sam.json', catalog)
w('curated/sam.json', curated)
w('curated/sam.kit.json', kit)
w('strategies/sam.json', strategy)
w('spec-rotations/sam.json', specfile)
w('kit-inventory.json', inv)
print('abilities', len(ABIL), 'bindings', len(BIND), 'pool', len(pool), 'unmapped', [t['traitId'] for t in inv['traits'] if t['carrier'] == 'UNMAPPED'])
