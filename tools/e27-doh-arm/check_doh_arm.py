"""Static checker for the e27 doh-ARM lane. Exit 0 = no issue. Usage: check_doh_arm.py [--root R] [--data DIR] [--no-rebuild]"""
import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default=None)
    ap.add_argument('--data', default=None, help='folder with the generated files (default: <root>/data/original-client/quests/e27-doh-ARM)')
    ap.add_argument('--no-rebuild', action='store_true')
    a = ap.parse_args(argv)
    import os
    if a.root:
        os.environ['E27_ARM_ROOT'] = a.root
    import _arm_data as A
    import _sheets as S
    import build_arm as B
    root = S.ROOT
    data = Path(a.data) if a.data else root / 'data/original-client/quests/e27-doh-ARM'
    issues, notes = [], []
    reg = A.jload(data / 'register.json')
    # 1 served set
    cs = B.served_from_source(root)
    ef = (root / 'work/original-client-run/event_flow.py').read_text(encoding='utf-8')
    m = re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', ef, re.M)
    front = sorted(re.findall(r"'([^']+)'", m.group(1))) if m else []
    if cs != front or cs != sorted(reg['servedCapabilities']):
        issues.append('served capability lists differ: rules %s front %s register %s' % (cs, front, reg['servedCapabilities']))
    # 2 definitions
    ids = [e['questId'] for e in reg['closed'] + reg['conditional']] + [e['questId'] for e in reg['register']]
    if len(ids) != len(set(ids)):
        issues.append('quest listed twice in register.json')
    playable = {q['questId'] for q in A.jload(root / 'data/original-client/quests/playable.json')['quests']}
    served = set(cs)
    registered = {e['questId'] for e in reg['register']}
    if registered:
        issues.append("ARM registration requires class progression and live verification")
    for qid in ids:
        f = data / ('%d.json' % qid)
        if not f.is_file():
            issues.append('missing definition %d' % qid)
            continue
        d = A.jload(f)
        src = A.jload(root / ('data/story/quests/quests/%d.json' % qid))
        if d['name'] != src['name'] or d['level'] != src['requirements']['classJobLevel'] or d['nativeId'] != src['nativeId']:
            issues.append('%d name/level/nativeId differs from data/story' % qid)
        unserved = sorted(set(d['capabilities']) - served)
        if unserved != d['e27']['unservedCapabilities']:
            issues.append('%d unserved capabilities differ' % qid)
        prev_ok = all(p in registered or p in playable for p in d['requirements']['previous'])
        if qid in registered and (unserved or not prev_ok):
            issues.append('%d is registered but unserved=%s prerequisitesReachable=%s' % (qid, unserved, prev_ok))
        if qid not in registered and not unserved and prev_ok and qid not in {e['questId'] for e in reg['conditional']}:
            issues.append('%d needs only served capabilities and has reachable prerequisites but is not registered' % qid)
        if qid not in registered and not d['e27']['blockers'] and unserved:
            issues.append('%d closed without a labelled blocker' % qid)
    # 3 item requirements consistent with the Lua
    items = A.jload(data / 'items.json')['quests']
    for q, v in items.items():
        li = A.lua_items(int(q))
        for k, e in v.items():
            if e['itemId'] != {p['instruction']: p['value'] for p in A.quest(int(q))['questParams']}[k]:
                issues.append('%s %s item id differs from questParams' % (q, k))
            if e['hqRequired'] != (li[k].get('filter') == 'NUM_OF_ITEMS_FILTER_HQ' or bool(li[k].get('tradeSlot', {}).get('hq'))):
                issues.append('%s %s hq flag differs from Lua' % (q, k))
    # 4 names from the sheets
    ids_items = set()

    def walk(n):
        ids_items.add(n['itemId'])
        for c in n.get('ingredients', []):
            walk(c)
    for v in items.values():
        for e in v.values():
            walk(e['tree'])
    names = S.table('Item', ['Name'], ids_items)
    def chk(n):
        if names[n['itemId']]['Name'] != n['name']:
            issues.append('item %d name differs from the Item sheet' % n['itemId'])
        for c in n.get('ingredients', []):
            chk(c)
    for v in items.values():
        for e in v.values():
            chk(e['tree'])
    cj = S.table('ClassJob', ['Name', 'Abbreviation'], {10})
    if cj[10]['Abbreviation'] != 'ARM' or cj[10]['Name'] != reg['class']['name']:
        issues.append('ClassJob 10 is not ARM/%s' % reg['class']['name'])
    enpc = {}
    for qid in ids:
        d = A.jload(data / ('%d.json' % qid))
        for k, v in d['e27']['actors'].items():
            enpc[int(k)] = v['name']
    res = S.table('ENpcResident', ['Singular'], set(enpc)) if False else None
    from local_excel import read_sheet
    rs = read_sheet(S.EXD, 'ENpcResident', source_columns={0}, row_ids=set(enpc))
    for k, nm in enpc.items():
        if rs.rows[k].get('Column0') != nm:
            issues.append('ENpcResident %d: %r vs %r' % (k, rs.rows[k].get('Column0'), nm))
    # 5 stale rebuild
    if not a.no_rebuild:
        with tempfile.TemporaryDirectory() as td:
            B.write(td)
            for f in sorted(Path(td).glob('*.json')):
                if (data / f.name).read_bytes().replace(b'\r\n', b'\n') != f.read_bytes():
                    issues.append('stale: %s differs from a rebuild' % f.name)
    # 6 codex compare must show no value mismatch
    cc = A.jload(data / 'codex-compare.json')
    if cc['valueMismatches']:
        issues.append('Codex value mismatches: %d' % len(cc['valueMismatches']))
    notes.append('codex coverage gaps: %d' % len(cc['coverageGaps']))
    print(json.dumps({'issues': issues, 'notes': notes, 'registered': sorted(registered), 'quests': len(ids)}, ensure_ascii=False))
    return 1 if issues else 0


if __name__ == '__main__':
    sys.exit(main())
