"""E27 lane c5-hw-optional: validate data/original-client/quests/e27-hw-optional/ against the local TC sheets and project data (read-only, engineering check).

It says nothing about client behaviour. Checks:
  scope     the set of definition files equals the id set re-derived from the Quest sheet (Expansion=1, named, no ScenarioTree row, JournalGenre in takeGenres,
            not owned elsewhere); every file name = questId; schema string; no private absolute path in any file; names with the private-use glyph kept
  sheet     Quest sheet row: Name (byte exact), Id (nativeId), ClassJobLevel, PreviousQuest[], JournalGenre id + JournalGenre name, Expansion, IssuerStart, TargetEnd
  npc       ENpcResident name verbatim for issuer / receiver / step targets; Level row (Object, Territory, X/Y/Z) for every recorded placement;
            EObjName verbatim for EObj targets; EObj / area endpoints are never filed as NPCs
  items     reward and event-item names verbatim (Item / EventItem); duty names verbatim (ContentFinderCondition)
  rules     rebuild: running build_hw_optional.py into a scratch dir gives the same bytes (determinism and no hand edit); every register.json
            notRegistered entry has at least one blocker; register[] holds exactly the registrable quests and none has a blocker; capabilities of a registered
            quest are served; no quest battle / duty / enemy in a registered quest
  names     kills carry no BNpcName (bnpcNameId null, evidence OPEN): nothing here binds an enemy name
  inert     nothing under src/, tools/ or work/original-client-run/ (outside this folder) mentions e27-hw-optional
Usage: python -I -B -X utf8 check_hw_optional.py --repo-root <repo> [--defs <dir>] [--exd <dir>] [--json]
Exit 0 = no error.
"""
import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def check(repo, defs, exd):
    errs = []

    def E(m):
        errs.append(m)
    repo, defs, exd = Path(repo), Path(defs), Path(exd)
    sys.path.insert(0, str(defs))
    import importlib
    b = importlib.import_module('build_hw_optional')
    c = b.Ctx(str(repo), str(exd))
    S = c.sheets
    files = {int(f[:-5]): f for f in os.listdir(defs) if re.fullmatch(r'\d+\.json', f)}
    want = c.source_ids()
    if sorted(files) != sorted(want):
        E('scope: file ids differ from the sheet-derived id set: missing %s extra %s' % (sorted(set(want) - set(files)), sorted(set(files) - set(want))))
    reg = jload(defs / 'register.json')
    if reg.get('takeGenres') != b.TAKE_GENRES:
        E('scope: register.json takeGenres differs from the builder')
    for f in os.listdir(defs):
        if f.endswith('.json'):
            t = open(defs / f, encoding='utf-8').read()
            if re.search(r'[A-Za-z]:[\\/](Users|Download)|nj4h96|FINAL FANTASY', t):
                E('%s: private or install path text inside a data file' % f)
    quest = c.quest
    rows = S.read(Path(exd), 'ENpcResident', Path(repo) / 'tools/engine_route/town_schemas/ENpcResident.yml', want={'Singular'})
    enpc = {k: v['Singular'] for k, v in rows.items()}
    all_levels = set()
    D = {q: jload(defs / files[q]) for q in files}
    for q, d in D.items():
        for x in (d['issuer'], d['receiver']):
            for pl in ([x] if x.get('levelRow') else []):
                all_levels.add(pl['levelRow'])
        for s in d['steps']:
            for t in s['targetEnpc'] + s['targetEobj']:
                for pl in t['placements']:
                    if pl.get('levelRow'):
                        all_levels.add(pl['levelRow'])
    lv = S.read(Path(exd), 'Level', Path(repo) / 'tools/engine_route/town_schemas/Level.yml', rows=all_levels)
    eobj = S.read(Path(exd), 'EObjName', None, want={'Column0'})
    item_ids, cfc_ids, ev_ids = set(), set(), set()
    for d in D.values():
        item_ids |= {i['itemId'] for k in ('items', 'optionalItems') for i in d['rewards'][k] if 'itemId' in i}
        cfc_ids |= {i['cfcId'] for i in d['instances']} | {i['cfcId'] for i in d['dutyClearRequirements']} | {e['detail']['cfcId'] for e in d['pendingEffects'] if e['kind'] == 'duty-unlock'}
        ev_ids |= {i['eventItemId'] for i in d['itemsUsed']}
    items = S.read(Path(exd), 'Item', None, rows=item_ids, want={'Column9'})
    cfc = S.read(Path(exd), 'ContentFinderCondition', None, rows=cfc_ids, want={'Column43'})
    evi = S.read(Path(exd), 'EventItem', None, rows=ev_ids, want={'Column0'})
    genre = c.genre
    TERR = {t: c.terr_row(t) for t in {t for d in D.values() for t in d['territoriesTouched']} | {pl['territoryId'] for d in D.values() for s in d['steps'] for t in s['targetEnpc'] + s['targetEobj'] for pl in t['placements'] if pl.get('territoryId')} |
            {x['territoryId'] for d in D.values() for x in (d['issuer'], d['receiver']) if x['territoryId']} | {i['territoryId'] for d in D.values() for i in d['instances'] if i['territoryId']}}
    cats = {d['requirements']['categoryId'] for d in D.values()}
    S_cat = S.read(Path(exd), 'ClassJobCategory', None, rows=cats, want={'Column0'})
    qyml = repo / 'state' / 'test-work' / 'story-schemas' / '04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml'
    icyml = repo / 'state' / 'test-work' / 'story-schemas' / 'InstanceContent.yml'
    qy, ic_rows = {}, {}
    if qyml.is_file() and icyml.is_file():
        qy = S.read(Path(exd), 'Quest', qyml, rows=set(D))
        ic_rows = S.read(Path(exd), 'InstanceContent', icyml, rows={r_.get('InstanceContentUnlock') for r_ in qy.values() if r_.get('InstanceContentUnlock')})
    else:
        print('NOTE: state/test-work/story-schemas yml not present: ClassJobCategory0 / InstanceContent[] / InstanceContentUnlock re-read skipped')
    for q, d in sorted(D.items()):
        r = quest.get(q)
        if not r:
            E('%d: no Quest sheet row' % q)
            continue
        if d.get('schema') != b.SCHEMA or d['questId'] != q:
            E('%d: schema / questId' % q)
        if d['name'] != r['Name']:
            E('%d: name %r != Quest.Name %r' % (q, d['name'], r['Name']))
        if d['nativeId'] != r['Id']:
            E('%d: nativeId %r != Quest.Id %r' % (q, d['nativeId'], r['Id']))
        if d['level'] != r['ClassJobLevel.0']:
            E('%d: level %r != %r' % (q, d['level'], r['ClassJobLevel.0']))
        prev = [r['PreviousQuest.%d' % j] for j in range(3) if r['PreviousQuest.%d' % j]]
        if d['requirements']['previous'] != prev:
            E('%d: previous %r != sheet %r' % (q, d['requirements']['previous'], prev))
        if d['genreId'] != r['JournalGenre'] or d['genre'] != (genre[r['JournalGenre']]['Column3'] or ''):
            E('%d: genre %r/%r != sheet %r/%r' % (q, d['genreId'], d['genre'], r['JournalGenre'], genre[r['JournalGenre']]['Column3']))
        if r['Expansion'] != 1 or q in c.tree:
            E('%d: not an Expansion=1 non-main quest' % q)
        if d['issuer']['id'] != r['IssuerStart'] or d['receiver']['id'] != r['TargetEnd']:
            E('%d: issuer/receiver id %r/%r != sheet %r/%r' % (q, d['issuer']['id'], d['receiver']['id'], r['IssuerStart'], r['TargetEnd']))
        for k in ('issuer', 'receiver'):
            x = d[k]
            if x['kind'] == 'ENpcResident':
                if x['name'] != enpc.get(x['id']):
                    E('%d: %s name %r != ENpcResident %r' % (q, k, x['name'], enpc.get(x['id'])))
            elif x['kind'] == 'EObj':
                if x['name'] != (eobj.get(x['id']) or {}).get('Column0'):
                    E('%d: %s EObj name %r != EObjName %r' % (q, k, x['name'], (eobj.get(x['id']) or {}).get('Column0')))
            if x['levelRow']:
                row = lv.get(x['levelRow'])
                if not row or row['Object'] != x['id'] or row['Territory'] != x['territoryId'] or [round(row['X'], 3), round(row['Y'], 3), round(row['Z'], 3)] != x['position']:
                    E('%d: %s Level row %r mismatch %r' % (q, k, x['levelRow'], row))
        for s in d['steps']:
            for t in s['targetEnpc']:
                if t['name'] != enpc.get(t['enpcBaseId']):
                    E('%d: seq %d NPC %r != ENpcResident %r' % (q, s['seq'], t['name'], enpc.get(t['enpcBaseId'])))
                if not any(pl['levelRow'] for pl in t['placements']) and 'npc-placement-missing' not in d['e27hwo']['blockerKinds']:
                    E('%d: seq %d NPC %s has no Level row and no npc-placement-missing blocker' % (q, s['seq'], t['name']))
                for pl in t['placements']:
                    if not pl['levelRow']:
                        continue
                    row = lv.get(pl['levelRow'])
                    if not row or row['Object'] != t['enpcBaseId'] or row['Territory'] != pl['territoryId']:
                        E('%d: seq %d NPC %s Level row %r mismatch' % (q, s['seq'], t['name'], pl['levelRow']))
            for t in s['targetEobj']:
                if t['name'] != (eobj.get(t['eobjId']) or {}).get('Column0'):
                    E('%d: seq %d EObj %r != EObjName %r' % (q, s['seq'], t['name'], (eobj.get(t['eobjId']) or {}).get('Column0')))
                for pl in t['placements']:
                    row = lv.get(pl['levelRow'])
                    if not row or row['Object'] != t['eobjId'] or row['Territory'] != pl['territoryId']:
                        E('%d: seq %d EObj %r Level row %r mismatch' % (q, s['seq'], t['name'], pl['levelRow']))
            if s['type'] in ('talk', 'report', 'accept') and s['targetEobj'] and s['seq'] not in (0, 255):
                E('%d: seq %d typed %s but has an EObj target' % (q, s['seq'], s['type']))
            for k in s['kills']:
                if k['bnpcNameId'] is not None or not k['evidence'].startswith('OPEN'):
                    E('%d: seq %d kill carries a BNpcName binding without placement evidence' % (q, s['seq']))
        if d['issuer']['kind'] != 'ENpcResident' and any(n['enpcBaseId'] == d['issuer']['id'] for s in d['steps'] for n in s['targetEnpc']):
            E('%d: non-NPC issuer filed as an NPC' % q)
        if d['receiver']['kind'] != 'ENpcResident' and any(n['enpcBaseId'] == d['receiver']['id'] for s in d['steps'] for n in s['targetEnpc']):
            E('%d: non-NPC receiver filed as an NPC' % q)
        e_kinds = d['e27hwo']['blockerKinds']
        for k in ('items', 'optionalItems'):
            for i in d['rewards'][k]:
                if 'itemId' not in i:
                    if 'reward-unexpanded' not in e_kinds:
                        E('%d: unexpanded reward link without the reward-unexpanded blocker' % q)
                    continue
                if i['name'] != (items.get(i['itemId']) or {}).get('Column9'):
                    E('%d: reward item %r != Item %r' % (q, i, (items.get(i['itemId']) or {}).get('Column9')))
        for i in d['instances']:
            if i['name'] != (cfc.get(i['cfcId']) or {}).get('Column43'):
                E('%d: duty %r != ContentFinderCondition %r' % (q, i['name'], (cfc.get(i['cfcId']) or {}).get('Column43')))
        for x in d['dutyClearRequirements']:
            if x['name'] != (cfc.get(x['cfcId']) or {}).get('Column43'):
                E('%d: duty clear requirement %r != ContentFinderCondition %r' % (q, x['name'], (cfc.get(x['cfcId']) or {}).get('Column43')))
        for ef in d['pendingEffects']:
            if ef['kind'] == 'duty-unlock' and ef['detail']['name'] != (cfc.get(ef['detail']['cfcId']) or {}).get('Column43'):
                E('%d: duty-unlock effect %r != ContentFinderCondition %r' % (q, ef['detail'], (cfc.get(ef['detail']['cfcId']) or {}).get('Column43')))
        for i in d['itemsUsed']:
            if i['name'] != (evi.get(i['eventItemId']) or {}).get('Column0'):
                E('%d: event item %r != EventItem %r' % (q, i, (evi.get(i['eventItemId']) or {}).get('Column0')))
        # rule consistency: the recorded decision and blockers equal what the builder derives from the file itself
        e = d['e27hwo']
        info = b.classify(c, d, TERR)
        if info['blockerKinds'] != e['blockerKinds'] or info['blockers'] != e['blockers'] or info['decision'] != e['decision'] or info['closedCapabilities'] != e['closedCapabilities']:
            E('%d: recorded blockers / decision differ from the re-derived ones (%s vs %s)' % (q, e['blockerKinds'], info['blockerKinds']))
        if qy:
            row = qy.get(q) or {}
            if row.get('ClassJobCategory0') != d['requirements']['categoryId'] or d['requirements']['categoryName'] != (S_cat.get(row.get('ClassJobCategory0')) or {}).get('Column0'):
                E('%d: category %r/%r != Quest.ClassJobCategory0 %r -> %r' % (q, d['requirements']['categoryId'], d['requirements']['categoryName'], row.get('ClassJobCategory0'),
                                                                          (S_cat.get(row.get('ClassJobCategory0')) or {}).get('Column0')))
            clear = [row['InstanceContent[%d]' % j] for j in range(3) if row.get('InstanceContent[%d]' % j)]
            if clear != [x['instanceContentId'] for x in d['dutyClearRequirements']]:
                E('%d: dutyClearRequirements %r != Quest.InstanceContent[] %r' % (q, [x['instanceContentId'] for x in d['dutyClearRequirements']], clear))
            icu = row.get('InstanceContentUnlock')
            sheet_eff = [x for x in d['pendingEffects'] if x['kind'] == 'duty-unlock' and x['label'].startswith('MEASURED')]
            if bool(icu) != bool(sheet_eff) or (icu and ic_rows.get(icu, {}).get('ContentFinderCondition') != sheet_eff[0]['detail']['cfcId']):
                E('%d: Quest.InstanceContentUnlock %r != recorded duty-unlock effect %r' % (q, icu, sheet_eff))
        if e['registrable'] and (e['blockers'] or e['closedCapabilities'] or d['questBattles'] or 'instance-duty' in d['capabilities'] or any(s['kills'] for s in d['steps'])):
            E('%d: registrable but has blockers / closed capabilities / duties / kills' % q)
        if not e['registrable'] and not e['blockers']:
            E('%d: not registrable and no blocker text' % q)
        if set(d['capabilities']) - c.served != set(e['closedCapabilities']):
            E('%d: closedCapabilities inconsistent with capabilities and the served set' % q)
        if d['enabled'] is not False or d['sceneMapFile'] is not None:
            E('%d: definition is not inert (enabled / sceneMapFile)' % q)
        if e['decision'] not in ('接', '要改', '先留') or (e['decision'] == '接') != e['registrable']:
            E('%d: decision %r vs registrable %r' % (q, e['decision'], e['registrable']))
        if e['decision'] == '要改' and (e['closedCapabilities'] or d['questBattles']):
            E('%d: 要改 with a closed capability or duty' % q)
    ids_reg = sorted(x['questId'] for x in reg['register'])
    if ids_reg != sorted(q for q, d in D.items() if d['e27hwo']['registrable']):
        E('register[] != registrable quests')
    if sorted(x['questId'] for x in reg['notRegistered']) != sorted(q for q, d in D.items() if not d['e27hwo']['registrable']):
        E('notRegistered != non-registrable quests')
    for x in reg['register']:
        d = D[x['questId']]
        if set(d['capabilities']) - c.served:
            E('%d: registered with a closed capability' % x['questId'])
    # rebuild
    with tempfile.TemporaryDirectory() as tmp:
        import subprocess
        out = os.path.join(tmp, 'o')
        cp = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(defs / 'build_hw_optional.py'), '--repo-root', str(repo), '--out', out, '--exd', str(exd),
                             '--head', reg.get('head', '')], capture_output=True, encoding='utf-8')
        if cp.returncode:
            E('rebuild failed: %s' % cp.stderr[-300:])
        else:
            for f in sorted(os.listdir(out)):
                a, b2 = open(os.path.join(out, f), 'rb').read(), (open(defs / f, 'rb').read() if (defs / f).exists() else None)
                # line endings are not content: a checkout with core.autocrlf=true writes CRLF
                if b2 is None or a.replace(b'\r\n', b'\n') != b2.replace(b'\r\n', b'\n'):
                    E('rebuild differs from the shipped file %s' % f)
    # inert
    me = str(defs.resolve())
    for top in ('src', 'tools', 'work/original-client-run'):
        for dp, dn, fn in os.walk(repo / top):
            if os.path.abspath(dp).startswith(me) or '__pycache__' in dp:
                continue
            for f in fn:
                if f.endswith(('.cs', '.py', '.json', '.md')):
                    try:
                        if 'e27-hw-optional' in open(os.path.join(dp, f), encoding='utf-8', errors='ignore').read():
                            E('inert: %s mentions e27-hw-optional' % os.path.join(dp, f))
                    except OSError:
                        pass
    return errs, len(D)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo-root', required=True)
    ap.add_argument('--defs', default=str(HERE))
    ap.add_argument('--exd', default=None)
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    exd = a.exd or os.path.join(os.path.dirname(os.path.abspath(a.repo_root)), 'FINAL FANTASY XIV TC', '素材提取', 'named_tables', 'exd')
    errs, n = check(a.repo_root, a.defs, exd)
    for e in errs:
        print('ERROR', e)
    print('%d quests, %d errors' % (n, len(errs)))
    return 1 if errs else 0


if __name__ == '__main__':
    sys.exit(main())
