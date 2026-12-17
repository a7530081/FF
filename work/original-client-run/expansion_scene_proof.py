"""Opt-in 5.x scene proof. Project only the reviewed interactions into the per-session view."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
QUESTS = (69546, 69550)

SWITCH = 'OF_EXPANSION_SCENE_PROOF'
CLIPS = ROOT / 'work/codex/integration/scene-review-5x/clips.json'
DIGEST = 'c644cc1c8cb3503f550fe174daab74201701d0d27b6abb55d5834f3a2814a404'
# Base sequence, experimental sequence, client cutscene ID, local NPC handler role.
CHAINS = {
    (69546, 1): ([3], [3, 4], 2430, 'involved'),
    (69546, 255): ([9], [8, 9], 2431, 'target'),
    (69550, 1): ([4], [4, 5], 2436, 'target'),
    (69550, 255): ([11], [11], None, 'target'),
}


def _require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _native(source, read):
    qid, lane = source['questId'], source['lane']
    _require(lane == 'e28-xdef-shb-4', 'unexpected lane')
    root = ROOT / 'data/original-client/quests' / lane
    fn = f'{qid}.json'
    sheet = ROOT / 'data/story'
    raw = read(sheet / 'scenes' / fn)
    bundle = b'\0'.join(read(path) for path in
                        (root / fn, root / 'scenes' / fn, sheet / 'msq/quests' / fn))
    _require(hashlib.sha256(raw).hexdigest() == source['storySceneSha256']
             and hashlib.sha256(bundle).hexdigest() == source['sourceSha256'], 'changed 5.x source')
    script = json.loads(raw)
    _require(script['questId'] == qid, 'wrong script')
    return script


def _project(route, doc, source, read):
    """Only extend an already validated base interaction; preserve its existing actor and options."""
    qid = source['questId']
    script = _native(source, read)
    _require(route['lane'] == source['lane'] and doc['nativeId'] == script['nativeId']
             and [r['seq'] for r in source['steps']] == [1, 255], 'wrong trial projection')
    for new in source['steps']:
        seq = new['seq']
        old_numbers, numbers, clip_id, _ = CHAINS[qid, seq]
        row, = (r for r in route['steps'] if r['seq'] == seq)
        it, = (i for i in doc['interactions'] if i['sequence'] == seq)
        _require(all(new[k] == row[k] for k in ('seq', 'op', 'npc', 'instance', 'territory', 'position'))
                 and row['scenes'] == old_numbers and it['headScene'] == old_numbers[0]
                 and it['actor']['id'] == row['npc'] == script['defines'][it['actor']['define']]['value']
                 and it['completesStep'] is True and it['playPlan'] == row['playPlan']
                 and [s['scene'] for s in it['scenes']] == old_numbers
                 and new['scenes'] == numbers, 'unexpected base route or placement')
        if clip_id is None:
            _require(new['playPlan'] == row['playPlan'] and not new['clipIds'] and not new['cutscenes'],
                     '69550 report must stay on scene 11')
            continue
        first, last = numbers
        _require(new['cutscenes'] == [last] and new['clipIds'] == [clip_id]
                 and new['playPlan'] == [dict(scene=first, playAfter=None, when=None),
                                         dict(scene=last, playAfter=first, when=None)], 'unverified playback order')
        a, = (s for s in script['scenes'] if s['scene'] == first)
        b, = (s for s in script['scenes'] if s['scene'] == last)
        calls = b['steps']
        methods = [s['method'] for s in calls]
        played, = (s for s in calls if s['method'] == 'PlayCutScene')
        define = played['args'][0]['define']
        _require(a['steps'][-1]['method'] == 'return' and a['steps'][-1]['args'] == []
                 and any(c['method'] == 'Talk' for c in a['steps'])
                 and methods.index('BeginCutScene') < methods.index('PlayCutScene') < methods.index('EndCutScene')
                 and not played.get('condition') and played['cutsceneIds'] == [clip_id]
                 and script['defines'][define]['value'] == clip_id, 'unverified scene or clip')
        if seq == 1:
            _require('QuestReward' not in methods and calls[-1]['method'] == 'return' and calls[-1]['args'] == [],
                     'unexpected cutscene return')
            extra = dict(scene=last, role='cutscene', isCutscene=True, cutscenes=[dict(define=define, id=clip_id)])
            it['scenes'].append(extra)
        else:
            reward, = it['scenes']
            _require(methods.index('EndCutScene') < methods.index('FadeOut') < methods.index('FadeIn')
                     < methods.index('QuestReward') and reward['role'] == 'reward' and reward['isCutscene']
                     and reward['cutscenes'] == [dict(define=define, id=clip_id)], 'unverified reward clip')
            extra = dict(scene=first, role='talk', isCutscene=False, cutscenes=[])
            it['scenes'].insert(0, extra)
        extra.update(handsOverItems=False, startsQuestBattle=None, fadeOutWithoutFadeIn=False,
                     returns=[dict(cond=None, args='[]')])
        it.update(headScene=first, playPlan=deepcopy(new['playPlan']), hasCutscene=True)
        row.update(deepcopy(new))


def prepare(routes, docs, read):
    """Run only on selected routes, before installation. Leave the original manifest untouched."""
    selected = set(routes).intersection(QUESTS)
    if not selected:
        return
    raw = read(CLIPS)
    _require(hashlib.sha256(raw).hexdigest() == DIGEST, 'unreviewed 5.x clips')
    sidecar = json.loads(raw)
    _require(sidecar['schema'] == 1 and tuple(q['questId'] for q in sidecar['quests']) == QUESTS,
             'unexpected clip selection')
    for source in sidecar['quests']:
        qid = source['questId']
        if qid in selected:
            routes[qid], docs[qid] = deepcopy(routes[qid]), deepcopy(docs[qid])
            _project(routes[qid], docs[qid], source, read)


def linked(session, seq, level):
    """The same 69550 NPC is a target on both visits."""
    key = session.handler, seq
    if key not in CHAINS:
        return True
    links = [h for h in session.ctx['npc'].get('handlers', ()) if h.get('questId') == session.handler]
    return (len(links) == 1 and links[0].get('kind') == 'Quest' and links[0].get('handlerId') == session.handler
            and links[0].get('role') == CHAINS[key][3] and links[0].get('level') == level)


def changed(qid, seq):
    return (qid, seq) in CHAINS and CHAINS[qid, seq][2] is not None


def valid_scene(qid, row, run, scene):
    """Check the active scene, not just the final number in the plan."""
    _, numbers, clip, _ = CHAINS[qid, row['seq']]
    first, last = numbers
    if (row['scenes'] != numbers or row['cutscenes'] != [last] or run.plan != row['playPlan']
            or 'cutsceneDone' in run.outcome):
        return False
    sd = run.by_scene[scene]
    if scene == first:
        return sd['role'] == 'talk' and not sd['isCutscene']
    return (scene == last and sd['role'] == ('reward' if row['seq'] == 255 else 'cutscene')
            and sd['isCutscene'] and [c['id'] for c in sd['cutscenes']] == [clip])


def confirm_reward(run, result, args):
    """69546 scene 9 owns both the clip and the reward. Require its own successful return."""
    if (run.q != 69546 or not run.done or result.finished != [69546] or len(args) != 2 or args[0] != 1
            or run.outcome.get('rewardTaken') is not True or run.outcome.get('rewardChoice') != args[1]
            or len(result.rules) != 1 or result.rules[0].get('op') != 'complete'
            or result.rules[0].get('choice') != args[1] or 'cutsceneDone' in run.outcome):
        return False
    run.outcome['cutsceneDone'] = [9]
    return True
