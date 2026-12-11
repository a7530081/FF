"""Summarise differences between two golden traces: changed scenarios per job (loadout-only versus behavioural), ability-event deltas."""
import sys, re, collections
def load(p):
    d = collections.OrderedDict(); sup = None; cur = None
    for line in open(p, encoding='utf-8', errors='replace'):
        line = line.rstrip('\n')
        if line.startswith('# supported '): sup = set(line[12:].split(',')); continue
        if line.startswith('# '): cur = line[2:]; d[cur] = []; continue
        if cur is not None: d[cur].append(line)
    return sup, d
def strip(lines): return [l for l in lines if ' loadout-updated ' not in l]
def abil(lines):
    c = collections.Counter()
    for l in lines:
        t = l.split(' ')
        if len(t) > 4 and t[1] in ('cast-started', 'utility-used', 'healed', 'damage', 'status-applied', 'enemy-hit', 'actor-downed', 'raised', 'gap-closed'): c[(t[1], t[2], t[4])] += 1
    return c
if __name__ == '__main__':
    a_sup, a = load(sys.argv[1]); b_sup, b = load(sys.argv[2])
    print('scenarios before/after:', len(a), len(b), 'same keys:', list(a) == list(b))
    print('supported ids added:', sorted(b_sup - a_sup), 'removed:', sorted(a_sup - b_sup))
    changed = [k for k in a if a[k] != b[k]]
    behav = [k for k in changed if strip(a[k]) != strip(b[k])]
    print('changed scenarios:', len(changed), 'of', len(a), '| loadout-line only:', len(changed) - len(behav), '| behavioural (events differ):', len(behav), '| identical:', len(a) - len(changed))
    by = collections.defaultdict(list)
    for k in behav:
        build, job, level, kit, shape = k.split('/'); by[(build, job)].append((int(level[1:]), shape))
    for key, v in sorted(by.items()):
        print('  behavioural %-26s %3d scenarios, lowest level %s, shapes %s' % ('/'.join(key), len(v), min(x[0] for x in v), sorted(set(x[1] for x in v))))
    gain = collections.Counter(); lose = collections.Counter()
    for k in behav:
        ca, cb = abil(a[k]), abil(b[k])
        for key in set(ca) | set(cb):
            if cb[key] > ca[key]: gain[key[2]] += 1
            elif cb[key] < ca[key]: lose[key[2]] += 1
    print('ability use more often in N scenarios:', dict(gain.most_common(14)))
    print('ability use less often in N scenarios:', dict(lose.most_common(14)))
    if len(sys.argv) > 3:
        for k in behav[:int(sys.argv[3])]: print('  e.g.', k)
