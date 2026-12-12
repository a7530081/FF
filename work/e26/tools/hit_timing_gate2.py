"""E26-hittiming log gate over front stdout logs (successor of work/e24/tools/hit_timing_gate.py, which takes one uniform delay).
Usage: python -B hit_timing_gate2.py <front stdout log> [...]
Reads, per rules actor id (lines start with a 10.3 digit unix time):
  HIT <rid> amount .. instance .. effect sent; HP due +<d> s     the delay is read from the line itself (per action with OF_HIT_TMB=1)
  HPSEND <rid> hp=.. reason=effect inst=.. released              a held hit HP was applied
  ERB <rid> seq <n> hp <hp> inst ..                               an EffectResultBasic 280 went out (OF_HIT_RESULT)
  DEATH <rid> '<name>' killer ..                                  the fall was sent ('held' lines are skipped)
  MOBCASTBAR action <id> rules <a> s, bar <b> s                   an enemy cast bar was shortened (OF_MOB_CASTBAR)
Gates (0.03 s tolerance):
  * every released effect-HP is not earlier than the landing (HIT time + its delay) of the HIT with the same instance on that actor
    in the 5 s before; when no HIT names that instance (the hp names only the last hit of its diff; text-only hits), some HIT on
    the actor must have landed by then
  * every monster fall is not earlier than the landing of any HIT on it in the 10 s before
  * every ERB line comes within 0.05 s after the 'released' line of an effect-HP of the same actor with the same hp value (the log
    line of the release is written just before the 280 and the HP packet), or within 0.05 s before a DEATH of that actor
It also prints the distribution of delays used, so a run with OF_HIT_TMB=1 can be told from a uniform one.
This reads what the FRONT sent. It says nothing about what the client showed."""
import collections, re, sys

TS = re.compile(r'^(\d{10}\.\d{3}) ')
DUE = re.compile(r'HP due \+(\d+\.\d+) s')
TOL = 0.03


def scan(path):
    hits = {}; out = dict(released=0, hp_ok=0, hp_bad=[], deaths=0, death_ok=0, death_bad=[], erb=0, erb_ok=0, erb_bad=[], castbar=0,
                          castbar_kept=0, delays=collections.Counter())
    pend = []            # ERB lines not explained by a release just before them, waiting for a DEATH: (t, rid, hp)
    last_rel = {}        # rid -> (t, hp text) of the last released effect-HP
    with open(path, encoding='utf-8', errors='replace') as f:
        for ln in f:
            m = TS.match(ln)
            if not m:
                continue
            t = float(m.group(1))
            for e in [e for e in pend if t - e[0] > 0.05]:
                pend.remove(e); out['erb_bad'].append((e[0], e[1], 'no released HP just before it and no DEATH within 0.05 s'))
            if ' HIT ' in ln and 'effect sent' in ln:
                rid = ln.split(' HIT ', 1)[1].split()[0]
                d = DUE.search(ln)
                d = float(d.group(1)) if d else 0.6
                inst = re.search(r' instance (\S+) effect sent', ln)
                hits.setdefault(rid, []).append((t, d, inst.group(1) if inst else None)); out['delays']['%.2f' % d] += 1
            elif ' ERB ' in ln and ' not sent' not in ln:
                rest = ln.split(' ERB ', 1)[1].split()
                out['erb'] += 1; rid = rest[0]; hpv = rest[4] if len(rest) > 4 else None
                lr = last_rel.get(rid)
                if lr and t - lr[0] <= 0.05 and lr[1] == hpv:
                    out['erb_ok'] += 1
                else:
                    pend.append((t, rid, hpv))
            elif ' HPSEND ' in ln and ' released' in ln:
                rest = ln.split(' HPSEND ', 1)[1]; rid = rest.split()[0]
                if 'reason=effect' not in rest:
                    continue
                out['released'] += 1
                hpv = re.search(r'hp=(\S+)', rest); inst = re.search(r'inst=(\S+)', rest)
                last_rel[rid] = (t, hpv.group(1) if hpv else None)
                prior = [(h, d, i) for h, d, i in hits.get(rid, []) if t - 5 <= h <= t]
                own = [x for x in prior if inst and x[2] == inst.group(1)]
                if (own and all(h + d <= t + TOL for h, d, _ in own)) or (not own and any(h + d <= t + TOL for h, d, _ in prior)):
                    out['hp_ok'] += 1
                else:
                    out['hp_bad'].append((t, rid, 'released before its hit had landed' if prior else 'no HIT in the 5 s before'))
            elif ' DEATH ' in ln and ' held ' not in ln and "'" in ln:
                rid = ln.split(' DEATH ', 1)[1].split()[0]
                for e in [e for e in pend if e[1] == rid]:
                    pend.remove(e); out['erb_ok'] += 1
                if not rid.startswith('m'):
                    continue
                out['deaths'] += 1
                prior = [(h, d) for h, d, _ in hits.get(rid, []) if t - 10 <= h <= t]
                if prior and all(h + d <= t + TOL for h, d in prior):
                    out['death_ok'] += 1
                else:
                    out['death_bad'].append((t, rid, 'fell before a hit landed' if prior else 'no HIT in the 10 s before'))
            elif ' MOBCASTBAR ' in ln:
                out['castbar_kept' if ' kept ' in ln else 'castbar'] += 1
    for e in pend:
        out['erb_bad'].append((e[0], e[1], 'no released HP just before it and no DEATH after it (end of log)'))
    return out


def main(argv):
    bad = 0
    for p in argv:
        o = scan(p)
        v = o['hp_bad'] + o['death_bad'] + o['erb_bad']; bad += len(v)
        print('%s: effect-HP released %d ok %d bad %d | deaths %d ok %d bad %d | ERB (280) %d paired %d bad %d | cast bars cut %d kept %d'
              % (p.replace('\\', '/').split('/')[-1], o['released'], o['hp_ok'], len(o['hp_bad']), o['deaths'], o['death_ok'], len(o['death_bad']),
                 o['erb'], o['erb_ok'], len(o['erb_bad']), o['castbar'], o['castbar_kept']))
        print('   delays used (s: hits): %s' % ', '.join('%s: %d' % kv for kv in sorted(o['delays'].items())))
        for b in v[:10]:
            print('   violation t=%.3f %s %s' % b)
    print('GATE2 %s (%d violations)' % ('PASS' if bad == 0 else 'FAIL', bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
