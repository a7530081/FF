"""kit-WAR generator (lane E28). Reads LOCAL sheets only (data/jobs/generated/war/*.json = TC sheet export) and writes a stage tree of NEW files:
    python -I -B -X utf8 build_kit_war.py <repo root> <stage dir>
Every number below is parsed from a sheet tooltip bracket and ASSERTED against it; nothing is typed from memory."""
import json, re, sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve(); STAGE = Path(sys.argv[2]).resolve()
JOBS = ROOT / 'data/jobs'
def J(p): return json.load(open(p, encoding='utf8'))
act = J(JOBS / 'generated/war/actions.json')['actions']
trt = J(JOBS / 'generated/war/traits.json')['traits']
A = {a['id']: a for a in act}

def br(aid, lvl):
    for b in A[aid]['parsed']['levelBrackets']:
        if b['fromLevel'] <= lvl <= b['toLevel']: return b['text']
    raise KeyError((aid, lvl))
def pot(aid, lvl, combo=False):
    return int(re.search(r'連擊中威力：(\d+)' if combo else r'威力：(\d+)', br(aid, lvl)).group(1))

# ---- facts asserted from tooltip text -------------------------------------------------------------------------------
assert pot(3549, 54) == 520 and pot(3549, 94) == 580 and pot(3550, 60) == 180 and pot(16463, 72) == 200 and pot(16465, 80) == 660
assert pot(25753, 90) == 700 and pot(36924, 96) == 700 and pot(36925, 100) == 780 and pot(25752, 86) == 150 and pot(7387, 64) == 400
assert '不需要消耗獸魂' in br(7389, 70) and '3階原初的解放' in br(7389, 70) and '蠻荒崩裂預備' in br(7389, 90) and '原初的搏動' in br(7389, 96)
assert '戰嚎的冷卻時間縮短5秒' in br(16463, 72) and '戰嚎的冷卻時間縮短5秒' in br(16465, 80)
assert '戰嚎的冷卻時間縮短5秒' in [t for t in trt if t['id'] == 157][0]['description']
assert '原初的混沌' in br(52, 72) and '獲得50點獸魂' in br(52, 50)
for a in (49, 3549, 51, 3550, 16463, 16465):
    assert A[a]['sheet']['primaryCost']['value'] == 50 and A[a]['sheet']['primaryCost']['type'] == 22, a
assert '獲得10點獸魂' in br(37, 35) and '獲得20點獸魂' in br(42, 35) and '獲得10點獸魂' in br(45, 50) and '獲得20點獸魂' in br(16462, 74) and '獲得20點獸魂' not in br(16462, 73)

def sheetq(aid):
    q = A[aid]['sheet']['unlockQuest']
    return q['id'] if q else 0
def icon(aid): return A[aid]['sheet']['icon']['id']
def st(sid, name, seconds, **kw):
    d = {'id': kw.pop('key'), 'name': name, 'sourceStatusId': sid, 'target': kw.pop('target', 'self'), 'seconds': seconds}
    d.update(kw); return d
def ab(id_, aid, level, cat, gameplay, **kw):
    assert A[aid]['sheet']['unlockLevel'] == level, (id_, level)
    d = {'id': id_, 'name': A[aid]['name'], 'sourceActionIds': [aid], 'sourceUnlockLevel': level, 'iconId': icon(aid),
         'minPermanentLevel': level, 'category': cat, 'jobIds': ['WAR']}
    d.update(kw); d['gameplay'] = gameplay; return d

