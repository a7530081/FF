"""E25-C copy of work/e25b/tools/quest_coverage_arr.py: inputs / outputs by environment (E25C_PLAYABLE, E25C_GEN = generator out dir with
playable-blocked.json and data-ready.json, E25C_COV_OUT = json, E25C_COV_MD = markdown); adds status data-ready:<caps> (R0) and sole-blocker counts.

E25-B G1: 2.0 quest coverage (owner priority: whole 2.0 MSQ + Lv1-50 class/job quests). Re-runnable; reads only project data.
For every quest of data/original-client/quests/msq-arr.json and class-*.json (class quests Lv <= 50):
  requires        step types in order + the systems each needs (talk, eobj, enter-area, wait, kill counts, hand-over, emote, quest battle ids,
                  duty cfc ids, cutscenes, reward choice, zone-change scene, level / class / previous-quest prerequisites)
  data            generator gates (work/e24/quest-tools/out/playable-blocked.json = build_playable_general.py IC-QGEN-1): data completeness
  three separate verdicts (never merged):
    rulesSupported  every step type has a rules-side handler (src/Reimagined.Runs/ClientQuests.cs QuestRules, E25-B)
    frontServed     in playable.json and every capability in event_flow.py SUPPORTED_CAPABILITIES (the front offers it)
    liveVerified    a recorded client run (docs/original-client-play.md); only the entries in LIVE below
  status          playable = listed + frontServed (+ rules) ; listed-held:<cap> ; blocked:<first reasons>
Also: the duties / trials / quest battles the quests require, and the scene-number measurement list for order-dp quests.
Writes data/original-client/quests/coverage-arr.json and evidence/quests/coverage-arr.md."""
import json, glob, os, re, collections
ENV = os.environ.get
ROOT = 'D:/Download/remake'
Q = ROOT + '/data/original-client/quests/'
RULE_TYPES = {'accept', 'talk', 'kill', 'deliver-item', 'report', 'interact-eobj', 'wait-at-location', 'investigate', 'enter-area', 'use-action-at-location',
              'use-emote', 'quest-battle', 'instance-entry', 'attune-aetheryte', 'guild-join-dialogue', 'accept-and-complete'}
LIVE = {65881: 'E13 e13-n2/e13-q3: accept, kill counters, turn-in and reward screen-confirmed with TESTAID questop (not by NPC dialogue)',
        65719: 'E20/E21 guild join dialogue in the client (owner run; see original-client-play.md E20/E21)'}
src = open(ROOT + '/work/original-client-run/event_flow.py', encoding='utf-8').read()
SERVED = set(re.findall(r"'([a-z-]+)'", re.search(r'SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', src).group(1)))
PLAYABLE_PATH = ENV('E25C_PLAYABLE') or Q + 'playable.json'
GEN = ENV('E25C_GEN') or ROOT + '/work/e25c/out/gen'
playable = {q['questId']: q for q in json.load(open(PLAYABLE_PATH, encoding='utf-8'))['quests']}
ready = {q['questId']: q for q in (json.load(open(GEN + '/data-ready.json', encoding='utf-8'))['quests'] if os.path.exists(GEN + '/data-ready.json') else [])}
bl_path = GEN + '/playable-blocked.json'
blocked = {b['questId']: b for b in json.load(open(bl_path, encoding='utf-8'))['blocked']}
records = json.load(open(ROOT + '/work/quest-data/cache/records.json', encoding='utf-8'))
qb_index = {b['questBattleId']: b for b in json.load(open(ROOT + '/data/original-client/quest-battles/index.json', encoding='utf-8'))['battles']}


def short(r):
    for pat, lab in [(r'event enemies \+ talk target', 'kill: event enemies + talk (K2, OPEN)'), (r'event enemies \(K1\)', 'kill: event enemies without counter'),
                     (r'has no Level row', 'kill: event enemy without Level row'), (r'no scene mapping', 'scene-map: unmapped step'), (r'order-dp', 'scene-map: order-dp only'), (r'kill target BNpcBase', 'kill: BNpcBase without BNpcName'),
                     (r'no spawn dataset', 'kill: no spawn group'), (r'kill counter var|has no UI8 counter', 'kill: counter not UI8'), (r'^instance entry', 'instance-entry'),
                     (r'need systems not available', 'step type not handled'), (r'not placed|not in the placement|no placement|placed in territory', 'npc placement'),
                     (r'quest battle \d+: entry only', 'quest-battle entry order-dp'), (r'quest battle \d+: no entry', 'quest-battle entry missing'),
                     (r'grand company', 'grand company'), (r'no EObj target', 'eobj target missing')]:
        if re.search(pat, r):
            return lab
    return r[:50]


