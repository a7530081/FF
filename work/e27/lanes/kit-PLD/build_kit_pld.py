"""E28 lane kit-PLD generator. Reads LOCAL sheet exports only (data/jobs/generated/{pld,gla}/{actions,traits,statuses}.json,
parsed from the installed TC 7.3 Action/Trait/Status sheets) and writes the new data files of the lane.

Usage: python -I -B -X utf8 build_kit_pld.py <repo root> <out dir>      (out dir = stage tree root; writes data/jobs/e28-kits/PLD/*)

Provenance labels used in the output:
  sheet      value read from the generated TC sheet export (Action / Trait / Status rows and their description text)
  derived    arithmetic on sheet values (for example MP cost = sheet cost x 100 x trait 207 -50%)
  web        the web only informed the ORDER of the rotation or an MP-restore amount the sheet text does not carry ("effect: restore MP")
  engine     internal state the engine needs (for example the Confiteor chain statuses) that is not a sheet row
"""
import json
import re
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]).resolve() / 'data/jobs/e28-kits/PLD'
out.mkdir(parents=True, exist_ok=True)
G = root / 'data/jobs/generated'


def load(job, name):
    return json.loads((G / job / (name + '.json')).read_text(encoding='utf8'))


actions = {a['id']: a for a in load('pld', 'actions')['actions']}
traits = {t['id']: t for t in load('pld', 'traits')['traits']}
gla_traits = {t['id']: t for t in load('gla', 'traits')['traits']}
statuses = {s['id']: s for s in load('pld', 'statuses')['statuses']}
SRC = 'data/jobs/generated/pld'


def sheet(i):
    return actions[i]['sheet']


def brackets(i):
    return actions[i]['parsed']['levelBrackets']


def val(i, level, key):
    for b in brackets(i):
        if b['fromLevel'] <= level <= b['toLevel'] and key in b['values']:
            return b['values'][key]['value']
    return None


def text_levels(i, pattern):
    """{fromLevel: number} for a regex with one group applied to each bracket text (the numbers the parser did not key)."""
    res = {}
    for b in brackets(i):
        m = re.search(pattern, b['text'])
        if m:
            res[str(b['fromLevel'])] = float(m.group(1))
    # collapse equal consecutive values
    keep, last = {}, None
    for k in sorted(res, key=int):
        if res[k] != last:
            keep[k] = res[k]
            last = res[k]
    return keep


def jint(d):
    return {k: (int(v) if float(v).is_integer() else v) for k, v in d.items()}


# ------------------------------------------------------------------------------------------------ statuses (ids -> engine status)
S = {
    'divine_might': dict(name='神聖魔法效果提高', sourceStatusId=2673, seconds=30),
    'requiescat': dict(name='安魂祈禱', sourceStatusId=1368, seconds=30, stacks=4),
    'confiteor_ready': dict(name='悔罪預備', sourceStatusId=3019, seconds=30),
    'sword_oath_ready': dict(name='贖罪劍預備', sourceStatusId=1902, seconds=30),
    'supplication_ready': dict(name='祈告劍預備', sourceStatusId=3827, seconds=30),
    'sepulchre_ready': dict(name='葬送劍預備', sourceStatusId=3828, seconds=30),
    'goring_blade_ready': dict(name='瀝血劍預備', sourceStatusId=3847, seconds=30),
    'blade_of_honor_ready': dict(name='榮耀之劍預備', sourceStatusId=3831, seconds=30),
}
for sid, d in S.items():
    assert d['sourceStatusId'] in statuses and statuses[d['sourceStatusId']]['name'] == d['name'], sid


def st(sid, seconds=None, target='self', **extra):
    d = {'id': sid, 'name': S[sid]['name'], 'sourceStatusId': S[sid]['sourceStatusId'], 'target': target,
         'seconds': S[sid]['seconds'] if seconds is None else seconds}
    if S[sid].get('stacks'):
        d['stacks'] = S[sid]['stacks']
    d.update(extra)
    return d


# internal chain state for the Confiteor chain: the sheet gives a combo predecessor (悔罪 -> 信念之劍 -> 真理之劍 -> 英勇之劍), but the
# engine's combo chain is a weaponskill chain (a weaponskill resets it, a spell does not). The chain is kept as a status instead.
CHAIN = {'blade_faith_ready': '信念之劍預備', 'blade_truth_ready': '真理之劍預備', 'blade_valor_ready': '英勇之劍預備'}


def chain(sid, seconds=30):
    return {'id': sid, 'name': CHAIN[sid], 'target': 'self', 'seconds': seconds, 'engineInternal': True}


