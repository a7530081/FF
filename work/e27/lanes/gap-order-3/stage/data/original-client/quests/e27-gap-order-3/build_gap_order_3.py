#!/usr/bin/env python
"""gap-order-3 builder: static scene pins for order-dp steps of 2.0 quests (read-only on repo data).
Run:  python -I -B -X utf8 build_gap_order_3.py --root <repo> --out <dir>
Inputs (all local, read-only): data/story/scenes/<id>.json (decoded luab), data/original-client/quests/scenes/<id>.json (scene map).
Rules (every result is INFERRED; nothing here was observed in the client):
  SP  speaker-pair  : dp talk rows of one speaker (same linked key set) vs the unassigned single-speaker scenes of that key set;
                      equal count => monotone one-to-one (listener-row order = scene order).
  IV  interval-singleton : one dp row between two anchored rows (non-dp rows or SP pins) and exactly one free non-empty scene.
  CF  conflict      : the head scene of a dp talk row is spoken only by a key linked (by non-dp rows of this quest) to ANOTHER actor name.
"""
import argparse, collections, json, re
from pathlib import Path

LANE = 'gap-order-3'
IDS = [65610, 65662, 65690, 65768, 65856, 65887, 65951, 66050, 66158, 66238, 66348, 66393, 66475, 66517, 66572, 66992, 67255, 70057]
COVERED = {65592: 'class-LNC', 65799: 'job-PLD', 65975: 'class-LNC + job-DRG', 65996: 'job-SCH', 66091: 'class-PGL',
           66596: 'job-PLD', 66602: 'job-MNK', 66613: 'job-BLM', 66625: 'job-BRD', 66656: 'job-PLD', 66662: 'job-SMN'}
base = lambda k: re.sub(r'_\d+$', '', k)


def load(root, p):
    return json.loads((root / p).read_text(encoding='utf8'))


def scene_info(d):
    info = {}
    for sc in d['scenes']:
        keys = sorted({base(s['speakerKey']) for s in sc['steps'] if s['kind'] == 'talk' and s.get('speakerKey')})
        info[sc['scene']] = dict(keys=keys, talk=sum(1 for s in sc['steps'] if s['kind'] == 'talk'),
                                 empty=not any(s['kind'] != 'return' for s in sc['steps']),
                                 kinds=sorted({s['kind'] for s in sc['steps']} - {'return', 'turn', 'animation', 'wait'}),
                                 ui=sorted({s['method'] for s in sc['steps'] if s['kind'] == 'ui'}))
    return info


def hook_events(d):
    """(SEQ define, target define) pairs accepted true in IsAcceptEvent (client-lua-static)."""
    out = set()
    h = (d.get('hooks') or {}).get('IsAcceptEvent') or {}
    for s in h.get('steps', []):
        c = s.get('condition') or ''
        if not s.get('args') or s['args'][0] is not True:
            continue
        seqs = re.findall(r'GetQuestSequence\(p0:GetQuestId\(\)\) == (\w+)', c)
        tg = re.findall(r'(?<!not \()p3 == (\w+)', c)
        for sq in seqs[:1]:
            n = 255 if sq == 'SEQ_FINISH' else (int(sq[4:]) if sq[4:].isdigit() else None)
            for t in tg:
                out.add((n, t))
    return out