rows, duties, measure = [], collections.OrderedDict(), []
files = [('msq', Q + 'msq-arr.json')] + [('class:' + os.path.basename(f)[6:-5], f) for f in sorted(glob.glob(Q + 'class-*.json'))]
seen = set()
for group, f in files:
    for q in json.load(open(f, encoding='utf-8'))['quests']:
        qid = q['questId']
        if qid in seen or (group != 'msq' and (q.get('level') or 0) > 50):
            continue
        seen.add(qid)
        steps = q.get('steps', [])
        types = [s.get('type') for s in steps]
        kills = [dict(bnpcNameId=k.get('bnpcNameId'), name=k.get('bnpcName'), qty=k.get('toDoQty')) for s in steps for k in (s.get('kill') or [])]
        qbs = sorted({s['questBattleId'] for s in steps if s.get('questBattleId')} | {b['questBattleId'] for b in qb_index.values() if b['questId'] == qid})
        cfcs = [i.get('cfcId') for i in q.get('instances', [])]
        for i in q.get('instances', []):
            duties.setdefault(('duty', i.get('cfcId')), dict(name=i.get('name'), type=i.get('contentType'), level=i.get('levelRequired'), quests=[]))['quests'].append(qid)
        for b in qbs:
            ix = qb_index.get(b) or {}
            duties.setdefault(('quest-battle', b), dict(name=ix.get('quest') or '', type='quest battle', level=ix.get('level'), entry=(ix.get('entry') or {}).get('confidence'),
                                                        quests=[]))['quests'].append(qid)
        req = q.get('requirements') or {}
        rew = q.get('rewards') or {}
        need = dict(
            talk=types.count('talk'), eobjInteract=types.count('interact-eobj') + types.count('investigate'), enterArea=types.count('enter-area'),
            waitAtLocation=types.count('wait-at-location'), kills=kills, handOver=types.count('deliver-item'), emote=types.count('use-emote'),
            useActionAtLocation=types.count('use-action-at-location'), questBattles=qbs, duties=cfcs, cutscenes=len(q.get('cutscenes') or []),
            attune=types.count('attune-aetheryte'), guildJoin=types.count('guild-join-dialogue'), rewardChoice=len(rew.get('optionalItems') or []) > 0,
            zoneChangeScene='scene-zone-move' in ((playable.get(qid) or {}).get('capabilities') or []),
            level=q.get('level'), classCategory=(req.get('classJobCategory') or {}).get('name'),
            previous=[p.get('id') for p in (req.get('previousQuests') or []) if p], previousJoin=req.get('previousQuestJoin'))
        rules_ok = all(t in RULE_TYPES for t in types) and bool(types)
        caps = (playable.get(qid) or {}).get('capabilities') or (blocked.get(qid) or {}).get('capabilities') or []
        listed = qid in playable
        front = listed and set(caps) <= SERVED
        if listed:
            held = sorted(set(caps) - SERVED)
            status = 'playable' if front and rules_ok else ('listed-held:' + '+'.join(held) if held else 'listed-held:rules')
            why = []
        elif qid in ready:
            why = []
            status = 'data-ready:' + '+'.join(ready[qid]['waitsForFront'])
            caps = ready[qid]['waitsForFront']
        else:
            reasons = (blocked.get(qid) or {}).get('reasons')
            if reasons is None:
                reasons = ['steps not typed'] if str(qid) in records and not records[str(qid)]['completeness'].get('stepsTyped') else ['not in generator records']
            why = sorted(set(short(r) for r in reasons))
            status = 'blocked'
        # scene-number measurement list (order-dp interactions of a blocked or held quest)
        sp = Q + 'scenes/%d.json' % qid
        if status != 'playable' and os.path.exists(sp):
            for m in json.load(open(sp, encoding='utf-8')).get('interactions', []):
                if m.get('confidence') == 'order-dp':
                    measure.append(dict(questId=qid, name=q['name'], seq=m.get('sequence'), actorId=(m.get('actor') or {}).get('id'),
                                        actorName=(m.get('actor') or {}).get('name'), trigger=m.get('trigger'), candidateHeadScene=m.get('headScene')))
        # per-step data a rule needs (listed quests only: the rules load playable.json): a handler alone is not enough
        gaps = []
        for st in (playable.get(qid) or {}).get('steps', []):
            t = st['type']
            if t in ('interact-eobj', 'investigate', 'wait-at-location', 'enter-area', 'use-action-at-location') and not st.get('targetEobj'): gaps.append('%d %s: no targetEobj' % (st['seq'], t))
            if t == 'use-action-at-location' and not st.get('actionIds'): gaps.append('%d: no actionIds' % st['seq'])
            if t == 'use-emote' and not st.get('emoteIds'): gaps.append('%d: no emoteIds' % st['seq'])
            if t in ('talk', 'deliver-item', 'report', 'use-emote', 'attune-aetheryte') and not st.get('targetEnpc'): gaps.append('%d %s: no targetEnpc' % (st['seq'], t))
            if t == 'kill' and not st.get('kills'): gaps.append('%d kill: no targets' % st['seq'])
        rows.append(dict(group=group, questId=qid, name=q['name'], level=q.get('level'), stepTypes=types, requires=need, capabilities=sorted(caps),
                         rulesSupported=rules_ok, stepDataGaps=gaps if qid in playable else None, frontServed=front, liveVerified=LIVE.get(qid), status=status, blockedBy=why))