def ability(aid, action, category, gameplay, tags, jobs=('PLD',), family=None, requires=None, e28=None, **extra):
    s = sheet(action)
    a = {'id': aid, 'name': actions[action]['name'], 'sourceActionIds': [action], 'sourceUnlockLevel': s['unlockLevel'],
         'iconId': s['icon']['id'], 'minPermanentLevel': s['unlockLevel'], 'category': category, 'jobIds': list(jobs)}
    if family:
        a['familyId'] = family
    if requires:
        a['requiresAll'] = requires
    a['tags'] = tags
    a['gameplay'] = gameplay
    if e28:
        a['e28'] = e28
    a.update(extra)
    return a


def spell_gameplay(action, potency_from, **k):
    s = sheet(action)
    g = {'potency': potency_from, 'castSeconds': s['castSeconds'], 'rangeMeters': 25}
    g.update(k)
    return g


def mana_from_sheet(action):
    c = sheet(action)['primaryCost']
    assert c and c['type'] == 3, action
    return c['value'] * 100


# potency by status, parsed from the bracket text (sheet): "神聖魔法效果提高中威力：400" / "安魂祈禱狀態中威力：600"
def status_potency(action, divine=True):
    r = []
    if divine:
        r.append({'status': 'divine_might', 'potencyByLevel': jint(text_levels(action, r'神聖魔法效果提高中威力：(\d+)'))})
    r.append({'status': 'requiescat', 'potencyByLevel': jint(text_levels(action, r'安魂祈禱狀態中威力：(\d+)'))})
    return r


def p0(action):
    return sheet(action)['unlockLevel']


def first_potency(action, key='potency'):
    return val(action, p0(action), key)


AREA = dict(radiusMeters=5, secondaryTargetMultiplier=0.4)   # 「對目標之外的敵人威力降低60%」 (sheet text of 悔罪 / 償贖劍 / 榮耀之劍)

catalog_abilities = []
A = catalog_abilities.append

# 王權劍 3539 (replaces 戰女神之怒 21 by trait 260 at Lv60; quest 67573)
A(ability('pld.royal_authority', 3539, 'active', {
    'element': 'physical', 'weaponskill': True, 'filler': True, 'potency': first_potency(3539), 'comboAfter': 'gla.riot_blade',
    'comboPotency': first_potency(3539, 'comboPotency'), 'rangeMeters': 3, 'castSeconds': 0,
    # level gated by trait seconds (kit traits 207 and 264): base 0 = no status; the trait sets 30 s
    'comboApplyStatus': [st('divine_might', 0), st('sword_oath_ready', 0)]},
    ['physical', 'melee', 'combo'], family='paladin.royal_authority', requires=['gla.riot_blade']))
A(ability('pld.atonement', 16460, 'active', {
    'element': 'physical', 'weaponskill': True, 'potency': first_potency(16460), 'rangeMeters': 3, 'castSeconds': 0, 'preservesCombo': True,
    'requiresStatus': 'sword_oath_ready', 'consumesStatus': 'sword_oath_ready', 'applyStatus': st('supplication_ready')},
    ['physical', 'melee'], family='paladin.atonement',
    e28={'restoreMana': [{'fromLevel': 76, 'fractionOfMax': 0.04, 'provenance': 'web (sheet text: 追加效果：恢復自身MP; amount not in the sheet)'}]}))
A(ability('pld.supplication', 36918, 'active', {
    'element': 'physical', 'weaponskill': True, 'potency': first_potency(36918), 'rangeMeters': 3, 'castSeconds': 0, 'preservesCombo': True,
    'requiresStatus': 'supplication_ready', 'consumesStatus': 'supplication_ready', 'applyStatus': st('sepulchre_ready')},
    ['physical', 'melee'], family='paladin.supplication',
    e28={'restoreMana': [{'fromLevel': 76, 'fractionOfMax': 0.04, 'provenance': 'web (amount)'}]}))
A(ability('pld.sepulchre', 36919, 'active', {
    'element': 'physical', 'weaponskill': True, 'potency': first_potency(36919), 'rangeMeters': 3, 'castSeconds': 0, 'preservesCombo': True,
    'requiresStatus': 'sepulchre_ready', 'consumesStatus': 'sepulchre_ready'},
    ['physical', 'melee'], family='paladin.sepulchre',
    e28={'restoreMana': [{'fromLevel': 76, 'fractionOfMax': 0.04, 'provenance': 'web (amount)'}]}))
A(ability('pld.goring_blade', 3538, 'active', {
    'element': 'physical', 'weaponskill': True, 'potency': first_potency(3538), 'rangeMeters': 3, 'castSeconds': 0, 'preservesCombo': True,
    'requiresStatus': 'goring_blade_ready', 'consumesStatus': 'goring_blade_ready'},
    ['physical', 'melee'], family='paladin.goring_blade'))

