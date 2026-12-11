"""E24: map player status sets (STATUS player [...] lines in a front stdout log) to the frames (PNG mtime) of the same run.
Usage: python -B status_frames.py <stdout.log> <frame glob prefix> [status ids comma]  -> prints frame, time, statuses in effect."""
import glob, os, re, sys
log, prefix = sys.argv[1], sys.argv[2]
want = {int(x) for x in sys.argv[3].split(',')} if len(sys.argv) > 3 else None
ev = []
for line in open(log, encoding='utf-8', errors='replace'):
    m = re.match(r'([0-9.]+) .*STATUS player \[(.*)\]', line)
    if m:
        ids = [int(x) for x in re.findall(r'\((\d+),', m.group(2))]
        ev.append((float(m.group(1)), ids))
for f in sorted(glob.glob(prefix + '*.png')):
    t = os.path.getmtime(f)
    cur = [ids for ts, ids in ev if ts <= t]
    s = cur[-1] if cur else []
    if want is not None: s = [i for i in s if i in want]
    print('%s %.1f %s' % (os.path.basename(f), t, s))
