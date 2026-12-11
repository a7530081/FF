"""E15 helper: per-control-line windows of a front log: position reports (moved > 0.05 m) and the key lines in between.
usage: python -B timeline.py <lobby-b log> [extra regex]"""
import re, sys
log = sys.argv[1]
extra = re.compile(sys.argv[2]) if len(sys.argv) > 2 else None
key = re.compile(r'TRAVEL|CONDITIONS|EVENTS|SEND Event|op=766|op=710|op=473|ACTIONREQ|CAST player|LogMessage|op=119 |CLOSE|LOADWAIT|ZoneIn|PrepareZoning|InitZone')
moves = 0; t0 = None; out = []
for line in open(log, encoding='utf-8', errors='replace'):
    m = re.match(r'(\d+\.\d+) ', line)
    if not m:
        continue
    t = float(m.group(1)); t0 = t0 or t
    if 'E3 POS move' in line:
        mv = float(re.search(r'moved=([\d.]+)', line).group(1))
        if mv > 0.05:
            moves += 1
        continue
    if 'TRAVEL TESTAID' in line or key.search(line) or (extra and extra.search(line)):
        if 'TRAVEL TESTAID' in line:
            out.append('   [moves since previous aid: %d]' % moves); moves = 0
        out.append('%8.2f %s' % (t - t0, line.strip()[14:][:230]))
out.append('   [moves after last: %d]' % moves)
print('\n'.join(out))