# 神聖魔法: 聖靈 7384 / 聖環 16458 (MP cost = sheet type 3 value x 100, halved by trait 207 at Lv64: e28.manaMultiplier)
A(ability('pld.holy_spirit', 7384, 'active', spell_gameplay(7384, first_potency(7384), manaCost=mana_from_sheet(7384)),
          ['magic', 'ranged', 'spell'], family='paladin.holy_spirit',
          e28={'manaMultiplierFromLevel': {'64': 0.5, 'source': 'trait 207 神聖魔法精通 (value -50)'},
               'instantWithStatus': ['divine_might', 'requiescat'], 'statusPotency': status_potency(7384),
               'healSelf': [{'fromLevel': 84, 'potency': 400, 'source': 'trait 414 / sheet text 恢復力：400'}]}))
A(ability('pld.holy_circle', 16458, 'active', spell_gameplay(16458, first_potency(16458), manaCost=mana_from_sheet(16458),
                                                               areaCenteredOnCaster=True, radiusMeters=5, rangeMeters=0),
          ['magic', 'area', 'spell'], family='paladin.holy_circle',
          e28={'manaMultiplierFromLevel': {'64': 0.5, 'source': 'trait 207 神聖魔法精通 (value -50)'},
               'instantWithStatus': ['divine_might', 'requiescat'], 'statusPotency': status_potency(16458),
               'healSelf': [{'fromLevel': 84, 'potency': 400, 'source': 'trait 414 / sheet text'}]}))

# 安魂祈禱 7383 -> 絕對統治 36921 (trait 565 at Lv96)
REQ_STATUSES = [st('requiescat'), st('confiteor_ready', 0)]
A(ability('pld.requiescat', 7383, 'active', {
    'ogcd': True, 'potency': first_potency(7383), 'rangeMeters': 3, 'castSeconds': 0, 'cooldownSeconds': sheet(7383)['recastSeconds'],
    'applyStatus': REQ_STATUSES}, ['magic', 'burst'], family='paladin.requiescat', e28={'supersededAtLevel': 96, 'supersededBy': 'pld.imperator',
                                                                                    'supersedeSource': 'trait 565 安魂祈禱精通'}))
A(ability('pld.imperator', 36921, 'active', {
    'ogcd': True, 'potency': first_potency(36921), 'rangeMeters': 25, 'castSeconds': 0, 'cooldownSeconds': sheet(36921)['recastSeconds'],
    **AREA, 'applyStatus': [st('requiescat'), st('confiteor_ready')]},
    ['magic', 'burst', 'area'], family='paladin.requiescat'))
A(ability('pld.confiteor', 16459, 'active', {
    'potency': first_potency(16459), 'castSeconds': 0, 'rangeMeters': 25, 'manaCost': mana_from_sheet(16459), **AREA,
    'requiresStatus': 'confiteor_ready', 'consumesStatus': 'confiteor_ready', 'applyStatus': chain('blade_faith_ready')},
    ['magic', 'area'], family='paladin.confiteor',
    e28={'manaMultiplierFromLevel': {'64': 0.5, 'source': 'trait 207'}, 'statusPotency': status_potency(16459, divine=False),
         'consumeStacks': ['requiescat'], 'healSelf': [{'fromLevel': 84, 'potency': 400, 'source': 'trait 414 / sheet text'}]}))
for aid, act, need, nxt in (('pld.blade_of_faith', 25748, 'blade_faith_ready', 'blade_truth_ready'),
                            ('pld.blade_of_truth', 25749, 'blade_truth_ready', 'blade_valor_ready'),
                            ('pld.blade_of_valor', 25750, 'blade_valor_ready', None)):
    g = {'potency': first_potency(act), 'castSeconds': 0, 'rangeMeters': 25, 'manaCost': mana_from_sheet(act), **AREA,
         'requiresStatus': need, 'consumesStatus': need}
    if nxt:
        g['applyStatus'] = chain(nxt)
    else:
        g['applyStatus'] = st('blade_of_honor_ready', 0)   # 30 s from Lv100 by trait 566 (statusSeconds)
    A(ability(aid, act, 'active', g, ['magic', 'area'], family='paladin.' + aid[4:],
              e28={'manaMultiplierFromLevel': {'64': 0.5, 'source': 'trait 207'}, 'statusPotency': status_potency(act, divine=False),
                   'consumeStacks': ['requiescat'], 'healSelf': [{'fromLevel': 84, 'potency': 400, 'source': 'trait 414 / sheet text'}]}))
A(ability('pld.blade_of_honor', 36922, 'active', {
    'ogcd': True, 'potency': first_potency(36922), 'castSeconds': 0, 'rangeMeters': 25, **AREA, 'cooldownSeconds': sheet(36922)['recastSeconds'],
    'requiresStatus': 'blade_of_honor_ready', 'consumesStatus': 'blade_of_honor_ready'}, ['magic', 'area'], family='paladin.blade_of_honor'))

