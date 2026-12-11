# Offline generator for per-class progression data (lane work/lane-jobs). Pure stdlib + the repo's own sheet reader.
#
#   python -B work/lane-jobs/gen_progression.py
#
# Reads (read-only): the installed TC sheets through tools/job_audit/local_excel.py (Action, ClassJobCategory, Trait),
# data/jobs/{rotations,curated}/*.json, data/original-client/{items,catalogue,thm-progression.json,charamake-tc.json}.
# Writes ONLY under work/lane-jobs/changed/data/original-client/progression/ (one file per ARR class, plus later-jobs.json).
# Provenance labels follow level_packets.py: MEASURED = read from a local TC sheet, REFERENCE = public source, INFERRED = ours,
# implementation_choice = our decision.
import hashlib
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = HERE / 'changed' / 'data' / 'original-client' / 'progression'
EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
sys.path.insert(0, str(ROOT / 'tools' / 'job_audit'))
from local_excel import read_sheet  # noqa: E402

MAX_LEVEL = 50
BAR_SIZE = 12

# class -> (class abbreviation, [job abbreviations]).  ClassJob row ids are checked against the catalogue below.
CLASSES = {
    'GLA': ['PLD'], 'PGL': ['MNK'], 'MRD': ['WAR'], 'LNC': ['DRG'], 'ARC': ['BRD'], 'CNJ': ['WHM'],
    'THM': ['BLM'], 'ACN': ['SMN', 'SCH'], 'ROG': ['NIN'],
}
LATER_JOBS = ['MCH', 'DRK', 'AST', 'SAM', 'RDM', 'BLU', 'GNB', 'DNC', 'RPR', 'SGE', 'VPR', 'PCT']
SLOT_NAMES = ['MainHand', 'OffHand', 'Head', 'Body', 'Hands', 'Waist', 'Legs', 'Feet', 'Ears', 'Neck', 'Wrists', 'RingRight',
              'RingLeft', 'SoulCrystal']
# bridge_front.GEAR_SLOTS order (CommonSpawn gear u32 at +0x1fc + 4*i); Waist has no spawn slot.
SPAWN_GEAR = [('Head', 'Head'), ('Body', 'Body'), ('Hands', 'Hands'), ('Legs', 'Legs'), ('Feet', 'Feet'), ('Ears', 'Ears'),
              ('Neck', 'Neck'), ('Wrists', 'Wrists'), ('RightRing', 'RingRight'), ('LeftRing', 'RingLeft')]
BUCKETS = [1, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50]


def jload(rel):
    with open(ROOT / rel, encoding='utf-8') as f:
        return json.load(f)


def fp(sheet):
    out = []
    for s in sheet.sources:
        p = Path(s['path'])
        out.append({'file': p.name, 'bytes': s['bytes'], 'sha256': s['sha256']})
    return out


# ------------------------------------------------------------------------------------------------ sheets and catalogue
SCHEMAS = ROOT / 'tools' / 'job_audit' / 'schemas'
ACT = read_sheet(EXD, 'Action', SCHEMAS)
CCAT = read_sheet(EXD, 'ClassJobCategory', SCHEMAS)
TRAIT = read_sheet(EXD, 'Trait', SCHEMAS)
CAT = jload('data/original-client/catalogue/job-quests.json')
CJ = {j['abbreviation']: j for j in CAT['jobs']}
ABBR = {j['classJob']: j['abbreviation'] for j in CAT['jobs']}
EXP_INDEX = {int(k): v['expArrayIndex'] for k, v in jload('data/original-client/thm-progression.json')['classJobs'].items()}
CHARAMAKE = jload('data/original-client/charamake-tc.json')['startingClasses']
PROG = jload('data/original-client/items/starter-and-progression.json')
ITEMS = jload('data/original-client/items/items.json')
ITEM = {r['id']: r for r in ITEMS['rows']}
CJC_JOBS = {int(k): v['jobs'] for k, v in ITEMS['classJobCategories'].items()}

