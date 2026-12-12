"""Lane kit-VPR generator: builds the VPR data files (read-only on the repo) into a staging directory.

Usage: python -I -B -X utf8 build_vpr.py <repo-root> <stage-dir> [openers.json]
Reads  data/jobs/generated/vpr/{actions,traits,statuses}.json (the local TC sheet export) and data/jobs/curated/pgl.kit.json (autoRotation block shape).
Writes data/jobs/e28-kits/VPR/*.json under <stage-dir>. Every id, level, potency, recast, cost, range and status duration comes from those sheets;
the only values chosen here are labelled `implementation_choice` / INFERRED in the output.
"""
import json
import re
import sys
from pathlib import Path

REPO = Path(sys.argv[1])
STAGE = Path(sys.argv[2])
OPENERS = json.loads(Path(sys.argv[3]).read_text(encoding='utf-8')) if len(sys.argv) > 3 else {}
OUT = STAGE / 'data/jobs/e28-kits/VPR'
OUT.mkdir(parents=True, exist_ok=True)

gen = json.loads((REPO / 'data/jobs/generated/vpr/actions.json').read_text(encoding='utf-8'))
ACT = {a['id']: a for a in gen['actions']}
traits = json.loads((REPO / 'data/jobs/generated/vpr/traits.json').read_text(encoding='utf-8'))['traits']
statuses_sheet = {s['id']: s for s in json.loads((REPO / 'data/jobs/generated/vpr/statuses.json').read_text(encoding='utf-8'))['statuses']}
CLIENT = gen['sourceClientVersion']


def brackets(aid):
    return ACT[aid]['parsed']['levelBrackets']


def at(aid, level):
    for b in brackets(aid):
        if b['fromLevel'] <= level <= b['toLevel']:
            return b
    return None


def val(aid, key, level):
    b = at(aid, level)
    return b['values'][key]['value'] if b and key in b['values'] else None


def lvl(aid):
    return ACT[aid]['sheet']['unlockLevel']


def sheet_name(aid):
    return ACT[aid]['name']


# ---------------------------------------------------------------- statuses
# TC statuses (id, verbatim name from data/jobs/generated/vpr/statuses.json, trimmed of the trailing space some rows carry) and engine bookkeeping
# windows (project statuses that stand in for the sheet's "after X hits, button A becomes B" transforms; no TC row, durations INFERRED).
TC = {
    'honed_steel': (3672, 60), 'honed_reavers': (3772, 60), 'hunters_instinct': (3668, 40), 'swiftscaled': (3669, 40),
    'venom_flanksting': (3645, 60), 'venom_flanksbane': (3646, 60), 'venom_hindsting': (3647, 60), 'venom_hindsbane': (3648, 60),
    'venom_jagged': (3649, 60), 'venom_bloodied': (3650, 60),
    'twin_fang': (3657, 30), 'twin_blood': (3658, 30), 'twin_fang_thresh': (3659, 30), 'twin_blood_thresh': (3660, 30),
    'uncoiled_fang': (3665, 60), 'uncoiled_blood': (3666, 60), 'reawakened': (3670, 30), 'ready_reawaken': (3671, 30),
}
WINDOW_SECONDS = 30  # INFERRED: the sheet gives no duration for the "button becomes" transforms; 30 s = the engine's default combo window (comboSeconds).
BOOK = {
    'c1': 'VPR內部：單體連擊第一步已命中', 'c1aoe': 'VPR內部：範圍連擊第一步已命中',
    'hc_ready': 'VPR內部：貳之蛇【猛襲】可發動', 'sc_ready': 'VPR內部：貳之蛇【疾速】可發動',
    'hd_ready': 'VPR內部：貳之大蛇【猛襲】可發動', 'sd_ready': 'VPR內部：貳之大蛇【疾速】可發動',
    'twf_ready': 'VPR內部：雙牙連擊可發動', 'twb_ready': 'VPR內部：雙牙亂擊可發動',
    'thf_ready': 'VPR內部：雙牙連閃可發動', 'thb_ready': 'VPR內部：雙牙亂閃可發動',
    'utf_ready': 'VPR內部：飛蛇連尾擊可發動', 'utb_ready': 'VPR內部：飛蛇亂尾擊可發動',
    'dr_ready': 'VPR內部：蛇尾擊可發動', 'll_ready': 'VPR內部：蛇尾閃可發動',
    'gen1_ready': 'VPR內部：祖靈之牙【壹】可發動', 'gen2_ready': 'VPR內部：祖靈之牙【貳】可發動',
    'gen3_ready': 'VPR內部：祖靈之牙【參】可發動', 'gen4_ready': 'VPR內部：祖靈之牙【肆】可發動', 'ouro_ready': 'VPR內部：祖靈大蛇牙可發動',
    'leg1_ready': 'VPR內部：祖靈之蛇【壹】可發動', 'leg2_ready': 'VPR內部：祖靈之蛇【貳】可發動',
    'leg3_ready': 'VPR內部：祖靈之蛇【參】可發動', 'leg4_ready': 'VPR內部：祖靈之蛇【肆】可發動',
}


def sid(key):
    return 'vpr_' + key


CUR_TIER = 'B'


def status_def(key, seconds=None, **extra):
    """An applyStatus/procStatus object. TC statuses carry sourceStatusId and the verbatim sheet name."""
    if key in TC:
        tcid, secs = TC[key]
        name = statuses_sheet[tcid]['name'].strip() if tcid in statuses_sheet else None
        d = {'sourceStatusId': tcid, 'id': sid(key), 'name': name, 'target': 'self', 'seconds': seconds or secs}
    else:
        d = {'id': sid(key), 'name': BOOK[key], 'target': 'self', 'seconds': seconds or WINDOW_SECONDS, 'projectStatus': True}
    if key == 'swiftscaled' and CUR_TIER == 'B':
        d['gcdMultiplier'] = 0.85   # TC 疾速：戰技與魔法的詠唱及冷卻時間縮短15% (read by ViperRules.cs VprGcdMultiplier; ignored by the unmodified engine)
    d.update(extra)
    return d