def build_one(root, q, gl):
    d = load(root, f'data/story/scenes/{q}.json')
    m = load(root, f'data/original-client/quests/scenes/{q}.json')
    si = scene_info(d)
    ints = m['interactions']
    row = lambda i: ints[i]['actor'].get('listenerRow') if ints[i]['actor'].get('listenerRow') is not None else -1
    link = collections.defaultdict(lambda: collections.defaultdict(set))
    for k, v in d['speakers'].items():
        if v.get('name'):
            link[base(k)][v['name']].add('script-speakers')
    for i, it in enumerate(ints):
        n = it['actor'].get('name')
        if it['confidence'] in ('structure', 'join', 'order-exact') and it['trigger'] in ('talk', 'talk-issuer') and n and len(it['scenes']) == 1:
            for s in it['scenes']:
                ks = si[s['scene']]['keys']
                if len(ks) == 1 and si[s['scene']]['talk'] > 0:
                    link[ks[0]][n].add(f"row{row(i)}:{it['confidence']}:scene{s['scene']}")
    allkeys = {k for x in si.values() for k in x['keys']}
    for k in allkeys:
        if k not in link and k in gl and len(gl[k]) == 1:
            link[k][next(iter(gl[k]))].add('global-unique')
    internal = {k: next(iter(v)) for k, v in link.items() if len(v) == 1 and any(not s.startswith('global') for s in next(iter(v.values())))}
    k2n = {k: next(iter(v)) for k, v in link.items() if len(v) == 1}
    dp = [i for i, it in enumerate(ints) if it['confidence'] == 'order-dp']
    hooks = hook_events(d)
    hook_ok = lambda i: (None if not ints[i]['actor'].get('define') else (ints[i]['sequence'], ints[i]['actor']['define']) in hooks)
    # elimination: dp talk actors (named) without any key vs keys without any name
    dpnames = {ints[i]['actor']['name'] for i in dp if ints[i]['trigger'] == 'talk' and ints[i]['actor'].get('name')}
    unresN = sorted(n for n in dpnames if n not in k2n.values())
    unresK = sorted(k for k in allkeys if k not in k2n)
    elim = {}
    if len(unresN) == 1 and len(unresK) == 1:
        elim[unresK[0]] = unresN[0]
        k2n[unresK[0]] = unresN[0]
    n2k = collections.defaultdict(set)
    for k, n in k2n.items():
        n2k[n].add(k)
    assigned = {s['scene'] for it in ints if it['confidence'] != 'order-dp' for s in it['scenes']}
    pins, claimed, refused = {}, set(), []
    # SP
    groups = collections.defaultdict(list)
    for i in dp:
        it = ints[i]
        if it['trigger'] == 'talk' and it['actor'].get('name') and n2k.get(it['actor']['name']):
            groups[frozenset(n2k[it['actor']['name']])].append(i)
    for ks, rows in groups.items():
        rows.sort(key=row)
        if any(not si.get(ints[i]['headScene'], {}).get('keys') for i in rows):
            continue  # a row whose current head is not a keyed talk scene (cutscene/object scene): the count rule is unsafe
        gnames = {ints[i]['actor']['name'] for i in rows}
        rivals = [n for n in m['noScene'] if n['actor'].get('name') in gnames and n['stepType'] in ('talk', 'deliver-item', 'investigate')]
        if rivals:
            refused.append(dict(group=sorted(ks), reason='same-name rows without scene mapping compete for the same scenes', rivals=[(n['sequence'], n['actor']['id']) for n in rivals]))
            continue

        cands = [s for s, x in sorted(si.items()) if x['talk'] and not x['empty'] and x['keys'] and set(x['keys']) <= ks
                 and s not in assigned and s not in claimed]
        if len(cands) == len(rows):
            for i, s in zip(rows, cands):
                via = 'elimination' if any(k in elim for k in ks) else ('quest-linked' if all(k in internal for k in ks) else 'global-unique-name')
                pins[i] = dict(scene=s, rule='SP', via=via, keys=sorted(ks))
            claimed |= set(cands)
        else:
            for i in rows:
                pins.setdefault(i, None)
    pins = {i: p for i, p in pins.items() if p}
    # IV
    rows_sorted = sorted(range(len(ints)), key=row)
    anch = {}
    for i in rows_sorted:
        if ints[i]['confidence'] != 'order-dp':
            anch[i] = max(s['scene'] for s in ints[i]['scenes'])
        elif i in pins:
            anch[i] = pins[i]['scene']
    taken = assigned | claimed
    k = 0
    while k < len(rows_sorted):
        if rows_sorted[k] in anch:
            k += 1
            continue
        j = k
        while j < len(rows_sorted) and rows_sorted[j] not in anch:
            j += 1
        run = rows_sorted[k:j]
        lo = max([anch[r] for r in rows_sorted[:k] if r in anch], default=-1)
        hi = min([anch[r] for r in rows_sorted[j:] if r in anch], default=10 ** 6)
        free = [s for s, x in sorted(si.items()) if lo < s < hi and not x['empty'] and s not in taken]
        if len(run) == 1 and len(free) == 1:
            i = run[0]
            it = ints[i]
            x = si[free[0]]
            ok = False
            if it['trigger'] == 'duty-entry' and 'cutscene' in x['kinds']:
                ok = True  # duty entry -> cutscene
            if it['trigger'] == 'interact-eobj' and not x['keys'] and (('yes_no_battle' in x['kinds']) or ('Inventory' in x['ui']) or ('trade' in x['kinds'])):
                ok = True  # object -> battle prompt / event-item inventory / hand-over
            if ok:
                pins[i] = dict(scene=free[0], rule='IV', via='interval', bounds=[lo, hi], keys=x['keys'], kinds=x['kinds'])
        k = j
    # CF
    conflicts = []
    for i in dp:
        it = ints[i]
        h = it['headScene']
        x = si.get(h, {})
        n = it['actor'].get('name')
        if it['trigger'] == 'talk' and n and x.get('keys') and not x.get('empty'):
            named = [internal[kk] for kk in x['keys'] if kk in internal]
            if named and all(nm != n for nm in named) and len(named) == len(x['keys']):
                claim = [dict(seq=nn['sequence'], actorId=nn['actor']['id'], stepType=nn['stepType'], hookListed=(None if not nn['actor'].get('define') else (nn['sequence'], nn['actor']['define']) in hooks))
                         for nn in m['noScene'] if nn['actor'].get('name') in named]
                conflicts.append(dict(i=i, row=row(i), seq=it['sequence'], actorId=it['actor']['id'], actorName=n, head=h, unmappedRowsOfThatActor=claim,
                                      headKeys=x['keys'], keyLinkedTo=named, linkSources={kk: sorted(link[kk][internal[kk]]) for kk in x['keys']}))
    res = []
    for i in dp:
        it = ints[i]
        a = it['actor']
        r = dict(interaction=i, seq=it['sequence'], listenerRow=row(i), actorId=a['id'], actorDefine=a.get('define'), actorName=a.get('name'),
                 trigger=it['trigger'], stepType=it['stepType'], previousHead=it['headScene'], candidatesInMap=[s['scene'] for s in it['scenes']])
        if i in pins:
            p = pins[i]
            r.update(pinnedScene=p['scene'], rule=p['rule'], via=p['via'], keys=p.get('keys'), agreesWithHead=(p['scene'] == it['headScene']))
        else:
            r['pinnedScene'] = None
        r['hookListed'] = bool(a.get('define') and any(t == a['define'] for (_, t) in hooks)) if a.get('define') else None
        res.append(r)
    return dict(d=d, m=m, rows=res, conflicts=conflicts, refused=refused, keyLinks={k: n for k, n in sorted(k2n.items())}, elim=elim, si=si, ints=ints)