# oGCD: 償贖劍 25747 (replaces 深奧之靈 29 by trait 415 at Lv86), 調停 16461 (dash, 2 charges)
A(ability('pld.expiacion', 25747, 'active', {
    'ogcd': True, 'potency': first_potency(25747), 'castSeconds': 0, 'rangeMeters': 3, 'cooldownSeconds': sheet(25747)['recastSeconds'], **AREA},
    ['physical', 'melee', 'area'], family='paladin.spirits_within',
    e28={'restoreMana': [{'fromLevel': 86, 'fractionOfMax': 0.05, 'provenance': 'web (amount)'}]}))
A(ability('pld.intervene', 16461, 'active', {
    'ogcd': True, 'potency': first_potency(16461), 'castSeconds': 0, 'rangeMeters': 20, 'maxCharges': 2,
    'cooldownSeconds': sheet(16461)['recastSeconds'], 'gapCloser': True, 'gapCloserStopMeters': 2},
    ['physical', 'melee', 'gap-closer'], family='paladin.intervene'))

# tactical / defensive actions the engine can express
A(ability('pld.holy_sheltron', 25746, 'tactical', {
    'ogcd': True, 'cooldownSeconds': sheet(25746)['recastSeconds'], 'gaugeCost': {'oath': 50},
    'applyStatus': [{'id': 'holy_sheltron', 'name': '聖盾陣', 'sourceStatusId': 2674, 'target': 'self', 'seconds': 8, 'damageTakenMultiplier': 0.85},
                    {'id': 'knights_resolve', 'name': '騎士的堅守', 'sourceStatusId': 2675, 'target': 'self', 'seconds': 4, 'damageTakenMultiplier': 0.85},
                    {'id': 'knights_benediction', 'name': '騎士的加護', 'sourceStatusId': 2676, 'target': 'self', 'seconds': 12, 'hotPotency': 250}]},
    ['tank', 'defense', 'gauge'], e28={'supersededAtLevel': 82, 'supersededBy': 'pld.holy_sheltron'}))
A(ability('pld.guardian', 36920, 'tactical', {
    'ogcd': True, 'cooldownSeconds': sheet(36920)['recastSeconds'],
    'applyStatus': {'id': 'guardian', 'name': '極致防禦', 'sourceStatusId': 3829, 'target': 'self', 'seconds': 15, 'damageTakenMultiplier': 0.6,
                    'shieldPotency': 1000}}, ['tank', 'defense']))
A(ability('pld.divine_veil', 3540, 'tactical', {
    'ogcd': True, 'cooldownSeconds': sheet(3540)['recastSeconds'],
    'applyStatus': {'id': 'divine_veil', 'name': '聖光幕簾', 'sourceStatusId': 1362, 'target': 'party', 'radiusMeters': 30, 'seconds': 30, 'shieldFraction': 0.1}},
    ['tank', 'defense', 'party']))
A(ability('pld.intervention', 7382, 'tactical', {
    'ogcd': True, 'cooldownSeconds': sheet(7382)['recastSeconds'], 'gaugeCost': {'oath': 50}, 'requiresAllyTarget': True, 'rangeMeters': 30,
    'applyStatus': {'id': 'intervention', 'name': '干預', 'sourceStatusId': 1174, 'target': 'ally', 'seconds': 6, 'damageTakenMultiplier': 0.9}},
    ['tank', 'defense', 'ally']))
A(ability('pld.clemency', 3541, 'active', {
    'healPotency': val(3541, 58, 'healPotency') or 1000, 'castSeconds': sheet(3541)['castSeconds'], 'rangeMeters': 30, 'manaCost': mana_from_sheet(3541)},
    ['magic', 'heal', 'spell'], family='paladin.clemency',
    e28={'manaMultiplierFromLevel': {'64': 0.5, 'source': 'trait 207'}}))

# patches to the abilities that already exist in data/jobs/gladiator-starter.json (applied by the materializer, never by this patch)
ability_patches = {
    'gla.rage_of_halone': {'e28': {'supersededAtLevel': 60, 'supersededBy': 'pld.royal_authority', 'supersedeSource': 'trait 260 戰女神之怒精通'}},
    'pld.spirits_within': {'e28': {'supersededAtLevel': 86, 'supersededBy': 'pld.expiacion', 'supersedeSource': 'trait 415 深奧之靈精通',
                                   'restoreMana': [{'fromLevel': 58, 'fractionOfMax': 0.05, 'provenance': 'web (trait 246 騎士精神: 暴亂劍與深奧之靈可恢復MP; amount)'}]}},
    'pld.sheltron': {'e28': {'supersededAtLevel': 82, 'supersededBy': 'pld.holy_sheltron', 'supersedeSource': 'trait 412 盾陣精通'}},
    'gla.sentinel': {'e28': {'supersededAtLevel': 92, 'supersededBy': 'pld.guardian', 'supersedeSource': 'trait 564 預警精通'}},
    'gla.riot_blade': {'e28': {'restoreMana': [{'fromLevel': 58, 'fractionOfMax': 0.10, 'comboOnly': True,
                                                'provenance': 'web (trait 246 騎士精神 says 恢復MP; amount)'}]}},
    'pld.prominence': {'e28': {'restoreMana': [{'fromLevel': 72, 'fractionOfMax': 0.05, 'comboOnly': True,
                                                'provenance': 'web (trait 261 sheet text 連擊成功：恢復自身MP; amount)'}]},
                       'gameplay.comboApplyStatus': [st('divine_might', 0)]},
    'gla.fight_or_flight': {'gameplay.applyStatus.append': st('goring_blade_ready', 0)},
    'gla.circle_of_scorn': {'gameplay.applyStatus': {'id': 'circle_of_scorn_dot', 'name': '持續傷害', 'sourceStatusId': 2935, 'target': 'target',
                                                     'seconds': 15, 'dotPotency': 30}},
}