# Action.ClassJobCategory row -> set of abbreviations (ClassJobCategory sheet columns are named by abbreviation)
CAT_SET = {rid: {c['name'] for c in CCAT.columns if c['name'] in ABBR.values() and row.get(c['name'])}
           for rid, row in CCAT.rows.items()}
ACTION_COLS = ('UnlockLink', 'PrimaryCostValue', 'ActionCombo', 'Cast100ms', 'Recast100ms', 'ActionCategory', 'ClassJobLevel',
               'PrimaryCostType', 'CooldownGroup', 'MaxCharges', 'ClassJobCategory', 'ClassJob', 'Range', 'IsRoleAction',
               'PreservesCombo', 'IsPvP', 'IsPlayerAction', 'CastType', 'NeedToFaceTarget', 'RequiresLineOfSight',
               'AffectsPosition', 'EffectRange', 'CanTargetHostile', 'CanTargetSelf', 'CanTargetParty', 'CanTargetAlly')


def action_row(rid, r, owner):
    return {
        'actionId': rid, 'name': r['Name'], 'level': r['ClassJobLevel'], 'cast100ms': r['Cast100ms'],
        'recast100ms': r['Recast100ms'], 'cooldownGroup': r['CooldownGroup'], 'classJob': r['ClassJob'],
        'classJobCategory': r['ClassJobCategory'], 'actionCategory': r['ActionCategory'], 'isRoleAction': r['IsRoleAction'],
        'unlockLink': r['UnlockLink'], 'primaryCostType': r['PrimaryCostType'], 'primaryCostValue': r['PrimaryCostValue'],
        # extras beyond the thm-progression/1 columns (additive; readers of the old file ignore them)
        'owner': owner, 'range': r['Range'], 'actionCombo': r['ActionCombo'], 'maxCharges': r['MaxCharges'],
        'preservesCombo': r['PreservesCombo'], 'castType': r['CastType'], 'effectRange': r['EffectRange'],
        'needToFaceTarget': r['NeedToFaceTarget'], 'requiresLineOfSight': r['RequiresLineOfSight'],
        'usableBy': sorted(CAT_SET.get(r['ClassJobCategory'], set())),
    }


def select_actions(class_abbr, job_abbrs):
    cid = CJ[class_abbr]['classJob']
    jids = {CJ[a]['classJob']: a for a in job_abbrs}
    out = []
    for rid, r in sorted(ACT.rows.items()):
        if r['IsPvP'] or not r['IsPlayerAction'] or not (1 <= r['ClassJobLevel'] <= MAX_LEVEL):
            continue
        cats = CAT_SET.get(r['ClassJobCategory'], set())
        if r['ClassJob'] == cid and class_abbr in cats:
            out.append(action_row(rid, r, 'class'))
        elif r['ClassJob'] in jids and jids[r['ClassJob']] in cats:
            out.append(action_row(rid, r, 'job'))
        elif r['IsRoleAction'] and ({class_abbr, *job_abbrs} & cats):
            out.append(action_row(rid, r, 'role'))
    return out


def select_traits(class_abbr, job_abbrs):
    cid = CJ[class_abbr]['classJob']
    ids = {cid: class_abbr, **{CJ[a]['classJob']: a for a in job_abbrs}}
    out = []
    for rid, r in sorted(TRAIT.rows.items()):
        if not r['Name'] or not (1 <= r['Level'] <= MAX_LEVEL) or r['ClassJob'] not in ids:
            continue
        out.append({'traitId': rid, 'name': r['Name'], 'level': r['Level'], 'classJob': r['ClassJob'],
                    'owner': 'class' if r['ClassJob'] == cid else 'job', 'classJobCategory': r['ClassJobCategory'],
                    'quest': r['Quest'], 'value': r['Value']})
    return out