PIN_LABEL = {'SP': 'speaker-pair', 'IV': 'interval'}


def pinned_definition(entry, rows):
    """definitions-e25d entry copied verbatim; only interactions[].confidence/basis change for pinned rows (+ an e27GapOrder3 block)."""
    e = json.loads(json.dumps(entry))
    for r in rows:
        if r['pinnedScene'] is None:
            continue
        hit = [ia for st in e['steps'] if st['seq'] == r['seq'] for ia in st.get('interactions', [])
               if ia.get('actorId') == r['actorId'] and ia.get('headScene') == r['previousHead'] and ia.get('confidence') == 'order-dp']
        if len(hit) != 1:
            raise ValueError(f"definition match for {e['questId']} row {r['listenerRow']}: {len(hit)}")
        ia = hit[0]
        ia['confidence'] = PIN_LABEL[r['rule']]
        ia['basis'] = [f"e27-gap-order-3:{r['rule']}:{r['via']}"]
        ia['e27GapOrder3'] = dict(pinnedScene=r['pinnedScene'], listenerRow=r['listenerRow'], label='INFERRED', agreesWithPreviousHead=r['agreesWithHead'])
    return e


def measurement(q, b):
    """Shortest live measurement for the dp rows that stay unpinned, grouped by sequence."""
    by = collections.OrderedDict()
    for r in b['rows']:
        if r['pinnedScene'] is None:
            by.setdefault(r['seq'], []).append(r)
    out = []
    for seq, rs in by.items():
        what = '; '.join(f"row {r['listenerRow']} {r['trigger']} {r['actorName'] or r['actorId']} (head {r['previousHead']}, map candidates {r['candidatesInMap']})" for r in rs[:6])
        more = f" (+{len(rs) - 6} more rows)" if len(rs) > 6 else ''
        out.append(dict(seq=seq, rows=[r['listenerRow'] for r in rs], observationKeys=[f"{q}/interactions/{r['interaction']}" for r in rs],
                        watch=f"quest {q} at sequence {seq}: trigger each listed target once in natural order and record the first OnScene number the client calls and the sequence after it. {what}{more}"))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--selftest-dir', default=None)
    a = ap.parse_args()
    root, out = Path(a.root), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    gl = collections.defaultdict(set)
    for f in sorted((root / 'data/story/scenes').glob('*.json')):
        dd = json.loads(f.read_text(encoding='utf8'))
        for k, v in dd.get('speakers', {}).items():
            if v.get('name'):
                gl[base(k)].add(v['name'])
    gl = {k: sorted(v) for k, v in gl.items()}
    defs = {x['questId']: x for x in json.loads((root / 'data/original-client/quests/definitions-e25d.json').read_text(encoding='utf8'))['quests']}
    status = {x['id']: x for x in json.loads((root / 'work/codex/arr-base/quest-status.json').read_text(encoding='utf8'))}
    reg = []
    for q in IDS:
        b = build_one(root, q, gl)
        rows = b['rows']
        npin = sum(1 for r in rows if r['pinnedScene'] is not None)
        other = [p.strip() for p in re.split(r'；|;', status[q]['reason']) if p.strip() and 'order-dp' not in p]
        entry = dict(questId=q, name=b['d']['name'], dpRows=len(rows), pinnedRows=npin, conflicts=len(b['conflicts']),
                     orderDpStatus=('all-pinned-inferred' if npin == len(rows) else ('partial' if npin else 'open')),
                     definitionFile=(f'{q}.json' if (npin or b['conflicts']) else None),
                     otherGatesFromStatus=other, liveMeasurement=measurement(q, b))
        reg.append(entry)
        if npin or b['conflicts']:
            doc = dict(schema='e27-gap-order-3-quest/1', lane=LANE, questId=q, nativeId=b['d']['nativeId'], name=b['d']['name'],
                       enabled=False, registered=False, live=False,
                       note='Proposal only. Every pin is INFERRED from static data; nothing was observed in the client. Do not load as an offer list.',
                       definition=pinned_definition(defs[q], rows),
                       sceneMap=dict(file=f'data/original-client/quests/scenes/{q}.json', script=f'data/story/scenes/{q}.json'),
                       keyLinks=b['keyLinks'], elimination=b['elim'], refusedGroups=b['refused'], orderDpRows=rows, conflicts=b['conflicts'])
            (out / f'{q}.json').write_bytes((json.dumps(doc, ensure_ascii=False, indent=1) + '\n').encode('utf8'))
    regdoc = dict(schema='e27-gap-order-3-register/1', lane=LANE, slice='gap-order-3: ORDER-ONLY group sorted by quest id, index % 6 == 2 (29 quests)',
                  merge='integrator: optionally apply a pin by setting interactions[i].confidence to "speaker-pair" (SP) or "interval" (IV) and headScene to pinnedScene in scenes/<id>.json; nothing is auto-merged',
                  covered=[dict(questId=k, lane=v, note='definition file already in that lane; not redone') for k, v in sorted(COVERED.items())],
                  quests=reg)
    (out / 'register.json').write_bytes((json.dumps(regdoc, ensure_ascii=False, indent=1) + '\n').encode('utf8'))
    for e in reg:
        print(e['questId'], e['name'], e['dpRows'], e['pinnedRows'], e['conflicts'], e['orderDpStatus'])


if __name__ == '__main__':
    main()
