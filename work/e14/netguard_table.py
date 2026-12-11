"""E14 task 0 evidence: one row per game launch since the net guard went in (conn-watch.log blocks that carry the E14_NET_GUARD line).
Columns: pid, start, every distinct remote address the watchdog saw, killed by the watchdog?, the net_guard end summary.
Read-only over work/original-client-run/logs/conn-watch.log. Usage: python -B netguard_table.py [out.txt]"""
import re, sys
P = 'D:/Download/remake/work/original-client-run/logs/conn-watch.log'
blocks, cur = [], None
for ln in open(P, encoding='utf-8-sig', errors='replace').read().splitlines():
    if ln.startswith('start '):
        cur = {'start': ln.split()[1], 'pid': ln.split('pid=')[-1], 'lines': []}; blocks.append(cur)
    elif cur is not None:
        cur['lines'].append(ln)
out = []; nonloop = []
for b in blocks:
    guard = [l for l in b['lines'] if l.startswith('E14_NET_GUARD')]
    if not guard:
        continue
    remotes = sorted({m.group(1) for l in b['lines'] for m in [re.match(r'\d+s (\S+):\d+ \w+', l)] if m})
    killed = any('NON-LOOP' in l or 'KILL' in l for l in b['lines'])
    end = [l for l in b['lines'] if 'at end net_guard' in l]
    s = end[-1].split('net_guard', 1)[1].split('|')[0].strip() if end else '(no end summary)'
    bad = [r for r in remotes if r not in ('127.0.0.1', '0.0.0.0', '::', '::1')]
    nonloop.append(bool(bad) or killed)
    out.append('%s pid=%s %s remotes=%s non-loopback=%s killed=%s | %s' % (b['start'], b['pid'], guard[0], remotes, bad, killed, s))
txt = '\n'.join(out) + '\nlaunches %d, launches with a non-loopback remote or a watchdog kill %d\n' % (len(out), sum(nonloop))
print(txt)
if len(sys.argv) > 1:
    open(sys.argv[1], 'w', encoding='utf-8').write(txt)
