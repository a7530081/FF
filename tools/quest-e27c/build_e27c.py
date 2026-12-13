"""E27 lane msq-c: build the main-story quest definitions of data/original-client/quests/e27-c/ (read-only inputs, writes only the out dir).

Run:  python -I -B -X utf8 tools/quest-e27c/build_e27c.py [out_dir]      (default out_dir: data/original-client/quests/e27-c)

Inputs (all read-only, nothing is rescanned or re-extracted):
  data/original-client/quests/definitions-e25d.json   quest objects (client-sheet names / placements / steps / rewards)
  data/original-client/quests/scenes/<id>.json         lane-scenes scene maps (scene descriptors, eventItemVars, Sapphire chain)
  data/story/scenes/<id>.json                          decoded client quest Lua (static decode, never executed)
Output per quest: <id>.json (quest object, playable.json schema) + scenes/<id>.json (scene map, original-client-quest-scenes/1)
and register.json (the list the integrator merges; enabled=false: nothing is offered until it is merged into playable.json).

The only change against definitions-e25d / scenes/<id>.json is the (sequence, actor) -> scene binding listed in BINDINGS below: each
replaces an order-dp (order-only) binding by one with evidence from the decoded script (speaker key of the head scene, joined to the
actor across the decoded quests) plus the SapphireServer 3.3 reference triggers/chains (reference tier, not TC 7.3 truth). Chain
follow-ups with op 'any' are INFERRED. Scene descriptors are rebuilt from the decoded Lua with the same rules as
work/lane-scenes/build_scenes.py (scene_doc); the builder asserts that the rebuilt descriptors equal the shared map's descriptors for
every scene the shared map already describes.
ENGINEERING DATA ONLY: nothing here was played in the original client.
"""
import collections
import copy
import json
import os
import sys

ROOT = os.environ.get('E27C_ROOT') or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))   # repo root (read only)
QDIR = os.path.join(ROOT, 'data', 'original-client', 'quests')
LUA = os.path.join(ROOT, 'data', 'story', 'scenes')
LANE = 'e27-c'
FLAG_CUTSCENE = 0x400 | 0x800 | 0x1      # same REFERENCE value as work/lane-scenes/build_scenes.py

ANY = {'returnIndex': None, 'op': 'any', 'value': None, 'meaning': 'after the previous scene returns'}