# ------------------------------------------------------------------------------------------------ kit (resources, traits, bindings)
bind_keys = {}
for a in catalog_abilities:
    g = a['gameplay']
    keys = {}
    if 'potency' in g:
        keys['potency'] = 'potency'
    if 'comboPotency' in g:
        keys['comboPotency'] = 'comboPotency'
    if 'healPotency' in g:
        keys['healPotency'] = 'healPotency'
    if keys:
        bind_keys[a['id']] = (a['sourceActionIds'][0], keys)
# only bind a key when every bracket of the sheet action carries a parsed value of that key (the loader E-value check needs a flat value too)
bindings = []
for aid, (act, keys) in bind_keys.items():
    ok = {k: v for k, v in keys.items() if all(v in b['values'] for b in brackets(act))}
    if ok:
        bindings.append({'abilityId': aid, 'actionId': act, 'keys': ok})

TR = lambda tid, level, effects, note, quest=0: {'traitId': tid, 'name': traits[tid]['name'], 'level': level, 'requiredQuestId': quest, 'effects': effects, 'note': note}
kit_traits = [
    TR(207, 64, [{'abilityId': 'pld.royal_authority', 'key': 'statusSeconds:divine_might', 'value': 30}], 'sheet 207: MP -50% for spells (e28.manaMultiplierFromLevel) and 王權劍 combo grants 神聖魔法效果提高 30 s'),
    TR(261, 72, [{'abilityId': 'pld.prominence', 'key': 'statusSeconds:divine_might', 'value': 30}], 'sheet 261: 日珥斬 combo grants 神聖魔法效果提高 30 s and restores MP'),
    TR(264, 76, [{'abilityId': 'pld.royal_authority', 'key': 'statusSeconds:sword_oath_ready', 'value': 30}], 'sheet 264: 王權劍 combo grants 贖罪劍預備 30 s'),
    TR(665, 54, [{'abilityId': 'gla.fight_or_flight', 'key': 'statusSeconds:goring_blade_ready', 'value': 30}], 'sheet 665: 戰逃反應 grants 瀝血劍預備 30 s', quest=67570),
    TR(263, 80, [{'abilityId': 'pld.requiescat', 'key': 'statusSeconds:confiteor_ready', 'value': 30}], 'sheet 263: 安魂祈禱 grants 悔罪預備 30 s (絕對統治 carries it in its own status list)'),
    TR(566, 100, [{'abilityId': 'pld.blade_of_valor', 'key': 'statusSeconds:blade_of_honor_ready', 'value': 30}], 'sheet 566: 英勇之劍 grants 榮耀之劍預備 30 s'),
    TR(262, 74, [{'abilityId': 'pld.sheltron', 'key': 'statusSeconds:sheltron', 'value': 6}], 'sheet 262: 盾陣 lasts 6 s'),
    TR(413, 82, [{'abilityId': 'pld.intervention', 'key': 'statusSeconds:intervention', 'value': 8}], 'sheet 413: 干預 lasts 8 s (and adds 騎士的堅守 / 騎士的加護 on the target: not modelled)'),
    TR(246, 58, [], 'sheet 246: 暴亂劍 and 深奧之靈 restore MP (e28.restoreMana)'),
    TR(414, 84, [], 'sheet 414: 聖靈, 聖環 and 悔罪 restore 400 HP potency to self (e28.healSelf)'),
    TR(504, 84, [], 'sheet 504: potencies listed in the action brackets (levelBindings carry them)'),
    TR(650, 94, [], 'sheet 650: potencies listed in the action brackets'),
    TR(260, 60, [], 'sheet 260: 戰女神之怒 becomes 王權劍 (e28.supersededAtLevel)', quest=67573),
    TR(412, 82, [], 'sheet 412: 盾陣 becomes 聖盾陣'),
    TR(415, 86, [], 'sheet 415: 深奧之靈 becomes 償贖劍'),
    TR(564, 92, [], 'sheet 564: 預警 becomes 極致防禦'),
    TR(565, 96, [], 'sheet 565: 安魂祈禱 becomes 絕對統治'),
    TR(416, 88, [], 'sheet 416: 聖光幕簾 also heals 400 (not modelled)'),
]
for t in kit_traits:
    assert t['traitId'] in traits, t
    assert traits[t['traitId']]['sheet']['level'] == t['level'], (t['traitId'], traits[t['traitId']]['sheet']['level'])

