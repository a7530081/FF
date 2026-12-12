"""E26-testplay: build the 65643 trial overlay files (switch OF_QUEST_TRIAL=65643, default off).

  data/original-client/quests/trial/65643.json          one quest object in the playable.json per-quest shape + a `trial` block
  data/original-client/quests/trial/scenes/65643.json   the scene map the front's SceneRun plays for that quest while the switch is on

Reads only project files (no game install, no network) and never writes a generated Codex data file:
  data/original-client/quests/definitions-e25d.json    the typed quest object (looked up by questId)
  data/original-client/quests/scenes/65643.json        the scene records (copied unchanged; only the actor -> scene binding changes)
  data/original-client/quests/playable.json            key set of a listed quest (66130) so the trial object has the same shape
  state/conversion-cache/territories/s1t1/scene/markers.json   PopRange 4127803 (local cache, optional: compared when present)

Labels (nothing here was run in the client):
  MEASURED-static  scene content, NPC ids, PopRange position
  INFERRED         the scene ORDER of seq 1 and seq 255 (reference tier: SapphireServer 3.3 ManSea001 onTalk, read as text), who starts
                   scene 11, the lift move after scene 5 (ActorSetPos in place is this project's first attempt; the reference requests a
                   territory warp), scene flags
  OPEN             work/e26/live/testplay.md

Usage: python -B work/e26/tools/build_quest_trial.py [--check]   (--check: exit 1 when a file on disk differs)
"""
import copy
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
Q = os.path.join(ROOT, 'data', 'original-client', 'quests')
QID = 65643
OUT_QUEST = os.path.join(Q, 'trial', '%d.json' % QID)
OUT_SCENES = os.path.join(Q, 'trial', 'scenes', '%d.json' % QID)
MARKERS = os.path.join(ROOT, 'state', 'conversion-cache', 'territories', 's1t1', 'scene', 'markers.json')

LIFT_NPC, REPORT_NPC = 1002732, 1002697          # 古雷海法爾, 巴德龍 (names come from the source files, never typed here)
BOX_EOBJS = (2001679, 2001680)
POP_RANGE = 4127803
POP_POSITION = [10.234, 40.0, 14.455]            # MEASURED-static: markers.json /markers/popRanges (InstanceId 4127803), rounded to 3 places
SOURCE = 'SapphireServer 3.3 ManSea001 onTalk (reference tier, read as text) + client-lua-static scene content'
ANY = {'returnIndex': None, 'op': 'any', 'value': None, 'meaning': 'after the previous scene returns'}


def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def build_quest():
    q = copy.deepcopy(next(x for x in load(os.path.join(Q, 'definitions-e25d.json'))['quests'] if x['questId'] == QID))
    listed = next(x for x in load(os.path.join(Q, 'playable.json'))['quests'] if x['questId'] == 66130)
    q.pop('gates', None)
    q.update(needsTestGrant=[], order=-1, prerequisitesInList=True, capabilities=['cutscene'], tier='B', sceneDispatch='trial-INFERRED',
             sceneMapFile='trial/scenes/%d.json' % QID)
    steps = {s['seq']: s for s in q['steps']}
    s1 = steps[1]
    lift = next(i for i in s1['interactions'] if i['actorId'] == LIFT_NPC)
    lift.update(confidence='reference', completesStep=True)
    assert lift['playPlan'] == [{'scene': 5, 'playAfter': None, 'when': None}], lift['playPlan']
    s1['interactions'] = [lift]                    # the two box EObjs are not served (trial.unverifiedEobj); targetEobj stays (harmless to the rules)
    s255 = steps[255]
    rep = next(i for i in s255['interactions'] if i['actorId'] == REPORT_NPC)
    rep.update(headScene=11, confidence='reference', hasCutscene=True, completesStep=True,
               playPlan=[{'scene': 11, 'playAfter': None, 'when': None}, {'scene': 12, 'playAfter': 11, 'when': dict(ANY)}])
    again = next(i for i in s255['interactions'] if i['actorId'] == LIFT_NPC)
    assert again['completesStep'] is False
    s255['interactions'] = [rep, again]
    # same shape as 66130 seq 255 (cutscene scene, then the reward scene)
    s255['scenes'] = [dict(scene=11, offer=False, accepted=False, reward=False, completed=False),
                      dict(scene=12, offer=False, accepted=False, reward=True, completed=True)]
    assert set(q) == set(listed), (sorted(set(q) - set(listed)), sorted(set(listed) - set(q)))
    q = {k: q[k] for k in listed}                  # key order of a listed quest
    q['trial'] = {
        'switch': 'OF_QUEST_TRIAL',
        'status': 'TRIAL, not part of playable.json; engineering data, no scene was played in the client',
        'order': 'INFERRED',
        'source': SOURCE,
        'unverified': ['who starts scene 11 (generator: EObj 2001680 at seq 1; reference: 巴德龍 at seq 255 before scene 12)',
                       'lift move after scene 5 (reference: territory warp request to 181; here: ActorSetPos in place)',
                       'scene 1 / scene 11 flags (reference 0xC02; sent: 0 for talk scenes, OF_QUEST_CUTSCENE_FLAGS for scene 11)',
                       'return of scene 5 on 不乘坐 (empty returns are treated as not-a-Yes by the trial guard)'],
        'unverifiedEobj': list(BOX_EOBJS),
        'requireYes': [{'seq': 1, 'scene': 5, 'why': 'scene 5 is a YesNo; an empty return must not advance the step (trial guard, INFERRED)'}],
        'afterStep': [{'seq': 1, 'op': 'talk', 'nextSeq': 255,
                       'warp': {'territory': 181, 'popRange': POP_RANGE, 'position': POP_POSITION,
                                'evidence': 'client-layout markers.json /markers/popRanges InstanceId %d (MEASURED-static); mechanism OPEN '
                                            '(ActorSetPos in place is INFERRED, the reference requests a territory warp)' % POP_RANGE}}],
        'notCovered': ['lift replay at seq 255 (scene 13): 古雷海法爾 only starts and finishes there',
                       'EObj 2001679 / 2001680 interactions', 'next quest 65644 (capability attune) is not offered by this trial'],
    }
    return q


