"""lane-timing-audit: extract per-cast timing from existing zero-input run logs (read-only).

Usage: python -I -B timing_audit.py <logs_dir> <out_json> <run_prefix> [<run_prefix> ...]
  run_prefix e.g. e24-pkthm30  -> <logs_dir>/e24-pkthm30-*-rules.log + -stdout.log

Sources per run:
  rules log  : TIMELINE intent/confirm/cast-started/damage/cast-completed/utility-used (hostT = host clock, same epoch as front)
  stdout log : front bridge: ACTIONREQ (client 473), SEND Effect / UpdateHpMpTp / ActorControl with src, EFFECT player, SPAWN
Client cast length is ESTIMATED as sheet Cast100ms x the rules 'gcd x<mult>' speed factor (the log has no client cast-end line).
"""
import ast, glob, json, os, re, sys
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
TS = re.compile(r'^(\d{10}\.\d{3}) ')


def load_sheet():
    sheet = {}
    files = [os.path.join(ROOT, 'data/original-client/thm-progression.json')] + \
        [f for f in glob.glob(os.path.join(ROOT, 'data/original-client/progression/*.json')) if not f.endswith('later-jobs.json')]
    for f in files:
        with open(f, encoding='utf-8') as fh:
            d = json.load(fh)
        for r in d['actions']:
            sheet.setdefault(int(r['actionId']), dict(name=r.get('name'), cast=r['cast100ms'] / 10.0, recast=r['recast100ms'] / 10.0,
                                                      group=r.get('cooldownGroup'), charges=r.get('maxCharges') or 0))
    return sheet


def parse_rules(path):
    R = dict(intents={}, confirms=[], started={}, damage=defaultdict(list), completed={}, utility={}, mult=1.0, mults=[])
    kv = re.compile(r'(\w+)=(\S+)')
    with open(path, encoding='utf-8', errors='replace') as fh:
        for line in fh:
            if not line.startswith('TIMELINE '):
                continue
            p = line.split()
            kind = p[1]
            d = dict(kv.findall(line))
            if kind == 'player-stats':
                m = re.search(r'gcd x([\d.]+)', line)
                if m:
                    R['mults'].append(float(m.group(1)))
                    R['mult'] = float(m.group(1))
            elif kind == 'intent':
                R['intents'][p[2]] = dict(ability=p[3], gcd=(p[5] == 'gcd'), hostT=float(d.get('hostT', 0)), action=int(d.get('action', 0)))
            elif kind == 'confirm':
                if d.get('accepted') != 'True':
                    continue
                R['confirms'].append(dict(seq=int(d['seq']), action=int(d['action']), intent=d.get('intent'), instance=d.get('instance'),
                                          reqT=float(d['clientReqT']), hostT=float(d['hostT']), cast=float(d['cast'].rstrip('s')),
                                          mult=R['mult']))
            elif kind == 'cast-started':
                R['started'][p[2]] = float(d['hostT'])
            elif kind == 'damage':
                R['damage'][p[2]].append(dict(hostT=float(d['hostT']), target=d.get('target'), amount=int(d.get('amount', 0)), action=int(d.get('action', 0))))
            elif kind == 'cast-completed':
                R['completed'][p[2]] = float(d['hostT'])
            elif kind == 'utility-used':
                R['utility'][p[2]] = float(d['hostT'])
    return R