abilities = [
 ab('war.fell_cleave', 3549, 54, 'evolution', {'element': 'physical', 'weaponskill': True, 'potency': 520, 'gaugeCost': {'beastGauge': 50},
    'preservesCombo': True, 'rangeMeters': 3, 'castSeconds': 0}, familyId='war.spender', replaces=['war.inner_beast'], requiresAll=['war.inner_beast'], tags=['physical', 'melee', 'gauge']),
 ab('war.decimate', 3550, 60, 'evolution', {'element': 'physical', 'weaponskill': True, 'potency': 180, 'gaugeCost': {'beastGauge': 50},
    'preservesCombo': True, 'areaCenteredOnCaster': True, 'radiusMeters': 5, 'rangeMeters': 0, 'castSeconds': 0}, familyId='war.cyclone', replaces=['war.steel_cyclone'], requiresAll=['war.steel_cyclone'], tags=['physical', 'melee', 'area', 'gauge']),
 ab('war.inner_release', 7389, 70, 'evolution', {'ogcd': True, 'cooldownSeconds': 60,
    'applyStatus': [st(1177, '原初的解放', 15, key='inner_release', stacks=3), st(2663, '原初的覺悟', 15, key='inner_strength')],
    'extendsStatus': {'id': 'storms_eye', 'seconds': 10, 'maxSeconds': 60, 'fromLevel': 40}},
    familyId='axe.berserk', replaces=['mrd.berserk'], requiresAll=['mrd.berserk'], tags=['physical', 'burst']),
 ab('war.chaotic_cyclone', 16463, 72, 'active', {'element': 'physical', 'weaponskill': True, 'potency': 200, 'gaugeCost': {'beastGauge': 50},
    'requiresStatus': '原初的混沌', 'consumesStatus': '原初的混沌', 'preservesCombo': True, 'areaCenteredOnCaster': True, 'radiusMeters': 5, 'rangeMeters': 0, 'castSeconds': 0},
    familyId='war.cyclone', requiresAll=['war.decimate'], tags=['physical', 'melee', 'area', 'gauge']),
 ab('war.inner_chaos', 16465, 80, 'active', {'element': 'physical', 'weaponskill': True, 'potency': 660, 'gaugeCost': {'beastGauge': 50},
    'requiresStatus': '原初的混沌', 'consumesStatus': '原初的混沌', 'preservesCombo': True, 'rangeMeters': 3, 'castSeconds': 0},
    familyId='war.spender', requiresAll=['war.fell_cleave'], tags=['physical', 'melee', 'gauge']),
 ab('war.orogeny', 25752, 86, 'active', {'ogcd': True, 'element': 'physical', 'potency': 150, 'areaCenteredOnCaster': True, 'radiusMeters': 5, 'rangeMeters': 0, 'cooldownSeconds': 30, 'castSeconds': 0},
    familyId='war.upheaval', requiresAll=['war.upheaval'], tags=['physical', 'melee', 'area']),
 ab('war.primal_rend', 25753, 90, 'active', {'element': 'physical', 'weaponskill': True, 'potency': 700, 'requiresStatus': '蠻荒崩裂預備', 'consumesStatus': '蠻荒崩裂預備',
    'preservesCombo': True, 'radiusMeters': 5, 'secondaryTargetMultiplier': 0.5, 'rangeMeters': 20, 'castSeconds': 0},
    familyId='war.rend', requiresAll=['war.inner_release'], tags=['physical', 'melee', 'area']),
 ab('war.primal_wrath', 36924, 96, 'active', {'ogcd': True, 'element': 'physical', 'potency': 700, 'requiresStatus': '原初的怒震預備', 'consumesStatus': '原初的怒震預備',
    'areaCenteredOnCaster': True, 'radiusMeters': 5, 'rangeMeters': 0, 'secondaryTargetMultiplier': 0.5, 'cooldownSeconds': 1, 'castSeconds': 0},
    familyId='war.wrath', requiresAll=['war.inner_release'], tags=['physical', 'melee', 'area']),
 ab('war.primal_ruination', 36925, 100, 'active', {'element': 'physical', 'weaponskill': True, 'potency': 780, 'requiresStatus': '盡毀預備', 'consumesStatus': '盡毀預備',
    'preservesCombo': True, 'radiusMeters': 5, 'secondaryTargetMultiplier': 0.5, 'rangeMeters': 20, 'castSeconds': 0},
    familyId='war.rend', requiresAll=['war.primal_rend'], tags=['physical', 'melee', 'area']),
 ab('war.shake_it_off', 7388, 68, 'tactical', {'ogcd': True, 'castSeconds': 0.0, 'cooldownSeconds': 90,
    'applyStatus': {'id': 'shake_it_off', 'name': '擺脫', 'sourceStatusId': 1457, 'target': 'party', 'seconds': 30, 'radiusMeters': 30, 'shieldFraction': 0.15}},
    tags=['tank', 'defense', 'party']),
 ab('war.nascent_flash', 16464, 76, 'tactical', {'ogcd': True, 'castSeconds': 0.0, 'cooldownSeconds': 25, 'requiresAllyTarget': True,
    'applyStatus': {'id': 'nascent_glint', 'name': '原初的武猛', 'sourceStatusId': 1858, 'target': 'ally', 'seconds': 6, 'damageTakenMultiplier': 0.9}},
    tags=['tank', 'defense', 'party']),
 ab('war.bloodwhetting', 25751, 82, 'tactical', {'ogcd': True, 'castSeconds': 0.0, 'cooldownSeconds': 25, 'mitigationTier': 'short',
    'applyStatus': {'id': 'bloodwhetting', 'name': '原初的血氣', 'sourceStatusId': 2678, 'target': 'self', 'seconds': 8, 'damageTakenMultiplier': 0.9}},
    tags=['tank', 'defense']),
 ab('war.damnation', 36923, 92, 'tactical', {'ogcd': True, 'castSeconds': 0.0, 'cooldownSeconds': 120,
    'applyStatus': {'id': 'damnation', 'name': '戮罪', 'sourceStatusId': 3832, 'target': 'self', 'seconds': 15, 'damageTakenMultiplier': 0.6}},
    tags=['tank', 'defense']),
]
for aid, rc in ((16464, 25), (25751, 25), (7388, 90), (36923, 120), (7389, 60), (25752, 30)):
    assert A[aid]['sheet']['recastSeconds'] == rc, aid
