"""E18: summarise a work/e17/flight_probe.py log (read-only): 'me' and chosen actor ids over time, only on change."""
import ast, sys
path = sys.argv[1]; ids = {int(x, 0) for x in sys.argv[2:]}
state = {}
def show(t, who, d):
    keys = ('mode+2354', 'param+2355', 'mount+678', 'seats+1cd2', 'drv+88', 'gate+22e8', 'flags+618')
    v = tuple(d.get(k) for k in keys)
    if state.get(who) != v:
        state[who] = v
        print('%.1f %s %s' % (t, who, {k: (hex(x) if isinstance(x, int) and x > 0xffff else x) for k, x in zip(keys, v)}))
t0 = None
for ln in open(path, encoding='utf-8', errors='replace'):
    parts = ln.split(' ', 1)
    try:
        t = float(parts[0])
    except ValueError:
        continue
    body = parts[1].strip()
    if body.startswith('FULL '): body = body[5:]
    if not body.startswith('{'):
        print(ln.strip()[:200]); continue
    try:
        d = ast.literal_eval(body)
    except Exception:
        continue
    if t0 is None: t0 = t
    for k in ('canFly+5e9', 'link340', 'q66060', 'seatPending', 'seatActive', 'cond'):
        if k in d and state.get(k) != d[k]:
            state[k] = d[k]; print('%.1f %s = %s' % (t, k, d[k]))
    if 'me' in d and d['me']: show(t, 'me', d['me'])
    for c in d.get('charas') or []:
        if c.get('id') in ids: show(t, hex(c['id']), c)
