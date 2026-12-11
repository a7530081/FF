# Read-only log miner for the coverage audit (work/lane-audit). Reads work/original-client-run/logs/*.log, writes work/lane-audit/log_mine.json.
# Client IPC lines are de-duplicated by (timestamp, conn, ipc#, op) because lobby-b-*.log and *-stdout.log carry the same front output.
# "Handled now" is decided against the CURRENT code (parsed statically from zone_c.py / travel_flow.py / event_packets.py at run time).
import re, glob, json, os, collections, struct

ROOT = r'D:/Download/remake/work/original-client-run/'
LOGS = ROOT + 'logs/'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'log_mine.json')

# ---- current handler sets (static parse, no import of the front)
zc = open(ROOT + 'zone_c.py', encoding='utf-8').read()
handled = set()
for m in re.finditer(r'CLIENT_HANDLED\s*\|?=\s*\{([^}]*)\}', zc):
    handled |= {int(x) for x in re.findall(r'\d+', m.group(1))}
replied = {int(x) for x in re.findall(r'\d+', re.search(r'CLIENT_REPLIED\s*=\s*\{([^}]*)\}', zc).group(1))}
ep = open(ROOT + 'event_packets.py', encoding='utf-8').read()
safety_net = {int(a) for a, k in re.findall(r"^\s+(\d+): \('([^']+)'", ep, re.M) if k != 'Talk' and int(a) < 1100}
flight_ops = {599, 220}     # flight_front.py C_DIVE / C_WORLD_INTERACTION, only with OF_DIVE=1
inv_op = 355               # bridge_front ip.OP_INVENTORY_MODIFY (InventoryModify, TW name)
CT_HANDLED = {201: 'FinishZoning (zone ready, ACS 200 + 614)', 202: 'TeleportQuery -> travel lane (ACS 203)', 204: 'TeleportCancel -> travel lane',
              101: 'Dismount -> travel lane', 608: 'BeginSwimming -> travel lane water', 609: 'EndSwimming -> travel lane water',
              616: 'StartFlying -> travel lane fly (OF_FLIGHT)'}
ACT_TYPE_NAME = {1: 'Action', 2: 'Item', 5: 'GeneralAction?', 8: 'MainCommand?', 10: 'CraftAction?', 11: 'Companion/Minion?', 13: 'Mount'}

ipc_re = re.compile(r'^(\d+\.\d+) \[z(\d+) (\w+|\?)\] IPC#(\d+) op=(\d+) len=(\d+)')
hex_re = re.compile(r'^(\d+\.\d+) \[z(\d+) (\w+|\?)\]   hex=([0-9a-f]*)')
files = sorted(glob.glob(LOGS + '*stdout.log')) + sorted(glob.glob(LOGS + 'lobby-b-*.log')) + sorted(glob.glob(LOGS + 'play-*-front.log')) \
    + [LOGS + f for f in ('zone_c-stdout.log', 'lobby_b-stdout.log', 'lobby_b2-stdout.log', 'lobby_b3-stdout.log') if os.path.exists(LOGS + f)]
files = list(dict.fromkeys(files))

def run_of(path):
    b = os.path.basename(path)
    m = re.match(r'lobby-b-\d+-(.+)\.log$', b)
    if m: return m.group(1)
    m = re.match(r'(.+?)-\d{9,}-(stdout|front)\.log$', b)
    if m: return m.group(1) if not b.startswith('play-') else 'play-' + b.split('-')[1]
    return b.replace('-stdout.log', '').replace('.log', '')

OWNER_RUNS = {'e14-t2': 'INFERRED owner input (docs E14 sec 5-7)', 'e14-t3': 'INFERRED owner input (docs E14 sec 6)'}
seen = set(); events = []
other = collections.defaultdict(collections.Counter)    # kind -> text -> count
other_runs = collections.defaultdict(lambda: collections.defaultdict(set))
for f in files:
    run = run_of(f); last = None
    with open(f, encoding='utf-8', errors='replace') as fh:
        for line in fh:
            m = ipc_re.match(line)
            if m:
                key = (m.group(1), m.group(2), m.group(4), m.group(5))
                if key in seen: last = None; continue
                seen.add(key)
                last = dict(run=run, conn=m.group(2), kind=m.group(3), t=float(m.group(1)), op=int(m.group(5)), ln=int(m.group(6)), hex='')
                events.append(last); continue
            m = hex_re.match(line)
            if m and last is not None and not last['hex'] and m.group(2) == last['conn']:
                last['hex'] = m.group(4); continue
            for kind, pat in (('UNHANDLED', r'UNHANDLED client op=(\d+) len=(\d+)'), ('unhandled-event', r'unhandled-event handler (0x[0-9a-f]+) kind (\S+)'),
                              ('RULES unhandled', r'RULES unhandled (\{"type": "[^"]+")'), ('inv-unhandled', r'unhandled InventoryModify kind (0x[0-9a-f]+)'),
                              ('rules-refused', r'refused[: ]+([A-Za-z\-]+[^,}\n]{0,40})'), ('travel-refused', r'TRAVEL result (\S+) accepted=False[^\n]{0,60}'),
                              ('unknown rules message', r'unknown rules message (\S+)'), ('HANDLER ERROR', r'HANDLER ERROR (\S+ \S+)')):
                mm = re.search(pat, line)
                if mm:
                    txt = ' '.join(mm.groups())
                    other[kind][txt] += 1; other_runs[kind][txt].add(run)

