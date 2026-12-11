"""E24 pacing re-measure: per-kill casts and seconds from the rules TIMELINE damage lines (work/original-client-run/logs/e24-pk*-rules.log).
A kill = consecutive damage lines on one target id with gaps < 20 s (respawned monsters reuse the id; a respawn takes ~60 s here).
Output: work/e24/pacing/live-matrix.tsv and a per-kill cast sequence file. Usage: python -B pacing_from_logs.py"""
import glob, os, re, sys, collections

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
LOGS = os.path.join(ROOT, 'work', 'original-client-run', 'logs')
OUT = os.path.join(ROOT, 'work', 'e24', 'pacing')
LINE = re.compile(r'^TIMELINE damage (\S+) (\S+) action=(\d+) amount=(\d+) tick=(\d+) hostT=([\d.]+)\s+target=(\S+)')


def kills(path):
    rows = []
    with open(path, encoding='utf-8', errors='replace') as f:
        for ln in f:
            m = LINE.match(ln)
            if m:
                rows.append((m.group(2), int(m.group(4)), float(m.group(6)), m.group(7)))
    groups = []
    cur = {}
    for ab, amt, t, tgt in rows:
        g = cur.get(tgt)
        if g is None or t - g['last'] > 20:
            g = {'target': tgt, 'first': t, 'last': t, 'casts': []}
            groups.append(g); cur[tgt] = g
        g['last'] = t; g['casts'].append((ab, amt))
    return groups


def main():
    os.makedirs(OUT, exist_ok=True)
    seqs = []
    table = []
    # optional: python -B pacing_from_logs.py <min stamp> <suffix>  (only logs whose stamp >= min, output live-matrix-<suffix>.tsv)
    min_stamp = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    suffix = ('-' + sys.argv[2]) if len(sys.argv) > 2 else ''
    for path in sorted(glob.glob(os.path.join(LOGS, 'e24-pk*-rules.log'))):
        cell = re.match(r'e24-pk([a-z]+)(\d+)-(\d+)', os.path.basename(path))
        if not cell or int(cell.group(3)) < min_stamp:
            continue
        job, lv = cell.group(1).upper(), int(cell.group(2))
        gs = kills(path)
        n = [len(g['casts']) for g in gs]
        secs = [g['last'] - g['first'] for g in gs]
        common = collections.Counter(n).most_common(1)[0][0] if n else 0
        table.append((job, lv, len(gs), common, n, sum(secs) / len(secs) if secs else 0, os.path.basename(path)))
        for i, g in enumerate(gs):
            seqs.append('%s Lv%d kill %d target %s: %d casts %.1f s: %s' % (job, lv, i + 1, g['target'], len(g['casts']), g['last'] - g['first'],
                                                                        ' '.join('%s:%d' % c for c in g['casts'])))
    with open(os.path.join(OUT, 'live-matrix%s.tsv' % suffix), 'w', encoding='utf-8') as f:
        f.write('job\tlevel\tkills\tmodalCasts\tcastsPerKill\tmeanSecondsFirstToLastHit\tlog\n')
        for r in table:
            f.write('%s\t%d\t%d\t%d\t%s\t%.1f\t%s\n' % (r[0], r[1], r[2], r[3], ','.join(map(str, r[4])), r[5], r[6]))
    with open(os.path.join(OUT, 'live-cast-sequences%s.txt' % suffix), 'w', encoding='utf-8') as f:
        f.write('\n'.join(seqs) + '\n')
    for r in table:
        print('%s Lv%d kills %d modal %d casts %s mean %.1f s' % r[:6])


if __name__ == '__main__':
    sys.exit(main())
