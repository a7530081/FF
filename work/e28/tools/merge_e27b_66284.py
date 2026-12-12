#!/usr/bin/env python3
"""E28 build-1: integrator hooks 2-4 of work/e27/lanes/msq-b/FINAL/READY.md for 66284 橋上的證言 (after hook 1 = quest-var-sync rule 8).

  2. append data/original-client/quests/e27-b/66284.json to playable.json (order = next list position; the lane's provenance block `e27b`
     and the empty `gates` list are dropped, the other quests carry neither; capabilities ["quest-var-sync"]: the quest is offered only while
     OF_QUEST_VARS=1, because without rule 8 its talk step ends on the first of the three merchants)
  3. replace quests/scenes/66284.json by e27-b/scenes/66284.json (the order-dp 5/6/7 scenes would play otherwise)
  4. scenes/index.json 66284 row: mappedForPlay true, weakSteps kept (speaker-pair is INFERRED, live checklist); playable-blocked-e25d.json:
     the 66284 row is removed (it is listed now) and `count` follows
Idempotent: a second run changes nothing. Formatting of every file is kept (indent, line ends, final newline).
    python -B work/e28/tools/merge_e27b_66284.py [--check]
"""
import json
import os
import shutil
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
Q = os.path.join(ROOT, 'data', 'original-client', 'quests')
QID = 66284
CAP = 'quest-var-sync'


def read(p):
    raw = open(p, encoding='utf-8', newline='').read()
    return raw, json.loads(raw)


def write_like(p, raw, doc, check):
    crlf = '\r\n' in raw
    t = json.dumps(doc, ensure_ascii=False, indent=1)
    if crlf:
        t = t.replace('\n', '\r\n')
    if raw.endswith('\n'):
        t += '\r\n' if crlf else '\n'
    if t == raw:
        return False
    if not check:
        with open(p, 'w', encoding='utf-8', newline='') as f:
            f.write(t)
    return True


def main(check=False):
    changed = []
    lane = json.load(open(os.path.join(Q, 'e27-b', '%d.json' % QID), encoding='utf-8'))
    p = os.path.join(Q, 'playable.json')
    raw, doc = read(p)
    if not any(q['questId'] == QID for q in doc['quests']):
        q = {k: v for k, v in lane.items() if k not in ('e27b', 'gates')}
        q['capabilities'] = sorted(set(q.get('capabilities') or []) | {CAP})
        q['order'] = max(int(x.get('order') or 0) for x in doc['quests']) + 1
        doc['quests'].append(q)
    if write_like(p, raw, doc, check):
        changed.append(p)
    src, dst = os.path.join(Q, 'e27-b', 'scenes', '%d.json' % QID), os.path.join(Q, 'scenes', '%d.json' % QID)
    if open(src, 'rb').read() != open(dst, 'rb').read():
        changed.append(dst)
        if not check:
            shutil.copyfile(src, dst)
    p = os.path.join(Q, 'scenes', 'index.json')
    raw, doc = read(p)
    for r in doc['quests']:
        if r['questId'] == QID:
            r['mappedForPlay'] = True
            r['mappedButUnconfirmed'] = True
            r['sceneMapSource'] = 'e27-b/scenes/66284.json (speaker-pair remap, INFERRED; work/e27/lanes/msq-b/FINAL/READY.md)'
    if write_like(p, raw, doc, check):
        changed.append(p)
    p = os.path.join(Q, 'playable-blocked-e25d.json')
    raw, doc = read(p)
    key = next(k for k, v in doc.items() if isinstance(v, list) and any(isinstance(x, dict) and x.get('questId') == QID for x in v)) \
        if any(isinstance(v, list) and any(isinstance(x, dict) and x.get('questId') == QID for x in v) for v in doc.values()) else None
    if key is not None:
        had = len(doc[key])
        doc[key] = [x for x in doc[key] if not (isinstance(x, dict) and x.get('questId') == QID)]
        if doc.get('count') == had:
            doc['count'] = len(doc[key])
    if write_like(p, raw, doc, check):
        changed.append(p)
    for c in changed:
        print(('DIFFERS ' if check else 'wrote ') + os.path.relpath(c, ROOT).replace(os.sep, '/'))
    return 1 if (check and changed) else 0


if __name__ == '__main__':
    sys.exit(main('--check' in sys.argv))