# ---- rules logs: refusals
for f in glob.glob(LOGS + '*-rules.log'):
    run = run_of(f.replace('-rules.log', '-stdout.log'))
    with open(f, encoding='utf-8', errors='replace') as fh:
        for line in fh:
            for kind, pat in (('rules-log refused', r'(?:refused|rejected?)\s+(\S+(?: \S+)?)'), ('rules-log unknown', r'(?i)(unknown \S+ \S+)')):
                mm = re.search(pat, line)
                if mm:
                    other[kind][mm.group(1)[:60]] += 1; other_runs[kind][mm.group(1)[:60]].add(run)

def status(op):
    if op in handled: return 'handled'
    if op in replied: return 'replied (--client-replies on, Play-Original default)'
    if op in safety_net: return 'event safety net (start+finish only)'
    if op == inv_op: return 'handled (inventory lane)'
    if op in flight_ops: return 'handled only with OF_DIVE=1'
    return 'NOT HANDLED'

ops = collections.Counter(e['op'] for e in events)
runs = collections.defaultdict(set); lens = collections.defaultdict(collections.Counter); samples = collections.defaultdict(list)
for e in events:
    runs[e['op']].add(e['run']); lens[e['op']][e['ln']] += 1
    if len(samples[e['op']]) < 4 and e['hex'] and e['hex'][:64] not in [s[:64] for s in samples[e['op']]]:
        samples[e['op']].append(e['hex'][:96])
op_rows = [dict(op=o, count=n, runs=len(runs[o]), run_list=sorted(runs[o])[:12], owner_runs=sorted(r for r in runs[o] if r in OWNER_RUNS or r.startswith('play-')),
                lens=dict(lens[o]), status_now=status(o), samples=samples[o]) for o, n in ops.most_common()]

# ---- ClientTrigger sub-commands
ct = collections.Counter(); ct_runs = collections.defaultdict(set); ct_samples = collections.defaultdict(list)
for e in events:
    if e['op'] == 119 and len(e['hex']) >= 8:
        p = bytes.fromhex(e['hex'])
        c = struct.unpack_from('<H', p, 0)[0]
        ct[c] += 1; ct_runs[c].add(e['run'])
        if len(ct_samples[c]) < 3 and e['hex'][:48] not in ct_samples[c]:
            ct_samples[c].append(e['hex'][:48])
ct_rows = [dict(ct=c, hex=hex(c), count=n, runs=len(ct_runs[c]), owner_runs=sorted(r for r in ct_runs[c] if r in OWNER_RUNS or r.startswith('play-')),
                handled_now=CT_HANDLED.get(c, 'NOT HANDLED'), samples=ct_samples[c]) for c, n in ct.most_common()]

# ---- action requests by (type, id)
act = collections.Counter(); act_runs = collections.defaultdict(set)
for e in events:
    if e['op'] in (473, 117, 115) and e['hex']:
        p = bytes.fromhex(e['hex'])
        try:
            if e['op'] in (473, 117):
                typ = p[1]; aid = struct.unpack_from('<I', p, 4)[0]
            else:
                aid = struct.unpack_from('<I', p, 0)[0]; typ = p[5]
        except struct.error:
            continue
        k = (e['op'], typ, aid); act[k] += 1; act_runs[k].add(e['run'])
act_rows = [dict(op=k[0], type=k[1], type_name=ACT_TYPE_NAME.get(k[1], '?'), id=k[2], count=n, runs=len(act_runs[k]),
                 owner_runs=sorted(r for r in act_runs[k] if r in OWNER_RUNS or r.startswith('play-'))) for k, n in act.most_common()]

# ---- event starts (766 etc.) by handler, inventory 355 kinds
evh = collections.Counter(); evh_runs = collections.defaultdict(set)
for e in events:
    if e['op'] in (766, 994, 246) and len(e['hex']) >= 24:
        p = bytes.fromhex(e['hex']); h = struct.unpack_from('<I', p, 8)[0]
        evh[(e['op'], hex(h))] += 1; evh_runs[(e['op'], hex(h))].add(e['run'])
inv = collections.Counter(); inv_runs = collections.defaultdict(set)
for e in events:
    if e['op'] == 355 and len(e['hex']) >= 10:
        p = bytes.fromhex(e['hex']); k = p[4] if len(p) > 4 else -1
        inv[hex(k)] += 1; inv_runs[hex(k)].add(e['run'])

res = dict(
    files=len(files), events=len(events), runs=sorted({e['run'] for e in events}), owner_runs=OWNER_RUNS,
    handled_sets=dict(CLIENT_HANDLED=sorted(handled), CLIENT_REPLIED=sorted(replied), event_safety_net=sorted(safety_net), flight=sorted(flight_ops)),
    ops=op_rows, client_trigger=ct_rows, actions=act_rows,
    event_handlers=[dict(op=k[0], handler=k[1], count=n, runs=sorted(evh_runs[k])) for k, n in evh.most_common()],
    inventory_kinds=[dict(kind=k, count=n, runs=sorted(inv_runs[k])) for k, n in inv.most_common()],
    log_lines={k: [dict(text=t, count=n, runs=sorted(other_runs[k][t])[:10]) for t, n in v.most_common(40)] for k, v in other.items()},
)
json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('files', len(files), 'events', len(events), 'runs', len(res['runs']))
for r in op_rows: print('op', r['op'], r['count'], 'runs', r['runs'], r['lens'], r['status_now'], 'owner' if r['owner_runs'] else '')
print('-- CT'); [print(r['ct'], r['hex'], r['count'], r['runs'], r['handled_now'], r['owner_runs'], r['samples'][:1]) for r in ct_rows]
print('-- actions'); [print(r) for r in act_rows[:60]]
print('-- events', res['event_handlers'][:20]); print('-- inv', res['inventory_kinds'])
for k, v in res['log_lines'].items():
    print('--', k); [print('  ', x['count'], x['text'], x['runs'][:5]) for x in v[:15]]
