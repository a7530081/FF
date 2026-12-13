"""E27 lane msq2x-255: build data/original-client/quests/e27-msq2x-255/ (main story after the 2.0 credits, patch 2.55 block = stations 206-221).

Read-only inputs (repo): data/original-client/quests/definitions-e25d.json (generated quest record), data/original-client/quests/scenes/<id>.json
(generated scene map), data/story/scenes/<id>.json (tools/story/luab_decode.py static decode of the quest script).
Output (only under --out): <id>.json (playable.json quest object), scenes/<id>.json (scene map), proposals/scenes/<id>.json (optional fix of an
already-installed quest, NOT registered).

Only quests whose every step uses a capability the front already serves are built. Of the 16 quests of the block, 7 are already installed and 8
need a closed capability; the one remaining quest, 65963 漫長的慶功會, was held back only by the generator gate "steps [1, 2] are mapped by order
alone (order-dp)". Its remap (INFERRED, never played):

  speaker keys of the decoded script (data/story/scenes/65963.json): 1 MOMODI, 3 LADYINWAITING00427 (+SYSTEM, Q1 yes/no), 5 MOMODI,
  6 BARTHOLOMEW, 7 PIPPIN/ALPHINAUD/CID, 9 ALPHINAUD, 10 HAURCHEFANT, 11 ALPHINAUD, 12 YAELLE; 2, 4, 8 are speaker-less cutscene scenes.
  The generator gave 巴薩羅繆 scene 7 (PIPPIN's scene) and 皮平 scene 8 (a cutscene), and left 2, 3, 6 unused.
  seq 0  莫莫蒂 1001353    0 offer -> 1 accepted -> 2 (cutscenes 713 gaiuse60230 / 714 gaiuse60240: the lady-in-waiting leaving Nanamo to fetch
                            the hero, then the banquet where the Scions say the hero went to Momodi)
  seq 1  娜娜莫的侍女 1010997  3 (greeting, long-cutscene notice, YesNo 要前往娜娜莫的房間嗎？) -> 4 (cutscenes 715.. opening 陛下，客人到了 ..750)
  seq 1  巴薩羅繆 1001821   6 (BARTHOLOMEW, non-completing)
  seq 2  皮平 1010998      7 (PIPPIN, ALPHINAUD, CID) -> 8 (cutscenes 751 希德 起飛 / 752 Coerthas)
Unchanged: seq 1 莫莫蒂 -> 5 (join), seq 2 阿爾菲諾 1011622 -> 9 (join), seq 255 (structure / join / order-exact).

Usage: python -I -B -X utf8 build_e27_255.py --repo-root <repo> --out <dir>
"""
import argparse
import copy
import json
import os

LANE = 'msq2x-255'
CONF = 'speaker-pair'   # not a scene_flow rank key (rank 0); min_rank 0 still finds it, nothing ranks it above a measured mapping
ANY = {'returnIndex': None, 'op': 'any', 'value': None, 'meaning': 'after the previous scene returns'}

# quest -> seq -> actor -> {'plan': [scenes], 'confidence': None (keep) or CONF, 'basis': [...]}. Unlisted interactions are copied as generated.
REMAP = {
    65963: {
        0: {1001353: {'plan': [0, 1, 2], 'confidence': None,
                      'basis': ['e27-255:cutscene 713 (lady: 我這就去將英雄帶到這裡) and 714 (banquet: hero went to see Momodi) precede the lady talk',
                                'e27-255:external behaviour reference: consolegameswiki The_Parting_Glass lists the voiced cutscene under "Accepting the quest"']}},
        1: {1010997: {'plan': [3, 4], 'confidence': CONF,
                      'basis': ['e27-255:scene 3 speaker LADYINWAITING00427 + YesNo TEXT_GAIUSE615_00427_Q1_000_012',
                                'e27-255:scene 4 first cutscene 715 opens 娜娜莫的侍女 陛下，客人到了 (continues scene 3)']},
            1001821: {'plan': [6], 'confidence': CONF,
                      'basis': ['e27-255:scene 6 single speaker BARTHOLOMEW; generated scene 7 is PIPPIN/ALPHINAUD/CID']}},
        2: {1010998: {'plan': [7, 8], 'confidence': CONF,
                      'basis': ['e27-255:scene 7 speakers PIPPIN/ALPHINAUD/CID (Cid arrives); scene 8 cutscenes 751 (希德 起飛) 752 (Coerthas)']}},
    },
}
QUESTS = [65963]
NEEDS_TEST_GRANT = {65963: [65962]}     # previous quest not installed (OPEN, eobj-interact); natural play cannot reach 65963
# POPRANGE defines of the script (Level rows, client-sheet): the server places the player there; which scene each follows is INFERRED
RELOCATIONS = {65963: [
    {'define': 'POPRANGE0', 'levelRow': 5608625, 'territoryId': 141, 'position': [76.353, -0.473, -169.679], 'afterScene': 4,
     'evidence': 'Level row client-sheet; afterScene INFERRED (next talk 皮平 Level 5608517 is in 141, 2.6 m away)'},
    {'define': 'POPRANGE1', 'levelRow': 5608535, 'territoryId': 155, 'position': [222.87, 252.333, 119.038], 'afterScene': 8,
     'evidence': 'Level row client-sheet; afterScene INFERRED (cutscene 752 is r1f1 Coerthas; receiver 奧爾什方 is in 155)'}]}
