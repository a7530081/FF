"""E27 lane x-dt-1 checker: Dawntrail (黃金遺產) main story slice 1 of 3 (data/original-client/quests/e27-x-dt-1).
Read-only. Usage: python -I -B -X utf8 check.py [repo root [lane folder]]    exit 0 = no problem.
Rechecks against the local TC sheets (Quest, ScenarioTree, JournalGenre, ENpcResident, TerritoryType, PlaceName), the quest projections
(data/story/quests/quests), data/story/msq/scene-map.json, data/territories/served-index.json, data/original-client/npcs and
src/Reimagined.Runs/ClientQuests.cs (FrontServedCapabilities)."""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SLICE_NO, SLICES = 1, 3
EXPANSION, GENRES, TOTAL = 5, (13, 14), 125


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def check(root, lane):
    root, lane = Path(root), Path(lane)
    problems, info = [], []

    def bad(msg):
        problems.append(msg)

    for f in ('register.json', 'inventory.json'):
        if not (lane / f).is_file():
            bad('missing ' + f)
    if problems:
        return problems, info
    reg, inv = load(lane / 'register.json'), load(lane / 'inventory.json')
    # inert flags
    if reg.get('registered') is not False or reg.get('enabled') is not False or reg.get('live') is not False:
        bad('register.json must carry registered/enabled/live = false')
    # sheets
    sys.path.insert(0, str(root / 'tools' / 'story'))
    import _msq_schema as sheets
    exd = root.parent / 'FINAL FANTASY XIV TC' / '素材提取' / 'named_tables' / 'exd'
    layout = load(root / 'tools' / 'story' / 'tc-layout.json')['sheets']['Quest']
    if hashlib.sha256(open(exd / 'Quest.exh', 'rb').read()).hexdigest() != layout['headerSha256']:
        bad('Quest.exh hash differs from tools/story/tc-layout.json')
        return problems, info
    physical = {(k, o): n for n, k, o, _ in sheets.named_columns(exd, 'Quest', None)[1]}
    col = {physical[tuple(v)]: k for k, v in layout['fields'].items()}
    sheets.MISSING_PAGES.clear()
    quest = {i: {col[c]: v for c, v in r.items() if c in col} for i, r in sheets.read(exd, 'Quest', want=set(col)).items()}
    tree = sheets.read(exd, 'ScenarioTree', want={'Column0', 'Column6'})
    genre = sheets.read(exd, 'JournalGenre', want={'Column3'})
    enpc = sheets.read(exd, 'ENpcResident', want={'Column0'})
    tterr = sheets.read(exd, 'TerritoryType', want={'Column0', 'Column1', 'Column5'})
    place = sheets.read(exd, 'PlaceName', want={'Column0'})
    if sheets.MISSING_PAGES:
        bad('sheet pages missing: %s' % (sheets.MISSING_PAGES,))
    src = sorted((i for i in tree if i in quest and quest[i]['Expansion'] == EXPANSION and quest[i]['JournalGenre'] in GENRES), key=lambda i: (tree[i]['Column6'], i))
    base, extra = divmod(len(src), SLICES)
    sizes = [base + (1 if k < extra else 0) for k in range(SLICES)]
    start = sum(sizes[:SLICE_NO - 1])
    want = src[start:start + sizes[SLICE_NO - 1]]
    if len(src) != TOTAL:
        bad('expected %d Dawntrail main-story quests, sheet gives %d' % (TOTAL, len(src)))
    if reg['slice']['ids'] != want or inv['slice']['ids'] != want:
        bad('slice ids differ from the sheet order slice %d of %d' % (SLICE_NO, SLICES))
    if reg['slice']['sizes'] != sizes:
        bad('slice sizes %s != %s' % (reg['slice']['sizes'], sizes))
    if reg['slice']['previousSliceLast'] != (src[start - 1] if start else None):
        bad('previousSliceLast wrong')
    nxt = start + len(want)
    if reg['slice']['nextSliceFirst'] != (src[nxt] if nxt < len(src) else None):
        bad('nextSliceFirst wrong')
    outside = sorted({x for qid in want for x in (quest[qid]['PreviousQuest.%d' % j] for j in range(3)) if x and x not in src})
    if reg['slice']['outsidePrevious'] != outside:
        bad('outsidePrevious %s != sheet %s' % (reg['slice']['outsidePrevious'], outside))
    # served capabilities
    from e27_defaults import snapshot
    served, visible = snapshot(root)
    if reg['quests']:
        bad('no DT MSQ registration permitted')
    if sorted(served) != reg['servedCapabilities']:
        bad('register servedCapabilities differs from ClientQuests.cs')
    sm_all = load(root / 'data' / 'story' / 'msq' / 'scene-map.json')['quests']
    served_index = {v['territoryId']: v for v in load(root / 'data' / 'territories' / 'served-index.json')['territories'].values()}
    qs = {q['id']: q for q in inv['quests']}
    if sorted(qs) != sorted(want):
        bad('inventory quest ids differ from the slice')
    dix = root / 'data' / 'original-client' / 'duties' / 'index.json'
    served_cfc = {d['cfc'] for d in load(dix)['duties']} if dix.is_file() else set()
    # per quest
    terr_seen = set()
    for pos, qid in enumerate(want, start=start + 1):
        q = qs.get(qid)
        if q is None:
            continue
        s = quest[qid]
        proj = load(root / 'data' / 'story' / 'quests' / 'quests' / ('%d.json' % qid))
        if q['position'] != pos:
            bad('%d position %s != %d' % (qid, q['position'], pos))
        if q['name'] != s['Name'] or proj['name'] != s['Name']:
            bad('%d name %r differs from the Quest sheet %r' % (qid, q['name'], s['Name']))
        if q['level'] != s['ClassJobLevel.0']:
            bad('%d level %s differs from the sheet %s' % (qid, q['level'], s['ClassJobLevel.0']))
        if q['previous'] != [s['PreviousQuest.%d' % j] for j in range(3) if s['PreviousQuest.%d' % j]]:
            bad('%d previous quests differ from the sheet' % qid)
        if q['orderKey'] != tree[qid]['Column6']:
            bad('%d orderKey differs from ScenarioTree' % qid)
        if q['journal'] != genre[s['JournalGenre']]['Column3']:
            bad('%d journal genre differs' % qid)
        for role, x in (('issuer', q['issuer']), ('receiver', q['receiver'])):
            if x['id'] in enpc and x['name'] != enpc[x['id']]['Column0']:
                bad('%d %s name %r differs from ENpcResident %r' % (qid, role, x['name'], enpc[x['id']]['Column0']))
        for st in q['steps']:
            for t in st['targets']:
                if t['kind'] == 'ENpc':
                    if t['id'] not in enpc or enpc[t['id']]['Column0'] != t['name']:
                        bad('%d seq %d target %s name %r not equal to ENpcResident' % (qid, st['seq'], t['id'], t['name']))
        # scene map
        m = sm_all[str(qid)]
        if q['sceneMap']['complete'] != m['complete'] or q['sceneMap']['basis'] != m['basis'] or q['sceneMap']['unassignedScenes'] != m['unassignedScenes']:
            bad('%d sceneMap differs from data/story/msq/scene-map.json' % qid)
        # derived flags
        unserved = [t for t in q['territories'] if not (t in visible)]
        if unserved != q['unservedTerritories']:
            bad('%d unservedTerritories %s != recomputed %s' % (qid, q['unservedTerritories'], unserved))
        terr_seen.update(q['territories'])
        if ('territory-not-served' in q['blockerKinds']) != bool(unserved):
            bad('%d blockerKinds territory-not-served mismatch' % qid)
        if ('scene-dispatch-open' in q['blockerKinds']) != (not m['complete']):
            bad('%d blockerKinds scene-dispatch-open mismatch' % qid)
        if ('scene-dispatch-inferred' in q['blockerKinds']) != (m['complete'] and m['basis'] == 'inferred-order'):
            bad('%d blockerKinds scene-dispatch-inferred mismatch' % qid)
        closed = sorted(set(q['capabilities']) - served)
        if closed != q['closedCapabilities']:
            bad('%d closedCapabilities %s != %s' % (qid, q['closedCapabilities'], closed))
        if bool(closed) != ('unserved-capability' in q['blockerKinds']):
            bad('%d blockerKinds unserved-capability mismatch' % qid)
        if (q['questBattles'] and 'quest-battle' not in q['capabilities']) or (q['instanceContent'] and 'instance-duty' not in q['capabilities']):
            bad('%d quest battle / instance content not reflected in capabilities' % qid)
        for ic in q['instanceContent']:
            if ic.get('servedAtHead') and ic.get('cfcId') not in served_cfc:
                bad('%d duty cfc %s marked served but not in duties/index.json' % (qid, ic.get('cfcId')))
            if ic.get('cfcId') in served_cfc and not ic.get('servedAtHead'):
                info.append('%d duty cfc %s is now in duties/index.json: rerun the builder' % (qid, ic.get('cfcId')))
        if len(q['blockers']) < len(q['blockerKinds']):
            bad('%d fewer blocker texts than kinds' % qid)
        if q['registrable'] != (not q['blockers']):
            bad('%d registrable flag inconsistent with blockers' % qid)
        listed = qid in reg['quests']
        if listed != q['registrable']:
            bad('%d listing in register.quests (%s) differs from registrable (%s)' % (qid, listed, q['registrable']))
        if listed:
            if unserved or closed or not m['complete'] or m['basis'] == 'inferred-order':
                bad('%d is registered but has a blocker' % qid)
        else:
            if not any(n['id'] == qid and n['blockers'] for n in reg['notRegistered']):
                bad('%d not registered but no blocker entry in register.notRegistered' % qid)
    if sorted(n['id'] for n in reg['notRegistered']) != sorted(set(want) - set(reg['quests'])):
        bad('notRegistered ids differ from slice minus quests')
    # territories
    rt = {t['id']: t for t in reg['territories']}
    if set(rt) != terr_seen:
        bad('register territories %s differ from those used by the inventory' % sorted(set(rt) ^ terr_seen))
    for t, x in rt.items():
        r = tterr[t]
        if x['bg'] != r['Column0'] or x['bgPath'] != r['Column1']:
            bad('territory %d bg differs from TerritoryType' % t)
        if x['placeName'] != (place.get(r['Column5'], {}).get('Column0') or None):
            bad('territory %d placeName differs from PlaceName' % t)
        if x['npcData'] != (t in visible):
            bad('territory %d npcData flag differs from default runtime visibility' % t)
        a = served_index.get(t)
        if (a or {}).get('served') != x['authorityServed']:
            bad('territory %d authorityServed differs from served-index.json' % t)
    # drafts
    for qid in reg['draftsOnly']:
        p = lane / ('%d.json' % qid)
        if not p.is_file():
            bad('draft %d.json missing' % qid)
            continue
        d = load(p)
        if d.get('registered') is not False or d.get('enabled') is not False:
            bad('draft %d must be registered=false enabled=false' % qid)
        if d['questId'] != qid or d['name'] != quest[qid]['Name']:
            bad('draft %d id/name differs from the sheet' % qid)
        if qid in reg['quests']:
            bad('draft %d is also listed as registered' % qid)
        q = qs.get(qid)
        if q and (q['closedCapabilities'] or q['questBattles'] or q['instanceContent']):
            bad('draft %d needs a closed capability, a quest battle or a duty' % qid)
        if q and (d.get('e27') or {}).get('blockerKinds') != q['blockerKinds']:
            bad('draft %d blockerKinds differ from the inventory' % qid)
        if q and d.get('steps') != q['steps']:
            bad('draft %d steps differ from the inventory' % qid)
    want_drafts = sorted(x['id'] for x in inv['quests'] if not x['closedCapabilities'] and not x['questBattles'] and not x['instanceContent'])
    if sorted(reg['draftsOnly']) != want_drafts:
        bad('draftsOnly %s != quests needing only served capabilities %s' % (sorted(reg['draftsOnly']), want_drafts))
    extra_files = {p.name for p in lane.glob('*.json')} - {'register.json', 'inventory.json'} - {'%d.json' % q for q in reg['draftsOnly']}
    if extra_files:
        bad('unexpected files in lane folder: %s' % sorted(extra_files))
    extra, overlaps = audit_sources(root, tuple(want))
    return problems + extra, info + overlaps


