"""E12 item 2: list every player GCD stall > LIMIT s inside a fight (accept_run.py definition) with the rules/front events in between.

usage: stalls.py <logs dir> <name-stamp> [limit=3.6]
Same definitions as accept_run.py: fights = front `E3 COMBAT True..False` merged over gaps <= 5 s; stall = next accepted GCD
client request - (previous + max(cast, 2.5 s)). Events shown: rules TIMELINE lines with hostT (intent / intent-* / roam-* / chain-pull
/ move-* / cast-* / client-*), and front lines with COMBAT, DEATH, MOVETO, MOVESTOP, INTENT, QUEUE in the window.
"""
import os, re, sys


def read(p):
    with open(p, encoding='utf-8', errors='replace') as f:
        return f.read().splitlines()


def kv(line):
    return dict(re.findall(r'(\w+)=(\S+)', line))


def main(argv):
    d, name = argv[0], argv[1]; limit = float(argv[2]) if len(argv) > 2 else 3.6
    tl = [l for l in read(os.path.join(d, name + '-rules.log')) if l.startswith('TIMELINE')]
    front = read(os.path.join(d, name + '-stdout.log'))
    fights, start = [], None
    for l in front:
        m = re.match(r'([\d.]+) .*E3 COMBAT (True|False)', l)
        if not m: continue
        t = float(m.group(1))
        if m.group(2) == 'True' and start is None: start = t
        elif m.group(2) == 'False' and start is not None: fights.append((start, t)); start = None
    if start is not None:
        fights.append((start, max(float(m.group(1)) for l in front if (m := re.match(r'([\d.]+) ', l)))))
    merged = []
    for a, b in fights:
        if merged and a - merged[-1][1] <= 5: merged[-1] = (merged[-1][0], b)
        else: merged.append((a, b))
    kind = {}
    for l in tl:
        if l.startswith('TIMELINE intent '):
            p = l.split(); kind[p[2]] = p[5] if len(p) > 5 else '?'
    conf = []
    for l in tl:
        if l.startswith('TIMELINE confirm ') and 'accepted=True' in l:
            g = kv(l)
            conf.append(dict(t=float(g['clientReqT']), cast=float(g.get('cast', '0s').rstrip('s') or 0),
                             gcd=kind.get(g.get('intent', ''), 'gcd') == 'gcd', action=g.get('action')))
    g = [c for c in conf if c['gcd']]
    timed = []
    for l in tl:
        m = re.search(r'hostT=([\d.]+)', l)
        if m: timed.append((float(m.group(1)), 'R ' + l[9:200]))
    for l in front:
        m = re.match(r'([\d.]+) .*E3 (COMBAT|DEATH|MOVETO|MOVESTOP|INTENT|QUEUE|RULES client)', l)
        if m: timed.append((float(m.group(1)), 'F ' + l[l.find('E3 '):][:200]))
    timed.sort()
    t0 = g[0]['t'] if g else 0
    n = 0
    print('fights (merged): %s' % [(round(a - t0, 1), round(b - a, 1)) for a, b in merged])
    for a, b in zip(g, g[1:]):
        if not any(fa <= a['t'] and b['t'] <= fb for fa, fb in merged): continue
        s = b['t'] - (a['t'] + max(a['cast'], 2.5))
        if s <= limit: continue
        n += 1
        print('\n=== stall %d: %.2f s at +%.1f s (action %s -> %s)' % (n, s, a['t'] - t0, a['action'], b['action']))
        for t, txt in timed:
            if a['t'] - 0.05 <= t <= b['t'] + 0.05: print('  +%6.2f %s' % (t - a['t'], txt))
    print('\nstalls > %.1f s: %d (GCD confirms %d)' % (limit, n, len(g)))


if __name__ == '__main__':
    main(sys.argv[1:])
