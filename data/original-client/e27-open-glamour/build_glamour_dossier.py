"""e27 open-glamour lane: build glamour-dossier.json (武具投影 unlock quests, 投影台, vendors) from EXISTING project data only.

Read-only. Inputs (all already in the repo, nothing is rescanned):
  data/story/quests/quests/<id>.json, data/story/scenes/<id>.json, data/story/scenes/custom/cmndefprismbox_00451.json
  data/original-client/npcs/{140,156}.json, items/shops.json, items/quest-rewards.json, src/Reimagined.Runs/ClientQuests.cs
  optional TC sheets (env TC_EXD = the installed named_tables/exd folder; REQUIRED for the sheets section, no built-in path) via tools/job_audit/local_excel.py: GeneralAction, HowTo, EObj,
  EObjName, CustomTalk, Item, SpecialShop. Without them the 'sheets' section is null and the checker skips it.
Env REPO_ROOT overrides the repo root (the lane keeps this file under stage/). Output: next to this script, or --out PATH.
Nothing here is run in the client. Default-off: no server or front code reads the output.
"""
import json, os, re, sys, argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get('REPO_ROOT') or HERE.parents[2])
QUESTS = (66957, 66958, 68553, 68554)
GENERAL_ACTIONS = (22, 25)
HOWTOS = (164, 247, 248)
EOBJ_PRISM = 2009439
CUSTOMTALK_PRISM = 721347
SPECIAL_SHOPS = (1769713, 1769815)
VENDOR_ENPCS = (1006970, 1024586)
ENPC_NAMES_FROM = (140, 156)