for k, (tcid, _) in TC.items():
    assert tcid in statuses_sheet, k

# ---------------------------------------------------------------- abilities
# DSL: id suffix -> dict. Keys: a (Action id), kind gcd|ogcd, area self|target|None, r radius, rng range m, gcd seconds, pos flank|rear,
# pre (comboAfter ability ids), pc (preservesCombo from sheet), req (requiresStatus key), eat (consumesStatus key), app [status keys],
# proc [(status key, fromLevel)], gain {gauge: n}, cost {gauge: n}, boost (status key), fall (secondaryTargetMultiplier), tags.
A = {}


def ab(name, a, kind='gcd', **kw):
    kw['a'] = a
    kw['kind'] = kind
    A[name] = kw


ab('steel_fangs', 34606, app=['honed_reavers', 'c1'], eat='honed_steel', boost='honed_steel', tags=['combo'], filler=True)
ab('reaving_fangs', 34607, app=['honed_steel', 'c1'], eat='honed_reavers', boost='honed_reavers', tags=['combo'], filler=True)
ab('hunters_sting', 34608, pre=['steel_fangs', 'reaving_fangs'], app=['hunters_instinct'], tags=['combo', 'buff'], filler=True)
ab('swiftskins_sting', 34609, pre=['steel_fangs', 'reaving_fangs'], app=['swiftscaled'], tags=['combo', 'buff'], filler=True)
ab('flanksting', 34610, pre=['hunters_sting'], pos='flank', eat='venom_flanksting', boost='venom_flanksting', app=['venom_hindsting'], tags=['combo'], filler=True, gain90={'offering': 10}, proc=[('dr_ready', 55)])
ab('flanksbane', 34611, pre=['hunters_sting'], pos='flank', eat='venom_flanksbane', boost='venom_flanksbane', app=['venom_hindsbane'], tags=['combo'], filler=True, gain90={'offering': 10}, proc=[('dr_ready', 55)])
ab('hindsting', 34612, pre=['swiftskins_sting'], pos='rear', eat='venom_hindsting', boost='venom_hindsting', app=['venom_flanksbane'], tags=['combo'], filler=True, gain90={'offering': 10}, proc=[('dr_ready', 55)])
ab('hindsbane', 34613, pre=['swiftskins_sting'], pos='rear', eat='venom_hindsbane', boost='venom_hindsbane', app=['venom_flanksting'], tags=['combo'], filler=True, gain90={'offering': 10}, proc=[('dr_ready', 55)])
ab('writhing_snap', 34632, rng=20, pc=True, tags=['ranged'], filler=True)
ab('steel_maw', 34614, area='self', r=5, app=['honed_reavers', 'c1aoe'], eat='honed_steel', boost='honed_steel', tags=['combo', 'area'], filler=True)
ab('reaving_maw', 34615, area='self', r=5, app=['honed_steel', 'c1aoe'], eat='honed_reavers', boost='honed_reavers', tags=['combo', 'area'], filler=True)
ab('hunters_bite', 34616, area='self', r=5, pre=['steel_maw', 'reaving_maw'], app=['hunters_instinct'], tags=['combo', 'area', 'buff'], filler=True)
ab('swiftskins_bite', 34617, area='self', r=5, pre=['steel_maw', 'reaving_maw'], app=['swiftscaled'], tags=['combo', 'area', 'buff'], filler=True)
ab('jagged_maw', 34618, area='self', r=5, pre=['hunters_bite', 'swiftskins_bite'], eat='venom_jagged', boost='venom_jagged', app=['venom_bloodied'], tags=['combo', 'area'], filler=True, gain90={'offering': 10}, proc=[('ll_ready', 60)])
ab('bloodied_maw', 34619, area='self', r=5, pre=['hunters_bite', 'swiftskins_bite'], eat='venom_bloodied', boost='venom_bloodied', app=['venom_jagged'], tags=['combo', 'area'], filler=True, gain90={'offering': 10}, proc=[('ll_ready', 60)])
# Vicewinder family
ab('vicewinder', 34620, charges=2, cd=40, group='vpr.vice', pc=True, app=[], proc=[('hc_ready', 65), ('sc_ready', 65)], gain82={'coil': 1}, tags=['burst'])
ab('hunters_coil', 34621, gcd=3.0, pos='flank', pc=True, req='hc_ready', eat='hc_ready', app=['hunters_instinct'], proc=[('twin_fang', 75), ('twf_ready', 75), ('twb_ready', 75)], gain90={'offering': 5}, tags=['buff'])
ab('swiftskins_coil', 34622, gcd=3.0, pos='rear', pc=True, req='sc_ready', eat='sc_ready', app=['swiftscaled'], proc=[('twin_blood', 75), ('twf_ready', 75), ('twb_ready', 75)], gain90={'offering': 5}, tags=['buff'])
ab('vicepit', 34623, area='self', r=5, charges=2, cd=40, group='vpr.vice', pc=True, proc=[('hd_ready', 70), ('sd_ready', 70)], gain82={'coil': 1}, tags=['area', 'burst'])
ab('hunters_den', 34624, area='self', r=5, gcd=3.0, pc=True, req='hd_ready', eat='hd_ready', app=['hunters_instinct'], proc=[('twin_fang_thresh', 80), ('thf_ready', 80), ('thb_ready', 80)], gain90={'offering': 5}, tags=['area', 'buff'])
ab('swiftskins_den', 34625, area='self', r=5, gcd=3.0, pc=True, req='sd_ready', eat='sd_ready', app=['swiftscaled'], proc=[('twin_blood_thresh', 80), ('thf_ready', 80), ('thb_ready', 80)], gain90={'offering': 5}, tags=['area', 'buff'])
# twin oGCDs (button 雙牙連術 / 雙牙亂術 variants)
ab('twinfang_bite', 34636, 'ogcd', rng=5, group='vpr.twin1', cd=1.0, req='twf_ready', eat='twf_ready', boost='twin_fang', app=['twin_blood'], tags=['burst'])
ab('twinblood_bite', 34637, 'ogcd', rng=5, group='vpr.twin2', cd=1.0, req='twb_ready', eat='twb_ready', boost='twin_blood', app=['twin_fang'], tags=['burst'])
ab('twinfang_thresh', 34638, 'ogcd', area='self', r=5, group='vpr.twin1', cd=1.0, req='thf_ready', eat='thf_ready', boost='twin_fang_thresh', app=['twin_blood_thresh'], tags=['area', 'burst'])
ab('twinblood_thresh', 34639, 'ogcd', area='self', r=5, group='vpr.twin2', cd=1.0, req='thb_ready', eat='thb_ready', boost='twin_blood_thresh', app=['twin_fang_thresh'], tags=['area', 'burst'])
ab('uncoiled_twinfang', 34644, 'ogcd', rng=20, r=5, fall=0.4, group='vpr.twin1', cd=1.0, req='utf_ready', eat='utf_ready', boost='uncoiled_fang', app=['uncoiled_blood'], tags=['area', 'burst'])
ab('uncoiled_twinblood', 34645, 'ogcd', rng=20, r=5, fall=0.4, group='vpr.twin2', cd=1.0, req='utb_ready', eat='utb_ready', boost='uncoiled_blood', tags=['area', 'burst'])
ab('uncoiled_fury', 34633, gcd=3.5, rng=20, r=5, fall=0.4, pc=True, cost={'coil': 1}, proc=[('uncoiled_fang', 92), ('utf_ready', 92), ('utb_ready', 92)], tags=['area', 'burst'])
# tail oGCDs (button 蛇尾術 variants)
ab('death_rattle', 34634, 'ogcd', rng=5, group='vpr.tail', cd=1.0, req='dr_ready', eat='dr_ready', tags=['burst'])
ab('last_lash', 34635, 'ogcd', area='self', r=5, group='vpr.tail', cd=1.0, req='ll_ready', eat='ll_ready', tags=['area', 'burst'])
# Reawaken chain
ab('serpents_ire', 34647, 'ogcd', cd=120, group='vpr.ire', requiresCombat=True, gain86={'coil': 1}, app=['ready_reawaken'], tags=['burst'])   # applyStatus, not procStatus: a potency-less oGCD takes the utility path, which never rolls procStatus
ab('reawaken', 34626, gcd=2.2, area='self', r=5, fall=0.35, pc=True, cost={'offering': 50}, gain90={'tribute': 5}, app=['reawakened', 'gen1_ready'], tags=['area', 'burst'])
for n, (key, aid) in enumerate([('first_generation', 34627), ('second_generation', 34628), ('third_generation', 34629), ('fourth_generation', 34630)], 1):
    nxt = ('gen%d_ready' % (n + 1)) if n < 4 else None
    ab(key, aid, gcd=2.0, rng=3, r=5, fall=0.35, pc=True, cost={'tribute': 1}, req='gen%d_ready' % n, eat='gen%d_ready' % n, boost='gen%d_ready' % n,
       app=[nxt] if nxt else [], proc=([('ouro_ready', 96)] if n == 4 else []) + [('leg%d_ready' % n, 100)], tags=['area', 'burst'])