# (questId) -> list of replacements. 'scenes' = play order; head = scenes[0]. 'drop' removes an interaction (actor id) of a sequence.
BINDINGS = {
    66426: {
        'station': 96,
        'replace': [
            {'seq': 1, 'actorId': 1006383, 'scenes': [2, 3], 'confidence': 'join',
             'basis': ['speaker FRANCEL (scenes 2, 3) = 弗朗塞爾: cross-quest join (16 decoded quests name it, 9 by their QuestReward scene)',
                       'reference: SapphireServer 3.3 onTalk Actor1 Seq1 -> Scene00002; Scene00002Return -> Scene00003'],
             'chain': 'INFERRED op any: scene 2 is the password Menu loop (answer 3 leaves the loop to the return; answers 1/2 reply, '
                      'then CancelEventScene); scene 3 is the reply to the right password (FRANCEL, journal: 暗號是薄雪草)'},
            {'seq': 255, 'actorId': 1006384, 'scenes': [5, 6], 'confidence': 'structure',
             'basis': ['scene 6 QuestReward (structure); speaker HAURCHEFANT (scenes 5, 6) = 奧爾什方 (R3 join in this quest)',
                       'reference: SapphireServer 3.3 onTalk Actor2 SeqFinish -> Scene00005; Scene00005Return -> Scene00006'],
             'chain': 'INFERRED op any: scene 5 greeting, scene 6 letter + reward'},
        ],
        'live': ['scene 2 wrong password (answers 1, 2, 4): what the client returns after CancelEventScene; the plan plays scene 3 after any return of scene 2',
                 'event item 2000697 (ITEM0, UI8BH at SEQ_1 and SEQ_FINISH): what grants it (sets UI8BH) when seq 1 completes, and whether the reward '
                 'removes it (the report scene 6 has no NpcTrade)'],
    },
    66058: {
        'station': 136,
        'drop': [{'seq': 0, 'actorId': 1004433,
                  'why': '艾麗艾諾拉 (登艇接待員, Level row 4077455, territory 130) is idle at seq 0 (completesStep false). definitions-e25d bound her to '
                         'scene 4, which is the seq 1 cutscene manfst40810. Her own scene is 2 (reference: onTalk Actor1 Seq0 -> Scene00002): a YesNo '
                         '「您要進入烏爾達哈飛艇坪的登艇大廳嗎？」 whose result asks for a move into the airship landing lobby, a target that is not in the scene data. '
                         'Dropped, not rebound; she is not needed to finish the quest (OPEN)'}],
        'replace': [
            {'seq': 1, 'actorId': 1001821, 'scenes': [3, 4], 'confidence': 'join',
             'basis': ['speaker BARTHOLOMEW (scene 3) = 巴薩羅繆: cross-quest join (QuestReward scene of another decoded quest)',
                       'reference: SapphireServer 3.3 onTalk Actor2 Seq1 -> Scene00003; Scene00003Return -> Scene00004'],
             'chain': 'INFERRED op any: scene 4 = cutscene manfst40810 (Cutscene 115) after the guard lets the player through'},
            {'seq': 255, 'actorId': 1006690, 'scenes': [5, 6], 'confidence': 'reference',
             'basis': ['head scene 5 is a cutscene without speaker: bound by the reference script only; scene 6 QuestReward (structure), speaker MINFILIA',
                       'reference: SapphireServer 3.3 onTalk Actor3 SeqFinish -> Scene00005; Scene00005Return -> Scene00006'],
             'chain': 'INFERRED op any: scene 5 = cutscene manfst40820 (Cutscene 116), then the reward scene'},
        ],
        'live': ['cutscene flags of scenes 4 and 5 (M1, REFERENCE value 0xC01)',
                 'scene 6 SystemTalk branches depend on QST_CHECK_01..03 (chocobo quests): rules host state, not checked here'],
    },
    65614: {
        'station': 189,
        'replace': [
            {'seq': 3, 'actorId': 1000460, 'scenes': [6, 7], 'confidence': 'join',
             'basis': ['speaker DOORMANLOTUS (scene 6) = 寂靜的魔道士: the only actor name common to the candidate lists of the 9 decoded quests with this key'],
             'chain': 'INFERRED op any: scene 6 is a YesNo (go to the round table?) that cancels the event on No; scene 7 is the only '
                      'cutscene scene of the quest (Cutscene 615, 616, 617); no SapphireServer script for this quest'},
        ],
        'live': ['scene 6 answer No: what the client returns after CancelEventScene; the plan plays scene 7 after any return of scene 6',
                 'cutscene flags of scene 7 (M1)'],
    },
}


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


# ------------------------------------------------------------------ scene descriptors (port of work/lane-scenes scene_mapper.scene_info +
# build_scenes.role_of / returns_of / scene_doc; kept identical so the shared map's descriptors are reproduced, asserted in build())
def scene_info(sc, defines):
    steps = sc.get('steps', [])
    meth = [s.get('method') for s in steps]
    kinds = collections.Counter(s.get('kind') for s in steps)
    substantive = [s for s in steps if s.get('kind') not in ('return', 'wait', 'howto', 'scene_end', 'bgm', 'skip_control')]
    info = {'offer': kinds['quest_offer'] > 0, 'accepted': kinds['quest_accepted'] > 0, 'reward': kinds['quest_reward'] > 0,
            'completed': kinds['quest_completed'] > 0, 'trade': 'NpcTrade' in meth, 'battle': kinds['yes_no_battle'] > 0,
            'cutscene': kinds['cutscene'] > 0, 'fade': kinds['fade'] > 0, 'talk': kinds['talk'] + kinds['system_talk'],
            'empty': len(substantive) == 0, 'speakers': sorted({s['speakerKey'] for s in steps if s.get('speakerKey')}), 'cutIds': []}
    for s in steps:
        if s.get('kind') == 'cutscene':
            for a in s.get('args') or []:
                if isinstance(a, dict) and 'define' in a:
                    info['cutIds'].append({'define': a['define'], 'id': defines.get(a['define'])})
    return info


def role_of(x):
    if x['empty']:
        return 'empty-handler'
    if x['offer']:
        return 'offer'
    if x['accepted'] and not x['reward']:
        return 'accepted'
    if x['reward']:
        return 'reward'
    if x['completed']:
        return 'completed'
    if x['battle']:
        return 'quest-battle-prompt'
    if x['trade']:
        return 'item-hand-over'
    if x['cutscene']:
        return 'cutscene'
    if x['fade'] and not x['talk']:
        return 'fade-transition'
    if x['talk'] and x['speakers'] and all(t.startswith(('SYSTEM', 'POP_MESSAGE')) for t in x['speakers']):
        return 'system-message'
    if x['talk']:
        return 'talk'
    return 'other'