def jl(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def scene_summary(doc):
    out = []
    for s in doc['scenes']:
        kinds = [st['kind'] for st in s['steps']]
        tags = []
        if 'quest_offer' in kinds: tags.append('offer')
        if 'quest_accepted' in kinds: tags.append('accepted')
        if 'trade' in kinds or 'NpcTrade' in [st.get('method') for st in s['steps']]: tags.append('hand-over(NpcTrade)')
        if 'quest_reward' in kinds: tags.append('reward')
        if 'quest_completed' in kinds: tags.append('completed')
        if 'learn' in kinds: tags.append('learn-general-action(client script LearningAction x%d)' % kinds.count('learn'))
        if 'howto' in kinds: tags.append('howto(client script HowTo x%d)' % kinds.count('howto'))
        if 'screen_image' in kinds: tags.append('screen-image')
        if 'system_talk' in kinds: tags.append('system-talk x%d' % kinds.count('system_talk'))
        out.append({'scene': s['scene'], 'talkLines': kinds.count('talk'), 'tags': tags})
    return out


def placement_index():
    idx = {}
    for t in ENPC_NAMES_FROM:
        d = jl(ROOT / ('data/original-client/npcs/%d.json' % t))
        for n in d['npcs']:
            idx.setdefault(n['enpcBaseId'], []).append((t, n))
    return idx


def npc_row(pl, enpc, quest_ids):
    rows = []
    for t, n in pl.get(enpc, []):
        qh = [{'questId': h['questId'], 'role': h.get('role')} for h in n['handlers'] if h.get('kind') == 'Quest' and h.get('questId') in quest_ids]
        rows.append({'territory': t, 'name': n['name'], 'instanceId': n['instanceId'], 'position': n['position'],
                     'spawn': n['spawn'], 'questHandlers': qh,
                     'handlerKinds': [h['kind'] for h in n['handlers']]})
    return rows


def served_caps():
    s = (ROOT / 'src/Reimagined.Runs/ClientQuests.cs').read_text(encoding='utf-8')
    m = re.search(r'FrontServedCapabilities\s*=\s*new HashSet<string>[^{]*\{([^}]*)\}', s)
    host = set(re.findall(r'"([^"]+)"', m.group(1))) if m else set()
    py = (ROOT / 'work/original-client-run/event_flow.py').read_text(encoding='utf-8')
    match = re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', py, re.M)
    front = set(re.findall(r"'([^']+)'", match.group(1))) if match else set()
    if not host or host != front:
        raise ValueError('host/front declared capabilities disagree or are missing')
    return sorted(host)


def sheets():
    if not os.environ.get('TC_EXD'):
        return None  # no built-in install path: set TC_EXD to the named_tables/exd folder to read the sheets
    root = Path(os.environ['TC_EXD'])
    if not root.exists():
        return None
    sys.path.insert(0, str(ROOT / 'tools/job_audit'))
    sys.dont_write_bytecode = True
    import local_excel as L

    def rows(name, ids):
        sh = L.read_sheet(root, name, None, row_ids=set(ids))
        return {int(i): {k: v for k, v in r.items() if not k.endswith('RawHex')} for i, r in sh.rows.items()}
    r = {}
    r['GeneralAction'] = rows('GeneralAction', GENERAL_ACTIONS)
    r['HowTo'] = rows('HowTo', HOWTOS)
    r['EObj'] = rows('EObj', [EOBJ_PRISM])
    r['EObjName'] = rows('EObjName', [EOBJ_PRISM])
    ct = rows('CustomTalk', [CUSTOMTALK_PRISM])[CUSTOMTALK_PRISM]
    r['CustomTalk'] = {CUSTOMTALK_PRISM: {k: ct[k] for k in sorted(ct, key=lambda x: int(x[6:]))[:7]}}
    items = (7671, 7672, 7673, 7674, 7675, 7621, 7622, 21800, 13258)
    r['Item'] = {i: v['Column0'] for i, v in rows('Item', items).items()}
    ss = rows('SpecialShop', SPECIAL_SHOPS)
    r['SpecialShop'] = {i: {'name': v['Column0'], 'firstRawColumns': {k: x for k, x in v.items() if k != 'Column0' and x not in (0, '', False)
                                                                      and int(k[6:]) < 40}} for i, v in ss.items()}
    r['sourceRoot'] = 'TC named_tables/exd (read-only, read through tools/job_audit/local_excel.py)'
    return r


def build():
    pl = placement_index()
    qr = jl(ROOT / 'data/original-client/items/quest-rewards.json')
    qr_rows = {}
    for k, v in qr.items():
        if isinstance(v, list):
            for r in v:
                if isinstance(r, dict) and 'quest' in r:
                    qr_rows[r['quest']] = r
    quests = []
    for q in QUESTS:
        d = jl(ROOT / ('data/story/quests/quests/%d.json' % q))
        sc = jl(ROOT / ('data/story/scenes/%d.json' % q))
        r = d['requirements']
        rw = d['rewards']
        quests.append({
            'questId': q, 'name': d['name'], 'nativeId': d['nativeId'], 'journal': d['journal']['category'], 'place': d['placeName']['name'],
            'level': r['classJobLevel'], 'classJobCategory': r['classJobCategory'],
            'previousQuests': r['previousQuests'], 'questLock': r['questLock'],
            'issuer': {'enpc': d['issuer']['id'], 'name': d['issuer']['name'], 'territory': d['issuer']['placement']['territoryId']},
            'target': {'enpc': d['target']['id'], 'name': d['target']['name'], 'territory': d['target']['placement']['territoryId']},
            'todoTargets': [t['targets'][0] for t in d['objectives']['todos'] if t.get('targets')],
            'eventItems': d['itemsUsed'], 'questParams': d['questParams'], 'unlockParams': d['unlockParams'],
            'rewards': {'items': rw['items'], 'generalActions': rw['generalActions'], 'unlocks': rw['unlocks']},
            'questRewardsJson': (qr_rows.get(q) or {}).get('fixed'),
            'journalRows': [x['text'] for x in (d.get('text') or {}).get('journal', []) if isinstance(x, dict)],
            'scenes': scene_summary(sc),
            'placements': {'issuer': npc_row(pl, d['issuer']['id'], QUESTS), 'target': npc_row(pl, d['target']['id'], QUESTS)},
            'source': {'quest': 'data/story/quests/quests/%d.json' % q, 'scenes': 'data/story/scenes/%d.json' % q,
                       'luab': sc['source']['gamePath']},
        })
    shops = jl(ROOT / 'data/original-client/items/shops.json')
    sh = {s['shop']: s for s in shops['shops']}
    shop_rows = []
    for sid in (262459, 262901):
        s = sh[sid]
        shop_rows.append({'shop': sid, 'nameTc': s['nameTc'], 'questGate': s['questGate'], 'sellers': [{'enpc': x['enpcBase'], 'name': x['name'], 'title': x['title'],
                          'territories': [t['id'] for t in x['territories']]} for x in s['sellers']],
                          'items': [{'sub': i['sub'], 'item': i['item'], 'name': i['name'], 'price': i['price']} for i in s['items']]})
    vend = []
    for e in VENDOR_ENPCS:
        for t, n in pl[e]:
            vend.append({'enpc': e, 'name': n['name'], 'title': n.get('title'), 'territory': t, 'instanceId': n['instanceId'], 'position': n['position'],
                         'handlers': [{k: h.get(k) for k in ('kind', 'handlerId', 'label', 'questGate')} for h in n['handlers'] if h['kind'] in ('GilShop', 'SpecialShop', 'SwitchTalk')]})
    prism = jl(ROOT / 'data/story/scenes/custom/cmndefprismbox_00451.json')
    placed = []
    for f in sorted((ROOT / 'data/original-client/npcs').glob('*.json')):
        if f.stem.isdigit():
            for e in jl(f).get('eobjs', []):
                if e.get('eobjBaseId') == EOBJ_PRISM:
                    placed.append({'territory': int(f.stem), 'instanceId': e['instanceId'], 'position': e['position']})
    si = jl(ROOT / 'data/territories/served-index.json')['territories']
    serving = {}
    for t, bg in ((140, 'w1f1'), (156, 'l1f1')):
        e = si[bg]
        serving[t] = {'bg': bg, 'served': e['served'], 'npcs': e['npcs'], 'npcAppearance': e['npcAppearance'], 'spawns': e['spawns'],
                      'unbuiltSheetRow': e['unbuiltSheetRow'], 'source': 'data/territories/served-index.json'}
    s_by = sheets()
    doc = {
        'schema': 'e27-open-glamour-dossier/1',
        'status': 'DATA ONLY, inert. No server or front reads this file; nothing was run in the client.',
        'labels': 'MEASURED = read from the named project file / TC sheet row; INFERRED = joined by value or name; OPEN = no source found.',
        'unlockChain': {
            'either-start': [66957, 68553],
            'followUp': {66957: 66958, 68553: 68554},
            'note': '66957 (Mor Dhona, 維斯卡德) and 68553 (West Thanalan, 斯威爾蓋姆) each list the other in questLock: one open route per character (INFERRED meaning of questLock = mutual exclusion). Both give 武具投影 (GeneralAction 22) and 投影範本 (25) via LearningAction; the follow-ups 66958 / 68554 need a crafter category and give 純淨棱晶 and open the vendor shop gate.',
        },
        'quests': quests,
        'vendors': {'shops': shop_rows, 'npcs': vend, 'note': 'both shops list both vendors as sellers; each shop is gated by its own follow-up quest (shops.json questGate). The server does not enforce questGate (RunService.Quests.cs IC-SHOP-GATE-1).'},
        'prismBox': {'eobj': EOBJ_PRISM, 'customTalk': CUSTOMTALK_PRISM, 'luabLabel': prism['label'], 'defines': prism['defines'],
                     'sceneSteps': [{k: st.get(k) for k in ('kind', 'method', 'condition', 'text')} for st in prism['scenes'][0]['steps']],
                     'placementsInNpcIndex': placed},
        'territoryServing': serving,
        'frontServedCapabilities': served_caps(),
        'sheets': s_by,
    }
    return doc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=str(HERE / 'glamour-dossier.json'))
    ap.add_argument('--allow-no-sheets', action='store_true')
    a = ap.parse_args()
    doc = build()
    if not doc['sheets'] and not a.allow_no_sheets:
        sys.exit('TC_EXD is not set (or missing): the sheets section would be empty. Set TC_EXD or pass --allow-no-sheets.')
    with open(a.out, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1, sort_keys=False)
        f.write('\n')
    print('wrote', a.out, 'quests', len(doc['quests']), 'sheets', 'yes' if doc['sheets'] else 'no')


if __name__ == '__main__':
    main()