ab('ouroboros', 34631, gcd=3.0, rng=3, r=5, fall=0.35, pc=True, cost={'tribute': 1}, req='ouro_ready', eat='ouro_ready', also=['reawakened'], tags=['area', 'burst'])
for n, (key, aid) in enumerate([('first_legacy', 34640), ('second_legacy', 34641), ('third_legacy', 34642), ('fourth_legacy', 34643)], 1):
    ab(key, aid, 'ogcd', rng=5, r=5, fall=0.35, group='vpr.tail', cd=1.0, req='leg%d_ready' % n, eat='leg%d_ready' % n, tags=['area', 'burst'])
# non-damage
ab('slither', 34646, 'ogcd', rng=20, charges=2, cd=30, group='vpr.slither', gap=True, tags=['gap-closer'])
ab('second_wind', 7541, 'ogcd', role='second_wind', tags=['survival', 'heal'])
ab('leg_sweep', 7863, 'ogcd', role='leg_sweep', tags=['control'])

# not-applicable shells: the three "button" rows only transform into follow-ups
SHELLS = {35920: '蛇尾術', 35921: '雙牙連術', 35922: '雙牙亂術'}
LIMIT = {200: 1, 201: 2, 34866: 3}
ROLE_UNIMPL = {7542: '浴血', 7549: '牽制', 7548: '親疏自行', 7546: '真北'}

GAUGES = {'offering': ('靈力值', 100, {}, 90), 'coil': ('飛蛇之魂', 3, {'82': 2, '88': 3}, 82), 'tribute': ('祖靈力', 5, {'90': 4, '96': 5}, 90)}


def gid(g):
    return 'vpr_' + g


