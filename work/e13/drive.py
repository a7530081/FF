# E13 TEST AID driver (labelled): waits until the zone log of run <tag> shows LOADWAIT (the player is in the world), then appends the
# given control lines to the run's control file at the given offsets (seconds after LOADWAIT). Writes only the control file.
#   python -B drive.py <tag> <control file> "<sec>:<line>" ...
import glob, os, sys, time
tag, ctl = sys.argv[1], sys.argv[2]
plan = sorted((float(a.split(':', 1)[0]), a.split(':', 1)[1]) for a in sys.argv[3:])
logs = 'D:/Download/remake/work/original-client-run/logs'
t_start = time.time(); t_end = t_start + 400
log = None
# E18 (e16-a4, MEASURED): with an mtime window an earlier run of the same tag (an aborted first attempt 98 s before) matched, so the
# clock started before this run's PlayerSpawn and the first line was written before the server's control poller started (skipped).
# Only a log CREATED after this driver started counts (the batch starts the driver before run_e3 starts the server).
while time.time() < t_end:
    c = [p for p in glob.glob(os.path.join(logs, 'lobby-b-*-%s.log' % tag)) if os.path.getctime(p) >= t_start - 1.0]
    if c:
        log = max(c, key=os.path.getmtime)
        if 'LOADWAIT' in open(log, encoding='utf-8', errors='replace').read():
            break
    time.sleep(0.5)
else:
    print('no LOADWAIT'); sys.exit(1)
t0 = time.time(); print('LOADWAIT seen in', log, flush=True)
time.sleep(1.0)
for off, line in plan:
    w = off - (time.time() - t0)
    if w > 0: time.sleep(w)
    with open(ctl, 'a', encoding='utf-8') as f: f.write(line + '\n')
    print('%.1f %s' % (time.time() - t0, line), flush=True)
