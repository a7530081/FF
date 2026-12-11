# Read-only summary of opcodes seen in our own front logs (work/original-client-run/logs/lobby-b-*.log).
# usage: python -I -B protocol-map_logs.py <logs_dir> <out_json>
import sys, os, re, json, glob
logs, out = sys.argv[1], sys.argv[2]
RX = re.compile(r'\[z\d+ (\w+)\] IPC#\d+ op=(\d+) len=(\d+) known=(\S*)')
TX = re.compile(r'\[z\d+ (\w+)\] SEND ([\w?+\-\[\]]+)\(op (\d+), (\d+) B')
c2s, s2c = {}, {}
files = sorted(glob.glob(os.path.join(logs, 'lobby-b-*.log')))
for f in files:
    base = os.path.basename(f)
    with open(f, 'r', encoding='utf-8', errors='replace') as fh:
        for line in fh:
            if ' IPC#' in line:
                m = RX.search(line)
                if m:
                    k = (m.group(1), int(m.group(2)))
                    d = c2s.setdefault(k, {'n': 0, 'lens': {}, 'known': {}, 'files': 0, 'last': None, '_f': set()})
                    d['n'] += 1; d['lens'][m.group(3)] = d['lens'].get(m.group(3), 0) + 1
                    d['known'][m.group(4)] = d['known'].get(m.group(4), 0) + 1
                    d['_f'].add(base); d['last'] = base
            elif ' SEND ' in line and '(op ' in line:
                m = TX.search(line)
                if m:
                    k = (m.group(1), int(m.group(3)))
                    d = s2c.setdefault(k, {'n': 0, 'lens': {}, 'names': {}, 'last': None, '_f': set()})
                    d['n'] += 1; d['lens'][m.group(4)] = d['lens'].get(m.group(4), 0) + 1
                    d['names'][m.group(2)] = d['names'].get(m.group(2), 0) + 1
                    d['_f'].add(base); d['last'] = base
def fin(dd):
    r = []
    for (kind, op), d in sorted(dd.items(), key=lambda x: (x[0][0], x[0][1])):
        d['files'] = len(d.pop('_f')); d['kind'] = kind; d['op'] = op; r.append(d)
    return r
json.dump({'files': len(files), 'c2s': fin(c2s), 's2c': fin(s2c)}, open(out, 'w', encoding='utf-8'), indent=1)
print('files', len(files), 'c2s', len(c2s), 's2c', len(s2c))