def audit_sources(root, want):
    # Only the shared repository is examined here. Test mutations are confined to a separate lane copy.
    problems, info = [], []
    bad = problems.append
    # inertness: nothing reads the folder
    hits = []
    for sub, pat in (('src', '*.cs'), ('work/original-client-run', '*.py'), ('tools', '*.py'), ('tools', '*.cs')):
        for f in (root / sub).rglob(pat):
            if 'e27_x_dt_1' in f.parts:
                continue
            try:
                if 'e27-x-dt-1' in f.read_text(encoding='utf-8-sig', errors='ignore'):
                    hits.append(str(f.relative_to(root)))
            except OSError:
                pass
    if hits:
        bad('code names e27-x-dt-1 (folder must stay inert until registered): %s' % hits)
    # overlaps with other lane registers (information only)
    ov = []
    for f in sorted((root / 'work' / 'e27' / 'lanes').glob('*/register.json')) + sorted((root / 'data' / 'original-client' / 'quests').glob('e27-*/register.json')):
        if 'x-dt-1' in str(f):
            continue
        try:
            txt = f.read_text(encoding='utf-8')
        except OSError:
            continue
        found = sorted(set(want).intersection(map(int, re.findall(r'\b[0-9]{5}\b', txt))))
        if found:
            ov.append('%s names %s' % (f.relative_to(root), found))
    info.extend(ov or ['no other lane register.json names a slice quest id'])
    return problems, info


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[4]
    lane = Path(sys.argv[2]) if len(sys.argv) > 2 else root / 'data' / 'original-client' / 'quests' / 'e27-x-dt-1'
    problems, info = check(root, lane)
    for i in info:
        print('info:', i)
    for p in problems:
        print('PROBLEM:', p)
    print('x-dt-1 check: %d problem(s)' % len(problems))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
