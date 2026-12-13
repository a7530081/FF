"""Checker for data/original-client/quests/e27-dt-optional (read-only).
Usage: python -I -B -X utf8 check_e27_dt_optional.py [repo root] [lane data dir]
repo root supplies the TC sheets (via tools/story/_msq_schema.py), data/story and playable.json; the lane data dir defaults to the repo's own copy.
E27_TABLES=<named_tables/exd> overrides the sheet folder (default: <parent of repo>/FINAL FANTASY XIV TC/素材提取/named_tables/exd).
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
    lane = Path(lane) if lane else Path(root) / 'data' / 'original-client' / 'quests' / 'e27-dt-optional'
    sys.path.insert(0, os.path.join(root, 'tools', 'story'))
    import _msq_schema as sheets
    exd = Path(os.environ.get('E27_TABLES') or (Path(os.path.dirname(root)) / 'FINAL FANTASY XIV TC' / '素材提取' / 'named_tables' / 'exd'))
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
    from e27_defaults import snapshot
    served, visible = snapshot(root)
    if sorted(served) != reg['servedCapabilities'] or reg['quests']:
        fail('stale capabilities or nonempty registration')
    byid = {r['id']: r for r in inv}
    if len(byid) != len(inv):
        fail('duplicate ids in inventory.json')
    for k in ('registered', 'enabled', 'live'):
        if reg.get(k) is not False:
            fail('register.json %s must be false' % k)
    # the optional set re-derived from the sheet
    named = sorted(i for i, q in quest.items() if q['Expansion'] == 5 and q['Name'])
    main = {i for i in named if i in tree and quest[i]['JournalGenre'] in (13, 14)}
    if sorted(byid) != [i for i in named if i not in main]:
        fail('inventory ids differ from the sheet-derived optional set')
    for r in inv:
        q = quest.get(r['id'])
        if q is None or q['Expansion'] != 5:
            fail('%s: not an Expansion 5 Quest row' % r['id'])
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
        has = t['id'] in visible
        if t['npcData'] != has:
            fail('territory %s npcData flag differs from default runtime visibility' % t['id'])
    # registration rule: registered only when no blocker
    for r in inv:
        if sorted(set(r['capabilities']) - served) != r['closedCapabilities']:
            fail('%s: closed capabilities drift' % r['id'])
        if sorted(set(r['territories']) - visible) != sorted(r['unservedTerritories']):
            fail('%s: default NPC territory drift' % r['id'])
        if r['registrable'] != (not r['blockers']):
            fail('%s: registrable flag disagrees with blockers' % r['id'])
        if (r['registrable'] and not r.get('ownedBy')) != (r['id'] in reg['quests']):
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
    # one inert definition file per optional quest, consistent with the inventory; scene detail only for cap-free ones
    # ownership: the role/new-job quests (JournalGenre 193/194/225-230) belong to c5-dt-jobs and have no definition file here (WAVE5 0.4)
    owned = sorted(i for i, r in byid.items() if r.get('ownedBy'))
    if owned != sorted(i for i, r in byid.items() if r['category'] in ('role', 'new-job')) or any(r.get('ownedBy') not in (None, 'c5-dt-jobs') for r in inv):
        fail('ownedBy differs from the role/new-job categories')
    if reg.get('ownedByOtherLane', {}).get('c5-dt-jobs') != owned or len(owned) != 47:
        fail('register.json ownedByOtherLane differs from the inventory (expected 47 c5-dt-jobs ids)')
    jd = Path(root) / 'data' / 'original-client' / 'quests' / 'e27-dt-jobs'
    if jd.is_dir():
        if sorted(int(x.stem) for x in jd.glob('*.json') if x.stem.isdigit()) != owned:
            fail('c5-dt-jobs definition ids differ from ownedBy c5-dt-jobs')
    files = {int(x.stem): x for x in (lane / 'definitions').glob('*.json')}
    if sorted(files) != sorted(i for i in byid if i not in owned):
        fail('definitions/ ids differ from inventory ids minus ownedBy')
    for qid, fp in sorted(files.items()):
        d = load(fp)
        r = byid.get(qid)
        if r is None:
            continue
        if d.get('registered') or d.get('enabled') or d.get('live'):
            fail('%s: definition is not inert' % fp.name)
        if d['questId'] != qid:
            fail('%s: questId differs from the file name' % fp.name)
        if d['name'] != r['name'] or d['name'] != quest[qid]['Name']:
            fail('%s: definition name differs from the inventory/sheet' % fp.name)
        if d['level'] != quest[qid]['ClassJobLevel.0']:
            fail('%s: definition level differs from the sheet' % fp.name)
        if any(d[k] != r[k] for k in ('capabilities', 'closedCapabilities', 'territories', 'questBattles', 'instanceContent')):
            fail('%s: definition data differs from inventory' % fp.name)
        if d['category'] != r['category'] or d['e27']['blockers'] != r['blockers']:
            fail('%s: definition category/blockers differ from the inventory' % fp.name)
        capfree = not (r['closedCapabilities'] or r['unservedTerritories'] or r['questBattles'] or r['instanceContent'])
        if d['e27']['capFree'] != capfree or ('scenes' in d) != capfree:
            fail('%s: capFree/scenes flag disagrees with the inventory' % fp.name)
        if not d['e27']['blockers'] and not d['e27']['registrable']:
            fail('%s: no blockers but not registrable' % fp.name)
        if d['e27']['registrable'] != (qid in reg['quests']) or d.get('ownedBy'):
            fail('%s: registrable disagrees with register.json' % fp.name)
    # inertness: nothing in code reads the lane folder
    for sub in ('src', 'work/original-client-run'):
        for dp, _, fns in os.walk(os.path.join(root, sub)):
            if any(x in dp for x in ('bin', 'obj', 'game', '__pycache__')):
                continue
            for fn in fns:
                if fn.endswith(('.cs', '.py')):
                    try:
                        if 'e27-dt-optional' in open(os.path.join(dp, fn), encoding='utf-8', errors='ignore').read():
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
