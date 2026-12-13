#!/usr/bin/env python
"""gap-order-3 checker (read-only).  python -I -B -X utf8 <this file> --root <repo> [--dir <data dir>] [--quest-schema <Quest.yml>] [--selftest]
Checks every <id>.json and register.json of this folder against local sheets and project data:
  slice            the id list + covered list equals the recomputed ORDER-ONLY slice 3 of 6 (needs work/codex/arr-base/quest-status.json)
  sheets           Quest Name verbatim; QuestListenerParams[listenerRow].Listener == actorId; ENpcResident.Singular / EObjName == actorName
  scene map        every row is an order-dp interaction of data/original-client/quests/scenes/<id>.json with the stored head and row
  decoded script   pinned scene exists, is non-empty, is not assigned to a non-dp interaction, not pinned twice, keys match the claim
  definition       equals definitions-e25d.json except pinned interactions' confidence/basis/e27GapOrder3
  regeneration     the builder (same folder) reproduces every file byte-for-byte from the repo data
Exit code 0 only when every check passes.  Sheet checks are reported SKIPPED (not passed) when the untracked Quest schema is absent."""
import argparse, json, re, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_gap_order_3 as B  # noqa: E402

errs, notes = [], []


def err(m):
    errs.append(m)


def jl(p):
    return json.loads(Path(p).read_text(encoding='utf8'))


def check_doc(root, doc, sheets, scenes_cache=None):
    q = doc['questId']
    local = []
    sc = jl(root / f'data/original-client/quests/scenes/{q}.json')
    scr = jl(root / f'data/story/scenes/{q}.json')
    si = B.scene_info(scr)
    ints = sc['interactions']
    if doc.get('enabled') is not False or doc.get('registered') is not False or doc.get('live') is not False:
        local.append(f'{q}: enabled/registered/live must all be false')
    if doc['name'] != scr['name'] or doc['name'] != sc['name']:
        local.append(f'{q}: name differs from decoded script / scene map')
    nonDpScenes = {s['scene'] for it in ints if it['confidence'] != 'order-dp' for s in it['scenes']}
    seen = {}
    for r in doc['orderDpRows']:
        i = r['interaction']
        if i >= len(ints):
            local.append(f'{q}: interaction {i} missing'); continue
        it = ints[i]
        a = it['actor']
        if not (it['confidence'] == 'order-dp' and it['sequence'] == r['seq'] and a['id'] == r['actorId'] and a.get('listenerRow') == r['listenerRow']
                and it['headScene'] == r['previousHead'] and a.get('name') == r['actorName']):
            local.append(f'{q}: row {i} does not match the scene map')
        if r['pinnedScene'] is None:
            continue
        s = r['pinnedScene']
        if s not in si or si[s]['empty']:
            local.append(f'{q}: pinned scene {s} missing or empty'); continue
        if s in nonDpScenes:
            local.append(f'{q}: pinned scene {s} is assigned to a non-dp interaction')
        if s in seen:
            local.append(f'{q}: scene {s} pinned twice (rows {seen[s]} and {i})')
        seen[s] = i
        if r['rule'] == 'SP' and (not si[s]['keys'] or not set(si[s]['keys']) <= set(r['keys'])):
            local.append(f'{q}: scene {s} speaker keys {si[s]["keys"]} not within claimed {r["keys"]}')
        if r['rule'] == 'IV':
            fit = (it['trigger'] == 'duty-entry' and 'cutscene' in si[s]['kinds']) or (it['trigger'] == 'interact-eobj' and not si[s]['keys'] and (
                'yes_no_battle' in si[s]['kinds'] or 'Inventory' in si[s]['ui'] or 'trade' in si[s]['kinds']))
            if not fit:
                local.append(f'{q}: IV pin on scene {s} has no content fit')
        if r['rule'] not in ('SP', 'IV'):
            local.append(f'{q}: unknown rule {r["rule"]}')
    # SP monotone within a key group
    grp = {}
    for r in doc['orderDpRows']:
        if r['pinnedScene'] is not None and r['rule'] == 'SP':
            grp.setdefault(tuple(r['keys']), []).append((r['listenerRow'], r['pinnedScene']))
    for k, v in grp.items():
        v.sort()
        if [x[1] for x in v] != sorted(x[1] for x in v):
            local.append(f'{q}: SP group {k} not monotone')
    # definition equals source except pinned interactions
    src = {x['questId']: x for x in jl(root / 'data/original-client/quests/definitions-e25d.json')['quests']}[q]
    try:
        exp = B.pinned_definition(src, doc['orderDpRows'])
    except ValueError as ex:
        exp = None
        local.append(f'{q}: {ex}')
    if exp is not None and exp != doc['definition']:
        local.append(f'{q}: definition differs from definitions-e25d beyond pinned interactions')
    # sheets
    if sheets:
        qs = sheets['quest'].get(q)
        if qs is None or qs['Name'] != doc['name']:
            local.append(f'{q}: Quest sheet Name differs ({None if qs is None else qs["Name"]!r})')
        elif doc['orderDpRows']:
            for r in doc['orderDpRows']:
                lst = qs.get(f"QuestListenerParams[{r['listenerRow']}].Listener")
                if lst != r['actorId']:
                    local.append(f"{q}: QuestListenerParams[{r['listenerRow']}].Listener={lst} != actorId {r['actorId']}")
                nm = r['actorName']
                if nm is None:
                    continue
                if 1000000 <= r['actorId'] < 2000000:
                    got = sheets['enpc'].get(r['actorId'], {}).get('Singular')
                elif r['actorId'] >= 2000000:
                    got = sheets['eobj'].get(r['actorId'], {}).get('Column0')
                else:
                    got = nm
                if got != nm:
                    local.append(f"{q}: name of {r['actorId']} is {got!r} in the sheet, file says {nm!r}")
    return local


