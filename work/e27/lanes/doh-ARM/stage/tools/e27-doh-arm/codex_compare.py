"""Compare Codex crafting/gathering rule packs (work/codex/systems, read-only) with the local sheets for ARM. Reports value mismatches and coverage gaps separately."""
import json
from pathlib import Path
import _arm_data as A
from _sheets import ROOT, table

CODEX = ROOT / 'work/codex/systems'


def compare(items):
    res = {'valueMismatches': [], 'coverageGaps': [], 'checked': []}
    # --- A: Codex crafting sample rows 1-3 re-read from the sheet
    cr = A.jload(CODEX / 'crafting/out/recipes.json')['rows']
    keys = ['CraftType', 'ItemResult', 'AmountResult', 'RecipeLevelTable'] + ['Ingredient[%d]' % i for i in range(8)] + ['AmountIngredient[%d]' % i for i in range(8)]
    rec = table('Recipe', keys, {r['id'] for r in cr})
    lvl = table('RecipeLevelTable', ['ClassJobLevel'], {v['RecipeLevelTable'] for v in rec.values()})
    for r in cr:
        s = rec[r['id']]
        mats = [{'item': s['Ingredient[%d]' % i], 'quantity': s['AmountIngredient[%d]' % i]} for i in range(8) if s['AmountIngredient[%d]' % i]]
        got = (s['CraftType'], lvl[s['RecipeLevelTable']]['ClassJobLevel'], s['ItemResult'], s['AmountResult'], mats)
        want = (r['craftType'], r['level'], r['result'], r['quantity'], [{'item': m['item'], 'quantity': m['quantity']} for m in r['materials']])
        if got != want:
            res['valueMismatches'].append({'pack': 'crafting', 'recipe': r['id'], 'sheet': got, 'codex': want})
    res['checked'].append('crafting sample recipes %s re-read: %d' % ([r['id'] for r in cr], len(cr)))
    # --- B: gathering sample points
    gr = A.jload(CODEX / 'gathering/out/points.json')['rows']
    gp = table('GatheringPoint', ['GatheringPointBase', 'TerritoryType', 'Type', 'Count'], {r['id'] for r in gr})
    gb = table('GatheringPointBase', ['GatheringType', 'GatheringLevel'] + ['Item[%d]' % i for i in range(8)], {v['GatheringPointBase'] for v in gp.values()})
    for r in gr:
        p = gp[r['id']]
        b = gb[p['GatheringPointBase']]
        slots = [b['Item[%d]' % i] for i in range(8)]
        want_slots = [None] * 8
        for m in r['members']:
            want_slots[m['slot']] = m['gatherRow']
        got = (p['GatheringPointBase'], p['TerritoryType'], b['GatheringType'], b['GatheringLevel'], [x or None for x in slots])
        want = (r['base'], r['territory'], r['type'], r['level'], want_slots)
        if got != want:
            res['valueMismatches'].append({'pack': 'gathering', 'point': r['id'], 'sheet': got, 'codex': want})
    res['checked'].append('gathering sample points %s re-read: %d' % ([r['id'] for r in gr], len(gr)))
    # --- C: ARM coverage of the crafting rule
    full = table('Recipe', ['CraftType', 'ItemResult', 'AmountResult', 'Quest', 'RequiredQuality', 'RequiredCraftsmanship', 'RequiredControl', 'ItemRequired', 'StatusRequired',
                            'SecretRecipeBook', 'IsSpecializationRequired', 'IsExpert', 'MaxAdjustableJobLevel']
                 + ['Ingredient[%d]' % i for i in range(8)] + ['AmountIngredient[%d]' % i for i in range(8)])
    gates = ['RequiredQuality', 'RequiredCraftsmanship', 'RequiredControl', 'Quest', 'ItemRequired', 'StatusRequired', 'SecretRecipeBook', 'IsSpecializationRequired', 'IsExpert', 'MaxAdjustableJobLevel']
    arm = {r: v for r, v in full.items() if v['CraftType'] == A.ARM_CRAFTTYPE}
    simple = {r for r, v in arm.items() if not any(v[g] for g in gates)}
    bad = [r for r, v in arm.items() if any((v['AmountIngredient[%d]' % i] < 0) or (v['AmountIngredient[%d]' % i] and v['Ingredient[%d]' % i] <= 1) for i in range(8))]
    res['armRecipes'] = {'total': len(arm), 'codexSimple': len(simple), 'extractorInvariantViolations': bad,
                         'gateBreakdown': {g: sum(1 for v in arm.values() if v[g]) for g in gates}}
    quest_recipes = sorted({r for q in items.values() for e in q.values() for r in e['armRecipes']})
    res['questRecipes'] = {'count': len(quest_recipes), 'codexSimple': sorted(set(quest_recipes) & simple), 'notSimple': sorted(set(quest_recipes) - simple)}
    hq_quests = sorted(int(q) for q, v in items.items() if any(e['hqRequired'] for e in v.values()))
    res['coverageGaps'] += [
        {'gap': 'no ARM recipe is in the Codex sample (recipes 1-3 are all CraftType 1 = %s)' % 'BSM', 'evidence': 'MEASURED crafting/out/recipes.json'},
        {'gap': 'CraftingRules.Start takes craftType from the caller; the pack has no ClassJob->CraftType mapping (ARM ClassJob 10 -> CraftType 2 is INFERRED by name prefix and order)', 'evidence': 'MEASURED crafting.patch CraftingRules.cs Start(...int craftType...)'},
        {'gap': 'CompleteNormal grants a normal-quality item only (TakeMaterials skips HQ stacks; result is added NQ); quests %s require an HQ deliverable (NUM_OF_ITEMS_FILTER_HQ / trade hq=true)' % hq_quests, 'evidence': 'MEASURED crafting.patch + quest Lua'},
        {'gap': 'quest 65814/65820 additionally require melded materia (Lua trailing args); the pack has no materia/meld state (repair pack 7 covers sockets only offline)', 'evidence': 'MEASURED Lua args, meaning INFERRED'},
        {'gap': 'the quest hand-over reads inventory Items with filter + quantity; QuestTradeMulti serves event items only (QuestTradeMulti.cs:10)', 'evidence': 'MEASURED'},
    ]
    # --- D: gathering coverage for the leaf materials
    need = set()

    def walk(n):
        if n.get('gathering'):
            need.add(n['itemId'])
        for c in n.get('ingredients', []):
            walk(c)
    for q in items.values():
        for e in q.values():
            walk(e['tree'])
    sample_items = {m['item'] for r in gr for m in r['members']}
    res['gatheringCoverage'] = {'itemsNeeded': sorted(need), 'inCodexSamples': sorted(need & sample_items), 'uncovered': sorted(need - sample_items)}
    res['coverageGaps'].append({'gap': 'gathering sample = 3 points (採伐 x2, 採掘 x1); %d of %d gatherable quest materials appear in them' % (len(need & sample_items), len(need)), 'evidence': 'MEASURED'})
    # --- E: crystal slot rule (items 2..19 -> crystals container slot item-2)
    nm = table('Item', ['Name'], set(range(2, 20)))
    res['crystalItems'] = {str(k): v['Name'] for k, v in sorted(nm.items())}
    bad_names = [k for k, v in nm.items() if '晶' not in v['Name'] and '星' not in v['Name']]
    if bad_names:
        res['valueMismatches'].append({'pack': 'crafting', 'item': bad_names, 'note': 'items 2..19 are not all shard/crystal/cluster names'})
    return res