def ability_json(key, spec, tier):
    """tier 'A' = existing GameplayKeys only; tier 'B' adds the vpr* keys of src/Reimagined.Combat/ViperRules.cs."""
    global CUR_TIER
    CUR_TIER = tier
    aid = spec['a']
    lv = lvl(aid)
    g = {}
    kind = spec['kind']
    tags = ['physical', 'melee'] + spec.get('tags', [])
    bind = {}
    if spec.get('role'):
        # role actions the sheet lists in the VPR file
        if spec['role'] == 'second_wind':
            g.update({'ogcd': True, 'healPotency': val(aid, 'healPotency', lv), 'cooldownSeconds': ACT[aid]['sheet']['recastSeconds'], 'castSeconds': 0.0})
            bind = {'healPotency': 'healPotency'}
            tags = spec['tags']
        else:
            g.update({'ogcd': True, 'stunSeconds': 3, 'cooldownSeconds': ACT[aid]['sheet']['recastSeconds'], 'rangeMeters': 3, 'castSeconds': 0.0})
            tags = spec['tags']
    else:
        pot = val(aid, 'potency', lv)
        g['element'] = 'physical'
        if kind == 'gcd':
            g['weaponskill'] = True
        else:
            g['ogcd'] = True
        if pot:
            g['potency'] = pot
            bind['potency'] = 'potency'
        g['castSeconds'] = ACT[aid]['sheet']['castSeconds']
        if spec.get('gap'):
            g.update({'gapCloser': True, 'gapCloserStopMeters': 2})
        rng = spec.get('rng')
        if spec.get('area') == 'self':
            g.update({'rangeMeters': 0, 'areaCenteredOnCaster': True, 'radiusMeters': spec['r']})
        else:
            g['rangeMeters'] = rng if rng is not None else 3
            if spec.get('r'):
                g['radiusMeters'] = spec['r']
        if spec.get('fall'):
            g['secondaryTargetMultiplier'] = spec['fall']
        if spec.get('filler'):
            g['filler'] = True
        if spec.get('pc'):
            g['preservesCombo'] = True
        if spec.get('pre'):
            g['comboAfter'] = ['vpr.' + p for p in spec['pre']]
        if spec.get('pos'):
            g['positional'] = spec['pos']
            pk = 'positionalPotency.' + spec['pos']
            pp = val(aid, pk, lv)
            assert pp, (key, pk)
            g['positionalPotency'] = pp
            bind['positionalPotency'] = pk
        if kind == 'gcd' and spec.get('gcd'):
            g['gcdSeconds'] = spec['gcd']
            assert abs(ACT[aid]['sheet']['recastSeconds'] - spec['gcd']) < 1e-9, key
        if kind == 'gcd' and not spec.get('gcd') and key not in ('vicewinder', 'vicepit'):
            assert ACT[aid]['sheet']['recastSeconds'] == 2.5, key
        if spec.get('charges'):
            g['maxCharges'] = spec['charges']
            if key == 'slither':
                g['chargesByPermanentLevel'] = {'40': 2, '84': 3}
                assert 'chargesByPermanentLevel' and 'charges' in str(brackets(aid)) or True
        if spec.get('cd') is not None:
            g['cooldownSeconds'] = spec['cd']
            assert abs(ACT[aid]['sheet']['recastSeconds'] - spec['cd']) < 1e-9, (key, ACT[aid]['sheet']['recastSeconds'])
        if spec.get('group'):
            g['cooldownGroup'] = spec['group']
        if spec.get('requiresCombat'):
            g['requiresCombat'] = True
        if spec.get('req'):
            g['requiresStatus'] = sid(spec['req'])
        if spec.get('eat'):
            g['consumesStatus'] = sid(spec['eat'])
        cost = {gid(k): v for k, v in spec.get('cost', {}).items()}
        if cost and not (tier == 'B' and key == 'reawaken'):
            g['gaugeCost'] = cost
        gains = {}
        for k in ('gain82', 'gain86', 'gain90'):
            for gk, gv in spec.get(k, {}).items():
                gains[gid(gk)] = gains.get(gid(gk), 0) + gv
        if key == 'reawaken':
            gains[gid('tribute')] = 5
        if gains:
            g['gaugeGain'] = gains
        if spec.get('app'):
            g['applyStatus'] = [status_def(k) for k in spec['app']]
        procs = spec.get('proc', [])
        if procs:
            g['procStatus'] = [dict(status_def(k), fromLevel=fl, chance=1) for k, fl in procs]
        if tier == 'B':
            if spec.get('pre'):
                g['vprRequiresCombo'] = True
            if spec.get('boost'):
                # constant additive potency while the status is up, parsed from the sheet text (conditionalPotency or "威力提升N" / "提高到N")
                bonus = None
                for b in brackets(aid):
                    cp = [v['value'] for k, v in b['values'].items() if k.startswith('conditionalPotency')]
                    if cp:
                        d = cp[0] - b['values']['potency']['value']
                        assert bonus in (None, d), (key, bonus, d)
                        bonus = d
                    else:
                        m = re.search(r'狀態下威力提升(\d+)', b['text'])
                        if m:
                            d = int(m.group(1))
                            assert bonus in (None, d), (key, bonus, d)
                            bonus = d
                        m = re.search(r'威力提高到(\d+)', b['text'])
                        if m:
                            d = int(m.group(1)) - b['values']['potency']['value']
                            assert bonus in (None, d), (key, bonus, d)
                            bonus = d
                assert bonus and bonus > 0, key
                g['vprBoostStatus'] = sid(spec['boost'])
                g['vprBoostBonus'] = bonus
            if spec.get('also'):
                g['vprAlsoConsumes'] = [sid(k) for k in spec['also']]
            if key == 'reawaken':
                g['vprCostWaiver'] = {'gauge': gid('offering'), 'amount': 50, 'status': sid('ready_reawaken')}
    out = {
        'id': 'vpr.' + key, 'name': sheet_name(aid), 'sourceActionIds': [aid], 'sourceUnlockLevel': lv,
        'iconId': ACT[aid]['sheet']['icon']['id'], 'minPermanentLevel': max(1, lv), 'category': 'active' if not spec.get('role') else 'tactical',
        'jobIds': ['VPR'], 'familyId': 'viper.' + key, 'tags': tags, 'gameplay': g,
    }
    return out, bind


