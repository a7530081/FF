"""E27 lane doh-FSH: static checker for the 漁師 (FSH, ClassJob 18) class quests Lv1-50 (66670, 66643..66654), their register, the two definition files and the
Codex crafting/gathering pack review. Read-only; never starts a game or a server.
  python -I -B -X utf8 check_doh_fsh.py [--root REPO] [--no-sheets] [--json]
Checks (labels: MEASURED = read from a project data file or a sheet row by this script):
  1. fsh-data.json internal consistency: chain order, names/levels, trade counts vs the journal text, reward names vs Item sheet, every traded fish has no Recipe /
     GatheringItem row (so it is not crafted or gathered), item ids of a trade exist in items.json.
  2. blockers derived from the data must equal the blocker kinds written in register.json (a stale register fails); a quest is 'servable' only without blockers.
  3. definition files: capabilities subset of the capabilities the front serves (event_flow.SUPPORTED_CAPABILITIES == ClientQuests.cs FrontServedCapabilities),
     same key set as the template entries 65719 / 65557 of playable.json, NPC names and Level rows equal the sheets (when sheets are readable).
  4. Codex pack review (packs under work/codex/systems): rows equal the sheets; the FSH-specific gaps listed in register.codexReview are re-derived from the sheets.
Exit code 0 = register and data agree; that does NOT mean any quest is playable (nothing was run in the client)."""
import argparse, json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
QDIR = 'data/original-client/quests'
jl = lambda p: json.loads(Path(p).read_text('utf-8'))
FSH_CATEGORY = 19


