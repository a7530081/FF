"""e27 doh-ARM builder: per-quest definition files, items.json, codex-compare.json, register.json. Writes ONLY under --out (default: scratch)."""
import argparse
import json
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _arm_data as A  # noqa: E402
from _sheets import ROOT, table  # noqa: E402


CRYSTALS = range(2, 20)


def served_from_source(root):
    t = (Path(root) / 'src/Reimagined.Runs/ClientQuests.cs').read_text(encoding='utf-8')
    m = re.search(r'FrontServedCapabilities\s*=[^{]*\{([^}]*)\}', t)
    return sorted(re.findall(r'"([^"]+)"', m.group(1)))


def npc_place(enpc, terrs):
    for t in terrs:
        p = ROOT / ('data/original-client/npcs/%d.json' % t)
        if not p.is_file():
            continue
        for n in A.jload(p)['npcs']:
            if n.get('enpcBaseId') == enpc:
                return {'territoryId': t, 'instanceId': n.get('instanceId'), 'position': n.get('position'), 'evidence': 'client-layout (npcs/%d.json)' % t}
    return None


def build(out):
    qs, need, ids = A.build_items()
    rec, lvl, gi, gb, gp, gt, ct = A.sheets_for(ids)
    arm_rows = {r: v for r, v in rec.items() if v['CraftType'] == A.ARM_CRAFTTYPE}
    by_result = {}
    for r, v in rec.items():
        by_result.setdefault(v['ItemResult'], []).append(r)
    # gathering: item -> [GatheringPoint rows]
    gi_by_item = {}
    for r, v in gi.items():
        gi_by_item.setdefault(v['Item'], []).append(r)
    base_by_gi = {}
    for b, v in gb.items():
        for i in range(8):
            if v['Item[%d]' % i]:
                base_by_gi.setdefault(v['Item[%d]' % i], []).append(b)
    pts_by_base = {}
    for r, v in gp.items():
        pts_by_base.setdefault(v['GatheringPointBase'], []).append(r)
    shops = A.jload(ROOT / 'data/original-client/items/shops.json')['shops']
    shop_by_item = {}
    for s in shops:
        for it in s['items']:
            shop_by_item.setdefault(it['item'], set()).add(s['shop'])

    def gather(item):
        rows = gi_by_item.get(item, [])
        bases = sorted({b for g in rows for b in base_by_gi.get(g, [])})
        pts = sorted({p for b in bases for p in pts_by_base.get(b, [])})
        if not pts:
            return None
        return {'gatheringItemRows': rows, 'bases': len(bases), 'points': len(pts),
                'types': sorted({gt[gb[b]['GatheringType']]['Name'] for b in bases}),
                'territories': sorted({gp[p]['TerritoryType'] for p in pts}),
                'minGatheringLevel': min(gb[b]['GatheringLevel'] for b in bases)}

    loot = A.jload(ROOT / 'data/original-client/items/loot.json')
    drop_by_item = {}
    for r in loot['mobDropRelations']:
        drop_by_item.setdefault(r['item'], set()).add((r['bnpcName'], r['bnpcNameTc']))
    name_ids = set(ids)

    def tree(item, depth, seen):
        """one node: source classification for an item used as a quest deliverable or an ingredient."""
        name_ids.add(item)
        node = {'itemId': item}
        if item in CRYSTALS:
            node['source'] = 'crystal'
            return node
        node['recipes'] = [{'recipe': r, 'craftType': rec[r]['CraftType'], 'level': lvl[rec[r]['RecipeLevelTable']]['ClassJobLevel']}
                           for r in by_result.get(item, [])]
        g = gather(item)
        if g:
            node['gathering'] = g
        if item in shop_by_item:
            node['shops'] = sorted(shop_by_item[item])
        if item in drop_by_item:
            node['mobDrops'] = {'evidence': 'community MobDrop relation (loot.json), NOT TC-verified, no probability', 'bnpcNames': sorted(drop_by_item[item])[:12], 'count': len(drop_by_item[item])}
        if depth > 0 and item not in seen:
            arm = [r for r in by_result.get(item, []) if rec[r]['CraftType'] == A.ARM_CRAFTTYPE] or by_result.get(item, [])
            if arm:
                r = arm[0]
                node['via'] = r
                node['ingredients'] = [dict(tree(rec[r]['Ingredient[%d]' % i], depth - 1, seen | {item}), quantity=rec[r]['AmountIngredient[%d]' % i])
                                       for i in range(8) if rec[r]['AmountIngredient[%d]' % i]]
        node['obtainable'] = bool(node.get('gathering') or node.get('shops') or node.get('ingredients'))
        node['obtainableBy'] = [k for k in ('gathering', 'shops', 'ingredients', 'mobDrops') if node.get(k)]
        return node

    items = {}
    for q, req in need.items():
        for k, e in req.items():
            it = e['itemId']
            rs = by_result.get(it, [])
            arm = [r for r in rs if rec[r]['CraftType'] == A.ARM_CRAFTTYPE]
            node = tree(it, 4, frozenset())
            items.setdefault(str(q), {})[k] = {
                'itemId': it, 'count': (e['needLess'] or [None])[0] if not e.get('tradeSlot') or e['needLess'] else e['tradeSlot']['quantity'],
                'filter': e['filter'], 'hqRequired': e['filter'] == 'NUM_OF_ITEMS_FILTER_HQ' or bool(e.get('tradeSlot', {}).get('hq')),
                'luaExtraArgs': e['extraArgs'], 'tradeSlot': e.get('tradeSlot'),
                'armRecipes': arm, 'otherRecipes': [r for r in rs if r not in arm],
                'canHq': [rec[r]['CanHq'] for r in arm], 'recipeQuestGate': [rec[r]['Quest'] for r in arm],
                'tree': node, 'evidence': 'MEASURED: Lua (client-lua-static) + Recipe/RecipeLevelTable/Item/Gathering* sheets'}
    names = table('Item', ['Name'], name_ids)
    def label(n):
        n['name'] = names[n['itemId']]['Name']
        for c in n.get('ingredients', []):
            label(c)
    for q in items.values():
        for e in q.values():
            e['name'] = names[e['itemId']]['Name']
            label(e['tree'])
    return qs, need, items, rec, lvl, arm_rows, names, gp, gb, gi, gt, ct


