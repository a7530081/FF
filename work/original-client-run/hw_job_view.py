"""Read-only view of the three independent careers. No class creation or unlocks."""
import json
import os
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# TC class ID: abbreviation, EXP array index, qualification, weapon, soul crystal.
PROFILES = {31: ('MCH', 20, 67232, 10462, 8574),
            32: ('DRK', 21, 67589, 10400, 8839),
            33: ('AST', 22, 67548, 10524, 8840)}


@lru_cache(maxsize=1)
def classes():
    flag = os.environ.get
    names = sorted(s.strip() for s in flag('OF_OPTIONAL_JOBS', '').split(','))
    if (flag('OF_HW_JOBS') != '1' or flag('OF_HW_ENTRY') != '1' or flag('OF_HW_QUALIFICATION') != '1'
            or flag('OF_SOUL_CRYSTALS') != '1' or flag('OF_CLASS_CHANGE') == '0'
            or flag('OF_FIELD_DRAFT') == '1' or flag('OF_QUEST_LOCK_INTERIM') != '0'
            or flag('OF_NO_QUESTS') == '1' or flag('OF_QUEST_EXP_V0') == '1' or flag('OF_PLAYER_STATS') == '0'
            or names != ['AST', 'DRK', 'MCH']):
        raise ValueError('Incomplete OF_HW_JOBS configuration')
    with (ROOT / 'data/original-client/e27-level-cap/classjob.json').open(encoding='utf-8-sig') as f:
        rows = json.load(f)['jobs']
    result = {}
    for row in rows:
        cls = row['id']
        if cls not in PROFILES:
            continue
        abbr, index, quest, _, _ = PROFILES[cls]
        if (cls in result or row['abbr'] != abbr or row['parentId'] != cls or row['expArrayIndex'] != index
                or row['unlockQuest'] != quest or row['isLimitedJob'] or row['startingLevel'] != 30):
            raise ValueError('Invalid TC ClassJob %s' % cls)
        result[cls] = dict(row, abbreviation=abbr)
    if result.keys() != PROFILES.keys():
        raise ValueError('Missing TC ClassJob rows')
    return result


@lru_cache(maxsize=1)
def _equipment():
    with (ROOT / 'data/original-client/items/items.json').open(encoding='utf-8-sig') as f:
        return {r['id']: (r['mainModel'], r.get('subModel', '0'), r['name'])
                for r in json.load(f)['rows'] if r.get('mainModel') and r.get('slots')}


def appearance(cls, career):
    # This is a display projection only. An unverified loadout supplies no
    # synthetic weapon, crystal or class-specific starter equipment.
    from inventory_flow import spawn_models
    abbr, _, quest, weapon, stone = PROFILES[cls]
    receipt = (career.get('optionalEntryReceipts') or {}).get(abbr) or {}
    slots = ((career.get('clientInventory') or {}).get('containers') or {}).get('1000') or {}
    if (career.get('selectedJobId') != abbr or receipt.get('quest') != quest
            or receipt.get('weapon') != weapon or receipt.get('stone') != stone
            or (slots.get('0') or {}).get('itemId') != weapon or (slots.get('13') or {}).get('itemId') != stone):
        raise ValueError('Incomplete equipped job record %s' % abbr)
    rows = _equipment()
    equipped = []
    for slot, stack in slots.items():
        item = stack['itemId']
        if item in rows and slot != '13':
            main, sub, _ = rows[item]
            equipped.append(dict(slot=int(slot), item=item, main=main, sub=sub, hq=stack.get('hq', False)))
    main, off, gear = spawn_models(equipped)
    if not main:
        raise ValueError('Missing TC weapon model %s' % weapon)
    return (main, off, gear, [rows[weapon][2]]), weapon