# ------------------------------------------------------------------------------------------------ AoE breakpoints from sheet potency arithmetic
def pot(i, level, key='potency'):
    return val(i, level, key)


def st_cycle(level):
    xs = [pot(9, level)]
    if level >= 4:
        xs.append(pot(15, level, 'comboPotency'))
    if level >= 60:
        xs.append(pot(3539, level, 'comboPotency'))
    elif level >= 26:
        xs.append(pot(21, level, 'comboPotency'))
    if level >= 76:
        xs += [pot(16460, level), pot(36918, level), pot(36919, level)]
    if level >= 64:
        xs.append(pot(7384, level) + (100 if level < 84 else 100))  # divine might adds the sheet difference (400-300 etc) approximately
    return sum(xs) / len(xs)


def aoe_cycle(level):
    xs = [pot(7381, level)]
    if level >= 40:
        xs.append(pot(16457, level, 'comboPotency'))
    if level >= 72:
        xs.append(val(16458, level, 'potency') * 2.5)    # 聖環 under 神聖魔法效果提高: 250 vs base 100
    return sum(xs) / len(xs)


def breakpoint(level):
    for n in range(1, 9):
        if aoe_cycle(level) * n > st_cycle(level):
            return n
    return 9


# ------------------------------------------------------------------------------------------------ spec rotation brackets
def E(do, when=(), basis='web-informed order (local potencies)'):
    aid = {a['id']: a for a in catalog_abilities}.get(do)
    action = aid['sourceActionIds'][0] if aid else EXISTING[do]
    return {'do': do, 'when': list(when), 'basis': basis, 'action': action, 'questLock': QUEST.get(action, 0)}


EXISTING = {'gla.fast_blade': 9, 'gla.fight_or_flight': 20, 'gla.riot_blade': 15, 'gla.total_eclipse': 7381, 'gla.shield_lob': 24,
            'gla.rage_of_halone': 21, 'gla.circle_of_scorn': 23, 'pld.spirits_within': 29, 'pld.prominence': 16457}
QUEST = {i: (actions[i]['sheet']['unlockLink'] or 0) for i in actions}
UNOWNED_SENTINEL = None

BR = [(1, 1), (2, 3), (4, 5), (6, 25), (26, 29), (30, 39), (40, 49), (50, 53), (54, 59), (60, 63), (64, 65), (66, 67), (68, 71), (72, 75), (76, 79),
      (80, 83), (84, 85), (86, 89), (90, 93), (94, 95), (96, 99), (100, 100)]
brs = []
for lo, hi in BR:
    L = lo
    st_l, og, ao = [], [], []
    owned = lambda action: sheet(action)['unlockLevel'] <= L
    # ---- GCD single target (first matching entry fires)
    if L >= 100:
        pass
    if L >= 90:
        st_l += [E('pld.blade_of_valor', ['status.self:blade_valor_ready']), E('pld.blade_of_truth', ['status.self:blade_truth_ready']),
                 E('pld.blade_of_faith', ['status.self:blade_faith_ready'])]
    if L >= 80:
        st_l.append(E('pld.confiteor', ['status.self:confiteor_ready', 'afford:pld.confiteor']))
    if L >= 54:
        st_l.append(E('pld.goring_blade', ['status.self:goring_blade_ready']))
    if L >= 76:
        st_l += [E('pld.sepulchre', ['status.self:sepulchre_ready']), E('pld.supplication', ['status.self:supplication_ready']),
                 E('pld.atonement', ['status.self:sword_oath_ready'])]
    if L >= 64:
        st_l.append(E('pld.holy_spirit', ['status.self:divine_might', 'afford:pld.holy_spirit']))
    if L >= 60:
        st_l.append(E('pld.royal_authority', ['combo.last:gla.riot_blade']))
    elif L >= 26:
        st_l.append(E('gla.rage_of_halone', ['combo.last:gla.riot_blade']))
    if L >= 4:
        st_l.append(E('gla.riot_blade', ['combo.last:gla.fast_blade']))
    st_l.append(E('gla.fast_blade'))
    # ---- oGCD
    if L >= 2:
        og.append(E('gla.fight_or_flight', ['target.ttk>=15']))
    if L >= 96:
        og.append(E('pld.imperator', ['status.self:fight_or_flight']))
        og.append(E('pld.imperator', ['cooldown.remaining:gla.fight_or_flight>=15']))
    elif L >= 68:
        og.append(E('pld.requiescat', ['status.self:fight_or_flight']))
        og.append(E('pld.requiescat', ['cooldown.remaining:gla.fight_or_flight>=15']))
    if L >= 100:
        og.append(E('pld.blade_of_honor', ['status.self:blade_of_honor_ready']))
    if L >= 66:
        og.append(E('pld.intervene', ['status.self:fight_or_flight', 'charges:pld.intervene>=1']))
    if L >= 86:
        og.append(E('pld.expiacion'))
    elif L >= 30:
        og.append(E('pld.spirits_within'))
    if L >= 50:
        og.append(E('gla.circle_of_scorn'))
    # ---- AoE list
    if L >= 90:
        ao += [E('pld.blade_of_valor', ['status.self:blade_valor_ready']), E('pld.blade_of_truth', ['status.self:blade_truth_ready']),
               E('pld.blade_of_faith', ['status.self:blade_faith_ready'])]
    if L >= 80:
        ao.append(E('pld.confiteor', ['status.self:confiteor_ready', 'afford:pld.confiteor']))
    if L >= 72:
        ao.append(E('pld.holy_circle', ['status.self:divine_might', 'afford:pld.holy_circle']))
    if L >= 40:
        ao.append(E('pld.prominence', ['combo.last:gla.total_eclipse']))
    if L >= 6:
        ao.append(E('gla.total_eclipse'))
    ao += [x for x in st_l if x['do'] in ('gla.riot_blade', 'gla.fast_blade')]
    if L >= 6:
        # the AoE list starts only when n targets are near; singles at the end so the actor never idles
        pass
    n = breakpoint(L) if L >= 6 else None
    brs.append({'fromLevel': lo, 'toLevel': hi, 'source': 'e28-kit-PLD (%d-%d)' % (lo, hi), 'fidelity': 'rules-level, web-informed order; potencies from the local sheet',
                'fidelityGaps': [], 'aoeMinTargets': n if (n and n <= 8) else None, 'st': st_l, 'solo': None, 'ogcd': og, 'soloOgcd': None, 'aoe': ao})

