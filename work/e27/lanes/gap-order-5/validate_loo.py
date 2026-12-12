"""Leave-one-out validation of solve_order.py on confident rows (join / structure, non-offer ACTOR/EOBJECT events) and consistency
with the existing order-exact rows.  Writes validate_loo.json next to this file (lane folder only)."""
import sys, os, json, collections, re
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import solve_order as S
SEO, SM = S.SEO, S.SM
cnt = collections.Counter(); miss = []
oe = collections.Counter(); oemiss = []
for q in SEO.all_ids():
    if not SM.load_scene(q):
        continue
    try:
        Q = S.load_quest(q)
    except Exception:
        cnt['load-error'] += 1; continue
    if not Q.events:
        continue
    # consistency with existing order-exact (no exclusion)
    r0 = S.solve(Q)
    print(q, flush=True, file=sys.stderr)
    if r0['status'] == 'ok':
        for it in Q.map['interactions']:
            if it['confidence'] != 'order-exact':
                continue
            k = Q.key(it)
            if k not in Q.ev_pos: continue
            e = Q.ev_pos[k]
            for tier, pins in (('strict', r0['pinStrict']), ('parsimony', r0['pinParsimony'])):
                if e in pins:
                    ok = pins[e] == it['headScene']; oe[(tier, ok)] += 1
                    if not ok and len(oemiss) < 40: oemiss.append((q, it['sequence'], k[1], it['headScene'], pins[e], tier))
                else:
                    oe[(tier, 'not-pinned')] += 1
    tested_q = 0
    for n, it in enumerate(Q.map['interactions']):
        if tested_q >= 4: break
        if it['confidence'] not in ('join', 'structure') or it['actor'].get('listenerKind') == 'offer':
            continue
        k = Q.key(it)
        if k not in Q.ev_pos or not k[1] or not re.match(r'(ACTOR|EOBJECT)\d+$', k[1]):
            continue
        e = Q.ev_pos[k]
        r = S.solve(Q, exclude=n)
        if r['status'] != 'ok':
            cnt['anchor-conflict'] += 1; continue
        cnt['tested'] += 1; tested_q += 1
        if r['capHit']: cnt['cap-hit'] += 1; continue
        if e not in r['candStrict']:
            cnt['not-free'] += 1; continue
        if r['solutionsStrict'] == 0:
            cnt['no-solution'] += 1; continue
        for tier, pins, cands in (('strict', r['pinStrict'], r['candStrict']), ('parsimony', r['pinParsimony'], r['candParsimony'])):
            if e in pins:
                ok = pins[e] == it['headScene']
                cnt[(tier, 'pinned-right' if ok else 'pinned-WRONG')] += 1
                if not ok and len(miss) < 60: miss.append((q, it['sequence'], k[1], it['headScene'], pins[e], tier))
            else:
                cnt[(tier, 'open-contains-truth' if it['headScene'] in cands[e] else 'open-WITHOUT-truth')] += 1
out = dict(loo={'%s|%s' % k if isinstance(k, tuple) else k: v for k, v in cnt.items()},
           orderExactConsistency={'%s|%s' % k: v for k, v in oe.items()}, looMisses=miss, orderExactMisses=oemiss)
json.dump(out, open(os.path.join(HERE, 'validate_loo.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