# ------------------------------------------------------------------------------------------------ rules side
def _rules_catalog():
    """action id -> rules ability ids, from every data/jobs/*.json catalog that carries abilities[].sourceActionIds
    (the *-starter.json files, blackmage-v31.json, job-promotions.json)."""
    out = {}
    for p in sorted((ROOT / 'data' / 'jobs').glob('*.json')):
        d = json.load(open(p, encoding='utf-8'))
        ab = d.get('abilities') if isinstance(d, dict) else None
        if isinstance(ab, list) and ab and isinstance(ab[0], dict):
            for a in ab:
                for x in a.get('sourceActionIds') or []:
                    out.setdefault(x, []).append(a['id'])
    return out


RULES = _rules_catalog()


def rules_implemented(abbr):
    return RULES


def kit_info(abbr):
    k = ROOT / 'data' / 'jobs' / 'curated' / (abbr.lower() + '.kit.json')
    if not k.exists():
        return {'kit': None}
    kit = jload(f'data/jobs/curated/{abbr.lower()}.kit.json')
    ar = kit.get('autoRotation') or {}
    return {'kit': f'data/jobs/curated/{abbr.lower()}.kit.json', 'model': ar.get('model'),
            'resources': [{'id': r.get('id')} for r in kit.get('resources', [])]}


def rotation_priority(abbr):
    """implementation_choice: action ids in the order the rules' rotation file mentions them, walking the brackets from
    the lowest level bracket upward (so level-1 actions come first), each bracket's object in document order (singleTarget, burst, resource, upkeep,
    aoe, movement, defensiveUtility, roleDuties)."""
    p = ROOT / 'data' / 'jobs' / 'rotations' / (abbr.lower() + '.json')
    if not p.exists():
        return []
    rot = jload(f'data/jobs/rotations/{abbr.lower()}.json')
    seen, order = set(), []

    def walk(o):
        if isinstance(o, dict):
            if isinstance(o.get('actionId'), int) and o['actionId'] not in seen:
                seen.add(o['actionId']); order.append(o['actionId'])
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    brs = [b for b in rot['brackets'] if b['levelMin'] <= MAX_LEVEL]
    for b in sorted(brs, key=lambda b: b['levelMin']):
        for key in ('singleTarget', 'opener', 'burst', 'resource', 'upkeep', 'aoe', 'movement', 'defensiveUtility', 'roleDuties'):
            walk(b.get(key))
    return order


def build_hotbar(label, block, visible_actions, priority, impl):
    """Ordered action ids for the client hotbar block of this ClassJob (implementation_choice).
    1) rotation-priority ids that are visible to this ClassJob, 2) remaining sheet actions by level. Auto-attack rows
    (7/8) are not Action rows of the class. 12 per bar, bar 0 first."""
    vis = {a['actionId']: a for a in visible_actions}
    order = [i for i in priority if i in vis]
    order += [i for i in sorted(vis, key=lambda i: (vis[i]['level'], i)) if i not in order]
    bars = [order[i:i + BAR_SIZE] for i in range(0, len(order), BAR_SIZE)]
    return {'label': label, 'hotbarDatBlock': block, 'slotType': 1,
            'slotTypeNote': 'HOTBAR.DAT record byte 7 = 1 observed for Action slots (two files); see HOTBAR_DAT.md section',
            'priorityBasis': 'implementation_choice: data/jobs/rotations/<job>.json order, then sheet level',
            'bars': bars[:2], 'overflow': [i for b in bars[2:] for i in b],
            'slots': [{'bar': bi, 'slot': si, 'actionId': a, 'name': vis[a]['name'], 'level': vis[a]['level'],
                       'rulesImplemented': a in impl} for bi, b in enumerate(bars[:2]) for si, a in enumerate(b)]}


# ------------------------------------------------------------------------------------------------ gauge (static knowledge)
UNKNOWN_GAUGE = ('UNKNOWN layout: only the THM/BLM gauge is MEASURED in the repo (gauge_packets.py). Layout must be read from the exe '
                 'copy like the BLM one: switch at 0x8b4ff0 (ClassJob-1) -> gauge vtable -> vf[1] copy routine; payload offset = '
                 'gauge field offset - 6. Until then send a generic zero-data ActorGauge (gauge_packets.actor_gauge(class_job)) '
                 'or none; the rules keep the resource and the client HUD stays empty.')
