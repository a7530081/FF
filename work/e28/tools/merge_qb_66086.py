#!/usr/bin/env python3
"""E28 build-2 (qb-entry-ct9003): integrator hooks of work/e27/lanes/gap-data-1/FINAL/HOOKS.md for 66086 大霸王樹下 (QB37), after the lane patch
(git apply work/e27/lanes/gap-data-1/FINAL/gap-data-1.patch, new files under data/original-client/quests/e27-gap-data-1/).

  1. quest-battles/index.json QB37 entry: actor null -> 穿袍子的少女 (ENpc 1003996, listener 0), scene 2 kept (HOOKS 1)
  2. scenes/66086.json: the seq-1 prompt scene 2 moves from EObj 2001853 to ENpc 1003996 (HOOKS 2: QuestListenerParams[0] = 1003996 seq 1,
     ToDo 0 location = its Level row 3970361, scene 2 speaker shown as 穿袍子的少女; INFERRED). EObj 2001853 has no placement (targetEobj
     position null) and its scene 3 is an empty handler, so it gets no interaction here (recorded in `e28.omitted`).
     The 1003996 row leaves `noScene`; readiness follows (no step without a mapping).
  3. playable.json: the lane definition appended (lane keys `e27` / `gates` dropped as the other quests carry neither; needsTestGrant /
     prerequisitesInList / order computed like the E24 builder). Capabilities stay ["cutscene", "quest-battle"]: the quest is offered only
     while the quest-battle capability is served (OF_QB_PROMPT=1 + OF_QUEST_BATTLE=instance + OF_DUTY=1 and QB37 passes the enemy gate).
     The lane's HOOKS 7 said "do not add"; the E28 build-2 stage registers it because the capability that kept it closed now exists.
  4. scenes/index.json row: mappedForPlay true, mappedButUnconfirmed true, stepsWithoutMapping []; playable-blocked-e25d.json: the 66086 row
     is removed and `count` follows.
Idempotent: a second run changes nothing. Formatting of every file is kept (indent 1, line ends, final newline).
    python -B work/e28/tools/merge_qb_66086.py [--check]
"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
Q = os.path.join(ROOT, 'data', 'original-client', 'quests')
QB = os.path.join(ROOT, 'data', 'original-client', 'quest-battles')
QID, QBID, NPC, EOBJ = 66086, 37, 1003996, 2001853
LANE = os.path.join(Q, 'e27-gap-data-1', '%d.json' % QID)
LABEL = 'E28 build-2 merge of work/e27/lanes/gap-data-1/FINAL/HOOKS.md (INFERRED: listener 0 + ToDo location + speaker display; never played)'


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


def walk(o):
    if isinstance(o, dict):
        yield o
        for v in o.values():
            yield from walk(v)
    elif isinstance(o, list):
        for v in o:
            yield from walk(v)


def main(check=False):
    changed = []
    lane = json.load(open(LANE, encoding='utf-8'))
    # 1. quest-battles/index.json
    p = os.path.join(QB, 'index.json')
    raw, doc = read(p)
    for e in walk(doc):
        if e.get('questBattleId') == QBID and e.get('questId') == QID and isinstance(e.get('entry'), dict):
            e['entry']['actor'] = NPC          # HOOKS 1: only the actor changes (seq 1, scene 2 and the confidence are kept)
    if write_like(p, raw, doc, check):
        changed.append(p)
    # 2. scenes/66086.json
    p = os.path.join(Q, 'scenes', '%d.json' % QID)
    raw, doc = read(p)
    for it in doc['interactions']:
        if it['sequence'] == 1 and it['actor']['id'] == EOBJ:
            it['actor'] = dict(id=NPC, define='ACTOR1', name='穿袍子的少女', listenerKind='npc', listenerRow=0, condition=[0, 0])
            it['trigger'] = 'talk'
            it['confidence'] = 'join'
            it['completesStep'] = True
            it['nextSequenceOnComplete'] = 2
            it['basis'] = ['join:speaker-name', 'e28:gap-data-1 HOOKS 2 (listener 0, ToDo 0 location)']
            it['label'] = 'client-sheet (slot) + client-lua-static (scene) + INFERRED (alignment); ' + LABEL
    doc['noScene'] = [n for n in doc.get('noScene', []) if not (n['sequence'] == 1 and n['actor']['id'] == NPC)]
    doc['readiness'] = dict(doc['readiness'], stepsWithoutMapping=[], mappedForPlay=True, mappedButUnconfirmed=True)
    doc['e28'] = dict(merge=LABEL, omitted='EObj 2001853 (listener 1, seq 1): no placement in the definition (targetEobj position null); '
                      'its scene 3 is an empty handler (unusedScenes); no interaction is mapped for it')
    if write_like(p, raw, doc, check):
        changed.append(p)
    # 3. playable.json
    p = os.path.join(Q, 'playable.json')
    raw, doc = read(p)
    if not any(q['questId'] == QID for q in doc['quests']):
        listed = {q['questId'] for q in doc['quests']}
        shape = list(doc['quests'][0].keys())
        q = {k: v for k, v in lane.items() if k not in ('e27', 'gates')}
        q['order'] = max(int(x.get('order') or 0) for x in doc['quests']) + 1
        q['needsTestGrant'] = [x for x in q['requirements']['previous'] if x not in listed]
        q['prerequisitesInList'] = all(x in listed for x in q['requirements']['previous'])
        q = {k: q[k] for k in shape if k in q}
        assert set(q) == set(shape), sorted(set(shape) ^ set(q))
        doc['quests'].append(q)
    if write_like(p, raw, doc, check):
        changed.append(p)
    # 4. scenes/index.json, playable-blocked-e25d.json
    p = os.path.join(Q, 'scenes', 'index.json')
    raw, doc = read(p)
    for r in doc['quests']:
        if r['questId'] == QID:
            r.update(mappedForPlay=True, mappedButUnconfirmed=True, stepsWithoutMapping=[],
                     sceneMapSource='scenes/66086.json (gap-data-1 HOOKS 2 merged by work/e28/tools/merge_qb_66086.py; INFERRED)')
    if write_like(p, raw, doc, check):
        changed.append(p)
    p = os.path.join(Q, 'playable-blocked-e25d.json')
    raw, doc = read(p)
    had = len(doc['blocked'])
    doc['blocked'] = [x for x in doc['blocked'] if x.get('questId') != QID]
    if doc.get('count') == had:
        doc['count'] = len(doc['blocked'])
    if write_like(p, raw, doc, check):
        changed.append(p)
    for c in changed:
        print(('DIFFERS ' if check else 'wrote ') + os.path.relpath(c, ROOT).replace(os.sep, '/'))
    return 1 if (check and changed) else 0


if __name__ == '__main__':
    sys.exit(main('--check' in sys.argv))