# ------------------------------------------------------------------------------------------------ write
def wr(name, obj):
    (out / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1) + '\n', encoding='utf8', newline='\n')


# 1. per-action facts
facts = []
for i, a in sorted(actions.items(), key=lambda kv: (kv[1]['sheet']['unlockLevel'], kv[0])):
    s = a['sheet']
    if s['actionCategory']['id'] == 9:
        continue
    cost = {}
    for k in ('primaryCost', 'secondaryCost'):
        c = s[k]
        if c:
            cost[k] = {'type': c['type'], 'value': c['value'], 'meaning': c.get('interpretation')}
    facts.append({
        'actionId': i, 'name': a['name'], 'owner': a['owner']['abbr'] or ('role' if a['flags']['roleAction'] else None), 'unlockLevel': s['unlockLevel'],
        'unlockQuest': ({'id': s['unlockLink'], 'name': s['unlockQuest']['name']} if s['unlockLink'] else None),
        'gcd': s['gcd'], 'castSeconds': s['castSeconds'], 'recastSeconds': s['recastSeconds'], 'cooldownGroup': s['cooldownGroup'],
        'maxCharges': s['maxCharges'], 'rangeMeters': s['rangeMeters'], 'effectRangeMeters': s['effectRangeMeters'],
        'comboPredecessor': (s['comboPredecessor'] or {}).get('name'), 'procStatus': (s['procStatus'] or {}).get('name'), 'costs': cost,
        'brackets': [{'fromLevel': b['fromLevel'], 'toLevel': b['toLevel'], 'text': b['text'].replace('\n', ' | '),
                      'values': {k: v['value'] for k, v in b['values'].items()}} for b in a['parsed']['levelBrackets']],
        'source': SRC + '/actions.json#' + str(i), 'provenance': 'sheet'})
wr('actions.json', {'schema': 'e28-kit-actions/1', 'job': 'PLD', 'note': 'GLA 1-29 + PLD 30-100 (+ role actions); every row read from the TC 7.3 sheet export. costs: type 3 = MP/100, 41 = 忠義 (oath), 62/63 = trait id, 32 = status id.', 'actions': facts})

tfacts = []
for tid, t in sorted({**gla_traits, **traits}.items(), key=lambda kv: (kv[1]['sheet']['level'], kv[0])):
    tfacts.append({'traitId': tid, 'name': t['name'], 'level': t['sheet']['level'], 'quest': (t['sheet']['quest'] or {}).get('id'), 'description': t['description'].replace('\n', ' / '),
                   'engineEffect': next((k['note'] for k in kit_traits if k['traitId'] == tid), None), 'source': SRC + '/traits.json#' + str(tid), 'provenance': 'sheet'})
wr('traits.json', {'schema': 'e28-kit-traits/1', 'job': 'PLD', 'traits': tfacts})