def parse_front(path):
    F = dict(req=[], eff_player=defaultdict(list), hp=defaultdict(list), eff_enemy=[], ac=defaultdict(list), spawn=[], dots=[], deaths=[])
    send = re.compile(r'SEND (\w+)\(op (\d+), (\d+) B(?:, src=(0x[0-9a-f]+))?\)')
    with open(path, encoding='utf-8', errors='replace') as fh:
        for line in fh:
            m = TS.match(line)
            if not m:
                continue
            t = float(m.group(1))
            if ' SEND ' in line:
                s = send.search(line)
                if not s:
                    continue
                name, src = s.group(1), s.group(4)
                if name == 'UpdateHpMpTp':
                    F['hp'][src or 'player'].append(t)
                elif name == 'Effect' and src and src.startswith('0x4'):
                    hx = line.split('hex=')[-1].strip()
                    tgt = int.from_bytes(bytes.fromhex(hx[144:152]), 'little') if len(hx) >= 152 else None
                    act = int.from_bytes(bytes.fromhex(hx[160:168]), 'little') if len(hx) >= 168 else None
                    F['eff_enemy'].append((t, src, tgt, act))
                elif name == 'ActorControl' and src:
                    F['ac'][src].append(t)
                continue
            if 'E3 ACTIONREQ op=473' in line:
                d = ast.literal_eval(line.split('op=473 ', 1)[1].strip())   # the front logs a python dict literal
                F['req'].append(dict(t=t, action=d['action'], seq=d['seq'], target=d['target']))
            elif 'E3 EFFECT player action' in line:
                m2 = re.search(r'action (\d+) -> (0x[0-9a-f]+) amount (\d+) seq (\d+)', line)
                if m2:
                    F['eff_player'][int(m2.group(4))].append(dict(t=t, action=int(m2.group(1)), target=m2.group(2), amount=int(m2.group(3))))
            elif 'E3 SPAWN enemy' in line:
                m2 = re.search(r'SPAWN enemy (\S+) .* id (0x[0-9a-f]+)', line)
                if m2:
                    F['spawn'].append((t, m2.group(1), m2.group(2)))
            elif ' tick ' in line and ('DOT tick' in line or 'HOT tick' in line):
                m2 = re.search(r'-> (0x[0-9a-f]+) amount (\d+)', line)
                F['dots'].append((t, m2.group(1) if m2 else None))
            elif 'E3 DEATH m' in line:
                F['deaths'].append(t)
    return F


def nearest(ts, t, lo=-0.3, hi=0.3):
    best = None
    for x in ts:
        dx = x - t
        if lo <= dx <= hi and (best is None or abs(dx) < abs(best)):
            best = dx
    return best