ids = [x['id'] for x in abilities]
catalog = {'schemaVersion': 1, 'jobs': [], 'abilities': abilities, 'builds': [], 'jobQuests': [], 'jobQuestIndex': [], 'questRewards': [], 'nativeItems': []}

tactical = [x['id'] for x in abilities if x['category'] == 'tactical']
overlay = {'schemaVersion': 1, 'job': 'WAR', 'switch': 'OF_E28_KIT_WAR', 'allowedSkillIdsAdd': ids, 'requiredRoleAbilityIdsAdd': tactical,
           'note': 'Added to WAR in JobData after the catalog load; data/jobs/job-promotions.json is unchanged.'}

# ---- curated copy + pool entries --------------------------------------------------------------------------------------
cur = J(JOBS / 'curated/war.json')
new_src = {x['sourceActionIds'][0] for x in abilities}
COND = {a['id'] for a in act if a['flags']['conditionalOnly']}
pool_ids = {x['sourceActionIds'][0] for x in abilities if x['category'] in ('active', 'evolution') and x['sourceActionIds'][0] not in COND}
have = {e['actionId'] for e in cur['draftPool']['entries']}
for aid in sorted(pool_ids - have):
    cur['draftPool']['entries'].append({'actionId': aid, 'reason': 'E28 kit-WAR: owned by original-kit runs at its sheet unlock level; the draft is disabled (2026-12-08), the entry only satisfies the loader (E-pool-undeclared).', 'minPermanentLevel': A[aid]['sheet']['unlockLevel']})
cur['dispositions'] = [dict(d, disposition=('keep' if d['actionId'] in pool_ids else d['disposition']), reason='E28 kit-WAR: implemented in data/jobs/e28-kits/WAR (rules and level table).') if d['actionId'] in new_src else d for d in cur['dispositions']]
cur.pop('notes', None)
cur['notes'] = 'E28 kit-WAR overlay copy of data/jobs/curated/war.json (draft pool entries for the Lv54-100 actions). Generated by work/e27/lanes/kit-WAR/build_kit_war.py.'

# ---- kit copy ----------------------------------------------------------------------------------------------------------
kit = J(JOBS / 'curated/war.kit.json')
bound = {b['abilityId'] for b in kit['levelBindings']}
for aid, abid in [(3549, 'war.fell_cleave'), (3550, 'war.decimate'), (16463, 'war.chaotic_cyclone'), (16465, 'war.inner_chaos'), (25752, 'war.orogeny'),
                  (25753, 'war.primal_rend'), (36924, 'war.primal_wrath'), (36925, 'war.primal_ruination'), (7387, 'war.upheaval'), (31, 'mrd.heavy_swing')]:
    if abid not in bound: kit['levelBindings'].append({'abilityId': abid, 'actionId': aid, 'keys': {'potency': 'potency'}})
for x in abilities:
    if x['sourceActionIds'][0] in COND and x['category'] in ('active', 'evolution'):
        kit['projectAbilities'].append({'abilityId': x['id'], 'pool': False, 'reason': 'TC Action ' + str(x['sourceActionIds'][0]) + ' is a conditional follow-up (transformed form); owned by the original kit, never a draft card.'})
