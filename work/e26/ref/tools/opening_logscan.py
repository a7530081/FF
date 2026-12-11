# Scan the project's captured text logs for opening-related evidence (read-only). Usage: opening_logscan.py <dir> [<dir>...]
import sys, os, re, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
pats = {
    'control:EventPlay': re.compile(rb'EventPlay'),
    'control:InitZone': re.compile(rb'InitZone'),
    'evopen': re.compile(rb'evopen'),
    'handler 0x13000x': re.compile(rb'0x13000[123]|124518[567]'),
    'OPENING start/select/exit': re.compile(rb'OPENING (start|select|exit|territory)'),
    'DIRECTOR intro EnterTerritory': re.compile(rb'DIRECTOR intro: client EnterTerritory'),
    'EnterTerritory? (506 decoded)': re.compile(rb'EnterTerritory\?'),
    'WithinRange?/OutsideRange?': re.compile(rb'(WithinRange|OutsideRange)\?'),
    'evreturn/EventReturn op 710': re.compile(rb'EventReturn'),
    'InitZone flag login': re.compile(rb'initzone[- _]flags|InitZone .*flags? 0x0*2\b', re.I),
    'territory 18[123]': re.compile(rb'territory (181|182|183)\b'),
}
files = 0; hits = {k: [0, []] for k in pats}
for d in sys.argv[1:]:
    for name in os.listdir(d):
        if not name.endswith('.log'): continue
        p = os.path.join(d, name)
        try:
            data = open(p, 'rb').read()
        except OSError:
            continue
        files += 1
        for k, r in pats.items():
            m = r.search(data)
            if m:
                hits[k][0] += 1
                if len(hits[k][1]) < 3:
                    s = data.rfind(b'\n', 0, m.start()) + 1; e = data.find(b'\n', m.end())
                    hits[k][1].append((name, data[s:e if e > 0 else s + 300][:260].decode('utf-8', 'replace')))
print('log files scanned:', files)
for k, (n, ex) in hits.items():
    print('%-34s files %d' % (k, n))
    for name, line in ex: print('      %s: %s' % (name, line))