GAUGE = {
    'THM': ('documented', 'gauge_packets.actor_gauge_blm', {'astralFire/umbralIce': 'payload@4 i8 stance', 'umbralHearts': '@5',
            'polyglot': '@6', 'enochian/paradox/astralSoul': '@7 flags', 'enochian timer': '@2 u16'}),
    'BLM': ('documented', 'gauge_packets.actor_gauge_blm', None),
}


def gauge_block(abbr, resources):
    if abbr in GAUGE:
        status, module, mapping = GAUGE[abbr]
        return {'status': status, 'module': f'work/original-client-run/{module.split(".")[0]}.py', 'function': module,
                'rulesResources': 'astralFire, umbralIce, umbralHearts, polyglot, paradox, enochian (Program.cs gauge emit ~l.1549)',
                'fieldMapping': mapping, 'classJobMustEqualLocalClassJob': True}
    return {'status': 'unknown', 'note': UNKNOWN_GAUGE, 'rulesResources': [r['id'] for r in resources],
            'rulesResourcesNote': 'kit "resources"; empty list = the rules track no job resource for this job yet'}


# ------------------------------------------------------------------------------------------------ job stone
def crystal_for(job_abbr):
    name = None
    j = CJ[job_abbr]
    if j.get('nameTC'):
        name = j['nameTC'] + '之證'
    for r in ITEMS['rows']:
        if r['name'] == name and r.get('ui') is not None:
            return {'item': r['id'], 'name': r['name'], 'source': 'items.json row whose name = <ClassJob TC name>之證 (name rule INFERRED; '
                    'for the 8 jobs with a soulCrystal block it equals starter-and-progression.json)'}
    return None


def job_stone(class_abbr, job_abbr):
    j = CJ[job_abbr]
    uq = j.get('unlockQuest') or {}
    blk = PROG['classes'].get(class_abbr, {}).get('soulCrystal')
    crystal = None
    if blk and CJ[job_abbr]['classJob'] == next((CJ[a]['classJob'] for a in CLASSES[class_abbr] if a == (PROG['classes'][class_abbr]['job'])), None):
        crystal = {'item': blk['item'], 'name': blk['name'], 'source': blk['source']}
    else:
        crystal = crystal_for(job_abbr)
    return {
        'job': job_abbr, 'jobClassJob': j['classJob'], 'requiredClassLevel': uq.get('level', 30),
        'jobQuest': {'id': uq.get('id'), 'name': uq.get('name')} if uq else None,
        'crystal': crystal,
        'switchHotbarBlock': {'from': CJ[class_abbr]['classJob'], 'to': j['classJob']},
        'switchPackets': ['UpdateClassInfo(class_id=job, level, exp: level_packets.update_class_info)',
                          'PlayerStats with job ClassJob modifiers (level_packets.player_stats(class_job=job))',
                          'ActorGauge for the job (generic or measured layout)',
                          'class-job byte of the local spawn (CommonSpawn +0x77): re-spawn or ActorControl (UNMEASURED)'],
        'packetStatus': 'UNTESTED; features.md 3.1 row "Job change by weapon swap" (REFERENCE Kawari change_class_based_on_weapon)',
        'grant': 'rules only: a permanent job change is never granted by a run-level offer (AGENTS.md); the front only mirrors the '
                 'career SelectedJobId the rules set after the job quest + crystal (data/jobs/job-promotions.json)',
    }


# ------------------------------------------------------------------------------------------------ companion look (gear)
def u32_armour(raw):
    return (int(raw) & 0xFFFF) | (((int(raw) >> 16) & 0xFF) << 16)


