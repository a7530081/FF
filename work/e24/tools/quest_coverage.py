"""E24 coverage (owner direction 2026-12-08: whole 2.0 MSQ + class/job quests Lv1-50 on the original route). For every quest in
data/original-client/quests/msq-arr.json and class-*.json (Lv <= 50): the step types it needs and its state on the original route, read from
the E24 general builder (work/e24/quest-tools/build_playable_general.py, gates IC-QGEN-1) and the merged list (merge_install.py):
  offered            in playable.json and every capability served by the front (event_flow.SUPPORTED_CAPABILITIES); hand-over needs
                     OF_QUEST_ALLOW_HANDOVER=1. Membership label only: no quest here was played through in the client by this batch.
  listed-held:<cap>  in playable.json; the front keeps it off the offer list until <cap> is served
  blocked            a builder gate fails; the reasons are the builder's (scene map, placement, kill binding, instance, ...)
The duty table lists every duty (instance-entry) and quest battle the quests reference, with the state of its combat world.
Writes work/e24/quest-coverage.tsv, work/e24/quest-coverage-duties.tsv, work/e24/quest-coverage-summary.json and prints a summary."""
import json, glob, os, re, collections
ROOT = 'D:/Download/remake'
Q = ROOT + '/data/original-client/quests/'
QT = ROOT + '/work/e24/quest-tools/out/'
SERVED = {'guild-join', 'scene-zone-move', 'hand-over'}
DUTY_WORLD = {4: 'rules-side combat world E24 (duty-instance-map-v1; no doors/gimmicks, no boss timelines); quest step credit for instance-entry not wired'}
merged_path = QT + 'playable-merged.json'
listed = {q['questId']: q for q in json.load(open(merged_path, encoding='utf-8'))['quests']}
_bl = json.load(open(QT + 'playable-blocked.json', encoding='utf-8'))['blocked']
blocked = {b['questId']: b['reasons'] for b in _bl}
blocked_caps = {b['questId']: b.get('capabilities', []) for b in _bl}
records = json.load(open(ROOT + '/work/quest-data/cache/records.json', encoding='utf-8'))
qb_index = {b['questBattleId']: b for b in json.load(open(ROOT + '/data/original-client/quest-battles/index.json', encoding='utf-8'))['battles']}


def short(reason):
    r = reason
    for pat, lab in [(r'no scene mapping', 'scene-map: unmapped step'), (r'order-dp', 'scene-map: order-dp only'), (r'kill target BNpcBase', 'kill: BNpcBase without BNpcName'),
                     (r'no spawn dataset', 'kill: no spawn group'), (r'kill counter var|has no UI8 counter', 'kill: counter not UI8'), (r'^instance entry', 'instance-entry'),
                     (r"need systems not available", 'step type not handled'), (r'not placed|not in the placement|no placement|placed in territory', 'npc placement'),
                     (r'quest battle \d+: entry only', 'quest-battle entry order-dp'), (r'quest battle \d+: no entry', 'quest-battle entry missing'),
                     (r'grand company', 'grand company'), (r'level \d+ >', 'level > 50'), (r'no EObj target', 'eobj target missing'), (r'no scene map', 'no scene map')]:
        if re.search(pat, r):
            return lab
    return r[:40]


# the front's own offer gate, live-batch mode (OF_SCENES_NEW=1, hand-over on): work/e24/tools/front_offer_check.py on the same list
front = {}
if os.path.exists(ROOT + '/work/e24/front-offer.tsv'):
    for ln in open(ROOT + '/work/e24/front-offer.tsv', encoding='utf-8').read().splitlines()[1:]:
        c = ln.split('	')
        front[int(c[0])] = (c[1], c[2], c[3], c[4])
rows, duties = [], collections.OrderedDict()
files = [('msq', Q + 'msq-arr.json')] + [('class:' + os.path.basename(f)[6:-5], f) for f in sorted(glob.glob(Q + 'class-*.json'))]
seen = set()
for group, f in files:
    for q in json.load(open(f, encoding='utf-8'))['quests']:
        qid = q['questId']
        if qid in seen or (group != 'msq' and q.get('level', 0) > 50):
            continue
        seen.add(qid)
        types = [s.get('type') for s in q.get('steps', [])]
        for i in q.get('instances', []):
            duties.setdefault(('duty', i.get('cfcId')), {'name': i.get('name'), 'type': i.get('contentType'), 'level': i.get('levelRequired'), 'quests': []})['quests'].append(qid)
        for b in q.get('questBattles', []):
            bid = b.get('questBattleId') or b.get('id')
            ix = qb_index.get(bid) or {}
            duties.setdefault(('qb', bid), {'name': b.get('name') or ix.get('name') or b.get('territoryName') or '', 'type': 'quest battle', 'level': q.get('level'),
                                            'entry': (ix.get('entry') or {}).get('confidence'), 'quests': []})['quests'].append(qid)
        if qid in listed:
            caps = set(listed[qid].get('capabilities') or [])
            held = sorted(caps - SERVED)
            status = 'listed-held:' + '+'.join(held) if held else 'offered' + (' (OF_QUEST_ALLOW_HANDOVER=1)' if 'hand-over' in caps else '')
            why = ''
            fo = front.get(qid)
            if fo is not None and status.startswith('offered') and fo[0] != 'True':   # the front's own gate (front_offer_check.py) disagrees
                status, why = 'listed-held:front-gate', fo[1]
        elif qid in blocked:
            status = 'blocked'
            why = '; '.join(sorted(set(short(r) for r in blocked[qid])))
        elif str(qid) in records and not records[str(qid)]['completeness'].get('stepsTyped'):
            status, why = 'blocked', 'steps not typed'
        else:
            status, why = 'blocked', 'not in records'
        rows.append((group, qid, q['name'], q.get('level'), ','.join(types), status, why))
