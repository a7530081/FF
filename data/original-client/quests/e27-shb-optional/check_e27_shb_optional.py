"""Checker for data/original-client/quests/e27-shb-optional (read-only).
Usage: python -I -B -X utf8 check_e27_shb_optional.py [repo root] [lane data dir]
repo root supplies the TC sheets (via tools/story/_msq_schema.py), data/story and playable.json; the lane data dir defaults to the repo's own copy.
Exit 0 and 'FAIL 0' when every check passes."""
import hashlib, json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _repo_root():
    for p in HERE.parents:
        if (p / 'tools' / 'story' / '_msq_schema.py').is_file():
            return str(p)
    raise SystemExit('repo root not found; pass it as the first argument')


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def check(root, lane=None):
    root = os.path.abspath(root)
    lane = Path(lane) if lane else Path(root) / 'data' / 'original-client' / 'quests' / 'e27-shb-optional'
    sys.path.insert(0, os.path.join(root, 'tools', 'story'))
    import _msq_schema as sheets
    exd = Path(os.environ.get('E27_TABLES') or Path(os.path.dirname(root)) / 'FINAL FANTASY XIV TC' / '素材提取' / 'named_tables' / 'exd')
    layout = load(os.path.join(root, 'tools', 'story', 'tc-layout.json'))['sheets']['Quest']
    fails = []

    def fail(m):
        fails.append(m)
    if hashlib.sha256(open(exd / 'Quest.exh', 'rb').read()).hexdigest() != layout['headerSha256']:
        fail('Quest.exh hash differs from tc-layout.json')
    physical = {(k, o): n for n, k, o, _ in sheets.named_columns(exd, 'Quest', None)[1]}
    col = {physical[tuple(v)]: k for k, v in layout['fields'].items()}
    sheets.MISSING_PAGES.clear()
    quest = {i: {col[c]: v for c, v in r.items() if c in col} for i, r in sheets.read(exd, 'Quest', want=set(col)).items()}
    tree = sheets.read(exd, 'ScenarioTree', want={'Column0'})
    tterr = sheets.read(exd, 'TerritoryType', want={'Column5'})
    place = sheets.read(exd, 'PlaceName', want={'Column0'})
    reg = load(lane / 'register.json')
    cs = (Path(root) / 'src/Reimagined.Runs/ClientQuests.cs').read_text('utf-8-sig')
    served = set(re.findall(r'"([^"]+)"', next(l for l in cs.splitlines() if ' FrontServedCapabilities = ' in l)))

    import ast
    front_src = (Path(root) / 'work/original-client-run/event_flow.py').read_text('utf-8-sig')
    tokens = next(l.split('=', 1)[1].strip() for l in front_src.splitlines() if l.startswith('SUPPORTED_CAPABILITIES ='))
    if served != ast.literal_eval(tokens) or len(served) != 7:
        fail('front and host must agree on seven supported capability tokens')
    if sorted(served) != reg['servedCapabilities']:
        fail('servedCapabilities mismatch')
    inv = load(lane / 'inventory.json')['quests']
    for q in inv:
        if sorted(set(q['capabilities']) - served) != q['closedCapabilities']:
            fail('%s: closedCapabilities mismatch' % q['id'])
        if 'quest-battle' in q['capabilities'] and 'quest-battle' not in q['blockerKinds']:
            fail('%s: missing quest-battle blocker' % q['id'])
        missing = [t for t in q['territories'] if not (Path(root) / 'data/original-client/npcs' / ('%d.json' % t)).is_file()]
        if missing != q['unservedTerritories']:
            fail('%s: NPC file coverage mismatch' % q['id'])
    byid = {r['id']: r for r in inv}
    if len(byid) != len(inv):
        fail('duplicate ids in inventory.json')
    for k in ('registered', 'enabled', 'live'):
        if reg.get(k) is not False:
            fail('register.json %s must be false' % k)
    # the optional set re-derived from the sheet
    named = sorted(i for i, q in quest.items() if q['Expansion'] == 3 and q['Name'])
    main = {i for i in named if i in tree and quest[i]['JournalGenre'] in (8, 9, 10)}
    if sorted(byid) != [i for i in named if i not in main]:
        fail('inventory ids differ from the sheet-derived optional set')
    for r in inv:
        q = quest.get(r['id'])
        if q is None or q['Expansion'] != 3:
            fail('%s: not an Expansion 3 Quest row' % r['id'])
            continue
        if r['name'] != q['Name']:
            fail('%s: name %r differs from the Quest sheet %r' % (r['id'], r['name'], q['Name']))
        if r['level'] != q['ClassJobLevel.0']:
            fail('%s: level differs from the sheet' % r['id'])
        if r['id'] in main:
            fail('%s: a main-story quest is in the optional inventory' % r['id'])
    for t in reg['territories']:
        pn = place.get(tterr[t['id']]['Column5'], {}).get('Column0') or None if t['id'] in tterr else None
        if t['placeName'] != pn:
            fail('territory %s place name %r differs from the sheet %r' % (t['id'], t['placeName'], pn))
        has = os.path.isfile(os.path.join(root, 'data', 'original-client', 'npcs', '%d.json' % t['id']))
        if t['npcData'] != has:
            fail('territory %s npcData flag differs from the npcs folder' % t['id'])
    # registration rule: registered only when no blocker
    for r in inv:
        if r['registrable'] != (not r['blockers']):
            fail('%s: registrable flag disagrees with blockers' % r['id'])
        if r['registrable'] != (r['id'] in reg['quests']):
            fail('%s: register.json quests[] disagrees with registrable' % r['id'])
        if not r['registrable'] and not r['blockerKinds']:
            fail('%s: unregistered without a blocker kind' % r['id'])
        if r['sceneMap'] is None and 'scene-dispatch-open' not in r['blockerKinds']:
            fail('%s: no scene-map entry but scene dispatch is not marked open' % r['id'])
        if r['unservedTerritories'] and 'territory-not-served' not in r['blockerKinds']:
            fail('%s: unserved territory not marked' % r['id'])
        if r['closedCapabilities'] and 'unserved-capability' not in r['blockerKinds']:
            fail('%s: closed capability not marked' % r['id'])
    # scene map re-read (msq map first, then the all-quest map)
    smm = load(os.path.join(root, 'data', 'story', 'msq', 'scene-map.json'))['quests']
    smq_p = os.path.join(root, 'data', 'story', 'quests', 'scene-map.json')
    smq = load(smq_p)['quests'] if os.path.isfile(smq_p) else None
    if smq is None:
        print('data/story/quests/scene-map.json absent (gitignored local data): scene-map re-read skipped')
    playable = {q['questId'] for q in load(os.path.join(root, 'data', 'original-client', 'quests', 'playable.json'))['quests']}
    for r in inv:
        sm = r['sceneMap']
        if smq is not None:
            m = smm.get(str(r['id'])) or smq.get(str(r['id']))
            if (m is None) != (sm is None) or (m and (m['complete'], m['basis'], m.get('unassignedScenes', [])) != (sm['complete'], sm['basis'], sm['unassignedScenes'])):
                fail('%s: sceneMap differs from the scene-map files' % r['id'])
        if sm and sm['complete'] and sm['unassignedScenes'] and not sm['noUnassignedContent'] and 'scene-dispatch-open' not in r['blockerKinds']:
            fail('%s: unassigned content scenes not marked open' % r['id'])
        if sm and sm['complete'] and sm['basis'].startswith('inferred') and not set(r['blockerKinds']) & {'scene-dispatch-inferred', 'scene-dispatch-open'}:
            fail('%s: inferred scene map not marked' % r['id'])
        if any(x not in playable for x in r['previous']) and 'prerequisite-not-playable' not in r['blockerKinds']:
            fail('%s: unplayable previous quest not marked' % r['id'])
    # ids owned by lane c5-shb-jobs: never drafted or registered here
    own = reg.get('ownedByOtherLanes') or {}
    owned = set(own.get('ids', []))
    if own.get('lane') != 'c5-shb-jobs' or not owned:
        fail('register.json ownedByOtherLanes missing')
    for r in inv:
        if (r.get('ownerLane') == 'c5-shb-jobs') != (r['id'] in owned):
            fail('%s: ownerLane disagrees with ownedByOtherLanes' % r['id'])
        if r['id'] in owned and (r['registrable'] or 'owned-by-other-lane' not in r['blockerKinds']):
            fail('%s: owned by c5-shb-jobs but not blocked here' % r['id'])
    jq = Path(root) / 'data' / 'story' / 'jobquests'
    if jq.is_dir():
        genres = set()
        for f in jq.glob('*.json'):
            j = load(f)
            if 'classJob' in j:
                genres |= {g['id'] for g in j['classJob']['genres']}
        want = {r['id'] for r in inv if quest[r['id']]['JournalGenre'] in genres | {214, 215, 216, 217}}
        if want != owned:
            fail('ownedByOtherLanes ids differ from the job/role genre rule')
    else:
        print('data/story/jobquests absent (gitignored local data): ownership rule re-derivation skipped')
    jl = Path(root) / 'data' / 'original-client' / 'quests' / 'e27-shb-jobs'
    if jl.is_dir() and {int(p.stem) for p in jl.glob('[0-9]*.json')} != owned:
        fail('ownedByOtherLanes ids differ from the e27-shb-jobs files')
    for p in (lane / 'drafts').glob('*.json'):
        if int(p.stem) in owned:
            fail('%s: draft for an id owned by c5-shb-jobs' % p.name)
    if len(reg['notRegistered']) != len(inv) - len(reg['quests']):
        fail('notRegistered count wrong')
    # drafts are inert and name an actual cap-free candidate
    for p in sorted((lane / 'drafts').glob('*.json')):
        d = load(p)
        r = byid.get(d['questId'])
        if d.get('registered') or d.get('enabled'):
            fail('%s: draft is not inert' % p.name)
        if r is None or r['closedCapabilities'] or r['unservedTerritories'] or r['questBattles'] or r['instanceContent']:
            fail('%s: draft is not a cap-free, served-territory candidate' % p.name)
        elif d['name'] != r['name']:
            fail('%s: draft name differs from the inventory' % p.name)
        if not d['e27']['blockers']:
            fail('%s: draft without blockers' % p.name)
    # inertness: nothing in code reads the lane folder
    for sub in ('src', 'work/original-client-run'):
        for dp, _, fns in os.walk(os.path.join(root, sub)):
            if any(x in dp for x in ('bin', 'obj', 'game', '__pycache__')):
                continue
            for fn in fns:
                if fn.endswith(('.cs', '.py')):
                    try:
                        if 'e27-shb-optional' in open(os.path.join(dp, fn), encoding='utf-8', errors='ignore').read():
                            fail('code reads the lane folder: %s' % os.path.join(dp, fn))
                    except OSError:
                        pass
    return fails


if __name__ == '__main__':
    repo = sys.argv[1] if len(sys.argv) > 1 else str(_repo_root())
    lane = sys.argv[2] if len(sys.argv) > 2 else None
    f = check(repo, lane)
    for m in f:
        print('FAIL', m)
    print('FAIL %d' % len(f))
    sys.exit(1 if f else 0)
