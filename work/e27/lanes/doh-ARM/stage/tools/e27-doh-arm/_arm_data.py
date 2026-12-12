"""Item requirements, recipes and gathering availability of the ARM class quests (read-only; sheets + data/story)."""
import json
import re
from pathlib import Path
from _sheets import ROOT, table

CHAIN = (65809, 65810, 65811, 65812, 65813, 65814, 65815, 65816, 65817, 65818, 65819, 65820)   # class phase to Lv50 (ARM.json order 0-11)
EXTRA = (67574,)   # Lv50 but expansion 1 (data/story quests expansion field), outside the 2.0 line
GUILD = 65722
ARM_CLASSJOB = 10
ARM_CRAFTTYPE = 2
FILTERS = {'NUM_OF_ITEMS_FILTER_NQ_OR_HQ': 'any', 'NUM_OF_ITEMS_FILTER_NQ_AND_HQ': 'any', 'NUM_OF_ITEMS_FILTER_HQ': 'hq-only'}


def jload(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def quest(qid):
    return jload(ROOT / ('data/story/quests/quests/%d.json' % qid))


def lua_items(qid):
    """Per RITEM: required count and filter, from the quest Lua (client-lua-static); meaning of the trailing args is INFERRED."""
    p = ROOT / ('data/story/scenes/%d.json' % qid)
    if not p.is_file():
        return {}
    s = p.read_text(encoding='utf-8')
    out = {}
    for m in re.finditer(r'GetNumOfItems\((RITEM\d), (NUM_OF_ITEMS_FILTER_\w+), (\w+), (\w+)((?:, \d+)*)\)\s*(<\s*\d+)?', s):
        k = m.group(1)
        e = out.setdefault(k, {'filter': m.group(2), 'needLess': set(), 'extraArgs': set()})
        if m.group(6):
            e['needLess'].add(int(m.group(6).replace('<', '').strip()))
        if m.group(5):
            e['extraArgs'].add(m.group(5).strip(', ').replace(' ', ''))
    for m in re.finditer(r'\{(\d)=(RITEM\d), 2=(\d+), 3=(true|false), 4=(\d+), 5=(\d+), 6=(\d+), 7=(\d+), 8=(\d+)\}', s):
        e = out.setdefault(m.group(2), {'filter': None, 'needLess': set(), 'extraArgs': set()})
        e['tradeSlot'] = {'slot': int(m.group(1)), 'quantity': int(m.group(3)), 'hq': m.group(4) == 'true',
                          'args4to8': [int(m.group(i)) for i in range(5, 10)]}
    for e in out.values():
        e['needLess'] = sorted(e['needLess'])
        e['extraArgs'] = sorted(e['extraArgs'])
    return out


def build_items():
    qs = {q: quest(q) for q in CHAIN + EXTRA}
    need = {}
    for q, d in qs.items():
        params = {p['instruction']: p['value'] for p in d['questParams']}
        li = lua_items(q)
        for k, v in params.items():
            if k.startswith('RITEM'):
                need.setdefault(q, {})[k] = {'itemId': v, **li.get(k, {})}
    ids = {e['itemId'] for q in need.values() for e in q.values()}
    return qs, need, ids


def sheets_for(item_ids):
    rec = table('Recipe', ['CraftType', 'ItemResult', 'AmountResult', 'RecipeLevelTable', 'Quest', 'RequiredQuality', 'RequiredCraftsmanship',
                           'RequiredControl', 'ItemRequired', 'StatusRequired', 'SecretRecipeBook', 'IsSpecializationRequired', 'IsExpert',
                           'CanHq', 'MaxAdjustableJobLevel']
                + ['Ingredient[%d]' % i for i in range(8)] + ['AmountIngredient[%d]' % i for i in range(8)])
    lvl = table('RecipeLevelTable', ['ClassJobLevel'])
    gi = table('GatheringItem', ['Item', 'IsHidden'])
    gb = table('GatheringPointBase', ['GatheringType', 'GatheringLevel'] + ['Item[%d]' % i for i in range(8)])
    gp = table('GatheringPoint', ['GatheringPointBase', 'TerritoryType', 'PlaceName', 'Type', 'Count'])
    gt = table('GatheringType', ['Name'])
    ct = table('CraftType', ['Name'])
    return rec, lvl, gi, gb, gp, gt, ct


def journal_items(d):
    """Item ids embedded in journal SeString raw hex (tag 'Item', packed int; client-sheet text): {row key: [ids]}."""
    out = {}
    for j in d['text']['journal']:
        h = j.get('rawHex') or ''
        ids = []
        for m in re.finditer(r'4974656d(f1|f2|f3|f4)', h):
            n = {'f1': 1, 'f2': 2, 'f3': 3, 'f4': 4}[m.group(1)]
            ids.append(int(h[m.end():m.end() + 2 * n], 16))
        if ids:
            out[j['key']] = ids
    return out
