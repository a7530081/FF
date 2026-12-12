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
    exd = Path(os.path.dirname(root)) / 'FINAL FANTASY XIV TC' / '素材提取' / 'named_tables' / 'exd'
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
    inv = load(lane / 'inventory.json')['quests']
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