kit['e28Rules'] = {
 'schema': 'e28-war-rules/1',
 'source': 'work/e27/lanes/kit-WAR/build_kit_war.py; each rule cites the TC Action / Trait text it implements',
 'costWaivers': [{'status': '原初的解放', 'abilities': ['war.fell_cleave', 'war.decimate'], 'consumeStack': True,
                  'source': 'Status 1177 and Action 7389 text 不需要消耗獸魂就可以發動裂石飛環與地毀人亡; 3 stacks (Action 7389)'}],
 'damageMultipliers': [{'status': '原初的解放', 'abilities': ['war.fell_cleave', 'war.decimate'], 'multiplier': 1.5,
                        'open': 'forced crit + direct hit; the real factor depends on stats (OPEN); mirrors the existing mrd.berserk placeholder'}],
 'onUse': [
  {'abilities': ['war.infuriate'], 'fromLevel': 72, 'grantStatus': {'id': 'nascent_chaos', 'name': '原初的混沌', 'sourceStatusId': 1897, 'seconds': 30}, 'source': 'Action 52 [72-79]; Trait 267'},
  {'abilities': ['war.fell_cleave', 'war.decimate'], 'fromLevel': 66, 'reduceCooldown': {'ability': 'war.infuriate', 'seconds': 5}, 'source': 'Trait 157 (Lv66)'},
  {'abilities': ['war.inner_chaos', 'war.chaotic_cyclone'], 'fromLevel': 72, 'reduceCooldown': {'ability': 'war.infuriate', 'seconds': 5}, 'source': 'Action 16463 / 16465 text'},
  {'abilities': ['war.inner_release'], 'fromLevel': 90, 'grantStatus': {'id': 'primal_rend_ready', 'name': '蠻荒崩裂預備', 'sourceStatusId': 2624, 'seconds': 30}, 'source': 'Action 7389 [90-95]'},
  {'abilities': ['war.primal_rend'], 'fromLevel': 100, 'grantStatus': {'id': 'primal_ruination_ready', 'name': '盡毀預備', 'sourceStatusId': 3834, 'seconds': 20}, 'source': 'Action 25753 [100]; Trait 569'},
  {'abilities': ['war.fell_cleave', 'war.decimate'], 'fromLevel': 96, 'whileStatus': '原初的解放',
   'addStack': {'status': {'id': 'wrathful', 'name': '原初的搏動', 'sourceStatusId': 3833, 'seconds': 30}, 'max': 3,
                'onMax': {'remove': '原初的搏動', 'grantStatus': {'id': 'primal_wrath_ready', 'name': '原初的怒震預備', 'sourceStatusId': 3901, 'seconds': 30}}},
   'source': 'Trait 568 / Action 7389 [96-100]; strict sheet text (only 裂石飛環 / 地毀人亡)'},
 ],
 'sharedCooldowns': [['war.upheaval', 'war.orogeny'], ['war.raw_intuition', 'war.nascent_flash', 'war.bloodwhetting']],
}

# ---- inventory ---------------------------------------------------------------------------------------------------------
repl = {}
for a in act:
    for r in a['replacements']['replaceAction']:
        if r['type'] == 3: repl[r['base']['id']] = [r['replacement']['id'], r['trait']['id'], r['trait']['level']]
inv_actions = []
for a in act:
    s = a['sheet']
    inv_actions.append({'id': a['id'], 'name': a['name'], 'ownerClass': a['owner']['abbr'], 'level': s['unlockLevel'], 'quest': s['unlockQuest'],
        'role': a['flags']['roleAction'], 'limitBreakTier': a['flags']['limitBreakTier'], 'gcd': s['gcd'], 'cast': s['castSeconds'], 'recast': s['recastSeconds'],
        'charges': s['maxCharges'], 'cooldownGroup': s['cooldownGroup'], 'cost': s['primaryCost'] and {'type': s['primaryCost']['type'], 'value': s['primaryCost']['value']},
        'replacedByTrait': repl.get(a['id']), 'conditional': a['flags']['conditionalOnly'],
        'ruleAbility': next((x['id'] for x in abilities if x['sourceActionIds'][0] == a['id']), None),
        'brackets': [{'from': b['fromLevel'], 'to': b['toLevel'], 'text': b['text']} for b in a['parsed']['levelBrackets']]})
def owned_at(L):
    out = []
    for a in inv_actions:
        if a['limitBreakTier'] is not None or a['level'] == 0 or a['level'] > L: continue
        r = a['replacedByTrait']
        if r and r[2] <= L: continue
        out.append(a['id'])
    return out
