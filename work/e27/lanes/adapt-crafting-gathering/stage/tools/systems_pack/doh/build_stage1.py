"""E27 lane adapt-crafting-gathering: build / check the stage-1 crafter+gatherer rule data from the installed TC sheets (read only).

Usage (venv python -I -B -X utf8):
  build_stage1.py build --repo <repo> --tc <TC install root> [--out <file>]
  build_stage1.py check --repo <repo> --tc <TC install root>     (rebuild in memory, compare with the shipped file)
Defaults: --repo = env E27_REPO or the folder three levels up; --tc = env E27_TC (required for build/check).

Column NAMES come from the R10 community schema (clue data); a column is used only when the local EXH offset and type of that column
equal the schema's original_offset / original_type_code (same rule as the doh-MIN / doh-WVR lanes). Values are read from the local sheets.
Quest item requirements come from the decoded quest Lua in data/story/scenes/<id>.json (GetTodoArgs: GetNumOfItems(RITEMk, FILTER) vs N).
Nothing here is client behaviour; formulas the sheets do not determine are not computed here (see DESIGN.md).
"""
import argparse, hashlib, json, os, re, sys
from pathlib import Path

CLASSES = ['CRP', 'BSM', 'ARM', 'GSM', 'LTW', 'WVR', 'ALC', 'CUL', 'MIN', 'BTN', 'FSH']
STAGE1_MAX_LEVEL = 10


def loader(repo: Path, tc: Path):
    sys.path.insert(0, str(repo / 'tools/job_audit'))
    from local_excel import read_sheet  # noqa: E402
    exd = tc / '素材提取/named_tables/exd'
    schema = tc / 'FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema'
    hashes = {}

    def table(name, keys, ids=None):
        layout = json.loads((schema / (name + '.json')).read_bytes())
        hdr = hashlib.sha256((exd / (name + '.exh')).read_bytes()).hexdigest()
        hashes[name] = {'exhSha256': hdr, 'matchesSchemaHeader': hdr == layout.get('header_sha256')}
        fields = {f['name']: f for f in layout['fields'] if f['name'] in keys}
        missing = set(keys) - fields.keys()
        if missing:
            raise SystemExit(f'{name}: schema lacks {sorted(missing)}')
        sheet = read_sheet(exd, name, row_ids=set(ids) if ids is not None else None,
                           source_columns={f['original_index'] for f in fields.values()})
        phys = {c['sourceColumn']: c for c in sheet.columns}
        mp = {}
        for k, f in fields.items():
            c = phys[f['original_index']]
            if (c['offset'], c['type']) != (f['original_offset'], f['original_type_code']):
                raise SystemExit(f'{name}.{k}: local EXH offset/type differ from the schema clue; column not used')
            mp[k] = c['name']
        return {i: {k: d[v] for k, v in mp.items()} for i, d in sheet.rows.items()}
    return table, hashes


def num(v):
    return int(v) if isinstance(v, (int, bool)) else int(v or 0)


def quest_requirements(repo: Path, qid: int):
    """RITEM requirements from the decoded Lua (MEASURED client-lua-static). Returns [] for a quest without an item hand-over."""
    qp = json.loads((repo / f'data/story/quests/quests/{qid}.json').read_text('utf-8'))
    ritems = {p['instruction']: p['value'] for p in qp.get('questParams', []) if p['instruction'].startswith('RITEM')}
    extra = {'classJobParam': next((p['value'] for p in qp.get('questParams', []) if p['instruction'] == 'CLASSJOB'), None),
             'classJobCategory': (qp.get('requirements') or {}).get('classJobCategory'),
             'classJobRequired': (qp.get('requirements') or {}).get('classJobRequired'),
             'unlockParams': [p['instruction'] for p in qp.get('unlockParams') or []]}
    sp = repo / f'data/story/scenes/{qid}.json'
    if not sp.exists():
        return [], 'no-scene-file', extra
    sc = json.loads(sp.read_text('utf-8'))
    todo = (sc.get('hooks') or {}).get('GetTodoArgs') or {}
    reqs = []
    for st in todo.get('steps', []):
        a = st.get('args') or []
        if len(a) == 2 and isinstance(a[0], dict) and 'GetNumOfItems' in (a[0].get('expr') or '') and isinstance(a[1], int):
            m = re.search(r'GetNumOfItems\((RITEM\d)(?:,\s*(NUM_OF_ITEMS_FILTER_\w+))?', a[0]['expr'])
            if m and m.group(1) in ritems and not any(r['ritem'] == m.group(1) for r in reqs):
                reqs.append({'ritem': m.group(1), 'item': ritems[m.group(1)], 'count': a[1],
                             'filter': m.group(2) or 'unfiltered', 'luaCondition': st.get('condition')})
    return reqs, None, extra


