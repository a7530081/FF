# E27 patch lane kit-DRG: builds the DRG 龍騎士 Lv30-100 kit (and the LNC levels a synced DRG keeps) as NEW files under
# <stage>/data/jobs/e28-kits/DRG/. Every action id, level, potency, recast, cast, range, cooldown group, quest gate and status id is
# read from the local TC sheet export data/jobs/generated/{lnc,drg}/{actions,traits}.json (verified row by row against the TC exd by
# check_drg_kit.py). Hand-authored here: the engine shape of each action (which existing gameplay keys express it) and the rotation
# ORDER (web-informed: The Balance DRG basic guide, see STATUS.md). Read-only on the repo.
# Usage: python build_kit.py <repo root> <stage dir>
import json
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
STAGE = Path(sys.argv[2]).resolve()
OUT = STAGE / 'data/jobs/e28-kits/DRG'
OUT.mkdir(parents=True, exist_ok=True)


def jl(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def dump(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')


GEN = {}
for j in ('drg', 'lnc'):
    for a in jl(ROOT / f'data/jobs/generated/{j}/actions.json')['actions']:
        GEN.setdefault(a['id'], a)
TRAITS = {t['id']: t for t in jl(ROOT / 'data/jobs/generated/drg/traits.json')['traits']}
STARTER = jl(ROOT / 'data/jobs/lancer-starter.json')
CURRENT = {a['id']: a for a in STARTER['abilities']}
DRG_JOB = next(j for j in STARTER['jobs'] if j['id'] == 'DRG')
SRC = 'data/jobs/generated/{lnc,drg}/actions.json'


def sheet(aid):
    return GEN[aid]['sheet']


def brackets(aid):
    return GEN[aid]['parsed']['levelBrackets']


def val_at(aid, key, level):
    for b in brackets(aid):
        if b['fromLevel'] <= level <= b['toLevel'] and key in b['values']:
            return b['values'][key]['value']
    return None


def level(aid):
    return sheet(aid)['unlockLevel']


def text_at(aid, lv):
    for b in brackets(aid):
        if b['fromLevel'] <= lv <= b['toLevel']:
            return b['text']
    return ''


def falloff(aid, lv):
    m = re.search(r'對目標之外的敵人威力降低(\d+)%', text_at(aid, lv))
    return round(1 - int(m.group(1)) / 100, 2) if m else None


def status_candidate(aid, name):
    for s in GEN[aid]['statuses']['granted'] + GEN[aid]['statuses']['required']:
        if s['name'].strip('「」') == name and s.get('statusCandidates'):
            return s['statusCandidates'][0]['id']
    for key in ('procStatus',):
        p = sheet(aid).get(key)
        if p and p['name'] == name:
            return p['id']
    for r in GEN[aid]['replacements']['replaceAction']:
        st = r.get('status')
        if st and st['name'] == name:
            return st['id']
    raise SystemExit(f'status {name} not found on action {aid}')


def seconds(aid, name, lv):
    v = val_at(aid, 'duration.' + name, lv)
    if v is None:
        v = val_at(aid, 'duration.「' + name + '」', lv)
    if v is None:
        raise SystemExit(f'duration of {name} not found on action {aid} Lv{lv}')
    return v


# ---------- statuses (id, TC Status name, Status row from the action's own data) ----------
def status(sid, name, aid, lv, target='self', **extra):
    d = {'id': sid, 'name': name, 'sourceStatusId': status_candidate(aid, name), 'target': target, 'seconds': seconds(aid, name, lv)}
    d.update(extra)
    return d


POWER_SURGE = CURRENT['lnc.disembowel']['gameplay']['comboApplyStatus']
DIVE_READY_J = status('dive_ready', '幻象衝預備', 92, 68, fromLevel=68)
DIVE_READY_H = status('dive_ready', '幻象衝預備', 16478, 74)
# 武神槍 3555 [60-69] 蒼天龍血 +10 %; [70-100] 紅蓮龍血 +15 % and 死者之岸預備 (Trait 163 紅蓮龍血, Lv70, Quest 68450).
BLOOD = status('blood_of_the_dragon', '蒼天龍血', 3555, 60, damageDealtMultiplier=1.1, fromLevel=60,
               supersededFromLevel=70, supersededByQuestId=TRAITS[163]['sheet']['quest']['id'])
LIFE = status('life_of_the_dragon', '紅蓮龍血', 3555, 70, damageDealtMultiplier=1.15, fromLevel=70,
              requiresQuestId=TRAITS[163]['sheet']['quest']['id'])
LIFE['sourceStatusId'] = 3177
NASTROND_READY = {'id': 'nastrond_ready', 'name': '死者之岸預備', 'sourceStatusId': sheet(7400)['procStatus']['id'], 'target': 'self',
                  'seconds': seconds(3555, '死者之岸預備', 70), 'fromLevel': 70, 'requiresQuestId': TRAITS[163]['sheet']['quest']['id']}
FIRE_DRAKES = status('draconian_fire', '龍眼', 36952, 76, fromLevel=76)
FIRE_TORMENT = status('draconian_fire', '龍眼', 16477, 82, fromLevel=82)
FLIGHT = {'id': 'dragons_flight', 'name': '龍炎昇預備', 'sourceStatusId': sheet(36953)['procStatus']['id'], 'target': 'self',
          'seconds': seconds(96, '龍炎昇預備', 92), 'fromLevel': 92}
STARCROSS_READY = {'id': 'starcross_ready', 'name': '渡星衝預備', 'sourceStatusId': sheet(36956)['procStatus']['id'], 'target': 'self',
                   'seconds': seconds(16480, '渡星衝預備', 100), 'fromLevel': 100, 'endsWith': 'life_of_the_dragon'}
LITANY = status('battle_litany', '戰鬥連禱', 3557, 52, target='party', radiusMeters=sheet(3557)['effectRangeMeters'])
LITANY['note'] = 'critical-hit rate +10 % (tooltip); the engine has no critical-hit model, so the status carries no multiplier (OPEN)'
LIFE_SURGE_STATUS = status('life_surge', '龍劍', 83, 6, consumedBy='weaponskill')
LIFE_SURGE_STATUS['note'] = 'the next weaponskill is a guaranteed critical hit and restores HP (tooltip); no critical-hit model (OPEN)'
SPRING_DOT = {'id': 'chaotic_spring', 'name': '櫻花繚亂', 'sourceStatusId': status_candidate(25772, '櫻花繚亂'), 'target': 'target',
              'seconds': seconds(25772, '持續傷害', 86), 'dotPotency': val_at(25772, 'dotPotency', 86)}
CHAOS_DOT = dict(CURRENT['lnc.chaos_thrust']['gameplay']['comboApplyStatus'])
CHAOS_DOT['sourceStatusId'] = status_candidate(88, '櫻花怒放')

MELEE = 3


def rng(aid):
    r = sheet(aid)['rangeMeters']
    return MELEE if r in (-1, 0) else r


def base_gameplay(aid, lv=None):
    lv = lv or level(aid)
    s = sheet(aid)
    g = {'element': 'physical'}
    if s['gcd']:
        g['weaponskill'] = True
    else:
        g['ogcd'] = True
    for k in ('potency', 'comboPotency'):
        v = val_at(aid, k, lv)
        if v is not None:
            g[k] = v
    for k in list(brackets(aid)[-1]['values']):
        if k.startswith('positionalPotency.'):
            g['positional'] = k.split('.')[1]
            g['positionalPotency'] = val_at(aid, k, lv)
        if k.startswith('comboPositionalPotency.'):
            g['comboPositionalPotency'] = val_at(aid, k, lv)
    g['castSeconds'] = s['castSeconds']
    if not s['gcd']:
        g['cooldownSeconds'] = s['recastSeconds']
    ct, eff = s['castType'], s['effectRangeMeters']
    if ct == 4:      # line: approximated as a caster-centred circle of the line length (as drg.doom_spike at HEAD)
        g['rangeMeters'] = 0
        g['areaCenteredOnCaster'] = True
        g['radiusMeters'] = eff
    else:
        g['rangeMeters'] = rng(aid)
        if ct == 2 and eff > 0:
            g['radiusMeters'] = eff
    f = falloff(aid, lv)
    if f is not None and ct != 4:
        g['secondaryTargetMultiplier'] = f
    return g


def ability(aid, ident, gameplay, tags, family, category='active', replaces=None, requires=None, jobs=('DRG',)):
    s = sheet(aid)
    a = {'id': ident, 'name': GEN[aid]['name'], 'sourceActionIds': [aid], 'sourceUnlockLevel': s['unlockLevel'],
         'iconId': s['icon']['id'], 'minPermanentLevel': s['unlockLevel'], 'category': category, 'jobIds': list(jobs),
         'familyId': family}
    if requires:
        a['requiresAll'] = requires
    if replaces:
        a['replaces'] = replaces
    a['tags'] = tags
    a['gameplay'] = gameplay
    return a


NEW = []


def add(a):
    NEW.append(a)
    return a


# ---------- existing abilities this kit changes (full definitions; the loader replaces by id) ----------
def override(ident, **changes):
    a = json.loads(json.dumps(CURRENT[ident], ensure_ascii=False))
    for k, v in changes.items():
        a['gameplay'][k] = v
    return add(a)


override('lnc.vorpal_thrust', comboAfter=['lnc.true_thrust', 'drg.raiden_thrust'])
override('lnc.disembowel', comboAfter=['lnc.true_thrust', 'drg.raiden_thrust'])
ct = override('lnc.chaos_thrust', positional='rear', positionalPotency=val_at(88, 'positionalPotency.rear', 50),
              comboPositionalPotency=val_at(88, 'comboPositionalPotency.rear', 50), comboApplyStatus=CHAOS_DOT)
# keep key order readable: positional keys after filler
override('drg.jump', applyStatus=DIVE_READY_J)
override('drg.dragonfire_dive', applyStatus=FLIGHT)
ls_g = {'ogcd': True, 'cooldownSeconds': sheet(83)['recastSeconds'], 'castSeconds': 0.0, 'maxCharges': 1,
        'chargesByPermanentLevel': {str(TRAITS[438]['sheet']['level']): TRAITS[438]['sheet']['value']}, 'applyStatus': LIFE_SURGE_STATUS}
if 'lnc.life_surge' in CURRENT:
    a = json.loads(json.dumps(CURRENT['lnc.life_surge'], ensure_ascii=False))
    a['gameplay'].update({k: ls_g[k] for k in ('maxCharges', 'chargesByPermanentLevel')})
    add(a)
else:
    add(ability(83, 'lnc.life_surge', ls_g, ['physical', 'buff'], 'lance.life_surge', jobs=('LNC',)))

# ---------- new abilities ----------
g = {'ogcd': True, 'cooldownSeconds': sheet(3557)['recastSeconds'], 'castSeconds': 0.0, 'applyStatus': LITANY}
add(ability(3557, 'drg.battle_litany', g, ['physical', 'burst', 'party'], 'lance.battle_litany'))
g = base_gameplay(3554); g['filler'] = True; g['comboAfter'] = ['lnc.full_thrust', 'drg.heavens_thrust']; g['requiresCombo'] = True
add(ability(3554, 'drg.fang_and_claw', g, ['physical', 'melee', 'combo'], 'lance.fang_and_claw'))
g = base_gameplay(3556); g['filler'] = True; g['comboAfter'] = ['lnc.chaos_thrust', 'drg.chaotic_spring']; g['requiresCombo'] = True
add(ability(3556, 'drg.wheeling_thrust', g, ['physical', 'melee', 'combo'], 'lance.wheeling_thrust'))
g = base_gameplay(3555); g['applyStatus'] = [BLOOD, LIFE, NASTROND_READY]
add(ability(3555, 'drg.geirskogul', g, ['physical', 'area', 'burst'], 'lance.geirskogul'))
g = base_gameplay(7397); g['comboAfter'] = ['drg.doom_spike', 'drg.draconian_fury']; g['comboApplyStatus'] = POWER_SURGE
add(ability(7397, 'drg.sonic_thrust', g, ['physical', 'melee', 'area', 'combo'], 'lance.sonic_thrust'))
g = base_gameplay(36952); g['filler'] = True; g['comboAfter'] = ['drg.fang_and_claw', 'drg.wheeling_thrust']; g['requiresCombo'] = True
g['comboApplyStatus'] = FIRE_DRAKES
add(ability(36952, 'drg.drakesbane', g, ['physical', 'melee', 'combo'], 'lance.drakesbane'))
g = base_gameplay(7399); g['requiresStatus'] = 'dive_ready'; g['consumesStatus'] = 'dive_ready'
add(ability(7399, 'drg.mirage_dive', g, ['physical', 'melee'], 'lance.mirage_dive'))
g = base_gameplay(7400); g['requiresStatus'] = 'nastrond_ready'; g['consumesStatus'] = 'nastrond_ready'
add(ability(7400, 'drg.nastrond', g, ['physical', 'area'], 'lance.nastrond'))
g = base_gameplay(16477); g['comboAfter'] = 'drg.sonic_thrust'; g['comboApplyStatus'] = FIRE_TORMENT
add(ability(16477, 'drg.coerthan_torment', g, ['physical', 'melee', 'area', 'combo'], 'lance.coerthan_torment'))
g = base_gameplay(16478); g['applyStatus'] = DIVE_READY_H
add(ability(16478, 'drg.high_jump', g, ['physical', 'melee'], 'lance.jump', category='evolution', replaces=['drg.jump']))
g = base_gameplay(16479); g['filler'] = True; g['requiresStatus'] = 'draconian_fire'; g['consumesStatus'] = 'draconian_fire'
g['gaugeGain'] = {'firstmindsFocus': 1}
add(ability(16479, 'drg.raiden_thrust', g, ['physical', 'melee', 'combo'], 'lance.raiden_thrust'))
g = base_gameplay(16480); g['requiresStatus'] = 'life_of_the_dragon'; g['applyStatus'] = STARCROSS_READY
add(ability(16480, 'drg.stardiver', g, ['physical', 'area', 'burst'], 'lance.stardiver'))
g = base_gameplay(25770); g['requiresStatus'] = 'draconian_fire'; g['consumesStatus'] = 'draconian_fire'; g['gaugeGain'] = {'firstmindsFocus': 1}
add(ability(25770, 'drg.draconian_fury', g, ['physical', 'melee', 'area'], 'lance.draconian_fury'))
g = base_gameplay(25771); g['filler'] = True; g['comboAfter'] = ['lnc.vorpal_thrust', 'drg.lance_barrage']
add(ability(25771, 'drg.heavens_thrust', g, ['physical', 'melee', 'combo'], 'lance.full_thrust', category='evolution', replaces=['lnc.full_thrust']))
g = base_gameplay(25772); g['filler'] = True; g['comboAfter'] = ['lnc.disembowel', 'drg.spiral_blow']; g['comboApplyStatus'] = SPRING_DOT
add(ability(25772, 'drg.chaotic_spring', g, ['physical', 'melee', 'combo'], 'lance.chaos_thrust', category='evolution', replaces=['lnc.chaos_thrust']))
g = base_gameplay(25773); g['gaugeCost'] = {'firstmindsFocus': sheet(25773)['primaryCost']['value']}
add(ability(25773, 'drg.wyrmwind_thrust', g, ['physical', 'area'], 'lance.wyrmwind_thrust'))
g = base_gameplay(36953); g['requiresStatus'] = 'dragons_flight'; g['consumesStatus'] = 'dragons_flight'
add(ability(36953, 'drg.rise_of_the_dragon', g, ['physical', 'area'], 'lance.rise_of_the_dragon'))
g = base_gameplay(36954); g['filler'] = True; g['comboAfter'] = ['lnc.true_thrust', 'drg.raiden_thrust']
add(ability(36954, 'drg.lance_barrage', g, ['physical', 'melee', 'combo'], 'lance.vorpal_thrust', category='evolution', replaces=['lnc.vorpal_thrust']))
g = base_gameplay(36955); g['filler'] = True; g['comboAfter'] = ['lnc.true_thrust', 'drg.raiden_thrust']; g['comboApplyStatus'] = POWER_SURGE
add(ability(36955, 'drg.spiral_blow', g, ['physical', 'melee', 'combo', 'buff'], 'lance.disembowel', category='evolution', replaces=['lnc.disembowel']))
g = base_gameplay(36956); g['requiresStatus'] = 'starcross_ready'; g['consumesStatus'] = 'starcross_ready'
add(ability(36956, 'drg.starcross', g, ['physical', 'area', 'burst'], 'lance.starcross'))

BY_ID = {a['id']: a for a in NEW}
ALL = dict(CURRENT); ALL.update(BY_ID)
NEW_IDS = [a['id'] for a in NEW if a['id'] not in CURRENT]
allowed_add = [i for i in [a['id'] for a in NEW] if i not in DRG_JOB['allowedSkillIds']]

catalog = {
    'schemaVersion': 1,
    'kind': 'e28-kit-catalog-extension',
    'job': 'DRG',
    'note': 'Loaded by src/Reimagined.Runs/E28Kits.cs (switch RULES_E28_KITS, default on when the hook is applied): abilities are added, '
            'or replace the catalog ability with the same id; allowedSkillIds are appended to the job. Generated by '
            'work/e27/lanes/kit-DRG/build_kit.py from ' + SRC + ' (TC 7.3 sheets); do not edit by hand.',
    'baseCatalog': 'data/jobs/lancer-starter.json',
    'allowedSkillIds': {'DRG': allowed_add},
    'abilities': NEW,
}
dump(OUT / 'catalog.json', catalog)

# ---------- kit (levelBindings over every DRG-usable ability, resources, traits, autoRotation) ----------
kit = jl(ROOT / 'data/jobs/curated/drg.kit.json')
drg_abilities = [ALL[i] for i in DRG_JOB['allowedSkillIds'] + allowed_add if i in ALL]
bindings = []
for a in drg_abilities:
    aid = a['sourceActionIds'][0]
    if aid not in GEN:
        continue
    keys = {}
    vals = set()
    for b in brackets(aid):
        vals |= set(b['values'])
    for k in ('potency', 'comboPotency'):
        if k in vals and k in a['gameplay']:
            keys[k] = k
    for k in vals:
        if k.startswith('positionalPotency.') and 'positionalPotency' in a['gameplay']:
            keys['positionalPotency'] = k
        if k.startswith('comboPositionalPotency.') and 'comboPositionalPotency' in a['gameplay']:
            keys['comboPositionalPotency'] = k
    if keys:
        bindings.append({'abilityId': a['id'], 'actionId': aid, 'keys': dict(sorted(keys.items()))})
for b in kit['levelBindings']:
    if not any(x['abilityId'] == b['abilityId'] for x in bindings):
        bindings.append(b)
kit['levelBindings'] = bindings
kit['projectAbilities'] = [
    {'abilityId': 'drg.raiden_thrust', 'pool': False,
     'reason': 'Action 16479 is a conditional replacement of 精準刺 under 龍眼 (Action.ConditionalOnly, ReplaceAction status 1863); kit-only, never a draft card.'},
    {'abilityId': 'drg.draconian_fury', 'pool': False,
     'reason': 'Action 25770 is a conditional replacement of 死天槍 under 龍眼 (Action.ConditionalOnly, ReplaceAction status 1863); kit-only, never a draft card.'},
]
kit['resources'] = [{
    'id': 'firstmindsFocus', 'name': '天龍眼', 'maximum': 2, 'unlockLevel': TRAITS[508]['sheet']['level'], 'kind': 'stack',
    'source': 'Trait 508 長槍精通III「在使用龍眼雷電與龍眼蒼天時，對自身附加1階天龍眼狀態 最大階數：2階」; Action 25773 PrimaryCostType 75 value 2「發動條件：天龍眼2階」; Status 3178 天龍眼'}]
trait_notes = {
    434: 'Jump potency 320 from Lv54: expressed by the drg.jump level table (Action 92 [54-67]); the trait quest 67228 gate is not applied to the table (OPEN)',
    163: 'expressed by the status fromLevel/requiresQuestId/superseded* keys on drg.geirskogul (DragoonKitRules.cs StatusAllowed)',
    247: 'Lv76 potencies through the level tables of 75/78/90/87; 龍眼 from drg.drakesbane comboApplyStatus fromLevel 76',
    275: 'drg.high_jump (evolution, replaces drg.jump)',
    435: 'draconian_fire from drg.coerthan_torment comboApplyStatus fromLevel 82',
    437: 'drg.heavens_thrust / drg.chaotic_spring (evolutions); 雲蒸龍變 400 through its level table',
    438: 'lnc.life_surge chargesByPermanentLevel {88: 2}',
    508: 'resource firstmindsFocus (unlock Lv90); 武神槍 280 / 死者之岸 720 through their level tables',
    580: '龍翼滑翔 36951 is movement only and is not modelled (OPEN)',
    581: 'dragons_flight from drg.dragonfire_dive applyStatus fromLevel 92',
    582: 'drg.lance_barrage / drg.spiral_blow (evolutions)',
    583: 'starcross_ready from drg.stardiver applyStatus fromLevel 100 endsWith life_of_the_dragon',
    653: 'potencies through the level tables (Lv94 brackets)',
    641: 'role action 牽制 is not implemented (shared melee role table, OPEN)',
    642: 'melee.second_wind healPotency level table (Action 7541 [94-100] 800)',
}
kit['traits'] = [{'traitId': t['id'], 'name': t['name'], 'level': t['sheet']['level'],
                  'requiredQuestId': (t['sheet']['quest'] or {}).get('id', 0), 'effects': [], 'note': trait_notes.get(t['id'], '')}
                 for t in sorted(TRAITS.values(), key=lambda t: (t['sheet']['level'], t['id']))]
kit['autoRotation']['quality'] = ('kit-DRG e28: spec rotation Lv1-100 (data/jobs/e28-kits/DRG/drg.spec.json); rotation order web-informed '
                                  '(The Balance DRG basic guide), every value from the TC sheets')
dump(OUT / 'drg.kit.json', kit)

# ---------- curated (dispositions + draft-pool declarations the loader requires; the draft itself is inactive) ----------
cur = jl(ROOT / 'data/jobs/curated/drg.json')
impl = {a['sourceActionIds'][0]: a['id'] for a in drg_abilities}
pool_ids = {e['actionId'] for e in cur['draftPool']['entries']}
for d in cur['dispositions']:
    aid = d['actionId']
    if aid in impl and aid not in (16479, 25770) and d['disposition'] == 'keep' and 'not implemented' in d['reason']:
        d['reason'] = f'Implemented as {impl[aid]} by the e28 DRG kit (data/jobs/e28-kits/DRG); original kit only, the draft is inactive.'
    if aid in (16479, 25770):
        d['reason'] = f'Conditional follow-up under 龍眼; implemented as {impl[aid]} (kit project ability, never a draft card).'
for a in drg_abilities:
    aid = a['sourceActionIds'][0]
    if aid in (16479, 25770) or aid not in GEN or aid in pool_ids or a['id'].startswith('melee.'):
        continue
    if GEN[aid]['flags']['roleAction']:
        continue
    cur['draftPool']['entries'].append({'actionId': aid, 'reason': f"{GEN[aid]['name']} {aid} is implemented by {a['id']}.",
                                         'minPermanentLevel': level(aid), 'recommendedBuilds': []})
cur['draftPool']['entries'].sort(key=lambda e: (e['minPermanentLevel'], e['actionId']))
cur['notes'] = cur.get('notes', '') + ' | e28 kit-DRG: implemented Lv1-100 actions except 迴避跳躍 94 and 龍翼滑翔 36951 (movement).'
dump(OUT / 'drg.json', cur)

# ---------- spec rotation (master priority lists; brackets at every level where the owned set or a trait changes) ----------
LS = 'lnc.life_surge'
TT, VT, DIS, FT, CT = 'lnc.true_thrust', 'lnc.vorpal_thrust', 'lnc.disembowel', 'lnc.full_thrust', 'lnc.chaos_thrust'
DOT = 'chaos_thrust|chaotic_spring'
ST = [
    ('drg.drakesbane', ['combo.last:drg.fang_and_claw'], 64, 100),
    ('drg.drakesbane', ['combo.last:drg.wheeling_thrust'], 64, 100),
    ('drg.fang_and_claw', ['combo.last:' + FT], 56, 85),
    ('drg.fang_and_claw', ['combo.last:drg.heavens_thrust'], 86, 100),
    ('drg.wheeling_thrust', ['combo.last:' + CT], 58, 85),
    ('drg.wheeling_thrust', ['combo.last:drg.chaotic_spring'], 86, 100),
    ('drg.heavens_thrust', ['combo.last:' + VT], 86, 95),
    ('drg.heavens_thrust', ['combo.last:drg.lance_barrage'], 96, 100),
    (FT, ['combo.last:' + VT], 26, 85),
    ('drg.chaotic_spring', ['combo.last:' + DIS], 86, 95),
    ('drg.chaotic_spring', ['combo.last:drg.spiral_blow'], 96, 100),
    (CT, ['combo.last:' + DIS], 50, 85),
]
# second step of the 1-2-3 combo: the 開膛槍 side when 龍槍 (or the DoT from Lv50) runs out within one branch, else the 貫通刺 side
for starter in (TT, 'drg.raiden_thrust'):
    lo = 1 if starter == TT else 76
    ST += [
        ('drg.spiral_blow', ['combo.last:' + starter, 'status.self:power_surge remaining<=13'], 96, 100),
        ('drg.spiral_blow', ['combo.last:' + starter, 'status.target:' + DOT + ' remaining<=13'], 96, 100),
        (DIS, ['combo.last:' + starter, 'status.self:power_surge remaining<=13'], max(18, lo), 95),
        (DIS, ['combo.last:' + starter, 'status.target:' + DOT + ' remaining<=13'], max(50, lo), 95),
        ('drg.lance_barrage', ['combo.last:' + starter], 96, 100),
        (VT, ['combo.last:' + starter], max(4, lo), 95),
    ]
ST += [
    ('drg.raiden_thrust', ['status.self:draconian_fire'], 76, 100),
    (TT, [], 1, 100),
]
SOLO_RANGED = ('lnc.piercing_talon', ['not combat.in_melee_range'], 15, 100)
AOE = [
    ('drg.coerthan_torment', ['combo.last:drg.sonic_thrust'], 72, 100),
    ('drg.sonic_thrust', ['combo.last:drg.doom_spike'], 62, 100),
    ('drg.sonic_thrust', ['combo.last:drg.draconian_fury'], 82, 100),
    ('drg.draconian_fury', ['status.self:draconian_fire'], 82, 100),
    ('drg.doom_spike', [], 40, 100),
]
OGCD = [
    ('lnc.lance_charge', [], 30, 100),
    ('drg.battle_litany', [], 52, 100),
    ('drg.geirskogul', [], 60, 100),
    (LS, ['combo.last:drg.lance_barrage'], 96, 100),
    (LS, ['combo.last:' + VT], 26, 95),
    (LS, ['combo.last:drg.fang_and_claw', 'charges:' + LS + '>=2'], 88, 100),
    (LS, ['combo.last:drg.sonic_thrust', 'enemies.near.target(5)>=3'], 72, 100),
    (LS, ['combo.last:' + TT], 6, 25),
    ('drg.nastrond', [], 70, 100),
    ('drg.starcross', [], 100, 100),
    ('drg.stardiver', ['status.self:life_of_the_dragon'], 80, 100),
    ('drg.high_jump', [], 74, 100),
    ('drg.jump', [], 30, 73),
    ('drg.mirage_dive', [], 68, 100),
    ('drg.dragonfire_dive', [], 50, 100),
    ('drg.rise_of_the_dragon', [], 92, 100),
    ('drg.wyrmwind_thrust', ['gauge:firstmindsFocus>=2'], 90, 100),
]


def ab_level(i):
    return ALL[i]['minPermanentLevel']


def quest_lock(i):
    aid = ALL[i]['sourceActionIds'][0]
    return (sheet(aid).get('unlockLink') or 0) if aid in GEN else 0


changes = {1}
for lst in (ST, AOE, OGCD, [SOLO_RANGED]):
    for ident, _, lo, hi in lst:
        changes |= {max(lo, ab_level(ident)), hi + 1}
changes |= {54, 68, 70, 76, 82, 86, 88, 90, 92, 94, 96, 100}
changes = sorted(c for c in changes if 1 <= c <= 100)


def entries(lst, lv):
    out = []
    for ident, when, lo, hi in lst:
        if lo <= lv <= hi and ab_level(ident) <= lv:
            out.append({'do': ident, 'when': when, 'basis': 'kit-DRG web-informed order', 'action': ALL[ident]['sourceActionIds'][0],
                        'questLock': quest_lock(ident)})
    return out


spec_brackets = []
for k, lv in enumerate(changes):
    to = (changes[k + 1] - 1) if k + 1 < len(changes) else 100
    st = entries(ST + [SOLO_RANGED], lv)
    aoe = entries(AOE, lv)
    spec_brackets.append({'fromLevel': lv, 'toLevel': to, 'source': 'work/e27/lanes/kit-DRG/build_kit.py',
                          'fidelity': 'kit-DRG: values MEASURED (TC sheets), order web-informed (The Balance DRG basic guide)',
                          'fidelityGaps': [], 'aoeMinTargets': 3 if aoe else None, 'st': st, 'solo': None,
                          'ogcd': entries(OGCD, lv), 'soloOgcd': None, 'aoe': aoe})
# merge identical neighbours
merged = []
for b in spec_brackets:
    if merged and all(merged[-1][k] == b[k] for k in ('st', 'ogcd', 'aoe')) and b['fromLevel'] not in (50, 60, 70, 80, 90, 100):
        merged[-1]['toLevel'] = b['toLevel']
    else:
        merged.append(b)


# ---------- reference GCD model for the opener / loop (independent of the engine; checked against it by the test) ----------
def owned_at(lv):
    have = {i for i in ALL if ab_level(i) <= lv and (i in DRG_JOB['allowedSkillIds'] or i in allowed_add)}
    for i in list(have):
        for r in ALL[i].get('replaces', []):
            if ALL[i]['category'] == 'evolution':
                have.discard(r)
    return have


def simulate(lv, n=15):
    have = owned_at(lv)
    t, last, combo_until, seq = 0.0, None, -1, []
    st = {}  # status -> expiry
    for _ in range(n):
        ctx_status = {k for k, v in st.items() if v > t}
        rem = lambda s: max(0.0, st.get(s, 0) - t)
        pick = None
        for e in entries(ST + [SOLO_RANGED], lv):
            if e['do'] not in have:
                continue
            ok = True
            for w in e['when']:
                if w.startswith('combo.last:'):
                    ok &= last == w.split(':', 1)[1] and t < combo_until
                elif w.startswith('status.self:power_surge remaining<='):
                    ok &= rem('power_surge') <= float(w.split('<=')[1])
                elif w.startswith('status.target:'):
                    ok &= max(rem('chaos_thrust'), rem('chaotic_spring')) <= float(w.split('<=')[1])
                elif w == 'status.self:draconian_fire':
                    ok &= 'draconian_fire' in ctx_status
                elif w == 'not combat.in_melee_range':
                    ok &= False
                else:
                    raise SystemExit('reference model: unknown condition ' + w)
            if ok:
                pick = e['do']
                break
        a = ALL[pick]['gameplay']
        req = a.get('requiresStatus')
        if req:
            st.pop(req, None)
        after = a.get('comboAfter')
        after = [after] if isinstance(after, str) else (after or [])
        combo = last in after and t < combo_until
        if combo and a.get('comboApplyStatus'):
            s = a['comboApplyStatus']
            if s.get('fromLevel', 1) <= lv:
                st[s['id']] = t + s['seconds']
        seq.append(pick)
        last, combo_until = pick, t + 30
        t += 2.5
    return seq


for b in merged:
    if b['fromLevel'] in (1, 30, 50, 60, 70, 80, 90, 100) or b['fromLevel'] >= 30:
        b['oracle'] = {'model': 'build_kit.py simulate(): GCD order from the st list on a single boss in melee, no positional, 2.5 s GCD',
                       'opener': simulate(b['fromLevel'], 15)}
spec = {'schemaVersion': 1, 'job': 'DRG', 'rule': 'e22-spec-rotation-v1',
        'note': 'kit-DRG e28 (work/e27/lanes/kit-DRG/build_kit.py); loaded instead of data/jobs/spec-rotations/drg.json through '
                'E28Kits.Resolve when RULES_E28_KITS is not 0. Do not edit by hand.',
        'brackets': merged}
dump(OUT / 'drg.spec.json', spec)

# ---------- per-level ownership table (what the job owns at each level, from the sheets) ----------
levels = []
quests_seen = {}
for lv in range(1, 101):
    have = sorted(owned_at(lv), key=lambda i: (ab_level(i), i))
    levels.append({'level': lv, 'abilities': [{'id': i, 'action': ALL[i]['sourceActionIds'][0], 'name': ALL[i]['name'],
                                                'quest': quest_lock(i)} for i in have],
                   'traits': [t['id'] for t in TRAITS.values() if t['sheet']['level'] <= lv],
                   'gauges': ['firstmindsFocus'] if lv >= TRAITS[508]['sheet']['level'] else []})
not_modelled = []
for aid, a in sorted(GEN.items(), key=lambda p: (p[1]['sheet']['unlockLevel'], p[0])):
    if a['flags']['limitBreakTier']:
        continue
    if aid not in impl:
        not_modelled.append({'action': aid, 'name': a['name'], 'level': a['sheet']['unlockLevel'],
                             'reason': {94: 'movement (15 m back-jump); its 貫穿尖效果提高 grant is therefore never applied',
                                        36951: 'movement (dash to the target)'}.get(aid, 'role action outside this lane (shared melee role table)')})
dump(OUT / 'levels.json', {'schemaVersion': 1, 'job': 'DRG', 'source': SRC, 'note': 'ownership per level from the sheets (level only; '
                           'the quest column is Action.UnlockLink, owned only after that quest unless the host interim rule applies)',
                           'levels': levels, 'notModelled': not_modelled})
print('abilities', len(NEW), 'new', len(NEW_IDS), 'allowed+', len(allowed_add), 'bindings', len(bindings), 'brackets', len(merged))