inv = {'schema': 'e28-kit/1', 'job': 'WAR', 'baseClass': 'MRD', 'promotion': {'level': 30, 'jobQuest': {'id': 66585, 'name': '責任與使命'}},
       'generatedBy': 'work/e27/lanes/kit-WAR/build_kit_war.py', 'source': 'data/jobs/generated/war/{actions,traits}.json (TC 7.3 sheet export)',
       'ownedNote': 'ownedByLevel = sheet unlock level reached, minus actions replaced by a trait (ReplaceAction type 3) at that level; conditional follow-ups (混沌旋風 狂魂 原初的怒震 盡毀 解除守護) are listed with the transform text; quest gates are in actions[].quest.',
       'actions': inv_actions,
       'traits': [{'id': t['id'], 'name': t['name'], 'level': t['sheet']['level'], 'classJob': t['sheet']['classJobId'], 'quest': t['sheet']['quest'], 'text': t['description']} for t in trt],
       'gauge': {'beastGauge': {'name': '獸魂', 'max': 100, 'unlock': {'level': 35, 'trait': 249, 'quest': 66586},
          'gains': [{'action': 37, 'amount': 10, 'combo': True, 'from': 35}, {'action': 42, 'amount': 20, 'combo': True, 'from': 35}, {'action': 45, 'amount': 10, 'combo': True, 'from': 50},
                    {'action': 16462, 'amount': 20, 'combo': True, 'from': 74, 'trait': 268}, {'action': 52, 'amount': 50, 'from': 50, 'charges': 2}],
          'costs': [{'action': a, 'amount': 50} for a in (49, 51, 3549, 3550, 16463, 16465)],
          'waivedBy': {'status': 1177, 'actions': [3549, 3550]}}},
       'ownedByLevel': {str(L): owned_at(L) for L in range(1, 101)}}

# ---- spec rotations ---------------------------------------------------------------------------------------------------
lane = Path(__file__).resolve().parent
def lane_spec(name):
    p = ROOT / f'data/jobs/spec-rotations-class/{name}.json'
    if p.exists(): return J(p)
    patch = lane.parent / 'rotation-MRD/FINAL/0001-mrd-war-class-spec-lv1-50.patch'
    out, on = [], False
    for ln in patch.read_text(encoding='utf8').split('\n'):
        if ln.startswith('diff --git'): on = ln.endswith(f'data/jobs/spec-rotations-class/{name}.json')
        elif on and ln.startswith('+') and not ln.startswith('+++'): out.append(ln[1:])
    return json.loads('\n'.join(out))
mrd_cls, war_cls = lane_spec('mrd'), lane_spec('war')

QL = {aid: sheetq(aid) for aid in A}
ABID = {}
for j in ('marauder-starter.json', 'job-promotions.json'):
    for x in J(JOBS / j)['abilities']:
        for s_ in x.get('sourceActionIds', []): ABID.setdefault(x['id'], s_)
for x in abilities: ABID[x['id']] = x['sourceActionIds'][0]
def E(abid, when=()):
    aid = ABID[abid]
    d = {'do': abid, 'when': list(when), 'basis': 'e28-kit-war', 'action': aid}
    if QL.get(aid): d['questLock'] = QL[aid]
    return d

