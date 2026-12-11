# Writes work/lane-audit/unhandled-from-logs.md from log_mine.json. Ranking: requests seen in runs with (inferred) owner input first,
# then requests whose missing answer has a player-visible consequence, then raw count. Names: REF = pinned Kawari
# (work/world-evidence-pack/.../redstrate__Kawari/source/core/src/ipc/zone/client/client_trigger.rs, a 7.58-era tree, untrusted);
# "no REF name" = not in that file.
import json, os
H = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(os.path.join(H, 'log_mine.json'), encoding='utf-8'))
OWNER = set(M['owner_runs'])

# key -> (guess, confidence, kind, consequence). kind: reply = the client expects an answer or a state change;
# info = the client only informs the server (no reply expected or none known); ignore = handled elsewhere / harmless.
ANNOT = {
    ('op', 247): ('unknown 632 B upload sent once right after the first zone-change arrival (FinishZoning of the 2nd zone); first byte 1, u16 varying per run (0x0675, 0x0734, 0x061e). Candidates: character/UI config save. No 632 B message in the Kawari size list', 'LOW', 'reply?', 'unknown; logged as UNHANDLED by the front (e14-*, e15-a3, e16-a4)'),
    ('op', 492): ('8 B start/stop toggle with an object id (u32 flag 4/0 + u32 0x266) from the UpdatePosition sender cluster 0x5f9f70; travel_packets.py: "no reply (MEASURED send; meaning INFERRED)"', 'LOW', 'info', 'none known'),
    ('ct', 1): ('ToggleWeapon (REF) draw/sheathe; also sent automatically when combat starts', 'HIGH (REF + timing)', 'info', 'weapon state is client-local; rules never know; harmless today'),
    ('ct', 3): ('SetTarget (REF): the player selected a target', 'HIGH (REF)', 'reply/state', 'player target is ignored; the auto-cast attacks the rules\' choice'),
    ('ct', 4): ('SetSoftTarget (REF)', 'HIGH (REF)', 'info', 'none'),
    ('ct', 104): ('ManuallyRemoveEffect (REF): right-click a status icon; payload status 0x0f1e, source 0x10000001 (the player)', 'HIGH (REF)', 'reply', 'the buff is not removed'),
    ('ct', 105): ('no REF name; sent by the owner in e14-t2 and in e14-z1 while monsters moved; candidate: cast interrupt/cancel by the player', 'LOW', 'reply?', 'unknown; if it is cast cancel, the rules keep casting'),
    ('ct', 108): ('no REF name; payload u32 1 + actor 0x4000001e (an NPC/monster actor), e14-t1 after a 479/614 exchange', 'LOW', 'reply?', 'unknown'),
    ('ct', 306): ('ShownActiveHelp (REF): a HowTo/active-help window was shown; id in p1', 'HIGH (REF)', 'info (persist)', 'seen state not stored; today hidden by --howto-seen 1'),
    ('ct', 420): ('no REF name; p1 = 1000 (equipped container), p2 = slot 6 (legs); 26x while the owner dragged legs gear (e14-t2, Bug A). Candidate: item condition/compare/tooltip request', 'LOW', 'reply?', 'unknown; may leave a tooltip/compare panel empty'),
    ('ct', 711): ('no REF name; e14-z1 only, u32 1 + float 0.885 at +0x14', 'LOW', 'info?', 'unknown'),
    ('ct', 808): ('DirectorTrigger (REF)', 'HIGH (REF)', 'reply (in duties)', 'none outside duties'),
    ('ct', 816): ('no REF name; once per zone-in, all zero', 'LOW', 'info', 'none seen'),
    ('ct', 830): ('no REF name; follows an item gain (835 + 488 in e13-i2), also in owner run e14-t2; candidate: "new item seen" acknowledgement', 'LOW', 'info', 'none seen'),
    ('ct', 1002): ('no REF name; once per login, p1 = 3', 'LOW', 'info?', 'unknown (achievement-related candidates are 1000-1009 in REF)'),
    ('ct', 1011): ('no REF name; twice per zone-in, p1 = 3818 / 3811 (0x0eea / 0x0ee3); REF 1009 = OpenSharedFATEWindow is a neighbour', 'LOW', 'info?', 'unknown'),
    ('ct', 3201): ('BeginLoading (REF)', 'HIGH (REF)', 'info', 'none'),
    ('act', (473, 1, 3)): ('ActionRequest type 1 id 3 = Action 3 衝刺 (Sprint) pressed by the owner (e14-t3)', 'HIGH (TC Action sheet)', 'reply', 'nothing happened: the request went to the combat path and was dropped; E18 adds a handler (code only)'),
}

rows = []
for r in M['ops']:
    if r['status_now'] == 'NOT HANDLED':
        rows.append(dict(key=('op', r['op']), what='op %d (%s B)' % (r['op'], '/'.join(map(str, r['lens']))), count=r['count'], runs=r['runs'], owner=r['owner_runs'], sample=(r['samples'] or [''])[0][:48], run_list=r['run_list']))
for r in M['client_trigger']:
    if r['handled_now'] == 'NOT HANDLED':
        rows.append(dict(key=('ct', r['ct']), what='ClientTrigger 119 cmd %d (%s)' % (r['ct'], r['hex']), count=r['count'], runs=r['runs'], owner=r['owner_runs'], sample=(r['samples'] or [''])[0][:48], run_list=[]))