def load_sheets(root, qschema, ids, docs):
    sys.path.insert(0, str(root / 'tools/story'))
    import _msq_schema as S
    exd = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
    if not qschema.exists() or not exd.exists():
        return None
    names = [c[0] for c in S.named_columns(exd, 'Quest', qschema)[1]]
    quest = S.read(exd, 'Quest', qschema, rows=set(ids), want={n for n in names if n == 'Name' or 'QuestListenerParams' in n and n.endswith('.Listener')})
    enpc_ids = {r['actorId'] for d in docs for r in d['orderDpRows'] if 1000000 <= r['actorId'] < 2000000}
    eobj_ids = {r['actorId'] for d in docs for r in d['orderDpRows'] if r['actorId'] >= 2000000}
    enpc = S.read(exd, 'ENpcResident', root / 'tools/engine_route/town_schemas/ENpcResident.yml', rows=enpc_ids, want={'Singular'}) if enpc_ids else {}
    eobj = S.read(exd, 'EObjName', None, rows=eobj_ids, want={'Column0'}) if eobj_ids else {}
    return dict(quest=quest, enpc=enpc, eobj=eobj)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', required=True)
    ap.add_argument('--dir', default=str(HERE))
    ap.add_argument('--quest-schema', default=None)
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    root, d = Path(a.root), Path(a.dir)
    qschema = Path(a.quest_schema) if a.quest_schema else root / 'state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml'
    reg = jl(d / 'register.json')
    ids = [e['questId'] for e in reg['quests']]
    cov = [e['questId'] for e in reg['covered']]
    # slice
    qs = root / 'work/codex/arr-base/quest-status.json'
    if qs.exists():
        st = jl(qs)
        grp = sorted(x['id'] for x in st if 'order-dp' in (x.get('reason') or '') or 'order alone' in (x.get('reason') or ''))
        sl = [q for i, q in enumerate(grp) if i % 6 == 2]
        notes.append(f'slice: predicate "reason contains order-dp or order alone": {len(grp)} entries; index % 6 == 2 gives {len(sl)}; '
                     f'excluded scene-order-only wording (場景排序, no order-dp): {sum(1 for x in st if "場景排序" in (x.get("reason") or "") and "order-dp" not in (x.get("reason") or ""))}')
        if sorted(ids + cov) != sorted(sl):
            err(f'slice differs: register {sorted(ids + cov)} vs recomputed {sorted(sl)}')
        unres = {x['id']: x for x in st}
        for q in ids + cov:
            if unres[q]['status'] == 'OK':
                err(f'{q} is not unresolved in quest-status')
    else:
        notes.append('slice check SKIPPED (work/codex/arr-base/quest-status.json absent)')
    docs = []
    for e in reg['quests']:
        if e['definitionFile']:
            doc = jl(d / e['definitionFile'])
            docs.append(doc)
            if doc['questId'] != e['questId']:
                err(f'{e["definitionFile"]}: questId mismatch')
        if e['orderDpStatus'] == 'all-pinned-inferred' and e['pinnedRows'] != e['dpRows']:
            err(f'{e["questId"]}: status all-pinned but counts differ')
    sheets = None
    try:
        sheets = load_sheets(root, qschema, ids, docs)
    except Exception as ex:  # noqa: BLE001
        err(f'sheet loading failed: {ex!r}')
    if sheets is None:
        notes.append('sheet checks SKIPPED (Quest schema or TC exd export absent): name/listener/ENpcResident/EObjName NOT verified')
    for doc in docs:
        for m in check_doc(root, doc, sheets):
            err(m)
    # regeneration
    with tempfile.TemporaryDirectory() as td:
        import subprocess
        r = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(HERE / 'build_gap_order_3.py'), '--root', str(root), '--out', td], capture_output=True, text=True)
        if r.returncode != 0:
            err('builder failed: ' + r.stderr[-300:])
        else:
            for f in sorted(Path(td).glob('*.json')):
                tgt = d / f.name
                if not tgt.exists() or tgt.read_bytes().replace(b'\r\n', b'\n') != f.read_bytes().replace(b'\r\n', b'\n'):
                    err(f'{f.name}: not reproduced byte-for-byte by the builder')
            have = sorted(p.name for p in d.glob('*.json'))
            want = sorted(p.name for p in Path(td).glob('*.json'))
            if have != want:
                err(f'file set differs: {have} vs {want}')
    if a.selftest:
        bad = json.loads(json.dumps(next(x for x in docs if x['questId'] == 66050)))
        r0 = next(r for r in bad['orderDpRows'] if r['pinnedScene'] is not None)
        r0['pinnedScene'] = 0 if r0['pinnedScene'] != 0 else 1
        got = check_doc(root, bad, sheets)
        bad2 = json.loads(json.dumps(next(x for x in docs if x['questId'] == 66572)))
        rr = next(r for r in bad2['orderDpRows'] if r['pinnedScene'] is not None)
        rr['actorId'] += 1
        got2 = check_doc(root, bad2, sheets)
        notes.append(f'selftest: tampered scene -> {len(got)} error(s); tampered actor -> {len(got2)} error(s)')
        if not got or not got2:
            err('selftest: a tampered entry was not rejected')
    for n in notes:
        print('note:', n)
    for e in errs:
        print('ERROR:', e)
    print(f'{len(docs)} definition file(s), {len(ids)} quests, {len(errs)} error(s)')
    return 1 if errs else 0


if __name__ == '__main__':
    sys.exit(main())