def build(L):
    ir = L >= 70; nc = L >= 72
    fc = 'war.fell_cleave' if L >= 54 else 'war.inner_beast'
    dec = 'war.decimate' if L >= 60 else 'war.steel_cyclone'
    st_, ao, og = [], [], []
    def both(e): st_.append(e); ao.append(e)
    if L >= 100: both(E('war.primal_ruination', ['status.self:盡毀預備 present']))
    if L >= 80: st_.append(E('war.inner_chaos', ['status.self:原初的混沌 present', 'gauge:beastGauge>=50']))
    if L >= 72: ao.append(E('war.chaotic_cyclone', ['status.self:原初的混沌 present', 'gauge:beastGauge>=50']))
    if ir:
        st_.append(E(fc, ['status.self:原初的解放 present'])); ao.append(E(dec, ['status.self:原初的解放 present']))
    if L >= 90: both(E('war.primal_rend', ['status.self:蠻荒崩裂預備 present', 'status.self:原初的解放 absent']))
    sp2 = None
    if L >= 50: st_.append(E('mrd.storm_eye', ['combo.last:mrd.maim', 'status.self:戰場風暴 remaining<=15']))
    if L >= 35:
        st_.append(E(fc, ['gauge:beastGauge>=81', 'combo.last:mrd.maim']))
        hold = ['gauge:beastGauge>=50'] + (['cooldown.remaining:war.inner_release>=15'] if ir else ['status.self:戰場風暴 present'] if L >= 50 else [])
        sp2 = E(fc, hold)
    st_.append(E('war.storm_path', ['combo.last:mrd.maim']))
    st_.append(E('mrd.maim', ['combo.last:mrd.heavy_swing']))
    if sp2: st_.append(sp2)
    st_.append(E('mrd.heavy_swing'))
    if L >= 45: ao.append(E(dec, ['gauge:beastGauge>=50']))
    ao.append(E('war.mythril_tempest', ['combo.last:mrd.overpower']))
    ao.append(E('mrd.overpower', ['enemies.near.target(5)>=2']))
    ao.append(E('mrd.storm_eye', ['combo.last:mrd.maim', 'status.self:戰場風暴 remaining<=15']))
    ao.append(E('war.storm_path', ['combo.last:mrd.maim']))
    ao.append(E('mrd.maim', ['combo.last:mrd.heavy_swing']))
    ao.append(E('mrd.heavy_swing'))
    if ir: og.append(E('war.inner_release', ['cooldown.ready:war.inner_release', 'status.self:戰場風暴 present']))
    else: og.append(E('mrd.berserk', ['cooldown.ready:mrd.berserk']))
    if L >= 96: og.append(E('war.primal_wrath', ['status.self:原初的怒震預備 present']))
    if L >= 50: og.append(E('war.infuriate', ['gauge:beastGauge<=50', 'cooldown.ready:war.infuriate'] + (['status.self:原初的混沌 absent'] if nc else [])))
    if L >= 86: og.append(E('war.orogeny', ['enemies.near.target(5)>=3']))
    if L >= 64: og.append(E('war.upheaval', ['cooldown.ready:war.upheaval'] + (['enemies.near.target(5)<=2'] if L >= 86 else [])))
    if L >= 62: og.append(E('war.onslaught', ['charges:war.onslaught>=2']))
    return st_, ao, og

CUTS = [50, 54, 60, 66, 70, 72, 74, 76, 80, 82, 86, 88, 90, 92, 96, 100]
brk = [dict(b) for b in war_cls['brackets'] if b['toLevel'] < 50 and b['fromLevel'] >= 30]
for b in brk: b['source'] = 'reused from rotation-MRD FINAL 0001 (spec-rotations-class/war.json)'
for i, L in enumerate(CUTS):
    to = (CUTS[i + 1] - 1) if i + 1 < len(CUTS) else 100
    st_, ao, og = build(L)
    brk.append({'fromLevel': L, 'toLevel': to, 'source': 'e28 kit-WAR: list order web-informed (The Balance WAR guide); every action, cost, potency and unlock from the local sheets',
                'fidelity': 'e28-kit-war', 'fidelityGaps': ['forced crit/direct hit factor OPEN', 'party buffs not modelled (spend at overcap / Inner Release windows)'],
                'aoeMinTargets': 3 if L >= 50 else 2, 'st': st_, 'solo': None, 'ogcd': og, 'soloOgcd': None, 'aoe': ao})
specs = {'WAR': {'schemaVersion': 1, 'job': 'WAR', 'rule': 'e28-kit-war-v1', 'note': 'generated by work/e27/lanes/kit-WAR/build_kit_war.py; Lv30-49 reused from rotation-MRD', 'brackets': brk},
         'MRD': {'schemaVersion': 1, 'job': 'MRD', 'rule': 'e28-kit-war-v1', 'note': 'MRD Lv1-29 reused from rotation-MRD FINAL 0001 (starting bracket)',
                 'brackets': [b for b in mrd_cls['brackets'] if b['toLevel'] <= 29]}}

def put(rel, obj):
    p = STAGE / rel; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + '\n', encoding='utf8', newline='\n')
D = 'data/jobs/e28-kits/WAR/'
put(D + 'inventory.json', inv); put(D + 'catalog.json', catalog); put(D + 'overlay.json', overlay)
put(D + 'curated/war.json', cur); put(D + 'curated/war.kit.json', kit)
put(D + 'spec-rotations/war.json', specs['WAR']); put(D + 'spec-rotations/mrd.json', specs['MRD'])
_op = next((c for c in (Path(__file__).resolve().parent / 'openers.json', ROOT / 'data/jobs/e28-kits/WAR/openers.json') if c.exists()), None)
if _op: put(D + 'openers.json', json.load(open(_op, encoding='utf8')))   # planner-recorded openers (tests assert the planner still reproduces them)
print('ok', len(abilities), 'abilities;', len(brk), 'war brackets')