def scene_doc(sc, defines):
    x = scene_info(sc, defines)
    mc = collections.Counter(s.get('method') for s in sc.get('steps', []))
    d = {'scene': sc['scene'], 'role': role_of(x),
         'returns': [{'cond': s.get('condition'), 'args': json.dumps(s.get('args'), ensure_ascii=False)} for s in sc['steps'] if s.get('kind') == 'return'],
         'isCutscene': bool(x['cutscene']), 'cutscenes': x['cutIds'],
         'fadeOutWithoutFadeIn': bool(mc['FadeOut'] > mc['FadeIn'] + mc.get('WhiteFadeIn', 0)), 'hasFade': bool(x['fade']),
         'handsOverItems': bool(x['trade']), 'startsQuestBattle': None,
         'speakers': x['speakers'], 'talkLines': x['talk'], 'offer': x['offer'], 'accepted': x['accepted'],
         'reward': x['reward'], 'completed': x['completed'], 'empty': x['empty']}
    if x['battle']:
        raise SystemExit('scene %d starts a quest battle: not a lane msq-c binding' % sc['scene'])
    if x['cutscene'] or x['fade']:
        d['suggestedSceneFlags'] = {'value': FLAG_CUTSCENE if x['cutscene'] else 0, 'label': 'REFERENCE (Kawari SceneFlags); not measured on TC'}
    return d


def lua_defines(lua):
    return {k: v.get('value') for k, v in lua['defines'].items() if isinstance(v, dict) and 'value' in v}


def plan_of(scenes):
    out = []
    for i, n in enumerate(scenes):
        out.append({'scene': n, 'playAfter': None if i == 0 else scenes[i - 1], 'when': None if i == 0 else dict(ANY)})
    return out