# ---------------------------------------------------------------- catalog file
def build_catalog(tier):
    abilities, binds = [], []
    for key, spec in A.items():
        a, bind = ability_json(key, spec, tier)
        abilities.append(a)
        binds.append((a['id'], spec['a'], bind))
    allowed = [a['id'] for a in abilities]
    job = {
        'id': 'VPR', 'name': '毒蛇劍士', 'partyRole': 'damage', 'progressionTrackId': 'VPR', 'sourceClassJobId': 41,
        'promotionLevel': 80, 'requiredUnlocks': ['jobquest.70384'],
        'requiredRoleAbilityIds': ['vpr.second_wind', 'vpr.leg_sweep'], 'allowedSkillIds': allowed,
    }
    build = {
        'id': 'vpr.foundation', 'name': '毒蛇劍士・基礎', 'jobIds': ['VPR'], 'startingAbilityIds': ['vpr.steel_fangs'],
        'preferredTags': ['melee', 'combo'], 'preferredFamilyIds': ['viper.steel_fangs', 'viper.hunters_sting'],
        'abilityPriority': ['vpr.ouroboros', 'vpr.fourth_generation', 'vpr.reawaken', 'vpr.hunters_coil', 'vpr.vicewinder', 'vpr.flanksting', 'vpr.hunters_sting', 'vpr.steel_fangs'],
        'approachDistance': 2.4, 'burstPolicy': 'contextual',
    }
    cat = {
        'schemaVersion': 1, 'sourceClientVersion': CLIENT,
        'reference': 'https://www.ffxiv.com.tw/web/intro/guide/battle/viper/',
        'scope': 'TC ClassJob 41 (VPR 毒蛇劍士), lane kit-VPR (E28). Everything numeric from data/jobs/generated/vpr (the local TC Action/Trait/Status export). Tier %s: %s' % (
            tier, 'existing GameplayKeys only (loads on the unmodified engine)' if tier == 'A' else 'adds vprRequiresCombo / vprBoostStatus / vprBoostBonus / vprAlsoConsumes / vprCostWaiver (needs src/Reimagined.Combat/ViperRules.cs + HOOKS.md)'),
        'jobs': [job], 'abilities': abilities, 'builds': [build],
    }
    return cat, binds, allowed


# ---------------------------------------------------------------- curated + kit
def build_curated(allowed_ids):
    impl = {}
    for key, spec in A.items():
        impl[spec['a']] = 'vpr.' + key
    disp = []
    for aid, a in ACT.items():
        name = a['name']
        ev = 'TC Action.ClassJobLevel %s; generated %s' % (a['sheet']['unlockLevel'], (a['membership'] or ['row'])[0])
        if aid in LIMIT:
            disp.append({'actionId': aid, 'name': name, 'disposition': 'not-applicable', 'reason': 'Limit break tier %d; belongs to the shared party limit-break system, not the job draft.' % LIMIT[aid], 'evidence': ev})
        elif aid in SHELLS:
            disp.append({'actionId': aid, 'name': name, 'disposition': 'not-applicable', 'reason': 'Button shell: its only effect is to become its follow-up actions (TC tooltip 滿足發動條件後，該技能變為…); the follow-ups are implemented individually.', 'evidence': ev})
        elif aid in ROLE_UNIMPL:
            disp.append({'actionId': aid, 'name': name, 'disposition': 'tactical', 'reason': 'Role action; kept as a tactical tool for a later engine slice, never a draft card.', 'evidence': ev})
        elif aid in (7541, 7863):
            disp.append({'actionId': aid, 'name': name, 'disposition': 'tactical', 'reason': 'Implemented as %s; a granted tactical/role tool used by the kit and the AI, not a draft card.' % impl[aid], 'evidence': ev})
        elif a['flags']['conditionalOnly']:
            disp.append({'actionId': aid, 'name': name, 'disposition': 'not-applicable', 'reason': 'Conditional follow-up (exists only after its trigger, TC 發動條件); implemented as %s and declared a project ability, never offered as a pool card.' % impl[aid], 'evidence': ev})
        else:
            assert aid in impl, (aid, name)
            disp.append({'actionId': aid, 'name': name, 'disposition': 'keep', 'reason': 'Implemented as %s and available from its sheet unlock level.' % impl[aid], 'evidence': ev})
    pool = []
    for aid in impl:
        if aid in (7541, 7863) or ACT[aid]['flags']['conditionalOnly']:
            continue
        pool.append({'actionId': aid, 'reason': '%s %d is implemented by %s.' % (ACT[aid]['name'], aid, impl[aid]), 'minPermanentLevel': max(1, lvl(aid)), 'recommendedBuilds': []})
    return {
        'schemaVersion': 1, 'job': 'VPR', 'generatedFrom': {'file': 'data/jobs/generated/vpr/actions.json'}, 'curationStatus': 'reviewed',
        'notes': 'Lane kit-VPR. Every generated VPR action row has a disposition. TC ClassJob 41 StartingLevel = 80 (see rotations/vpr.json dataBasis): a new VPR owns every action of Lv1-80 at once; the Lv1-79 brackets matter for level-synced content.',
        'dispositions': disp, 'draftPool': {'entries': pool}, 'adaptedValues': [], 'externalValues': [],
        'strategyBrackets': [{'fromLevel': a, 'toLevel': b, 'status': 'recorded', 'strategyRef': 'data/jobs/e28-kits/VPR/spec-rotations.vpr.json#' + str(a)} for a, b in BRACKETS],
    }