def write(out):
    qs, need, items, rec, lvl, arm_rows, names, gp, gb, gi, gt, ct = build(out)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    served = served_from_source(ROOT)
    front = (ROOT / 'work/original-client-run/event_flow.py').read_text(encoding='utf8')
    match = re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', front, re.M)
    if not served or not match or served != sorted(re.findall(r"'([^']+)'", match.group(1))):
        raise ValueError("front and rules capability lists differ")
    arm = A.jload(ROOT / 'data/story/jobquests/ARM.json')
    chain = {c['id']: c for c in arm['chain']}
    jids = {c['id'] for c in arm['chain']}
    reg = {'schema': 'e27-doh-ARM-register/1', 'class': {'classJobId': 10, 'abbr': 'ARM', 'name': '甲冑師', 'craftTypeRow': 2, 'craftTypeName': ct[2]['Name'],
                                                        'mapping': 'INFERRED: ClassJob 8..15 and CraftType 0..7 share order and name prefix (木工師/木工 ... 烹調師/烹調); no link column'},
           'taskLabelNote': '任務稱 鑄甲匠; local TC ClassJob row 10 = 甲冑師 (Abbreviation ARM), journal genre 甲冑師任務; the local name is used',
           'servedCapabilities': served, 'register': [], 'conditional': [], 'closed': []}
    def actor_info(d, qid):
        terrs = sorted({d['issuer']['placement']['territoryId'] if d['issuer'].get('placement') else 128, 128, 129, 628})
        res = {}
        for a in d['scriptActors']:
            res[str(a['id'])] = {'name': a['name'], 'placed': npc_place(a['id'], terrs)}
        return res
    for qid in (A.GUILD,) + A.CHAIN + A.EXTRA:
        if qid == A.GUILD:
            d = A.jload(ROOT / 'data/story/quests/quests/65722.json')
            sc = A.jload(ROOT / 'data/story/scenes/65722.json')
        else:
            d = qs[qid]
        c = chain.get(qid)
        caps, why = [], []
        todos = d['objectives']['todos']
        steps = [{'seq': 0, 'type': 'accept', 'issuer': {'enpcBaseId': d['issuer']['id'], 'name': d['issuer']['name'],
                                                          'placement': d['issuer'].get('placement')}}]
        if qid == A.GUILD:
            steps = [{'seq': 0, 'type': 'guild-join-dialogue', 'issuer': {'enpcBaseId': d['issuer']['id'], 'name': d['issuer']['name'],
                                                                           'placement': d['issuer'].get('placement')}}]
            caps = ['guild-join']
        for t in todos:
            txt = t['text']
            typ = 'report' if '報告' in txt else 'deliver-item' if ('交給' in txt or '查看' in txt) else 'talk'
            steps.append({'todoIndex': t['index'], 'type': typ, 'text': txt, 'qty': t['qty'], 'targets': [x['name'] for x in t['targets']],
                          'levels': t['levelDetails']})
        if qid in need_ids(items):
            caps += ['hand-over', 'craft-item']
            why.append('CRAFT-ITEM: hand-over of crafted inventory Items (quantity/HQ/materia filter); served hand-over = event items (65839 shape, QuestTradeMulti.cs:10)')
        if qid == 65809:
            caps.append('class-unlock')
            why.append('CLASS-UNLOCK: CLASSJOB param 10 (ARM) with UNLOCK_IMAGE_CLASS_ARM / GEARSET_UNLOCK / recipe book; OF_DOH=1 adds ARM=10 and category lookup only; ARM class progression is unverified')
        if qid in A.EXTRA:
            why.append('OUT-OF-LINE: expansion %s (%s); prerequisite 65820 is closed' % (d['expansion']['id'], d['expansion']['name']))
        for t in todos:
            if '〔…〕' in t['text'] and qid in A.EXTRA:
                why.append('placeholder todo text 〔…〕 on a non-RITEM step: item/emote not decoded (OPEN)')
        actors = actor_info(d, qid)
        unplaced = sorted(a['name'] for a in actors.values() if not a['placed'])
        if unplaced:
            why.append('NPC not placed in data/original-client/npcs: ' + ', '.join(unplaced))
        prev = [p['id'] for p in d['requirements']['previousQuests']]
        definition = {
            'questId': qid, 'name': d['name'], 'nativeId': d['nativeId'], 'level': d['requirements']['classJobLevel'],
            'genre': d['journal']['genre'], 'groups': ['doh:ARM'],
            'requirements': {'categoryName': d['requirements']['classJobCategory']['name'], 'categoryId': d['requirements']['classJobCategory']['id'],
                             'startClassJobId': None, 'previous': prev, 'previousJoin': 'all', 'evidence': 'client-sheet'},
            'steps': steps,
            'rewards': {k: d['rewards'][k] for k in ('gil', 'expFactor', 'items', 'optionalItems', 'systemReward', 'action', 'otherReward')},
            'capabilities': sorted(set(caps)), 'tier': 'closed', 'sceneDispatch': 'OPEN (no measured scene order; Lua scenes listed in e27.luaScenes)',
            'e27': {'lane': 'doh-ARM', 'status': 'closed', 'role': 'guild-join (conditional)' if qid == A.GUILD else 'class quest',
                    'itemRequirements': items.get(str(qid), {}),
                    'luaScenes': [{'scene': s['scene'], 'kinds': sorted({x['kind'] for x in s['steps']})} for s in
                                  A.jload(ROOT / ('data/story/scenes/%d.json' % qid))['scenes']] if (ROOT / ('data/story/scenes/%d.json' % qid)).is_file() else None,
                    'actors': actors, 'unservedCapabilities': sorted(set(caps) - set(served)),
                    'blockers': why, 'evidence': {'quest': 'client-sheet (data/story/quests)', 'items': 'MEASURED client-lua-static + sheets', 'meaning': 'INFERRED where marked'}}}
        (out / ('%d.json' % qid)).write_text(json.dumps(definition, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
        entry = {'questId': qid, 'name': d['name'], 'level': definition['level'], 'capabilities': definition['capabilities'],
                 'unserved': definition['e27']['unservedCapabilities'], 'blockers': why, 'previous': prev}
        if qid == A.GUILD:
            entry['note'] = 'only served capability (guild-join); NOT registered: OF_DOH=1 adds lookup only, ARM absent from guild-join-results.json, class state after joining undefined, no consumer for the next quest'
            reg['conditional'].append(entry)
        else:
            reg['closed'].append(entry)
    (out / 'register.json').write_text(json.dumps(reg, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    (out / 'items.json').write_text(json.dumps({'schema': 'e27-doh-ARM-items/1', 'quests': items}, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    import codex_compare
    (out / 'codex-compare.json').write_text(json.dumps(codex_compare.compare(items), ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    return reg, items


def need_ids(items):
    return {int(k) for k in items}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    reg, items = write(a.out)
    print('closed', len(reg['closed']), 'conditional', len(reg['conditional']), 'register', len(reg['register']))
