"""E27 msq-b: build the per-quest definitions of data/original-client/quests/e27-b/ (main story stations 47-76, work/e26/plan/msq-b.md).

Read-only inputs (repo): data/original-client/quests/definitions-e25d.json (the generated quest record), data/original-client/quests/scenes/<id>.json
(the generated scene map), data/story/scenes/<id>.json (tools/story/luab_decode.py static decode of the quest script).
Output: e27-b/<id>.json (playable.json quest object), e27-b/scenes/<id>.json (scene map), written only under --out.

Only quests whose every step uses a capability the front already serves are built (talk / accept / report here); every other quest of the plan
stays OPEN in register.json. Nothing is registered by this tool: playable.json and the shared scene maps are untouched (the integrator merges).

Seq-1 remap of 66284 (the reason this quest was not installed): the generator mapped the three merchants to scenes 5/6/7 by order alone
(order-dp). The decoded script contradicts that: scenes 2+3 are spoken by NPCA, 4+5 by NPCB, 6+7 by NPCC (speaker keys of the text rows
TEXT_GAIUSA406_00748_NPCA_000_010/011, NPCB_000_020..022, NPCC_000_030/031), so 5 and 6 cannot be two first talks of two different merchants
while 6 and 7 share one speaker. The report-step talks 9/10/11 (order-exact, IsAcceptEvent chain) are NPCA/NPCB/NPCC = ACTOR1/2/3. Applying the
same IsAcceptEvent order (ACTOR1, ACTOR2, ACTOR3) to the seq-1 pairs gives ACTOR1 -> 2 (repeat 3), ACTOR2 -> 4 (repeat 5), ACTOR3 -> 6 (repeat 7).
Label: INFERRED (speaker-key pairing + listener order); never played in the client.

Usage: python -I -B -X utf8 build_e27b.py --repo-root <repo> --out <dir>
"""
import argparse
import copy
import json
import os

# quest -> seq -> actor -> (first-talk scene, repeat scene). Only entries listed here are changed; every other interaction is copied as generated.
REMAP = {
    66284: {1: {1006204: (2, 3), 1006205: (4, 5), 1006206: (6, 7)}},
}
CONFIDENCE = 'speaker-pair'   # not a scene_flow rank key: rank 0 (min_rank 0 still finds it; nothing ranks it above a measured mapping)
BASIS = ['e27b:speaker-key pairs (data/story/scenes speakers NPCA 2,3,9 / NPCB 4,5,10 / NPCC 6,7,11)',
         'e27b:IsAcceptEvent order ACTOR1, ACTOR2, ACTOR3 (same rule as the order-exact report talks 9/10/11)',
         'e27b:contradicts generated order-dp 5/6/7 (5 NPCB, 6 and 7 NPCC)']
LABEL = 'client-sheet (slot) + client-lua-static (scene, speaker keys) + INFERRED (pairing); E27 msq-b remap, never played'

QUESTS = [66284]


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def story_scene(story, n):
    return next((s for s in story['scenes'] if s['scene'] == n), None)


def scene_record(story, n):
    """A scene-map scene entry (schema original-client-quest-scenes/1) for a plain talk scene of the decoded script."""
    s = story_scene(story, n)
    if s is None:
        raise SystemExit('scene %d not in the decoded script' % n)
    kinds = [st['kind'] for st in s['steps']]
    if any(k not in ('talk', 'turn', 'animation', 'return', 'wait') for k in kinds):
        raise SystemExit('scene %d is not a plain talk scene: %s' % (n, sorted(set(kinds))))
    speakers = sorted({st['speakerKey'] for st in s['steps'] if st.get('speakerKey')})
    return {'scene': n, 'role': 'talk', 'returns': [{'cond': None, 'args': '[]'}], 'isCutscene': False, 'cutscenes': [],
            'fadeOutWithoutFadeIn': False, 'hasFade': False, 'handsOverItems': False, 'startsQuestBattle': None, 'speakers': speakers,
            'talkLines': sum(1 for k in kinds if k == 'talk'), 'offer': False, 'accepted': False, 'reward': False, 'completed': False,
            'empty': False}


