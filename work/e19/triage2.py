"""E19 batch-2 triage: per run, kill times (first player EFFECT on a monster -> its DEATH line, front log), GAUGE payloads, accept summary.
Usage: python -B triage2.py <prefix>  (e.g. e19c)"""
import glob, json, os, re, sys
LOGS = 'D:/Download/remake/work/original-client-run/logs'
LIVE = 'D:/Download/remake/work/e16/live'
pre = sys.argv[1]
for front in sorted(glob.glob(os.path.join(LOGS, 'lobby-b-*-%s-*.log' % pre)), key=os.path.getmtime):
    run = re.search(r'-(%s-[a-z0-9]+)\.log$' % pre, front).group(1)
    first, kills, gauges, level = {}, [], [], None
    for line in open(front, encoding='utf-8', errors='replace'):
        m = re.match(r'(\d+\.\d+) .*E3 EFFECT player action (\d+) -> (0x[0-9a-f]+) amount (\d+)', line)
        if m:
            first.setdefault(m.group(3), float(m.group(1)))
        m = re.match(r'(\d+\.\d+) .*E3 DEATH (\S+) .* killer', line)
        if m:
            t = float(m.group(1))
            # the DEATH line names the rules id; match the most recent first-hit target not yet resolved
            if first:
                aid, t0 = min(first.items(), key=lambda kv: kv[1])
                kills.append(round(t - t0, 1)); first.pop(aid)
        m = re.search(r'E3 LEVEL \w+ Lv(\d+)', line)
        if m:
            level = int(m.group(1))
        m = re.search(r'E3 GAUGE class (\d+) job (\w+) payload ([0-9a-f]+)', line)
        if m:
            gauges.append((level, m.group(1), m.group(2), m.group(3)))
    acc = os.path.join(LIVE, 'accept-%s.json' % run)
    a = json.load(open(acc, encoding='utf-8')) if os.path.exists(acc) else {}
    def g(k):
        for x in (a.get('checks') or a.get('rows') or []):
            if isinstance(x, dict) and k in str(x.get('name', '')):
                return x.get('value')
        return a.get(k)
    print('==', run, 'kills', len(kills), 'median', sorted(kills)[len(kills) // 2] if kills else None, 'all', kills[:12])
    seen = set()
    for lv, cj, job, p in gauges:
        if (cj, p) not in seen:
            seen.add((cj, p)); print('   gauge Lv%s class %s %s %s' % (lv, cj, job, p))