def stats(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return dict(n=0)
    q = lambda f: xs[min(len(xs) - 1, int(f * (len(xs) - 1) + 0.5))]
    return dict(n=len(xs), min=round(xs[0], 3), p10=round(q(.1), 3), median=round(q(.5), 3), p90=round(q(.9), 3), max=round(xs[-1], 3))


def audit(prefix, logs, sheet):
    rl = [] if os.path.exists(os.path.join(logs, prefix + '-rules.log')) else sorted(glob.glob(os.path.join(logs, prefix + '-*-rules.log')))
    so = sorted(glob.glob(os.path.join(logs, prefix + '-*-stdout.log')))
    if not rl and os.path.exists(os.path.join(logs, prefix + '-rules.log')):     # Play-Original owner sessions: play-<stamp>-front.log
        rl = [os.path.join(logs, prefix + '-rules.log')]; so = [os.path.join(logs, prefix + ('-stdout.log' if os.path.exists(os.path.join(logs, prefix + '-stdout.log')) else '-front.log'))]
    if not rl or not so:
        return None
    R = parse_rules(rl[-1]); F = parse_front(so[-1])
    rid2aid = {}
    for _, rid, aid in F['spawn']:
        rid2aid[rid] = aid
    rows, viol = [], []
    prev_gcd = None; prev_any = None; last_ogcd = {}
    for c in R['confirms']:
        it = R['intents'].get(c['intent'], {})
        sh = sheet.get(c['action'], {})
        gcd = it.get('gcd', sh.get('recast') == 2.5)
        mult = c['mult'] or 1.0
        client_cast = sh.get('cast', 0.0) * mult
        state_mod = sh and c['cast'] < sh.get('cast', 0.0) - 0.01 and (c['cast'] == 0 or abs(c['cast'] - 0.5 * sh.get('cast', 0.0)) < 0.02)
        if state_mod:
            # AF3 Blizzard / UI3 Fire III half cast, Firestarter / Swiftcast instant: the client applies the same state from its gauge
            # and statuses (INFERRED: no client cast-end line in the logs); estimate = rules (state-modified) cast x speed
            client_cast = c['cast'] * mult
        client_end = c['reqT'] + client_cast
        effs = F['eff_player'].get(c['seq'], [])
        eff_t = min((e['t'] for e in effs), default=None)
        dmg = R['damage'].get(c['instance'], [])
        hp_dt = []
        for e in effs:
            if e['amount'] <= 0:
                continue
            hp_dt.append(nearest(F['hp'].get(e['target'], []), e['t']))
        row = dict(run=prefix, seq=c['seq'], action=c['action'], name=sh.get('name'), gcd=gcd, state_mod=bool(state_mod), reqT=c['reqT'], rules_cast=c['cast'],
                   sheet_cast=sh.get('cast'), client_cast_est=round(client_cast, 3), mult=mult,
                   start_lag=round(c['hostT'] - c['reqT'], 3),
                   dmg_minus_rulesstart=round(dmg[0]['hostT'] - R['started'].get(c['instance'], c['hostT']), 3) if dmg else None,
                   effect_minus_client_castend=round(eff_t - client_end, 3) if eff_t else None,
                   effect_minus_req=round(eff_t - c['reqT'], 3) if eff_t else None,
                   hp_minus_effect=[None if x is None else round(x, 3) for x in hp_dt])
        rows.append(row)
        # violations
        if sh and c['cast'] + 1e-6 < client_cast - 0.02:
            viol.append(dict(kind='rules cast shorter than client cast', **row))
        if eff_t and eff_t < client_end - 0.02 and sh.get('cast', 0) > 0:
            viol.append(dict(kind='effect before estimated client cast end', **row))
        if any(x is not None and x <= 0.1 for x in hp_dt):
            viol.append(dict(kind='target HP update sent at/before the Effect (no hit delay)', **row))
        if prev_any is not None:
            pa = prev_any
            if c['reqT'] < pa['end'] - 0.02:
                viol.append(dict(kind='request before previous cast end', gap=round(c['reqT'] - pa['end'], 3), prev=pa['action'], **row))
            if pa['instant'] and c['reqT'] - pa['reqT'] < 0.6 - 0.02:
                viol.append(dict(kind='request inside 0.6 s animation lock', gap=round(c['reqT'] - pa['reqT'], 3), prev=pa['action'], **row))
        if gcd:
            if prev_gcd is not None:
                need = max(prev_gcd['recast'], prev_gcd['cast'])
                row['gcd_gap'] = round(c['reqT'] - prev_gcd['reqT'], 3); row['gcd_need'] = round(need, 3)
                if row['gcd_gap'] < need - 0.02:
                    viol.append(dict(kind='GCD before recast end', **row))
            prev_gcd = dict(reqT=c['reqT'], recast=sh.get('recast', 2.5) * mult, cast=client_cast)
        else:
            rc = sh.get('recast', 0.0)
            if c['action'] in last_ogcd and rc > 0 and (sh.get('charges') or 0) <= 1:
                gap = c['reqT'] - last_ogcd[c['action']]
                row['ogcd_gap'] = round(gap, 3); row['ogcd_need'] = rc
                if gap < rc - 0.05:
                    viol.append(dict(kind='oGCD before its recast end', **row))
            last_ogcd[c['action']] = c['reqT']
        prev_any = dict(reqT=c['reqT'], end=client_end, instant=client_cast == 0, action=c['action'])
    # client requests that were not confirmed (should be 0)
    conf_seqs = {c['seq'] for c in R['confirms']}
    # monster hits on the player: player HP update vs enemy Effect
    mon = []
    for t, src, tgt, act in F['eff_enemy']:
        if tgt == 0x10000002 or (tgt is not None and tgt >> 28 == 1):
            mon.append(nearest(F['hp'].get('player', []), t))
    dots = [nearest(F['hp'].get(a, []), t) for t, a in F['dots'] if a]
    # unsolicited enemy HP sends: UpdateHpMpTp to an enemy with no player Effect / DoT / enemy Effect within 0.3 s
    eff_times = defaultdict(list)
    for s, es in F['eff_player'].items():
        for e in es:
            eff_times[e['target']].append(e['t'])
    for t, a in F['dots']:
        if a:
            eff_times[a].append(t)
    orphan = 0; total = 0
    for aid, ts in F['hp'].items():
        if aid == 'player' or not aid.startswith('0x4'):
            continue
        for t in ts:
            total += 1
            if nearest(eff_times.get(aid, []), t, -0.3, 0.3) is None:
                orphan += 1
    return dict(run=prefix, rules=os.path.basename(rl[-1]), front=os.path.basename(so[-1]), mult=R['mults'][-1] if R['mults'] else None,
                rows=rows, violations=viol, client_requests=len(F['req']), confirms=len(R['confirms']),
                monster_hit_player_hp_minus_effect=stats(mon), monster_hits=len(mon),
                dot_hp_minus_flytext=stats(dots), dot_ticks=len(dots),
                enemy_hp_sends=total, enemy_hp_sends_without_effect=orphan, monster_deaths=len(F['deaths']))


def main():
    logs, out = sys.argv[1], sys.argv[2]
    sheet = load_sheet()
    res = [r for r in (audit(p, logs, sheet) for p in sys.argv[3:]) if r]
    allrows = [x for r in res for x in r['rows']]
    summary = dict(
        runs=[r['run'] for r in res], casts=len(allrows),
        gcd_casts=sum(1 for x in allrows if x['gcd']), ogcd_casts=sum(1 for x in allrows if not x['gcd']),
        hardcasts=sum(1 for x in allrows if (x['sheet_cast'] or 0) > 0),
        hp_minus_effect=stats([y for x in allrows for y in x['hp_minus_effect']]),
        effect_minus_client_castend_hardcast=stats([x['effect_minus_client_castend'] for x in allrows if (x['sheet_cast'] or 0) > 0]),
        effect_minus_req_instant=stats([x['effect_minus_req'] for x in allrows if (x['sheet_cast'] or 0) == 0]),
        rules_cast_minus_client_cast=stats([x['rules_cast'] - x['client_cast_est'] for x in allrows if (x['sheet_cast'] or 0) > 0]),
        dmg_minus_rulesstart_minus_rulescast=stats([x['dmg_minus_rulesstart'] - x['rules_cast'] for x in allrows if x['dmg_minus_rulesstart'] is not None]),
        start_lag=stats([x['start_lag'] for x in allrows]),
        gcd_gap_minus_need=stats([x['gcd_gap'] - x['gcd_need'] for x in allrows if 'gcd_gap' in x]),
        ogcd_gap_minus_recast=stats([x['ogcd_gap'] - x['ogcd_need'] for x in allrows if 'ogcd_gap' in x]),
        violations=defaultdict(int))
    for r in res:
        for v in r['violations']:
            summary['violations'][v['kind']] += 1
    with open(out, 'w', encoding='utf-8') as fh:
        json.dump(dict(summary=summary, runs=res), fh, ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    for r in res:
        print(r['run'], 'mult', r['mult'], 'casts', len(r['rows']), 'reqs', r['client_requests'], 'viol', len(r['violations']),
              'monHits', r['monster_hits'], r['monster_hit_player_hp_minus_effect'], 'dots', r['dot_ticks'], r['dot_hp_minus_flytext'],
              'enemyHP', r['enemy_hp_sends'], 'noEffect', r['enemy_hp_sends_without_effect'], 'deaths', r['monster_deaths'])


if __name__ == '__main__':
    main()