def build(repo: Path, tc: Path):
    table, hashes = loader(repo, tc)
    cj = table('ClassJob', ['Name', 'Abbreviation', 'ClassJobCategory', 'DohDolJobIndex', 'ExpArrayIndex'])
    cjc = table('ClassJobCategory', ['Name'] + CLASSES)
    craft_type = table('CraftType', ['Name'])
    gtype = table('GatheringType', ['Name'])
    classes = []
    for i, r in sorted(cj.items()):
        if r['Abbreviation'] in CLASSES:
            role = 'crafter' if num(r['ClassJobCategory']) == 33 else 'gatherer' if num(r['ClassJobCategory']) == 32 else 'other'
            own_cats = [c for c, row in sorted(cjc.items()) if row.get(r['Abbreviation']) and sum(bool(row.get(x)) for x in CLASSES) == 1]
            classes.append({'classJob': i, 'abbr': r['Abbreviation'], 'name': r['Name'], 'classJobCategory': num(r['ClassJobCategory']),
                            'role': role, 'dohDolJobIndex': num(r['DohDolJobIndex']), 'expArrayIndex': num(r['ExpArrayIndex']),
                            'craftType': num(r['DohDolJobIndex']) if role == 'crafter' else None,
                            'craftTypeName': craft_type[num(r['DohDolJobIndex'])]['Name'] if role == 'crafter' else None,
                            'ownCategories': [{'id': c, 'name': cjc[c]['Name']} for c in own_cats if cjc[c]['Name']]})
    # quests of stage 1 (chain level <= 10) and their previous guild-join quests
    quests, wanted_items = [], {}
    for c in classes:
        jq = json.loads((repo / f"data/story/jobquests/{c['abbr']}.json").read_text('utf-8'))
        chain = [q for q in jq['chain'] if (q.get('level') or 99) <= STAGE1_MAX_LEVEL]
        first = chain[0] if chain else None
        guild = [p for p in (first or {}).get('previousQuests', []) if not p.get('inChain', False)]
        for g in guild:
            gq = json.loads((repo / f"data/story/quests/quests/{g['id']}.json").read_text('utf-8'))
            _, _, gx = quest_requirements(repo, g['id'])
            quests.append({'quest': g['id'], 'name': gq['name'], 'level': (gq.get('requirements') or {}).get('classJobLevel'),
                           'class': c['abbr'], 'kind': 'guild-join', 'previous': [p['id'] for p in (gq.get('requirements') or {}).get('previousQuests', [])],
                           'issuer': (gq.get('issuer') or {}).get('id'), 'target': None, 'requirements': [], 'requirementIssue': None,
                           'reward': None, **gx})
        for q in chain:
            reqs, issue, extra = quest_requirements(repo, q['id'])
            for r in reqs:
                wanted_items.setdefault(r['item'], set()).add(c['abbr'])
            quests.append({'quest': q['id'], 'name': q['name'], 'level': q['level'], 'class': c['abbr'],
                           'kind': 'item-hand-over' if reqs else 'talk',
                           'previous': [p['id'] for p in q.get('previousQuests', [])],
                           'issuer': q['issuer']['id'], 'target': (q.get('target') or {}).get('id'),
                           'requirements': reqs, 'requirementIssue': issue,
                           'reward': q.get('reward'), **extra})
    # recipes: every Recipe row producing a wanted item, then their ingredients recursively (depth 4)
    rkeys = (['CraftType', 'RecipeLevelTable', 'ItemResult', 'AmountResult', 'DifficultyFactor', 'QualityFactor', 'DurabilityFactor',
              'MaterialQualityFactor', 'RequiredCraftsmanship', 'RequiredControl', 'CanHq', 'ExpRewarded', 'SecretRecipeBook', 'Quest',
              'ItemRequired', 'StatusRequired', 'IsSpecializationRequired', 'IsExpert']
             + [f'Ingredient[{k}]' for k in range(8)] + [f'AmountIngredient[{k}]' for k in range(8)])
    recipe = table('Recipe', rkeys)
    by_result = {}
    for rid, r in recipe.items():
        if num(r['ItemResult']) > 0:
            by_result.setdefault(num(r['ItemResult']), []).append(rid)
    rlt = table('RecipeLevelTable', ['ClassJobLevel', 'Stars', 'SuggestedCraftsmanship', 'Difficulty', 'Quality', 'ProgressDivider',
                                     'QualityDivider', 'ProgressModifier', 'QualityModifier', 'Durability', 'ConditionsFlag'])
    recipes, frontier, seen = {}, list(wanted_items), set()
    for _ in range(4):
        nxt = []
        for it in frontier:
            if it in seen:
                continue
            seen.add(it)
            for rid in by_result.get(it, []):
                r = recipe[rid]
                lv = rlt[num(r['RecipeLevelTable'])]
                ings = [{'item': num(r[f'Ingredient[{k}]']), 'amount': num(r[f'AmountIngredient[{k}]'])}
                        for k in range(8) if num(r[f'Ingredient[{k}]']) > 0 and num(r[f'AmountIngredient[{k}]']) > 0]
                gates = {k: num(r[k]) for k in ['SecretRecipeBook', 'Quest', 'ItemRequired', 'StatusRequired', 'RequiredCraftsmanship',
                                                 'RequiredControl'] if num(r[k])}
                gates.update({k: True for k in ['IsSpecializationRequired', 'IsExpert'] if r[k]})
                recipes[rid] = {'recipe': rid, 'craftType': num(r['CraftType']), 'result': it, 'amountResult': num(r['AmountResult']),
                                'ingredients': ings, 'recipeLevelTable': num(r['RecipeLevelTable']),
                                'factors': {'difficulty': num(r['DifficultyFactor']), 'quality': num(r['QualityFactor']),
                                            'durability': num(r['DurabilityFactor']), 'materialQuality': num(r['MaterialQualityFactor'])},
                                'canHq': bool(r['CanHq']), 'expRewarded': bool(r['ExpRewarded']), 'gates': gates,
                                'level': {k[0].lower() + k[1:]: num(v) for k, v in lv.items()}}
                nxt += [g['item'] for g in ings]
        frontier = nxt
    # gathering: GatheringItem -> GatheringPointBase.Item[] -> placed GatheringPoint rows
    gi = table('GatheringItem', ['Item', 'GatheringItemLevel', 'IsHidden', 'PerceptionReq'])
    gilct = table('GatheringItemLevelConvertTable', ['GatheringItemLevel', 'Stars'])
    gpb = table('GatheringPointBase', ['GatheringType', 'GatheringLevel'] + [f'Item[{k}]' for k in range(8)])
    gp = table('GatheringPoint', ['GatheringPointBase', 'TerritoryType', 'PlaceName', 'Type', 'Count', 'GatheringSubCategory',
                                  'GatheringPointBonus[0]', 'GatheringPointBonus[1]'])
    egp = table('ExportedGatheringPoint', ['X', 'Y', 'Radius', 'GatheringType', 'GatheringPointType'])
    place = table('PlaceName', ['Name'])
    leaf_items = set(wanted_items) | {g['item'] for r in recipes.values() for g in r['ingredients']}
    gi_by_item = {}
    for rid, r in gi.items():
        gi_by_item.setdefault(num(r['Item']), []).append(rid)
    base_rows = {}
    for bid, b in gpb.items():
        for k in range(8):
            if num(b[f'Item[{k}]']):
                base_rows.setdefault(num(b[f'Item[{k}]']), []).append((bid, k))
    points_by_base = {}
    for pid, p in gp.items():
        points_by_base.setdefault(num(p['GatheringPointBase']), []).append(pid)
    gather = {}
    used_bases = set()
    for it in sorted(leaf_items):
        rows = []
        for gid in gi_by_item.get(it, []):
            g = gi[gid]
            lvl_row = gilct.get(num(g['GatheringItemLevel']), {})
            for bid, slot in base_rows.get(gid, []):
                b = gpb[bid]
                placed = [pid for pid in points_by_base.get(bid, []) if num(gp[pid]['TerritoryType']) > 1]
                used_bases.add(bid)
                rows.append({'gatheringItem': gid, 'gatheringItemLevel': num(g['GatheringItemLevel']),
                             'gatheringItemLevelRow': {'gatheringItemLevel': num(lvl_row.get('GatheringItemLevel')),
                                                       'stars': num(lvl_row.get('Stars'))},
                             'isHidden': bool(g['IsHidden']), 'perceptionReq': num(g['PerceptionReq']),
                             'base': bid, 'slot': slot, 'gatheringType': num(b['GatheringType']),
                             'gatheringTypeName': gtype[num(b['GatheringType'])]['Name'], 'baseLevel': num(b['GatheringLevel']),
                             'placedPoints': placed})
        if rows:
            gather[it] = rows
    points = {}
    for bid in sorted(used_bases):
        b = gpb[bid]
        for pid in points_by_base.get(bid, []):
            p = gp[pid]
            if num(p['TerritoryType']) <= 1:
                continue
            e = egp.get(bid)  # ExportedGatheringPoint is keyed by GatheringPointBase id (MEASURED row ids 10..1295); meaning INFERRED
            bonus = [num(p['GatheringPointBonus[0]']), num(p['GatheringPointBonus[1]'])]
            points[pid] = {'point': pid, 'base': bid, 'territory': num(p['TerritoryType']), 'placeName': num(p['PlaceName']),
                           'placeNameText': place.get(num(p['PlaceName']), {}).get('Name', ''), 'type': num(p['Type']), 'count': num(p['Count']),
                           'subCategory': num(p['GatheringSubCategory']), 'bonus': [x for x in bonus if x],
                           'gatheringType': num(b['GatheringType']), 'baseLevel': num(b['GatheringLevel']),
                           'baseItems': [num(b[f'Item[{k}]']) for k in range(8)],
                           'exportedByBase': None if e is None else {'x': e['X'], 'y': e['Y'], 'radius': num(e['Radius']),
                                                               'gatheringType': num(e['GatheringType']),
                                                               'gatheringPointType': num(e['GatheringPointType'])}}
    # actions available at level <= 10 (crafting: CraftAction rows; gathering: Action rows of ClassJob 16/17)
    ca = table('CraftAction', ['Name', 'Description', 'ClassJob', 'ClassJobLevel', 'Cost', 'QuestRequirement',
                               'CRP', 'BSM', 'ARM', 'GSM', 'LTW', 'WVR', 'ALC', 'CUL'])
    craft_actions = []
    for aid, a in sorted(ca.items()):
        if a['Name'] and 0 < num(a['ClassJobLevel']) <= STAGE1_MAX_LEVEL and num(a['ClassJob']) == 8:
            desc = a['Description'] or ''
            craft_actions.append({'craftAction': aid, 'name': a['Name'], 'level': num(a['ClassJobLevel']), 'cpCost': num(a['Cost']),
                                  'questRequirement': num(a['QuestRequirement']),
                                  'perClass': {k: num(a[k]) for k in ['CRP', 'BSM', 'ARM', 'GSM', 'LTW', 'WVR', 'ALC', 'CUL']},
                                  'descriptionText': desc, 'textValues': text_values(desc)})
    act = table('Action', ['Name', 'ClassJob', 'ClassJobLevel', 'PrimaryCostType', 'PrimaryCostValue', 'IsPlayerAction', 'ActionCategory'])
    at = table('ActionTransient', ['Description'])
    gather_actions, craft_actions_battle = [], []
    for aid, a in sorted(act.items()):
        if not a['IsPlayerAction'] or not a['Name'] or not (0 < num(a['ClassJobLevel']) <= STAGE1_MAX_LEVEL):
            continue
        job = num(a['ClassJob'])
        desc = at.get(aid, {}).get('Description', '') or ''
        row = {'action': aid, 'name': a['Name'], 'classJob': job, 'level': num(a['ClassJobLevel']), 'primaryCostType': num(a['PrimaryCostType']),
               'primaryCostValue': num(a['PrimaryCostValue']), 'actionCategory': num(a['ActionCategory']), 'descriptionText': desc}
        if job in (16, 17):
            gather_actions.append(row)
        elif 8 <= job <= 15:
            row['textValues'] = text_values(desc)
            craft_actions_battle.append(row)
    gexp = table('GatheringExp', ['Exp'])
    pg = table('ParamGrow', ['ExpToNext'], ids=range(1, STAGE1_MAX_LEVEL + 2))
    want_names = leaf_items | {r['result'] for r in recipes.values()} | {g['item'] for r in recipes.values() for g in r['ingredients']}
    item_sheet = table('Item', ['Name', 'StackSize', 'PriceMid', 'PriceLow'], ids=want_names)
    names = {k: v['Name'] for k, v in item_sheet.items()}
    shops = json.loads((repo / 'data/original-client/items/shops.json').read_text('utf-8'))['shops']
    gil = {}
    for s in shops:
        for it in s.get('items', []):
            if it['item'] in leaf_items:
                gil.setdefault(it['item'], []).append({'shop': s['shop'], 'price': it['price'], 'questGate': s.get('questGate'),
                                                      'sellerTerritories': sorted({x.get('territory') for x in s.get('sellers', []) if x.get('territory')})})
    out = {
        'schema': 'e27-doh-stage1/1',
        'stage1MaxLevel': STAGE1_MAX_LEVEL,
        'labels': 'Values MEASURED from installed TC sheets (column names: R10 schema clue, offset/type checked) and decoded quest Lua; '
                  'derived fields (textValues) are MEASURED text parsed by regex; see DESIGN.md for formulas that stay OPEN.',
        'sheetHeaders': hashes,
        'classes': classes,
        'gatheringTypes': {i: r['Name'] for i, r in sorted(gtype.items())},
        'quests': quests,
        'recipes': [recipes[k] for k in sorted(recipes)],
        'gather': [{'item': k, 'rows': v} for k, v in sorted(gather.items())],
        'points': [points[k] for k in sorted(points)],
        'craftActions': craft_actions,
        'craftActionsInActionSheet': craft_actions_battle,
        'gatherActions': gather_actions,
        'gatheringExp': {i: num(r['Exp']) for i, r in sorted(gexp.items()) if i <= 15},
        'paramGrowExpToNext': {i: num(r['ExpToNext']) for i, r in sorted(pg.items())},
        'itemNames': {k: names.get(k) for k in sorted(want_names)},
        'gilShops': {k: v for k, v in sorted(gil.items())},
    }
    return out


