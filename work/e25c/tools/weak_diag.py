"""E25-C diagnostic: why each completing order-dp interaction of an in-scope quest (coverage-arr) is not forced by scene_event_order."""
import json, sys, collections, os
sys.path.insert(0, 'D:/Download/remake/work/e25c/tools')
import scene_event_order as S
R = 'D:/Download/remake/'
cov = json.load(open(R + 'data/original-client/quests/coverage-arr.json', encoding='utf-8'))
src = sys.argv[1] if len(sys.argv) > 1 else R + 'work/e25c/out/scenes/'
c = collections.Counter(); rows = []
for r in cov['quests']:
    q = r['questId']
    p = src + '%d.json' % q if os.path.exists(src + '%d.json' % q) else R + 'data/original-client/quests/scenes/%d.json' % q
    if not os.path.exists(p) or not S.SM.load_scene(q):
        continue
    m = json.load(open(p, encoding='utf-8'))
    weak = set(m['readiness']['stepsWithOrderDpOnly'])
    if not weak:
        continue
    Q = S.Quest(q)
    for it in m['interactions']:
        if it['sequence'] in weak and it.get('completesStep') and it['confidence'] in ('order-dp', 'none'):
            k = Q.key(it)
            if not Q.events:
                why = 'no IsAcceptEvent table'
            elif k not in Q.ev_pos:  # noqa
                why = 'event not in table'
            elif Q.anchors() is None:
                why = 'anchor conflict'
            else:
                anc = Q.anchors(); e = Q.ev_pos[k]
                a = max(x for x in anc if x[0] < e); b = min(x for x in anc if x[0] > e)
                ev = list(range(a[0] + 1, b[0])); un = list(range(a[1] + 1, b[1]))
                ae = [i for i in ev if Q.events[i]['kind'] in S.AE]
                s1, s2 = Q.ev_seq(a[0]), Q.ev_seq(b[0])
                if any(s1 <= (10 ** 5 if mm == 255 else mm) <= s2 for mm in Q.missing_seqs if isinstance(mm, int)):
                    why = 'interval touches a sequence missing from the table'
                else:
                    why = 'count mismatch: units %s %s events (ae %d)' % (len(un), '>' if len(un) > len(ev) else '<', len(ae))
                    why = 'units>events' if len(un) > len(ev) else 'units<events' if len(un) < len(ae) else 'units between ae and all'
            c[why] += 1
            rows.append(dict(questId=q, group=r['group'], seq=it['sequence'], define=k[1], kind=it['actor']['listenerKind'], why=why))
print(c)
json.dump(rows, open(R + 'work/e25c/out/weak-diag.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