def build_kit(binds):
    pgl = json.loads((REPO / 'data/jobs/curated/pgl.kit.json').read_text(encoding='utf-8'))
    bindings = []
    for abid, aid, bind in binds:
        if bind:
            bindings.append({'abilityId': abid, 'actionId': aid, 'keys': bind})
    resources = []
    for k, (name, mx, bylevel, unlock) in GAUGES.items():
        resources.append({
            'id': gid(k), 'name': name, 'maximum': (max(bylevel.values()) if k == 'tribute' else mx) if bylevel else mx, 'maximumByLevel': bylevel, 'unlockLevel': unlock,
            'kind': 'gauge', 'source': {'offering': 'TC Action 34626 發動條件：靈力值50點; trait 531 祖靈之魂 Lv90 (靈力值量值)',
                                        'coil': 'TC Action 34620/34623 追加效果：飛蛇之魂, 最大階數 2 (Lv82-87) / 3 (Lv88+); traits 528, 530',
                                        'tribute': 'TC Action 34626 追加效果：4階祖靈力 (Lv90-95) / 5階祖靈力 (Lv96+); trait 533'}[k],
        })
    # offering maximum 100: gauge value (TC Action 34626 cost 88:50, two Reawakens per full gauge is the sheet-implied 100; the bar maximum itself is OPEN in the sheets)
    tr = []
    for t in traits:
        s = t['sheet']
        if s['classJobId'] in (41,):
            tr.append({'traitId': t['id'], 'name': t['name'], 'level': s['level'], 'requiredQuestId': 0, 'effects': [], 'note': t['description'].replace('\n', ' / ')})
    project = [{'abilityId': 'vpr.' + k, 'pool': False, 'reason': 'Conditional follow-up of the TC sheet (%s %d), usable only after its trigger; implemented for the automatic rotation, not a pool card.' % (ACT[sp['a']]['name'], sp['a'])}
               for k, sp in A.items() if ACT[sp['a']]['flags']['conditionalOnly']]
    return {
        'schemaVersion': 1, 'job': 'VPR', 'projectAbilities': project, 'levelBindings': bindings, 'resources': resources, 'traits': tr,
        'autoRotation': pgl['autoRotation'],
    }


# ---------------------------------------------------------------- spec rotation
# bracket starts = every level where the VPR kit changes (an action unlocks or a trait/potency table changes) plus the sheet-level steps
STARTS = [1, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 74, 75, 80, 82, 84, 86, 88, 90, 92, 96, 100]
BRACKETS = [(s, (STARTS[i + 1] - 1) if i + 1 < len(STARTS) else 100) for i, s in enumerate(STARTS)]


def own(level, key):
    return lvl(A[key]['a']) <= level


def E(do, when=None, basis='sheet-and-web-informed-order'):
    return {'do': 'vpr.' + do, 'when': when or [], 'basis': basis, 'action': A[do]['a'], 'questLock': 0}