# reachability (new character; and with the Lv1 MSQ opening granted), over the playable verdict
byid = {r['questId']: r for r in rows}
aliases = {int(k): set(v) for k, v in json.load(open(Q + 'playable.json', encoding='utf-8')).get('aliases', {}).items()}


def reach(qid, granted, memo):
    if qid in granted: return True
    if qid in memo: return memo[qid]
    memo[qid] = False
    r = byid.get(qid)
    if r is None or r['status'] != 'playable': return False
    prev, join = r['requires']['previous'], r['requires']['previousJoin']
    ok = [any(reach(c, granted, memo) for c in {p} | aliases.get(p, set())) for p in prev]
    memo[qid] = (not prev) or (any(ok) if join == 'any' else all(ok))
    return memo[qid]


opening = {r['questId'] for r in rows if r['group'] == 'msq' and r['level'] == 1}
m1, m2 = {}, {}
for r in rows:
    r['reachableNewCharacter'] = reach(r['questId'], set(), m1)
    r['reachableAfterOpening'] = r['questId'] in opening or reach(r['questId'], opening, m2)
summary = {}
for part in ('msq', 'class'):
    rs = [r for r in rows if (r['group'] == 'msq') == (part == 'msq')]
    summary[part] = dict(total=len(rs), status=collections.Counter(r['status'] for r in rs).most_common(),
                         rulesSupported=sum(r['rulesSupported'] for r in rs), listedWithStepDataGaps=sum(1 for r in rs if r['stepDataGaps']), frontServed=sum(r['frontServed'] for r in rs), liveVerified=sum(1 for r in rs if r['liveVerified']),
                         blockers=collections.Counter(b for r in rs for b in r['blockedBy']).most_common(),
                         heldBy=collections.Counter(r['status'][12:] for r in rs if r['status'].startswith('listed-held')).most_common(),
                         dataReady=collections.Counter(r['status'][11:] for r in rs if r['status'].startswith('data-ready')).most_common(),
                         soleBlocker=collections.Counter(r['blockedBy'][0] for r in rs if len(r['blockedBy']) == 1).most_common(),
                         stepTypesNeeded=collections.Counter(t for r in rs for t in set(r['stepTypes'])).most_common(),
                         reachableNewCharacter=sum(r['reachableNewCharacter'] for r in rs), reachableAfterOpening=sum(r['reachableAfterOpening'] and r['questId'] not in opening for r in rs), openingGranted=sum(r['questId'] in opening for r in rs))