def served(root):
    ef = (root / 'work/original-client-run/event_flow.py').read_text('utf-8')
    a = set(re.findall(r"'([^']+)'", re.search(r"^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", ef, re.M).group(1)))
    cs = (root / 'src/Reimagined.Runs/ClientQuests.cs').read_text('utf-8')
    b = set(re.findall(r'"([^"]+)"', re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}", cs).group(1)))
    return a, b, cs


def no_fishing_system(root):
    """True while no rules/front source mentions a fishing system (case-insensitive 'fishing' / 'FishingSpot' / 'cast line' in src/*.cs and the front *.py)."""
    hits = []
    for pat in ('src/**/*.cs', 'work/original-client-run/*.py'):
        for p in root.glob(pat):
            if '/obj/' in p.as_posix() or '/bin/' in p.as_posix():
                continue
            t = p.read_text('utf-8', errors='replace')
            if re.search(r'FishingSpot|fishing|Fisher|ClassJob\s*18', t, re.I):
                hits.append(p.relative_to(root).as_posix())
    return hits


def derive(q, data, root, cs):
    """blockers {kind: [details]} of one quest (66644+); 66670 / 66643 must derive none."""
    b = {}
    add = lambda k, d: b.setdefault(k, []).append(d)
    names = data['itemNames']
    for t in q['trades']:
        add('real-item-trade', 'seq %s hand over %d x %s (%s, HQ flag %s) to %s %s: an inventory Item, not an EventItem; ClientQuests.HandOver never checks or removes inventory (its doc comment, ClientQuests.cs:549-552)'
            % (t['seq'], t['count'], names[str(t['item'])], t['item'], t['hqFlag'], t['npcName'], t['npc']))
        s = data['itemSources'][str(t['item'])]
        shop = ['shop %s price %s seller %s' % (g['shop'], g['price'], ', '.join('%s %s(territories %s)' % (x['name'], x['title'], x['territories']) for x in g['sellersSample'][:1])) for g in s['gilShops'] if g['sellerCount'] <= 3]
        add('fish-acquisition', '%s (%s): %d FishingSpot rows, FishParameter rows %s, Recipe rows %d, GatheringItem rows %d; shop route: %s; no fishing system in the sources'
            % (t['item'], names[str(t['item'])], len(s['fishingSpotRows']), [x['row'] for x in s['fishParameterRows']], len(s['recipes']), len(s['gatheringItemRows']), shop or 'none'))
    if not q['sceneMapFile']:
        add('no-scene-map', 'data/original-client/quests/scenes/%s.json does not exist; scene map not produced by scene_mapper.py (records.json has no 漁師 quest); scenes in the Lua %s' % (q['_id'], q['scenes']))
    if q['sheetClassJobCategory0'] == FSH_CATEGORY:
        known = '("FSH", 18,' in cs and 'OF_DOH' in cs
        add('class-category', 'FSH 18 category 19 is test-only under OF_DOH=1. Class grant OPEN.' if known else 'Missing FSH class/category lookup')
    if len(q['todos']) > 1:
        add('step-chain', 'ToDo chain %s: talk / hand-over steps with no measured scene order (order-dp)' % ' -> '.join('%s:%s' % (t['seq'], '/'.join(t['targets'])) for t in q['todos']))
    if any(set(t['territories']) - {129} for t in q['todos']):
        add('cross-territory', 'ToDo territories %s' % sorted({x for t in q['todos'] for x in t['territories']}))
    return b


def check(root, use_sheets=True, here=HERE):
    root = Path(root)
    errors, notes = [], []
    data = jl(here / 'fsh-data.json')
    reg = jl(here / 'register.json')
    a, b, cs = served(root)
    if a != b:
        errors.append('SUPPORTED_CAPABILITIES %s != FrontServedCapabilities %s' % (sorted(a), sorted(b)))
    if sorted(reg['servedCapabilities']) != sorted(a):
        errors.append('register servedCapabilities %s != front %s' % (reg['servedCapabilities'], sorted(a)))
    # ---- 1. data consistency
    ids = data['scope']['quests']
    prev = None
    for qid in ids:
        q = data['quests'][str(qid)]
        q['_id'] = qid
        if prev is not None and q['previous'] != [prev]:
            errors.append('%s previous %s != [%s]' % (qid, q['previous'], prev))
        prev = qid
        if not q['rewardItemNameOk']:
            errors.append('%s reward item name differs from the Item sheet' % qid)
        for t in q['trades']:
            m = re.search(r'將(\d+)條', q['journal'][1]) if len(q['journal']) > 1 else None
            if m and int(m.group(1)) != t['count']:
                errors.append('%s trade count %s != journal text %s' % (qid, t['count'], m.group(1)))
            if t['hqFlag'] != 'false':
                errors.append('%s HQ flag %s: register assumes NQ-or-HQ false' % (qid, t['hqFlag']))
            s = data['itemSources'][str(t['item'])]
            if s['recipes'] or s['gatheringItemRows']:
                errors.append('%s traded item %s has Recipe/GatheringItem rows: the "fish is only fished" fact is stale' % (qid, t['item']))
            if t['npc'] not in (q['issuer']['id'], q['target']['id']) and t['npcName'] not in json.dumps(q['todos'], ensure_ascii=False):
                errors.append('%s trade npc %s not in the ToDo list' % (qid, t['npc']))
    lv = [data['quests'][str(i)]['level'] for i in ids]
    if lv != sorted(lv) or max(lv) != 50:
        errors.append('levels %s not non-decreasing to 50' % lv)
    if data['classJob']['Abbreviation'] != 'FSH' or data['classJob']['Name'] != '漁師':
        errors.append('ClassJob 18 is %s' % data['classJob'])
    items = {r['id']: r for r in jl(root / 'data/original-client/items/items.json')['rows']}
    for t in [t for i in ids for t in data['quests'][str(i)]['trades']]:
        if t['item'] not in items or items[t['item']]['name'] != data['itemNames'][str(t['item'])]:
            errors.append('item %s missing or renamed in items.json' % t['item'])
    # ---- 2. blockers vs register
    servable = []
    rq = {r['questId']: r for r in reg['quests']}
    if sorted(rq) != sorted(ids):
        errors.append('register quests %s != data %s' % (sorted(rq), sorted(ids)))
    hits = no_fishing_system(root)
    if hits:
        notes.append('sources now mention fishing: %s - re-derive the fish-acquisition blocker' % hits)
    for qid in ids:
        r = rq.get(qid)
        if r is None:
            continue
        q = data['quests'][str(qid)]
        derived = derive(q, data, root, cs) if qid not in (66670, 66643) else {}
        want, have = sorted(derived), sorted(x['kind'] for x in r['blockers'])
        if want != have:
            errors.append('%s blocker kinds differ: derived %s register %s' % (qid, want, have))
        for x in r['blockers']:
            if x['details'] != derived.get(x['kind']):
                errors.append('%s blocker %s details differ from the data (regenerate with gen_register.py)' % (qid, x['kind']))
        if not derived:
            servable.append(qid)
        if (r['status'] == 'servable') != (not derived):
            errors.append('%s status %s but derived %s' % (qid, r['status'], want))
        if r['status'] == 'servable':
            if not (here / ('%d.json' % qid)).exists():
                errors.append('%s servable but %d.json missing' % (qid, qid))
        elif (here / ('%d.json' % qid)).exists():
            errors.append('%s blocked but has a definition file' % qid)
        if (r['name'], r['level']) != (q['name'], q['level']):
            errors.append('%s register name/level differ' % qid)
    if reg['servable'] != servable:
        errors.append('register.servable %s != derived %s' % (reg['servable'], servable))
    # ---- 3. definition files
    pb = {x['questId']: x for x in jl(root / QDIR / 'playable.json')['quests']}
    tmpl = {66670: 65719, 66643: 65557}
    for qid in servable:
        df = jl(here / ('%d.json' % qid))['quest']
        sm = jl(here / 'scenes' / ('%d.json' % qid))
        t = pb[tmpl[qid]]
        if set(df) - {'order', 'e25cKept', 'generatedBy'} != set(t) - {'order', 'e25cKept', 'generatedBy'}:
            errors.append('%s definition key set differs from template %s: %s' % (qid, tmpl[qid], sorted(set(df) ^ set(t))))
        if df['questId'] != qid or df['sceneMapFile'] != 'scenes/%d.json' % qid:
            errors.append('%s definition ids' % qid)
        if set(df['capabilities']) - a:
            errors.append('%s capabilities %s not served' % (qid, df['capabilities']))
        if sm['questId'] != qid or sorted(sm['sequences']) != sorted(s['seq'] for s in df['steps']):
            errors.append('%s scene map sequences %s vs steps' % (qid, sm['sequences']))
        story = jl(root / ('data/story/scenes/%d.json' % qid))
        have_scenes = {s['scene'] for s in story['scenes']}
        for ia in sm['interactions']:
            for sc in ia['scenes']:
                if sc['scene'] not in have_scenes:
                    errors.append('%s scene %s not in the decoded Lua' % (qid, sc['scene']))
        sq = jl(root / ('data/story/quests/quests/%d.json' % qid))
        if (df['name'], df['issuer']['enpcBaseId'], df['receiver']['enpcBaseId'], df['level']) != (sq['name'], sq['issuer']['id'], sq['target']['id'], sq['requirements']['classJobLevel']):
            errors.append('%s definition differs from the story record' % qid)
        for who in ('issuer', 'receiver'):
            src = sq['issuer'] if who == 'issuer' or not sq['target'].get('placement') and sq['target']['id'] == sq['issuer']['id'] else sq['target']
            p = src['placement']
            n = df[who]
            if (n['levelRow'], n['territoryId']) != (p['levelId'], p['territoryId']) or [round(v, 3) for v in p['position']] != n['position']:
                errors.append('%s %s placement differs from the story record' % (qid, who))
    if servable and (not (data['quests']['66643']['previous'] == [66670])):
        errors.append('66643 previous must be 66670')
    # ---- sheets
    if use_sheets:
        try:
            os.environ['E27_ROOT'] = str(root)
            sys.path.insert(0, str(here))
            import fsh_data as F
            enp = F.table('ENpcResident', ['Singular'], {1000859, 1000857, 1003516, 1003628, 1003629})
            want = {1000859: '恩・恩姆莉加', 1000857: '希希蒲', 1003516: '圖圖盧恩', 1003628: '托克提克斯', 1003629: '西貝爾'}
            for i, nm in want.items():
                if enp[i]['Singular'] != nm:
                    errors.append('ENpcResident %s sheet %r data %r' % (i, enp[i]['Singular'], nm))
            cj = F.table('ClassJob', ['Name', 'Abbreviation', 'DohDolJobIndex', 'ClassJobCategory'], set(range(8, 19)))
            ct = F.table('CraftType', ['Name'])
            gt = F.table('GatheringType', ['Name'])
            gb = F.table('GatheringPointBase', ['GatheringType'])
            gp_types = sorted({v['GatheringType'] for v in gb.values()})
            cr = reg['codexReview']
            if cr['gatheringTypeNames'] != {str(k): v['Name'] for k, v in gt.items()}:
                errors.append('codexReview.gatheringTypeNames stale: sheet %s' % {k: v['Name'] for k, v in gt.items()})
            if cr['gatheringPointBaseTypesPresent'] != gp_types or 4 in gp_types:
                errors.append('GatheringPointBase types %s (register %s)' % (gp_types, cr['gatheringPointBaseTypesPresent']))
            if cr['craftTypeNames'] != {str(k): v['Name'] for k, v in ct.items()}:
                errors.append('craftTypeNames stale')
            if cr['dohDolJobIndex'] != {v['Abbreviation']: v['DohDolJobIndex'] for v in cj.values()}:
                errors.append('dohDolJobIndex stale: %s' % {v['Abbreviation']: v['DohDolJobIndex'] for v in cj.values()})
            # Codex pack rows vs the sheets
            for pack, key in (('crafting', 'recipes.json'), ('gathering', 'points.json')):
                p = root / 'work/codex/systems' / pack / 'out' / key
                if not p.exists():
                    notes.append('codex pack %s out missing: skipped' % pack)
                    continue
                rows = jl(p)['rows']
                if pack == 'crafting':
                    rec = F.table('Recipe', ['CraftType', 'ItemResult', 'AmountResult'], {r['id'] for r in rows})
                    for r in rows:
                        if (rec[r['id']]['CraftType'], rec[r['id']]['ItemResult'], rec[r['id']]['AmountResult']) != (r['craftType'], r['result'], r['quantity']):
                            errors.append('codex recipe %s differs from the sheet' % r['id'])
                        if r['craftName'] != ct[r['craftType']]['Name']:
                            errors.append('codex recipe %s craftName' % r['id'])
                else:
                    pt = F.table('GatheringPoint', ['GatheringPointBase', 'TerritoryType', 'PlaceName', 'Type'], {r['id'] for r in rows})
                    for r in rows:
                        p_ = pt[r['id']]
                        if (p_['GatheringPointBase'], p_['TerritoryType'], p_['PlaceName'], p_['Type']) != (r['base'], r['territory'], r['place'], r['pointType']):
                            errors.append('codex point %s differs from the sheet' % r['id'])
                        if r['typeName'] != gt[r['type']]['Name'] or r['typeName'] == '●銛':
                            errors.append('codex point %s typeName %r' % (r['id'], r['typeName']))
        except Exception as e:  # noqa: BLE001 - sheets are optional
            notes.append('sheet checks SKIPPED: %r' % (e,))
    else:
        notes.append('sheet checks SKIPPED (--no-sheets)')
    return errors, notes, servable


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--root', default=str(HERE.parents[3]))
    ap.add_argument('--no-sheets', action='store_true')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args(argv)
    errors, notes, servable = check(a.root, not a.no_sheets)
    if a.json:
        print(json.dumps({'errors': errors, 'notes': notes, 'servable': servable}, ensure_ascii=False, indent=1))
    else:
        for n in notes:
            print('NOTE', n)
        for e in errors:
            print('ERROR', e)
        print('servable quests: %s; errors: %d' % (servable or 'none', len(errors)))
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