def build(out_dir):
    defs = {q['questId']: q for q in jload(os.path.join(QDIR, 'definitions-e25d.json'))['quests']}
    os.makedirs(os.path.join(out_dir, 'scenes'), exist_ok=True)
    reg = []
    for qid, spec in BINDINGS.items():
        q = copy.deepcopy(defs[qid])
        smap = copy.deepcopy(jload(os.path.join(QDIR, 'scenes', '%d.json' % qid)))
        lua = jload(os.path.join(LUA, '%d.json' % qid))
        defines = lua_defines(lua)
        raw = {sc['scene']: sc for sc in lua['scenes']}
        docs = {n: scene_doc(sc, defines) for n, sc in raw.items()}
        for it in smap['interactions']:                       # self-check of the port against the shared map
            for sd in it['scenes']:
                mine = docs[sd['scene']]
                theirs = {k: v for k, v in sd.items() if k not in ('promptEvidence',)}
                assert mine == theirs, (qid, sd['scene'], mine, theirs)
        changes = []
        for d in spec.get('drop', []):
            st = next(s for s in q['steps'] if s['seq'] == d['seq'])
            st['interactions'] = [i for i in st['interactions'] if i['actorId'] != d['actorId']]
            smap['interactions'] = [i for i in smap['interactions'] if not (i['sequence'] == d['seq'] and i['actor']['id'] == d['actorId'])]
            changes.append({'seq': d['seq'], 'actorId': d['actorId'], 'action': 'dropped', 'why': d['why']})
        for r in spec['replace']:
            st = next(s for s in q['steps'] if s['seq'] == r['seq'])
            qi = next(i for i in st['interactions'] if i['actorId'] == r['actorId'])
            mi = next(i for i in smap['interactions'] if i['sequence'] == r['seq'] and i['actor']['id'] == r['actorId'])
            before = {'headScene': qi['headScene'], 'scenes': [p['scene'] for p in qi['playPlan']], 'confidence': qi['confidence']}
            sds = [docs[n] for n in r['scenes']]
            plan = plan_of(r['scenes'])
            flags = dict(hasCutscene=any(s['isCutscene'] for s in sds), handsOverItems=any(s['handsOverItems'] for s in sds))
            assert not flags['handsOverItems'], (qid, r)
            qi.update(headScene=r['scenes'][0], confidence=r['confidence'], playPlan=copy.deepcopy(plan), **flags)
            mi.update(headScene=r['scenes'][0], scenes=sds, confidence=r['confidence'], basis=['e27c: ' + b for b in r['basis']],
                      playPlan=copy.deepcopy(plan), needsFadeOrZoneMove=any(s['fadeOutWithoutFadeIn'] for s in sds),
                      label='client-sheet (slot) + client-lua-static (scene, speaker join) + reference (SapphireServer 3.3) + INFERRED (chain); e27c',
                      **flags)
            st['scenes'] = [{'scene': s['scene'], 'offer': s['offer'], 'accepted': s['accepted'], 'reward': s['reward'],
                             'completed': s['completed'] or (r['seq'] == 255 and s['reward'])} for s in sds]
            changes.append({'seq': r['seq'], 'actorId': r['actorId'], 'actorName': qi['actorName'], 'action': 'rebound', 'before': before,
                            'after': {'headScene': r['scenes'][0], 'scenes': r['scenes'], 'confidence': r['confidence']},
                            'basis': r['basis'], 'chain': r['chain']})
        used = {sd['scene'] for it in smap['interactions'] for sd in it['scenes']}
        smap['unusedScenes'] = [{'scene': n, 'role': docs[n]['role']} for n in sorted(docs) if n not in used]
        weak = sorted({it['sequence'] for it in smap['interactions'] if it['completesStep'] and it['confidence'] == 'order-dp'})
        smap['readiness'] = {'stepsWithoutMapping': [], 'stepsWithOrderDpOnly': weak, 'mappedForPlay': not weak, 'mappedButUnconfirmed': False}
        smap['method'] = smap['method'] + '; e27c rebinding: tools/quest-e27c/build_e27c.py'
        smap['e27c'] = {'changes': changes}
        q['gates'] = [g for g in q.get('gates', []) if 'order alone' not in g]
        q['sceneMapFile'] = '%s/scenes/%d.json' % (LANE, qid)
        q['e27c'] = {'lane': 'msq-c', 'station': spec['station'], 'status': 'DEFINED (E27 msq-c), not merged into playable.json; '
                     'engineering data, nothing was played in the client', 'source': 'definitions-e25d.json quest object; only the bindings in changes differ',
                     'changes': changes, 'liveQuestions': spec['live']}
        assert not q['gates'], (qid, q['gates'])
        for p, obj in ((os.path.join(out_dir, '%d.json' % qid), q), (os.path.join(out_dir, 'scenes', '%d.json' % qid), smap)):
            with open(p, 'w', encoding='utf-8', newline='\n') as f:
                json.dump(obj, f, ensure_ascii=False, indent=1)
                f.write('\n')
        reg.append({'questId': qid, 'name': q['name'], 'level': q['level'], 'station': spec['station'], 'previous': q['requirements']['previous'],
                    'capabilities': q['capabilities'], 'file': '%s/%d.json' % (LANE, qid), 'sceneMapFile': q['sceneMapFile']})
    doc = {'schema': 1, 'lane': 'msq-c', 'enabled': False, 'registered': False, 'live': False,
           'generatedBy': 'tools/quest-e27c/build_e27c.py', 'checkedBy': 'tools/quest-e27c/check_e27c.py',
           'merge': ['integrator: append each quest object to playable.json quests and copy scenes/<id>.json to quests/scenes/<id>.json, '
                     'then set sceneMapFile to scenes/<id>.json; nothing reads this folder before that',
                     'work/lane-scenes/build_scenes.py regenerates quests/scenes/<id>.json: carry the bindings of e27c.changes into its OVERRIDES '
                     'or the next regeneration restores the order-dp heads',
                     'scene-flags.json has no rows for these quests: work/original-client-run/test_scene_flag_table.py requires a row for every '
                     'cutscene scene of a playable quest (66058 scenes 4, 5; 65614 scene 7), so rebuild that table with its builder after the merge',
                     'quest-exp.json is per level (no per-quest rows): nothing to add'],
           'note': 'stations from work/e26/plan/msq-c.md; every quest still needs its predecessor (requirements.previous), none of which is in playable.json',
           'quests': reg}
    with open(os.path.join(out_dir, 'register.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write('\n')
    return reg


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(QDIR, LANE)
    for r in build(out):
        print('built', r['questId'], r['name'], r['file'])
