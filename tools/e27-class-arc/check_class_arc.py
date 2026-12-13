"""Checker for the e27 class-ARC lane: names, placements, kill targets (BNpcName + spawn availability) and capability classification.

Usage: python -I -B -X utf8 check_class_arc.py [--root <repo>] [--register <register.json>] [--no-sheet]
Reads only. Exit 0 = no issue. Names are compared with the installed TC sheets (BNpcName, ENpcResident, EObjName, Action) unless --no-sheet
or the install tables are not readable (then `sheetChecked` is false and the name checks fall back to the project data only).
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C
import build_register as B

TOL = 0.01


def _same_pos(a, b):
    return a is not None and b is not None and len(a) == 3 and len(b) == 3 and all(abs(x - y) <= TOL for x, y in zip(a, b))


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
    cls = {q['questId']: q for q in C.jload(root, C.QUESTS + '/class-ARC-BRD.json')['quests']}
    reg_ids = [e['questId'] for e in register.get('quests', [])]
    blk = {e['questId']: e for e in register.get('blocked', [])}
    if sorted(reg_ids + list(blk)) != sorted(C.CHAIN) or len(set(reg_ids) & set(blk)) or len(reg_ids) + len(blk) != len(C.CHAIN):
        issues.append('register must account for every chain quest exactly once: %s' % (list(C.CHAIN),))
    # drift: the register must equal what the data says now
    fresh = B.build(root, use_sheet)
    for k in ('quests', 'blocked'):
        if fresh[k] != register.get(k):
            issues.append('register.%s is stale against the data (rebuild with build_register.py)' % k)
    for qid in C.CHAIN:
        d, c = defs.get(qid), cls.get(qid)
        if d is None or c is None:
            issues.append('%d: missing in definitions-e25d / class-ARC-BRD' % qid)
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
        if not registered and not needs:
            issues.append('%d: needs only served capabilities but is not registered' % qid)
        if not registered and qid in blk and blk[qid]['needs'] != needs:
            issues.append('%d: register needs %s != computed %s' % (qid, blk[qid]['needs'], needs))
        for s in d['steps']:
            for t in s['targetEnpc']:
                if sh and sh['ENpcResident'].get(t['enpcBaseId']) != t['name']:
                    issues.append('%d seq %s: NPC %d name %r != sheet %r' % (qid, s['seq'], t['enpcBaseId'], t['name'], sh['ENpcResident'].get(t['enpcBaseId'])))
                n = C.npc_placement(root, t['territoryId'], t['enpcBaseId'])
                if n is None or n.get('instanceId') != t['levelRow'] or not _same_pos(n.get('position'), t['position']):
                    issues.append('%d seq %s: NPC %s (%d) has no matching placement in npcs/%s.json' % (qid, s['seq'], t['name'], t['enpcBaseId'], t['territoryId']))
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
                nm = sh['BNpcName'].get(k['bnpcNameId']) if sh else k['name']
                if nm != k['name']:
                    issues.append('%d seq %s: kill BNpcName %d is %r in the sheet, definition says %r' % (qid, s['seq'], k['bnpcNameId'], nm, k['name']))
                todo = next((t for t in s['todos'] if t['index'] == k['todoIndex']), None)
                if todo is None or todo['text'] != '討伐' + k['name']:
                    issues.append('%d seq %s: todo text %r does not read 討伐%s' % (qid, s['seq'], todo and todo['text'], k['name']))
                reg_kill = next((x for e in (list(blk.values()) + list(register.get('quests', []))) if e['questId'] == qid for x in e.get('kills', [])
                                 if x['todoIndex'] == k['todoIndex']), None)
                area = (reg_kill or {}).get('areaTerritories') or []
                have = [C.spawn_summary(root, t, k['bnpcNameId']) for t in area]
                if not area or not any(x['groups'] for x in have):
                    msg = '%d seq %s: %s (BNpcName %d) has no spawn group in the quest area %s' % (qid, s['seq'], k['name'], k['bnpcNameId'], area)
                    (issues if registered else notes).append(msg)
                if k.get('nameEvidence') != 'client-sheet':
                    notes.append('%d: kill name %s binding %s (only the todo text and the sheet row agree; ConditionType/placement evidence is not client layout)' % (qid, k['name'], k.get('nameEvidence')))
    for e in register.get('quests', []):
        base = Path(reg_dir) if reg_dir else None
        if base is None or not (base / e['file']).is_file():
            issues.append('%d: definition file %s is missing' % (e['questId'], e['file']))
    return issues, notes


def codex_diffs(root, jobs_dir=None):
    """Compare Codex's ARC rows (advance/verified.json) with the local data. Returns the list of differences (empty = none)."""
    root = Path(root)
    p = Path(jobs_dir) if jobs_dir else root / 'work/codex/arr-base/round2-fixes/jobs/advance/verified.json'
    if not p.is_file():
        return None
    rules = [r for r in json.loads(p.read_text(encoding='utf-8'))['rules'] if r['Job'] == 'ARC']
    defs = {q['questId']: q for q in C.jload(root, C.QUESTS + '/definitions-e25d.json')['quests']}
    cls = {q['questId']: q for q in C.jload(root, C.QUESTS + '/class-ARC-BRD.json')['quests']}
    out = []
    for r in rules:
        d, c = defs[r['Id']], cls[r['Id']]
        if r['Level'] != d['level']:
            out.append((r['Id'], 'Level', r['Level'], d['level']))
        if r['Prior'] != d['requirements']['previous'] or r['Any'] != (d['requirements']['previousJoin'] == 'any'):
            out.append((r['Id'], 'Prior/Any', r['Prior'], d['requirements']['previous']))
        if r['ChoiceCount'] != len(d['rewards']['optionalItems']):
            out.append((r['Id'], 'ChoiceCount', r['ChoiceCount'], len(d['rewards']['optionalItems'])))
        if r['Skill'] != ((c['rewards'].get('action') or {}).get('id', 0)):
            out.append((r['Id'], 'Skill', r['Skill'], c['rewards'].get('action')))
        if r['SystemRewards'] != [x['questRewardOtherId'] for x in c['rewards']['systemRewards']]:
            out.append((r['Id'], 'SystemRewards', r['SystemRewards'], c['rewards']['systemRewards']))
        if r['Battles'] != [b['questBattleId'] for b in d.get('questBattles', [])]:
            out.append((r['Id'], 'Battles', r['Battles'], d.get('questBattles')))
        goals = {(g['Seq'], g['Kind']): g for g in r['Goals']}
        for s in d['steps']:
            if s['type'] == 'interact-eobj':
                g = goals[(s['seq'], 'interact-eobj')]
                if g['Targets'] != sorted({e['eobjId'] for e in s['targetEobj']}) or g['Count'] != s['todos'][0]['counterMax'] or g['Action'] != c['defines'].get('ACTION0'):
                    out.append((r['Id'], 'interact-eobj seq %s' % s['seq'], g, None))
            if s['type'] == 'kill':
                for ctr in {k['counter'] for k in s['kills']}:
                    g = goals[(s['seq'], 'kill-' + ctr)]
                    want = sorted(k['bnpcNameId'] for k in s['kills'] if k['counter'] == ctr)
                    if g['Targets'] != want:
                        out.append((r['Id'], 'kill-%s seq %s' % (ctr, s['seq']), g['Targets'], want))
            if s['type'] == 'wait-at-location':
                g = goals[(s['seq'], 'wait-at-location')]
                if g['Targets'] != sorted({e['eobjId'] for e in s['targetEobj']}):
                    out.append((r['Id'], 'wait seq %s' % s['seq'], g['Targets'], None))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default=str(C.ROOT))
    ap.add_argument('--register', default=None)
    ap.add_argument('--no-sheet', action='store_true')
    a = ap.parse_args(argv)
    reg_path = Path(a.register) if a.register else Path(__file__).resolve().parents[2] / C.QUESTS / 'e27-class-ARC' / 'register.json'
    register = json.loads(reg_path.read_text(encoding='utf-8'))
    issues, notes = check(a.root, register, not a.no_sheet, reg_path.parent)
    diffs = codex_diffs(a.root)
    for n in notes:
        print('NOTE  ' + n)
    print('CODEX advance rows (ARC) vs local data: ' + ('file not found' if diffs is None else '%d difference(s)' % len(diffs)))
    for d in diffs or []:
        print('DIFF  %s' % (d,))
    for i in issues:
        print('ISSUE ' + i)
    print('sheetChecked=%s issues=%d notes=%d' % (register.get('sheetChecked'), len(issues), len(notes)))
    return 1 if issues else 0


if __name__ == '__main__':
    sys.exit(main())