def build_scenes():
    d = copy.deepcopy(load(os.path.join(Q, 'scenes', '%d.json' % QID)))
    its = d['interactions']
    eobj = [i for i in its if i['actor']['id'] in BOX_EOBJS]
    scene11 = copy.deepcopy(next(sc for i in eobj for sc in i['scenes'] if sc['scene'] == 11))
    keep = [i for i in its if i['actor']['id'] not in BOX_EOBJS]
    for i in keep:
        aid, seq = i['actor']['id'], i['sequence']
        if aid == LIFT_NPC and seq == 1:
            i.update(confidence='reference', basis=['trial:INFERRED', 'override:reference-sapphire'])
            for sc in i['scenes']:
                if sc['scene'] == 5:
                    sc['trialRequireYes'] = True      # read by quest_trial.before_client (empty return = not a Yes)
        elif aid == REPORT_NPC and seq == 255:
            i['scenes'] = [scene11] + i['scenes']
            i.update(headScene=11, hasCutscene=True, confidence='reference', basis=['trial:INFERRED', 'override:reference-sapphire'],
                     playPlan=[{'scene': 11, 'playAfter': None, 'when': None}, {'scene': 12, 'playAfter': 11, 'when': dict(ANY)}])
            assert i['completesStep'] is True and [sc['scene'] for sc in i['scenes']] == [11, 12]
        elif aid == LIFT_NPC and seq == 255:
            assert i['completesStep'] is False
    d['interactions'] = keep
    d['unverifiedEobj'] = eobj
    d['override'] = {'why': 'TRIAL (OF_QUEST_TRIAL): seq 1 = scene 5 on 古雷海法爾, seq 255 = scene 11 then 12 on 巴德龍; order INFERRED, never played',
                     'source': SOURCE, 'trial': True}
    d['readiness'] = dict(d['readiness'], trial='INFERRED order; not mappedForPlay')
    return d


def text(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=1) + '\n').replace('\n', '\r\n')


def marker_issue():
    """None when the local marker cache is absent or agrees with POP_POSITION."""
    if not os.path.isfile(MARKERS):
        return None
    m = next((p for p in load(MARKERS)['markers']['popRanges'] if p.get('InstanceId') == POP_RANGE), None)
    if m is None:
        return 'PopRange %d not in markers.json' % POP_RANGE
    return None if [round(v, 3) for v in m['position']] == POP_POSITION else 'PopRange position %s != %s' % (m['position'], POP_POSITION)


if __name__ == '__main__':
    outs = [(OUT_QUEST, text(build_quest())), (OUT_SCENES, text(build_scenes()))]
    issue = marker_issue()
    if issue:
        print('markers: ' + issue)
        sys.exit(1)
    if '--check' in sys.argv:
        bad = 0
        for path, t in outs:
            same = False
            if os.path.isfile(path):
                with open(path, encoding='utf-8', newline='') as f:
                    same = f.read() == t
            print('%s %s' % (os.path.relpath(path, ROOT), 'up to date' if same else 'DIFFERS from the builder'))
            bad += not same
        sys.exit(1 if bad else 0)
    for path, t in outs:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write(t)
        print('wrote ' + os.path.relpath(path, ROOT))