wr('gauges.json', {
    'schema': 'e28-kit-gauges/1', 'job': 'PLD',
    'gauges': [
        {'id': 'oath', 'name': '忠義', 'maximum': 100, 'unlockLevel': 35, 'unlockQuest': 66592, 'gainPerAutoAttack': 5, 'spenders': {'盾陣 3542 / 聖盾陣 25746': 50, '干預 7382': 50, '保護 27': 50},
         'source': 'trait 209 忠義精通 (發動時獲得5點忠義量值 / 自動攻擊命中時); costs = Action primaryCost type 41', 'provenance': 'sheet', 'engine': 'existing resource oath in data/jobs/curated/pld.kit.json'},
        {'id': 'mana', 'name': 'MP', 'maximum': 10000, 'provenance': 'engine default (CombatWorld ActorState.MaxMana); the sheet has no MP column in the local export',
         'regeneration': 'ManaPerThreeSeconds 200 (the project value of the other starting classes); INFERRED for PLD', 'restoredBy': {
            '暴亂劍 (combo)': ['Lv58 trait 246', 'web 1000'], '日珥斬 (combo)': ['Lv72 trait 261', 'web 500'], '深奧之靈/償贖劍': ['Lv58 trait 246 / Lv86', 'web 500'],
            '贖罪劍/祈告劍/葬送劍': ['Lv76 sheet text 恢復自身MP', 'web 400'], 'costs': 'sheet type 3 value x 100 (聖靈/聖環/悔罪/信念/真理/英勇 2000, 深仁厚澤 4000), halved by trait 207 from Lv64'}},
    ],
    'statuses': [{'id': k, 'sheetName': v['name'], 'sourceStatusId': v['sourceStatusId'], 'seconds': v['seconds'], 'stacks': v.get('stacks', 1), 'provenance': 'sheet (status row + action text)'} for k, v in S.items()] +
    [{'id': k, 'sheetName': v, 'seconds': 30, 'provenance': 'engine (internal Confiteor chain state; sheet gives a combo predecessor instead)'} for k, v in CHAIN.items()],
    'stackRules': {'requiescat': '4 stacks, 30 s; 聖靈/聖環 under it, 悔罪 and the blades each spend one (web-informed; sheet: 聖靈威力 600 when 安魂祈禱 and 神聖魔法效果提高 coexist the latter applies first)',
                   'divine_might': '30 s, one use by 聖靈 or 聖環 (sheet 2673)'}})

wr('catalog.json', {'schemaVersion': 1, 'sourceClientVersion': '2026.11.05.0000.0000', 'note': 'E28 kit-PLD abilities for PLD Lv52-100 as engine catalog entries. New ids only. The "e28" object on an ability is extension data read by src/Reimagined.Combat/PaladinKit.cs (hooks) and ignored by the loader.',
                    'jobs': [], 'abilities': catalog_abilities, 'builds': []})
wr('kit-overlay.json', {
    'schema': 'e28-kit-overlay/1', 'job': 'PLD',
    'allowedSkillIds': [a['id'] for a in catalog_abilities if a['category'] == 'active'],
    'requiredRoleAbilityIds': [a['id'] for a in catalog_abilities if a['category'] == 'tactical'],
    'jobPatch': {'manaPerThreeSeconds': 200},
    'manifestFile': 'e28-kits/PLD/catalog.json',
    'abilityPatches': ability_patches,
    'projectAbilitiesNotPool': [a['id'] for a in catalog_abilities if a['category'] == 'active'],
    'dispositionChanges': {
        '3538': 'keep', '7384': 'keep', '3539': 'keep', '16460': 'keep', '16458': 'keep', '7383': 'keep', '16459': 'keep', '25747': 'keep', '16461': 'keep',
        '36921': 'keep', '3541': 'keep', '36918': 'not-applicable', '36919': 'not-applicable', '25748': 'not-applicable', '25749': 'not-applicable',
        '25750': 'not-applicable', '36922': 'not-applicable'},
    'levelBindings': bindings,
    'traits': kit_traits,
    'notImplemented': [
        {'actionId': 27, 'name': '保護', 'reason': 'redirect of damage to the tank: no engine mechanic'},
        {'actionId': 7385, 'name': '武裝戍衛', 'reason': 'rear cone, 100% block, party mitigation, cancelled by action or movement: no cone or stance-cancel mechanic'}]})
wr('spec-rotations.json', {'schemaVersion': 1, 'job': 'PLD', 'rule': 'e28-kit-PLD-v1',
                           'note': 'Level-bracketed automatic rotation (single target and AoE; opener = the first entries that fire). Order web-informed (The Balance PLD guides); every action id, potency, recast, cast and unlock level from the local sheet.',
                           'brackets': brs})
print('abilities', len(catalog_abilities), 'bindings', len(bindings), 'brackets', len(brs), 'facts', len(facts), 'traits', len(tfacts))
for b in brs:
    print(b['fromLevel'], b['toLevel'], 'aoe>=', b['aoeMinTargets'], len(b['st']), len(b['ogcd']), len(b['aoe']))