for r in M['actions']:
    if (r['op'], r['type'], r['id']) == (473, 1, 3):
        rows.append(dict(key=('act', (473, 1, 3)), what='ActionRequest 473 type 1 id 3', count=r['count'], runs=r['runs'], owner=r['owner_runs'], sample='', run_list=[]))
def score(x):
    a = ANNOT.get(x['key'], ('', '', 'info', ''))
    owner_driven = bool(x['owner']) and x['runs'] - len(x['owner']) <= 3 and not a[2].startswith('info')     # seen in owner runs and (almost) nowhere else: a human pressed it
    x['owner_driven'] = owner_driven
    return (0 if owner_driven else 1, 0 if a[2].startswith('reply') else 1, -x['count'])
rows.sort(key=score)

md = ['# Client requests seen in real logs with no server answer', '',
      'Generated by `work/lane-audit/build_unhandled.py` from `log_mine.json` (`mine_logs.py`: %d log files, %d distinct client IPCs after de-duplication, %d runs). Handled sets are parsed from the **current** code (`zone_c.CLIENT_HANDLED` %d ops, `CLIENT_REPLIED` %d ops, event safety net %d ops, travel-lane ClientTrigger commands 101/201/202/204/608/609/616 = a hand-kept list in `mine_logs.py`, confirmed by grep of the front files at 2026-12-07 20:45: none of the ClientTrigger numbers below has a branch there). The 473 type 1 id 3 (Sprint) row is added by hand: E18 `_sprint_action` exists in `bridge_front.py` but has no live log line yet.' % (
          M['files'], M['events'], len(M['runs']), len(M['handled_sets']['CLIENT_HANDLED']), len(M['handled_sets']['CLIENT_REPLIED']), len(M['handled_sets']['event_safety_net'])), '',
      '**How thin this base is.** Every logged run was started by an agent; almost all had no input at all. The only `play-*` front log (play-1796526565) predates the item and event lanes; whether it was an owner run or an agent E4 run is disputed (docs/original-client-features.md 2.1 vs docs/original-client-play.md E14 sec 6); it contains no 355/766. Owner input is only *inferred* for e14-t2 and e14-t3 (window enlarged, 355/766 traffic nobody scripted; ' + 'docs/original-client-play.md E14 sec 5-7). Everything a human would press in menus that nobody pressed is simply absent: absence here never means "works". Chat-connection traffic: no IPC from a chat connection appears in any log (674 arrived on the zone connection once, e14-t3).', '',
      'Ranking: owner-driven rows first (seen in e14-t2/t3 and at most 3 other runs, i.e. not automatic), then requests whose missing answer has a visible consequence ("reply"), then count. Confidence: HIGH (REF) = named in the pinned Kawari ClientTrigger enum (untrusted emulator source, 7.58-era); LOW = our guess from payload and timing only.', '',
      '| rank | request | count | runs | owner runs (* = owner-driven: in owner runs and at most 3 other runs) | sample payload | best guess (confidence) | kind | consequence today |', '|---|---|---|---|---|---|---|---|---|']
for i, x in enumerate(rows, 1):
    a = ANNOT.get(x['key'], ('not annotated', '-', '-', '-'))
    md.append('| %d | %s | %d | %d | %s | `%s` | %s (%s) | %s | %s |' % (i, x['what'], x['count'], x['runs'], (', '.join(x['owner']) + (' *' if x.get('owner_driven') else '')) or '-', x['sample'], a[0].replace('|', '/'), a[1], a[2], a[3]))
md += ['', '## Requests that were answered, but with a refusal (log lines)', '', '| kind | text | count | runs |', '|---|---|---|---|']
for k in ('travel-refused', 'rules-refused', 'unhandled-event', 'RULES unhandled', 'HANDLER ERROR'):
    for e in M['log_lines'].get(k, [])[:12]:
        md.append('| %s | %s | %d | %s |' % (k, e['text'].replace('|', '/'), e['count'], ', '.join(e['runs'][:6])))
md += ['', 'Notes:', '- `UNHANDLED client op=...` lines for 632/510/677/580/386/646/479 in e12-l1, e12-r4, e12-s1 predate `CLIENT_HANDLED`/`--client-replies` (E12); they are answered now.',
       '- `unhandled-event 0x50022 Talk` (e14-b2) is the test aid `travel evpair`, not a player click.',
       '- `slot-out-of-range` refusals (e14-t2, owner) are Bug A, fixed in code (capacities 35/50), not re-verified by a click.',
       '- `travel-refused zone-line` (e14-t1/t2/z2): exits into territories the rules host does not serve; `teleport-query` refused for gil (by design, e14-t1) and before Teleport was unlocked.',
       '- Action requests 7447 中雷電 and 25793 中暴雪 appear in the auto-cast runs and are THM kit actions (handled); they are not gaps.',
       '- Server-push gaps (world name, job gauges, mount speed, weather, unlock bitmasks) never show up here because the client does not ask for them: see `coverage.md` "server must push".']
open(os.path.join(H, 'unhandled-from-logs.md'), 'w', encoding='utf-8').write('\n'.join(md) + '\n')
for i, x in enumerate(rows, 1): print(i, x['what'], x['count'], x['runs'], x['owner'], ANNOT.get(x['key'], ('?',))[0][:60])