def companion_look(class_abbr, job_abbr):
    """Class-specific gear only (ClassJobCategory != 所有職業), from the rows the progression file lists as obtainable
    (gil shop / quest reward / starter weapon). Empty slot = keep the generic ENpcBase look. Armour u32 packing is INFERRED."""
    blk = PROG['classes'][class_abbr]
    pools = {}
    for e in blk['shopGear']:
        pools[e['item']] = 'gil-shop'
    for q in blk['classQuestAndJobQuestRewards']:
        for it in q['items']:
            pools.setdefault(it['item'], 'quest-reward')
    sw = blk.get('starterWeapon')
    if sw:
        pools[sw['item']] = 'starter-weapon'
    out = {}
    for lv in BUCKETS:
        abbr = class_abbr if lv < 30 or job_abbr is None else job_abbr
        slots = {}
        for item_id, src in pools.items():
            r = ITEM.get(item_id)
            if not r or r.get('lvEquip', 99) > lv or r.get('cjc') in (None, 0, 1):
                continue
            jobs = CJC_JOBS.get(r['cjc'], [])
            if abbr not in jobs or len(jobs) > 8:
                continue
            for s in r.get('slots', []):
                if s > 12:
                    continue
                key = (r['ilvl'], r['lvEquip'], -r.get('buy', 0))
                if SLOT_NAMES[s] not in slots or key > slots[SLOT_NAMES[s]][0]:
                    slots[SLOT_NAMES[s]] = (key, item_id, src)
        look = {'equipAs': abbr, 'main': 0, 'off': 0, 'gear': {}, 'items': {}}
        for name, (_, item_id, src) in slots.items():
            r = ITEM[item_id]
            look['items'][name] = {'item': item_id, 'name': r['name'], 'ilvl': r['ilvl'], 'lvEquip': r['lvEquip'],
                                   'classJobCategory': r['cjc'], 'source': src}
            if name == 'MainHand':
                look['main'] = int(r.get('mainModel') or 0)
                if r.get('subModel') and 'OffHand' not in slots:      # dual-wield weapons (ROG/NIN daggers) carry the off-hand model
                    look['off'] = int(r['subModel'])
            elif name == 'OffHand':
                look['off'] = int(r.get('mainModel') or r.get('subModel') or 0)
            elif r.get('mainModel'):
                for spawn_name, slot_name in SPAWN_GEAR:
                    if slot_name == name:
                        look['gear'][spawn_name] = u32_armour(r['mainModel'])
        out[str(lv)] = look
    return out


# ------------------------------------------------------------------------------------------------ gaps derived from sheet rows
def gate_notes(actions):
    return {
        'questGated': [{'actionId': a['actionId'], 'name': a['name'], 'level': a['level'], 'unlockLink': a['unlockLink']}
                       for a in actions if a['unlockLink']],
        'questGatedNote': 'client refuses these until the quest-completed flag is set client-side (gate 0x8aac70, level_packets '
                          'header); the packet that sets it is UNKNOWN (play.md E5 gap 8: Scathe/Manaward)',
        'nonMpCost': [{'actionId': a['actionId'], 'name': a['name'], 'level': a['level'], 'costType': a['primaryCostType'],
                       'costValue': a['primaryCostValue']} for a in actions if a['primaryCostType'] not in (0, 3)],
        'nonMpCostNote': 'PrimaryCostType 3 = MP, 0 = none; other types need the client to see a status/resource (THM Thunder: '
                         'type 10 = status 3870, bridge_front.REQUIRED_STATUS); mapping per type is MEASURED only for 10',
        'combo': [{'actionId': a['actionId'], 'name': a['name'], 'comboAfter': a['actionCombo']} for a in actions if a['actionCombo']],
        'weaponRangeActions': [a['actionId'] for a in actions if a['range'] == -1],
        'weaponRangeNote': 'Action.Range -1 = the weapon\'s range: melee for GLA PGL MRD LNC ROG, ranged for ARC (the rules set '
                           'rangeMeters per ability; fast_blade 3). Melee needs a stand-off near the target, see PATCH.md',
        'instantWeaponskills': [a['actionId'] for a in actions if a['actionCategory'] == 3 and a['cast100ms'] == 0],
        'castTimeSpells': [{'actionId': a['actionId'], 'cast100ms': a['cast100ms']} for a in actions
                           if a['actionCategory'] == 2 and a['cast100ms'] > 0],
    }