def build(repo, qid):
    qroot = os.path.join(repo, 'data', 'original-client', 'quests')
    defs = {q['questId']: q for q in jload(os.path.join(qroot, 'definitions-e25d.json'))['quests']}
    q = copy.deepcopy(defs[qid])
    smap = jload(os.path.join(qroot, 'scenes', '%d.json' % qid))
    # After merge the shared map is our output. Never use its remapped heads as the original evidence.
    if qid == 66284 and (smap.get('override') or {}).get('by') == 'E27 msq-b (tools/quest_e27b/build_e27b.py)':
        smap = jload(os.path.join(os.path.dirname(__file__), 'fixtures', '66284-before.json'))
    story = jload(os.path.join(repo, 'data', 'story', 'scenes', '%d.json' % qid))
    remap = REMAP.get(qid, {})
    for seq, actors in remap.items():
        st = next(s for s in q['steps'] if s['seq'] == seq)
        for it in st['interactions']:
            if it['actorId'] in actors:
                head, rep = actors[it['actorId']]
                it.update(headScene=head, confidence=CONFIDENCE, playPlan=[{'scene': head, 'playAfter': None, 'when': None}],
                          repeatScene=rep, e27bPrevious={'headScene': it['headScene'], 'confidence': it['confidence']})
        for it in smap['interactions']:
            if it['sequence'] == seq and it['actor']['id'] in actors:
                head, rep = actors[it['actor']['id']]
                prev = {'headScene': it['headScene'], 'scenes': [s['scene'] for s in it['scenes']], 'confidence': it['confidence'],
                        'basis': it.get('basis', [])}
                it.update(headScene=head, scenes=[scene_record(story, head)], confidence=CONFIDENCE, basis=list(BASIS),
                          playPlan=[{'scene': head, 'playAfter': None, 'when': None}], label=LABEL, repeatScene=rep,
                          repeatSceneRecord=scene_record(story, rep), e27bPrevious=prev)
    used = {s['scene'] for it in smap['interactions'] for s in it['scenes']}
    smap['unusedScenes'] = [u for u in ({'scene': s['scene'], 'role': 'talk'} for s in story['scenes'] if s['scene'] not in used)]
    smap['readiness'] = {'stepsWithoutMapping': [], 'stepsWithOrderDpOnly': [], 'mappedForPlay': False, 'mappedButUnconfirmed': True,
                         'e27b': 'seq %s remapped by speaker pairs (INFERRED); repeat scenes are recorded (repeatScene) but no code plays them'
                                 % sorted(remap)}
    smap['override'] = {'by': 'E27 msq-b (tools/quest_e27b/build_e27b.py)', 'replaces': 'data/original-client/quests/scenes/%d.json' % qid,
                        'evidence': 'INFERRED', 'played': False}
    # quest object: drop the generator gate this remap answers, add the playable.json keys the list carries for every listed quest
    q['gates'] = []
    q.update(needsTestGrant=[], prerequisitesInList=True)   # 'order' (list position) is set by the integrator
    q['e27b'] = {'lane': 'msq-b', 'source': 'definitions-e25d.json questId %d + scene remap' % qid, 'sceneMap': 'e27-b/scenes/%d.json' % qid,
                 'evidence': {'sheet': 'client-sheet (names, Level rows, previous)', 'scenes': 'client-lua-static',
                              'sceneMapping': 'INFERRED (speaker-pair)'},
                 'played': False}
    return q, smap


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo-root', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    os.makedirs(os.path.join(a.out, 'scenes'), exist_ok=True)
    for qid in QUESTS:
        q, smap = build(a.repo_root, qid)
        for path, obj in ((os.path.join(a.out, '%d.json' % qid), q), (os.path.join(a.out, 'scenes', '%d.json' % qid), smap)):
            with open(path, 'w', encoding='utf-8', newline='\n') as f:
                json.dump(obj, f, ensure_ascii=False, indent=1)
                f.write('\n')
        print('built', qid)


if __name__ == '__main__':
    main()
