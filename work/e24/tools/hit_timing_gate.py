"""E24 timing gate (work/lane-timing-audit/audit.md fix list items 1, 2, 4, 6c) over front stdout logs.
Usage: python -B hit_timing_gate.py <delay_s> <stdout.log> [...]
Pairs, per rules actor id:
  HIT <rid> ... effect sent            (bridge_front._note_hit: an Effect / floating text with an amount went out)
  HPSEND <rid> hp=.. reason=effect ... released   (the held HP was applied)
  DEATH <rid> '<name>' killer ...      (the fall was sent; 'held' lines are skipped)
Gates: every released effect-HP has a HIT for the same actor at least <delay> - 0.02 s earlier (within 5 s);
every monster fall comes >= <delay> - 0.02 s after the last HIT on it; HPs sent without hold are counted per reason.
Prints one line per log and a summary; exit 1 on a violation."""
import re, sys

TS = re.compile(r'^(\d{10}\.\d{3}) ')


def scan(path, delay):
    hits = {}
    out = dict(released=0, hp_ok=0, hp_bad=[], deaths=0, death_ok=0, death_bad=[], held=0, auto_shown=0, auto_text=0, text_only=0)
    with open(path, encoding='utf-8', errors='replace') as f:
        for ln in f:
            m = TS.match(ln)
            if not m:
                continue
            t = float(m.group(1))
            if ' HIT ' in ln:
                rid = ln.split(' HIT ', 1)[1].split()[0]
                hits.setdefault(rid, []).append(t)
            elif ' HPSEND ' in ln and ' released' in ln:
                rest = ln.split(' HPSEND ', 1)[1]
                rid = rest.split()[0]
                if 'reason=effect' not in rest:
                    continue
                out['released'] += 1
                prior = [h for h in hits.get(rid, []) if t - 5 <= h <= t]
                if prior and t - max(prior) >= delay - 0.02:
                    out['hp_ok'] += 1
                else:
                    out['hp_bad'].append((t, rid, round(t - max(prior), 3) if prior else None))
            elif ' HPSEND ' in ln and ' held ' in ln:
                out['held'] += 1
            elif ' DEATH ' in ln and ' held ' not in ln and "'" in ln:
                rid = ln.split(' DEATH ', 1)[1].split()[0]
                if not rid.startswith('m'):
                    continue
                out['deaths'] += 1
                prior = [h for h in hits.get(rid, []) if t - 10 <= h <= t]
                if prior and t - max(prior) >= delay - 0.02:
                    out['death_ok'] += 1
                else:
                    out['death_bad'].append((t, rid, round(t - max(prior), 3) if prior else None))
            elif ' AUTO shown' in ln:
                out['auto_shown'] += 1
            elif ' AUTO suppressed' in ln:
                out['auto_text'] += 1
            elif 'NOT shown' in ln and ' EFFECT ' in ln:
                out['text_only'] += 1
    return out


def main():
    delay = float(sys.argv[1])
    bad = 0
    for p in sys.argv[2:]:
        o = scan(p, delay)
        bad += len(o['hp_bad']) + len(o['death_bad'])
        print('%s: effect-HP released %d ok %d bad %d | deaths %d ok %d bad %d | held lines %d | auto shown %d text-only %d | player Effect not shown %d'
              % (p.replace('\\', '/').split('/')[-1], o['released'], o['hp_ok'], len(o['hp_bad']), o['deaths'], o['death_ok'], len(o['death_bad']),
                 o['held'], o['auto_shown'], o['auto_text'], o['text_only']))
        for b in (o['hp_bad'][:5] + o['death_bad'][:5]):
            print('   violation t=%.3f %s gap=%s' % b)
    print('GATE %s (%d violations)' % ('PASS' if bad == 0 else 'FAIL', bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
