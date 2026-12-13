"""Checker for the e27 class-ACN lane: names, placements, kill targets (BNpcName + spawn availability), event enemies, emotes and capability
classification, plus a comparison of Codex's ACN rows (starter.patch plan / advance rows) with the local data.

Usage: python -I -B -X utf8 check_class_acn.py [--root <repo>] [--register <register.json>] [--no-sheet]
Reads only. Exit 0 = no issue. Names are compared with the installed TC sheets (BNpcName, ENpcResident, EObjName, Emote, Level) unless
--no-sheet or the install tables are not readable (then `sheetChecked` is false and only the project data is compared).
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C
import build_register as B

TOL = 0.01


def _level_rows(root, ids, use_sheet):
    """{Level row id: (x, y, z, object, territory)} from the installed Level sheet, or None."""
    if not use_sheet or not C.TABLES.is_dir() or not ids:
        return None
    sys.path.insert(0, str(Path(root) / 'tools' / 'job_audit'))
    from local_excel import read_sheet
    rows = read_sheet(C.TABLES, 'Level', row_ids=set(ids)).rows
    return {k: (v['Column0'], v['Column1'], v['Column2'], v['Column5'], v['Column8']) for k, v in rows.items()}


def check(root, register, use_sheet=True, reg_dir=None):
    """Returns (issues, notes). `register` is the parsed register.json."""
    root = Path(root)
    issues, notes = [], []
    front, rules = C.served_capabilities(root)
    if not front or front != rules:
        issues.append('served capability lists differ or are unreadable: front %s rules %s' % (sorted(front), sorted(rules)))
    if sorted(front) != register.get('servedCapabilities'):
        issues.append('register.servedCapabilities %s != front %s' % (register.get('servedCapabilities'), sorted(front)))
    sh = C.sheets(root, use_sheet)
    defs = {q['questId']: q for q in C.jload(root, C.QUESTS + '/definitions-e25d.json')['quests']}
    cls = {q['questId']: q for q in C.jload(root, C.CLASS_FILE)['quests']}
    playable = C.playable_ids(root)
    reg_ids = [e['questId'] for e in register.get('quests', [])]
    alr = [e['questId'] for e in register.get('alreadyPlayable', [])]
    blk = {e['questId']: e for e in register.get('blocked', [])}
    allreg = reg_ids + alr + list(blk)
    if sorted(allreg) != sorted(C.CHAIN):
        issues.append('register must account for every chain quest exactly once: %s' % (list(C.CHAIN),))
    fresh = B.build(root, use_sheet)
    for k in ('quests', 'alreadyPlayable', 'blocked'):
        if fresh[k] != register.get(k):
            issues.append('register.%s is stale against the data (rebuild with build_register.py)' % k)
    ev_rows = sorted({r for e in register.get('blocked', []) for b in e['blockers'] for x in b.get('eventEnemies', []) for r in [x['levelRow']]}
                     | {r for e in register.get('blocked', []) for b in e['blockers'] for r in b.get('listenerLevelRows', [])})
    lv = _level_rows(root, ev_rows, use_sheet)
    for qid in C.CHAIN:
        d, c = defs.get(qid), cls.get(qid)
        if d is None or c is None:
            issues.append('%d: missing in definitions-e25d / class-ACN-SMN-SCH' % qid)
            continue
        registered = qid in reg_ids
        if d['name'] != c['name']:
            issues.append('%d: name differs between definitions (%s) and class file (%s)' % (qid, d['name'], c['name']))
        if not 5 <= d['level'] <= 30:
            issues.append('%d: level %s outside 5-30' % (qid, d['level']))
        needs = sorted((set(d['capabilities']) - front) | {C.UNSERVED_STEP[s['type']] for s in d['steps'] if s['type'] in C.UNSERVED_STEP}
                       | ({'quest-battle'} if d.get('questBattles') else set()))
        if registered and needs:
            issues.append('%d: registered but needs %s' % (qid, needs))
        if registered and qid in playable:
            issues.append('%d: registered but already in playable.json (duplicate definition)' % qid)
        if not needs and not registered and qid not in alr:
            issues.append('%d: needs only served capabilities but is neither registered nor listed alreadyPlayable' % qid)
        if qid in alr and qid not in playable:
            issues.append('%d: listed alreadyPlayable but not in playable.json' % qid)
        if qid in blk and blk[qid]['needs'] != needs:
            issues.append('%d: register needs %s != computed %s' % (qid, blk[qid]['needs'], needs))
        for s in d['steps']:
            for t in s['targetEnpc']:
                if sh and sh['ENpcResident'].get(t['enpcBaseId']) != t['name']:
                    issues.append('%d seq %s: NPC %d name %r != sheet %r' % (qid, s['seq'], t['enpcBaseId'], t['name'], sh['ENpcResident'].get(t['enpcBaseId'])))
                n = C.npc_placement(root, t['territoryId'], t['enpcBaseId'])
                ok = n is not None and n.get('instanceId') == t['levelRow'] and B._same_pos(n.get('position'), t['position'])
                if not ok:
                    (issues if registered else notes).append('%d seq %s: NPC %s (%d) has no matching placement in npcs/%s.json' % (qid, s['seq'], t['name'], t['enpcBaseId'], t['territoryId']))
            ids = sorted({e['eobjId'] for e in s['targetEobj']})
            if ids:
                if sh:
                    for e in s['targetEobj']:
                        if (sh['EObjName'].get(e['eobjId']) or None) != (e['name'] or None):
                            issues.append('%d seq %s: EObj %d name %r != sheet %r' % (qid, s['seq'], e['eobjId'], e['name'], sh['EObjName'].get(e['eobjId'])))
                placed = {k: v for k, v in C.eobj_placements(root, ids).items() if v}
                unplaced = [i for i in ids if i not in placed]
                if registered and unplaced:
                    issues.append('%d seq %s: EObj bases without placement %s' % (qid, s['seq'], unplaced))
                if not registered and s['type'] in C.UNSERVED_STEP:
                    notes.append('%d seq %s %s: %d of %d EObj bases placed in npcs datasets' % (qid, s['seq'], s['type'], len(placed), len(ids)))
            for k in s['kills']:
                if k.get('eventEnemy'):
                    continue
                nm = sh['BNpcName'].get(k['bnpcNameId']) if sh else k['name']
                if nm != k['name']:
                    issues.append('%d seq %s: kill BNpcName %d is %r in the sheet, definition says %r' % (qid, s['seq'], k['bnpcNameId'], nm, k['name']))
                todo = next((t for t in s['todos'] if t['index'] == k['todoIndex']), None)
                if todo is None or not todo['text'].endswith('討伐' + k['name']):
                    issues.append('%d seq %s: todo text %r does not end with 討伐%s' % (qid, s['seq'], todo and todo['text'], k['name']))
            if s['type'] == 'use-emote':
                cst = next(x for x in c['steps'] if x['seq'] == s['seq'])
                for eid in cst['emoteIds']:
                    if sh and sh['Emote'].get(eid) != cst['emoteName']:
                        issues.append('%d seq %s: emote %d is %r in the sheet, class file says %r' % (qid, s['seq'], eid, sh['Emote'].get(eid), cst['emoteName']))
        e = blk.get(qid)
        if e:
            for k in e['kills']:
                if not k['areaTerritories'] or not any(x['groups'] for x in k['spawn'] if x['territory'] in k['areaTerritories']):
                    notes.append('%d seq %s: %s (BNpcName %d) has no spawn group in the quest area %s' % (qid, k['seq'], k['name'], k['bnpcNameId'], k['areaTerritories']))
                if k.get('nameEvidence') != 'client-sheet':
                    notes.append('%d: kill name %s binding %s (todo text and sheet row agree; placement is the Sapphire legacy layout, not client layout)' % (qid, k['name'], k['nameEvidence']))
            for b in e['blockers']:
                for x in b.get('eventEnemies', []):
                    if x['bnpcNameId'] is None:
                        notes.append('%d seq %s: event enemy Level %d BNpcBase %d has no BNpcName (OPEN)' % (qid, b['seq'], x['levelRow'], x['bnpcBaseId']))
                    elif sh and sh['BNpcName'].get(x['bnpcNameId']) != x['name']:
                        issues.append('%d seq %s: event enemy BNpcName %d is %r in the sheet, register says %r' % (qid, b['seq'], x['bnpcNameId'], sh['BNpcName'].get(x['bnpcNameId']), x['name']))
                if b.get('listenerRowsMissingFromDefinitions'):
                    notes.append('%d seq %s: Level rows %s are listener rows of the quest but missing from definitions-e25d (it repeats the first row)' % (qid, b['seq'], b['listenerRowsMissingFromDefinitions']))
                bases = {x['levelRow']: x['bnpcBaseId'] for x in b.get('eventEnemies', [])}
                for r in b.get('listenerLevelRows', []):
                    if lv is not None:
                        got = lv.get(r)
                        base = bases.get(r, next(iter(bases.values()), None))   # a row missing from the definitions has the Object of its sibling rows (same listener BNpcBase)
                        if got is None or got[3] != base:
                            issues.append('%d seq %s: Level row %d is %s in the Level sheet, expected Object %s' % (qid, b['seq'], r, got, base))
            for b in e['blockers']:
                if b['type'] == 'quest-battle':
                    if not (root / 'data/original-client/quest-battles' / ('%d.json' % b['questBattleId'])).is_file():
                        issues.append('%d: quest battle file %d missing' % (qid, b['questBattleId']))
                    if b['battleFileQuestId'] != qid:
                        notes.append('%d: quest-battles/%d.json names quest %d (shared battle row between the Lv10 variants or a link mismatch; OPEN)' % (qid, b['questBattleId'], b['battleFileQuestId']))
    for e in register.get('quests', []):
        base = Path(reg_dir) if reg_dir else None
        if base is None or not (base / e['file']).is_file():
            issues.append('%d: definition file %s is missing' % (e['questId'], e['file']))
    return issues, notes


def codex_diffs(root, jobs_dir=None):
    """Compare Codex's ACN rows (advance/verified.json rules, jobs/verified.json plan) with the local data. Returns the differences."""
    root = Path(root)
    base = Path(jobs_dir) if jobs_dir else root / 'work/codex/arr-base/round2-fixes/jobs'
    pa, ps = base / 'advance' / 'verified.json', base / 'verified.json'
    if not pa.is_file() or not ps.is_file():
        return None
    rules = [r for r in json.loads(pa.read_text(encoding='utf-8'))['rules'] if r['Job'] == 'ACN']
    defs = {q['questId']: q for q in C.jload(root, C.QUESTS + '/definitions-e25d.json')['quests']}
    cls = {q['questId']: q for q in C.jload(root, C.CLASS_FILE)['quests']}
    out = []
    for r in rules:
        d, c = defs[r['Id']], cls[r['Id']]
        if r['Level'] != d['level']:
            out.append((r['Id'], 'Level', r['Level'], d['level']))
        if r['Prior'] != d['requirements']['previous'] or r['Any'] != (d['requirements']['previousJoin'] == 'any'):
            out.append((r['Id'], 'Prior/Any', r['Prior'], d['requirements']['previous']))
        sib = {65992: 65993, 65993: 65992}.get(r['Id'], 0)
        if r['Sibling'] != sib:
            out.append((r['Id'], 'Sibling', r['Sibling'], sib))
        if r['ChoiceCount'] != len(d['rewards']['optionalItems']):
            out.append((r['Id'], 'ChoiceCount', r['ChoiceCount'], len(d['rewards']['optionalItems'])))
        if r['Skill'] != ((c['rewards'].get('action') or {}).get('id', 0)):
            out.append((r['Id'], 'Skill', r['Skill'], c['rewards'].get('action')))
        if r['SystemRewards'] != [x['questRewardOtherId'] for x in c['rewards']['systemRewards']]:
            out.append((r['Id'], 'SystemRewards', r['SystemRewards'], c['rewards']['systemRewards']))
        if r['Battles'] != [b['questBattleId'] for b in d.get('questBattles', [])]:
            out.append((r['Id'], 'Battles', r['Battles'], d.get('questBattles')))
        if r['EntryScenes'] != [x for b in c['questBattles'] for x in b['entryScenes']['scenes']]:
            out.append((r['Id'], 'EntryScenes', r['EntryScenes'], [b['entryScenes'] for b in c['questBattles']]))
        goals = {(g['Seq'], g['Kind']): g for g in r['Goals']}
        for s in d['steps']:
            cs = next(x for x in c['steps'] if x['seq'] == s['seq'])
            if s['type'] == 'kill':
                for ctr in sorted({k['counter'] for k in s['kills'] if k.get('bnpcNameId') and not k.get('eventEnemy')}):
                    g = goals[(s['seq'], 'kill-' + ctr)]
                    want = sorted(k['bnpcNameId'] for k in s['kills'] if k['counter'] == ctr)
                    mx = max(t['counterMax'] for t in s['todos'] if t['counter'] == ctr)
                    if g['Targets'] != want or g['Count'] != mx:
                        out.append((r['Id'], 'kill-%s seq %s' % (ctr, s['seq']), (g['Targets'], g['Count']), (want, mx)))
                lst = sorted({row['conditionValue'] for k in cs.get('kill', []) for row in k.get('rawListenerRows', []) if row.get('conditionType') == 3})
                if lst:
                    g = goals[(s['seq'], 'event-death')]
                    if g['Targets'] != lst or g['Count'] != len(lst):
                        out.append((r['Id'], 'event-death seq %s' % s['seq'], (g['Targets'], g['Count']), (lst, len(lst))))
            if s['type'] == 'interact-eobj':
                g = goals[(s['seq'], 'interact-eobj')]
                if g['Targets'] != sorted({e['eobjId'] for e in s['targetEobj']}):
                    out.append((r['Id'], 'interact-eobj seq %s' % s['seq'], g['Targets'], sorted({e['eobjId'] for e in s['targetEobj']})))
            if s['type'] == 'wait-at-location':
                g = goals[(s['seq'], 'wait-at-location')]
                act = next(v for k, v in c['defines'].items() if k.startswith('EVENT_ACTION_WAITING'))
                if g['Targets'] != sorted({e['eobjId'] for e in s['targetEobj']}) or g['Action'] != act:
                    out.append((r['Id'], 'wait seq %s' % s['seq'], (g['Targets'], g['Action']), (sorted({e['eobjId'] for e in s['targetEobj']}), act)))
    # starter plan (Lv1 entry 65989)
    plan = next(p for p in json.loads(ps.read_text(encoding='utf-8'))['plans'] if p['Job'] == 'ACN')
    c1, d1 = cls[65989], defs[65989]
    if (plan['Quest'], plan['Guild'], plan['Join'], plan['Follow']) != (65989, 65987, 65988, 65990):
        out.append((65989, 'starter chain ids', plan, None))
    if plan['Issuer'] != 1000895 or plan['Mentor'] != 1000909 or plan['Receiver'] != 1000909 or c1['issuer']['id'] != 1000895 or c1['receiver']['id'] != 1000909:
        out.append((65989, 'starter npcs', (plan['Issuer'], plan['Mentor'], plan['Receiver']), (c1['issuer']['id'], c1['receiver']['id'])))
    got = [next(s for s in d1['steps'] if s['seq'] == q)['interactions'][0]['headScene'] for q in (0, 1, 255)]
    if plan['Scenes'] != got:
        out.append((65989, 'starter scenes', plan['Scenes'], got))
    kills = next(s for s in d1['steps'] if s['type'] == 'kill')['kills']
    want = sorted((k['bnpcNameId'], k['bnpcBaseId'], k['counter'], k['qty'] or 3) for k in kills)
    have = sorted((h['NameId'], h['BaseId'], h['Counter'], h['Count']) for h in plan['Hunts'])
    if want != have:
        out.append((65989, 'starter hunts', have, want))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default=str(C.ROOT))
    ap.add_argument('--register', default=None)
    ap.add_argument('--no-sheet', action='store_true')
    a = ap.parse_args(argv)
    reg_path = Path(a.register) if a.register else Path(__file__).resolve().parents[2] / C.QUESTS / 'e27-class-ACN' / 'register.json'
    register = json.loads(reg_path.read_text(encoding='utf-8'))
    issues, notes = check(a.root, register, not a.no_sheet, reg_path.parent)
    diffs = codex_diffs(a.root)
    for n in notes:
        print('NOTE  ' + n)
    print('CODEX ACN rows (starter plan + advance 5-15) vs local data: ' + ('file not found' if diffs is None else '%d difference(s)' % len(diffs)))
    for d in diffs or []:
        print('DIFF  %s' % (d,))
    for i in issues:
        print('ISSUE ' + i)
    print('sheetChecked=%s issues=%d notes=%d' % (register.get('sheetChecked'), len(issues), len(notes)))
    return 1 if issues else 0


if __name__ == '__main__':
    sys.exit(main())