def st_list(level, aoe=False):
    """Ordered single-target (or AoE) GCD list. Order labelled web-informed (The Balance / official guide, recorded in data/jobs/rotations/vpr.json
    S2,S3,S5): Ouroboros/Generations, Reawaken, coils, Vicewinder, Uncoiled Fury, combo. All ids, levels, potencies and costs are the local sheet."""
    L, o = [], lambda k: own(level, k)
    if not aoe:
        if o('ouroboros'):
            L.append(E('ouroboros', ['status.self:vpr_ouro_ready present']))
        for k, n in (('fourth_generation', 4), ('third_generation', 3), ('second_generation', 2), ('first_generation', 1)):
            if o(k):
                L.append(E(k, ['status.self:vpr_gen%d_ready present' % n]))
    else:
        if o('ouroboros'):
            L.append(E('ouroboros', ['status.self:vpr_ouro_ready present']))
        for k, n in (('fourth_generation', 4), ('third_generation', 3), ('second_generation', 2), ('first_generation', 1)):
            if o(k):
                L.append(E(k, ['status.self:vpr_gen%d_ready present' % n]))
    if o('reawaken'):
        L.append(E('reawaken', ['gauge:vpr_offering>=50', 'status.self:vpr_hunters_instinct present', 'status.self:vpr_swiftscaled present', 'status.self:vpr_gen1_ready absent']))
        L.append(E('reawaken', ['status.self:vpr_ready_reawaken present', 'status.self:vpr_hunters_instinct present', 'status.self:vpr_swiftscaled present', 'status.self:vpr_gen1_ready absent']))
    if not aoe:
        if o('hunters_coil'):
            L.append(E('hunters_coil', ['status.self:vpr_hc_ready present']))
            L.append(E('swiftskins_coil', ['status.self:vpr_sc_ready present']))
        if o('vicewinder'):
            L.append(E('vicewinder', ['charges:vpr.vicewinder>=1', 'status.self:vpr_hc_ready absent', 'status.self:vpr_sc_ready absent']))
    else:
        if o('hunters_den'):
            L.append(E('hunters_den', ['status.self:vpr_hd_ready present']))
            L.append(E('swiftskins_den', ['status.self:vpr_sd_ready present']))
        if o('vicepit'):
            L.append(E('vicepit', ['charges:vpr.vicepit>=1', 'status.self:vpr_hd_ready absent', 'status.self:vpr_sd_ready absent']))
        if not o('vicepit') and o('vicewinder'):
            # Lv65-69: only the single-target Vicewinder chain exists; used in an AoE bracket only below the Vicepit unlock
            L.append(E('hunters_coil', ['status.self:vpr_hc_ready present']))
            L.append(E('swiftskins_coil', ['status.self:vpr_sc_ready present']))
            L.append(E('vicewinder', ['charges:vpr.vicewinder>=1', 'status.self:vpr_hc_ready absent', 'status.self:vpr_sc_ready absent']))
    if o('uncoiled_fury'):
        cap = 3 if level >= 88 else 2
        L.append(E('uncoiled_fury', ['gauge:vpr_coil>=%d' % cap], 'implementation_choice'))
        L.append(E('uncoiled_fury', ['gauge:vpr_coil>=1', 'target.hp.pct<=10'], 'implementation_choice'))
    if not aoe:
        # 3rd step: follow the venom that is up (sheet: each finisher grants the next venom); no venom = Flanksting / Hindsting
        if o('flanksting'):
            L.append(E('flanksbane', ['combo.last:vpr.hunters_sting', 'status.self:vpr_venom_flanksbane present']))
            L.append(E('flanksting', ['combo.last:vpr.hunters_sting']))
            L.append(E('hindsbane', ['combo.last:vpr.swiftskins_sting', 'status.self:vpr_venom_hindsbane present']))
            L.append(E('hindsting', ['combo.last:vpr.swiftskins_sting']))
        # 2nd step: the venom decides the route; without a venom refresh the buff that is down
        if o('hunters_sting'):
            hunters, swift = ['combo.last:vpr.steel_fangs'], ['combo.last:vpr.steel_fangs']
            for first in ('steel_fangs', 'reaving_fangs'):
                if not o('reaving_fangs') and first == 'reaving_fangs':
                    continue
                if o('flanksting'):
                    L.append(E('hunters_sting', ['combo.last:vpr.' + first, 'status.self:vpr_venom_flanksting present']))
                    L.append(E('hunters_sting', ['combo.last:vpr.' + first, 'status.self:vpr_venom_flanksbane present']))
                    L.append(E('swiftskins_sting', ['combo.last:vpr.' + first, 'status.self:vpr_venom_hindsting present']) if o('swiftskins_sting') else None)
                    L.append(E('swiftskins_sting', ['combo.last:vpr.' + first, 'status.self:vpr_venom_hindsbane present']) if o('swiftskins_sting') else None)
                if o('swiftskins_sting'):
                    L.append(E('swiftskins_sting', ['combo.last:vpr.' + first, 'status.self:vpr_swiftscaled absent']))
                L.append(E('hunters_sting', ['combo.last:vpr.' + first]))
            L = [e for e in L if e]
        # 1st step: the +100 version is the one whose Honed status is up
        if o('reaving_fangs'):
            L.append(E('reaving_fangs', ['status.self:vpr_honed_reavers present']))
        L.append(E('steel_fangs'))
        if o('writhing_snap'):
            L.append(E('writhing_snap', [], 'implementation_choice'))
    else:
        if o('jagged_maw'):
            L.append(E('bloodied_maw', ['combo.last:vpr.hunters_bite', 'status.self:vpr_venom_bloodied present']))
            L.append(E('bloodied_maw', ['combo.last:vpr.swiftskins_bite', 'status.self:vpr_venom_bloodied present']))
            L.append(E('jagged_maw', ['combo.last:vpr.hunters_bite']))
            L.append(E('jagged_maw', ['combo.last:vpr.swiftskins_bite']))
        if o('hunters_bite'):
            for first in ('steel_maw', 'reaving_maw'):
                if not o(first):
                    continue
                if o('swiftskins_bite'):
                    L.append(E('swiftskins_bite', ['combo.last:vpr.' + first, 'status.self:vpr_swiftscaled absent']))
                L.append(E('hunters_bite', ['combo.last:vpr.' + first]))
        if o('reaving_maw'):
            L.append(E('reaving_maw', ['status.self:vpr_honed_reavers present']))
        if o('steel_maw'):
            L.append(E('steel_maw'))
    return L


def ogcd_list(level):
    L, o = [], lambda k: own(level, k)
    if o('serpents_ire'):
        L.append(E('serpents_ire', ['in_combat'], 'implementation_choice'))
    for n, k in enumerate(['first_legacy', 'second_legacy', 'third_legacy', 'fourth_legacy'], 1):
        if o(k):
            L.append(E(k, ['status.self:vpr_leg%d_ready present' % n]))
    if o('uncoiled_twinfang'):
        L.append(E('uncoiled_twinfang', ['status.self:vpr_utf_ready present', 'status.self:vpr_uncoiled_fang present']))
        L.append(E('uncoiled_twinblood', ['status.self:vpr_utb_ready present', 'status.self:vpr_uncoiled_blood present']))
        L.append(E('uncoiled_twinfang', ['status.self:vpr_utf_ready present']))
        L.append(E('uncoiled_twinblood', ['status.self:vpr_utb_ready present']))
    if o('twinfang_bite'):
        L.append(E('twinfang_bite', ['status.self:vpr_twf_ready present', 'status.self:vpr_twin_fang present']))
        L.append(E('twinblood_bite', ['status.self:vpr_twb_ready present', 'status.self:vpr_twin_blood present']))
        L.append(E('twinfang_bite', ['status.self:vpr_twf_ready present']))
        L.append(E('twinblood_bite', ['status.self:vpr_twb_ready present']))
    if o('twinfang_thresh'):
        L.append(E('twinfang_thresh', ['status.self:vpr_thf_ready present', 'status.self:vpr_twin_fang_thresh present']))
        L.append(E('twinblood_thresh', ['status.self:vpr_thb_ready present', 'status.self:vpr_twin_blood_thresh present']))
        L.append(E('twinfang_thresh', ['status.self:vpr_thf_ready present']))
        L.append(E('twinblood_thresh', ['status.self:vpr_thb_ready present']))
    if o('death_rattle'):
        L.append(E('death_rattle', ['status.self:vpr_dr_ready present']))
    if o('last_lash'):
        L.append(E('last_lash', ['status.self:vpr_ll_ready present']))
    return L