dl = [dict(kind=k[0], id=k[1], **v, status=('rules-side combat world (E24, Sastasha); quest credit via quest-op duty-cleared (E25-B rules; front call R6)' if k == ('duty', 4)
                                         else 'rules data (QuestBattleDef) ; director 0x8006 not wired' if k[0] == 'quest-battle' and os.path.exists(ROOT + '/data/original-client/quest-battles/%d.json' % k[1])
                                         else 'not built')) for k, v in duties.items()]
doc = dict(schema='e25b-quest-coverage-arr/1', generatedBy='work/e25b/tools/quest_coverage_arr.py', frontServedCapabilities=sorted(SERVED), generatorBlockedFile=bl_path[len(ROOT) + 1:],
           labels=dict(status='MEASURED-static (data membership + the front gate); no quest in this table was played through in the client except liveVerified',
                       rulesSupported='every step TYPE has a rules handler (engineering checks tests/Reimagined.Quests.Checks, E25-B); not a walk test. stepDataGaps: listed quests whose step lacks the data its rule needs', frontServed='live-batch mode of the front (OF_SCENES_NEW=1, OF_QUEST_ALLOW_HANDOVER=1); E24 front_offer_check: default mode offers 70 of the listed'),
           summary=summary, duties=dl, sceneMeasurements=measure, quests=rows)
doc['generatedBy'] = 'work/e25c/tools/quest_coverage_e25c.py'
COV_OUT = ENV('E25C_COV_OUT') or ROOT + '/work/e25c/out/coverage.json'
json.dump(doc, open(COV_OUT + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(COV_OUT + '.tmp', COV_OUT)
os.makedirs(ROOT + '/evidence/quests', exist_ok=True)
with open(ENV('E25C_COV_MD') or ROOT + '/work/e25c/out/coverage.md', 'w', encoding='utf-8') as o:
    o.write('# 2.0 任務覆蓋表（E25-B，工具 work/e25b/tools/quest_coverage_arr.py 產生；資料 data/original-client/quests/coverage-arr.json）\n\n')
    o.write('標籤：MEASURED-static（資料與前端門檻）。三欄分開：規則端支援（引擎檢查）、前端提供（event_flow SUPPORTED_CAPABILITIES＝%s）、實機驗證（只有記錄過的）。\n\n' % ', '.join(sorted(SERVED)))
    for part, label in (('msq', '2.0 主線'), ('class', '職業／特職 Lv1–50')):
        s = summary[part]
        o.write('## %s（%d 個）\n\n- 狀態：%s\n- 規則端支援 %d、前端提供 %d、實機驗證 %d；新角色可達 %d、開場（Lv1 主線 %d 個）視為完成後另外可達 %d\n- 被擋原因：%s\n- 在清單但被前端擋：%s\n- 需要的步驟類型（任務數）：%s\n\n' % (
            label, s['total'], '、'.join('%s %d' % x for x in s['status']), s['rulesSupported'], s['frontServed'], s['liveVerified'], s['reachableNewCharacter'],
            s['openingGranted'], s['reachableAfterOpening'], '、'.join('%s %d' % x for x in s['blockers']), '、'.join('%s %d' % x for x in s['heldBy']) or '無',
            '、'.join('%s %d' % x for x in s['stepTypesNeeded'])))
    o.write('## 主線與職業任務需要的副本／討伐戰／任務戰鬥（%d）\n\n| 種類 | id | 名稱 | 等級 | 狀態 | 任務 |\n|---|---|---|---|---|---|\n' % len(dl))
    for d in dl:
        o.write('| %s | %s | %s | %s | %s | %s |\n' % (d['kind'], d['id'], d['name'], d['level'], d['status'], ','.join(map(str, d['quests']))))
    o.write('\n## 每個任務\n\n| 組 | 任務 | 名稱 | Lv | 步驟 | 狀態 | 原因 |\n|---|---|---|---|---|---|---|\n')
    for r in sorted(rows, key=lambda r: (r['group'], r['level'] or 0, r['questId'])):
        o.write('| %s | %d | %s | %s | %s | %s | %s |\n' % (r['group'], r['questId'], r['name'], r['level'], ','.join(r['stepTypes']), r['status'], '; '.join(r['blockedBy'])))
print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk not in ('stepTypesNeeded',)} for k, v in summary.items()}, ensure_ascii=False)); print('duties', len(dl), 'measurements', len(measure))