# 65964 希望的燈火 (installed): scene 5 (cutscenes N_02..N_07 + PlayStaffRoll) is in no interaction of scenes/65964.json. Proposal only.
PROPOSALS = {65964: {255: {1007603: [4, 5]}}}


class AlreadyMerged(SystemExit):
    pass


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def story_scene(story, n):
    s = next((s for s in story['scenes'] if s['scene'] == n), None)
    if s is None:
        raise SystemExit('scene %d not in the decoded script' % n)
    return s


def scene_record(story, n):
    """Scene-map scene entry (schema original-client-quest-scenes/1) from the decoded script; same fields the generator writes."""
    s = story_scene(story, n)
    kinds = [st['kind'] for st in s['steps']]
    methods = [st.get('method') for st in s['steps']]
    cuts = []
    for st in s['steps']:
        if st['kind'] == 'cutscene':
            for a in st.get('args', []):
                if isinstance(a, dict) and str(a.get('define', '')).startswith('CUT_'):
                    d = story['defines'].get(a['define'], {})
                    cuts.append({'define': a['define'], 'id': d.get('value')})
    if 'quest_offer' in kinds or 'quest_reward' in kinds or 'npc_trade' in kinds or 'quest_battle' in kinds:
        raise SystemExit('scene %d has a role this builder does not write: %s' % (n, sorted(set(kinds))))
    rets = [st for st in s['steps'] if st['kind'] == 'return']
    returns = [{'cond': st.get('condition'), 'args': json.dumps(st.get('args', []))} for st in rets] or [{'cond': None, 'args': '[]'}]
    return {'scene': n, 'role': 'cutscene' if cuts else 'talk', 'returns': returns, 'isCutscene': bool(cuts), 'cutscenes': cuts,
            'fadeOutWithoutFadeIn': 'FadeOut' in methods and 'FadeIn' not in methods, 'hasFade': 'FadeOut' in methods or 'FadeIn' in methods,
            'handsOverItems': False, 'startsQuestBattle': None,
            'speakers': sorted({st['speakerKey'] for st in s['steps'] if st.get('speakerKey') and st['kind'] == 'talk'}),
            'talkLines': sum(1 for k in kinds if k == 'talk'), 'offer': False, 'accepted': False, 'reward': False, 'completed': False,
            'empty': not s['steps']} | ({'yesNo': True, 'cancelOnNo': 'CancelEventScene' in methods,
                                        'yesNoNote': 'Yes returns no args; No runs CancelEventScene (carrier unmeasured: the front finishes the '
                                                     'session only on a non-zero return status; a zero-status No would still play the next scene)'}
                                       if 'yes_no' in kinds else {})


def plan_of(scenes, first_when=None):
    out = []
    for i, sc in enumerate(scenes):
        out.append({'scene': sc, 'playAfter': None if i == 0 else scenes[i - 1], 'when': None if i == 0 else copy.deepcopy(ANY)})
    return out


def records_by_scene(smap):
    return {s['scene']: s for it in smap['interactions'] for s in it['scenes']}