def build_class(class_abbr):
    jobs = CLASSES[class_abbr]
    cj = CJ[class_abbr]
    actions = select_actions(class_abbr, jobs)
    traits = select_traits(class_abbr, jobs)
    for a in actions:
        a['rulesImplemented'] = a['actionId'] in RULES
        a['rulesAbilities'] = RULES.get(a['actionId'], [])
    by_level = {}
    for a in sorted(actions, key=lambda a: (a['level'], a['actionId'])):
        by_level.setdefault(str(a['level']), []).append(a['actionId'])
    hot = {}
    for abbr in [class_abbr] + jobs:
        cjid = CJ[abbr]['classJob']
        vis = [a for a in actions if abbr in a['usableBy']]
        impl = RULES
        hot[abbr] = build_hotbar(abbr, cjid, vis, rotation_priority(abbr), impl)
    kinfo = {abbr: kit_info(abbr) for abbr in [class_abbr] + jobs}
    out = {
        'schema': 'class-progression/1',
        'generatedBy': 'work/lane-jobs/gen_progression.py (TC sheets read-only via tools/job_audit/local_excel.py)',
        'levelRange': [1, MAX_LEVEL],
        'class': {'classJob': cj['classJob'], 'abbreviation': class_abbr, 'nameTC': cj['nameTC'], 'nameEN': cj['nameEN'],
                  'role': cj.get('role'), 'expArrayIndex': EXP_INDEX.get(cj['classJob']),
                  'creatable': str(cj['classJob']) in CHARAMAKE,
                  'creatableNote': 'charamake-tc.json startingClasses (8 classes: GLA PGL MRD LNC ARC CNJ THM ACN); ROG is not creatable '
                                   '(ItemStartingWeapon 0, StartingTown 0)',
                  'starterWeapon': (CHARAMAKE.get(str(cj['classJob'])) or {}).get('weapon')},
        'jobs': [{'classJob': CJ[j]['classJob'], 'abbreviation': j, 'nameTC': CJ[j]['nameTC'], 'nameEN': CJ[j]['nameEN'],
                  'role': CJ[j].get('role'), 'expArrayIndex': EXP_INDEX.get(CJ[j]['classJob']),
                  'jobStone': job_stone(class_abbr, j)} for j in jobs],
        'sources': {'Action': fp(ACT), 'ClassJobCategory': fp(CCAT), 'Trait': fp(TRAIT),
                    'actionSchema': 'tools/job_audit/schemas/Action.yml (' + (ACT.adaptation or 'no adaptation') + ')',
                    'rules': ['data/jobs/rotations/<job>.json', 'data/jobs/curated/<job>.json', 'data/jobs/curated/<job>.kit.json'],
                    'items': ['data/original-client/items/items.json', 'data/original-client/items/starter-and-progression.json'],
                    'catalogue': 'data/original-client/catalogue/job-quests.json'},
        'tiers': {'actions/traits': 'MEASURED (local TC sheets)', 'hotbar order': 'implementation_choice',
                  'rulesImplemented': 'MEASURED: action id appears in abilities[].sourceActionIds of a data/jobs/*.json catalog (existence only, not proof the auto rotation uses it)',
                  'companionLook': 'MEASURED item rows; armour u32 packing INFERRED (items.json modelNote)'},
        'actions': actions,
        'traits': traits,
        'byLevel': by_level,
        'rules': {'models': kinfo},
        'hotbar': hot,
        'gauge': {abbr: gauge_block(abbr, kinfo[abbr].get('resources', [])) for abbr in [class_abbr] + jobs},
        'clientGates': gate_notes(actions),
        'companionLook': {class_abbr: companion_look(class_abbr, None),
                          **{j: companion_look(class_abbr, j) for j in jobs}},
    }
    return out


