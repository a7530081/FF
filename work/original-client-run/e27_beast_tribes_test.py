"""E27 c5-sys-beast-tribes engineering checks, front side (switch OF_TRIBE=1, default off). Offline replay: no sockets, no client,
no rules host. Feeds the recorded tribe-result messages of e27_beast_tribes_replay.json to e27_beast_tribes_front.on_host on a fake
bridge and compares the log lines; decodes the documented QuestCompleteFlag 419 payloads (docs/original-client-event-packets.md
section 5) and ties them to tribe quests of data/original-client/e27-sys-beast-tribes/beast-tribes.json; checks that every quest id
and name of the host cases is verbatim from that table. The host side replays the same fixture (BeastTribeChecks in
src/Reimagined.OriginalFront/E27/BeastTribeHost.cs). Nothing here proves client behaviour.

Run: python -I -B -X utf8 e27_beast_tribes_test.py [--root <repo root>]"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import e27_beast_tribes_front as btf   # noqa: E402

FAILS = []
COUNT = [0]


def check(ok, what):
    COUNT[0] += 1
    if not ok:
        FAILS.append(what)
    print(('ok   ' if ok else 'FAIL ') + what)


class Bridge:
    def __init__(self):
        self.lines, self.sent = [], []

    def L(self, s):
        self.lines.append(s)

    def send(self, *a, **k):   # pragma: no cover - must never be called
        self.sent.append((a, k))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default=os.path.normpath(os.path.join(HERE, '..', '..')))
    a = ap.parse_args()
    with open(os.path.join(HERE, 'e27_beast_tribes_replay.json'), encoding='utf-8') as f:
        fx = json.load(f)
    with open(os.path.join(a.root, 'data', 'original-client', 'e27-sys-beast-tribes', 'beast-tribes.json'), encoding='utf-8') as f:
        table = json.load(f)
    quests = {q['quest']: q for q in table['quests']}
    tribes = {t['tribe']: t for t in table['tribes']}

    check(not btf.on({}), 'switch unset -> off')
    check(not btf.on({'OF_TRIBE': '0'}), 'OF_TRIBE=0 -> off')
    check(btf.on({'OF_TRIBE': '1'}), 'OF_TRIBE=1 -> on')

    check(all(not btf.on({'OF_TRIBE': v}) for v in ('true', ' 1', '2', '')), 'only exact 1 opts in')
    for c in fx['frontCases']:
        b = Bridge()
        check(btf.on_host(b, c['msg']) and b.lines == [c['log']], 'front %s -> %s' % (c['name'], b.lines))
        check(b.sent == [], 'front %s builds no client packet' % c['name'])
    b = Bridge()
    check(not btf.on_host(b, {'type': 'quest-result'}) and b.lines == [], 'other message types are not handled')

    for p in fx['packet419']:
        d = btf.decode_complete_flag(bytes.fromhex(p['payloadHex']))
        check(d is not None and d['quest'] == p['quest'] and d['set'] == 1 and p['quest'] in quests,
              '419 %s -> quest %s (%s)' % (p['payloadHex'], d and d['quest'], quests.get(p['quest'], {}).get('name')))
    check(btf.decode_complete_flag(b'\x00' * 7) is None, '419 shorter than 8 bytes -> None')

    steps = [s for c in fx['hostCases'] for s in c['steps']]
    for s in steps:
        e = s['expect'] or {}
        if s['questId'] in quests:
            q = quests[s['questId']]
            if 'quest' in e and (e['quest'] != q['name'] or e['tribe'] != q['tribe']):
                check(False, 'host step quest %s name/tribe %s/%s differ from the table' % (s['questId'], e.get('quest'), e.get('tribe')))
        elif e:
            check(False, 'non-tribe quest %s must expect no tribe answer' % s['questId'])
    check(len(steps) == 84, '%d host steps: every quest name and tribe verbatim from the table' % len(steps))
    for c in fx['frontCases']:
        m = c['msg']
        check(quests[m['questId']]['name'] == m['quest'] and tribes[m['tribe']]['name'] == m['tribeName'],
              'front %s names verbatim (%s / %s)' % (c['name'], m['quest'], m['tribeName']))

    print('%s e27_beast_tribes %d/%d' % ('PASS' if not FAILS else 'FAIL', COUNT[0] - len(FAILS), COUNT[0]))
    return 1 if FAILS else 0


if __name__ == '__main__':
    sys.exit(main())
