# Read-only: ClientTrigger (C2S 119) command census + sample payloads of selected client opcodes from our front logs.
# usage: python -I -B protocol-map_ct.py <logs_dir> <op,op,...>
import sys, os, re, glob, struct
logs = sys.argv[1]; want = {int(x) for x in sys.argv[2].split(',')}
RX = re.compile(r'\[z\d+ zone\] IPC#\d+ op=(\d+) len=(\d+)')
ct = {}; samples = {}
for f in sorted(glob.glob(os.path.join(logs, 'lobby-b-*.log'))):
    base = os.path.basename(f); pend = None
    with open(f, 'r', encoding='utf-8', errors='replace') as fh:
        for line in fh:
            if pend is not None:
                i = line.find('hex=')
                if i >= 0 and '[z' in line:
                    hx = line[i + 4:].strip().split()[0]
                    if pend == 119 and len(hx) >= 8:
                        cmd = struct.unpack('<H', bytes.fromhex(hx[:4]))[0]
                        d = ct.setdefault(cmd, [0, set(), hx[:64]]); d[0] += 1; d[1].add(base)
                    elif pend in want:
                        s = samples.setdefault(pend, {})
                        if len(s) < 6: s.setdefault(hx[:96], base)
                pend = None
            if ' IPC#' in line:
                m = RX.search(line)
                if m:
                    op = int(m.group(1))
                    if op == 119 or op in want: pend = op
print('ClientTrigger commands (cmd dec/hex, count, files, sample):')
for cmd, (n, fs, hx) in sorted(ct.items()): print(cmd, hex(cmd), n, len(fs), hx)
for op, s in sorted(samples.items()):
    print('op', op)
    for hx, b in s.items(): print('   ', hx, b)