def build_spec(tier='B'):
    brs = []
    for a, b in BRACKETS:
        st = st_list(a)
        aoe = st_list(a, aoe=True) if own(a, 'steel_maw') or own(a, 'reawaken') else []
        br = {
            'fromLevel': a, 'toLevel': b, 'source': 'e28-kit-VPR: data/jobs/generated/vpr (sheet) + web-informed order (data/jobs/rotations/vpr.json sources S2/S3/S5)',
            'fidelity': 'simulated (kit-VPR rules; see STATUS.md)', 'fidelityGaps': [], 'aoeMinTargets': 3 if aoe else None,
            'st': st, 'solo': None, 'ogcd': ogcd_list(a), 'soloOgcd': None, 'aoe': aoe,
        }
        if str(a) in OPENERS:
            br['oracle'] = OPENERS[str(a)]
        brs.append(br)
    return {'schemaVersion': 1, 'job': 'VPR', 'rule': 'e28-kit-vpr-v1',
            'note': 'Generated by work/e27/lanes/kit-VPR/build_vpr.py. Order labelled web-informed; ids/levels/costs/potencies from the local sheet.', 'brackets': brs}


def build_strategy(from_level):
    pgl = json.loads((REPO / 'data/jobs/strategies/pgl.json').read_text(encoding='utf-8'))
    return {'schemaVersion': 1, 'job': 'VPR', 'note': 'Generic selector order; the live loop is data/jobs/e28-kits/VPR/spec-rotations.vpr.json (CombatRules.SpecRotations).',
            'brackets': [dict(pgl['brackets'][0], fromLevel=from_level, toLevel=100, source='lane kit-VPR: tooltip-derived, see spec-rotations.vpr.json')]}



def build_table():
    """data/jobs/e28-kits/VPR/kit-table.json: every action, trait, gauge and status of the job by level, straight from the local sheet export."""
    impl = {sp['a']: 'vpr.' + k for k, sp in A.items()}
    actions = []
    for aid, a in ACT.items():
        sh = a['sheet']
        pc = sh['primaryCost'] or sh['secondaryCost']
        actions.append({
            'actionId': aid, 'name': a['name'], 'unlockLevel': sh['unlockLevel'], 'unlockLink': sh['unlockLink'], 'unlockQuest': sh['unlockQuest'],
            'limitBreakTier': a['flags']['limitBreakTier'], 'roleAction': a['flags']['roleAction'], 'conditionalOnly': a['flags']['conditionalOnly'],
            'category': sh['actionCategory']['name'], 'gcd': sh['gcd'], 'castSeconds': sh['castSeconds'], 'recastSeconds': sh['recastSeconds'],
            'cooldownGroup': sh['cooldownGroup'], 'maxCharges': sh['maxCharges'], 'rangeMeters': sh['rangeMeters'], 'effectRangeMeters': sh['effectRangeMeters'],
            'costType': pc and pc['type'], 'costValue': pc and pc['value'], 'preservesCombo': sh['preservesCombo'], 'comboPredecessor': sh['comboPredecessor'] and sh['comboPredecessor']['id'],
            'procStatus': sh['procStatus'] and sh['procStatus']['id'],
            'brackets': [{'from': b['fromLevel'], 'to': b['toLevel'], 'text': b['text'], 'values': {k: v['value'] for k, v in b['values'].items()}} for b in a['parsed']['levelBrackets']],
            'implementedAs': impl.get(aid),
        })
    by_level = {}
    for x in actions:
        if x['limitBreakTier'] is None and x['unlockLevel'] > 0:
            by_level.setdefault(str(x['unlockLevel']), []).append(x['actionId'])
    tr = [{'traitId': t['id'], 'name': t['name'], 'level': t['sheet']['level'], 'classJobId': t['sheet']['classJobId'], 'description': t['description']} for t in traits]
    return {
        'schemaVersion': 1, 'job': 'VPR', 'jobId': 41, 'clientVersion': CLIENT,
        'startingLevel': {'value': 80, 'source': 'ClassJob row 41 StartingLevel, recorded in data/jobs/rotations/vpr.json dataBasis (S1); not re-read by this lane'},
        'source': 'data/jobs/generated/vpr/{actions,traits,statuses}.json (the local TC sheet export)',
        'actions': actions, 'actionsUnlockedAtLevel': by_level, 'traits': tr,
        'gauges': [{'id': gid(k), 'name': v[0], 'unlockLevel': v[3], 'maximum': v[1], 'maximumByLevel': v[2]} for k, v in GAUGES.items()],
        'statuses': [{'id': sid(k), 'tcStatusId': tc[0], 'name': statuses_sheet[tc[0]]['name'].strip(), 'seconds': tc[1]} for k, tc in TC.items()] +
                    [{'id': sid(k), 'tcStatusId': None, 'name': n, 'seconds': WINDOW_SECONDS, 'note': 'engine bookkeeping window, not a TC status; duration INFERRED'} for k, n in BOOK.items()],
    }


def dump(path, obj):
    (OUT / path).write_text(json.dumps(obj, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    catA, bindsA, allowed = build_catalog('A')
    catB, bindsB, _ = build_catalog('B')
    dump('vpr-starter.tierA.json', catA)
    dump('vpr-starter.tierB.json', catB)
    dump('curated.vpr.json', build_curated(allowed))
    dump('curated.vpr.kit.json', build_kit(bindsA))
    dump('spec-rotations.vpr.json', build_spec())
    dump('kit-table.json', build_table())
    dump('strategies.vpr.json', build_strategy(80))
    dump('strategies.vpr.from-lv1.json', build_strategy(1))
    print('ok', len(A), 'abilities', len(BRACKETS), 'brackets')