def build(repo, qid):
    qroot = os.path.join(repo, 'data', 'original-client', 'quests')
    defs = {q['questId']: q for q in jload(os.path.join(qroot, 'definitions-e25d.json'))['quests']}
    q = copy.deepcopy(defs[qid])
    smap = copy.deepcopy(jload(os.path.join(qroot, 'scenes', '%d.json' % qid)))
    if 'msq2x-255' in str((smap.get('override') or {}).get('by', '')):
        raise AlreadyMerged('scenes/%d.json already carries the msq2x-255 override: the generator input is gone after the merge' % qid)
    story = jload(os.path.join(repo, 'data', 'story', 'scenes', '%d.json' % qid))
    gen = records_by_scene(smap)
    for seq, actors in REMAP[qid].items():
        st = next(s for s in q['steps'] if s['seq'] == seq)
        for it in smap['interactions']:
            if it['sequence'] != seq or it['actor']['id'] not in actors:
                continue
            r = actors[it['actor']['id']]
            old_plan = it['playPlan']
            plan = plan_of(r['plan'])
            if seq == 0:      # keep the generated offer -> accepted gate, append the cutscene scene after 'accepted'
                plan = copy.deepcopy(old_plan) + [{'scene': r['plan'][-1], 'playAfter': r['plan'][-2], 'when': copy.deepcopy(ANY)}]
            prev = {'headScene': it['headScene'], 'scenes': [s['scene'] for s in it['scenes']], 'confidence': it['confidence'],
                    'basis': it.get('basis', []), 'playPlan': [p['scene'] for p in old_plan]}
            recs = [copy.deepcopy(gen[n]) if n in gen else scene_record(story, n) for n in r['plan']]
            it.update(headScene=r['plan'][0], scenes=recs, playPlan=plan, basis=list(it.get('basis', [])) + r['basis'],
                      hasCutscene=any(x['isCutscene'] for x in recs), e27_255Previous=prev,
                      label='client-sheet (slot) + client-lua-static (scene, speaker keys, cutscene lines) + INFERRED (chain); E27 msq2x-255, never played')
            if r['confidence']:
                it['confidence'] = r['confidence']
        for it in st['interactions']:
            if it['actorId'] not in actors:
                continue
            m = next(x for x in smap['interactions'] if x['sequence'] == seq and x['actor']['id'] == it['actorId'])
            it.update(headScene=m['headScene'], playPlan=copy.deepcopy(m['playPlan']), confidence=m['confidence'], hasCutscene=m['hasCutscene'],
                      e27_255Previous={'headScene': m['e27_255Previous']['headScene'], 'confidence': m['e27_255Previous']['confidence']})
        if seq == 0:
            have = {s['scene'] for s in st['scenes']}
            for n in REMAP[qid][0][1001353]['plan']:
                if n not in have:
                    st['scenes'].append({'scene': n, 'offer': False, 'accepted': False, 'reward': False, 'completed': False})
    used = {s['scene'] for it in smap['interactions'] for s in it['scenes']}
    smap['unusedScenes'] = [{'scene': s['scene'], 'role': 'unknown'} for s in story['scenes'] if s['scene'] not in used]
    smap['readiness'] = {'stepsWithoutMapping': [], 'stepsWithOrderDpOnly': [], 'mappedForPlay': False, 'mappedButUnconfirmed': True,
                         'e27_255': 'seq 0/1/2 remapped by speaker keys and cutscene line continuity (INFERRED); never played'}
    smap['override'] = {'by': 'E27 msq2x-255 (tools/quest_e27_255/build_e27_255.py)', 'replaces': 'data/original-client/quests/scenes/%d.json' % qid,
                        'evidence': 'INFERRED', 'played': False}
    smap['e27_255Relocations'] = RELOCATIONS.get(qid, [])
    q['gates'] = []
    q.update(needsTestGrant=NEEDS_TEST_GRANT.get(qid, []), prerequisitesInList=not NEEDS_TEST_GRANT.get(qid))
    q['e27_255'] = {'lane': LANE, 'source': 'definitions-e25d.json questId %d + scene remap' % qid,
                    'sceneMap': 'e27-msq2x-255/scenes/%d.json' % qid,
                    'evidence': {'sheet': 'client-sheet (names, Level rows, previous)', 'scenes': 'client-lua-static',
                                 'sceneMapping': 'INFERRED (speaker keys + cutscene line continuity)'},
                    'relocations': RELOCATIONS.get(qid, []), 'relocationStatus': 'OPEN: no served code places the player at a POPRANGE Level row',
                    'played': False}
    return q, smap


def build_proposal(repo, qid):
    qroot = os.path.join(repo, 'data', 'original-client', 'quests')
    smap = copy.deepcopy(jload(os.path.join(qroot, 'scenes', '%d.json' % qid)))
    if 'msq2x-255' in str((smap.get('override') or {}).get('by', '')):
        raise AlreadyMerged('scenes/%d.json already carries the msq2x-255 proposal' % qid)
    story = jload(os.path.join(repo, 'data', 'story', 'scenes', '%d.json' % qid))
    gen = records_by_scene(smap)
    for seq, actors in PROPOSALS[qid].items():
        for it in smap['interactions']:
            if it['sequence'] == seq and it['actor']['id'] in actors:
                scs = actors[it['actor']['id']]
                prev = {'scenes': [s['scene'] for s in it['scenes']], 'playPlan': [p['scene'] for p in it['playPlan']]}
                it['scenes'] = [copy.deepcopy(gen[n]) if n in gen else scene_record(story, n) for n in scs]
                it['playPlan'] = copy.deepcopy(it['playPlan']) + [{'scene': scs[-1], 'playAfter': scs[-2], 'when': copy.deepcopy(ANY)}]
                it['hasCutscene'] = True
                it['e27_255Previous'] = prev
    used = {s['scene'] for it in smap['interactions'] for s in it['scenes']}
    smap['unusedScenes'] = [{'scene': s['scene'], 'role': 'unknown'} for s in story['scenes'] if s['scene'] not in used]
    smap['override'] = {'by': 'E27 msq2x-255 PROPOSAL (not registered)', 'replaces': 'data/original-client/quests/scenes/%d.json' % qid,
                        'evidence': 'INFERRED (scene 5 follows the reward scene 4 in script order; scene 5 holds PlayStaffRoll)', 'played': False}
    return smap


def dump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo-root', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    for qid in QUESTS:
        q, smap = build(a.repo_root, qid)
        dump(os.path.join(a.out, '%d.json' % qid), q)
        dump(os.path.join(a.out, 'scenes', '%d.json' % qid), smap)
        print('built', qid)
    for qid in PROPOSALS:
        dump(os.path.join(a.out, 'proposals', 'scenes', '%d.json' % qid), build_proposal(a.repo_root, qid))
        print('built proposal', qid)


if __name__ == '__main__':
    main()
