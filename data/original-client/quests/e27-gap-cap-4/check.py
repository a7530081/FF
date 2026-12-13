"""Checker of lane gap-cap-4 (exit 0 = no issue). Validates every file in this folder against the local data and the install sheets.
usage: python -I -B -X utf8 check.py [--root <repo>] [--dir <folder with the quest files>] [--no-sheets]
Checks: schema/status/registrable; closed-token rule (tokens from the allowed list, required == data + derived, missing == required - served);
register consistency (mergeableNow empty, slice = authored + covered + deferred to another lane); definition unchanged against definitions-e25d (sha reported);
full rebuild from the local data equals the stored file (names of Quest/ENpcResident/EObjName/BNpcName/Item/CFC, Level rows, spawn groups,
quest battles, scenes); no verification issue; loader hazards (kill without counter, null bnpcNameId) are present in the file when the data has them."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gc4_lib as L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default=None)
    ap.add_argument('--dir', default=str(Path(__file__).resolve().parent))
    ap.add_argument('--no-sheets', action='store_true')
    a = ap.parse_args()
    root = Path(a.root) if a.root else L.ROOT
    d = Path(a.dir)
    issues, notes = [], []
    D = L.Data(root, use_sheets=not a.no_sheets)
    if not a.no_sheets and not D.sheets.ok:
        issues.append('install sheets unreadable (use --no-sheets to skip those checks)')
    reg = json.loads((d / 'register.json').read_text(encoding='utf-8'))
    sel = json.loads((d / 'selection.json').read_text(encoding='utf-8'))
    front, rules = L.served(root)
    if front != rules:
        issues.append('front and rules served-capability lists differ: %s vs %s' % (sorted(front), sorted(rules)))
    srv = front & rules
    if reg.get('mergeableNow'):
        issues.append('mergeableNow must be empty (every quest is closed)')
    files = sorted(p for p in d.glob('*.json') if p.stem.isdigit())
    ids = [int(p.stem) for p in files]
    if ids != sorted(e['id'] for e in sel['authored']):
        issues.append('quest files %s differ from selection.authored' % ids)
    if [q['questId'] for q in reg['quests']] != ids:
        issues.append('register.quests differs from the quest files')
    covered_ids = [c['questId'] for c in reg['covered']]
    deferred_ids = [c['questId'] for c in reg.get('deferred', [])]
    if sorted(ids + covered_ids + deferred_ids) != sorted(reg['sliceIds']) or len(set(ids + covered_ids + deferred_ids)) != len(ids + covered_ids + deferred_ids):
        issues.append('sliceIds is not authored + covered + deferred without overlap')
    for c in reg.get('deferred', []):
        if c['ownerLane'] is None and c.get('ownerFile', '').endswith('playable.json'):
            pj = root / c['ownerFile']
            if pj.is_file() and ('"questId": %d' % c['questId']) not in pj.read_text(encoding='utf-8'):
                issues.append('deferred %d: no longer listed in playable.json' % c['questId'])
    if reg['definitionsSha256'] != D.defs_sha:
        notes.append('definitions-e25d.json sha256 changed since the register was built (%s -> %s); per-file rebuild comparison below decides staleness' % (reg['definitionsSha256'][:12], D.defs_sha[:12]))
    # group predicate recomputed from the clue file when present
    qs = root / 'work/codex/arr-base/quest-status.json'
    if qs.is_file():
        import re
        st = json.loads(qs.read_text(encoding='utf-8'))
        pat = re.compile(r'等待前端能力|能力清單缺|event enem|quest battle|emote|hand|wait|capab', re.I)
        grp = sorted(e['id'] for e in st if e['status'] == 'OPEN' and pat.search(e.get('reason') or ''))
        if grp != reg['groupIdsSorted']:
            notes.append('quest-status.json now yields a different group (%d vs %d ids): the slice may have shifted' % (len(grp), len(reg['groupIdsSorted'])))
        elif [g for i, g in enumerate(grp) if i % 4 == 3] != reg['sliceIds']:
            issues.append('slice (index mod 4 == 3) differs from register.sliceIds')
    for p in files:
        qid = int(p.stem)
        f = json.loads(p.read_text(encoding='utf-8'))
        tag = '%d' % qid
        if f.get('schema') != L.SCHEMA or f.get('status') != 'closed' or f.get('registrable') is not False:
            issues.append('%s: schema/status/registrable wrong' % tag)
        caps = f.get('capabilities', [])
        if not set(caps) <= L.TOKENS:
            issues.append('%s: unknown capability token %s' % (tag, sorted(set(caps) - L.TOKENS)))
        q = D.defs.get(qid)
        if q is None:
            issues.append('%s: not in definitions-e25d.json' % tag)
            continue
        data_tok, der = L.derive_tokens(q)
        # the data-ready token the lane may add beyond derive_tokens is the QuestBattle-sheet one; every other token must be derivable
        extra = set(caps) - data_tok - set(der)
        ev = f['e27']['capabilityTokens']['derivedFromSteps']
        if extra or not (data_tok | set(der) <= set(caps)) or not set(ev) <= set(caps):
            if not (extra <= {'instance-duty'} and 'instance-duty' in ev):
                issues.append('%s: capabilities %s != data %s + derived %s' % (tag, caps, sorted(data_tok), sorted(der)))
        if sorted(f.get('missingCapabilities', [])) != sorted(set(caps) - srv):
            issues.append('%s: missingCapabilities %s != required - served %s' % (tag, f.get('missingCapabilities'), sorted(set(caps) - srv)))
        if not f.get('missingCapabilities') and not f['e27']['loaderAndGateHazards']:
            notes.append('%s: every capability is served and no hazard remains: the integrator may review it for registration' % tag)
        same = {k: v for k, v in f.items() if k in q and k != 'capabilities'}
        if any(q[k] != v for k, v in same.items()):
            issues.append('%s: definition fields differ from definitions-e25d.json (stale: rebuild)' % tag)
        if f['e27']['verificationIssues']:
            issues.append('%s: stored verification issues %s' % (tag, f['e27']['verificationIssues']))
        for s in q['steps']:
            for k in s.get('kills', []):
                hz = (k.get('counter') is None and not k.get('eventEnemy')) or k.get('bnpcNameId') is None
                if hz and not any('loader' in h or 'Load' in h for h in [x for kk in f['e27']['verification'].get('kills', []) for x in kk['loaderHazards']]):
                    issues.append('%s: a kill row that breaks QuestCatalog.Load is not flagged' % tag)
        if not a.no_sheets and D.sheets.ok:
            fresh = L.build_quest(D, q)
            if fresh != f:
                diff = [k for k in set(fresh) | set(f) if fresh.get(k) != f.get(k)]
                issues.append('%s: stored file differs from a rebuild from the local data in %s (stale or edited)' % (tag, sorted(diff)))
            if fresh['e27']['verificationIssues']:
                issues.append('%s: rebuild finds %s' % (tag, fresh['e27']['verificationIssues']))
        elif not f['e27']['verification'].get('sheetsRead'):
            notes.append('%s: built without sheets' % tag)
    n = len(files)
    print('files %d, issues %d, notes %d, sheets %s, served %s' % (n, len(issues), len(notes), 'read' if (D.sheets.ok) else 'skipped', sorted(srv)))
    for x in issues:
        print('ISSUE', x)
    for x in notes:
        print('note', x)
    sys.exit(1 if issues else 0)


main()