def build_later():
    out = {'schema': 'later-jobs-actions/1', 'generatedBy': 'work/lane-jobs/gen_progression.py',
           'note': 'action-per-level data only (ClassJob == job row, IsPlayerAction, not PvP, level 1..100); no hotbar, gauge or '
                   'rules statements. Role actions are not repeated here (see each ARR class file).',
           'sources': {'Action': fp(ACT)}, 'jobs': {}}
    for abbr in LATER_JOBS:
        cid = CJ[abbr]['classJob']
        rows = [{'actionId': rid, 'name': r['Name'], 'level': r['ClassJobLevel']} for rid, r in sorted(ACT.rows.items())
                if r['ClassJob'] == cid and r['IsPlayerAction'] and not r['IsPvP'] and not r['IsRoleAction']
                and 1 <= r['ClassJobLevel'] <= 100 and abbr in CAT_SET.get(r['ClassJobCategory'], set())]
        out['jobs'][abbr] = {'classJob': cid, 'nameTC': CJ[abbr]['nameTC'], 'startingLevel': CJ[abbr]['startingLevel'],
                             'actions': sorted(rows, key=lambda x: (x['level'], x['actionId']))}
    return out


# ------------------------------------------------------------------------------------------------ level-health.json additions
def _base10(level):
    import math
    return math.floor(10 * (12 + 6.625 * (level - 1)) / 10 + 0.5) * 10


def _approx_hp(level, mod):
    return max(1000, _base10(level) * mod // 100)


def build_level_health():
    """data/original-client/level-health.json plus the jobs it lacks (SMN SCH NIN; they fell back to 1000 in
    Bridge.LoadLevelHealth). The existing rows depend only on ClassJob.HpModifier (WHM = BLM = BRD = 105), so SMN and SCH (HP 105,
    MEASURED sheet) reuse that row exactly. NIN (108) has no equal row: implementation_choice approximation
    max(1000, round10(10*(12+6.625*(L-1))) * 108 // 100); its error on the existing rows is measured in the test."""
    d = jload('data/original-client/level-health.json')
    t = jload('data/original-client/thm-progression.json')['classJobs']
    mod = {v['abbreviation']: v['modifiers']['HP'] for v in t.values()}
    for k in ('SMN', 'SCH', 'NIN'):
        assert k not in d['maxHp']
    same = next(k for k, v in d['classJobHpModifier'].items() if v == mod['SMN'] and k not in ('SMN', 'SCH'))
    d['maxHp']['SMN'] = list(d['maxHp'][same]); d['maxHp']['SCH'] = list(d['maxHp'][same])
    d['maxHp']['NIN'] = [_approx_hp(L, mod['NIN']) for L in range(1, 51)]
    for k in ('SMN', 'SCH', 'NIN'):
        d['classJobHpModifier'][k] = mod[k]
    d['lane-jobs-additions'] = {'SMN': 'copy of %s row (same HpModifier %d, MEASURED sheet)' % (same, mod['SMN']),
                                'SCH': 'copy of %s row (same HpModifier %d)' % (same, mod['SCH']),
                                'NIN': 'implementation_choice approximation, HpModifier %d' % mod['NIN']}
    return d


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for c in CLASSES:
        data = build_class(c)
        p = OUT / f'{c}.json'
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('wrote', p.name, len(data['actions']), 'actions', len(data['traits']), 'traits',
              {a: [len(b) for b in h['bars']] for a, h in data['hotbar'].items()})
    lh = HERE / 'changed' / 'data' / 'original-client' / 'level-health.json'
    with open(lh, 'w', encoding='utf-8', newline='\r\n') as f:   # the live file is CRLF
        json.dump(build_level_health(), f, ensure_ascii=False, indent=1)
    print('wrote', lh.name)
    with open(OUT / 'later-jobs.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(build_later(), f, ensure_ascii=False, indent=1)
    print('wrote later-jobs.json')


if __name__ == '__main__':
    main()
