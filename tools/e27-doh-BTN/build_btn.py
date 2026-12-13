"""doh-BTN lane builder: Botanist (ClassJob 17, TC name 園藝師) class quests Lv1-50 -> per-quest definition files + register.json +
Codex gathering-pack cross-check.  Read-only on all sources.
  python -I -B -X utf8 build_btn.py --out-root <dir>     (writes <dir>/data/original-client/quests/e27-doh-BTN/*.json)
Evidence labels in every output: MEASURED (sheet row / file), INFERRED, OPEN."""

if __name__ == "__main__":
    import sys, json, re
    from pathlib import Path
    HERE = Path(__file__).resolve().parent
    sys.path.insert(0, str(HERE))
    from _sheets import *   # REPO, table, HEADERS

    CHAIN = [65729, 65539, 65744, 65540, 65541, 65542, 65543, 65544, 65545, 65546, 65547, 65548, 65549]
    cs = (REPO / 'src/Reimagined.Runs/ClientQuests.cs').read_text(encoding='utf8')
    py = (REPO / 'work/original-client-run/event_flow.py').read_text(encoding='utf8')
    served = set(re.findall(r'"([^"]+)"', re.search(r'FrontServedCapabilities\s*=[^{]*\{([^}]*)\}', cs).group(1)))
    front = set(re.findall(r"'([^']+)'", re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', py, re.M).group(1)))
    if not served or served != front:
        raise ValueError('front and rules capability lists differ')
    BTN = 17
    BTN_TYPES = {2: "採伐", 3: "割草"}   # GatheringType rows (names MEASURED from the sheet; the type->class link is INFERRED, no sheet column)
    out_root = Path(sys.argv[sys.argv.index('--out-root') + 1]) if '--out-root' in sys.argv else HERE / 'out'
    OUT = out_root / 'data/original-client/quests/e27-doh-BTN'
    OUT.mkdir(parents=True, exist_ok=True)

    quests = {q: json.load(open(REPO / f'data/story/quests/quests/{q}.json', encoding='utf-8')) for q in CHAIN}
    scenes = {q: json.load(open(REPO / f'data/story/scenes/{q}.json', encoding='utf-8')) for q in CHAIN}
    ritem = {q: [p['value'] for p in d['questParams'] if re.fullmatch(r'RITEM\d+', p['instruction'])] for q, d in quests.items()}

    need = {i for l in ritem.values() for i in l}
    for d in quests.values():
        for it in d['rewards']['items'] + d['rewards']['optionalItems']:
            need.add(it['itemId'])
    items = table('Item', ['Name'], need)
    gi = table('GatheringItem', ['Item', 'GatheringItemLevel', 'IsHidden'])
    gb = table('GatheringPointBase', ['GatheringType', 'GatheringLevel'] + [f'Item[{i}]' for i in range(8)])
    gp = table('GatheringPoint', ['GatheringPointBase', 'TerritoryType', 'PlaceName', 'Type', 'Count', 'GatheringSubCategory'])
    gt = table('GatheringType', ['Name'])
    pn = table('PlaceName', ['Name'])
    glc = table('GatheringItemLevelConvertTable', ['GatheringItemLevel', 'Stars'])
    rec = table('Recipe', ['CraftType', 'ItemResult'])
    cjc = table('ClassJobCategory', ['Name', 'BTN', 'MIN', 'FSH'], {18, 32})
    cj = table('ClassJob', ['Name', 'Abbreviation', 'NameEnglish', 'UnlockQuest', 'StartingLevel', 'DohDolJobIndex', 'ClassJobCategory'], {17})
    shops = json.load(open(REPO / 'data/original-client/items/shops.json', encoding='utf-8'))['shops']
    shop_of = {}
    for s in shops:
        for it in s['items']:
            shop_of.setdefault(it['item'], []).append({'shop': s['shop'], 'price': it.get('price'), 'sellers': s.get('sellers') or []})
    item_to_gi = {}
    for g, v in gi.items():
        item_to_gi.setdefault(v['Item'], []).append(g)
    base_has = {}
    for b, v in gb.items():
        for i in range(8):
            if v[f'Item[{i}]']:
                base_has.setdefault(v[f'Item[{i}]'], []).append((b, i))
    pts_by_base = {}
    for p, v in gp.items():
        pts_by_base.setdefault(v['GatheringPointBase'], []).append(p)
    recipes_by_result = {}
    for r, v in rec.items():
        if v['ItemResult']:
            recipes_by_result.setdefault(v['ItemResult'], []).append({'recipe': r, 'craftType': v['CraftType']})

    def gathering(item):
        res = []
        for g in item_to_gi.get(item, []):
            for b, slot in base_has.get(g, []):
                bb = gb[b]
                places = {}
                for p in pts_by_base.get(b, []):
                    k = (gp[p]['TerritoryType'], gp[p]['PlaceName'])
                    e = places.setdefault(k, {'territory': k[0], 'place': pn.get(k[1], {}).get('Name'), 'placeNameRow': k[1], 'points': [],
                                              'placeless': k[0] <= 1 or not pn.get(k[1], {}).get('Name')})
                    e['points'].append(p)
                lvl = glc.get(gi[g]['GatheringItemLevel'], {})
                res.append({'gatheringItemRow': g, 'hidden': gi[g]['IsHidden'], 'itemLevelRow': gi[g]['GatheringItemLevel'],
                            'itemLevel': lvl.get('GatheringItemLevel'), 'stars': lvl.get('Stars'),
                            'base': b, 'slot': slot, 'gatheringType': bb['GatheringType'], 'typeName': gt.get(bb['GatheringType'], {}).get('Name'),
                            'botanistType': bb['GatheringType'] in BTN_TYPES, 'baseLevel': bb['GatheringLevel'],
                            'places': sorted(places.values(), key=lambda e: (e['territory'], e['placeNameRow'])), 'pointCount': sum(len(e['points']) for e in places.values())})
        return res

    def item_info(i):
        gath = gathering(i)
        return {'item': i, 'name': items.get(i, {}).get('Name'), 'gatherable': gath,
                'gatherableByBotanist': any(x['botanistType'] for x in gath),
                'recipes': recipes_by_result.get(i, []), 'gilShops': shop_of.get(i, [])}

    COUNT_RE = re.compile(r'(\d+)\s*(?:個|束|杯|根|片|枚|把|顆)')
    def scene_roles(q):
        out = []
        for s in scenes[q]['scenes']:
            m = {x['method'] for x in s['steps']}
            role = []
            if 'QuestOffer' in m: role.append('offer')
            if 'QuestAccepted' in m: role.append('accepted')
            if 'YesNo' in m: role.append('yes-no')
            if 'NpcTrade' in m: role.append('npc-trade')
            if 'QuestReward' in m: role.append('reward')
            if 'QuestCompleted' in m: role.append('completed')
            if 'PlayCutScene' in m: role.append('cutscene-file')
            if 'CreateCharacter' in m or 'CreateObject' in m or 'PlayCamera' in m: role.append('staged-cutscene')
            if not role: role.append('talk' if 'Talk' in m else 'empty')
            out.append({'scene': s['scene'], 'roles': role, 'talkLines': sum(1 for x in s['steps'] if x['method'] == 'Talk'),
                        'yesNoReturn': [x for x in s['steps'] if x['method'] == 'return' and x.get('args')][:2] if 'yes-no' in role else None})
        return out

    def lua_trade_rows(q, k):
        """(count, hqFlag) of every GetNpcTradeItemInfo row {1={1=RITEMk, 2=count, 3=flag ...}} in the decoded quest Lua (client-lua-static)."""
        out = []
        for st in scenes[q]['hooks'].get('GetNpcTradeItemInfo', {}).get('steps', []):
            for a in st.get('args', []):
                m = re.search(r'\{1=RITEM%d, 2=(\d+), 3=(true|false)' % k, a.get('expr', ''))
                if m:
                    out.append((int(m.group(1)), m.group(2) == 'true'))
        return out

    def build(q):
        d = quests[q]
        rq = d['requirements']
        journal = [j['text'] for j in d['text']['journal']]
        todos = d['objectives']['todos']
        seq_item = {}
        for t in todos:
            if '〔…〕' in t['text']:
                seq_item[t['index']] = t['text']
        counts = [int(m.group(1)) for j in journal if '〔…〕' in j for m in COUNT_RE.finditer(j.split('※')[0])]
        sr = scene_roles(q)
        trade_scenes = [s['scene'] for s in sr if 'npc-trade' in s['roles']]
        reqs = []
        for k, it in enumerate(ritem[q]):
            info = item_info(it)
            rows = lua_trade_rows(q, k)
            lua_counts = sorted({c for c, _ in rows})
            if lua_counts and counts and lua_counts != [counts[0]]:
                raise ValueError((q, 'journal count differs from the Lua trade row', counts, lua_counts))
            reqs.append({'param': f'RITEM{k}', 'item': it, 'name': info['name'], 'count': lua_counts[0] if len(lua_counts) == 1 else (counts[0] if counts else None),
                         'countBasis': ('MEASURED client-lua-static: hooks.GetNpcTradeItemInfo row {RITEM%d, count, hqFlag} of data/story/scenes/%d.json (equals the journal text count)' % (k, q)) if len(lua_counts) == 1
                         else ('text-parsed from the TC journal text of this quest (no Lua trade row found: OPEN)' if counts else 'OPEN: no quantity in text'),
                         'luaTradeRows': [{'count': c, 'hqFlag': h} for c, h in rows],
                         'allCountsInText': counts, 'sources': info})
        blockers = []
        if d['nativeId'].startswith('ClsHrv999'):
            kind = 'guild-join'
        else:
            kind = 'class-quest'
        if kind == 'class-quest':
            blockers.append('OF_DOH=1 adds BTN=17 and category lookup only; progression unverified; requirement classJobRequired=%s / category=%s' % (rq['classJobRequired'], (rq['classJobCategory'] or {}).get('id')))
        if reqs:
            if not any(r['sources']['gatherableByBotanist'] or r['sources']['recipes'] or r['sources']['gilShops'] for r in reqs):
                blockers.append('required item has no gathering point / recipe / shop in local sheets')
            blockers.append('server has no gathering rules wired (codex gathering pack default-off, not applied) so the required item cannot be obtained in play')
        if d['itemsUsed']:
            blockers.append('event item(s) %s are produced by another step (event item grant not a served capability)' % [i['name'] for i in d['itemsUsed']])
        if d['cutscenes']:
            blockers.append('cutscene file %s' % [c['path'] for c in d['cutscenes']])
        if d['scriptEventObjects']:
            blockers.append('script event object %s (EObj interaction not a served capability; sheet name empty)' % [e['id'] for e in d['scriptEventObjects']])
        multi_trade = len(trade_scenes) > 1
        staged = [x['scene'] for x in sr if 'staged-cutscene' in x['roles']]
        if staged:
            blockers.append('scenes %s are in-engine staged cutscenes (CreateCharacter/PlayCamera); whether the front plays them without the PlayCutScene capability is OPEN' % staged)
        todo_kinds = []
        for t in todos:
            todo_kinds.append({'index': t['index'], 'completesSeq': t['completesSeq'], 'text': t['text'], 'target': [x['name'] for x in t['targets']],
                               'targetIds': [x['id'] for x in t['targets']], 'qty': t['qty'],
                               'kind': 'hand-over' if '交給' in t['text'] or '查看' in t['text'] else ('report' if '報告' in t['text'] else 'talk')})
        caps = []
        if kind == 'guild-join': caps.append('guild-join')
        else:
            if any(t['kind'] == 'hand-over' for t in todo_kinds): caps.append('hand-over')
            # talk/report need no capability tag (implicit in FrontServedCapabilities)
            if d['cutscenes']: caps.append('cutscene')

        unserved = [c for c in caps if c not in served]
        if d['scriptEventObjects'] or d['itemsUsed']:
            unserved.append('event-item/eobj')
        return {
            'schema': 'e27-doh-quest/1', 'lane': 'doh-BTN', 'questId': q, 'nativeId': d['nativeId'], 'name': d['name'], 'level': rq['classJobLevel'],
            'genre': d['journal']['genre'], 'kind': kind,
            'requirements': {'previous': [p['id'] for p in rq['previousQuests']], 'previousJoin': rq['previousQuestJoinMeaning'],
                             'classJobRequired': rq['classJobRequired'], 'classJobCategory': rq['classJobCategory'],
                             'evidence': 'MEASURED data/story/quests/quests/%d.json (local Quest sheet)' % q},
            'issuer': {k: d['issuer'][k] for k in ('id', 'name', 'title')} | {'territoryId': d['issuer']['placement']['territoryId'], 'levelRow': d['issuer']['placement']['levelId'], 'position': d['issuer']['placement']['position']},
            'todos': todo_kinds,
            'itemRequirements': reqs,
            'rewards': {'gil': d['rewards']['gil'], 'expFactor': d['rewards']['expFactor'], 'items': d['rewards']['items'], 'optionalItems': d['rewards']['optionalItems'],
                        'unlocks': d['unlockParams'], 'evidence': 'MEASURED local Quest sheet via data/story/quests'},
            'journal': journal,
            'scenes': {'source': 'data/story/scenes/%d.json (client-lua-static)' % q, 'list': sr, 'npcTradeScenes': trade_scenes,
                       'sceneToStepMapping': 'INFERRED (order only; not run through work/lane-scenes/scene_mapper.py, no scenes/<id>.json produced)'},
            'capabilities': caps, 'unservedCapabilities': unserved, 'multipleTradeScenes': multi_trade,
            'blockers': blockers,
            'status': 'DATA ONLY; nothing played in the client; not in playable.json',
        }

    defs = {q: build(q) for q in CHAIN}
    for q, v in defs.items():
        (OUT / f'{q}.json').write_text(json.dumps(v, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')

    # --- guild-join return (ClsHrv999 scene 0), same shape as guild-join-results.json classes[*]
    gj = next(s for s in scenes[65729]['scenes'] if s['scene'] == 0)
    gj_ret = [x for x in gj['steps'] if x['method'] == 'return']
    guild_join = {'questId': 65729, 'name': scenes[65729]['name'], 'issuer': 'ENpc 萊昂索 (1000294, MEASURED issuer of 65729 in data/story/quests/quests/65729.json)',
                  'sceneReturns': [{'cond': x.get('condition'), 'args': json.dumps(x.get('args'), ensure_ascii=False)} for x in gj_ret],
                  'evidence': 'client-lua-static (data/story/scenes/65729.json scene 0 returns)'}

    # --- Codex gathering pack cross-check
    pts = json.load(open(REPO / 'work/codex/systems/gathering/out/points.json', encoding='utf-8'))
    need2 = {m['item'] for r in pts['rows'] for m in r['members']}
    items2 = table('Item', ['Name'], need2)
    mism = []
    rows_out = []
    for r in pts['rows']:
        p = gp.get(r['id'])
        row = {'point': r['id'], 'checks': []}
        def chk(name, got, exp):
            ok = got == exp
            row['checks'].append({'field': name, 'pack': got, 'sheet': exp, 'ok': ok})
            if not ok: mism.append({'point': r['id'], 'field': name, 'pack': got, 'sheet': exp})
        if p is None:
            mism.append({'point': r['id'], 'field': 'row', 'pack': 'present', 'sheet': 'missing'}); rows_out.append(row); continue
        b = gb[p['GatheringPointBase']]
        chk('base', r['base'], p['GatheringPointBase']); chk('territory', r['territory'], p['TerritoryType'])
        chk('type', r['type'], b['GatheringType']); chk('typeName', r['typeName'], gt[b['GatheringType']]['Name'])
        chk('level', r['level'], b['GatheringLevel']); chk('place', r['place'], p['PlaceName']); chk('pointType', r['pointType'], p['Type'])
        chk('countColumn', r['countColumn'], p['Count']); chk('subcategory', r['subcategory'], p['GatheringSubCategory'])
        for m in r['members']:
            g = gi.get(m['gatherRow'])
            chk(f"slot{m['slot']}.base-item-row", m['gatherRow'], b[f"Item[{m['slot']}]"])
            chk(f"slot{m['slot']}.item", m['item'], g['Item'] if g else None)
            chk(f"slot{m['slot']}.itemLevelRow", m['itemLevelRow'], g['GatheringItemLevel'] if g else None)
            chk(f"slot{m['slot']}.hidden", m['hidden'], bool(g['IsHidden']) if g else None)
            chk(f"slot{m['slot']}.name", m['name'], items2.get(m['item'], {}).get('Name'))
        row['botanistType'] = b['GatheringType'] in BTN_TYPES
        row['pointsPackSlotCount'] = len(r['members'])
        # slots the pack omitted (non-empty in the Base)
        present = {m['slot'] for m in r['members']}
        om = [i for i in range(8) if b[f'Item[{i}]'] and i not in present]
        if om:
            mism.append({'point': r['id'], 'field': 'omitted-nonempty-slots', 'pack': sorted(present), 'sheet': om})
        rows_out.append(row)
    rq_items = {it for q in CHAIN for it in ritem[q]}
    cov = {}
    for r in pts['rows']:
        ids = {m['item'] for m in r['members']}
        for it in rq_items & ids:
            cov.setdefault(it, []).append(r['id'])
    cross = {'schema': 'e27-doh-BTN-codex-crosscheck/1', 'pack': 'work/codex/systems/gathering/out/points.json', 'packHeaders': pts.get('headers'),
             'localHeaders': {k: HEADERS[k] for k in HEADERS if k in pts.get('headers', {})},
             'headersMatch': all(HEADERS.get(k) == v for k, v in pts.get('headers', {}).items()),
             'pointsChecked': len(rows_out), 'mismatches': mism, 'rows': rows_out,
             'botanistClassQuestItemsCoveredByPackNodes': {str(k): v for k, v in cov.items()},
             'botanistClassQuestItems': sorted(rq_items),
             'classJob': cj, 'classJobCategory': cjc,
             'typeToClass': 'INFERRED: GatheringType rows 2 採伐 / 3 割草 are the Botanist tools; no local sheet column links GatheringType to ClassJob (GatheringType has Name/IconMain/IconOff only)',
             'evidence': 'MEASURED: local sheets (EXH sha256 + offset/type checked against the R10 schema header by _sheets.table)'}
    (OUT / 'codex-gathering-crosscheck.json').write_text(json.dumps(cross, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')

    # --- register.json: nothing is registered into playable.json; this lists what an integrator may merge and why not yet
    reg = {'schema': 'e27-doh-register/1', 'lane': 'doh-BTN', 'defaultOff': True, 'servedCapabilities': sorted(served),
           'note': 'INERT: nothing here is read by the host. An integrator merges "quests" into a playable.json-shaped list only after the gates in "gates" are closed. No quest is claimed live-playable.',
           'classJob': {'id': BTN, 'abbr': 'BTN', 'nameTC': cj[17]['Name'], 'evidence': 'MEASURED ClassJob row 17'},
           'guildJoin': guild_join,
           'gates': ['G1 OF_DOH=1 supplies BTN=17 and category lookup only. Verify job unlock and progression before registration.',
                     'G2 scene->step mapping for DoL/DoH quests (scene_mapper over data/story/scenes) must be generated and reviewed (INFERRED here)',
                     'G3 hand-over quantity: MEASURED from the decoded quest Lua trade rows (GetNpcTradeItemInfo, equal to the journal text); what the client NpcTrade window actually shows and sends is unmeasured (OPEN, needs a live session)',
                     'G4 item supply: gathering rules (codex gathering pack, default-off) or an equivalent must be wired before any RITEM can be held',
                     'G5 OF_QUEST_ALLOW_HANDOVER=1 on host and front (hand-over is gated default-off)'],
           'quests': []}
    for q in CHAIN:
        v = defs[q]
        reg['quests'].append({'questId': q, 'name': v['name'], 'level': v['level'], 'file': f'{q}.json', 'capabilities': v['capabilities'],
                              'unservedCapabilities': v['unservedCapabilities'], 'servedOnly': not v['unservedCapabilities'],
                              'previous': v['requirements']['previous'], 'multipleTradeScenes': v['multipleTradeScenes'],
                              'itemRequirements': [{'item': r['item'], 'name': r['name'], 'count': r['count'], 'gatherableByBotanist': r['sources']['gatherableByBotanist'],
                                                    'recipes': len(r['sources']['recipes']), 'gilShops': len(r['sources']['gilShops'])} for r in v['itemRequirements']],
                              'registerNow': False, 'blockers': v['blockers']})
    (OUT / 'register.json').write_text(json.dumps(reg, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    print('quests', len(defs), 'mismatches', len(mism), 'headersMatch', cross['headersMatch'])
