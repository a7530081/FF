"""E24 gate (coordinator: gap after target death): for the player in a front rules log, every cast that ended because its target
was removed (cast-cancelled target-removed, cast-fizzled) or whose damage killed (next event a new target), measure the time to the
player's next cast-started / utility-used / weaponskill damage. Ticks are 60 per second (rules tick, CLIENTCAST 199 ticks = 3.317 s).
Usage: python -B retarget_gap.py <rules.log> [player id prefix, default auto]  -> table + summary; exit 0 (measurement only)."""
import re, sys
log = sys.argv[1]
ev = []
for line in open(log, encoding='utf-8', errors='replace'):
    m = re.match(r'TIMELINE (\S+) (\S+) (\S+).*?tick=(\d+)', line)
    if m:
        ev.append((m.group(1), m.group(2), m.group(3), int(m.group(4)), line.strip()))
player = sys.argv[2] if len(sys.argv) > 2 else next((a.split(':')[0] for k, a, *_ in ev if k == 'cast-started'), '')
ends = [(i, e) for i, e in enumerate(ev) if e[1].startswith(player) and (e[0] in ('cast-fizzled',) or e[0] == 'cast-cancelled' and 'target-removed' in e[4])]
rows = []
for i, e in ends:
    nxt = next((x for x in ev[i + 1:] if x[1].startswith(player) and x[0] in ('cast-started', 'utility-used', 'damage') and x[3] >= e[3]), None)
    # the target's removal: the cast-fizzling (E10 route) or the cancel itself (E24 original route)
    start = next((x[3] for x in reversed(ev[:i]) if x[0] == 'cast-fizzling' and x[2] == e[2] and x[1].split(':')[0] == e[1].split(':')[0]), e[3]) if e[0] == 'cast-fizzled' else e[3]
    gap = (nxt[3] - start) / 60.0 if nxt else None
    rows.append((e[0], e[2], start, nxt[0] if nxt else '-', gap))
for r in rows:
    print('%-15s %-22s tick %6d -> %-13s gap %s' % (r[0], r[1], r[2], r[3], '%.2f s' % r[4] if r[4] is not None else 'none'))
gaps = [r[4] for r in rows if r[4] is not None]
print('player %s: %d casts ended by target removal; gap from the target removal to the next action min %s median %s max %s' % (
    player, len(rows), '%.2f' % min(gaps) if gaps else '-', '%.2f' % sorted(gaps)[len(gaps) // 2] if gaps else '-', '%.2f' % max(gaps) if gaps else '-'))
