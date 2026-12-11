"""E18: ground speed per TEST AID walkto leg from a zone log (lobby-b-*.log, read-only).
For each 'travel walkto' command: the client's own position reports (E3 POS move) until the next command; planar distance and time
between the first and the last report that moved, then the steady part with the first and the last second dropped.
usage: speed.py <lobby log>"""
import math, re, sys
lines = open(sys.argv[1], encoding='utf-8', errors='replace').read().splitlines()
cmds, pos = [], []
for ln in lines:
    m = re.match(r'(\d+\.\d+) \[z1 zone\] E3 (?:CMD |TRAVEL TESTAID )(.*)', ln)
    if m and ('walkto' in m.group(2) or 'mount' in m.group(2) or 'acs 0x750' in m.group(2) or 'auto' in m.group(2)):
        if not (cmds and cmds[-1][1] == m.group(2).split(' (')[0] and float(m.group(1)) - cmds[-1][0] < 0.05):
            cmds.append((float(m.group(1)), m.group(2).split(' (')[0]))
    m = re.match(r'(\d+\.\d+) \[z1 zone\] E3 POS move x=(\S+) y=(\S+) z=(\S+) .*moved=(\S+)', ln)
    if m:
        pos.append(tuple(float(v) for v in m.groups()[:4]))
    m = re.match(r'(\d+\.\d+) \[z1 zone\] E3 (SPRINT .*|STATUS player .*)', ln)
    if m: print('   %.2f %s' % (float(m.group(1)), m.group(2)[:120]))
for i, (t, c) in enumerate(cmds):
    if 'walkto' not in c: continue
    t_end = cmds[i + 1][0] if i + 1 < len(cmds) else 1e18
    seg = [p for p in pos if t <= p[0] < t_end]
    mv = [seg[k] for k in range(1, len(seg)) if math.hypot(seg[k][1] - seg[k-1][1], seg[k][3] - seg[k-1][3]) > 0.05]
    if len(mv) < 2:
        print('%.2f %-40s no movement' % (t, c)); continue
    def rate(pts):
        d = sum(math.hypot(pts[k][1] - pts[k-1][1], pts[k][3] - pts[k-1][3]) for k in range(1, len(pts)))
        return d, pts[-1][0] - pts[0][0]
    d, dt = rate(mv)
    core = [p for p in mv if mv[0][0] + 1.0 <= p[0] <= mv[-1][0] - 1.0]
    cd, cdt = rate(core) if len(core) > 2 else (0, 0)
    print('%.2f %-40s path %.1f m in %.2f s = %.2f m/s; steady %.1f m / %.2f s = %s m/s; start-lag %.2f s' % (
        t, c, d, dt, d / dt if dt else 0, cd, cdt, ('%.2f' % (cd / cdt)) if cdt else '-', mv[0][0] - t))