def text_values(desc: str):
    """Numbers stated in a crafting action tooltip (MEASURED text). Keys are the TC words found verbatim."""
    vals = {}
    for key in ['效率', '耐久消耗', '耐久', '成功率', '持續時間', '製作力']:
        m = re.search(key + r'[：:]\s*(\d+)', desc)
        if m:
            vals[key] = int(m.group(1))
    return vals


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=False) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['build', 'check'])
    ap.add_argument('--repo', default=os.environ.get('E27_REPO') or str(Path(__file__).resolve().parents[3]))
    ap.add_argument('--tc', default=os.environ.get('E27_TC'))
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    if not a.tc:
        raise SystemExit('--tc or E27_TC is required (TC install root, read only)')
    repo, tc = Path(a.repo), Path(a.tc)
    shipped = Path(a.out) if a.out else repo / 'data/original-client/systems/doh-stage1/stage1.json'
    text = dump(json.loads(json.dumps(build(repo, tc))))  # round-trip: int keys become strings as on disk
    if a.mode == 'build':
        shipped.parent.mkdir(parents=True, exist_ok=True)
        shipped.write_text(text, 'utf-8', newline='\n')
        print('wrote', shipped)
    else:
        same = shipped.exists() and shipped.read_text('utf-8') == text
        print('stage1.json', 'matches the sheets' if same else 'DIFFERS from a fresh build')
        sys.exit(0 if same else 1)


if __name__ == '__main__':
    main()
