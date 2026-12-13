#!/usr/bin/env python3
"""E28 build-6: integrator hooks 1, 2 and 6 of work/e27/lanes/msq-c/FINAL/HOOKS.md for 66426 艾因哈特家遇難 and 66058 王狼的最後通牒
(65614 交織的陰謀 stays held: cross-lane conflict with msq2x-24-25, HOOKS.md step 5). Hook 3 (build_scenes OVERRIDES) is a hand edit of
work/lane-scenes/build_scenes.py; hook 4 (scene-flags.json) is tools/original-client/quests/build_scene_flags.py, run after this tool.

  1. append data/original-client/quests/e27-c/<id>.json to playable.json (order = next list position; the lane's provenance block `e27c`
     and the empty `gates` list are dropped, the other quests carry neither; needsTestGrant = requirements.previous, none of which is listed;
     prerequisitesInList false; sceneMapFile scenes/<id>.json)
  2. replace quests/scenes/<id>.json by e27-c/scenes/<id>.json (the order-dp heads would play otherwise: 66426 seq 1 [3] / seq 255 [6],
     66058 seq 0 艾麗艾諾拉 [4], seq 1 [5], seq 255 [6])
  6. scenes/index.json rows: mappedForPlay true, mappedButUnconfirmed true, sceneMapSource; playable-blocked-e25d.json: the rows are removed
     (the quests are listed now) and `count` follows
Idempotent: a second run changes nothing. Formatting of every file is kept (indent, line ends, final newline).
    python -B work/e28/tools/merge_e27c_msqc.py [--check]
"""
import json
import os
import shutil
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
Q = os.path.join(ROOT, 'data', 'original-client', 'quests')
QIDS = (66426, 66058)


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
    p = os.path.join(Q, 'playable.json')
    raw, doc = read(p)
    keys = list(doc['quests'][0].keys())
    for qid in QIDS:
        if any(q['questId'] == qid for q in doc['quests']):
            continue
        lane = json.load(open(os.path.join(Q, 'e27-c', '%d.json' % qid), encoding='utf-8'))
        q = {k: v for k, v in lane.items() if k not in ('e27c', 'gates')}
        q['sceneMapFile'] = 'scenes/%d.json' % qid
        q['order'] = max(int(x.get('order') or 0) for x in doc['quests']) + 1
        listed = {x['questId'] for x in doc['quests']}
        prev = list((q.get('requirements') or {}).get('previous') or [])
        q['needsTestGrant'] = [x for x in prev if x not in listed]
        q['prerequisitesInList'] = not q['needsTestGrant']
        q = {k: q[k] for k in keys if k in q} | {k: v for k, v in q.items() if k not in keys}   # the listed quests' key order
        doc['quests'].append(q)
    if write_like(p, raw, doc, check):
        changed.append(p)
    for qid in QIDS:
        src, dst = os.path.join(Q, 'e27-c', 'scenes', '%d.json' % qid), os.path.join(Q, 'scenes', '%d.json' % qid)
        if open(src, 'rb').read() != open(dst, 'rb').read():
            changed.append(dst)
            if not check:
                shutil.copyfile(src, dst)
    p = os.path.join(Q, 'scenes', 'index.json')
    raw, doc = read(p)
    for r in doc['quests']:
        if r['questId'] in QIDS:
            r['mappedForPlay'] = True
            r['mappedButUnconfirmed'] = True
            r['sceneMapSource'] = 'e27-c/scenes/%d.json (speaker-key joins INFERRED; work/e27/lanes/msq-c/FINAL/READY.md)' % r['questId']
    if write_like(p, raw, doc, check):
        changed.append(p)
    p = os.path.join(Q, 'playable-blocked-e25d.json')
    raw, doc = read(p)
    for k, v in list(doc.items()):
        if isinstance(v, list) and any(isinstance(x, dict) and x.get('questId') in QIDS for x in v):
            had = len(v)
            doc[k] = [x for x in v if not (isinstance(x, dict) and x.get('questId') in QIDS)]
            if doc.get('count') == had:
                doc['count'] = len(doc[k])
    if write_like(p, raw, doc, check):
        changed.append(p)
    for c in changed:
        print(('would change ' if check else 'changed ') + os.path.relpath(c, ROOT).replace(os.sep, '/'))
    if not changed:
        print('msq-c merge (66426, 66058): up to date')
    return 1 if (check and changed) else 0


if __name__ == '__main__':
    sys.exit(main('--check' in sys.argv))