# reachable: offered, and its previous quests (Quest sheet, join all/any; aliases count) are themselves reachable. Starting from a new
# character with nothing completed; a quest whose chain passes through a blocked or held quest is not reachable without a test grant.
merged_doc = json.load(open(merged_path, encoding='utf-8'))
aliases = {int(k): set(v) for k, v in merged_doc.get('aliases', {}).items()}
status_of = {r[1]: r[5] for r in rows}
memo = {}


def reachable(qid, depth=0):
    if qid in memo:
        return memo[qid]
    q = listed.get(qid)
    if q is None or not status_of.get(qid, 'offered' if q else '').startswith('offered') or depth > 400:
        memo[qid] = False
        return False
    memo[qid] = False
    prev = q['requirements']['previous']
    ok = [any(reachable(c, depth + 1) for c in {p} | aliases.get(p, set())) for p in prev]
    memo[qid] = (not prev) or (any(ok) if q['requirements']['previousJoin'] == 'any' else all(ok))
    return memo[qid]


rows = [r + (('yes' if reachable(r[1]) else 'no'),) for r in rows]
# second view: the Lv1 MSQ opening quests (city welcome + 冒險者入門, held by cutscene / attune and the opening areas 181-183) counted as
# done, as for an existing character past the opening (the owner's characters; the E14+ test grants do the same)
GRANTED = {r[1] for r in rows if r[0] == 'msq' and r[3] == 1}
memo.clear()
_orig = reachable


def reachable2(qid, depth=0):
    if qid in GRANTED:
        return True
    if qid in memo:
        return memo[qid]
    q = listed.get(qid)
    if q is None or not status_of.get(qid, '').startswith('offered') or depth > 400:
        memo[qid] = False
        return False
    memo[qid] = False
    prev = q['requirements']['previous']
    ok = [any(reachable2(c, depth + 1) for c in {p} | aliases.get(p, set())) for p in prev]
    memo[qid] = (not prev) or (any(ok) if q['requirements']['previousJoin'] == 'any' else all(ok))
    return memo[qid]


rows = [r + (('granted' if r[1] in GRANTED else 'yes' if reachable2(r[1]) else 'no'),) for r in rows]
with open(ROOT + '/work/e24/quest-coverage.tsv', 'w', encoding='utf-8') as o:
    o.write('group\tquest\tname\tlevel\tstepTypes\tstatus\tblockedBy\treachableFromNewCharacter\treachableAfterOpeningGrant\tcapabilitiesNeeded\n')
    rows = [r + ('+'.join(sorted((listed[r[1]].get('capabilities') or []) if r[1] in listed else blocked_caps.get(r[1], []))),) for r in rows]
    for r in sorted(rows, key=lambda r: (r[0], r[3] or 0, r[1])):
        o.write('\t'.join(map(str, r)) + '\n')
with open(ROOT + '/work/e24/quest-coverage-duties.tsv', 'w', encoding='utf-8') as o:
    o.write('kind\tid\tname\ttype\tlevel\tentryConfidence\tstatus\tquests\n')
    for (kind, i), v in duties.items():
        st = DUTY_WORLD.get(i, 'not built') if kind == 'duty' else 'not built (QB director 0x8006 + QB rules on the original route)'
        o.write('\t'.join(map(str, [kind, i, v['name'], v['type'], v['level'], v.get('entry', ''), st, ','.join(map(str, v['quests']))])) + '\n')
summary = {}
for part in ('msq', 'class'):
    rs = [r for r in rows if (r[0] == 'msq') == (part == 'msq')]
    summary[part] = dict(total=len(rs), status=collections.Counter(r[5].split(' ')[0] for r in rs),
                         blockers=collections.Counter(b for r in rs if r[5] == 'blocked' for b in r[6].split('; ')).most_common(),
                         reachable=sum(1 for r in rs if r[7] == 'yes'), highestReachableLevel=max([r[3] for r in rs if r[7] == 'yes'] or [0]),
                         reachableAfterOpening=sum(1 for r in rs if r[8] == 'yes'), highestReachableAfterOpening=max([r[3] for r in rs if r[8] == 'yes'] or [0]))
summary['duties'] = sum(1 for k in duties if k[0] == 'duty')
summary['questBattles'] = sum(1 for k in duties if k[0] == 'qb')
json.dump(summary, open(ROOT + '/work/e24/quest-coverage-summary.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(summary, ensure_ascii=False, indent=1))
