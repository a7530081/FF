# stream (never extract to disk) selected raw ACT logs from the reference r3_support.tar.xz and measure NPC->player damage as % of target max HP
# for mobs level <= 50. read-only; writes only a summary json. usage: damage.py <tar.xz> <out.json> <name-substring>...
import sys, tarfile, json, collections, statistics as st, io
tar, out, wants = sys.argv[1], sys.argv[2], sys.argv[3:]
agg = collections.defaultdict(lambda: dict(pct=[], dmg=[], tl=collections.Counter(), tj=collections.Counter(), thp=collections.Counter(), miss=0, name=''))
seen = []
with tarfile.open(tar, mode='r|xz') as tf:
    for m in tf:
        if not m.isfile() or not any(w in m.name for w in wants) or not m.name.endswith('.log'): continue
        seen.append(m.name); src = m.name.rsplit('/', 1)[-1][:-4]
        f = (b.decode('utf-8', 'replace') for b in tf.extractfile(m))
        zone = None; ents = {}
        for line in f:
            t = line[:2]
            if t == '01':
                p = line.split('|'); zone = int(p[2], 16); ents = {k: v for k, v in ents.items() if k.startswith('10')}
            elif t == '03':
                p = line.split('|')
                try: ents[p[2]] = dict(job=int(p[4], 16), lvl=int(p[5], 16), owner=p[6], name=int(p[9]), base=int(p[10]), maxhp=int(p[12]), nm=p[3])
                except Exception: pass
            elif t in ('21', '22'):
                p = line.split('|')
                if len(p) < 26 or not p[2].startswith('40') or not p[6].startswith('10'): continue
                s = ents.get(p[2]); tg = ents.get(p[6])
                if not s or s['lvl'] > 50 or s['lvl'] < 1 or s['owner'] not in ('0000', '0', '00', 'E0000000', ''): continue
                try: flags = int(p[8], 16); raw = int(p[9], 16); tmax = int(p[25])
                except Exception: continue
                kind = flags & 0xFF
                key = (src, zone, s['base'], s['name'], s['lvl'], int(p[4], 16))
                a = agg[key]; a['name'] = s['nm']
                if kind == 1: a['miss'] += 1; continue
                if kind not in (3, 5, 6) or tmax <= 0: continue
                dmg = raw >> 16
                if (raw >> 8) & 0xFF == 0x40: dmg = ((raw >> 16) & 0xFFFF) + ((raw & 0xFF) << 16)
                a['dmg'].append(dmg); a['pct'].append(100.0 * dmg / tmax); a['thp'][tmax] += 1
                if tg: a['tl'][tg['lvl']] += 1; a['tj'][tg['job']] += 1
rows = []
for (src, zone, base, name, lvl, act), a in agg.items():
    if not a['pct']: continue
    q = sorted(a['pct'])
    rows.append(dict(source=src, territory=zone, base=base, name=name, mobName=a['name'], mobLevel=lvl, action=act, n=len(q), miss=a['miss'], pctMin=round(q[0], 2), pctMedian=round(st.median(q), 2),
                     pctMax=round(q[-1], 2), dmgMedian=st.median(a['dmg']), targetLevels=dict(a['tl']), targetJobs=dict(a['tj']), targetMaxHp=dict(a['thp'].most_common(4))))
rows.sort(key=lambda r: (r['source'], r['territory'], r['mobLevel'], r['base'], r['action']))
json.dump(dict(members=seen, rows=rows), open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('members', seen, 'rows', len(rows))
